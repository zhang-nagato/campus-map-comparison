#!/usr/bin/env python3
"""Render archival-grade vector SVGs for South Kensington / Albertopolis:
1. svg_sk_8000.svg        : Full Panorama (2,240 x 2,160 m, strict 1:8,000 -> 280 x 270 mm on A2)
2. svg_sk_north_3000.svg  : North Academic Core (825 x 600 m, strict 1:3,000 -> 275 x 200 mm, 2.67x zoom)
3. svg_sk_south_3000.svg  : South Museum Quarter & Imperial Edge (825 x 600 m, strict 1:3,000 -> 275 x 200 mm)
4. ov_SK_paths.txt & ov_CUL_paths.txt : Exact 1:1 meter-scale silhouettes for interactive drag overlay vs Manchester.

Clearly separates:
- University buildings (ICL, RCM, RCA): 7-category vibrant functional colors + dashed institutional borders + school badges
- Surrounding public museums & cultural landmarks (V&A, NHM, Science Museum, Royal Albert Hall, RGS, etc.):
  warm sandstone-taupe hatched fill (#DDD4C1 + diagonal architectural stone hatch) + bronze double border + [公共文博] diamond pills!
"""
import json
import math
import os
import xml.etree.ElementTree as ET
from html import escape

BASE = "/Users/zhangqiyue/Desktop/room/sk_manchester_work"
RAW = os.path.join(BASE, "raw")
SVG_DIR = os.path.join(BASE, "svgs")
os.makedirs(SVG_DIR, exist_ok=True)

DATA = json.load(open(os.path.join(BASE, "four_schools_data.json"), encoding="utf-8"))
ALL_ITEMS = DATA["items"]
SK_ITEMS = [x for x in ALL_ITEMS if x["cluster"] == "SK"]
CULTURAL = DATA["cultural"]
SK_GEOMS = DATA["sk_geoms"]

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
    "ICL": "#003E74",
    "RCM": "#8B1E3F",
    "RCA": "#C86D1F",
}

