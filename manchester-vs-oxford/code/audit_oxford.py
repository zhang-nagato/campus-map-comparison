#!/usr/bin/env python3
"""Audit Oxford University sites (colleges, Science Area, ROQ, Iffley) and major buildings."""
import json
import os

PARSED = "/Users/zhangqiyue/Desktop/room/oxford_manchester_work/parsed"
sites = json.load(open(f"{PARSED}/oxford_sites.json"))
cat = json.load(open(f"{PARSED}/oxford_catalog.json"))

print(f"=== SITES IN CENTRAL OXFORD (51.744..51.768, -1.272..-1.234) ===")
for s in sites:
    if 51.744 <= s["clat"] <= 51.768 and -1.272 <= s["clon"] <= -1.234:
        sid, area, clat, clon, am, nm = s["id"], s["area"], s["clat"], s["clon"], s["amenity"], s["name"]
        print(f"{sid:11s} {area:9.0f}m2 ({clat:.5f},{clon:.5f}) [{am:10s}] {nm}")

print("\n=== MAJOR CENTRAL BUILDINGS (area >= 450m2 or key Oxford keywords) ===")
kws = [
    "bodleian", "radcliffe", "weston", "ashmolean", "sheldonian", "clarendon", "examination",
    "taylor", "wiles", "math", "blavatnik", "schwarzman", "life and mind", "beecroft",
    "chemistry", "biochemistry", "hodgkin", "physics", "denys wilkinson", "thom", "engineering",
    "computer", "zoology", "plant", "earth", "geography", "physiology", "pathology", "dunn",
    "pharmacology", "sherrington", "le gros", "tinbergen", "saïd", "said", "manor road",
    "st cross", "wellington", "press", "oup", "iffley", "bannister", "rosenblatt", "sport",
    "museum", "pitt rivers", "natural history", "history of science", "music", "holywell",
    "ruskin", "chinese", "middle east", "nisan", "sackler", "indian institute", "convocation",
    "divinity", "newman", "botanic", "conservatory", "reuben", "kellogg", "green templeton",
    "wolfson", "lady margaret", "st hugh", "st antony", "st anne", "somerville", "st catherine",
    "mansfield", "harris manchester", "wycliffe", "regent", "blackfriars", "campion", "st benet",
    "oxford union", "martin", "rosemary", "rothschild", "humanities", "neuroscience", "kadoorie",
    "trinity", "balliol", "christ church", "magdalen", "new college", "all souls", "merton",
    "st john", "wadham", "keble", "worcester", "queen", "university college", "oriel", "corpus",
    "brasenose", "exeter", "jesus", "lincoln", "hertford", "pembroke", "nuffield", "st peter",
    "st edmund", "st hilda", "linacre"
]

rows = []
for c in cat:
    if c["in_rel"]:
        continue
    if not (51.744 <= c["clat"] <= 51.768 and -1.272 <= c["clon"] <= -1.234):
        continue
    nm_l = (c["name"] + " " + c["alt_name"] + " " + c["operator"]).lower()
    if c["area"] >= 900 or any(k in nm_l for k in kws) or c["building"] in ("university", "library", "museum", "sports_centre"):
        rows.append(c)

with open(f"{PARSED}/audit_oxford_major.txt", "w") as f:
    for c in rows:
        f.write(
            f"{c['id']:11s} {c['area']:6.0f}m2 L={c['levels']:3s} ({c['clat']:.5f},{c['clon']:.5f}) "
            f"[{c['building']:12s}] op={c['operator'][:18]!r} name={c['name']!r} addr={c['housenumber']} {c['street']}\n"
        )
print(f"Wrote {len(rows)} candidate buildings to {PARSED}/audit_oxford_major.txt")
