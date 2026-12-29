#!/usr/bin/env python3
"""Fetch official BU & MIT printable map PDFs and fast, split OpenStreetMap XML files
(bu_south.osm, mit_north.osm, charles_context.osm) covering BU Charles River Campus,
Charles River Basin, and MIT Cambridge Main Campus."""
import os
import re
import subprocess
import time
import urllib.parse

BASE = "/Users/zhangqiyue/Desktop/room/boston_manchester_work"
RAW = os.path.join(BASE, "raw")
os.makedirs(RAW, exist_ok=True)

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"

def fetch_url(url, dest, timeout=35):
    cmd = ["curl", "-fsSL", "-m", str(timeout), "-A", UA, "-o", dest, url]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or f"curl exit {res.returncode}")
    sz = os.path.getsize(dest)
    print(f"Saved {os.path.basename(dest)} ({sz:,} bytes) from {url}")
    return open(dest, "rb").read()

# 1. Official printable maps
try:
    mit_p = fetch_url("https://whereis.mit.edu/print.html", os.path.join(RAW, "mit_print.html"))
    txt = mit_p.decode("utf-8", errors="ignore")
    for m in re.findall(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', txt, re.I):
        full = urllib.parse.urljoin("https://whereis.mit.edu/print.html", m)
        bn = re.sub(r'[^a-zA-Z0-9._-]', '_', os.path.basename(urllib.parse.urlparse(full).path))
        dest = os.path.join(RAW, f"mit_{bn}")
        if not (os.path.exists(dest) and os.path.getsize(dest) > 20000):
            try:
                fetch_url(full, dest, timeout=35)
            except Exception as e:
                print(f"WARN {full}: {e}")
except Exception as e:
    print(f"WARN mit_print: {e}")

try:
    dest_bu = os.path.join(RAW, "bu_campus_map.pdf")
    if not (os.path.exists(dest_bu) and os.path.getsize(dest_bu) > 20000):
        fetch_url("https://www.bu.edu/law/files/2016/09/BU-campus-map.pdf", dest_bu, timeout=35)
except Exception as e:
    print(f"WARN bu pdf: {e}")

# 2. Fast Overpass split queries
OVERPASS_ENDPOINTS = [
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass-api.de/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
]

def run_overpass(name, query):
    dest = os.path.join(RAW, f"{name}.osm")
    if os.path.exists(dest) and os.path.getsize(dest) > 50000:
        print(f"Skip existing {dest} ({os.path.getsize(dest):,} bytes)")
        return
    last_err = None
    for ep in OVERPASS_ENDPOINTS:
        try:
            print(f"Querying {ep} for {name}...")
            cmd = [
                "curl", "-fsSL", "-m", "150",
                "-A", "BostonManchesterCampusAtlas/1.0 (academic cartography)",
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
                last_err = f"Non-OSM: {head[:160]!r}"
            else:
                last_err = res.stderr.strip() or f"curl exit {res.returncode}"
        except Exception as ex:
            last_err = str(ex)
        print(f"  Failed on {ep}: {last_err}")
        time.sleep(3)
    raise RuntimeError(f"All Overpass endpoints failed for {name}: {last_err}")

# Box A: BU Charles River Campus (buildings + campus roads)
s, w, n, e = (42.3455, -71.1255, 42.3552, -71.0920)
run_overpass("bu_south", f"""[out:xml][timeout:120];
(
  way["building"]({s},{w},{n},{e});
  relation["building"]({s},{w},{n},{e});
  way["highway"~"^(motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|pedestrian|service|primary_link|secondary_link|trunk_link|motorway_link)$"]({s},{w},{n},{e});
  way["railway"]({s},{w},{n},{e});
  node["railway"="station"]({s},{w},{n},{e});
  node["station"="subway"]({s},{w},{n},{e});
);
out body;
>;
out skel qt;
""")

# Box B: MIT Cambridge Main Campus (buildings + campus roads)
s, w, n, e = (42.3535, -71.1090, 42.3652, -71.0785)
run_overpass("mit_north", f"""[out:xml][timeout:120];
(
  way["building"]({s},{w},{n},{e});
  relation["building"]({s},{w},{n},{e});
  way["highway"~"^(motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|pedestrian|service|primary_link|secondary_link|trunk_link|motorway_link)$"]({s},{w},{n},{e});
  way["railway"]({s},{w},{n},{e});
  node["railway"="station"]({s},{w},{n},{e});
  node["station"="subway"]({s},{w},{n},{e});
);
out body;
>;
out skel qt;
""")

# Box C: Full frame context (Charles River water, parks, pitches, major roads, bridges & surrounding buildings in NW/SE corners)
s, w, n, e = (42.3440, -71.1260, 42.3660, -71.0775)
run_overpass("charles_context", f"""[out:xml][timeout:120];
(
  way["natural"="water"]({s},{w},{n},{e});
  relation["natural"="water"]({s},{w},{n},{e});
  way["waterway"="riverbank"]({s},{w},{n},{e});
  relation["waterway"="riverbank"]({s},{w},{n},{e});
  way["leisure"~"^(park|garden|pitch|track|stadium|common|recreation_ground|playground)$"]({s},{w},{n},{e});
  relation["leisure"~"^(park|garden|common|recreation_ground)$"]({s},{w},{n},{e});
  way["landuse"~"^(grass|recreation_ground|meadow|forest|village_green)$"]({s},{w},{n},{e});
  relation["landuse"~"^(grass|recreation_ground)$"]({s},{w},{n},{e});
  way["amenity"="university"]({s},{w},{n},{e});
  relation["amenity"="university"]({s},{w},{n},{e});
  way["highway"~"^(motorway|trunk|primary|secondary|tertiary|unclassified|residential|primary_link|secondary_link|trunk_link|motorway_link)$"]({s},{w},{n},{e});
);
out body;
>;
out skel qt;
""")

print("ALL BOSTON FETCHES COMPLETE.")
