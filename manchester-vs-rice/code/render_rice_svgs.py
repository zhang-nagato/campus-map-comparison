#!/usr/bin/env python3
"""Render archival-grade vector SVGs for Rice University (Houston, TX):
1. svg_rice_8000.svg       : Complete Rice University Houston Campus — 2,280 x 2,160 m, strict 1:8,000 (285 x 270 mm)
2. svg_rice_north_4000.svg : Rice Academic, Engineering, Science & North Colleges Core — 1,100 x 800 m, strict 1:4,000 (275 x 200 mm)
3. svg_rice_south_4000.svg : Rice South Colleges (2026 Chao/New Lovett), Arts Corridor, Business, Sports & BRC — 1,100 x 800 m, strict 1:4,000 (275 x 200 mm)
4. ov_RICE_paths.txt       : Exact 1:1 meter-scale silhouettes for interactive drag-overlay vs Manchester.

Matches the exact visual language, archival parchment ground (#F4F1EA), 7-category functional palette,
road casing, and interactive data-id attributes of Manchester's verbatim final project SVGs!
"""
import glob
import json
import math
import os
import xml.etree.ElementTree as ET
from html import escape

BASE = "/Users/zhangqiyue/Desktop/room/rice_manchester_work"
TILES_DIR = os.path.join(BASE, "raw", "tiles")
SVG_DIR = os.path.join(BASE, "svgs")
os.makedirs(SVG_DIR, exist_ok=True)

DATA = json.load(open(os.path.join(BASE, "two_schools_data.json"), encoding="utf-8"))
RICE_ITEMS = [x for x in DATA["items"] if x["school"] == "RICE"]
RICE_GEOMS = DATA["rice_geoms"]

CAT_COLORS = {
    "教学": ("#2E5E99", "#1C3D66", "#DCE7F4"),
    "科研": ("#1D7E76", "#11524D", "#D5EAE7"),
    "行政": ("#C45A3B", "#873822", "#F3DDD5"),
    "生活": ("#D8932F", "#946017", "#F6E8CE"),
    "体育": ("#5E8F43", "#3B5E28", "#DFEAD7"),
    "文博": ("#764F9A", "#4C3068", "#E7DEF0"),
    "医疗": ("#BA4472", "#7D284A", "#F2D8E2"),
}

RICE_ACCENT = "#00205B"  # Official Rice Blue (archival deep navy)

AXIS_ROADS = {
    "Main Street", "Fannin Street", "Bissonnet Street", "Holcombe Boulevard",
    "West Holcombe Boulevard", "Kirby Drive", "Montrose Boulevard",
    "Hermann Drive", "South Main Street", "Almeda Road",
}

BIG_ROADS = {
    "University Boulevard", "Sunset Boulevard", "Greenbriar Drive", "Rice Boulevard",
    "Morningside Drive", "Kelvin Drive", "Times Boulevard", "Shakespeare Street",
    "Inner Loop Road", "Outer Loop Road", "Loop Road", "Laboratory Loop",
    "Stockton Street", "Dryden Road", "Pressler Street", "Cambridge Street",
    "South Boulevard", "North Boulevard", "Cherokee Street", "Mandell Street",
    "Ashby Street", "Dunstan Road", "Amherst Street",
}

def wgs84_ll(lat_deg):
    a = 6378137.0
    e2 = 0.0066943799901413165
    phi = math.radians(lat_deg)
    s, c = math.sin(phi), math.cos(phi)
    d = math.sqrt(1.0 - e2 * s * s)
    return math.radians(1.0) * a / d * c, math.radians(1.0) * a * (1.0 - e2) / (d ** 3)

def fmt(v):
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s

def bbox_of(pts):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))

def boxes_overlap(b1, b2, pad=0.0):
    return not (b1[2] + pad < b2[0] or b1[0] - pad > b2[2] or b1[3] + pad < b2[1] or b1[1] - pad > b2[3])

def ring_to_d(pts, close=True, min_seg=0.7):
    if len(pts) < 2: return ""
    out = [pts[0]]
    for p in pts[1:]:
        if abs(p[0] - out[-1][0]) + abs(p[1] - out[-1][1]) >= min_seg:
            out.append(p)
    if close:
        if len(out) < 3: return ""
        if out[0] == out[-1]: out = out[:-1]
        if len(out) < 3: return ""
        return "M" + " ".join(f"{fmt(x)},{fmt(y)}" for x, y in out) + "Z"
    return "M" + " ".join(f"{fmt(x)},{fmt(y)}" for x, y in out) if len(out) >= 2 else ""

def stitch_ways(way_node_lists, allow_close_open=False):
    segs = [list(w) for w in way_node_lists if len(w) >= 2]
    rings = []
    while segs:
        cur = segs.pop(0)
        if cur[0] == cur[-1] and len(cur) >= 4:
            rings.append(cur); continue
        changed = True
        while changed and cur[0] != cur[-1]:
            changed = False
            for idx, s in enumerate(segs):
                if s[0] == cur[-1]: cur.extend(s[1:]); segs.pop(idx); changed = True; break
                elif s[-1] == cur[-1]: cur.extend(list(reversed(s[:-1]))); segs.pop(idx); changed = True; break
                elif s[-1] == cur[0]: cur = s[:-1] + cur; segs.pop(idx); changed = True; break
                elif s[0] == cur[0]: cur = list(reversed(s[1:])) + cur; segs.pop(idx); changed = True; break
        if len(cur) >= 4 and cur[0] == cur[-1]:
            rings.append(cur)
        elif allow_close_open and len(cur) >= 6:
            rings.append(cur + [cur[0]])
    return rings

def est_text_w(text, fs):
    w = 0.0
    for ch in text:
        if ord(ch) > 127: w += fs * 1.02
        elif ch in "ilIj1.,:;!'|· /()-": w += fs * 0.36
        elif ch in "mwMW@%": w += fs * 0.85
        elif ch.isupper(): w += fs * 0.68
        else: w += fs * 0.54
    return w

