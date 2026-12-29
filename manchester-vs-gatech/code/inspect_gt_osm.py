#!/usr/bin/env python3
"""Merge all 16 OSM tiles in raw/tiles/*.osm (deduplicating nodes, ways, relations)
into unified indexed building polygons and campus boundaries for Georgia Tech auditing."""
import glob
import json
import math
import os
import xml.etree.ElementTree as ET

BASE = "/Users/zhangqiyue/Desktop/room/gt_manchester_work"
TILES_DIR = os.path.join(BASE, "raw", "tiles")
PARSED = os.path.join(BASE, "parsed")
os.makedirs(PARSED, exist_ok=True)

def wgs84_m_per_deg(lat_deg):
    a = 6378137.0
    e2 = 0.0066943799901413165
    phi = math.radians(lat_deg)
    s, c = math.sin(phi), math.cos(phi)
    denom = math.sqrt(1.0 - e2 * s * s)
    M = a * (1.0 - e2) / (denom ** 3)
    N = a / denom
    return math.radians(1.0) * N * c, math.radians(1.0) * M

def ring_area_m2(coords, lon0, lat0, mx, my):
    if len(coords) < 3:
        return 0.0
    pts = [((lon - lon0) * mx, (lat - lat0) * my) for lon, lat in coords]
    s = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return abs(s) * 0.5

def stitch_ways(way_node_lists, allow_close_open=False):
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
        elif allow_close_open and len(cur) >= 6:
            rings.append(cur + [cur[0]])
    return rings

nodes, ways, rels_map = {}, {}, {}
for p in sorted(glob.glob(os.path.join(TILES_DIR, "*.osm"))):
    print(f"Reading {os.path.basename(p)} ({os.path.getsize(p):,} bytes)...")
    for ev, el in ET.iterparse(p, events=("end",)):
        t = el.tag
        if t == "node":
            nodes[el.attrib["id"]] = (float(el.attrib["lon"]), float(el.attrib["lat"]))
            el.clear()
        elif t == "way":
            wid = el.attrib["id"]
            nds = [c.attrib["ref"] for c in el if c.tag == "nd"]
            tags = {c.attrib["k"]: c.attrib["v"] for c in el if c.tag == "tag"}
            if wid in ways:
                old_n, old_t = ways[wid]
                if len(nds) < len(old_n): nds = old_n
                m = dict(old_t); m.update(tags)
                ways[wid] = (nds, m)
            else:
                ways[wid] = (nds, tags)
            el.clear()
        elif t == "relation":
            rid = el.attrib["id"]
            mems = [(c.attrib["type"], c.attrib["ref"], c.attrib.get("role", "")) for c in el if c.tag == "member"]
            tags = {c.attrib["k"]: c.attrib["v"] for c in el if c.tag == "tag"}
            if rid in rels_map:
                old_m, old_t = rels_map[rid]
                if len(mems) < len(old_m): mems = old_m
                m = dict(old_t); m.update(tags)
                rels_map[rid] = (mems, m)
            else:
                rels_map[rid] = (mems, tags)
            el.clear()

lon0, lat0 = -84.3970, 33.7760
mx, my = wgs84_m_per_deg(lat0)

# Inspect university boundary relations/ways
print("\n=== UNIVERSITY / CAMPUS BOUNDARIES IN OSM ===")
for rid, (mems, tags) in rels_map.items():
    if tags.get("amenity") == "university" or "georgia" in tags.get("name", "").lower() or "tech" in tags.get("name", "").lower():
        if "building" not in tags and tags.get("type") in ("multipolygon", "boundary", "site"):
            ow = [ways[ref][0] for tp, ref, role in mems if tp == "way" and role in ("outer", "") and ref in ways]
            iw = [ways[ref][0] for tp, ref, role in mems if tp == "way" and role == "inner" and ref in ways]
            oc = [[nodes[n] for n in r if n in nodes] for r in stitch_ways(ow, allow_close_open=True)]
            ic = [[nodes[n] for n in r if n in nodes] for r in stitch_ways(iw, allow_close_open=False)]
            area = sum(ring_area_m2(c, lon0, lat0, mx, my) for c in oc if len(c) >= 4) - sum(ring_area_m2(c, lon0, lat0, mx, my) for c in ic if len(c) >= 4)
            print(f"  REL r{rid}: name={tags.get('name')!r}, amenity={tags.get('amenity')!r}, type={tags.get('type')!r}, area={area:,.0f} m2 ({area/4046.86:.1f} ac)")
for wid, (nds, tags) in ways.items():
    if tags.get("amenity") == "university":
        coords = [nodes[n] for n in nds if n in nodes]
        area = ring_area_m2(coords, lon0, lat0, mx, my) if len(coords) >= 4 else 0
        print(f"  WAY w{wid}: name={tags.get('name')!r}, area={area:,.0f} m2 ({area/4046.86:.1f} ac)")

