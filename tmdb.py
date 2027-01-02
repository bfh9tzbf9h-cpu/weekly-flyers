"""Official title logos from TMDB. Needs the TMDB_API_KEY secret; without it titles print as text."""
import base64
import datetime as dt
import re
from pathlib import Path

from sources import slug

API = "https://api.themoviedb.org/3"
IMG = "https://image.tmdb.org/t/p/w500"


def clean(title):
    """Drop what a cinema adds to a title, such as (3D) or - Subtitled."""
    t = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", title)
    t = re.sub(r"\s*[-:]?\s*\b(subtitled|[23]D|4K|35mm|70mm|re-?release)\b.*$", "", t, flags=re.I)
    return t.strip()


def pick_film(results, title, today):
    """Only an exact title match: no logo is better than another film's logo."""
    same = [r for r in results if slug(title) in (slug(r.get("title", "")), slug(r.get("original_title", "")))]

    def age(r):
        try:
            return abs((today - dt.date.fromisoformat(r.get("release_date", ""))).days)
        except ValueError:
            return 10**6

    return min(same, key=age, default=None)


def logo_language(film, title):
    """A film listed under its original title gets its original logo, never a translated one."""
    if slug(film.get("original_title", "")) == slug(title):
        return film.get("original_language") or "en"
    return "en"


def pick_logo(logos, language="en"):
    chosen = ([x for x in logos if x.get("iso_639_1") == language]
              or [x for x in logos if not x.get("iso_639_1")])
    return max(chosen, key=lambda x: (x.get("vote_average", 0), x.get("width", 0)), default=None)


# our own copies of series logos, used before anything TMDB has: logos/<name>.png
OWN = ((r"met opera", "met-opera"), (r"rbo\b", "royal-ballet-opera"), (r"exhibition on screen", "exhibition-on-screen"))


def own_logo(title):
    for pattern, name in OWN:
        file = Path(__file__).parent / "logos" / f"{name}.png"
        if re.match(pattern, title, re.I) and file.exists():
            return "data:image/png;base64," + base64.b64encode(file.read_bytes()).decode()
    return ""


# live event series: how the cinema's title starts -> names TMDB may file the company under
SERIES = (
    (r"met opera", ("The Metropolitan Opera", "Metropolitan Opera", "Met Opera")),
    (r"rbo\b", ("Royal Ballet and Opera", "Royal Opera House")),
    (r"nt live", ("National Theatre Live", "National Theatre")),
    (r"exhibition on screen", ("Exhibition on Screen",)),
)


def getter(request):
    def get(url, **params):
        for attempt in (1, 2):
            try:
                r = request.get(url, params=params or None, timeout=30000)
                if r.ok:
                    return r
                raise RuntimeError(f"TMDB returned {r.status}")
            except Exception:
                if attempt == 2:
                    raise
    return get


def image(get, path):
    path = re.sub(r"\.svg$", ".png", path)
    return "data:image/png;base64," + base64.b64encode(get(IMG + path).body()).decode()


def event_logo(request, key, title, today):
    """(logo, is it only the series logo). The show's own logo first, then the series', else ("", False)."""
    plain = re.sub(r"\s*\b\d\d/\d\d\b", "", title)  # the season: "Met Opera 26/27: Tosca"
    tries = [title, plain, plain.replace("&", "and")]
    if re.match("met opera", plain, re.I):
        tries.append("The Metropolitan Opera" + plain[len("Met Opera"):])
    for name in dict.fromkeys(tries):
        logo = title_logo(request, key, name, today)[0]
        if logo:
            return logo, False
    if own_logo(title):
        return own_logo(title), True
    get = getter(request)
    for pattern, names in SERIES:
        if re.match(pattern, title, re.I):
            for name in names:
                for c in get(f"{API}/search/company", api_key=key, query=name).json()["results"]:
                    if slug(c.get("name", "")) == slug(name) and c.get("logo_path"):
                        return image(get, c["logo_path"]), True
    return "", False


def title_logo(request, key, title, today, film_id=None):
    """(logo as a data URI, release date). Either is "" if TMDB doesn't have it."""
    get = getter(request)
    query = clean(title)
    if film_id:
        film = get(f"{API}/movie/{film_id}", api_key=key).json()
    else:
        results = get(f"{API}/search/movie", api_key=key, query=query).json()["results"]
        film = pick_film(results, query, today)
        if not film:
            return "", ""
    released = film.get("release_date", "")
    language = logo_language(film, query)
    logos = get(f"{API}/movie/{film['id']}/images", api_key=key,
                include_image_language=f"{language},null").json()["logos"]
    logo = pick_logo(logos, language)
    if not logo:
        return "", released
    return image(get, logo["file_path"]), released
