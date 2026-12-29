#!/usr/bin/env python3
"""Render archival-grade vector SVGs for Pittsburgh Oakland-Squirrel Hill Cluster (Pitt + CMU):
1. svg_pgh_8000.svg  : Combined Pitt + CMU Cluster — 2,840 x 1,920 m, strict 1:8,000 (355 x 240 mm)
2. svg_pitt_4000.svg : University of Pittsburgh Core 2x Detail — 1,120 x 840 m, strict 1:4,000 (280 x 210 mm)
3. svg_cmu_4000.svg  : Carnegie Mellon University Main Campus 2x Detail — 1,120 x 840 m, strict 1:4,000 (280 x 210 mm)
4. ov_PGH_paths.txt, ov_PITT_paths.txt, ov_CMU_paths.txt : Exact 1:1 meter-scale silhouettes for interactive drag-overlay vs Manchester.

Matches the exact visual language, paper ground (#F4F1EA), 7-category functional palette, road casing,
and interactive data-id attributes of Manchester's verbatim svg_uom_solo.svg!
"""
import json
import math
import os
import xml.etree.ElementTree as ET
from html import escape

BASE = "/Users/zhangqiyue/Desktop/room/pittsburgh_manchester_work"
RAW = os.path.join(BASE, "raw")
SVG_DIR = os.path.join(BASE, "svgs")
os.makedirs(SVG_DIR, exist_ok=True)

DATA = json.load(open(os.path.join(BASE, "three_schools_data.json"), encoding="utf-8"))
ALL_ITEMS = DATA["items"]
PGH_GEOMS = DATA["pgh_geoms"]

PGH_ITEMS = [x for x in ALL_ITEMS if x["cluster"] == "PGH"]
PITT_ITEMS = [x for x in ALL_ITEMS if x["school"] == "PITT"]
CMU_ITEMS = [x for x in ALL_ITEMS if x["school"] == "CMU"]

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
    "PITT": "#003594",
    "CMU":  "#C41230",
}

SCHOOL_BADGE = {
    "PITT": "Pitt",
    "CMU":  "CMU",
}

AXIS_ROADS = {
    "Fifth Avenue", "Forbes Avenue", "Bigelow Boulevard", "Boulevard of the Allies",
    "Centre Avenue", "Morewood Avenue", "South Craig Street", "North Craig Street",
    "South Bellefield Avenue", "North Bellefield Avenue", "Bates Street",
    "Schenley Drive", "Panther Hollow Road", "Beeler Street",
}

