#!/usr/bin/env python3
"""Fetch Cornell University official campus map pages, printable PDFs, building directories,
FCS facility data, and complete tiled OpenStreetMap XML covering the entire Cornell Ithaca campus
(West Campus, Central Campus, North Campus, Collegetown edge, Athletics, Ag Quad, Vet College & Botanic Gardens)."""
import os
import re
import subprocess
import time
import urllib.parse

BASE = "/Users/zhangqiyue/Desktop/room/cornell_manchester_work"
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
    ("cornell_maps_home.html", "https://www.cornell.edu/maps/"),
    ("cornell_visit_maps.html", "https://www.cornell.edu/visit/maps/"),
    ("cornell_fcs_facilities.html", "https://fcs.cornell.edu/departments/facilities-management/facilities-information"),
    ("cornell_findfac_home.html", "https://findfacilities-prod.fcs.cornell.edu/"),
    ("cornell_planning.html", "https://planning.cornell.edu/"),
    ("cornell_campus_map_pdf.pdf", "https://www.cornell.edu/about/maps/cornell-campus-map.pdf"),
    ("cornell_emcs_portal.html", "https://portal.emcs.cornell.edu/"),
    ("cornell_facts.html", "https://www.cornell.edu/about/facts.cfm"),
    ("cornell_housing.html", "https://scl.cornell.edu/residential-life/housing/campus-housing/undergraduate-housing"),
    ("cornell_registrar_rooms.html", "https://registrar.cornell.edu/Sched/F25/F25rooms.html"),
    ("cornell_registrar_s25.html", "https://registrar.cornell.edu/Sched/S25/S25rooms.html"),
    ("cornell_irp_facts.html", "https://irp.dpb.cornell.edu/university-factbook"),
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
            for m in re.findall(r'https?://[^\s"\'<>]+(?:arcgis|campus.?map|cornell\.edu/maps|fcs\.cornell|facility|building|emcs)[^\s"\'<>]*', txt, re.I):
                discovered_links.add(m)
    except Exception as e:
        print(f"WARN {url}: {e}")

with open(os.path.join(RAW, "discovered_links.txt"), "w") as f:
    for u in sorted(discovered_links):
        f.write(u + "\n")
print(f"Discovered {len(discovered_links)} candidate links.")

for u in sorted(discovered_links):
    ul = u.lower()
    if any(k in ul for k in (".pdf", ".json", ".geojson")) and any(k in ul for k in ("map", "building", "campus", "cornell", "facility")):
        bn = re.sub(r'[^a-zA-Z0-9._-]', '_', os.path.basename(urllib.parse.urlparse(u).path) or "doc")
        dest = os.path.join(RAW, f"disc_{bn}")
        if os.path.exists(dest) and os.path.getsize(dest) > 5000:
            continue
        try:
            fetch_url(u, dest, timeout=35)
        except Exception as e:
            print(f"WARN fetch {u}: {e}")

# 2. Fetch complete OpenStreetMap XML tiles covering Cornell University Ithaca Campus
# Lon: -76.4980 .. -76.4500 (4 cols of 0.0120 deg ~ 985 m each -> 3.94 km E-W)
# Lat:  42.4360 ..  42.4640 (4 rows of 0.0070 deg ~ 778 m each -> 3.11 km N-S)
LONS = [-76.4980, -76.4860, -76.4740, -76.4620, -76.4500]
LATS = [42.4360, 42.4430, 42.4500, 42.4570, 42.4640]

def fetch_tile(name, w, s, e, n):
    dest = os.path.join(TILES_DIR, f"{name}.osm")
    if os.path.exists(dest) and os.path.getsize(dest) > 5000:
        head = open(dest, "rb").read(200)
        if b"<osm" in head:
            print(f"Skip existing {name}.osm ({os.path.getsize(dest):,} bytes)")
            return
    url = f"https://api.openstreetmap.org/api/0.6/map?bbox={w:.4f},{s:.4f},{e:.4f},{n:.4f}"
    print(f"Fetching {name} via OSM API v0.6 ({w:.4f},{s:.4f},{e:.4f},{n:.4f})...")
    cmd = ["curl", "-fsSL", "-m", "60", "-A", "CornellCampusAtlas/1.0 (academic cartography)", "-o", dest, url]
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
        cmd2 = ["curl", "-fsSL", "-m", "90", "-A", "CornellCampusAtlas/1.0", "--data-urlencode", f"data={q}", "-o", dest, ep]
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

print("ALL CORNELL FETCHES COMPLETE!")
