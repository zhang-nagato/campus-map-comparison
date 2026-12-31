#!/usr/bin/env python3
"""Merge all 16 OSM tiles in raw/tiles/*.osm (deduplicating nodes, ways, relations)
into unified indexed building polygons, college/campus sites, and landmarks for University of Oxford auditing."""
import glob
import json
import math
import os
import xml.etree.ElementTree as ET

BASE = "/Users/zhangqiyue/Desktop/room/oxford_manchester_work"
RAW = os.path.join(BASE, "raw")
TILES_DIR = os.path.join(RAW, "tiles")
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
            rings.append(cur)
            continue
        changed = True
        while changed and cur[0] != cur[-1]:
            changed = False
            for idx, s in enumerate(segs):
                if s[0] == cur[-1]:
                    cur.extend(s[1:])
                    segs.pop(idx)
                    changed = True
                    break
                elif s[-1] == cur[-1]:
                    cur.extend(list(reversed(s[:-1])))
                    segs.pop(idx)
                    changed = True
                    break
                elif s[-1] == cur[0]:
                    cur = s[:-1] + cur
                    segs.pop(idx)
                    changed = True
                    break
                elif s[0] == cur[0]:
                    cur = list(reversed(s[1:])) + cur
                    segs.pop(idx)
                    changed = True
                    break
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
                if len(nds) < len(old_n):
                    nds = old_n
                m = dict(old_t)
                m.update(tags)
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
                if len(mems) < len(old_m):
                    mems = old_m
                m = dict(old_t)
                m.update(tags)
                rels_map[rid] = (mems, m)
            else:
                rels_map[rid] = (mems, tags)
            el.clear()

lon0, lat0 = -1.2535, 51.7552
mx, my = wgs84_m_per_deg(lat0)

# Extract university / college site polygons (for grouping buildings by college/department site!)
sites = []
for rid, (mems, tags) in rels_map.items():
    if "building" in tags:
        continue
    am = tags.get("amenity", "")
    op = tags.get("operator", "").lower()
    nm = tags.get("name", "")
    if am in ("university", "college") or "university of oxford" in op or "college" in nm.lower() or "science area" in nm.lower() or "observatory quarter" in nm.lower():
        ow = [ways[ref][0] for tp, ref, role in mems if tp == "way" and role in ("outer", "") and ref in ways]
        iw = [ways[ref][0] for tp, ref, role in mems if tp == "way" and role == "inner" and ref in ways]
        oc = [[nodes[n] for n in r if n in nodes] for r in stitch_ways(ow, allow_close_open=True)]
        ic = [[nodes[n] for n in r if n in nodes] for r in stitch_ways(iw, allow_close_open=False)]
        oc = [c for c in oc if len(c) >= 4]
        if not oc:
            continue
        area = sum(ring_area_m2(c, lon0, lat0, mx, my) for c in oc) - sum(ring_area_m2(c, lon0, lat0, mx, my) for c in ic if len(c) >= 4)
        all_pts = [p for c in oc for p in c]
        sites.append({
            "id": f"r{rid}", "name": nm, "amenity": am, "operator": tags.get("operator", ""),
            "area": round(area, 1),
            "clon": round(sum(p[0] for p in all_pts) / len(all_pts), 6),
            "clat": round(sum(p[1] for p in all_pts) / len(all_pts), 6),
            "outers": oc, "inners": ic,
        })

for wid, (nds, tags) in ways.items():
    if "building" in tags:
        continue
    am = tags.get("amenity", "")
    op = tags.get("operator", "").lower()
    nm = tags.get("name", "")
    if len(nds) >= 4 and nds[0] == nds[-1]:
        if am in ("university", "college") or "university of oxford" in op or ("college" in nm.lower() and "school" not in nm.lower()) or "science area" in nm.lower() or "radcliffe observatory" in nm.lower() or "iffley road" in nm.lower():
            coords = [nodes[n] for n in nds if n in nodes]
            if len(coords) < 4:
                continue
            area = ring_area_m2(coords, lon0, lat0, mx, my)
            sites.append({
                "id": f"w{wid}", "name": nm, "amenity": am, "operator": tags.get("operator", ""),
                "area": round(area, 1),
                "clon": round(sum(p[0] for p in coords[:-1]) / (len(coords) - 1), 6),
                "clat": round(sum(p[1] for p in coords[:-1]) / (len(coords) - 1), 6),
                "outers": [coords], "inners": [],
            })

