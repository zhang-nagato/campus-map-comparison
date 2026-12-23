#!/usr/bin/env python3
"""Render all archival-grade vector SVGs for the Manchester Three-School Comparison Atlas:
1. svg_pre2004_north.svg : Pre-merger (~2004) VUM + UMIST joint North-up frame (2160x2160m, 1:8000)
2. svg_post2026_north.svg: Post-merger (2026) UoM North-up frame (2160x2160m, 1:8000, exact same coords!)
3. svg_pre2004_horiz.svg : Pre-merger (~2004) VUM + UMIST horizontal 90-CCW frame (2400x930m, 1:6000)
4. svg_post2026_horiz.svg: Post-merger (2026) UoM horizontal 90-CCW frame (2400x930m, 1:6000, exact same coords!)
5. svg_umist_solo.svg    : UMIST (~2004) standalone 1:8000 North-up plan (1200x1920m)
6. svg_vum_solo.svg      : VUM (~2004) standalone 1:8000 North-up plan (1400x1920m)
7. svg_uom_solo.svg      : UoM (2026) standalone 1:8000 North-up plan (1560x1920m)
"""
import json
import math
import os
import xml.etree.ElementTree as ET
from collections import defaultdict
from html import escape

WORK = "/Users/zhangqiyue/Desktop/room/manchester_merger_work"
C21 = "/Users/zhangqiyue/Desktop/room/campus21"
SVG_DIR = f"{WORK}/svgs"
os.makedirs(SVG_DIR, exist_ok=True)

DATA = json.load(open(f"{WORK}/three_schools_data.json", encoding="utf-8"))
UOM_ITEMS = {x["id"]: x for x in DATA["uom_items"]}
VUM_ITEMS = {x["id"]: x for x in DATA["vum_items"]}
UMIST_ITEMS = {x["id"]: x for x in DATA["umist_items"]}
UOM_GEOMS = DATA["uom_geoms"]
VUM_GEOMS = DATA["vum_geoms"]
UMIST_GEOMS = DATA["umist_geoms"]
BOUNDS = DATA["boundaries"]

LON0, LAT0 = -2.23152, 53.46807

def wgs84_ll(lon_deg, lat_deg):
    a = 6378137.0
    e2 = 0.0066943799901413165
    phi = math.radians(lat_deg)
    s, c = math.sin(phi), math.cos(phi)
    d = math.sqrt(1.0 - e2 * s * s)
    return math.radians(1.0) * a / d * c, math.radians(1.0) * a * (1.0 - e2) / (d ** 3)

KX, KY = wgs84_ll(LON0, LAT0)
def to_m(lon, lat):
    return ((lon - LON0) * KX, (LAT0 - lat) * KY)

CAT_COLORS = {
    "教学": ("#2E5E99", "#1C3D66", "#DCE7F4"),
    "科研": ("#1D7E76", "#11524D", "#D5EAE7"),
    "行政": ("#C45A3B", "#873822", "#F3DDD5"),
    "生活": ("#D8932F", "#946017", "#F6E8CE"),
    "体育": ("#5E8F43", "#3B5E28", "#DFEAD7"),
    "文博": ("#764F9A", "#4C3068", "#E7DEF0"),
    "医疗": ("#BA4472", "#7D284A", "#F2D8E2"),
}

AXIS_ROADS = {"Oxford Road", "Sackville Street", "Upper Brook Street", "Mancunian Way", "Princess Street", "London Road", "Whitworth Street"}

def fmt(v):
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s

def poly_area(pts):
    if len(pts) < 3: return 0.0
    s = 0.0; n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return abs(s) * 0.5

def bbox_of(pts):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))

def boxes_overlap(b1, b2, pad=0.0):
    return not (b1[2] + pad < b2[0] or b1[0] - pad > b2[2] or b1[3] + pad < b2[1] or b1[1] - pad > b2[3])

def ring_to_d(pts, close=True, min_seg=1.0):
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
        elif ch in "ilIj1.,:;!'| ": w += fs * 0.34
        elif ch in "mwMW@%": w += fs * 0.85
        elif ch.isupper(): w += fs * 0.68
        else: w += fs * 0.54
    return w

# ------------------------------------------------------------------------------
# 1. Parse all 6 Manchester OSM tiles ONCE for base cartography
# ------------------------------------------------------------------------------
print("Parsing 6 Manchester OSM tiles for base cartography...")
OSM_NODES = {}
OSM_WAYS = {}
OSM_RELS = []
for fn in ["manc.osm", "brook.osm", "west.osm", "east.osm", "south.osm", "southeast.osm"]:
    for ev, el in ET.iterparse(f"{C21}/{fn}", events=("end",)):
        t = el.tag
        if t == "node":
            OSM_NODES[el.attrib["id"]] = (float(el.attrib["lon"]), float(el.attrib["lat"]))
            el.clear()
        elif t == "way":
            wid = el.attrib["id"]
            nds, tags = [], {}
            for c in el:
                if c.tag == "nd": nds.append(c.attrib["ref"])
                elif c.tag == "tag": tags[c.attrib["k"]] = c.attrib["v"]
            if wid not in OSM_WAYS or (tags and not OSM_WAYS[wid][1]):
                OSM_WAYS[wid] = (nds, tags)
            el.clear()
        elif t == "relation":
            rid = el.attrib["id"]
            mems, tags = [], {}
            for c in el:
                if c.tag == "member": mems.append((c.attrib["type"], c.attrib["ref"], c.attrib.get("role", "")))
                elif c.tag == "tag": tags[c.attrib["k"]] = c.attrib["v"]
            if tags.get("type") == "multipolygon":
                OSM_RELS.append((rid, mems, tags))
            el.clear()

# Extract base feature collections in metric coordinates (x East, y South)
BASE = defaultdict(list)  # parks, waters, canals, rails, bigroads, roads, drives, paths, blds, pitches
BIG_BB = (-1250, -1250, 1250, 1250)

def classify_poly(t):
    if "building" in t and t["building"] not in ("no", "roof", "bridge", "carport", "shed", "garages", "canopy"):
        return "bld"
    if t.get("natural") == "water" or t.get("waterway") == "riverbank":
        return "water"
    if t.get("leisure") in ("pitch", "track"):
        return "pitch"
    if (t.get("leisure") in ("park", "garden", "nature_reserve", "playground", "common")
        or t.get("landuse") in ("grass", "forest", "village_green", "meadow", "recreation_ground", "cemetery")
        or t.get("natural") in ("wood", "grassland", "wetland", "scrub")):
        return "park"
    return None

skip_ways = set()
seen_rels = set()
for rid, mems, tags in OSM_RELS:
    if rid in seen_rels: continue
    seen_rels.add(rid)
    kind = classify_poly(tags)
    if not kind: continue
    outers = stitch_ways([OSM_WAYS[ref][0] for tp, ref, rl in mems if tp == "way" and rl in ("outer", "") and ref in OSM_WAYS])
    inners = stitch_ways([OSM_WAYS[ref][0] for tp, ref, rl in mems if tp == "way" and rl == "inner" and ref in OSM_WAYS])
    for tp, ref, rl in mems:
        if tp == "way" and ref in OSM_WAYS and classify_poly(OSM_WAYS[ref][1]) == kind:
            skip_ways.add(ref)
    op = [[to_m(*OSM_NODES[n]) for n in r if n in OSM_NODES] for r in outers]
    ip = [[to_m(*OSM_NODES[n]) for n in r if n in OSM_NODES] for r in inners]
    op = [r for r in op if len(r) >= 4]
    ip = [r for r in ip if len(r) >= 4]
    if not op: continue
    all_p = [p for r in op for p in r]
    bb = bbox_of(all_p)
    if not boxes_overlap(bb, BIG_BB): continue
    ar = sum(poly_area(r) for r in op) - sum(poly_area(r) for r in ip)
    if kind == "park" and ar < 120: continue
    if kind == "bld" and ar < 28: continue
    BASE[kind].append((op, ip, bb, ar, tags.get("name", "")))

