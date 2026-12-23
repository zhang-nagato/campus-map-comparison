#!/usr/bin/env python3
"""Verify exact footprints & areas for all UMIST (~2004) and VUM (~2004) buildings,
and compute exact corridor orientation & bounding boxes."""
import json, math

WORK = "/Users/zhangqiyue/Desktop/room/manchester_merger_work"
C21 = "/Users/zhangqiyue/Desktop/room/campus21"
osm = json.load(open(f"{WORK}/osm_manchester_blds.json"))
u_polys = {p["idx"]: p for p in json.load(open(f"{WORK}/umist_pdf_polys.json"))}
v_polys = {p["idx"]: p for p in json.load(open(f"{WORK}/vum_pdf_polys.json"))}
ux = json.load(open(f"{WORK}/umist_xform.json"))
vx = json.load(open(f"{WORK}/vum_xform.json"))

def xf(params, px, py):
    x, y = px, -py
    return (params["a"]*x - params["b"]*y + params["tx"],
            params["b"]*x + params["a"]*y + params["ty"])

def poly_area(pts):
    if len(pts) < 3: return 0.0
    s = 0.0; n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]; x2, y2 = pts[(i+1)%n]
        s += x1*y2 - x2*y1
    return abs(s)*0.5

# 1. Check all UMIST PDF polygons transformed vs OSM areas
print("=== UMIST Polygon Audit (OS PDF vs OSM) ===")
u_checks = [
    (11, "UMIST Main Building (#3)", ["w135909529"]),
    (19, "Fairbairn Building (#2)", ["w695872484", "w695872482"]),
    (20, "Arrival Point / Gatehouse (#1)", ["w177655207"]),
    (1,  "Lambert Hall", ["w135913880"]),
    (10, "Fairfield St Hall", ["w135913884"]),
    (12, "Chandos Hall (DEMOLISHED 2018)", []),
    (13, "Echoes Day Nursery (#4, DEMOLISHED)", []),
    (2,  "Bainbridge House (#5)", ["w1079842989", "w1079842988"]),
    (14, "Moffat Building (#6)", ["w135909528"]),
    (17, "Barnes Wallis & Wright Robinson (#7)", ["w79707648"]),
    (9,  "Staff House (#8)", ["w79707647"]),
    (22, "The Mill (#9)", ["w135909527"]),
    (16, "Pilot Plant / Morton Lab", ["w79707649"]),
    (18, "Renold Building (#14)", ["w79707646"]),
    (21, "Paper Science Building (#15)", ["w79707645"]),
    (25, "Pariser Building (#13)", ["w79707644"]),
    (26, "Weston Hall & Conference Ctr (#16)", ["w135912656", "w135912649"]),
    (5,  "George Begg Building (#17)", ["w135912652"]),
    (7,  "Faraday & Chemistry UG Bldg (#12, PART-DEM)", ["w83302180"]),
    (33, "Ferranti Building (#11)", ["w135912654"]),
    (24, "Maths & Social Sciences (#10)", ["w79707650"]),
    (35, "Sugden Sports Centre", []),
    (36, "Oddfellows Hall (#18)", []),
    (37, "Grosvenor Ext (DEMOLISHED ~2015)", []),
    (38, "Grosvenor Place (DEMOLISHED ~2015)", []),
    (39, "Materials Science Centre (#19, DEM ~2015)", []),
    (42, "Ronson Hall (DEM ~2015)", []),
    (46, "Bowden Court East (DEM ~2015)", []),
    (47, "Bowden Court West (DEM ~2015)", []),
    (43, "Manchester Aquatics Centre (#20)", []),
    (45, "Manchester School of Management (#21)", ["w79819305"]),
    (8,  "Crawford House (#22)", ["r5491708"]),
]
sc2 = ux["scale"]**2
for idx, nm, oids in u_checks:
    pa = u_polys[idx]["area_pt2"] * sc2
    oa = sum(osm[o]["area"] for o in oids if o in osm)
    print("  U#{:02d} {:42s} PDF={:6.0f} m2  OSM={:6.0f} m2".format(idx, nm, pa, oa))

