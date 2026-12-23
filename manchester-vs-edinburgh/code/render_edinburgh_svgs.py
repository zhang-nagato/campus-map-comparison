#!/usr/bin/env python3
"""Render strict 1:8000 archival-grade vector SVGs for The University of Edinburgh:
- Site E: Central Area, Lauriston (ECA), Holyrood (Moray House), Pleasance & Pollock Halls (2160 x 2160 m)
- Site K: The King's Buildings (1000 x 800 m)
- Site Q: Edinburgh BioQuarter / Little France (1000 x 800 m)
Matches the exact visual language, color palette, stroke hierarchy, and SVG class structure
of Manchester's refined SVG so both campuses sit side-by-side seamlessly."""
import json
import math
import os
import xml.etree.ElementTree as ET
from collections import defaultdict
from html import escape

RAW = "/Users/zhangqiyue/Desktop/room/edinburgh_work/raw"
PARSED = "/Users/zhangqiyue/Desktop/room/edinburgh_work/parsed"
OUT = "/Users/zhangqiyue/Desktop/room/edinburgh_work/svgs"
os.makedirs(OUT, exist_ok=True)

ITEMS = json.load(open("/Users/zhangqiyue/Desktop/room/edinburgh_work/edinburgh_items.json"))
GEOMS = {}
for z in ("ed_central", "ed_kb", "ed_bio"):
    d = json.load(open(os.path.join(PARSED, f"{z}_geoms.json")))
    GEOMS.update(d)

LOCS = {
    "E": (-3.1848, 55.9448, 2160, 2160, "ed_central"),
    "K": (-3.1744, 55.9226, 1000, 800,  "ed_kb"),
    "Q": (-3.1342, 55.9214, 1000, 800,  "ed_bio"),
}

# Exact refined archival color palette matching Manchester SVG
CAT_COLORS = {
    "教学": ("#2E5E99", "#1C3D66", "#DCE7F4"),
    "科研": ("#1D7E76", "#11524D", "#D5EAE7"),
    "行政": ("#C45A3B", "#873822", "#F3DDD5"),
    "生活": ("#D8932F", "#946017", "#F6E8CE"),
    "体育": ("#5E8F43", "#3B5E28", "#DFEAD7"),
    "文博": ("#764F9A", "#4C3068", "#E7DEF0"),
    "医疗": ("#BA4472", "#7D284A", "#F2D8E2"),
}

AXIS_ROADS = {
    "South Bridge", "Nicolson Street", "North Bridge", "Princes Street", "George IV Bridge",
    "Chambers Street", "Lauriston Place", "Holyrood Road", "Pleasance", "Dalkeith Road",
    "Potterrow", "Teviot Place", "Bristo Place", "Buccleuch Street", "Clerk Street",
    "South Clerk Street", "Newington Road", "High Street", "Canongate", "Cowgate",
    "West Mains Road", "Mayfield Road", "Old Dalkeith Road", "Craigmillar Castle Road",
    "Little France Drive", "Little France Crescent", "Max Born Crescent",
}

def wgs84_ll(lon_deg, lat_deg):
    a = 6378137.0
    e2 = 0.0066943799901413165
    phi = math.radians(lat_deg)
    s, c = math.sin(phi), math.cos(phi)
    denom = math.sqrt(1.0 - e2 * s * s)
    M = a * (1.0 - e2) / (denom ** 3)
    N = a / denom
    return math.radians(1.0) * N * c, math.radians(1.0) * M

def fmt(v):
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s

def ring_to_path(pts, close=True):
    if len(pts) < 2:
        return ""
    # Simplify tiny consecutive segments (< 0.8 m)
    out = [pts[0]]
    for p in pts[1:]:
        if abs(p[0] - out[-1][0]) + abs(p[1] - out[-1][1]) >= 0.9:
            out.append(p)
    if close:
        if len(out) < 3:
            return ""
        if out[0] == out[-1]:
            out = out[:-1]
        if len(out) < 3:
            return ""
        return "M" + " ".join(f"{fmt(x)},{fmt(y)}" for x, y in out) + "Z"
    else:
        if len(out) < 2:
            return ""
        return "M" + " ".join(f"{fmt(x)},{fmt(y)}" for x, y in out)

def stitch_ways(way_node_lists):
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
    return rings

def poly_intersects_box(pts, hw, hh):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return not (max(xs) < -hw or min(xs) > hw or max(ys) < -hh or min(ys) > hh)

def poly_area_m(pts):
    if len(pts) < 3:
        return 0.0
    s = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return abs(s) * 0.5

def est_text_width(text, fsize):
    w = 0.0
    for ch in text:
        if ord(ch) > 127:
            w += fsize * 1.02
        elif ch in "ilIj1.,:;!'| ":
            w += fsize * 0.34
        elif ch in "mwMW@%":
            w += fsize * 0.85
        elif ch.isupper():
            w += fsize * 0.68
        else:
            w += fsize * 0.54
    return w

