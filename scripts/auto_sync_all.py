import base64
import html
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from curl_cffi import requests as cffi_requests

TOKEN = os.environ.get("GH_TOKEN", "").strip()
OWNER = "FAHMZY-MANGA"
REPO = "fahmzy-manga-api"
BRANCH = "main"
BUCKETS = ("komik", "Komik1", "komik2")
MAX_PER_BUCKET = int(os.environ.get("MAX_PER_BUCKET", "1000"))
NEW_BUCKET = "komik"
BUCKET_RANK = {"komik": 0, "Komik1": 1, "komik2": 2}
ACTIVE_BUCKETS = list(BUCKETS)

def bucket_order_key(name):
    m = re.match(r"^komik(\d*)$", str(name or ""), re.I)
    if not m:
        return (1, 999999, str(name).lower())
    return (0, int(m.group(1)) if m.group(1) else 0, str(name).lower())

def bucket_rank(name):
    m = re.match(r"^komik(\d*)$", str(name or ""), re.I)
    if not m:
        return 9999
    return int(m.group(1)) if m.group(1) else 0

def discover_buckets_from_tree(api_tree):
    found = [
        x["path"] for x in (api_tree or {}).get("tree", [])
        if x.get("type") == "tree" and re.match(r"^komik\d*$", x.get("path", ""), re.I)
    ]
    return sorted(found, key=bucket_order_key) if found else list(BUCKETS)

def pick_target_bucket(bucket_counts, limit=MAX_PER_BUCKET):
    existing = sorted(
        [b for b in bucket_counts if re.match(r"^komik\d*$", str(b), re.I)],
        key=bucket_order_key,
    )
    for b in existing:
        if int(bucket_counts.get(b, 0)) < limit:
            return b
    nums = [int(m.group(1)) if m.group(1) else 0 for b in existing if (m := re.match(r"^komik(\d*)$", str(b), re.I))]
    return f"komik{max(nums + [2]) + 1}"
SYNC_ALL = os.environ.get("SYNC_ALL", "0") == "1"
MAX_NEW_PER_RUN = int(os.environ.get("MAX_NEW_PER_RUN", "12"))
MAX_REPAIR_PER_RUN = int(os.environ.get("MAX_REPAIR_PER_RUN", "35"))
MAX_BACKLOG_PER_RUN = int(os.environ.get("MAX_BACKLOG_PER_RUN", "180"))
SLOTS = 12  # cron tiap 2 jam -> seluruh katalog tercek minimal 1x per 24 jam

BASES = [
    "https://api.shinigami.io/v1",
    "https://api.shngm.io/v1",
    "https://api-dev.shinigami.io/v1",
]
HEADER_SETS = [
    {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json",
        "Origin": "https://shinigami.asia",
        "Referer": "https://shinigami.asia/",
    },
    {
        "User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/120.0.0.0 Mobile Safari/537.36",
        "Accept": "application/json",
        "Origin": "https://s1.shinigami.mx",
        "Referer": "https://s1.shinigami.mx/",
    },
]

