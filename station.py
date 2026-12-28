"""Read films and showtimes from the Station Cinema website.

Each film page has a row of date tabs and a panel of booking links for each one.
If the page doesn't look like that, the parser raises an error. A wrong time on a printed flyer is worse than no flyer.
"""
import datetime as dt
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
DATE_RE = re.compile(
    r"^(?:(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*,?\s+)?(\d{1,2})(?:st|nd|rd|th)?\s+"
    r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*(?:\s+(\d{4}))?$", re.I)
TIME_RE = re.compile(r"\b([01]?\d|2[0-3])[:.]([0-5]\d)\b")
EVENT_TITLE_RE = re.compile(
    r"^(RBO|Met Opera|NT Live|Exhibition on Screen|André Rieu)|Evening of|Beat Club|Story Behind", re.I)
CERTS = {"U", "PG", "12", "12A", "15", "18"}


class ParseError(Exception):
    pass


def parse_date(text, today):
    t = " ".join(text.split())
    if t.lower() == "today":
        return today
    if t.lower() == "tomorrow":
        return today + dt.timedelta(days=1)
    m = DATE_RE.match(t)
    if not m:
        return None
    day, month = int(m[1]), MONTHS.index(m[2].lower()) + 1
    if m[3]:
        return dt.date(int(m[3]), month, day)
    d = dt.date(today.year, month, day)
    return d.replace(year=today.year + 1) if (today - d).days > 60 else d


def parse_showtimes(soup, today):
    """Each date is a tab button (data-target=N); its times are in the box id=panelN."""
    shows, found = {}, 0
    for tab in soup.select("#scheduleTabs .tab"):
        label = tab.get_text(" ", strip=True)
        date = parse_date(label, today)
        panel = soup.find(id=f"panel{tab.get('data-target')}")
        if date is None or panel is None:
            raise ParseError(f"can't read the date tab {label!r}")
        for link in panel.find_all("a", href=re.compile("perfCode=")):
            m = TIME_RE.search(link.get_text(" "))
            if not m:
                raise ParseError(f"can't read a showtime under {label!r}")
            shows.setdefault(date, set()).add(f"{int(m[1]):02d}:{m[2]}")
            found += 1
    if found != len(soup.find_all("a", href=re.compile("perfCode="))):
        raise ParseError("some showtimes are not under a date tab")
    return {d: sorted(t) for d, t in shows.items()}


def parse_event(html, url, today):
    soup = BeautifulSoup(html, "html.parser")
    og = soup.find("meta", property="og:title")
    heading = soup.find("h1") or soup.find("h2")
    title = (heading.get_text(" ", strip=True) if heading else "") or (og or {}).get("content", "")
    title = re.split(r"\s+\|\s+", title)[0].strip()
    if not title:
        raise ParseError(f"no title on {url}")
    text = soup.get_text(" ", strip=True)
    cert = ""
    for img in soup.find_all("img", src=re.compile(r"/ratings/UK/", re.I)):
        m = re.search(r"/UK/(U|PG|12A|12|15|18)(?:lrg|sml)?\.", img["src"], re.I)
        if m:
            cert = m[1].upper()
            break
    runtime = re.search(r"(\d{2,3})\s*min", text)
    desc = soup.find("meta", property="og:description") or soup.find("meta", attrs={"name": "description"})
    poster = soup.find("img", src=re.compile(r"customFilmImages|filmimages", re.I))
    synopsis = desc.get("content", "").strip() if desc else ""
    if len(synopsis) < 60:  # the page body has the full text
        paragraphs = [p.get_text(" ", strip=True) for p in soup.select("p.text-gray-500")]
        synopsis = max(paragraphs, key=len, default=synopsis)
    return {
        "title": title,
        "url": url,
        "cert": cert,
        "runtime": int(runtime[1]) if runtime else None,
        "station_synopsis": synopsis,
        "poster": urljoin(url, poster["src"]) if poster else "",
        "is_event": bool(EVENT_TITLE_RE.search(title)) or cert not in CERTS,
        "shows": parse_showtimes(soup, today),
    }


def event_ids(html):
    return list(dict.fromkeys(re.findall(r"/event/(\d+)", html)))
