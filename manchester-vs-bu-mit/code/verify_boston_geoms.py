#!/usr/bin/env python3
"""Verify exact overlaps, locate remaining BU/MIT addresses, and compute exact combined BU+MIT bounding box."""
import json
import math

BASE = "/Users/zhangqiyue/Desktop/room/boston_manchester_work"
cat_list = json.load(open(f"{BASE}/parsed/boston_catalog.json"))
cat = {c["id"]: c for c in cat_list}
geoms = json.load(open(f"{BASE}/parsed/boston_geoms.json"))

def wgs84_ll(lat_deg):
    a = 6378137.0; e2 = 0.0066943799901413165
    phi = math.radians(lat_deg); s, c = math.sin(phi), math.cos(phi)
    d = math.sqrt(1.0 - e2 * s * s)
    return math.radians(1.0) * a / d * c, math.radians(1.0) * a * (1.0 - e2) / (d ** 3)

def pip_xy(x, y, poly):
    inside = False
    for i in range(len(poly) - 1):
        x1, y1 = poly[i]; x2, y2 = poly[i + 1]
        if ((y1 > y) != (y2 > y)) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-18) + x1:
            inside = not inside
    return inside

def check_union(label, ids):
    mx, my = wgs84_ll(42.3550)
    gs = [geoms[i] for i in ids if i in geoms]
    if not gs:
        print(f"{label}: MISSING {ids}"); return
    all_pts = [p for g in gs for r in g["outers"] for p in r]
    lon0 = sum(p[0] for p in all_pts) / len(all_pts)
    lat0 = sum(p[1] for p in all_pts) / len(all_pts)
    polys = []
    minx = miny = 1e18; maxx = maxy = -1e18
    for g in gs:
        o = [[((p[0]-lon0)*mx, (p[1]-lat0)*my) for p in r] for r in g["outers"]]
        inn = [[((p[0]-lon0)*mx, (p[1]-lat0)*my) for p in r] for r in g["inners"]]
        for r in o:
            for x, y in r:
                minx = min(minx, x); maxx = max(maxx, x); miny = min(miny, y); maxy = max(maxy, y)
        polys.append((o, inn))
    cell = 1.0
    union_cnt = 0; ov_cnt = 0
    y = miny + 0.5
    while y < maxy:
        x = minx + 0.5
        while x < maxx:
            hits = 0
            for o, inn in polys:
                if any(pip_xy(x, y, r) for r in o) and not any(pip_xy(x, y, r) for r in inn):
                    hits += 1
            if hits >= 1: union_cnt += 1
            if hits >= 2: ov_cnt += 1
            x += cell
        y += cell
    raw_sum = sum(g["area"] for g in gs)
    print(f"{label:32s}: raw_sum={raw_sum:7.1f} union={union_cnt:7.1f} overlap={ov_cnt:6.1f}")

check_union("BU Law+Redstone+767", ["w485223500", "w485223499", "w29936567"])
check_union("BU 808 vs Booth Theatre", ["r65269", "w825285416"])
check_union("BU CAS+Tsai+Stone", ["w1007090939", "w1007090940", "w1007090941"])
check_union("BU West Campus Dorms", ["w29889456", "w813732836", "w29680668", "w813732837"])
check_union("BU SSW 264+270 Bay State", ["w29631663", "w822626746"])
check_union("MIT Main Group (1-10)", ["w32517447","w32517707","w32517406","w32517654","w32517556","w32517817","w32524914","w32517230","w435078056","w32517839","w32517642"])
check_union("MIT Athletics W31-W35", ["w29127393","w132601562","w132601563","w132601564","w29127389"])
check_union("MIT Media Lab E14+E15", ["w177921761","w177921762"])
check_union("MIT Westgate W85+wings", ["w262724455","w29127348","w29127324","w29127326","w29127349"])
check_union("MIT Green 54 + 55 Moghadam", ["w24493983","w1322990414"])

# Locate specific BU buildings by street/location
def find_near(lat, lon, r_m, lbl):
    mx, my = wgs84_ll(42.3550)
    hits = []
    for cid, c in cat.items():
        if c["in_rel"]: continue
        d = math.hypot((c["clon"] - lon) * mx, (c["clat"] - lat) * my)
        if d <= r_m:
            hits.append((d, c))
    hits.sort(key=lambda x: x[0])
    print(f"\n[{lbl}] ({lat:.5f}, {lon:.5f}):")
    for d, c in hits[:8]:
        print(f"  d={d:3.0f}m {c['id']:11s} {c['area']:6.0f}m2 L={c['levels']:3s} [{c['building']:10s}] name={c['name']!r} addr={c['housenumber']} {c['street']}")

find_near(42.3496, -71.1003, 75, "BU 1 Silber Way (President's Office)")
find_near(42.3506, -71.1078, 70, "BU 755 Comm Ave (Metropolitan College)")
find_near(42.3501, -71.0970, 75, "BU 19 Deerfield St / 533 Comm Ave")
find_near(42.3536, -71.1190, 90, "BU Case / Nickerson / New Balance Field")
find_near(42.3627, -71.0952, 85, "MIT The Engine N49 / N47 Picower / N51-52")

# Compute EXACT spatial spans!
mx, my = wgs84_ll(42.3550)
bu_ids = ["w29930171","w102384832","w102385045","w155291470","w130209090","w277434241","w256604722","w29557600","w29638497","w1189270380"]
mit_ids = ["w29127337","w29127301","w29585286","w25679668","w32517642","w27078002","r17804937","w46846324","w1047765109","w29947373","w141434940","w29607745"]
bu_lons = [cat[i]["clon"] for i in bu_ids]; bu_lats = [cat[i]["clat"] for i in bu_ids]
mit_lons = [cat[i]["clon"] for i in mit_ids]; mit_lats = [cat[i]["clat"] for i in mit_ids]
all_lons = bu_lons + mit_lons; all_lats = bu_lats + mit_lats
print("\n=== EXACT SPATIAL EXTENT (WGS84 meters) ===")
print(f"BU  lon: {min(bu_lons):.5f} .. {max(bu_lons):.5f} ({(max(bu_lons)-min(bu_lons))*mx:.0f} m), lat: {min(bu_lats):.5f} .. {max(bu_lats):.5f} ({(max(bu_lats)-min(bu_lats))*my:.0f} m)")
print(f"MIT lon: {min(mit_lons):.5f} .. {max(mit_lons):.5f} ({(max(mit_lons)-min(mit_lons))*mx:.0f} m), lat: {min(mit_lats):.5f} .. {max(mit_lats):.5f} ({(max(mit_lats)-min(mit_lats))*my:.0f} m)")
print(f"ALL lon: {min(all_lons):.5f} .. {max(all_lons):.5f} ({(max(all_lons)-min(all_lons))*mx:.0f} m), lat: {min(all_lats):.5f} .. {max(all_lats):.5f} ({(max(all_lats)-min(all_lats))*my:.0f} m)")
print(f"Midpoint: lon={(min(all_lons)+max(all_lons))/2:.5f}, lat={(min(all_lats)+max(all_lats))/2:.5f}")