blds = {}
used_rel_ways = set()

for rid, (mems, tags) in rels_map.items():
    if "building" not in tags: continue
    ow = [ways[ref][0] for tp, ref, role in mems if tp == "way" and role in ("outer", "") and ref in ways]
    iw = [ways[ref][0] for tp, ref, role in mems if tp == "way" and role == "inner" and ref in ways]
    outers = stitch_ways(ow)
    inners = stitch_ways(iw)
    if not outers: continue
    for tp, ref, role in mems:
        if tp == "way" and role in ("outer", ""): used_rel_ways.add(ref)
    oc = [[nodes[n] for n in r if n in nodes] for r in outers]
    ic = [[nodes[n] for n in r if n in nodes] for r in inners]
    oc = [c for c in oc if len(c) >= 4]
    ic = [c for c in ic if len(c) >= 4]
    if not oc: continue
    area = sum(ring_area_m2(c, lon0, lat0, mx, my) for c in oc) - sum(ring_area_m2(c, lon0, lat0, mx, my) for c in ic)
    all_pts = [p for c in oc for p in c]
    blds[f"r{rid}"] = {
        "id": f"r{rid}", "area": round(area, 1),
        "clon": round(sum(p[0] for p in all_pts) / len(all_pts), 6),
        "clat": round(sum(p[1] for p in all_pts) / len(all_pts), 6),
        "tags": tags, "outers": oc, "inners": ic,
    }

for wid, (nds, tags) in ways.items():
    if "building" not in tags: continue
    if len(nds) < 4 or nds[0] != nds[-1]: continue
    coords = [nodes[n] for n in nds if n in nodes]
    if len(coords) < 4: continue
    area = ring_area_m2(coords, lon0, lat0, mx, my)
    blds[f"w{wid}"] = {
        "id": f"w{wid}", "area": round(area, 1),
        "clon": round(sum(p[0] for p in coords[:-1]) / (len(coords) - 1), 6),
        "clat": round(sum(p[1] for p in coords[:-1]) / (len(coords) - 1), 6),
        "tags": tags, "outers": [coords], "inners": [],
        "in_rel": wid in used_rel_ways,
    }

cat, geoms = [], {}
for k, v in blds.items():
    geoms[k] = {"outers": v["outers"], "inners": v["inners"], "area": v["area"]}
    t = v["tags"]
    cat.append({
        "id": k, "area": v["area"], "clon": v["clon"], "clat": v["clat"],
        "name": t.get("name", ""), "alt_name": t.get("alt_name", ""),
        "short_name": t.get("short_name", ""), "operator": t.get("operator", ""),
        "building": t.get("building", ""), "amenity": t.get("amenity", ""),
        "levels": t.get("building:levels", ""), "height": t.get("height", ""),
        "housenumber": t.get("addr:housenumber", ""), "street": t.get("addr:street", ""),
        "ref": t.get("ref", ""), "in_rel": v.get("in_rel", False),
    })
cat.sort(key=lambda x: -x["area"])
json.dump(cat, open(os.path.join(PARSED, "gt_catalog.json"), "w"), ensure_ascii=False, indent=1)
json.dump(geoms, open(os.path.join(PARSED, "gt_geoms.json"), "w"))

# Named / university buildings audit across Georgia Tech + Tech Square + Science Square + GTRI
gt = [
    c for c in cat
    if not c["in_rel"]
    and (
        c["name"]
        or c["ref"]
        or c["building"] in ("university", "dormitory", "college", "stadium", "grandstand", "library", "parking", "sports_centre")
        or "georgia" in c["operator"].lower()
        or "tech" in c["operator"].lower()
    )
    and 33.7660 <= c["clat"] <= 33.7885
    and -84.4140 <= c["clon"] <= -84.3830
]

with open(os.path.join(PARSED, "audit_gt_all.txt"), "w") as f:
    f.write(f"GEORGIA TECH AREA NAMED/UNI BUILDINGS ({len(gt)} rows of {len(cat)} total)\n")
    for c in gt:
        if c["area"] >= 100 or c["ref"]:
            f.write(f"{c['id']:11s} {c['area']:7.0f}m2 L={c['levels']:3s} ref={c['ref']:6s} ({c['clat']:.5f},{c['clon']:.5f}) [{c['building']:11s}] op={c['operator'][:14]!r} name={c['name']!r} addr={c['housenumber']} {c['street']}\n")

print(f"\nMERGED SUCCESS: {len(nodes):,} nodes, {len(ways):,} ways, {len(cat):,} buildings -> audit_gt_all ({len(gt)})")
