#!/usr/bin/env python3
"""Render archival-grade vector SVGs for Georgia Institute of Technology (Georgia Tech):
1. svg_gt_8000.svg        : Complete Georgia Tech Midtown Campus — 2,240 x 2,160 m, strict 1:8,000 (280 x 270 mm)
2. svg_gt_west_4000.svg   : GT Central-West Precision Core (CRC, Manufacturing, Student Ctr, Bio/Nano Quad) — 1,120 x 820 m, strict 1:4,000 (280 x 205 mm)
3. svg_gt_east_4000.svg   : GT Central-East & Tech Square Core (Clough, Library, Historic Hill, Bobby Dodd, I-75/85 Bridge, Tech Square Ph 1-3) — 1,120 x 820 m, strict 1:4,000 (280 x 205 mm)
4. ov_GT_paths.txt        : Exact 1:1 meter-scale silhouettes for interactive drag-overlay vs Manchester.

Matches the exact visual language, paper ground (#F4F1EA), 7-category functional palette, road casing,
and interactive data-id attributes of Manchester's verbatim final project SVGs!
"""
import glob
import json
import math
import os
import xml.etree.ElementTree as ET
from html import escape

BASE = "/Users/zhangqiyue/Desktop/room/gt_manchester_work"
TILES_DIR = os.path.join(BASE, "raw", "tiles")
SVG_DIR = os.path.join(BASE, "svgs")
os.makedirs(SVG_DIR, exist_ok=True)

DATA = json.load(open(os.path.join(BASE, "two_schools_data.json"), encoding="utf-8"))
GT_ITEMS = [x for x in DATA["items"] if x["school"] == "GT"]
GT_GEOMS = DATA["gt_geoms"]

CAT_COLORS = {
    "教学": ("#2E5E99", "#1C3D66", "#DCE7F4"),
    "科研": ("#1D7E76", "#11524D", "#D5EAE7"),
    "行政": ("#C45A3B", "#873822", "#F3DDD5"),
    "生活": ("#D8932F", "#946017", "#F6E8CE"),
    "体育": ("#5E8F43", "#3B5E28", "#DFEAD7"),
    "文博": ("#764F9A", "#4C3068", "#E7DEF0"),
    "医疗": ("#BA4472", "#7D284A", "#F2D8E2"),
}

GT_ACCENT = "#9A741B"  # Archival Deep Tech Gold (high contrast on parchment)

AXIS_ROADS = {
    "North Avenue Northwest", "North Avenue Northeast", "North Avenue",
    "Northside Drive Northwest", "14th Street Northwest", "14th Street Northeast",
    "Spring Street Northwest", "West Peachtree Street Northwest",
    "Peachtree Street Northeast", "Ponce de Leon Avenue Northeast",
    "Ponce de Leon Avenue Northwest", "Marietta Street Northwest", "Marietta Street",
    "Ivan Allen Junior Boulevard", "Donald Lee Hollowell Parkway Northwest",
    "Howell Mill Road Northwest",
}

