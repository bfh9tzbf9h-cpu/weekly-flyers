"""Official title logos from TMDB. Needs the TMDB_API_KEY secret; without it titles print as text."""
import base64
import datetime as dt
import re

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
    same = [r for r in results if slug(r.get("title", "")) == slug(title)]

    def age(r):
        try:
            return abs((today - dt.date.fromisoformat(r.get("release_date", ""))).days)
        except ValueError:
            return 10**6

    return min(same, key=age, default=None)


def pick_logo(logos):
    english = [x for x in logos if x.get("iso_639_1") == "en"] or [x for x in logos if not x.get("iso_639_1")]
    return max(english, key=lambda x: (x.get("vote_average", 0), x.get("width", 0)), default=None)


def title_logo(request, key, title, today, film_id=None):
    """(logo as a data URI, release date). Either is "" if TMDB doesn't have it."""
    def get(url, **params):
        r = request.get(url, params=params or None, timeout=30000)
        if not r.ok:
            raise RuntimeError(f"TMDB returned {r.status}")
        return r

    released = ""
    if not film_id:
        query = clean(title)
        results = get(f"{API}/search/movie", api_key=key, query=query).json()["results"]
        film = pick_film(results, query, today)
        if not film:
            return "", ""
        film_id, released = film["id"], film.get("release_date", "")
    logos = get(f"{API}/movie/{film_id}/images", api_key=key, include_image_language="en,null").json()["logos"]
    logo = pick_logo(logos)
    if not logo:
        return "", released
    path = re.sub(r"\.svg$", ".png", logo["file_path"])
    return "data:image/png;base64," + base64.b64encode(get(IMG + path).body()).decode(), released