def safe_int(v, default=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return default

def safe_float(v, default=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default

def shini_get(path):
    for attempt in range(2):
        for base in BASES:
            for hdr in HEADER_SETS:
                try:
                    r = cffi_requests.get(base + path, headers=hdr, impersonate="chrome120", timeout=15)
                    if r.status_code == 200:
                        return r.json()
                    if r.status_code == 429:
                        time.sleep(2.0)
                except Exception:
                    continue
        time.sleep(0.8 * (attempt + 1))
    return None

def gh(method, path, data=None):
    url = f"https://api.github.com/repos/{OWNER}/{REPO}{path}"
    body = json.dumps(data).encode("utf-8") if data is not None else None
    for attempt in range(4):
        try:
            req = urllib.request.Request(
                url, data=body, method=method,
                headers={
                    "Authorization": f"Bearer {TOKEN}",
                    "Accept": "application/vnd.github+json",
                    "User-Agent": "FahmzyBot/2.0",
                    "Content-Type": "application/json",
                },
            )
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read().decode("utf-8")
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            if e.code == 404 and method == "GET":
                return None
            if e.code in (500, 502, 503, 504) and attempt < 3:
                time.sleep(2)
                continue
            raise
        except Exception:
            if attempt < 3:
                time.sleep(2)
                continue
            return None

def raw_get_json(repo_path):
    enc = urllib.parse.quote(repo_path, safe="/")
    url = f"https://raw.githubusercontent.com/{OWNER}/{REPO}/{BRANCH}/{enc}?_t={int(time.time())}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "FahmzyBot/2.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except Exception:
        return None

def gh_put_json(repo_path, obj, message, compact=False):
    enc = urllib.parse.quote(repo_path, safe="/")
    text = json.dumps(obj, ensure_ascii=False, separators=(",", ":")) if compact else json.dumps(obj, ensure_ascii=False, indent=2)
    b64 = base64.b64encode(text.encode("utf-8")).decode("utf-8")
    for attempt in range(4):
        cur = gh("GET", f"/contents/{enc}?ref={BRANCH}")
        payload = {"message": message, "content": b64, "branch": BRANCH}
        if isinstance(cur, dict) and cur.get("sha"):
            payload["sha"] = cur["sha"]
        try:
            res = gh("PUT", f"/contents/{enc}", payload)
            if res is None:
                if attempt < 3:
                    time.sleep(2 * (attempt + 1))
                    continue
                raise RuntimeError(f"GitHub PUT tidak merespons: {repo_path}")
            return True
        except urllib.error.HTTPError as e:
            if e.code in (409, 422, 500, 502, 503, 504) and attempt < 3:
                time.sleep(2 * (attempt + 1))
                continue
            raise
    return False

def load_index():
    j = raw_get_json("api/index.json")
    if isinstance(j, (dict, list)):
        return j
    ref = gh("GET", f"/git/ref/heads/{BRANCH}")
    commit = gh("GET", f"/git/commits/{ref['object']['sha']}")
    tree = gh("GET", f"/git/trees/{commit['tree']['sha']}")
    api_node = next(x for x in tree["tree"] if x["path"] == "api" and x["type"] == "tree")
    api_tree = gh("GET", f"/git/trees/{api_node['sha']}")
    idx_node = next(x for x in api_tree["tree"] if x["path"] == "index.json")
    blob = gh("GET", f"/git/blobs/{idx_node['sha']}")
    return json.loads(base64.b64decode(blob["content"]).decode("utf-8", "replace"))

def norm_key(s):
    s = html.unescape(str(s or ""))
    return re.sub(r"\s+", " ", s).strip().lower()

def clean_title(s):
    return re.sub(r"\s+", " ", html.unescape(str(s or ""))).strip()

def safe_folder_name(title):
    t = clean_title(title)
    t = re.sub(r'[\\/:*?"<>|]+', " ", t)
    t = re.sub(r"\s+", " ", t).strip(" .")
    return t[:120].strip(" .")

def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", norm_key(s)).strip("-")

def is_uuid(v):
    return bool(re.match(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", str(v or "").strip(), re.I))

def ch_num(v):
    m = re.search(r"chapter[-_\s]*(\d+(?:\.\d+)?)", str(v or ""), re.I)
    if not m:
        m = re.search(r"(\d+(?:\.\d+)?)", str(v or ""))
    return float(m.group(1)) if m else 999999.0

def ch_max(chapters):
    nums = [ch_num(c.get("chapter_number") or c.get("label") or c.get("folder")) for c in (chapters or []) if isinstance(c, dict)]
    nums = [n for n in nums if n < 999999.0]
    if not nums:
        return 0
    mx = max(nums)
    return int(mx) if float(mx).is_integer() else mx

def get_all_chapters(manga_id, known_cids=None, desc_stop=False):
    if not is_uuid(manga_id):
        return []
    all_ch, seen_ids = [], set()
    known_cids = set(known_cids or [])
    order = "desc" if (desc_stop and True and known_cids) else "asc"
    cursor = None
    for _ in range(260):
        qs = f"limit=12&sort_by=chapter_number&sort_order={order}"
        if cursor:
            qs += f"&cursor={urllib.parse.quote(str(cursor))}"
        res = shini_get(f"/chapter/{urllib.parse.quote(str(manga_id))}/list?{qs}")
        if not res:
            break
        data = res.get("data") or []
        if not data:
            break
        new_in_page = 0
        added = 0
        for item in data:
            cid = str(item.get("chapter_id") or item.get("id") or "").strip()
            if cid and cid not in seen_ids:
                seen_ids.add(cid)
                all_ch.append(item)
                added += 1
                if cid not in known_cids:
                    new_in_page += 1
        meta = res.get("meta") or {}
        if order == "desc" and new_in_page == 0:
            break
        if not meta.get("has_next") or not meta.get("next_cursor") or added == 0:
            break
        cursor = meta["next_cursor"]
        time.sleep(0.08)
    return all_ch

def extract_shini_cover(item):
    for k in ("cover_image_url", "cover_portrait_url", "cover", "thumbnail", "image"):
        v = item.get(k)
        if isinstance(v, str) and v.startswith("http"):
            return v
    return ""


# --- LUACOMIC.ORG AUTO-SYNC INTEGRATION ---

_LC_PENDING_INDEX_ITEMS = []

def _pick_sharded_bucket(index_items, max_per_bucket=1000):
    """Pilih bucket komik yang masih < 1000 judul; pertahankan casing existing (mis. Komik1), lanjut komik2."""
    counts = {}
    casing = {}
    for it in (index_items or []):
        if not isinstance(it, dict):
            continue
        b = str(it.get("bucket") or it.get("base") or "komik").strip()
        if b:
            bl = b.lower()
            counts[bl] = counts.get(bl, 0) + 1
            casing.setdefault(bl, b)
    if counts.get("komik", 0) < max_per_bucket:
        return casing.get("komik", "komik")
    n = 1
    while True:
        cand = f"komik{n}"
        if counts.get(cand, 0) < max_per_bucket:
            return casing.get(cand, cand)
        n += 1

def _lc_is_antiscrape_cover(url_or_bytes):
    if isinstance(url_or_bytes, str):
        u = url_or_bytes.lower()
        return any(k in u for k in ("lexl6agkdhbnmlnbnump9jrh", "luacomic.org/file/v4iklhs/lexl6agkdhbnmlnbnump9jrh", "anti-scrape", "watermark"))
    if isinstance(url_or_bytes, (bytes, bytearray)):
        if len(url_or_bytes) < 2500:
            return True
        h = hashlib.sha256(url_or_bytes).hexdigest()
        return h in set()
    return False

def _lc_safe_cover_url(cand_urls, fallback_existing=""):
    if fallback_existing and not _lc_is_antiscrape_cover(fallback_existing):
        return fallback_existing
    for u in (cand_urls or []):
        if isinstance(u, str) and u.startswith("http") and not _lc_is_antiscrape_cover(u):
            return u
    return fallback_existing or ""

def _lc_put_json_safe(rel_path, obj, msg):
    if "gh_put_json" in globals() and callable(globals()["gh_put_json"]):
        try:
            globals()["gh_put_json"](rel_path, obj, msg, compact=True)
            return True
        except TypeError:
            globals()["gh_put_json"](rel_path, obj, msg)
            return True
        except Exception as e:
            print(f"    [luacomic] gh_put_json err {rel_path}: {e}", flush=True)
            return False
    return False

def _lc_norm_key(s):
    return re.sub(r"[^a-z0-9]+", "", str(s or "").lower())

LUACOMIC_SLUGS = [
    "dreaming-freedom",
]
try:
    from luacomic_scraper import fetch_series_latest_chapters as _lc_chapters, fetch_chapter_pages as _lc_pages
except Exception:
    _lc_chapters = _lc_pages = None

def search_shinigami_manga(title):
    t_clean = clean_title(title)
    t_slug = slugify(t_clean)
    if not t_clean:
        return None
    words = [w for w in re.split(r"[^a-zA-Z0-9]+", t_clean) if w]
    queries = [t_clean]
    if len(words) > 4:
        queries.append(" ".join(words[:4]))
    for q in queries:
        eq = urllib.parse.quote(q)
        for ep in (f"/manga/list?q={eq}&page=1&page_size=12", f"/manga/list?search={eq}&page=1&page_size=12"):
            res = shini_get(ep)
            rows = (res or {}).get("data") or []
            for row in rows:
                mid = str(row.get("manga_id") or row.get("id") or "").strip()
                rt = clean_title(row.get("title") or row.get("name") or "")
                rs = slugify(rt)
                if not is_uuid(mid) or not rs:
                    continue
                if rs == t_slug or (len(t_slug) >= 8 and (rs.startswith(t_slug) or t_slug.startswith(rs))):
                    return row
    return None

def discover_latest_shinigami():
    found, seen = [], set()
    for page in (1, 2):
        rows = []
        for ep in (
            f"/manga/list?page={page}&page_size=24&sort=latest&sort_order=desc",
            f"/manga/list?page={page}&page_size=24&sort_by=latest_chapter_time&sort_order=desc",
            f"/manga/list?page={page}&page_size=24",
        ):
            res = shini_get(ep)
            cand = (res or {}).get("data") or []
            if cand:
                rows = cand
                break
        for row in rows:
            mid = str(row.get("manga_id") or row.get("id") or "").strip()
            title = clean_title(row.get("title") or row.get("name") or "")
            if not is_uuid(mid) or not title or mid in seen:
                continue
            seen.add(mid)
            found.append({
                "manga_id": mid,
                "title": title,
                "cover": extract_shini_cover(row),
                "description": clean_title(row.get("description") or row.get("synopsis") or ""),
                "format": row.get("taxonomy", {}).get("Format", [{}])[0].get("name", "") if isinstance(row.get("taxonomy"), dict) and row.get("taxonomy", {}).get("Format") else "",
                "status": "Ongoing",
                "source": "shinigami",
            })
        time.sleep(0.15)
    return found

def search_komiknesia(title):
    words = [w for w in re.split(r"[^a-zA-Z0-9]+", clean_title(title)) if w]
    q = " ".join(words[:4]) if words else clean_title(title)
    try:
        r = cffi_requests.get(f"https://komiknesia.web.id/?s={urllib.parse.quote(q)}", impersonate="chrome120", timeout=15)
        if r.status_code != 200:
            return None
        links = sorted(set(re.findall(r'href="(https://komiknesia\.web\.id/manga/[^"?#]+/)"', r.text)))
        target_slug = slugify(title)
        for lk in links:
            lk_slug = lk.rstrip("/").split("/")[-1]
            if lk_slug == target_slug or (len(target_slug) >= 10 and (target_slug.startswith(lk_slug[:12]) or lk_slug.startswith(target_slug[:12]))):
                return lk
    except Exception:
        pass
    return None

def discover_latest_komiknesia():
    found, seen = [], set()
    for url in ("https://komiknesia.web.id/", "https://komiknesia.web.id/manga/?order=update"):
        try:
            r = cffi_requests.get(url, impersonate="chrome120", timeout=15)
            if r.status_code != 200:
                continue
            links = re.findall(r'href="(https://komiknesia\.web\.id/manga/[^"?#]+/)"', r.text)
            for lk in links:
                if lk in seen:
                    continue
                seen.add(lk)
                slug = lk.rstrip("/").split("/")[-1]
                title = clean_title(slug.replace("-", " ").title())
                found.append({"source": "komiknesia", "detail_url": lk, "slug": slug, "title": title})
                if len(found) >= 24:
                    return found
        except Exception:
            continue
    return found

def fetch_komiknesia_detail(detail_url):
    try:
        r = cffi_requests.get(detail_url, impersonate="chrome120", timeout=15)
        if r.status_code != 200:
            return "", "", []
        tm = re.search(r'<h1[^>]*class="[^"]*entry-title[^"]*"[^>]*>(.*?)</h1>', r.text, re.S | re.I)
        title = clean_title(re.sub(r"<[^>]+>", "", tm.group(1))) if tm else ""
        cm = re.search(r'<img[^>]+class="[^"]*wp-post-image[^"]*"[^>]+src="([^"]+)"', r.text) or re.search(r'property="og:image"\s+content="([^"]+)"', r.text)
        cover = cm.group(1) if cm else ""
        slug = detail_url.rstrip("/").split("/")[-1]
        chs = re.findall(rf'href="(https://komiknesia\.web\.id/[^"]*{re.escape(slug[:15])}[^"]*chapter[^"]*)"', r.text, re.I)
        if not chs:
            chs = re.findall(r'href="(https://komiknesia\.web\.id/[^"]*chapter-[0-9]+[^"]*)"', r.text, re.I)
        return title, cover, sorted(set(chs), key=ch_num)
    except Exception:
        return "", "", []

def read_info_fast(base_name, folder):
    for kp in ("Kode/info.json", "kode/info.json"):
        p = f"api/{base_name}/{folder}/{kp}"
        data = raw_get_json(p)
        if isinstance(data, dict):
            return p, data
    return f"api/{base_name}/{folder}/Kode/info.json", {}

def merge_shini_chapters(old_chs, shini_chs):
    existing_cids = {str(c.get("chapter_id") or "").strip() for c in old_chs if c.get("chapter_id")}
    existing_nums = {ch_num(c.get("chapter_number") or c.get("label") or c.get("folder")) for c in old_chs}
    merged = list(old_chs)
    added = 0
    for c in shini_chs:
        cid = str(c.get("chapter_id") or c.get("id") or "").strip()
        num = c.get("chapter_number")
        if num is None or not cid:
            continue
        nv = int(num) if float(num).is_integer() else float(num)
        nkey = ch_num(nv)
        if cid in existing_cids or nkey in existing_nums:
            continue
        merged.append({
            "chapter_id": cid,
            "chapter_number": nv,
            "label": f"Chapter {nv}",
            "folder": "cp" + str(nv).replace(".", "_"),
            "total_pages": 0,
        })
        existing_cids.add(cid)
        existing_nums.add(nkey)
        added += 1
    if added > 0:
        merged.sort(key=lambda x: ch_num(x.get("chapter_number") or x.get("label") or x.get("folder")))
    return merged, added

def merge_kn_chapters(old_chs, ch_urls):
    existing_nums = {ch_num(c.get("chapter_number") or c.get("label") or c.get("folder")) for c in old_chs if isinstance(c, dict)}
    merged = list(old_chs) if old_chs else []
    added = 0
    for u in ch_urls:
        n = ch_num(u)
        if n >= 999999.0 or n in existing_nums:
            continue
        nv = int(n) if float(n).is_integer() else float(n)
        merged.append({
            "chapter_id": u,
            "chapter_url": u,
            "chapter_number": nv,
            "label": f"Chapter {nv}",
            "folder": "cp" + str(nv).replace(".", "_"),
            "source": "komiknesia",
            "total_pages": 0,
        })
        existing_nums.add(n)
        added += 1
    if added > 0:
        merged.sort(key=lambda x: ch_num(x.get("chapter_number") or x.get("label") or x.get("folder")))
    return merged, added

def build_index_entry(base_name, folder, info, old_entry=None, updated_at=None):
    e = dict(old_entry or {})
    chs = [c for c in (info.get("chapters") or []) if isinstance(c, dict)]
    tc = len(chs) if chs else safe_int(info.get("total_chapters") or e.get("total_chapters"))
    e["folder"] = folder
    e["title"] = clean_title(info.get("title") or e.get("title") or folder)
    e["base"] = base_name
    e["bucket"] = base_name
    e["manga_id"] = str(info.get("manga_id") or e.get("manga_id") or "")
    if info.get("source"):
        e["source"] = info["source"]
    elif not e.get("source"):
        e["source"] = base_name
    if info.get("source_url"):
        e["source_url"] = info["source_url"]
    if str(info.get("cover") or "").startswith("http"):
        e["cover"] = info["cover"]
    elif str(e.get("cover") or "").startswith("http"):
        pass
    elif info.get("cover"):
        e["cover"] = info["cover"]
    elif not e.get("cover"):
        e["cover"] = f"api/{base_name}/{folder}/Label/cover.jpg"
    e["total_chapters"] = tc
    if chs:
        e["latest_chapter"] = ch_max(chs)
    if updated_at:
        e["updated_at"] = updated_at
    elif info.get("updated_at"):
        e["updated_at"] = info["updated_at"]
    return e

def pick_winner(candidates):
    best = None
    best_score = (-1, -1, -1, -1)
    for b, folder in candidates:
        tp, info = read_info_fast(b, folder)
        chs = [c for c in (info.get("chapters") or []) if isinstance(c, dict)]
        score = (
            1 if is_uuid(info.get("manga_id")) else 0,
            len(chs),
            safe_int(info.get("total_chapters")),
            -bucket_rank(b),
        )
        if score > best_score:
            best_score = score
            best = (b, folder, tp, info)
    return best

def main():
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print("Memuat api/index.json ...", flush=True)
    raw_idx = load_index()
    is_list = isinstance(raw_idx, list)
    idx_map = {}
    if is_list:
        for x in raw_idx:
            k = norm_key(x.get("folder") or x.get("title"))
            if k:
                idx_map[k] = dict(x)
    else:
        for src in (raw_idx.get("komik") or [], raw_idx.get("items") or []):
            for x in src:
                k = norm_key(x.get("folder") or x.get("title"))
                if k:
                    idx_map[k] = {**idx_map[k], **x} if k in idx_map else dict(x)

    ref = gh("GET", f"/git/ref/heads/{BRANCH}")
    commit = gh("GET", f"/git/commits/{ref['object']['sha']}")
    root_tree = gh("GET", f"/git/trees/{commit['tree']['sha']}")
    api_entry = next(x for x in root_tree["tree"] if x["path"] == "api" and x["type"] == "tree")
    api_tree = gh("GET", f"/git/trees/{api_entry['sha']}")

    # Kumpulkan semua folder dan deduplikasi lintas bucket
    groups = {}
    active_buckets = discover_buckets_from_tree(api_tree)
    ACTIVE_BUCKETS[:] = active_buckets
    bucket_counts = {}
    for base_name in active_buckets:
        be = next((x for x in api_tree["tree"] if x["path"] == base_name and x["type"] == "tree"), None)
        if not be:
            continue
        dirs = [x["path"] for x in gh("GET", f"/git/trees/{be['sha']}")["tree"] if x["type"] == "tree"]
        bucket_counts[base_name] = len(dirs)
        print(f"Bucket api/{base_name}: {len(dirs)}/1000 folder", flush=True)
        for d in dirs:
            groups.setdefault(norm_key(d), []).append((base_name, d))

    print(f"Total folder unik (tanpa duplikat): {len(groups)}", flush=True)

    winners = {}      # norm_key -> (base, folder)
    slug_map = {}     # slug -> norm_key
    uuid_map = {}     # uuid -> norm_key
    idx_changed = False

    # Resolve duplikat + pastikan semua folder (termasuk komik2) ada di idx_map
    for k, cands in groups.items():
        if len(cands) > 1:
            b, folder, tp, info = pick_winner(cands)
            print(f"[DEDUP] {folder} -> pilih api/{b}/{folder} (dari {[c[0] for c in cands]})", flush=True)
            winners[k] = (b, folder)
            idx_map[k] = build_index_entry(b, folder, info, idx_map.get(k))
            idx_changed = True
        else:
            b, folder = cands[0]
            winners[k] = (b, folder)
            if k not in idx_map:
                _, info = read_info_fast(b, folder)
                idx_map[k] = build_index_entry(b, folder, info, None)
                print(f"[INDEX+] Tambahkan dari api/{b}: {folder}", flush=True)
                idx_changed = True
            else:
                idx_map[k]["folder"] = folder
                idx_map[k]["base"] = b
                idx_map[k]["bucket"] = b
                idx_map[k]["title"] = clean_title(idx_map[k].get("title") or folder)
        slug_map[slugify(folder)] = k
        slug_map[slugify(idx_map[k].get("title") or folder)] = k
        mid = str(idx_map[k].get("manga_id") or "").strip().lower()
        if is_uuid(mid):
            uuid_map[mid] = k

    def sync_existing(k, hint_uuid="", reason="backlog"):
        nonlocal idx_changed
        base_name, folder = winners[k]
        target_path, info = read_info_fast(base_name, folder)
        idx_item = idx_map.get(k) or {}
        old_chs = [c for c in (info.get("chapters") or []) if isinstance(c, dict)]
        if not info.get("title"):
            info["title"] = clean_title(idx_item.get("title") or folder)
        if not info.get("folder"):
            info["folder"] = folder
        if not info.get("manga_id") and idx_item.get("manga_id"):
            info["manga_id"] = idx_item["manga_id"]

        title = clean_title(info["title"])
        manga_id = str(info.get("manga_id") or "").strip()
        uuid_fixed = False
        if not is_uuid(manga_id):
            if is_uuid(hint_uuid):
                manga_id = hint_uuid
                info["manga_id"] = manga_id
                uuid_fixed = True
            else:
                hit = search_shinigami_manga(title)
                if hit:
                    mid = str(hit.get("manga_id") or hit.get("id") or "").strip()
                    hit_title = clean_title(hit.get("title") or hit.get("name") or "")
                    norm_t = re.sub(r"[^a-z0-9]+", "", norm_key(title))
                    norm_h = re.sub(r"[^a-z0-9]+", "", norm_key(hit_title))
                    same_title = bool(norm_t and norm_h and (norm_t == norm_h))
                    used_by_other = is_uuid(mid) and (mid.lower() in uuid_map) and (uuid_map[mid.lower()] != k)
                    if is_uuid(mid) and same_title and not used_by_other:
                        manga_id = mid
                        info["manga_id"] = manga_id
                        if not info.get("cover") and extract_shini_cover(hit):
                            info["cover"] = extract_shini_cover(hit)
                        uuid_fixed = True
                    else:
                        print(f"  [SKIP:MISMATCH] {folder!r} != {hit_title!r} (mid={mid[:8]}, dup={used_by_other})", flush=True)

        updated = uuid_fixed
        added = 0
        # 1) Shinigami API
        known_cids = {str(c.get("chapter_id") or "").strip() for c in old_chs if c.get("chapter_id")}
        fast_chk = (len(old_chs) >= 20 and reason != "repair" and not SYNC_ALL)
        shini_chs = get_all_chapters(manga_id, known_cids=known_cids, desc_stop=fast_chk) if is_uuid(manga_id) else []
        if shini_chs:
            merged, added = merge_shini_chapters(old_chs, shini_chs)
            if added > 0:
                info["chapters"] = merged
                info["total_chapters"] = len(merged)
                info["source"] = "shinigami"
                info["updated_at"] = now_iso
                updated = True
                print(f"  [{reason}] SHINI +{added} -> {len(merged)} ch : {folder}", flush=True)
            elif len(old_chs) != safe_int(info.get("total_chapters")):
                info["total_chapters"] = len(old_chs)
                updated = True
        # 2) Komiknesia fallback / updater (tanpa batas <= 1 chapter!)
        elif info.get("source") == "komiknesia" or len(old_chs) <= 1:
            detail_url = info.get("source_url") if str(info.get("source_url") or "").startswith("https://komiknesia") else search_komiknesia(title)
            if detail_url:
                kn_title, cover, ch_urls = fetch_komiknesia_detail(detail_url)
                if ch_urls:
                    merged, added = merge_kn_chapters(old_chs, ch_urls)
                    if added > 0:
                        info["chapters"] = merged
                        info["total_chapters"] = len(merged)
                        info["source"] = "komiknesia"
                        info["source_url"] = detail_url
                        if cover and not info.get("cover"):
                            info["cover"] = cover
                        info["updated_at"] = now_iso
                        updated = True
                        print(f"  [{reason}] KN +{added} -> {len(merged)} ch : {folder}", flush=True)

        # Backfill cover jika kosong / belum berupa URL http valid
        cur_cov = str(info.get("cover") or idx_item.get("cover") or "").strip()
        if not cur_cov.startswith("http"):
            fixed_cov = ""
            if is_uuid(manga_id):
                det = shini_get(f"/manga/detail/{urllib.parse.quote(manga_id)}")
                if isinstance(det, dict):
                    fixed_cov = extract_shini_cover(det.get("data") or det)
            if not fixed_cov and str(info.get("source_url") or idx_item.get("source_url") or "").startswith("https://komiknesia"):
                try:
                    rk = cffi_requests.get(str(info.get("source_url") or idx_item.get("source_url")), impersonate="chrome120", timeout=15)
                    if rk.status_code == 200:
                        cm = re.search(r'<img[^>]+class="[^"]*wp-post-image[^"]*"[^>]+(?:data-src|data-lazy-src|src)="([^"]+)"', rk.text, re.I) or re.search(r'property="og:image"[^>]+content="([^"]+)"', rk.text, re.I)
                        if cm and cm.group(1).strip().startswith("http"):
                            fixed_cov = html.unescape(cm.group(1).strip())
                except Exception:
                    pass
            if fixed_cov:
                info["cover"] = fixed_cov
                updated = True
                print(f"  [cover] fixed -> {folder}", flush=True)

        if updated:
            gh_put_json(target_path, info, f"auto-sync: {folder} ({len(info.get('chapters') or [])} ch)")
            if is_uuid(manga_id):
                uuid_map[manga_id.lower()] = k
            idx_map[k] = build_index_entry(base_name, folder, info, idx_item, now_iso if added > 0 else None)
            idx_changed = True
            time.sleep(0.12)
        return updated

    def is_valid_comic_entry(info_obj, entry=None):
        src = entry if isinstance(entry, dict) else (info_obj if isinstance(info_obj, dict) else {})
        cov = str((info_obj or {}).get('cover') or src.get('cover') or '').strip()
        if not cov or not (cov.startswith('http') or cov.startswith('api/')):
            return False
        chs = (info_obj or {}).get('chapters')
        ch_cnt = len(chs) if isinstance(chs, list) else int((info_obj or {}).get('total_chapters') or src.get('total_chapters') or 0)
        return ch_cnt >= 1

    def create_new_comic(title, info, source_label):
        if not is_valid_comic_entry(info):
            print(f"  [SKIP:INVALID] {title} (cover/chapter kosong)", flush=True)
            return False
        nonlocal idx_changed
        folder = safe_folder_name(title)
        if not folder:
            return False
        k = norm_key(folder)
        sl = slugify(folder)
        mid = str(info.get("manga_id") or "").strip().lower()
        if k in winners or sl in slug_map or (is_uuid(mid) and mid in uuid_map):
            return False
        info["folder"] = folder
        info["title"] = clean_title(title)
        info["total_chapters"] = len(info.get("chapters") or [])
        info["updated_at"] = now_iso
        target_bk = pick_target_bucket(bucket_counts, MAX_PER_BUCKET)
        bucket_counts[target_bk] = bucket_counts.get(target_bk, 0) + 1
        if target_bk not in active_buckets:
            active_buckets.append(target_bk)
            active_buckets.sort(key=bucket_order_key)
            ACTIVE_BUCKETS[:] = active_buckets
            print(f"  [SHARD] Bucket penuh! Lanjut buat bucket baru: api/{target_bk}", flush=True)
        target_path = f"api/{target_bk}/{folder}/Kode/info.json"
        gh_put_json(target_path, info, f"auto-sync(new): {folder} ({info['total_chapters']} ch)")
        winners[k] = (target_bk, folder)
        slug_map[sl] = k
        if is_uuid(mid):
            uuid_map[mid] = k
        idx_map[k] = build_index_entry(target_bk, folder, info, None, now_iso)
        idx_changed = True
        print(f"  [NEW:{source_label}] +{info['total_chapters']} ch -> api/{target_bk}/{folder}", flush=True)
        time.sleep(0.18)
        return True

    # === TAHAP A: Feed terbaru Shinigami (update existing + auto-add baru) ===
    print("\n=== TAHAP A: CEK UPDATE & KOMIK BARU SHINIGAMI ===", flush=True)
    added_new = 0
    touched = set()
    for row in discover_latest_shinigami():
        try:
            mid = row["manga_id"].lower()
            k = uuid_map.get(mid) or slug_map.get(slugify(row["title"]))
            if k:
                if k not in touched:
                    touched.add(k)
                    sync_existing(k, hint_uuid=row["manga_id"], reason="latest-shini")
            elif added_new < MAX_NEW_PER_RUN:
                chs = get_all_chapters(row["manga_id"])
                if not chs:
                    continue
                merged, _ = merge_shini_chapters([], chs)
                info = {
                    "title": row["title"],
                    "manga_id": row["manga_id"],
                    "source": "shinigami",
                    "cover": row["cover"],
                    "description": row["description"],
                    "format": row["format"],
                    "status": row["status"],
                    "chapters": merged,
                    "total_chapters": len(merged),
                    "updated_at": now_iso,
                }
                if create_new_comic(row["title"], info, "SHINI"):
                    added_new += 1
        except Exception as e:
            print(f"  [WARN] SHINI feed {row.get('title')}: {e}", flush=True)

    # === TAHAP B: Feed terbaru Komiknesia (update existing + auto-add baru) ===
    print("\n=== TAHAP B: CEK UPDATE & KOMIK BARU KOMIKNESIA ===", flush=True)
    # --- AUTO SYNC LUACOMIC.ORG ---
    if _lc_chapters and _lc_pages and LUACOMIC_SLUGS:
        print(f"[luacomic] Memeriksa {len(LUACOMIC_SLUGS)} slug ...", flush=True)
        _lc_index_obj = locals().get("index_data")
        if _lc_index_obj is None and "items" in locals() and isinstance(locals().get("items"), list):
            _lc_index_obj = locals().get("items")
        if _lc_index_obj is None and "Path" in globals() and Path("api/index.json").exists():
            try:
                _lc_index_obj = json.loads(Path("api/index.json").read_text(encoding="utf-8"))
            except Exception:
                _lc_index_obj = []
        _lc_items = _lc_index_obj.get("items") if isinstance(_lc_index_obj, dict) else (_lc_index_obj or [])
        _lc_by_key = {}
        for _it in (_lc_items or []):
            if isinstance(_it, dict):
                for _k in ("slug", "folder", "title"):
                    _nk = _lc_norm_key(_it.get(_k))
                    if _nk and _nk not in _lc_by_key:
                        _lc_by_key[_nk] = _it
        for _lc_slug in LUACOMIC_SLUGS:
            _nk_slug = _lc_norm_key(_lc_slug)
            _hit = _lc_by_key.get(_nk_slug)
            if _hit and str(_hit.get("source") or "").lower() != "luacomic":
                print(f"  [luacomic] {_lc_slug}: skip (sudah ada dari sumber={_hit.get('source')})", flush=True)
                continue
            try:
                _chs = _lc_chapters(_lc_slug)
                if not _chs:
                    print(f"  [luacomic] {_lc_slug}: 0 chapter terbaca", flush=True)
                    continue
                if _hit:
                    _bkt = str(_hit.get("bucket") or _hit.get("base") or "komik").strip()
                    _fld = str(_hit.get("folder") or _hit.get("title") or _lc_slug).strip()
                    _kd = str(_hit.get("kode_dir") or "kode").strip()
                else:
                    _bkt = _pick_sharded_bucket(_lc_items, max_per_bucket=1000)
                    _fld = _lc_slug.replace("-", " ").title()
                    _kd = "kode"
                _p0 = _lc_pages(_chs[0]["chapter_url"], _lc_slug)
                print(f"  [luacomic] {_lc_slug} -> bucket={_bkt} | {len(_chs)} ch | Ch.{_chs[0]['chapter_number']}={len(_p0)} panel", flush=True)
                if _p0:
                    _rel_base = f"api/{_bkt}/{_fld}/{_kd}"
                    _inf = {
                        "title": _fld, "folder": _fld, "source": "luacomic",
                        "source_url": f"https://luacomic.org/series/{_lc_slug}",
                        "bucket": _bkt, "base": _bkt, "kode_dir": _kd,
                        "country_id": "KR", "kind": "Manhwa", "status": "Ongoing",
                        "chapters": sorted(_chs, key=lambda x: float(x.get("chapter_number") or 0)),
                        "total_chapters": len(_chs),
                    }
                    _pc = {_chs[0]["chapter_url"]: _p0}
                    _ok_i = _lc_put_json_safe(f"{_rel_base}/info.json", _inf, f"auto-sync(luacomic): {_fld} info")
                    _ok_p = _lc_put_json_safe(f"{_rel_base}/pages_cache.json", _pc, f"auto-sync(luacomic): {_fld} pages")
                    _entry = {
                        "title": _fld, "folder": _fld, "slug": _lc_slug,
                        "source": "luacomic", "source_url": f"https://luacomic.org/series/{_lc_slug}",
                        "bucket": _bkt, "base": _bkt, "kode_dir": _kd,
                        "country_id": "KR", "kind": "Manhwa", "total_chapters": _inf["total_chapters"],
                    }
                    if not _hit:
                        _LC_PENDING_INDEX_ITEMS.append(_entry)
                    print(f"    -> gh_put info={_ok_i} pages={_ok_p} queued_index={not _hit}", flush=True)
            except Exception as _lc_e:
                print(f"  [luacomic] {_lc_slug} ERR: {_lc_e}", flush=True)
    for row in discover_latest_komiknesia():
        try:
            k = slug_map.get(row["slug"]) or slug_map.get(slugify(row["title"]))
            if k:
                if k not in touched:
                    touched.add(k)
                    sync_existing(k, reason="latest-kn")
            elif added_new < MAX_NEW_PER_RUN:
                kn_title, cover, ch_urls = fetch_komiknesia_detail(row["detail_url"])
                final_title = kn_title or row["title"]
                if slugify(final_title) in slug_map:
                    continue
                if not ch_urls:
                    continue
                merged, _ = merge_kn_chapters([], ch_urls)
                info = {
                    "title": final_title,
                    "manga_id": "",
                    "source": "komiknesia",
                    "source_url": row["detail_url"],
                    "cover": cover,
                    "chapters": merged,
                    "total_chapters": len(merged),
                    "updated_at": now_iso,
                }
                if create_new_comic(final_title, info, "KN"):
                    added_new += 1
        except Exception as e:
            print(f"  [WARN] KN feed {row.get('title')}: {e}", flush=True)

    # === TAHAP C: Repair non-UUID (seperti Demonic Emperor) + Rotasi Backlog ===
    print("\n=== TAHAP C: REPAIR UUID & BACKLOG SWEEP ===", flush=True)
    slot = (datetime.now(timezone.utc).hour // 2) % SLOTS
    all_keys = sorted(winners.keys())
    repaired = 0
    swept = 0
    for idx_i, k in enumerate(all_keys):
        if k in touched:
            continue
        it = idx_map.get(k) or {}
        mid = str(it.get("manga_id") or "").strip()
        needs_uuid = not is_uuid(mid)
        if needs_uuid and (SYNC_ALL or repaired < MAX_REPAIR_PER_RUN):
            if SYNC_ALL or (idx_i % SLOTS == slot) or norm_key(it.get("title") or "") == "demonic emperor":
                repaired += 1
                try:
                    sync_existing(k, reason="repair")
                except Exception as e:
                    print(f"  [WARN] repair {k}: {e}", flush=True)
                continue
        if SYNC_ALL or (idx_i % SLOTS == slot and swept < MAX_BACKLOG_PER_RUN):
            swept += 1
            try:
                sync_existing(k, reason=f"slot-{slot}")
            except Exception as e:
                print(f"  [WARN] sweep {k}: {e}", flush=True)

    # === TAHAP D: Rebuild api/index.json (dedup + sinkron items) ===
    if idx_changed or SYNC_ALL:
        print("\n=== TAHAP D: REBUILD api/index.json ===", flush=True)
        final_list = [v for v in idx_map.values() if str(v.get("cover") or "").strip() and int(v.get("total_chapters") or 0) >= 1]
        final_list.sort(key=lambda x: (
            str(x.get("updated_at") or ""),
            safe_float(x.get("latest_chapter") or x.get("total_chapters")),
        ), reverse=True)
        if is_list:
            new_idx_data = final_list
        else:
            new_idx_data = {
                "items": final_list,
                "total": len(final_list),
                "total_komik": len(final_list), "buckets": sorted(ACTIVE_BUCKETS, key=bucket_order_key),
                "updated_at": now_iso,
            }
        def _lc_ensure_tahap_d_slugs():
            if not isinstance(new_idx_data, dict) or not isinstance(new_idx_data.get("items"), list):
                return
            items_ref = new_idx_data["items"]
            seen = {_lc_norm_key(x.get("slug")) or _lc_norm_key(x.get("folder")) or _lc_norm_key(x.get("title")) for x in items_ref if isinstance(x, dict)}
            for sl in (LUACOMIC_SLUGS or []):
                nk = _lc_norm_key(sl)
                if not nk or nk in seen:
                    continue
                fld = sl.replace("-", " ").title()
                bkt = _pick_sharded_bucket(items_ref, max_per_bucket=1000)
                chs = _lc_chapters(sl) if _lc_chapters else []
                ent = {
                    "title": fld, "folder": fld, "slug": sl,
                    "source": "luacomic", "source_url": f"https://luacomic.org/series/{sl}",
                    "bucket": bkt, "base": bkt, "kode_dir": "kode",
                    "country_id": "KR", "kind": "Manhwa", "total_chapters": len(chs),
                }
                if chs:
                    pages = _lc_pages(chs[0]["chapter_url"], sl) if _lc_pages else []
                    _lc_put_json_safe(f"api/{bkt}/{fld}/kode/info.json", {**ent, "status": "Ongoing", "chapters": sorted(chs, key=lambda x: float(x.get("chapter_number") or 0))}, f"auto-sync(luacomic): {fld} info")
                    if pages:
                        _lc_put_json_safe(f"api/{bkt}/{fld}/kode/pages_cache.json", {chs[0]["chapter_url"]: pages}, f"auto-sync(luacomic): {fld} pages")
                _LC_PENDING_INDEX_ITEMS.append(ent)
                seen.add(nk)
                print(f"[luacomic] fallback queued {sl} -> bucket={bkt} ch={len(chs)}", flush=True)
        _lc_ensure_tahap_d_slugs()
        if _LC_PENDING_INDEX_ITEMS and isinstance(new_idx_data, dict) and isinstance(new_idx_data.get("items"), list):
            _seen_keys = {_lc_norm_key(x.get("slug")) or _lc_norm_key(x.get("folder")) or _lc_norm_key(x.get("title")) for x in new_idx_data["items"] if isinstance(x, dict)}
            _merged = 0
            for _pe in _LC_PENDING_INDEX_ITEMS:
                _pk = _lc_norm_key(_pe.get("slug")) or _lc_norm_key(_pe.get("folder")) or _lc_norm_key(_pe.get("title"))
                if _pk and _pk not in _seen_keys:
                    new_idx_data["items"].append(_pe)
                    _seen_keys.add(_pk)
                    _merged += 1
            if _merged:
                new_idx_data["total"] = len(new_idx_data["items"])
                print(f"[luacomic] TAHAP D merged {_merged} entri baru ke api/index.json (total={new_idx_data['total']})", flush=True)
        gh_put_json("api/index.json", new_idx_data, f"auto-sync: rebuild api/index.json ({len(final_list)} judul, {now_iso})", compact=True)
        print(f"api/index.json UPDATED! total={len(final_list)}", flush=True)
    else:
        print("\nTidak ada perubahan baru di run ini.", flush=True)

if __name__ == "__main__":
    main()
