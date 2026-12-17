import base64, json, os, re, time, urllib.parse, urllib.request
from datetime import datetime, timezone
from curl_cffi import requests as cffi_requests

TOKEN = os.environ.get("GH_TOKEN", "")
OWNER = "FAHMZY-MANGA"
REPO = "fahmzy-manga-api"
BRANCH = "main"

BASES = ["https://api.shinigami.io/v1", "https://api-dev.shinigami.io/v1"]
SHINI_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/120.0.0.0 Mobile Safari/537.36",
    "Accept": "application/json",
    "Origin": "https://s1.shinigami.mx",
    "Referer": "https://s1.shinigami.mx/",
}

def shini_get(path):
    for attempt in range(3):
        for base in BASES:
            try:
                r = cffi_requests.get(base + path, headers=SHINI_HEADERS, impersonate="chrome120", timeout=15)
                if r.status_code == 200:
                    return r.json()
                if r.status_code == 429:
                    time.sleep(2.0)
            except Exception:
                continue
        time.sleep(1.0 * (attempt + 1))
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
                    "User-Agent": "FahmzyBot/1.0",
                    "Content-Type": "application/json",
                },
            )
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 404:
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

def is_uuid(v):
    return bool(re.match(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", str(v or "").strip(), re.I))

def ch_num(v):
    m = re.search(r"chapter[-_\s]*(\d+(?:\.\d+)?)", str(v or ""), re.I)
    if not m:
        m = re.search(r"(\d+(?:\.\d+)?)", str(v or ""))
    return float(m.group(1)) if m else 999999

def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", str(s or "").lower()).strip("-")

def get_all_chapters_cursor(manga_id):
    all_ch, seen_ids = [], set()
    cursor = None
    for _ in range(150):
        qs = "limit=12&sort_by=chapter_number&sort_order=asc"
        if cursor:
            qs += f"&cursor={urllib.parse.quote(str(cursor))}"
        res = shini_get(f"/chapter/{urllib.parse.quote(str(manga_id))}/list?{qs}")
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
        if not meta.get("has_next") or not meta.get("next_cursor") or added == 0:
            break
        cursor = meta["next_cursor"]
        time.sleep(0.08)
    return all_ch

def search_komiknesia(title):
    words = [w for w in re.split(r"[^a-zA-Z0-9]+", title) if w]
    q = " ".join(words[:4]) if words else title
    try:
        r = cffi_requests.get(f"https://komiknesia.web.id/?s={urllib.parse.quote(q)}", impersonate="chrome120", timeout=15)
        if r.status_code != 200:
            return None
        links = sorted(set(re.findall(r'href="(https://komiknesia\.web\.id/manga/[^"?#]+/)"', r.text)))
        target_slug = slugify(title)
        for lk in links:
            lk_slug = lk.rstrip("/").split("/")[-1]
            if target_slug.startswith(lk_slug[:12]) or lk_slug.startswith(target_slug[:12]):
                return lk
    except Exception:
        pass
    return None

def fetch_komiknesia_detail(detail_url):
    try:
        r = cffi_requests.get(detail_url, impersonate="chrome120", timeout=15)
        if r.status_code != 200:
            return None, []
        cm = re.search(r'<img[^>]+class="[^"]*wp-post-image[^"]*"[^>]+src="([^"]+)"', r.text) or re.search(r'property="og:image"\s+content="([^"]+)"', r.text)
        cover = cm.group(1) if cm else ""
        slug = detail_url.rstrip("/").split("/")[-1]
        chs = re.findall(rf'href="(https://komiknesia\.web\.id/[^"]*{re.escape(slug[:15])}[^"]*chapter[^"]*)"', r.text, re.I)
        if not chs:
            chs = re.findall(r'href="(https://komiknesia\.web\.id/[^"]*chapter-[0-9]+[^"]*)"', r.text, re.I)
        return cover, sorted(set(chs), key=ch_num)
    except Exception:
        return None, []

def main():
    print("Memuat api/index.json ...", flush=True)
    idx_file = gh("GET", "/contents/api/index.json")
    raw_idx = json.loads(base64.b64decode(idx_file["content"]).decode("utf-8"))
    is_list = isinstance(raw_idx, list)
    items = raw_idx if is_list else raw_idx.get("items", raw_idx.get("komik", []))
    idx_map = {(x.get("folder") or x.get("title") or "").strip().lower(): x for x in items if (x.get("folder") or x.get("title"))}
    idx_changed = False

    ref = gh("GET", f"/git/ref/heads/{BRANCH}")
    commit = gh("GET", f"/git/commits/{ref['object']['sha']}")
    root_tree = gh("GET", f"/git/trees/{commit['tree']['sha']}")
    api_entry = next(x for x in root_tree["tree"] if x["path"] == "api" and x["type"] == "tree")
    api_tree = gh("GET", f"/git/trees/{api_entry['sha']}")

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    for base_name in ("komik", "Komik1"):
        base_entry = next((x for x in api_tree["tree"] if x["path"] == base_name and x["type"] == "tree"), None)
        if not base_entry:
            continue
        folders = [x for x in gh("GET", f"/git/trees/{base_entry['sha']}")["tree"] if x["type"] == "tree"]
        total = len(folders)
        print(f"\n=== AUTO SYNC api/{base_name} ({total} folder) ===", flush=True)

        for i, f in enumerate(folders, 1):
            name = f["path"]
            upper_path = f"api/{base_name}/{name}/Kode/info.json"
            lower_path = f"api/{base_name}/{name}/kode/info.json"
            f_obj = gh("GET", f"/contents/{urllib.parse.quote(upper_path)}")
            target_path = upper_path if f_obj else lower_path
            if not f_obj:
                f_obj = gh("GET", f"/contents/{urllib.parse.quote(lower_path)}")

            existing_sha = f_obj["sha"] if f_obj else None
            info = {}
            if f_obj:
                try:
                    info = json.loads(base64.b64decode(f_obj["content"]).decode("utf-8"))
                except Exception:
                    info = {}

            old_chs = [c for c in (info.get("chapters") or []) if isinstance(c, dict)]
            # Skip cepat jika sudah > 12 ch dan bukan kelipatan 12
            if len(old_chs) > 12 and (len(old_chs) % 12 != 0):
                continue

            key = name.lower()
            idx_item = idx_map.get(key)
            if not info.get("manga_id") and idx_item and idx_item.get("manga_id"):
                info["manga_id"] = idx_item["manga_id"]
            if not info.get("title"):
                info["title"] = (idx_item.get("title") if idx_item else None) or name
            if not info.get("folder"):
                info["folder"] = name

            title = info["title"]
            manga_id = str(info.get("manga_id") or "").strip()
            updated_info = False

            # 1. Shinigami Cursor
            shini_chs = get_all_chapters_cursor(manga_id) if is_uuid(manga_id) else []
            if shini_chs:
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
                    if cid in existing_cids or ch_num(nv) in existing_nums:
                        continue
                    merged.append({"chapter_id": cid, "chapter_number": nv, "label": f"Chapter {nv}", "folder": "cp" + str(nv).replace(".", "_"), "total_pages": 0})
                    existing_cids.add(cid)
                    existing_nums.add(ch_num(nv))
                    added += 1
                if added > 0 or existing_sha is None:
                    merged.sort(key=lambda x: ch_num(x.get("chapter_number") or x.get("label") or x.get("folder")))
                    info["chapters"] = merged
                    info["total_chapters"] = len(merged)
                    info["updated_at"] = now_iso
                    updated_info = True
                    print(f"  [{i}/{total}] SHINI +{added} -> {len(merged)} ch : {name}", flush=True)
            # 2. Fallback Komiknesia
            elif len(old_chs) <= 1:
                detail_url = search_komiknesia(title)
                if detail_url:
                    cover, ch_urls = fetch_komiknesia_detail(detail_url)
                    if ch_urls:
                        merged, seen_nums = [], set()
                        for u in ch_urls:
                            n = ch_num(u)
                            if n == 999999 or n in seen_nums:
                                continue
                            seen_nums.add(n)
                            nv = int(n) if float(n).is_integer() else float(n)
                            merged.append({"chapter_id": u, "chapter_url": u, "chapter_number": nv, "label": f"Chapter {nv}", "folder": "cp" + str(nv).replace(".", "_"), "source": "komiknesia", "total_pages": 0})
                        if len(merged) > len(old_chs):
                            merged.sort(key=lambda x: ch_num(x["chapter_number"]))
                            info["source"] = "komiknesia"
                            info["source_url"] = detail_url
                            if cover and not info.get("cover"):
                                info["cover"] = cover
                            info["chapters"] = merged
                            info["total_chapters"] = len(merged)
                            info["updated_at"] = now_iso
                            updated_info = True
                            print(f"  [{i}/{total}] KN    {len(merged)} ch : {name}", flush=True)

            if updated_info:
                payload = {
                    "message": f"auto-sync: {name} ({info['total_chapters']} ch)",
                    "content": base64.b64encode(json.dumps(info, ensure_ascii=False, indent=2).encode("utf-8")).decode("utf-8"),
                }
                if existing_sha:
                    payload["sha"] = existing_sha
                gh("PUT", f"/contents/{urllib.parse.quote(target_path)}", payload)

                # Langsung update entri api/index.json agar muncul di Home
                if idx_item is not None:
                    idx_item["total_chapters"] = info["total_chapters"]
                    idx_item["updated_at"] = now_iso
                    if info.get("cover") and not idx_item.get("cover"):
                        idx_item["cover"] = info["cover"]
                else:
                    new_entry = {
                        "folder": name,
                        "title": title,
                        "base": base_name,
                        "manga_id": info.get("manga_id", ""),
                        "cover": info.get("cover", ""),
                        "total_chapters": info["total_chapters"],
                        "updated_at": now_iso,
                    }
                    items.append(new_entry)
                    idx_map[key] = new_entry
                idx_changed = True
                time.sleep(0.15)

    # Rebuild / commit api/index.json jika ada perubahan
    if idx_changed:
        print("\nMengupdate api/index.json untuk halaman Home...", flush=True)
        new_idx_data = items if is_list else {**raw_idx, "items": items}
        gh("PUT", "/contents/api/index.json", {
            "message": f"auto-sync: update api/index.json ({now_iso})",
            "content": base64.b64encode(json.dumps(new_idx_data, ensure_ascii=False, indent=2).encode("utf-8")).decode("utf-8"),
            "sha": idx_file["sha"],
        })
        print("api/index.json BERHASIL diperbarui!", flush=True)
    else:
        print("\nTidak ada chapter baru, api/index.json tetap.", flush=True)

if __name__ == "__main__":
    main()
