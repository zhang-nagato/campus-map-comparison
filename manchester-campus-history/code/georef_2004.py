#!/usr/bin/env python3
"""Georeference UMIST (~2004) and VUM (~2004) PDF vector polygons onto the exact
Manchester 2026 WGS84 local metric frame (LON0=-2.23152, LAT0=53.46807, 2160x2160m)."""
import json
import math
import os
import xml.etree.ElementTree as ET

WORK = "/Users/zhangqiyue/Desktop/room/manchester_merger_work"
C21 = "/Users/zhangqiyue/Desktop/room/campus21"

LON0, LAT0 = -2.23152, 53.46807

def wgs84_ll(lon_deg, lat_deg):
    a = 6378137.0
    e2 = 0.0066943799901413165
    phi = math.radians(lat_deg)
    s, c = math.sin(phi), math.cos(phi)
    d = math.sqrt(1.0 - e2 * s * s)
    return math.radians(1.0) * a / d * c, math.radians(1.0) * a * (1.0 - e2) / (d ** 3)

KX, KY = wgs84_ll(LON0, LAT0)
def to_m(lon, lat):
    return ((lon - LON0) * KX, (LAT0 - lat) * KY)

def poly_area(pts):
    if len(pts) < 3:
        return 0.0
    s = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return abs(s) * 0.5

def poly_centroid(pts):
    # Area-weighted polygon centroid
    if len(pts) < 3:
        return (sum(p[0] for p in pts)/max(1,len(pts)), sum(p[1] for p in pts)/max(1,len(pts)))
    a = cx = cy = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        cr = x0 * y1 - x1 * y0
        a += cr
        cx += (x0 + x1) * cr
        cy += (y0 + y1) * cr
    if abs(a) < 1e-9:
        return (sum(p[0] for p in pts)/n, sum(p[1] for p in pts)/n)
    return (cx / (3.0 * a), cy / (3.0 * a))

# Load existing 2026 Manchester building geometries
c_data = json.load(open(f"{C21}/data.json"))
m_data = [r for r in c_data if r["id"].startswith("M")]
O = {**json.load(open(f"{C21}/manc.json")), **json.load(open(f"{C21}/brook.json"))}
U_OFF = json.load(open(f"{C21}/official.json"))

m_geom = {}
for r in m_data:
    if r["id"] in ("M83", "M84"):
        continue
    if r["method"] == "校图估算":
        objs = [U_OFF[i] for i in r["official"].split("+")]
    else:
        objs = [O[("r" if "relation/" in u else "") + u.split("/")[-1]] for u in r["edges"] if "openstreetmap" in u]
    outers = [[to_m(x, y) for x, y in ring] for ob in objs for ring in ob["outer"]]
    inners = [[to_m(x, y) for x, y in ring] for ob in objs for ring in ob["inner"]]
    # Area-weighted centroid across outer rings
    tot_a = sum(poly_area(p) for p in outers)
    cx = sum(poly_centroid(p)[0] * poly_area(p) for p in outers) / tot_a
    cy = sum(poly_centroid(p)[1] * poly_area(p) for p in outers) / tot_a
    m_geom[r["id"]] = {
        "id": r["id"], "name": r["name"], "cat": r["cat"], "val": r["val"],
        "cx": cx, "cy": cy, "outers": outers, "inners": inners
    }

print(f"Loaded {len(m_geom)} Manchester 2026 main-frame buildings.")
for mid in ["M01","M02","M04","M06","M07","M13","M16","M20","M21","M22","M23","M24","M25","M28","M29","M30","M31","M32","M33","M34","M35","M36","M38","M39","M40","M41","M45","M47","M48","M49","M50","M54","M57","M58","M59","M62","M63","M64","M80","M81","M82"]:
    g = m_geom[mid]
    print(f"  {mid} {g['name'][:30]:30s} cx={g['cx']:7.1f} cy={g['cy']:7.1f} val={g['val']:6d}")

# Fit 2D similarity transform: (X, Y) = (a*x - b*y + tx, b*x + a*y + ty)
# Wait: PDF y goes UP while metric map y goes DOWN (North = -y), so flip PDF y first: y' = -y!
def fit_similarity(pairs):
    """pairs = [((px, py), (mx, my), name), ...]. Uses y_flip = -py so rotation is small."""
    # Solve normal equations for [a, b, tx, ty] minimizing sum((a*x - b*y + tx - X)^2 + (b*x + a*y + ty - Y)^2)
    n = len(pairs)
    sx = sy = sX = sY = sxx = syy = sxX = syY = sxY = syX = 0.0
    for (px, py), (X, Y), _ in pairs:
        x, y = px, -py
        sx += x; sy += y; sX += X; sY += Y
        sxx += x*x; syy += y*y
        sxX += x*X; syY += y*Y; sxY += x*Y; syX += y*X
    # 4x4 linear system via Gaussian elimination
    S = sxx + syy
    A = [
        [S,  0, sx, sy, sxX + syY],
        [0,  S, -sy, sx, sxY - syX],
        [sx, -sy, n, 0, sX],
        [sy, sx, 0, n, sY],
    ]
    for i in range(4):
        piv = max(range(i, 4), key=lambda r: abs(A[r][i]))
        A[i], A[piv] = A[piv], A[i]
        for r in range(i+1, 4):
            f = A[r][i] / A[i][i]
            for c in range(i, 5):
                A[r][c] -= f * A[i][c]
    sol = [0.0]*4
    for i in range(3, -1, -1):
        sol[i] = (A[i][4] - sum(A[i][c]*sol[c] for c in range(i+1, 4))) / A[i][i]
    a, b, tx, ty = sol
    scale = math.hypot(a, b)
    rot_deg = math.degrees(math.atan2(b, a))
    def xform(px, py):
        x, y = px, -py
        return (a*x - b*y + tx, b*x + a*y + ty)
    errs = []
    for (px, py), (X, Y), nm in pairs:
        ex, ey = xform(px, py)
        err = math.hypot(ex - X, ey - Y)
        errs.append((nm, err, ex - X, ey - Y))
    return (a, b, tx, ty, scale, rot_deg, xform, errs)