AXIS_ROADS = {
    "Kensington Road", "Kensington Gore", "Knightsbridge", "Cromwell Road",
    "Cromwell Gardens", "Brompton Road", "Old Brompton Road", "Fulham Road",
    "Exhibition Road", "Queen's Gate", "Gloucester Road", "Prince Consort Road",
    "Imperial College Road", "South Carriage Drive", "West Carriage Drive",
    "Kensington High Street", "Thurloe Place", "Pelham Street",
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

    base = {"park": [], "water": [], "bld": [], "axis": [], "bigroad": [], "road": [], "drive": [], "path": [], "rail": [], "pitch": []}
    used_rel_blds = set()

    for rid, mems, tags in rels:
        is_water = tags.get("natural") == "water" or tags.get("water") in ("river", "lake", "pond") or tags.get("waterway") == "riverbank"
        is_park = tags.get("leisure") in ("park", "garden", "common", "recreation_ground", "playground") or tags.get("landuse") in ("grass", "recreation_ground", "village_green", "meadow", "cemetery", "forest")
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
            if hw in ("trunk", "primary", "primary_link", "trunk_link") or nam in AXIS_ROADS:
                if hw in ("footway", "path", "steps", "cycleway", "pedestrian"):
                    base["path"].append((pts, nam))
                elif hw in ("trunk", "primary", "primary_link", "trunk_link") or nam in ("Kensington Road", "Kensington Gore", "Knightsbridge", "Cromwell Road", "Brompton Road", "Exhibition Road", "Queen's Gate"):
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

BASE_SK = parse_base_osm(os.path.join(RAW, "south_kensington.osm"))

# ---------------------------------------------------------------------------
# Unified Zero-Overlap Callout Placement Engine
# Supports BOTH University Pills (solid school badge + functional dot)
# AND Cultural Museum Pills (sandstone-ivory fill + bronze dashed border + [公共文博] diamond badge)
# ---------------------------------------------------------------------------
def place_labels(callouts, vx0, vy0, vw, vh, fsize=21.0, pad=3.8, reserved_boxes=None, min_dist=5.0):
    """callouts = [(ax, ay, mode, tag, txt, dot_col, pref), ...]
       mode in ('univ', 'cul_major', 'cul_minor')"""
    placed = list(reserved_boxes or [])
    out = []
    for ax, ay, mode, tag, txt, dot_col, pref in callouts:
        is_cul = mode.startswith("cul")
        fs = fsize * (1.06 if mode == "cul_major" else (0.90 if mode == "cul_minor" else 1.0))
        if is_cul:
            badge_txt = tag  # e.g. "公共博物馆" or "音乐厅" or "文化地标"
            badge_w = (est_text_w(badge_txt, fs * 0.66) + fs * 0.56) if badge_txt else 0.0
            tw = est_text_w(txt, fs) + badge_w + fs * 1.48
        else:
            badge_w = (est_text_w(tag, fs * 0.72) + fs * 0.52) if tag else 0.0
            tw = est_text_w(txt, fs) + badge_w + fs * 1.40
        th = fs * 1.54

        if isinstance(pref, tuple):
            cands = [
                pref,
                (pref[0] * 1.15, pref[1]),
                (pref[0], pref[1] - th * 1.25),
                (pref[0], pref[1] + th * 1.25),
                (pref[0] * 1.28, pref[1] - th * 1.15),
                (pref[0] * 1.28, pref[1] + th * 1.15),
                (pref[0], pref[1] - th * 2.4),
                (pref[0], pref[1] + th * 2.4),
            ]
        else:
            d1 = 36.0 if vw <= 900 else 60.0
            cands = [(0, 0), (0, -d1), (0, d1), (-d1, 0), (d1, 0)]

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
            for step in range(1, 28):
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
            if is_cul:
                out.append(
                    f'<line x1="{fmt(ax)}" y1="{fmt(ay)}" x2="{fmt(ex)}" y2="{fmt(ey)}" '
                    f'stroke="#6E5D46" stroke-width="{fmt(fs*0.075)}" stroke-dasharray="{fmt(fs*0.18)},{fmt(fs*0.12)}" opacity="0.72"/>'
                    f'<polygon points="{fmt(ax)},{fmt(ay-fs*0.20)} {fmt(ax+fs*0.20)},{fmt(ay)} {fmt(ax)},{fmt(ay+fs*0.20)} {fmt(ax-fs*0.20)},{fmt(ay)}" '
                    f'fill="#6E5D46" stroke="#FAF8F2" stroke-width="{fmt(fs*0.07)}"/>'
                )
            else:
                out.append(
                    f'<line x1="{fmt(ax)}" y1="{fmt(ay)}" x2="{fmt(ex)}" y2="{fmt(ey)}" '
                    f'stroke="#233744" stroke-width="{fmt(fs*0.07)}" opacity="0.58"/>'
                    f'<circle cx="{fmt(ax)}" cy="{fmt(ay)}" r="{fmt(fs*0.15)}" fill="{dot_col}" stroke="#FAF8F2" stroke-width="{fmt(fs*0.075)}"/>'
                )

        if is_cul:
            bg = "#F5EFE1" if mode == "cul_major" else "#F7F3E9"
            bdr = "#6E5D46" if mode == "cul_major" else "#9A8B74"
            sw = fs * (0.105 if mode == "cul_major" else 0.08)
            out.append(
                f'<rect x="{fmt(bx0)}" y="{fmt(by0)}" width="{fmt(tw)}" height="{fmt(th)}" rx="{fmt(fs*0.22)}" '
                f'fill="{bg}" fill-opacity="0.96" stroke="{bdr}" stroke-width="{fmt(sw)}" stroke-dasharray="{fmt(fs*0.24)},{fmt(fs*0.12)}"/>'
            )
            cur_x = bx0 + fs * 0.36
            # Bronze diamond marker
            dsz = fs * 0.17
            out.append(
                f'<polygon points="{fmt(cur_x)},{fmt(ly-dsz)} {fmt(cur_x+dsz)},{fmt(ly)} {fmt(cur_x)},{fmt(ly+dsz)} {fmt(cur_x-dsz)},{fmt(ly)}" fill="#6E5D46"/>'
            )
            cur_x += fs * 0.30
            if tag:
                bh = fs * 0.96
                out.append(
                    f'<rect x="{fmt(cur_x)}" y="{fmt(ly-bh/2)}" width="{fmt(badge_w)}" height="{fmt(bh)}" rx="{fmt(fs*0.15)}" fill="#6E5D46"/>'
                    f'<text x="{fmt(cur_x+badge_w/2)}" y="{fmt(ly+fs*0.24)}" text-anchor="middle" font-size="{fmt(fs*0.62)}" font-weight="700" fill="#FAF6EC">{escape(tag)}</text>'
                )
                cur_x += badge_w + fs * 0.24
            out.append(
                f'<text x="{fmt(cur_x)}" y="{fmt(ly+fs*0.33)}" font-size="{fmt(fs)}" font-weight="700" fill="#3B2E1E">{escape(txt)}</text>'
            )
        else:
            s_col = SCHOOL_COLORS.get(tag, "#1C2A35")
            out.append(
                f'<rect x="{fmt(bx0)}" y="{fmt(by0)}" width="{fmt(tw)}" height="{fmt(th)}" rx="{fmt(fs*0.22)}" '
                f'fill="#FDFCF8" fill-opacity="0.95" stroke="#A8A095" stroke-width="{fmt(fs*0.075)}"/>'
            )
            cur_x = bx0 + fs * 0.34
            out.append(f'<circle cx="{fmt(cur_x)}" cy="{fmt(ly)}" r="{fmt(fs*0.14)}" fill="{dot_col}"/>')
            cur_x += fs * 0.28
            if tag:
                bh = fs * 0.96
                out.append(
                    f'<rect x="{fmt(cur_x)}" y="{fmt(ly-bh/2)}" width="{fmt(badge_w)}" height="{fmt(bh)}" rx="{fmt(fs*0.16)}" fill="{s_col}"/>'
                    f'<text x="{fmt(cur_x+badge_w/2)}" y="{fmt(ly+fs*0.25)}" text-anchor="middle" font-size="{fmt(fs*0.66)}" font-weight="700" fill="#FFFFFF">{escape(tag)}</text>'
                )
                cur_x += badge_w + fs * 0.24
            out.append(
                f'<text x="{fmt(cur_x)}" y="{fmt(ly+fs*0.33)}" font-size="{fmt(fs)}" font-weight="600" fill="#182B38">{escape(txt)}</text>'
            )
    return "\n".join(out)

# ---------------------------------------------------------------------------
# Master South Kensington SVG Renderer
# ---------------------------------------------------------------------------
def render_sk_svg(
    site_id, lon0, lat0, vw, vh, scale_denom,
    grid_cols, grid_rows, precinct_polys,
    univ_callouts, cul_callouts, road_labels, stations, park_labels, fsize=21.0
):
    kx, ky = wgs84_ll(lat0)
    def to_xy(lon, lat): return ((lon - lon0) * kx, (lat0 - lat) * ky)
    def ring_xy(r): return [to_xy(p[0], p[1]) for p in r]

    vx0, vy0 = -vw / 2.0, -vh / 2.0
    vbb = (vx0 - 45, vy0 - 45, vx0 + vw + 45, vy0 + vh + 45)
    scale_mul = scale_denom / 8000.0  # 1.0 at 1:8000, 0.375 at 1:3000

    # Suppress active university + cultural OSM polygons from generic grey background
    suppress_bg = {"w110085228", "w851362862", "w24436429"}  # hide raw City&Guilds (replaced by custom_cagb+Business School) & museum courtyard overlap bits
    for it in SK_ITEMS:
        suppress_bg.update(it["osm_ids"])
    for cu in CULTURAL:
        suppress_bg.update(cu["osm_ids"])

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" class="campus-svg" data-site="{site_id}" '
        f'viewBox="{fmt(vx0)} {fmt(vy0)} {fmt(vw)} {fmt(vh)}" '
        f'stroke-linejoin="round" stroke-linecap="round" fill-rule="evenodd" '
        f'preserveAspectRatio="xMidYMid meet">'
    ]
    # Architectural stone hatch pattern for non-university Museums & Cultural Landmarks!
    hp = 9.0 * scale_mul
    parts.append(f"""<defs>
  <pattern id="ht-museum-{site_id}" width="{fmt(hp)}" height="{fmt(hp)}" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
    <rect width="{fmt(hp)}" height="{fmt(hp)}" fill="#DDD4C1"/>
    <line x1="0" y1="0" x2="0" y2="{fmt(hp)}" stroke="#9E8F78" stroke-width="{fmt(1.85*scale_mul)}" opacity="0.62"/>
  </pattern>
  <pattern id="ht-minorcul-{site_id}" width="{fmt(hp*1.15)}" height="{fmt(hp*1.15)}" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)">
    <rect width="{fmt(hp*1.15)}" height="{fmt(hp*1.15)}" fill="#E5DEC9"/>
    <line x1="0" y1="0" x2="0" y2="{fmt(hp*1.15)}" stroke="#A89A84" stroke-width="{fmt(1.4*scale_mul)}" opacity="0.52"/>
  </pattern>
</defs>""")

    # 1. Parchment Ground
    parts.append(f'<rect x="{fmt(vx0-20)}" y="{fmt(vy0-20)}" width="{fmt(vw+40)}" height="{fmt(vh+40)}" fill="#F4F1EA"/>')

    # 2. Parks & Gardens (Hyde Park, Kensington Gardens, Prince's Gardens, Museum lawns)
    park_ds = []
    for outers, inners, _ in BASE_SK["park"]:
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        ips = [ring_xy(r) for r in inners]
        d = "".join(ring_to_d(r, True, 1.0 * scale_mul) for r in ops + ips)
        if d: park_ds.append(d)
    if park_ds:
        parts.append(f'<path class="parks" fill="#C9DCBF" stroke="#B6CCA9" stroke-width="{fmt(0.9*scale_mul)}" d="' + "".join(park_ds) + '"/>')

    # 3. Subtle University Territory Halo Fills
    for stag, ll_ring, fill_op in precinct_polys:
        scol = SCHOOL_COLORS[stag]
        d = ring_to_d(ring_xy(ll_ring), True, 0.5)
        parts.append(f'<path class="precinct-fill" data-school="{stag}" d="{d}" fill="{scol}" fill-opacity="{fill_op}"/>')

    # 4. Water (The Serpentine & Round Pond)
    w_ds = []
    for outers, inners, _ in BASE_SK["water"]:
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
    for outers, inners, _ in BASE_SK["pitch"]:
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        d = "".join(ring_to_d(r, True, 1.0 * scale_mul) for r in ops)
        if d: p_ds.append(d)
    if p_ds:
        parts.append(f'<path fill="#A6C892" stroke="#6E9D53" stroke-width="{fmt(1.0*scale_mul)}" opacity="0.72" d="' + "".join(p_ds) + '"/>')

    # 6. Paths, Rail & Roads
    path_ds = []
    for pts, _ in BASE_SK["path"]:
        xy = ring_xy(pts)
        if not boxes_overlap(bbox_of(xy), vbb): continue
        d = ring_to_d(xy, False, 1.8 * scale_mul)
        if d: path_ds.append(d)
    if path_ds:
        parts.append(f'<path fill="none" stroke="#DDD8CD" stroke-width="{fmt(1.5*scale_mul)}" d="' + "".join(path_ds) + '"/>')

    for rk, sw_out, sw_in, c_out, c_in in [
        ("drive",   4.4,  2.9, "#D6D1C6", "#FCFBF8"),
        ("road",    7.6,  5.4, "#CBC7BC", "#FFFFFF"),
        ("bigroad", 11.0, 8.4, "#BDC2C2", "#FFFFFF"),
        ("axis",    14.6, 11.4, "#93AAB8", "#FFFFFF"),
    ]:
        rds = []
        for pts, _ in BASE_SK[rk]:
            xy = ring_xy(pts)
            if not boxes_overlap(bbox_of(xy), vbb): continue
            d = ring_to_d(xy, False, 1.5 * scale_mul)
            if d: rds.append(d)
        if rds:
            ds_all = "".join(rds)
            parts.append(f'<path fill="none" stroke="{c_out}" stroke-width="{fmt(sw_out*scale_mul)}" d="{ds_all}"/>')
            parts.append(f'<path fill="none" stroke="{c_in}" stroke-width="{fmt(sw_in*scale_mul)}" d="{ds_all}"/>')

    # 7. Generic Urban Background Context Buildings (light warm grey)
    bg_ds = []
    for outers, inners, oid in BASE_SK["bld"]:
        if oid in suppress_bg: continue
        ops = [ring_xy(r) for r in outers]
        bb = bbox_of([p for r in ops for p in r])
        if not boxes_overlap(bb, vbb): continue
        ips = [ring_xy(r) for r in inners]
        d = "".join(ring_to_d(r, True, 1.1 * scale_mul) for r in ops + ips)
        if d: bg_ds.append(d)
    if bg_ds:
        parts.append(f'<path class="bg-blds" fill="#DCD8CE" stroke="#C4BFB3" stroke-width="{fmt(0.75*scale_mul)}" d="' + "".join(bg_ds) + '"/>')

    # 7b. SURROUNDING PUBLIC MUSEUMS & CULTURAL LANDMARKS (NON-UNIVERSITY — Distinct Sandstone-Bronze Hatched Layer!)
    parts.append('<g class="cultural-landmarks">')
    cul_xy = {}
    for cu in CULTURAL:
        cid = cu["id"]
        is_big4 = cid in ("C01", "C02", "C03", "C04")
        cx, cy = to_xy(cu["clon"], cu["clat"])
        cul_xy[cid] = (cx, cy)
        if not cu["osm_ids"]:
            # Point monument (Albert Memorial)
            if vx0 + 10 < cx < vx0 + vw - 10 and vy0 + 10 < cy < vy0 + vh - 10:
                r_m = 10.5 * scale_mul
                parts.append(
                    f'<g class="cultural-bld" data-cid="{cid}">'
                    f'<title>{escape(cid + " [非校产公共地标] " + cu["name_cn"])}</title>'
                    f'<polygon points="{fmt(cx)},{fmt(cy-r_m)} {fmt(cx+r_m)},{fmt(cy)} {fmt(cx)},{fmt(cy+r_m)} {fmt(cx-r_m)},{fmt(cy)}" '
                    f'fill="#C7B28E" stroke="#6E5D46" stroke-width="{fmt(1.8*scale_mul)}"/>'
                    f'<circle cx="{fmt(cx)}" cy="{fmt(cy)}" r="{fmt(3.2*scale_mul)}" fill="#6E5D46"/>'
                    f'</g>'
                )
            continue
        ds = []
        for oid in cu["osm_ids"]:
            g = SK_GEOMS[oid]
            for r in g["outers"] + g["inners"]:
                xy = ring_xy(r)
                d = ring_to_d(xy, True, 0.55 * scale_mul)
                if d: ds.append(d)
        if not ds: continue
        d_full = "".join(ds)
        pat_id = f"ht-museum-{site_id}" if is_big4 else f"ht-minorcul-{site_id}"
        sw_m = (2.4 if is_big4 else 1.55) * scale_mul
        bdr_c = "#6B5840" if is_big4 else "#8A7B65"
        dash_m = f' stroke-dasharray="{fmt(7*scale_mul)},{fmt(3.2*scale_mul)}"' if not is_big4 else ""
        title_txt = f"{cid} [非校产 · {cu['kind']}] {cu['name_cn']}（基底约{cu['val']:,}㎡）"
        parts.append(f'<g class="cultural-bld" data-cid="{cid}">')
        parts.append(f'<title>{escape(title_txt)}</title>')
        parts.append(f'<path d="{d_full}" fill="url(#{pat_id})" stroke="{bdr_c}" stroke-width="{fmt(sw_m)}"{dash_m}/>')
        if is_big4:
            # Subtle inner architectural hairline highlight for Big 4 monuments
            parts.append(f'<path d="{d_full}" fill="none" stroke="#FAF5E8" stroke-width="{fmt(0.8*scale_mul)}" opacity="0.65"/>')
        parts.append('</g>')
    parts.append('</g>')

    # 8. ACTIVE UNIVERSITY CAMPUS BUILDINGS (Vibrant 7-Category Functional Palette!)
    parts.append('<g class="campus-bld">')
    item_xy = {}
    for it in SK_ITEMS:
        bid = it["id"]
        fill_c, stroke_c, _ = CAT_COLORS[it["cat"]]
        ds = []
        for oid in it["osm_ids"]:
            g = SK_GEOMS[oid]
            for r in g["outers"] + g["inners"]:
                xy = ring_xy(r)
                d = ring_to_d(xy, True, 0.45 * scale_mul)
                if d: ds.append(d)
        if not ds: continue
        d_full = "".join(ds)
        cx, cy = to_xy(it["clon"], it["clat"])
        item_xy[bid] = (cx, cy)
        title_txt = f"{bid} [{it['school']}] {it['name_cn']} ({it['cat']}, 约{it['val']:,}㎡)"
        parts.append(f'<g class="building" data-id="{bid}" data-zone="{it["cat"]}" data-school="{it["school"]}">')
        parts.append(f'<title>{escape(title_txt)}</title>')
        parts.append(f'<path d="{d_full}" fill="{fill_c}" stroke="{stroke_c}" stroke-width="{fmt(1.45*scale_mul)}"/>')
        parts.append('</g>')
    parts.append('</g>')

    # 9. University Precinct Dashed Borders ON TOP (clean institutional separation for ICL / RCM / RCA!)
    parts.append('<g class="precinct-borders" fill="none">')
    for stag, ll_ring, _ in precinct_polys:
        scol = SCHOOL_COLORS[stag]
        d = ring_to_d(ring_xy(ll_ring), True, 0.5)
        parts.append(f'<path d="{d}" stroke="#FFFFFF" stroke-width="{fmt(5.4*scale_mul)}" opacity="0.78"/>')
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

    # 11. Road Names & Park/Water Area Labels
    parts.append('<g class="road-labels" font-family="Avenir Next, PingFang SC, sans-serif">')
    for lon, lat, rtxt, ang, rfs in road_labels:
        rx, ry = to_xy(lon, lat)
        if not (vx0 + 18 < rx < vx0 + vw - 18 and vy0 + 18 < ry < vy0 + vh - 18): continue
        fs_r = rfs * scale_mul
        parts.append(
            f'<text x="{fmt(rx)}" y="{fmt(ry)}" transform="rotate({ang},{fmt(rx)},{fmt(ry)})" '
            f'text-anchor="middle" font-size="{fmt(fs_r)}" font-weight="600" font-style="italic" '
            f'fill="#5A6972" stroke="#F4F1EA" stroke-width="{fmt(fs_r*0.24)}" paint-order="stroke">{escape(rtxt)}</text>'
        )
    for lon, lat, ptxt, is_water, pfs in park_labels:
        px, py = to_xy(lon, lat)
        if not (vx0 + 20 < px < vx0 + vw - 20 and vy0 + 20 < py < vy0 + vh - 20): continue
        fs_p = pfs * scale_mul
        col_p = "#4A7791" if is_water else "#4B6E43"
        parts.append(
            f'<text x="{fmt(px)}" y="{fmt(py)}" text-anchor="middle" font-size="{fmt(fs_p)}" '
            f'font-weight="700" font-style="italic" letter-spacing="{fmt(fs_p*0.12)}" fill="{col_p}">{escape(ptxt)}</text>'
        )
    parts.append('</g>')

    # 12. London Underground Station Pills
    reserved = []
    parts.append('<g class="stations" font-family="Avenir Next, PingFang SC, sans-serif">')
    for lon, lat, stxt in stations:
        sx, sy = to_xy(lon, lat)
        if not (vx0 + 25 < sx < vx0 + vw - 25 and vy0 + 18 < sy < vy0 + vh - 18): continue
        sfs = 18.0 * scale_mul
        sw = est_text_w(stxt, sfs) + sfs * 1.45
        sh = sfs * 1.48
        reserved.append((sx - sw/2, sy - sh/2, sx + sw/2, sy + sh/2))
        parts.append(
            f'<rect x="{fmt(sx-sw/2)}" y="{fmt(sy-sh/2)}" width="{fmt(sw)}" height="{fmt(sh)}" rx="{fmt(sh*0.42)}" fill="#263B4D" opacity="0.92"/>'
            f'<circle cx="{fmt(sx-sw/2+sfs*0.58)}" cy="{fmt(sy)}" r="{fmt(sfs*0.22)}" fill="none" stroke="#E05246" stroke-width="{fmt(sfs*0.13)}"/>'
            f'<line x1="{fmt(sx-sw/2+sfs*0.28)}" y1="{fmt(sy)}" x2="{fmt(sx-sw/2+sfs*0.88)}" y2="{fmt(sy)}" stroke="#6EB3E8" stroke-width="{fmt(sfs*0.11)}"/>'
            f'<text x="{fmt(sx-sw/2+sfs*1.05)}" y="{fmt(sy+sfs*0.33)}" font-size="{fmt(sfs)}" font-weight="600" fill="#FAF8F2">{escape(stxt)}</text>'
        )
    parts.append('</g>')

    # 13. Combined Zero-Overlap Callouts (Cultural Landmarks first so Big 4 museums land dead-center cleanly, then University Buildings!)
    item_map = {x["id"]: x for x in SK_ITEMS}
    cul_map = {x["id"]: x for x in CULTURAL}
    def geom_center(oid):
        pts = [p for r in SK_GEOMS[oid]["outers"] for p in r[:-1]]
        return to_xy(sum(p[0] for p in pts)/len(pts), sum(p[1] for p in pts)/len(pts))
    # Explicit single-building anchor overrides for multi-polygon items so leader dots ALWAYS land on a building!
    ANCHOR_OID = {
        "I25": "w640484005",   # 8-9 Prince's Gardens (avoids landing in gap at 10-13)
        "I34": "w26547276",    # Holbein Hall (Evelyn Gardens)
        "C07": "r11655272",    # Institut Français main building (Queensberry Pl)
        "C02": "w24436446",    # Natural History Museum main Waterhouse building
        "C03": "w27765411",    # Science Museum main building
        "I01": "custom_cagb",  # City & Guilds main block
    }
    combined = []
    for cid, ctag, clbl, pref, is_major in cul_callouts:
        if cid not in cul_xy: continue
        ax, ay = geom_center(ANCHOR_OID[cid]) if cid in ANCHOR_OID else cul_xy[cid]
        if not (vx0 + 6 < ax < vx0 + vw - 6 and vy0 + 6 < ay < vy0 + vh - 6): continue
        combined.append((ax, ay, "cul_major" if is_major else "cul_minor", ctag, clbl, "#6E5D46", pref))
    for bid, ulbl, pref in univ_callouts:
        if bid not in item_xy: continue
        it = item_map[bid]
        ax, ay = geom_center(ANCHOR_OID[bid]) if bid in ANCHOR_OID else item_xy[bid]
        if not (vx0 + 6 < ax < vx0 + vw - 6 and vy0 + 6 < ay < vy0 + vh - 6): continue
        combined.append((ax, ay, "univ", it["school"], ulbl, CAT_COLORS[it["cat"]][0], pref))

    parts.append('<g class="callout-labels" font-family="Avenir Next, PingFang SC, sans-serif">')
    parts.append(place_labels(combined, vx0, vy0, vw, vh, fsize=fsize * scale_mul, pad=3.4 * scale_mul, reserved_boxes=reserved, min_dist=4.5 * scale_mul))
    parts.append('</g>')

    # 14. Outer Crisp Frame Border
    parts.append(f'<rect x="{fmt(vx0)}" y="{fmt(vy0)}" width="{fmt(vw)}" height="{fmt(vh)}" fill="none" stroke="#8C857A" stroke-width="{fmt(1.8*scale_mul)}"/>')
    parts.append('</svg>')

    svg_str = "\n".join(parts)
    out_path = os.path.join(SVG_DIR, f"{site_id}.svg")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(svg_str)
    print(f"Saved {out_path} ({len(svg_str):,} bytes)")
    return item_xy, cul_xy, (vx0, vy0, vw, vh, grid_cols, grid_rows)

