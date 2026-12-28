"""Descriptions from Picturehouse."""
import re
import unicodedata

from bs4 import BeautifulSoup

PH = "https://www.picturehouses.com"


def slug(title):
    t = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def picturehouse_index(get_html):
    """slug -> film page URL, from the listing pages."""
    index = {}
    for page in ("/whats-on", "/coming-soon", "/"):
        try:
            html = get_html(PH + page)
        except Exception as e:
            print(f"  warning: Picturehouse {page}: {e}")
            continue
        for path, name in re.findall(r"(/movie-details/\d+/[A-Z0-9]+/([a-z0-9-]+))", html):
            index.setdefault(name, PH + path)
    return index


def picturehouse_details(html):
    soup = BeautifulSoup(html, "html.parser")
    # Prefer the full paragraph; the meta description is often cut short
    meta = soup.find("meta", property="og:description")
    short = meta.get("content", "").strip() if meta else ""
    full = short
    if short:
        start = " ".join(short.split())[:40]
        for tag in soup.find_all(["p", "div"]):
            t = " ".join(tag.get_text(" ", strip=True).split())
            if t.startswith(start) and len(full) < len(t) < 1500:
                full = t
    text = soup.get_text("\n", strip=True)
    cast = re.search(r"(?:Starring|Cast)\s*:?\s*\n?:?\s*([^\n]+)", text)
    return {"synopsis": full, "cast": cast[1].strip(" :,") if cast else ""}
