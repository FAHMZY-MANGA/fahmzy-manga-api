#!/usr/bin/env python3
import re
from curl_cffi import requests as cffi_req

UA = "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/131.0 Mobile Safari/537.36"
BASE = "https://luacomic.org"

def _get(url, referer=None, timeout=20):
    hdr = {"User-Agent": UA}
    if referer:
        hdr["Referer"] = referer
    r = cffi_req.get(url, headers=hdr, impersonate="chrome120", timeout=timeout)
    return r.status_code, r.text

def fetch_series_latest_chapters(slug):
    """Ambil daftar chapter terbaru (12 terakhir) dari halaman series luacomic.org."""
    url = f"{BASE}/series/{slug}"
    st, html = _get(url)
    if st != 200 or not html:
        return []
    nums = sorted(
        {x for x in re.findall(rf"/series/{re.escape(slug)}/chapter-(\d+(?:\.\d+)?)", html, re.I)},
        key=lambda s: float(s),
        reverse=True,
    )
    return [
        {
            "chapter_number": float(n) if "." in n else int(n),
            "label": f"Chapter {n}",
            "folder": "cp" + n.replace(".", "_"),
            "chapter_url": f"{BASE}/series/{slug}/chapter-{n}",
        }
        for n in nums
    ]

def fetch_chapter_pages(chapter_url, slug=""):
    """Ambil URL panel gambar asli dari halaman chapter luacomic.org."""
    st, html = _get(chapter_url, referer=f"{BASE}/series/{slug}" if slug else BASE)
    if st != 200 or not html:
        return []
    pat = r'https://media\.luacomic\.org/file/[^"\'\\]+/uploads/series/[^"\'\\]+\.(?:webp|jpg|jpeg|png)'
    seen, out = set(), []
    for u in re.findall(pat, html, re.I):
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out

if __name__ == "__main__":
    chs = fetch_series_latest_chapters("dreaming-freedom")
    print("dreaming-freedom chapters terbaru:", len(chs), "| sample:", [c["chapter_number"] for c in chs[:5]])
    if chs:
        pgs = fetch_chapter_pages(chs[0]["chapter_url"], "dreaming-freedom")
        print(f"Ch.{chs[0]['chapter_number']} pages:", len(pgs), "| sample:", pgs[:2])
