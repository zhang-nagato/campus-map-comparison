#!/usr/bin/env python3
"""Fetch Georgia Tech official campus map pages, printable PDFs, building directories,
and complete tiled OpenStreetMap XML covering the entire Georgia Tech Midtown Atlanta campus
(from Science Square & Northside Dr east across I-75/85 to Tech Square & Peachtree St,
and from North Ave Apartments / Marietta St north to 14th St NW GTRI)."""
import os
import re
import subprocess
import time
import urllib.parse

BASE = "/Users/zhangqiyue/Desktop/room/gt_manchester_work"
RAW = os.path.join(BASE, "raw")
TILES_DIR = os.path.join(RAW, "tiles")
os.makedirs(TILES_DIR, exist_ok=True)

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"

def fetch_url(url, dest, timeout=35):
    cmd = ["curl", "-fsSL", "-m", str(timeout), "-A", UA, "-o", dest, url]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or f"curl exit {res.returncode}")
    sz = os.path.getsize(dest)
    print(f"Saved {os.path.basename(dest)} ({sz:,} bytes) from {url}")
    return open(dest, "rb").read()

# 1. Fetch official Georgia Tech map/building directory pages & JSON/API feeds
SEED_PAGES = [
    ("gt_map_home.html", "https://map.gatech.edu/"),
    ("gt_map_api_buildings.json", "https://map.gatech.edu/api/v1/buildings"),
    ("gt_facilities_mapping.html", "https://facilities.gatech.edu/mapping"),
    ("gt_facilities_maps.html", "https://facilities.gatech.edu/campus-maps"),
    ("gt_io_maps.html", "https://io.gatech.edu/campus-maps"),
    ("gt_avs_buildings.html", "https://avs.gatech.edu/buildings"),
    ("gt_registrar_buildings.html", "https://registrar.gatech.edu/info/building-abbreviations"),
    ("gt_housing_halls.html", "https://housing.gatech.edu/residence-halls"),
    ("gt_irp_facts.html", "https://irp.gatech.edu/fact-book"),
    ("gt_map_pdf_direct.pdf", "https://map.gatech.edu/sites/default/files/campus-map.pdf"),
]

discovered_links = set()
for fn, url in SEED_PAGES:
    dest = os.path.join(RAW, fn)
    try:
        raw = fetch_url(url, dest, timeout=30)
        if fn.endswith(".html"):
            txt = raw.decode("utf-8", errors="ignore")
            for m in re.findall(r'href=["\']([^"\']+\.(?:pdf|json|geojson|csv|xlsx)[^"\']*)["\']', txt, re.I):
                discovered_links.add(urllib.parse.urljoin(url, m))
            for m in re.findall(r'https?://[^\s"\'<>]+(?:arcgis|map\.gatech|campus.?map|building|facility)[^\s"\'<>]*', txt, re.I):
                discovered_links.add(m)
    except Exception as e:
        print(f"WARN {url}: {e}")

with open(os.path.join(RAW, "discovered_links.txt"), "w") as f:
    for u in sorted(discovered_links):
        f.write(u + "\n")
print(f"Discovered {len(discovered_links)} candidate links.")

for u in sorted(discovered_links):
    ul = u.lower()
    if any(k in ul for k in (".pdf", ".json", ".geojson")) and any(k in ul for k in ("map", "building", "campus", "zone", "gt", "facility")):
        bn = re.sub(r'[^a-zA-Z0-9._-]', '_', os.path.basename(urllib.parse.urlparse(u).path) or "doc")
        dest = os.path.join(RAW, f"disc_{bn}")
        if os.path.exists(dest) and os.path.getsize(dest) > 5000:
            continue
        try:
            fetch_url(u, dest, timeout=35)
        except Exception as e:
            print(f"WARN fetch {u}: {e}")

# 2. Fetch complete OpenStreetMap XML tiles covering Georgia Tech + Tech Square + Science Square + GTRI 14th St
# Lon: -84.4160 .. -84.3800 (4 cols of 0.0090 deg ~ 832 m each -> 3.33 km E-W)
# Lat:  33.7640 ..  33.7900 (4 rows of 0.0065 deg ~ 721 m each -> 2.88 km N-S)
LONS = [-84.4160, -84.4070, -84.3980, -84.3890, -84.3800]
LATS = [33.7640, 33.7705, 33.7770, 33.7835, 33.7900]

def fetch_tile(name, w, s, e, n):
    dest = os.path.join(TILES_DIR, f"{name}.osm")
    if os.path.exists(dest) and os.path.getsize(dest) > 5000:
        head = open(dest, "rb").read(200)
        if b"<osm" in head:
            print(f"Skip existing {name}.osm ({os.path.getsize(dest):,} bytes)")
            return
    url = f"https://api.openstreetmap.org/api/0.6/map?bbox={w:.4f},{s:.4f},{e:.4f},{n:.4f}"
    print(f"Fetching {name} via OSM API v0.6 ({w:.4f},{s:.4f},{e:.4f},{n:.4f})...")
    cmd = ["curl", "-fsSL", "-m", "60", "-A", "GTCampusAtlas/1.0 (academic cartography)", "-o", dest, url]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode == 0 and os.path.exists(dest) and os.path.getsize(dest) > 3000 and b"<osm" in open(dest, "rb").read(200):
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
  way["amenity"="university"]({s},{w},{n},{e});
  relation["amenity"="university"]({s},{w},{n},{e});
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
        cmd2 = ["curl", "-fsSL", "-m", "90", "-A", "GTCampusAtlas/1.0", "--data-urlencode", f"data={q}", "-o", dest, ep]
        r2 = subprocess.run(cmd2, capture_output=True, text=True)
        if r2.returncode == 0 and os.path.exists(dest) and os.path.getsize(dest) > 3000 and b"<osm" in open(dest, "rb").read(200):
            print(f"  OK {ep}: {os.path.getsize(dest):,} bytes")
            return
        print(f"  Failed {ep}: {r2.stderr.strip()}")
        time.sleep(2)
    raise RuntimeError(f"Could not fetch tile {name}")

for ri in range(len(LATS) - 1):
    for ci in range(len(LONS) - 1):
        fetch_tile(f"tile_r{ri}_c{ci}", LONS[ci], LATS[ri], LONS[ci + 1], LATS[ri + 1])
        time.sleep(0.7)

print("ALL GEORGIA TECH FETCHES COMPLETE!")
