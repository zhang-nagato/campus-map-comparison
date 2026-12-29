#!/usr/bin/env python3
"""Check exact overlaps and coordinates for multi-part Pitt/CMU buildings and compute campus bounding boxes."""
import json
import math

BASE = "/Users/zhangqiyue/Desktop/room/pittsburgh_manchester_work"
cat = {c["id"]: c for c in json.load(open(f"{BASE}/parsed/pittsburgh_oakland_cmu_catalog.json"))}
geoms = json.load(open(f"{BASE}/parsed/pittsburgh_oakland_cmu_geoms.json"))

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
    mx, my = wgs84_ll(40.4435)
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
    print(f"{label:32s}: ids={ids} raw_sum={raw_sum:7.1f} union={union_cnt:7.1f} overlap={ov_cnt:6.1f}")

check_union("CMU Gates+Hillman (3 rels)", ["r21724636", "r21724638", "r21724637"])
check_union("CMU Gates+Hillman (r36+r38)", ["r21724636", "r21724638"])
check_union("CMU Gates+w1569847706", ["r21724636", "w1569847706"])
check_union("CMU Scott Hall dupes", ["r13441031", "r19755654"])
check_union("CMU Morewood+E-Tower", ["w544174675", "w1002531075"])
check_union("CMU Mudge A+B+C", ["w27591703", "w27591702", "w27591706"])
check_union("CMU 311 S Craig (2 ways)", ["w543159680", "w44156182"])
check_union("Pitt Public Health+Annex+Crab", ["w154945606", "w505861382", "w154945603"])
check_union("Pitt Salk+Annex+Pavilion", ["w535446762", "w1449439654", "w1447759062"])
check_union("Pitt Iroquois (2 ways)", ["w782256840", "w240900043"])
check_union("Pitt Cost+UPMC dupe", ["w51384177", "w1539164759"])
check_union("Pitt Darragh Apts", ["w535446764", "w535446767"])
check_union("Pitt Bouquet A-J", ["w154474787","w154474781","w154474783","w154474791","w154424122","w154424125","w154422016","w154422015","w154476890"])
check_union("Pitt Schenley Quad 5 halls", ["w154428331","w154428330","w154428334","w154428332","w154428328"])

# Check missing buildings by exact lat/lon search:
# - Pitt Posner? No, CMU Posner Center (south of CFA, north of Tech St, west of Posner Hall: ~40.4414, -79.9426)
# - Pitt Engineering Auditorium (just NE of Benedum: ~40.4441, -79.9582)
# - Pitt University Store on Fifth (~40.4436, -79.9557)
# - Pitt Medical Arts Building (~40.4420, -79.9578)
# - Pitt Loeffler Building (~40.4408, -79.9573)
# - Pitt Murdoch Building (3420 Forbes / 3440 Forbes? Let's search 3420-3450 Forbes)
# - Pitt Forbes Oakland Building (3347 Forbes / Halket: ~40.4375, -79.9625)
# - Pitt University Center UCTR (121 University Pl / Lytton: ~40.4465, -79.9550)
# - CMU 417 S Craig (CC: ~40.4446, -79.9485)
# - CMU Greek Quad buildings (between Morewood and Devon: ~40.4455, -79.9415)
# - CMU Neville Apartments (NVL: ~40.4475, -79.9472)
# - CMU Roselawn Terrace (ROS: ~40.4420, -79.9383)
# - CMU Forbes & Morewood / Gesling Stadium pitch

def find_near(lat, lon, r_m, lbl):
    mx, my = wgs84_ll(40.4435)
    hits = []
    for cid, c in cat.items():
        if c["in_rel"]: continue
        dx = (c["clon"] - lon) * mx; dy = (c["clat"] - lat) * my
        d = math.hypot(dx, dy)
        if d <= r_m:
            hits.append((d, c))
    hits.sort(key=lambda x: x[0])
    print(f"\n[{lbl}] ({lat:.5f}, {lon:.5f}):")
    for d, c in hits[:10]:
        print(f"  d={d:3.0f}m {c['id']:11s} {c['area']:6.0f}m2 L={c['levels']:3s} [{c['building']:10s}] name={c['name']!r} addr={c['housenumber']} {c['street']}")

find_near(40.44145, -79.94255, 70, "CMU Posner Center")
find_near(40.44415, -79.95810, 65, "Pitt Eng Aud")
find_near(40.44365, -79.95585, 60, "Pitt Univ Store on Fifth")
find_near(40.44205, -79.95780, 70, "Pitt Medical Arts")
find_near(40.44095, -79.95735, 75, "Pitt Loeffler")
find_near(40.44640, -79.95490, 90, "Pitt UCTR / Lytton")
find_near(40.44460, -79.94860, 60, "CMU 417 S Craig")
find_near(40.44555, -79.94910, 65, "CMU 300 S Craig Police")
find_near(40.44615, -79.94955, 65, "CMU 4516 Henry / UTDC")
find_near(40.44130, -79.94785, 80, "CMU FMS Roads & Grounds")
find_near(40.44260, -79.95560, 80, "Pitt Litchfield & Towers")

# Compute exact overall extent of Pitt + CMU buildings!
mx, my = wgs84_ll(40.4435)
lon_min = min(cat[i]["clon"] for i in ["w810151888","w51384177","w810153739","r16453998","w154420417","w30678664"])
lon_max = max(cat[i]["clon"] for i in ["w27591503","w1203786280","w27591488","w27591466","r22228892"])
lat_min = min(cat[i]["clat"] for i in ["w535897057","w1537282110","w154476890","w154377423","w1002857138","r22228892"])
lat_max = max(cat[i]["clat"] for i in ["w810153739","r23112572","w154905396","w545283486","w27591706"])
print(f"\n=== OVERALL PITT+CMU EXTENT ===")
print(f"Lon: {lon_min:.5f} .. {lon_max:.5f} -> span = {(lon_max-lon_min)*mx:.0f} m")
print(f"Lat: {lat_min:.5f} .. {lat_max:.5f} -> span = {(lat_max-lat_min)*my:.0f} m")
print(f"Midpoint: lon={(lon_min+lon_max)/2:.5f}, lat={(lat_min+lat_max)/2:.5f}")
