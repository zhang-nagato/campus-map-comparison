#!/usr/bin/env python3
"""Fetch official University of Warwick campus map pages/PDFs and OpenStreetMap XML
covering the entire Warwick campus (Central, Cryfield, Lakeside, Gibbet Hill, Westwood, Science Park)."""
import os
import re
import subprocess
import time
import urllib.parse

OUT = "/Users/zhangqiyue/Desktop/room/warwick_work/raw"
os.makedirs(OUT, exist_ok=True)

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"

def fetch_url(url, dest, timeout=45):
    cmd = ["curl", "-fsSL", "-m", str(timeout), "-A", UA, "-o", dest, url]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or f"curl exit {res.returncode}")
    sz = os.path.getsize(dest)
    print(f"Saved {dest} ({sz:,} bytes) from {url}")
    return open(dest, "rb").read()

# 1. Fetch official University of Warwick campus map web pages
official_urls = [
    ("https://warwick.ac.uk/about/campus-journey/interactive-map/", os.path.join(OUT, "warwick_maps_page.html")),
    ("https://warwick.ac.uk/about/visiting/maps/", os.path.join(OUT, "warwick_visiting_maps.html")),
    ("https://warwick.ac.uk/about/visiting/maps/campusmap/", os.path.join(OUT, "warwick_campusmap.html")),
    ("https://warwick.ac.uk/about/visiting/maps/campus-map/", os.path.join(OUT, "warwick_campus_map2.html")),
    ("https://warwick.ac.uk/services/estates/buildings/", os.path.join(OUT, "warwick_estates_buildings.html")),
    ("https://warwick.ac.uk/about/campus-journey/", os.path.join(OUT, "warwick_campus_journey.html")),
]
all_links = set()
for url, dest in official_urls:
    try:
        data = fetch_url(url, dest, timeout=30)
        txt = data.decode("utf-8", errors="ignore")
        for m in re.findall(r'(?:href|src)=["\']([^"\']+(?:pdf|map|campus|building|png|jpg)[^"\']*)["\']', txt, re.I):
            all_links.add(urllib.parse.urljoin(url, m))
    except Exception as e:
        print(f"WARN {url}: {e}")

with open(os.path.join(OUT, "warwick_links.txt"), "w") as f:
    f.write("\n".join(sorted(all_links)))
print(f"Extracted {len(all_links)} map/PDF links.")

pdf_links = [u for u in sorted(all_links) if ".pdf" in u.lower()]
print("Discovered PDFs:", pdf_links)
for idx, u in enumerate(pdf_links[:12]):
    fname = re.sub(r'[^a-zA-Z0-9._-]', '_', os.path.basename(urllib.parse.urlparse(u).path) or f"map_{idx}.pdf")
    if not fname.endswith(".pdf"):
        fname += ".pdf"
    dest = os.path.join(OUT, fname)
    try:
        fetch_url(u, dest, timeout=45)
    except Exception as e:
        print(f"WARN pdf {u}: {e}")

# 2. Fetch OpenStreetMap XML via Overpass API
OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
]

def fetch_overpass(name, bbox):
    dest = os.path.join(OUT, f"{name}.osm")
    if os.path.exists(dest) and os.path.getsize(dest) > 50000:
        print(f"Skip existing {dest}")
        return
    s, w, n, e = bbox
    query = f"""[out:xml][timeout:120];
(
  way({s},{w},{n},{e});
  relation({s},{w},{n},{e});
);
out body;
>;
out skel qt;
"""
    last_err = None
    for ep in OVERPASS_ENDPOINTS:
        try:
            print(f"Querying {ep} for {name} {bbox}...")
            cmd = [
                "curl", "-fsSL", "-m", "120",
                "-A", "WarwickCampusAtlasResearch/1.0 (academic cartography)",
                "--data-urlencode", f"data={query}",
                "-o", dest,
                ep,
            ]
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode == 0 and os.path.exists(dest) and os.path.getsize(dest) > 20000:
                head = open(dest, "rb").read(400)
                if b"<osm" in head:
                    print(f"Saved {dest} ({os.path.getsize(dest):,} bytes)")
                    return
                last_err = f"Non-OSM response: {head[:160]!r}"
            else:
                last_err = res.stderr.strip() or f"curl exit {res.returncode}"
        except Exception as ex:
            last_err = str(ex)
        print(f"  Failed on {ep}: {last_err}")
        time.sleep(2)
    raise RuntimeError(f"All Overpass endpoints failed for {name}: {last_err}")

# Comprehensive bounding box covering Central, Cryfield, Lakeside, Gibbet Hill, Westwood & Science Park
fetch_overpass("warwick_all", (52.3680, -1.5880, 52.3955, -1.5420))
print("ALL DONE.")