def extract_base_layers(site):
    lon0, lat0, W, H, osm_name = LOCS[site]
    kx, ky = wgs84_ll(lon0, lat0)
    proj = lambda lon, lat: ((lon - lon0) * kx, (lat0 - lat) * ky)
    hw, hh = W / 2.0 + 40.0, H / 2.0 + 40.0

    path = os.path.join(RAW, f"{osm_name}.osm")
    nodes = {}
    ways = {}
    rels = []
    for event, elem in ET.iterparse(path, events=("end",)):
        t = elem.tag
        if t == "node":
            nodes[elem.attrib["id"]] = proj(float(elem.attrib["lon"]), float(elem.attrib["lat"]))
            elem.clear()
        elif t == "way":
            wid = elem.attrib["id"]
            nds, tags = [], {}
            for c in elem:
                if c.tag == "nd": nds.append(c.attrib["ref"])
                elif c.tag == "tag": tags[c.attrib["k"]] = c.attrib["v"]
            if wid not in ways or (tags and not ways[wid][1]):
                ways[wid] = (nds, tags)
            elem.clear()
        elif t == "relation":
            rid = elem.attrib["id"]
            members, tags = [], {}
            for c in elem:
                if c.tag == "member": members.append((c.attrib["type"], c.attrib["ref"], c.attrib.get("role", "")))
                elif c.tag == "tag": tags[c.attrib["k"]] = c.attrib["v"]
            if tags:
                rels.append((rid, members, tags))
            elem.clear()

    # Collect selected item OIDs so context buildings don't draw over them
    sel_oids = set()
    for it in ITEMS:
        if it["site"] == site:
            for oid in it["oids"]:
                sel_oids.add(oid)
    # Also exclude overlapping Bayes inner polygon W625987059 so it doesn't show as grey on top
    if site == "E":
        sel_oids.add("W625987059")

    layers = defaultdict(list)
    tree_pts = []

    def classify_area(tags, wid=None):
        nm = tags.get("name", "")
        if wid == "27279567":  # Pollock Halls residential campus ground
            return "campus"
        if tags.get("amenity") == "university" and "building" not in tags:
            if "edinburgh" in nm.lower() or "old college" in nm.lower() or "edinburgh" in tags.get("operator", "").lower():
                return "campus"
        if "building" in tags and tags["building"] not in ("no", "roof", "bridge", "carport", "shed", "canopy"):
            return "bld"
        if tags.get("natural") == "water" or tags.get("waterway") == "riverbank":
            return "water"
        if tags.get("leisure") in ("pitch", "track"):
            return "pitch"
        if (tags.get("leisure") in ("park", "garden", "nature_reserve", "common", "recreation_ground", "golf_course")
            or tags.get("landuse") in ("grass", "forest", "meadow", "village_green", "recreation_ground", "cemetery")
            or tags.get("natural") in ("wood", "grassland", "scrub", "heath", "fell")):
            return "park"
        return None

    # Relations (multipolygons)
    for rid, members, tags in rels:
        if tags.get("type") != "multipolygon":
            continue
        oid = f"R{rid}"
        if oid in sel_oids:
            continue
        kind = classify_area(tags)
        if not kind:
            continue
        outers_n = [ways[ref][0] for t, ref, role in members if t == "way" and role in ("outer", "") and ref in ways]
        inners_n = [ways[ref][0] for t, ref, role in members if t == "way" and role == "inner" and ref in ways]
        orings = [[nodes[n] for n in r if n in nodes] for r in stitch_ways(outers_n)]
        irings = [[nodes[n] for n in r if n in nodes] for r in stitch_ways(inners_n)]
        orings = [r for r in orings if len(r) >= 4 and poly_intersects_box(r, hw, hh)]
        if not orings:
            continue
        d_parts = [ring_to_path(r, True) for r in orings] + [ring_to_path(r, True) for r in irings if len(r) >= 4]
        d = "".join(p for p in d_parts if p)
        if d:
            layers[kind].append(d)

    # Ways
    for wid, (nds, tags) in ways.items():
        oid = f"W{wid}"
        if oid in sel_oids:
            continue
        pts = [nodes[n] for n in nds if n in nodes]
        if len(pts) < 2 or not poly_intersects_box(pts, hw, hh):
            continue
        is_closed = (nds[0] == nds[-1] and len(pts) >= 4)
        kind = classify_area(tags, wid=wid) if is_closed else None
        if kind:
            area = poly_area_m(pts)
            if kind == "bld" and area < 28:
                continue
            if kind == "park" and area < 160:
                continue
            d = ring_to_path(pts, True)
            if d:
                layers[kind].append(d)
                # Soft decorative tree dots on parks > 1800 m2
                if kind == "park" and area > 2200:
                    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
                    minx, maxx = max(min(xs), -W/2), min(max(xs), W/2)
                    miny, maxy = max(min(ys), -H/2), min(max(ys), H/2)
                    step = 56 if site == "E" else 38
                    # Sample deterministic grid points inside polygon via simple ray cast
                    gx = math.floor(minx / step) * step + step * 0.5
                    while gx < maxx:
                        gy = math.floor(miny / step) * step + step * 0.5
                        while gy < maxy:
                            # Point in polygon test
                            inside = False
                            j = len(pts) - 1
                            for i in range(len(pts)):
                                xi, yi = pts[i]; xj, yj = pts[j]
                                if ((yi > gy) != (yj > gy)) and (gx < (xj - xi) * (gy - yi) / (yj - yi + 1e-12) + xi):
                                    inside = not inside
                                j = i
                            if inside:
                                h1 = math.sin(gx * 12.9898 + gy * 78.233) * 43758.5453
                                h2 = math.sin(gx * 39.3468 + gy * 11.135) * 24634.6345
                                f1 = h1 - math.floor(h1)
                                f2 = h2 - math.floor(h2)
                                if f1 < 0.58:  # organic sparse canopy density
                                    jx = (f1 / 0.58 - 0.5) * step * 0.85
                                    jy = (f2 - 0.5) * step * 0.85
                                    r = (7.5 + f2 * 5.0) if site == "E" else (5.0 + f2 * 3.5)
                                    tree_pts.append((gx + jx, gy + jy, r))
                            gy += step
                        gx += step
        elif tags.get("area") != "yes":
            hw_tag = tags.get("highway", "")
            rw_tag = tags.get("railway", "")
            ww_tag = tags.get("waterway", "")
            nm = tags.get("name", "")
            if hw_tag and not tags.get("indoor"):
                if nm in AXIS_ROADS and hw_tag not in ("footway", "cycleway", "path", "steps"):
                    rk = "axis"
                elif hw_tag in ("motorway", "trunk", "primary", "secondary", "primary_link", "secondary_link"):
                    rk = "bigroad"
                elif hw_tag in ("tertiary", "unclassified", "residential", "living_street", "road"):
                    rk = "road"
                elif hw_tag in ("pedestrian", "service", "busway"):
                    rk = "drive"
                elif hw_tag in ("footway", "cycleway", "path") and tags.get("footway") != "sidewalk":
                    rk = "path"
                else:
                    continue
                d = ring_to_path(pts, False)
                if d:
                    layers[rk].append(d)
            elif rw_tag in ("rail", "tram", "light_rail") and not tags.get("tunnel"):
                d = ring_to_path(pts, False)
                if d:
                    layers["rail"].append(d)
            elif ww_tag in ("river", "canal", "stream") and not tags.get("tunnel"):
                d = ring_to_path(pts, False)
                if d:
                    layers["canal"].append(d)

    return layers, tree_pts

