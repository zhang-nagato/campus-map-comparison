#!/usr/bin/env python3
"""
Refine NAU Pukou (2160x2160m) & Mochou (896x768m) building footprints from AMap z17 flat 2D tiles,
clip strictly to campus boundaries, heal AMap text-label bites, and build satellite+AMap verification overlays.
"""
import json
import math
import struct
import xml.etree.ElementTree as ET
import zlib
from collections import deque
from pathlib import Path

from extract_amap_vectors import (
    gcj02_to_wgs84,
    wgs84_to_gcj02,
    lng_lat_to_merc_px,
    read_png_indexed,
    trace_components_to_polygons,
)

ROOT = Path("/Users/zhangqiyue/Desktop/room/nau_work")
GRID_DIR = ROOT / "ortho/amap_grid"
ORTHO_DIR = ROOT / "ortho"
RAW = ROOT / "raw"
EXT = ROOT / "extracted"


def classify_z17(r, g, b):
    """Exact AMap zoom-17 palette classification."""
    # Water #acd1fe
    if b - r >= 45 and b >= 220 and g >= 185 and r <= 195:
        return 3
    # Park #cee7a6
    if g - b >= 35 and g >= 210 and r >= 185 and b <= 190:
        return 2
    # Campus blue-grey #dbe9ef
    if abs(r - 219) <= 8 and abs(g - 233) <= 8 and abs(b - 239) <= 8:
        return 1
    # Building fill inside campus/park: #eef0eb (238,240,235), #ebede8, #ebefdc, #f1f0e9 (context bld), #e8e6e0
    if abs(r - 238) <= 5 and abs(g - 240) <= 5 and abs(b - 235) <= 5:
        return 4
    if abs(r - 235) <= 4 and abs(g - 239) <= 4 and abs(b - 220) <= 6:
        return 4
    # In AMap z17, buildings inside urban cream/grey blocks are #f1f0e9 (241,240,233) or #edebe6?
    # Wait: let's distinguish building (#f1f0e9 / #e8e6e0 / #e5e2db) vs urban compound ground (#edebe6)!
    if abs(r - 241) <= 3 and abs(g - 240) <= 3 and abs(b - 233) <= 4:
        return 5
    if abs(r - 232) <= 4 and abs(g - 230) <= 4 and abs(b - 224) <= 4:
        return 5
    # Pure white road / halo
    if r >= 250 and g >= 250 and b >= 250:
        return 7
    # Urban background cream #fbf8f1 or residential compound #edebe6
    if r >= 234 and g >= 232 and b >= 225:
        return 0
    # Text / icons / lines / pink commercial (#e8dfec)
    if r > 225 and b > 225 and g < 228:
        return 4  # pink commercial block like 停云湾商业广场 inside campus!
    return 6


