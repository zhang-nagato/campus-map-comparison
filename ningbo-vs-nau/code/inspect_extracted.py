#!/usr/bin/env python3
"""Generate diagnostic SVG/HTML overlays for Pukou & Mochou extracted polygons + OSM + AMap POIs."""
import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path

EXT = Path("/Users/zhangqiyue/Desktop/room/nau_work/extracted")
RAW = Path("/Users/zhangqiyue/Desktop/room/nau_work/raw")


def wgs84_to_gcj02(wlng, wlat):
    pi = math.pi; a = 6378245.0; ee = 0.00669342162296594323
    def tlat(x, y):
        r = -100 + 2*x + 3*y + 0.2*y*y + 0.1*x*y + 0.2*math.sqrt(abs(x))
        r += (20*math.sin(6*x*pi) + 20*math.sin(2*x*pi))*2/3
        r += (20*math.sin(y*pi) + 40*math.sin(y/3*pi))*2/3
        r += (160*math.sin(y/12*pi) + 320*math.sin(y*pi/30))*2/3
        return r
    def tlng(x, y):
        r = 300 + x + 2*y + 0.1*x*x + 0.1*x*y + 0.1*math.sqrt(abs(x))
        r += (20*math.sin(6*x*pi) + 20*math.sin(2*x*pi))*2/3
        r += (20*math.sin(x*pi) + 40*math.sin(x/3*pi))*2/3
        r += (150*math.sin(x/12*pi) + 300*math.sin(x/30*pi))*2/3
        return r
    dl = tlat(wlng-105, wlat-35); dg = tlng(wlng-105, wlat-35)
    rl = wlat/180*pi; m = 1 - ee*math.sin(rl)**2; sm = math.sqrt(m)
    dl = (dl*180)/((a*(1-ee))/(m*sm)*pi)
    dg = (dg*180)/(a/sm*math.cos(rl)*pi)
    return wlng+dg, wlat+dl


def gcj_to_meters(glng, glat, c_lng, c_lat):
    rl = math.radians(c_lat)
    e2 = 0.00669437999014
    nu = 6378137.0 / math.sqrt(1 - e2 * math.sin(rl) ** 2)
    rho = 6378137.0 * (1 - e2) / ((1 - e2 * math.sin(rl) ** 2) ** 1.5)
    mx = math.radians(glng - c_lng) * nu * math.cos(rl)
    my = -math.radians(glat - c_lat) * rho  # screen y down = south positive
    return mx, my