# Curated non-overlapping callout labels for E, K, Q
# Format: (item_id, label_text, pill_anchor_x, pill_anchor_y, side ['L'|'R'|'T'|'B'], is_bold)
# side='L' means pill sits to the LEFT of (pill_anchor_x, pill_anchor_y) and leader exits right edge
# side='R' means pill sits to the RIGHT of (pill_anchor_x, pill_anchor_y) and leader exits left edge
LABELS = {
    "E": [
        # Top-west & West column — New College, Lauriston (ECA), EFI, Old Medical, George Sq West/South
        ("E31", "New College (Divinity)",             -650, -720, "L", True),
        ("E33", "Charles Stewart House",              -225, -705, "L", False),
        ("E32", "Minto House (Architecture)",         -470, -495, "L", False),
        ("E21", "McEwan Hall",                        -470, -420, "L", True),
        ("E47", "Argyle House",                       -795, -340, "L", False),
        ("E45", "Evolution House",                    -815, -268, "L", False),
        ("E43", "ECA Main Building",                  -720, -198, "L", True),
        ("E44", "Hunter Building (ECA)",              -715,  145, "L", False),
        ("E48", "Edinburgh Dental Institute",         -690,  225, "L", False),
        ("E42", "Edinburgh Futures Institute (EFI)",  -525,  310, "L", True),
        ("E20", "Old Medical School",                 -470,  390, "L", True),
        ("E12", "Chrystal Macmillan Building",        -465,  465, "L", False),
        ("E13", "Hugh Robson Building",               -455,  540, "L", False),
        ("E01", "Main Library (30 George Sq)",        -435,  625, "L", True),
        ("E10", "Business School",                    -365,  710, "L", True),
        ("E08", "50 George Square",                   -265,  790, "L", False),
        ("E06", "40 George Square (Tower)",           -235,  868, "L", True),

        # Right column — Holyrood, Pleasance, Old College, High School Yards, Bristo & George Sq East
        ("E57", "Old Moray House",                     455, -745, "R", False),
        ("E52", "Paterson's Land (Moray House)",       455, -660, "R", True),
        ("E53", "Charteris Land",                      455, -582, "R", False),
        ("E50", "St Leonard's Land (Swim & Sport)",    455, -504, "R", True),
        ("E60", "O'Shea Hall South",                   455, -426, "R", False),
        ("E49", "Pleasance Sports Complex",            455, -345, "R", True),
        ("E51", "The Pleasance (Union)",               455, -268, "R", False),
        ("E37", "Old Infirmary (Geography)",           455, -190, "R", False),
        ("E30", "Old College & Talbot Rice",           425, -112, "R", True),
        ("E23", "Potterrow Student Centre",            390,  -35, "R", True),
        ("E03", "Bayes Centre",                        390,   40, "R", True),
        ("E02", "Informatics Forum",                   390,  115, "R", True),
        ("E22", "Teviot Row House (Union)",            390,  190, "R", False),
        ("E04", "Appleton Tower",                      390,  265, "R", True),

        # Pollock Halls labels (pulled cleanly LEFT into open space, zero crossings)
        ("E61", "Chancellor's Court",                  695,  425, "L", True),
        ("E62", "John McIntyre Conference Ctr",        695,  505, "L", True),
        ("E66", "Pollock Towers (5 Halls)",            695,  585, "L", True),
        ("E63", "Holland House (A–D)",                 695,  690, "L", False),
        ("E65", "South Hall & The Scott",              695,  770, "L", False),
        ("E64", "Fraser Court",                        695,  855, "L", False),
    ],
    "K": [
        # Top row (pulled up above y=-245)
        ("E79", "Murchison House",                    -230, -320, "L", True),
        ("E93", "West Mains Accom. & Nursery",        -140, -262, "L", False),
        ("E73", "Grant Institute",                      10, -320, "R", True),
        ("E78", "Ashworth Laboratories",               145, -262, "R", True),
        ("E72", "KB House (EUSA)",                     160, -205, "R", False),
        # Left column (ordered cleanly north-to-south to avoid crossings)
        ("E69", "Joseph Black Building",              -255, -155, "L", True),
        ("E88", "Crew Building & Labs",               -280,  -85, "L", False),
        ("E76", "Engineering Forum",                  -280,  -15, "L", True),
        ("E81", "FloWave Ocean Energy",               -295,   58, "L", True),
        ("E83", "Scottish Microelectronics Ctr",      -265,  132, "L", False),
        ("E80", "Roger Land Building",                -215,  220, "L", False),
        ("E77", "Peter Wilson Building (SRUC)",       -185,  295, "L", True),
        # Right column
        ("E74", "Sanderson Building",                  265, -135, "R", True),
        ("E70", "The Nucleus",                         265,  -72, "R", True),
        ("E71", "Murray Library",                      265,   -8, "R", False),
        ("E75", "Fleeming Jenkin Bldg",                275,   52, "R", False),
        ("E82", "Daniel Rutherford Bldg",              290,  112, "R", False),
        ("E86", "Waddington Building",                 290,  175, "R", False),
        # Bottom row
        ("E85", "Michael Swann Building",              195,  250, "R", True),
        ("E68", "James Clerk Maxwell Bldg (JCMB)",      35,  312, "R", True),
        ("E89", "Erskine Williamson (CSEC)",           -35,  358, "L", False),
    ],
    "Q": [
        ("E95", "The Chancellor's Building",             -115, -280, "L", True),
        ("E96", "Queen's Medical Research Inst. (QMRI)", -235, -205, "L", True),
        ("E99", "Anne Rowling Neurology Clinic",         -220,  175, "L", False),
        ("E100", "Royal Infirmary & RHCYP (NHS)",         125, -245, "R", True),
        ("E97", "Inst. for Regeneration & Repair (IRR)",  160, -110, "R", True),
        ("E98", "Usher Building (Usher Inst.)",           145,  325, "R", True),
    ],
}