def parse_base_tiles(tiles_dir):
    tile_paths = sorted(glob.glob(os.path.join(tiles_dir, "*.osm")))
    print(f"Parsing & merging base cartography from {len(tile_paths)} Rice OSM tiles...")
    nodes, ways, rels = {}, {}, {}
    for tp in tile_paths:
        for ev, el in ET.iterparse(tp, events=("end",)):
            t = el.tag
            if t == "node":
                nodes[el.attrib["id"]] = (float(el.attrib["lon"]), float(el.attrib["lat"]))
                el.clear()
            elif t == "way":
                wid = el.attrib["id"]
                nds = [c.attrib["ref"] for c in el if c.tag == "nd" and "ref" in c.attrib]
                tags = {c.attrib["k"]: c.attrib["v"] for c in el if c.tag == "tag"}
                if wid in ways:
                    old_n, old_t = ways[wid]
                    if len(nds) < len(old_n): nds = old_n
                    m = dict(old_t); m.update(tags)
                    ways[wid] = (nds, m)
                else:
                    ways[wid] = (nds, tags)
                el.clear()
            elif t == "relation":
                rid = el.attrib["id"]
                mems = [(c.attrib["type"], c.attrib["ref"], c.attrib.get("role", "")) for c in el if c.tag == "member"]
                tags = {c.attrib["k"]: c.attrib["v"] for c in el if c.tag == "tag"}
                if tags or mems:
                    rels[rid] = (mems, tags)
                el.clear()

    base = {
        "park": [], "water": [], "waterline": [], "bld": [], "campus_bound": [],
        "axis": [], "bigroad": [], "road": [], "drive": [],
        "path": [], "trail": [], "rail": [], "pitch": [],
    }
    used_rel_blds = set()

    for rid, (mems, tags) in rels.items():
        oid = f"r{rid}"
        is_water = (
            tags.get("natural") == "water"
            or tags.get("water") in ("river", "lake", "pond", "canal", "basin", "reflecting_pool")
        )
        is_park = (
            tags.get("leisure") in ("park", "garden", "common", "recreation_ground", "playground", "nature_reserve", "golf_course")
            or tags.get("landuse") in ("grass", "recreation_ground", "village_green", "meadow", "forest")
            or tags.get("natural") == "wood"
        )
        is_bld = "building" in tags
        if not (is_water or is_park or is_bld):
            continue
        ow = [ways[ref][0] for tp, ref, role in mems if tp == "way" and role in ("outer", "") and ref in ways]
        iw = [ways[ref][0] for tp, ref, role in mems if tp == "way" and role == "inner" and ref in ways]
        outers = [[nodes[n] for n in r if n in nodes] for r in stitch_ways(ow, allow_close_open=is_water)]
        inners = [[nodes[n] for n in r if n in nodes] for r in stitch_ways(iw, allow_close_open=False)]
        outers = [r for r in outers if len(r) >= 4]
        inners = [r for r in inners if len(r) >= 4]
        if not outers:
            continue
        if is_water:
            base["water"].append((outers, inners, oid))
        elif is_park:
            base["park"].append((outers, inners, oid))
        elif is_bld:
            for tp, ref, role in mems:
                if tp == "way" and role in ("outer", ""): used_rel_blds.add(ref)
            base["bld"].append((outers, inners, oid))

    for wid, (nds, tags) in ways.items():
        pts = [nodes[n] for n in nds if n in nodes]
        if len(pts) < 2: continue
        closed = (len(nds) >= 4 and nds[0] == nds[-1] and len(pts) >= 4)
        hw = tags.get("highway", "")
        nam = tags.get("name", "")
        oid = f"w{wid}"
        if closed and wid == "45185995":
            base["campus_bound"].append(([pts], [], oid))
        elif closed and (tags.get("natural") == "water" or tags.get("waterway") == "riverbank" or tags.get("leisure") == "swimming_pool"):
            base["water"].append(([pts], [], oid))
        elif tags.get("waterway") in ("stream", "river", "drain", "canal") and tags.get("tunnel") != "yes":
            base["waterline"].append((pts, nam))
        elif closed and tags.get("leisure") in ("pitch", "track") and "building" not in tags:
            base["pitch"].append(([pts], [], oid))
        elif closed and (
            tags.get("leisure") in ("park", "garden", "common", "recreation_ground", "playground", "golf_course")
            or tags.get("landuse") in ("grass", "recreation_ground", "village_green", "meadow", "forest")
            or tags.get("natural") == "wood"
        ):
            base["park"].append(([pts], [], oid))
        elif closed and "building" in tags and wid not in used_rel_blds:
            base["bld"].append(([pts], [], oid))
        elif hw and tags.get("tunnel") not in ("yes", "building_passage"):
            if "running trail" in nam.lower():
                base["trail"].append((pts, nam))
            elif hw in ("footway", "path", "steps", "cycleway", "pedestrian", "track"):
                base["path"].append((pts, nam))
            elif hw in ("trunk", "primary", "primary_link", "trunk_link") or nam in AXIS_ROADS:
                base["axis"].append((pts, nam))
            elif hw in ("secondary", "secondary_link", "tertiary", "tertiary_link") or nam in BIG_ROADS:
                base["bigroad"].append((pts, nam))
            elif hw in ("residential", "unclassified", "living_street"):
                base["road"].append((pts, nam))
            elif hw == "service":
                base["drive"].append((pts, nam))
        elif tags.get("railway") in ("rail", "light_rail", "tram", "subway") and tags.get("tunnel") != "yes":
            base["rail"].append((pts, nam))

    print("  Feature counts:", {k: len(v) for k, v in base.items()})
    return base

BASE_RICE = parse_base_tiles(TILES_DIR)

