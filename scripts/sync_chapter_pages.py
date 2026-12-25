import html
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

try:
    from curl_cffi import requests as creq
except Exception:
    creq = None

BASES = ["https://api.shinigami.io/v1", "https://api.shngm.io/v1"]
TEST_MID = "3ce6f8ce-b3fe-4bbe-aedf-f9c0811798bf"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json",
    "Origin": "https://shinigami.asia",
    "Referer": "https://shinigami.asia/",
}

MAX_SHINI_PER_RUN = 250
MAX_KN_PER_RUN = 200

def fetch_json(path):
    for base in BASES:
        try:
            if creq:
                r = creq.get(base + path, headers=HEADERS, impersonate="chrome120", timeout=20)
                if r.status_code == 200:
                    return r.json()
            else:
                req = urllib.request.Request(base + path, headers=HEADERS)
                with urllib.request.urlopen(req, timeout=20) as r:
                    if r.status == 200:
                        return json.loads(r.read().decode("utf-8"))
        except Exception:
            continue
    return None

def fetch_html(url):
    try:
        if creq:
            r = creq.get(url, impersonate="chrome120", timeout=20)
            return r.text if r.status_code == 200 else ""
        req = urllib.request.Request(url, headers={"User-Agent": HEADERS["User-Agent"]})
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.read().decode("utf-8", "replace") if r.status == 200 else ""
    except Exception:
        return ""

