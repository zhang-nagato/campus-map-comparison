#!/usr/bin/env python3
"""Render archival-grade vector SVGs for Cornell University (Ithaca Main Campus):
1. svg_cornell_10000.svg     : Complete Cornell Ithaca Campus — 3,360 x 3,000 m, strict 1:10,000 (336 x 300 mm)
2. svg_cornell_west_5000.svg : West Campus, Arts Quad, Central & Engineering Quad — 1,375 x 1,050 m, strict 1:5,000 (275 x 210 mm)
3. svg_cornell_east_5000.svg : Ag Quad, Bio/Life Sci, Athletics Precinct & Vet Medical Core — 1,375 x 1,050 m, strict 1:5,000 (275 x 210 mm)
4. ov_CU_paths.txt           : Exact 1:1 meter-scale silhouettes for interactive drag-overlay vs Manchester.

Uses Cornell FCS official survey-grade building polygons (407 verified zero-overlap polygons) seamlessly composited
onto 20-tile OpenStreetMap Ithaca hydrography (Fall Creek & Cascadilla Creek gorges, Beebe Lake), parks/arboretum,
athletic fields, road network, and surrounding Collegetown/Cayuga Heights context!
"""
import glob
import json
import math
import os
import xml.etree.ElementTree as ET
from html import escape

BASE = "/Users/zhangqiyue/Desktop/room/cornell_manchester_work"
TILES_DIR = os.path.join(BASE, "raw", "tiles")
SVG_DIR = os.path.join(BASE, "svgs")
os.makedirs(SVG_DIR, exist_ok=True)

DATA = json.load(open(os.path.join(BASE, "two_schools_data.json"), encoding="utf-8"))
CU_ITEMS = [x for x in DATA["items"] if x["school"] == "CU"]
CU_GEOMS = DATA["cu_geoms"]

CAT_COLORS = {
    "教学": ("#2E5E99", "#1C3D66", "#DCE7F4"),
    "科研": ("#1D7E76", "#11524D", "#D5EAE7"),
    "行政": ("#C45A3B", "#873822", "#F3DDD5"),
    "生活": ("#D8932F", "#946017", "#F6E8CE"),
    "体育": ("#5E8F43", "#3B5E28", "#DFEAD7"),
    "文博": ("#764F9A", "#4C3068", "#E7DEF0"),
    "医疗": ("#BA4472", "#7D284A", "#F2D8E2"),
}

CU_ACCENT = "#B31B1B"  # Official Cornell Carnelian Red

AXIS_ROADS = {
    "Dryden Road", "East State Street", "East Green Street", "Pine Tree Road",
    "Ellis Hollow Road", "Mitchell Street", "Ithaca Road", "Stewart Avenue",
    "University Avenue", "Thurston Avenue", "Triphammer Road", "Pleasant Grove Road",
    "Hanshaw Road", "Warren Road", "North Aurora Street", "South Aurora Street",
}