for wid, (nds, tags) in OSM_WAYS.items():
    if wid in skip_ways: continue
    pts = [to_m(*OSM_NODES[n]) for n in nds if n in OSM_NODES]
    if len(pts) < 2: continue
    bb = bbox_of(pts)
    if not boxes_overlap(bb, BIG_BB): continue
    kind = classify_poly(tags)
    if kind and nds[0] == nds[-1] and len(pts) >= 4:
        ar = poly_area(pts)
        if kind == "park" and ar < 120: continue
        if kind == "bld" and ar < 28: continue
        BASE[kind].append(([pts], [], bb, ar, tags.get("name", "")))
    elif tags.get("area") != "yes":
        hw = tags.get("highway", "")
        nam = tags.get("name", "")
        if hw and not tags.get("indoor"):
            if hw in ("motorway", "trunk", "primary", "motorway_link", "trunk_link", "primary_link", "secondary"):
                rk = "axis" if nam in AXIS_ROADS else "bigroad"
            elif hw in ("tertiary", "secondary_link", "tertiary_link", "unclassified", "residential", "living_street", "road"):
                rk = "axis" if nam in AXIS_ROADS else "road"
            elif hw in ("pedestrian", "service", "busway"):
                rk = "drive"
            elif hw in ("footway", "cycleway", "path", "steps") and tags.get("footway") != "sidewalk":
                rk = "path"
            else:
                continue
            BASE[rk].append((pts, bb, nam))
        elif tags.get("railway") in ("rail", "light_rail") and not tags.get("tunnel"):
            BASE["rail"].append((pts, bb, nam))
        elif tags.get("waterway") in ("canal", "river", "stream") and not tags.get("tunnel"):
            BASE["canal"].append((pts, bb, nam))

print("Base feature counts:", {k: len(v) for k, v in BASE.items()})

# Identify bounding boxes of post-2004 NEW buildings so they are cleanly suppressed in 2004 base blds!
POST_2004_IDS = {
    x["id"] for x in DATA["uom_items"]
    if ("新建" in x["origin_2004"] or "重建" in x["origin_2004"]) and x["id"] in UOM_GEOMS
}
# Also suppress Chandos replacement tower & modern high-rises built post-2004 on demolished UMIST/VUM parcels
def get_geom_bbox(g):
    pts = [p for r in g["outers"] for p in r]
    return bbox_of(pts)

POST_2004_BBS = [get_geom_bbox(UOM_GEOMS[mid]) for mid in POST_2004_IDS]
# Also add M08/M09/M11/M12/M18/M27/M43/M51/M65/M69/M78/M05/M03 + Chandos replacement zone + Oxford Rd new commercial blocks
SUPPRESS_2004_ZONES = list(POST_2004_BBS) + [
    (-95, -885, -55, -840),   # New tower on Chandos Hall site
    (-290, -295, -120, -105), # Entire MECD / Nancy Rothwell demolition zone
    (-495, -25, -240, 112),   # AMBS / Hyatt / Precinct redevelopment zone
    (-165, 90, -45, 165),     # University Place / Jean McFarlane
    (-140, 328, -68, 385),    # Alan Gilbert LC
    (-90, -80, 115, 70),      # Alan Turing / NGI / Royce Hub (was Booth St East surface car park!)
]

def pt_in_box(px, py, b):
    return b[0] <= px <= b[2] and b[1] <= py <= b[3]

# ------------------------------------------------------------------------------
# 2. Coordinate projection helper (North-Up vs Horizontal 90-CCW)
# ------------------------------------------------------------------------------
# North-Up: (X_svg, Y_svg) = (x, y)   [North = -Y, East = +X]
# Horizontal 90-CCW: North points strictly LEFT (-X_svg), South points RIGHT (+X_svg),
#                    East points UP (-Y_svg), West points DOWN (+Y_svg)!
#   Wait: check handness! In screen coords (Y down):
#     North-Up vector: East = (+1, 0), South = (0, +1).
#     Rotate 90 deg CCW in screen coords (x' = y, y' = -x):
#       North (0, -1) -> (-1, 0) = LEFT!
#       South (0, +1) -> (+1, 0) = RIGHT!
#       East  (+1, 0) -> (0, -1) = UP!
#       West  (-1, 0) -> (0, +1) = DOWN!
#   Let's check determinant: [[0, 1], [-1, 0]] -> det = +1 (pure rigid rotation, ZERO mirroring!!).
def proj_pt(x, y, horiz=False):
    return (y, -x) if horiz else (x, y)

def proj_ring(pts, horiz=False):
    return [proj_pt(p[0], p[1], horiz) for p in pts]

# ------------------------------------------------------------------------------
# 3. Clean label layout engine with leader-line callouts & zero overlap
# ------------------------------------------------------------------------------
def place_labels(callouts, vx0, vy0, vw, vh, fsize=23.5, pad=4.0, reserved_boxes=None, horiz_gallery=False):
    """callouts = [(anchor_x, anchor_y, text, accent_color, side_pref, style), ...]
    Places clean white-backed pill labels with subtle leader lines and collision avoidance.
    When horiz_gallery=True, pushes pills cleanly into top/bottom gallery bands so ZERO labels cover buildings."""
    placed_boxes = list(reserved_boxes or [])
    out_svg = []
    for ax, ay, txt, col, pref, style in callouts:
        tw = est_text_w(txt, fsize) + fsize * 0.95
        th = fsize * 1.46
        if horiz_gallery:
            # pref is ('TOP' or 'BOT', target_x_offset, row_idx) -> place cleanly in top/bottom open margin!
            band, dx_pref, row_i = pref
            if band == "TOP":
                ys = [vy0 + 28 + row_i * (th + 9), vy0 + 28, vy0 + 28 + (th + 9), vy0 + 28 + 2*(th + 9)]
            else:
                ys = [vy0 + vh - 28 - row_i * (th + 9), vy0 + vh - 28, vy0 + vh - 28 - (th + 9), vy0 + vh - 28 - 2*(th + 9)]
            cands = []
            for ty in ys:
                for sx in (0, 35, -35, 75, -75, 120, -120, 165, -165):
                    cands.append((dx_pref + sx, ty - ay))
        elif isinstance(pref, tuple):
            cands = [pref, (pref[0]*1.18, pref[1]), (pref[0], pref[1]-th*1.25), (pref[0], pref[1]+th*1.25),
                     (pref[0], pref[1]-th*2.4), (pref[0], pref[1]+th*2.4), (pref[0]*1.32, pref[1]-th*1.2), (pref[0]*1.32, pref[1]+th*1.2)]
        else:
            d1 = 78.0 if vw > 1800 else 58.0
            d2 = 128.0 if vw > 1800 else 94.0
            pref_map = {
                "W":  [(-d1-tw/2, 0), (-d2-tw/2, -22), (-d2-tw/2, 22)],
                "E":  [(d1+tw/2, 0), (d2+tw/2, -22), (d2+tw/2, 22)],
                "N":  [(0, -d1*0.65), (-55, -d1*0.85), (55, -d1*0.85)],
                "S":  [(0, d1*0.65), (-55, d1*0.85), (55, d1*0.85)],
            }
            cands = pref_map.get(pref, pref_map["E"]) + [(-d2-tw/2, 0), (d2+tw/2, 0)]

        chosen = None
        for dx, dy in cands:
            lx = ax + dx
            ly = ay + dy
            bx0, by0, bx1, by1 = lx - tw / 2, ly - th / 2, lx + tw / 2, ly + th / 2
            if bx0 < vx0 + 12 or bx1 > vx0 + vw - 12 or by0 < vy0 + 10 or by1 > vy0 + vh - 10:
                continue
            if not any(boxes_overlap((bx0, by0, bx1, by1), pb, pad) for pb in placed_boxes):
                chosen = (lx, ly, bx0, by0, bx1, by1)
                break
        if chosen is None and not horiz_gallery:
            dx, dy = cands[0]
            for step in range(1, 16):
                for sgn in (1, -1):
                    lx = max(vx0 + 14 + tw/2, min(vx0 + vw - 14 - tw/2, ax + dx))
                    ly = max(vy0 + 12 + th/2, min(vy0 + vh - 12 - th/2, ay + dy + sgn * step * (th * 0.65)))
                    bx0, by0, bx1, by1 = lx - tw / 2, ly - th / 2, lx + tw / 2, ly + th / 2
                    if not any(boxes_overlap((bx0, by0, bx1, by1), pb, pad) for pb in placed_boxes):
                        chosen = (lx, ly, bx0, by0, bx1, by1)
                        break
                if chosen: break
        if chosen is None:
            continue
        lx, ly, bx0, by0, bx1, by1 = chosen
        placed_boxes.append((bx0, by0, bx1, by1))

        ex = max(bx0, min(bx1, ax))
        ey = max(by0, min(by1, ay))
        dist = math.hypot(ex - ax, ey - ay)
        if dist > 6.0:
            out_svg.append(
                f'<line x1="{fmt(ax)}" y1="{fmt(ay)}" x2="{fmt(ex)}" y2="{fmt(ey)}" '
                f'stroke="#233744" stroke-width="{fmt(fsize*0.07)}" opacity="0.58"/>'
                f'<circle cx="{fmt(ax)}" cy="{fmt(ay)}" r="{fmt(fsize*0.15)}" fill="{col}" stroke="#FAF8F2" stroke-width="{fmt(fsize*0.075)}"/>'
            )
        bg = "#FFFBF4" if style == "dem" else "#FDFCF8"
        bdr = col if style in ("dem", "new") else "#B4ACA0"
        dash = f' stroke-dasharray="{fmt(fsize*0.18)},{fmt(fsize*0.12)}"' if style == "dem" else ""
        dot_x = bx0 + fsize * 0.36
        out_svg.append(
            f'<rect x="{fmt(bx0)}" y="{fmt(by0)}" width="{fmt(tw)}" height="{fmt(th)}" rx="{fmt(fsize*0.22)}" '
            f'fill="{bg}" fill-opacity="0.94" stroke="{bdr}" stroke-width="{fmt(fsize*0.075)}"{dash}/>'
            f'<circle cx="{fmt(dot_x)}" cy="{fmt(ly)}" r="{fmt(fsize*0.14)}" fill="{col}"/>'
            f'<text x="{fmt(dot_x + fsize*0.30)}" y="{fmt(ly + fsize*0.34)}" font-size="{fmt(fsize)}" '
            f'font-weight="600" fill="#182B38">{escape(txt)}</text>'
        )
    return "\n".join(out_svg)

