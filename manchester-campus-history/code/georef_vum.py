#!/usr/bin/env python3
"""Extract numbered markers & roof polygons from victoria_qdf.pdf, georeference VUM (~2004)
against surviving Manchester 2026 OSM buildings, and map all 1..70 VUM buildings."""
import json
import math
import re

WORK = "/Users/zhangqiyue/Desktop/room/manchester_merger_work"
C21 = "/Users/zhangqiyue/Desktop/room/campus21"

LON0, LAT0 = -2.23152, 53.46807
def wgs84_ll(lon_deg, lat_deg):
    a = 6378137.0; e2 = 0.0066943799901413165
    phi = math.radians(lat_deg); s, c = math.sin(phi), math.cos(phi)
    d = math.sqrt(1.0 - e2 * s * s)
    return math.radians(1.0) * a / d * c, math.radians(1.0) * a * (1.0 - e2) / (d ** 3)
KX, KY = wgs84_ll(LON0, LAT0)
def to_m(lon, lat): return ((lon - LON0) * KX, (LAT0 - lat) * KY)
def poly_area(pts):
    if len(pts) < 3: return 0.0
    s = 0.0; n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return abs(s) * 0.5
def poly_centroid(pts):
    if len(pts) < 3: return (0.0, 0.0)
    a = cx = cy = 0.0; n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]; x1, y1 = pts[(i + 1) % n]
        cr = x0 * y1 - x1 * y0
        a += cr; cx += (x0 + x1) * cr; cy += (y0 + y1) * cr
    if abs(a) < 1e-9:
        return (sum(p[0] for p in pts)/n, sum(p[1] for p in pts)/n)
    return (cx / (3.0 * a), cy / (3.0 * a))

# Extract text positions of numbers 1..70 in victoria_qdf.pdf page 1!
raw_v = open(f"{WORK}/pdf_qdf/victoria_qdf.pdf", "rb").read()
v_streams = re.findall(rb"stream\r?\n(.*?)\r?\nendstream", raw_v, re.S)
v_p1 = "\n".join(s.decode("latin1", errors="ignore") for s in v_streams[1:9])

# Find BT ... ET text blocks with Tm / Td and Tj / TJ
num_pos = {}
for blk in re.findall(r"BT(.*?)ET", v_p1, re.S):
    # Track Tm or Td coordinates
    cur_x, cur_y = 0.0, 0.0
    for line in blk.splitlines():
        m_tm = re.search(r"([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+Tm", line)
        if m_tm:
            cur_x, cur_y = float(m_tm.group(5)), float(m_tm.group(6))
        m_td = re.search(r"([-\d.]+)\s+([-\d.]+)\s+T[dD]", line)
        if m_td:
            cur_x += float(m_td.group(1)); cur_y += float(m_td.group(2))
        # Extract strings
        strs = re.findall(r"\(([^()]*)\)", line)
        txt = "".join(strs).strip()
        if txt.isdigit() and 1 <= int(txt) <= 70 and cur_y > 100:
            # Exclude scale bar numbers 0, 50, 100, 150 near bottom left (x<160, y<200)
            if cur_x < 160 and cur_y < 210:
                continue
            num_pos[int(txt)] = (round(cur_x, 1), round(cur_y, 1))

print(f"Found {len(num_pos)} numbered VUM markers on Page 1:")
for k in sorted(num_pos):
    print(f"  #{k:2d}: pdf=({num_pos[k][0]:5.1f}, {num_pos[k][1]:5.1f})")

# Load surviving Manchester 2026 centroids
c_data = json.load(open(f"{C21}/data.json"))
m_data = [r for r in c_data if r["id"].startswith("M")]
O = {**json.load(open(f"{C21}/manc.json")), **json.load(open(f"{C21}/brook.json"))}
U_OFF = json.load(open(f"{C21}/official.json"))
m_geom = {}
for r in m_data:
    if r["id"] in ("M83", "M84"): continue
    objs = [U_OFF[i] for i in r["official"].split("+")] if r["method"] == "校图估算" else [O[("r" if "relation/" in u else "") + u.split("/")[-1]] for u in r["edges"] if "openstreetmap" in u]
    outers = [[to_m(x, y) for x, y in ring] for ob in objs for ring in ob["outer"]]
    tot_a = sum(poly_area(p) for p in outers)
    cx = sum(poly_centroid(p)[0] * poly_area(p) for p in outers) / tot_a
    cy = sum(poly_centroid(p)[1] * poly_area(p) for p in outers) / tot_a
    m_geom[r["id"]] = (cx, cy, r["val"], r["name"])

# Match VUM roof polygons to nearest VUM numbers!
v_polys = json.load(open(f"{WORK}/vum_pdf_polys.json"))
for p in v_polys:
    sp = max(p["subpaths"], key=lambda r: poly_area(r))
    p["acx"], p["acy"] = poly_centroid(sp)

