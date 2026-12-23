import os
#!/usr/bin/env python3
"""Fetch a clean 3x3 grid of AMap zoom-17 static maps covering full 2.4km x 2.4km Pukou frame + zoom-18 Mochou map."""
import math
import ssl
import time
import urllib.parse
import urllib.request
from pathlib import Path

OUT = Path("/Users/zhangqiyue/Desktop/room/nau_work/ortho/amap_grid")
OUT.mkdir(parents=True, exist_ok=True)
AMAP_KEY = os.environ.get("AMAP_KEY", "")

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


def fetch_static(fname, lng, lat, zoom, size="1024*1024", scale=2):
    dest = OUT / fname
    if dest.exists() and dest.stat().st_size > 10000:
        print(f"Skip existing {fname}")
        return
    url = "https://restapi.amap.com/v3/staticmap?" + urllib.parse.urlencode({
        "key": AMAP_KEY,
        "location": f"{lng:.6f},{lat:.6f}",
        "zoom": zoom,
        "size": size,
        "scale": scale,
    })
    req = urllib.request.Request(url, headers={"User-Agent": "CampusAtlasResearch/1.0"})
    with urllib.request.urlopen(req, timeout=30, context=CTX) as r:
        data = r.read()
    dest.write_bytes(data)
    print(f"Saved {fname} ({len(data):,} bytes) center=({lng:.6f},{lat:.6f}) z={zoom}")
    time.sleep(0.15)


# Exact Web Mercator pixel offsets so tiles stitch seamlessly!
# At zoom 17, scale=2, 1024*1024 requested -> 2048x2048 px, span = 1024 zoom-17 pixels = 1024 / (256 * 2^17) of world.
def lng_lat_to_merc_px(lng, lat, zoom):
    n = 256.0 * (2 ** zoom)
    x = (lng + 180.0) / 360.0 * n
    s = math.sin(math.radians(lat))
    y = (0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * n
    return x, y


def merc_px_to_lng_lat(x, y, zoom):
    n = 256.0 * (2 ** zoom)
    lng = x / n * 360.0 - 180.0
    lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))
    return lng, lat


# Pukou center in GCJ-02: roughly (118.6085, 32.0630) — let's center cleanly on the full campus (from 光明路 west to 青年教师公寓 east, 审计署党校 south to 润园北 north!)
# Let's check bounds:
# West edge (光明路): GCJ ~118.6005, East edge (青年教师公寓/雨山西路): GCJ ~118.6165 -> mid ~118.6085
# South edge (新北路/审计署党校): GCJ ~32.0565, North edge (润园10栋/八里路北): GCJ ~32.0705 -> mid ~32.0635
c_lng, c_lat = 118.6085, 32.0635
cx, cy = lng_lat_to_merc_px(c_lng, c_lat, 17)
# Step by 800 zoom-17 px (~810 m) in 3x3 grid -> total span ~2624 z17 px (~2.66 km x 2.66 km, plenty for 2.16 km x 2.16 km frame!)
step = 800
meta = {"pukou_center_gcj": [c_lng, c_lat], "zoom": 17, "step_z17_px": step, "tiles": []}
for row in (-1, 0, 1):
    for col in (-1, 0, 1):
        tx = cx + col * step
        ty = cy + row * step
        tlng, tlat = merc_px_to_lng_lat(tx, ty, 17)
        fn = f"pukou_r{row+1}_c{col+1}.png"
        fetch_static(fn, tlng, tlat, 17)
        meta["tiles"].append({"file": fn, "row": row + 1, "col": col + 1, "cx_z17": tx, "cy_z17": ty, "lng": tlng, "lat": tlat})

# Mochou campus at zoom 18 (scale=2 -> 2048x2048 px = ~519m x 519m; fetch 2x2 grid stepping 512 z18 px -> ~1.04km x 1.04km!)
mc_lng, mc_lat = 118.7517, 32.0398
mcx, mcy = lng_lat_to_merc_px(mc_lng, mc_lat, 18)
mstep = 600
meta["mochou"] = {"center_gcj": [mc_lng, mc_lat], "zoom": 18, "step_z18_px": mstep, "tiles": []}
for row in (-1, 0, 1):
    for col in (-1, 0, 1):
        if abs(row) + abs(col) > 1 and not (row in (0, -1) and col in (0, -1)):
            pass
# Actually a 2x2 centered around (mcx, mcy) at offset ±380 z18 px covers ~1,784 z18 px = ~904 m x 904 m (fits 896m x 768m inset frame!)
for r_i, dy in enumerate((-380, 380)):
    for c_i, dx in enumerate((-380, 380)):
        tx, ty = mcx + dx, mcy + dy
        tlng, tlat = merc_px_to_lng_lat(tx, ty, 18)
        fn = f"mochou_r{r_i}_c{c_i}.png"
        fetch_static(fn, tlng, tlat, 18)
        meta["mochou"]["tiles"].append({"file": fn, "row": r_i, "col": c_i, "cx_z18": tx, "cy_z18": ty, "lng": tlng, "lat": tlat})

import json
(OUT / "grid_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
print("GRID COMPLETE.")