# ------------------------------------------------------------------------------
# 4. Master SVG Renderer
# ------------------------------------------------------------------------------
def render_map_svg(
    site_id, vx0, vy0, vw, vh, mode, horiz=False,
    show_grid=True, grid_cols="ABCDEF", grid_rows="123456",
    callouts=None, road_labels=None, ctx_landmarks=None,
    label_fsize=24.0
):
    """
    mode:
      'pre2004'  : VUM + UMIST joint 2004 with dual-hue boundaries
      'post2026' : UoM 2026 unified with Sister outline
      'umist'    : UMIST 2004 standalone
      'vum'      : VUM 2004 standalone
      'uom'      : UoM 2026 standalone
    """
    is_2004 = mode in ("pre2004", "umist", "vum")
    vbb = (vx0 - 40, vy0 - 40, vx0 + vw + 40, vy0 + vh + 40)

    def in_view(bb):
        if not horiz:
            return boxes_overlap(bb, vbb)
        # Transform metric bbox corners to horiz
        rbb = (bb[1], -bb[2], bb[3], -bb[0])
        return boxes_overlap(rbb, vbb)

    # Active buildings to draw
    # Build ordered list: (uid, item_dict, geom_dict, school_tag, hatch_type)
    active = []
    if mode == "pre2004":
        # Draw VUM first, then UMIST (skip duplicate shared buildings already drawn by VUM: U26/U29/U31!)
        for vid, item in VUM_ITEMS.items():
            if vid in VUM_GEOMS:
                ht = "shared" if item.get("shared") else None
                active.append((vid, item, VUM_GEOMS[vid], "VUM", ht))
        for uid, item in UMIST_ITEMS.items():
            if uid in ("U26", "U29", "U31"):
                continue  # already drawn as shared V52, V59, V33+V55!
            ht = "shared" if item.get("shared") else None
            active.append((uid, item, UMIST_GEOMS[uid], "UMIST", ht))
    elif mode == "umist":
        for uid, item in UMIST_ITEMS.items():
            ht = "shared" if item.get("shared") else None
            active.append((uid, item, UMIST_GEOMS[uid], "UMIST", ht))
    elif mode == "vum":
        for vid, item in VUM_ITEMS.items():
            if vid in VUM_GEOMS:
                ht = "shared" if item.get("shared") else None
                active.append((vid, item, VUM_GEOMS[vid], "VUM", ht))
    elif mode in ("post2026", "uom"):
        for mid, item in UOM_ITEMS.items():
            if mid in UOM_GEOMS:
                ht = "sister" if mid in ("M80", "M81") else None
                active.append((mid, item, UOM_GEOMS[mid], "UOM", ht))

    # Active bboxes to filter overlapping gray OSM background buildings
    active_bbs = [get_geom_bbox(g) for _, _, g, _, _ in active]

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" data-site="{site_id}" '
        f'viewBox="{fmt(vx0)} {fmt(vy0)} {fmt(vw)} {fmt(vh)}" '
        f'stroke-linejoin="round" stroke-linecap="round" fill-rule="evenodd" '
        f'preserveAspectRatio="xMidYMid meet">'
    ]
    # Hatch patterns
    parts.append(f"""<defs>
  <pattern id="ht-sister-{site_id}" width="11" height="11" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
    <line x1="0" y1="0" x2="0" y2="11" stroke="#FAF8F2" stroke-width="2.6" opacity="0.72"/>
  </pattern>
  <pattern id="ht-shared-{site_id}" width="12" height="12" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)">
    <line x1="0" y1="0" x2="0" y2="12" stroke="#FFFFFF" stroke-width="2.2" opacity="0.62"/>
  </pattern>
  <pattern id="ht-joint-zone-{site_id}" width="16" height="16" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
    <line x1="0" y1="0" x2="0" y2="16" stroke="#145A8E" stroke-width="1.6" opacity="0.22"/>
    <line x1="8" y1="0" x2="8" y2="16" stroke="#B8342A" stroke-width="1.6" opacity="0.22"/>
  </pattern>
  <pattern id="ht-sister-zone-{site_id}" width="18" height="18" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)">
    <line x1="0" y1="0" x2="0" y2="18" stroke="#7A6A55" stroke-width="1.4" opacity="0.20"/>
  </pattern>
</defs>""")

    # 1. Parchment Ground
    parts.append(f'<rect x="{fmt(vx0-20)}" y="{fmt(vy0-20)}" width="{fmt(vw+40)}" height="{fmt(vh+40)}" fill="#F4F1EA"/>')

    # 2. Parks & Green Spaces
    park_ds = []
    for op, ip, bb, ar, _ in BASE["park"]:
        if not in_view(bb): continue
        d = "".join(ring_to_d(proj_ring(r, horiz), True, 1.8) for r in op + ip)
        if d: park_ds.append(d)
    if park_ds:
        parts.append('<path class="parks" fill="#C9DCBF" stroke="#B6CCA9" stroke-width="0.9" d="' + "".join(park_ds) + '"/>')

    # 3. Campus Territory Halo Fills (BELOW roads & buildings for clean Swiss cartography!)
    def bnd_d(pts):
        return ring_to_d(proj_ring(pts, horiz), True, 0.5)

    if mode == "pre2004":
        parts.append(f'<path class="zone-vum-fill" d="{bnd_d(BOUNDS["vum_main"])}" fill="#C63D2F" fill-opacity="0.075"/>')
        parts.append(f'<path class="zone-umist-fill" d="{bnd_d(BOUNDS["umist_north"])}" fill="#145A8E" fill-opacity="0.095"/>')
        parts.append(f'<path class="zone-umist-fill" d="{bnd_d(BOUNDS["umist_south"])}" fill="#145A8E" fill-opacity="0.085"/>')
        parts.append(f'<path class="zone-joint-fill" d="{bnd_d(BOUNDS["joint_interface"])}" fill="url(#ht-joint-zone-{site_id})"/>')
    elif mode == "umist":
        parts.append(f'<path class="zone-umist-fill" d="{bnd_d(BOUNDS["umist_north"])}" fill="#145A8E" fill-opacity="0.095"/>')
        parts.append(f'<path class="zone-umist-fill" d="{bnd_d(BOUNDS["umist_south"])}" fill="#145A8E" fill-opacity="0.085"/>')
    elif mode == "vum":
        parts.append(f'<path class="zone-vum-fill" d="{bnd_d(BOUNDS["vum_main"])}" fill="#C63D2F" fill-opacity="0.075"/>')
    elif mode in ("post2026", "uom"):
        parts.append(f'<path class="zone-uom-fill" d="{bnd_d(BOUNDS["uom_2026_main"])}" fill="#6B4E91" fill-opacity="0.055"/>')
        parts.append(f'<path class="zone-sister-fill" d="{bnd_d(BOUNDS["sister_2026"])}" fill="url(#ht-sister-zone-{site_id})"/>')

    # 4. Water & Canals (Rochdale Canal & River Medlock)
    w_ds = []
    for op, ip, bb, ar, _ in BASE["water"]:
        if not in_view(bb): continue
        d = "".join(ring_to_d(proj_ring(r, horiz), True, 1.5) for r in op + ip)
        if d: w_ds.append(d)
    if w_ds:
        parts.append('<path fill="#B3D1DC" stroke="#8FB7C7" stroke-width="1.0" d="' + "".join(w_ds) + '"/>')
    c_ds = [ring_to_d(proj_ring(pts, horiz), False, 2.0) for pts, bb, _ in BASE["canal"] if in_view(bb)]
    if c_ds:
        parts.append('<path fill="none" stroke="#9AC3D4" stroke-width="6.5" d="' + "".join(c_ds) + '"/>')

    # 5. Paths, Railways & Roads (with crisp architectural road casing!)
    path_ds = [ring_to_d(proj_ring(pts, horiz), False, 2.5) for pts, bb, _ in BASE["path"] if in_view(bb)]
    if path_ds:
        parts.append('<path fill="none" stroke="#DDD8CD" stroke-width="1.8" d="' + "".join(path_ds) + '"/>')

    rail_ds = [ring_to_d(proj_ring(pts, horiz), False, 2.5) for pts, bb, _ in BASE["rail"] if in_view(bb)]
    if rail_ds:
        parts.append('<path fill="none" stroke="#B7BCBF" stroke-width="4.4" d="' + "".join(rail_ds) + '"/>')
        parts.append('<path fill="none" stroke="#F6F5F1" stroke-width="1.8" stroke-dasharray="7,6" d="' + "".join(rail_ds) + '"/>')

    for rk, sw_out, sw_in, c_out, c_in in [
        ("drive",   5.6,  3.8, "#D6D1C6", "#FCFBF8"),
        ("road",    9.2,  6.8, "#CBC7BC", "#FFFFFF"),
        ("bigroad", 13.5, 10.6, "#BDC2C2", "#FFFFFF"),
        ("axis",    16.2, 12.8, "#93AAB8", "#FFFFFF"),
    ]:
        rds = [ring_to_d(proj_ring(pts, horiz), False, 2.0) for pts, bb, _ in BASE[rk] if in_view(bb)]
        if rds:
            ds_all = "".join(rds)
            parts.append(f'<path fill="none" stroke="{c_out}" stroke-width="{sw_out}" d="{ds_all}"/>')
            parts.append(f'<path fill="none" stroke="{c_in}" stroke-width="{sw_in}" d="{ds_all}"/>')

    # 6. Background Urban Context Buildings (filtering out active campus buildings & post-2004 new builds in 2004 mode!)
    bg_ds = []
    for op, ip, bb, ar, bnam in BASE["bld"]:
        if not in_view(bb): continue
        cx = (bb[0] + bb[2]) * 0.5
        cy = (bb[1] + bb[3]) * 0.5
        # Skip if centroid falls inside an active building bbox (approximate clean cutout)
        if any(pt_in_box(cx, cy, ab) for ab in active_bbs):
            continue
        if is_2004 and any(pt_in_box(cx, cy, sb) for sb in SUPPRESS_2004_ZONES):
            continue
        d = "".join(ring_to_d(proj_ring(r, horiz), True, 1.5) for r in op + ip)
        if d: bg_ds.append(d)
    if bg_ds:
        parts.append('<path class="bg-blds" fill="#DCD8CE" stroke="#C4BFB3" stroke-width="0.9" d="' + "".join(bg_ds) + '"/>')

    # 7. Sports Pitches (subtle green tint)
    pitch_ds = []
    for op, ip, bb, ar, _ in BASE["pitch"]:
        if not in_view(bb) or ar > 40000 or ar < 80: continue
        d = "".join(ring_to_d(proj_ring(r, horiz), True, 1.5) for r in op + ip)
        if d: pitch_ds.append(d)
    if pitch_ds:
        parts.append('<path fill="#A6C892" stroke="#6E9D53" stroke-width="1.2" opacity="0.72" d="' + "".join(pitch_ds) + '"/>')

    # 8. Active Campus Buildings (7-Category Functional Color System!)
    parts.append('<g class="campus-bld">')
    for bid, item, geom, stag, htype in active:
        fill_c, stroke_c, _ = CAT_COLORS[item["cat"]]
        d = "".join(ring_to_d(proj_ring(r, horiz), True, 0.7) for r in geom["outers"] + geom["inners"])
        if not d: continue
        # Slight visual highlight stroke for demolished buildings? Keep crisp dark category stroke;
        # add hatch overlay for Sister (M80/M81) or Shared VUM/UMIST facilities!
        title_txt = f"{bid} {item['name']} ({item['cat']}, 约{item['val']:,}㎡)"
        parts.append(f'<g class="building" data-id="{bid}" data-zone="{item["cat"]}" data-school="{stag}">')
        parts.append(f'<title>{escape(title_txt)}</title>')
        parts.append(f'<path d="{d}" fill="{fill_c}" stroke="{stroke_c}" stroke-width="1.6"/>')
        if htype == "sister":
            parts.append(f'<path d="{d}" fill="url(#ht-sister-{site_id})" stroke="{stroke_c}" stroke-width="1.4"/>')
        elif htype == "shared" and mode == "pre2004":
            parts.append(f'<path d="{d}" fill="url(#ht-shared-{site_id})" stroke="#1C2A35" stroke-width="1.7"/>')
        parts.append('</g>')
    parts.append('</g>')

    # 9. Crisp Territory Boundary Strokes (ON TOP of roads & fills so VUM vs UMIST borders pop unmistakably!)
    parts.append('<g class="campus-boundaries" fill="none">')
    if mode == "pre2004":
        # VUM Crimson Boundary
        parts.append(f'<path d="{bnd_d(BOUNDS["vum_main"])}" stroke="#FFFFFF" stroke-width="7.2" opacity="0.75"/>')
        parts.append(f'<path d="{bnd_d(BOUNDS["vum_main"])}" stroke="#B8342A" stroke-width="4.0" stroke-dasharray="16,7"/>')
        # UMIST Cobalt Boundary (North + South)
        for bk in ("umist_north", "umist_south"):
            parts.append(f'<path d="{bnd_d(BOUNDS[bk])}" stroke="#FFFFFF" stroke-width="7.2" opacity="0.75"/>')
            parts.append(f'<path d="{bnd_d(BOUNDS[bk])}" stroke="#145A8E" stroke-width="4.0"/>')
        # Joint Interface Zone subtle outline
        parts.append(f'<path d="{bnd_d(BOUNDS["joint_interface"])}" stroke="#593B6E" stroke-width="2.4" stroke-dasharray="5,5" opacity="0.85"/>')
    elif mode == "umist":
        for bk in ("umist_north", "umist_south"):
            parts.append(f'<path d="{bnd_d(BOUNDS[bk])}" stroke="#FFFFFF" stroke-width="6.5" opacity="0.72"/>')
            parts.append(f'<path d="{bnd_d(BOUNDS[bk])}" stroke="#145A8E" stroke-width="3.6"/>')
    elif mode == "vum":
        parts.append(f'<path d="{bnd_d(BOUNDS["vum_main"])}" stroke="#FFFFFF" stroke-width="6.5" opacity="0.72"/>')
        parts.append(f'<path d="{bnd_d(BOUNDS["vum_main"])}" stroke="#B8342A" stroke-width="3.6" stroke-dasharray="14,6"/>')
    elif mode in ("post2026", "uom"):
        parts.append(f'<path d="{bnd_d(BOUNDS["uom_2026_main"])}" stroke="#FFFFFF" stroke-width="6.2" opacity="0.68"/>')
        parts.append(f'<path d="{bnd_d(BOUNDS["uom_2026_main"])}" stroke="#6B4E91" stroke-width="3.4" stroke-dasharray="16,7"/>')
        parts.append(f'<path d="{bnd_d(BOUNDS["sister_2026"])}" stroke="#FFFFFF" stroke-width="5.6" opacity="0.72"/>')
        parts.append(f'<path d="{bnd_d(BOUNDS["sister_2026"])}" stroke="#7A6A55" stroke-width="3.0" stroke-dasharray="9,6"/>')
    parts.append('</g>')

    # 10. Subtle Grid Crosshairs (matching Manchester final aesthetic!)
    if show_grid and not horiz:
        nc, nr = len(grid_cols), len(grid_rows)
        cw, ch = vw / nc, vh / nr
        gparts = ['<g class="grid-cross" stroke="#8DA0A8" stroke-width="1.2" opacity="0.55">']
        for i in range(1, nc):
            for j in range(1, nr):
                gx, gy = vx0 + i * cw, vy0 + j * ch
                gparts.append(f'<line x1="{fmt(gx-8)}" y1="{fmt(gy)}" x2="{fmt(gx+8)}" y2="{fmt(gy)}"/>')
                gparts.append(f'<line x1="{fmt(gx)}" y1="{fmt(gy-8)}" x2="{fmt(gx)}" y2="{fmt(gy+8)}"/>')
        gparts.append('</g>')
        parts.append("".join(gparts))
    elif show_grid and horiz:
        # Vertical 300 m dashed alignment lines for exact top-to-bottom visual scanning!
        gparts = ['<g class="grid-vert" stroke="#8DA0A8" stroke-width="1.1" stroke-dasharray="5,6" opacity="0.5">']
        for gx in range(int(vx0) + 300, int(vx0 + vw), 300):
            gparts.append(f'<line x1="{gx}" y1="{fmt(vy0)}" x2="{gx}" y2="{fmt(vy0+vh)}"/>')
        gparts.append('</g>')
        parts.append("".join(gparts))

    # 11. Road & Urban Context Landmark Annotations
    if road_labels:
        rparts = ['<g class="road-lbls" font-weight="600" fill="#5D6F7A">']
        for rx, ry, rtxt, rang, rsz in road_labels:
            px, py = proj_pt(rx, ry, horiz)
            ang = rang - 90 if horiz else rang
            if ang < -90: ang += 180
            if ang > 90: ang -= 180
            rparts.append(
                f'<text transform="translate({fmt(px)},{fmt(py)}) rotate({ang})" text-anchor="middle" '
                f'font-size="{rsz}" stroke="#F4F1EA" stroke-width="{fmt(rsz*0.24)}" paint-order="stroke">{escape(rtxt)}</text>'
            )
        rparts.append('</g>')
        parts.append("".join(rparts))

    reserved_boxes = []
    if ctx_landmarks:
        cparts = ['<g class="ctx-lm">']
        fs_ctx = label_fsize * 0.88
        for lx, ly, ltxt, lcol, is_badge in ctx_landmarks:
            px, py = proj_pt(lx, ly, horiz)
            if is_badge:
                bw = est_text_w(ltxt, fs_ctx * 1.06) + fs_ctx * 1.2
                bh = fs_ctx * 1.65
                reserved_boxes.append((px - bw/2 - 6, py - bh/2 - 6, px + bw/2 + 6, py + bh/2 + 6))
                cparts.append(
                    f'<rect x="{fmt(px - bw/2)}" y="{fmt(py - bh/2)}" width="{fmt(bw)}" height="{fmt(bh)}" rx="{fmt(fs_ctx*0.3)}" '
                    f'fill="{lcol}" fill-opacity="0.94" stroke="#FFFFFF" stroke-width="1.6"/>'
                    f'<text x="{fmt(px)}" y="{fmt(py + fs_ctx*0.38)}" text-anchor="middle" font-size="{fmt(fs_ctx*1.02)}" '
                    f'font-weight="700" fill="#FFFFFF">{escape(ltxt)}</text>'
                )
            else:
                r = fs_ctx * 0.24
                tw_lm = est_text_w(ltxt, fs_ctx)
                reserved_boxes.append((px - r - 4, py - fs_ctx*0.7, px + r*2 + tw_lm + 6, py + fs_ctx*0.6))
                cparts.append(
                    f'<polygon points="{fmt(px)},{fmt(py-r)} {fmt(px+r)},{fmt(py)} {fmt(px)},{fmt(py+r)} {fmt(px-r)},{fmt(py)}" '
                    f'fill="#FAF8F2" stroke="#62717A" stroke-width="1.6"/>'
                    f'<text x="{fmt(px + r*1.7)}" y="{fmt(py + fs_ctx*0.32)}" font-size="{fmt(fs_ctx)}" font-weight="600" '
                    f'fill="#566773" stroke="#F4F1EA" stroke-width="{fmt(fs_ctx*0.24)}" paint-order="stroke">{escape(ltxt)}</text>'
                )
        cparts.append('</g>')
        parts.append("".join(cparts))

    # 12. Building Callout Labels
    if callouts:
        proj_callouts = []
        for cid, txt, pref, style in callouts:
            if cid in UOM_ITEMS:
                it = UOM_ITEMS[cid]
            elif cid in VUM_ITEMS:
                it = VUM_ITEMS[cid]
            elif cid in UMIST_ITEMS:
                it = UMIST_ITEMS[cid]
            else:
                continue
            ax, ay = proj_pt(it["cx"], it["cy"], horiz)
            col = CAT_COLORS[it["cat"]][0]
            proj_callouts.append((ax, ay, txt, col, pref, style))
        parts.append('<g class="bld-labels">')
        parts.append(place_labels(proj_callouts, vx0, vy0, vw, vh, fsize=label_fsize,
                                  reserved_boxes=reserved_boxes, horiz_gallery=horiz))
        parts.append('</g>')

    parts.append('</svg>')
    out_path = f"{SVG_DIR}/{site_id}.svg"
    open(out_path, "w", encoding="utf-8").write("\n".join(parts))
    print(f"Rendered {out_path} ({os.path.getsize(out_path):,} bytes)")