BIG_ROADS = {
    "O'Hara Street", "Terrace Street", "Allequippa Street", "De Soto Street",
    "Lothrop Street", "South Bouquet Street", "North Bouquet Street",
    "Darragh Street", "University Drive", "Sutherland Drive", "Parkman Avenue",
    "Frew Street", "Tech Street", "Margaret Morrison Street", "Boundary Street",
    "Hamerschlag Drive", "South Dithridge Street", "North Dithridge Street",
    "Bayard Street", "Ellsworth Avenue", "South Neville Street", "North Neville Street",
    "Atwood Street", "Meyran Avenue", "Oakland Avenue", "Halket Street",
    "Thackeray Street", "University Place", "Roberto Clemente Drive", "Schenley Bridge",
    "Robinson Street", "Robinson Street Extension",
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

def stitch_ways(way_node_lists):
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
    return rings

def est_text_w(text, fs):
    w = 0.0
    for ch in text:
        if ord(ch) > 127: w += fs * 1.02
        elif ch in "ilIj1.,:;!'|· ": w += fs * 0.36
        elif ch in "mwMW@%": w += fs * 0.85
        elif ch.isupper(): w += fs * 0.68
        else: w += fs * 0.54
    return w

def parse_base_osm(osm_path):
    print(f"Parsing base cartography from {os.path.basename(osm_path)}...")
    nodes, ways, rels = {}, {}, []
    for ev, el in ET.iterparse(osm_path, events=("end",)):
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
            mems = [(c.attrib["type"], c.attrib["ref"], c.attrib.get("role", "")) for c in el if c.tag == "member"]
            tags = {c.attrib["k"]: c.attrib["v"] for c in el if c.tag == "tag"}
            if tags or mems:
                rels.append((el.attrib["id"], mems, tags))
            el.clear()

    base = {"park": [], "water": [], "bld": [], "civic": [], "axis": [], "bigroad": [], "road": [], "drive": [], "path": [], "rail": [], "pitch": []}
    used_rel_blds = set()

    # Iconic civic anchor institutions between Pitt & CMU (subtle warm-stone highlight!)
    CIVIC_IDS = {"w154257481", "w31899525", "w31899524", "w154257484", "w154945608", "r2785563", "r18260908", "w104431158"}

    for rid, mems, tags in rels:
        is_water = tags.get("natural") == "water" or tags.get("water") in ("river", "lake", "pond") or tags.get("waterway") == "riverbank"
        is_park = tags.get("leisure") in ("park", "garden", "common", "recreation_ground", "playground", "golf_course") or tags.get("landuse") in ("grass", "recreation_ground", "village_green", "meadow", "forest") or tags.get("natural") == "wood"
        is_bld = "building" in tags
        if not (is_water or is_park or is_bld):
            continue
        ow = [ways[ref][0] for tp, ref, role in mems if tp == "way" and role in ("outer", "") and ref in ways]
        iw = [ways[ref][0] for tp, ref, role in mems if tp == "way" and role == "inner" and ref in ways]
        outers = [[nodes[n] for n in r if n in nodes] for r in stitch_ways(ow)]
        inners = [[nodes[n] for n in r if n in nodes] for r in stitch_ways(iw)]
        outers = [r for r in outers if len(r) >= 4]
        inners = [r for r in inners if len(r) >= 4]
        if not outers:
            continue
        oid = f"r{rid}"
        if is_water:
            base["water"].append((outers, inners, oid))
        elif is_park:
            base["park"].append((outers, inners, oid))
        elif is_bld:
            for tp, ref, role in mems:
                if tp == "way" and role in ("outer", ""): used_rel_blds.add(ref)
            if oid in CIVIC_IDS:
                base["civic"].append((outers, inners, oid))
            else:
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
        elif closed and (tags.get("leisure") in ("park", "garden", "common", "recreation_ground", "playground", "golf_course") or tags.get("landuse") in ("grass", "recreation_ground", "village_green", "meadow", "cemetery", "forest") or tags.get("natural") == "wood"):
            base["park"].append(([pts], [], oid))
        elif closed and "building" in tags and wid not in used_rel_blds:
            if oid in CIVIC_IDS:
                base["civic"].append(([pts], [], oid))
            else:
                base["bld"].append(([pts], [], oid))
        elif hw and not tags.get("tunnel"):
            if hw in ("footway", "path", "steps", "cycleway"):
                base["path"].append((pts, nam))
            elif hw in ("trunk", "primary", "primary_link", "trunk_link", "motorway", "motorway_link") or nam in AXIS_ROADS:
                base["axis"].append((pts, nam))
            elif hw in ("secondary", "secondary_link", "tertiary", "tertiary_link") or nam in BIG_ROADS:
                base["bigroad"].append((pts, nam))
            elif hw in ("residential", "unclassified", "living_street", "pedestrian"):
                base["road"].append((pts, nam))
            elif hw in ("service",):
                base["drive"].append((pts, nam))
        elif tags.get("railway") in ("rail", "light_rail") and not tags.get("tunnel"):
            base["rail"].append((pts, nam))

    print("  Feature counts:", {k: len(v) for k, v in base.items()})
    return base

BASE_PGH = parse_base_osm(os.path.join(RAW, "pittsburgh_oakland_cmu.osm"))

# ---------------------------------------------------------------------------
# Clean Label Placement Engine (Zero-Overlap White-Backed Pills + School Badge)
# ---------------------------------------------------------------------------
def place_labels(callouts, vx0, vy0, vw, vh, fsize=21.0, pad=4.0, reserved_boxes=None, min_dist=5.0):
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
                (pref[0] * 1.28, pref[1] - th * 1.1),
                (pref[0] * 1.28, pref[1] + th * 1.1),
                (pref[0], pref[1] - th * 2.25),
                (pref[0], pref[1] + th * 2.25),
                (pref[0] - tw * 0.35, pref[1] - th * 1.4),
                (pref[0] + tw * 0.35, pref[1] + th * 1.4),
            ]
        else:
            d1 = 44.0 if vw <= 1200 else 64.0
            d2 = 82.0 if vw <= 1200 else 110.0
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
            for step in range(1, 24):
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
                f'stroke="#233744" stroke-width="{fmt(fsize*0.072)}" opacity="0.58"/>'
                f'<circle cx="{fmt(ax)}" cy="{fmt(ay)}" r="{fmt(fsize*0.15)}" fill="{cat_col}" stroke="#FAF8F2" stroke-width="{fmt(fsize*0.075)}"/>'
            )
        bg = "#FFFBF4" if style == "partner" else "#FDFCF8"
        bdr = "#A8A095" if style != "dev" else s_col
        dash = f' stroke-dasharray="{fmt(fsize*0.16)},{fmt(fsize*0.11)}"' if style in ("partner", "dev") else ""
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
# Master Pittsburgh Cluster SVG Renderer
# ---------------------------------------------------------------------------
def render_pgh_svg(
    site_id, items, lon0, lat0, vw, vh, scale_denom,
    grid_cols, grid_rows, precinct_polys, callouts_spec, road_labels,
    landmarks, fsize=21.0, show_school_badge=True
):
    kx, ky = wgs84_ll(lat0)
    def to_xy(lon, lat):
        return ((lon - lon0) * kx, (lat0 - lat) * ky)
    def ring_xy(r):
        return [to_xy(p[0], p[1]) for p in r]

    vx0, vy0 = -vw / 2.0, -vh / 2.0
    vbb = (vx0 - 45, vy0 - 45, vx0 + vw + 45, vy0 + vh + 45)
    scale_mul = scale_denom / 8000.0

    # Active OSM IDs + duplicate/superseded ways to suppress from grey bg
    active_oids = set()
    for it in items:
        for oid in it["osm_ids"]:
            active_oids.add(oid)
    suppress_bg = active_oids | {
        "w1539164759", "r19755654", "w1444791398", "w782256840", "w1569847706", "w729953566", "w27551364"
    }

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" class="campus-svg" data-site="{site_id}" '
        f'viewBox="{fmt(vx0)} {fmt(vy0)} {fmt(vw)} {fmt(vh)}" '
        f'stroke-linejoin="round" stroke-linecap="round" fill-rule="evenodd" '
        f'preserveAspectRatio="xMidYMid meet">'
    ]
    parts.append(f"""<defs>
  <pattern id="ht-partner-{site_id}" width="{fmt(10*scale_mul)}" height="{fmt(10*scale_mul)}" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
    <line x1="0" y1="0" x2="0" y2="{fmt(10*scale_mul)}" stroke="#FAF8F2" stroke-width="{fmt(2.5*scale_mul)}" opacity="0.78"/>
  </pattern>
  <pattern id="ht-dev-{site_id}" width="{fmt(9*scale_mul)}" height="{fmt(9*scale_mul)}" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)">
    <line x1="0" y1="0" x2="0" y2="{fmt(9*scale_mul)}" stroke="#FFFFFF" stroke-width="{fmt(2.0*scale_mul)}" opacity="0.65"/>
  </pattern>
</defs>""")

    # 1. Parchment ground
    parts.append(f'<rect x="{fmt(vx0-20)}" y="{fmt(vy0-20)}" width="{fmt(vw+40)}" height="{fmt(vh+40)}" fill="#F4F1EA"/>')

    # 2. Parks & Schenley Park / Campus Lawns (The Mall, The Cut, Cathedral Lawn)
    park_ds = []
    for outers, inners, _ in BASE_PGH["park"]:
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        ips = [ring_xy(r) for r in inners]
        d = "".join(ring_to_d(r, True, 1.0 * scale_mul) for r in ops + ips)
        if d: park_ds.append(d)
    if park_ds:
        parts.append(f'<path class="parks" fill="#C9DCBF" stroke="#B6CCA9" stroke-width="{fmt(0.9*scale_mul)}" d="' + "".join(park_ds) + '"/>')

    # 3. Subtle University Territory Halo Fills (BELOW roads & buildings)
    for stag, ll_ring, fill_op in precinct_polys:
        scol = SCHOOL_COLORS[stag]
        d = ring_to_d(ring_xy(ll_ring), True, 0.5)
        parts.append(f'<path class="precinct-fill" data-school="{stag}" d="{d}" fill="{scol}" fill-opacity="{fill_op}"/>')

    # 4. Water (Panther Hollow Lake / fountains)
    w_ds = []
    for outers, inners, _ in BASE_PGH["water"]:
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        ips = [ring_xy(r) for r in inners]
        d = "".join(ring_to_d(r, True, 1.2 * scale_mul) for r in ops + ips)
        if d: w_ds.append(d)
    if w_ds:
        parts.append(f'<path class="water" fill="#B3D1DC" stroke="#8FB7C7" stroke-width="{fmt(1.1*scale_mul)}" d="' + "".join(w_ds) + '"/>')

    # 5. Sports pitches (Gesling Stadium turf, CMU Soccer Field, Pitt Petersen Sports Complex baseball/soccer fields)
    p_ds = []
    for outers, inners, _ in BASE_PGH["pitch"]:
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        d = "".join(ring_to_d(r, True, 1.0 * scale_mul) for r in ops)
        if d: p_ds.append(d)
    if p_ds:
        parts.append(f'<path fill="#A6C892" stroke="#6E9D53" stroke-width="{fmt(1.0*scale_mul)}" opacity="0.72" d="' + "".join(p_ds) + '"/>')

    # 6. Paths, Rail (Junction Hollow rail tracks!) & Roads
    path_ds = []
    for pts, _ in BASE_PGH["path"]:
        xy = ring_xy(pts)
        if not boxes_overlap(bbox_of(xy), vbb): continue
        d = ring_to_d(xy, False, 1.8 * scale_mul)
        if d: path_ds.append(d)
    if path_ds:
        parts.append(f'<path fill="none" stroke="#DDD8CD" stroke-width="{fmt(1.5*scale_mul)}" d="' + "".join(path_ds) + '"/>')

    rail_ds = []
    for pts, _ in BASE_PGH["rail"]:
        xy = ring_xy(pts)
        if not boxes_overlap(bbox_of(xy), vbb): continue
        d = ring_to_d(xy, False, 2.0 * scale_mul)
        if d: rail_ds.append(d)
    if rail_ds:
        all_r = "".join(rail_ds)
        parts.append(f'<path fill="none" stroke="#B7BCBF" stroke-width="{fmt(4.0*scale_mul)}" d="{all_r}"/>')
        parts.append(f'<path fill="none" stroke="#F6F5F1" stroke-width="{fmt(1.6*scale_mul)}" stroke-dasharray="{fmt(7*scale_mul)},{fmt(6*scale_mul)}" d="{all_r}"/>')

    for rk, sw_out, sw_in, c_out, c_in in [
        ("drive",   4.4,  2.9, "#D6D1C6", "#FCFBF8"),
        ("road",    7.4,  5.3, "#CBC7BC", "#FFFFFF"),
        ("bigroad", 11.2, 8.6, "#BDC2C2", "#FFFFFF"),
        ("axis",    14.6, 11.4, "#93AAB8", "#FFFFFF"),
    ]:
        rds = []
        for pts, _ in BASE_PGH[rk]:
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
    for outers, inners, oid in BASE_PGH["bld"]:
        if oid in suppress_bg: continue
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        ips = [ring_xy(r) for r in inners]
        d = "".join(ring_to_d(r, True, 1.1 * scale_mul) for r in ops + ips)
        if d: bg_ds.append(d)
    if bg_ds:
        parts.append(f'<path class="bg-blds" fill="#DCD8CE" stroke="#C4BFB3" stroke-width="{fmt(0.8*scale_mul)}" d="' + "".join(bg_ds) + '"/>')

    # 7b. Civic Anchor Institutions (Carnegie Museums & Library, Soldiers & Sailors, Phipps Conservatory)
    civ_ds = []
    for outers, inners, oid in BASE_PGH["civic"]:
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
            g = PGH_GEOMS[oid]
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
        parts.append(f'<path d="{d_full}" fill="{fill_c}" stroke="{stroke_c}" stroke-width="{fmt(1.45*scale_mul)}"/>')
        if it.get("partner"):
            if it["school"] == "CMU":
                parts.append(f'<path d="{d_full}" fill="url(#ht-dev-{site_id})" stroke="{stroke_c}" stroke-width="{fmt(1.4*scale_mul)}"/>')
            else:
                parts.append(f'<path d="{d_full}" fill="url(#ht-partner-{site_id})" stroke="{stroke_c}" stroke-width="{fmt(1.3*scale_mul)}"/>')
        parts.append('</g>')
    parts.append('</g>')

    # 9. University Precinct Dashed Borders ON TOP
    parts.append('<g class="precinct-borders" fill="none">')
    for stag, ll_ring, _ in precinct_polys:
        scol = SCHOOL_COLORS[stag]
        d = ring_to_d(ring_xy(ll_ring), True, 0.5)
        parts.append(f'<path d="{d}" stroke="#FFFFFF" stroke-width="{fmt(5.4*scale_mul)}" opacity="0.72"/>')
        parts.append(f'<path d="{d}" stroke="{scol}" stroke-width="{fmt(2.8*scale_mul)}" stroke-dasharray="{fmt(12*scale_mul)},{fmt(6*scale_mul)}"/>')
    parts.append('</g>')

    # 10. Crisp Coordinate Grid Lines
    nc, nr = len(grid_cols), len(grid_rows)
    cw, ch = vw / nc, vh / nr
    parts.append('<g class="map-grid">')
    for i in range(1, nc):
        gx = vx0 + i * cw
        parts.append(f'<line x1="{fmt(gx)}" y1="{fmt(vy0)}" x2="{fmt(gx)}" y2="{fmt(vy0+vh)}" stroke="#7D868C" stroke-width="{fmt(0.75*scale_mul)}" stroke-dasharray="{fmt(6*scale_mul)},{fmt(6*scale_mul)}" opacity="0.34"/>')
    for j in range(1, nr):
        gy = vy0 + j * ch
        parts.append(f'<line x1="{fmt(vx0)}" y1="{fmt(gy)}" x2="{fmt(vx0+vw)}" y2="{fmt(gy)}" stroke="#7D868C" stroke-width="{fmt(0.75*scale_mul)}" stroke-dasharray="{fmt(6*scale_mul)},{fmt(6*scale_mul)}" opacity="0.34"/>')
    parts.append('</g>')

    # 11. Road Names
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

    # 12. Civic & Neighborhood Context Landmarks (subtle diamond marker)
    reserved = []
    parts.append('<g class="context-landmarks" font-family="Avenir Next, PingFang SC, sans-serif">')
    for lon, lat, ltxt, lfs in landmarks:
        lx, ly = to_xy(lon, lat)
        if not (vx0 + 25 < lx < vx0 + vw - 25 and vy0 + 18 < ly < vy0 + vh - 18): continue
        fs_l = lfs * scale_mul
        lw = est_text_w(ltxt, fs_l) + fs_l * 1.15
        lh = fs_l * 1.35
        reserved.append((lx - lw/2, ly - lh/2, lx + lw/2, ly + lh/2))
        d_sz = fs_l * 0.24
        parts.append(
            f'<polygon points="{fmt(lx-lw/2+d_sz*1.6)},{fmt(ly-d_sz)} {fmt(lx-lw/2+d_sz*2.6)},{fmt(ly)} {fmt(lx-lw/2+d_sz*1.6)},{fmt(ly+d_sz)} {fmt(lx-lw/2+d_sz*0.6)},{fmt(ly)}" fill="#7B7366"/>'
            f'<text x="{fmt(lx-lw/2+d_sz*3.4)}" y="{fmt(ly+fs_l*0.33)}" font-size="{fmt(fs_l)}" font-weight="600" '
            f'fill="#5C564C" stroke="#F4F1EA" stroke-width="{fmt(fs_l*0.26)}" paint-order="stroke">{escape(ltxt)}</text>'
        )
    parts.append('</g>')

    # 13. Smart Zero-Overlap Callout Labels
    by_id = {x["id"]: x for x in items}
    co_rows = []
    for bid, lbl, pref in callouts_spec:
        if bid not in item_xy: continue
        it = by_id[bid]
        ax, ay = item_xy[bid]
        if not (vx0 + 8 < ax < vx0 + vw - 8 and vy0 + 8 < ay < vy0 + vh - 8): continue
        cat_col = CAT_COLORS[it["cat"]][0]
        style = "dev" if (it.get("partner") and it["school"] == "CMU") else ("partner" if it.get("partner") else "own")
        skey = it["school"] if show_school_badge else ""
        co_rows.append((ax, ay, skey, lbl, cat_col, pref, style))

    parts.append('<g class="callout-labels" font-family="Avenir Next, PingFang SC, sans-serif">')
    parts.append(place_labels(co_rows, vx0, vy0, vw, vh, fsize=fsize * scale_mul, pad=4.2 * scale_mul, reserved_boxes=reserved, min_dist=5.0 * scale_mul))
    parts.append('</g>')

    # 14. Outer Grid Coordinates Band
    parts.append('</svg>')
    out_path = os.path.join(SVG_DIR, f"{site_id}.svg")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(parts))
    print(f"Rendered {out_path} ({os.path.getsize(out_path):,} bytes, {len(co_rows)} callouts)")
    return item_xy, (vx0, vy0, vw, vh, grid_cols, grid_rows)


