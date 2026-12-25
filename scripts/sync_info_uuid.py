import json, re, time, urllib.request
from pathlib import Path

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


BASES = ["https://api.shinigami.io/v1", "https://api.shngm.io/v1"]
TEST_MID = "3ce6f8ce-b3fe-4bbe-aedf-f9c0811798bf"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json",
    "Origin": "https://shinigami.asia",
    "Referer": "https://shinigami.asia/",
}

def fetch_json(path):
    for base in BASES:
        for _ in range(2):
            try:
                req = urllib.request.Request(base + path, headers=HEADERS)
                with urllib.request.urlopen(req, timeout=20) as r:
                    if r.status == 200:
                        return json.loads(r.read().decode("utf-8"))
            except Exception:
                time.sleep(1.0)
    return None

def get_all_chapters(manga_id):
    all_ch = []
    seen_ids = set()
    page = 1
    while page <= 150:
        res = fetch_json(f"/chapter/{manga_id}/list?page={page}&page_size=100&sort_by=chapter_number&sort_order=asc")
        if not res:
            break
        data = res.get("data") or []
        if not data:
            break
        added = 0
        for item in data:
            cid = str(item.get("chapter_id") or item.get("id") or "").strip()
            if cid and cid not in seen_ids:
                seen_ids.add(cid)
                all_ch.append(item)
                added += 1
        meta = res.get("meta") or {}
        total_page = meta.get("total_page") or meta.get("last_page")
        if total_page and page >= int(total_page):
            break
        if added == 0:
            break
        page += 1
        time.sleep(0.15)
    return all_ch

def is_uuid(v):
    return bool(re.match(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", str(v or "").strip(), re.I))

def ch_num(v):
    m = re.search(r"(\d+(?:\.\d+)?)", str(v or ""))
    return float(m.group(1)) if m else 999999

if not fetch_json(f"/chapter/{TEST_MID}/list?page=1&page_size=1"):
    print("[WAIT] API Shinigami masih down / 502. Skip run ini.")
    raise SystemExit(0)

print("[OK] API ONLINE! Mengecek dan melengkapi info.json (tanpa duplikat)...")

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
for base_name in discover_comic_buckets(Path("api")):
    base_dir = Path("api") / base_name
    if not base_dir.exists():
        continue
    for folder in sorted([p for p in base_dir.iterdir() if p.is_dir()]):
        name = folder.name
        kode_lower = folder / "kode" / "info.json"
        kode_upper = folder / "Kode" / "info.json"

        # Pakai folder yang sudah ada; jangan bikin duplikat Kode vs kode
        if kode_upper.exists():
            info_path = kode_upper
        elif kode_lower.exists():
            info_path = kode_lower
        else:
            info_path = kode_lower

        info = {}
        if info_path.exists():
            try:
                info = json.loads(info_path.read_text(encoding="utf-8"))
            except Exception:
                info = {}

        idx_item = idx_map.get(name.lower(), {})
        if not info.get("manga_id") and idx_item.get("manga_id"):
            info["manga_id"] = idx_item["manga_id"]
        if not info.get("title"):
            info["title"] = idx_item.get("title") or name
        if not info.get("folder"):
            info["folder"] = name

        manga_id = str(info.get("manga_id") or "").strip()
        old_chs = info.get("chapters") if isinstance(info.get("chapters"), list) else []
        shini_chs = get_all_chapters(manga_id) if is_uuid(manga_id) else []
        if not shini_chs:
            continue

        # Merge: pertahankan chapter yang sudah ada, hanya tambahkan yang belum ada
        existing_cids = {str(c.get("chapter_id") or "").strip() for c in old_chs if c.get("chapter_id")}
        existing_nums = {ch_num(c.get("chapter_number")) for c in old_chs}
        merged_chs = list(old_chs)
        added_count = 0

        for c in shini_chs:
            cid = str(c.get("chapter_id") or c.get("id") or "").strip()
            num = c.get("chapter_number")
            if num is None or not cid:
                continue
            num_val = int(num) if float(num).is_integer() else float(num)
            if cid in existing_cids or ch_num(num_val) in existing_nums:
                continue
            merged_chs.append({
                "chapter_id": cid,
                "chapter_number": num_val,
                "label": f"Chapter {num_val}",
                "folder": "cp" + str(num_val).replace(".", "_"),
                "total_pages": 0,
            })
            existing_cids.add(cid)
            existing_nums.add(ch_num(num_val))
            added_count += 1

        # Kalau sudah lengkap (tidak ada chapter baru) dan file sudah ada -> skip
        if added_count == 0 and info_path.exists():
            continue

        merged_chs.sort(key=lambda x: ch_num(x["chapter_number"]))
        info["chapters"] = merged_chs
        info["total_chapters"] = len(merged_chs)
        info_path.parent.mkdir(parents=True, exist_ok=True)
        info_path.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
        updated_total += 1
        print(f"[{base_name}] UPDATE {info_path.relative_to(folder.parent)}: +{added_count} ch (total {len(merged_chs)})")

print(f"SELESAI! Total info.json diperbarui: {updated_total}")