# Load UMIST PDF polygons and compute exact area-weighted centroids
u_polys = json.load(open(f"{WORK}/umist_pdf_polys.json"))
u_by_idx = {}
for p in u_polys:
    # Largest ring
    sp = max(p["subpaths"], key=lambda r: poly_area(r))
    cx, cy = poly_centroid(sp)
    p["acx"], p["acy"] = cx, cy
    u_by_idx[p["idx"]] = p

# Control points for UMIST (exact surviving standalone buildings!)
# U#11 = Sackville St Bldg (M80)
# U#18 = Renold Bldg (M81)
# U#26 = Weston Hall + Conference Ctr (M01 + M02 combined)
# U#35 = Sugden Sports Centre (M06)
# U#36 = Oddfellows Hall (M07)
# U#43 = Manchester Aquatics Centre (M82)
# U#08 = Crawford House (M13)
weston_cx = (m_geom["M01"]["cx"]*m_geom["M01"]["val"] + m_geom["M02"]["cx"]*m_geom["M02"]["val"]) / (m_geom["M01"]["val"]+m_geom["M02"]["val"])
weston_cy = (m_geom["M01"]["cy"]*m_geom["M01"]["val"] + m_geom["M02"]["cy"]*m_geom["M02"]["val"]) / (m_geom["M01"]["val"]+m_geom["M02"]["val"])

u_ctrl = [
    ((u_by_idx[11]["acx"], u_by_idx[11]["acy"]), (m_geom["M80"]["cx"], m_geom["M80"]["cy"]), "Sackville St (M80)"),
    ((u_by_idx[18]["acx"], u_by_idx[18]["acy"]), (m_geom["M81"]["cx"], m_geom["M81"]["cy"]), "Renold (M81)"),
    ((u_by_idx[26]["acx"], u_by_idx[26]["acy"]), (weston_cx, weston_cy), "Weston+Conf (M01+M02)"),
    ((u_by_idx[35]["acx"], u_by_idx[35]["acy"]), (m_geom["M06"]["cx"], m_geom["M06"]["cy"]), "Sugden Sports (M06)"),
    ((u_by_idx[36]["acx"], u_by_idx[36]["acy"]), (m_geom["M07"]["cx"], m_geom["M07"]["cy"]), "Oddfellows (M07)"),
    ((u_by_idx[43]["acx"], u_by_idx[43]["acy"]), (m_geom["M82"]["cx"], m_geom["M82"]["cy"]), "Aquatics (M82)"),
    ((u_by_idx[8]["acx"],  u_by_idx[8]["acy"]),  (m_geom["M13"]["cx"], m_geom["M13"]["cy"]), "Crawford House (M13)"),
]

ua, ub, utx, uty, uscale, urot, uxform, uerrs = fit_similarity(u_ctrl)
print(f"\n=== UMIST Similarity Fit: scale={uscale:.5f} m/pt (area_factor={uscale**2:.5f} m2/pt2), rot={urot:.3f} deg ===")
for nm, e, dx, dy in uerrs:
    print(f"  {nm:26s}: err={e:5.2f} m (dx={dx:+5.2f}, dy={dy:+5.2f})")

print("\nUMIST buildings transformed (area_m2 = area_pt2 * scale^2):")
for idx in [11, 18, 25, 26, 5, 7, 33, 22, 17, 14, 15, 16, 24, 21, 19, 20, 9, 1, 10, 12, 13, 2, 35, 36, 37, 38, 39, 41, 42, 46, 47, 43, 45, 8]:
    p = u_by_idx[idx]
    mx, my = uxform(p["acx"], p["acy"])
    am2 = p["area_pt2"] * (uscale ** 2)
    print(f"  U#{idx:02d}: mx={mx:7.1f} my={my:7.1f} est_area={am2:7.0f} m2 (pt2={p['area_pt2']:7.1f})")

# Save UMIST transform params
json.dump({"a": ua, "b": ub, "tx": utx, "ty": uty, "scale": uscale, "rot_deg": urot},
          open(f"{WORK}/umist_xform.json", "w"), indent=2)