BIG_ROADS = {
    "Ferst Drive Northwest", "10th Street Northwest", "10th Street Northeast",
    "Techwood Drive Northwest", "Fifth Street Northwest", "5th Street Northwest",
    "Cherry Street Northwest", "Atlantic Drive Northwest", "Tech Parkway Northwest",
    "Hemphill Avenue Northwest", "Williams Street Northwest", "Fowler Street Northwest",
    "Bobby Dodd Way Northwest", "Fourth Street Northwest", "Sixth Street Northwest",
    "Eighth Street Northwest", "Curran Street Northwest", "State Street Northwest",
    "Dalney Street Northwest", "Centennial Olympic Park Drive Northwest",
    "Luckie Street Northwest", "Spring Techwood Connector", "16th Street Northwest",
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
    print(f"Parsing & merging base cartography from {len(tile_paths)} Georgia Tech OSM tiles...")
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
        "motorway": [], "axis": [], "bigroad": [], "road": [], "drive": [],
        "bridge": [], "path": [], "rail": [], "pitch": [],
    }
    used_rel_blds = set()

    for rid, (mems, tags) in rels.items():
        oid = f"r{rid}"
        is_campus = (rid == "3341535")
        is_water = (
            tags.get("natural") == "water"
            or tags.get("water") in ("river", "lake", "pond", "canal", "basin")
        )
        is_park = (
            tags.get("leisure") in ("park", "garden", "common", "recreation_ground", "playground", "nature_reserve")
            or tags.get("landuse") in ("grass", "recreation_ground", "village_green", "meadow", "forest")
            or tags.get("natural") == "wood"
        )
        is_bld = "building" in tags
        if not (is_campus or is_water or is_park or is_bld):
            continue
        ow = [ways[ref][0] for tp, ref, role in mems if tp == "way" and role in ("outer", "") and ref in ways]
        iw = [ways[ref][0] for tp, ref, role in mems if tp == "way" and role == "inner" and ref in ways]
        outers = [[nodes[n] for n in r if n in nodes] for r in stitch_ways(ow, allow_close_open=(is_water or is_campus))]
        inners = [[nodes[n] for n in r if n in nodes] for r in stitch_ways(iw, allow_close_open=False)]
        outers = [r for r in outers if len(r) >= 4]
        inners = [r for r in inners if len(r) >= 4]
        if not outers:
            continue
        if is_campus:
            base["campus_bound"].append((outers, inners, oid))
        elif is_water:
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
        if closed and wid in ("42831046", "42831542"):
            base["campus_bound"].append(([pts], [], oid))
        elif closed and (tags.get("natural") == "water" or tags.get("waterway") == "riverbank"):
            base["water"].append(([pts], [], oid))
        elif tags.get("waterway") in ("stream", "river", "drain", "canal") and tags.get("tunnel") != "yes":
            base["waterline"].append((pts, nam))
        elif closed and tags.get("leisure") in ("pitch", "track") and "building" not in tags:
            base["pitch"].append(([pts], [], oid))
        elif closed and (
            tags.get("leisure") in ("park", "garden", "common", "recreation_ground", "playground")
            or tags.get("landuse") in ("grass", "recreation_ground", "village_green", "meadow", "forest")
            or tags.get("natural") == "wood"
        ):
            base["park"].append(([pts], [], oid))
        elif closed and "building" in tags and wid not in used_rel_blds:
            base["bld"].append(([pts], [], oid))
        elif hw and tags.get("tunnel") not in ("yes", "building_passage"):
            is_bridge = tags.get("bridge") in ("yes", "viaduct")
            if hw in ("motorway", "motorway_link"):
                base["motorway"].append((pts, nam))
            elif hw in ("footway", "path", "steps", "cycleway", "pedestrian"):
                base["path"].append((pts, nam))
            elif hw in ("trunk", "primary", "primary_link", "trunk_link") or nam in AXIS_ROADS:
                if is_bridge or (tags.get("layer", "0") in ("1", "2") and any(-84.3914 <= p[0] <= -84.3896 for p in pts)):
                    base["bridge"].append((pts, nam))
                else:
                    base["axis"].append((pts, nam))
            elif hw in ("secondary", "secondary_link", "tertiary", "tertiary_link") or nam in BIG_ROADS:
                if is_bridge or (tags.get("layer", "0") in ("1", "2") and any(-84.3914 <= p[0] <= -84.3896 for p in pts)):
                    base["bridge"].append((pts, nam))
                else:
                    base["bigroad"].append((pts, nam))
            elif hw in ("residential", "unclassified", "living_street"):
                base["road"].append((pts, nam))
            elif hw == "service":
                base["drive"].append((pts, nam))
        elif tags.get("railway") in ("rail", "light_rail", "tram", "subway") and tags.get("tunnel") != "yes":
            base["rail"].append((pts, nam))

    print("  Feature counts:", {k: len(v) for k, v in base.items()})
    return base