# ---------------------------------------------------------------------------
# University Territory Envelopes (Visual Institutional Separation inside Cluster)
# ---------------------------------------------------------------------------
PITT_PRECINCT = [
    (-79.9678, 40.4488), (-79.9635, 40.4492), (-79.9585, 40.4480), (-79.9532, 40.4482),
    (-79.9502, 40.4472), (-79.9488, 40.4465), (-79.9488, 40.4443), (-79.9504, 40.4440),
    (-79.9503, 40.4410), (-79.9522, 40.4395), (-79.9538, 40.4384), (-79.9570, 40.4392),
    (-79.9600, 40.4378), (-79.9632, 40.4378), (-79.9642, 40.4408), (-79.9665, 40.4426),
    (-79.9682, 40.4442), (-79.9678, 40.4488),
]

CMU_PRECINCT = [
    (-79.9520, 40.4467), (-79.9510, 40.4482), (-79.9472, 40.4488), (-79.9445, 40.4488),
    (-79.9416, 40.4478), (-79.9403, 40.4462), (-79.9383, 40.4448), (-79.9370, 40.4426),
    (-79.9380, 40.4405), (-79.9410, 40.4401), (-79.9445, 40.4404), (-79.9478, 40.4409),
    (-79.9491, 40.4425), (-79.9491, 40.4445), (-79.9517, 40.4455), (-79.9520, 40.4467),
]

