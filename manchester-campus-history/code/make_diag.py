#!/usr/bin/env python3
"""Diagnostic: render an overlay SVG/HTML comparing georeferenced UMIST & VUM 2004 PDF polygons
directly over 2026 Manchester OSM buildings so we can inspect EVERY single building alignment!"""
import json, math, os

WORK = "/Users/zhangqiyue/Desktop/room/manchester_merger_work"
C21 = "/Users/zhangqiyue/Desktop/room/campus21"
osm = json.load(open(f"{WORK}/osm_manchester_blds.json"))
u_polys = json.load(open(f"{WORK}/umist_pdf_polys.json"))
v_polys = json.load(open(f"{WORK}/vum_pdf_polys.json"))
ux = json.load(open(f"{WORK}/umist_xform.json"))
vx = json.load(open(f"{WORK}/vum_xform.json"))

def xf(params, px, py):
    x, y = px, -py
    return (params["a"]*x - params["b"]*y + params["tx"],
            params["b"]*x + params["a"]*y + params["ty"])

def ring_d(pts):
    if len(pts) < 3: return ""
    return "M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts) + "Z"

# Build diagnostic SVG covering x=[-550, 450], y=[-1000, 1000]
parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="-550 -1000 1000 2000" width="1200" height="2400" style="background:#f6f5f0">']
# 1. All OSM buildings in light gray
parts.append('<g fill="#d5d8da" stroke="#aeb4b8" stroke-width="0.6">')
for b in osm.values():
    if -560 <= b["cx"] <= 460 and -1010 <= b["cy"] <= 1010:
        d = "".join(ring_d(r) for r in b["outers"] + b["inners"])
        parts.append(f'<path d="{d}" fill-rule="evenodd"/>')
parts.append('</g>')

# 2. Georeferenced UMIST PDF polygons in translucent blue with idx labels
parts.append('<g fill="rgba(26,92,138,0.38)" stroke="#1a5c8a" stroke-width="1.2">')
for p in u_polys:
    if p["idx"] == 0 or p["area_pt2"] < 40: continue
    d = "".join(ring_d([xf(ux, x, y) for x, y in sp]) for sp in p["subpaths"])
    parts.append(f'<path d="{d}"/>')
parts.append('</g><g font-family="sans-serif" font-size="9" font-weight="700" fill="#0d3552" text-anchor="middle">')
for p in u_polys:
    if p["idx"] == 0 or p["area_pt2"] < 40: continue
    mx, my = xf(ux, p["cx"], p["cy"])
    parts.append(f'<text x="{mx:.1f}" y="{my:.1f}">U{p["idx"]}</text>')
parts.append('</g>')

# 3. Georeferenced VUM PDF polygons in translucent red with idx labels + VUM numbers
parts.append('<g fill="rgba(198,61,47,0.28)" stroke="#c63d2f" stroke-width="1.0">')
for p in v_polys:
    if p["area_pt2"] < 25: continue
    d = "".join(ring_d([xf(vx, x, y) for x, y in sp]) for sp in p["subpaths"])
    parts.append(f'<path d="{d}"/>')
parts.append('</g><g font-family="sans-serif" font-size="8.5" font-weight="700" fill="#8b1e14" text-anchor="middle">')
for num_s, (nx, ny) in vx["num_pos"].items():
    mx, my = xf(vx, nx, ny)
    parts.append(f'<text x="{mx:.1f}" y="{my:.1f}">#{num_s}</text>')
parts.append('</g>')

parts.append('</svg>')
svg_p = f"{WORK}/diag_overlay.svg"
open(svg_p, "w").write("\n".join(parts))

# Also write quick HTML wrapper and screenshot with Chrome so we can inspect with read_file!
html_p = f"{WORK}/diag_overlay.html"
open(html_p, "w").write(f'<!doctype html><html><body style="margin:0">{open(svg_p).read()}</body></html>')
print("Wrote", svg_p)
