#!/usr/bin/env python3
"""Audit Oxford colleges building polygons inside each college site, plus OUP/Rhodes/Education/History."""
import json

PARSED = "/Users/zhangqiyue/Desktop/room/oxford_manchester_work/parsed"
cat = json.load(open(f"{PARSED}/oxford_catalog.json"))
sites = json.load(open(f"{PARSED}/oxford_sites.json"))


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


print("=== OUP / RHODES / EDUCATION / HISTORY / ESTATES / UNION / GEOGRAPHY ===")
for c in cat:
    if c["in_rel"]:
        continue
    nl = (c["name"] + " " + c["operator"]).lower()
    if any(k in nl for k in ("university press", "rhodes house", "education", "faculty of history", "estates services", "oxford union", "walton street", "botanic", "glasshouse")):
        print(f"  {c['id']:11s} {c['area']:6.0f}m2 L={c['levels']:3s} ({c['clat']:.5f},{c['clon']:.5f}) {c['name']!r}")

# Check sites for Rhodes House, Education, History, Estates Services, OUP
s_map = {s["id"]: s for s in sites}
for sid in ["w849425259", "w1041210965", "r12541014", "r11951938", "w103138664", "w849198656", "r11951936", "r16470745"]:
    if sid in s_map:
        s = s_map[sid]
        bs = [c for c in cat if not c["in_rel"] and in_site(c, s) and c["area"] >= 40]
        print(f"  SITE {sid} {s['name']!r}: {[(b['id'], round(b['area']), b['name']) for b in bs]}")

col_names = [
    "Christ Church", "Magdalen College", "New College", "All Souls College", "Merton College",
    "Balliol College", "Trinity College", "St John's College", "Exeter College", "Jesus College",
    "Lincoln College", "Brasenose College", "Hertford College", "Wadham College", "Keble College",
    "Oriel College", "Corpus Christi College", "University College", "The Queen's College",
    "St Edmund Hall", "Pembroke College", "Worcester College", "Nuffield College",
    "St Peter's College", "Mansfield College", "Harris Manchester College", "Somerville College",
    "St Anne's College", "St Antony's College", "St Hugh's College", "St Catherine's College",
    "Lady Margaret Hall", "St Hilda's College", "Kellogg College", "Green Templeton College",
    "Linacre College", "St Cross College", "Reuben College", "Regent's Park College",
    "Wycliffe Hall", "Blackfriars", "Campion Hall"
]
s_by_name = {s["name"]: s for s in sites}
print("\n=== COLLEGES FOOTPRINT AUDIT ===")
tot_col_fp = 0
for cn in col_names:
    s = s_by_name.get(cn)
    if not s:
        print(f"  MISSING SITE: {cn}")
        continue
    bs = [c for c in cat if not c["in_rel"] and in_site(c, s) and c["area"] >= 20]
    fp = sum(b["area"] for b in bs)
    tot_col_fp += fp
    print(f"  {s['id']:11s} {cn:28s} site={s['area']:7.0f}m2  blds={len(bs):2d}  fp={fp:6.0f}m2  ({s['clat']:.4f},{s['clon']:.4f})")
print(f"TOTAL COLLEGES FP = {tot_col_fp:,.0f} m2")