PGH_PRECINCTS = [
    ("PITT", PITT_PRECINCT, 0.050),
    ("CMU",  CMU_PRECINCT,  0.055),
]

# ---------------------------------------------------------------------------
# Roads & Context Landmarks
# ---------------------------------------------------------------------------
PGH_ROADS = [
    (-79.9588, 40.4413, "Fifth Avenue", -30, 19),
    (-79.9482, 40.4468, "Fifth Avenue", -10, 19),
    (-79.9555, 40.4416, "Forbes Avenue", -28, 19),
    (-79.9438, 40.4444, "Forbes Avenue", 14, 19),
    (-79.9548, 40.4457, "Bigelow Blvd", -38, 17),
    (-79.9648, 40.4430, "Allequippa St", -38, 16),
    (-79.9574, 40.4444, "O'Hara St", -32, 15),
    (-79.9509, 40.4449, "S. Bellefield Ave", 76, 15),
    (-79.9486, 40.4454, "S. Craig St", 82, 16),
    (-79.9428, 40.4460, "Morewood Ave", 82, 16),
    (-79.9448, 40.4411, "Frew St", 15, 15),
    (-79.9394, 40.4419, "Margaret Morrison St", -28, 15),
    (-79.9476, 40.4425, "Junction Hollow / Boundary St", -58, 15),
    (-79.9502, 40.4418, "Schenley Dr", 22, 15),
    (-79.9532, 40.4368, "Boulevard of the Allies", -22, 17),
]

