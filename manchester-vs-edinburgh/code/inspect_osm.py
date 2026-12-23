#!/usr/bin/env python3
"""Parse Edinburgh OSM XML files with pure Python (xml.etree.ElementTree),
compute exact WGS84 ellipsoidal polygon areas (matching Manchester's split.py formula),
and dump all candidate University of Edinburgh buildings & campus polygons."""
import json
import math
import os
import xml.etree.ElementTree as ET
from collections import defaultdict

RAW = "/Users/zhangqiyue/Desktop/room/edinburgh_work/raw"
OUT = "/Users/zhangqiyue/Desktop/room/edinburgh_work/parsed"
os.makedirs(OUT, exist_ok=True)

# Exact WGS84 local meters-per-degree formula matching Manchester's campus21/split.py
def wgs84_ll(lon_deg, lat_deg):
    a = 6378137.0
    e2 = 0.0066943799901413165
    phi = math.radians(lat_deg)
    s = math.sin(phi)
    c = math.cos(phi)
    denom = math.sqrt(1.0 - e2 * s * s)
    # Meridional radius M and prime vertical radius N
    M = a * (1.0 - e2) / (denom ** 3)
    N = a / denom
    kx = math.radians(1.0) * N * c
    ky = math.radians(1.0) * M
    return kx, ky

def ring_area_m2(ring):
    if len(ring) < 3:
        return 0.0
    lon0 = sum(p[0] for p in ring) / len(ring)
    lat0 = sum(p[1] for p in ring) / len(ring)
    kx, ky = wgs84_ll(lon0, lat0)
    pts = [((p[0] - lon0) * kx, (p[1] - lat0) * ky) for p in ring]
    s = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return abs(s) * 0.5

def stitch_ways(way_node_lists):
    """Stitch open way segments into closed rings."""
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
    return rings

