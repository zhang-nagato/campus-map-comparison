#!/usr/bin/env python3
"""Render archival-grade vector SVGs for Boston Charles River Cluster (BU + MIT):
1. svg_bos_10000.svg : Combined BU + MIT + True-Width Charles River — 3,860 x 2,100 m, strict 1:10,000 (386 x 210 mm)
2. svg_bu_6000.svg   : Boston University Charles River Core Enlargement — 1,650 x 1,230 m, strict 1:6,000 (275 x 205 mm)
3. svg_mit_6000.svg  : MIT Main Campus & Kendall Square Enlargement — 1,650 x 1,230 m, strict 1:6,000 (275 x 205 mm)
4. ov_BOS_paths.txt, ov_BU_paths.txt, ov_MIT_paths.txt : Exact 1:1 meter-scale silhouettes for interactive drag-overlay vs Manchester.

Matches the exact visual language, paper ground (#F4F1EA), 7-category functional palette, road casing,
and interactive data-id attributes of Manchester's verbatim svg_uom_solo.svg!
Zero river compression: the Charles River is rendered at 100% real-world geographic width.
"""
import glob
import json
import math
import os
import xml.etree.ElementTree as ET
from html import escape

BASE = "/Users/zhangqiyue/Desktop/room/boston_manchester_work"
TILES_DIR = os.path.join(BASE, "raw", "tiles")
SVG_DIR = os.path.join(BASE, "svgs")
os.makedirs(SVG_DIR, exist_ok=True)

DATA = json.load(open(os.path.join(BASE, "three_schools_data.json"), encoding="utf-8"))
ALL_ITEMS = DATA["items"]
BOS_GEOMS = DATA["bos_geoms"]

BOS_ITEMS = [x for x in ALL_ITEMS if x["cluster"] == "BOS"]
BU_ITEMS = [x for x in ALL_ITEMS if x["school"] == "BU"]
MIT_ITEMS = [x for x in ALL_ITEMS if x["school"] == "MIT"]

CAT_COLORS = {
    "教学": ("#2E5E99", "#1C3D66", "#DCE7F4"),
    "科研": ("#1D7E76", "#11524D", "#D5EAE7"),
    "行政": ("#C45A3B", "#873822", "#F3DDD5"),
    "生活": ("#D8932F", "#946017", "#F6E8CE"),
    "体育": ("#5E8F43", "#3B5E28", "#DFEAD7"),
    "文博": ("#764F9A", "#4C3068", "#E7DEF0"),
    "医疗": ("#BA4472", "#7D284A", "#F2D8E2"),
}

SCHOOL_COLORS = {
    "BU":  "#CC0000",  # BU Scarlet
    "MIT": "#0F5A6E",  # Deep MIT Slate-Teal (high contrast against BU Scarlet across Charles River)
}

SCHOOL_BADGE = {
    "BU":  "BU",
    "MIT": "MIT",
}

AXIS_ROADS = {
    "Commonwealth Avenue", "Massachusetts Avenue", "Memorial Drive",
    "Storrow Drive", "Soldiers Field Road", "Beacon Street",
    "Brookline Avenue", "Main Street", "Broadway", "Vassar Street",
    "Ames Street", "Harvard Bridge", "Boston University Bridge",
    "Longfellow Bridge", "Mountfort Street",
}

BIG_ROADS = {
    "Bay State Road", "Cummington Mall", "Babcock Street", "Ashford Street",
    "Harry Agganis Way", "Buick Street", "Saint Mary's Street", "University Road",
    "Silber Way", "Granby Street", "Deerfield Street", "Blandford Street",
    "Albany Street", "Amherst Street", "Amherst Alley", "Wadsworth Street",
    "Third Street", "Binney Street", "Galileo Galilei Way", "Danforth Street",
    "Pacific Street", "Audrey Street", "Carleton Street", "Hampshire Street",
    "Portland Street", "Charlesgate East", "Charlesgate West", "Park Drive",
    "Buswell Street", "Lansdowne Street", "Boylston Street", "Newbury Street",
    "Waverly Street", "Sidney Street", "Landsdowne Street", "Kendall Street",
    "Technology Square", "Main Street", "Fowler Street", "Endicott Street",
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
            # Safely close large water chains clipped outside viewport bounds (e.g. Charles River Basin r4129875)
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
    print(f"Parsing & merging base cartography from {len(tile_paths)} OSM tiles...")
    nodes, ways, rels = {}, {}, {}
    for tp in tile_paths:
        for ev, el in ET.iterparse(tp, events=("end",)):
            t = el.tag
            if t == "node":
                nodes[el.attrib["id"]] = (float(el.attrib["lon"]), float(el.attrib["lat"]))
                el.clear()
            elif t == "way":
                wid = el.attrib["id"]
                nds = [c.attrib["ref"] for c in el if c.tag == "nd"]
                tags = {c.attrib["k"]: c.attrib["v"] for c in el if c.tag == "tag"}
                if wid in ways:
                    old_n, old_t = ways[wid]
                    if not nds: nds = old_n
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
        "park": [], "water": [], "bld": [], "civic": [],
        "axis": [], "bigroad": [], "road": [], "drive": [],
        "path": [], "rail": [], "pitch": [], "bridges": []
    }
    used_rel_blds = set()
    # Fenway Park civic highlight
    CIVIC_IDS = {"r11188464"}

    for rid, (mems, tags) in rels.items():
        oid = f"r{rid}"
        is_water = (
            tags.get("natural") == "water"
            or tags.get("water") in ("river", "lake", "pond", "canal", "moat")
            or tags.get("waterway") == "riverbank"
        )
        is_park = (
            tags.get("leisure") in ("park", "garden", "common", "recreation_ground", "playground")
            or tags.get("landuse") in ("grass", "recreation_ground", "village_green", "meadow", "forest")
            or tags.get("natural") == "wood"
        )
        is_bld = "building" in tags
        is_civic = oid in CIVIC_IDS
        if not (is_water or is_park or is_bld or is_civic):
            continue
        ow = [ways[ref][0] for tp, ref, role in mems if tp == "way" and role in ("outer", "") and ref in ways]
        iw = [ways[ref][0] for tp, ref, role in mems if tp == "way" and role == "inner" and ref in ways]
        # Allow closing clipped Charles River multipolygons whose endpoints lie far outside our viewport!
        outers = [[nodes[n] for n in r if n in nodes] for r in stitch_ways(ow, allow_close_open=is_water)]
        inners = [[nodes[n] for n in r if n in nodes] for r in stitch_ways(iw, allow_close_open=False)]
        outers = [r for r in outers if len(r) >= 4]
        inners = [r for r in inners if len(r) >= 4]
        if not outers:
            continue
        if is_water:
            base["water"].append((outers, inners, oid))
        elif is_civic:
            base["civic"].append((outers, inners, oid))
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
        elif closed and tags.get("leisure") in ("pitch", "track", "stadium"):
            if "building" not in tags:
                base["pitch"].append(([pts], [], oid))
        elif closed and (
            tags.get("leisure") in ("park", "garden", "common", "recreation_ground", "playground")
            or tags.get("landuse") in ("grass", "recreation_ground", "village_green", "meadow", "cemetery", "forest")
            or tags.get("natural") == "wood"
        ):
            base["park"].append(([pts], [], oid))
        elif closed and "building" in tags and wid not in used_rel_blds:
            base["bld"].append(([pts], [], oid))
        elif hw and tags.get("tunnel") not in ("yes", "building_passage"):
            # Skip deep interstate ramps if noisy, keep surface roads & bridges crisp
            if hw in ("footway", "path", "steps", "cycleway"):
                base["path"].append((pts, nam))
            elif hw in ("motorway", "motorway_link"):
                # Render Mass Pike subtly like a road/rail corridor without overwhelming BU
                base["drive"].append((pts, nam))
            elif hw in ("trunk", "primary", "primary_link", "trunk_link") or nam in AXIS_ROADS:
                if tags.get("bridge") in ("yes", "viaduct"):
                    base["bridges"].append((pts, nam))
                else:
                    base["axis"].append((pts, nam))
            elif hw in ("secondary", "secondary_link", "tertiary", "tertiary_link") or nam in BIG_ROADS:
                if tags.get("bridge") in ("yes", "viaduct"):
                    base["bridges"].append((pts, nam))
                else:
                    base["bigroad"].append((pts, nam))
            elif hw in ("residential", "unclassified", "living_street", "pedestrian"):
                base["road"].append((pts, nam))
            elif hw in ("service",):
                base["drive"].append((pts, nam))
        elif tags.get("railway") in ("rail", "light_rail", "tram") and tags.get("tunnel") != "yes":
            base["rail"].append((pts, nam))

    print("  Feature counts:", {k: len(v) for k, v in base.items()})
    return base

