#!/usr/bin/env python3
"""Fetch complete OpenStreetMap XML for BU + Charles River + MIT using fast, reliable
small-bbox tiles from the official OpenStreetMap v0.6 /map API (with Overpass mirror fallback)."""
import os
import subprocess
import time

BASE = "/Users/zhangqiyue/Desktop/room/boston_manchester_work"
RAW = os.path.join(BASE, "raw")
TILES_DIR = os.path.join(RAW, "tiles")
os.makedirs(TILES_DIR, exist_ok=True)

# Cover lon -71.1260 .. -71.0780 (delta 0.048 deg -> 4 strips of 0.012 deg)
# Cover lat  42.3450 ..  42.3650 (delta 0.020 deg -> 2 rows of 0.010 deg)
# Each tile is only 0.012 x 0.010 deg (~980m x 1110m), well within OSM API 0.6 50k-node limit!
LONS = [-71.1260, -71.1140, -71.1020, -71.0900, -71.0780]
LATS = [42.3450, 42.3550, 42.3650]

def fetch_tile(name, w, s, e, n):
    dest = os.path.join(TILES_DIR, f"{name}.osm")
    if os.path.exists(dest) and os.path.getsize(dest) > 10000:
        head = open(dest, "rb").read(200)
        if b"<osm" in head:
            print(f"Skip existing {name}.osm ({os.path.getsize(dest):,} bytes)")
            return
    # Method 1: Official OSM API v0.6 /map
    url = f"https://api.openstreetmap.org/api/0.6/map?bbox={w:.4f},{s:.4f},{e:.4f},{n:.4f}"
    print(f"Fetching {name} via OSM API v0.6 ({w:.4f},{s:.4f},{e:.4f},{n:.4f})...")
    cmd = ["curl", "-fsSL", "-m", "60", "-A", "BostonCampusAtlas/1.0 (academic cartography)", "-o", dest, url]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode == 0 and os.path.exists(dest) and os.path.getsize(dest) > 5000 and b"<osm" in open(dest, "rb").read(200):
        print(f"  OK OSM v0.6: {os.path.getsize(dest):,} bytes")
        return
    print(f"  OSM v0.6 failed ({res.stderr.strip()}), trying overpass.private.coffee / lz4...")
    # Method 2: Fast Overpass mirrors without slow regex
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
  node["railway"="station"]({s},{w},{n},{e});
);
out body;
>;
out skel qt;"""
    for ep in [
        "https://overpass.private.coffee/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter",
        "https://lz4.overpass-api.de/api/interpreter",
    ]:
        cmd2 = ["curl", "-fsSL", "-m", "90", "-A", "BostonCampusAtlas/1.0", "--data-urlencode", f"data={q}", "-o", dest, ep]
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
        time.sleep(1.0)

print("ALL 8 OSM TILES FETCHED SUCCESSFULLY!")
