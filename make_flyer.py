import argparse
import base64
import datetime as dt
import html
import os
import shutil
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml
from playwright.sync_api import sync_playwright

import sources
import station
from lock import lock_output
import tmdb
from render import ROOT, mark_new, ordinal, render, target_week


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=dt.date.fromisoformat, help="first day of the flyer week")
    args = ap.parse_args()
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text())
    today = dt.datetime.now(ZoneInfo("Europe/London")).date()
    start, end = target_week(today, cfg["week"]["start_day"])
    if args.start:
        start, end = args.start, args.start + dt.timedelta(days=6)
    out = ROOT / "output" / f"flyer-{start}.pdf"
    debug = ROOT / "debug"
    debug.mkdir(exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        web = browser.new_page()

        def get_html(url):
            r = web.goto(url, wait_until="domcontentloaded", timeout=60000)
            if not r or r.status >= 400:
                raise RuntimeError(f"{url} returned {r.status if r else 'nothing'}")
            web.wait_for_timeout(2500)
            html = web.content()
            (debug / (sources.slug(url.split("//")[1]) + ".html")).write_text(html)
            return html

        base = cfg["cinema"]["base_url"]
        ids = list(dict.fromkeys(
            i for tab in ("all", "senior", "live")
            for i in station.event_ids(get_html(f"{base}/whatson/{tab}"))))
        if not ids:
            sys.exit("No film links found - has the cinema website changed?")
        items = [station.parse_event(get_html(f"{base}/event/{i}"), f"{base}/event/{i}", today) for i in ids]

        def week_of(first, last):
            found = [f for f in items if not f["is_event"] and any(first <= d <= last for d in f["shows"])]
            return found, {d for f in found for d in f["shows"] if first <= d <= last}

        films, days = week_of(start, end)
        # A run started by hand before next week is listed remakes this week's flyer, so that
        # changes to the design still show. Timed runs keep waiting for next week.
        if len(days) < 4 and not args.start and os.environ.get("GITHUB_EVENT_NAME") != "schedule":
            earlier = start - dt.timedelta(days=7), end - dt.timedelta(days=7)
            found, shown = week_of(*earlier)
            if found and len(shown) >= 4:
                print(f"{start} isn't listed yet, so remaking the week of {earlier[0]}.")
                (start, end), films, days = earlier, found, shown
                out = ROOT / "output" / f"flyer-{start}.pdf"
        if len(days) < 4:
            print(f"Listings for {start} to {end} aren't up yet ({len(days)} days found). Try later.")
            sys.exit(2)
        films.sort(key=lambda f: -sum(len(t) for d, t in f["shows"].items() if start <= d <= end))

        # descriptions come from the cinema website, only the actors from Picturehouse
        warnings = []
        index = sources.picturehouse_index(get_html)
        for f in films:
            f["synopsis"] = html.unescape(f["station_synopsis"])
            f["cast"] = ""
            o = (cfg.get("overrides") or {}).get(f["title"], {})
            url = o.get("picturehouse_url") or index.get(sources.slug(f["title"]))
            if url:
                try:
                    cast = sources.picturehouse_details(get_html(url))["cast"]
                    f["cast"] = " ".join(html.unescape(cast).split())
                except Exception as e:
                    print("  warning:", e)
            if not f["cast"]:
                warnings.append(f"{f['title']}: actors not found on Picturehouse")
            if not f["synopsis"]:
                warnings.append(f"{f['title']}: no description on the cinema website")

        # official BBFC symbols, as shown on the cinema website
        for f in films:
            f["rating"] = ""
            if f["cert"]:
                r = web.context.request.get(f"{base}/ratings/UK/{f['cert']}lrg.png")
                if r.ok and "image" in r.headers.get("content-type", ""):
                    f["rating"] = "data:image/png;base64," + base64.b64encode(r.body()).decode()
            if not f["rating"]:
                warnings.append(f"{f['title']}: rating symbol missing, printed as text")

        # official title logos; any film without one keeps its name in text
        key = os.environ.get("TMDB_API_KEY", "").strip()
        if not key:
            warnings.append("Title logos are off: no TMDB_API_KEY secret")
        for f in films:
            f["logo"] = f["released"] = ""
            if key:
                o = (cfg.get("overrides") or {}).get(f["title"], {})
                try:
                    f["logo"], f["released"] = tmdb.title_logo(web.context.request, key, f["title"], today, o.get("tmdb_id"))
                    if not f["logo"]:
                        warnings.append(f"{f['title']}: no title logo on TMDB, printed as text")
                except Exception as e:  # never write the message: it can contain the key
                    warnings.append(f"{f['title']}: title logo failed ({type(e).__name__}), printed as text")

        events = []
        for f in items:
            dates = sorted(d for d in f["shows"] if start <= d <= end)
            if f["is_event"] and dates:
                poster = ""
                if f["poster"]:
                    r = web.context.request.get(f["poster"])
                    if r.ok:
                        kind = r.headers.get("content-type", "image/jpeg")
                        poster = f"data:{kind};base64," + base64.b64encode(r.body()).decode()
                logo, series = "", False
                if key:
                    try:
                        logo, series = tmdb.event_logo(web.context.request, key, f["title"], today)
                    except Exception as e:  # never write the message: it can contain the key
                        warnings.append(f"{f['title']}: title logo failed ({type(e).__name__}), printed as text")
                events.append({"title": f["title"], "first": dates[0], "poster": poster, "logo": logo, "series": series,
                               "when": [f"{d:%A} {ordinal(d.day)} {d:%B}, "
                                        + " & ".join(t.replace(":", ".") for t in f["shows"][d]) for d in dates]})
        events = sorted(events, key=lambda e: e["first"])

        # posters for the back: films and events whose first showing is after this week
        upcoming = [f for f in items if f["shows"] and min(f["shows"]) > end]
        try:
            for i in station.event_ids(get_html(f"{base}/comingsoon")):
                if i not in ids:
                    f = station.parse_event(get_html(f"{base}/event/{i}"), f"{base}/event/{i}", today)
                    if not f["shows"] or min(f["shows"]) > end:
                        upcoming.append(f)
        except Exception as e:
            print("  warning: coming soon:", e)
        upcoming.sort(key=lambda f: -int(f["url"].rsplit("/", 1)[-1]))  # newest on the website first
        soon = {"films": [], "events": []}
        # which upcoming events will have a logo, so a missing one is known before its week
        found_logos = []
        for f in (upcoming if key else []):
            if f["is_event"]:
                try:
                    logo, series = tmdb.event_logo(web.context.request, key, f["title"], today)
                    found_logos.append(f"{f['title']}: " + ("series logo and name" if series else "own logo" if logo else "name only"))
                except Exception as e:  # never write the message: it can contain the key
                    found_logos.append(f"{f['title']}: lookup failed ({type(e).__name__})")
        (ROOT / "output" / "event-logos.txt").write_text("\n".join(found_logos) or "No upcoming events.")
        for f in upcoming:
            group = soon["events" if f["is_event"] else "films"]
            if len(group) == 3 or not f["poster"]:
                continue
            r = web.context.request.get(f["poster"])
            if r.ok and "image" in r.headers.get("content-type", ""):
                first = min(f["shows"], default=None)
                group.append({"title": f["title"],
                              "when": f"From {first:%a} {first.day} {first:%b}" if first else "Coming soon",
                              "poster": f"data:{r.headers['content-type']};base64,"
                                        + base64.b64encode(r.body()).decode()})

        mark_new(films, start, ROOT / "output" / "history")
        left = render(films, events, start, end, cfg, browser, out, soon)
        if left:
            warnings.append(f"No room on the back for: {left}")
        browser.close()
    shutil.copy(out, out.parent / "latest.pdf")
    shutil.copy(out.with_suffix(".html"), out.parent / "latest.html")

    password = os.environ.get("FLYER_PASSWORD", "")
    if password:
        lock_output(ROOT / "output", password)
    else:
        warnings.append("No login on the flyer page: add the FLYER_PASSWORD secret")
    (ROOT / "output" / "check-before-printing.txt").write_text("\n".join(warnings) or "No warnings.")
    print("\n".join(warnings))


if __name__ == "__main__":
    main()