sites.sort(key=lambda x: -x["area"])
json.dump(sites, open(os.path.join(PARSED, "oxford_sites.json"), "w"), ensure_ascii=False)
with open(os.path.join(PARSED, "audit_oxford_sites.txt"), "w") as f:
    f.write(f"OXFORD UNIVERSITY / COLLEGE SITES ({len(sites)})\n")
    for s in sites:
        f.write(f"{s['id']:12s} {s['area']:9.0f}m2 ({s['clat']:.5f},{s['clon']:.5f}) [{s['amenity']:10s}] op={s['operator'][:24]!r} name={s['name']!r}\n")

# Extract all buildings
blds = {}
used_rel_ways = set()

for rid, (mems, tags) in rels_map.items():
    if "building" not in tags:
        continue
    ow = [ways[ref][0] for tp, ref, role in mems if tp == "way" and role in ("outer", "") and ref in ways]
    iw = [ways[ref][0] for tp, ref, role in mems if tp == "way" and role == "inner" and ref in ways]
    outers = stitch_ways(ow)
    inners = stitch_ways(iw)
    if not outers:
        continue
    for tp, ref, role in mems:
        if tp == "way" and role in ("outer", ""):
            used_rel_ways.add(ref)
    oc = [[nodes[n] for n in r if n in nodes] for r in outers]
    ic = [[nodes[n] for n in r if n in nodes] for r in inners]
    oc = [c for c in oc if len(c) >= 4]
    ic = [c for c in ic if len(c) >= 4]
    if not oc:
        continue
    area = sum(ring_area_m2(c, lon0, lat0, mx, my) for c in oc) - sum(ring_area_m2(c, lon0, lat0, mx, my) for c in ic)
    all_pts = [p for c in oc for p in c]
    blds[f"r{rid}"] = {
        "id": f"r{rid}", "area": round(area, 1),
        "clon": round(sum(p[0] for p in all_pts) / len(all_pts), 6),
        "clat": round(sum(p[1] for p in all_pts) / len(all_pts), 6),
        "tags": tags, "outers": oc, "inners": ic,
    }

for wid, (nds, tags) in ways.items():
    if "building" not in tags:
        continue
    if len(nds) < 4 or nds[0] != nds[-1]:
        continue
    coords = [nodes[n] for n in nds if n in nodes]
    if len(coords) < 4:
        continue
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
json.dump(cat, open(os.path.join(PARSED, "oxford_catalog.json"), "w"), ensure_ascii=False, indent=1)
json.dump(geoms, open(os.path.join(PARSED, "oxford_geoms.json"), "w"))

# Audit named/university/college buildings in central Oxford box (2,280 x 2,160 m + margin)
ox_box = [
    c for c in cat
    if not c["in_rel"]
    and 51.7450 <= c["clat"] <= 51.7660
    and -1.2715 <= c["clon"] <= -1.2360
    and (
        c["name"]
        or "oxford" in c["operator"].lower()
        or c["building"] in ("university", "college", "dormitory", "library", "museum", "sports_centre", "chapel")
    )
]
with open(os.path.join(PARSED, "audit_oxford_named.txt"), "w") as f:
    f.write(f"OXFORD CENTRAL NAMED / UNI / COLLEGE BUILDINGS ({len(ox_box)} of {len(cat)} total)\n")
    for c in ox_box:
        f.write(f"{c['id']:12s} {c['area']:7.0f}m2 L={c['levels']:3s} ({c['clat']:.5f},{c['clon']:.5f}) [{c['building']:11s}] op={c['operator'][:20]!r} name={c['name']!r} addr={c['housenumber']} {c['street']}\n")

print(f"\nMERGED SUCCESS: {len(nodes):,} nodes, {len(ways):,} ways, {len(cat):,} buildings, {len(sites)} sites -> audit_oxford_named ({len(ox_box)})")