BASE_BOS = parse_base_tiles(TILES_DIR)

# ---------------------------------------------------------------------------
# Clean Label Placement Engine (Zero-Overlap White-Backed Pills + School Badge)
# ---------------------------------------------------------------------------
def place_labels(callouts, vx0, vy0, vw, vh, fsize=18.5, pad=4.0, reserved_boxes=None, min_dist=5.0):
    """callouts = [(ax, ay, school_key, label_txt, cat_col, pref, style), ...]"""
    placed = list(reserved_boxes or [])
    out = []
    for ax, ay, skey, txt, cat_col, pref, style in callouts:
        s_col = SCHOOL_COLORS.get(skey, "#1C2A35")
        stag = SCHOOL_BADGE.get(skey, "") if skey else ""
        badge_w = (est_text_w(stag, fsize * 0.72) + fsize * 0.52) if stag else 0.0
        tw = est_text_w(txt, fsize) + badge_w + fsize * 1.38
        th = fsize * 1.48
        if isinstance(pref, tuple):
            cands = [
                pref,
                (pref[0] * 1.15, pref[1]),
                (pref[0], pref[1] - th * 1.18),
                (pref[0], pref[1] + th * 1.18),
                (pref[0] * 1.25, pref[1] - th * 1.12),
                (pref[0] * 1.25, pref[1] + th * 1.12),
                (pref[0], pref[1] - th * 2.25),
                (pref[0], pref[1] + th * 2.25),
                (pref[0] - tw * 0.35, pref[1] - th * 1.35),
                (pref[0] + tw * 0.35, pref[1] + th * 1.35),
                (pref[0] + tw * 0.35, pref[1] - th * 1.35),
                (pref[0] - tw * 0.35, pref[1] + th * 1.35),
            ]
        else:
            d1 = 44.0 if vw <= 1700 else 72.0
            d2 = 82.0 if vw <= 1700 else 125.0
            pmap = {
                "W": [(-d1 - tw / 2, 0), (-d2 - tw / 2, -th * 1.1), (-d2 - tw / 2, th * 1.1)],
                "E": [(d1 + tw / 2, 0), (d2 + tw / 2, -th * 1.1), (d2 + tw / 2, th * 1.1)],
                "N": [(0, -d1 * 0.75), (-tw * 0.4, -d1), (tw * 0.4, -d1)],
                "S": [(0, d1 * 0.75), (-tw * 0.4, d1), (tw * 0.4, d1)],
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
            for step in range(1, 26):
                for sgn in (1, -1):
                    lx = max(vx0 + 10 + tw / 2, min(vx0 + vw - 10 - tw / 2, ax + dx))
                    ly = max(vy0 + 10 + th / 2, min(vy0 + vh - 10 - th / 2, ay + dy + sgn * step * (th * 0.62)))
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
                f'stroke="#233744" stroke-width="{fmt(fsize*0.072)}" opacity="0.56"/>'
                f'<circle cx="{fmt(ax)}" cy="{fmt(ay)}" r="{fmt(fsize*0.15)}" fill="{cat_col}" stroke="#FAF8F2" stroke-width="{fmt(fsize*0.075)}"/>'
            )
        bg = "#FFFBF4" if style == "partner" else "#FDFCF8"
        bdr = "#9E968A" if style != "partner" else "#1D7E76"
        dash = f' stroke-dasharray="{fmt(fsize*0.16)},{fmt(fsize*0.11)}"' if style == "partner" else ""
        out.append(
            f'<rect x="{fmt(bx0)}" y="{fmt(by0)}" width="{fmt(tw)}" height="{fmt(th)}" rx="{fmt(fsize*0.22)}" '
            f'fill="{bg}" fill-opacity="0.95" stroke="{bdr}" stroke-width="{fmt(fsize*0.075)}"{dash}/>'
        )
        cur_x = bx0 + fsize * 0.34
        out.append(f'<circle cx="{fmt(cur_x)}" cy="{fmt(ly)}" r="{fmt(fsize*0.14)}" fill="{cat_col}"/>')
        cur_x += fsize * 0.28
        if stag:
            bh = fsize * 0.96
            out.append(
                f'<rect x="{fmt(cur_x)}" y="{fmt(ly - bh/2)}" width="{fmt(badge_w)}" height="{fmt(bh)}" rx="{fmt(fsize*0.16)}" fill="{s_col}"/>'
                f'<text x="{fmt(cur_x + badge_w/2)}" y="{fmt(ly + fsize*0.25)}" text-anchor="middle" font-size="{fmt(fsize*0.66)}" font-weight="700" fill="#FFFFFF">{escape(stag)}</text>'
            )
            cur_x += badge_w + fsize * 0.24
        out.append(
            f'<text x="{fmt(cur_x)}" y="{fmt(ly + fsize*0.33)}" font-size="{fmt(fsize)}" font-weight="600" fill="#182B38">{escape(txt)}</text>'
        )
    return "\n".join(out)

