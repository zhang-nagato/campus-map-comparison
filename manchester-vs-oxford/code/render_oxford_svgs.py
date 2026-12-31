#!/usr/bin/env python3
"""Render archival-grade vector SVGs for University of Oxford:
1. svg_oxford_8000.svg       : Complete Central Oxford Collegiate City — 2,280 x 2,160 m, strict 1:8,000 (285 x 270 mm)
2. svg_oxford_north_4000.svg : Science Area, Keble Triangle & Radcliffe Observatory Quarter — 1,100 x 800 m, strict 1:4,000 (275 x 200 mm)
3. svg_oxford_south_4000.svg : Historic Core — Bodleian, Ashmolean, Colleges & High Street — 1,100 x 800 m, strict 1:4,000 (275 x 200 mm)
4. ov_OXF_paths.txt          : Exact 1:1 meter-scale silhouettes for interactive drag-overlay vs Manchester.

Matches the exact visual language, archival parchment ground (#F4F1EA), 7-category functional palette,
road casing, and interactive data-id attributes of Manchester's verbatim final project SVGs!
"""
import glob
import json
import math
import os
import xml.etree.ElementTree as ET
from html import escape

BASE = "/Users/zhangqiyue/Desktop/room/oxford_manchester_work"
TILES_DIR = os.path.join(BASE, "raw", "tiles")
SVG_DIR = os.path.join(BASE, "svgs")
os.makedirs(SVG_DIR, exist_ok=True)

DATA = json.load(open(os.path.join(BASE, "two_schools_data.json"), encoding="utf-8"))
OXF_ITEMS = [x for x in DATA["items"] if x["school"] == "OXF"]
OXF_GEOMS = DATA["oxf_geoms"]

CAT_COLORS = {
    "教学": ("#2E5E99", "#1C3D66", "#DCE7F4"),
    "科研": ("#1D7E76", "#11524D", "#D5EAE7"),
    "行政": ("#C45A3B", "#873822", "#F3DDD5"),
    "生活": ("#D8932F", "#946017", "#F6E8CE"),
    "体育": ("#5E8F43", "#3B5E28", "#DFEAD7"),
    "文博": ("#764F9A", "#4C3068", "#E7DEF0"),
    "医疗": ("#BA4472", "#7D284A", "#F2D8E2"),
}

OXF_ACCENT = "#002147"  # Official Oxford Blue

AXIS_ROADS = {
    "High Street", "St Giles'", "St Giles", "Banbury Road", "Woodstock Road",
    "St Aldate's", "St Aldates", "Abingdon Road", "Iffley Road", "Cowley Road",
    "St Clement's Street", "Botley Road", "Park End Street", "Hythe Bridge Street",
    "Beaumont Street", "Parks Road", "Longwall Street", "Magdalen Bridge",
}