# ---------------------------------------------------------------------------
# Precinct Territory Polygons (clean block-hugging outlines for ICL / RCM / RCA)
# ---------------------------------------------------------------------------
SK_PRECINCTS = [
    ("ICL", [  # Main Imperial South Kensington Core (excluding RCM cutout on north side!)
        (-0.1797, 51.4997), (-0.1776, 51.4998), (-0.1776, 51.4991), (-0.1765, 51.4991),
        (-0.1764, 51.4998), (-0.1745, 51.4999), (-0.1743, 51.4976), (-0.1786, 51.4973),
        (-0.1795, 51.4978), (-0.1797, 51.4997),
    ], "0.045"),
    ("ICL", [  # Beit Quadrangle enclave (north of Prince Consort Rd)
        (-0.1786, 51.5005), (-0.1777, 51.5005), (-0.1777, 51.4999), (-0.1786, 51.4999), (-0.1786, 51.5005),
    ], "0.055"),
    ("ICL", [  # Prince's Gardens & Prince's Gate enclave (East of Exhibition Rd: Ethos, Eastside, Southside, Weeks, 52/53/58)
        (-0.1742, 51.5003), (-0.1717, 51.5003), (-0.1717, 51.4984), (-0.1741, 51.4985), (-0.1742, 51.5003),
    ], "0.045"),
    ("ICL", [  # Evelyn Gardens active halls enclave (south of Cromwell Rd)
        (-0.1795, 51.4884), (-0.1785, 51.4884), (-0.1785, 51.4877), (-0.1795, 51.4877), (-0.1795, 51.4884),
    ], "0.070"),
    ("RCM", [  # RCM Prince Consort Rd historic enclave (cleanly nested inside Imperial's north edge!)
        (-0.17755, 51.49985), (-0.17652, 51.49988), (-0.17648, 51.49910), (-0.17755, 51.49910), (-0.17755, 51.49985),
    ], "0.095"),
    ("RCM", [  # RCM Jay Mews Annex (39 & 41-43 Jay Mews)
        (-0.17920, 51.50076), (-0.17888, 51.50076), (-0.17888, 51.50052), (-0.17920, 51.50052), (-0.17920, 51.50076),
    ], "0.100"),
    ("RCA", [  # RCA Kensington Campus (Darwin + Frayling/Gulbenkian + Stevens + Jay Mews Studio)
        (-0.18005, 51.50148), (-0.17830, 51.50148), (-0.17835, 51.50080),
        (-0.17945, 51.50078), (-0.18005, 51.50082), (-0.18005, 51.50148),
    ], "0.090"),
]

