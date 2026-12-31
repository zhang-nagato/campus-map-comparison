#!/usr/bin/env python3
"""Fetch University of Oxford official campus map pages, printable PDFs, Estates / Access Guide
building directories, and complete tiled OpenStreetMap XML covering Central Oxford
(Historic Core, Colleges, Science Area, Radcliffe Observatory Quarter, Manor Road,
Saïd Business School, University Parks, and Iffley Road Sports Complex)."""
import os
import re
import subprocess
import time
import urllib.parse

BASE = "/Users/zhangqiyue/Desktop/room/oxford_manchester_work"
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


SEED_PAGES = [
    ("ox_maps_home.html", "https://www.ox.ac.uk/visitors/visiting-oxford/maps"),
    ("ox_estates_home.html", "https://estates.admin.ox.ac.uk/"),
    ("ox_estates_buildings.html", "https://estates.admin.ox.ac.uk/buildings"),
    ("ox_access_guide.html", "https://www.accessguide.ox.ac.uk/"),
    ("ox_facts_figures.html", "https://www.ox.ac.uk/about/facts-and-figures"),
    ("ox_colleges_list.html", "https://www.ox.ac.uk/admissions/undergraduate/colleges/a-z-of-colleges"),
    ("ox_sport_iffley.html", "https://www.sport.ox.ac.uk/facilities"),
    ("ox_bodleian_libraries.html", "https://www.bodleian.ox.ac.uk/libraries"),
    ("ox_glam_museums.html", "https://www.glam.ox.ac.uk/"),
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
            for m in re.findall(r'https?://[^\s"\'<>]+(?:mazemap|maps\.ox\.ac\.uk|campus.?map|building|estates)[^\s"\'<>]*', txt, re.I):
                discovered_links.add(m)
    except Exception as e:
        print(f"WARN {url}: {e}")

with open(os.path.join(RAW, "discovered_links.txt"), "w") as f:
    for u in sorted(discovered_links):
        f.write(u + "\n")
print(f"Discovered {len(discovered_links)} candidate links.")

for u in sorted(discovered_links):
    ul = u.lower()
    if any(k in ul for k in (".pdf", ".json", ".geojson")) and any(k in ul for k in ("map", "building", "oxford", "estate", "campus")):
        bn = re.sub(r'[^a-zA-Z0-9._-]', '_', os.path.basename(urllib.parse.urlparse(u).path) or "doc")
        dest = os.path.join(RAW, f"disc_{bn}")
        if os.path.exists(dest) and os.path.getsize(dest) > 5000:
            continue
        try:
            fetch_url(u, dest, timeout=35)
        except Exception as e:
            print(f"WARN fetch {u}: {e}")

# Fetch complete OpenStreetMap XML tiles covering Central Oxford
# Span: Lon -1.2760 .. -1.2320 (4 cols of 0.0110 deg ~ 759 m each -> 3.03 km E-W)
#       Lat  51.7430 ..  51.7690 (4 rows of 0.0065 deg ~ 723 m each -> 2.89 km N-S)
LONS = [-1.2760, -1.2650, -1.2540, -1.2430, -1.2320]
LATS = [51.7430, 51.7495, 51.7560, 51.7625, 51.7690]


def fetch_tile(name, w, s, e, n):
    dest = os.path.join(TILES_DIR, f"{name}.osm")
    if os.path.exists(dest) and os.path.getsize(dest) > 5000:
        head = open(dest, "rb").read(200)
        if b"<osm" in head:
            print(f"Skip existing {name}.osm ({os.path.getsize(dest):,} bytes)")
            return
    url = f"https://api.openstreetmap.org/api/0.6/map?bbox={w:.4f},{s:.4f},{e:.4f},{n:.4f}"
    print(f"Fetching {name} via OSM API v0.6 ({w:.4f},{s:.4f},{e:.4f},{n:.4f})...")
    cmd = ["curl", "-fsSL", "-m", "60", "-A", "OxfordCampusAtlas/1.0 (academic cartography)", "-o", dest, url]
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
(._;>;);
out body;"""
    for ep in [
        "https://overpass-api.de/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter",
        "https://lz4.overpass-api.de/api/interpreter",
    ]:
        res = subprocess.run(
            ["curl", "-fsSL", "-m", "100", "--data-urlencode", f"data={q}", "-o", dest, ep],
            capture_output=True, text=True
        )
        if res.returncode == 0 and os.path.exists(dest) and os.path.getsize(dest) > 3000 and b"<osm" in open(dest, "rb").read(200):
            print(f"  OK Overpass ({ep}): {os.path.getsize(dest):,} bytes")
            return
        print(f"  Overpass {ep} failed: {res.stderr.strip()[:120]}")
        time.sleep(2)
    raise RuntimeError(f"Failed to fetch tile {name}")


for row in range(len(LATS) - 1):
    for col in range(len(LONS) - 1):
        fetch_tile(f"ox_r{row}_c{col}", LONS[col], LATS[row], LONS[col + 1], LATS[row + 1])
        time.sleep(0.5)

print("All Oxford tiles fetched successfully!")