# First fit similarity transform using clean standalone VUM landmarks where number sits right inside building!
# VUM# -> 2026 M_ID
ctrl_map = [
    (70, "M82", "Aquatics Centre"),
    (6,  "M22", "Dental Hospital"),
    (7,  "M23", "Music & Drama (Martin Harris)"),
    (8,  "M24", "Coupland 1"),
    (9,  "M25", "Manchester Museum"),
    (11, "M29", "John Owens"),
    (16, "M28", "Coupland 3"),
    (18, "M36", "Main Library"),
    (22, "M45", "Mansfield Cooper"),
    (24, "M47", "Arts (Samuel Alexander)"),
    (25, "M48", "Students Union"),
    (26, "M58", "The Academy"),
    (28, "M57", "Humanities (Ellen Wilkinson)"),
    (30, "M56", "AQA"),
    (32, "M63", "Grove House"),
    (35, "M64", "Whitworth Art Gallery"),
    (36, "M13", "Crawford House"),
    (38, "M20", "Kilburn"),
    (39, "M21", "IT Building"),
    (42, "M33", "Williamson"),
    (43, "M34", "Roscoe"),
    (44, "M35", "Schuster"),
    (45, "M39", "Simon"),
    (46, "M40", "Zochonis"),
    (47, "M41", "Chemistry"),
    (48, "M49", "William Kay House"),
    (49, "M50", "Dover Street Bldg"),
    (51, "M54", "Holy Name Church"),
    (52, "M52", "Vaughan House"),
    (54, "M59", "Stopford Building"),
    (55, "M60", "Horniman House"),
    (56, "M42", "Dryden St Nursery"),
    (65, "M15", "Prospect House"),
    (67, "M61", "Manchester Innovations (Incubator)"),
]

def fit_similarity(pairs):
    n = len(pairs)
    sx = sy = sX = sY = sxx = syy = sxX = syY = sxY = syX = 0.0
    for (px, py), (X, Y), _ in pairs:
        x, y = px, -py
        sx += x; sy += y; sX += X; sY += Y
        sxx += x*x; syy += y*y
        sxX += x*X; syY += y*Y; sxY += x*Y; syX += y*X
    S = sxx + syy
    A = [[S,0,sx,sy,sxX+syY],[0,S,-sy,sx,sxY-syX],[sx,-sy,n,0,sX],[sy,sx,0,n,sY]]
    for i in range(4):
        piv = max(range(i,4), key=lambda r: abs(A[r][i]))
        A[i], A[piv] = A[piv], A[i]
        for r in range(i+1,4):
            f = A[r][i]/A[i][i]
            for c in range(i,5): A[r][c] -= f*A[i][c]
    sol = [0.0]*4
    for i in range(3,-1,-1):
        sol[i] = (A[i][4] - sum(A[i][c]*sol[c] for c in range(i+1,4))) / A[i][i]
    a, b, tx, ty = sol
    scale = math.hypot(a, b)
    rot_deg = math.degrees(math.atan2(b, a))
    def xform(px, py):
        x, y = px, -py
        return (a*x - b*y + tx, b*x + a*y + ty)
    return (a, b, tx, ty, scale, rot_deg, xform)

# Use the number positions first to get initial fit, then refine using polygon centroids!
init_pairs = [(num_pos[vno], m_geom[mid][:2], nm) for vno, mid, nm in ctrl_map if vno in num_pos]
a, b, tx, ty, sc, rot, xf = fit_similarity(init_pairs)
print(f"\n=== VUM Initial Fit (from {len(init_pairs)} number markers): scale={sc:.4f} m/pt (area={sc**2:.4f} m2/pt2), rot={rot:.2f} deg ===")
errs = []
for vno, mid, nm in ctrl_map:
    if vno not in num_pos: continue
    ex, ey = xf(*num_pos[vno])
    mx, my = m_geom[mid][:2]
    err = math.hypot(ex - mx, ey - my)
    errs.append((err, vno, mid, nm, ex - mx, ey - my))
print(f"Median error: {sorted(e[0] for e in errs)[len(errs)//2]:.1f} m, Mean error: {sum(e[0] for e in errs)/len(errs):.1f} m")
for err, vno, mid, nm, dx, dy in sorted(errs, reverse=True)[:10]:
    print(f"  V#{vno:2d} ({mid} {nm:24s}): err={err:5.1f} m (dx={dx:+5.1f}, dy={dy:+5.1f})")

# Now inspect the DEMOLISHED / REPLACED VUM buildings (1, 2, 3, 4, 14, 15, 17, 19, 20, 21, 29, 31, 37, 40, 41, 57, 62, 63, 64, 66)!
print("\n=== VUM 2004 PDF Roof Polygons near key demolished/changed VUM buildings ===")
special_v = [1, 2, 3, 4, 5, 14, 15, 17, 19, 20, 21, 29, 31, 37, 40, 41, 57, 62, 63, 64, 66]
for vno in special_v:
    if vno not in num_pos:
        print(f"  V#{vno:2d}: NO NUMBER POSITION")
        continue
    nx, ny = num_pos[vno]
    mx, my = xf(nx, ny)
    # Find nearest roof polygons in PDF space
    cands = sorted([(math.hypot(p["acx"] - nx, p["acy"] - ny), p) for p in v_polys if p["area_pt2"] > 25], key=lambda t: t[0])[:3]
    c_str = ", ".join(f"P#{p['idx']}(d={d:.1f}pt, est={p['area_pt2']*sc*sc:.0f}m2)" for d, p in cands)
    print(f"  V#{vno:2d} pdf=({nx:5.1f},{ny:5.1f}) -> m=({mx:6.1f},{my:6.1f}) | nearest: {c_str}")

json.dump({"a": a, "b": b, "tx": tx, "ty": ty, "scale": sc, "rot_deg": rot, "num_pos": num_pos},
          open(f"{WORK}/vum_xform.json", "w"), indent=2)