BIG_ROADS = {
    "Campus Road", "Tower Road", "East Avenue", "Central Avenue", "West Avenue",
    "College Avenue", "Forest Home Drive", "Judd Falls Road", "Hoy Road",
    "Caldwell Road", "Feeney Way", "Garden Avenue", "Reservoir Avenue",
    "Statler Drive", "Cradit Farm Drive", "Jessup Road", "Northcross Road",
    "Sisson Place", "Program House Drive", "Mann Drive", "Wing Drive",
    "Plantations Road", "Arboretum Road", "Farrier Road", "Maple Avenue",
    "Game Farm Road", "Lake Street", "Wait Avenue", "Wyckoff Avenue",
    "Highland Road", "Ridgewood Road", "South Avenue", "Eddy Street",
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

def pip_ll(lon, lat, ring):
    inside = False
    for i in range(len(ring) - 1):
        x1, y1 = ring[i]; x2, y2 = ring[i + 1]
        if ((y1 > lat) != (y2 > lat)) and lon < (x2 - x1) * (lat - y1) / (y2 - y1 + 1e-18) + x1:
            inside = not inside
    return inside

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

# Build spatial index of active FCS polygons to cleanly suppress duplicate OSM gray footprints underneath
ACTIVE_FCS_INDEX = []
for fc, g in CU_GEOMS.items():
    pts = [p for r in g["outers"] for p in r]
    if not pts: continue
    bb = (min(p[0] for p in pts) - 0.00004, min(p[1] for p in pts) - 0.00004,
          max(p[0] for p in pts) + 0.00004, max(p[1] for p in pts) + 0.00004)
    ACTIVE_FCS_INDEX.append((bb, g["outers"]))

def overlaps_active_fcs(outers):
    pts = [p for r in outers for p in r[:-1]]
    if not pts: return False
    clon = sum(p[0] for p in pts) / len(pts)
    clat = sum(p[1] for p in pts) / len(pts)
    # Test centroid + 4 sample vertices so even partial overlaps (e.g. merged OSM footprints) are suppressed
    sample = [(clon, clat)] + pts[::max(1, len(pts) // 4)][:4]
    for bb, fcs_outs in ACTIVE_FCS_INDEX:
        for lon, lat in sample:
            if bb[0] <= lon <= bb[2] and bb[1] <= lat <= bb[3]:
                if any(pip_ll(lon, lat, r) for r in fcs_outs):
                    return True
    return False

def parse_base_tiles(tiles_dir):
    tile_paths = sorted(glob.glob(os.path.join(tiles_dir, "*.osm")))
    print(f"Parsing & merging base cartography from {len(tile_paths)} Cornell OSM tiles...")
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
                if rid in rels:
                    old_m, old_t = rels[rid]
                    if len(mems) < len(old_m): mems = old_m
                    m = dict(old_t); m.update(tags)
                    rels[rid] = (mems, m)
                elif tags or mems:
                    rels[rid] = (mems, tags)
                el.clear()

    base = {
        "park": [], "wood": [], "water": [], "waterline": [], "bld": [], "campus_bound": [],
        "axis": [], "bigroad": [], "road": [], "drive": [], "bridge": [], "path": [], "pitch": [],
    }
    used_rel_blds = set()

    for rid, (mems, tags) in rels.items():
        oid = f"r{rid}"
        is_campus = (rid == "11625564")
        is_water = (
            tags.get("natural") == "water"
            or tags.get("water") in ("river", "lake", "pond", "canal", "basin", "reservoir")
        )
        is_wood = (tags.get("natural") == "wood" or tags.get("landuse") == "forest")
        is_park = (
            tags.get("leisure") in ("park", "garden", "common", "recreation_ground", "playground", "nature_reserve", "golf_course")
            or tags.get("landuse") in ("grass", "recreation_ground", "village_green", "meadow", "orchard")
        )
        is_bld = "building" in tags
        if not (is_campus or is_water or is_wood or is_park or is_bld):
            continue
        ow = [ways[ref][0] for tp, ref, role in mems if tp == "way" and role in ("outer", "") and ref in ways]
        iw = [ways[ref][0] for tp, ref, role in mems if tp == "way" and role == "inner" and ref in ways]
        outers = [[nodes[n] for n in r if n in nodes] for r in stitch_ways(ow, allow_close_open=(is_water or is_campus))]
        inners = [[nodes[n] for n in r if n in nodes] for r in stitch_ways(iw, allow_close_open=False)]
        outers = [r for r in outers if len(r) >= 4]
        inners = [r for r in inners if len(r) >= 4]
        if not outers: continue
        if is_campus:
            base["campus_bound"].append((outers, inners, oid))
        elif is_water:
            base["water"].append((outers, inners, oid))
        elif is_wood:
            base["wood"].append((outers, inners, oid))
        elif is_park:
            base["park"].append((outers, inners, oid))
        elif is_bld:
            for tp, ref, role in mems:
                if tp == "way" and role in ("outer", ""): used_rel_blds.add(ref)
            if not overlaps_active_fcs(outers):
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
        elif tags.get("waterway") in ("stream", "river", "drain", "canal") and tags.get("tunnel") != "yes":
            base["waterline"].append((pts, tags.get("waterway"), nam))
        elif closed and tags.get("leisure") in ("pitch", "track") and "building" not in tags:
            base["pitch"].append(([pts], [], oid))
        elif closed and (tags.get("natural") == "wood" or tags.get("landuse") == "forest"):
            base["wood"].append(([pts], [], oid))
        elif closed and (
            tags.get("leisure") in ("park", "garden", "common", "recreation_ground", "playground", "nature_reserve", "golf_course")
            or tags.get("landuse") in ("grass", "recreation_ground", "village_green", "meadow", "orchard")
        ):
            base["park"].append(([pts], [], oid))
        elif closed and "building" in tags and wid not in used_rel_blds:
            if not overlaps_active_fcs([pts]):
                base["bld"].append(([pts], [], oid))
        elif hw and tags.get("tunnel") not in ("yes", "building_passage"):
            is_bridge = tags.get("bridge") in ("yes", "viaduct")
            if hw in ("footway", "path", "steps", "cycleway", "pedestrian"):
                if is_bridge:
                    base["bridge"].append((pts, nam, True))
                else:
                    base["path"].append((pts, nam))
            elif hw in ("trunk", "primary", "primary_link", "trunk_link") or nam in AXIS_ROADS:
                if is_bridge:
                    base["bridge"].append((pts, nam, False))
                else:
                    base["axis"].append((pts, nam))
            elif hw in ("secondary", "secondary_link", "tertiary", "tertiary_link") or nam in BIG_ROADS:
                if is_bridge:
                    base["bridge"].append((pts, nam, False))
                else:
                    base["bigroad"].append((pts, nam))
            elif hw in ("residential", "unclassified", "living_street"):
                base["road"].append((pts, nam))
            elif hw == "service":
                base["drive"].append((pts, nam))

    print("  Feature counts:", {k: len(v) for k, v in base.items()})
    return base

BASE_CU = parse_base_tiles(TILES_DIR)

# ---------------------------------------------------------------------------
# Zero-Overlap White-Backed Callout Engine
# ---------------------------------------------------------------------------
def place_labels(callouts, vx0, vy0, vw, vh, fsize=17.0, pad=3.8, reserved_boxes=None, min_dist=5.0):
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
            d1 = 36.0 if vw <= 1500 else 65.0
            d2 = 72.0 if vw <= 1500 else 128.0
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
            for step in range(1, 36):
                for sgn in (1, -1):
                    lx = max(vx0 + 10 + tw / 2, min(vx0 + vw - 10 - tw / 2, ax + dx))
                    ly = max(vy0 + 10 + th / 2, min(vy0 + vh - 10 - th / 2, ay + dy + sgn * step * (th * 0.56)))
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
# Master Cornell University Vector SVG Renderer
# ---------------------------------------------------------------------------
def render_cu_svg(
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
    vbb = (vx0 - 100, vy0 - 100, vx0 + vw + 100, vy0 + vh + 100)
    scale_mul = scale_denom / 10000.0

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" class="campus-svg" data-site="{site_id}" '
        f'viewBox="{fmt(vx0)} {fmt(vy0)} {fmt(vw)} {fmt(vh)}" '
        f'stroke-linejoin="round" stroke-linecap="round" fill-rule="evenodd" '
        f'preserveAspectRatio="xMidYMid meet">'
    ]
    parts.append(f"""<defs>
  <pattern id="ht-partner-{site_id}" width="{fmt(11*scale_mul)}" height="{fmt(11*scale_mul)}" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
    <line x1="0" y1="0" x2="0" y2="{fmt(11*scale_mul)}" stroke="#FAF8F2" stroke-width="{fmt(2.8*scale_mul)}" opacity="0.82"/>
  </pattern>
</defs>""")

    # 1. Archival parchment ground
    parts.append(f'<rect x="{fmt(vx0-40)}" y="{fmt(vy0-40)}" width="{fmt(vw+80)}" height="{fmt(vh+80)}" fill="#F4F1EA"/>')

    # 2. Official Cornell Campus Territory Tint (OSM r11625564)
    cb_ds = []
    for outers, inners, _ in BASE_CU["campus_bound"]:
        ops = [ring_xy(r) for r in outers]
        ips = [ring_xy(r) for r in inners]
        d = "".join(ring_to_d(r, True, 1.5 * scale_mul) for r in ops + ips)
        if d: cb_ds.append(d)
    if cb_ds:
        parts.append(f'<path class="campus-tint" fill="#B31B1B" fill-opacity="0.055" d="' + "".join(cb_ds) + '"/>')

    # 3. Parks, Quads, Botanic Gardens, Golf Course & Orchards
    park_ds = []
    for outers, inners, _ in BASE_CU["park"]:
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        ips = [ring_xy(r) for r in inners]
        d = "".join(ring_to_d(r, True, 1.0 * scale_mul) for r in ops + ips)
        if d: park_ds.append(d)
    if park_ds:
        parts.append(f'<path class="parks" fill="#CEE0C4" stroke="#B7CDA9" stroke-width="{fmt(0.9*scale_mul)}" d="' + "".join(park_ds) + '"/>')

    # 3b. Gorge Woodlands & Forests (Fall Creek Gorge, Cascadilla Gorge, Arboretum Woods!)
    wood_ds = []
    for outers, inners, _ in BASE_CU["wood"]:
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        ips = [ring_xy(r) for r in inners]
        d = "".join(ring_to_d(r, True, 1.1 * scale_mul) for r in ops + ips)
        if d: wood_ds.append(d)
    if wood_ds:
        parts.append(f'<path class="woods" fill="#BBD3AF" fill-opacity="0.72" stroke="#9FBD92" stroke-width="{fmt(0.8*scale_mul)}" d="' + "".join(wood_ds) + '"/>')

    # 4. Sports Pitches & Athletic Fields (Schoellkopf, Alumni, Jessup, Niemand-Robison, Track)
    p_ds = []
    for outers, inners, _ in BASE_CU["pitch"]:
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        d = "".join(ring_to_d(r, True, 0.9 * scale_mul) for r in ops)
        if d: p_ds.append(d)
    if p_ds:
        parts.append(f'<path fill="#A6C892" stroke="#6E9D53" stroke-width="{fmt(1.1*scale_mul)}" opacity="0.78" d="' + "".join(p_ds) + '"/>')

    # 5. Signature Cornell Gorges & Hydrography (Beebe Lake, Fall Creek, Cascadilla Creek!)
    w_ds = []
    for outers, inners, _ in BASE_CU["water"]:
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        ips = [ring_xy(r) for r in inners]
        d = "".join(ring_to_d(r, True, 1.0 * scale_mul) for r in ops + ips)
        if d: w_ds.append(d)
    if w_ds:
        parts.append(f'<path class="water" fill="#A9CEE0" stroke="#6B9BB3" stroke-width="{fmt(1.3*scale_mul)}" d="' + "".join(w_ds) + '"/>')

    riv_ds, str_ds = [], []
    for pts, wtype, _ in BASE_CU["waterline"]:
        xy = ring_xy(pts)
        if not boxes_overlap(bbox_of(xy), vbb): continue
        d = ring_to_d(xy, False, 1.3 * scale_mul)
        if not d: continue
        if wtype == "river":
            riv_ds.append(d)
        else:
            str_ds.append(d)
    if riv_ds:
        ds_r = "".join(riv_ds)
        parts.append(f'<path fill="none" stroke="#6B9BB3" stroke-width="{fmt(11.0*scale_mul)}" d="{ds_r}"/>')
        parts.append(f'<path fill="none" stroke="#A9CEE0" stroke-width="{fmt(8.0*scale_mul)}" d="{ds_r}"/>')
    if str_ds:
        ds_s = "".join(str_ds)
        parts.append(f'<path fill="none" stroke="#6B9BB3" stroke-width="{fmt(6.5*scale_mul)}" opacity="0.88" d="{ds_s}"/>')
        parts.append(f'<path fill="none" stroke="#B6D7E6" stroke-width="{fmt(4.4*scale_mul)}" opacity="0.92" d="{ds_s}"/>')

    # 6. Walkways, Streets, Arterial Roads, and Gorge Bridges (Thurston, Stewart, Suspension, Trolley, Sackett!)
    path_ds = []
    for pts, _ in BASE_CU["path"]:
        xy = ring_xy(pts)
        if not boxes_overlap(bbox_of(xy), vbb): continue
        d = ring_to_d(xy, False, 1.8 * scale_mul)
        if d: path_ds.append(d)
    if path_ds:
        parts.append(f'<path fill="none" stroke="#DFDACE" stroke-width="{fmt(1.5*scale_mul)}" d="' + "".join(path_ds) + '"/>')

    for rk, sw_out, sw_in, c_out, c_in in [
        ("drive",    4.2,  2.6, "#D6D1C6", "#FCFBF8"),
        ("road",     7.2,  5.0, "#CBC7BC", "#FFFFFF"),
        ("bigroad", 10.6,  7.8, "#B8C0C2", "#FFFFFF"),
        ("axis",    14.0, 10.6, "#90A6B5", "#FFFFFF"),
    ]:
        rds = []
        for pts, _ in BASE_CU[rk]:
            xy = ring_xy(pts)
            if not boxes_overlap(bbox_of(xy), vbb): continue
            d = ring_to_d(xy, False, 1.5 * scale_mul)
            if d: rds.append(d)
        if rds:
            ds_all = "".join(rds)
            parts.append(f'<path fill="none" stroke="{c_out}" stroke-width="{fmt(sw_out*scale_mul)}" d="{ds_all}"/>')
            parts.append(f'<path fill="none" stroke="{c_in}" stroke-width="{fmt(sw_in*scale_mul)}" d="{ds_all}"/>')

    # Gorge Bridges (vehicular + footbridges spanning Fall Creek & Cascadilla Creek!)
    br_veh, br_ped = [], []
    for pts, _, is_ped in BASE_CU["bridge"]:
        xy = ring_xy(pts)
        if not boxes_overlap(bbox_of(xy), vbb): continue
        d = ring_to_d(xy, False, 1.0 * scale_mul)
        if not d: continue
        (br_ped if is_ped else br_veh).append(d)
    if br_veh:
        ds_bv = "".join(br_veh)
        parts.append(f'<path fill="none" stroke="#5E707D" stroke-width="{fmt(12.2*scale_mul)}" d="{ds_bv}"/>')
        parts.append(f'<path fill="none" stroke="#FFFFFF" stroke-width="{fmt(8.6*scale_mul)}" d="{ds_bv}"/>')
    if br_ped:
        ds_bp = "".join(br_ped)
        parts.append(f'<path fill="none" stroke="#6E7D86" stroke-width="{fmt(5.0*scale_mul)}" d="{ds_bp}"/>')
        parts.append(f'<path fill="none" stroke="#FAF8F2" stroke-width="{fmt(2.8*scale_mul)}" d="{ds_bp}"/>')

    # 7. Background Context Buildings (Collegetown, Cayuga Heights, Forest Home, Private Greek Houses)
    bg_ds = []
    for outers, inners, oid in BASE_CU["bld"]:
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        ips = [ring_xy(r) for r in inners]
        d = "".join(ring_to_d(r, True, 1.1 * scale_mul) for r in ops + ips)
        if d: bg_ds.append(d)
    if bg_ds:
        parts.append(f'<path class="bg-blds" fill="#DDD9CE" stroke="#C5C0B4" stroke-width="{fmt(0.8*scale_mul)}" d="' + "".join(bg_ds) + '"/>')

    # 8. Active Cornell University Buildings (407 FCS Survey Polygons, 7-Category Functional Palette!)
    parts.append('<g class="campus-bld">')
    item_xy = {}
    poly_xy = {}
    for it in items:
        bid = it["id"]
        fill_c, stroke_c, _ = CAT_COLORS[it["cat"]]
        ds = []
        for fc in it["osm_ids"]:
            g = CU_GEOMS[fc]
            pts0 = [p for r in g["outers"] for p in r[:-1]]
            if pts0:
                plon = sum(p[0] for p in pts0) / len(pts0)
                plat = sum(p[1] for p in pts0) / len(pts0)
                poly_xy[fc] = to_xy(plon, plat)
            for r in g["outers"] + g["inners"]:
                xy = ring_xy(r)
                d = ring_to_d(xy, True, 0.45 * scale_mul)
                if d: ds.append(d)
        if not ds: continue
        d_full = "".join(ds)
        primary_fc = it["osm_ids"][0]
        cx, cy = poly_xy.get(primary_fc, to_xy(it["clon"], it["clat"]))
        item_xy[bid] = (cx, cy)
        title_txt = f"{bid} [Cornell #{it['num']}] {it['name']} ({it['cat']}, 约{it['val']:,}㎡)"
        parts.append(f'<g class="building" data-id="{bid}" data-zone="{it["cat"]}" data-school="CU">')
        parts.append(f'<title>{escape(title_txt)}</title>')
        parts.append(f'<path d="{d_full}" fill="{fill_c}" stroke="{stroke_c}" stroke-width="{fmt(1.4*scale_mul)}"/>')
        if it.get("partner"):
            parts.append(f'<path d="{d_full}" fill="url(#ht-partner-{site_id})" stroke="{stroke_c}" stroke-width="{fmt(1.4*scale_mul)}"/>')
        parts.append('</g>')
    parts.append('</g>')

    # 9. Official Cornell Campus Boundary Dashed Outline (OSM r11625564)
    if cb_ds:
        d_cb = "".join(cb_ds)
        parts.append('<g class="campus-border" fill="none">')
        parts.append(f'<path d="{d_cb}" stroke="#FFFFFF" stroke-width="{fmt(4.4*scale_mul)}" opacity="0.66"/>')
        parts.append(f'<path d="{d_cb}" stroke="{CU_ACCENT}" stroke-width="{fmt(2.2*scale_mul)}" stroke-dasharray="{fmt(12*scale_mul)},{fmt(7*scale_mul)}" opacity="0.80"/>')
        parts.append('</g>')

    # 10. Crisp Coordinate Grid Lines
    nc, nr = len(grid_cols), len(grid_rows)
    cw, ch = vw / nc, vh / nr
    parts.append('<g class="map-grid">')
    for i in range(1, nc):
        gx = vx0 + i * cw
        parts.append(f'<line x1="{fmt(gx)}" y1="{fmt(vy0)}" x2="{fmt(gx)}" y2="{fmt(vy0+vh)}" stroke="#7D868C" stroke-width="{fmt(0.8*scale_mul)}" stroke-dasharray="{fmt(7*scale_mul)},{fmt(7*scale_mul)}" opacity="0.32"/>')
    for j in range(1, nr):
        gy = vy0 + j * ch
        parts.append(f'<line x1="{fmt(vx0)}" y1="{fmt(gy)}" x2="{fmt(vx0+vw)}" y2="{fmt(gy)}" stroke="#7D868C" stroke-width="{fmt(0.8*scale_mul)}" stroke-dasharray="{fmt(7*scale_mul)},{fmt(7*scale_mul)}" opacity="0.32"/>')
    parts.append('</g>')

    # 11. Road & Gorge Waterway Labels
    parts.append('<g class="road-labels" font-family="Avenir Next, PingFang SC, sans-serif">')
    for lon, lat, rtxt, ang, rfs, rcol in road_labels:
        rx, ry = to_xy(lon, lat)
        if not (vx0 + 22 < rx < vx0 + vw - 22 and vy0 + 18 < ry < vy0 + vh - 18): continue
        fs_r = rfs * scale_mul
        parts.append(
            f'<text x="{fmt(rx)}" y="{fmt(ry)}" transform="rotate({ang},{fmt(rx)},{fmt(ry)})" '
            f'text-anchor="middle" font-size="{fmt(fs_r)}" font-weight="600" font-style="italic" '
            f'fill="{rcol}" stroke="#F4F1EA" stroke-width="{fmt(fs_r*0.26)}" paint-order="stroke">{escape(rtxt)}</text>'
        )
    parts.append('</g>')

    # 12. Iconic Quads, Slope, Lake & Athletic Fields Labels
    reserved = []
    parts.append('<g class="quad-labels" font-family="Avenir Next, PingFang SC, sans-serif">')
    for lon, lat, qtxt, qfs, qcol in quad_labels:
        qx, qy = to_xy(lon, lat)
        if not (vx0 + 18 < qx < vx0 + vw - 18 and vy0 + 15 < qy < vy0 + vh - 15): continue
        fs_q = qfs * scale_mul
        halo = "#E6F1F6" if qcol == "#2B6A88" else "#EBF2E6"
        parts.append(
            f'<text x="{fmt(qx)}" y="{fmt(qy)}" text-anchor="middle" font-size="{fmt(fs_q)}" font-weight="700" font-style="italic" '
            f'fill="{qcol}" stroke="{halo}" stroke-width="{fmt(fs_q*0.26)}" paint-order="stroke">{escape(qtxt)}</text>'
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
            f'fill="{zcol}" fill-opacity="0.93" stroke="#FFFFFF" stroke-width="{fmt(1.3*scale_mul)}"/>'
            f'<text x="{fmt(zx)}" y="{fmt(zy + fs_z*0.33)}" text-anchor="middle" font-size="{fmt(fs_z)}" font-weight="700" fill="#FFFFFF">{escape(ztxt)}</text>'
        )
    parts.append('</g>')

    # 14. Zero-Overlap Building Callouts
    by_id = {x["id"]: x for x in items}
    co_rows = []
    for entry in callouts_spec:
        if len(entry) == 4:
            bid, lbl, pref, fc_override = entry
        else:
            bid, lbl, pref = entry
            fc_override = None
        if bid not in item_xy: continue
        it = by_id[bid]
        ax, ay = poly_xy[fc_override] if (fc_override and fc_override in poly_xy) else item_xy[bid]
        if not (vx0 + 10 < ax < vx0 + vw - 10 and vy0 + 10 < ay < vy0 + vh - 10): continue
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
# MAP 1: CORNELL UNIVERSITY COMPLETE CAMPUS AT STRICT 1:10,000 (3,360 x 3,000 m -> 336 x 300 mm)
# Center lon0=-76.4730, lat0=42.4468 | Grid: A-H (8 x 420 m) x 1-8 (8 x 375 m)
# ==============================================================================
CALLOUTS_10000 = [
    # North Campus Residential Expansion & Dorms
    ("C88", "Ecology 生态屋 & 非裔研究",          (-220, -105), "3127"),
    ("C85", "Townhouses 北区联排宿舍群",           (-160, -155)),
    ("C75", "Ganędagǫ: 大一宿舍(2021)",            (-235, -90)),
    ("C74", "Toni Morrison 宿舍与旗舰大食堂",       (-285, -35)),
    ("C83", "RPCC & Appel 北区生活中心",           (-225, -185), "3212"),
    ("C80", "Mary Donlon 宿舍",                   (-260, -110)),
    ("C79", "Clara Dickson 宿舍",                 (-270, 20)),
    ("C81", "Risley 哥特艺术书院",                 (-255, -25), "3003"),
    ("C78", "Balch 百年哥特女校舍",                (-245, 55)),
    ("C95", "Helen Newman 北区体育馆",             (25, -95)),
    ("C76", "Ruth Bader Ginsburg 宿舍(2022)",      (205, 55)),
    ("C77", "Hu Shih 胡适 & McClintock 宿舍",      (265, -25), "3223"),
    ("C84", "Low/High Rises 国际与多元宿舍",        (225, -125), "3208"),
    ("C86", "Hasbrouck 29栋研究生公寓村",           (230, -85), "3131"),
    ("C98", "Moakley 高尔夫会所",                  (190, -45), "2609"),

    # West Campus Residential College System & Collegetown South
    ("C71", "Alice Cook 西区书院",                (-185, -65)),
    ("C67", "Carl Becker 西区书院",               (-195, -5)),
    ("C70", "Flora Rose & Baker 哥特塔群",         (-195, 55)),
    ("C68", "Hans Bethe 西区书院",                (-215, 115)),
    ("C69", "William Keeton 西区书院",            (-205, 175)),
    ("C73", "Noyes 西区社区健身中心",              (-175, 225)),
    ("C87", "Cascadilla & Schuyler 宿舍群",        (-235, 120), "3001"),
    ("C104","Schwartz 表演艺术中心",               (-240, 185)),
    ("C14", "Breazzano 商学教育中心",              (-185, 240)),
    ("C15", "Myron Taylor 康奈尔法学院",           (-245, 65)),

    # Arts Quad, Libraries, Central Core & Physical Sciences
    ("C103","Johnson 贝聿铭艺术博物馆",             (-245, -110)),
    ("C07", "Sibley & Milstein 建筑学院",          (-165, -155)),
    ("C05", "Morrill/McGraw/White 创校三石楼",      (-235, -35)),
    ("C100","Uris 图书馆 & 麦格劳钟楼",             (-225, 25)),
    ("C99", "Olin 总馆 & 地下克罗赫珍本馆",         (-175, -80)),
    ("C65", "Willard Straight 学生活动中心",       (-245, 85)),
    ("C112","Cornell Health 校园医院",             (-245, 145)),
    ("C01", "Goldwin Smith & Klarman 人文院",      (-35, -195)),
    ("C38", "Baker 化学 & Physical Sciences",      (115, -185)),
    ("C37", "Clark 物理材料科研大楼",               (165, -125)),
    ("C55", "Day Hall 校行政总部",                 (-15, 130)),
    ("C12", "Sage Hall 约翰逊商学院",              (-55, 185)),
    ("C13", "Statler 酒店管理院 & 教学酒店",        (10, 225)),

    # Engineering Quad & Bowers CIS
    ("C22", "Olin 化工 & Carpenter 工程楼",        (-175, 210)),
    ("C40", "Duffield 微纳科研楼",                 (-145, 265)),
    ("C20", "Upson 机械 & Phillips 电子楼",        (-135, 325)),
    ("C23", "Hollister 土木 & Snee 地科楼",        (-235, 285)),
    ("C19", "Rhodes 运筹 & Tang/Bard 南群",        (-55, 365)),
    ("C17", "Gates Hall 计算大楼",                 (45, 285)),
    ("C18", "CIS 新计算信息科学大楼(2025)",         (75, 335)),
    ("C56", "Hoy Rd 多层停车楼",                   (-15, 395)),

    # Ag Quad, Human Ecology, Life Sciences & Sports Precinct
    ("C26", "MVR & Human Ecology 人类生态院",      (65, -245)),
    ("C30", "Warren 戴森商学院",                   (105, -185)),
    ("C101","Mann 农业生命科学总图书馆",            (165, -120)),
    ("C29", "Plant Science 植物科学大楼",          (195, -60)),
    ("C42", "Bradfield 11层无窗科研塔",            (195, 5)),
    ("C35", "Weill Hall 威尔生命科学旗舰",         (175, 65)),
    ("C36", "Biotechnology & Corson-Mudd",         (15, 195)),
    ("C41", "Atkinson 可持续与公卫楼(2025)",       (185, -110)),
    ("C89", "Barton 室内田径大厅",                 (-10, 155)),
    ("C94", "Teagle 泳馆 & Lynah 冰球馆",          (15, 235), "2613"),
    ("C92", "Bartels 纽曼篮球馆",                  (85, 275)),
    ("C90", "Meinig 室内草坪体育馆(2026)",          (195, 175)),
    ("C91", "Schoellkopf 2.5万人橄榄球场",          (15, 330)),
    ("C45", "Wilson 同步辐射加速器(CHESS)",         (155, 285)),
    ("C57", "Humphreys 后勤 & 中央热电厂 CHP",      (15, 215)),

    # East Campus: Ag, Botanic Gardens, Vet Medical City & East Hill
    ("C106","Botanic Gardens 植物园迎宾中心",       (125, -195), "2444"),
    ("C32", "Stocking 食品科学与康奈尔奶吧",        (95, -175)),
    ("C33", "Morrison 动科 & Riley-Robb 生工",     (125, 175), "1062"),
    ("C50", "Tower Rd 东23栋科研温室群",           (110, -245), "1045P"),
    ("C47", "Boyce Thompson 植物研究所",           (55, 175)),
    ("C54", "USDA 霍利农健中心(联邦合作)",          (-55, -245), "2725"),
    ("C109","NYS 纽约州兽医诊断实验室",             (175, -210)),
    ("C108","CVM 兽医学院 & 10层兽医科研塔",        (165, -135)),
    ("C107","Vet Medical Center 兽医医疗中心",     (225, -55)),
    ("C111","兽医临床群 & 东北马医研究园",          (265, 25), "1168"),
    ("C49", "Guterman 生物气候室与温室",           (245, -145)),
    ("C52", "教学乳牛场 & 东区农研基地",            (-165, -195), "1167"),
    ("C60", "东校运维车间 & EHS 后勤带",           (-135, 165), "4008"),
    ("C102","Library Annex 400万册典藏库",         (-145, 225)),
    ("C61", "East Hill 东山行政办公与广场",         (-225, 155)),
    ("C96", "Reis 室内外网球中心",                 (-235, 15)),
    ("C97", "Oxley 马球与马术竞技中心",             (225, 15)),
]

ROADS_10000 = [
    (-76.4895, 42.4480, "Stewart Ave", -88, 13.0, "#54636B"),
    (-76.4865, 42.4514, "University Ave", -22, 13.0, "#54636B"),
    (-76.4820, 42.4526, "Thurston Ave", -35, 13.0, "#54636B"),
    (-76.4810, 42.4570, "Triphammer Rd", -62, 12.2, "#54636B"),
    (-76.4730, 42.4583, "Pleasant Grove Rd", -75, 12.2, "#54636B"),
    (-76.4718, 42.4475, "Tower Rd (东西教研主轴)", 0, 14.0, "#3F5360"),
    (-76.4710, 42.4452, "Campus Rd", 10, 13.0, "#54636B"),
    (-76.4795, 42.4418, "Dryden Rd", 24, 13.5, "#54636B"),
    (-76.4852, 42.4408, "College Ave (大学镇)", -88, 13.0, "#54636B"),
    (-76.4658, 42.4412, "Pine Tree Rd", 42, 13.0, "#54636B"),
    (-76.4694, 42.4438, "Judd Falls Rd", 62, 12.2, "#54636B"),
    (-76.4605, 42.4456, "Route 366 / Dryden Rd", -26, 13.0, "#54636B"),
    (-76.4628, 42.4522, "Forest Home Dr", -28, 12.2, "#54636B"),
    (-76.4850, 42.4523, "Fall Creek Gorge 瀑布溪大峡谷", -12, 13.2, "#2B6A88"),
    (-76.4848, 42.4426, "Cascadilla Creek Gorge 峡谷", 24, 12.8, "#2B6A88"),
]

QUADS_10000 = [
    (-76.4843, 42.4492, "Arts Quad 文理四方院", 13.2, "#3D6B37"),
    (-76.4871, 42.4476, "Libe Slope", 11.8, "#3D6B37"),
    (-76.4832, 42.4446, "Eng Quad", 11.8, "#3D6B37"),
    (-76.4778, 42.4488, "Ag Quad 农院四方院", 12.6, "#3D6B37"),
    (-76.4755, 42.4514, "Beebe Lake 比比湖", 13.5, "#2B6A88"),
    (-76.4785, 42.4442, "Schoellkopf Field", 11.8, "#3D6B37"),
    (-76.4730, 42.4462, "Alumni Fields", 11.5, "#3D6B37"),
    (-76.4806, 42.4564, "Jessup Field", 11.8, "#3D6B37"),
    (-76.4655, 42.4508, "Cornell Botanic Gardens 植物园", 13.2, "#3D6B37"),
    (-76.4590, 42.4535, "F.R. Newman Arboretum 树木园", 12.6, "#3D6B37"),
    (-76.4685, 42.4570, "Robert Trent Jones Golf", 12.0, "#3D6B37"),
    (-76.4605, 42.4408, "Cornell Orchards 康奈尔果园", 11.8, "#3D6B37"),
]

ZONES_10000 = [
    (-76.4902, 42.4518, "西区 · 本科住宿书院与哥特群", "#D8932F", 14.8),
    (-76.4778, 42.4596, "北区 · 大一宿舍城（NCRE）与公寓村", "#D8932F", 14.8),
    (-76.4872, 42.4534, "中核 · 文理/工程四方院与钟楼图书馆", "#2E5E99", 14.8),
    (-76.4755, 42.4398, "南核 · 常春藤竞技体育城与热电能源核", "#5E8F43", 14.8),
    (-76.4622, 42.4508, "东区 · 全美第一兽医医疗城与农科科研带", "#BA4472", 14.8),
]

svg_10000 = render_cu_svg(
    "CU_10000", CU_ITEMS,
    lon0=-76.4730, lat0=42.4468, vw=3360.0, vh=3000.0, scale_denom=10000,
    grid_cols="ABCDEFGH", grid_rows="12345678",
    callouts_spec=CALLOUTS_10000, road_labels=ROADS_10000,
    zone_badges=ZONES_10000, quad_labels=QUADS_10000,
    fsize=19.2, show_id_tag=False
)
with open(os.path.join(SVG_DIR, "svg_cornell_10000.svg"), "w", encoding="utf-8") as f:
    f.write(svg_10000)
print(f"Saved svg_cornell_10000.svg ({len(svg_10000):,} bytes)")

# ==============================================================================
# MAP 2A: CORNELL WEST, ARTS QUAD, CENTRAL & ENGINEERING CORE AT STRICT 1:5,000
# 1,375 x 1,050 m -> 275.0 x 210.0 mm | Center lon0=-76.4840, lat0=42.4470 | Grid A-E x 1-4
# ==============================================================================
CALLOUTS_WEST_5000 = [
    # West Campus Residential Colleges & Gothics
    ("C71", "Alice Cook 书院",          (-125, -45)),
    ("C67", "Carl Becker 书院",         (-130, 5)),
    ("C72", "Baker Tower 哥特宿舍群",   (-125, -95), "3004T"),
    ("C70", "Flora Rose 书院",          (-130, 55)),
    ("C68", "Hans Bethe 书院",          (-125, 105)),
    ("C69", "William Keeton 书院",      (-125, 155)),
    ("C73", "Noyes 西区社区中心",        (-115, 200)),

    # Arts Quad, Libraries & Fine Arts
    ("C103","Johnson 贝聿铭美术馆",      (-145, -45)),
    ("C07", "Sibley 建筑学院主楼",       (-85, -85)),
    ("C08", "Milstein 悬挑建筑馆",       (35, -95)),
    ("C09", "Rand / Tjaden / Foundry",  (135, -85), "2017"),
    ("C06", "Lincoln 音乐楼",           (110, -35)),
    ("C05", "Morrill/McGraw/White三石楼",(-125, -10), "2003"),
    ("C01", "Goldwin Smith 文理主楼",    (-105, -25)),
    ("C02", "Klarman 人文大楼",         (95, -5)),
    ("C04", "Rockefeller 物理/亚洲",     (125, 35)),
    ("C38", "Baker 化学 & S.T.Olin",    (145, -45), "2019"),
    ("C39", "Physical Sciences 大楼",   (150, -5)),
    ("C37", "Clark 物理材料大楼",        (145, 45)),
    ("C46", "Newman 粒子 & 空间科学",    (145, -90), "2029"),

    # Central Core: Libraries, Student Union, Admin, Business & ILR
    ("C100","Uris 图书馆 & 麦格劳钟楼",  (-120, 35)),
    ("C99", "Olin 总馆 & 地下克罗赫馆",  (-95, -5)),
    ("C65", "Willard Straight 学生活动", (-130, 55)),
    ("C105","Sage Chapel 塞奇礼拜堂",   (-105, 95), "2005"),
    ("C112","Cornell Health 校医院",    (-135, 105)),
    ("C55", "Day Hall 校行政总部",       (90, 25)),
    ("C03", "Uris Hall 社科大楼",       (95, -15)),
    ("C10", "Stimson 生物预科楼",       (85, -55)),
    ("C11", "Malott 数学大楼",          (115, -45)),
    ("C16", "Ives Hall 劳资关系院",     (125, 5)),
    ("C12", "Sage Hall 约翰逊商学院",    (-95, 75)),
    ("C13", "Statler 酒店管理学院",      (95, 65)),
    ("C66", "Statler 教学酒店",         (115, 25)),
    ("C89", "Barton 室内田径大厅",       (125, 75)),

    # Engineering Quad, Law, Performing Arts & Collegetown Edge
    ("C15", "Myron Taylor 法学院",      (-135, 35)),
    ("C87", "Cascadilla & Sheldon宿舍", (-125, -15), "3001"),
    ("C104","Schwartz 表演艺术中心",     (-115, 28)),
    ("C14", "Breazzano 商学中心",       (95, 95)),
    ("C22", "Olin 化学工程楼",          (-110, 45)),
    ("C24", "Carpenter 工程学习中心",    (-115, 85)),
    ("C23", "Hollister 土木 & Snee 地科",(-125, 125), "2046"),
    ("C40", "Duffield 微纳科研楼",       (-85, 55)),
    ("C20", "Upson 机械航宇楼",         (-95, 115)),
    ("C21", "Phillips 电子计算机楼",     (95, 25)),
    ("C25", "Tang/Kimball/Bard南群",    (-85, 165), "2037T"),
    ("C19", "Rhodes 工程与运筹大楼",     (105, 135)),
    ("C17", "Gates Hall 计算大楼",       (115, -15)),
    ("C18", "CIS 新计算科学楼(2025)",    (125, 45)),
    ("C56", "Hoy Rd 立体停车楼",        (125, 105)),
]

ROADS_WEST_5000 = [
    (-76.4898, 42.4480, "Stewart Ave", -88, 15.0, "#54636B"),
    (-76.4878, 42.4478, "West Ave", -88, 14.0, "#54636B"),
    (-76.4848, 42.4460, "Central Ave", -88, 14.0, "#54636B"),
    (-76.4828, 42.4482, "East Ave", -88, 14.2, "#54636B"),
    (-76.4840, 42.4452, "Campus Rd", 0, 14.5, "#54636B"),
    (-76.4800, 42.4476, "Tower Rd", 0, 14.5, "#54636B"),
    (-76.4856, 42.4426, "College Ave", -88, 14.5, "#54636B"),
    (-76.4860, 42.4514, "Fall Creek Gorge 峡谷", -14, 15.0, "#2B6A88"),
    (-76.4860, 42.4430, "Cascadilla Gorge", 22, 14.5, "#2B6A88"),
]

QUADS_WEST_5000 = [
    (-76.4843, 42.4493, "Arts Quad 文理四方院", 15.5, "#3D6B37"),
    (-76.4870, 42.4477, "Libe Slope 图书馆大草坡", 14.2, "#3D6B37"),
    (-76.4832, 42.4446, "Engineering Quad", 14.2, "#3D6B37"),
    (-76.4850, 42.4468, "Ho Plaza", 13.0, "#3D6B37"),
]

svg_west_5000 = render_cu_svg(
    "CU_WEST_5000", CU_ITEMS,
    lon0=-76.4840, lat0=42.4470, vw=1375.0, vh=1050.0, scale_denom=5000,
    grid_cols="ABCDE", grid_rows="1234",
    callouts_spec=CALLOUTS_WEST_5000, road_labels=ROADS_WEST_5000,
    zone_badges=[], quad_labels=QUADS_WEST_5000,
    fsize=17.6, show_id_tag=True
)
with open(os.path.join(SVG_DIR, "svg_cornell_west_5000.svg"), "w", encoding="utf-8") as f:
    f.write(svg_west_5000)
print(f"Saved svg_cornell_west_5000.svg ({len(svg_west_5000):,} bytes)")

# ==============================================================================
# MAP 2B: CORNELL AG QUAD, LIFE SCIENCES, ATHLETICS & VET MEDICAL CORE AT STRICT 1:5,000
# 1,375 x 1,050 m -> 275.0 x 210.0 mm | Center lon0=-76.4706, lat0=42.4474 | Grid A-E x 1-4
# ==============================================================================
CALLOUTS_EAST_5000 = [
    # Ag Quad, Human Ecology & Life Sciences
    ("C26", "MVR 人类生态主楼",          (125, -30)),
    ("C27", "Human Ecology & 下沉车库",  (130, -72)),
    ("C28", "Savage & Kinzelberg 营养",  (125, 12)),
    ("C105","Bailey Hall 音乐厅",        (125, 48), "1024"),
    ("C59", "CCC 计算通信中心",           (115, 85)),
    ("C31", "Kennedy & Roberts 农院总部",(110, 120)),
    ("C30", "Warren 戴森商学院",          (115, -55)),
    ("C101","Mann 农业生命总馆",          (105, -82)),
    ("C29", "Plant Science 植物科学",     (95, 55)),
    ("C34", "Emerson/Fernow/Rice/Wing",  (105, -25), "1028E"),
    ("C42", "Bradfield 11层科研塔",       (110, 10)),
    ("C43", "Corson-Mudd 生物楼群",      (115, 55)),
    ("C36", "Biotechnology 生物技术",     (110, 95)),
    ("C44", "Comstock 昆虫学楼",         (110, 135)),
    ("C35", "Weill Hall 威尔生命科学",    (95, -20)),
    ("C41", "Atkinson 可持续公卫(2025)", (105, -45)),

    # Athletics Precinct & Energy / Synchrotron Core
    ("C94", "Teagle 游泳综合馆",          (-115, 65)),
    ("C93", "Lynah 传奇冰球馆",           (-115, 115)),
    ("C91", "Schoellkopf 橄榄球场",       (-125, 165)),
    ("C92", "Bartels 纽曼篮球馆",         (-45, 145)),
    ("C90", "Meinig 室内草坪馆(2026)",    (115, 10)),
    ("C98", "Friedman 摔跤 & Grumman壁球",(115, 65), "2638"),
    ("C45", "Wilson 同步辐射加速器",       (115, 115)),
    ("C57", "Humphreys 后勤服务总部",     (-95, 125)),
    ("C58", "中央热电厂 CHP & 制冷站",     (105, 125), "5510B"),

    # Tower Rd East Ag, Botanic Gardens, Research & Vet Medical City
    ("C106","Nevin 植物园迎宾中心",       (105, -85), "2444"),
    ("C32", "Stocking 食品科学与奶吧",     (-85, -55)),
    ("C33", "Morrison 动物科学楼",        (105, 55), "1064"),
    ("C33", "Riley-Robb 生物环境工程",    (-95, 105), "1062"),
    ("C50", "Tower Rd 东科研温室群(23栋)", (-55, -105), "1045P"),
    ("C47", "Boyce Thompson 植物所",      (-95, 95)),
    ("C54", "USDA 霍利农健中心(合作)",     (-85, -65), "2725"),
    ("C48", "ECRF 东校生物医学研究",       (-85, 145)),
    ("C52", "教学牧棚与畜牧展厅",          (-105, 155), "1058"),

    # Veterinary Medical City (East Campus)
    ("C109","NYS 纽约州兽医诊断室",        (105, -65)),
    ("C108","CVM 兽医学院 & Schurman",    (115, -25), "1170"),
    ("C110","Vet Research 10层兽医塔",    (-105, 25)),
    ("C107","Vet Medical Center 兽医中心",(115, 45)),
    ("C111","兽医临床群 & 小动物诊所",      (-85, 85), "1168"),
    ("C51", "Agronomy 农学育种室群",       (-95, -75), "1901"),
]

ROADS_EAST_5000 = [
    (-76.4725, 42.4475, "Tower Rd", 0, 15.0, "#3F5360"),
    (-76.4725, 42.4454, "Campus Rd", 8, 14.5, "#54636B"),
    (-76.4702, 42.4440, "Judd Falls Rd", 62, 14.0, "#54636B"),
    (-76.4750, 42.4510, "Forest Home Dr", -8, 13.8, "#54636B"),
    (-76.4745, 42.4430, "Dryden Rd", 20, 14.0, "#54636B"),
    (-76.4690, 42.4448, "Cascadilla Creek", 18, 13.8, "#2B6A88"),
]

QUADS_EAST_5000 = [
    (-76.4778, 42.4488, "Ag Quad 农院四方院", 15.0, "#3D6B37"),
    (-76.4755, 42.4514, "Beebe Lake 比比湖", 15.2, "#2B6A88"),
    (-76.4730, 42.4462, "Alumni Fields", 13.8, "#3D6B37"),
    (-76.4690, 42.4504, "Cornell Botanic Gardens", 14.2, "#3D6B37"),
    (-76.4775, 42.4442, "Schoellkopf Field", 13.8, "#3D6B37"),
]

svg_east_5000 = render_cu_svg(
    "CU_EAST_5000", CU_ITEMS,
    lon0=-76.4706, lat0=42.4474, vw=1375.0, vh=1050.0, scale_denom=5000,
    grid_cols="ABCDE", grid_rows="1234",
    callouts_spec=CALLOUTS_EAST_5000, road_labels=ROADS_EAST_5000,
    zone_badges=[], quad_labels=QUADS_EAST_5000,
    fsize=17.6, show_id_tag=True
)
with open(os.path.join(SVG_DIR, "svg_cornell_east_5000.svg"), "w", encoding="utf-8") as f:
    f.write(svg_east_5000)
print(f"Saved svg_cornell_east_5000.svg ({len(svg_east_5000):,} bytes)")

# ==============================================================================
# OVERLAY SILHOUETTE PATHS (1:1 True Meter Scale centered on Arts Quad / Central Core for Drag Comparator!)
# ==============================================================================
kx, ky = wgs84_ll(42.4478)
ov_lon0, ov_lat0 = -76.4800, 42.4478  # Centered right between Arts Quad & Ag Quad!
ov_parts = []
for it in CU_ITEMS:
    fill_c = CAT_COLORS[it["cat"]][0]
    ds = []
    for fc in it["osm_ids"]:
        g = CU_GEOMS[fc]
        for r in g["outers"] + g["inners"]:
            xy = [((p[0] - ov_lon0) * kx, (ov_lat0 - p[1]) * ky) for p in r]
            d = ring_to_d(xy, True, 0.7)
            if d: ds.append(d)
    if ds:
        op = "0.45" if it.get("partner") else "0.86"
        ov_parts.append(f'<path class="ov-b" data-id="{it["id"]}" data-zone="{it["cat"]}" fill="{fill_c}" fill-opacity="{op}" stroke="#7A1212" stroke-width="1.2" d="{"".join(ds)}"/>')

ov_path = os.path.join(SVG_DIR, "ov_CU_paths.txt")
with open(ov_path, "w", encoding="utf-8") as f:
    f.write("\n".join(ov_parts))
print(f"Saved {ov_path} ({len(ov_parts)} building silhouettes)")
print("ALL CORNELL SVGs RENDERED SUCCESSFULLY!")
