#!/usr/bin/env python3
"""Fetch UIUC official Facilities & Services (F&S) campus map pages, printable PDF maps,
official building directory/list, and tiled OpenStreetMap XML covering the entire UIUC
Urbana-Champaign campus (North Engineering / Beckman down to Vet Med / Research Park,
First Street / Neil Street east to Lincoln Ave / PAR / Orchard Downs)."""
import os
import re
import subprocess
import time
import urllib.parse

BASE = "/Users/zhangqiyue/Desktop/room/uiuc_manchester_work"
RAW = os.path.join(BASE, "raw")
TILES_DIR = os.path.join(RAW, "tiles")
os.makedirs(TILES_DIR, exist_ok=True)

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"

def fetch_url(url, dest, timeout=40):
    cmd = ["curl", "-fsSL", "-m", str(timeout), "-A", UA, "-o", dest, url]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or f"curl exit {res.returncode}")
    sz = os.path.getsize(dest)
    print(f"Saved {os.path.basename(dest)} ({sz:,} bytes) from {url}")
    return open(dest, "rb").read()

# 1. Fetch official UIUC F&S Campus Maps & Building List pages and discover PDF links
SEED_PAGES = [
    ("fs_campus_maps.html", "https://fs.illinois.edu/resources/campus-maps/"),
    ("docs_fs_campus_maps.html", "https://docs.fs.illinois.edu/campus-maps/"),
    ("fs_bldg_list.html", "https://fs.illinois.edu/resources/campus-maps/building-list/"),
    ("map_illinois.html", "https://map.illinois.edu/view"),
    ("illinois_facts.html", "https://illinois.edu/about/facts/"),
]

pdf_urls = set()
for fn, url in SEED_PAGES:
    dest = os.path.join(RAW, fn)
    try:
        raw = fetch_url(url, dest, timeout=35)
        txt = raw.decode("utf-8", errors="ignore")
        for m in re.findall(r'href=["\']([^"\']+\.(?:pdf|xlsx|xls|csv)[^"\']*)["\']', txt, re.I):
            full = urllib.parse.urljoin(url, m)
            pdf_urls.add(full)
        # Also look for building-list links or map links
        for m in re.findall(r'href=["\']([^"\']*(?:GIS_333|GIS_148|campus.?map|building.?list|building.?directory)[^"\']*)["\']', txt, re.I):
            full = urllib.parse.urljoin(url, m)
            if full.lower().endswith(".pdf") or "download" in full.lower() or "gis_" in full.lower():
                pdf_urls.add(full)
    except Exception as e:
        print(f"WARN {url}: {e}")

with open(os.path.join(RAW, "discovered_links.txt"), "w") as f:
    for u in sorted(pdf_urls):
        f.write(u + "\n")
print(f"Discovered {len(pdf_urls)} candidate document/map links.")

for u in sorted(pdf_urls):
    if any(k in u.lower() for k in ("gis_333", "gis_148", "campus", "map", "building", "bldg", "directory")):
        bn = re.sub(r'[^a-zA-Z0-9._-]', '_', os.path.basename(urllib.parse.urlparse(u).path) or "doc.pdf")
        if not bn.lower().endswith((".pdf", ".csv", ".xlsx", ".xls")):
            bn += ".pdf"
        dest = os.path.join(RAW, f"uiuc_{bn}")
        if os.path.exists(dest) and os.path.getsize(dest) > 15000:
            print(f"Skip existing {bn}")
            continue
        try:
            fetch_url(u, dest, timeout=45)
        except Exception as e:
            print(f"WARN fetch {u}: {e}")

# 2. Fetch complete OpenStreetMap XML tiles covering UIUC Core + South Campus + Orchard Downs
# Lon: -88.2480 .. -88.2080 (delta 0.040 deg -> 4 cols of 0.010 deg ~ 850m each)
# Lat:  40.0860 ..  40.1200 (delta 0.034 deg -> 4 rows of 0.0085 deg ~ 945m each)
# Total: 16 small tiles covering ~3.4 km (E-W) x 3.8 km (N-S)!
LONS = [-88.2480, -88.2380, -88.2280, -88.2180, -88.2080]
LATS = [40.0860, 40.0945, 40.1030, 40.1115, 40.1200]

def fetch_tile(name, w, s, e, n):
    dest = os.path.join(TILES_DIR, f"{name}.osm")
    if os.path.exists(dest) and os.path.getsize(dest) > 10000:
        head = open(dest, "rb").read(200)
        if b"<osm" in head:
            print(f"Skip existing {name}.osm ({os.path.getsize(dest):,} bytes)")
            return
    url = f"https://api.openstreetmap.org/api/0.6/map?bbox={w:.4f},{s:.4f},{e:.4f},{n:.4f}"
    print(f"Fetching {name} via OSM API v0.6 ({w:.4f},{s:.4f},{e:.4f},{n:.4f})...")
    cmd = ["curl", "-fsSL", "-m", "60", "-A", "UIUCCampusAtlas/1.0 (academic cartography)", "-o", dest, url]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode == 0 and os.path.exists(dest) and os.path.getsize(dest) > 5000 and b"<osm" in open(dest, "rb").read(200):
        print(f"  OK OSM v0.6: {os.path.getsize(dest):,} bytes")
        return
    print(f"  OSM v0.6 failed ({res.stderr.strip()}), trying Overpass mirrors...")
    q = f"""[out:xml][timeout:90];
(
  way["building"]({s},{w},{n},{e});
  relation["building"]({s},{w},{n},{e});
  way["highway"]({s},{w},{n},{e});
  way["natural"="water"]({s},{w},{n},{e});
  relation["natural"="water"]({s},{w},{n},{e});
  way["waterway"]({s},{w},{n},{e});
  relation["waterway"]({s},{w},{n},{e});
  way["leisure"]({s},{w},{n},{e});
  relation["leisure"]({s},{w},{n},{e});
  way["landuse"]({s},{w},{n},{e});
  relation["landuse"]({s},{w},{n},{e});
  way["railway"]({s},{w},{n},{e});
);
out body;
>;
out skel qt;"""
    for ep in [
        "https://overpass.private.coffee/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter",
        "https://lz4.overpass-api.de/api/interpreter",
    ]:
        cmd2 = ["curl", "-fsSL", "-m", "90", "-A", "UIUCCampusAtlas/1.0", "--data-urlencode", f"data={q}", "-o", dest, ep]
        r2 = subprocess.run(cmd2, capture_output=True, text=True)
        if r2.returncode == 0 and os.path.exists(dest) and os.path.getsize(dest) > 5000 and b"<osm" in open(dest, "rb").read(200):
            print(f"  OK {ep}: {os.path.getsize(dest):,} bytes")
            return
        print(f"  Failed {ep}: {r2.stderr.strip()}")
        time.sleep(2)
    raise RuntimeError(f"Could not fetch tile {name}")

for ri in range(len(LATS) - 1):
    for ci in range(len(LONS) - 1):
        fetch_tile(f"tile_r{ri}_c{ci}", LONS[ci], LATS[ri], LONS[ci + 1], LATS[ri + 1])
        time.sleep(0.8)

print("ALL UIUC FETCHES COMPLETE!")
