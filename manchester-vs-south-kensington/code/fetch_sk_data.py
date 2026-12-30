#!/usr/bin/env python3
"""Fetch OpenStreetMap XML (via Overpass API) for South Kensington / Albertopolis
(Imperial College London South Kensington + RCM + RCA Kensington + Science Museum / NHM / V&A / Royal Albert Hall),
plus official university campus map pages & PDFs."""
import os
import re
import subprocess
import time
import urllib.parse

BASE = "/Users/zhangqiyue/Desktop/room/sk_manchester_work"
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

PAGES = [
    ("imperial_sk.html", "https://www.imperial.ac.uk/visit/campuses/south-kensington/"),
    ("imperial_maps.html", "https://www.imperial.ac.uk/visit/campuses/"),
    ("imperial_buildings.html", "https://www.imperial.ac.uk/estates-facilities/buildings/"),
    ("rcm_visit.html", "https://www.rcm.ac.uk/about/visiting/"),
    ("rcm_campus.html", "https://www.rcm.ac.uk/about/facilities/"),
    ("rcm_jaymews.html", "https://www.rcm.ac.uk/about/visiting/jaymews/"),
    ("rca_visit.html", "https://www.rca.ac.uk/contact-us/maps-visiting/"),
    ("rca_kensington.html", "https://www.rca.ac.uk/about/our-campuses/kensington/"),
]

discovered_pdfs = []
for fname, url in PAGES:
    dest = os.path.join(RAW, fname)
    try:
        data = fetch_url(url, dest, timeout=30)
        txt = data.decode("utf-8", errors="ignore")
        for m in re.findall(r'(?:href|src)=["\']([^"\']+\.pdf[^"\']*)["\']', txt, re.I):
            full = urllib.parse.urljoin(url, m)
            if any(k in full.lower() for k in ("map", "campus", "kensington", "building", "rcm", "rca", "imperial", "guide", "estate")):
                discovered_pdfs.append((fname.split("_")[0], full))
    except Exception as e:
        print(f"WARN {url}: {e}")

# Also try known Imperial South Kensington PDF URLs directly
DIRECT_PDFS = [
    ("imperial", "https://www.imperial.ac.uk/media/imperial-college/visit/public/SouthKensingtonCampus.pdf"),
    ("imperial", "https://www.imperial.ac.uk/media/imperial-college/visit/public/south-kensington-campus-map.pdf"),
]
for tag, u in DIRECT_PDFS:
    discovered_pdfs.append((tag, u))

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
    query = f"""[out:xml][timeout:180];
(
  way["building"]({s},{w},{n},{e});
  relation["building"]({s},{w},{n},{e});
  way["building:part"]({s},{w},{n},{e});
  relation["building:part"]({s},{w},{n},{e});
  way["amenity"="university"]({s},{w},{n},{e});
  relation["amenity"="university"]({s},{w},{n},{e});
  way["tourism"="museum"]({s},{w},{n},{e});
  relation["tourism"="museum"]({s},{w},{n},{e});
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
  node["tourism"="museum"]({s},{w},{n},{e});
  node["historic"="memorial"]({s},{w},{n},{e});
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
                "-A", "SouthKensingtonManchesterCampusAtlas/1.0 (academic cartography)",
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

# Generous South Kensington / Albertopolis window (approx 2.55km N-S x 2.43km E-W)
fetch_overpass("south_kensington", (51.4860, -0.1930, 51.5090, -0.1580))
print("FETCH COMPLETE.")