# ---------------------------------------------------------------------------
# Clean Label Placement Engine (Zero-Overlap White-Backed Pills)
# ---------------------------------------------------------------------------
def place_labels(callouts, vx0, vy0, vw, vh, fsize=17.0, pad=3.8, reserved_boxes=None, min_dist=4.5):
    placed = list(reserved_boxes or [])
    out = []
    for ax, ay, id_tag, txt, cat_col, pref, style in callouts:
        id_w = est_text_w(id_tag, fsize * 0.88) if id_tag else 0.0
        txt_w = est_text_w(txt, fsize)
        tw = fsize * 0.82 + (id_w + fsize * 0.38 if id_tag else 0.0) + txt_w + fsize * 0.42
        th = fsize * 1.46
        if isinstance(pref, tuple):
            cands = [
                pref,
                (pref[0] * 1.15, pref[1]),
                (pref[0], pref[1] - th * 1.16),
                (pref[0], pref[1] + th * 1.16),
                (pref[0] * 1.25, pref[1] - th * 1.12),
                (pref[0] * 1.25, pref[1] + th * 1.12),
                (pref[0], pref[1] - th * 2.25),
                (pref[0], pref[1] + th * 2.25),
                (pref[0] - tw * 0.32, pref[1] - th * 1.30),
                (pref[0] + tw * 0.32, pref[1] + th * 1.30),
                (pref[0] + tw * 0.32, pref[1] - th * 1.30),
                (pref[0] - tw * 0.32, pref[1] + th * 1.30),
            ]
        else:
            d1 = 34.0 if vw <= 1300 else 58.0
            d2 = 65.0 if vw <= 1300 else 112.0
            pmap = {
                "W": [(-d1 - tw / 2, 0), (-d2 - tw / 2, -th * 1.1), (-d2 - tw / 2, th * 1.1)],
                "E": [(d1 + tw / 2, 0), (d2 + tw / 2, -th * 1.1), (d2 + tw / 2, th * 1.1)],
                "N": [(0, -d1 * 0.72), (-tw * 0.4, -d1), (tw * 0.4, -d1)],
                "S": [(0, d1 * 0.72), (-tw * 0.4, d1), (tw * 0.4, d1)],
            }
            cands = pmap.get(pref, pmap["E"]) + [(-d2 - tw / 2, 0), (d2 + tw / 2, 0)]

        chosen = None
        for dx, dy in cands:
            lx, ly = ax + dx, ay + dy
            bx0, by0, bx1, by1 = lx - tw / 2, ly - th / 2, lx + tw / 2, ly + th / 2
            if bx0 < vx0 + 8 or bx1 > vx0 + vw - 8 or by0 < vy0 + 8 or by1 > vy0 + vh - 8:
                continue
            if not any(boxes_overlap((bx0, by0, bx1, by1), pb, pad) for pb in placed):
                chosen = (lx, ly, bx0, by0, bx1, by1)
                break
        if chosen is None:
            dx, dy = cands[0]
            for step in range(1, 36):
                for sgn in (1, -1):
                    lx = max(vx0 + 8 + tw / 2, min(vx0 + vw - 8 - tw / 2, ax + dx))
                    ly = max(vy0 + 8 + th / 2, min(vy0 + vh - 8 - th / 2, ay + dy + sgn * step * (th * 0.56)))
                    bx0, by0, bx1, by1 = lx - tw / 2, ly - th / 2, lx + tw / 2, ly + th / 2
                    if not any(boxes_overlap((bx0, by0, bx1, by1), pb, pad) for pb in placed):
                        chosen = (lx, ly, bx0, by0, bx1, by1)
                        break
                if chosen: break
        if chosen is None:
            continue
        lx, ly, bx0, by0, bx1, by1 = chosen
        placed.append((bx0, by0, bx1, by1))

        ex = max(bx0, min(bx1, ax))
        ey = max(by0, min(by1, ay))
        if math.hypot(ex - ax, ey - ay) > min_dist:
            out.append(
                f'<line x1="{fmt(ax)}" y1="{fmt(ay)}" x2="{fmt(ex)}" y2="{fmt(ey)}" '
                f'stroke="#233744" stroke-width="{fmt(fsize*0.072)}" opacity="0.58"/>'
                f'<circle cx="{fmt(ax)}" cy="{fmt(ay)}" r="{fmt(fsize*0.145)}" fill="{cat_col}" stroke="#FAF8F2" stroke-width="{fmt(fsize*0.072)}"/>'
            )
        out.append(
            f'<rect x="{fmt(bx0)}" y="{fmt(by0)}" width="{fmt(tw)}" height="{fmt(th)}" rx="{fmt(fsize*0.22)}" '
            f'fill="#FDFCF8" fill-opacity="0.95" stroke="#9E968A" stroke-width="{fmt(fsize*0.072)}"/>'
        )
        cur_x = bx0 + fsize * 0.38
        out.append(f'<circle cx="{fmt(cur_x)}" cy="{fmt(ly)}" r="{fmt(fsize*0.14)}" fill="{cat_col}"/>')
        cur_x += fsize * 0.35
        if id_tag:
            out.append(
                f'<text x="{fmt(cur_x)}" y="{fmt(ly + fsize*0.32)}" font-size="{fmt(fsize*0.88)}" font-weight="700" fill="{cat_col}">{escape(id_tag)}</text>'
            )
            cur_x += id_w + fsize * 0.36
        out.append(
            f'<text x="{fmt(cur_x)}" y="{fmt(ly + fsize*0.32)}" font-size="{fmt(fsize)}" font-weight="600" fill="#182B38">{escape(txt)}</text>'
        )
    return "\n".join(out)