def point_in_poly(x, y, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def gcj_to_meters(glng, glat, c_lng, c_lat):
    rl = math.radians(c_lat)
    e2 = 0.00669437999014
    nu = 6378137.0 / math.sqrt(1 - e2 * math.sin(rl) ** 2)
    rho = 6378137.0 * (1 - e2) / ((1 - e2 * math.sin(rl) ** 2) ** 1.5)
    mx = math.radians(glng - c_lng) * nu * math.cos(rl)
    my = -math.radians(glat - c_lat) * rho
    return mx, my


def stitch_single_or_grid(tiles, zoom, center_lng, center_lat, width_m, height_m, m_per_px):
    rl = math.radians(center_lat)
    e2 = 0.00669437999014
    nu = 6378137.0 / math.sqrt(1 - e2 * math.sin(rl) ** 2)
    m_per_zpx = (2.0 * math.pi * nu * math.cos(rl)) / (256.0 * (2 ** zoom))
    cx_z, cy_z = lng_lat_to_merc_px(center_lng, center_lat, zoom)
    W = int(round(width_m / m_per_px))
    H = int(round(height_m / m_per_px))
    grid = bytearray(W * H)

    scored = []
    for t in tiles:
        dist = (t["cx_z"] - cx_z) ** 2 + (t["cy_z"] - cy_z) ** 2
        scored.append((dist, t))
    scored.sort(key=lambda x: -x[0])

    for _, t in scored:
        tw, th, ct, bpp, plte, rows = read_png_indexed(t["path"])
        pal_cls = [classify_z17(*rgb) for rgb in plte] if ct == 3 else None
        tcx, tcy = t["cx_z"], t["cy_z"]
        z_left = tcx - (tw / 2 - 16) * 0.5
        z_right = tcx + (tw / 2 - 16) * 0.5
        z_top = tcy - (th / 2 - 16) * 0.5
        z_bot = tcy + (th / 2 - 34) * 0.5

        gx0 = max(0, int(((z_left - cx_z) * m_per_zpx + width_m / 2) / m_per_px))
        gx1 = min(W, int(((z_right - cx_z) * m_per_zpx + width_m / 2) / m_per_px))
        gy0 = max(0, int(((z_top - cy_z) * m_per_zpx + height_m / 2) / m_per_px))
        gy1 = min(H, int(((z_bot - cy_z) * m_per_zpx + height_m / 2) / m_per_px))

        scale_ix = 2.0 * m_per_px / m_per_zpx
        base_ix = (cx_z - tcx) * 2.0 + tw / 2.0 - (width_m / 2.0) * (2.0 / m_per_zpx) + 0.5 * scale_ix
        base_iy = (cy_z - tcy) * 2.0 + th / 2.0 - (height_m / 2.0) * (2.0 / m_per_zpx) + 0.5 * scale_ix

        for gy in range(gy0, gy1):
            iy = int(base_iy + gy * scale_ix)
            if iy < 0 or iy >= th:
                continue
            rbytes = rows[iy]
            row_off = gy * W
            for gx in range(gx0, gx1):
                ix = int(base_ix + gx * scale_ix)
                if 0 <= ix < tw:
                    c = pal_cls[rbytes[ix]] if pal_cls else classify_z17(rbytes[ix * bpp], rbytes[ix * bpp + 1], rbytes[ix * bpp + 2])
                    grid[row_off + gx] = c
    return W, H, grid


def heal_buildings_strong(W, H, grid, target_classes, max_blob=3500):
    """
    Stronger healing for AMap text labels sitting on top of buildings:
    1) Any class 6 (text/icon) pixel directly touching building OR part of a text+halo blob
       that touches building pixels on >= 35% of its non-text perimeter is healed into building,
       UNLESS it connects to the global road network (large white component > max_blob).
    2) Also run a 2px morphological closing ONLY across class 6/7 pixels (never across campus ground 1, park 2, or water 3!).
    """
    mask = bytearray(1 if c in target_classes else 0 for c in grid)

    # First pass: heal class 6/7 connected blobs <= max_blob that border buildings on >= 40% of non-(6,7) perimeter
    visited = bytearray(W * H)
    for y in range(1, H - 1):
        roff = y * W
        for x in range(1, W - 1):
            idx = roff + x
            if visited[idx] or mask[idx]:
                continue
            if grid[idx] not in (6, 7):
                continue
            q = deque([idx])
            visited[idx] = 1
            comp = [idx]
            b_touch = 0
            bg_touch = 0
            too_big = False
            while q:
                cur = q.popleft()
                cy, cx = divmod(cur, W)
                for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                    if ny < 0 or ny >= H or nx < 0 or nx >= W:
                        bg_touch += 1
                        continue
                    nidx = ny * W + nx
                    if mask[nidx]:
                        b_touch += 1
                    elif grid[nidx] in (6, 7):
                        if not visited[nidx]:
                            visited[nidx] = 1
                            if len(comp) < max_blob:
                                comp.append(nidx)
                                q.append(nidx)
                            else:
                                too_big = True
                    else:
                        bg_touch += 1
            if not too_big and b_touch > 0 and b_touch >= bg_touch * 0.85:
                for p in comp:
                    mask[p] = 1

    # Second pass: horizontal and vertical 1D bridge across class 6/7 up to 22 px ONLY if both ends are mask==1!
    # This cleanly heals multi-line Chinese text labels cutting horizontally across a building!
    for y in range(H):
        roff = y * W
        x = 0
        while x < W:
            if mask[roff + x]:
                x += 1
                continue
            if grid[roff + x] in (6, 7) and x > 0 and mask[roff + x - 1]:
                x0 = x
                while x < W and not mask[roff + x] and grid[roff + x] in (6, 7) and (x - x0) <= 26:
                    x += 1
                if x < W and mask[roff + x] and (x - x0) <= 26:
                    for k in range(x0, x):
                        mask[roff + k] = 1
            else:
                x += 1
    for x in range(W):
        y = 0
        while y < H:
            if mask[y * W + x]:
                y += 1
                continue
            if grid[y * W + x] in (6, 7) and y > 0 and mask[(y - 1) * W + x]:
                y0 = y
                while y < H and not mask[y * W + x] and grid[y * W + x] in (6, 7) and (y - y0) <= 26:
                    y += 1
                if y < H and mask[y * W + x] and (y - y0) <= 26:
                    for k in range(y0, y):
                        mask[k * W + x] = 1
            else:
                y += 1
    return mask


def load_osm_campus_poly(osm_path, way_id, c_lng, c_lat):
    root = ET.parse(osm_path).getroot()
    nodes = {}
    for n in root.findall("node"):
        glng, glat = wgs84_to_gcj02(float(n.attrib["lon"]), float(n.attrib["lat"]))
        nodes[n.attrib["id"]] = gcj_to_meters(glng, glat, c_lng, c_lat)
    for w in root.findall("way"):
        if w.attrib["id"] == way_id:
            return [nodes[nd.attrib["ref"]] for nd in w.findall("nd") if nd.attrib["ref"] in nodes]
    return []


def poly_to_path(outer, holes=None):
    parts = ["M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in outer) + "Z"]
    for h in (holes or []):
        parts.append("M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in h) + "Z")
    return "".join(parts)


def build_sat_overlay_html(name, W_m, H_m, c_lng_gcj, c_lat_gcj, sat_meta_file, sat_dir, campus_blds, boundary_poly, pois, out_html):
    """Build an HTML verification page with Esri Satellite orthophoto tiles + extracted numbered building polygons + UTF-8 POI labels."""
    smeta = json.loads((ORTHO_DIR / sat_meta_file).read_text(encoding="utf-8"))
    z = smeta["zoom"]
    # Convert GCJ center to WGS-84 because Esri Satellite tiles are pure WGS-84!
    c_wlng, c_wlat = gcj02_to_wgs84(c_lng_gcj, c_lat_gcj)
    rl = math.radians(c_wlat)
    e2 = 0.00669437999014
    nu = 6378137.0 / math.sqrt(1 - e2 * math.sin(rl) ** 2)
    m_per_zpx = (2.0 * math.pi * nu * math.cos(rl)) / (256.0 * (2 ** z))
    cx_z, cy_z = lng_lat_to_merc_px(c_wlng, c_wlat, z)

    # Tile images inside SVG <image> elements positioned in exact meters!
    imgs = []
    for tx in range(smeta["x0"], smeta["x1"] + 1):
        for ty in range(smeta["y0"], smeta["y1"] + 1):
            tp = ORTHO_DIR / sat_dir / f"{tx}_{ty}.jpg"
            if not tp.exists() or tp.stat().st_size < 1000:
                continue
            x_m = (tx * 256.0 - cx_z) * m_per_zpx
            y_m = (ty * 256.0 - cy_z) * m_per_zpx
            tw_m = 256.0 * m_per_zpx
            imgs.append(f'<image href="file://{tp}" x="{x_m:.2f}" y="{y_m:.2f}" width="{tw_m:.2f}" height="{tw_m:.2f}" opacity="0.72"/>')

    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-W_m/2} {-H_m/2} {W_m} {H_m}" width="1800" height="{int(1800*H_m/W_m)}" fill-rule="evenodd">']
    svg.append(f'<rect x="{-W_m/2}" y="{-H_m/2}" width="{W_m}" height="{H_m}" fill="#222"/>')
    svg.extend(imgs)
    if boundary_poly:
        d = "M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in boundary_poly) + "Z"
        svg.append(f'<path d="{d}" fill="none" stroke="#FFEB3B" stroke-width="{3.5 if W_m>1200 else 1.8}" stroke-dasharray="10 6"/>')

    fs = 14 if W_m > 1200 else 7
    for idx, b in enumerate(campus_blds, 1):
        svg.append(f'<path d="{poly_to_path(b["outer"], b["holes"])}" fill="#2196F3" fill-opacity="0.48" stroke="#FFFFFF" stroke-width="{1.6 if W_m>1200 else 0.9}"/>')
        svg.append(f'<text x="{b["cx_m"]:.1f}" y="{b["cy_m"]:.1f}" text-anchor="middle" dominant-baseline="central" font-family="PingFang SC,sans-serif" font-size="{fs}" font-weight="700" fill="#FFF" stroke="#000" stroke-width="{3.2 if W_m>1200 else 1.8}" paint-order="stroke">{idx}</text>')

    for nm, mx, my in pois:
        svg.append(f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="{3 if W_m>1200 else 1.6}" fill="#FF1744" stroke="#FFF" stroke-width="1"/>')
        svg.append(f'<text x="{mx+5:.1f}" y="{my:.1f}" font-family="PingFang SC,sans-serif" font-size="{11 if W_m>1200 else 5.5}" font-weight="600" fill="#FFEB3B" stroke="#000" stroke-width="{2.6 if W_m>1200 else 1.4}" paint-order="stroke">{nm}</text>')
    svg.append("</svg>")

    html = f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>{name}</title></head><body style="margin:0;background:#111">{"".join(svg)}</body></html>'
    (EXT / out_html).write_text(html, encoding="utf-8")


def main():
    meta = json.loads((GRID_DIR / "grid_meta.json").read_text(encoding="utf-8"))

    # Load all AMap POIs
    all_p = {}
    for fn in ["amap_pois.json", "amap_campus_buildings.json"]:
        raw = json.loads((RAW / fn).read_text(encoding="utf-8"))
        for p in (raw["pois"] if isinstance(raw, dict) else raw):
            if p.get("id"):
                all_p[p["id"]] = p

    # === 1. PUKOU CAMPUS (2160 x 2160 m) ===
    pc = meta["pukou_center_gcj"]
    p_tiles = [{"path": GRID_DIR / t["file"], "cx_z": t["cx_z17"], "cy_z": t["cy_z17"]} for t in meta["tiles"]]
    W, H, grid = stitch_single_or_grid(p_tiles, 17, pc[0], pc[1], 2160.0, 2160.0, 1.0)
    cb_mask = heal_buildings_strong(W, H, grid, {4}, max_blob=3500)
    pukou_all_c4 = trace_components_to_polygons(W, H, cb_mask, 2160.0, 2160.0, 1.0, min_area_m2=65.0, dp_eps_m=1.0)

    # Campus boundary from OSM W361650327
    pukou_boundary = load_osm_campus_poly(RAW / "nau_pukou.osm", "361650327", pc[0], pc[1])
    pukou_in = [b for b in pukou_all_c4 if point_in_poly(b["cx_m"], b["cy_m"], pukou_boundary)]
    pukou_in.sort(key=lambda b: (round(b["cy_m"] / 70), b["cx_m"]))
    print(f"=== PUKOU CAMPUS INSIDE W361650327: {len(pukou_in)} polygons, sum area={sum(b['area_m2'] for b in pukou_in):.1f} m2 ===")
    for i, b in enumerate(pukou_in, 1):
        print(f"  P{i:02d}: area={b['area_m2']:7.1f} m2  center=({b['cx_m']:6.1f}, {b['cy_m']:6.1f})")

    p_pois = []
    for p in all_p.values():
        loc = p.get("location", "")
        if "," not in loc: continue
        mx, my = gcj_to_meters(*map(float, loc.split(",")), pc[0], pc[1])
        if point_in_poly(mx, my, pukou_boundary):
            nm = p.get("name", "")
            if any(k in nm for k in ["楼", "馆", "堂", "餐厅", "书院", "党校", "学院", "中心", "操场", "宾馆", "宿舍", "超市", "书局", "广场"]) and not any(k in nm for k in ["停车场", "外卖", "炸鸡", "蜜雪", "茶百道", "瑞幸", "蜜菓", "馄饨", "煲老大", "麦当劳", "肯德基", "一鸣", "沪上", "驿站", "快递"]):
                short = nm.replace("南京审计大学(浦口校区)", "").replace("南京审计大学浦口校区", "").replace("南京审计大学", "").lstrip("-")
                p_pois.append((short[:14], mx, my))

    build_sat_overlay_html("Pukou Satellite Verify", 2160.0, 2160.0, pc[0], pc[1], "pukou_sat_z17_meta.json", "pukou_sat_z17", pukou_in, pukou_boundary, p_pois, "verify_pukou_sat.html")
    (EXT / "pukou_in_healed.json").write_text(json.dumps({"center_gcj": pc, "boundary": pukou_boundary, "buildings": pukou_in}, ensure_ascii=False), encoding="utf-8")

    # === 2. MOCHOU CAMPUS from amap_mochou_z17.png (flat 2D!) ===
    # amap_mochou_z17.png was fetched at location 118.7518,32.0397 zoom=17 scale=2 -> 2048x2048px = ~1038m x 1038m!
    mc = [118.7518, 32.0397]
    mcx, mcy = lng_lat_to_merc_px(mc[0], mc[1], 17)
    m_tiles = [{"path": ORTHO_DIR / "amap_mochou_z17.png", "cx_z": mcx, "cy_z": mcy}]
    mW, mH, mgrid = stitch_single_or_grid(m_tiles, 17, mc[0], mc[1], 896.0, 768.0, 0.5)
    mcb_mask = heal_buildings_strong(mW, mH, mgrid, {4}, max_blob=2500)
    mochou_c4 = trace_components_to_polygons(mW, mH, mcb_mask, 896.0, 768.0, 0.5, min_area_m2=45.0, dp_eps_m=0.8)

    # Approximate Mochou campus polygon (north of Hanzhongmen St, west of Beiyu Rd, south of Fenghuang W St)
    # Inspect all buildings in Mochou core box (-230..+210, -210..+160)
    mochou_core = [b for b in mochou_c4 if -230 <= b["cx_m"] <= 210 and -215 <= b["cy_m"] <= 155]
    mochou_core.sort(key=lambda b: (round(b["cy_m"] / 45), b["cx_m"]))
    print(f"=== MOCHOU CAMPUS CORE (z17 flat 2D): {len(mochou_core)} polygons, sum area={sum(b['area_m2'] for b in mochou_core):.1f} m2 ===")
    for i, b in enumerate(mochou_core, 1):
        print(f"  M{i:02d}: area={b['area_m2']:7.1f} m2  center=({b['cx_m']:6.1f}, {b['cy_m']:6.1f})")

    m_pois = []
    for p in all_p.values():
        loc = p.get("location", "")
        if "," not in loc: continue
        mx, my = gcj_to_meters(*map(float, loc.split(",")), mc[0], mc[1])
        if -250 <= mx <= 230 and -220 <= my <= 180:
            nm = p.get("name", "")
            if any(k in nm for k in ["楼", "馆", "堂", "餐厅", "宿舍", "公寓", "中心", "学院", "审计", "操场"]) and not any(k in nm for k in ["停车场", "外卖", "面馆", "茶百道", "药", "美容"]):
                short = nm.replace("南京审计大学(莫愁校区)", "").replace("南京审计大学莫愁校区", "").replace("南京审计大学(国际校区)", "").replace("南京审计大学", "").lstrip("-")
                m_pois.append((short[:14], mx, my))

    build_sat_overlay_html("Mochou Satellite Verify", 896.0, 768.0, mc[0], mc[1], "mochou_sat_z18_meta.json", "mochou_sat_z18", mochou_core, None, m_pois, "verify_mochou_sat.html")
    (EXT / "mochou_in_healed.json").write_text(json.dumps({"center_gcj": mc, "buildings": mochou_core}, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