# ------------------------------------------------------------------------------
# 5. Define Curated Label Sets for Each View (Balanced, Zero Clutter!)
# ------------------------------------------------------------------------------
ROAD_LABELS_MAIN = [
    (-285, -455, "Mancunian Way A57(M)", -15, 22),
    (-228,  -35, "Oxford Road", 66, 22),
    ( -40,  495, "Oxford Road", 66, 22),
    ( 195, -245, "Upper Brook St", 61, 21),
    (-195, -805, "Sackville St", 66, 20),
    (  88, -815, "London Rd", 61, 20),
    (-355,  320, "Higher Cambridge St", 86, 19),
    ( 195,  945, "Whitworth Park", 0, 22),
]

CTX_PRE_2004 = [
    (  85, -995, "Manchester Piccadilly", "#566773", False),
    (-635, -755, "Oxford Road Stn", "#566773", False),
    (-635, -295, "MMU (All Saints)", "#566773", False),
    (-485,  -48, "RNCM", "#566773", False),
    ( 355,  645, "Manchester Royal Infirmary (NHS)", "#566773", False),
    ( 525, -860, "UMIST 校园边界 (~2004)", "#145A8E", True),
    ( 635,  320, "VUM 校园边界 (~2004)", "#B8342A", True),
    (-760, -148, "双校共建/共享区", "#593B6E", True),
]