BASE_GT = parse_base_tiles(TILES_DIR)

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
            for step in range(1, 32):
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
        bg = "#FFFBF2" if style == "partner" else "#FDFCF8"
        bdr = "#1D7E76" if style == "partner" else "#9E968A"
        dash = f' stroke-dasharray="{fmt(fsize*0.16)},{fmt(fsize*0.11)}"' if style == "partner" else ""
        out.append(
            f'<rect x="{fmt(bx0)}" y="{fmt(by0)}" width="{fmt(tw)}" height="{fmt(th)}" rx="{fmt(fsize*0.22)}" '
            f'fill="{bg}" fill-opacity="0.95" stroke="{bdr}" stroke-width="{fmt(fsize*0.072)}"{dash}/>'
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
# Master Georgia Tech Vector SVG Renderer
# ---------------------------------------------------------------------------
def render_gt_svg(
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
    parts.append(f"""<defs>
  <pattern id="ht-partner-{site_id}" width="{fmt(10*scale_mul)}" height="{fmt(10*scale_mul)}" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
    <line x1="0" y1="0" x2="0" y2="{fmt(10*scale_mul)}" stroke="#FAF8F2" stroke-width="{fmt(2.5*scale_mul)}" opacity="0.82"/>
  </pattern>
</defs>""")

    # 1. Archival parchment ground
    parts.append(f'<rect x="{fmt(vx0-30)}" y="{fmt(vy0-30)}" width="{fmt(vw+60)}" height="{fmt(vh+60)}" fill="#F4F1EA"/>')

    # 2. Official Georgia Tech Campus Territory Tint (OSM r3341535 + w42831046 + w42831542)
    cb_ds = []
    for outers, inners, _ in BASE_GT["campus_bound"]:
        ops = [ring_xy(r) for r in outers]
        ips = [ring_xy(r) for r in inners]
        d = "".join(ring_to_d(r, True, 1.3 * scale_mul) for r in ops + ips)
        if d: cb_ds.append(d)
    if cb_ds:
        parts.append(f'<path class="campus-tint" fill="#B3A369" fill-opacity="0.085" d="' + "".join(cb_ds) + '"/>')

    # 3. Parks, Tech Green, EcoCommons, Tech Tower Lawn, Burger Bowl
    park_ds = []
    for outers, inners, _ in BASE_GT["park"]:
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        ips = [ring_xy(r) for r in inners]
        d = "".join(ring_to_d(r, True, 0.9 * scale_mul) for r in ops + ips)
        if d: park_ds.append(d)
    if park_ds:
        parts.append(f'<path class="parks" fill="#C9DCBF" stroke="#B6CCA9" stroke-width="{fmt(0.85*scale_mul)}" d="' + "".join(park_ds) + '"/>')

    # 4. Sports Pitches & Stadium Fields (Grant Field, SAC Fields, Rose Bowl, Tennis Courts, Baseball/Softball)
    p_ds = []
    for outers, inners, _ in BASE_GT["pitch"]:
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        d = "".join(ring_to_d(r, True, 0.9 * scale_mul) for r in ops)
        if d: p_ds.append(d)
    if p_ds:
        parts.append(f'<path fill="#A6C892" stroke="#6E9D53" stroke-width="{fmt(1.0*scale_mul)}" opacity="0.76" d="' + "".join(p_ds) + '"/>')

    # 5. Water (EcoCommons Stormwater Retention & Campus Fountains)
    w_ds = []
    for outers, inners, _ in BASE_GT["water"]:
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        ips = [ring_xy(r) for r in inners]
        d = "".join(ring_to_d(r, True, 1.0 * scale_mul) for r in ops + ips)
        if d: w_ds.append(d)
    if w_ds:
        parts.append(f'<path class="water" fill="#B5D4E0" stroke="#7FA9BC" stroke-width="{fmt(1.1*scale_mul)}" d="' + "".join(w_ds) + '"/>')

    # 6. Walkways, Streets, I-75/I-85 Downtown Connector, and Bridges over the Connector!
    path_ds = []
    for pts, _ in BASE_GT["path"]:
        xy = ring_xy(pts)
        if not boxes_overlap(bbox_of(xy), vbb): continue
        d = ring_to_d(xy, False, 1.6 * scale_mul)
        if d: path_ds.append(d)
    if path_ds:
        parts.append(f'<path fill="none" stroke="#DFDACE" stroke-width="{fmt(1.4*scale_mul)}" d="' + "".join(path_ds) + '"/>')

    for rk, sw_out, sw_in, c_out, c_in in [
        ("drive",    3.8,  2.4, "#D6D1C6", "#FCFBF8"),
        ("road",     6.4,  4.4, "#CBC7BC", "#FFFFFF"),
        ("bigroad",  9.5,  7.0, "#BDC2C2", "#FFFFFF"),
        ("axis",    12.6,  9.6, "#95AAB8", "#FFFFFF"),
    ]:
        rds = []
        for pts, _ in BASE_GT[rk]:
            xy = ring_xy(pts)
            if not boxes_overlap(bbox_of(xy), vbb): continue
            d = ring_to_d(xy, False, 1.4 * scale_mul)
            if d: rds.append(d)
        if rds:
            ds_all = "".join(rds)
            parts.append(f'<path fill="none" stroke="{c_out}" stroke-width="{fmt(sw_out*scale_mul)}" d="{ds_all}"/>')
            parts.append(f'<path fill="none" stroke="{c_in}" stroke-width="{fmt(sw_in*scale_mul)}" d="{ds_all}"/>')

    # I-75 / I-85 Downtown Connector — iconic 14-lane Midtown expressway trench
    mw_ds = []
    for pts, _ in BASE_GT["motorway"]:
        xy = ring_xy(pts)
        if not boxes_overlap(bbox_of(xy), vbb): continue
        d = ring_to_d(xy, False, 1.6 * scale_mul)
        if d: mw_ds.append(d)
    if mw_ds:
        ds_mw = "".join(mw_ds)
        parts.append(f'<path fill="none" stroke="#7E919E" stroke-width="{fmt(16.0*scale_mul)}" d="{ds_mw}"/>')
        parts.append(f'<path fill="none" stroke="#E5DFC8" stroke-width="{fmt(12.2*scale_mul)}" d="{ds_mw}"/>')

    # Bridges spanning OVER I-75/I-85 (Fifth Street Bridge, North Ave Bridge, 10th St Bridge!)
    br_ds = []
    for pts, _ in BASE_GT["bridge"]:
        xy = ring_xy(pts)
        if not boxes_overlap(bbox_of(xy), vbb): continue
        d = ring_to_d(xy, False, 1.2 * scale_mul)
        if d: br_ds.append(d)
    if br_ds:
        ds_br = "".join(br_ds)
        parts.append(f'<path fill="none" stroke="#6E7E8A" stroke-width="{fmt(12.8*scale_mul)}" d="{ds_br}"/>')
        parts.append(f'<path fill="none" stroke="#FFFFFF" stroke-width="{fmt(9.4*scale_mul)}" d="{ds_br}"/>')

    # 7. Background Context Buildings (Midtown Atlanta, Coca-Cola HQ, Emory Midtown, Home Park, West Midtown)
    bg_ds = []
    for outers, inners, oid in BASE_GT["bld"]:
        if oid in active_oids: continue
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        ips = [ring_xy(r) for r in inners]
        d = "".join(ring_to_d(r, True, 1.0 * scale_mul) for r in ops + ips)
        if d: bg_ds.append(d)
    if bg_ds:
        parts.append(f'<path class="bg-blds" fill="#DDD9CE" stroke="#C5C0B4" stroke-width="{fmt(0.75*scale_mul)}" d="' + "".join(bg_ds) + '"/>')

    # 8. Active Georgia Tech Campus Buildings (7-Category Functional Color System!)
    parts.append('<g class="campus-bld">')
    item_xy = {}
    poly_xy = {}
    for it in items:
        bid = it["id"]
        fill_c, stroke_c, _ = CAT_COLORS[it["cat"]]
        ds = []
        for oid in it["osm_ids"]:
            g = GT_GEOMS[oid]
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
        title_txt = f"{bid} [GT] {it['name']} ({it['cat']}, 约{it['val']:,}㎡)"
        parts.append(f'<g class="building" data-id="{bid}" data-zone="{it["cat"]}" data-school="GT">')
        parts.append(f'<title>{escape(title_txt)}</title>')
        parts.append(f'<path d="{d_full}" fill="{fill_c}" stroke="{stroke_c}" stroke-width="{fmt(1.3*scale_mul)}"/>')
        if it.get("partner"):
            parts.append(f'<path d="{d_full}" fill="url(#ht-partner-{site_id})" stroke="{stroke_c}" stroke-width="{fmt(1.3*scale_mul)}"/>')
        parts.append('</g>')
    parts.append('</g>')

    # 9. Official Georgia Tech Campus Boundary Dashed Outline
    if cb_ds:
        d_cb = "".join(cb_ds)
        parts.append('<g class="campus-border" fill="none">')
        parts.append(f'<path d="{d_cb}" stroke="#FFFFFF" stroke-width="{fmt(4.0*scale_mul)}" opacity="0.68"/>')
        parts.append(f'<path d="{d_cb}" stroke="{GT_ACCENT}" stroke-width="{fmt(2.0*scale_mul)}" stroke-dasharray="{fmt(11*scale_mul)},{fmt(6*scale_mul)}" opacity="0.82"/>')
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

    # 11. Road & Landmark Context Labels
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

    # 12. Iconic Campus Greens & Athletic Fields Labels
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
        style = "partner" if it.get("partner") else "own"
        id_tag = bid if show_id_tag else ""
        co_rows.append((ax, ay, id_tag, lbl, cat_col, pref, style))

    parts.append('<g class="callout-labels" font-family="Avenir Next, PingFang SC, sans-serif">')
    parts.append(place_labels(co_rows, vx0, vy0, vw, vh, fsize=fsize * scale_mul, pad=3.8 * scale_mul, reserved_boxes=reserved, min_dist=4.5 * scale_mul))
    parts.append('</g>')
    parts.append('</svg>')
    return "\n".join(parts)

# ==============================================================================
# MAP 1: GEORGIA TECH COMPLETE CAMPUS AT STRICT 1:8,000 (2,240 x 2,160 m -> 280 x 270 mm)
# Center lon0=-84.3968, lat0=33.7778 | Grid: A-G (7 x 320 m) x 1-6 (6 x 360 m)
# ==============================================================================
CALLOUTS_8000 = [
    # Far North 14th St Corridor
    ("G30", "575 14th St 学生科创竞赛中心",     (220, -45)),
    ("G46", "GTRI 研究院总部与会议中心",        (240, -35)),
    ("G70", "14街 GTRI 停车楼",                (-190, 20), "w42726698"),

    # North 10th St / GTRI / Bio-Nano Quad / Athletics North
    ("G42", "Paper 三百年楼(生物制品院)",       (-210, -135)),
    ("G43", "Centennial GTRI 百年科研楼",      (-120, -210)),
    ("G44", "Baker GTRI 研究楼",               (-40, -280)),
    ("G32", "Krone EBB 工程生物系统",           (-25, -240)),
    ("G33", "Robinson 分子科学(MoSE)",          (-15, -310)),
    ("G31", "Marcus 纳米科技洁净室",            (-270, -195)),
    ("G34", "Ford ES&T 环境科技楼",             (110, -230)),
    ("G35", "Petit IBB 生物研究院",             (15, -175)),
    ("G87", "GLC 研究生公寓 & 10街家庭群",       (125, -145)),
    ("G92", "Ken Byers 网球中心",              (285, -155)),
    ("G90", "McCamish 8,600座篮球馆",          (290, -85)),
    ("G91", "Brock 室内橄榄球训练馆",           (240, -15)),
    ("G93", "Russ Chandler 棒球场",            (250, 45)),
    ("G59", "O'Keefe 后勤楼 & 排球馆",          (265, 95)),

    # West Campus Dorms / Recreation / Manufacturing
    ("G84", "Eighth St & Crecine 公寓群",      (-220, -75)),
    ("G75", "West Village 西村餐厅",           (-245, -15)),
    ("G81", "Woodruff 宿舍 & CREATE-X",        (-220, 45)),
    ("G82", "Nelson-Shell 本科生活中心",        (-235, 100)),
    ("G83", "Maulding & Zbar 公寓",            (-240, 155)),
    ("G89", "CRC 体育中心 & 1996奥运泳馆",      (-255, 210)),
    ("G101","Stamps 校园健康中心",              (-265, 265)),
    ("G38", "Love 先进制造与材料楼",            (-310, 35)),
    ("G40", "Callaway 制造研究中心",            (-315, -30)),
    ("G39", "MRDC 机械工程综合体",              (-315, 95)),
    ("G14", "Kendeda 净零生态教学楼",           (-290, -125)),

    # Central Academic Core / Klaus / Clough / Library / Student Center
    ("G01", "Klaus 高级计算大楼",               (165, 115)),
    ("G02", "College of Computing 计院",        (165, 55)),
    ("G05", "Howey 物理学大楼",                 (-200, -55)),
    ("G04", "Van Leer 电子计算机工程",          (-120, 210)),
    ("G06", "Boggs 化学与核工程楼",             (-155, 160)),
    ("G10", "IC 大课中心 & Groseclose ISyE",    (-195, 110)),
    ("G72", "Exhibition Hall 校园展馆",         (-170, 145)),
    ("G71", "John Lewis 学生中心",              (-135, 220)),
    ("G98", "Ferst 表演艺术中心",               (-175, 185)),
    ("G03", "Clough 本科学习中心",              (-150, 340)),
    ("G96", "Price Gilbert & Crosland 图书馆",  (-25, 365)),
    ("G12", "Architecture 建筑与设计院",         (155, 175)),
    ("G09", "Skiles 数学与通识楼",              (-40, 290)),

    # Historic Hill / Bobby Dodd / North Ave / East Dorms
    ("G54", "Tech Tower 科技钟楼(校行政)",       (-115, 225)),
    ("G16", "Guggenheim & Weber 航宇群",        (-175, 155)),
    ("G88", "Bobby Dodd 5.5万人球场",           (130, 230)),
    ("G57", "Wardlaw 校友行政中心",             (110, 285)),
    ("G77", "Glenn & Towers 东区宿舍",          (255, 155)),
    ("G74", "Brittain 百年哥特食堂",            (255, 215)),
    ("G80", "Greek Row 兄弟会/姐妹会(39栋)",    (-5, -135)),
    ("G76", "North Ave 奥运村学生公寓群",        (205, 115)),

    # Tech Square (East of I-75/I-85!)
    ("G100","Historic Academy 历史会堂",        (105, -135)),
    ("G29", "George & Scheller 双子塔(2026)",   (150, -65)),
    ("G47", "TSRB 科技广场科研楼",              (190, -145)),
    ("G49", "Centergy 创新孵化中心",            (180, -205)),
    ("G28", "Scheller 商学院 & 校书店",         (165, 5)),
    ("G73", "GT Hotel & GLC 全球会议中心",      (185, 70)),
    ("G48", "Coda 21层超算创新塔",              (170, 130)),
    ("G50", "Biltmore 历史创新中心",            (130, 190)),

    # Southwest NARA & Science Square (Partner PPP)
    ("G27", "Habersham 国际事务学院",           (-225, 35)),
    ("G63", "Marietta St 行政与后勤群",         (-225, 95)),
    ("G52", "NARA 重型工程/结构科研群",          (-165, 145)),
    ("G51", "CNES 碳中和 & Zinn 燃烧室",        (115, 195)),
    ("G53", "Science Square 生命科学塔(合作)",   (195, 115)),
]

ROADS_8000 = [
    (-84.3995, 33.7864, "14th St NW", 0, 12.8),
    (-84.3995, 33.7815, "10th St NW", 0, 13.0),
    (-84.4005, 33.7782, "Ferst Dr NW", 0, 11.8),
    (-84.3962, 33.7714, "North Ave NW", 0, 13.5),
    (-84.4038, 33.7728, "Marietta St NW", 34, 12.5),
    (-84.4069, 33.7768, "Northside Dr NW", -90, 13.0),
    (-84.3905, 33.7805, "I-75 / I-85 Downtown Connector", -88, 13.2),
    (-84.3908, 33.7766, "5th St 跨高速桥", 0, 11.2),
    (-84.3888, 33.7736, "Spring St NW", -90, 12.2),
    (-84.3872, 33.7736, "W. Peachtree St", -90, 12.0),
    (-84.3854, 33.7765, "Peachtree St NE", -90, 12.5),
    (-84.3976, 33.7689, "Coca-Cola HQ (非校产)", 0, 10.2),
]

QUADS_8000 = [
    (-84.3973, 33.7745, "Tech Green", 11.5),
    (-84.4002, 33.7783, "EcoCommons 生态公园", 11.2),
    (-84.3929, 33.7726, "Grant Field", 11.0),
    (-84.4034, 33.7781, "Burger Bowl", 11.0),
    (-84.4046, 33.7769, "SAC Fields", 10.5),
    (-84.3948, 33.7725, "Historic Hill", 10.2),
]

ZONES_8000 = [
    (-84.4015, 33.7845, "北区 · 14街 GTRI 研究院与科创基地", "#1D7E76", 13.8),
    (-84.4050, 33.7824, "西区 · 宿舍社区与奥运体育核", "#D8932F", 13.2),
    (-84.3878, 33.7800, "东翼 · 跨高速 Tech Square 创新区", "#2E5E99", 13.6),
    (-84.4035, 33.7692, "西南 · NARA 科研与 Science Square", "#1D7E76", 13.2),
    (-84.3935, 33.7834, "东北 · ACC 体育竞技群", "#5E8F43", 13.4),
]

svg_8000 = render_gt_svg(
    "GT_8000", GT_ITEMS,
    lon0=-84.3968, lat0=33.7778, vw=2240.0, vh=2160.0, scale_denom=8000,
    grid_cols="ABCDEFG", grid_rows="123456",
    callouts_spec=CALLOUTS_8000, road_labels=ROADS_8000,
    zone_badges=ZONES_8000, quad_labels=QUADS_8000,
    fsize=16.5, show_id_tag=False
)
with open(os.path.join(SVG_DIR, "svg_gt_8000.svg"), "w", encoding="utf-8") as f:
    f.write(svg_8000)
print(f"Saved svg_gt_8000.svg ({len(svg_8000):,} bytes)")

# ==============================================================================
# MAP 2A: GT CENTRAL-WEST PRECISION CORE AT STRICT 1:4,000 (1,120 x 820 m -> 280 x 205 mm)
# Center lon0=-84.4004, lat0=33.7775 | Covers CRC, West Dorms, Manufacturing, Student Ctr, Bio/Nano, Kendeda, GTRI 10th St!
# ==============================================================================
CALLOUTS_WEST_4000 = [
    ("G42", "Paper 三百年楼",               (-135, -35)),
    ("G62", "GT Police 校警局",             (-155, -80)),
    ("G43", "Centennial GTRI 科研楼",       (110, -45)),
    ("G45", "GTRI 10街南北楼",              (-135, 10)),
    ("G44", "Baker GTRI 楼",                (-120, 45)),
    ("G61", "Dalney 办公与停车楼",           (-135, 85)),
    ("G32", "Krone EBB 工程生物",            (125, -25)),
    ("G33", "Robinson 分子科学(MoSE)",       (155, 15)),
    ("G31", "Marcus 纳米科技洁净室",         (-135, -45)),
    ("G35", "Petit IBB 生物研究院",          (155, 65)),
    ("G34", "Ford ES&T 环境科技",            (145, 110)),
    ("G36", "Whitaker 生物医学工程",         (145, 150)),
    ("G25", "Cherry Emerson 生物科学",       (140, 190)),
    ("G14", "Kendeda 净零生态教学楼",        (-135, 5)),
    ("G01", "Klaus 高级计算大楼",            (-85, -38)),
    ("G02", "College of Computing 计院",     (-95, -5)),
    ("G05", "Howey 物理学大楼",              (-130, 50)),
    ("G37", "Pettit MiRC 微电子",            (-115, 85)),
    ("G08", "Mason 土木与环境工程",          (-145, 95)),
    ("G24", "Allen 可持续教育楼",            (-135, 130)),
    ("G04", "Van Leer 电子计算机",           (110, 145)),
    ("G07", "Bunger-Henry 化工楼",           (-125, 145)),
    ("G06", "Boggs 化学与核工程",            (-125, 180)),
    ("G40", "Callaway 制造研究中心",         (-145, -15)),
    ("G39", "MRDC 机械工程综合体",           (-140, 25)),
    ("G38", "Love 先进制造与材料",           (-145, 65)),
    ("G11", "Groseclose ISyE 工业工程",      (-145, 115)),
    ("G10", "Instructional Center 大课中心", (-135, 160)),
    ("G89", "CRC 体育与 1996奥运泳馆",       (-125, 65)),
    ("G101","Stamps 校园健康中心",           (-120, 110)),
    ("G72", "Exhibition Hall 展览大厅",      (-120, 75)),
    ("G65", "Student Ctr 停车楼",            (-115, 115)),
    ("G71", "John Lewis 学生中心",           (95, 60)),
    ("G98", "Ferst 表演艺术中心",            (115, 35)),
    ("G56", "Smithgall 国旗学生事务楼",      (115, 115)),
    ("G03", "Clough 本科学习中心",           (-95, 25)),
    ("G84", "Eighth St & Crecine 公寓",      (-115, -30)),
    ("G75", "West Village 西村餐厅",         (-115, 15)),
    ("G86", "西区新生宿舍八楼群",             (-115, -75)),
    ("G82", "Nelson-Shell 生活中心",         (-110, 55)),
    ("G83", "Maulding & Zbar 公寓",          (-110, 95)),
    ("G26", "Couch 音乐学院",                (-125, 130)),
    ("G27", "Habersham 国际事务院",          (-110, 60)),
]

ROADS_WEST_4000 = [
    (-84.4005, 33.7815, "10th St NW", 0, 15.0),
    (-84.4008, 33.7782, "Ferst Dr NW", 0, 14.2),
    (-84.3982, 33.7768, "Atlantic Dr", -90, 13.5),
    (-84.4017, 33.7796, "State St NW", -90, 13.2),
    (-84.4042, 33.7770, "Ferst Dr West", -90, 13.5),
    (-84.4045, 33.7740, "Marietta St", 34, 13.8),
]

QUADS_WEST_4000 = [
    (-84.4002, 33.7784, "EcoCommons 生态公园", 14.0),
    (-84.4034, 33.7781, "Burger Bowl", 13.8),
    (-84.3973, 33.7745, "Tech Green", 14.0),
    (-84.3972, 33.7792, "Bio/Nano Quad", 13.0),
]

svg_west_4000 = render_gt_svg(
    "GT_WEST_4000", GT_ITEMS,
    lon0=-84.4004, lat0=33.7775, vw=1100.0, vh=800.0, scale_denom=4000,
    grid_cols="ABCDE", grid_rows="1234",
    callouts_spec=CALLOUTS_WEST_4000, road_labels=ROADS_WEST_4000,
    zone_badges=[], quad_labels=QUADS_WEST_4000,
    fsize=17.2, show_id_tag=True
)
with open(os.path.join(SVG_DIR, "svg_gt_west_4000.svg"), "w", encoding="utf-8") as f:
    f.write(svg_west_4000)
print(f"Saved svg_gt_west_4000.svg ({len(svg_west_4000):,} bytes)")

# ==============================================================================
# MAP 2B: GT CENTRAL-EAST, HISTORIC HILL, BOBBY DODD & TECH SQUARE AT STRICT 1:4,000 (1,120 x 820 m -> 280 x 205 mm)
# Center lon0=-84.3918, lat0=33.7746 | Covers Clough, Library, Historic Hill, Bobby Dodd, East Dorms, North Ave, I-75/85 Bridge & ALL Tech Square!
# ==============================================================================
CALLOUTS_EAST_4000 = [
    # West side of East Core (Library / Clough / Hill / Architecture)
    ("G01", "Klaus 高级计算大楼",            (-145, -35)),
    ("G12", "Architecture 建筑与设计",        (-145, 5)),
    ("G13", "Hinman 设计工坊",               (-155, 45)),
    ("G41", "Rich 计算与超算中心",           (-155, 85)),
    ("G03", "Clough 本科学习中心",           (-145, -15)),
    ("G96", "Price Gilbert 图书馆",          (-145, 25)),
    ("G97", "Crosland 8层图书馆塔",          (-140, 65)),
    ("G09", "Skiles 数学与通识楼",           (-140, 55)),
    ("G15", "Coon 心理学楼",                 (-140, 95)),
    ("G17", "Weber 空间科技 I/III",          (-120, 130)),
    ("G18", "ESM 工程力学楼",                (-125, 165)),
    ("G16", "Guggenheim & Knight 航宇",      (-115, 195)),
    ("G21", "Swann & Savant 现代语言",       (-105, 225)),
    ("G19", "Smith & Chapin 公共政策",       (-25, 140)),
    ("G20", "Old CE & Hall 人文楼",          (-35, 95)),
    ("G60", "Holland 区域能源厂",            (5, 55)),
    ("G22", "French & Lyman 历史楼群",       (-5, 185)),
    ("G54", "Tech Tower 科技钟楼(行政)",      (-5, 225)),
    ("G55", "Bill Moore 学生成功中心",       (-15, 265)),

    # Bobby Dodd / East Campus / Greek Row / North Ave
    ("G88", "Bobby Dodd 5.5万人球场",        (10, -145)),
    ("G57", "Wardlaw 校友行政中心",          (-20, 70)),
    ("G58", "Alumni House 校友之家",         (-15, 115)),
    ("G66", "Peters 屋顶球场停车楼",          (5, -75)),
    ("G77", "Glenn & Towers 新生宿舍",       (125, -45)),
    ("G74", "Brittain 百年哥特食堂",         (125, 5)),
    ("G78", "东区历史红砖新生宿舍六楼",       (130, 55)),
    ("G79", "东区北组团宿舍七楼",             (125, -90)),
    ("G80", "Greek Row 兄弟会/姐妹会",       (115, -135)),
    ("G76", "North Ave 奥运村公寓群",        (155, 65)),
    ("G93", "Russ Chandler 棒球场",          (-120, -45)),

    # Tech Square (East of I-75/I-85!)
    ("G47", "TSRB 科技广场科研楼",           (-80, -85)),
    ("G49", "Centergy 创新孵化中心",         (105, -110)),
    ("G29", "George & Scheller 双子塔(2026)",(140, -55)),
    ("G100","Historic Academy 历史会堂",     (125, -155)),
    ("G50", "Biltmore 历史创新中心",         (135, 10)),
    ("G28", "Scheller 商学院 & 校书店",      (135, 55)),
    ("G99", "GLC 全球学习会议中心",          (-95, 25)),
    ("G73", "GT Hotel 校园酒店",             (120, 105)),
    ("G48", "Coda 21层超算创新塔",           (135, 155)),
    ("G69", "Tech Square 立体停车楼",        (45, 115)),
]

ROADS_EAST_4000 = [
    (-84.3935, 33.7713, "North Ave NW", 0, 15.0),
    (-84.3925, 33.7764, "5th St NW", 0, 14.5),
    (-84.3905, 33.7766, "5th St 跨高速步行桥", 0, 13.5),
    (-84.3905, 33.7734, "I-75 / I-85 Downtown Connector", -88, 15.0),
    (-84.3888, 33.7735, "Spring St NW", -90, 14.0),
    (-84.3872, 33.7735, "W. Peachtree St", -90, 14.0),
    (-84.3914, 33.7758, "Techwood Dr", -90, 13.5),
    (-84.3955, 33.7730, "Cherry St", -90, 13.2),
]

QUADS_EAST_4000 = [
    (-84.3929, 33.7726, "Grant Field 赛场", 14.5),
    (-84.3948, 33.7724, "Tech Tower Lawn", 12.8),
    (-84.3936, 33.7749, "Peters Park", 13.0),
]

svg_east_4000 = render_gt_svg(
    "GT_EAST_4000", GT_ITEMS,
    lon0=-84.3918, lat0=33.7746, vw=1100.0, vh=800.0, scale_denom=4000,
    grid_cols="ABCDE", grid_rows="1234",
    callouts_spec=CALLOUTS_EAST_4000, road_labels=ROADS_EAST_4000,
    zone_badges=[], quad_labels=QUADS_EAST_4000,
    fsize=17.2, show_id_tag=True
)
with open(os.path.join(SVG_DIR, "svg_gt_east_4000.svg"), "w", encoding="utf-8") as f:
    f.write(svg_east_4000)
print(f"Saved svg_gt_east_4000.svg ({len(svg_east_4000):,} bytes)")

# ==============================================================================
# OVERLAY SILHOUETTE PATHS (1:1 True Meter Scale centered on Tech Green / Clough for Drag Comparator!)
# ==============================================================================
kx, ky = wgs84_ll(33.7755)
ov_lon0, ov_lat0 = -84.3964, 33.7755  # Centered right on GT Clough / Tech Green!
ov_parts = []
for it in GT_ITEMS:
    fill_c = CAT_COLORS[it["cat"]][0]
    ds = []
    for oid in it["osm_ids"]:
        g = GT_GEOMS[oid]
        for r in g["outers"] + g["inners"]:
            xy = [((p[0] - ov_lon0) * kx, (ov_lat0 - p[1]) * ky) for p in r]
            d = ring_to_d(xy, True, 0.7)
            if d: ds.append(d)
    if ds:
        op = "0.45" if it.get("partner") else "0.86"
        ov_parts.append(f'<path class="ov-b" data-id="{it["id"]}" data-zone="{it["cat"]}" fill="{fill_c}" fill-opacity="{op}" stroke="#6B4F0E" stroke-width="1.2" d="{"".join(ds)}"/>')

ov_path = os.path.join(SVG_DIR, "ov_GT_paths.txt")
with open(ov_path, "w", encoding="utf-8") as f:
    f.write("\n".join(ov_parts))
print(f"Saved {ov_path} ({len(ov_parts)} building silhouettes)")
print("ALL GEORGIA TECH SVGs RENDERED SUCCESSFULLY!")
