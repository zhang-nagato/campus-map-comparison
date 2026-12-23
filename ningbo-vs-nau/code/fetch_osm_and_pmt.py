#!/usr/bin/env python3
"""Fetch NAU 2024 official Pukou Master Plan + OSM Overpass XMLs + targeted AMap building POIs."""
import json
import os
import re
import ssl
import time
import urllib.parse
import urllib.request
from pathlib import Path

BASE = Path("/Users/zhangqiyue/Desktop/room/nau_work/raw")
BASE.mkdir(parents=True, exist_ok=True)
AMAP_KEY = os.environ.get("AMAP_KEY", "")

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


def fetch_bytes(url, data=None, headers=None, timeout=90):
    hdrs = {"User-Agent": "CampusAtlasResearch/1.0 (academic cartography)"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=data, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as resp:
        return resp.read()


def fetch_jjc_masterplan():
    url = "https://jjc.nau.edu.cn/2024/0620/c7187a132497/page.htm"
    raw = fetch_bytes(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=25)
    html = raw.decode("utf-8", errors="replace")
    (BASE / "jjc_pukou_pmt_2024.html").write_text(html, encoding="utf-8")
    print(f"Saved jjc_pukou_pmt_2024.html ({len(html)} chars)")
    imgs = sorted(set(re.findall(r'src=["\']([^"\']+\.(?:jpg|jpeg|png|webp|pdf))["\']', html, re.I)))
    hrefs = sorted(set(re.findall(r'href=["\']([^"\']+\.(?:jpg|jpeg|png|webp|pdf))["\']', html, re.I)))
    for i, rel in enumerate(imgs + hrefs):
        full = urllib.parse.urljoin(url, rel)
        if "logo" in full.lower() or "banner" in full.lower():
            continue
        try:
            data = fetch_bytes(full, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
            ext = os.path.splitext(urllib.parse.urlparse(full).path)[1] or ".bin"
            fname = f"pukou_pmt_2024_{i}{ext}"
            (BASE / fname).write_bytes(data)
            print(f"  Downloaded {fname} ({len(data):,} bytes) from {full}")
        except Exception as e:
            print(f"  WARN {full}: {e}")


def fetch_overpass(name, bbox):
    s, w, n, e = bbox
    query = f"""[out:xml][timeout:90];
(
  way({s},{w},{n},{e});
  relation({s},{w},{n},{e});
);
out body;
>;
out skel qt;
"""
    data_bytes = urllib.parse.urlencode({"data": query}).encode("utf-8")
    endpoints = [
        "https://overpass-api.de/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter",
        "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    ]
    for ep in endpoints:
        try:
            print(f"Querying {ep} for {name} {bbox}...")
            raw = fetch_bytes(
                ep,
                data=data_bytes,
                headers={
                    "User-Agent": "CampusAtlasResearch/1.0 (academic cartography)",
                    "Content-Type": "application/x-www-form-urlencoded",
                },
                timeout=120,
            )
            if b"<osm" in raw[:500] and len(raw) > 5000:
                dest = BASE / f"{name}.osm"
                dest.write_bytes(raw)
                print(f"Saved {dest} ({len(raw):,} bytes)")
                return True
            else:
                print(f"  Unexpected ({len(raw)} bytes): {raw[:160]!r}")
        except Exception as ex:
            print(f"  Failed {ep}: {ex}")
            time.sleep(2)
    return False


def fetch_amap_building_details():
    # Fetch targeted AMap building POIs inside Pukou and Mochou using polygon search
    # Pukou polygon in GCJ-02: around 118.598..118.620, 32.055..32.075
    pukou_poly = "118.597,32.054|118.622,32.075"
    mochou_poly = "118.747,32.036|118.757,32.044"
    keywords = [
        "楼", "馆", "堂", "中心", "园", "食堂", "餐厅", "宿舍", "公寓", "操场", "球场",
        "门", "院", "局", "社", "医院", "广场", "湖", "超市", "变电", "礼堂", "剧场"
    ]
    pois = {}
    for scope, poly in [("pukou", pukou_poly), ("mochou", mochou_poly)]:
        for kw in keywords:
            for page in range(1, 4):
                url = "https://restapi.amap.com/v3/place/polygon?" + urllib.parse.urlencode({
                    "key": AMAP_KEY,
                    "polygon": poly,
                    "keywords": kw,
                    "offset": 25,
                    "page": page,
                    "extensions": "all",
                    "output": "JSON",
                })
                try:
                    raw = fetch_bytes(url, timeout=20)
                    res = json.loads(raw.decode("utf-8"))
                    batch = res.get("pois") or []
                    for p in batch:
                        pid = p.get("id")
                        if pid and pid not in pois:
                            p["_scope"] = scope
                            pois[pid] = p
                    if len(batch) < 25:
                        break
                    time.sleep(0.1)
                except Exception as e:
                    print(f"  AMap poly error {scope}/{kw}: {e}")
                    break
    dest = BASE / "amap_campus_buildings.json"
    dest.write_text(json.dumps(list(pois.values()), ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {len(pois)} polygon-filtered AMap POIs to {dest}")


if __name__ == "__main__":
    fetch_jjc_masterplan()
    # Pukou campus WGS-84 center is around (118.6034, 32.0651); extend generously ±0.017 lat/lng
    fetch_overpass("nau_pukou", (32.047, 118.584, 32.083, 118.625))
    time.sleep(3)
    # Mochou campus WGS-84 center is around (118.7466, 32.0417)
    fetch_overpass("nau_mochou", (32.033, 118.737, 32.050, 118.757))
    fetch_amap_building_details()
    print("DONE.")
