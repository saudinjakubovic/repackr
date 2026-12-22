import re
import requests
from core.genres import detect_genres

BASE = "https://fitgirl-repacks.site"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"


def fetch_catalog(page: int = 1, per_page: int = 20) -> list:
    r = requests.get(
        f"{BASE}/wp-json/wp/v2/posts",
        params={
            "page": page,
            "per_page": per_page,
            "_embed": 1,
            "_fields": "id,title,content,excerpt,_embedded",
        },
        headers={"User-Agent": UA},
        timeout=30,
    )
    r.raise_for_status()
    return [_normalize(p) for p in r.json()]


def _normalize(post: dict) -> dict:
    title = post["title"]["rendered"]
    title = re.sub(r"&#(\d+);", lambda m: chr(int(m.group(1))), title)

    cover = ""
    emb = post.get("_embedded") or {}
    media = emb.get("wp:featuredmedia") or []
    if media and isinstance(media, list):
        cover = media[0].get("source_url", "")

    html = post["content"]["rendered"]
    magnets = re.findall(r"magnet:\?xt=urn:btih:[a-fA-F0-9]+[^\"\'<\s]*", html)
    ff = re.findall(r"https?://fuckingfast\.co/[^\s\"\'<]+", html)

    m = re.search(r"(\d+(?:\.\d+)?)\s*GB", html, re.I)
    size_gb = float(m.group(1)) if m else 0

    downloads = []
    for murl in magnets:
        downloads.append({"type": "magnet", "url": murl, "label": "Magnet"})
    for u in ff:
        downloads.append({"type": "http", "url": u, "label": "FuckingFast",
                          "needs_resolver": True})

    desc = re.sub(r"<[^>]+>", "", post.get("excerpt", {}).get("rendered", "")).strip()
    genres = detect_genres(title, desc)

    return {
        "id": f"fitgirl:{post['id']}",
        "source": "fitgirl",
        "title": title,
        "cover": cover,
        "description": desc[:300],
        "size": int(size_gb * 1024**3),
        "downloads": downloads,
        "install": {"archive": None, "exe": "setup.exe", "pre_installed": False},
        "genres": genres,
    }