PGH_LANDMARKS_8000 = [
    (-79.9500, 40.4430, "Carnegie Museums & Library", 18),
    (-79.9478, 40.4384, "Phipps Conservatory", 18),
    (-79.9442, 40.4375, "Schenley Park", 20),
    (-79.9562, 40.4453, "Soldiers & Sailors Hall", 17),
    (-79.9522, 40.4423, "Schenley Plaza", 16),
    (-79.9448, 40.4420, "The Mall", 16),
    (-79.9428, 40.4429, "The Cut", 16),
    (-79.9403, 40.4431, "Gesling Stadium", 16),
    (-79.9614, 40.4472, "VA Medical Center", 17),
    (-79.9457, 40.4467, "Central Catholic HS", 16),
    (-79.9635, 40.4374, "Carlow Univ.", 17),
]

PGH_LANDMARKS_4000 = [
    (-79.9500, 40.4430, "Carnegie Museums & Library", 19),
    (-79.9562, 40.4452, "Soldiers & Sailors Hall", 18),
    (-79.9523, 40.4424, "Schenley Plaza", 17),
    (-79.9449, 40.4419, "The Mall", 19),
    (-79.9429, 40.4428, "The Cut", 19),
    (-79.9404, 40.4432, "Gesling Stadium", 18),
    (-79.9457, 40.4467, "Central Catholic HS", 17),
    (-79.9498, 40.4474, "St. Paul Cathedral", 17),
]

