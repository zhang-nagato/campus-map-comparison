#!/usr/bin/env python3
"""Download Cornell FCS official Production/Buildings GIS FeatureServer (all CU Buildings with fac_code)
and inspect BasemapBlue_4_2024 layers."""
import json
import os
import urllib.parse
import urllib.request

BASE = "/Users/zhangqiyue/Desktop/room/cornell_manchester_work"
RAW = os.path.join(BASE, "raw")

url = "https://gis.fcs.cornell.edu/arcgis/rest/services/Production/Buildings/FeatureServer/0/query"
all_feats = []
offset = 0
while True:
    params = urllib.parse.urlencode({
        "where": "1=1",
        "outFields": "*",
        "returnGeometry": "true",
        "outSR": "4326",
        "f": "json",
        "resultOffset": offset,
        "resultRecordCount": 1000,
    })
    with urllib.request.urlopen(url + "?" + params, timeout=60) as resp:
        d = json.loads(resp.read().decode("utf-8"))
    feats = d.get("features", [])
    all_feats.extend(feats)
    ex = d.get("exceededTransferLimit")
    print(f"Fetched {len(feats)} features (total {len(all_feats)}), exceeded={ex}")
    if not ex or not feats:
        break
    offset += len(feats)

out_path = os.path.join(RAW, "fcs_cu_buildings.json")
with open(out_path, "w", encoding="utf-8") as f:
    json.dump({"features": all_feats}, f)
print(f"Saved {out_path} ({os.path.getsize(out_path):,} bytes, {len(all_feats)} features)")

# Filter Tompkins County main campus bbox
in_box = []
for feat in all_feats:
    a = feat.get("attributes", {})
    g = feat.get("geometry", {})
    rings = g.get("rings") or []
    if not rings:
        continue
    pts = [p for r in rings for p in r]
    clon = sum(p[0] for p in pts) / len(pts)
    clat = sum(p[1] for p in pts) / len(pts)
    if 42.435 <= clat <= 42.465 and -76.498 <= clon <= -76.450:
        in_box.append((a.get("fac_code", ""), a.get("facil_name", ""), a.get("Map_As_CU", ""), a.get("Shape__Area", 0), clat, clon))

print(f"\nFCS CU Buildings in Ithaca main bbox: {len(in_box)}")
for row in sorted(in_box, key=lambda x: -(x[3] or 0))[:45]:
    print(f"  {str(row[0]):8s} MapCU={str(row[2]):3s} ShpArea={row[3] or 0:10.1f} ({row[4]:.5f},{row[5]:.5f}) {row[1]}")

with urllib.request.urlopen("https://gis.fcs.cornell.edu/arcgis/rest/services/Production/BasemapBlue_4_2024/MapServer?f=json", timeout=30) as resp:
    bm = json.loads(resp.read().decode("utf-8"))
print("\nBasemapBlue_4_2024 layers:")
for l in bm.get("layers", []):
    print(f"  [{l['id']}] {l['name']}")