ROADS_8000 = [
    (-0.1760, 51.5017, "Kensington Gore", -3, 17.5),
    (-0.1670, 51.5017, "Knightsbridge (A315)", 3, 17.5),
    (-0.1768, 51.4999, "Prince Consort Rd", -3, 15.0),
    (-0.1766, 51.4980, "Imperial College Rd", -5, 14.5),
    (-0.1743, 51.4970, "Exhibition Road", 84, 17.5),
    (-0.1799, 51.4968, "Queen's Gate", 81, 17.0),
    (-0.1837, 51.4950, "Gloucester Road", 76, 16.5),
    (-0.1778, 51.4951, "Cromwell Road (A4)", -10, 18.0),
    (-0.1675, 51.4982, "Brompton Road", -30, 17.0),
    (-0.1775, 51.4918, "Old Brompton Road", -22, 16.0),
    (-0.1755, 51.4888, "Fulham Road", -26, 16.5),
]
ROADS_3000 = [
    (-0.1764, 51.5016, "Kensington Gore (A315)", -3, 21.0),
    (-0.1765, 51.4999, "Prince Consort Road", -3, 19.5),
    (-0.1766, 51.4980, "Imperial College Road", -5, 19.5),
    (-0.1743, 51.4988, "Exhibition Road", 84, 21.0),
    (-0.1741, 51.4963, "Exhibition Road", 84, 21.0),
    (-0.1796, 51.4989, "Queen's Gate", 81, 20.0),
    (-0.1794, 51.4964, "Queen's Gate", 81, 20.0),
    (-0.1765, 51.4951, "Cromwell Road (A4)", -10, 21.0),
    (-0.1717, 51.4958, "Cromwell Gardens", -11, 18.5),
    (-0.1695, 51.4969, "Brompton Road", -30, 19.0),
]

