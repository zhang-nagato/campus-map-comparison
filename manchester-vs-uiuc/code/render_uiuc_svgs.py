#!/usr/bin/env python3
"""Render archival-grade vector SVGs for University of Illinois Urbana-Champaign (UIUC):
1. svg_uiuc_10000.svg       : Complete UIUC Core + South Campus — 3,360 x 3,000 m, strict 1:10,000 (336 x 300 mm)
2. svg_uiuc_north_5000.svg  : UIUC North Engineering & Beckman Research Core — 1,375 x 1,050 m, strict 1:5,000 (275 x 210 mm)
3. svg_uiuc_quad_5000.svg   : UIUC Main Quad, South Quad, Business/Law/Fine Arts & ACES Core — 1,375 x 1,050 m, strict 1:5,000 (275 x 210 mm)
4. ov_UIUC_paths.txt        : Exact 1:1 meter-scale silhouettes for interactive drag-overlay vs Manchester.

Matches the exact visual language, paper ground (#F4F1EA), 7-category functional palette, road casing,
and interactive data-id attributes of Manchester's verbatim final project SVGs!
"""
import glob
import json
import math
import os
import xml.etree.ElementTree as ET
from html import escape

BASE = "/Users/zhangqiyue/Desktop/room/uiuc_manchester_work"
TILES_DIR = os.path.join(BASE, "raw", "tiles")
SVG_DIR = os.path.join(BASE, "svgs")
os.makedirs(SVG_DIR, exist_ok=True)

DATA = json.load(open(os.path.join(BASE, "two_schools_data.json"), encoding="utf-8"))
UIUC_ITEMS = [x for x in DATA["items"] if x["school"] == "UIUC"]
UIUC_GEOMS = DATA["uiuc_geoms"]

CAT_COLORS = {
    "教学": ("#2E5E99", "#1C3D66", "#DCE7F4"),
    "科研": ("#1D7E76", "#11524D", "#D5EAE7"),
    "行政": ("#C45A3B", "#873822", "#F3DDD5"),
    "生活": ("#D8932F", "#946017", "#F6E8CE"),
    "体育": ("#5E8F43", "#3B5E28", "#DFEAD7"),
    "文博": ("#764F9A", "#4C3068", "#E7DEF0"),
    "医疗": ("#BA4472", "#7D284A", "#F2D8E2"),
}

UIUC_ACCENT = "#E84A27"  # Official Illini Orange

AXIS_ROADS = {
    "West University Avenue", "East University Avenue", "University Avenue",
    "South Neil Street", "North Neil Street", "Neil Street",
    "South First Street", "North First Street", "First Street",
    "South Lincoln Avenue", "North Lincoln Avenue", "Lincoln Avenue",
    "West Green Street", "East Green Street", "Green Street",
    "West Kirby Avenue", "East Kirby Avenue", "West Florida Avenue", "East Florida Avenue",
    "West Springfield Avenue", "East Springfield Avenue",
    "South Wright Street", "North Wright Street",
    "Saint Mary's Road", "West Saint Mary's Road", "East Saint Mary's Road", "St. Mary's Road",
}

