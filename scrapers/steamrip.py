import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from core.genres import detect_genres

BASE = "https://steamrip.com"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
HOSTS = ("pixeldrain", "gofile", "buzzheavier", "megadb", "fuckingfast",
         "datanodes", "1fichier")


def fetch_catalog(page: int = 1, max_detail: int = 15) -> list:
    url = BASE if page == 1 else f"{BASE}/page/{page}/"
    r = requests.get(url, headers={"User-Agent": UA}, timeout=30)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "lxml")

    items = []
    for a in soup.select("article a, h2 a, .entry-title a"):
        href = a.get("href")
        title = a.get_text(strip=True)
        if href and title:
            items.append({"link": urljoin(BASE, href), "title": title})

    seen = set()
    uniq = []
    for it in items:
        if it["link"] not in seen:
            seen.add(it["link"])
            uniq.append(it)

    out = []
    for it in uniq[:max_detail]:
        try:
            out.append(_detail(it))
        except Exception as e:
            print("steamrip detail failed:", it["link"], e)
    return out


def _detail(item: dict) -> dict:
    r = requests.get(item["link"], headers={"User-Agent": UA}, timeout=30)
    soup = BeautifulSoup(r.text, "lxml")

    cover = ""
    og = soup.find("meta", property="og:image")
    if og:
        cover = og.get("content", "")

    mirrors = []
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if any(h in href.lower() for h in HOSTS):
            mirrors.append(href)

    body = soup.get_text(" ", strip=True)
    m = re.search(r"(\d+(?:\.\d+)?)\s*GB", body, re.I)
    size_gb = float(m.group(1)) if m else 0

    slug = item["link"].rstrip("/").split("/")[-1]
    downloads = [
        {"type": "http", "url": u, "label": _host_label(u), "needs_resolver": True}
        for u in dict.fromkeys(mirrors)
    ]

    desc = ""
    meta_desc = soup.find("meta", attrs={"name": "description"})
    if meta_desc:
        desc = meta_desc.get("content", "")

    genres = detect_genres(item["title"], desc)

    return {
        "id": f"steamrip:{slug}",
        "source": "steamrip",
        "title": item["title"],
        "cover": cover,
        "description": desc[:300],
        "size": int(size_gb * 1024**3),
        "downloads": downloads,
        "install": {"archive": None, "exe": None, "pre_installed": True},
        "genres": genres,
    }


def _host_label(url: str) -> str:
    low = url.lower()
    for h in HOSTS:
        if h in low:
            return h.capitalize()
    return "Direct"
