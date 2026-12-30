#!/usr/bin/env python3
"""Join Cornell FCS GIS building footprints (fcs_cu_buildings.json) with official FCS facility details
(fcs_facility_details.json) and audit all Ithaca campus buildings, official GSF, and polygon overlaps."""
import json
import math
import os
from collections import defaultdict

BASE = "/Users/zhangqiyue/Desktop/room/cornell_manchester_work"
RAW = os.path.join(BASE, "raw")
PARSED = os.path.join(BASE, "parsed")
SQFT = 0.09290304

def wgs84(lat):
    a = 6378137.0
    e2 = 0.0066943799901413165
    p = math.radians(lat)
    s, c = math.sin(p), math.cos(p)
    dm = math.sqrt(1 - e2 * s * s)
    return math.radians(1) * a / dm * c, math.radians(1) * a * (1 - e2) / (dm ** 3)

mx, my = wgs84(42.4480)

def ring_area_signed(ring, lon_ref, lat_ref):
    pts = [((p[0] - lon_ref) * mx, (p[1] - lat_ref) * my) for p in ring]
    s = 0.0
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        s += x1 * y2 - x2 * y1
    return s * 0.5

blds = json.load(open(os.path.join(RAW, "fcs_cu_buildings.json")))["features"]
details = json.load(open(os.path.join(PARSED, "fcs_facility_details.json")))

# Group polygons by fac_code (some fac_codes have multiple polygons, e.g., 3032 Carl Becker House!)
by_fc = defaultdict(list)
for f in blds:
    a = f["attributes"]
    g = f.get("geometry") or {}
    rings = g.get("rings") or []
    if not rings:
        continue
    pts = [p for r in rings for p in r]
    clon = sum(p[0] for p in pts) / len(pts)
    clat = sum(p[1] for p in pts) / len(pts)
    if not (42.4335 <= clat <= 42.4620 and -76.4950 <= clon <= -76.4500):
        continue
    fc = (a.get("fac_code") or "").strip()
    if not fc:
        continue
    # Classify rings into outers (clockwise -> negative signed area) and inners (CCW -> positive)
    outers, inners = [], []
    area_signed = 0.0
    for r in rings:
        if len(r) < 4:
            continue
        sa = ring_area_signed(r, clon, clat)
        area_signed += sa
        if sa < 0:
            outers.append(r)
        else:
            inners.append(r)
    if not outers and inners:
        outers, inners = inners, []
    area_m2 = abs(area_signed)
    by_fc[fc].append({
        "oid": a.get("OBJECTID"),
        "fac_code": fc,
        "name": a.get("facil_name") or "",
        "map_cu": a.get("Map_As_CU") or "",
        "area": round(area_m2, 1),
        "clon": round(clon, 6),
        "clat": round(clat, 6),
        "outers": outers,
        "inners": inners,
    })

# Build unified fcs_geoms.json keyed by fac_code (merging multi-polygon entries under same fac_code)
fcs_geoms = {}
summary = []
for fc, plist in by_fc.items():
    outers = [r for p in plist for r in p["outers"]]
    inners = [r for p in plist for r in p["inners"]]
    pts = [pt for r in outers for pt in r[:-1]]
    clon = round(sum(p[0] for p in pts) / len(pts), 6)
    clat = round(sum(p[1] for p in pts) / len(pts), 6)
    area = round(sum(p["area"] for p in plist), 1)
    map_cu = "Yes" if any(p["map_cu"] == "Yes" for p in plist) else plist[0]["map_cu"]
    fcs_geoms[fc] = {"outers": outers, "inners": inners, "area": area, "clon": clon, "clat": clat, "map_cu": map_cu}
    det = details.get(fc) or {}
    gsf = det.get("gross_sqft") if det.get("ok") else None
    summary.append({
        "fc": fc,
        "name": det.get("fullname") or plist[0]["name"],
        "gis_name": plist[0]["name"],
        "map_cu": map_cu,
        "area": area,
        "gsf": gsf,
        "gfa_m2": round(gsf * SQFT) if gsf else None,
        "year": det.get("year") or "",
        "zone": det.get("zone") or "",
        "state": det.get("state_owned") or "",
        "addr": det.get("address") or "",
        "clon": clon, "clat": clat,
        "n_poly": len(plist),
    })

json.dump(fcs_geoms, open(os.path.join(PARSED, "fcs_geoms.json"), "w"))
summary.sort(key=lambda x: -(x["gfa_m2"] or x["area"]))

