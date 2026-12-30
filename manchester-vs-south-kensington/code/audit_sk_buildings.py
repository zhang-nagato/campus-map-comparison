#!/usr/bin/env python3
import json

cat = json.load(open("/Users/zhangqiyue/Desktop/room/sk_manchester_work/parsed/sk_catalog.json"))

def dump(title, items):
    print(f"\n=== {title} ({len(items)}) ===")
    for c in items:
        pt = "PART" if c["is_part"] else ("INREL" if c["in_rel"] else "BLD")
        b = c["building"] or c["bpart"]
        print(f"  {c['id']:11s} {pt:5s} {c['area']:8.1f}m2 L={c['levels']:5s} ({c['clat']:.5f},{c['clon']:.5f}) b={b:12s} op={c['operator']!r} name={c['name']!r} addr={c['housenumber']} {c['street']}")

# 1. Core Imperial + RCM + RCA + Prince's Gardens (west of -0.1710, north of 51.4970, south of 51.5018)
core = [c for c in cat if 51.4970 <= c["clat"] <= 51.5018 and -0.1805 <= c["clon"] <= -0.1710 and c["area"] >= 35]
dump("CORE IMPERIAL + RCM + RCA + PRINCE'S GARDENS", sorted(core, key=lambda x: (-round(x["clat"],3), x["clon"])))

# 2. All named Museums, Cultural landmarks, Churches, Institutes in broader South Kensington
kws = ["museum", "albert", "geographical", "oratory", "ismaili", "polish", "sikorski", "goethe",
       "français", "francais", "french", "serpentine", "baden", "lycée", "lycee", "memorial",
       "imperial", "royal college", "evelyn", "xenia", "pembridge", "gabor", "linstead", "wilkinson",
       "southside", "eastside", "weeks", "ethos", "beit", "sherfield", "skempton", "huxley",
       "blackett", "bessemer", "fleming", "flowers", "chain", "chemistry", "dyson", "roderic",
       "bone", "acex", "penney", "queen", "mines", "science", "darwin", "stevens", "frayling",
       "gulbenkian", "britten", "music", "art", "holy trinity", "kensington"]
matched = [c for c in cat if any(k in (c["name"] + " " + c["alt_name"] + " " + c["operator"] + " " + c["street"] + " " + c["tourism"] + " " + c["historic"]).lower() for k in kws) and (c["name"] or c["operator"] or c["tourism"])]
dump("MATCHED UNIVERSITY & CULTURAL LANDMARKS ACROSS FULL BBOX", sorted(matched, key=lambda x: -x["area"])[:150])
