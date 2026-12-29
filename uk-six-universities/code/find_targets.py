#!/usr/bin/env python3
import json, math, xml.etree.ElementTree as ET

def find_near(cat_path, targets):
    cat = json.load(open(cat_path))
    for label, lat, lon, r in targets:
        hits = []
        for c in cat:
            d = math.hypot((c["clat"]-lat)*111320, (c["clon"]-lon)*69300)
            if d <= r:
                hits.append((d, c))
        hits.sort(key=lambda x: x[0])
        print(f"\n--- {label} ({lat},{lon} r={r}m) ---")
        for d, c in hits[:12]:
            cid, area, lv, b, op, nm, hn, st = c["id"], c["area"], c["levels"], c["building"], c["operator"], c["name"], c["housenumber"], c["street"]
            print(f"  {d:5.1f}m {cid:11s} {area:7.1f}m2 L={lv:2s} ({c['clat']:.5f},{c['clon']:.5f}) b={b:11s} op={op!r} name={nm!r} addr={hn} {st}")

find_near("/Users/zhangqiyue/Desktop/room/london_manchester_work/parsed/bloomsbury_catalog.json", [
    ("UCL Wilkins / Main Quad / Chadwick / Pearson", 51.5246, -0.1340, 125),
    ("UCL Cruciform Building", 51.5241, -0.1348, 80),
    ("UCL 20 Bedford Way IOE", 51.5228, -0.1280, 110),
    ("UCL 26 Bedford Way", 51.5236, -0.1287, 70),
    ("UCL Bidborough House", 51.5276, -0.1277, 100),
    ("UCL 1-19 Torrington Place", 51.5215, -0.1345, 90),
    ("UCL 188 Tottenham Court Rd", 51.5210, -0.1350, 90),
    ("UCL Bentham House (4-8 Endsleigh Gdns)", 51.5262, -0.1318, 85),
    ("UCL Ramsay Hall (20 Maple St)", 51.5225, -0.1388, 90),
    ("UCL Schafer House (168 Drummond St)", 51.5273, -0.1372, 100),
    ("UCL Zayed Centre & GOS ICH (Guilford St)", 51.5229, -0.1205, 110),
    ("UCL Queen Square IoN (23 & 33 Queen Sq)", 51.5220, -0.1220, 110),
    ("UCL Charles Bell House (43-45 Foley St)", 51.5192, -0.1394, 90),
    ("UCL UCH / Grafton Way / Huntley St", 51.5245, -0.1362, 100),
    ("SOAS Brunei Gallery / 21-22 Russell Sq / 53 Gordon Sq / Paul Webley", 51.5219, -0.1288, 110),
    ("LSHTM 15-17 Tavistock Place + TP2", 51.5257, -0.1258, 90),
])

print("\n\n==================== STRAND CLUSTER ====================")
find_near("/Users/zhangqiyue/Desktop/room/london_manchester_work/parsed/strand_catalog.json", [
    ("LSE 61 Aldwych", 51.5137, -0.1173, 75),
    ("LSE 5 Lincoln Inn Fields", 51.5169, -0.1185, 75),
    ("LSE 49-50-51 LIF / Old Curiosity", 51.5151, -0.1175, 75),
    ("LSE Centre Bldg / St Clement / Old Bldg / Cowdray / Lakatos", 51.5141, -0.1165, 90),
    ("LSE Grosvenor House (141 Drury Ln) & High Holborn", 51.5145, -0.1211, 70),
    ("KCL Virginia Woolf Bldg (22 Kingsway)", 51.5142, -0.1188, 80),
    ("KCL Bush House 5 blocks + Melbourne", 51.5128, -0.1170, 95),
    ("KCL Somerset House East Wing + Kings + Strand + Quad", 51.5114, -0.1162, 110),
    ("KCL Macadam + Norfolk + Chesham + Philosophy", 51.5113, -0.1155, 80),
    ("KCL 152-158 Strand", 51.5116, -0.1177, 65),
])

# Also check building:part tags in Senate House & Somerset House & UCL Wilkins
def dump_parts(osm_path, name_box):
    nodes = {}; ways = {}
    for ev, el in ET.iterparse(osm_path, events=("end",)):
        if el.tag == "node":
            nodes[el.attrib["id"]] = (float(el.attrib["lon"]), float(el.attrib["lat"]))
            el.clear()
        elif el.tag == "way":
            tags = {c.attrib["k"]: c.attrib["v"] for c in el if c.tag == "tag"}
            if "building:part" in tags or "building" in tags:
                nds = [c.attrib["ref"] for c in el if c.tag == "nd"]
                ways[el.attrib["id"]] = (nds, tags)
            el.clear()
    for label, s, w, n, e in name_box:
        print(f"\n--- PARTS IN {label} ---")
        for wid, (nds, tags) in ways.items():
            if len(nds) < 4 or nds[0] != nds[-1]: continue
            pts = [nodes[x] for x in nds if x in nodes]
            if not pts: continue
            clon = sum(p[0] for p in pts)/len(pts); clat = sum(p[1] for p in pts)/len(pts)
            if s <= clat <= n and w <= clon <= e:
                if "building:part" in tags or tags.get("name") or tags.get("operator"):
                    # calc area
                    a = 0.0
                    for i in range(len(pts)-1):
                        a += (pts[i][0]*69300)*(pts[i+1][1]*111320) - (pts[i+1][0]*69300)*(pts[i][1]*111320)
                    area = abs(a)*0.5
                    print(f"  w{wid:10s} {area:7.1f}m2 ({clat:.5f},{clon:.5f}) b={tags.get('building','')} bp={tags.get('building:part','')} L={tags.get('building:levels','')} op={tags.get('operator','')!r} name={tags.get('name','')!r}")

dump_parts("/Users/zhangqiyue/Desktop/room/london_manchester_work/raw/bloomsbury.osm", [
    ("Senate House / Paul Webley Wing", 51.5204, -0.1297, 51.5220, -0.1282),
    ("UCL Wilkins / Main Quad", 51.5238, -0.1350, 51.5256, -0.1330),
    ("UCL IOE 20 Bedford Way", 51.5222, -0.1288, 51.5238, -0.1270),
])
dump_parts("/Users/zhangqiyue/Desktop/room/london_manchester_work/raw/strand.osm", [
    ("Somerset House & East Wing", 51.5102, -0.1185, 51.5118, -0.1159),
])
