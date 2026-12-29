#!/usr/bin/env python3
"""Check exact bounding boxes, overlaps, and spatial layout of candidate polygons for
SOAS, LSHTM, UCL, LSE, and KCL Strand (also generating quick diagnostic SVGs so we can
visually confirm every single polygon ID before building the final dataset!)."""
import json, math, os

BASE = "/Users/zhangqiyue/Desktop/room/london_manchester_work"
PARSED = os.path.join(BASE, "parsed")

bc = {c["id"]: c for c in json.load(open(f"{PARSED}/bloomsbury_catalog.json"))}
bg = json.load(open(f"{PARSED}/bloomsbury_geoms.json"))
sc = {c["id"]: c for c in json.load(open(f"{PARSED}/strand_catalog.json"))}
sg = json.load(open(f"{PARSED}/strand_geoms.json"))

def pip(pt, poly):
    x, y = pt
    inside = False
    n = len(poly)
    for i in range(n - 1):
        x1, y1 = poly[i]
        x2, y2 = poly[i + 1]
        if ((y1 > y) != (y2 > y)) and (x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-18) + x1):
            inside = not inside
    return inside

def in_geom(pt, g):
    if not any(pip(pt, r) for r in g["outers"]):
        return False
    if any(pip(pt, r) for r in g["inners"]):
        return False
    return True

def overlap_frac(g1, g2):
    # Sample vertices + centroid of g1 inside g2
    pts = [p for r in g1["outers"] for p in r[:-1]]
    if not pts: return 0.0
    hits = sum(1 for p in pts if in_geom(p, g2))
    return hits / len(pts)

def check_group(title, ids, cat, geoms):
    print(f"\n=== {title} ===")
    valid = [k for k in ids if k in cat]
    for k in valid:
        c = cat[k]
        pts = [p for r in geoms[k]["outers"] for p in r]
        lons = [p[0] for p in pts]; lats = [p[1] for p in pts]
        print(f"  {k:12s} {c['area']:7.1f}m2 L={c['levels']:2s} lat=[{min(lats):.5f},{max(lats):.5f}] lon=[{min(lons):.5f},{max(lons):.5f}] op={c['operator']!r} name={c['name']!r} addr={c['housenumber']} {c['street']}")
    print("  Overlaps (>15% vertices inside another):")
    for i, k1 in enumerate(valid):
        for k2 in valid:
            if k1 == k2: continue
            f = overlap_frac(geoms[k1], geoms[k2])
            if f > 0.15:
                print(f"    {k1} ({cat[k1]['name'] or cat[k1]['housenumber']}) -> {f*100:.0f}% inside {k2} ({cat[k2]['name'] or cat[k2]['housenumber']})")

check_group("SOAS & SENATE HOUSE", [
    "r11948662", "r1398551", "w875554592", "w40768584", "w331140098",
    "w161195701", "w161198499", "w32984618", "w557814862", "w557814848", "w877702982"
], bc, bg)

check_group("LSHTM & TAVISTOCK PLACE BLOCK", [
    "w413975405", "w137355516", "w51517070", "w670735837", "w670735844", "w271416259", "w1582841272", "w100266494"
], bc, bg)

check_group("UCL MAIN QUAD & IOE & GORDON/MAPLE OVERLAP CHECK", [
    "w680050665", "w50059489", "w50059498", "w50059492", "w50059493", "w877709713",
    "w877709709", "w847530492", "w40269405", "w50059831", "w90016554", "w681098584",
    "w863409196", "w51517608", "w789265602", "w868884091",
    "w849005554", "w27703085", "w27702973", "w27703173", "w27703147", "w27702997",
    "w27703019", "w802236338", "w802236339", "w681098586", "w383553353",
    "w1527797910", "w1527797911", "w238538152",
    "w1107194844", "w40770436", "w40253194", "w51517603", "w51517604", "w1050325492",
    "w40269406", "w953962864", "w1073532207", "w1050322259", "w749898376"
], bc, bg)

check_group("KCL STRAND HISTORIC SITE + BUSH HOUSE + SOMERSET HOUSE", [
    "r23096607", "w115809009", "w139515782", "w140088942", "w140088941",
    "w115809012", "w533831574", "w115809016", "w115809011", "w115809008",
    "w115809010", "w115809013", "w657183905", "w533831575", "w115809005", "w1366204934",
    "w25904239", "w445266955", "w386209466", "w386209467", "w445266956", "w386209468",
    "w181939041", "w174793675"
], sc, sg)

# Also draw a labeled diagnostic SVG of KCL Strand historic core + LSE core + SOAS/LSHTM so we can visually inspect every polygon ID!
def draw_diag(fname, cat, geoms, lon0, lat0, hw, hh, filter_fn=None):
    mx, my = 69300.0, 111320.0
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-hw} {-hh} {2*hw} {2*hh}" style="background:#f8f6f0;font-family:sans-serif">']
    for k, c in cat.items():
        x = (c["clon"] - lon0) * mx
        y = -(c["clat"] - lat0) * my
        if abs(x) > hw + 50 or abs(y) > hh + 50: continue
        if filter_fn and not filter_fn(c): continue
        g = geoms[k]
        d = []
        for r in g["outers"] + g["inners"]:
            pts = [((p[0]-lon0)*mx, -(p[1]-lat0)*my) for p in r]
            d.append("M" + " ".join(f"{px:.1f},{py:.1f}" for px, py in pts) + "Z")
        col = "#dde"
        if "lse" in (c["operator"]+" "+c["name"]).lower() or "economics" in (c["operator"]+" "+c["name"]).lower(): col = "#f5d0d0"
        elif "king" in (c["operator"]+" "+c["name"]).lower(): col = "#d0e5f5"
        elif "soas" in (c["operator"]+" "+c["name"]).lower(): col = "#f5e6c8"
        elif "hygiene" in (c["operator"]+" "+c["name"]).lower(): col = "#d0f5e0"
        elif "ucl" in (c["operator"]+" "+c["name"]).lower(): col = "#e0d4f5"
        elif c["building"] == "university": col = "#e8f0d0"
        parts.append(f'<path d="{" ".join(d)}" fill="{col}" fill-opacity="0.7" fill-rule="evenodd" stroke="#334" stroke-width="0.6"/>')
        lbl = f'{k} ({int(c["area"])})'
        if c["area"] >= 80:
            parts.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="4.5" text-anchor="middle" fill="#111">{lbl}</text>')
            if c["name"] or c["housenumber"]:
                sub = (c["name"] or (c["housenumber"]+" "+c["street"]))[:24]
                parts.append(f'<text x="{x:.1f}" y="{y+5:.1f}" font-size="3.6" text-anchor="middle" fill="#444">{sub}</text>')
    parts.append("</svg>")
    open(fname, "w").write("\n".join(parts))
    print(f"Wrote diagnostic SVG {fname}")

draw_diag(f"{PARSED}/diag_strand_kcl_lse.svg", sc, sg, -0.1160, 51.5135, 380, 340)
draw_diag(f"{PARSED}/diag_bloomsbury_soas_lshtm.svg", bc, bg, -0.1292, 51.5222, 260, 220)
draw_diag(f"{PARSED}/diag_bloomsbury_ucl_core.svg", bc, bg, -0.1325, 51.5245, 360, 320)
