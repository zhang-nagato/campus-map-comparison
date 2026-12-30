#!/usr/bin/env python3
"""Fetch official Cornell FCS facility metadata (official GSF, ASF, construction year,
campus zone Endowed/Contract, State Owned, historic landmark status, address) from
findfacilities-prod.fcs.cornell.edu/facilitypage/{code} for all major Ithaca CU buildings,
plus fetch the thin south OSM strip (lat 42.4325..42.4360) to cover Reis Tennis Center & Game Farm Rd."""
import concurrent.futures
import html
import json
import os
import re
import subprocess
import time
import urllib.request

BASE = "/Users/zhangqiyue/Desktop/room/cornell_manchester_work"
RAW = os.path.join(BASE, "raw")
PARSED = os.path.join(BASE, "parsed")
TILES_DIR = os.path.join(RAW, "tiles")

# 1. Fetch south OSM strip (42.4325..42.4360)
LONS = [-76.4980, -76.4860, -76.4740, -76.4620, -76.4500]
for ci in range(len(LONS) - 1):
    name = f"tile_rs_c{ci}"
    dest = os.path.join(TILES_DIR, f"{name}.osm")
    if os.path.exists(dest) and os.path.getsize(dest) > 3000 and b"<osm" in open(dest, "rb").read(200):
        print(f"Skip existing {name}.osm")
        continue
    w, s, e, n = LONS[ci], 42.4325, LONS[ci + 1], 42.4360
    url = f"https://api.openstreetmap.org/api/0.6/map?bbox={w:.4f},{s:.4f},{e:.4f},{n:.4f}"
    print(f"Fetching {name} ({w:.4f},{s:.4f},{e:.4f},{n:.4f})...")
    res = subprocess.run(["curl", "-fsSL", "-m", "45", "-A", "CornellCampusAtlas/1.0", "-o", dest, url], capture_output=True, text=True)
    if res.returncode == 0:
        print(f"  OK {name}: {os.path.getsize(dest):,} bytes")
    else:
        print(f"  WARN {name}: {res.stderr.strip()}")
    time.sleep(0.5)

# 2. Collect all unique fac_codes in Ithaca main bbox (area >= 120 m2 or in underground/under_construction)
SQFT = 0.09290304
blds = json.load(open(os.path.join(RAW, "fcs_cu_buildings.json")))["features"]
ug = json.load(open(os.path.join(RAW, "fcs_underground.json"))).get("features", [])
uc = json.load(open(os.path.join(RAW, "fcs_under_construction.json"))).get("features", [])

print("\nUnderground features:")
for f in ug:
    print(" ", f["attributes"])
print("\nUnder construction features:")
for f in uc:
    print(" ", f["attributes"])

codes = {}
for f in blds:
    a = f["attributes"]
    fc = (a.get("fac_code") or "").strip()
    if not fc or fc.lower() == "tank":
        continue
    g = f.get("geometry") or {}
    rings = g.get("rings") or []
    if not rings:
        continue
    pts = [p for r in rings for p in r]
    clon = sum(p[0] for p in pts) / len(pts)
    clat = sum(p[1] for p in pts) / len(pts)
    area_m2 = (a.get("Shape__Area") or 0) * SQFT
    if 42.433 <= clat <= 42.463 and -76.496 <= clon <= -76.450:
        if (a.get("Map_As_CU") == "Yes" and area_m2 >= 150) or area_m2 >= 400:
            codes[fc] = a.get("facil_name") or ""

for f in ug + uc:
    a = f["attributes"]
    fc = (a.get("fac_code") or a.get("FAC_CODE") or "").strip()
    if fc:
        codes[fc] = a.get("facil_name") or a.get("FACIL_NAME") or ""

# Add specific notable smaller landmarks if missed
for fc in ["2010", "2047A", "2047B", "2035", "2078", "2018", "3004", "3004A", "3004B", "3004C", "3004D", "3004E", "3004F", "3004N", "3004S", "3005", "3006", "3007", "3008", "2028", "1053"]:
    codes.setdefault(fc, "")

print(f"\nFetching official FCS details for {len(codes)} facility codes...")

CACHE_PATH = os.path.join(PARSED, "fcs_facility_details.json")
details = json.load(open(CACHE_PATH)) if os.path.exists(CACHE_PATH) else {}

def fetch_one(fc):
    if fc in details and details[fc].get("ok"):
        return fc, details[fc]
    url = f"https://findfacilities-prod.fcs.cornell.edu/facilitypage/{fc}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw_html = resp.read().decode("utf-8", errors="ignore")
        m = re.search(r'wire:snapshot="([^"]+)"', raw_html)
        if not m:
            return fc, {"ok": False, "err": "no snapshot"}
        snap = json.loads(html.unescape(m.group(1)))
        d = snap.get("data", {})
        ga = d.get("gross_area")
        na = d.get("net_area")
        try:
            ga_int = int(str(ga).replace(",", "").strip()) if ga not in (None, "", "Not Available") else None
        except Exception:
            ga_int = None
        try:
            na_int = int(str(na).replace(",", "").strip()) if na not in (None, "", "Not Available") else None
        except Exception:
            na_int = None
        info = {
            "ok": True,
            "fac_code": d.get("facilitycode") or fc,
            "name": d.get("facility_name") or "",
            "fullname": d.get("facility_fullname") or "",
            "gross_sqft": ga_int,
            "net_sqft": na_int,
            "year": d.get("construction_year") or "",
            "zone": d.get("campus_zone_name") or "",
            "zone_id": d.get("campus_zone_id") or "",
            "state_owned": "YES" if "State Owned:</strong> YES" in raw_html else "NO",
            "architect": d.get("architect") or "",
            "style": d.get("style") or "",
            "historic_bldg": d.get("cu_historic_building_desc") or "",
            "historic_dist": d.get("cu_historic_district_desc") or "",
            "room_count": d.get("room_count"),
            "address": " ".join(x for x in [d.get("street_number"), d.get("street_name"), d.get("street_suffix")] if x),
            "nicknames": d.get("nicknameStr") or "",
        }
        return fc, info
    except Exception as e:
        return fc, {"ok": False, "err": str(e)}

todo = [fc for fc in sorted(codes) if fc not in details or not details[fc].get("ok")]
done = 0
with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
    futs = {ex.submit(fetch_one, fc): fc for fc in todo}
    for fut in concurrent.futures.as_completed(futs):
        fc, info = fut.result()
        details[fc] = info
        done += 1
        if done % 50 == 0 or done == len(todo):
            print(f"  Progress: {done}/{len(todo)} fetched (ok={sum(1 for v in details.values() if v.get('ok'))})")

with open(CACHE_PATH, "w", encoding="utf-8") as f:
    json.dump(details, f, ensure_ascii=False, indent=1)

ok_rows = [v for v in details.values() if v.get("ok") and v.get("gross_sqft")]
tot_gsf = sum(v["gross_sqft"] for v in ok_rows)
print(f"\nDONE! Saved {CACHE_PATH}: {len(ok_rows)} facilities with official GSF totaling {tot_gsf:,} GSF ({tot_gsf*SQFT/1e4:.2f} 万m2)")
for v in sorted(ok_rows, key=lambda x: -x["gross_sqft"])[:35]:
    print(f"  {v['fac_code']:7s} {v['gross_sqft']:8,} GSF ({v['gross_sqft']*SQFT:7,.0f} m2) yr={str(v['year']):4s} [{v['zone'][:8]:8s}] {v['fullname']}")