BIG_ROADS = {
    "Broad Street", "South Parks Road", "Walton Street", "George Street",
    "Cornmarket Street", "Queen Street", "New Road", "Worcester Street",
    "St Cross Road", "Manor Road", "Keble Road", "Blackhall Road",
    "Museum Road", "Catte Street", "Turl Street", "Merton Street",
    "Holywell Street", "King Edward Street", "Oriel Square", "Norham Gardens",
    "Bevington Road", "Observatory Street", "Wellington Square", "Oxpens Road",
    "Marston Road", "Jackdaw Lane", "New Inn Hall Street",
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
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def boxes_overlap(b1, b2, pad=0.0):
    return not (b1[2] + pad < b2[0] or b1[0] - pad > b2[2] or b1[3] + pad < b2[1] or b1[1] - pad > b2[3])


def ring_to_d(pts, close=True, min_seg=0.8):
    if len(pts) < 2:
        return ""
    out = [pts[0]]
    for p in pts[1:]:
        if abs(p[0] - out[-1][0]) + abs(p[1] - out[-1][1]) >= min_seg:
            out.append(p)
    if close:
        if len(out) < 3:
            return ""
        if out[0] == out[-1]:
            out = out[:-1]
        if len(out) < 3:
            return ""
        return "M" + " ".join(f"{fmt(x)},{fmt(y)}" for x, y in out) + "Z"
    return "M" + " ".join(f"{fmt(x)},{fmt(y)}" for x, y in out) if len(out) >= 2 else ""


def stitch_ways(way_node_lists, allow_close_open=False):
    segs = [list(w) for w in way_node_lists if len(w) >= 2]
    rings = []
    while segs:
        cur = segs.pop(0)
        if cur[0] == cur[-1] and len(cur) >= 4:
            rings.append(cur)
            continue
        changed = True
        while changed and cur[0] != cur[-1]:
            changed = False
            for idx, s in enumerate(segs):
                if s[0] == cur[-1]:
                    cur.extend(s[1:]); segs.pop(idx); changed = True; break
                elif s[-1] == cur[-1]:
                    cur.extend(list(reversed(s[:-1]))); segs.pop(idx); changed = True; break
                elif s[-1] == cur[0]:
                    cur = s[:-1] + cur; segs.pop(idx); changed = True; break
                elif s[0] == cur[0]:
                    cur = list(reversed(s[1:])) + cur; segs.pop(idx); changed = True; break
        if len(cur) >= 4 and cur[0] == cur[-1]:
            rings.append(cur)
        elif allow_close_open and len(cur) >= 6:
            rings.append(cur + [cur[0]])
    return rings


def est_text_w(text, fs):
    w = 0.0
    for ch in text:
        if ord(ch) > 127:
            w += fs * 1.02
        elif ch in "ilIj1.,:;!'|· /()-":
            w += fs * 0.36
        elif ch in "mwMW@%":
            w += fs * 0.85
        elif ch.isupper():
            w += fs * 0.68
        else:
            w += fs * 0.54
    return w


def parse_base_tiles(tiles_dir):
    tile_paths = sorted(glob.glob(os.path.join(tiles_dir, "*.osm")))
    print(f"Parsing & merging base cartography from {len(tile_paths)} Oxford OSM tiles...")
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
                    if len(nds) < len(old_n):
                        nds = old_n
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
        "path": [], "rail": [], "pitch": [],
    }
    used_rel_blds = set()

    for rid, (mems, tags) in rels.items():
        oid = f"r{rid}"
        is_water = (
            tags.get("natural") == "water"
            or tags.get("water") in ("river", "lake", "pond", "canal", "basin", "reflecting_pool")
        )
        is_park = (
            tags.get("leisure") in ("park", "garden", "common", "recreation_ground", "playground", "nature_reserve")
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
                if tp == "way" and role in ("outer", ""):
                    used_rel_blds.add(ref)
            base["bld"].append((outers, inners, oid))

    for wid, (nds, tags) in ways.items():
        pts = [nodes[n] for n in nds if n in nodes]
        if len(pts) < 2:
            continue
        closed = (len(nds) >= 4 and nds[0] == nds[-1] and len(pts) >= 4)
        hw = tags.get("highway", "")
        nam = tags.get("name", "")
        oid = f"w{wid}"
        if closed and wid in ("29431366", "187362455", "186942544"):
            base["campus_bound"].append(([pts], [], oid))
        elif closed and (tags.get("natural") == "water" or tags.get("waterway") == "riverbank" or tags.get("leisure") == "swimming_pool"):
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
            if hw in ("footway", "path", "steps", "cycleway", "pedestrian", "track"):
                base["path"].append((pts, nam))
            elif hw in ("trunk", "primary", "primary_link", "trunk_link") or nam in AXIS_ROADS:
                base["axis"].append((pts, nam))
            elif hw in ("secondary", "secondary_link", "tertiary", "tertiary_link") or nam in BIG_ROADS:
                base["bigroad"].append((pts, nam))
            elif hw in ("residential", "unclassified", "living_street"):
                base["road"].append((pts, nam))
            elif hw == "service":
                base["drive"].append((pts, nam))
        elif tags.get("railway") in ("rail", "light_rail", "tram") and tags.get("tunnel") != "yes":
            base["rail"].append((pts, nam))

    print("  Feature counts:", {k: len(v) for k, v in base.items()})
    return base


BASE_OXF = parse_base_tiles(TILES_DIR)


def place_labels(callouts, vx0, vy0, vw, vh, fsize=17.0, pad=3.8, reserved_boxes=None, min_dist=4.5):
    placed = list(reserved_boxes or [])
    out = []
    for ax, ay, id_tag, txt, cat_col, pref in callouts:
        id_w = est_text_w(id_tag, fsize * 0.88) if id_tag else 0.0
        txt_w = est_text_w(txt, fsize)
        tw = fsize * 0.82 + (id_w + fsize * 0.38 if id_tag else 0.0) + txt_w + fsize * 0.42
        th = fsize * 1.46
        if isinstance(pref, tuple):
            cands = [
                pref,
                (pref[0] * 1.18, pref[1]),
                (pref[0], pref[1] - th * 1.15),
                (pref[0], pref[1] + th * 1.15),
                (pref[0] * 1.30, pref[1] - th * 1.15),
                (pref[0] * 1.30, pref[1] + th * 1.15),
                (pref[0], pref[1] - th * 2.25),
                (pref[0], pref[1] + th * 2.25),
                (pref[0] - tw * 0.35, pref[1] - th * 1.3),
                (pref[0] + tw * 0.35, pref[1] + th * 1.3),
                (pref[0] + tw * 0.35, pref[1] - th * 1.3),
                (pref[0] - tw * 0.35, pref[1] + th * 1.3),
            ]
        else:
            d1 = 30.0 if vw <= 1300 else 56.0
            d2 = 60.0 if vw <= 1300 else 108.0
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
                if chosen:
                    break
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


def render_oxford_svg(site_id, items, lon0, lat0, vw, vh, scale_denom, callout_specs, road_labels, zone_banners, is_zoom=False):
    mx, my = wgs84_ll(lat0)
    vx0, vy0 = -vw / 2.0, -vh / 2.0
    pad_m = 160.0

    def proj(lon, lat):
        return (lon - lon0) * mx, -(lat - lat0) * my

    def in_view_pts(pts):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return not (max(xs) < vx0 - pad_m or min(xs) > vx0 + vw + pad_m or max(ys) < vy0 - pad_m or min(ys) > vy0 + vh + pad_m)

    def poly_d(outers, inners, min_seg=1.0):
        parts = []
        for r in outers:
            d = ring_to_d([proj(p[0], p[1]) for p in r], close=True, min_seg=min_seg)
            if d:
                parts.append(d)
        for r in inners:
            d = ring_to_d([proj(p[0], p[1]) for p in r], close=True, min_seg=min_seg)
            if d:
                parts.append(d)
        return " ".join(parts)

    used_oids = set(o for it in items for o in it["osm_ids"])
    min_seg = 0.65 if is_zoom else 1.25

    park_ds, pitch_ds, water_ds, waterline_ds, ctx_bld_ds, bound_ds = [], [], [], [], [], []
    for outers, inners, _ in BASE_OXF["park"]:
        p0 = [proj(p[0], p[1]) for p in outers[0]]
        if in_view_pts(p0):
            d = poly_d(outers, inners, min_seg=min_seg * 1.4)
            if d:
                park_ds.append(d)
    for outers, inners, _ in BASE_OXF["pitch"]:
        p0 = [proj(p[0], p[1]) for p in outers[0]]
        if in_view_pts(p0):
            d = poly_d(outers, inners, min_seg=min_seg)
            if d:
                pitch_ds.append(d)
    for outers, inners, _ in BASE_OXF["water"]:
        p0 = [proj(p[0], p[1]) for p in outers[0]]
        if in_view_pts(p0):
            d = poly_d(outers, inners, min_seg=min_seg)
            if d:
                water_ds.append(d)
    for pts, _ in BASE_OXF["waterline"]:
        p = [proj(q[0], q[1]) for q in pts]
        if in_view_pts(p):
            d = ring_to_d(p, close=False, min_seg=min_seg * 1.4)
            if d:
                waterline_ds.append(d)
    for outers, inners, oid in BASE_OXF["bld"]:
        if oid in used_oids:
            continue
        p0 = [proj(p[0], p[1]) for p in outers[0]]
        if in_view_pts(p0):
            d = poly_d(outers, inners, min_seg=min_seg * 1.4)
            if d:
                ctx_bld_ds.append(d)
    for outers, inners, _ in BASE_OXF["campus_bound"]:
        p0 = [proj(p[0], p[1]) for p in outers[0]]
        if in_view_pts(p0):
            d = poly_d(outers, inners, min_seg=min_seg)
            if d:
                bound_ds.append(d)

    def lines_d(key, ms):
        res = []
        for pts, _ in BASE_OXF[key]:
            p = [proj(q[0], q[1]) for q in pts]
            if in_view_pts(p):
                d = ring_to_d(p, close=False, min_seg=ms)
                if d:
                    res.append(d)
        return " ".join(res)

    d_path = lines_d("path", min_seg * 1.8)
    d_drive = lines_d("drive", min_seg * 1.5)
    d_road = lines_d("road", min_seg * 1.3)
    d_big = lines_d("bigroad", min_seg * 1.1)
    d_axis = lines_d("axis", min_seg)
    d_rail = lines_d("rail", min_seg)

    # Active Oxford buildings grouped by item
    bld_svg = []
    sw = 0.85 if is_zoom else 1.15
    for it in items:
        cat_fill, cat_stroke, _ = CAT_COLORS[it["cat"]]
        ds = []
        for o in it["osm_ids"]:
            g = OXF_GEOMS.get(o)
            if not g:
                continue
            p0 = [proj(p[0], p[1]) for p in g["outers"][0]]
            if in_view_pts(p0):
                d = poly_d(g["outers"], g["inners"], min_seg=min_seg)
                if d:
                    ds.append(d)
        if not ds:
            continue
        bld_svg.append(
            f'<g class="building" data-id="{it["id"]}" data-cat="{it["cat"]}">'
            f'<path d="{" ".join(ds)}" fill="{cat_fill}" fill-opacity="0.90" stroke="{cat_stroke}" stroke-width="{sw}"/>'
            f'</g>'
        )

    # Grid lines (every 200 m on 1:8000, every 100 m on 1:4000)
    gstep = 100.0 if is_zoom else 200.0
    grid_lines = []
    gx = math.ceil(vx0 / gstep) * gstep
    while gx < vx0 + vw:
        grid_lines.append(f'<line x1="{fmt(gx)}" y1="{fmt(vy0)}" x2="{fmt(gx)}" y2="{fmt(vy0+vh)}"/>')
        gx += gstep
    gy = math.ceil(vy0 / gstep) * gstep
    while gy < vy0 + vh:
        grid_lines.append(f'<line x1="{fmt(vx0)}" y1="{fmt(gy)}" x2="{fmt(vx0+vw)}" y2="{fmt(gy)}"/>')
        gy += gstep

    # Zone banners (subtle archival district watermarks)
    banner_svg = []
    reserved = []
    bfs = 15.0 if is_zoom else 25.0
    for lon, lat, title, sub, col in zone_banners:
        bx, by = proj(lon, lat)
        tw = max(est_text_w(title, bfs), est_text_w(sub, bfs * 0.62)) + 16
        th = bfs * 2.05
        reserved.append((bx - tw / 2, by - th / 2, bx + tw / 2, by + th / 2))
        banner_svg.append(
            f'<g opacity="0.88">'
            f'<rect x="{fmt(bx-tw/2)}" y="{fmt(by-th/2)}" width="{fmt(tw)}" height="{fmt(th)}" rx="{fmt(bfs*0.22)}" fill="#F6F3EC" fill-opacity="0.84" stroke="{col}" stroke-width="{fmt(bfs*0.06)}" stroke-dasharray="4,3"/>'
            f'<text x="{fmt(bx)}" y="{fmt(by-bfs*0.08)}" text-anchor="middle" font-size="{fmt(bfs)}" font-weight="700" fill="{col}">{escape(title)}</text>'
            f'<text x="{fmt(bx)}" y="{fmt(by+bfs*0.72)}" text-anchor="middle" font-size="{fmt(bfs*0.60)}" font-weight="600" fill="#51626D">{escape(sub)}</text>'
            f'</g>'
        )

    # Road labels
    rfs = 10.5 if is_zoom else 16.5
    road_svg = []
    for lon, lat, txt, ang in road_labels:
        rx, ry = proj(lon, lat)
        road_svg.append(
            f'<text x="{fmt(rx)}" y="{fmt(ry)}" text-anchor="middle" font-size="{fmt(rfs)}" font-weight="600" '
            f'fill="#5C6C75" stroke="#F4F1EA" stroke-width="{fmt(rfs*0.26)}" paint-order="stroke" '
            f'transform="rotate({ang},{fmt(rx)},{fmt(ry)})">{escape(txt)}</text>'
        )

    # Building callouts
    by_id = {x["id"]: x for x in items}
    callouts = []
    for bid, short_lbl, pref in callout_specs:
        it = by_id.get(bid)
        if not it:
            continue
        ax, ay = proj(it["clon"], it["clat"])
        if vx0 + 5 <= ax <= vx0 + vw - 5 and vy0 + 5 <= ay <= vy0 + vh - 5:
            callouts.append((ax, ay, bid, short_lbl, CAT_COLORS[it["cat"]][0], pref))

    lfs = 13.8 if is_zoom else 22.0
    labels_svg = place_labels(callouts, vx0, vy0, vw, vh, fsize=lfs, pad=3.2 if is_zoom else 5.0, reserved_boxes=reserved)

    w_ax = 10.5 if is_zoom else 15.0
    w_bg = 6.8 if is_zoom else 10.0
    w_rd = 4.2 if is_zoom else 6.0
    w_dr = 2.4 if is_zoom else 3.4
    w_pt = 1.1 if is_zoom else 1.5

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" data-site="{site_id}" viewBox="{fmt(vx0)} {fmt(vy0)} {fmt(vw)} {fmt(vh)}" fill-rule="evenodd" stroke-linecap="round" stroke-linejoin="round" font-family="PingFang SC, Hiragino Sans GB, Avenir Next, sans-serif">
  <rect x="{fmt(vx0)}" y="{fmt(vy0)}" width="{fmt(vw)}" height="{fmt(vh)}" fill="#F4F1EA"/>
  <g stroke="#CFC8B9" stroke-width="{0.7 if is_zoom else 1.1}" opacity="0.45">{"".join(grid_lines)}</g>
  <path d="{" ".join(park_ds)}" fill="#DDE7D4" stroke="#B7C8A9" stroke-width="{0.6 if is_zoom else 0.9}" opacity="0.88"/>
  <path d="{" ".join(pitch_ds)}" fill="#CBE0BC" stroke="#8FB27A" stroke-width="{0.7 if is_zoom else 1.0}" opacity="0.85"/>
  <path d="{" ".join(water_ds)}" fill="#BBD6E6" stroke="#7AA5BF" stroke-width="{0.8 if is_zoom else 1.1}"/>
  <path d="{" ".join(waterline_ds)}" fill="none" stroke="#8AB7D1" stroke-width="{3.2 if is_zoom else 5.2}" opacity="0.82"/>
  <path d="{" ".join(ctx_bld_ds)}" fill="#E5DFD2" stroke="#CEC6B6" stroke-width="{0.45 if is_zoom else 0.65}"/>
  <g fill="none">
    <path d="{d_path}" stroke="#E3DDD0" stroke-width="{w_pt}"/>
    <path d="{d_drive}" stroke="#DCD5C6" stroke-width="{w_dr}"/>
    <path d="{d_road}" stroke="#CFC8B8" stroke-width="{w_rd+1.4}"/>
    <path d="{d_road}" stroke="#FAF8F2" stroke-width="{w_rd}"/>
    <path d="{d_big}" stroke="#C4BCAA" stroke-width="{w_bg+1.8}"/>
    <path d="{d_big}" stroke="#FCFBF7" stroke-width="{w_bg}"/>
    <path d="{d_axis}" stroke="#B8AE9A" stroke-width="{w_ax+2.2}"/>
    <path d="{d_axis}" stroke="#FFFDF8" stroke-width="{w_ax}"/>
    <path d="{d_rail}" stroke="#8A8275" stroke-width="{2.4 if is_zoom else 3.8}" stroke-dasharray="10,7"/>
  </g>
  <path d="{" ".join(bound_ds)}" fill="none" stroke="{OXF_ACCENT}" stroke-width="{1.6 if is_zoom else 2.6}" stroke-dasharray="9,6" opacity="0.72"/>
  <g class="oxf-buildings">{"".join(bld_svg)}</g>
  <g class="road-lbls">{"".join(road_svg)}</g>
  <g class="zone-banners">{"".join(banner_svg)}</g>
  <g class="callouts">{labels_svg}</g>
</svg>"""
    return svg


# ---------------------------------------------------------------------------
# 1. FULL CENTRAL OXFORD MAP — 2,280 x 2,160 m, STRICT 1:8,000
# ---------------------------------------------------------------------------
CALLOUTS_8000 = [
    # Flagship Academic & Research
    ("O01", "苏世民人文中心(2025)", "W"),
    ("O02", "怀尔斯数学大楼", "N"),
    ("O07", "布拉瓦特尼克政府学院", "W"),
    ("O03", "赛德商学院", "S"),
    ("O20", "生命与心智大楼(2025)", "E"),
    ("O21", "生化霍奇金大楼", "N"),
    ("O22", "克拉伦登物理楼群", "N"),
    ("O24", "化学研究实验室", "E"),
    ("O06", "工程科学系(汤姆楼)", "W"),
    ("O26", "威尔金森物理楼", "W"),
    ("O04", "圣十字法学/英语楼", "E"),
    ("O05", "庄园路社科大楼", "E"),
    ("O08", "牛津考试大厅", "S"),
    ("O29", "牛津伊斯兰研究中心", "E"),
    # Iconic Libraries & Museums
    ("O37", "博德利古图书馆", "E"),
    ("O38", "拉德克利夫圆馆", "S"),
    ("O39", "韦斯顿珍本馆", "N"),
    ("O40", "阿什莫林博物馆", "W"),
    ("O41", "自然历史/皮特博物馆", "E"),
    # Admin & Medicine
    ("O33", "大学行政总部", "W"),
    ("O35", "牛津大学出版社", "W"),
    ("O45", "邓恩病理学院", "E"),
    # Sports
    ("O49", "伊夫利路体育中心", "E"),
    # Iconic Colleges (Distributed around perimeter & core)
    ("O51", "基督堂学院", "S"),
    ("O52", "莫德林学院", "E"),
    ("O53", "圣约翰学院", "W"),
    ("O54", "圣凯瑟琳学院", "E"),
    ("O55", "玛格丽特夫人学堂", "N"),
    ("O56", "圣休学院", "N"),
    ("O57", "新学院", "E"),
    ("O58", "伍斯特学院", "W"),
    ("O60", "默顿学院", "S"),
    ("O62", "基布尔学院", "W"),
    ("O68", "三一/巴利奥尔学院", "W"),
    ("O70", "圣希尔达学院", "S"),
    ("O76", "万灵学院", "E"),
]

ROADS_8000 = [
    (-1.2512, 51.7524, "High Street 高街", -10),
    (-1.2555, 51.7546, "Broad Street 宽街", -3),
    (-1.2594, 51.7570, "St Giles' 圣吉尔斯街", -82),
    (-1.2568, 51.7575, "Parks Road 公园路", -85),
    (-1.2528, 51.7577, "South Parks Road", -6),
    (-1.2620, 51.7635, "Banbury Road 班伯里路", -78),
    (-1.2650, 51.7625, "Woodstock Road 伍德斯托克路", -68),
    (-1.2568, 51.7485, "St Aldate's 圣阿尔德街", -84),
    (-1.2422, 51.7470, "Iffley Road 伊夫利路", 32),
    (-1.2665, 51.7532, "Park End Street", -8),
    (-1.2455, 51.7522, "River Cherwell 查韦尔河", -78),
    (-1.2535, 51.7472, "Christ Church Meadow 基督堂草甸", 0),
]

BANNERS_8000 = [
    (-1.2468, 51.7615, "University Parks 大学公园", "30.06 万㎡ 校属核心绿肺", "#3B5E28"),
    (-1.2636, 51.7604, "ROQ 拉德克利夫天文台区", "人文/数学/政府新核", "#2E5E99"),
    (-1.2532, 51.7590, "Science Area 科学核心区", "13.15 万㎡ 理工医集群", "#1D7E76"),
]

svg_8000 = render_oxford_svg(
    "OXF", OXF_ITEMS, -1.2535, 51.7552, 2280.0, 2160.0, 8000,
    CALLOUTS_8000, ROADS_8000, BANNERS_8000, is_zoom=False
)
open(os.path.join(SVG_DIR, "svg_oxford_8000.svg"), "w", encoding="utf-8").write(svg_8000)
print(f"Saved svg_oxford_8000.svg ({os.path.getsize(os.path.join(SVG_DIR, 'svg_oxford_8000.svg')):,} bytes)")

# ---------------------------------------------------------------------------
# 2. ZOOM A (NORTH): SCIENCE AREA, KEBLE TRIANGLE & ROQ — 1,100 x 800 m, STRICT 1:4,000
# ---------------------------------------------------------------------------
CALLOUTS_NORTH = [
    ("O01", "苏世民人文中心(2025)", "W"),
    ("O02", "怀尔斯数学大楼", "N"),
    ("O07", "布拉瓦特尼克政府学院", "S"),
    ("O31", "安娜·瓦茨科研楼", "W"),
    ("O48", "拉德克利夫基层医疗楼", "N"),
    ("O20", "生命与心智大楼(2025)", "E"),
    ("O21", "生化霍奇金大楼", "N"),
    ("O22", "克拉伦登物理楼群", "N"),
    ("O23", "比克罗夫特物理楼", "W"),
    ("O24", "化学研究实验室(CRL)", "S"),
    ("O25", "无机/物理化学楼", "S"),
    ("O09", "戴森·佩林斯地理院", "S"),
    ("O11", "地球科学系大楼", "S"),
    ("O12", "化学教学实验中心", "E"),
    ("O13", "生物教学中心", "S"),
    ("O27", "植物/动物学研究楼", "E"),
    ("O41", "自然历史/皮特博物馆", "S"),
    ("O44", "谢灵顿医学楼(DPAG)", "N"),
    ("O45", "邓恩病理学院/OMPI", "N"),
    ("O46", "生物医学教学中心", "E"),
    ("O47", "药理学/梅达沃楼", "E"),
    ("O06", "工程科学系(汤姆楼)", "N"),
    ("O26", "威尔金森物理楼", "W"),
    ("O10", "计算机科学系", "E"),
    ("O18", "统计与材料科学系", "W"),
    ("O33", "大学行政总部", "S"),
    ("O35", "牛津大学出版社", "W"),
    ("O36", "罗德学者之家", "S"),
    ("O59", "萨默维尔学院", "W"),
    ("O62", "基布尔学院", "S"),
    ("O64", "圣安妮学院", "N"),
    ("O85", "格林·坦普尔顿学院", "N"),
    ("O88", "鲁本学院", "S"),
]

ROADS_NORTH = [
    (-1.2535, 51.7577, "South Parks Road 南公园路", -4),
    (-1.2572, 51.7586, "Parks Road 公园路", -86),
    (-1.2602, 51.7615, "Banbury Road 班伯里路", -78),
    (-1.2636, 51.7610, "Woodstock Road 伍德斯托克路", -68),
    (-1.2646, 51.7585, "Walton Street 沃尔顿街", -76),
]

BANNERS_NORTH = [
    (-1.2512, 51.7617, "University Parks 大学公园南缘", "30.06 万㎡ 生态绿肺", "#3B5E28"),
]

svg_north = render_oxford_svg(
    "OXFN", OXF_ITEMS, -1.2578, 51.7595, 1100.0, 800.0, 4000,
    CALLOUTS_NORTH, ROADS_NORTH, BANNERS_NORTH, is_zoom=True
)
open(os.path.join(SVG_DIR, "svg_oxford_north_4000.svg"), "w", encoding="utf-8").write(svg_north)
print(f"Saved svg_oxford_north_4000.svg ({os.path.getsize(os.path.join(SVG_DIR, 'svg_oxford_north_4000.svg')):,} bytes)")

# ---------------------------------------------------------------------------
# 3. ZOOM B (SOUTH): HISTORIC CORE — BODLEIAN, COLLEGES, HIGH ST & ASHMOLEAN — 1,100 x 800 m, STRICT 1:4,000
# ---------------------------------------------------------------------------
CALLOUTS_SOUTH = [
    ("O37", "博德利古图书馆", "E"),
    ("O38", "拉德克利夫圆馆", "S"),
    ("O39", "韦斯顿珍本馆", "N"),
    ("O42", "谢尔登剧院/科学史馆", "W"),
    ("O34", "克拉伦登行政古楼", "N"),
    ("O40", "阿什莫林博物馆", "W"),
    ("O43", "博德利艺术考古馆", "W"),
    ("O17", "泰勒现代语言学院", "N"),
    ("O08", "牛津考试大厅", "S"),
    ("O04", "圣十字法学/英语楼", "N"),
    ("O05", "庄园路社科大楼", "E"),
    ("O51", "基督堂学院", "S"),
    ("O52", "莫德林学院", "E"),
    ("O57", "新学院", "E"),
    ("O60", "默顿学院", "S"),
    ("O61", "瓦德汉学院", "N"),
    ("O63", "大学学院", "S"),
    ("O65", "奥里尔学院", "S"),
    ("O66", "彭布罗克学院", "W"),
    ("O68", "三一学院", "N"),
    ("O69", "耶稣学院", "W"),
    ("O71", "布雷齐诺斯学院", "W"),
    ("O72", "基督圣体学院", "S"),
    ("O73", "王后学院", "E"),
    ("O74", "巴利奥尔学院", "N"),
    ("O75", "圣彼得学院", "W"),
    ("O76", "万灵学院", "E"),
    ("O77", "赫特福德学院", "E"),
    ("O79", "圣埃德蒙学堂", "E"),
    ("O81", "林肯学院", "W"),
    ("O82", "埃克塞特学院", "W"),
    ("O83", "纳菲尔德学院", "W"),
]

ROADS_SOUTH = [
    (-1.2518, 51.7524, "High Street 高街", -9),
    (-1.2558, 51.7546, "Broad Street 宽街", -2),
    (-1.2598, 51.7550, "Beaumont Street 博蒙特街", -10),
    (-1.2572, 51.7510, "St Aldate's 圣阿尔德街", -84),
    (-1.2528, 51.7512, "Merton Street 默顿街", -6),
    (-1.2492, 51.7546, "Longwall Street", -84),
]

BANNERS_SOUTH = [
    (-1.2474, 51.7511, "Botanic Garden 植物园", "1621 英国最古", "#1D7E76"),
]

svg_south = render_oxford_svg(
    "OXFS", OXF_ITEMS, -1.2546, 51.7532, 1100.0, 800.0, 4000,
    CALLOUTS_SOUTH, ROADS_SOUTH, BANNERS_SOUTH, is_zoom=True
)
open(os.path.join(SVG_DIR, "svg_oxford_south_4000.svg"), "w", encoding="utf-8").write(svg_south)
print(f"Saved svg_oxford_south_4000.svg ({os.path.getsize(os.path.join(SVG_DIR, 'svg_oxford_south_4000.svg')):,} bytes)")

# ---------------------------------------------------------------------------
# 4. 1:1 METER-SCALE OVERLAY SILHOUETTE FOR INTERACTIVE COMPARISON VS UoM
# ---------------------------------------------------------------------------
mx_ov, my_ov = wgs84_ll(51.7552)
ov_paths = []
for it in OXF_ITEMS:
    col = CAT_COLORS[it["cat"]][0]
    ds = []
    for o in it["osm_ids"]:
        g = OXF_GEOMS.get(o)
        if not g:
            continue
        parts = []
        for r in g["outers"]:
            pts = [((p[0] - (-1.2535)) * mx_ov, -(p[1] - 51.7552) * my_ov) for p in r]
            d = ring_to_d(pts, close=True, min_seg=1.8)
            if d:
                parts.append(d)
        for r in g["inners"]:
            pts = [((p[0] - (-1.2535)) * mx_ov, -(p[1] - 51.7552) * my_ov) for p in r]
            d = ring_to_d(pts, close=True, min_seg=1.8)
            if d:
                parts.append(d)
        if parts:
            ds.append(" ".join(parts))
    if ds:
        ov_paths.append(f'<path d="{" ".join(ds)}" fill="{col}" stroke="#002147" stroke-width="1.0"/>')

open(os.path.join(SVG_DIR, "ov_OXF_paths.txt"), "w", encoding="utf-8").write("\n".join(ov_paths))
print(f"Saved ov_OXF_paths.txt ({len(ov_paths)} item silhouettes)")