# ---------------------------------------------------------------------------
# 1. Main Panel Callouts (1:8,000 Combined Pitt + CMU Cluster — Clean, Zero-Overlap!)
# ---------------------------------------------------------------------------
CALLOUTS_PGH_8000 = [
    # --- Pitt Upper Campus / Sports (West & North margins) ---
    ("P71", "Pitt Sports Dome 气膜馆", (-110, -110)),
    ("P69", "Cost 室内运动中心", (-185, -45)),
    ("P68", "Trees Hall 综合体育馆", (-225, 20)),
    ("P70", "Fitzgerald 体育馆", (-225, 85)),
    ("P65", "Petersen 体育活动中心", (-225, 165)),
    ("P66", "Victory Heights 竞技馆", (-80, -195)),
    ("P55", "Sutherland 宿舍", (-10, -220)),
    ("P16", "Falk 实验学校", (10, -155)),
    # --- Pitt Medical & UPMC (South-West open zone) ---
    ("P28", "Salk 口腔/药学院", (-210, 225)),
    ("P19", "Starzl 生物医学双塔", (-230, 315)),
    ("P27", "Scaife 医学院", (-130, 350)),
    ("P76", "UPMC 长老会医院(合作)", (-200, 270)),
    ("P77", "UPMC 蒙特菲奥里(合作)", (-140, 295)),
    ("P31", "SHRS 健康康复新楼", (-150, 225)),
    ("P20", "BST3 生物医学3塔", (-55, 360)),
    ("P29", "Public Health 公卫学院", (20, -275)),
    # --- Pitt Mid & Lower Core (North & South open spaces!) ---
    ("P08", "Chevron 化学中心", (-15, -145)),
    ("P67", "Rec & Wellness 体育中心", (-60, -210)),
    ("P03", "Benedum 工程学院", (-95, -245)),
    ("P10", "Langley/Clapp 生命科学", (15, -135)),
    ("P34", "Alumni Hall 校友大厅", (-40, -185)),
    ("P01", "Cathedral of Learning", (80, -170)),
    ("P47", "William Pitt Union", (-25, -235)),
    ("P51", "Litchfield 三塔宿舍", (-75, 290)),
    ("P06", "Sennott Square", (-15, 290)),
    ("P54", "Bouquet Gardens 公寓", (5, 235)),
    ("P02", "Posvar Hall 社科大楼", (60, 275)),
    ("P72", "Hillman 主图书馆", (105, 315)),
    ("P07", "Mervis 商学院", (135, 225)),
    ("P73", "Frick 美术馆", (145, 165)),
    # --- CMU West / Fifth & Craig Corridor (North margin!) ---
    ("C16", "Mellon Institute 梅隆所", (-35, -155)),
    ("C17", "SEI 软件工程研究所", (10, -210)),
    ("C43", "Fifth & Clyde 公寓", (-15, -135)),
    ("C59", "RKM 科学大楼(在建)", (-50, -225)),
    ("C21", "TCS 前沿计算楼", (-10, -265)),
    ("C01", "Tepper 泰珀商学院", (25, -200)),
    ("C39", "Morewood 宿舍群", (95, -180)),
    ("C41", "Mudge 庄园宿舍", (115, -125)),
    # --- CMU Core Academic & Research (South into Schenley Park & East!) ---
    ("C18", "Gates-Hillman 计算机", (120, -215)),
    ("C19", "Newell-Simon 机器人", (-105, 220)),
    ("C05", "Wean Hall 韦恩楼", (-40, 265)),
    ("C22", "Scott 纳米工程楼", (-120, 175)),
    ("C12", "新 Scaife 机械工程", (-110, 130)),
    ("C04", "Porter & Baker 主楼", (5, 200)),
    ("C02", "Doherty 理工主楼", (70, 240)),
    ("C58", "Hunt 中央图书馆", (80, 165)),
    ("C08", "CFA 美术学院", (165, 210)),
    ("C57", "Purnell 表演艺术中心", (195, -195)),
    ("C37", "Cohon 大学中心", (225, -145)),
    ("C55", "Highmark 体育健康中心", (215, 165)),
    ("C38", "Forbes Beeler 公寓", (210, -75)),
    ("C53", "东区宿舍与莫里森公寓", (205, 55)),
]