CTX_POST_2026 = [
    (  85, -995, "Manchester Piccadilly", "#566773", False),
    (-635, -755, "Oxford Road Stn", "#566773", False),
    (-635, -295, "MMU (All Saints)", "#566773", False),
    (-485,  -48, "RNCM", "#566773", False),
    ( 355,  645, "Manchester Royal Infirmary (NHS)", "#566773", False),
    ( 565, -860, "Sister 创新区（原 UMIST 北区）", "#7A6A55", True),
    ( 655,  320, "曼大整合主校园边界 (2026)", "#6B4E91", True),
]

# Pre-2004 callouts (explicitly highlighting both surviving & demolished iconic 2004 buildings!)
CALLOUTS_PRE_NORTH = [
    # UMIST North
    ("U01", "UMIST Main Bldg (#3)", (-340, -18), "std"),
    ("U06", "Chandos Hall [2018拆]", (275, -28), "dem"),
    ("U10", "Barnes Wallis & Wright Robinson", (315, -5), "std"),
    ("U14", "Renold Building (#14)", (-325, -45), "std"),
    ("U12", "The Mill (#9)", (325, 10), "std"),
    ("U17", "Weston Hall & Conf. Ctr", (-335, -18), "std"),
    ("U16", "Pariser Building (#13)", (375, 25), "std"),
    ("U22", "Maths & Social Sciences 15F", (305, 58), "std"),
    ("U19", "George Begg Bldg (#17)", (-340, 18), "std"),
    ("U20", "Faraday & Chem UG [部分拆]", (335, 82), "dem"),
    ("U21", "Ferranti Bldg (HV Lab)", (345, 118), "std"),
    # UMIST South & Shared Transition Zone
    ("U23", "Sugden Sports Centre", (-315, -30), "std"),
    ("U25", "Grosvenor Place [2015拆]", (-345, 12), "dem"),
    ("U26", "Materials Science [联合·拆]", (340, -20), "dem"),
    ("U28", "Bowden Court & Ronson [拆]", (360, 15), "dem"),
    ("V59", "Aquatics Centre [共享]", (-345, 18), "std"),
    ("U30", "Man. School of Management", (-360, 35), "std"),
    ("V33", "Crawford House [共享]", (350, -32), "std"),
    # VUM Oxford Road
    ("V01", "Old Business School [拆]", (-335, 5), "dem"),
    ("V02", "Precinct Centre [2015拆]", (-360, 42), "dem"),
    ("V35", "Kilburn Building", (365, -22), "std"),
    ("V37", "Maths Tower 21F [2005拆]", (365, 5), "dem"),
    ("V38", "Linac Bldg [2006拆]", (355, 38), "dem"),
    ("V03", "Architecture & Planning", (-330, 12), "std"),
    ("V09", "Manchester Museum", (-385, 24), "std"),
    ("V11", "John Owens Building", (-395, 42), "std"),
    ("V41", "Schuster Building (Physics)", (335, 48), "std"),
    ("V42", "Simon Building (VUM Eng)", (355, 55), "std"),
    ("V44", "Chemistry Building", (325, 36), "std"),
    ("V19", "Main Library (#18/#19)", (-355, 22), "std"),
    ("V20", "Refectory & Moberly [2006拆]", (385, 12), "dem"),
    ("V18", "McDougall Sports Centre", (-240, 30), "std"),
    ("V24", "Arts Bldg (现 Samuel Alex.)", (-395, 45), "std"),
    ("V25", "VUM Students' Union", (360, 38), "std"),
    ("V49", "Stopford Building (Medical)", (345, 25), "std"),
    ("V27", "Humanities (现 Ellen Wilk.)", (-395, 52), "std"),
    ("V31", "Whitworth Park Residences", (-345, 40), "std"),
    ("V32", "Whitworth Art Gallery", (-350, 28), "std"),
]

