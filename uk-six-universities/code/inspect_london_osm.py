#!/usr/bin/env python3
"""Parse bloomsbury.osm and strand.osm into indexed building polygons (with WGS84 shoelace area,
inner-ring courtyard subtraction, bounding boxes, centroids, levels, operator/name/addr tags)
for accurate auditing against official UCL, SOAS, LSHTM, LSE, and KCL Strand campus maps."""
import json
import math
import os
import xml.etree.ElementTree as ET
from collections import defaultdict

BASE = "/Users/zhangqiyue/Desktop/room/london_manchester_work"
RAW = os.path.join(BASE, "raw")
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

def stitch_ways(way_node_lists):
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
                    cur.extend(s[1:]); segs.pop(idx); changed = True; break
                elif s[-1] == cur[-1]:
                    cur.extend(list(reversed(s[:-1]))); segs.pop(idx); changed = True; break
                elif s[-1] == cur[0]:
                    cur = s[:-1] + cur; segs.pop(idx); changed = True; break
                elif s[0] == cur[0]:
                    cur = list(reversed(s[1:])) + cur; segs.pop(idx); changed = True; break
        if len(cur) >= 4 and cur[0] == cur[-1]:
            rings.append(cur)
    return rings

def parse_osm(name, lon0, lat0):
    path = os.path.join(RAW, f"{name}.osm")
    mx, my = wgs84_m_per_deg(lat0)
    nodes = {}
    ways = {}
    rels = []
    for event, elem in ET.iterparse(path, events=("end",)):
        tag = elem.tag
        if tag == "node":
            nid = elem.attrib["id"]
            nodes[nid] = (float(elem.attrib["lon"]), float(elem.attrib["lat"]))
            elem.clear()
        elif tag == "way":
            wid = elem.attrib["id"]
            nds = [ch.attrib["ref"] for ch in elem if ch.tag == "nd"]
            tags = {ch.attrib["k"]: ch.attrib["v"] for ch in elem if ch.tag == "tag"}
            if wid in ways:
                old_nds, old_tags = ways[wid]
                if not nds: nds = old_nds
                merged = dict(old_tags)
                merged.update(tags)
                ways[wid] = (nds, merged)
            else:
                ways[wid] = (nds, tags)
            elem.clear()
        elif tag == "relation":
            rid = elem.attrib["id"]
            members = [(ch.attrib["type"], ch.attrib["ref"], ch.attrib.get("role", "")) for ch in elem if ch.tag == "member"]
            tags = {ch.attrib["k"]: ch.attrib["v"] for ch in elem if ch.tag == "tag"}
            if tags or members:
                rels.append((rid, members, tags))
            elem.clear()

    blds = {}
    used_rel_ways = set()

    # Multipolygon buildings
    for rid, members, tags in rels:
        if "building" not in tags and tags.get("amenity") != "university":
            continue
        if "building" not in tags:
            continue
        outer_w = [ways[ref][0] for t, ref, role in members if t == "way" and role in ("outer", "") and ref in ways]
        inner_w = [ways[ref][0] for t, ref, role in members if t == "way" and role == "inner" and ref in ways]
        outers = stitch_ways(outer_w)
        inners = stitch_ways(inner_w)
        if not outers:
            continue
        for t, ref, role in members:
            if t == "way" and role in ("outer", ""):
                used_rel_ways.add(ref)
        outer_coords = [[nodes[n] for n in r if n in nodes] for r in outers]
        inner_coords = [[nodes[n] for n in r if n in nodes] for r in inners]
        outer_coords = [c for c in outer_coords if len(c) >= 4]
        inner_coords = [c for c in inner_coords if len(c) >= 4]
        if not outer_coords:
            continue
        area = sum(ring_area_m2(c, lon0, lat0, mx, my) for c in outer_coords) - sum(ring_area_m2(c, lon0, lat0, mx, my) for c in inner_coords)
        all_pts = [p for c in outer_coords for p in c]
        clon = sum(p[0] for p in all_pts) / len(all_pts)
        clat = sum(p[1] for p in all_pts) / len(all_pts)
        blds[f"r{rid}"] = {
            "id": f"r{rid}",
            "area": round(area, 1),
            "clon": round(clon, 6),
            "clat": round(clat, 6),
            "tags": tags,
            "outers": outer_coords,
            "inners": inner_coords,
        }

    # Way buildings
    for wid, (nds, tags) in ways.items():
        if "building" not in tags:
            continue
        if len(nds) < 4 or nds[0] != nds[-1]:
            continue
        coords = [nodes[n] for n in nds if n in nodes]
        if len(coords) < 4:
            continue
        area = ring_area_m2(coords, lon0, lat0, mx, my)
        clon = sum(p[0] for p in coords[:-1]) / (len(coords) - 1)
        clat = sum(p[1] for p in coords[:-1]) / (len(coords) - 1)
        blds[f"w{wid}"] = {
            "id": f"w{wid}",
            "area": round(area, 1),
            "clon": round(clon, 6),
            "clat": round(clat, 6),
            "tags": tags,
            "outers": [coords],
            "inners": [],
            "in_rel": wid in used_rel_ways,
        }

    # Save lightweight catalog (no coords) and full geoms
    cat = []
    geoms = {}
    for k, v in blds.items():
        geoms[k] = {"outers": v["outers"], "inners": v["inners"], "area": v["area"]}
        t = v["tags"]
        cat.append({
            "id": k,
            "area": v["area"],
            "clon": v["clon"],
            "clat": v["clat"],
            "name": t.get("name", ""),
            "alt_name": t.get("alt_name", ""),
            "operator": t.get("operator", ""),
            "building": t.get("building", ""),
            "amenity": t.get("amenity", ""),
            "levels": t.get("building:levels", ""),
            "housenumber": t.get("addr:housenumber", ""),
            "street": t.get("addr:street", ""),
            "ref": t.get("ref", ""),
            "in_rel": v.get("in_rel", False),
        })
    cat.sort(key=lambda x: -x["area"])
    with open(os.path.join(PARSED, f"{name}_catalog.json"), "w") as f:
        json.dump(cat, f, ensure_ascii=False, indent=1)
    with open(os.path.join(PARSED, f"{name}_geoms.json"), "w") as f:
        json.dump(geoms, f)

    # Also dump university-tagged campus polygons & named buildings
    univ_named = [c for c in cat if any(kw in (c["name"] + " " + c["operator"] + " " + c["alt_name"] + " " + c["building"] + " " + c["amenity"] + " " + c["street"]).lower()
                  for kw in ["ucl", "university college", "soas", "oriental", "brunei", "webley", "lshtm", "hygiene", "tropical", "keppel", "tavistock",
                             "lse", "economics", "houghton", "lincoln", "aldwych", "portugal", "clement", "robbins", "marshall", "saw swee", "cheng kin",
                             "king's", "kings", "strand", "bush house", "somerset", "maughan", "virginia woolf", "macadam", "norfolk", "chesham", "surrey",
                             "gower", "gordon", "torrington", "malet", "bedford way", "queen square", "cruciform", "wilkins", "roberts", "chadwick",
                             "bentham", "drayton", "bidborough", "bloomsbury", "senate house", "ramsay", "astor", "sainsbury", "zayed", "ormond", "university"])]
    print(f"=== {name.upper()}: total buildings={len(cat)}, candidate uni/street buildings={len(univ_named)} ===")
    for c in univ_named[:120]:
        if c["name"] or c["operator"] or c["building"] == "university":
            print(f"  {c['id']:10s} {c['area']:8.1f}m2 L={c['levels']:2s} ({c['clat']:.5f},{c['clon']:.5f}) [{c['building']}] op={c['operator']!r} name={c['name']!r} addr={c['housenumber']} {c['street']}")

parse_osm("bloomsbury", -0.1305, 51.5238)
parse_osm("strand", -0.1155, 51.5130)
