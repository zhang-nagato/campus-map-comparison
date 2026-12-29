#!/usr/bin/env python3
"""Inspect every OSM building polygon inside Georgia Tech's 6 sub-zones and check exact bounds of GT campus boundaries."""
import json
import math
import glob
import os
import xml.etree.ElementTree as ET

BASE = "/Users/zhangqiyue/Desktop/room/gt_manchester_work"
cat = json.load(open(f"{BASE}/parsed/gt_catalog.json"))
geoms = json.load(open(f"{BASE}/parsed/gt_geoms.json"))

# Check bounding box of all GT-owned/campus buildings
ZONES = [
    ("1_BOBBY_DODD_AND_HILL",    33.7708, 33.7746, -84.3970, -84.3905),
    ("2_CENTRAL_STUDENT_CRC",    33.7734, 33.7768, -84.4050, -84.3945),
    ("3_NORTH_ENG_BIO_NANO",     33.7764, 33.7818, -84.4045, -84.3945),
    ("4_WEST_HOUSING_CURRAN",    33.7765, 33.7820, -84.4075, -84.4010),
    ("5_NORTH_AVE_NARA_SCISQ",   33.7682, 33.7748, -84.4070, -84.3902),
    ("6_TECH_SQUARE_EAST_I75",   33.7745, 33.7788, -84.3905, -84.3863),
    ("7_NORTH_ATHLETICS_10TH",   33.7770, 33.7834, -84.3975, -84.3908),
    ("8_14TH_ST_GTRI_SCC",       33.7845, 33.7875, -84.4075, -84.3935),
]

for zname, s, n, w, e in ZONES:
    rows = [c for c in cat if not c["in_rel"] and s <= c["clat"] <= n and w <= c["clon"] <= e and c["area"] >= 250]
    rows.sort(key=lambda x: -x["area"])
    print(f"\n=== {zname} ({len(rows)} blds >= 250m2) ===")
    for c in rows[:45]:
        print(f"  {c['id']:11s} {c['area']:6.0f}m2 L={c['levels']:2s} ({c['clat']:.5f},{c['clon']:.5f}) [{c['building']:10s}] {c['name']!r} | {c['housenumber']} {c['street']}")

# Also inspect exact extents of r3341535 (Georgia Tech official OSM campus boundary)
nodes, ways, rels = {}, {}, {}
for p in sorted(glob.glob(f"{BASE}/raw/tiles/*.osm")):
    for ev, el in ET.iterparse(p, events=("end",)):
        t = el.tag
        if t == "node":
            nodes[el.attrib["id"]] = (float(el.attrib["lon"]), float(el.attrib["lat"])); el.clear()
        elif t == "way":
            ways[el.attrib["id"]] = ([c.attrib["ref"] for c in el if c.tag == "nd"], {c.attrib["k"]: c.attrib["v"] for c in el if c.tag == "tag"}); el.clear()
        elif t == "relation":
            rels[el.attrib["id"]] = ([(c.attrib["type"], c.attrib["ref"], c.attrib.get("role", "")) for c in el if c.tag == "member"], {c.attrib["k"]: c.attrib["v"] for c in el if c.tag == "tag"}); el.clear()

for rid in ("3341535",):
    if rid in rels:
        mems, tags = rels[rid]
        pts = [nodes[nd] for tp, ref, rl in mems if tp == "way" and ref in ways for nd in ways[ref][0] if nd in nodes]
        lons = [p[0] for p in pts]; lats = [p[1] for p in pts]
        print(f"\nREL r{rid} bbox: lon [{min(lons):.5f}, {max(lons):.5f}], lat [{min(lats):.5f}, {max(lats):.5f}]")
for wid in ("42831046", "42831542"):
    if wid in ways:
        nds, tags = ways[wid]
        pts = [nodes[nd] for nd in nds if nd in nodes]
        lons = [p[0] for p in pts]; lats = [p[1] for p in pts]
        print(f"WAY w{wid} ({tags.get('name')}) bbox: lon [{min(lons):.5f}, {max(lons):.5f}], lat [{min(lats):.5f}, {max(lats):.5f}]")