# Check bounding box / geometric overlaps among Map_As_CU == 'Yes' buildings >= 400 m2
def pip_xy(x, y, poly):
    inside = False
    for i in range(len(poly) - 1):
        x1, y1 = poly[i]; x2, y2 = poly[i + 1]
        if ((y1 > y) != (y2 > y)) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-18) + x1:
            inside = not inside
    return inside

big_fcs = [s["fc"] for s in summary if s["map_cu"] == "Yes" and s["area"] >= 400]
lon0, lat0 = -76.4730, 42.4480
proj = {}
for fc in big_fcs:
    g = fcs_geoms[fc]
    outs = [[((p[0] - lon0) * mx, (p[1] - lat0) * my) for p in r] for r in g["outers"]]
    ins = [[((p[0] - lon0) * mx, (p[1] - lat0) * my) for p in r] for r in g["inners"]]
    xs = [p[0] for r in outs for p in r]; ys = [p[1] for r in outs for p in r]
    proj[fc] = (outs, ins, (min(xs), min(ys), max(xs), max(ys)))

overlaps = []
for i in range(len(big_fcs)):
    a = big_fcs[i]; oa, ia, ba = proj[a]
    for j in range(i + 1, len(big_fcs)):
        b = big_fcs[j]; ob, ib, bb = proj[b]
        if ba[2] < bb[0] or bb[2] < ba[0] or ba[3] < bb[1] or bb[3] < ba[1]:
            continue
        ix0, iy0 = max(ba[0], bb[0]), max(ba[1], bb[1])
        ix1, iy1 = min(ba[2], bb[2]), min(ba[3], bb[3])
        if (ix1 - ix0) * (iy1 - iy0) < 15:
            continue
        step = 2.0
        cnt = 0
        y = iy0 + step * 0.5
        while y < iy1:
            x = ix0 + step * 0.5
            while x < ix1:
                if (any(pip_xy(x, y, r) for r in oa) and not any(pip_xy(x, y, r) for r in ia)
                    and any(pip_xy(x, y, r) for r in ob) and not any(pip_xy(x, y, r) for r in ib)):
                    cnt += 1
                x += step
            y += step
        ov_m2 = cnt * step * step
        if ov_m2 >= 25:
            overlaps.append((ov_m2, a, b, fcs_geoms[a]["area"], fcs_geoms[b]["area"]))

overlaps.sort(reverse=True)
print(f"Saved parsed/fcs_geoms.json ({len(fcs_geoms)} unique fac_codes)")
print(f"\n=== DETECTED POLYGON OVERLAPS IN FCS GIS (>=25 m2): {len(overlaps)} pairs ===")
name_map = {s["fc"]: s["name"] for s in summary}
for ov, a, b, aa, ab in overlaps:
    print(f"  OV {ov:6.0f} m2 : {a:6s} ({aa:5.0f}m2 {name_map[a][:28]})  <-->  {b:6s} ({ab:5.0f}m2 {name_map[b][:28]})")

# Write complete human-readable inventory report sorted by GFA
inv_path = os.path.join(PARSED, "cornell_full_inventory.txt")
with open(inv_path, "w", encoding="utf-8") as f:
    f.write(f"CORNELL OFFICIAL FCS INVENTORY IN ITHACA BBOX ({len(summary)} unique fac_codes)\n")
    for s in summary:
        if s["map_cu"] != "Yes" and s["area"] < 800:
            continue
        gsf_s = f"{s['gsf']:7,}" if s["gsf"] else "    N/A"
        gfa_s = f"{s['gfa_m2']:6,}" if s["gfa_m2"] else "   N/A"
        f.write(f"{s['fc']:7s} CU={s['map_cu']:3s} fp={s['area']:7.0f}m2 GSF={gsf_s} GFA={gfa_s}m2 yr={str(s['year']):4s} [{s['zone'][:8]:8s}] ({s['clat']:.5f},{s['clon']:.5f}) {s['name']}\n")
print(f"Saved {inv_path}")

# Also check if any key campus map buildings have missing GSF
missing_gsf = [s for s in summary if s["map_cu"] == "Yes" and s["area"] >= 700 and not s["gsf"]]
print(f"\nMap_As_CU==Yes >=700m2 without GSF ({len(missing_gsf)}):")
for s in missing_gsf:
    print(f"  {s['fc']:7s} fp={s['area']:6.0f}m2 {s['name']}")
