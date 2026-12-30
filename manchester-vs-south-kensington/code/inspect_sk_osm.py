#!/usr/bin/env python3
"""Parse south_kensington.osm into indexed building & building:part polygons
(with WGS84 ellipsoidal shoelace area, inner-ring courtyard subtraction, centroids,
levels, operator/name/addr tags) for auditing Imperial College London (South Kensington),
Royal College of Music (RCM), Royal College of Art (RCA Kensington), and surrounding
Albertopolis museums & cultural landmarks."""
import json
import math
import os
import xml.etree.ElementTree as ET

BASE = "/Users/zhangqiyue/Desktop/room/sk_manchester_work"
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
    nodes, ways, rels = {}, {}, []
    for event, elem in ET.iterparse(path, events=("end",)):
        tag = elem.tag
        if tag == "node":
            nodes[elem.attrib["id"]] = (float(elem.attrib["lon"]), float(elem.attrib["lat"]))
            elem.clear()
        elif tag == "way":
            wid = elem.attrib["id"]
            nds = [ch.attrib["ref"] for ch in elem if ch.tag == "nd"]
            tags = {ch.attrib["k"]: ch.attrib["v"] for ch in elem if ch.tag == "tag"}
            if wid in ways:
                old_nds, old_tags = ways[wid]
                if not nds: nds = old_nds
                merged = dict(old_tags); merged.update(tags)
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

    for rid, members, tags in rels:
        if "building" not in tags and "building:part" not in tags:
            continue
        outer_w = [ways[ref][0] for t, ref, role in members if t == "way" and role in ("outer", "") and ref in ways]
        inner_w = [ways[ref][0] for t, ref, role in members if t == "way" and role == "inner" and ref in ways]
        outers = stitch_ways(outer_w)
        inners = stitch_ways(inner_w)
        if not outers:
            continue
        if "building" in tags:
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
            "id": f"r{rid}", "area": round(area, 1),
            "clon": round(clon, 6), "clat": round(clat, 6),
            "tags": tags, "outers": outer_coords, "inners": inner_coords,
            "is_part": ("building" not in tags and "building:part" in tags),
        }

    for wid, (nds, tags) in ways.items():
        if "building" not in tags and "building:part" not in tags:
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
            "id": f"w{wid}", "area": round(area, 1),
            "clon": round(clon, 6), "clat": round(clat, 6),
            "tags": tags, "outers": [coords], "inners": [],
            "in_rel": wid in used_rel_ways,
            "is_part": ("building" not in tags and "building:part" in tags),
        }

    cat, geoms = [], {}
    for k, v in blds.items():
        geoms[k] = {"outers": v["outers"], "inners": v["inners"], "area": v["area"]}
        t = v["tags"]
        cat.append({
            "id": k, "area": v["area"], "clon": v["clon"], "clat": v["clat"],
            "name": t.get("name", ""), "alt_name": t.get("alt_name", ""),
            "operator": t.get("operator", ""), "building": t.get("building", ""),
            "bpart": t.get("building:part", ""), "amenity": t.get("amenity", ""),
            "tourism": t.get("tourism", ""), "historic": t.get("historic", ""),
            "levels": t.get("building:levels", ""), "height": t.get("height", ""),
            "housenumber": t.get("addr:housenumber", ""), "street": t.get("addr:street", ""),
            "in_rel": v.get("in_rel", False), "is_part": v.get("is_part", False),
        })
    cat.sort(key=lambda x: -x["area"])
    with open(os.path.join(PARSED, "sk_catalog.json"), "w") as f:
        json.dump(cat, f, ensure_ascii=False, indent=1)
    with open(os.path.join(PARSED, "sk_geoms.json"), "w") as f:
        json.dump(geoms, f)

    print(f"Total building/part polygons parsed: {len(cat)}")
    # Filter to core Albertopolis zone (51.4930..51.5035, -0.1840..-0.1680)
    core = [c for c in cat if 51.4930 <= c["clat"] <= 51.5035 and -0.1840 <= c["clon"] <= -0.1680]
    print(f"Core Albertopolis polygons (51.4930..51.5035, -0.1840..-0.1680): {len(core)}")
    named = [c for c in core if c["name"] or c["operator"] or c["building"] in ("university", "college", "museum", "civic", "dormitory") or c["tourism"] == "museum"]
    print(f"Named/institutional polygons in core: {len(named)}")
    for c in named:
        pt = "PART" if c["is_part"] else ("INREL" if c["in_rel"] else "BLD")
        print(f"  {c['id']:11s} {pt:5s} {c['area']:8.1f}m2 L={c['levels']:2s} ({c['clat']:.5f},{c['clon']:.5f}) b={c['building'] or c['bpart']!r} op={c['operator']!r} name={c['name']!r} addr={c['housenumber']} {c['street']}")

parse_osm("south_kensington", -0.1760, 51.4988)
