import json, os, re, time, urllib.request
from pathlib import Path

SHINI_API = "https://api.shngm.io/v1"
TEST_MID = "3ce6f8ce-b3fe-4bbe-aedf-f9c0811798bf"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json",
    "Origin": "https://shinigami.asia",
    "Referer": "https://shinigami.asia/",
}

def check_alive():
    url = f"{SHINI_API}/chapter/{TEST_MID}/list?page=1&page_size=1"
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=15) as r:
            txt = r.read().decode("utf-8", errors="ignore")
            return r.status == 200 and '"data"' in txt
    except Exception:
        return False

def get_shini_chapters(manga_id):
    all_ch = []
    page = 1
    while True:
        url = f"{SHINI_API}/chapter/{manga_id}/list?page={page}&page_size=100&sort_by=chapter_number&sort_order=asc"
        res = None
        for _ in range(3):
            try:
                req = urllib.request.Request(url, headers=HEADERS)
                with urllib.request.urlopen(req, timeout=20) as r:
                    res = json.loads(r.read().decode("utf-8"))
                    break
            except Exception:
                time.sleep(1.5)
        if not res:
            break
        data = res.get("data") or []
        if not data:
            break
        all_ch.extend(data)
        if len(data) < 100:
            break
        page += 1
        time.sleep(0.25)
    return all_ch

def is_uuid(v):
    return bool(re.match(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", str(v or "").strip(), re.I))

def ch_num(v):
    m = re.search(r"(\d+(?:\.\d+)?)", str(v or ""))
    return float(m.group(1)) if m else 999999

if not check_alive():
    print("[WAIT] api.shngm.io masih down / 502. Skip run ini.")
    raise SystemExit(0)

print("[OK] api.shngm.io ONLINE! Memulai full sync kode/info.json...")

idx_map = {}
idx_path = Path("api/index.json")
if idx_path.exists():
    raw_idx = json.loads(idx_path.read_text(encoding="utf-8"))
    items = raw_idx if isinstance(raw_idx, list) else raw_idx.get("items", raw_idx.get("komik", []))
    for x in items:
        k = (x.get("folder") or x.get("title") or "").strip().lower()
        if k:
            idx_map[k] = x

updated_total = 0
for base_name in ("komik", "Komik1"):
    base_dir = Path("api") / base_name
    if not base_dir.exists():
        continue
    folders = sorted([p for p in base_dir.iterdir() if p.is_dir()])
    for i, folder in enumerate(folders, 1):
        name = folder.name
        kode_dir = folder / "kode"
        upper_info = folder / "Kode" / "info.json"
        info_path = kode_dir / "info.json"

        info = {}
        if info_path.exists():
            try: info = json.loads(info_path.read_text(encoding="utf-8"))
            except Exception: info = {}
        elif upper_info.exists():
            try: info = json.loads(upper_info.read_text(encoding="utf-8"))
            except Exception: info = {}

        idx_item = idx_map.get(name.lower(), {})
        if not info.get("manga_id") and idx_item.get("manga_id"):
            info["manga_id"] = idx_item["manga_id"]
        if not info.get("title"):
            info["title"] = idx_item.get("title") or name
        if not info.get("folder"):
            info["folder"] = name

        manga_id = str(info.get("manga_id") or "").strip()
        old_chs = info.get("chapters") if isinstance(info.get("chapters"), list) else []
        shini_chs = get_shini_chapters(manga_id) if is_uuid(manga_id) else []

        if not shini_chs:
            continue

        new_chs, seen = [], set()
        for c in shini_chs:
            cid = str(c.get("chapter_id") or c.get("id") or "").strip()
            num = c.get("chapter_number")
            if num is None or not cid or cid in seen:
                continue
            seen.add(cid)
            num_val = int(num) if float(num).is_integer() else float(num)
            new_chs.append({
                "chapter_id": cid,
                "chapter_number": num_val,
                "label": f"Chapter {num_val}",
                "folder": "cp" + str(num_val).replace(".", "_"),
                "total_pages": 0,
            })

        new_chs.sort(key=lambda x: ch_num(x["chapter_number"]))
        if len(new_chs) != len(old_chs) or not info_path.exists():
            info["chapters"] = new_chs
            info["total_chapters"] = len(new_chs)
            kode_dir.mkdir(parents=True, exist_ok=True)
            info_path.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
            updated_total += 1
            print(f"[{base_name}] UPDATE {name}: {len(old_chs)} -> {len(new_chs)} ch")

print(f"SELESAI! Total info.json diperbarui: {updated_total}")
