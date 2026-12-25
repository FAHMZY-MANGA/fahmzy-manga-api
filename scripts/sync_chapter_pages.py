import json, re, time, urllib.request
from pathlib import Path

BASES = ["https://api.shngm.io/v1", "https://api.shinigami.io/v1"]
TEST_MID = "3ce6f8ce-b3fe-4bbe-aedf-f9c0811798bf"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json",
    "Origin": "https://shinigami.asia",
    "Referer": "https://shinigami.asia/",
}

def fetch_json(path):
    for base in BASES:
        try:
            req = urllib.request.Request(base + path, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=20) as r:
                if r.status == 200:
                    return json.loads(r.read().decode("utf-8"))
        except Exception:
            continue
    return None

def is_uuid(v):
    return bool(re.match(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", str(v or "").strip(), re.I))

def extract_pages(det_json):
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

# 1. Cek apakah API hidup dulu
if not fetch_json(f"/chapter/{TEST_MID}/list?page=1&page_size=1"):
    print("[WAIT] API Shinigami masih down / 502. Skip run ini.")
    raise SystemExit(0)

print("[OK] API ONLINE! Mulai cache URL halaman chapter...")
MAX_CHAPTERS_PER_RUN = 400
fetched = 0
saved_comics = 0

for base_name in ("komik", "Komik1", "komik2"):
    base_dir = Path("api") / base_name
    if not base_dir.exists():
        continue
    for folder in sorted([p for p in base_dir.iterdir() if p.is_dir()]):
        if fetched >= MAX_CHAPTERS_PER_RUN:
            break
        info_path = folder / "kode" / "info.json"
        if not info_path.exists():
            continue
        try:
            info = json.loads(info_path.read_text(encoding="utf-8"))
        except Exception:
            continue
        chapters = info.get("chapters") if isinstance(info.get("chapters"), list) else []
        if not chapters:
            continue

        cache_path = folder / "kode" / "pages_cache.json"
        cache = {}
        if cache_path.exists():
            try:
                cache = json.loads(cache_path.read_text(encoding="utf-8"))
            except Exception:
                cache = {}

        changed = False
        for c in chapters:
            if fetched >= MAX_CHAPTERS_PER_RUN:
                break
            cid = str(c.get("chapter_id") or "").strip()
            if not is_uuid(cid) or (cid in cache and len(cache[cid]) > 0):
                continue
            det = fetch_json(f"/chapter/detail/{cid}")
            if det:
                pages = extract_pages(det)
                if pages:
                    cache[cid] = pages
                    c["total_pages"] = len(pages)
                    changed = True
            fetched += 1
            time.sleep(0.25)

        if changed:
            cache_path.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
            info_path.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
            saved_comics += 1
            print(f"[CACHE] {base_name}/{folder.name} ({len(cache)} chapter cached)")

print(f"SELESAI! Total chapter di-cache run ini: {fetched}, komik diupdate: {saved_comics}")
