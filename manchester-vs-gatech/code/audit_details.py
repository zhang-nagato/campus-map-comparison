#!/usr/bin/env python3
"""Audit unnamed buildings inside GT campus zones, check GT campus boundary bboxes,
and extract 2018/2019 Fact Book facilities summaries."""
import json
import fitz

cat = json.load(open("/Users/zhangqiyue/Desktop/room/gt_manchester_work/parsed/gt_catalog.json"))
geoms = json.load(open("/Users/zhangqiyue/Desktop/room/gt_manchester_work/parsed/gt_geoms.json"))

print("=== 1. UNNAMED BUILDINGS INSIDE GT CORE + TECH SQ + SCIENCE SQ + GTRI (area >= 350 m2) ===")
for c in cat:
    if c["in_rel"] or c["name"]:
        continue
    lat, lon = c["clat"], c["clon"]
    # Core campus + North Ave + Science Square + Tech Square + 14th St GTRI
    in_core = (33.7685 <= lat <= 33.7832 and -84.4075 <= lon <= -84.3902)
    in_techsq = (33.7745 <= lat <= 33.7790 and -84.3906 <= lon <= -84.3865)
    in_gtri = (33.7845 <= lat <= 33.7875 and -84.4075 <= lon <= -84.3935)
    if (in_core or in_techsq or in_gtri) and c["area"] >= 350:
        print(f"  {c['id']:11s} {c['area']:7.0f}m2 L={c['levels']:3s} ({lat:.5f},{lon:.5f}) [{c['building']:11s}] addr={c['housenumber']} {c['street']}")

print("\n=== 2. SPECIFIC SEARCH FOR MARIETTA / 10TH / 14TH / TECH SQ / BOBBY DODD / EDGE / CURRAN ===")
keywords = ("marietta", "14th", "10th", "dodd", "edge", "rice", "fanning", "curran", "science", "grace", "coda", "scheller", "george", "biltmore", "centergy", "hotel", "global", "west village", "robinson", "molecular", "mose", "pettit", "petit", "howey", "boggs", "klaus", "clough", "kendeda", "stamps", "lewis", "ferst", "wardlaw", "alumni", "tech tower", "evans", "carnegie", "o'keefe", "mccamish", "brock", "byers", "chandler", "mewborn", "russ", "zelnak", "crc", "recreation", "nara", "baker", "centennial", "paper", "gtri", "north avenue", "woodruff", "crecine", "maulding", "nelson", "eighth", "center street", "tenth", "graduate")
for c in cat:
    if c["in_rel"]:
        continue
    blob = (c["name"] + " " + c["alt_name"] + " " + c["street"] + " " + c["housenumber"]).lower()
    if any(k in blob for k in ("dodd", "edge", "fanning", "rice", "chandler", "russ", "mewborn", "robinson", "molecular", "828 ", "830 ", "811 ", "793 ", "755 ", "845 ", "645 ", "490 ", "575 ", "curran")):
        print(f"  MATCH {c['id']:11s} {c['area']:7.0f}m2 L={c['levels']:3s} ({c['clat']:.5f},{c['clon']:.5f}) [{c['building']:11s}] name={c['name']!r} addr={c['housenumber']} {c['street']}")

print("\n=== 3. CHECKING 2018 & 2019 FACT BOOK FACILITIES PAGES ===")
for fn, pg in (("FactBook_2018.pdf", 58), ("FactBook_2019.pdf", 57)):
    doc = fitz.open(f"/Users/zhangqiyue/Desktop/room/gt_manchester_work/raw/{fn}")
    print(f"--- {fn} p.{pg} ---")
    print(doc[pg - 1].get_text("text"))
