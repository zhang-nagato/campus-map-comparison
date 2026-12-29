#!/usr/bin/env python3
"""Inspect tricky/multi-part geometries in Pitt and CMU, plus check exact spatial extent of both campuses."""
import json
import math
import xml.etree.ElementTree as ET

BASE = "/Users/zhangqiyue/Desktop/room/pittsburgh_manchester_work"
cat = json.load(open(f"{BASE}/parsed/pittsburgh_oakland_cmu_catalog.json"))
geoms = json.load(open(f"{BASE}/parsed/pittsburgh_oakland_cmu_geoms.json"))

def near(lat, lon, r_deg=0.0012, label=""):
    print(f"\n=== NEAR {label} ({lat:.5f}, {lon:.5f}) ===")
    hits = []
    for c in cat:
        d = math.hypot(c["clat"] - lat, (c["clon"] - lon) * 0.76)
        if d <= r_deg:
            hits.append((d, c))
    hits.sort(key=lambda x: x[0])
    for d, c in hits[:25]:
        print(f"  d={d*111000:4.0f}m {c['id']:11s} {c['area']:6.0f}m2 L={c['levels']:4s} inRel={str(c['in_rel']):5s} [{c['building']:11s}] op={c['operator'][:14]!r} name={c['name']!r} addr={c['housenumber']} {c['street']}")

# CMU tricky spots
near(40.4435, -79.9446, 0.0011, "CMU Gates-Hillman / Wean / Cyert")
near(40.4428, -79.9467, 0.0009, "CMU Scott / Roberts / Hamerschlag / ANSYS")
near(40.4413, -79.9425, 0.0011, "CMU Posner Center / Posner Hall / CFA / Hall of Arts / Highmark")
near(40.4442, -79.9482, 0.0012, "CMU RKM Science / Craig St / 417 S Craig / TCS / 4615 Forbes")
near(40.4460, -79.9484, 0.0013, "CMU Craig/Henry/Winthrop/SEI/Rand/Fairfax")
near(40.4478, -79.9462, 0.0012, "CMU Fifth & Clyde / Neville / Highlands / 4721 Fifth / Residence on Fifth")
near(40.4455, -79.9415, 0.0013, "CMU Greek Quad / Alumni House / Bramer / Morewood")
near(40.4415, -79.9478, 0.0011, "CMU FMS Roads & Grounds / Scaife")
near(40.4420, -79.9383, 0.0012, "CMU Margaret Morrison / Roselawn / Spirit / Woodlawn")

# Pitt tricky spots
near(40.4429, -79.9588, 0.0010, "Pitt Public Health / Crabtree / Benedum / Eng Aud")
near(40.4427, -79.9628, 0.0011, "Pitt Salk / Scaife / BST / Darragh")
near(40.4462, -79.9650, 0.0012, "Pitt Cost Sports Center / Dome / Petersen Sports")
near(40.4431, -79.9557, 0.0010, "Pitt Schenley Quad / Litchfield / USOF / WPU")
near(40.4408, -79.9578, 0.0012, "Pitt Forbes Tower / Loeffler / Parkvale / Murdoch / Med Arts / Forbes Hall")
near(40.4455, -79.9612, 0.0012, "Pitt Frat Complex / Sutherland / Panther / Irvis / Victory Heights")
near(40.4465, -79.9545, 0.0013, "Pitt Alumni / UCTR / Crawford / Langley / Clapp / Ruskin / IS / Music")
near(40.4383, -79.9612, 0.0013, "Pitt Public Safety / Eureka / Forbes Oakland / SHRS / Murdoch")

# Also check building:part around Gates & Hillman in raw OSM!
print("\n=== RAW OSM CHECK: Gates/Hillman & University boundaries ===")
tree = ET.parse(f"{BASE}/raw/pittsburgh_oakland_cmu.osm")
root = tree.getroot()
for el in root:
    if el.tag in ("way", "relation"):
        tags = {c.attrib["k"]: c.attrib["v"] for c in el if c.tag == "tag"}
        nm = tags.get("name", "")
        if any(k in nm.lower() for k in ("gates", "hillman", "mellon hall", "murdoch", "victory", "wellness", "posner", "engineering aud", "loeffler", "medical arts", "university store")):
            print(f"  {el.tag[0]}{el.attrib['id']} tags={tags}")
