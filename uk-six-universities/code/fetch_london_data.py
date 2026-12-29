#!/usr/bin/env python3
"""Fetch OpenStreetMap XML (via Overpass API) for Bloomsbury (UCL/SOAS/LSHTM) and
Strand-Aldwych-Holborn (LSE/KCL Strand), plus official university campus map pages & PDFs."""
import os
import re
import subprocess
import time
import urllib.parse

BASE = "/Users/zhangqiyue/Desktop/room/london_manchester_work"
RAW = os.path.join(BASE, "raw")
os.makedirs(RAW, exist_ok=True)

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"

def fetch_url(url, dest, timeout=45):
    cmd = ["curl", "-fsSL", "-m", str(timeout), "-A", UA, "-o", dest, url]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or f"curl exit {res.returncode}")
    sz = os.path.getsize(dest)
    print(f"Saved {os.path.basename(dest)} ({sz:,} bytes) from {url}")
    return open(dest, "rb").read()

# 1. Official campus map & building directory pages
PAGES = [
    ("ucl_maps.html", "https://www.ucl.ac.uk/maps/downloads"),
    ("ucl_estates_maps.html", "https://www.ucl.ac.uk/estates/maps"),
    ("soas_campus.html", "https://www.soas.ac.uk/about/location/campus-map"),
    ("soas_buildings.html", "https://www.soas.ac.uk/about/location/our-campus"),
    ("lshtm_location.html", "https://www.lshtm.ac.uk/aboutus/visiting/locations"),
    ("lshtm_contact.html", "https://www.lshtm.ac.uk/aboutus/visiting"),
    ("lse_map.html", "https://www.lse.ac.uk/lse-information/campus-map"),
    ("lse_buildings.html", "https://www.lse.ac.uk/lse-information/travelling-to-lse"),
    ("kcl_strand.html", "https://www.kcl.ac.uk/visit/strand-campus"),
    ("kcl_strand_map.html", "https://www.kcl.ac.uk/visit/maps"),
]

discovered_pdfs = []
for fname, url in PAGES:
    dest = os.path.join(RAW, fname)
    try:
        data = fetch_url(url, dest, timeout=30)
        txt = data.decode("utf-8", errors="ignore")
        for m in re.findall(r'(?:href|src)=["\']([^"\']+\.pdf[^"\']*)["\']', txt, re.I):
            full = urllib.parse.urljoin(url, m)
            if any(k in full.lower() for k in ("map", "campus", "strand", "bloomsbury", "soas", "lse", "ucl", "lshtm", "estate")):
                discovered_pdfs.append((fname.split("_")[0], full))
    except Exception as e:
        print(f"WARN {url}: {e}")

with open(os.path.join(RAW, "discovered_pdfs.txt"), "w") as f:
    for tag, u in sorted(set(discovered_pdfs)):
        f.write(f"{tag}\t{u}\n")
print(f"Discovered {len(set(discovered_pdfs))} candidate map PDFs.")

for idx, (tag, u) in enumerate(sorted(set(discovered_pdfs))[:20]):
    base = re.sub(r'[^a-zA-Z0-9._-]', '_', os.path.basename(urllib.parse.urlparse(u).path) or f"map_{idx}.pdf")
    if not base.lower().endswith(".pdf"):
        base += ".pdf"
    dest = os.path.join(RAW, f"{tag}_{base}")
    if os.path.exists(dest) and os.path.getsize(dest) > 5000:
        continue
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
    dest = os.path.join(RAW, f"{name}.osm")
    if os.path.exists(dest) and os.path.getsize(dest) > 100000:
        print(f"Skip existing {dest} ({os.path.getsize(dest):,} bytes)")
        return
    s, w, n, e = bbox
    # Query buildings, highways, landuse, leisure, natural, waterway, railway, amenities, university tags
    query = f"""[out:xml][timeout:180];
(
  way["building"]({s},{w},{n},{e});
  relation["building"]({s},{w},{n},{e});
  way["amenity"="university"]({s},{w},{n},{e});
  relation["amenity"="university"]({s},{w},{n},{e});
  way["highway"]({s},{w},{n},{e});
  way["leisure"]({s},{w},{n},{e});
  relation["leisure"]({s},{w},{n},{e});
  way["landuse"]({s},{w},{n},{e});
  relation["landuse"]({s},{w},{n},{e});
  way["natural"]({s},{w},{n},{e});
  relation["natural"]({s},{w},{n},{e});
  way["waterway"]({s},{w},{n},{e});
  relation["waterway"]({s},{w},{n},{e});
  way["railway"]({s},{w},{n},{e});
  node["railway"="station"]({s},{w},{n},{e});
  node["station"="subway"]({s},{w},{n},{e});
  node["amenity"="university"]({s},{w},{n},{e});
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
                "curl", "-fsSL", "-m", "180",
                "-A", "LondonManchesterCampusAtlas/1.0 (academic cartography)",
                "--data-urlencode", f"data={query}",
                "-o", dest,
                ep,
            ]
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode == 0 and os.path.exists(dest) and os.path.getsize(dest) > 50000:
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
        time.sleep(3)
    raise RuntimeError(f"All Overpass endpoints failed for {name}: {last_err}")

# Cluster 1 (Bloomsbury: UCL + SOAS + LSHTM) — generous 2.1km x 2.2km window
# Center approx (-0.1305, 51.5238), covers Fitzrovia/Warren St to Queen Sq/GOSH/Coram's Fields,
# and Euston Rd/St Pancras edge down to British Museum/New Oxford St
fetch_overpass("bloomsbury", (51.5145, -0.1465, 51.5335, -0.1145))

# Cluster 2 (Strand-Aldwych-Holborn: LSE + KCL Strand) — generous 2.1km x 2.1km window
# Center approx (-0.1155, 51.5130), covers Covent Garden/Waterloo Bridge to Chancery Lane/Fleet St,
# and South Bank/Thames up to High Holborn/Bloomsbury edge
fetch_overpass("strand", (51.5035, -0.1305, 51.5225, -0.1005))

print("FETCH COMPLETE.")
