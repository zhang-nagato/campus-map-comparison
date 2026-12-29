#!/usr/bin/env python3
"""Verify tricky GT polygons: Bobby Dodd & Fanning/Edge, Tech Square overlaps,
West Campus dorms, East Campus dorms, Greek houses, and OSM campus boundary union area."""
import glob, json, math, os, xml.etree.ElementTree as ET

BASE = "/Users/zhangqiyue/Desktop/room/gt_manchester_work"
cat = json.load(open(f"{BASE}/parsed/gt_catalog.json"))
geoms = json.load(open(f"{BASE}/parsed/gt_geoms.json"))
by_id = {c["id"]: c for c in cat}

def wgs84(lat):
    a, e2 = 6378137.0, 0.0066943799901413165
    p = math.radians(lat); s, c = math.sin(p), math.cos(p)
    d = math.sqrt(1 - e2*s*s)
    return math.radians(1)*a/d*c, math.radians(1)*a*(1-e2)/(d**3)

def bbox(oid):
    pts = [p for r in geoms[oid]["outers"] for p in r]
    return (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))

print("=== 1. BOBBY DODD / EDGE / WARDLAW AREA (lat 33.7712..33.7740, lon -84.3941..-84.3917) ===")
for c in cat:
    if c["in_rel"]: continue
    if 33.7712 <= c["clat"] <= 33.7740 and -84.3941 <= c["clon"] <= -84.3917 and c["area"] >= 150:
        b = bbox(c["id"])
        print(f"  {c['id']:11s} {c['area']:6.0f}m2 ({c['clat']:.5f},{c['clon']:.5f}) lon[{b[0]:.5f},{b[2]:.5f}] lat[{b[1]:.5f},{b[3]:.5f}] [{c['building']:10s}] {c['name']!r}")

print("\n=== 2. TECH SQUARE OVERLAP CHECK ===")
ts_ids = ["w1355836113", "w792229254", "w792229255", "w42706834", "w179047236", "w42706824", "r3321073", "r3321072", "r3321074", "w714119667", "w791413998", "w42706863", "w42706826", "w42792919", "w886034013", "w42725820"]
for oid in ts_ids:
    c = by_id[oid]; b = bbox(oid)
    print(f"  {oid:11s} {c['area']:6.0f}m2 lon[{b[0]:.5f},{b[2]:.5f}] lat[{b[1]:.5f},{b[3]:.5f}] {c['name']!r}")

print("\n=== 3. CHECKING GREEK HOUSES INSIDE EAST/CENTRAL CAMPUS ===")
greek_kw = ("alpha", "beta", "gamma", "delta", "epsilon", "zeta", "eta", "theta", "iota", "kappa", "lambda", "mu", "nu", "xi", "omicron", "pi ", "rho", "sigma", "tau", "upsilon", "phi", "chi", "psi", "omega", "fraternit", "sororit")
greeks = []
for c in cat:
    if c["in_rel"]: continue
    if 33.7735 <= c["clat"] <= 33.7785 and -84.3958 <= c["clon"] <= -84.3913:
        nm = c["name"].lower()
        if any(k in nm for k in greek_kw) and "church" not in nm and "methodist" not in nm and "catholic" not in nm and "christian" not in nm and "grace" not in nm:
            greeks.append(c)
print(f"  Found {len(greeks)} Greek houses, total area = {sum(g['area'] for g in greeks):,.0f} m2")
for g in greeks:
    print(f"    {g['id']:11s} {g['area']:5.0f}m2 ({g['clat']:.5f},{g['clon']:.5f}) {g['name']!r}")

print("\n=== 4. CHECKING WEST CAMPUS DORMS & EAST CAMPUS DORMS ===")
dorms = [c for c in cat if not c["in_rel"] and 33.7685 <= c["clat"] <= 33.7832 and -84.4072 <= c["clon"] <= -84.3905 and (c["building"] == "dormitory" or any(w in c["name"].lower() for w in ("residence hall", "apartments", "living center", "tenth and home", "house", "towers", "glenn", "smith", "brown", "harris", "howell", "harrison", "cloudman", "field", "hopkins", "hanson", "matheson", "perry", "stein", "hayes", "fitten", "freeman", "montag", "fulmer", "armstrong", "hefner", "caldwell", "folk", "woodruff", "maulding", "zbar", "nelson", "crecine", "eighth street", "center street")))]
for d in sorted(dorms, key=lambda x: (x["clon"], x["clat"])):
    if any(skip in d["name"].lower() for skip in ("alumni", "president", "grace house", "paloma", "inspire", "935m", "live 8", "100 midtown", "square on 5th", "university house", "standard", "connector", "modera", "biltmore", "the grace")):
        continue
    print(f"  {d['id']:11s} {d['area']:5.0f}m2 L={d['levels']:2s} ({d['clat']:.5f},{d['clon']:.5f}) {d['name']!r}")

print("\n=== 5. CHECKING STUDENT CENTER / STAMPS COMMONS / PAVILION / EXHIBITION HALL ===")
for c in cat:
    if c["in_rel"]: continue
    if 33.7730 <= c["clat"] <= 33.7755 and -84.4025 <= c["clon"] <= -84.3975 and c["area"] >= 150:
        print(f"  {c['id']:11s} {c['area']:5.0f}m2 L={c['levels']:2s} ({c['clat']:.5f},{c['clon']:.5f}) {c['name']!r}")

print("\n=== 6. CHECKING ALL SMALLER NAMED GT BUILDINGS (150-450 m2) INSIDE CORE ===")
for c in cat:
    if c["in_rel"]: continue
    if 33.7700 <= c["clat"] <= 33.7820 and -84.4065 <= c["clon"] <= -84.3910 and 150 <= c["area"] < 460 and c["name"]:
        if c not in greeks:
            print(f"  {c['id']:11s} {c['area']:5.0f}m2 ({c['clat']:.5f},{c['clon']:.5f}) {c['name']!r}")
