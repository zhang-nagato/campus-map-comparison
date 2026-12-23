#!/usr/bin/env python3
"""Fetch Nanjing Audit University official campus maps, AMap POIs, and OSM geometry."""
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
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


def fetch_url(url, data=None, timeout=30, headers=None):
    hdrs = dict(HEADERS)
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=data, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as resp:
        return resp.read(), resp.headers.get_content_charset() or "utf-8"


def amap_get(endpoint, params):
    p = dict(params)
    p["key"] = AMAP_KEY
    p["output"] = "JSON"
    url = f"https://restapi.amap.com/v3/{endpoint}?" + urllib.parse.urlencode(p)
    raw, _ = fetch_url(url, timeout=20)
    return json.loads(raw.decode("utf-8"))


def fetch_amap_all():
    all_pois = {}

    def add_pois(res, tag):
        pois = res.get("pois") or []
        for p in pois:
            pid = p.get("id")
            if pid and pid not in all_pois:
                p["_tag"] = tag
                all_pois[pid] = p
        return len(pois)

    # 1. Text searches for Pukou and Mochou campus buildings
    text_queries = [
        "南京审计大学",
        "南京审计大学浦口校区",
        "南京审计大学莫愁校区",
        "南京审计大学教学楼",
        "南京审计大学图书馆",
        "南京审计大学体育馆",
        "南京审计大学宿舍",
        "南京审计大学食堂",
        "南京审计大学敏",
        "南京审计大学竞",
        "南京审计大学润园",
        "南京审计大学泽园",
        "南京审计大学澄园",
        "南京审计大学沁园",
        "南京审计大学致远",
        "南京审计大学致明",
        "南京审计大学中和",
        "南京审计大学位育",
        "南京审计大学文心",
        "审计署审计干部教育学院",
        "南京审计大学博物馆",
        "南京审计大学活动中心",
        "南京审计大学礼堂",
        "南京审计大学校医院",
    ]
    for q in text_queries:
        for page in range(1, 4):
            try:
                res = amap_get("place/text", {
                    "keywords": q,
                    "city": "南京",
                    "citylimit": "true",
                    "offset": 25,
                    "page": page,
                    "extensions": "all",
                })
                n = add_pois(res, f"text:{q}")
                if n < 25:
                    break
                time.sleep(0.12)
            except Exception as e:
                print(f"[AMap text error] {q} p{page}: {e}")
                break

    # Find Pukou & Mochou centers from retrieved POIs
    pukou_center = None
    mochou_center = None
    for p in all_pois.values():
        name = p.get("name", "")
        loc = p.get("location", "")
        if not loc or "," not in loc:
            continue
        if "南京审计大学" in name and ("浦口" in name or "雨山西路" in str(p.get("address", ""))):
            if pukou_center is None:
                pukou_center = loc
        if "南京审计大学" in name and ("莫愁" in name or "北圩路" in str(p.get("address", ""))):
            if mochou_center is None:
                mochou_center = loc

    print("Detected GCJ-02 centers -> Pukou:", pukou_center, "Mochou:", mochou_center)
    if not pukou_center:
        pukou_center = "118.6175,32.0675"
    if not mochou_center:
        mochou_center = "118.7495,32.0435"

    # 2. Around searches on Pukou Campus (grid of centers to avoid 25*N truncation)
    plng, plat = [float(x) for x in pukou_center.split(",")]
    grid_offsets = [
        (0, 0), (-0.004, 0), (0.004, 0), (0, -0.004), (0, 0.004),
        (-0.004, 0.004), (0.004, 0.004), (-0.004, -0.004), (0.004, -0.004),
    ]
    for idx, (dlng, dlat) in enumerate(grid_offsets):
        loc = f"{plng + dlng:.6f},{plat + dlat:.6f}"
        for types in ["141201|140000|190000|080000|120000|050000|090000|150500", ""]:
            for page in range(1, 5):
                try:
                    params = {
                        "location": loc,
                        "radius": 900,
                        "offset": 25,
                        "page": page,
                        "extensions": "all",
                    }
                    if types:
                        params["types"] = types
                    res = amap_get("place/around", params)
                    n = add_pois(res, f"around_pukou_{idx}")
                    if n < 25:
                        break
                    time.sleep(0.1)
                except Exception as e:
                    print(f"[AMap around pukou error] {idx}: {e}")
                    break

    # Surrounding landmarks within 2200m of Pukou Campus (metro, parks, hospitals, schools)
    for kw in ["地铁站", "公园", "广场", "医院", "中学", "大学"]:
        try:
            res = amap_get("place/around", {
                "location": pukou_center,
                "keywords": kw,
                "radius": 2200,
                "offset": 25,
                "page": 1,
                "extensions": "all",
            })
            add_pois(res, f"pukou_ctx:{kw}")
            time.sleep(0.1)
        except Exception as e:
            print(f"[AMap ctx error] {kw}: {e}")

    # 3. Around search on Mochou Campus
    for page in range(1, 5):
        try:
            res = amap_get("place/around", {
                "location": mochou_center,
                "radius": 650,
                "offset": 25,
                "page": page,
                "extensions": "all",
            })
            n = add_pois(res, "around_mochou")
            if n < 25:
                break
            time.sleep(0.1)
        except Exception as e:
            print(f"[AMap around mochou error]: {e}")
            break

    out_path = BASE / "amap_pois.json"
    out_path.write_text(
        json.dumps({"pukou_center_gcj02": pukou_center, "mochou_center_gcj02": mochou_center, "pois": list(all_pois.values())},
                   ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Saved {len(all_pois)} unique AMap POIs to {out_path}")
    return pukou_center, mochou_center


def gcj02_to_wgs84(lng, lat):
    """Approximate GCJ-02 to WGS-84 inverse conversion (accurate to ~1m)."""
    import math
    pi = math.pi
    a = 6378245.0
    ee = 0.00669342162296594323

    def transform_lat(x, y):
        ret = -100.0 + 2.0 * x + 3.0 * y + 0.2 * y * y + 0.1 * x * y + 0.2 * math.sqrt(abs(x))
        ret += (20.0 * math.sin(6.0 * x * pi) + 20.0 * math.sin(2.0 * x * pi)) * 2.0 / 3.0
        ret += (20.0 * math.sin(y * pi) + 40.0 * math.sin(y / 3.0 * pi)) * 2.0 / 3.0
        ret += (160.0 * math.sin(y / 12.0 * pi) + 320 * math.sin(y * pi / 30.0)) * 2.0 / 3.0
        return ret

    def transform_lng(x, y):
        ret = 300.0 + x + 2.0 * y + 0.1 * x * x + 0.1 * x * y + 0.1 * math.sqrt(abs(x))
        ret += (20.0 * math.sin(6.0 * x * pi) + 20.0 * math.sin(2.0 * x * pi)) * 2.0 / 3.0
        ret += (20.0 * math.sin(x * pi) + 40.0 * math.sin(x / 3.0 * pi)) * 2.0 / 3.0
        ret += (150.0 * math.sin(x / 12.0 * pi) + 300.0 * math.sin(x / 30.0 * pi)) * 2.0 / 3.0
        return ret

    def wgs_to_gcj(wlng, wlat):
        dlat = transform_lat(wlng - 105.0, wlat - 35.0)
        dlng = transform_lng(wlng - 105.0, wlat - 35.0)
        radlat = wlat / 180.0 * pi
        magic = math.sin(radlat)
        magic = 1 - ee * magic * magic
        sqrtmagic = math.sqrt(magic)
        dlat = (dlat * 180.0) / ((a * (1 - ee)) / (magic * sqrtmagic) * pi)
        dlng = (dlng * 180.0) / (a / sqrtmagic * math.cos(radlat) * pi)
        return wlng + dlng, wlat + dlat

    # Iterative refinement for sub-meter accuracy
    wlng, wlat = lng, lat
    for _ in range(6):
        glng, glat = wgs_to_gcj(wlng, wlat)
        wlng += lng - glng
        wlat += lat - glat
    return wlng, wlat


def fetch_overpass(name, south, west, north, east):
    query = f"""[out:xml][timeout:60];
(
  node({south},{west},{north},{east});
  way({south},{west},{north},{east});
  relation({south},{west},{north},{east});
);
out body;
>;
out skel qt;"""
    endpoints = [
        "https://overpass-api.de/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter",
        "https://lz4.overpass-api.de/api/interpreter",
    ]
    data = urllib.parse.urlencode({"data": query}).encode("utf-8")
    for ep in endpoints:
        try:
            print(f"Fetching OSM {name} from {ep} bbox=({south:.5f},{west:.5f},{north:.5f},{east:.5f})...")
            raw, _ = fetch_url(ep, data=data, timeout=90)
            if b"<osm" in raw[:400]:
                out = BASE / f"{name}.osm"
                out.write_bytes(raw)
                print(f"Saved {out} ({len(raw)} bytes)")
                return True
            else:
                print(f"Unexpected response from {ep}: {raw[:200]}")
        except Exception as e:
            print(f"Overpass error on {ep}: {e}")
    return False


def fetch_official_maps():
    pages = {
        "nau_logo_map_page": "https://www.nau.edu.cn/info/1049/2283.htm",
        "lxsy_map_page": "https://lxsy.nau.edu.cn/info/1043/1359.htm",
        "jjc_home": "https://jjc.nau.edu.cn/",
        "mgh_home": "https://mgh.nau.edu.cn/",
        "nau_about": "https://www.nau.edu.cn/xxgk/xxjj.htm",
    }
    direct_imgs = {
        "nau_cartoon_map.jpg": "https://www.nau.edu.cn/_upload/article/images/cb/62/8aa0acd74574a1ccfb98d7ae3fc9/a96e91b7-6712-4a79-a81c-467adebaca0b.jpg",
    }
    found_imgs = dict(direct_imgs)
    for pname, url in pages.items():
        try:
            raw, enc = fetch_url(url, timeout=20)
            html = raw.decode(enc, errors="replace")
            (BASE / f"{pname}.html").write_text(html, encoding="utf-8")
            print(f"Saved page {pname} ({len(html)} chars)")
            # Find image links or sub-links mentioning 平面图 / 地图 / map
            for m in re.finditer(r'src=["\']([^"\']+\.(?:jpg|jpeg|png|webp|gif))["\']', html, re.I):
                img_url = urllib.parse.urljoin(url, m.group(1))
                if any(k in img_url.lower() for k in ["upload", "map", "pmt", "image", "article"]):
                    fname = f"{pname}_{os.path.basename(urllib.parse.urlparse(img_url).path)}"
                    found_imgs[fname] = img_url
            for m in re.finditer(r'href=["\']([^"\']+)["\'][^>]*>([^<]*(?:平面图|校园地图|校园风光|地图|Map)[^<]*)<', html, re.I):
                sub_url = urllib.parse.urljoin(url, m.group(1))
                print(f"  Link in {pname}: {m.group(2).strip()} -> {sub_url}")
                try:
                    sraw, senc = fetch_url(sub_url, timeout=15)
                    shtml = sraw.decode(senc, errors="replace")
                    safe = re.sub(r'[^a-zA-Z0-9]+', '_', m.group(1))[-30:]
                    (BASE / f"{pname}_sub_{safe}.html").write_text(shtml, encoding="utf-8")
                    for im in re.finditer(r'src=["\']([^"\']+\.(?:jpg|jpeg|png|webp))["\']', shtml, re.I):
                        iurl = urllib.parse.urljoin(sub_url, im.group(1))
                        if "upload" in iurl.lower() or "article" in iurl.lower():
                            fname = f"sub_{safe}_{os.path.basename(urllib.parse.urlparse(iurl).path)}"
                            found_imgs[fname] = iurl
                except Exception as se:
                    print(f"    Sub-link fetch failed: {se}")
        except Exception as e:
            print(f"Page fetch error {pname} ({url}): {e}")

    for fname, iurl in found_imgs.items():
        try:
            raw, _ = fetch_url(iurl, timeout=25)
            if len(raw) > 5000:
                (BASE / fname).write_bytes(raw)
                print(f"Downloaded image {fname} ({len(raw)} bytes) from {iurl}")
        except Exception as e:
            print(f"Image fetch error {fname} ({iurl}): {e}")


if __name__ == "__main__":
    pukou_gcj, mochou_gcj = fetch_amap_all()
    plng, plat = gcj02_to_wgs84(*[float(x) for x in pukou_gcj.split(",")])
    mlng, mlat = gcj02_to_wgs84(*[float(x) for x in mochou_gcj.split(",")])
    print(f"WGS-84 Pukou: {plng:.6f}, {plat:.6f}")
    print(f"WGS-84 Mochou: {mlng:.6f}, {mlat:.6f}")
    (BASE / "centers_wgs84.json").write_text(
        json.dumps({"pukou": [plng, plat], "mochou": [mlng, mlat]}, indent=2),
        encoding="utf-8",
    )
    # Pukou bbox: ~3.2 km x 3.2 km (±0.017 deg lng, ±0.015 deg lat)
    fetch_overpass("nau_pukou", plat - 0.015, plng - 0.017, plat + 0.015, plng + 0.017)
    # Mochou bbox: ~1.5 km x 1.5 km (±0.008 deg lng, ±0.007 deg lat)
    fetch_overpass("nau_mochou", mlat - 0.007, mlng - 0.008, mlat + 0.007, mlng + 0.008)
    fetch_official_maps()