def parse_osm(name):
    path = os.path.join(RAW, f"{name}.osm")
    print(f"Parsing {path}...")
    nodes = {}
    ways = {}
    rels = []
    # Use iterparse to keep memory lean
    context = ET.iterparse(path, events=("end",))
    for event, elem in context:
        tag = elem.tag
        if tag == "node":
            nid = elem.attrib["id"]
            nodes[nid] = (float(elem.attrib["lon"]), float(elem.attrib["lat"]))
            elem.clear()
        elif tag == "way":
            wid = elem.attrib["id"]
            nds = []
            tags = {}
            ver = elem.attrib.get("version", "")
            ts = elem.attrib.get("timestamp", "")[:10]
            for c in elem:
                if c.tag == "nd":
                    nds.append(c.attrib["ref"])
                elif c.tag == "tag":
                    tags[c.attrib["k"]] = c.attrib["v"]
            if wid not in ways or (tags and not ways[wid][1]):
                ways[wid] = (nds, tags, ver, ts)
            elem.clear()
        elif tag == "relation":
            rid = elem.attrib["id"]
            members = []
            tags = {}
            ver = elem.attrib.get("version", "")
            ts = elem.attrib.get("timestamp", "")[:10]
            for c in elem:
                if c.tag == "member":
                    members.append((c.attrib["type"], c.attrib["ref"], c.attrib.get("role", "")))
                elif c.tag == "tag":
                    tags[c.attrib["k"]] = c.attrib["v"]
            if tags:
                rels.append((rid, members, tags, ver, ts))
            elem.clear()

    blds = []
    campuses = []

    # Process multipolygon relations first
    for rid, members, tags, ver, ts in rels:
        if tags.get("type") != "multipolygon":
            continue
        is_bld = "building" in tags and tags["building"] not in ("no", "roof", "bridge", "carport", "shed")
        is_campus = tags.get("amenity") == "university" and "building" not in tags
        if not (is_bld or is_campus):
            continue
        outers_n = [ways[ref][0] for t, ref, role in members if t == "way" and role in ("outer", "") and ref in ways]
        inners_n = [ways[ref][0] for t, ref, role in members if t == "way" and role == "inner" and ref in ways]
        outer_rings = [[nodes[n] for n in r if n in nodes] for r in stitch_ways(outers_n)]
        inner_rings = [[nodes[n] for n in r if n in nodes] for r in stitch_ways(inners_n)]
        outer_rings = [r for r in outer_rings if len(r) >= 4]
        inner_rings = [r for r in inner_rings if len(r) >= 4]
        if not outer_rings:
            continue
        area = sum(ring_area_m2(r) for r in outer_rings) - sum(ring_area_m2(r) for r in inner_rings)
        if area < 20:
            continue
        all_pts = [p for r in outer_rings for p in r]
        cx = sum(p[0] for p in all_pts) / len(all_pts)
        cy = sum(p[1] for p in all_pts) / len(all_pts)
        rec = {
            "oid": f"R{rid}",
            "name": tags.get("name", ""),
            "alt_name": tags.get("alt_name", "") or tags.get("old_name", "") or tags.get("short_name", ""),
            "operator": tags.get("operator", ""),
            "building": tags.get("building", ""),
            "amenity": tags.get("amenity", ""),
            "addr": f"{tags.get('addr:housenumber','')} {tags.get('addr:street','')}".strip(),
            "levels": tags.get("building:levels", ""),
            "height": tags.get("height", ""),
            "area": round(area, 1),
            "cx": round(cx, 6),
            "cy": round(cy, 6),
            "ver": ver,
            "ts": ts,
            "outer": outer_rings,
            "inner": inner_rings,
        }
        if is_campus:
            campuses.append(rec)
        else:
            blds.append(rec)

    # Process closed ways
    for wid, (nds, tags, ver, ts) in ways.items():
        if len(nds) < 4 or nds[0] != nds[-1]:
            continue
        is_bld = "building" in tags and tags["building"] not in ("no", "roof", "bridge", "carport", "shed")
        is_campus = tags.get("amenity") == "university" and "building" not in tags
        if not (is_bld or is_campus):
            continue
        pts = [nodes[n] for n in nds if n in nodes]
        if len(pts) < 4:
            continue
        area = ring_area_m2(pts)
        if area < 20:
            continue
        cx = sum(p[0] for p in pts[:-1]) / (len(pts) - 1)
        cy = sum(p[1] for p in pts[:-1]) / (len(pts) - 1)
        rec = {
            "oid": f"W{wid}",
            "name": tags.get("name", ""),
            "alt_name": tags.get("alt_name", "") or tags.get("old_name", "") or tags.get("short_name", ""),
            "operator": tags.get("operator", ""),
            "building": tags.get("building", ""),
            "amenity": tags.get("amenity", ""),
            "addr": f"{tags.get('addr:housenumber','')} {tags.get('addr:street','')}".strip(),
            "levels": tags.get("building:levels", ""),
            "height": tags.get("height", ""),
            "area": round(area, 1),
            "cx": round(cx, 6),
            "cy": round(cy, 6),
            "ver": ver,
            "ts": ts,
            "outer": [pts],
            "inner": [],
        }
        if is_campus:
            campuses.append(rec)
        else:
            blds.append(rec)

    print(f"  {name}: {len(blds)} buildings, {len(campuses)} university grounds")
    # Save compact metadata catalog (without full coords) for inspection
    meta_blds = [{k: v for k, v in b.items() if k not in ("outer", "inner")} for b in blds if b["name"] or "edinburgh" in b["operator"].lower() or b["building"] in ("university", "dormitory", "hospital")]
    meta_blds.sort(key=lambda x: -x["area"])
    with open(os.path.join(OUT, f"{name}_catalog.json"), "w") as f:
        json.dump(meta_blds, f, ensure_ascii=False, indent=1)
    # Save full geometry dict keyed by oid
    geom_dict = {b["oid"]: {"outer": b["outer"], "inner": b["inner"], "area": b["area"], "ver": b["ver"], "ts": b["ts"], "name": b["name"], "levels": b["levels"], "height": b["height"], "cx": b["cx"], "cy": b["cy"]} for b in blds}
    with open(os.path.join(OUT, f"{name}_geoms.json"), "w") as f:
        json.dump(geom_dict, f)
    meta_c = [{k: v for k, v in c.items() if k not in ("outer", "inner")} for c in campuses]
    with open(os.path.join(OUT, f"{name}_campuses.json"), "w") as f:
        json.dump(meta_c, f, ensure_ascii=False, indent=1)
    print(f"  Named/uni buildings saved: {len(meta_blds)}")
    for c in meta_c[:15]:
        print(f"    CAMPUS {c['oid']} area={c['area']}m2 name={c['name']!r} op={c['operator']!r}")

for z in ["ed_central", "ed_kb", "ed_bio"]:
    parse_osm(z)