# ---------------------------------------------------------------------------
# Master Rice University Vector SVG Renderer
# ---------------------------------------------------------------------------
def render_rice_svg(
    site_id, items, lon0, lat0, vw, vh, scale_denom,
    grid_cols, grid_rows, callouts_spec, road_labels,
    zone_badges, quad_labels, fsize=16.5, show_id_tag=False
):
    kx, ky = wgs84_ll(lat0)
    def to_xy(lon, lat):
        return ((lon - lon0) * kx, (lat0 - lat) * ky)
    def ring_xy(r):
        return [to_xy(p[0], p[1]) for p in r]

    vx0, vy0 = -vw / 2.0, -vh / 2.0
    vbb = (vx0 - 80, vy0 - 80, vx0 + vw + 80, vy0 + vh + 80)
    scale_mul = scale_denom / 8000.0

    active_oids = {oid for it in items for oid in it["osm_ids"]}

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" class="campus-svg" data-site="{site_id}" '
        f'viewBox="{fmt(vx0)} {fmt(vy0)} {fmt(vw)} {fmt(vh)}" '
        f'stroke-linejoin="round" stroke-linecap="round" fill-rule="evenodd" '
        f'preserveAspectRatio="xMidYMid meet">'
    ]

    # 1. Archival parchment ground
    parts.append(f'<rect x="{fmt(vx0-30)}" y="{fmt(vy0-30)}" width="{fmt(vw+60)}" height="{fmt(vh+60)}" fill="#F4F1EA"/>')

    # 2. Official Rice Campus Territory Lush Arboretum Tint (OSM w45185995 — 300-acre oak-lined campus!)
    cb_ds = []
    for outers, inners, _ in BASE_RICE["campus_bound"]:
        ops = [ring_xy(r) for r in outers]
        ips = [ring_xy(r) for r in inners]
        d = "".join(ring_to_d(r, True, 1.3 * scale_mul) for r in ops + ips)
        if d: cb_ds.append(d)
    if cb_ds:
        parts.append(f'<path class="campus-tint" fill="#BBD1B0" fill-opacity="0.28" d="' + "".join(cb_ds) + '"/>')

    # 3. Parks, Hermann Park, Harris Gully, Quads & Gardens
    park_ds = []
    for outers, inners, _ in BASE_RICE["park"]:
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        ips = [ring_xy(r) for r in inners]
        d = "".join(ring_to_d(r, True, 0.9 * scale_mul) for r in ops + ips)
        if d: park_ds.append(d)
    if park_ds:
        parts.append(f'<path class="parks" fill="#C9DCBF" stroke="#B4C9A7" stroke-width="{fmt(0.85*scale_mul)}" d="' + "".join(park_ds) + '"/>')

    # 4. Sports Pitches, Tennis Courts, Baseball Diamond, Football Field, Track
    p_ds = []
    for outers, inners, _ in BASE_RICE["pitch"]:
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        d = "".join(ring_to_d(r, True, 0.9 * scale_mul) for r in ops)
        if d: p_ds.append(d)
    if p_ds:
        parts.append(f'<path fill="#A6C892" stroke="#6E9D53" stroke-width="{fmt(1.0*scale_mul)}" opacity="0.78" d="' + "".join(p_ds) + '"/>')

    # 5. Water (Aquatics Center Pool, Hermann Park Reflecting Pool, Mecom Fountain)
    w_ds = []
    for outers, inners, _ in BASE_RICE["water"]:
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        ips = [ring_xy(r) for r in inners]
        d = "".join(ring_to_d(r, True, 0.9 * scale_mul) for r in ops + ips)
        if d: w_ds.append(d)
    if w_ds:
        parts.append(f'<path class="water" fill="#B5D4E0" stroke="#7FA9BC" stroke-width="{fmt(1.1*scale_mul)}" d="' + "".join(w_ds) + '"/>')

    # 6. Campus Walkways, Iconic 2.93-mile Outer Running Trail, Streets, Main St METRORail
    path_ds = []
    for pts, _ in BASE_RICE["path"]:
        xy = ring_xy(pts)
        if not boxes_overlap(bbox_of(xy), vbb): continue
        d = ring_to_d(xy, False, 1.5 * scale_mul)
        if d: path_ds.append(d)
    if path_ds:
        parts.append(f'<path fill="none" stroke="#DDD8CA" stroke-width="{fmt(1.4*scale_mul)}" d="' + "".join(path_ds) + '"/>')

    trail_ds = []
    for pts, _ in BASE_RICE["trail"]:
        xy = ring_xy(pts)
        if not boxes_overlap(bbox_of(xy), vbb): continue
        d = ring_to_d(xy, False, 1.4 * scale_mul)
        if d: trail_ds.append(d)
    if trail_ds:
        parts.append(f'<path fill="none" stroke="#B79E74" stroke-width="{fmt(2.5*scale_mul)}" stroke-dasharray="{fmt(5*scale_mul)},{fmt(3*scale_mul)}" opacity="0.72" d="' + "".join(trail_ds) + '"/>')

    for rk, sw_out, sw_in, c_out, c_in in [
        ("drive",    3.8,  2.4, "#D6D1C6", "#FCFBF8"),
        ("road",     6.2,  4.2, "#CBC7BC", "#FFFFFF"),
        ("bigroad",  9.5,  7.0, "#B8C0C2", "#FFFFFF"),
        ("axis",    13.0, 10.0, "#8FA5B5", "#FFFFFF"),
    ]:
        rds = []
        for pts, _ in BASE_RICE[rk]:
            xy = ring_xy(pts)
            if not boxes_overlap(bbox_of(xy), vbb): continue
            d = ring_to_d(xy, False, 1.4 * scale_mul)
            if d: rds.append(d)
        if rds:
            ds_all = "".join(rds)
            parts.append(f'<path fill="none" stroke="{c_out}" stroke-width="{fmt(sw_out*scale_mul)}" d="{ds_all}"/>')
            parts.append(f'<path fill="none" stroke="{c_in}" stroke-width="{fmt(sw_in*scale_mul)}" d="{ds_all}"/>')

    # METRORail Red Line along Main Street / Fannin Street
    rl_ds = []
    for pts, _ in BASE_RICE["rail"]:
        xy = ring_xy(pts)
        if not boxes_overlap(bbox_of(xy), vbb): continue
        d = ring_to_d(xy, False, 1.4 * scale_mul)
        if d: rl_ds.append(d)
    if rl_ds:
        ds_rl = "".join(rl_ds)
        parts.append(f'<path fill="none" stroke="#B84B4B" stroke-width="{fmt(2.2*scale_mul)}" stroke-dasharray="{fmt(7*scale_mul)},{fmt(4*scale_mul)}" opacity="0.78" d="{ds_rl}"/>')

    # 7. Background Context Buildings (Texas Medical Center, Rice Village, Boulevard Oaks, Museum District)
    bg_ds = []
    for outers, inners, oid in BASE_RICE["bld"]:
        if oid in active_oids: continue
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        ips = [ring_xy(r) for r in inners]
        d = "".join(ring_to_d(r, True, 1.0 * scale_mul) for r in ops + ips)
        if d: bg_ds.append(d)
    if bg_ds:
        parts.append(f'<path class="bg-blds" fill="#DDD9CE" stroke="#C5C0B4" stroke-width="{fmt(0.75*scale_mul)}" d="' + "".join(bg_ds) + '"/>')

    # 8. Active Rice University Campus Buildings (7-Category Functional Color System!)
    parts.append('<g class="campus-bld">')
    item_xy = {}
    poly_xy = {}
    for it in items:
        bid = it["id"]
        fill_c, stroke_c, _ = CAT_COLORS[it["cat"]]
        ds = []
        for oid in it["osm_ids"]:
            g = RICE_GEOMS[oid]
            pts0 = [p for r in g["outers"] for p in r[:-1]]
            if pts0:
                plon = sum(p[0] for p in pts0) / len(pts0)
                plat = sum(p[1] for p in pts0) / len(pts0)
                poly_xy[oid] = to_xy(plon, plat)
            for r in g["outers"] + g["inners"]:
                xy = ring_xy(r)
                d = ring_to_d(xy, True, 0.4 * scale_mul)
                if d: ds.append(d)
        if not ds: continue
        d_full = "".join(ds)
        primary_oid = it["osm_ids"][0]
        cx, cy = poly_xy.get(primary_oid, to_xy(it["clon"], it["clat"]))
        item_xy[bid] = (cx, cy)
        title_txt = f"{bid} [Rice] {it['name']} ({it['cat']}, 约{it['val']:,}㎡)"
        parts.append(f'<g class="building" data-id="{bid}" data-zone="{it["cat"]}" data-school="RICE">')
        parts.append(f'<title>{escape(title_txt)}</title>')
        parts.append(f'<path d="{d_full}" fill="{fill_c}" stroke="{stroke_c}" stroke-width="{fmt(1.3*scale_mul)}"/>')
        parts.append('</g>')
    parts.append('</g>')

    # 9. Official Rice University Main Campus Boundary Dashed Outline (w45185995)
    if cb_ds:
        d_cb = "".join(cb_ds)
        parts.append('<g class="campus-border" fill="none">')
        parts.append(f'<path d="{d_cb}" stroke="#FFFFFF" stroke-width="{fmt(4.0*scale_mul)}" opacity="0.72"/>')
        parts.append(f'<path d="{d_cb}" stroke="{RICE_ACCENT}" stroke-width="{fmt(2.0*scale_mul)}" stroke-dasharray="{fmt(11*scale_mul)},{fmt(6*scale_mul)}" opacity="0.82"/>')
        parts.append('</g>')

    # 10. Crisp Coordinate Grid Lines
    nc, nr = len(grid_cols), len(grid_rows)
    cw, ch = vw / nc, vh / nr
    parts.append('<g class="map-grid">')
    for i in range(1, nc):
        gx = vx0 + i * cw
        parts.append(f'<line x1="{fmt(gx)}" y1="{fmt(vy0)}" x2="{fmt(gx)}" y2="{fmt(vy0+vh)}" stroke="#7D868C" stroke-width="{fmt(0.75*scale_mul)}" stroke-dasharray="{fmt(6*scale_mul)},{fmt(6*scale_mul)}" opacity="0.32"/>')
    for j in range(1, nr):
        gy = vy0 + j * ch
        parts.append(f'<line x1="{fmt(vx0)}" y1="{fmt(gy)}" x2="{fmt(vx0+vw)}" y2="{fmt(gy)}" stroke="#7D868C" stroke-width="{fmt(0.75*scale_mul)}" stroke-dasharray="{fmt(6*scale_mul)},{fmt(6*scale_mul)}" opacity="0.32"/>')
    parts.append('</g>')

    # 11. Road & Urban Context Labels
    parts.append('<g class="road-labels" font-family="Avenir Next, PingFang SC, sans-serif">')
    for lon, lat, rtxt, ang, rfs in road_labels:
        rx, ry = to_xy(lon, lat)
        if not (vx0 + 22 < rx < vx0 + vw - 22 and vy0 + 18 < ry < vy0 + vh - 18): continue
        fs_r = rfs * scale_mul
        parts.append(
            f'<text x="{fmt(rx)}" y="{fmt(ry)}" transform="rotate({ang},{fmt(rx)},{fmt(ry)})" '
            f'text-anchor="middle" font-size="{fmt(fs_r)}" font-weight="600" font-style="italic" '
            f'fill="#54636B" stroke="#F4F1EA" stroke-width="{fmt(fs_r*0.26)}" paint-order="stroke">{escape(rtxt)}</text>'
        )
    parts.append('</g>')

    # 12. Iconic Campus Greens, Quads & Neighboring Urban Landmarks
    reserved = []
    parts.append('<g class="quad-labels" font-family="Avenir Next, PingFang SC, sans-serif">')
    for lon, lat, qtxt, qfs in quad_labels:
        qx, qy = to_xy(lon, lat)
        if not (vx0 + 18 < qx < vx0 + vw - 18 and vy0 + 15 < qy < vy0 + vh - 15): continue
        fs_q = qfs * scale_mul
        parts.append(
            f'<text x="{fmt(qx)}" y="{fmt(qy)}" text-anchor="middle" font-size="{fmt(fs_q)}" font-weight="700" font-style="italic" '
            f'fill="#3D6B37" stroke="#EBF2E6" stroke-width="{fmt(fs_q*0.26)}" paint-order="stroke">{escape(qtxt)}</text>'
        )
        qw = est_text_w(qtxt, fs_q)
        reserved.append((qx - qw/2, qy - fs_q*0.8, qx + qw/2, qy + fs_q*0.4))
    parts.append('</g>')

    # 13. District Banner Badges
    parts.append('<g class="zone-badges" font-family="Avenir Next, PingFang SC, sans-serif">')
    for lon, lat, ztxt, zcol, zfs in zone_badges:
        zx, zy = to_xy(lon, lat)
        if not (vx0 + 18 < zx < vx0 + vw - 18 and vy0 + 15 < zy < vy0 + vh - 15): continue
        fs_z = zfs * scale_mul
        zw = est_text_w(ztxt, fs_z) + fs_z * 1.15
        zh = fs_z * 1.56
        reserved.append((zx - zw/2, zy - zh/2, zx + zw/2, zy + zh/2))
        parts.append(
            f'<rect x="{fmt(zx - zw/2)}" y="{fmt(zy - zh/2)}" width="{fmt(zw)}" height="{fmt(zh)}" rx="{fmt(fs_z*0.26)}" '
            f'fill="{zcol}" fill-opacity="0.93" stroke="#FFFFFF" stroke-width="{fmt(1.2*scale_mul)}"/>'
            f'<text x="{fmt(zx)}" y="{fmt(zy + fs_z*0.33)}" text-anchor="middle" font-size="{fmt(fs_z)}" font-weight="700" fill="#FFFFFF">{escape(ztxt)}</text>'
        )
    parts.append('</g>')

    # 14. Zero-Overlap Building Callouts
    by_id = {x["id"]: x for x in items}
    co_rows = []
    for entry in callouts_spec:
        if len(entry) == 4:
            bid, lbl, pref, oid_override = entry
        else:
            bid, lbl, pref = entry
            oid_override = None
        if bid not in item_xy: continue
        it = by_id[bid]
        ax, ay = poly_xy[oid_override] if (oid_override and oid_override in poly_xy) else item_xy[bid]
        if not (vx0 + 8 < ax < vx0 + vw - 8 and vy0 + 8 < ay < vy0 + vh - 8): continue
        cat_col = CAT_COLORS[it["cat"]][0]
        id_tag = bid if show_id_tag else ""
        co_rows.append((ax, ay, id_tag, lbl, cat_col, pref, "own"))

    parts.append('<g class="callout-labels" font-family="Avenir Next, PingFang SC, sans-serif">')
    parts.append(place_labels(co_rows, vx0, vy0, vw, vh, fsize=fsize * scale_mul, pad=3.8 * scale_mul, reserved_boxes=reserved, min_dist=4.5 * scale_mul))
    parts.append('</g>')
    parts.append('</svg>')
    return "\n".join(parts)

