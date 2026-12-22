import re
import requests

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"


def resolve(url: str) -> dict:
    low = url.lower()
    if "pixeldrain" in low:
        return _pixeldrain(url)
    if "gofile" in low:
        return _gofile(url)
    if "buzzheavier" in low:
        return _buzzheavier(url)
    if "fuckingfast" in low:
        return _fuckingfast(url)
    return {"url": url, "resolved": False}


def _pixeldrain(url: str) -> dict:
    fid = url.rstrip("/").split("/")[-1]
    return {"url": f"https://pixeldrain.com/api/file/{fid}?download",
            "resolved": True}


def _gofile(url: str) -> dict:
    fid = url.rstrip("/").split("/")[-1]
    try:
        r = requests.get("https://api.gofile.io/accounts", timeout=15)
        token = r.json()["data"]["token"]
        r2 = requests.get(
            f"https://api.gofile.io/contents/{fid}",
            params={"wt": "4fd6sg89d7s6"},
            headers={"Authorization": f"Bearer {token}"},
            timeout=15,
        )
        data = r2.json().get("data", {})
        children = data.get("children", {})
        for _, child in children.items():
            link = child.get("link")
            if link:
                return {"url": link, "resolved": True}
    except Exception as e:
        print("gofile resolve error:", e)
    return {"url": url, "resolved": False}


def _buzzheavier(url: str) -> dict:
    try:
        fid = url.rstrip("/").split("/")[-1]
        r = requests.get(
            f"https://buzzheavier.com/{fid}",
            headers={"User-Agent": UA, "Referer": "https://buzzheavier.com/"},
            timeout=15,
        )
        m = re.search(r"https?://[^\"\']+\.buzzheavier\.com/[^\"\']+", r.text)
        if m:
            return {"url": m.group(0), "resolved": True}
    except Exception as e:
        print("buzzheavier resolve error:", e)
    return {"url": url, "resolved": False}


def _fuckingfast(url: str) -> dict:
    return {"url": url, "resolved": False}
