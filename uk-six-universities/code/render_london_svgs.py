#!/usr/bin/env python3
"""Render archival-grade vector SVGs for:
1. svg_cluster1_8000.svg : Cluster 1 (Bloomsbury: UCL + SOAS + LSHTM) — 1600 x 1920 m, strict 1:8,000
2. svg_cluster2_8000.svg : Cluster 2 (Strand-Aldwych: LSE + KCL Strand) — 1160 x 1920 m, strict 1:8,000
3. svg_cluster1_4000.svg : Cluster 1 Core Enlarged Detail — 1080 x 820 m, strict 1:4,000 (2x zoom)
4. svg_cluster2_4000.svg : Cluster 2 Core Enlarged Detail — 1080 x 820 m, strict 1:4,000 (2x zoom)
5. ov_C1_paths.txt & ov_C2_paths.txt : Exact 1:1 meter-scale silhouettes for interactive drag-overlay vs Manchester.

Matches the exact visual language, paper ground (#F4F1EA), 7-category functional palette, road casing,
and interactive data-id attributes of Manchester's verbatim svg_uom_solo.svg!
"""
import json
import math
import os
import xml.etree.ElementTree as ET
from html import escape

BASE = "/Users/zhangqiyue/Desktop/room/london_manchester_work"
RAW = os.path.join(BASE, "raw")
SVG_DIR = os.path.join(BASE, "svgs")
os.makedirs(SVG_DIR, exist_ok=True)

DATA = json.load(open(os.path.join(BASE, "six_schools_data.json"), encoding="utf-8"))
ALL_ITEMS = DATA["items"]
LONDON_GEOMS = DATA["london_geoms"]
SCHOOL_META = DATA["school_meta"]

C1_ITEMS = [x for x in ALL_ITEMS if x["cluster"] == "C1"]
C2_ITEMS = [x for x in ALL_ITEMS if x["cluster"] == "C2"]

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
    "UCL":   "#500778",
    "SOAS":  "#B87314",
    "LSHTM": "#0D6E6E",
    "LSE":   "#C41E3A",
    "KCL":   "#1E4D8C",
}

