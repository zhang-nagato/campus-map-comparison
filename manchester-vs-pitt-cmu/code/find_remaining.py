#!/usr/bin/env python3
"""Inspect exact polygons for remaining Pitt & CMU buildings by street address or bounding box."""
import json

BASE = "/Users/zhangqiyue/Desktop/room/pittsburgh_manchester_work"
cat = json.load(open(f"{BASE}/parsed/pittsburgh_oakland_cmu_catalog.json"))

def search_addr(substr):
    hits = [c for c in cat if not c["in_rel"] and substr.lower() in (c["housenumber"] + " " + c["street"] + " " + c["name"]).lower()]
    print(f"\n=== SEARCH '{substr}' ({len(hits)}) ===")
    for c in hits[:20]:
        print(f"  {c['id']:11s} {c['area']:6.0f}m2 L={c['levels']:3s} ({c['clat']:.5f},{c['clon']:.5f}) [{c['building']:10s}] op={c['operator'][:14]!r} name={c['name']!r} addr={c['housenumber']} {c['street']}")

for q in ["Meyran", "3708", "3710", "3714", "3420", "3440", "417", "4620", "205", "Posner", "Lytton", "3347", "3471", "121 ", "4000", "4551", "Filmore", "Morewood", "Devon", "Boundary"]:
    search_addr(q)

# Also check all buildings in CMU Greek Quad box (lat 40.4446..40.4465, lon -79.9425..-79.9405)
print("\n=== CMU GREEK QUAD BOX ===")
for c in cat:
    if not c["in_rel"] and 40.4446 <= c["clat"] <= 40.4465 and -79.9425 <= c["clon"] <= -79.9405 and c["area"] >= 150:
        print(f"  {c['id']:11s} {c['area']:6.0f}m2 L={c['levels']:3s} ({c['clat']:.5f},{c['clon']:.5f}) [{c['building']:10s}] name={c['name']!r} addr={c['housenumber']} {c['street']}")

# Also check all buildings near CMU Posner / CFA / Hunt (lat 40.4408..40.4420, lon -79.9438..-79.9418)
print("\n=== CMU CFA / POSNER / HUNT BOX ===")
for c in cat:
    if not c["in_rel"] and 40.4408 <= c["clat"] <= 40.4420 and -79.9438 <= c["clon"] <= -79.9418 and c["area"] >= 80:
        print(f"  {c['id']:11s} {c['area']:6.0f}m2 L={c['levels']:3s} ({c['clat']:.5f},{c['clon']:.5f}) [{c['building']:10s}] name={c['name']!r} addr={c['housenumber']} {c['street']}")

# Also check Pitt Medical Arts / Fifth & Atwood block (lat 40.4414..40.4426, lon -79.9585..-79.9565)
print("\n=== PITT FIFTH & ATWOOD / MED ARTS BOX ===")
for c in cat:
    if not c["in_rel"] and 40.4414 <= c["clat"] <= 40.4426 and -79.9585 <= c["clon"] <= -79.9565 and c["area"] >= 200:
        print(f"  {c['id']:11s} {c['area']:6.0f}m2 L={c['levels']:3s} ({c['clat']:.5f},{c['clon']:.5f}) [{c['building']:10s}] name={c['name']!r} addr={c['housenumber']} {c['street']}")

# Also check Pitt Schenley Quad / USOF (lat 40.4425..40.4440, lon -79.9565..-79.9548)
print("\n=== PITT SCHENLEY QUAD / USOF BOX ===")
for c in cat:
    if not c["in_rel"] and 40.4425 <= c["clat"] <= 40.4440 and -79.9565 <= c["clon"] <= -79.9548 and c["area"] >= 150:
        print(f"  {c['id']:11s} {c['area']:6.0f}m2 L={c['levels']:3s} ({c['clat']:.5f},{c['clon']:.5f}) [{c['building']:10s}] name={c['name']!r} addr={c['housenumber']} {c['street']}")

# Also check Pitt Forbes / Meyran / Semple (lat 40.4395..40.4416, lon -79.9598..-79.9565)
print("\n=== PITT FORBES / MEYRAN / SEMPLE BOX ===")
for c in cat:
    if not c["in_rel"] and 40.4395 <= c["clat"] <= 40.4416 and -79.9598 <= c["clon"] <= -79.9565 and c["area"] >= 300:
        print(f"  {c['id']:11s} {c['area']:6.0f}m2 L={c['levels']:3s} ({c['clat']:.5f},{c['clon']:.5f}) [{c['building']:10s}] name={c['name']!r} addr={c['housenumber']} {c['street']}")
