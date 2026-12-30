#!/usr/bin/env python3
"""Fetch Rice University official campus map pages, printable PDFs, building code directories,
Concept3D / ArcGIS interactive map endpoints (if public), and complete tiled OpenStreetMap XML
covering Rice University (Main Campus, BRC, Rice Graduate Apartments, Rice Village / Hermann Park context)."""
import os
import re
import subprocess
import time
import urllib.parse

BASE = "/Users/zhangqiyue/Desktop/room/rice_manchester_work"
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

# 1. Official Rice University map pages, building directories, facilities & PDFs
SEED_PAGES = [
    ("rice_maps_home.html", "https://www.rice.edu/maps"),
    ("rice_campus_maps.html", "https://www.rice.edu/campus-maps"),
    ("rice_campus_map_2023.pdf", "https://www.rice.edu/sites/g/files/bxs2566/files/2023-10/campus-map.pdf"),
    ("rice_campus_map_fep.html", "https://facilities.rice.edu/"),
    ("rice_fep_maps.html", "https://facilities.rice.edu/campus-maps"),
    ("rice_fep_projects.html", "https://facilities.rice.edu/capital-projects"),
    ("rice_registrar_buildings.html", "https://registrar.rice.edu/students/buildings-classrooms"),
    ("rice_courses_buildings.html", "https://courses.rice.edu/admweb/swkscat.main?p_action=buildings"),
    ("rice_concept3d_home.html", "https://map.concept3d.com/?id=473"),
    ("rice_map_sub.html", "https://maps.rice.edu/"),
    ("rice_parking_map.html", "https://parking.rice.edu/"),
    ("rice_colleges.html", "https://www.rice.edu/campus-life/residential-colleges"),
    ("rice_at_a_glance.html", "https://www.rice.edu/about/rice-facts"),
    ("rice_oie_facts.html", "https://oie.rice.edu/"),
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
            for m in re.findall(r'https?://[^\s"\'<>]+(?:concept3d|arcgis|map\.rice|campus.?map|building|facility)[^\s"\'<>]*', txt, re.I):
                discovered_links.add(m)
            # Detect Concept3D map ID if present
            for cid in re.findall(r'concept3d\.com/\?id=(\d+)', txt, re.I):
                print(f"  Found Concept3D map ID: {cid} in {fn}")
    except Exception as e:
        print(f"WARN {url}: {e}")

with open(os.path.join(RAW, "discovered_links.txt"), "w") as f:
    for u in sorted(discovered_links):
        f.write(u + "\n")
print(f"Discovered {len(discovered_links)} candidate links.")

# Try downloading discovered PDFs/JSONs matching campus maps
for u in sorted(discovered_links):
    ul = u.lower()
    if any(k in ul for k in (".pdf", ".json", ".geojson")) and any(k in ul for k in ("map", "building", "campus", "rice", "facility", "parking")):
        bn = re.sub(r'[^a-zA-Z0-9._-]', '_', os.path.basename(urllib.parse.urlparse(u).path) or "doc")
        dest = os.path.join(RAW, f"disc_{bn}")
        if os.path.exists(dest) and os.path.getsize(dest) > 5000:
            continue
        try:
            fetch_url(u, dest, timeout=35)
        except Exception as e:
            print(f"WARN fetch {u}: {e}")

# 2. Fetch complete OpenStreetMap XML tiles covering Rice University + BRC + Rice Graduate Apts + surrounding grid
# Rice main campus + BRC + Graduate Apts spans roughly:
# Lon: -95.415 .. -95.390, Lat: 29.708 .. 29.727
# Let's fetch a generous 4x4 tile grid:
# Lon: -95.4240 .. -95.3800 (4 cols of 0.0110 deg ~ 1.06 km each -> 4.25 km E-W)
# Lat:  29.7040 ..  29.7320 (4 rows of 0.0070 deg ~ 0.78 km each -> 3.10 km N-S)
LONS = [-95.4240, -95.4130, -95.4020, -95.3910, -95.3800]
LATS = [29.7040, 29.7110, 29.7180, 29.7250, 29.7320]

def fetch_tile(name, w, s, e, n):
    dest = os.path.join(TILES_DIR, f"{name}.osm")
    if os.path.exists(dest) and os.path.getsize(dest) > 5000:
        head = open(dest, "rb").read(200)
        if b"<osm" in head:
            print(f"Skip existing {name}.osm ({os.path.getsize(dest):,} bytes)")
            return
    url = f"https://api.openstreetmap.org/api/0.6/map?bbox={w:.4f},{s:.4f},{e:.4f},{n:.4f}"
    print(f"Fetching {name} via OSM API v0.6 ({w:.4f},{s:.4f},{e:.4f},{n:.4f})...")
    cmd = ["curl", "-fsSL", "-m", "60", "-A", "RiceCampusAtlas/1.0 (academic cartography)", "-o", dest, url]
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
        cmd2 = ["curl", "-fsSL", "-m", "90", "-A", "RiceCampusAtlas/1.0", "--data-urlencode", f"data={q}", "-o", dest, ep]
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
        time.sleep(0.6)

print("ALL RICE UNIVERSITY FETCHES COMPLETE!")