BIG_ROADS = {
    "South Fourth Street", "North Fourth Street", "Fourth Street",
    "South Sixth Street", "Sixth Street",
    "South Mathews Avenue", "North Mathews Avenue",
    "South Goodwin Avenue", "North Goodwin Avenue",
    "South Race Street", "North Race Street",
    "East Gregory Drive", "West Gregory Drive", "Gregory Drive",
    "East Peabody Drive", "West Peabody Drive", "Peabody Drive",
    "East Pennsylvania Avenue", "West Pennsylvania Avenue",
    "East Armory Avenue", "Armory Avenue",
    "East Daniel Street", "East Chalmers Street", "East John Street",
    "West Illinois Street", "West Nevada Street", "West Oregon Street",
    "South Oak Street", "Oak Street", "Hazelwood Drive",
    "West Main Street", "East Main Street", "South Dorner Drive",
    "South Orchard Street", "West George Huff Drive",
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

def ring_to_d(pts, close=True, min_seg=0.8):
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
        elif allow_close_open and len(cur) >= 10:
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
    print(f"Parsing & merging base cartography from {len(tile_paths)} UIUC OSM tiles...")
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
        "path": [], "rail": [], "pitch": [], "farmland": []
    }
    used_rel_blds = set()

    for rid, (mems, tags) in rels.items():
        oid = f"r{rid}"
        is_campus = (rid == "12299045")
        is_water = (
            tags.get("natural") == "water"
            or tags.get("water") in ("river", "lake", "pond", "canal", "basin")
            or tags.get("waterway") == "riverbank"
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
        if closed and (tags.get("natural") == "water" or tags.get("waterway") == "riverbank"):
            base["water"].append(([pts], [], oid))
        elif tags.get("waterway") in ("stream", "river", "drain", "canal", "ditch") and tags.get("tunnel") != "yes":
            base["waterline"].append((pts, nam))
        elif closed and tags.get("leisure") in ("pitch", "track", "stadium") and "building" not in tags:
            base["pitch"].append(([pts], [], oid))
        elif closed and tags.get("landuse") in ("farmland", "orchard", "plant_nursery"):
            base["farmland"].append(([pts], [], oid))
        elif closed and (
            tags.get("leisure") in ("park", "garden", "common", "recreation_ground", "playground")
            or tags.get("landuse") in ("grass", "recreation_ground", "village_green", "meadow", "cemetery", "forest")
            or tags.get("natural") == "wood"
        ):
            base["park"].append(([pts], [], oid))
        elif closed and "building" in tags and wid not in used_rel_blds:
            base["bld"].append(([pts], [], oid))
        elif hw and tags.get("tunnel") not in ("yes", "building_passage"):
            if hw in ("footway", "path", "steps", "cycleway", "pedestrian"):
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

BASE_UIUC = parse_base_tiles(TILES_DIR)

# ---------------------------------------------------------------------------
# Clean Label Placement Engine (Zero-Overlap White-Backed Pills)
# ---------------------------------------------------------------------------
def place_labels(callouts, vx0, vy0, vw, vh, fsize=18.5, pad=4.0, reserved_boxes=None, min_dist=5.0):
    """callouts = [(ax, ay, id_tag, label_txt, cat_col, pref, style), ...]"""
    placed = list(reserved_boxes or [])
    out = []
    for ax, ay, id_tag, txt, cat_col, pref, style in callouts:
        id_w = est_text_w(id_tag, fsize * 0.88) if id_tag else 0.0
        txt_w = est_text_w(txt, fsize)
        tw = fsize * 0.85 + (id_w + fsize * 0.42 if id_tag else 0.0) + txt_w + fsize * 0.45
        th = fsize * 1.48
        if isinstance(pref, tuple):
            cands = [
                pref,
                (pref[0] * 1.18, pref[1]),
                (pref[0], pref[1] - th * 1.16),
                (pref[0], pref[1] + th * 1.16),
                (pref[0] * 1.28, pref[1] - th * 1.12),
                (pref[0] * 1.28, pref[1] + th * 1.12),
                (pref[0], pref[1] - th * 2.25),
                (pref[0], pref[1] + th * 2.25),
                (pref[0] - tw * 0.35, pref[1] - th * 1.35),
                (pref[0] + tw * 0.35, pref[1] + th * 1.35),
                (pref[0] + tw * 0.35, pref[1] - th * 1.35),
                (pref[0] - tw * 0.35, pref[1] + th * 1.35),
            ]
        else:
            d1 = 36.0 if vw <= 1500 else 65.0
            d2 = 70.0 if vw <= 1500 else 125.0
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
            if bx0 < vx0 + 10 or bx1 > vx0 + vw - 10 or by0 < vy0 + 10 or by1 > vy0 + vh - 10:
                continue
            if not any(boxes_overlap((bx0, by0, bx1, by1), pb, pad) for pb in placed):
                chosen = (lx, ly, bx0, by0, bx1, by1)
                break
        if chosen is None:
            dx, dy = cands[0]
            for step in range(1, 30):
                for sgn in (1, -1):
                    lx = max(vx0 + 10 + tw / 2, min(vx0 + vw - 10 - tw / 2, ax + dx))
                    ly = max(vy0 + 10 + th / 2, min(vy0 + vh - 10 - th / 2, ay + dy + sgn * step * (th * 0.60)))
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
        bg = "#FFFBF4" if style == "partner" else "#FDFCF8"
        bdr = "#9E968A" if style != "partner" else "#1D7E76"
        dash = f' stroke-dasharray="{fmt(fsize*0.16)},{fmt(fsize*0.11)}"' if style == "partner" else ""
        out.append(
            f'<rect x="{fmt(bx0)}" y="{fmt(by0)}" width="{fmt(tw)}" height="{fmt(th)}" rx="{fmt(fsize*0.22)}" '
            f'fill="{bg}" fill-opacity="0.95" stroke="{bdr}" stroke-width="{fmt(fsize*0.072)}"{dash}/>'
        )
        cur_x = bx0 + fsize * 0.40
        out.append(f'<circle cx="{fmt(cur_x)}" cy="{fmt(ly)}" r="{fmt(fsize*0.14)}" fill="{cat_col}"/>')
        cur_x += fsize * 0.36
        if id_tag:
            out.append(
                f'<text x="{fmt(cur_x)}" y="{fmt(ly + fsize*0.32)}" font-size="{fmt(fsize*0.88)}" font-weight="700" fill="{cat_col}">{escape(id_tag)}</text>'
            )
            cur_x += id_w + fsize * 0.38
        out.append(
            f'<text x="{fmt(cur_x)}" y="{fmt(ly + fsize*0.32)}" font-size="{fmt(fsize)}" font-weight="600" fill="#182B38">{escape(txt)}</text>'
        )
    return "\n".join(out)

# ---------------------------------------------------------------------------
# Master UIUC Vector SVG Renderer
# ---------------------------------------------------------------------------
def render_uiuc_svg(
    site_id, items, lon0, lat0, vw, vh, scale_denom,
    grid_cols, grid_rows, callouts_spec, road_labels,
    zone_badges, quad_labels, fsize=18.0, show_id_tag=False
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

    # 2. Subtle official UIUC campus territory tint (from OSM r12299045)
    cb_ds = []
    for outers, inners, _ in BASE_UIUC["campus_bound"]:
        ops = [ring_xy(r) for r in outers]
        ips = [ring_xy(r) for r in inners]
        d = "".join(ring_to_d(r, True, 1.5 * scale_mul) for r in ops + ips)
        if d: cb_ds.append(d)
    if cb_ds:
        parts.append(f'<path class="campus-tint" fill="#E84A27" fill-opacity="0.042" d="' + "".join(cb_ds) + '"/>')

    # 2b. Agricultural experiment plots / Morrow Plots / South Farms tint
    fm_ds = []
    for outers, inners, _ in BASE_UIUC["farmland"]:
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        d = "".join(ring_to_d(r, True, 1.2 * scale_mul) for r in ops)
        if d: fm_ds.append(d)
    if fm_ds:
        parts.append(f'<path class="farmland" fill="#DCE5CB" stroke="#C5D4AE" stroke-width="{fmt(0.8*scale_mul)}" d="' + "".join(fm_ds) + '"/>')

    # 3. Parks, Quads, Arboretum, Illini Grove
    park_ds = []
    for outers, inners, _ in BASE_UIUC["park"]:
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        ips = [ring_xy(r) for r in inners]
        d = "".join(ring_to_d(r, True, 1.0 * scale_mul) for r in ops + ips)
        if d: park_ds.append(d)
    if park_ds:
        parts.append(f'<path class="parks" fill="#C9DCBF" stroke="#B6CCA9" stroke-width="{fmt(0.85*scale_mul)}" d="' + "".join(park_ds) + '"/>')

    # 4. Sports Pitches & Stadium Fields (Memorial Field, Illinois Field, Complex Fields, Demirjian)
    p_ds = []
    for outers, inners, _ in BASE_UIUC["pitch"]:
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        d = "".join(ring_to_d(r, True, 1.0 * scale_mul) for r in ops)
        if d: p_ds.append(d)
    if p_ds:
        parts.append(f'<path fill="#A6C892" stroke="#6E9D53" stroke-width="{fmt(1.0*scale_mul)}" opacity="0.72" d="' + "".join(p_ds) + '"/>')

    # 5. Water (Boneyard Creek, Arboretum Ponds, Retention Basins)
    w_ds = []
    for outers, inners, _ in BASE_UIUC["water"]:
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        ips = [ring_xy(r) for r in inners]
        d = "".join(ring_to_d(r, True, 1.0 * scale_mul) for r in ops + ips)
        if d: w_ds.append(d)
    if w_ds:
        parts.append(f'<path class="water" fill="#B5D4E0" stroke="#7FA9BC" stroke-width="{fmt(1.1*scale_mul)}" d="' + "".join(w_ds) + '"/>')
    wl_ds = []
    for pts, _ in BASE_UIUC["waterline"]:
        xy = ring_xy(pts)
        if not boxes_overlap(bbox_of(xy), vbb): continue
        d = ring_to_d(xy, False, 1.5 * scale_mul)
        if d: wl_ds.append(d)
    if wl_ds:
        parts.append(f'<path fill="none" stroke="#85B3C6" stroke-width="{fmt(2.8*scale_mul)}" d="' + "".join(wl_ds) + '"/>')

    # 6. Walkways (iconic diagonal Main Quad / South Quad paths!), Rail (CN/Amtrak), & Street Grid
    path_ds = []
    for pts, _ in BASE_UIUC["path"]:
        xy = ring_xy(pts)
        if not boxes_overlap(bbox_of(xy), vbb): continue
        d = ring_to_d(xy, False, 1.8 * scale_mul)
        if d: path_ds.append(d)
    if path_ds:
        parts.append(f'<path fill="none" stroke="#DFDACE" stroke-width="{fmt(1.5*scale_mul)}" d="' + "".join(path_ds) + '"/>')

    rail_ds = []
    for pts, _ in BASE_UIUC["rail"]:
        xy = ring_xy(pts)
        if not boxes_overlap(bbox_of(xy), vbb): continue
        d = ring_to_d(xy, False, 2.0 * scale_mul)
        if d: rail_ds.append(d)
    if rail_ds:
        all_r = "".join(rail_ds)
        parts.append(f'<path fill="none" stroke="#B7BCBF" stroke-width="{fmt(3.8*scale_mul)}" d="{all_r}"/>')
        parts.append(f'<path fill="none" stroke="#F6F5F1" stroke-width="{fmt(1.5*scale_mul)}" stroke-dasharray="{fmt(7*scale_mul)},{fmt(6*scale_mul)}" d="{all_r}"/>')

    for rk, sw_out, sw_in, c_out, c_in in [
        ("drive",   4.0,  2.5, "#D6D1C6", "#FCFBF8"),
        ("road",    6.6,  4.6, "#CBC7BC", "#FFFFFF"),
        ("bigroad", 9.8,  7.2, "#BDC2C2", "#FFFFFF"),
        ("axis",    13.4, 10.2, "#93AAB8", "#FFFFFF"),
    ]:
        rds = []
        for pts, _ in BASE_UIUC[rk]:
            xy = ring_xy(pts)
            if not boxes_overlap(bbox_of(xy), vbb): continue
            d = ring_to_d(xy, False, 1.5 * scale_mul)
            if d: rds.append(d)
        if rds:
            ds_all = "".join(rds)
            parts.append(f'<path fill="none" stroke="{c_out}" stroke-width="{fmt(sw_out*scale_mul)}" d="{ds_all}"/>')
            parts.append(f'<path fill="none" stroke="{c_in}" stroke-width="{fmt(sw_in*scale_mul)}" d="{ds_all}"/>')

    # 7. Background Context Buildings (Campustown / Urbana / Champaign neighborhoods)
    bg_ds = []
    for outers, inners, oid in BASE_UIUC["bld"]:
        if oid in active_oids: continue
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        ips = [ring_xy(r) for r in inners]
        d = "".join(ring_to_d(r, True, 1.1 * scale_mul) for r in ops + ips)
        if d: bg_ds.append(d)
    if bg_ds:
        parts.append(f'<path class="bg-blds" fill="#DDD9CE" stroke="#C5C0B4" stroke-width="{fmt(0.75*scale_mul)}" d="' + "".join(bg_ds) + '"/>')

    # 8. Active UIUC Campus Buildings (7-Category Functional Color System!)
    parts.append('<g class="campus-bld">')
    item_xy = {}
    poly_xy = {}
    for it in items:
        bid = it["id"]
        fill_c, stroke_c, _ = CAT_COLORS[it["cat"]]
        ds = []
        for oid in it["osm_ids"]:
            g = UIUC_GEOMS[oid]
            pts0 = [p for r in g["outers"] for p in r[:-1]]
            if pts0:
                plon = sum(p[0] for p in pts0) / len(pts0)
                plat = sum(p[1] for p in pts0) / len(pts0)
                poly_xy[oid] = to_xy(plon, plat)
            for r in g["outers"] + g["inners"]:
                xy = ring_xy(r)
                d = ring_to_d(xy, True, 0.45 * scale_mul)
                if d: ds.append(d)
        if not ds: continue
        d_full = "".join(ds)
        # Anchor callout directly on the PRIMARY building polygon (osm_ids[0]) so multi-site groups never drift!
        primary_oid = it["osm_ids"][0]
        cx, cy = poly_xy.get(primary_oid, to_xy(it["clon"], it["clat"]))
        item_xy[bid] = (cx, cy)
        title_txt = f"{bid} [UIUC] {it['name']} ({it['cat']}, 约{it['val']:,}㎡)"
        parts.append(f'<g class="building" data-id="{bid}" data-zone="{it["cat"]}" data-school="UIUC">')
        parts.append(f'<title>{escape(title_txt)}</title>')
        parts.append(f'<path d="{d_full}" fill="{fill_c}" stroke="{stroke_c}" stroke-width="{fmt(1.3*scale_mul)}"/>')
        if it.get("partner"):
            parts.append(f'<path d="{d_full}" fill="url(#ht-partner-{site_id})" stroke="{stroke_c}" stroke-width="{fmt(1.3*scale_mul)}"/>')
        parts.append('</g>')
    parts.append('</g>')

    # 9. Subtle Official UIUC Campus Boundary Dashed Outline
    if cb_ds:
        d_cb = "".join(cb_ds)
        parts.append('<g class="campus-border" fill="none">')
        parts.append(f'<path d="{d_cb}" stroke="#FFFFFF" stroke-width="{fmt(4.2*scale_mul)}" opacity="0.65"/>')
        parts.append(f'<path d="{d_cb}" stroke="{UIUC_ACCENT}" stroke-width="{fmt(2.0*scale_mul)}" stroke-dasharray="{fmt(12*scale_mul)},{fmt(6*scale_mul)}" opacity="0.72"/>')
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

    # 11. Road Names
    parts.append('<g class="road-labels" font-family="Avenir Next, PingFang SC, sans-serif">')
    for lon, lat, rtxt, ang, rfs in road_labels:
        rx, ry = to_xy(lon, lat)
        if not (vx0 + 25 < rx < vx0 + vw - 25 and vy0 + 20 < ry < vy0 + vh - 20): continue
        fs_r = rfs * scale_mul
        parts.append(
            f'<text x="{fmt(rx)}" y="{fmt(ry)}" transform="rotate({ang},{fmt(rx)},{fmt(ry)})" '
            f'text-anchor="middle" font-size="{fmt(fs_r)}" font-weight="600" font-style="italic" '
            f'fill="#5D6B73" stroke="#F4F1EA" stroke-width="{fmt(fs_r*0.24)}" paint-order="stroke">{escape(rtxt)}</text>'
        )
    parts.append('</g>')

    # 12. Iconic Quad & Open Space Labels (Italic Sage Green)
    reserved = []
    parts.append('<g class="quad-labels" font-family="Avenir Next, PingFang SC, sans-serif">')
    for lon, lat, qtxt, qfs in quad_labels:
        qx, qy = to_xy(lon, lat)
        if not (vx0 + 20 < qx < vx0 + vw - 20 and vy0 + 18 < qy < vy0 + vh - 18): continue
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
        if not (vx0 + 20 < zx < vx0 + vw - 20 and vy0 + 18 < zy < vy0 + vh - 18): continue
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
    parts.append(place_labels(co_rows, vx0, vy0, vw, vh, fsize=fsize * scale_mul, pad=4.2 * scale_mul, reserved_boxes=reserved, min_dist=5.0 * scale_mul))
    parts.append('</g>')
    parts.append('</svg>')
    return "\n".join(parts)

# ==============================================================================
# MAP 1: UIUC FULL CAMPUS AT STRICT 1:10,000 (3,360 x 3,000 m -> 336 x 300 mm)
# ==============================================================================
CALLOUTS_10000 = [
    # North Campus / Beckman / Engineering
    ("I39", "Beckman 贝克曼研究院",         (-360, -85)),
    ("I40", "NCSA 国家超算总部",            (360, -145)),
    ("I02", "ECEB 电子计算机工程",          (-440, -15)),
    ("I01", "Siebel 计算机科学中心",         (410, -55)),
    ("I42", "Holonyak 微纳实验室",          (-450, 50)),
    ("I06", "Newmark 土木实验楼",           (400, 15)),
    ("I98", "Grainger 工程图书馆",          (-430, 120)),
    ("I03", "CIF 现代教学中心",             (-440, 185)),
    ("I44", "Loomis 物理楼 & Seitz MRL",    (420, 95)),
    ("I04", "Sidney Lu 机械工程楼",         (430, 165)),
    ("I70", "B4 北区六层停车楼",            (370, -210)),
    ("I78", "ISR 伊利诺伊街宿舍与食堂",      (360, 200)),

    # Main Quad Core
    ("I73", "Illini Union 学生活动中心",     (-470, -35)),
    ("I16", "Altgeld 阿尔特盖尔德钟楼",      (-470, 30)),
    ("I59", "Henry 校级行政主楼",           (-470, 95)),
    ("I18", "Lincoln 林肯人文主楼",         (-470, 160)),
    ("I22", "Noyes 百年化学楼",             (460, -80)),
    ("I47", "Roger Adams 化学科研楼",       (460, -15)),
    ("I103","Medical Sci 工程医学院",       (460, -145)),
    ("I100","Krannert 表演艺术中心",        (380, 65)),
    ("I63", "Alumni Ctr 校友中心",          (290, 15)),
    ("I102","Spurlock 博物馆",              (320, 125)),
    ("I17", "Foellinger 圆顶大礼堂",        (420, 195)),
    ("I96", "Main Library 总图书馆",        (-510, 120)),
    ("I97", "Archives 地下特藏馆",          (450, 260)),

    # West Academic / Ikenberry / Operations
    ("I27", "Armory 百年军械库",            (-280, -110)),
    ("I91", "Huff 竞技体育馆",              (-250, -40)),
    ("I29", "BIF 吉斯商学院 & Wymer 新楼",  (-560, 195)),
    ("I32", "College of Law 法学院",        (-550, 265)),
    ("I101","Art & Krannert 美术馆",        (-560, 325)),
    ("I34", "Siebel 设计中心",              (-520, 60)),
    ("I74", "Ikenberry 艾肯伯里本科宿舍群",  (-320, -170)),
    ("I75", "Wassaja / Nugent 新宿舍",      (-280, -95)),
    ("I67", "Abbott 84MW 校办热电厂",       (20, -110)),
    ("I66", "F&S 校园设施运维总部",         (-25, 110)),
    ("I41", "NCSA 千万亿次超算中心",        (-10, 125)),

    # South Quad / ACES / East Residences
    ("I50", "Woese IGB 基因组研究所",       (430, -35)),
    ("I99", "Funk ACES 农学图书馆",         (470, 50)),
    ("I52", "Turner & 植物科学温室群",       (460, 125)),
    ("I53", "NSRC 国家大豆研究中心",        (450, 195)),
    ("I89", "CRCE 东区运动中心",            (360, -95)),
    ("I79", "LAR & Allen 艺术社区宿舍",     (310, -25)),
    ("I104","McKinley 校园综合医院",        (310, 45)),
    ("I81", "PAR 宾夕法尼亚大道宿舍群",      (310, 105)),
    ("I82", "FAR 12层双塔宿舍群",           (310, 175)),
    ("I84", "Orchard Downs 48栋研究生公寓", (-40, -145)),

    # South Athletics / Vet Med / Research Park
    ("I88", "ARC 34万尺旗舰健身中心",       (-360, -50)),
    ("I86", "Memorial Stadium 6万人球场",   (-340, 25)),
    ("I90", "Irwin & Smith 橄榄球训练中心", (230, -60)),
    ("I87", "State Farm Center 穹顶球馆",   (-350, 110)),
    ("I92", "Ubben 篮球中心 & Bielfeldt",   (240, 35)),
    ("I93", "Atkins 网球中心",              (220, -40)),
    ("I94", "Demirjian 足球田径 & 棒垒球场", (220, 65)),
    ("I85", "iHotel 国际会议中心",          (-290, 95)),
    ("I57", "EnterpriseWorks 科技孵化器",   (-280, 75)),
    ("I58", "Research Park 校企研发集群(合作)", (-160, 175)),
    ("I105","Vet Med 兽医基础医学楼",       (260, -45)),
    ("I106","Vet Teaching Hospital 兽医医院", (-280, 115)),
]

ROADS_10000 = [
    (-88.2345, 40.1163, "University Ave", 0, 13.5),
    (-88.2155, 40.1103, "W. Green St", 0, 13.0),
    (-88.2365, 40.1103, "E. Green St (Campustown)", 0, 12.8),
    (-88.2155, 40.1045, "Gregory Dr", 0, 12.0),
    (-88.2415, 40.0982, "W. Kirby Ave", 0, 13.0),
    (-88.2140, 40.0982, "W. Florida Ave", 0, 13.0),
    (-88.2295, 40.0937, "St. Mary's Rd", 0, 13.0),
    (-88.2438, 40.1095, "S. Neil St", -90, 13.0),
    (-88.2385, 40.1088, "S. First St", -90, 12.5),
    (-88.2335, 40.1135, "S. Fourth St", -90, 12.0),
    (-88.2288, 40.1130, "Wright St (Champaign / Urbana 界)", -90, 12.2),
    (-88.2192, 40.1135, "Lincoln Ave", -90, 13.0),
]

QUADS_10000 = [
    (-88.2272, 40.1077, "Main Quad 主草坪", 14.0),
    (-88.2272, 40.1030, "South Quad 南草坪", 13.5),
    (-88.2272, 40.1116, "Bardeen 工程草坪", 12.2),
    (-88.2266, 40.1146, "Beckman Quad", 11.5),
    (-88.2265, 40.1044, "Morrow Plots", 10.5),
    (-88.2175, 40.0942, "UIUC Arboretum 植物园", 13.0),
    (-88.2225, 40.1027, "Illini Grove", 11.5),
    (-88.2312, 40.0989, "South Athletics Fields", 12.0),
]

ZONES_10000 = [
    (-88.2412, 40.1149, "北区 · 工学院与贝克曼科研核", "#1D7E76", 15.2),
    (-88.2130, 40.1072, "中核 · 主草坪与南草坪轴", "#2E5E99", 15.2),
    (-88.2422, 40.1070, "西区 · 艾肯伯里生活与后勤能源", "#D8932F", 14.8),
    (-88.2328, 40.0977, "西南 · Big Ten 体育竞技城", "#5E8F43", 15.2),
    (-88.2132, 40.0972, "东南 · 兽医医学与果园丘社区", "#BA4472", 14.8),
]

svg_10000 = render_uiuc_svg(
    "UIUC_10000", UIUC_ITEMS,
    lon0=-88.2280, lat0=40.1032, vw=3360.0, vh=3000.0, scale_denom=10000,
    grid_cols="ABCDEFGH", grid_rows="12345678",
    callouts_spec=CALLOUTS_10000, road_labels=ROADS_10000,
    zone_badges=ZONES_10000, quad_labels=QUADS_10000,
    fsize=19.2, show_id_tag=False
)
with open(os.path.join(SVG_DIR, "svg_uiuc_10000.svg"), "w", encoding="utf-8") as f:
    f.write(svg_10000)
print(f"Saved svg_uiuc_10000.svg ({len(svg_10000):,} bytes)")

# ==============================================================================
# MAP 2A: UIUC NORTH ENGINEERING & BECKMAN CORE AT STRICT 1:5,000 (1,375 x 1,050 m -> 275 x 210 mm)
# ==============================================================================
CALLOUTS_NORTH_5000 = [
    ("I39", "Beckman 贝克曼研究院",         (-195, -55)),
    ("I43", "CSL 协调科学实验室",           (-220, -10)),
    ("I40", "NCSA 国家超算总部",            (165, -75)),
    ("I70", "B4 北区停车楼",                (195, -20)),
    ("I02", "ECEB 电子计算机工程",          (-205, 10)),
    ("I42", "Holonyak 微纳实验室",          (-205, 50)),
    ("I06", "Newmark 土木工程楼",           (-215, 95)),
    ("I07", "CEEB 水力学/环工楼",           (155, -25)),
    ("I01", "Siebel 计算机科学中心",         (195, 20)),
    ("I69", "Campbell 公共传媒",            (185, 70)),
    ("I08", "DCL 数字计算机楼",             (-210, 140)),
    ("I98", "Grainger 工程图书馆",          (160, 115)),
    ("I03", "CIF 现代教学中心",             (-195, 15)),
    ("I95", "Kenney 百年体育馆",            (-195, -25), "w138520002"),
    ("I09", "Talbot 航宇力学楼",            (-195, 55)),
    ("I10", "Everitt 生物工程楼",           (-195, 105)),
    ("I11", "Engineering Hall 工院主楼",     (-125, 140)),
    ("I05", "MEL 机械工程实验楼",           (-20, -110)),
    ("I04", "Sidney Lu 机械工程楼",         (215, 165)),
    ("I12", "MSEB 材料科学楼",              (-50, 165)),
    ("I13", "Ceramics 陶瓷楼",              (195, 115)),
    ("I14", "Transportation 交通工程楼",    (195, 65), "w137918183"),
    ("I44", "Loomis 物理楼",                (210, 10)),
    ("I45", "Seitz MRL 材料与工程科学",      (195, -45)),
    ("I46", "ACB 高级计算/核工程",          (205, -95)),
    ("I15", "Uni High 附中",                (195, 155)),
    ("I65", "Public Safety 校警局",         (195, -125), "w243732569"),
    ("I78", "ISR 宿舍与中央食堂",           (165, 55)),
    ("I83", "Daniels 研究生宿舍",           (175, -10), "w142439010"),
    ("I73", "Illini Union 学生中心",        (-170, 50)),
    ("I16", "Altgeld 数学钟楼",             (-210, 20)),
    ("I23", "Natural History 自然历史",     (120, 65)),
    ("I49", "Burrill 分子生物楼",           (185, 95)),
]

ROADS_NORTH_5000 = [
    (-88.2295, 40.1162, "University Ave", 0, 15.0),
    (-88.2298, 40.1128, "Springfield Ave", 0, 14.5),
    (-88.2298, 40.1103, "W. Green St", 0, 15.0),
    (-88.2288, 40.1137, "Wright St", -90, 14.0),
    (-88.2255, 40.1137, "Mathews Ave", -90, 13.5),
    (-88.2241, 40.1137, "Goodwin Ave", -90, 13.5),
    (-88.2192, 40.1135, "Lincoln Ave", -90, 14.5),
]

QUADS_NORTH_5000 = [
    (-88.2272, 40.1116, "Bardeen 工程草坪", 15.5),
    (-88.2266, 40.1146, "Beckman Quad", 14.5),
]

svg_north_5000 = render_uiuc_svg(
    "UIUC_NORTH_5000", UIUC_ITEMS,
    lon0=-88.2255, lat0=40.1128, vw=1375.0, vh=1050.0, scale_denom=5000,
    grid_cols="ABCDE", grid_rows="1234",
    callouts_spec=CALLOUTS_NORTH_5000, road_labels=ROADS_NORTH_5000,
    zone_badges=[], quad_labels=QUADS_NORTH_5000,
    fsize=17.5, show_id_tag=True
)
with open(os.path.join(SVG_DIR, "svg_uiuc_north_5000.svg"), "w", encoding="utf-8") as f:
    f.write(svg_north_5000)
print(f"Saved svg_uiuc_north_5000.svg ({len(svg_north_5000):,} bytes)")

# ==============================================================================
# MAP 2B: UIUC MAIN QUAD, SOUTH QUAD, BUSINESS/LAW/ACES AT STRICT 1:5,000 (1,375 x 1,050 m -> 275 x 210 mm)
# ==============================================================================
CALLOUTS_QUAD_5000 = [
    ("I73", "Illini Union 学生中心",        (-170, -35)),
    ("I16", "Altgeld 数学钟楼",             (-210, -25)),
    ("I59", "Henry 行政主楼",               (-215, -5)),
    ("I60", "Swanlund 校长行政楼",          (-195, -55)),
    ("I19", "English 英语楼",               (-215, 25)),
    ("I18", "Lincoln 林肯主楼",             (-215, 65)),
    ("I25", "Psychology 心理学楼",          (-195, -5)),
    ("I28", "iSchool 信息科学群",           (-205, 40)),
    ("I20", "Gregory 传媒楼",               (-215, 105)),
    ("I27", "Armory 军械库",                (-180, -30)),
    ("I95", "Ice Arena 冰球馆",             (-165, -75)),
    ("I91", "Huff 体育馆",                  (-165, 25)),
    ("I34", "Siebel 设计中心",              (-175, 65)),
    ("I101","Art & Krannert 美术馆",        (-180, 100)),
    ("I32", "College of Law 法学院",        (-175, 140)),
    ("I29", "BIF 吉斯商学院",               (-205, 145)),
    ("I30", "Wymer 商院新楼",               (-185, 85)),
    ("I31", "Wohlers / Kinley",             (-195, 180)),
    ("I96", "Main Library 总图书馆",        (-175, -10)),
    ("I33", "Architecture & Buell 建筑院",   (-20, 165)),
    ("I35", "Education 教育学院",           (-120, 185)),
    ("I54", "Natural Resources 草原院",     (125, 145)),

    # East side of Main Quad & South Quad
    ("I23", "Natural History 自然历史",     (180, -55)),
    ("I22", "Noyes 化学楼",                 (195, -25)),
    ("I103","Medical Sci 工程医学院",       (195, -60)),
    ("I49", "Burrill/Morrill 分子生物",     (210, -90)),
    ("I47", "Roger Adams 化学科研",         (215, 15)),
    ("I48", "CLSL 化学生命楼",              (210, 50)),
    ("I21", "Davenport 达文波特楼",         (195, -5)),
    ("I24", "LCLB 文学语言楼",              (195, 35)),
    ("I26", "Smith & Music 音乐学院",       (195, 75)),
    ("I17", "Foellinger 大礼堂",            (5, -75)),
    ("I97", "Archives 地下特藏馆",          (145, 55)),
    ("I100","Krannert 表演艺术中心",        (185, -30)),
    ("I63", "Alumni Ctr 校友中心",          (145, -75)),
    ("I102","Spurlock 博物馆",              (165, 10)),
    ("I62", "Admissions 招生大楼",          (175, -105)),
    ("I79", "LAR & Allen 宿舍",             (155, 25)),
    ("I80", "Busey-Evans 宿舍",             (180, -15)),
    ("I89", "CRCE 东区运动中心",            (175, 70)),
    ("I104","McKinley 校医院",              (155, 110)),
    ("I50", "Woese IGB 基因组所",           (195, 115)),
    ("I36", "Bevier / Mumford 农学院",      (185, 155)),
    ("I51", "Madigan / 动物科学",           (205, 185)),
    ("I99", "Funk ACES 图书馆",             (190, 210)),
    ("I52", "Turner & 植物温室",            (195, 240)),
    ("I38", "Ag Eng & Stock Pavilion",      (170, 120)),
    ("I53", "NSRC 国家大豆中心",            (185, 160)),
]

ROADS_QUAD_5000 = [
    (-88.2315, 40.1095, "W. Green St", 0, 14.5),
    (-88.2325, 40.1045, "Gregory Dr", 0, 14.5),
    (-88.2325, 40.1016, "Peabody Dr", 0, 14.0),
    (-88.2275, 40.1003, "Pennsylvania Ave", 0, 14.0),
    (-88.2335, 40.1065, "Fourth St", -90, 13.5),
    (-88.2288, 40.1068, "Wright St", -90, 14.0),
    (-88.2256, 40.1068, "Mathews Ave", -90, 13.5),
    (-88.2241, 40.1068, "Goodwin Ave", -90, 13.5),
    (-88.2192, 40.1068, "Lincoln Ave", -90, 14.5),
]

QUADS_QUAD_5000 = [
    (-88.2272, 40.1077, "Main Quad 主草坪", 16.5),
    (-88.2272, 40.1030, "South Quad 南草坪", 16.0),
    (-88.2265, 40.1044, "Morrow Plots 莫罗试验田", 12.0),
    (-88.2225, 40.1027, "Illini Grove", 13.5),
]

svg_quad_5000 = render_uiuc_svg(
    "UIUC_QUAD_5000", UIUC_ITEMS,
    lon0=-88.2275, lat0=40.1048, vw=1375.0, vh=1050.0, scale_denom=5000,
    grid_cols="ABCDE", grid_rows="1234",
    callouts_spec=CALLOUTS_QUAD_5000, road_labels=ROADS_QUAD_5000,
    zone_badges=[], quad_labels=QUADS_QUAD_5000,
    fsize=17.0, show_id_tag=True
)
with open(os.path.join(SVG_DIR, "svg_uiuc_quad_5000.svg"), "w", encoding="utf-8") as f:
    f.write(svg_quad_5000)
print(f"Saved svg_uiuc_quad_5000.svg ({len(svg_quad_5000):,} bytes)")

# ==============================================================================
# OVERLAY SILHOUETTE PATHS (1:1 True Meter Scale centered on Main Quad for Drag Comparator!)
# ==============================================================================
kx, ky = wgs84_ll(40.1050)
ov_lon0, ov_lat0 = -88.2272, 40.1050  # Centered right on UIUC Main Quad!
ov_parts = []
for it in UIUC_ITEMS:
    fill_c = CAT_COLORS[it["cat"]][0]
    ds = []
    for oid in it["osm_ids"]:
        g = UIUC_GEOMS[oid]
        for r in g["outers"] + g["inners"]:
            xy = [((p[0] - ov_lon0) * kx, (ov_lat0 - p[1]) * ky) for p in r]
            d = ring_to_d(xy, True, 0.8)
            if d: ds.append(d)
    if ds:
        op = "0.45" if it.get("partner") else "0.86"
        ov_parts.append(f'<path class="ov-b" data-id="{it["id"]}" data-zone="{it["cat"]}" fill="{fill_c}" fill-opacity="{op}" stroke="#8B250C" stroke-width="1.2" d="{"".join(ds)}"/>')

ov_path = os.path.join(SVG_DIR, "ov_UIUC_paths.txt")
with open(ov_path, "w", encoding="utf-8") as f:
    f.write("\n".join(ov_parts))
print(f"Saved {ov_path} ({len(ov_parts)} building silhouettes)")
print("ALL UIUC SVGs RENDERED SUCCESSFULLY!")