# Post-2026 callouts (highlighting major post-merger new builds & retained landmarks!)
CALLOUTS_POST_NORTH = [
    ("M80", "Sackville St Bldg [Sister]", (-345, -18), "std"),
    ("M81", "Renold Building [Sister]", (330, -20), "std"),
    ("M01", "Weston Hall & Conf. Ctr", (-335, -18), "std"),
    ("M03", "John Garside (MIB · 2006新)", (-325, 12), "new"),
    ("M05", "Masdar Bldg (GEIC · 2018新)", (335, -8), "new"),
    ("M06", "Sugden Sports (扩建)", (-320, -28), "std"),
    ("M08", "Nancy Rothwell (MECD · 2022新)", (340, -18), "new"),
    ("M09", "Engineering Bldg B (2022新)", (330, 22), "new"),
    ("M82", "Manchester Aquatics Centre", (-345, 10), "std"),
    ("M12", "Alliance MBS (2019重建)", (-345, 8), "new"),
    ("M69", "National Graphene Inst. (2015新)", (345, -24), "new"),
    ("M78", "Royce Hub Bldg (2020新)", (355, 5), "new"),
    ("M27", "Alan Turing Bldg (2007新)", (350, 38), "new"),
    ("M17", "Arthur Lewis Bldg (2007新)", (-370, 25), "new"),
    ("M18", "University Place (2008新)", (385, 52), "new"),
    ("M25", "Manchester Museum", (-395, 18), "std"),
    ("M29", "John Owens Building", (-395, 42), "std"),
    ("M35", "Schuster Building", (360, 48), "std"),
    ("M41", "Chemistry Building", (325, 25), "std"),
    ("M36", "Main Library", (-360, 20), "std"),
    ("M43", "Alan Gilbert LC (2012新)", (395, 28), "new"),
    ("M51", "Michael Smith Bldg (2005新)", (330, 15), "new"),
    ("M65", "Core Tech Facility (2005新)", (320, 40), "new"),
    ("M47", "Samuel Alexander Bldg", (-395, 38), "std"),
    ("M48", "Unified Students' Union", (375, 42), "std"),
    ("M59", "Stopford Building", (355, 35), "std"),
    ("M62", "Whitworth Park Halls", (-350, 38), "std"),
    ("M64", "The Whitworth", (-350, 25), "std"),
    ("M74", "Brook Hall (Victoria Park)", (-240, 28), "std"),
]

