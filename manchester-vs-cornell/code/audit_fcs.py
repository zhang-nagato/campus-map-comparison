#!/usr/bin/env python3
"""Analyze Cornell FCS official CU Buildings GIS layer: compute exact WGS84 & official GIS footprint areas,
spatial extent in meters, and also fetch Underground Building & Area Facility Codes layers."""
import json
import math
import os
import urllib.parse
import urllib.request

BASE = "/Users/zhangqiyue/Desktop/room/cornell_manchester_work"
RAW = os.path.join(BASE, "raw")
PARSED = os.path.join(BASE, "parsed")

d = json.load(open(os.path.join(RAW, "fcs_cu_buildings.json")))
SQFT = 0.09290304

def wgs84(lat):
    a = 6378137.0
    e2 = 0.0066943799901413165
    p = math.radians(lat)
    s, c = math.sin(p), math.cos(p)
    dm = math.sqrt(1 - e2 * s * s)
    return math.radians(1) * a / dm * c, math.radians(1) * a * (1 - e2) / (dm ** 3)

mx, my = wgs84(42.4495)
lon0, lat0 = -76.4750, 42.4495

def ring_area_signed(ring, lon_ref, lat_ref, mx, my):
    pts = [((p[0] - lon_ref) * mx, (p[1] - lat_ref) * my) for p in ring]
    s = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return s * 0.5

def polygon_area_m2(rings, lon_ref, lat_ref, mx, my):
    # In Esri JSON, exterior rings are clockwise (negative signed area in math coords) and holes are CCW (positive).
    # Taking abs of sum of signed areas automatically subtracts inner holes!
    tot = sum(ring_area_signed(r, lon_ref, lat_ref, mx, my) for r in rings if len(r) >= 4)
    return abs(tot)

rows = []
for f in d["features"]:
    a = f["attributes"]
    g = f.get("geometry") or {}
    rings = g.get("rings") or []
    if not rings:
        continue
    pts = [p for r in rings for p in r]
    clon = sum(p[0] for p in pts) / len(pts)
    clat = sum(p[1] for p in pts) / len(pts)
    shp_m2 = (a.get("Shape__Area") or 0) * SQFT
    wgs_m2 = polygon_area_m2(rings, clon, clat, mx, my)
    if 42.434 <= clat <= 42.464 and -76.498 <= clon <= -76.448:
        dx = (clon - lon0) * mx
        dy = (lat0 - clat) * my
        rows.append((wgs_m2, shp_m2, a.get("fac_code") or "", a.get("facil_name") or "", a.get("Map_As_CU") or "", clat, clon, dx, dy, a.get("OBJECTID")))

rows.sort(key=lambda x: -x[0])
cu_yes = [r for r in rows if r[4] == "Yes"]
print(f"Total FCS CU buildings in main bbox: {len(rows)}, Map_As_CU==Yes: {len(cu_yes)}")
print(f"Sum footprint (Map_As_CU==Yes): {sum(r[0] for r in cu_yes):,.0f} m2 (shp: {sum(r[1] for r in cu_yes):,.0f} m2)")
print(f"Sum footprint (Map_As_CU==Yes, area>=300m2): {sum(r[0] for r in cu_yes if r[0]>=300):,.0f} m2 (n={sum(1 for r in cu_yes if r[0]>=300)})")

# Check extent of core contiguous Ithaca campus (West Campus + Central + North + Hasbrouck + Athletics + Ag + Vet + Botanic Gardens + East Campus Barns)
core = [r for r in cu_yes if r[0] >= 400 and -76.493 <= r[6] <= -76.453 and 42.439 <= r[5] <= 42.461]
print(f"\nContiguous Main Campus (incl. Vet & East Barns, n={len(core)}):")
print(f"  lon: {min(r[6] for r in core):.5f} .. {max(r[6] for r in core):.5f} -> span = {(max(r[6] for r in core)-min(r[6] for r in core))*mx:.0f} m")
print(f"  lat: {min(r[5] for r in core):.5f} .. {max(r[5] for r in core):.5f} -> span = {(max(r[5] for r in core)-min(r[5] for r in core))*my:.0f} m")

# Check extent inside 3360 x 3000 m (1:10,000 exact UIUC/A2 frame!) centered at (-76.4735, 42.4495)
c_lon, c_lat = -76.4735, 42.4495
in_10k = [r for r in cu_yes if abs((r[6] - c_lon) * mx) <= 1650 and abs((c_lat - r[5]) * my) <= 1470]
out_10k = [r for r in cu_yes if r not in in_10k and r[0] >= 500]
print(f"\nInside 3,360 x 3,000 m (1:10,000) centered at ({c_lat}, {c_lon}): {len(in_10k)} buildings, sum={sum(r[0] for r in in_10k):,.0f} m2")
print(f"Outside 3,360 x 3,000 m (area>=500m2): {len(out_10k)}")
for r in out_10k[:20]:
    print(f"  OUT: {r[2]:8s} {r[0]:7.0f}m2 ({r[5]:.5f},{r[6]:.5f}) {r[3]}")

with open(os.path.join(PARSED, "fcs_audit.txt"), "w") as out:
    out.write(f"FCS CU BUILDINGS IN ITHACA BBOX ({len(rows)} rows)\n")
    for r in rows:
        out.write(f"{r[2]:8s} wgs={r[0]:7.0f}m2 shp={r[1]:7.0f}m2 CU={r[4]:3s} ({r[5]:.5f},{r[6]:.5f}) dx={r[7]:+6.0f} dy={r[8]:+6.0f}  {r[3]}\n")
print("Wrote parsed/fcs_audit.txt")

# Also fetch Underground Building (29) and Under Construction (27) from BasemapBlue_4_2024
for lid, fn in [(27, "fcs_under_construction.json"), (29, "fcs_underground.json"), (37, "fcs_area_codes.json")]:
    try:
        q = urllib.parse.urlencode({"where": "1=1", "outFields": "*", "returnGeometry": "true", "outSR": "4326", "f": "json"})
        u = f"https://gis.fcs.cornell.edu/arcgis/rest/services/Production/BasemapBlue_4_2024/MapServer/{lid}/query?{q}"
        with urllib.request.urlopen(u, timeout=30) as resp:
            dd = json.loads(resp.read().decode("utf-8"))
        with open(os.path.join(RAW, fn), "w") as f:
            json.dump(dd, f)
        print(f"Fetched layer {lid} -> {fn}: {len(dd.get('features', []))} features")
    except Exception as e:
        print(f"WARN layer {lid}: {e}")