# Context / district / road / non-campus landmarks
PLACES = {
    "E": [
        # District tags (placed cleanly over open lawns/courtyards)
        ("Central Area · George Sq", -255,  125, "zone", 0),
        ("Lauriston · ECA",          -875, -100, "zone", 0),
        ("Holyrood Campus",           260, -785, "zone", 0),
        ("Pollock Halls",             890,  635, "zone", 0),
        # Parks / greenspace
        ("The Meadows",              -670,  760, "land", 0),
        ("Holyrood Park",             845,   55, "land", 0),
        # Roads
        ("Princes Street",           -360, -985, "road", -15),
        ("High Street (Royal Mile)", -180, -610, "road", -14),
        ("South Bridge",              -72, -315, "road", 76),
        ("Nicolson Street",            55,  140, "road", 72),
        ("Lauriston Place",          -670,  -15, "road", -6),
        ("Holyrood Road",             560, -545, "road", -18),
        ("Dalkeith Road",             630,  945, "road", 67),
    ],
    "K": [
        ("King's Buildings Campus",  -30, -180, "zone", 0),
        ("West Mains Road",         -115, -238, "road", 7),
        ("Mayfield Road",            365, -215, "road", 63),
        ("Max Born Crescent",       -385, -200, "road", 88),
    ],
    "Q": [
        ("Edinburgh BioQuarter",      35, -340, "zone", 0),
        ("Old Dalkeith Road (A7)",  -220,  280, "road", 23),
        ("Little France Drive",       55,  170, "road", -42),
    ],
}

