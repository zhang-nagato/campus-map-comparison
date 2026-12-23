import os
#!/usr/bin/env python3
"""Download exact-georeferenced satellite orthophoto tiles (Esri World Imagery) + AMap static maps for NAU Pukou & Mochou."""
import json
import math
import ssl
import urllib.parse
import urllib.request
from pathlib import Path

OUT = Path("/Users/zhangqiyue/Desktop/room/nau_work/ortho")
OUT.mkdir(parents=True, exist_ok=True)
AMAP_KEY = os.environ.get("AMAP_KEY", "")

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


def deg2num(lat_deg, lon_deg, zoom):
    lat_rad = math.radians(lat_deg)
    n = 2.0 ** zoom
    xtile = int((lon_deg + 180.0) / 360.0 * n)
    ytile = int((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n)
    return xtile, ytile


def num2deg(xtile, ytile, zoom):
    n = 2.0 ** zoom
    lon_deg = xtile / n * 360.0 - 180.0
    lat_rad = math.atan(math.sinh(math.pi * (1 - 2 * ytile / n)))
    lat_deg = math.degrees(lat_rad)
    return lat_deg, lon_deg


def fetch_url(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": "CampusAtlasResearch/1.0"})
    with urllib.request.urlopen(req, timeout=30, context=CTX) as r:
        data = r.read()
    dest.write_bytes(data)
    return len(data)


def fetch_tiles(name, lat_min, lon_min, lat_max, lon_max, zoom):
    x0, y1 = deg2num(lat_min, lon_min, zoom)
    x1, y0 = deg2num(lat_max, lon_max, zoom)
    tdir = OUT / f"{name}_z{zoom}"
    tdir.mkdir(exist_ok=True)
    meta = {
        "name": name, "zoom": zoom,
        "x0": x0, "x1": x1, "y0": y0, "y1": y1,
        "nw": num2deg(x0, y0, zoom),
        "se": num2deg(x1 + 1, y1 + 1, zoom),
    }
    print(f"Fetching {name} z{zoom}: x={x0}..{x1} ({x1-x0+1}), y={y0}..{y1} ({y1-y0+1}) total={(x1-x0+1)*(y1-y0+1)} tiles")
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            p = tdir / f"{x}_{y}.jpg"
            if p.exists() and p.stat().st_size > 1000:
                continue
            url = f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{zoom}/{y}/{x}"
            try:
                fetch_url(url, p)
            except Exception as e:
                print(f"  WARN {x}_{y}: {e}")
    (OUT / f"{name}_z{zoom}_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Saved {name} tile metadata: NW={meta['nw']}, SE={meta['se']}")


def fetch_amap_static():
    # High-res AMap static maps (scale=2 gives 2048x2048!) for Pukou (zoom 16 & 17) and Mochou (zoom 17)
    specs = [
        ("amap_pukou_z16.png", "118.6075,32.0635", 16),
        ("amap_pukou_z17_center.png", "118.6080,32.0630", 17),
        ("amap_pukou_z17_north.png", "118.6065,32.0680", 17),
        ("amap_pukou_z17_east.png", "118.6130,32.0635", 17),
        ("amap_pukou_z17_south.png", "118.6065,32.0585", 17),
        ("amap_mochou_z17.png", "118.7518,32.0397", 17),
    ]
    for fn, center, z in specs:
        url = "https://restapi.amap.com/v3/staticmap?" + urllib.parse.urlencode({
            "key": AMAP_KEY,
            "location": center,
            "zoom": z,
            "size": "1024*1024",
            "scale": 2,
        })
        try:
            n = fetch_url(url, OUT / fn)
            print(f"Saved {fn} ({n:,} bytes)")
        except Exception as e:
            print(f"WARN staticmap {fn}: {e}")


if __name__ == "__main__":
    # Pukou campus WGS-84 core: lon 118.594..118.613, lat 32.058..32.075 (zoom 17 -> ~1.19m/px, ~9x9 tiles)
    fetch_tiles("pukou_sat", 32.0565, 118.5930, 32.0760, 118.6135, 17)
    # Mochou campus WGS-84 core: lon 118.743..118.750, lat 32.039..32.044 (zoom 18 -> ~0.59m/px, ~7x6 tiles)
    fetch_tiles("mochou_sat", 32.0385, 118.7430, 32.0442, 118.7502, 18)
    fetch_amap_static()
    print("ALL ORTHO DONE.")
