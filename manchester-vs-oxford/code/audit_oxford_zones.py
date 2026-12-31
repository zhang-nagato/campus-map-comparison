#!/usr/bin/env python3
"""Inspect buildings inside Oxford Science Area, ROQ, Keble Triangle, Manor Rd, Said, Iffley,
Historic Core (Broad/Catte/High/Beaumont/Wellington Sq), and all Colleges."""
import json

PARSED = "/Users/zhangqiyue/Desktop/room/oxford_manchester_work/parsed"
cat = json.load(open(f"{PARSED}/oxford_catalog.json"))
sites = json.load(open(f"{PARSED}/oxford_sites.json"))
s_map = {s["id"]: s for s in sites}


def pip(lon, lat, poly):
    inside = False
    n = len(poly)
    for i in range(n - 1):
        x1, y1 = poly[i]
        x2, y2 = poly[i + 1]
        if ((y1 > lat) != (y2 > lat)) and lon < (x2 - x1) * (lat - y1) / (y2 - y1 + 1e-18) + x1:
            inside = not inside
    return inside


def in_site(c, s):
    return any(pip(c["clon"], c["clat"], r) for r in s["outers"]) and not any(pip(c["clon"], c["clat"], r) for r in s["inners"])


# 1. Key Academic/Research/Sports Zones
for sid in ["w29431366", "w187362455", "w30636722", "w186942544", "w103138674", "r11975871", "w1302695817", "w1296636046", "w114320051", "w878341900"]:
    if sid not in s_map:
        continue
    s = s_map[sid]
    bs = [c for c in cat if not c["in_rel"] and in_site(c, s) and c["area"] >= 60]
    tot = sum(b["area"] for b in bs)
    print(f"\n=== {sid} {s['name']!r} ({len(bs)} blds, sum={tot:,.0f} m2) ===")
    for b in bs:
        print(f"  {b['id']:11s} {b['area']:6.0f}m2 L={b['levels']:3s} ({b['clat']:.5f},{b['clon']:.5f}) [{b['building']:11s}] {b['name']!r}")

# 2. Historic Core & Standalone University Landmarks (not inside colleges)
print("\n=== HISTORIC CORE & STANDALONE LANDMARKS ===")
kws = [
    "bodleian", "radcliffe", "weston", "ashmolean", "sheldonian", "clarendon", "examination",
    "taylor", "sackler", "museum", "history of science", "holywell", "ruskin", "music",
    "wellington", "estates", "oxford university press", "convocation", "divinity", "st mary",
    "botanic", "rhodes", "social science", "manor road", "st cross building", "law",
    "education", "history", "international development", "statistics", "economics", "chinese",
    "indian institute", "oxford union", "fakult", "faculty", "department", "institute", "school",
    "library", "theatre", "press", "oxford centre for islamic", "iffley", "rosenblatt", "acer",
    "roger bannister", "sports", "swimming", "rugby", "tennis", "cricket"
]
seen = set()
for c in cat:
    if c["in_rel"] or c["area"] < 100:
        continue
    if not (51.744 <= c["clat"] <= 51.766 and -1.271 <= c["clon"] <= -1.235):
        continue
    nl = (c["name"] + " " + c["alt_name"]).lower()
    if any(k in nl for k in kws) and "college" not in nl and "hall" not in nl and "house" not in nl:
        if c["id"] not in seen:
            seen.add(c["id"])
            print(f"  {c['id']:11s} {c['area']:6.0f}m2 L={c['levels']:3s} ({c['clat']:.5f},{c['clon']:.5f}) [{c['building']:11s}] {c['name']!r}")