# ---------------------------------------------------------------------------
# Master Boston Cluster SVG Renderer
# ---------------------------------------------------------------------------
def render_bos_svg(
    site_id, items, lon0, lat0, vw, vh, scale_denom,
    grid_cols, grid_rows, precinct_polys, callouts_spec, road_labels,
    landmarks, water_labels, fsize=18.5, show_school_badge=True
):
    kx, ky = wgs84_ll(lat0)
    def to_xy(lon, lat):
        return ((lon - lon0) * kx, (lat0 - lat) * ky)
    def ring_xy(r):
        return [to_xy(p[0], p[1]) for p in r]

    vx0, vy0 = -vw / 2.0, -vh / 2.0
    vbb = (vx0 - 60, vy0 - 60, vx0 + vw + 60, vy0 + vh + 60)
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
    <line x1="0" y1="0" x2="0" y2="{fmt(10*scale_mul)}" stroke="#FAF8F2" stroke-width="{fmt(2.5*scale_mul)}" opacity="0.80"/>
  </pattern>
</defs>""")

    # 1. Parchment ground
    parts.append(f'<rect x="{fmt(vx0-20)}" y="{fmt(vy0-20)}" width="{fmt(vw+40)}" height="{fmt(vh+40)}" fill="#F4F1EA"/>')

    # 2. Parks, Esplanade, Killian Court, BU Beach, Kresge Oval
    park_ds = []
    for outers, inners, _ in BASE_BOS["park"]:
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        ips = [ring_xy(r) for r in inners]
        d = "".join(ring_to_d(r, True, 1.0 * scale_mul) for r in ops + ips)
        if d: park_ds.append(d)
    if park_ds:
        parts.append(f'<path class="parks" fill="#C9DCBF" stroke="#B6CCA9" stroke-width="{fmt(0.9*scale_mul)}" d="' + "".join(park_ds) + '"/>')

    # 3. Subtle University Territory Halo Fills (BELOW water, roads & buildings)
    for stag, ll_ring, fill_op in precinct_polys:
        scol = SCHOOL_COLORS[stag]
        d = ring_to_d(ring_xy(ll_ring), True, 0.5)
        parts.append(f'<path class="precinct-fill" data-school="{stag}" d="{d}" fill="{scol}" fill-opacity="{fill_op}"/>')

    # 4. Water — FULL REAL-WIDTH CHARLES RIVER & MUDDY RIVER (Zero compression!)
    w_ds = []
    for outers, inners, _ in BASE_BOS["water"]:
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        ips = [ring_xy(r) for r in inners]
        d = "".join(ring_to_d(r, True, 1.2 * scale_mul) for r in ops + ips)
        if d: w_ds.append(d)
    if w_ds:
        parts.append(f'<path class="water" fill="#B5D4E0" stroke="#7FA9BC" stroke-width="{fmt(1.3*scale_mul)}" d="' + "".join(w_ds) + '"/>')

    # 5. Sports pitches (Briggs Field, Steinbrenner Track, Nickerson Field, New Balance Field)
    p_ds = []
    for outers, inners, _ in BASE_BOS["pitch"]:
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        d = "".join(ring_to_d(r, True, 1.0 * scale_mul) for r in ops)
        if d: p_ds.append(d)
    if p_ds:
        parts.append(f'<path fill="#A6C892" stroke="#6E9D53" stroke-width="{fmt(1.0*scale_mul)}" opacity="0.72" d="' + "".join(p_ds) + '"/>')

    # 6. Paths, Rail (MBTA Green Line B / Commuter Rail) & Roads
    path_ds = []
    for pts, _ in BASE_BOS["path"]:
        xy = ring_xy(pts)
        if not boxes_overlap(bbox_of(xy), vbb): continue
        d = ring_to_d(xy, False, 2.0 * scale_mul)
        if d: path_ds.append(d)
    if path_ds:
        parts.append(f'<path fill="none" stroke="#DDD8CD" stroke-width="{fmt(1.4*scale_mul)}" d="' + "".join(path_ds) + '"/>')

    rail_ds = []
    for pts, _ in BASE_BOS["rail"]:
        xy = ring_xy(pts)
        if not boxes_overlap(bbox_of(xy), vbb): continue
        d = ring_to_d(xy, False, 2.2 * scale_mul)
        if d: rail_ds.append(d)
    if rail_ds:
        all_r = "".join(rail_ds)
        parts.append(f'<path fill="none" stroke="#B7BCBF" stroke-width="{fmt(3.6*scale_mul)}" d="{all_r}"/>')
        parts.append(f'<path fill="none" stroke="#F6F5F1" stroke-width="{fmt(1.4*scale_mul)}" stroke-dasharray="{fmt(7*scale_mul)},{fmt(6*scale_mul)}" d="{all_r}"/>')

    for rk, sw_out, sw_in, c_out, c_in in [
        ("drive",   4.2,  2.7, "#D6D1C6", "#FCFBF8"),
        ("road",    6.8,  4.8, "#CBC7BC", "#FFFFFF"),
        ("bigroad", 10.2, 7.6, "#BDC2C2", "#FFFFFF"),
        ("axis",    13.8, 10.6, "#93AAB8", "#FFFFFF"),
        ("bridges", 15.8, 11.4, "#6F8898", "#FFFFFF"),
    ]:
        rds = []
        for pts, _ in BASE_BOS[rk]:
            xy = ring_xy(pts)
            if not boxes_overlap(bbox_of(xy), vbb): continue
            d = ring_to_d(xy, False, 1.5 * scale_mul)
            if d: rds.append(d)
        if rds:
            ds_all = "".join(rds)
            parts.append(f'<path fill="none" stroke="{c_out}" stroke-width="{fmt(sw_out*scale_mul)}" d="{ds_all}"/>')
            parts.append(f'<path fill="none" stroke="{c_in}" stroke-width="{fmt(sw_in*scale_mul)}" d="{ds_all}"/>')

    # 7. Background Context Buildings
    bg_ds = []
    for outers, inners, oid in BASE_BOS["bld"]:
        if oid in active_oids: continue
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        ips = [ring_xy(r) for r in inners]
        d = "".join(ring_to_d(r, True, 1.1 * scale_mul) for r in ops + ips)
        if d: bg_ds.append(d)
    if bg_ds:
        parts.append(f'<path class="bg-blds" fill="#DCD8CE" stroke="#C4BFB3" stroke-width="{fmt(0.75*scale_mul)}" d="' + "".join(bg_ds) + '"/>')

    # 7b. Civic Landmarks (Fenway Park)
    civ_ds = []
    for outers, inners, oid in BASE_BOS["civic"]:
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        ips = [ring_xy(r) for r in inners]
        d = "".join(ring_to_d(r, True, 1.0 * scale_mul) for r in ops + ips)
        if d: civ_ds.append(d)
    if civ_ds:
        parts.append(f'<path class="civic-blds" fill="#CEC7BA" stroke="#9B9284" stroke-width="{fmt(1.1*scale_mul)}" d="' + "".join(civ_ds) + '"/>')

    # 8. Active Campus Buildings (7-Category Functional Color System!)
    parts.append('<g class="campus-bld">')
    item_xy = {}
    for it in items:
        bid = it["id"]
        fill_c, stroke_c, _ = CAT_COLORS[it["cat"]]
        ds = []
        for oid in it["osm_ids"]:
            g = BOS_GEOMS[oid]
            for r in g["outers"] + g["inners"]:
                xy = ring_xy(r)
                d = ring_to_d(xy, True, 0.5 * scale_mul)
                if d: ds.append(d)
        if not ds: continue
        d_full = "".join(ds)
        cx, cy = to_xy(it["clon"], it["clat"])
        item_xy[bid] = (cx, cy)
        title_txt = f"{bid} [{it['school']}] {it['name']} ({it['cat']}, 约{it['val']:,}㎡)"
        parts.append(f'<g class="building" data-id="{bid}" data-zone="{it["cat"]}" data-school="{it["school"]}">')
        parts.append(f'<title>{escape(title_txt)}</title>')
        parts.append(f'<path d="{d_full}" fill="{fill_c}" stroke="{stroke_c}" stroke-width="{fmt(1.35*scale_mul)}"/>')
        if it.get("partner"):
            parts.append(f'<path d="{d_full}" fill="url(#ht-partner-{site_id})" stroke="{stroke_c}" stroke-width="{fmt(1.3*scale_mul)}"/>')
        parts.append('</g>')
    parts.append('</g>')

    # 9. University Precinct Dashed Borders ON TOP
    parts.append('<g class="precinct-borders" fill="none">')
    for stag, ll_ring, _ in precinct_polys:
        scol = SCHOOL_COLORS[stag]
        d = ring_to_d(ring_xy(ll_ring), True, 0.5)
        parts.append(f'<path d="{d}" stroke="#FFFFFF" stroke-width="{fmt(5.0*scale_mul)}" opacity="0.72"/>')
        parts.append(f'<path d="{d}" stroke="{scol}" stroke-width="{fmt(2.6*scale_mul)}" stroke-dasharray="{fmt(12*scale_mul)},{fmt(6*scale_mul)}"/>')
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

    # 11. Water Typography (Charles River)
    reserved = []
    parts.append('<g class="water-labels" font-family="Avenir Next, PingFang SC, sans-serif">')
    for lon, lat, wtxt, ang, wfs in water_labels:
        wx, wy = to_xy(lon, lat)
        if not (vx0 + 30 < wx < vx0 + vw - 30 and vy0 + 20 < wy < vy0 + vh - 20): continue
        fs_w = wfs * scale_mul
        parts.append(
            f'<text x="{fmt(wx)}" y="{fmt(wy)}" transform="rotate({ang},{fmt(wx)},{fmt(wy)})" '
            f'text-anchor="middle" font-size="{fmt(fs_w)}" font-weight="700" font-style="italic" letter-spacing="{fmt(fs_w*0.16)}" '
            f'fill="#3E6E82" opacity="0.88">{escape(wtxt)}</text>'
        )
    parts.append('</g>')

    # 12. Road Names
    parts.append('<g class="road-labels" font-family="Avenir Next, PingFang SC, sans-serif">')
    for lon, lat, rtxt, ang, rfs in road_labels:
        rx, ry = to_xy(lon, lat)
        if not (vx0 + 20 < rx < vx0 + vw - 20 and vy0 + 20 < ry < vy0 + vh - 20): continue
        fs_r = rfs * scale_mul
        parts.append(
            f'<text x="{fmt(rx)}" y="{fmt(ry)}" transform="rotate({ang},{fmt(rx)},{fmt(ry)})" '
            f'text-anchor="middle" font-size="{fmt(fs_r)}" font-weight="600" font-style="italic" '
            f'fill="#5D6B73" stroke="#F4F1EA" stroke-width="{fmt(fs_r*0.24)}" paint-order="stroke">{escape(rtxt)}</text>'
        )
    parts.append('</g>')

    # 13. Civic & Context Landmarks
    parts.append('<g class="context-landmarks" font-family="Avenir Next, PingFang SC, sans-serif">')
    for lon, lat, ltxt, lfs in landmarks:
        lx, ly = to_xy(lon, lat)
        if not (vx0 + 25 < lx < vx0 + vw - 25 and vy0 + 18 < ly < vy0 + vh - 18): continue
        fs_l = lfs * scale_mul
        lw = est_text_w(ltxt, fs_l) + fs_l * 1.1
        lh = fs_l * 1.3
        reserved.append((lx - lw/2, ly - lh/2, lx + lw/2, ly + lh/2))
        d_sz = fs_l * 0.24
        parts.append(
            f'<polygon points="{fmt(lx-lw/2+d_sz*1.6)},{fmt(ly-d_sz)} {fmt(lx-lw/2+d_sz*2.6)},{fmt(ly)} {fmt(lx-lw/2+d_sz*1.6)},{fmt(ly+d_sz)} {fmt(lx-lw/2+d_sz*0.6)},{fmt(ly)}" fill="#7B7366"/>'
            f'<text x="{fmt(lx-lw/2+d_sz*3.4)}" y="{fmt(ly+fs_l*0.33)}" font-size="{fmt(fs_l)}" font-weight="600" '
            f'fill="#4F4B43" stroke="#F4F1EA" stroke-width="{fmt(fs_l*0.26)}" paint-order="stroke">{escape(ltxt)}</text>'
        )
    parts.append('</g>')

    # 14. Smart Zero-Overlap Callout Labels
    by_id = {x["id"]: x for x in items}
    co_rows = []
    for bid, lbl, pref in callouts_spec:
        if bid not in item_xy: continue
        it = by_id[bid]
        ax, ay = item_xy[bid]
        if not (vx0 + 8 < ax < vx0 + vw - 8 and vy0 + 8 < ay < vy0 + vh - 8): continue
        cat_col = CAT_COLORS[it["cat"]][0]
        style = "partner" if it.get("partner") else "own"
        skey = it["school"] if show_school_badge else ""
        co_rows.append((ax, ay, skey, lbl, cat_col, pref, style))

    parts.append('<g class="callout-labels" font-family="Avenir Next, PingFang SC, sans-serif">')
    parts.append(place_labels(co_rows, vx0, vy0, vw, vh, fsize=fsize * scale_mul, pad=4.0 * scale_mul, reserved_boxes=reserved, min_dist=5.0 * scale_mul))
    parts.append('</g>')

    parts.append('</svg>')
    out_path = os.path.join(SVG_DIR, f"{site_id}.svg")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(parts))
    print(f"Rendered {out_path} ({os.path.getsize(out_path):,} bytes, {len(co_rows)} callouts)")
    return item_xy, (vx0, vy0, vw, vh, grid_cols, grid_rows)


# ---------------------------------------------------------------------------
# University Territory Envelopes (South Bank BU Scarlet vs North Bank MIT Teal)
# ---------------------------------------------------------------------------
BU_PRECINCT = [
    (-71.1246, 42.3549), (-71.1180, 42.3547), (-71.1145, 42.3532), (-71.1105, 42.3519),
    (-71.1060, 42.3515), (-71.1005, 42.3508), (-71.0955, 42.3509), (-71.0933, 42.3502),
    (-71.0935, 42.3489), (-71.0968, 42.3485), (-71.1005, 42.3478), (-71.1038, 42.3469),
    (-71.1078, 42.3470), (-71.1104, 42.3481), (-71.1135, 42.3492), (-71.1188, 42.3501),
    (-71.1228, 42.3516), (-71.1246, 42.3535), (-71.1246, 42.3549),
]

MIT_PRECINCT = [
    (-71.1076, 42.3535), (-71.1040, 42.3539), (-71.0980, 42.3551), (-71.0915, 42.3574),
    (-71.0870, 42.3587), (-71.0830, 42.3600), (-71.0802, 42.3612), (-71.0810, 42.3632),
    (-71.0848, 42.3635), (-71.0890, 42.3652), (-71.0928, 42.3650), (-71.0952, 42.3636),
    (-71.0992, 42.3631), (-71.1028, 42.3604), (-71.1054, 42.3582), (-71.1075, 42.3562),
    (-71.1076, 42.3535),
]

BOS_PRECINCTS = [
    ("BU",  BU_PRECINCT,  0.048),
    ("MIT", MIT_PRECINCT, 0.048),
]

# ---------------------------------------------------------------------------
# Water Labels, Roads & Context Landmarks
# ---------------------------------------------------------------------------
WATER_LABELS_10000 = [
    (-71.0842, 42.3555, "CHARLES RIVER BASIN · 查尔斯河（100% 真实河宽未压缩）", -23, 18.5),
    (-71.1128, 42.3550, "CHARLES RIVER", 48, 17),
]
WATER_LABELS_BU = [
    (-71.1055, 42.3532, "CHARLES RIVER  ·  查尔斯河（100% 真实河宽）", -4, 19),
]
WATER_LABELS_MIT = [
    (-71.0865, 42.3562, "CHARLES RIVER BASIN  ·  查尔斯河", -22, 20),
]

BOS_ROADS_10000 = [
    (-71.1130, 42.3507, "Commonwealth Ave", -14, 17),
    (-71.1018, 42.3494, "Commonwealth Ave", -11, 17),
    (-71.1045, 42.3508, "Bay State Rd", -7, 14),
    (-71.1040, 42.3484, "Cummington Mall", -10, 14),
    (-71.0968, 42.3486, "Beacon St", -12, 15),
    (-71.1104, 42.3526, "BU Bridge", -75, 16),
    (-71.0910, 42.3543, "Harvard Bridge (Mass Ave)", -64, 17),
    (-71.0956, 42.3612, "Massachusetts Ave", 50, 17),
    (-71.0942, 42.3569, "Memorial Dr", -24, 16),
    (-71.0960, 42.3596, "Vassar St", -28, 16),
    (-71.0882, 42.3627, "Main St", 16, 16),
    (-71.0858, 42.3634, "Broadway", 20, 15),
    (-71.0882, 42.3607, "Ames St", 68, 14),
    (-71.0985, 42.3514, "Storrow Dr", -14, 15),
]

BOS_ROADS_6000 = [
    (-71.1135, 42.3507, "Commonwealth Ave", -14, 18),
    (-71.1032, 42.3495, "Commonwealth Ave", -10, 18),
    (-71.1045, 42.3509, "Bay State Rd", -6, 15),
    (-71.1042, 42.3484, "Cummington Mall", -10, 15),
    (-71.1104, 42.3526, "BU Bridge", -75, 17),
    (-71.0910, 42.3543, "Harvard Bridge (Mass Ave)", -64, 18),
    (-71.0954, 42.3611, "Massachusetts Ave", 50, 18),
    (-71.0942, 42.3569, "Memorial Dr", -24, 17),
    (-71.0962, 42.3596, "Vassar St", -28, 17),
    (-71.0882, 42.3627, "Main St", 16, 17),
    (-71.0862, 42.3634, "Broadway", 20, 16),
    (-71.0881, 42.3606, "Ames St", 68, 15),
    (-71.0980, 42.3587, "Albany St", -28, 15),
    (-71.0868, 42.3596, "Amherst St", -22, 15),
    (-71.0998, 42.3515, "Storrow Dr", -14, 15),
]

BOS_LANDMARKS_10000 = [
    (-71.0954, 42.3489, "Kenmore Sq (Green Line)", 16),
    (-71.0861, 42.3625, "Kendall/MIT (Red Line)", 16),
    (-71.0918, 42.3583, "Killian Court", 16),
    (-71.0993, 42.3574, "Briggs Field", 16),
    (-71.1190, 42.3535, "Nickerson Field", 16),
    (-71.1066, 42.3514, "BU Beach", 15),
    (-71.0868, 42.3522, "Back Bay / Esplanade", 16),
]

BOS_LANDMARKS_BU = [
    (-71.1190, 42.3535, "Nickerson Field", 17),
    (-71.1066, 42.3514, "BU Beach", 17),
    (-71.1055, 42.3500, "Marsh Plaza", 16),
    (-71.1104, 42.3538, "BU Bridge North", 16),
]

BOS_LANDMARKS_MIT = [
    (-71.0861, 42.3625, "Kendall/MIT (Red Line)", 17),
    (-71.0918, 42.3583, "Killian Court", 18),
    (-71.0947, 42.3579, "Kresge Oval", 16),
    (-71.0992, 42.3574, "Briggs Field", 18),
    (-71.0968, 42.3578, "Steinbrenner Track", 16),
    (-71.0890, 42.3600, "McDermott Court", 15),
]

# ---------------------------------------------------------------------------
# 1. Main Panel Callouts (1:10,000 Combined BU + MIT — ~52 Strategic Labels)
# Carefully aimed into open Charles River, North Cambridge & South Back Bay/Brookline whitespace!
# ---------------------------------------------------------------------------
CALLOUTS_BOS_10000 = [
    # --- BU West Campus Sports & Student Village (North into river/Allston & South into Brookline!) ---
    ("B58", "Track & Tennis 田径网球馆", (-60, -145)),
    ("B59", "Case 体育馆 / 冰球馆", (15, -185)),
    ("B44", "StuVi2 26层学生村塔", (15, -135)),
    ("B46", "West Campus 三栋宿舍", (-90, 210)),
    ("B56", "Agganis 万人竞技馆", (-110, 285)),
    ("B57", "FitRec 旗舰体育中心", (-35, 330)),
    ("B45", "StuVi1 18层学生村", (45, -155)),
    ("B08", "CFA 美术与 CGS 通识", (-15, 290)),
    ("B18", "808 Comm Ave 教学展厅", (20, 240)),
    ("B63", "Booth 现代演艺剧场", (15, 195)),
    # --- BU Central Academic Spine & South Campus (North into Charles River & South below Comm Ave!) ---
    ("B61", "DeWolfe 赛艇馆(北岸)", (-40, -155)),
    ("B42", "GSU 学生活动中心", (-35, -110)),
    ("B62", "Mugar 中央图书馆", (10, -165)),
    ("B04", "法学院 17层塔与雷石东", (35, -210)),
    ("B02", "CAS 文理学院主楼", (50, -155)),
    ("B01", "CDS 计算与数据积木塔", (90, -120)),
    ("B53", "南校区棕石宿舍群", (-60, 145)),
    ("B27", "Photonics 光子学中心", (-5, 240)),
    ("B43", "Warren 三塔新生宿舍", (55, 275)),
    ("B06", "ENG 工程学院总部", (120, 235)),
    ("B26", "Kilachand 综合生命科研", (155, 190)),
    ("B05", "Metcalf 科学中心", (175, 250)),
    # --- BU East / Questrom / Kenmore (East into Back Bay & North toward river!) ---
    ("B03", "Questrom 商学院 / 1 Silber", (150, -105)),
    ("B47", "Yawkey 学生服务/餐厅", (190, -50)),
    ("B48", "Myles Standish 公寓", (215, 10)),
    ("B55", "BU 肯莫尔旗舰书店", (210, 80)),
    # --- MIT West Campus Dorms & Athletics (South over river / West margin / North Cambridgeport!) ---
    ("T46", "W98 校友总会", (-165, -20)),
    ("T65", "W87/88 研究生汇点", (-175, -95)),
    ("T63", "Simmons 海绵宿舍", (-185, -155)),
    ("T66", "NW35/86 西北研究生社区", (-225, -195)),
    ("T32", "NW16-21 核聚变中心", (-175, -265)),
    ("T62", "Next / New / MacGregor 滨河宿舍", (-5, 175)),
    ("T57", "Baker 蛇形宿舍 (阿尔托)", (30, 175)),
    ("T69", "W31-35 西区体育群 (Z中心)", (-120, -295)),
    ("T53", "Stratton 学生活动中心", (10, 225)),
    ("T75", "Kresge 礼堂与教堂", (65, 195)),
    ("T21", "W41 大都会设计工坊", (-75, -340)),
    # --- MIT Main Group, Research Core & Kendall Square (North margin, East margin, South river!) ---
    ("T01", "主楼群 (1-10 无限长廊/大圆顶)", (85, 215)),
    ("T73", "Hayden 中央图书馆 (14)", (150, 240)),
    ("T25", "MIT.nano 纳米科研 (12)", (-15, -330)),
    ("T11", "苏世民计算学院 (45)", (25, -280)),
    ("T24", "Stata 人工智能中心 (32)", (55, -225)),
    ("T26", "脑与认知科学中心 (46)", (-20, -225)),
    ("T34", "Ragon 免疫研究所 (N20)", (-70, -205)),
    ("T35", "Tech Sq 科技广场科研群", (-60, -140)),
    ("T78", "Draper 航天实验室(合作)", (145, -75)),
    ("T76", "Broad 基因组所(合作)", (185, -120)),
    ("T27", "Koch 综合癌症所 (76)", (220, -170)),
    ("T12", "Green 21层地球科学塔", (195, 195)),
    ("T28", "Media Lab 媒体实验室", (240, 145)),
    ("T74", "MIT 博物馆新馆 (E28)", (225, -95)),
    ("T67", "Site 4 28层研究生塔", (230, -30)),
    ("T44", "One Broadway (E70)", (220, 30)),
    ("T18", "Sloan 斯隆管理学院 (E62)", (225, 95)),
]

# ---------------------------------------------------------------------------
# 2. BU Core 1.67x Enlargement Callouts (1:6,000, lon0=-71.1085, lat0=42.3506)
# ---------------------------------------------------------------------------
CALLOUTS_BU_6000 = [
    # West Sports & Student Village
    ("B56", "B56 Agganis 竞技馆", (-25, -195)),
    ("B44", "B44 StuVi2 26层塔", (60, -145)),
    ("B57", "B57 FitRec 体育中心", (-35, 185)),
    ("B45", "B45 StuVi1 18层塔", (95, -145)),
    ("B33", "B33 后勤与住宿管理", (130, -110)),
    ("B14", "B14 酒店管理学院", (-25, 150)),
    ("B21", "B21 CELOP 语言中心", (10, 195)),
    ("B31", "B31 881 综合服务中心", (85, -115)),
    ("B09", "B09 CGS 通识学院", (115, -80)),
    ("B08", "B08 CFA 美术学院", (-5, 155)),
    ("B37", "B37 830/888 行政办公", (30, 185)),
    ("B63", "B63 Booth 演艺剧场", (-15, 185)),
    ("B18", "B18 808 Comm Ave 教学", (35, 145)),
    # BU Bridge & Central Spine
    ("B61", "B61 DeWolfe 赛艇馆", (15, -115)),
    ("B17", "B17 BU 附属高中", (-15, -155)),
    ("B42", "B42 GSU 学生活动中心", (15, -155)),
    ("B62", "B62 Mugar 中央图书馆", (35, -195)),
    ("B04", "B04 法学院 17层塔/雷石东", (55, -155)),
    ("B12", "B12 神学院与都会学院", (45, -115)),
    ("B65", "B65 Marsh 纪念礼拜堂", (85, -165)),
    ("B02", "B02 CAS 文理学院主楼", (95, -125)),
    ("B13", "B13 社会工作学院", (105, -200)),
    ("B64", "B64 Tsai 演艺中心", (125, -165)),
    ("B15", "B15 Stone 科学楼", (145, -135)),
    ("B01", "B01 CDS 计算数据积木塔", (155, -180)),
    ("B32", "B32 Leventhal 招生中心", (160, -145)),
    ("B10", "B10 Sargent 健康康复", (175, -115)),
    ("B11", "B11 Wheelock 教育学院", (180, -85)),
    ("B49", "B49 The Towers 双塔宿舍", (165, -195)),
    ("B03", "B03 Questrom 商学院", (145, -125)),
    # South of Comm Ave (Cummington Mall + South Campus)
    ("B40", "B40 托育中心", (-95, 115)),
    ("B16", "B16 EPIC 工程制造中心", (-65, 155)),
    ("B23", "B23 圣玛丽街15号工程", (-45, 200)),
    ("B27", "B27 Photonics 光子学", (-25, 235)),
    ("B19", "B19 卡明顿工科组团", (-10, 185)),
    ("B30", "B30 111 计算科研楼", (15, 225)),
    ("B43", "B43 Warren 三塔宿舍", (55, 250)),
    ("B53", "B53 南校区棕石公寓群", (-25, 130)),
    ("B06", "B06 ENG 工程学院总部", (45, 190)),
    ("B07", "B07 COM 传播学院", (75, 165)),
    ("B26", "B26 Kilachand 综合生命", (95, 135)),
    ("B28", "B28 LSE 生命科学科研", (110, 195)),
    ("B29", "B29 PRB 物理生物研究", (130, 160)),
    ("B05", "B05 Metcalf 科学中心", (125, 215)),
    ("B22", "B22 Morse 大礼堂", (140, 125)),
]

# ---------------------------------------------------------------------------
# 3. MIT Main Campus & Kendall 1.67x Enlargement Callouts (1:6,000, lon0=-71.0916, lat0=42.3596)
# ---------------------------------------------------------------------------
CALLOUTS_MIT_6000 = [
    # West Campus Dorms & Sports
    ("T63", "T63 Simmons 海绵宿舍", (-10, -145)),
    ("T61", "T61 New House 宿舍", (25, 85)),
    ("T60", "T60 MacGregor 高塔", (35, 115)),
    ("T59", "T59 Burton-Conner", (55, 140)),
    ("T57", "T57 Baker 蛇形宿舍", (55, 140)),
    ("T56", "T56 McCormick 女生宿舍", (70, 175)),
    ("T55", "T55 Maseeh 最大宿舍", (95, 145)),
    ("T70", "T70 Carr 室内网球", (25, 115)),
    ("T58", "T58 New Vassar 宿舍", (-45, -140)),
    ("T69", "T69 W31-35 西区体育群", (-35, -180)),
    ("T20", "T20 Linde 音乐新楼", (65, 115)),
    ("T75", "T75 Kresge 礼堂与教堂", (95, 105)),
    ("T53", "T53 Stratton 学生中心", (125, 130)),
    ("T21", "T21 W41 大都会工坊", (-50, -145)),
    # Northwest Research & Grad Housing
    ("T66", "T66 NW35/86 研究生社区", (-15, -165)),
    ("T32", "T32 NW16-21 核聚变群", (-20, -210)),
    ("T31", "T31 Bitter 强磁场实验室", (-15, -175)),
    ("T33", "T33 核反应堆实验室", (-10, -155)),
    ("T38", "T38 D-Lab 与麻省大道北", (-45, -105)),
    ("T41", "T41 The Engine 孵化器", (-15, -135)),
    # Central Main Group, Infinite Corridor & Vassar St AI Core
    ("T09", "T09 航空航天楼群 (31-35)", (-65, -160)),
    ("T01", "T01 主楼群 (1-10 大圆顶)", (65, 165)),
    ("T72", "T72 赛艇与帆船亭", (95, 115)),
    ("T73", "T73 Hayden 中央图书馆", (115, 145)),
    ("T25", "T25 MIT.nano 纳米科研", (-25, -215)),
    ("T10", "T10 EECS 电子计算机", (-5, -180)),
    ("T11", "T11 苏世民计算学院 (45)", (-10, -145)),
    ("T24", "T24 Stata AI 中心 (32)", (40, -150)),
    ("T26", "T26 脑与认知科学 (46)", (15, -145)),
    ("T34", "T34 Ragon 免疫所 (N20)", (-5, -130)),
    ("T35", "T35 Tech Sq 科技广场", (-40, -90)),
    ("T78", "T78 Draper 航天(合作)", (80, -45)),
    ("T76", "T76 Broad 基因组(合作)", (115, -80)),
    ("T77", "T77 Whitehead(合作)", (115, -45)),
    ("T27", "T27 Koch 癌症所 (76)", (145, -125)),
    # East Middle & Kendall Square Sloan Cluster
    ("T06", "T06 Dreyfus 化学 (18)", (95, 145)),
    ("T12", "T12 Green 21层地学塔", (115, 185)),
    ("T13", "T13 Landau 化工 (66)", (130, 145)),
    ("T14", "T14 Koch 生物楼 (68)", (145, -90)),
    ("T54", "T54 Walker 纪念大厅", (145, 130)),
    ("T68", "T68 东校区宿舍 (62/64)", (155, 95)),
    ("T28", "T28 Media Lab 媒体实验室", (165, 135)),
    ("T42", "T42 MIT 医疗中心 (E23)", (165, 65)),
    ("T74", "T74 MIT 博物馆 (E28)", (155, -80)),
    ("T67", "T67 Site 4 28层塔 (E37)", (165, -40)),
    ("T43", "T43 迎新与招生中心 (E38)", (150, -100)),
    ("T44", "T44 One Broadway (E70)", (125, -90)),
    ("T15", "T15 Tang 管理教育 (E51)", (145, 140)),
    ("T16", "T16 张忠谋经济楼 (E52)", (135, 105)),
    ("T18", "T18 Sloan 斯隆商院 (E62)", (115, 70)),
    ("T19", "T19 E66 斯隆高管教育", (60, 115)),
]

# Render all 3 vector SVGs!
xy_bos, meta_bos = render_bos_svg(
    "svg_bos_10000", BOS_ITEMS, -71.1022, 42.3563, 3860, 2100, 10000,
    "ABCDEFGHIJ", "123456", BOS_PRECINCTS, CALLOUTS_BOS_10000,
    BOS_ROADS_10000, BOS_LANDMARKS_10000, WATER_LABELS_10000,
    fsize=18.2, show_school_badge=True
)

render_bos_svg(
    "svg_bu_6000", BOS_ITEMS, -71.1088, 42.3506, 1650, 1230, 6000,
    "ABCDEF", "1234", BOS_PRECINCTS, CALLOUTS_BU_6000,
    BOS_ROADS_6000, BOS_LANDMARKS_BU, WATER_LABELS_BU,
    fsize=19.2, show_school_badge=False
)

render_bos_svg(
    "svg_mit_6000", BOS_ITEMS, -71.0916, 42.3596, 1650, 1230, 6000,
    "ABCDEF", "1234", BOS_PRECINCTS, CALLOUTS_MIT_6000,
    BOS_ROADS_6000, BOS_LANDMARKS_MIT, WATER_LABELS_MIT,
    fsize=19.2, show_school_badge=False
)

# ---------------------------------------------------------------------------
# Assign exact main-panel grid cell codes (A1..J6) back into three_schools_data.json
# ---------------------------------------------------------------------------
vx0, vy0, vw, vh, cols, rows = meta_bos
cw, ch = vw / len(cols), vh / len(rows)
for it in BOS_ITEMS:
    if it["id"] in xy_bos:
        x, y = xy_bos[it["id"]]
        ci = max(0, min(len(cols) - 1, int((x - vx0) / cw)))
        ri = max(0, min(len(rows) - 1, int((y - vy0) / ch)))
        it["cell"] = f"{cols[ci]}{rows[ri]}"

with open(os.path.join(BASE, "three_schools_data.json"), "w", encoding="utf-8") as f:
    json.dump(DATA, f, ensure_ascii=False, indent=1)
print("Updated three_schools_data.json with exact main-panel grid cells (A1..J6).")

# ---------------------------------------------------------------------------
# Export 1:1 Meter-Scale Silhouette Overlays for Interactive Web Atlas
# ---------------------------------------------------------------------------
def write_overlay(fname, items, lon0, lat0):
    kx, ky = wgs84_ll(lat0)
    parts = []
    for it in items:
        if it.get("partner"): continue
        scol = SCHOOL_COLORS[it["school"]]
        ds = []
        for oid in it["osm_ids"]:
            g = BOS_GEOMS[oid]
            for r in g["outers"] + g["inners"]:
                xy = [((p[0] - lon0) * kx, (lat0 - p[1]) * ky) for p in r]
                d = ring_to_d(xy, True, 0.8)
                if d: ds.append(d)
        if ds:
            parts.append(f'<path d="{"".join(ds)}" fill="{scol}" stroke="#FFFFFF" stroke-width="1.0"/>')
    open(os.path.join(SVG_DIR, fname), "w").write("\n".join(parts))
    print(f"Saved overlay {fname} ({len(parts)} items)")

write_overlay("ov_BOS_paths.txt", BOS_ITEMS, -71.1022, 42.3563)
write_overlay("ov_BU_paths.txt", BU_ITEMS, -71.1085, 42.3506)
write_overlay("ov_MIT_paths.txt", MIT_ITEMS, -71.0935, 42.3594)
print("ALL BOSTON SVGS RENDERED SUCCESSFULLY.")