def is_uuid(v):
    return bool(re.match(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", str(v or "").strip(), re.I))

def extract_shini_pages(det_json):
    d = (det_json or {}).get("data") or det_json or {}
    ch = d.get("chapter") or {}
    base_url = str(d.get("base_url") or d.get("base_url_low") or "").rstrip("/")
    path = str(ch.get("path") or "").strip("/")
    data_list = ch.get("data") or d.get("images") or []
    pages = []
    for item in data_list:
        s = str(item or "").strip()
        if not s:
            continue
        if s.startswith("http"):
            pages.append(s)
        elif base_url:
            prefix = f"{base_url}/{path}/" if path else f"{base_url}/"
            pages.append(prefix + s.lstrip("/"))
    return pages

def extract_kn_pages(html_text):
    m = re.search(r"ts_reader\.run\((\{.*?\})\)\s*;", html_text, re.S)
    if m:
        try:
            obj = json.loads(m.group(1))
            best = []
            for src in (obj.get("sources") or []):
                imgs = [str(u).strip() for u in (src.get("images") or []) if str(u).strip().startswith("http")]
                if len(imgs) > len(best):
                    best = imgs
            if best:
                return best
        except Exception:
            pass
    m_area = re.search(r'id="readerarea"[^>]*>(.*?)</div>', html_text, re.S | re.I)
    if m_area:
        imgs = re.findall(r'<img[^>]+(?:data-src|data-lazy-src|src)="([^"]+)"', m_area.group(1), re.I)
        imgs = [u.strip() for u in imgs if u.strip().startswith("http")]
        if imgs:
            return imgs
    return []

def extract_kn_cover(html_text):
    for pat in (
        r'<img[^>]+class="[^"]*wp-post-image[^"]*"[^>]+(?:data-src|data-lazy-src|src)="([^"]+)"',
        r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"',
        r'<meta[^>]+name="twitter:image"[^>]+content="([^"]+)"',
    ):
        m = re.search(pat, html_text, re.I)
        if m and m.group(1).strip().startswith("http"):
            return html.unescape(m.group(1).strip())
    return ""

def order_priority(chapters):
    """Prioritaskan chapter awal & terbaru agar pembaca langsung dapat halaman."""
    if len(chapters) <= 8:
        return chapters
    picked = chapters[:3] + list(reversed(chapters[-5:]))
    seen = set(id(x) for x in picked)
    return picked + [c for c in chapters if id(c) not in seen]

shini_online = bool(fetch_json(f"/chapter/{TEST_MID}/list?limit=12&sort_by=chapter_number&sort_order=desc"))
print(f"[STATUS] Shinigami API: {'ONLINE' if shini_online else 'OFFLINE'} | curl_cffi: {creq is not None}")

shini_fetched = 0
kn_fetched = 0
saved_comics = 0
cover_fixed = 0

def discover_comic_buckets(api_root=Path("api")):
    if not api_root.exists():
        return ["komik", "Komik1", "komik2"]
    found = [
        p.name for p in api_root.iterdir()
        if p.is_dir() and re.match(r"^komik\d*$", p.name, re.I)
    ]
    def _key(n):
        m = re.match(r"^komik(\d*)$", n, re.I)
        return (int(m.group(1)) if (m and m.group(1)) else 0, n.lower())
    return sorted(found, key=_key) if found else ["komik", "Komik1", "komik2"]

for base_name in discover_comic_buckets(Path("api")):
    base_dir = Path("api") / base_name
    if not base_dir.exists():
        continue
    for folder in sorted([p for p in base_dir.iterdir() if p.is_dir()]):
        if shini_fetched >= MAX_SHINI_PER_RUN and kn_fetched >= MAX_KN_PER_RUN:
            break
        kdir = folder / "kode" if (folder / "kode" / "info.json").exists() else (folder / "Kode" if (folder / "Kode" / "info.json").exists() else None)
        if not kdir:
            continue
        info_path = kdir / "info.json"
        try:
            info = json.loads(info_path.read_text(encoding="utf-8"))
        except Exception:
            continue
        chapters = info.get("chapters") if isinstance(info.get("chapters"), list) else []
        if not chapters:
            continue

        cache_path = kdir / "pages_cache.json"
        cache = {}
        if cache_path.exists():
            try:
                loaded = json.loads(cache_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    cache = loaded
            except Exception:
                cache = {}

        changed_cache = False
        changed_info = False

        # Backfill cover KomikNesia bila kosong
        src_url = str(info.get("source_url") or "").strip()
        if not str(info.get("cover") or "").startswith("http") and src_url.startswith("https://komiknesia") and kn_fetched < MAX_KN_PER_RUN:
            h = fetch_html(src_url)
            if h:
                cov = extract_kn_cover(h)
                if cov:
                    info["cover"] = cov
                    changed_info = True
                    cover_fixed += 1
            kn_fetched += 1

        for c in order_priority(chapters):
            if not isinstance(c, dict):
                continue
            if isinstance(c.get("pages"), list) and len(c["pages"]) > 0:
                continue
            cid = str(c.get("chapter_id") or "").strip()
            curl = str(c.get("chapter_url") or (cid if cid.startswith("http") else "")).strip()

            # 1) Shinigami UUID
            if shini_online and is_uuid(cid) and shini_fetched < MAX_SHINI_PER_RUN:
                if cid in cache and len(cache[cid]) > 0:
                    continue
                det = fetch_json(f"/chapter/detail/{cid}")
                if det:
                    pages = extract_shini_pages(det)
                    if pages:
                        cache[cid] = pages
                        c["total_pages"] = len(pages)
                        changed_cache = True
                        changed_info = True
                shini_fetched += 1
                time.sleep(0.2)
            # 2) KomikNesia URL (ts_reader.run)
            elif curl.startswith("https://komiknesia") and kn_fetched < MAX_KN_PER_RUN:
                key = cid or curl
                if key in cache and len(cache[key]) > 0:
                    continue
                h = fetch_html(curl)
                if h:
                    pages = extract_kn_pages(h)
                    if pages:
                        cache[key] = pages
                        c["total_pages"] = len(pages)
                        changed_cache = True
                        changed_info = True
                kn_fetched += 1
                time.sleep(0.25)

        if changed_cache:
            cache_path.write_text(json.dumps(cache, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        if changed_info:
            info_path.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
        if changed_cache or changed_info:
            saved_comics += 1
            print(f"[CACHE] {base_name}/{folder.name} ({len(cache)} ch cached)")

print(f"SELESAI! Shini={shini_fetched}, KN={kn_fetched}, cover_fixed={cover_fixed}, komik_updated={saved_comics}")