# 2. Check VUM PDF scale bar (0 50 100 150 metres) and key demolished VUM polygons
print("\n=== VUM Demolished/Replaced PDF Polygons ===")
# Let's check polygons around VUM #1, #2, #4, #15, #17, #19, #20, #21, #29, #31, #37, #40, #41, #62, #63
vsc2 = vx["scale"]**2
for idx in [37, 25, 58, 73, 24, 42, 43, 22, 21, 40, 17, 65, 86, 90, 35, 88, 32, 97, 98, 1, 0, 95, 96]:
    if idx not in v_polys: continue
    p = v_polys[idx]
    mx, my = xf(vx, p["cx"], p["cy"])
    print("  V_P#{:03d}: pdf=({:5.1f},{:5.1f}) m=({:6.1f},{:6.1f}) area_pt2={:7.1f} est_m2={:6.0f}".format(
        idx, p["cx"], p["cy"], mx, my, p["area_pt2"], p["area_pt2"]*vsc2))

# 3. Compute exact Oxford Road / Sackville St corridor axis angle & rotated bounding box!
# Anchor line from Sackville St Bldg (-200, -888) through Kilburn (-157, 63) & John Owens (-200, 298) to Whitworth Art Gallery (130, 874)
# Let's test rotation angles from 60 deg to 90 deg CCW (so North points left / upper-left)
c_data = json.load(open(f"{C21}/data.json"))
O = {**json.load(open(f"{C21}/manc.json")), **json.load(open(f"{C21}/brook.json"))}
U = json.load(open(f"{C21}/official.json"))
LON0, LAT0 = -2.23152, 53.46807
def wgs84_ll(lon, lat):
    a = 6378137.0; e2 = 0.0066943799901413165
    p = math.radians(lat); s, c = math.sin(p), math.cos(p); d = math.sqrt(1-e2*s*s)
    return math.radians(1)*a/d*c, math.radians(1)*a*(1-e2)/(d**3)
kx, ky = wgs84_ll(LON0, LAT0)

all_pts = []
for r in c_data:
    if r["id"].startswith("M") and r["id"] not in ("M74", "M83", "M84"):  # main Oxford Rd + Sackville corridor (excl distant Brook Hall M74)
        objs = [U[i] for i in r["official"].split("+")] if r["method"]=="校图估算" else [O[("r" if "relation/" in u else "")+u.split("/")[-1]] for u in r["edges"] if "openstreetmap" in u]
        for ob in objs:
            for ring in ob["outer"]:
                for x, y in ring:
                    all_pts.append(((x-LON0)*kx, (LAT0-y)*ky))
# Also include UMIST buildings
for idx in [11, 10, 2, 14, 16, 24, 33, 38, 39]:
    for sp in u_polys[idx]["subpaths"]:
        for px, py in sp:
            all_pts.append(xf(ux, px, py))

print("\n=== Corridor Rotation Sweep (excluding distant Victoria Park Brook Hall M74) ===")
for deg in [60, 64, 66, 68, 70, 72, 75, 90]:
    # Rotate map so North (0, -1) points at angle -deg from +X (i.e. 90 deg -> North strictly LEFT (-1, 0), 66 deg -> Oxford Road strictly horizontal!)
    # Specifically: u = x*cos(th) + y*sin(th), v = -x*sin(th) + y*cos(th) where +u goes SSE (from Sackville to Whitworth)
    # Wait: vector from Sackville (-190, -888) to Whitworth (130, 874) is (+320, +1762) -> atan2(1762, 320) = 79.7 deg!
    th = math.radians(deg)
    us = [x*math.cos(th) + y*math.sin(th) for x, y in all_pts]
    vs = [-x*math.sin(th) + y*math.cos(th) for x, y in all_pts]
    print("  angle={:2d} deg: u=[{:6.0f}, {:6.0f}] span={:4.0f}m | v=[{:6.0f}, {:6.0f}] span={:4.0f}m".format(
        deg, min(us), max(us), max(us)-min(us), min(vs), max(vs), max(vs)-min(vs)))
for deg in [78, 80, 82, 85]:
    th = math.radians(deg)
    us = [x*math.cos(th) + y*math.sin(th) for x, y in all_pts]
    vs = [-x*math.sin(th) + y*math.cos(th) for x, y in all_pts]
    print("  angle={:2d} deg: u=[{:6.0f}, {:6.0f}] span={:4.0f}m | v=[{:6.0f}, {:6.0f}] span={:4.0f}m".format(
        deg, min(us), max(us), max(us)-min(us), min(vs), max(vs), max(vs)-min(vs)))