# ==============================================================================
# MAP 1: RICE UNIVERSITY COMPLETE CAMPUS AT STRICT 1:8,000 (2,280 x 2,160 m -> 285 x 270 mm)
# Center lon0=-95.4052, lat0=29.7180 | Grid: A-G (7 cols) x 1-6 (6 rows)
# Rice has generous open space BOTH north of Sunset Blvd & south of University Blvd,
# so we fan labels cleanly outward into the open north, south, west, and east margins!
# ==============================================================================
CALLOUTS_8000 = [
    # Far North & North Residential Colleges (fan labels N / NE)
    ("R48", "Rice Graduate Apts 研究生公寓",    (-230, -55)),
    ("R32", "FE&P 校园基建与北后勤",            (-250, -145)),
    ("R49", "Duncan 邓肯书院(第11院)",          (-165, -215)),
    ("R53", "Martel 马特尔书院(第9院)",         (-60, -270)),
    ("R45", "Jones 琼斯书院 & 北食堂",          (150, -255)),
    ("R57", "Brown 布朗书院(第6院)",            (225, -195)),
    ("R66", "Wiess 校长官邸",                   (170, -120)),
    ("R80", "Rich 校园健康中心",                (245, -75)),
    ("R43", "Huff 校友之家",                    (230, -25)),
    ("R52", "McMurtry 麦克默特里书院",           (-220, -250)),

    # Engineering & Natural Sciences Quads (fan N / NW into open West/North lawn)
    ("R16", "OEDK 工程设计创客厨房",            (-240, -195)),
    ("R22", "O'Connor 工程科学旗舰(2023)",      (-270, -145)),
    ("R04", "Duncan Hall 计算工程楼",           (-280, -90)),
    ("R28", "Ryon 土木环境实验楼",              (-260, -245)),
    ("R30", "Mudd 计算科学中心",                (-270, -195)),
    ("R29", "Space Science 空间科技楼",         (-225, -145)),
    ("R27", "Brockman 物理科研楼",              (-250, -195)),
    ("R24", "Dell Butcher 纳米科研楼",          (-200, -135)),
    ("R23", "Anderson 生物实验楼 & 温室",       (-195, -90)),
    ("R06", "George R. Brown 工程楼",           (-255, -250)),
    ("R25", "Keck 化学科研楼",                  (-265, -295)),

    # Academic Quad & East Main St Corridor (fan E cleanly without crossing leader lines!)
    ("R36", "Lovett Hall 行政主楼(Sallyport)",  (215, -35)),
    ("R13", "Herzstein 历史物理楼",             (245, -80)),
    ("R09", "Sewall 人文社科大楼",              (220, 10)),
    ("R35", "Allen Center 校级行政总部",        (215, 55)),
    ("R64", "Cohen House 教职工俱乐部",         (185, 95)),
    ("R37", "Cambridge 行政办公 & 7层车库",     (215, 130)),
    ("R76", "Fondren 总图书馆",                 (265, -130)),
    ("R08", "Anderson & Cannady 建筑学院",      (285, -175)),
    ("R14", "Humanities 人文主楼",              (260, 175)),

    # South Residential Colleges (fan E cleanly in North-to-South vertical order -> ZERO crossings!)
    ("R47", "Baker 贝克书院(第1院)",            (255, 195)),
    ("R56", "Main St 本科公寓(原老洛维特)",      (230, 180)),
    ("R50", "Will Rice 书院(第2院)",            (275, 225)),
    ("R58", "Sid Richardson 12层书院",          (225, 215)),
    ("R59", "New Lovett 新洛维特书院(2026)",     (225, 260)),
    ("R62", "Chao 赵氏第12书院(2026)",          (230, 310)),
    ("R54", "Hanszen 木构新翼书院(第3院)",       (265, 340)),
    ("R55", "Wiess 威斯书院(第4院)",            (270, 385)),

    # Central Core, Business, Gibbs, RMC, Baker Institute
    ("R71", "Gibbs 综合健身与水上中心",          (-125, -175)),
    ("R46", "RMC 莱斯纪念学生中心",              (-135, -240)),
    ("R63", "Brochstein 玻璃社交亭",            (-160, -295)),
    ("R01", "McNair 琼斯商学院",                (-150, -130)),
    ("R02", "Virani 商学院新楼(2026)",          (-165, -80)),
    ("R12", "Herring 亚洲/人文研究楼",          (-35, 310)),
    ("R26", "Baker 公共政策研究院",             (70, 360)),
    ("R11", "Kraft 社会科学旗舰楼",             (75, 415)),

    # West Arts Corridor, Sports & BRC (fan S / SW / NW into open margins!)
    ("R03", "Alice Pratt Brown 音乐学院",       (-135, -205)),
    ("R77", "Brockman 歌剧院(2020)",            (-165, -255)),
    ("R78", "Moody 穆迪当代艺术中心",           (-165, 225)),
    ("R05", "Sarofim 视觉艺术大楼(2026)",       (-175, 275)),
    ("R07", "Anderson-Clarke 继续教育",         (-195, 170)),
    ("R40", "RUPD 校警局与急救队",              (-200, 330)),
    ("R69", "Tudor 篮球馆 & Fox 馆",            (25, 285)),
    ("R72", "Reckling 棒球场(6,193座)",          (10, 345)),
    ("R75", "Ley 田径场与足球场",               (-15, 230)),
    ("R21", "BRC 10层生物联合科研大厦",          (-20, 140)),

    # West Athletics & Rice Village / Greenbriar Housing (fan W / N / S!)
    ("R74", "George R. Brown 14片网球中心",      (25, -210)),
    ("R73", "Patterson 体育表现中心",            (15, -275)),
    ("R68", "Rice Stadium 4.7万人橄榄球场",      (10, 260)),
    ("R70", "Waltrip 全尺寸室内训练馆",          (-25, -295)),
    ("R38", "Greenbriar 行政楼",                (-10, -345)),
    ("R65", "Rice 校园幼教中心",                (70, -235)),
    ("R44", "Rice Village & 晨边研究生公寓",     (95, 235)),
]