# Horizontal corridor callouts — strictly placed in TOP (East margin) and BOTTOM (West margin) galleries
# so ZERO labels overlap ANY building footprint! Format: (id, label, ('TOP'|'BOT', x_offset, row_idx), style)
CALLOUTS_PRE_HORIZ = [
    # TOP Gallery (East side of corridor: left-to-right = North-to-South!)
    ("U06", "Chandos 16F [拆]", ("TOP", -45, 0), "dem"),
    ("U10", "Barnes Wallis & Wright Rob.", ("TOP", 5, 1), "std"),
    ("U12", "The Mill 化工", ("TOP", 15, 0), "std"),
    ("U16", "Pariser 土木", ("TOP", 65, 2), "std"),
    ("U22", "M&SS 15F 塔楼", ("TOP", 115, 1), "std"),
    ("U20", "Faraday & 化学 [拆]", ("TOP", 90, 0), "dem"),
    ("U21", "Ferranti 高压", ("TOP", 195, 2), "std"),
    ("U26", "材料科学中心 [联合·拆]", ("TOP", -15, 0), "dem"),
    ("U28", "Bowden & Ronson [拆]", ("TOP", 15, 1), "dem"),
    ("V33", "Crawford House [共享]", ("TOP", -20, 0), "std"),
    ("V35", "Kilburn 计算机", ("TOP", 20, 1), "std"),
    ("V37", "21层数学塔楼 [2005拆]", ("TOP", 35, 0), "dem"),
    ("V38", "Linac 楼 [2006拆]", ("TOP", 105, 2), "dem"),
    ("V41", "Schuster 物理", ("TOP", 175, 1), "std"),
    ("V42", "Simon 原VUM工学院", ("TOP", 125, 0), "std"),
    ("V44", "化学楼", ("TOP", 265, 2), "std"),
    ("V20", "主食堂 & Moberly [拆]", ("TOP", 120, 1), "dem"),
    ("V49", "Stopford 医学院", ("TOP", 150, 0), "std"),
    ("V31", "Whitworth Park 宿舍", ("TOP", 120, 1), "std"),
    ("V32", "惠特沃思美术馆", ("TOP", 95, 0), "std"),
    # BOTTOM Gallery (West side of corridor: left-to-right = North-to-South!)
    ("U01", "UMIST 主楼 (#3)", ("BOT", -60, 0), "std"),
    ("U14", "Renold 阶梯楼", ("BOT", 0, 1), "std"),
    ("U17", "Weston Hall & 会议中心", ("BOT", -15, 0), "std"),
    ("U19", "George Begg 机械", ("BOT", 30, 1), "std"),
    ("U23", "Sugden 体育中心", ("BOT", -25, 0), "std"),
    ("U25", "Grosvenor 公寓 [拆]", ("BOT", -10, 1), "dem"),
    ("V59", "曼彻斯特水上中心 [共享]", ("BOT", -15, 0), "std"),
    ("U30", "UMIST 管理学院", ("BOT", 45, 1), "std"),
    ("V01", "旧商学院 [拆]", ("BOT", 5, 0), "dem"),
    ("V02", "Precinct 天桥 [2015拆]", ("BOT", 95, 1), "dem"),
    ("V03", "建筑与规划楼", ("BOT", 75, 0), "std"),
    ("V11", "John Owens 老四方院", ("BOT", 40, 1), "std"),
    ("V19", "主图书馆 (#18/#19)", ("BOT", -5, 0), "std"),
    ("V18", "McDougall 体育馆", ("BOT", 145, 0), "std"),
    ("V24", "文学院 (现 Samuel Alex.)", ("BOT", 245, 0), "std"),
    ("V27", "人文楼 (现 Ellen Wilk.)", ("BOT", 220, 1), "std"),
]

CALLOUTS_POST_HORIZ = [
    # TOP Gallery (East side: post-merger flagships aligned straight below 2004!)
    ("M81", "Renold [Sister]", ("TOP", -45, 0), "std"),
    ("M05", "Masdar GEIC (2018新)", ("TOP", 30, 0), "new"),
    ("M08", "Nancy Rothwell MECD (2022新)", ("TOP", -10, 0), "new"),
    ("M09", "Engineering Bldg B (新)", ("TOP", 55, 1), "new"),
    ("M69", "国家石墨烯院 NGI (2015新)", ("TOP", 15, 0), "new"),
    ("M78", "Royce Hub (2020新)", ("TOP", 45, 1), "new"),
    ("M27", "Alan Turing (2007新)", ("TOP", 95, 0), "new"),
    ("M18", "University Place (2008新)", ("TOP", 155, 2), "new"),
    ("M35", "Schuster 物理", ("TOP", 225, 1), "std"),
    ("M41", "化学楼", ("TOP", 195, 0), "std"),
    ("M43", "Alan Gilbert LC (2012新)", ("TOP", 130, 1), "new"),
    ("M51", "Michael Smith (2005新)", ("TOP", 250, 0), "new"),
    ("M65", "Core Tech (2005新)", ("TOP", 240, 1), "new"),
    ("M59", "Stopford 医学院", ("TOP", 260, 0), "std"),
    ("M62", "Whitworth Park 宿舍", ("TOP", 120, 1), "std"),
    ("M64", "惠特沃思美术馆", ("TOP", 95, 0), "std"),
    # BOTTOM Gallery (West side)
    ("M80", "Sackville St [Sister]", ("BOT", -60, 0), "std"),
    ("M01", "Weston Hall & 会议中心", ("BOT", -20, 0), "std"),
    ("M03", "John Garside (MIB · 2006新)", ("BOT", 25, 1), "new"),
    ("M06", "Sugden 体育 (扩建)", ("BOT", -25, 0), "std"),
    ("M82", "曼彻斯特水上中心", ("BOT", 0, 0), "std"),
    ("M11", "York St 高压楼 (新)", ("BOT", -15, 1), "new"),
    ("M12", "Alliance MBS (2019重建)", ("BOT", 15, 0), "new"),
    ("M17", "Arthur Lewis (2007新)", ("BOT", 70, 1), "new"),
    ("M29", "John Owens 老四方院", ("BOT", 35, 0), "std"),
    ("M36", "主图书馆", ("BOT", 5, 1), "std"),
    ("M47", "Samuel Alexander", ("BOT", 105, 0), "std"),
    ("M57", "Ellen Wilkinson", ("BOT", 150, 1), "std"),
]

# Standalone 1:8000 solo map callouts
CALLOUTS_UMIST_SOLO = [
    ("U01", "UMIST Main Bldg (#3)", (-250, -15), "std"),
    ("U06", "Chandos Hall 16F", (215, -25), "dem"),
    ("U10", "Barnes Wallis & Wright Rob.", (250, -8), "std"),
    ("U14", "Renold Building (#14)", (-240, -35), "std"),
    ("U12", "The Mill (#9)", (255, 8), "std"),
    ("U17", "Weston Hall & Conf. Ctr", (-240, -12), "std"),
    ("U16", "Pariser Building (#13)", (280, 22), "std"),
    ("U19", "George Begg (#17)", (-240, 18), "std"),
    ("U20", "Faraday & Chem UG", (255, 65), "dem"),
    ("U21", "Ferranti (HV Lab)", (260, 100), "std"),
    ("U22", "Maths & Social Sci 15F", (245, 45), "std"),
    ("U23", "Sugden Sports Centre", (-230, -25), "std"),
    ("U25", "Grosvenor Place", (-250, 12), "dem"),
    ("U26", "Materials Science [联合]", (260, -18), "dem"),
    ("U28", "Bowden Court & Ronson", (265, 22), "dem"),
    ("U29", "Aquatics Centre [共享]", (-240, 18), "std"),
    ("U30", "Man. School of Mgmt", (-250, 38), "std"),
    ("U31", "Crawford House [共享]", (245, 25), "std"),
]

