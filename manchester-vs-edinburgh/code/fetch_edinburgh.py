#!/usr/bin/env python3
import json
import os
import time
import urllib.parse
import urllib.request

OUT = "/Users/zhangqiyue/Desktop/room/edinburgh_work/raw"
os.makedirs(OUT, exist_ok=True)

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"

def fetch_url(url, dest, timeout=45):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read()
    with open(dest, "wb") as f:
        f.write(data)
    print(f"Saved {dest} ({len(data):,} bytes) from {url}")
    return data

# 1. Fetch official University of Edinburgh campus map pages & PDF
official_urls = [
    ("https://www.ed.ac.uk/maps/maps", os.path.join(OUT, "ed_maps_page.html")),
    ("https://www.ed.ac.uk/maps/download", os.path.join(OUT, "ed_maps_download.html")),
    ("https://www.ed.ac.uk/sites/default/files/atoms/files/campus-maps.pdf", os.path.join(OUT, "campus-maps.pdf")),
]
for url, dest in official_urls:
    try:
        fetch_url(url, dest, timeout=30)
    except Exception as e:
        print(f"WARN {url}: {e}")

# Also inspect ed_maps_page.html for embedded API / JSON / campusmap endpoints
html_path = os.path.join(OUT, "ed_maps_page.html")
if os.path.exists(html_path):
    txt = open(html_path, "r", errors="ignore").read()
    import re
    found = sorted(set(re.findall(r'https?://[^\s"\'<>]*(?:map|building|campus|geojson|json|pdf)[^\s"\'<>]*', txt, re.I)))
    with open(os.path.join(OUT, "ed_map_links.txt"), "w") as f:
        f.write("\n".join(found))
    print(f"Extracted {len(found)} map-related links from ed_maps_page.html")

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
    query = f"""[out:xml][timeout:90];
(
  way({s},{w},{n},{e});
  relation({s},{w},{n},{e});
);
out body;
>;
out skel qt;
"""
    data_bytes = urllib.parse.urlencode({"data": query}).encode("utf-8")
    last_err = None
    for ep in OVERPASS_ENDPOINTS:
        try:
            print(f"Querying {ep} for {name} {bbox}...")
            req = urllib.request.Request(
                ep,
                data=data_bytes,
                headers={"User-Agent": "EdinburghCampusAtlasResearch/1.0 (academic cartography)", "Content-Type": "application/x-www-form-urlencoded"},
            )
            with urllib.request.urlopen(req, timeout=120) as resp:
                raw = resp.read()
            if b"<osm" in raw[:500] and len(raw) > 20000:
                with open(dest, "wb") as f:
                    f.write(raw)
                print(f"Saved {dest} ({len(raw):,} bytes)")
                return
            else:
                last_err = f"Unexpected response ({len(raw)} bytes): {raw[:200]!r}"
        except Exception as ex:
            last_err = str(ex)
            print(f"  Failed on {ep}: {ex}")
            time.sleep(2)
    raise RuntimeError(f"All Overpass endpoints failed for {name}: {last_err}")

# Fetch the 4 Edinburgh zones
zones = [
    ("ed_central", (55.9315, -3.2080, 55.9570, -3.1580)),
    ("ed_kb",      (55.9150, -3.1850, 55.9300, -3.1600)),
    ("ed_bio",     (55.9150, -3.1480, 55.9295, -3.1200)),
    ("ed_peffer",  (55.9245, -3.1600, 55.9335, -3.1440)),
]
for idx, (name, bb) in enumerate(zones):
    if idx > 0:
        time.sleep(3)
    fetch_overpass(name, bb)

print("ALL DONE.")
