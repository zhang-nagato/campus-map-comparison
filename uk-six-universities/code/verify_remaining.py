#!/usr/bin/env python3
import json, math

bc = {c["id"]: c for c in json.load(open("/Users/zhangqiyue/Desktop/room/london_manchester_work/parsed/bloomsbury_catalog.json"))}
bg = json.load(open("/Users/zhangqiyue/Desktop/room/london_manchester_work/parsed/bloomsbury_geoms.json"))
sc = {c["id"]: c for c in json.load(open("/Users/zhangqiyue/Desktop/room/london_manchester_work/parsed/strand_catalog.json"))}
sg = json.load(open("/Users/zhangqiyue/Desktop/room/london_manchester_work/parsed/strand_geoms.json"))

print("=== 1. LSE 5LF (5 Lincoln's Inn Fields, NW corner of LIF ~ 51.51685, -0.1185) ===")
for c in sc.values():
    if 51.5166 <= c["clat"] <= 51.5171 and -0.1188 <= c["clon"] <= -0.1179:
        print(f"  {c['id']:12s} {c['area']:6.1f}m2 L={c['levels']:2s} ({c['clat']:.5f},{c['clon']:.5f}) name={c['name']!r} addr={c['housenumber']} {c['street']}")

print("\n=== 2. LSE 49L (49 Lincoln's Inn Fields, between 50L and MAR ~ 51.5151, -0.1173) ===")
for c in sc.values():
    if 51.5149 <= c["clat"] <= 51.5154 and -0.1176 <= c["clon"] <= -0.1169:
        print(f"  {c['id']:12s} {c['area']:6.1f}m2 L={c['levels']:2s} ({c['clat']:.5f},{c['clon']:.5f}) op={c['operator']!r} name={c['name']!r} addr={c['housenumber']} {c['street']}")

print("\n=== 3. UCL BENTHAM HOUSE (4-8 Endsleigh Gardens ~ 51.5263, -0.1312) ===")
for c in bc.values():
    if 51.5257 <= c["clat"] <= 51.5269 and -0.1322 <= c["clon"] <= -0.1303:
        print(f"  {c['id']:12s} {c['area']:6.1f}m2 L={c['levels']:2s} ({c['clat']:.5f},{c['clon']:.5f}) b={c['building']:10s} op={c['operator']!r} name={c['name']!r} addr={c['housenumber']} {c['street']}")

print("\n=== 4. LSHTM TAVISTOCK PLACE (15-17 Tavistock Place + rear TP2 ~ 51.5256, -0.1262) ===")
for c in bc.values():
    if 51.5253 <= c["clat"] <= 51.5262 and -0.1270 <= c["clon"] <= -0.1255:
        print(f"  {c['id']:12s} {c['area']:6.1f}m2 L={c['levels']:2s} ({c['clat']:.5f},{c['clon']:.5f}) b={c['building']:10s} op={c['operator']!r} name={c['name']!r} addr={c['housenumber']} {c['street']}")

print("\n=== 5. SOMERSET HOUSE EAST WING (r23096607 outer ring x/lon distribution) ===")
sh = sg["r23096607"]
pts = [p for r in sh["outers"] for p in r]
print("  Somerset House total area:", sh["area"], "outer rings:", len(sh["outers"]), "inner rings:", len(sh["inners"]))
print("  lon range:", min(p[0] for p in pts), "to", max(p[0] for p in pts))
print("  lat range:", min(p[1] for p in pts), "to", max(p[1] for p in pts))
if sh["inners"]:
    for idx, ir in enumerate(sh["inners"]):
        print(f"  inner[{idx}] lon=[{min(p[0] for p in ir):.5f},{max(p[0] for p in ir):.5f}] lat=[{min(p[1] for p in ir):.5f},{max(p[1] for p in ir):.5f}]")

print("\n=== 6. CHECK UCL EASTMAN DENTAL / QUEEN SQUARE / GOSH ICH / BIDBOROUGH SPAN ===")
pts_b = []
for k in ["r20292806", "w87071672", "w368973625", "w368973626", "w28270162", "w28226880", "w81405890", "w800172165", "w413975405", "w137355516", "r1398551", "w40836227", "w136629911"]:
    if k in bc:
        c = bc[k]
        pts_b.append((c["clon"], c["clat"], k, c["name"]))
        print(f"  {k:12s} ({c['clat']:.5f},{c['clon']:.5f}) {c['name']}")
mx, my = 69300.0, 111320.0
lons = [p[0] for p in pts_b]; lats = [p[1] for p in pts_b]
print(f"  Bloomsbury ALL (incl Frances Quarter): E-W = {(max(lons)-min(lons))*mx:.0f}m, N-S = {(max(lats)-min(lats))*my:.0f}m")
pts_b2 = [p for p in pts_b if p[2] != "w136629911"]
lons2 = [p[0] for p in pts_b2]; lats2 = [p[1] for p in pts_b2]
print(f"  Bloomsbury CORE (excl Frances Quarter): E-W = {(max(lons2)-min(lons2))*mx:.0f}m, N-S = {(max(lats2)-min(lats2))*my:.0f}m, center=({(min(lons2)+max(lons2))/2:.5f},{(min(lats2)+max(lats2))/2:.5f})")

pts_s = []
for k in ["w153681415", "w80120140", "w148388412", "w174793675", "w115809012", "r23096607", "w61452981", "w1184094778"]:
    if k in sc:
        c = sc[k]
        pts_s.append((c["clon"], c["clat"], k))
lons3 = [p[0] for p in pts_s]; lats3 = [p[1] for p in pts_s]
print(f"  Strand+LSE ALL (incl High Holborn & Maughan): E-W = {(max(lons3)-min(lons3))*mx:.0f}m, N-S = {(max(lats3)-min(lats3))*my:.0f}m, center=({(min(lons3)+max(lons3))/2:.5f},{(min(lats3)+max(lats3))/2:.5f})")
