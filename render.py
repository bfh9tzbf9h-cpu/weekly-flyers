import base64
import datetime as dt
import json
import re
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

import doodles

ROOT = Path(__file__).resolve().parent


def data_uri(path):
    if not path:
        return ""
    return "data:image/png;base64," + base64.b64encode(Path(path).read_bytes()).decode()


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def senior_screenings(films, start, end, cfg):
    days = "monday tuesday wednesday thursday friday saturday sunday".split()
    day, time = days.index(cfg["senior"]["weekday"]), cfg["senior"]["time"]
    return [{"title": f["title"], "cert": f["cert"], "logo": f.get("logo", ""),
             "when": f"{d:%A} {ordinal(d.day)} {d:%B}, {time.replace(':', '.')}"}
            for f in films for d, times in sorted(f["shows"].items())
            if start <= d <= end and d.weekday() == day and time in times]


def mark_new(films, start, history: Path):
    """A film is new if it wasn't on last week's flyer and has no showing before this week."""
    last = history / f"{start - dt.timedelta(days=7)}.json"
    previous = set(json.loads(last.read_text())) if last.exists() else set()
    for f in films:
        f["is_new"] = f["title"] not in previous and not any(d < start for d in f["shows"])
    # the week each film first appeared on a flyer: the newest get the descriptions first
    weeks = {}
    for p in sorted(history.glob("*.json")):
        if p.stem < str(start):
            for title in json.loads(p.read_text()):
                weeks.setdefault(title, p.stem)
    for f in films:
        f.setdefault("released", "")
        f["first_week"] = str(start) if f["is_new"] else weeks.get(f["title"], "")
    history.mkdir(parents=True, exist_ok=True)
    (history / f"{start}.json").write_text(json.dumps([f["title"] for f in films], indent=1))


def render(films, events, start, end, cfg, browser, out: Path, soon=None):
    for f in films:
        f["days"] = [(d.strftime("%A"), "/".join(t.replace(":", ".") for t in times))
                     for d, times in sorted(f["shows"].items()) if start <= d <= end]
        # the website numbers films as it adds them, so the highest number is the newest advertised
        number = re.search(r"/event/(\d+)", f.get("url", ""))
        f["added"] = int(number[1]) if number else 0
    # similar-sized listings sit side by side on the front
    front = sorted(films, key=lambda f: (-len(f["days"]), -sum(len(t.split("/")) for _, t in f["days"])))
    shown = [d for f in films for d in f["shows"] if start <= d <= end]
    first, last = min(shown), max(shown)
    date_range = (f"{first:%A} {ordinal(first.day)} {first:%B} to "
                  f"{last:%A} {ordinal(last.day)} {last:%B}")
    env = Environment(loader=FileSystemLoader(ROOT), autoescape=True)
    html = env.get_template("template.html").render(
        films=films, doodles=doodles.pick(films), front=front, soon=soon or {}, events=events, senior=senior_screenings(films, start, end, cfg), cfg=cfg, date_range=date_range,
        logo=data_uri(ROOT / "station-logo.png"))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".html").write_text(html)
    page = browser.new_page()
    page.set_content(html)
    page.wait_for_selector("body[data-ready]")
    out.with_suffix(".html").write_text(page.content())
    left = page.evaluate("document.body.dataset.left || ''")
    page.pdf(path=str(out), prefer_css_page_size=True, print_background=True)
    page.close()
    print("wrote", out)
    return left


def target_week(today, start_day="friday"):
    days = "monday tuesday wednesday thursday friday saturday sunday".split()
    ahead = (days.index(start_day) - today.weekday()) % 7 or 7
    start = today + dt.timedelta(days=ahead)
    return start, start + dt.timedelta(days=6)