# ---------------------------------------------------------------------------
# 2. Pitt Core 2x Enlargement Callouts (1:4,000)
# ---------------------------------------------------------------------------
CALLOUTS_PITT_4000 = [
    # West / Upper / Medical
    ("P65", "P65 Petersen 体育中心", (-95, -125)),
    ("P66", "P66 Victory Heights 竞技馆", (-25, -155)),
    ("P70", "P70 Fitzgerald 馆", (-115, 25)),
    ("P55", "P55 Sutherland 宿舍", (-45, -110)),
    ("P56", "P56 Panther 宿舍", (35, -135)),
    ("P57", "P57 Irvis 宿舍", (95, -125)),
    ("P28", "P28 Salk 口腔/药学", (-120, 95)),
    ("P19", "P19 Starzl BST 1/2", (-145, 165)),
    ("P27", "P27 Scaife 医学院", (-130, 125)),
    ("P76", "P76 UPMC 长老会(合作)", (-155, 205)),
    ("P77", "P77 UPMC 蒙特菲奥里(合作)", (-130, 125)),
    ("P78", "P78 西部精神医院(合作)", (-85, -175)),
    ("P30", "P30 Victoria 护理", (-125, 185)),
    ("P20", "P20 BST3 科研3塔", (-95, 165)),
    ("P29", "P29 Public Health 公卫", (-55, 195)),
    ("P58", "P58 Lothrop 宿舍", (-50, 235)),
    # Mid Campus Science & Engineering
    ("P08", "P08 Chevron 化学", (-40, -105)),
    ("P14", "P14 Eberly 大楼", (-95, -95)),
    ("P67", "P67 Rec & Wellness", (-5, -170)),
    ("P03", "P03 Benedum 工程", (-10, -210)),
    ("P13", "P13 Old Eng/Thaw", (55, -125)),
    ("P23", "P23 Allen 物理科研", (90, -150)),
    ("P35", "P35 Thackeray 教务", (95, -95)),
    ("P49", "P49 University Club", (110, -55)),
    ("P53", "P53 Nordenberg 宿舍", (110, -15)),
    # North Oakland Science
    ("P21", "P21 Crawford 科研", (-65, -70)),
    ("P10", "P10 Langley 生命科学", (5, -95)),
    ("P09", "P09 Clapp 生物楼", (75, -75)),
    ("P34", "P34 Alumni 校友大厅", (-55, -105)),
    ("P59", "P59 Ruskin 公寓", (95, -55)),
    ("P17", "P17 Music 音乐楼", (125, -15)),
    ("P15", "P15 Bellefield 楼", (125, 25)),
    # Lower Campus Monumental Axis & South Oakland
    ("P01", "P01 学习大教堂 (CL)", (115, -35)),
    ("P75", "P75 Heinz 礼拜堂", (135, -75)),
    ("P74", "P74 Stephen Foster 剧院", (145, 5)),
    ("P47", "P47 William Pitt Union", (105, -105)),
    ("P52", "P52 Schenley Quad 宿舍", (-50, 175)),
    ("P51", "P51 Litchfield 三塔", (-85, 195)),
    ("P04", "P04 David Lawrence", (15, 215)),
    ("P05", "P05 Barco 法学院", (-25, 215)),
    ("P06", "P06 Sennott Square", (-55, 175)),
    ("P32", "P32 Forbes Tower", (-95, 110)),
    ("P60", "P60 Forbes 宿舍", (-125, 75)),
    ("P54", "P54 Bouquet Gardens", (-20, 105)),
    ("P72", "P72 Hillman 图书馆", (115, 55)),
    ("P02", "P02 Posvar 社科楼", (95, 105)),
    ("P07", "P07 Mervis 商学院", (125, 75)),
    ("P73", "P73 Frick 美术馆", (105, 125)),
]