STATIONS = [
    (-0.1738, 51.4941, "South Kensington"),
    (-0.1829, 51.4945, "Gloucester Road"),
    (-0.1920, 51.5009, "High St Kensington"),
    (-0.1606, 51.5015, "Knightsbridge"),
]

PARKS_8000 = [
    (-0.1825, 51.5050, "KENSINGTON GARDENS", False, 24.0),
    (-0.1665, 51.5048, "HYDE PARK", False, 25.0),
    (-0.1688, 51.5060, "THE SERPENTINE", True, 20.0),
    (-0.1728, 51.4994, "Prince's Gardens", False, 14.5),
]
PARKS_3000 = [
    (-0.1758, 51.5021, "KENSINGTON GARDENS", False, 24.0),
    (-0.1728, 51.4994, "Prince's Gardens", False, 18.0),
    (-0.1773, 51.4983, "Dangoor Plaza", False, 16.0),
]

# ---------------------------------------------------------------------------
# 1. FULL PANORAMA CALLOUTS (1:8,000, 2,240 x 2,160 m)
# Big 4 Museums centered directly on/adjacent to their massive hatched footprints;
# University callouts monotonically ordered N->S on West & East margins -> ZERO crossing leader lines!
# ---------------------------------------------------------------------------
CUL_CALLOUTS_8000 = [
    ("C15", "纪念碑", "阿尔伯特纪念碑 (Albert Memorial)", (-125, -75), False),
    ("C12", "公共画廊", "蛇形画廊南馆 (Serpentine South)", (165, -25), False),
    ("C04", "公共音乐厅", "皇家阿尔伯特音乐厅 (Royal Albert Hall)", (35, -108), True),
    ("C06", "皇家学会", "英国皇家地理学会 (RGS)", (115, -125), False),
    ("C14", "专题博物馆", "波兰学院与西科尔斯基博物馆", (215, -78), False),
    ("C13", "文化中心", "歌德学院 (Goethe-Institut)", (335, -40), False),
    ("C03", "国家级博物馆", "科学博物馆 (Science Museum)", (-28, 8), True),
    ("C02", "国家级博物馆", "自然历史博物馆 (NHM & 达尔文中心)", (-18, 22), True),
    ("C01", "国家级博物馆", "维多利亚与阿尔伯特博物馆 (V&A)", (170, 88), True),
    ("C05", "宗教遗产", "布朗普顿圣堂 (Brompton Oratory)", (235, 35), False),
    ("C08", "文化地标", "伊斯梅利中心 (Ismaili Centre)", (205, 115), False),
    ("C07", "文化中心", "法国文化中心 (Institut Français)", (-165, 155), False),
    ("C09", "公共地标", "巴登-鲍威尔之家", (-230, 85), False),
]

