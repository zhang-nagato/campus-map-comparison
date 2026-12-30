#!/usr/bin/env python3
"""Diagnostic script: check overlaps, inner rings, and exact polygon geometry for
Imperial, RCM, RCA, Jay Mews, and V&A / NHM / Science Museum / Royal Albert Hall."""
from html import escape
import json
import math

BASE = "/Users/zhangqiyue/Desktop/room/sk_manchester_work"
cat = json.load(open(f"{BASE}/parsed/sk_catalog.json"))
geoms = json.load(open(f"{BASE}/parsed/sk_geoms.json"))
by_id = {c["id"]: c for c in cat}

def wgs84_ll(lat_deg):
    a = 6378137.0
    e2 = 0.0066943799901413165
    phi = math.radians(lat_deg)
    s, c = math.sin(phi), math.cos(phi)
    d = math.sqrt(1.0 - e2 * s * s)
    return math.radians(1.0) * a / d * c, math.radians(1.0) * a * (1.0 - e2) / (d ** 3)

# 1. Inspect inner rings & parts of major museums + Imperial + RCM + RCA
check_ids = [
    "r29795", "w24436446", "w27765411", "w372860405",
    "w110085228", "w110085221", "w110085217", "w110085229", "w110085224",
    "r37787", "w110085215", "w110085233", "w110085222", "w110085226",
    "w134451199", "w134451201", "w6143074", "w102050789", "w374738358",
    "w110085234", "w110085230", "w110085223", "w110085216", "w110085219",
    "w110085220", "w110085218", "w98631141", "w228595344", "w788526940",
    "w154199572", "w640484005", "w640491388", "w788153046", "w109577446",
    "w27765400", "w479275674", "w640976478", "w479275680", "w479275682", "w640976477",
    "w438951124", "w195776683", "w205276847", "w117010286", "w117010283",
]
print("=== GEOMETRY STRUCTURE CHECK ===")
for cid in check_ids:
    if cid not in geoms:
        print(f"MISSING {cid}")
        continue
    g = geoms[cid]
    c = by_id[cid]
    print(f"  {cid:11s} area={g['area']:8.1f}m2 outers={len(g['outers'])} inners={len(g['inners'])} L={c['levels']:3s} name={c['name']!r}")

# 2. Check all polygons (including PARTs) around NHM, V&A, Science Museum
print("\n=== MUSEUM SUB-POLYGONS / PARTS (51.4948..51.4980, -0.1795..-0.1705) ===")
m_polys = [c for c in cat if 51.4948 <= c["clat"] <= 51.4980 and -0.1795 <= c["clon"] <= -0.1705 and c["area"] >= 150]
for c in sorted(m_polys, key=lambda x: -x["area"])[:45]:
    pt = "PART" if c["is_part"] else ("INREL" if c["in_rel"] else "BLD")
    print(f"  {c['id']:11s} {pt:5s} {c['area']:8.1f}m2 inners={len(geoms[c['id']]['inners'])} ({c['clat']:.5f},{c['clon']:.5f}) b={c['building'] or c['bpart']:10s} name={c['name']!r}")

# 3. Check ALL polygons around RCM & Jay Mews & Imperial North-West (51.4985..51.5016, -0.1802..-0.1760)
print("\n=== RCM + RCA + JAY MEWS + NW IMPERIAL ALL POLYGONS (incl. unnamed/small) ===")
sub = [c for c in cat if 51.4985 <= c["clat"] <= 51.5016 and -0.1802 <= c["clon"] <= -0.1760 and not c["is_part"] and c["area"] >= 25]
for c in sorted(sub, key=lambda x: (-round(x["clat"],4), x["clon"])):
    print(f"  {c['id']:11s} {c['area']:7.1f}m2 L={c['levels']:3s} ({c['clat']:.5f},{c['clon']:.5f}) b={c['building']:11s} op={c['operator']!r} name={c['name']!r} addr={c['housenumber']} {c['street']}")

# 4. Generate a debug SVG of the entire Imperial + RCM + RCA + Museums core with OSM IDs drawn on every building!
lon0, lat0 = -0.1755, 51.4988
kx, ky = wgs84_ll(lat0)
def xy(p): return ((p[0]-lon0)*kx, (lat0-p[1])*ky)

parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="-520 -400 1040 820" style="background:#f8f6f0">']
for c in cat:
    if c["is_part"]: continue
    if not (51.4950 <= c["clat"] <= 51.5022 and -0.1810 <= c["clon"] <= -0.1695): continue
    g = geoms[c["id"]]
    ds = []
    for r in g["outers"] + g["inners"]:
        pts = [xy(p) for p in r]
        ds.append("M" + " ".join(f"{x:.1f},{y:.1f}" for x,y in pts) + "Z")
    fill = "#cde" if c["building"]=="university" else ("#edd" if "museum" in c["name"].lower() or "albert hall" in c["name"].lower() else ("#dce" if c["building"]=="dormitory" else "#e4e0d8"))
    parts.append(f'<path d="{"".join(ds)}" fill="{fill}" stroke="#555" stroke-width="0.7" fill-rule="evenodd"/>')
    if c["area"] >= 90:
        cx, cy = xy((c["clon"], c["clat"]))
        lbl = f"{c['id']}"
        lbl2 = (c["name"] or c["housenumber"] + " " + c["street"])[:18]
        parts.append(f'<text x="{cx:.1f}" y="{cy:.1f}" font-size="5.2" text-anchor="middle" fill="#111" font-family="sans-serif">{escape(lbl)}</text>')
        if lbl2.strip():
            parts.append(f'<text x="{cx:.1f}" y="{cy+5.5:.1f}" font-size="4.4" text-anchor="middle" fill="#900" font-family="sans-serif">{escape(lbl2)}</text>')
parts.append('</svg>')
open(f"{BASE}/parsed/debug_core.svg", "w").write("\n".join(parts))
print("Wrote debug_core.svg")