# Grey diamond non-campus landmarks (surrounding-label)
SURROUNDING = {
    "E": [
        ("Edinburgh Castle",          -1055, -565, -965, -565, -941, -423),
        ("Waverley Station",          -250, -895, -270, -895, -305, -835),
        ("National Museum of Scotland",-545, -275, -525, -275, -255, -225),
        ("Palace of Holyroodhouse",    650, -895,  670, -895,  770, -875),
        ("Scottish Parliament",        765, -775,  785, -775,  810, -720),
        ("Royal Commonwealth Pool",    335,  350,  595,  350,  757,  629),
    ],
    "K": [
        ("Royal Observatory (NW)",    -455, -365, None, None, None, None),
        ("Cameron Toll (NE)",          270, -365, None, None, None, None),
    ],
    "Q": [
        ("NINE BioQuarter Hub",        255,  140,  275,  140,  310,  175),
    ],
}

def render_site_svg(site):
    lon0, lat0, W, H, osm_name = LOCS[site]
    kx, ky = wgs84_ll(lon0, lat0)
    proj = lambda lon, lat: ((lon - lon0) * kx, (lat0 - lat) * ky)
    hw, hh = W / 2.0, H / 2.0
    is_main = (site == "E")

    print(f"Rendering Site {site} ({W}x{H}m)...")
    layers, tree_pts = extract_base_layers(site)

    # Project selected campus buildings
    site_items = [x for x in ITEMS if x["site"] == site]
    item_paths = {}
    item_anchors = {}
    zone_polys = defaultdict(list)

    for it in site_items:
        d_list = []
        ax_list, ay_list = [], []
        for oid in it["oids"]:
            g = GEOMS[oid]
            for r in g["outer"]:
                pts = [proj(p[0], p[1]) for p in r]
                d_list.append(ring_to_path(pts, True))
                ax_list.extend(p[0] for p in pts[:-1])
                ay_list.extend(p[1] for p in pts[:-1])
            for r in g["inner"]:
                pts = [proj(p[0], p[1]) for p in r]
                d_list.append(ring_to_path(pts, True))
        d = "".join(p for p in d_list if p)
        item_paths[it["id"]] = d
        # Anchor: average of first (largest) polygon's points, or overall center
        g0 = GEOMS[it["oids"][0]]
        pts0 = [proj(p[0], p[1]) for p in g0["outer"][0]]
        cx = sum(p[0] for p in pts0[:-1]) / max(1, len(pts0) - 1)
        cy = sum(p[1] for p in pts0[:-1]) / max(1, len(pts0) - 1)
        item_anchors[it["id"]] = (cx, cy)
        if not it["partner"]:
            zone_polys[it["cat"]].append((cx, cy, math.sqrt(max(200, it["val"]))))

    out = []
    cid = f"w{site}-clip"
    hid = f"w{site}-hatch"
    out.append(f'<svg xmlns="http://www.w3.org/2000/svg" class="campus-svg" data-site="{site}" viewBox="{-int(hw)} {-int(hh)} {W} {H}" stroke-linejoin="round" stroke-linecap="round" fill-rule="evenodd" preserveAspectRatio="xMidYMid meet">')
    out.append(f'<defs><clipPath id="{cid}"><rect x="{-int(hw)}" y="{-int(hh)}" width="{W}" height="{H}"/></clipPath>')
    out.append(f'<pattern id="{hid}" width="14" height="14" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)"><line x1="0" y1="0" x2="0" y2="14" stroke="#FAF8F2" stroke-width="2.6" stroke-opacity="0.58"/></pattern></defs>')
    out.append(f'<g clip-path="url(#{cid})">')

    # 1. Background ground
    out.append(f'<rect x="{-int(hw)}" y="{-int(hh)}" width="{W}" height="{H}" fill="#EAE6DC"/>')

    # 2. Ground layer: campus boundaries & parks & tree stipple
    out.append('<g class="layer-ground">')
    if layers["campus"]:
        out.append('<path d="' + "".join(layers["campus"]) + '" fill="#FAF8F2" stroke="#B7C4BC" stroke-width="2.2"/>')
    if layers["park"]:
        out.append('<path d="' + "".join(layers["park"]) + '" fill="#D5E3CE" stroke="#BDD1B4" stroke-width="1.0"/>')
    out.append('</g>')

    if tree_pts:
        out.append('<g class="layer-trees" fill="#89AC7C" opacity="0.34">')
        # Cap tree dots so SVG stays lean & crisp
        step_skip = max(1, len(tree_pts) // 450)
        for tx, ty, tr in tree_pts[::step_skip]:
            out.append(f'<circle cx="{fmt(tx)}" cy="{fmt(ty)}" r="{fmt(tr)}"/>')
        out.append('</g>')

    # 3. Soft functional zone halos
    out.append('<g class="layer-halos">')
    for z, pts_r in zone_polys.items():
        wash = CAT_COLORS[z][2]
        out.append(f'<g class="zone-wash" data-zone="{z}" opacity="0.62">')
        for cx, cy, rad in pts_r:
            hr = max(36.0, rad * 1.15) if is_main else max(28.0, rad * 0.95)
            out.append(f'<circle cx="{fmt(cx)}" cy="{fmt(cy)}" r="{fmt(hr)}" fill="{wash}"/>')
        out.append('</g>')
    out.append('</g>')

    # 4. Sports pitches
    out.append('<g class="layer-sports" data-zone="体育">')
    if layers["pitch"]:
        out.append('<path d="' + "".join(layers["pitch"]) + '" fill="#B5D1A2" stroke="#76A05C" stroke-width="1.3"/>')
    out.append('</g>')

    # 5. Water & Canals
    if layers["water"]:
        out.append('<path d="' + "".join(layers["water"]) + '" fill="#B3D1DC" stroke="#7FA9BA" stroke-width="2.2"/>')
    if layers["canal"]:
        out.append('<path d="' + "".join(layers["canal"]) + '" fill="none" stroke="#9AC2D1" stroke-width="5.2"/>')

    # 6. Railways
    if layers["rail"]:
        rd = "".join(layers["rail"])
        out.append(f'<path d="{rd}" fill="none" stroke="#A7B1B7" stroke-width="4.6"/>')
        out.append(f'<path d="{rd}" fill="none" stroke="#F4F2EC" stroke-width="2.0" stroke-dasharray="9,9"/>')

    # 7. Roads (5 tiers, cased strokes)
    road_specs = [
        ("path",    3.4, "#D8D3C8", 2.0, "#F5F2EA"),
        ("drive",   5.6, "#CFCAC0", 4.0, "#FAF8F2"),
        ("road",    9.2, "#C3BFB6", 7.4, "#FCFBF7"),
        ("bigroad", 13.4, "#B4B6B0", 11.2, "#FFFFFF"),
        ("axis",    15.4, "#8E9FA8", 12.8, "#FFFFFF"),
    ]
    for rk, sw_o, c_o, sw_i, c_i in road_specs:
        if layers[rk]:
            # Batch to keep path string lengths reasonable
            d = "".join(layers[rk])
            out.append(f'<path d="{d}" fill="none" stroke="{c_o}" stroke-width="{sw_o}"/>')
            out.append(f'<path d="{d}" fill="none" stroke="{c_i}" stroke-width="{sw_i}"/>')

    # 8. Context (non-campus) buildings
    out.append('<g class="layer-context">')
    if layers["bld"]:
        out.append('<path d="' + "".join(layers["bld"]) + '" fill="#DCD8CE" stroke="#C6C1B5" stroke-width="1.0"/>')
    out.append('</g>')

    # 9. Campus building subtle drop shadows
    sh_off = 6.0 if is_main else 4.2
    out.append(f'<g class="layer-shadows" transform="translate({sh_off},{sh_off})" fill="#32473D" opacity="0.16">')
    all_c_d = "".join(item_paths[it["id"]] for it in site_items if item_paths.get(it["id"]))
    if all_c_d:
        out.append(f'<path d="{all_c_d}"/>')
    out.append('</g>')

    # 10. Campus buildings (interactive, colored by functional zone)
    out.append('<g class="campus-bld">')
    for it in site_items:
        uid = it["id"]
        d = item_paths[uid]
        z = it["cat"]
        fc, sc, _ = CAT_COLORS[z]
        sw = "1.4" if is_main else "1.1"
        out.append(f'<g class="building" data-id="w{site}-{uid}" data-zone="{z}"><title>{escape(uid + " · " + it["name"] + "（" + it["name_cn"] + "）")}</title>')
        out.append(f'<path class="b-shape" d="{d}" fill="{fc}" stroke="{sc}" stroke-width="{sw}"/>')
        if it["partner"]:
            out.append(f'<path class="b-hatch" d="{d}" fill="url(#{hid})" pointer-events="none"/>')
        out.append('</g>')
    out.append('</g>')

    # 11. Internal subtle grid crosses (matching Manchester's 360 m grid on Main Map E)
    if is_main:
        out.append('<g class="layer-grid" stroke="#8C9EA6" stroke-width="1.1" opacity="0.58" pointer-events="none">')
        for i in range(1, 6):
            for j in range(1, 6):
                gx = -hw + W * i / 6.0
                gy = -hh + H * j / 6.0
                out.append(f'<path d="M{fmt(gx-8)},{fmt(gy)}h16M{fmt(gx)},{fmt(gy-8)}v16"/>')
        out.append('</g>')

    # 12. Place / District / Road labels
    out.append('<g class="place" pointer-events="none">')
    for txt, px, py, style, ang in PLACES[site]:
        if style == "zone":
            fs = 24.0 if is_main else 18.5
            tw = est_text_width(txt, fs) + 26
            th = fs * 1.52
            rot = f" rotate({ang})" if ang else ""
            out.append(f'<g transform="translate({fmt(px)} {fmt(py)}){rot}"><rect x="{fmt(-tw/2)}" y="{fmt(-th/2)}" width="{fmt(tw)}" height="{fmt(th)}" rx="6" fill="#FAF8F2" fill-opacity="0.88" stroke="#B7C2C4" stroke-width="1.3"/><text x="0" y="1" text-anchor="middle" dominant-baseline="central" font-size="{fs}" font-weight="700" letter-spacing="0.8" fill="#2A4252">{escape(txt)}</text></g>')
        elif style == "land":
            fs = 23.0 if is_main else 17.5
            out.append(f'<text x="{fmt(px)}" y="{fmt(py)}" text-anchor="middle" dominant-baseline="central" font-size="{fs}" font-weight="600" font-style="italic" fill="#466B42" opacity="0.88">{escape(txt)}</text>')
        elif style == "road":
            fs = 20.5 if is_main else 15.5
            tw = est_text_width(txt, fs) + 16
            th = fs * 1.35
            rot = f" rotate({ang})" if ang else ""
            out.append(f'<g transform="translate({fmt(px)} {fmt(py)}){rot}"><rect x="{fmt(-tw/2)}" y="{fmt(-th/2)}" width="{fmt(tw)}" height="{fmt(th)}" rx="4" fill="#FCFBF7" fill-opacity="0.84"/><text x="0" y="0.5" text-anchor="middle" dominant-baseline="central" font-size="{fs}" font-weight="600" fill="#4E6674">{escape(txt)}</text></g>')
    out.append('</g>')

    # 13. Callout Leaders & Building Name Pills (with automatic overlap check!)
    fs = 25.0 if is_main else 18.8
    pill_h = 37.5 if is_main else 28.5
    dot_r = 4.3 if is_main else 3.4
    stub = 18.0 if is_main else 13.0
    l_w_bg = 4.8 if is_main else 3.4
    l_w_fg = 1.8 if is_main else 1.35
    anc_r = 5.0 if is_main else 3.8

    leaders_svg = []
    pills_svg = []
    placed_boxes = []

    item_by_id = {x["id"]: x for x in site_items}
    for uid, label_txt, lx, ly, side, bold in LABELS[site]:
        it = item_by_id[uid]
        z = it["cat"]
        fc = CAT_COLORS[z][0]
        ax, ay = item_anchors[uid]
        tw = est_text_width(label_txt, fs) + (34.0 if is_main else 26.0)
        if side == "L":
            # Pill ends at lx (right edge = lx), leader starts at lx -> lx+stub -> anchor
            rx = max(-hw + 14.0, lx - tw)
            ex = rx + tw
            sx = ex + stub
        else:
            # Pill starts at lx (left edge = lx), leader starts at lx -> lx-stub -> anchor
            rx = min(hw - 14.0 - tw, lx)
            ex = rx
            sx = ex - stub
        ry = max(-hh + 12.0, min(hh - 12.0 - pill_h, ly - pill_h / 2.0))
        cy_pill = ry + pill_h / 2.0

        # Check collisions against previously placed pills
        box = (rx, ry, rx + tw, ry + pill_h)
        for p_uid, pb in placed_boxes:
            if not (box[2] < pb[0] + 4 or box[0] > pb[2] - 4 or box[3] < pb[1] + 2 or box[1] > pb[3] - 2):
                print(f"  [OVERLAP {site}] {uid} ({label_txt}) overlaps {p_uid} box={box} vs {pb}")
        placed_boxes.append((uid, box))

        # Leader line
        leaders_svg.append(
            f'<g class="leader" data-zone="{z}" data-ref="{uid}" pointer-events="none">'
            f'<path d="M{fmt(ex)},{fmt(cy_pill)}L{fmt(sx)},{fmt(cy_pill)}L{fmt(ax)},{fmt(ay)}" fill="none" stroke="#FAF8F2" stroke-width="{l_w_bg}" opacity="0.92"/>'
            f'<path d="M{fmt(ex)},{fmt(cy_pill)}L{fmt(sx)},{fmt(cy_pill)}L{fmt(ax)},{fmt(ay)}" fill="none" stroke="#364D5B" stroke-width="{l_w_fg}"/>'
            f'<circle cx="{fmt(ax)}" cy="{fmt(ay)}" r="{anc_r}" fill="{fc}" stroke="#FAF8F2" stroke-width="2.0"/>'
            f'</g>'
        )
        fw = "700" if bold else "600"
        dx_dot = rx + (14.0 if is_main else 11.0)
        dx_txt = rx + (25.0 if is_main else 20.0)
        pills_svg.append(
            f'<g class="mapname" data-ref="{uid}" data-zone="{z}">'
            f'<rect x="{fmt(rx)}" y="{fmt(ry)}" width="{fmt(tw)}" height="{fmt(pill_h)}" rx="5.5" fill="#FCFBF7" fill-opacity="0.95" stroke="{fc}" stroke-opacity="0.55" stroke-width="1.5"/>'
            f'<circle cx="{fmt(dx_dot)}" cy="{fmt(cy_pill)}" r="{dot_r}" fill="{fc}"/>'
            f'<text x="{fmt(dx_txt)}" y="{fmt(cy_pill + 0.8)}" dominant-baseline="central" font-size="{fs}" font-weight="{fw}" fill="#162530">{escape(label_txt)}</text>'
            f'</g>'
        )

    # 14. Surrounding non-campus landmark diamonds (grey, clearly separated from campus)
    s_fs = 23.5 if is_main else 17.5
    s_ph = 35.0 if is_main else 26.5
    for label_txt, lx, ly, sx, sy, ax, ay in SURROUNDING[site]:
        tw = est_text_width(label_txt, s_fs) + (32.0 if is_main else 24.0)
        rx = max(-hw + 14.0, min(hw - 14.0 - tw, lx))
        ry = max(-hh + 12.0, min(hh - 12.0 - s_ph, ly - s_ph / 2.0))
        cy_p = ry + s_ph / 2.0
        box = (rx, ry, rx + tw, ry + s_ph)
        for p_uid, pb in placed_boxes:
            if not (box[2] < pb[0] + 4 or box[0] > pb[2] - 4 or box[3] < pb[1] + 2 or box[1] > pb[3] - 2):
                print(f"  [OVERLAP {site}] SURR ({label_txt}) overlaps {p_uid}")
        placed_boxes.append(("SURR:" + label_txt, box))
        if ax is not None:
            ex = rx + tw if ax > rx + tw else rx
            leaders_svg.append(
                f'<g class="leader surrounding-leader" pointer-events="none">'
                f'<path d="M{fmt(ex)},{fmt(cy_p)}L{fmt(sx)},{fmt(cy_p)}L{fmt(ax)},{fmt(ay)}" fill="none" stroke="#F4F1EA" stroke-width="3.8" opacity="0.88"/>'
                f'<path d="M{fmt(ex)},{fmt(cy_p)}L{fmt(sx)},{fmt(cy_p)}L{fmt(ax)},{fmt(ay)}" fill="none" stroke="#75838C" stroke-width="1.35" stroke-dasharray="5,4"/>'
                f'<polygon points="{fmt(ax)},{fmt(ay-4.8)} {fmt(ax+4.8)},{fmt(ay)} {fmt(ax)},{fmt(ay+4.8)} {fmt(ax-4.8)},{fmt(ay)}" fill="#FAF8F2" stroke="#62717A" stroke-width="1.8"/>'
                f'</g>'
            )
        ddx = rx + (14.0 if is_main else 11.0)
        dtx = rx + (25.0 if is_main else 20.0)
        pills_svg.append(
            f'<g class="surrounding-label" pointer-events="none">'
            f'<rect x="{fmt(rx)}" y="{fmt(ry)}" width="{fmt(tw)}" height="{fmt(s_ph)}" rx="5" fill="#ECE9E0" fill-opacity="0.93" stroke="#ACA699" stroke-width="1.2"/>'
            f'<polygon points="{fmt(ddx)},{fmt(cy_p-4.0)} {fmt(ddx+4.0)},{fmt(cy_p)} {fmt(ddx)},{fmt(cy_p+4.0)} {fmt(ddx-4.0)},{fmt(cy_p)}" fill="#FAF8F2" stroke="#687780" stroke-width="1.5"/>'
            f'<text x="{fmt(dtx)}" y="{fmt(cy_p + 0.8)}" dominant-baseline="central" font-size="{s_fs}" font-weight="500" fill="#495A66">{escape(label_txt)}</text>'
            f'</g>'
        )

    out.append('<g class="labelLayer">')
    out.extend(leaders_svg)
    out.extend(pills_svg)
    out.append('</g>')
    out.append('</g></svg>')

    svg_str = "".join(out)
    dest = os.path.join(OUT, f"svg_{site}.svg")
    with open(dest, "w") as f:
        f.write(svg_str)
    print(f"  Saved {dest} ({len(svg_str):,} bytes, {len(site_items)} buildings, {len(LABELS[site])} callouts)")

    # If main site E, also save overlay silhouette paths (exact ground metres!)
    if site == "E":
        ov_paths = []
        for it in site_items:
            fc = CAT_COLORS[it["cat"]][0]
            ov_paths.append(
                f'<path class="ov-e" data-id="{it["id"]}" data-zone="{it["cat"]}" d="{item_paths[it["id"]]}" fill="{fc}" stroke="#10494A" stroke-width="1.1"/>'
            )
        with open(os.path.join(OUT, "ov_E_paths.txt"), "w") as f:
            f.write("".join(ov_paths))
        print(f"  Saved overlay paths for E ({len(ov_paths)} buildings)")

for s in ("E", "K", "Q"):
    render_site_svg(s)