# ---------------------------------------------------------------------------
# 3. CMU Main Campus 2x Enlargement Callouts (1:4,000)
# ---------------------------------------------------------------------------
CALLOUTS_CMU_4000 = [
    # West / Fifth & Craig Corridor
    ("C16", "C16 Mellon Inst 梅隆所", (45, -75)),
    ("C17", "C17 SEI 软件工程所", (5, -100)),
    ("C24", "C24 Rand 科研楼", (65, -120)),
    ("C42", "C42 Fairfax 公寓", (105, -95)),
    ("C29", "C29 300 S Craig 警务", (-110, -25)),
    ("C14", "C14 INI 信息网络所", (-110, 15)),
    ("C30", "C30 311 S Craig", (-115, 55)),
    ("C25", "C25 4615 Forbes 孵化", (-115, 95)),
    ("C59", "C59 RKM 科学楼(建)", (-105, 135)),
    ("C21", "C21 TCS 计算科研", (-65, -125)),
    # North Fifth & Morewood Residential + Tepper
    ("C43", "C43 Fifth & Clyde", (-35, -60)),
    ("C48", "C48 Residence on 5th", (45, -95)),
    ("C34", "C34 WQED 媒体楼", (15, -95)),
    ("C01", "C01 Tepper 泰珀商院", (5, -145)),
    ("C41", "C41 Mudge 宿舍", (55, -75)),
    ("C47", "C47 Stever 宿舍", (105, -45)),
    ("C39", "C39 Morewood 宿舍群", (115, -5)),
    ("C40", "C40 Greek Quad 社区", (135, -55)),
    ("C38", "C38 Forbes Beeler 公寓", (110, -75)),
    ("C36", "C36 东校区停车枢纽", (135, -35)),
    # West Ravine Engineering & CS Core
    ("C20", "C20 CIC 协同创新", (-130, 25)),
    ("C06", "C06 Hamburg 海因茨", (-115, -95)),
    ("C19", "C19 Newell-Simon 机器人", (-145, 70)),
    ("C28", "C28 FMS 设施中心", (-155, 110)),
    ("C22", "C22 Scott 纳米工程", (-145, 145)),
    ("C23", "C23 Roberts 工程楼", (-150, 180)),
    ("C07", "C07 Hamerschlag 工科", (-140, 215)),
    ("C12", "C12 新 Scaife 机械", (-115, 165)),
    ("C13", "C13 ANSYS 仿真楼", (-95, 200)),
    ("C05", "C05 Wean 韦恩主楼", (-10, -140)),
    ("C18", "C18 Gates-Hillman CS", (5, -165)),
    # Central Mall & Cut
    ("C27", "C27 Cyert 信息楼", (15, -110)),
    ("C26", "C26 Warner 行政主楼", (65, -115)),
    ("C57", "C57 Purnell 表演中心", (85, -80)),
    ("C02", "C02 Doherty 理工主楼", (10, 165)),
    ("C04", "C04 Porter 工科主楼", (-55, 145)),
    ("C03", "C03 Baker 人文主楼", (15, 125)),
    ("C58", "C58 Hunt 中央图书馆", (-10, 80)),
    ("C08", "C08 CFA 美术学院", (50, 125)),
    ("C11", "C11 Hall of the Arts", (75, 95)),
    ("C10", "C10 Posner 教学楼", (110, 75)),
    ("C09", "C09 Margaret Morrison", (115, 30)),
    # East Student Life & Athletics
    ("C37", "C37 Cohon 大学中心", (115, -80)),
    ("C55", "C55 Highmark 体育中心", (95, 65)),
    ("C44", "C44 Resnik 宿舍", (120, 15)),
    ("C45", "C45 Donner 宿舍", (125, 50)),
    ("C51", "C51 Boss/McGill 宿舍", (125, 95)),
    ("C53", "C53 东端公寓与住宅", (105, -20)),
]

# Render all 3 vector SVGs!
xy_pgh, meta_pgh = render_pgh_svg(
    "svg_pgh_8000", PGH_ITEMS, -79.9522, 40.4434, 2840, 1920, 8000,
    "ABCDEFGH", "123456", PGH_PRECINCTS, CALLOUTS_PGH_8000, PGH_ROADS, PGH_LANDMARKS_8000,
    fsize=20.0, show_school_badge=True
)

render_pgh_svg(
    "svg_pitt_4000", PGH_ITEMS, -79.9574, 40.4432, 1100, 820, 4000,
    "ABCDEF", "1234", PGH_PRECINCTS, CALLOUTS_PITT_4000, PGH_ROADS, PGH_LANDMARKS_4000,
    fsize=20.0, show_school_badge=False
)

render_pgh_svg(
    "svg_cmu_4000", PGH_ITEMS, -79.9452, 40.4440, 1100, 820, 4000,
    "ABCDEF", "1234", PGH_PRECINCTS, CALLOUTS_CMU_4000, PGH_ROADS, PGH_LANDMARKS_4000,
    fsize=20.0, show_school_badge=False
)

# ---------------------------------------------------------------------------
# Assign exact main-panel grid cell codes (A1..H6) back into three_schools_data.json
# ---------------------------------------------------------------------------
vx0, vy0, vw, vh, cols, rows = meta_pgh
cw, ch = vw / len(cols), vh / len(rows)
for it in PGH_ITEMS:
    if it["id"] in xy_pgh:
        x, y = xy_pgh[it["id"]]
        ci = max(0, min(len(cols) - 1, int((x - vx0) / cw)))
        ri = max(0, min(len(rows) - 1, int((y - vy0) / ch)))
        it["cell"] = f"{cols[ci]}{rows[ri]}"

with open(os.path.join(BASE, "three_schools_data.json"), "w", encoding="utf-8") as f:
    json.dump(DATA, f, ensure_ascii=False, indent=1)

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
            g = PGH_GEOMS[oid]
            for r in g["outers"] + g["inners"]:
                xy = [((p[0] - lon0) * kx, (lat0 - p[1]) * ky) for p in r]
                d = ring_to_d(xy, True, 0.8)
                if d: ds.append(d)
        if ds:
            parts.append(f'<path d="{"".join(ds)}" fill="{scol}" stroke="#FFFFFF" stroke-width="1.0"/>')
    open(os.path.join(SVG_DIR, fname), "w").write("\n".join(parts))
    print(f"Saved overlay {fname} ({len(parts)} items)")

write_overlay("ov_PGH_paths.txt", PGH_ITEMS, -79.9522, 40.4434)
write_overlay("ov_PITT_paths.txt", PITT_ITEMS, -79.9574, 40.4432)
write_overlay("ov_CMU_paths.txt", CMU_ITEMS, -79.9444, 40.4440)
print("ALL PITTSBURGH SVGS RENDERED SUCCESSFULLY.")