CALLOUTS_VUM_SOLO = [
    ("V59", "Aquatics Centre [共享]", (-260, -10), "std"),
    ("V52", "Materials Science [联合]", (240, -15), "dem"),
    ("V01", "Old Business School", (-240, -15), "dem"),
    ("V02", "Precinct Centre", (-265, 20), "dem"),
    ("V33", "Crawford House [共享]", (265, -25), "std"),
    ("V35", "Kilburn Building", (275, 0), "std"),
    ("V37", "Maths Tower 21F", (275, 28), "dem"),
    ("V03", "Architecture & Planning", (-245, 18), "std"),
    ("V09", "Manchester Museum", (-280, 22), "std"),
    ("V11", "John Owens Building", (-285, 48), "std"),
    ("V41", "Schuster Building", (265, 38), "std"),
    ("V42", "Simon Building (Eng)", (280, 48), "std"),
    ("V44", "Chemistry Building", (255, 25), "std"),
    ("V19", "Main Library (#18/#19)", (-255, 20), "std"),
    ("V20", "Refectory & Moberly", (295, 15), "dem"),
    ("V18", "McDougall Sports Ctr", (-150, 40), "std"),
    ("V24", "Arts Building", (-285, 42), "std"),
    ("V25", "Students' Union", (280, 32), "std"),
    ("V49", "Stopford Building", (260, 22), "std"),
    ("V27", "Humanities Building", (-285, 48), "std"),
    ("V31", "Whitworth Park Halls", (-255, 38), "std"),
    ("V32", "Whitworth Art Gallery", (-255, 22), "std"),
]

CALLOUTS_UOM_SOLO = [
    ("M80", "Sackville St [Sister]", (-265, -18), "std"),
    ("M81", "Renold [Sister]", (310, -18), "std"),
    ("M01", "Weston Hall & Conf.", (-260, -12), "std"),
    ("M03", "John Garside (MIB)", (-255, 15), "new"),
    ("M05", "Masdar (GEIC)", (315, -5), "new"),
    ("M06", "Sugden Sports", (-245, -25), "std"),
    ("M08", "Nancy Rothwell (MECD)", (335, -15), "new"),
    ("M82", "Aquatics Centre", (-265, 12), "std"),
    ("M12", "Alliance MBS", (-265, 10), "new"),
    ("M69", "National Graphene Inst.", (335, -22), "new"),
    ("M78", "Royce Hub", (345, 8), "new"),
    ("M27", "Alan Turing Bldg", (345, 38), "new"),
    ("M18", "University Place", (445, 42), "new"),
    ("M29", "John Owens Bldg", (-290, 42), "std"),
    ("M35", "Schuster Bldg", (405, 58), "std"),
    ("M41", "Chemistry Bldg", (385, 32), "std"),
    ("M36", "Main Library", (-270, 20), "std"),
    ("M43", "Alan Gilbert LC", (465, 22), "new"),
    ("M51", "Michael Smith Bldg", (345, 18), "new"),
    ("M47", "Samuel Alexander", (-290, 38), "std"),
    ("M59", "Stopford Building", (360, 35), "std"),
    ("M62", "Whitworth Park Halls", (-265, 38), "std"),
    ("M64", "The Whitworth", (-265, 22), "std"),
    ("M74", "Brook Hall", (-175, 30), "std"),
]

# ------------------------------------------------------------------------------
# 6. Execute ALL 7 Vector SVG Renders!
# ------------------------------------------------------------------------------
# A. Plate 01: North-Up Side-by-Side Same-Frame (2160 x 2160 m, 1:8000)
render_map_svg("svg_pre2004_north", -1080, -1080, 2160, 2160, "pre2004", horiz=False,
               callouts=CALLOUTS_PRE_NORTH, road_labels=ROAD_LABELS_MAIN, ctx_landmarks=CTX_PRE_2004, label_fsize=22.5)
render_map_svg("svg_post2026_north", -1080, -1080, 2160, 2160, "post2026", horiz=False,
               callouts=CALLOUTS_POST_NORTH, road_labels=ROAD_LABELS_MAIN, ctx_landmarks=CTX_POST_2026, label_fsize=22.5)

# B. Plate 02: Horizontal 90-CCW Stacked Same-Frame (2400 x 930 m, 1:6000)
#    In horiz coords: X = y_metric in [-1140, +1260] (span 2400 m), Y = -x_metric in [-430, +500] (span 930 m)
ROAD_LABELS_HORIZ = [
    (-355, -455, "Mancunian Way", -15, 18),
    (-205,  -45, "Oxford Road", 66, 18),
    ( -40,  495, "Oxford Road", 66, 18),
    ( 180, -240, "Upper Brook St", 61, 17),
    (-195, -805, "Sackville St", 66, 17),
    (  85, -815, "London Rd", 61, 17),
]
CTX_HORIZ_PRE = [
    ( 355, -1010, "UMIST 校园边界 (~2004)", "#145A8E", True),
    ( 355,  1060, "VUM 校园边界 (~2004)", "#B8342A", True),
    (-435,  -200, "双校共建/共享区", "#593B6E", True),
    ( 345,   645, "MRI 皇家医院", "#566773", False),
    (  85,  -995, "Piccadilly 站", "#566773", False),
]
CTX_HORIZ_POST = [
    ( 355, -1005, "Sister 创新区（原北区）", "#7A6A55", True),
    ( 355,  1060, "曼大整合主校园 (2026)", "#6B4E91", True),
    ( 345,   645, "MRI 皇家医院", "#566773", False),
    (  85,  -995, "Piccadilly 站", "#566773", False),
]
render_map_svg("svg_pre2004_horiz", -1140, -430, 2400, 930, "pre2004", horiz=True,
               callouts=CALLOUTS_PRE_HORIZ, road_labels=ROAD_LABELS_HORIZ, ctx_landmarks=CTX_HORIZ_PRE, label_fsize=18.5)
render_map_svg("svg_post2026_horiz", -1140, -430, 2400, 930, "post2026", horiz=True,
               callouts=CALLOUTS_POST_HORIZ, road_labels=ROAD_LABELS_HORIZ, ctx_landmarks=CTX_HORIZ_POST, label_fsize=18.5)

# C. Plate 03: Three Standalone Same-Scale (1:8000) Side-by-Side Plans (identical Y=[-1000,+920], height 1920 m = 240 mm!)
render_map_svg("svg_umist_solo", -700, -1000, 1200, 1920, "umist", horiz=False,
               grid_cols="ABCD", grid_rows="123456",
               callouts=CALLOUTS_UMIST_SOLO, road_labels=ROAD_LABELS_MAIN,
               ctx_landmarks=[(220, -835, "UMIST 校园 (~2004)", "#145A8E", True)], label_fsize=22.0)
render_map_svg("svg_vum_solo", -750, -1000, 1400, 1920, "vum", horiz=False,
               grid_cols="ABCDE", grid_rows="123456",
               callouts=CALLOUTS_VUM_SOLO, road_labels=ROAD_LABELS_MAIN,
               ctx_landmarks=[(410, 145, "VUM 主校区 (~2004)", "#B8342A", True)], label_fsize=22.0)
render_map_svg("svg_uom_solo", -720, -1000, 1560, 1920, "uom", horiz=False,
               grid_cols="ABCDEF", grid_rows="123456",
               callouts=CALLOUTS_UOM_SOLO, road_labels=ROAD_LABELS_MAIN,
               ctx_landmarks=[(290, -835, "Sister 创新区", "#7A6A55", True), (510, 115, "UoM 整合校园 (2026)", "#6B4E91", True)], label_fsize=22.0)

print("ALL 7 VECTOR SVGs RENDERED SUCCESSFULLY!")