ROADS_8000 = [
    (-95.4058, 29.7227, "Sunset Blvd", 0, 13.0),
    (-95.4038, 29.7263, "Bissonnet St", 0, 12.2),
    (-95.4062, 29.7124, "University Blvd", 0, 13.2),
    (-95.4126, 29.7192, "Greenbriar Dr", -90, 13.0),
    (-95.3964, 29.7166, "Main St · METRORail Red Line", -58, 12.8),
    (-95.4048, 29.7197, "Inner Loop Rd", 0, 11.2),
    (-95.4090, 29.7224, "2.93 mi 环校橡树跑道", 0, 10.6),
    (-95.4152, 29.7186, "Rice Village (商圈)", 0, 11.5),
    (-95.3968, 29.7106, "Texas Medical Center (非校产)", 0, 11.2),
]

QUADS_8000 = [
    (-95.3986, 29.7187, "Academic Quad", 11.0),
    (-95.4016, 29.7176, "Central Quad", 11.0),
    (-95.3999, 29.7204, "Engineering Quad", 10.4),
    (-95.4085, 29.7202, "West Lot & Intramural Fields", 11.2),
    (-95.3946, 29.7184, "Hermann Park (赫曼公园)", 11.5),
]

ZONES_8000 = [
    (-95.3960, 29.7253, "北区 · 五大住宿书院与研究生公寓", "#D8932F", 13.2),
    (-95.4075, 29.7235, "西区 · NCAA 体育竞技与绿茵草坪", "#5E8F43", 13.2),
    (-95.4085, 29.7108, "西南 · 8号门艺术走廊与演艺群", "#764F9A", 13.2),
    (-95.3962, 29.7115, "南区 · 七大书院(含2026新院)与 BRC", "#1D7E76", 13.2),
]

