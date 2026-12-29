#!/usr/bin/env python3
"""Dump all relevant Pitt & CMU OSM buildings for complete manual verification."""
import json

cat = json.load(open("/Users/zhangqiyue/Desktop/room/pittsburgh_manchester_work/parsed/pittsburgh_oakland_cmu_catalog.json"))
rows = [c for c in cat if not c["in_rel"] and 40.436 <= c["clat"] <= 40.453 and -79.970 <= c["clon"] <= -79.936
        and (c["name"] or c["building"] in ("university","dormitory","hospital","stadium","college") or c["operator"])]

pitt = [c for c in rows if c["clon"] < -79.9472]
cmu  = [c for c in rows if c["clon"] >= -79.9520]  # overlap Mellon Inst / SEI / Craig St

with open("/Users/zhangqiyue/Desktop/room/pittsburgh_manchester_work/parsed/audit_pitt.txt", "w") as f:
    f.write(f"PITT ZONE ({len(pitt)} rows)\n")
    for c in pitt:
        if c["area"] >= 150 or "pitt" in (c["operator"]+c["name"]).lower():
            f.write(f"{c['id']:11s} {c['area']:6.0f}m2 L={c['levels']:4s} ({c['clat']:.5f},{c['clon']:.5f}) [{c['building']:10s}] op={c['operator'][:18]!r} name={c['name']!r} addr={c['housenumber']} {c['street']}\n")

with open("/Users/zhangqiyue/Desktop/room/pittsburgh_manchester_work/parsed/audit_cmu.txt", "w") as f:
    f.write(f"CMU ZONE ({len(cmu)} rows)\n")
    for c in cmu:
        if c["area"] >= 120 or "carnegie" in (c["operator"]+c["name"]).lower() or "mellon" in (c["operator"]+c["name"]).lower():
            f.write(f"{c['id']:11s} {c['area']:6.0f}m2 L={c['levels']:4s} ({c['clat']:.5f},{c['clon']:.5f}) [{c['building']:10s}] op={c['operator'][:18]!r} name={c['name']!r} addr={c['housenumber']} {c['street']}\n")

print(f"Wrote audit_pitt.txt ({len(pitt)} candidates) and audit_cmu.txt ({len(cmu)} candidates)")