def poly_to_path(outer, holes=None):
    parts = ["M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in outer) + "Z"]
    for h in (holes or []):
        parts.append("M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in h) + "Z")
    return "".join(parts)


def load_osm_ways(osm_path, c_lng, c_lat):
    root = ET.parse(osm_path).getroot()
    nodes = {}
    for n in root.findall("node"):
        lon, lat = float(n.attrib["lon"]), float(n.attrib["lat"])
        glng, glat = wgs84_to_gcj02(lon, lat)
        nodes[n.attrib["id"]] = gcj_to_meters(glng, glat, c_lng, c_lat)
    ways = {}
    for w in root.findall("way"):
        nds = [nd.attrib["ref"] for nd in w.findall("nd")]
        pts = [nodes[i] for i in nds if i in nodes]
        tags = {t.attrib["k"]: t.attrib["v"] for t in w.findall("tag")}
        ways[w.attrib["id"]] = (pts, tags)
    return ways


def make_diag(vec_file, osm_file, out_html, title, box_filter):
    vec = json.loads((EXT / vec_file).read_text(encoding="utf-8"))
    W, H = vec["width_m"], vec["height_m"]
    clng, clat = vec["center_gcj"]
    ways = load_osm_ways(RAW / osm_file, clng, clat)

    # Filter buildings inside approximate campus box for numbering
    bx0, by0, bx1, by1 = box_filter
    all_blds = vec["campus_buildings"] + vec["context_buildings"]
    in_blds = []
    out_blds = []
    for b in all_blds:
        if bx0 <= b["cx_m"] <= bx1 and by0 <= b["cy_m"] <= by1 and b["area_m2"] >= 80:
            in_blds.append(b)
        else:
            out_blds.append(b)
    # Sort top-to-bottom, left-to-right for easy visual reading
    in_blds.sort(key=lambda b: (round(b["cy_m"] / 80), b["cx_m"]))

    print(f"=== {title}: {len(in_blds)} candidate buildings in box ===")
    for idx, b in enumerate(in_blds, 1):
        print(f"  #{idx:02d} (cid={b['cid']}): area={b['area_m2']:7.1f} m2  center=({b['cx_m']:6.1f}, {b['cy_m']:6.1f})")

    # Build SVG
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-W/2} {-H/2} {W} {H}" width="1600" height="{int(1600*H/W)}" fill-rule="evenodd">']
    svg.append(f'<rect x="{-W/2}" y="{-H/2}" width="{W}" height="{H}" fill="#F4F1EA"/>')
    for p in vec["parks"]:
        svg.append(f'<path d="{poly_to_path(p["outer"], p["holes"])}" fill="#D6E6CA"/>')
    for w in vec["water"]:
        svg.append(f'<path d="{poly_to_path(w["outer"], w["holes"])}" fill="#AED2EC"/>')
    # OSM roads
    for wid, (pts, tags) in ways.items():
        if "highway" in tags and len(pts) >= 2:
            d = "M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
            sw = 8 if tags["highway"] in ("primary", "secondary", "trunk") else (4.5 if tags["highway"] in ("tertiary", "unclassified", "residential") else 2.2)
            svg.append(f'<path d="{d}" fill="none" stroke="#FFFFFF" stroke-width="{sw}" stroke-linecap="round"/>')
        if wid == "361650327":
            d = "M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts) + "Z"
            svg.append(f'<path d="{d}" fill="none" stroke="#D33" stroke-width="4" stroke-dasharray="12 8"/>')
        if wid == "860380645":
            d = "M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts) + "Z"
            svg.append(f'<path d="{d}" fill="none" stroke="#8000FF" stroke-width="4"/>')
    for b in out_blds:
        svg.append(f'<path d="{poly_to_path(b["outer"], b["holes"])}" fill="#D5D2CA" stroke="#B8B5AC" stroke-width="1"/>')
    fs = 15 if W > 1200 else 7.5
    for idx, b in enumerate(in_blds, 1):
        svg.append(f'<path d="{poly_to_path(b["outer"], b["holes"])}" fill="#4A86C5" fill-opacity="0.72" stroke="#183A63" stroke-width="1.5"/>')
        svg.append(f'<text x="{b["cx_m"]:.1f}" y="{b["cy_m"]:.1f}" text-anchor="middle" dominant-baseline="central" font-size="{fs}" font-weight="700" fill="#111" stroke="#FFF" stroke-width="3" paint-order="stroke">{idx}</text>')

    # Overlay key AMap POIs
    all_p = {}
    for fn in ["amap_pois.json", "amap_campus_buildings.json"]:
        raw = json.loads((RAW / fn).read_text(encoding="utf-8"))
        for p in (raw["pois"] if isinstance(raw, dict) else raw):
            if p.get("id"): all_p[p["id"]] = p
    for p in all_p.values():
        loc = p.get("location", "")
        if "," not in loc: continue
        glng, glat = map(float, loc.split(","))
        mx, my = gcj_to_meters(glng, glat, clng, clat)
        if bx0 <= mx <= bx1 and by0 <= my <= by1:
            nm = p.get("name", "")
            if any(k in nm for k in ["楼", "馆", "堂", "餐厅", "书院", "党校", "学院", "中心", "操场", "宾馆", "宿舍", "超市", "书局"]) and not any(k in nm for k in ["停车场", "外卖", "炸鸡", "蜜雪", "茶百道", "瑞幸", "蜜菓", "馄饨", "煲老大"]):
                short = nm.replace("南京审计大学(浦口校区)", "").replace("南京审计大学浦口校区", "").replace("南京审计大学(莫愁校区)", "").replace("南京审计大学莫愁校区", "").replace("南京审计大学", "")
                svg.append(f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="{3.5 if W>1200 else 2}" fill="#E11"/>')
                svg.append(f'<text x="{mx+5:.1f}" y="{my:.1f}" font-size="{11 if W>1200 else 6}" fill="#900" stroke="#FFF" stroke-width="2.5" paint-order="stroke">{short[:12]}</text>')
    svg.append("</svg>")
    html = f"<!doctype html><html><body style='margin:0;background:#fff'>{''.join(svg)}</body></html>"
    (EXT / out_html).write_text(html, encoding="utf-8")
    # Save candidate list
    (EXT / out_html.replace(".html", "_cands.json")).write_text(json.dumps(in_blds, ensure_ascii=False), encoding="utf-8")


make_diag("pukou_vectors.json", "nau_pukou.osm", "diag_pukou.html", "PUKOU", (-920, -920, 820, 820))
make_diag("mochou_vectors.json", "nau_mochou.osm", "diag_mochou.html", "MOCHOU", (-320, -280, 260, 220))
