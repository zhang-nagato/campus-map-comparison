#!/usr/bin/env python3
import json

bc = json.load(open("/Users/zhangqiyue/Desktop/room/london_manchester_work/parsed/bloomsbury_catalog.json"))
sc = json.load(open("/Users/zhangqiyue/Desktop/room/london_manchester_work/parsed/strand_catalog.json"))

def dump(fname, sections):
    out = []
    for title, items in sections:
        out.append(f"\n================ {title} ({len(items)}) ================")
        for c in items:
            ir = "*" if c["in_rel"] else " "
            cid = c["id"]
            area = c["area"]
            lv = c["levels"]
            clat, clon = c["clat"], c["clon"]
            b = c["building"]
            op = c["operator"]
            nm = c["name"]
            hn = c["housenumber"]
            st = c["street"]
            out.append(f"{ir}{cid:11s} {area:7.1f}m2 L={lv:2s} ({clat:.5f},{clon:.5f}) b={b:11s} op={op!r} name={nm!r} addr={hn} {st}")
    open(fname, "w").write("\n".join(out))
    print(f"Wrote {fname} ({len(out)} lines)")

# Bloomsbury sections
ucl_tagged = [c for c in bc if "ucl" in (c["operator"]+" "+c["name"]).lower() or "university college" in (c["operator"]+" "+c["name"]).lower()]
ucl_core_streets = [c for c in bc if c["id"] not in {x["id"] for x in ucl_tagged} and (
    any(s in (c["street"]+" "+c["name"]).lower() for s in ["gower street", "gower place", "gordon street", "gordon square", "torrington place", "malet place", "bedford way", "bidborough", "taviton", "endsleigh", "huntley", "queen square", "guilford street", "great ormond", "howland street", "maple street", "charlotte street", "tottenham court", "wilkins", "cruciform", "chadwick", "roberts", "pearson", "medawar", "bentham", "drayton", "eastman", "zayed", "astor", "ramsay", "schafer", "campbell", "prankerd"])
    or (51.5220 <= c["clat"] <= 51.5270 and -0.1365 <= c["clon"] <= -0.1285 and c["area"] >= 150)
)]
soas_cands = [c for c in bc if any(k in (c["operator"]+" "+c["name"]+" "+c["street"]).lower() for k in ["soas", "brunei", "thornhaugh", "senate house", "webley", "russell square"]) or (c["street"]=="Gordon Square" and "53" in c["housenumber"]) or (51.5205 <= c["clat"] <= 51.5245 and -0.1305 <= c["clon"] <= -0.1270 and c["area"] >= 100)]
lshtm_cands = [c for c in bc if any(k in (c["operator"]+" "+c["name"]+" "+c["street"]).lower() for k in ["hygiene", "lshtm", "keppel", "tavistock place"]) or (51.5245 <= c["clat"] <= 51.5268 and -0.1275 <= c["clon"] <= -0.1235 and c["area"] >= 150)]

dump("/Users/zhangqiyue/Desktop/room/london_manchester_work/parsed/audit_bloomsbury.txt", [
    ("UCL TAGGED", ucl_tagged),
    ("UCL CORE STREETS / UNTAGGED", ucl_core_streets),
    ("SOAS & SENATE HOUSE", soas_cands),
    ("LSHTM & TAVISTOCK PLACE", lshtm_cands),
])

# Strand sections
lse_cands = [c for c in sc if ("lse" in (c["operator"]+" "+c["name"]).lower() or "economics" in (c["operator"]+" "+c["name"]).lower()
       or (51.5125 <= c["clat"] <= 51.5178 and -0.1195 <= c["clon"] <= -0.1135 and c["area"] >= 50))]
kcl_cands = [c for c in sc if ("king" in (c["operator"]+" "+c["name"]).lower()
       or any(k in (c["name"]+" "+c["street"]).lower() for k in ["bush house", "somerset house", "maughan", "virginia woolf", "macadam", "surrey street", "chancery lane", "melbourne"])
       or (51.5098 <= c["clat"] <= 51.5142 and -0.1190 <= c["clon"] <= -0.1128 and c["area"] >= 100))]

dump("/Users/zhangqiyue/Desktop/room/london_manchester_work/parsed/audit_strand.txt", [
    ("LSE & LINCOLN'S INN FIELDS / ALDWYCH NORTH", lse_cands),
    ("KCL STRAND & BUSH HOUSE & MAUGHAN", kcl_cands),
])