UNIV_CALLOUTS_8000 = [
    # West side, strict monotonic North -> South order (ZERO crossed leaders!)
    ("A01", "RCA Darwin 达尔文大楼", (-240, -165)),
    ("A02", "RCA Frayling & 古尔本基安展馆", (-270, -110)),
    ("A03", "RCA Stevens 史蒂文斯大楼", (-240, -55)),
    ("R06", "RCM 杰伊巷别馆 (39–43)", (-295, -5)),
    ("I29", "Beit 宿舍与学生会 (ICU)", (-340, 22)),
    ("I12", "Blackett 物理实验楼", (-255, 15)),
    ("I03", "Huxley 计算机与数学楼", (-265, 42)),
    ("I21", "Sherfield 行政大礼堂", (-370, 82)),
    ("I26", "Abdus Salam 主图书馆与女王塔", (-340, 115)),
    ("I15", "Ernst Chain & Flowers 生命科学", (-330, 150)),
    ("I20", "Sir Alexander Fleming 医学院", (-450, 210)),
    # RCM center-north (clean upward leader to open space east of Royal Albert Hall!)
    ("R01", "RCM 主楼 · 弗莱明音乐厅 · 布里顿剧院", (215, -245)),
    # East side, strict monotonic North -> South order (ZERO crossed leaders!)
    ("I28", "Ethos 综合体育中心", (275, -135)),
    ("I04", "Royal School of Mines 矿业楼", (375, -160)),
    ("I11", "Bessemer 生物工程 & EEE 塔楼", (415, -90)),
    ("I09", "Imperial 商学院 (Tanaka)", (375, -40)),
    ("I01", "City & Guilds 机械航空与主入口", (395, 12)),
    ("I31", "Eastside 东翼宿舍群", (260, 20)),
    ("I32", "Southside 南翼宿舍与校医院", (290, 52)),
    ("I02", "Skempton 土木 & Dyson 设计楼", (390, 85)),
    # South enclave
    ("I34", "Evelyn Gardens 在用宿舍群", (155, 20)),
]