svg_8000 = render_rice_svg(
    "RICE_8000", RICE_ITEMS,
    lon0=-95.4052, lat0=29.7180, vw=2280.0, vh=2160.0, scale_denom=8000,
    grid_cols="ABCDEFG", grid_rows="123456",
    callouts_spec=CALLOUTS_8000, road_labels=ROADS_8000,
    zone_badges=ZONES_8000, quad_labels=QUADS_8000,
    fsize=16.5, show_id_tag=False
)
with open(os.path.join(SVG_DIR, "svg_rice_8000.svg"), "w", encoding="utf-8") as f:
    f.write(svg_8000)
print(f"Saved svg_rice_8000.svg ({len(svg_8000):,} bytes)")

# ==============================================================================
# MAP 2A: RICE ACADEMIC, ENGINEERING, SCIENCE & NORTH COLLEGES AT STRICT 1:4,000 (1,100 x 800 m -> 275 x 200 mm)
# Center lon0=-95.3997, lat0=29.7196 | Covers ALL Academic/Engineering/Science Quads + ALL 5 North Colleges + RMC/Gibbs/McNair!
# ==============================================================================
CALLOUTS_NORTH_4000 = [
    # North Colleges (Top-East)
    ("R49", "Duncan 邓肯书院(第11院)",       (-105, -55)),
    ("R53", "Martel 马特尔书院(第9院)",       (-15, -75)),
    ("R45", "Jones 琼斯书院 & 北食堂",        (95, -75)),
    ("R57", "Brown 布朗书院(第6院)",          (115, -35)),
    ("R66", "Wiess 校长官邸",                 (5, -60)),
    ("R80", "Rich 校园健康中心",              (95, 10)),
    ("R43", "Huff 校友之家",                  (105, 50)),
    ("R60", "West Servery 西食堂",            (-110, -20)),
    ("R52", "McMurtry 麦克默特里书院",         (100, -15)),

    # North Service & Engineering Quad
    ("R32", "FE&P 校园基建与北后勤",           (-135, -35)),
    ("R16", "OEDK 工程设计创客厨房",           (-135, 5)),
    ("R28", "Ryon 土木环境实验楼",            (-145, 40)),
    ("R18", "Maxfield 统计楼(1912老馆)",       (-140, -65)),
    ("R39", "Central Plant 中央能源厂",        (-135, 75)),
    ("R22", "O'Connor 工程科学旗舰(2023)",     (115, -55)),
    ("R04", "Duncan Hall 计算工程楼",          (125, -15)),
    ("R15", "Cox 机械工程楼",                 (-135, 105)),
    ("R19", "Herman Brown 数学楼",            (-140, 140)),
    ("R30", "Mudd 计算科学中心",              (-135, 40)),

    # Science Quad (West-Central)
    ("R29", "Space Science 空间科技楼",        (-135, -45)),
    ("R27", "Brockman 物理科研楼",             (-145, -10)),
    ("R79", "Hamman 500座剧场",               (-135, -80)),
    ("R24", "Dell Butcher 纳米科研楼",         (-135, 25)),
    ("R31", "Keith-Wiess 地球行星楼",          (-140, 60)),
    ("R23", "Anderson 生物实验楼 & 温室",       (-140, 95)),
    ("R25", "Keck 化学科研楼",                 (120, 45)),
    ("R06", "George R. Brown 工程楼",          (-125, 130)),

    # Academic Quad & East Main St
    ("R08", "Anderson & Cannady 建筑学院",     (120, 85)),
    ("R13", "Herzstein 历史物理楼",            (120, 35)),
    ("R36", "Lovett Hall 行政主楼",            (115, 70)),
    ("R76", "Fondren 总图书馆",               (-115, 65)),
    ("R09", "Sewall 人文社科楼",               (115, 105)),
    ("R17", "Rayzor 语言文学楼",               (120, 140)),
    ("R14", "Humanities 人文主楼",             (-45, 145)),
    ("R35", "Allen Center 行政总部",           (110, 140)),
    ("R64", "Cohen House 教职工俱乐部",        (105, 175)),
    ("R37", "Cambridge 办公楼",                (95, 210)),
    ("R33", "Cambridge 7层停车楼",             (105, 245)),

    # Central-West & South Edge visible in 2A
    ("R71", "Gibbs 综合健身与水上中心",         (-125, 40)),
    ("R46", "RMC 莱斯纪念学生中心",             (-130, 85)),
    ("R63", "Brochstein 玻璃社交亭",           (-120, 120)),
    ("R01", "McNair 琼斯商学院",               (-130, 125)),
    ("R02", "Virani 商学院新楼(2026)",         (-130, 160)),
    ("R12", "Herring 亚洲/人文楼",             (-115, 160)),
    ("R47", "Baker 贝克书院(第1院)",           (105, 210)),
]

ROADS_NORTH_4000 = [
    (-95.4025, 29.7227, "Sunset Blvd", 0, 14.5),
    (-95.3958, 29.7186, "Main St · METRORail", -58, 14.0),
    (-95.4025, 29.7196, "Inner Loop Rd", 0, 13.0),
    (-95.3964, 29.7219, "Outer Loop Rd", 0, 12.8),
]

QUADS_NORTH_4000 = [
    (-95.3986, 29.7187, "Academic Quad 学术中庭", 13.5),
    (-95.3999, 29.7204, "Engineering Quad", 12.5),
    (-95.4016, 29.7176, "Central Quad", 13.0),
    (-95.3969, 29.7193, "Founder's Court", 12.2),
]

svg_north_4000 = render_rice_svg(
    "RICE_NORTH_4000", RICE_ITEMS,
    lon0=-95.3994, lat0=29.7196, vw=1100.0, vh=800.0, scale_denom=4000,
    grid_cols="ABCDE", grid_rows="1234",
    callouts_spec=CALLOUTS_NORTH_4000, road_labels=ROADS_NORTH_4000,
    zone_badges=[], quad_labels=QUADS_NORTH_4000,
    fsize=16.8, show_id_tag=True
)
with open(os.path.join(SVG_DIR, "svg_rice_north_4000.svg"), "w", encoding="utf-8") as f:
    f.write(svg_north_4000)
