#!/usr/bin/env python3
"""1. Search all Manchester OSM tiles for surviving historical UMIST & VUM buildings.
2. Georeference victoria.pdf (VUM ~2004) against surviving VUM landmarks."""
import json
import math
import os
import xml.etree.ElementTree as ET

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

# Parse all 6 Manchester main OSM tiles to find named buildings!
OSM_NODES = {}
OSM_WAYS = {}
OSM_RELS = []
for fn in ["manc.osm", "brook.osm", "west.osm", "east.osm", "south.osm", "southeast.osm"]:
    for ev, el in ET.iterparse(f"{C21}/{fn}", events=("end",)):
        t = el.tag
        if t == "node":
            OSM_NODES[el.attrib["id"]] = (float(el.attrib["lon"]), float(el.attrib["lat"]))
            el.clear()
        elif t == "way":
            wid = el.attrib["id"]
            nds, tags = [], {}
            for c in el:
                if c.tag == "nd": nds.append(c.attrib["ref"])
                elif c.tag == "tag": tags[c.attrib["k"]] = c.attrib["v"]
            if wid not in OSM_WAYS or (tags and not OSM_WAYS[wid][1]):
                OSM_WAYS[wid] = (nds, tags)
            el.clear()
        elif t == "relation":
            rid = el.attrib["id"]
            mems, tags = [], {}
            for c in el:
                if c.tag == "member": mems.append((c.attrib["type"], c.attrib["ref"], c.attrib.get("role", "")))
                elif c.tag == "tag": tags[c.attrib["k"]] = c.attrib["v"]
            if tags.get("type") == "multipolygon" and "building" in tags:
                OSM_RELS.append((rid, mems, tags))
            el.clear()

def stitch_ways(way_node_lists):
    segs = [list(w) for w in way_node_lists if len(w) >= 2]
    rings = []
    while segs:
        cur = segs.pop(0)
        if cur[0] == cur[-1] and len(cur) >= 4:
            rings.append(cur); continue
        changed = True
        while changed and cur[0] != cur[-1]:
            changed = False
            for idx, s in enumerate(segs):
                if s[0] == cur[-1]: cur.extend(s[1:]); segs.pop(idx); changed = True; break
                elif s[-1] == cur[-1]: cur.extend(list(reversed(s[:-1]))); segs.pop(idx); changed = True; break
                elif s[-1] == cur[0]: cur = s[:-1] + cur; segs.pop(idx); changed = True; break
                elif s[0] == cur[0]: cur = list(reversed(s[1:])) + cur; segs.pop(idx); changed = True; break
        if len(cur) >= 4 and cur[0] == cur[-1]:
            rings.append(cur)
    return rings

# Collect all named or North-Campus/Oxford-Road buildings in OSM
osm_blds = {}
for wid, (nds, tags) in OSM_WAYS.items():
    if "building" in tags and len(nds) >= 4 and nds[0] == nds[-1]:
        pts = [to_m(*OSM_NODES[n]) for n in nds if n in OSM_NODES]
        if len(pts) < 4: continue
        ar = poly_area(pts)
        cx, cy = poly_centroid(pts)
        if -1080 <= cx <= 1080 and -1080 <= cy <= 1080 and ar >= 50:
            osm_blds["w" + wid] = {
                "id": "w" + wid, "name": tags.get("name", ""), "old_name": tags.get("old_name", ""),
                "building": tags.get("building", ""), "levels": tags.get("building:levels", ""),
                "area": round(ar, 1), "cx": round(cx, 1), "cy": round(cy, 1),
                "outers": [[[round(x, 2), round(y, 2)] for x, y in pts]], "inners": []
            }

seen_r = set()
for rid, mems, tags in OSM_RELS:
    if rid in seen_r: continue
    seen_r.add(rid)
    outers = stitch_ways([OSM_WAYS[ref][0] for tp, ref, rl in mems if tp == "way" and rl in ("outer", "") and ref in OSM_WAYS])
    inners = stitch_ways([OSM_WAYS[ref][0] for tp, ref, rl in mems if tp == "way" and rl == "inner" and ref in OSM_WAYS])
    op = [[to_m(*OSM_NODES[n]) for n in r if n in OSM_NODES] for r in outers]
    ip = [[to_m(*OSM_NODES[n]) for n in r if n in OSM_NODES] for r in inners]
    op = [r for r in op if len(r) >= 4]
    ip = [r for r in ip if len(r) >= 4]
    if not op: continue
    ar = sum(poly_area(r) for r in op) - sum(poly_area(r) for r in ip)
    cx = sum(poly_centroid(r)[0] * poly_area(r) for r in op) / sum(poly_area(r) for r in op)
    cy = sum(poly_centroid(r)[1] * poly_area(r) for r in op) / sum(poly_area(r) for r in op)
    if -1080 <= cx <= 1080 and -1080 <= cy <= 1080 and ar >= 50:
        osm_blds["r" + rid] = {
            "id": "r" + rid, "name": tags.get("name", ""), "old_name": tags.get("old_name", ""),
            "building": tags.get("building", ""), "levels": tags.get("building:levels", ""),
            "area": round(ar, 1), "cx": round(cx, 1), "cy": round(cy, 1),
            "outers": [[[round(x, 2), round(y, 2)] for x, y in r] for r in op],
            "inners": [[[round(x, 2), round(y, 2)] for x, y in r] for r in ip],
        }

json.dump(osm_blds, open(f"{WORK}/osm_manchester_blds.json", "w"))
print(f"Total OSM buildings in 2160x2160m box: {len(osm_blds)}")

# Print ALL buildings in former UMIST North Campus box (cx in [-340, 120], cy in [-980, -450])
print("\n=== OSM buildings in former UMIST North Campus (cx in [-340,120], cy in [-980,-450]) ===")
nc = [b for b in osm_blds.values() if -340 <= b["cx"] <= 120 and -980 <= b["cy"] <= -450 and (b["name"] or b["area"] > 200)]
for b in sorted(nc, key=lambda x: (x["cy"], x["cx"])):
    print(f"  {b['id']:12s} area={b['area']:7.0f} lv={b['levels']:3s} cx={b['cx']:6.1f} cy={b['cy']:6.1f} name={b['name']!r} old={b['old_name']!r}")

# Print buildings in VUM / South-Central relevant named list (especially Schunck, Contact, Science Park, Hillel, St Peter, Hospital, etc.)
print("\n=== Named OSM buildings matching VUM 2004 items not in M01-M82 ===")
kw = ["schunck", "contact", "st peter", "peter", "hillel", "mosque", "ambrose", "royal infirmary", "eye hospital", "st mary", "science park", "burlington", "linac", "maths", "moberly", "refectory", "precinct", "tuer", "muriel", "stott", "car park", "multi-storey", "grosvenor", "bowden", "ronson", "faraday", "pariser", "mill", "ferranti", "barnes", "wright", "moffat", "paper", "fairbairn", "bainbridge", "lambert", "fairfield", "chandos", "echoes", "materials", "management", "booth", "kilburn", "crawford", "prospect"]
for b in sorted(osm_blds.values(), key=lambda x: x["cy"]):
    nm = (b["name"] + " " + b["old_name"]).lower()
    if any(k in nm for k in kw):
        print(f"  {b['id']:12s} area={b['area']:7.0f} lv={b['levels']:3s} cx={b['cx']:6.1f} cy={b['cy']:6.1f} name={b['name']!r} old={b['old_name']!r}")