# ---------------------------------------------------------------------------
# 2. NORTH ACADEMIC CORE 2.67x DETAIL CALLOUTS (1:3,000, 825 x 600 m)
# ALL 33 core Imperial buildings + ALL 6 RCM + ALL 4 RCA + Royal Albert Hall + RGS + Goethe + Polish!
# ---------------------------------------------------------------------------
CUL_CALLOUTS_N3000 = [
    ("C04", "公共音乐厅", "C04 皇家阿尔伯特音乐厅 (Royal Albert Hall)", (0, -96), True),
    ("C06", "皇家学会", "C06 英国皇家地理学会 (RGS)", (60, -72), False),
    ("C14", "专题博物馆", "C14 波兰学院与西科尔斯基博物馆", (55, -52), False),
    ("C10", "历史公寓", "C10 亚历山德拉女王之家 (独立慈善)", (-155, -2), False),
    ("C11", "教堂", "C11 圣三一教堂", (-150, 22), False),
    ("C13", "文化院所", "C13 歌德学院", (90, -42), False),
    ("C03", "国家级博物馆", "C03 科学博物馆 (非校产 · 详图见右)", (-15, 26), True),
]

UNIV_CALLOUTS_N3000 = [
    # RCA (all 4, West/North edge)
    ("A01", "A01 Darwin 达尔文大楼 (8F)", (-108, -56)),
    ("A02", "A02 Frayling & 古尔本基安展馆", (-148, -32)),
    ("A03", "A03 Stevens 史蒂文斯大楼", (-96, -20)),
    ("A04", "A04 Jay Mews 工坊", (-132, 10)),
    # RCM (all 6 — cleanly placed without overlapping Beit Lawn or Bessemer!)
    ("R06", "R06 RCM 杰伊巷别馆", (-128, -4)),
    ("R01", "R01 Blomfield 主楼", (56, -78)),
    ("R03", "R03 布里顿歌剧院", (-96, -54)),
    ("R02", "R02 弗莱明音乐厅", (10, -54)),
    ("R05", "R05 More Music & 博物馆", (74, -56)),
    ("R04", "R04 RCM 南楼 (图/研)", (90, -34)),
    # Imperial Beit Quad (cleanly east/west of Beit Lawn!)
    ("I30", "I30 ICU 学生会", (72, -16)),
    ("I29", "I29 Beit 宿舍院", (-96, -14)),
    # Imperial West Wing (fanned into Queen's Gate west margin!)
    ("I07", "I07 Roderic Hill", (-132, -36)),
    ("I12", "I12 Blackett 物理", (-112, -4)),
    ("I17", "I17 Bone 化工科研", (-185, 8)),
    ("I05", "I05 ACEX 化工楼", (-178, 22)),
    ("I03", "I03 Huxley 计算机/数学", (-114, 24)),
    ("I26", "I26 萨拉姆主图书馆", (-140, 26)),
    ("I23", "I23 170 Queen's Gate", (-102, 18)),
    # Imperial Core (cleanly over open plazas/courtyards!)
    ("I18", "I18 W.Penney 计算", (-10, 4)),
    ("I21", "I21 Sherfield 行政/大礼堂", (-68, 42)),
    ("I27", "I27 女王塔 (87m)", (-15, 38)),
    # Imperial East Core
    ("I04", "I04 Royal School of Mines", (26, -64)),
    ("I11", "I11 Bessemer 生物工程", (28, -28)),
    ("I13", "I13 EEE 塔楼 (14F)", (42, -4)),
    ("I22", "I22 Faculty 行政楼", (28, 36)),
    ("I09", "I09 商学院 (Tanaka)", (82, -26)),
    ("I01", "I01 City & Guilds & 主入口", (85, 22)),
    ("I02", "I02 Skempton 土木工程", (58, 56)),
    # Imperial South Strip
    ("I15", "I15 Ernst Chain 生化", (-122, 32)),
    ("I16", "I16 Flowers 生命科学", (-122, 54)),
    ("I14", "I14 Chemistry 化学", (-48, 54)),
    ("I20", "I20 Fleming 医学院", (22, 54)),
    ("I06", "I06 RCS1 科学楼", (98, 48)),
    ("I08", "I08 Dyson 设计工程", (120, 26)),
    # Imperial Prince's Gardens & Gate (East — keep green square uncluttered!)
    ("I28", "I28 Ethos 体育中心", (12, -58)),
    ("I25", "I25 王子花园 8-9/14-15", (56, -38)),
    ("I33", "I33 Weeks 宿舍塔", (92, -18)),
    ("I19", "I19 52PG 创新楼", (88, -6)),
    ("I10", "I10 53PG 商院别馆", (92, 22)),
    ("I24", "I24 58PG 企业会议", (88, 36)),
    ("I31", "I31 Eastside 东翼宿舍", (86, 8)),
    ("I32", "I32 Southside 南翼宿舍/校医院", (90, 42)),
]