AXIS_ROADS_C1 = {
    "Euston Road", "Gower Street", "Tottenham Court Road", "Woburn Place",
    "Southampton Row", "Guilford Street", "Torrington Place", "Bedford Way",
    "Malet Street", "Gordon Street", "New Oxford Street", "Great Russell Street",
    "Tavistock Place", "Russell Square", "Bloomsbury Way", "Gray's Inn Road",
    "Hampstead Road", "Pancras Road", "Judd Street", "Endsleigh Gardens",
}
AXIS_ROADS_C2 = {
    "Strand", "Aldwych", "Kingsway", "High Holborn", "Holborn", "Chancery Lane",
    "Fleet Street", "Victoria Embankment", "Waterloo Bridge", "Drury Lane",
    "Lincoln's Inn Fields", "Portugal Street", "Houghton Street", "Lancaster Place",
    "Stamford Street", "Waterloo Road", "Blackfriars Bridge", "New Oxford Street",
    "Shaftesbury Avenue", "Long Acre", "Surrey Street", "Carey Street",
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

def parse_base_osm(osm_path, axis_set):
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

    base = {"park": [], "water": [], "bld": [], "axis": [], "bigroad": [], "road": [], "drive": [], "path": [], "rail": [], "pitch": []}
    used_rel_blds = set()

    for rid, mems, tags in rels:
        is_water = tags.get("natural") == "water" or tags.get("water") == "river" or tags.get("waterway") == "riverbank"
        is_park = tags.get("leisure") in ("park", "garden", "common", "recreation_ground", "playground") or tags.get("landuse") in ("grass", "recreation_ground", "village_green", "meadow", "cemetery")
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
        if is_water:
            base["water"].append((outers, inners, f"r{rid}"))
        elif is_park:
            base["park"].append((outers, inners, f"r{rid}"))
        elif is_bld:
            for tp, ref, role in mems:
                if tp == "way" and role in ("outer", ""): used_rel_blds.add(ref)
            base["bld"].append((outers, inners, f"r{rid}"))

    for wid, (nds, tags) in ways.items():
        pts = [nodes[n] for n in nds if n in nodes]
        if len(pts) < 2: continue
        closed = (len(nds) >= 4 and nds[0] == nds[-1] and len(pts) >= 4)
        hw = tags.get("highway", "")
        nam = tags.get("name", "")
        if closed and (tags.get("natural") == "water" or tags.get("waterway") == "riverbank"):
            base["water"].append(([pts], [], f"w{wid}"))
        elif closed and tags.get("leisure") == "pitch":
            base["pitch"].append(([pts], [], f"w{wid}"))
        elif closed and (tags.get("leisure") in ("park", "garden", "common", "recreation_ground", "playground") or tags.get("landuse") in ("grass", "recreation_ground", "village_green", "meadow", "cemetery", "forest")):
            base["park"].append(([pts], [], f"w{wid}"))
        elif closed and "building" in tags and wid not in used_rel_blds:
            base["bld"].append(([pts], [], f"w{wid}"))
        elif hw and not tags.get("tunnel"):
            if hw in ("trunk", "primary", "primary_link", "trunk_link") or nam in axis_set:
                if hw in ("footway", "path", "steps", "cycleway", "pedestrian"):
                    base["path"].append((pts, nam))
                elif hw in ("trunk", "primary", "primary_link", "trunk_link"):
                    base["axis"].append((pts, nam))
                else:
                    base["bigroad"].append((pts, nam))
            elif hw in ("secondary", "secondary_link", "tertiary", "tertiary_link"):
                base["bigroad"].append((pts, nam))
            elif hw in ("residential", "unclassified", "living_street", "pedestrian"):
                base["road"].append((pts, nam))
            elif hw in ("service",):
                base["drive"].append((pts, nam))
            elif hw in ("footway", "path", "cycleway"):
                base["path"].append((pts, nam))
        elif tags.get("railway") in ("rail", "light_rail") and not tags.get("tunnel"):
            base["rail"].append((pts, nam))

    print("  Feature counts:", {k: len(v) for k, v in base.items()})
    return base

BASE_C1 = parse_base_osm(os.path.join(RAW, "bloomsbury.osm"), AXIS_ROADS_C1)
BASE_C2 = parse_base_osm(os.path.join(RAW, "strand.osm"), AXIS_ROADS_C2)

# ---------------------------------------------------------------------------
# Clean Label Placement Engine (Zero-Overlap White-Backed Pills + School Badge)
# ---------------------------------------------------------------------------
def place_labels(callouts, vx0, vy0, vw, vh, fsize=21.0, pad=4.0, reserved_boxes=None, min_dist=5.0):
    """callouts = [(ax, ay, school_tag, label_txt, cat_col, pref, style), ...]"""
    placed = list(reserved_boxes or [])
    out = []
    for ax, ay, stag, txt, cat_col, pref, style in callouts:
        s_col = SCHOOL_COLORS.get(stag, "#1C2A35")
        badge_w = (est_text_w(stag, fsize * 0.72) + fsize * 0.52) if stag else 0.0
        tw = est_text_w(txt, fsize) + badge_w + fsize * 1.40
        th = fsize * 1.50
        if isinstance(pref, tuple):
            cands = [
                pref,
                (pref[0] * 1.15, pref[1]),
                (pref[0], pref[1] - th * 1.2),
                (pref[0], pref[1] + th * 1.2),
                (pref[0] * 1.25, pref[1] - th * 1.1),
                (pref[0] * 1.25, pref[1] + th * 1.1),
                (pref[0], pref[1] - th * 2.3),
                (pref[0], pref[1] + th * 2.3),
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
            for step in range(1, 20):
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
                f'stroke="#233744" stroke-width="{fmt(fsize*0.07)}" opacity="0.58"/>'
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
        # Functional category dot
        out.append(f'<circle cx="{fmt(cur_x)}" cy="{fmt(ly)}" r="{fmt(fsize*0.14)}" fill="{cat_col}"/>')
        cur_x += fsize * 0.28
        # Crisp colored school mini-pill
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
# Master London Cluster SVG Renderer
# ---------------------------------------------------------------------------
def render_london_svg(
    site_id, base_data, items, lon0, lat0, vw, vh, scale_denom,
    grid_cols, grid_rows, precinct_polys, callouts_spec, road_labels,
    stations, landmarks, fsize=21.0
):
    kx, ky = wgs84_ll(lat0)
    def to_xy(lon, lat):
        return ((lon - lon0) * kx, (lat0 - lat) * ky)
    def ring_xy(r):
        return [to_xy(p[0], p[1]) for p in r]

    vx0, vy0 = -vw / 2.0, -vh / 2.0
    vbb = (vx0 - 45, vy0 - 45, vx0 + vw + 45, vy0 + vh + 45)
    scale_mul = scale_denom / 8000.0  # 1.0 at 1:8000, 0.5 at 1:4000!

    # Collect active OSM IDs (note: keep r23096607 Somerset House & r11948662 Senate House in bg so non-campus wings show grey!)
    active_oids = set()
    for it in items:
        for oid in it["osm_ids"]:
            if oid not in ("custom_shew",):
                active_oids.add(oid)
    # Also hide SOAS duplicate outer wrapper w875554592 and UCL outdated overlaps from grey bg
    suppress_bg = active_oids | {"w875554592", "w90016554", "w789265602", "w877709713", "w877709709", "w877702982", "w953962864", "w1073532207", "w749898376", "w533831574"}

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
    <line x1="0" y1="0" x2="0" y2="{fmt(9*scale_mul)}" stroke="#FFFFFF" stroke-width="{fmt(1.8*scale_mul)}" opacity="0.58"/>
  </pattern>
</defs>""")

    # 1. Parchment ground
    parts.append(f'<rect x="{fmt(vx0-20)}" y="{fmt(vy0-20)}" width="{fmt(vw+40)}" height="{fmt(vh+40)}" fill="#F4F1EA"/>')

    # 2. Parks & Georgian Square Gardens
    park_ds = []
    for outers, inners, _ in base_data["park"]:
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

    # 4. Water / River Thames
    w_ds = []
    for outers, inners, _ in base_data["water"]:
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        ips = [ring_xy(r) for r in inners]
        d = "".join(ring_to_d(r, True, 1.2 * scale_mul) for r in ops + ips)
        if d: w_ds.append(d)
    if w_ds:
        parts.append(f'<path class="water" fill="#B3D1DC" stroke="#8FB7C7" stroke-width="{fmt(1.1*scale_mul)}" d="' + "".join(w_ds) + '"/>')

    # 5. Sports pitches
    p_ds = []
    for outers, inners, _ in base_data["pitch"]:
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        d = "".join(ring_to_d(r, True, 1.0 * scale_mul) for r in ops)
        if d: p_ds.append(d)
    if p_ds:
        parts.append(f'<path fill="#A6C892" stroke="#6E9D53" stroke-width="{fmt(1.0*scale_mul)}" opacity="0.72" d="' + "".join(p_ds) + '"/>')

    # 6. Paths, Rail & Roads
    path_ds = []
    for pts, _ in base_data["path"]:
        xy = ring_xy(pts)
        if not boxes_overlap(bbox_of(xy), vbb): continue
        d = ring_to_d(xy, False, 1.8 * scale_mul)
        if d: path_ds.append(d)
    if path_ds:
        parts.append(f'<path fill="none" stroke="#DDD8CD" stroke-width="{fmt(1.6*scale_mul)}" d="' + "".join(path_ds) + '"/>')

    rail_ds = []
    for pts, _ in base_data["rail"]:
        xy = ring_xy(pts)
        if not boxes_overlap(bbox_of(xy), vbb): continue
        d = ring_to_d(xy, False, 2.0 * scale_mul)
        if d: rail_ds.append(d)
    if rail_ds:
        all_r = "".join(rail_ds)
        parts.append(f'<path fill="none" stroke="#B7BCBF" stroke-width="{fmt(4.2*scale_mul)}" d="{all_r}"/>')
        parts.append(f'<path fill="none" stroke="#F6F5F1" stroke-width="{fmt(1.7*scale_mul)}" stroke-dasharray="{fmt(7*scale_mul)},{fmt(6*scale_mul)}" d="{all_r}"/>')

    for rk, sw_out, sw_in, c_out, c_in in [
        ("drive",   4.6,  3.1, "#D6D1C6", "#FCFBF8"),
        ("road",    7.8,  5.6, "#CBC7BC", "#FFFFFF"),
        ("bigroad", 11.4, 8.8, "#BDC2C2", "#FFFFFF"),
        ("axis",    14.6, 11.4, "#93AAB8", "#FFFFFF"),
    ]:
        rds = []
        for pts, _ in base_data[rk]:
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
    for outers, inners, oid in base_data["bld"]:
        if oid in suppress_bg: continue
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        ips = [ring_xy(r) for r in inners]
        d = "".join(ring_to_d(r, True, 1.1 * scale_mul) for r in ops + ips)
        if d: bg_ds.append(d)
    if bg_ds:
        parts.append(f'<path class="bg-blds" fill="#DCD8CE" stroke="#C4BFB3" stroke-width="{fmt(0.8*scale_mul)}" d="' + "".join(bg_ds) + '"/>')

    # 8. Active Campus Buildings (7-Category Functional Color System!)
    parts.append('<g class="campus-bld">')
    item_xy = {}
    for it in items:
        bid = it["id"]
        fill_c, stroke_c, _ = CAT_COLORS[it["cat"]]
        ds = []
        all_xy = []
        for oid in it["osm_ids"]:
            g = LONDON_GEOMS[oid]
            for r in g["outers"] + g["inners"]:
                xy = ring_xy(r)
                all_xy.extend(xy)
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
            parts.append(f'<path d="{d_full}" fill="url(#ht-partner-{site_id})" stroke="{stroke_c}" stroke-width="{fmt(1.3*scale_mul)}"/>')
        elif bid in ("L07", "L08"):
            parts.append(f'<path d="{d_full}" fill="url(#ht-dev-{site_id})" stroke="{stroke_c}" stroke-width="{fmt(1.4*scale_mul)}"/>')
        parts.append('</g>')
    parts.append('</g>')

    # 9. University Precinct Dashed Borders ON TOP (clean institutional separation inside multi-school clusters!)
    parts.append('<g class="precinct-borders" fill="none">')
    for stag, ll_ring, _ in precinct_polys:
        scol = SCHOOL_COLORS[stag]
        d = ring_to_d(ring_xy(ll_ring), True, 0.5)
        parts.append(f'<path d="{d}" stroke="#FFFFFF" stroke-width="{fmt(5.4*scale_mul)}" opacity="0.72"/>')
        parts.append(f'<path d="{d}" stroke="{scol}" stroke-width="{fmt(2.8*scale_mul)}" stroke-dasharray="{fmt(12*scale_mul)},{fmt(6*scale_mul)}"/>')
    parts.append('</g>')

    # 10. Crisp Coordinate Grid Lines & Frame Labels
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

    # 11. Road Names (soft cartographic italics along roads)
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

    # 12. Tube / Rail Station Pills & Context Landmarks
    reserved = []
    parts.append('<g class="stations-landmarks" font-family="Avenir Next, PingFang SC, sans-serif">')
    for lon, lat, stxt in stations:
        sx, sy = to_xy(lon, lat)
        if not (vx0 + 25 < sx < vx0 + vw - 25 and vy0 + 20 < sy < vy0 + vh - 20): continue
        sfs = 17.5 * scale_mul
        sw = est_text_w(stxt, sfs) + sfs * 1.4
        sh = sfs * 1.48
        reserved.append((sx - sw/2, sy - sh/2, sx + sw/2, sy + sh/2))
        parts.append(
            f'<rect x="{fmt(sx-sw/2)}" y="{fmt(sy-sh/2)}" width="{fmt(sw)}" height="{fmt(sh)}" rx="{fmt(sh*0.42)}" fill="#263B4D" opacity="0.90"/>'
            f'<circle cx="{fmt(sx-sw/2+sfs*0.58)}" cy="{fmt(sy)}" r="{fmt(sfs*0.22)}" fill="none" stroke="#E05246" stroke-width="{fmt(sfs*0.13)}"/>'
            f'<line x1="{fmt(sx-sw/2+sfs*0.28)}" y1="{fmt(sy)}" x2="{fmt(sx-sw/2+sfs*0.88)}" y2="{fmt(sy)}" stroke="#6EB3E8" stroke-width="{fmt(sfs*0.11)}"/>'
            f'<text x="{fmt(sx-sw/2+sfs*1.05)}" y="{fmt(sy+sfs*0.33)}" font-size="{fmt(sfs)}" font-weight="600" fill="#FAF8F2">{escape(stxt)}</text>'
        )
    for lon, lat, ltxt, is_water_lbl in landmarks:
        lx, ly = to_xy(lon, lat)
        if not (vx0 + 25 < lx < vx0 + vw - 25 and vy0 + 20 < ly < vy0 + vh - 20): continue
        lfs = (22.0 if is_water_lbl else 18.0) * scale_mul
        if is_water_lbl:
            parts.append(
                f'<text x="{fmt(lx)}" y="{fmt(ly)}" text-anchor="middle" font-size="{fmt(lfs)}" font-weight="700" font-style="italic" '
                f'letter-spacing="{fmt(lfs*0.18)}" fill="#4A7791">{escape(ltxt)}</text>'
            )
        else:
            lw = est_text_w(ltxt, lfs) + lfs * 1.15
            lh = lfs * 1.38
            reserved.append((lx - lw/2, ly - lh/2, lx + lw/2, ly + lh/2))
            parts.append(
                f'<rect x="{fmt(lx-lw/2)}" y="{fmt(ly-lh/2)}" width="{fmt(lw)}" height="{fmt(lh)}" rx="{fmt(lfs*0.2)}" fill="#EFECE4" fill-opacity="0.88" stroke="#BCB5A8" stroke-width="{fmt(0.8*scale_mul)}"/>'
                f'<polygon points="{fmt(lx-lw/2+lfs*0.42)},{fmt(ly-lfs*0.18)} {fmt(lx-lw/2+lfs*0.60)},{fmt(ly)} {fmt(lx-lw/2+lfs*0.42)},{fmt(ly+lfs*0.18)} {fmt(lx-lw/2+lfs*0.24)},{fmt(ly)}" fill="#7A868E"/>'
                f'<text x="{fmt(lx-lw/2+lfs*0.78)}" y="{fmt(ly+lfs*0.32)}" font-size="{fmt(lfs)}" font-weight="600" fill="#52626D">{escape(ltxt)}</text>'
            )
    parts.append('</g>')

    # 13. Callout Building Labels (Zero Overlap!)
    resolved_callouts = []
    item_map = {x["id"]: x for x in items}
    for bid, short_lbl, pref in callouts_spec:
        if bid not in item_xy: continue
        it = item_map[bid]
        ax, ay = item_xy[bid]
        if bid == "K15":  # anchor K15 cleanly on Melbourne House (44-46 Aldwych) rather than midpoint to Drury Lane
            g_mel = LONDON_GEOMS["w386209468"]
            pts_m = [p for r in g_mel["outers"] for p in r[:-1]]
            ax, ay = to_xy(sum(p[0] for p in pts_m)/len(pts_m), sum(p[1] for p in pts_m)/len(pts_m))
        if not (vx0 + 8 < ax < vx0 + vw - 8 and vy0 + 8 < ay < vy0 + vh - 8): continue
        ccol = CAT_COLORS[it["cat"]][0]
        style = "partner" if it.get("partner") else ("dev" if bid in ("L07", "L08") else "norm")
        resolved_callouts.append((ax, ay, it["school"], short_lbl, ccol, pref, style))
    parts.append('<g class="callout-labels" font-family="Avenir Next, PingFang SC, sans-serif">')
    parts.append(place_labels(resolved_callouts, vx0, vy0, vw, vh, fsize=fsize * scale_mul, pad=3.5 * scale_mul, reserved_boxes=reserved, min_dist=5.0 * scale_mul))
    parts.append('</g>')

    # 14. Outer Crisp Frame Border
    parts.append(f'<rect x="{fmt(vx0)}" y="{fmt(vy0)}" width="{fmt(vw)}" height="{fmt(vh)}" fill="none" stroke="#8C857A" stroke-width="{fmt(1.8*scale_mul)}"/>')
    parts.append('</svg>')

    svg_str = "\n".join(parts)
    out_path = os.path.join(SVG_DIR, f"{site_id}.svg")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(svg_str)
    print(f"Saved {out_path} ({len(svg_str):,} bytes)")
    return item_xy, (vx0, vy0, vw, vh, grid_cols, grid_rows)

# ---------------------------------------------------------------------------
# Precinct Territory Polygons (clean block-hugging outlines per university)
# ---------------------------------------------------------------------------
C1_PRECINCTS = [
    ("UCL", [
        (-0.1409, 51.5269), (-0.1355, 51.5278), (-0.1312, 51.5273), (-0.1274, 51.5290),
        (-0.1257, 51.5289), (-0.1256, 51.5276), (-0.1286, 51.5266), (-0.1289, 51.5245),
        (-0.1268, 51.5236), (-0.1273, 51.5222), (-0.1289, 51.5224), (-0.1297, 51.5238),
        (-0.1303, 51.5238), (-0.1314, 51.5225), (-0.1338, 51.5223), (-0.1355, 51.5212),
        (-0.1394, 51.5191), (-0.1401, 51.5205), (-0.1389, 51.5231), (-0.1362, 51.5249),
        (-0.1409, 51.5261), (-0.1409, 51.5269),
    ], "0.045"),
    ("UCL", [  # UCL East Medical-Neuroscience-Pharmacy enclave (Brunswick Sq + Queen Sq + GOSH ICH + Zayed)
        (-0.1235, 51.5256), (-0.1214, 51.5256), (-0.1181, 51.5239), (-0.1182, 51.5227),
        (-0.1213, 51.5214), (-0.1234, 51.5216), (-0.1235, 51.5256),
    ], "0.045"),
    ("SOAS", [
        (-0.1300, 51.5229), (-0.1284, 51.5229), (-0.1273, 51.5225), (-0.1274, 51.5219),
        (-0.1281, 51.5215), (-0.1285, 51.5210), (-0.1299, 51.5210), (-0.1300, 51.5229),
    ], "0.080"),
    ("LSHTM", [  # Keppel Street HQ
        (-0.1312, 51.5215), (-0.1296, 51.5215), (-0.1296, 51.5204), (-0.1312, 51.5204), (-0.1312, 51.5215),
    ], "0.095"),
    ("LSHTM", [  # 15-17 Tavistock Place (TP1 + TP2)
        (-0.1270, 51.5261), (-0.1256, 51.5261), (-0.1256, 51.5253), (-0.1270, 51.5253), (-0.1270, 51.5261),
    ], "0.095"),
]

C2_PRECINCTS = [
    ("LSE", [
        (-0.1189, 51.5157), (-0.1174, 51.5154), (-0.1149, 51.5162), (-0.1142, 51.5155),
        (-0.1147, 51.5141), (-0.1145, 51.5131), (-0.1173, 51.5132), (-0.1182, 51.5142),
        (-0.1180, 51.5148), (-0.1190, 51.5153), (-0.1189, 51.5157),
    ], "0.065"),
    ("KCL", [  # Strand Historic + Somerset East + Bush House Aldwych Island
        (-0.1183, 51.5131), (-0.1160, 51.5133), (-0.1159, 51.5124), (-0.1154, 51.5123),
        (-0.1149, 51.5110), (-0.1162, 51.5105), (-0.1171, 51.5115), (-0.1182, 51.5122),
        (-0.1183, 51.5131),
    ], "0.065"),
    ("KCL", [  # Maughan Library Chancery Lane enclave
        (-0.1116, 51.5158), (-0.1093, 51.5158), (-0.1093, 51.5146), (-0.1116, 51.5146), (-0.1116, 51.5158),
    ], "0.065"),
]

# ---------------------------------------------------------------------------
# 1. Render Cluster 1 (1:8,000) — 1600 x 1920 m
# ---------------------------------------------------------------------------
C1_ROADS = [
    (-0.1325, 51.5268, "Euston Road (A501)", -20, 17.5),
    (-0.1338, 51.5231, "Gower Street", 63, 16.5),
    (-0.1355, 51.5220, "Tottenham Court Rd", 62, 16.5),
    (-0.1281, 51.5256, "Woburn Place", 62, 15.5),
    (-0.1235, 51.5200, "Southampton Row", 63, 15.5),
    (-0.1210, 51.5238, "Guilford Street", -18, 15.0),
    (-0.1292, 51.5172, "Great Russell St", -16, 15.0),
    (-0.1282, 51.5236, "Bedford Way", 63, 14.5),
    (-0.1304, 51.5218, "Malet Street", 63, 14.5),
]
C1_STATIONS = [
    (-0.1336, 51.5282, "Euston"),
    (-0.1358, 51.5259, "Euston Sq"),
    (-0.1384, 51.5247, "Warren St"),
    (-0.1347, 51.5205, "Goodge St"),
    (-0.1244, 51.5231, "Russell Sq"),
    (-0.1239, 51.5303, "King's Cross St Pancras"),
    (-0.1310, 51.5163, "Tottenham Ct Rd"),
]
C1_LANDMARKS = [
    (-0.1269, 51.5194, "British Museum", False),
    (-0.1287, 51.5207, "Senate House (UoL)", False),
    (-0.1304, 51.5220, "Birkbeck", False),
    (-0.1260, 51.5217, "Russell Square", False),
    (-0.1308, 51.5243, "Gordon Sq", False),
    (-0.1290, 51.5250, "Tavistock Sq", False),
    (-0.1200, 51.5247, "Coram's Fields", False),
    (-0.1299, 51.5190, "Bedford Sq", False),
    (-0.1225, 51.5218, "Queen Sq", False),
]

C1_CALLOUTS_8000 = [
    # West / Fitzrovia / Euston-W
    ("U58", "Prankerd 宿舍", (45, -135)),
    ("U54", "Schafer 宿舍", (55, -70)),
    ("U59", "UCLH 合作医院", (-155, -55)),
    ("U37", "Cruciform 医学院", (-225, 10)),
    ("U40", "Rockefeller 医学/牙科", (-215, 72)),
    ("U52", "Ramsay & Ian Baker", (-90, 82)),
    ("U23", "Sainsbury 神经中心", (-35, 148)),
    ("U56", "Astor College", (-25, 200)),
    ("U31", "Charles Bell 工程", (25, 215)),
    # North / Euston Rd / Bidborough
    ("U44", "Wilkins 主楼", (-175, -160)),
    ("U25", "Kathleen Lonsdale", (-120, -225)),
    ("U07", "The Bartlett 建筑", (-45, -280)),
    ("U14", "Bentham 法学院", (20, -235)),
    ("U47", "Bidborough 行政总部", (15, -125)),
    ("U55", "John Dodgson 宿舍", (105, -170)),
    # East / Brunswick / Queen Sq / GOSH (shifted cleanly inside right border)
    ("U38", "School of Pharmacy", (55, -135)),
    ("U24", "Zayed 罕见病中心", (-55, -90)),
    ("U39", "GOS 儿童健康所", (-5, 95)),
    ("U43", "Queen Sq 神经病学所", (35, 155)),
    # Core Bloomsbury — UCL + SOAS + LSHTM!
    ("U51", "Bloomsbury 健身/剧院", (85, -315)),
    ("U22", "Ingold 化学大楼", (155, -245)),
    ("U50", "UCL Student Centre", (195, -155)),
    ("U01", "IOE 教育学院 (20BW)", (195, 25)),
    ("U09", "Roberts 工程楼", (-225, 150)),
    ("U45", "1–19 Torrington Pl", (-170, 215)),
    ("H03", "Tavistock Pl 2 (2023)", (175, -120)),
    ("H02", "Tavistock Pl 1 (教学)", (175, -62)),
    ("S01", "SOAS 图书馆/Philips", (205, 95)),
    ("S02", "Paul Webley 教学翼", (195, 160)),
    ("S04", "Brunei 美术馆", (185, 218)),
    ("H01", "Keppel St 主楼 (HQ)", (-115, 255)),
    ("U49", "DMS Watson 科学馆", (-245, 255)),
]

# ---------------------------------------------------------------------------
# 2. Render Cluster 2 (1:8,000) — 1160 x 1920 m
# ---------------------------------------------------------------------------
C2_ROADS = [
    (-0.1190, 51.5110, "Strand", -30, 17.5),
    (-0.1165, 51.5133, "Aldwych", -12, 16.5),
    (-0.1186, 51.5149, "Kingsway", 68, 17.0),
    (-0.1165, 51.5180, "High Holborn", -16, 17.0),
    (-0.1117, 51.5162, "Chancery Lane", 76, 15.5),
    (-0.1095, 51.5136, "Fleet Street", -5, 16.0),
    (-0.1140, 51.5105, "Victoria Embankment", -24, 15.5),
    (-0.1167, 51.5086, "Waterloo Bridge", 61, 15.5),
    (-0.1204, 51.5142, "Drury Lane", 60, 14.5),
]
C2_STATIONS = [
    (-0.1199, 51.5174, "Holborn"),
    (-0.1141, 51.5111, "Temple"),
    (-0.1243, 51.5129, "Covent Garden"),
    (-0.1111, 51.5185, "Chancery Lane"),
]
C2_LANDMARKS = [
    (-0.1155, 51.5088, "RIVER THAMES", True),
    (-0.1165, 51.5162, "Lincoln's Inn Fields", False),
    (-0.1128, 51.5141, "Royal Courts of Justice", False),
    (-0.1177, 51.5109, "Somerset House (W/S/N)", False),
    (-0.1209, 51.5150, "Freemasons' Hall", False),
    (-0.1130, 51.5059, "KCL Waterloo (另计分校区)", False),
]

C2_CALLOUTS_8000 = [
    # LSE North / West / High Holborn
    ("L26", "High Holborn 公寓", (65, -95)),
    ("L27", "Grosvenor 公寓", (-55, -55)),
    ("L20", "5 Lincoln's Inn Flds", (-15, -135)),
    ("L06", "CKK 法学院楼", (-150, -145)),
    ("L03", "Marshall (含体育馆)", (-100, -210)),
    ("L08", "35L 全球中心 (在建)", (15, -235)),
    ("L04", "Sir Arthur Lewis 经济", (95, -185)),
    ("L01", "LSE 主图书馆 (LRB)", (155, -125)),
    # LSE Core / Aldwych
    ("L09", "Saw Swee Hock 学生中心", (-215, -35)),
    ("L02", "Old Building 老主楼", (-210, 22)),
    ("L07", "61 Aldwych (扩建)", (-205, 80)),
    ("L05", "Centre Building 中心楼", (185, -62)),
    ("L13", "Pankhurst 1号塔", (195, -8)),
    ("L10", "Clement House", (185, 48)),
    # KCL Strand & Maughan & Bush House & Virginia Woolf
    ("K01", "Maughan 主图书馆", (-55, -125)),
    ("K04", "Virginia Woolf 楼", (-205, -90)),
    ("K11", "Bush House NW (健身)", (-215, 140)),
    ("K03", "Bush House 主楼 (商院)", (-210, 198)),
    ("K07", "Bush House SW (Agora)", (-205, 255)),
    ("K05", "Somerset House 东翼", (-165, 320)),
    ("K08", "Bush House SE (KCLSU)", (185, 78)),
    ("K06", "Strand 教学大楼", (175, 168)),
    ("K02", "King's Building 创校主楼", (165, 226)),
    ("K12", "Macadam 学生楼", (165, 282)),
    ("K09", "滨河翼与地下中庭", (155, 340)),
]

# ---------------------------------------------------------------------------
# 3. Enlarged 1:4,000 Core Detail Callouts (2x Zoom — Zero overlap on buildings!)
# ---------------------------------------------------------------------------
C1_CALLOUTS_4000 = [
    ("U25", "U25 Kathleen Lonsdale", (-215, -145)),
    ("U02", "U02 North Wing/Slade", (-225, -92)),
    ("U44", "U44 Wilkins 主楼/主馆", (-245, -40)),
    ("U28", "U28 Physics 物理楼", (-90, -162)),
    ("U07", "U07 Bartlett 建筑", (10, -172)),
    ("U13", "U13 Drayton 经济", (65, -208)),
    ("U14", "U14 Bentham 法学院", (145, -198)),
    ("U53", "U53 Campbell 宿舍", (165, -142)),
    ("U22", "U22 Ingold 化学", (185, -110)),
    ("U11", "U11 SSEES 东欧院", (185, -62)),
    ("U15", "U15 考古学院", (195, -15)),
    ("U51", "U51 健身/剧院 (15GS)", (205, 30)),
    ("U50", "U50 Student Centre", (155, 72)),
    ("U17", "U17 Rubin 公共政策", (175, -18)),
    ("U10", "U10 26 Bedford Way", (225, -35)),
    ("U01", "U01 IOE 教育学院", (215, 42)),
    ("H03", "H03 LSHTM TP2 (2023)", (120, -198)),
    ("H02", "H02 LSHTM TP1 教学", (135, -145)),
    ("S07", "S07 SOAS 博士生院", (225, -80)),
    ("U59", "U59 UCLH 合作医院", (-175, -72)),
    ("U04", "U04 Chadwick 工程", (-255, 5)),
    ("U37", "U37 Cruciform 医学院", (-215, 42)),
    ("U41", "U41 医学科学楼", (-245, 82)),
    ("U40", "U40 Rockefeller", (-195, 118)),
    ("U49", "U49 DMS Watson 科学馆", (-235, 152)),
    ("U27", "U27 癌症研究所", (-195, 185)),
    ("U26", "U26 Darwin 生物", (-195, 222)),
    ("U30", "U30 Rayne 医学", (-195, 258)),
    ("U45", "U45 1–19 Torrington", (-130, 210)),
    ("U08", "U08 Malet Pl 工程", (-5, 175)),
    ("U09", "U09 Roberts 工程", (-35, 225)),
    ("U06", "U06 Foster Court", (105, 115)),
    ("U18", "U18 16–26 Gordon Sq", (125, 36)),
    ("S01", "S01 SOAS 图书馆/Philips", (205, 115)),
    ("S05", "S05 Faber (23–24 RS)", (215, 155)),
    ("S06", "S06 语言中心 (21–22 RS)", (215, 195)),
    ("S03", "S03 SOAS 老主楼", (110, 215)),
    ("S04", "S04 Brunei 美术馆", (185, 238)),
    ("S02", "S02 Paul Webley 翼", (105, 145)),
    ("H01", "H01 LSHTM Keppel 主楼", (-65, 265)),
]

C2_CALLOUTS_4000 = [
    # LSE North & West (clear left/top margins!)
    ("L20", "L20 5 LIF", (-105, -135)),
    ("L06", "L06 CKK 法学院", (-145, -108)),
    ("K04", "K04 Virginia Woolf", (-170, -68)),
    ("L17", "L17 Sardinia", (-175, -30)),
    ("L09", "L09 SAW 学生中心", (-175, 10)),
    ("L22", "L22 PEA 孔雀剧院", (-175, 48)),
    ("L19", "L19 20 Kingsway", (-175, 86)),
    ("L02", "L02 OLD 老主楼", (-185, 124)),
    ("L07", "L07 61A 奥德维奇(建)", (-190, 164)),
    ("L11", "L11 CON 康诺特", (-210, 202)),
    # LSE Top & East
    ("L03", "L03 MAR 马歇尔(体育)", (-60, -145)),
    ("L08", "L08 35L 全球中心(建)", (10, -172)),
    ("L04", "L04 SAL 经济研究", (105, -172)),
    ("L01", "L01 LRB 主图书馆", (155, -112)),
    ("L18", "L18 Cowdray", (160, -68)),
    ("L12", "L12 STC 圣克莱门特", (180, -32)),
    ("L05", "L05 CBG 中心大楼", (170, 5)),
    ("L13", "L13 PAN 1号塔", (185, 42)),
    ("L14", "L14 FAW 2号塔", (195, 80)),
    ("L15", "L15 PEL 3号塔", (200, 118)),
    ("L10", "L10 CLM 克莱门特", (185, 156)),
    # KCL Maughan + Bush House + Strand + Somerset East (West + East + Open River Thames!)
    ("K01", "K01 Maughan 主图书馆", (-35, -112)),
    ("K11", "K11 Bush NW (健身)", (-215, 145)),
    ("K03", "K03 Bush 主楼 (商院)", (-225, 195)),
    ("K07", "K07 Bush SW (Agora)", (-215, 248)),
    ("K05", "K05 Somerset 东翼 (法)", (-210, 295)),
    ("K10", "K10 Bush NE 政策研究", (210, 62)),
    ("K15", "K15 Melbourne 行政", (195, 102)),
    ("K08", "K08 Bush SE (KCLSU)", (200, 148)),
    ("K06", "K06 Strand 教学大楼", (215, 195)),
    ("K13", "K13 171 Strand 展馆", (220, 232)),
    ("K14", "K14 Norfolk/Chesham", (205, 270)),
    ("K12", "K12 Macadam 学生楼", (185, 305)),
    ("K02", "K02 King's 创校主楼", (-110, 340)),
    ("K09", "K09 滨河翼与地下中庭", (30, 345)),
]

xy_c1, meta_c1 = render_london_svg(
    "svg_cluster1_8000", BASE_C1, C1_ITEMS, -0.1292, 51.5238, 1600, 1920, 8000,
    "ABCDE", "123456", C1_PRECINCTS, C1_CALLOUTS_8000, C1_ROADS, C1_STATIONS, C1_LANDMARKS, fsize=21.0
)
xy_c2, meta_c2 = render_london_svg(
    "svg_cluster2_8000", BASE_C2, C2_ITEMS, -0.1168, 51.5138, 1160, 1920, 8000,
    "ABCD", "123456", C2_PRECINCTS, C2_CALLOUTS_8000, C2_ROADS, C2_STATIONS, C2_LANDMARKS, fsize=21.0
)

render_london_svg(
    "svg_cluster1_4000", BASE_C1, C1_ITEMS, -0.1312, 51.5234, 1080, 820, 4000,
    "ABCDE", "1234", C1_PRECINCTS, C1_CALLOUTS_4000, C1_ROADS, C1_STATIONS, C1_LANDMARKS, fsize=21.0
)
render_london_svg(
    "svg_cluster2_4000", BASE_C2, C2_ITEMS, -0.1149, 51.5130, 1080, 820, 4000,
    "ABCDE", "1234", C2_PRECINCTS, C2_CALLOUTS_4000, C2_ROADS, C2_STATIONS, C2_LANDMARKS, fsize=21.0
)

# ---------------------------------------------------------------------------
# 4. Compute exact Grid Cell codes for all London items & write back into six_schools_data.json
# ---------------------------------------------------------------------------
def assign_grid(xy_map, meta, items):
    vx0, vy0, vw, vh, cols, rows = meta
    cw, ch = vw / len(cols), vh / len(rows)
    for it in items:
        if it["id"] in xy_map:
            x, y = xy_map[it["id"]]
            ci = max(0, min(len(cols) - 1, int((x - vx0) / cw)))
            ri = max(0, min(len(rows) - 1, int((y - vy0) / ch)))
            it["cell"] = f"{cols[ci]}{rows[ri]}"

assign_grid(xy_c1, meta_c1, C1_ITEMS)
assign_grid(xy_c2, meta_c2, C2_ITEMS)

# Write updated grid cells back into six_schools_data.json
with open(os.path.join(BASE, "six_schools_data.json"), "w", encoding="utf-8") as f:
    json.dump(DATA, f, ensure_ascii=False, indent=1)

# ---------------------------------------------------------------------------
# 5. Export 1:1 Meter-Scale Silhouette Overlay Paths for Interactive Web Atlas
# ---------------------------------------------------------------------------
def write_overlay(fname, items, lon0, lat0):
    kx, ky = wgs84_ll(lat0)
    parts = []
    for it in items:
        if it.get("partner"): continue
        scol = SCHOOL_COLORS[it["school"]]
        ds = []
        for oid in it["osm_ids"]:
            g = LONDON_GEOMS[oid]
            for r in g["outers"] + g["inners"]:
                xy = [((p[0] - lon0) * kx, (lat0 - p[1]) * ky) for p in r]
                d = ring_to_d(xy, True, 0.8)
                if d: ds.append(d)
        if ds:
            parts.append(f'<path d="{"".join(ds)}" fill="{scol}" stroke="#FFFFFF" stroke-width="1.0"/>')
    open(os.path.join(SVG_DIR, fname), "w").write("\n".join(parts))
    print(f"Saved overlay {fname} ({len(parts)} items)")

write_overlay("ov_C1_paths.txt", C1_ITEMS, -0.1308, 51.5236)
write_overlay("ov_C2_paths.txt", C2_ITEMS, -0.1160, 51.5136)
print("ALL LONDON SVGS RENDERED SUCCESSFULLY.")