print(f"Saved svg_rice_north_4000.svg ({len(svg_north_4000):,} bytes)")

# ==============================================================================
# MAP 2B: RICE SOUTH COLLEGES (2026), ARTS CORRIDOR, BUSINESS, SPORTS & BRC AT STRICT 1:4,000 (1,100 x 800 m -> 275 x 200 mm)
# Center lon0=-95.4030, lat0=29.7143 | Covers ALL 7 South Colleges + Chao/New Lovett + Arts Corridor + Tudor/Reckling + BRC!
# ==============================================================================
CALLOUTS_SOUTH_4000 = [
    # Business, Music, Arts Corridor (West side)
    ("R01", "McNair 琼斯商学院",               (-135, -35)),
    ("R02", "Virani 商学院新楼(2026)",          (-145, 5)),
    ("R03", "Alice Pratt Brown 音乐学院",       (-135, -45)),
    ("R77", "Brockman 歌剧院(2020)",            (-145, 5)),
    ("R07", "Anderson-Clarke 继续教育",         (-135, -30)),
    ("R20", "MOD 1–6 模块化教学群",             (-115, 25)),
    ("R40", "RUPD 校警局与急救中心",             (-135, 65)),
    ("R42", "物流收发与邮局",                   (-130, 100)),
    ("R78", "Moody 穆迪当代艺术中心",            (-140, 45)),
    ("R05", "Sarofim 视觉艺术大楼(2026)",        (-145, 90)),

    # Central-South Academic & Athletics
    ("R26", "Baker 公共政策研究院",             (-125, -40)),
    ("R11", "Kraft 社会科学旗舰楼",             (-130, 0)),
    ("R12", "Herring 亚洲/人文楼",              (-110, -70)),
    ("R10", "Solar 艺术工坊 & PCF 1–4",         (-115, 45)),
    ("R67", "MCC 多元文化中心",                 (-105, -25)),
    ("R69", "Tudor 篮球馆 & Fox 馆",            (-135, -25)),
    ("R72", "Reckling 棒球场 & The Roost",       (-140, 45)),
    ("R75", "Ley 田径与足球场看台",              (-125, 35)),
    ("R21", "BRC 10层生物联合科研大厦",          (-155, 10)),

    # ALL 7 South Residential Colleges + Serveries (East side -> fan E into Main St / TMC margin!)
    ("R35", "Allen Center 行政总部",            (95, -50)),
    ("R37", "Cambridge 行政办公楼",             (115, -15)),
    ("R33", "Cambridge 7层停车楼",              (115, 20)),
    ("R47", "Baker 贝克书院(第1院)",            (145, -55)),
    ("R50", "Will Rice 书院(第2院)",            (145, 55)),
    ("R56", "Main St 本科公寓(原老洛维特)",      (125, 60)),
    ("R61", "Seibel & 南主街新食堂(2026)",       (140, 105)),
    ("R58", "Sid Richardson 12层书院",          (130, 100)),
    ("R59", "New Lovett 新洛维特书院(2026)",     (130, 145)),
    ("R62", "Chao 赵氏第12书院(2026)",          (135, 185)),
    ("R54", "Hanszen 木构新翼书院(第3院)",       (145, 145)),
    ("R51", "South Servery 南区中央食堂",        (-125, 90)),
    ("R55", "Wiess 威斯书院(第4院)",            (-130, 125)),
    ("R34", "South Plant 南区能源厂",           (130, 180)),
    ("R41", "住宿餐饮管理楼",                   (-115, 155)),
]

ROADS_SOUTH_4000 = [
    (-95.4055, 29.7124, "University Blvd", 0, 15.0),
    (-95.3988, 29.7130, "Main St · METRORail Red Line", -58, 14.2),
    (-95.4068, 29.7149, "Entrance 8 艺术门户", 0, 13.0),
    (-95.3992, 29.7112, "Texas Medical Center (非校产)", 0, 12.6),
]

QUADS_SOUTH_4000 = [
    (-95.4036, 29.7168, "West Quad", 13.5),
    (-95.4008, 29.7137, "Harris Gully 生态湿地", 12.5),
    (-95.4036, 29.7135, "Cameron Field 棒球场", 12.8),
    (-95.4020, 29.7129, "Holloway Field", 12.5),
]

svg_south_4000 = render_rice_svg(
    "RICE_SOUTH_4000", RICE_ITEMS,
    lon0=-95.4030, lat0=29.7143, vw=1100.0, vh=800.0, scale_denom=4000,
    grid_cols="ABCDE", grid_rows="1234",
    callouts_spec=CALLOUTS_SOUTH_4000, road_labels=ROADS_SOUTH_4000,
    zone_badges=[], quad_labels=QUADS_SOUTH_4000,
    fsize=16.8, show_id_tag=True
)
with open(os.path.join(SVG_DIR, "svg_rice_south_4000.svg"), "w", encoding="utf-8") as f:
    f.write(svg_south_4000)
print(f"Saved svg_rice_south_4000.svg ({len(svg_south_4000):,} bytes)")

# ==============================================================================
# OVERLAY SILHOUETTE PATHS (1:1 True Meter Scale centered on Fondren Library / Central Quad!)
# ==============================================================================
kx, ky = wgs84_ll(29.7176)
ov_lon0, ov_lat0 = -95.4022, 29.7176  # Centered right on Rice Central Quad / Fondren Library!
ov_parts = []
for it in RICE_ITEMS:
    fill_c = CAT_COLORS[it["cat"]][0]
    ds = []
    for oid in it["osm_ids"]:
        g = RICE_GEOMS[oid]
        for r in g["outers"] + g["inners"]:
            xy = [((p[0] - ov_lon0) * kx, (ov_lat0 - p[1]) * ky) for p in r]
            d = ring_to_d(xy, True, 0.7)
            if d: ds.append(d)
    if ds:
        ov_parts.append(f'<path class="ov-b" data-id="{it["id"]}" data-zone="{it["cat"]}" fill="{fill_c}" fill-opacity="0.86" stroke="#00205B" stroke-width="1.2" d="{"".join(ds)}"/>')

ov_path = os.path.join(SVG_DIR, "ov_RICE_paths.txt")
with open(ov_path, "w", encoding="utf-8") as f:
    f.write("\n".join(ov_parts))
print(f"Saved {ov_path} ({len(ov_parts)} building silhouettes)")
print("ALL RICE UNIVERSITY SVGs RENDERED SUCCESSFULLY!")