# ---------------------------------------------------------------------------
# 3. SOUTH MUSEUM QUARTER 2.67x DETAIL CALLOUTS (1:3,000, 825 x 600 m)
# ---------------------------------------------------------------------------
CUL_CALLOUTS_S3000 = [
    ("C01", "国家级博物馆", "C01 维多利亚与阿尔伯特博物馆 (V&A · 基底约 30,060㎡)", (36, 48), True),
    ("C02", "国家级博物馆", "C02 自然历史博物馆 (NHM & 达尔文中心 · 约 28,590㎡)", (-12, 32), True),
    ("C03", "国家级博物馆", "C03 科学博物馆 (Science Museum & Dana 馆 · 约 11,990㎡)", (-12, 2), True),
    ("C05", "宗教遗产", "C05 布朗普顿圣堂 (Brompton Oratory)", (20, -45), False),
    ("C08", "文化地标", "C08 伦敦伊斯梅利文化中心 (Ismaili Centre)", (78, 42), False),
    ("C07", "国际文化院所", "C07 法国文化中心与卢米埃尔影院", (12, 62), False),
    ("C09", "纪念地标", "C09 巴登-鲍威尔之家", (-32, 32), False),
]

UNIV_CALLOUTS_S3000 = [
    ("I23", "I23 170 Queen's Gate", (-75, -22)),
    ("I26", "I26 萨拉姆主图书馆", (-62, -18)),
    ("I27", "I27 女王塔", (0, -40)),
    ("I02", "I02 Skempton 土木工程", (35, -35)),
    ("I01", "I01 City & Guilds", (75, -20)),
    ("I15", "I15 Ernst Chain 生化", (-95, -22)),
    ("I16", "I16 Flowers 生命科学", (-105, 8)),
    ("I14", "I14 Chemistry 化学楼", (-25, -26)),
    ("I20", "I20 Fleming 医学院", (20, -26)),
    ("I06", "I06 RCS1 皇家科学楼", (65, -24)),
    ("I08", "I08 Dyson 设计工程", (95, -18)),
    ("I24", "I24 58PG 会议楼", (75, -42)),
    ("I32", "I32 Southside 南翼宿舍/校医院", (65, -28)),
]

# Render all 3 SVGs!
xy_8000, cxy_8000, meta_8000 = render_sk_svg(
    "svg_sk_8000", -0.1756, 51.4974, 2240, 2160, 8000,
    "ABCDEFG", "123456", SK_PRECINCTS,
    UNIV_CALLOUTS_8000, CUL_CALLOUTS_8000, ROADS_8000, STATIONS, PARKS_8000, fsize=20.5
)

render_sk_svg(
    "svg_sk_north_3000", -0.1758, 51.4995, 825, 600, 3000,
    "ABCDE", "1234", SK_PRECINCTS,
    UNIV_CALLOUTS_N3000, CUL_CALLOUTS_N3000, ROADS_3000, STATIONS, PARKS_3000, fsize=18.5
)

render_sk_svg(
    "svg_sk_south_3000", -0.1751, 51.4963, 825, 600, 3000,
    "ABCDE", "1234", SK_PRECINCTS,
    UNIV_CALLOUTS_S3000, CUL_CALLOUTS_S3000, ROADS_3000, STATIONS, PARKS_3000, fsize=19.0
)

# ---------------------------------------------------------------------------
# 4. Assign exact Panorama Grid Cell codes to all SK items & Cultural items!
# ---------------------------------------------------------------------------
vx0, vy0, vw, vh, cols, rows = meta_8000
cw, ch = vw / len(cols), vh / len(rows)
def to_cell(x, y):
    ci = max(0, min(len(cols) - 1, int((x - vx0) / cw)))
    ri = max(0, min(len(rows) - 1, int((y - vy0) / ch)))
    return f"{cols[ci]}{rows[ri]}"

for it in SK_ITEMS:
    if it["id"] in xy_8000:
        it["cell"] = to_cell(*xy_8000[it["id"]])
for cu in CULTURAL:
    if cu["id"] in cxy_8000:
        cu["cell"] = to_cell(*cxy_8000[cu["id"]])

with open(os.path.join(BASE, "four_schools_data.json"), "w", encoding="utf-8") as f:
    json.dump(DATA, f, ensure_ascii=False, indent=1)
print("Updated grid cells in four_schools_data.json.")

# ---------------------------------------------------------------------------
# 5. Export 1:1 Meter-Scale Silhouette Overlay Paths (Universities + Separate Museums!)
# ---------------------------------------------------------------------------
ov_lon0, ov_lat0 = -0.1758, 51.4980
kx_ov, ky_ov = wgs84_ll(ov_lat0)

u_paths = []
for it in SK_ITEMS:
    scol = SCHOOL_COLORS[it["school"]]
    ds = []
    for oid in it["osm_ids"]:
        g = SK_GEOMS[oid]
        for r in g["outers"] + g["inners"]:
            xy = [((p[0] - ov_lon0) * kx_ov, (ov_lat0 - p[1]) * ky_ov) for p in r]
            d = ring_to_d(xy, True, 0.8)
            if d: ds.append(d)
    if ds:
        u_paths.append(f'<path d="{"".join(ds)}" fill="{scol}" stroke="#FFFFFF" stroke-width="1.0"/>')
open(os.path.join(SVG_DIR, "ov_SK_paths.txt"), "w").write("\n".join(u_paths))

c_paths = []
for cu in CULTURAL:
    if not cu["osm_ids"]: continue
    ds = []
    for oid in cu["osm_ids"]:
        g = SK_GEOMS[oid]
        for r in g["outers"] + g["inners"]:
            xy = [((p[0] - ov_lon0) * kx_ov, (ov_lat0 - p[1]) * ky_ov) for p in r]
            d = ring_to_d(xy, True, 0.8)
            if d: ds.append(d)
    if ds:
        c_paths.append(f'<path d="{"".join(ds)}" fill="#B39E7E" fill-opacity="0.55" stroke="#6E5D46" stroke-width="1.3" stroke-dasharray="4,3"/>')
open(os.path.join(SVG_DIR, "ov_CUL_paths.txt"), "w").write("\n".join(c_paths))

print(f"Saved overlay paths: ov_SK ({len(u_paths)} univ) + ov_CUL ({len(c_paths)} museums/landmarks)")
print("ALL SOUTH KENSINGTON SVGS RENDERED SUCCESSFULLY.")
