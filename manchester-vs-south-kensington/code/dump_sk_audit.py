#!/usr/bin/env python3
import json
cat = json.load(open("/Users/zhangqiyue/Desktop/room/sk_manchester_work/parsed/sk_catalog.json"))

def show(title, rows):
    print(f"\n=== {title} ({len(rows)}) ===")
    for c in rows:
        cid, area, lv = c["id"], c["area"], c["levels"]
        lat, lon = c["clat"], c["clon"]
        b, op, nm = c["building"] or c["bpart"], c["operator"], c["name"]
        hn, st = c["housenumber"], c["street"]
        pt = "PART" if c["is_part"] else ("INREL" if c["in_rel"] else "BLD")
        print(f"  {cid:11s} {pt:5s} {area:8.1f}m2 L={lv:4s} ({lat:.5f},{lon:.5f}) b={b:11s} op={op!r} name={nm!r} addr={hn} {st}")

# 1. Imperial core + Prince's Gardens + Queen's Gate + Exhibition Rd (51.4972..51.5007, -0.1800..-0.1710)
imp_core = [c for c in cat if 51.4972 <= c["clat"] <= 51.5007 and -0.1800 <= c["clon"] <= -0.1710 and not c["is_part"] and c["area"] >= 35]
show("IMPERIAL CORE + PRINCE'S GARDENS", sorted(imp_core, key=lambda x: (-round(x["clat"],3), x["clon"])))

# 2. RCM + RCA + Jay Mews + Kensington Gore (51.4991..51.5020, -0.1802..-0.1768)
rcm_rca = [c for c in cat if 51.4991 <= c["clat"] <= 51.5020 and -0.1802 <= c["clon"] <= -0.1768 and not c["is_part"] and c["area"] >= 35]
show("RCM + RCA + JAY MEWS + KENSINGTON GORE", sorted(rcm_rca, key=lambda x: (-round(x["clat"],3), x["clon"])))

# 3. Surrounding Museums & Cultural Landmarks across South Kensington
ckws = ["museum", "albert", "geographical", "oratory", "ismaili", "polish", "sikorski", "goethe",
        "français", "francais", "serpentine", "baden", "dana", "organists", "holy trinity", "alexandra", "memorial", "royal college"]
cul = [c for c in cat if not c["is_part"] and any(k in (c["name"] + " " + c["alt_name"] + " " + c["tourism"] + " " + c["historic"]).lower() for k in ckws)]
show("MUSEUMS & CULTURAL LANDMARKS", sorted(cul, key=lambda x: -x["area"]))

# 4. Evelyn Gardens halls (51.4875..51.4905, -0.1820..-0.1775)
ev = [c for c in cat if 51.4875 <= c["clat"] <= 51.4905 and -0.1820 <= c["clon"] <= -0.1775 and not c["is_part"] and (c["name"] or "evelyn" in c["street"].lower() or c["building"] == "dormitory")]
show("EVELYN GARDENS HALLS", sorted(ev, key=lambda x: -x["area"]))
