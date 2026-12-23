#!/usr/bin/env python3
"""Render archival-grade vector SVGs for The University of Warwick:
- Site W: Full Main Estate — Central, WMG, Lakeside, Cryfield, Gibbet Hill, Westwood & Science Park
          (2160 x 2160 m, strict 1:8000 — exact same scale & frame as Manchester!)
- Site C: Core Detail 1 — Central Academic, Arts & Social Sciences Core (625 x 500 m, strict 1:5000)
- Site G: Core Detail 2 — WMG, Engineering & STEM North Cluster (625 x 500 m, strict 1:5000)
Matches the exact visual language, color palette, stroke hierarchy, and SVG class structure
of Manchester's refined SVG."""
import json
import math
import os
import xml.etree.ElementTree as ET
from collections import defaultdict
from html import escape

RAW = "/Users/zhangqiyue/Desktop/room/warwick_work/raw/warwick_all.osm"
PARSED = "/Users/zhangqiyue/Desktop/room/warwick_work/parsed"
OUT = "/Users/zhangqiyue/Desktop/room/warwick_work/svgs"
os.makedirs(OUT, exist_ok=True)

ITEMS = json.load(open("/Users/zhangqiyue/Desktop/room/warwick_work/warwick_items.json"))
GEOMS = json.load(open(os.path.join(PARSED, "warwick_geoms.json")))

LOCS = {
    "W": (-1.5618, 52.3820, 2160, 2160),
    "C": (-1.5616, 52.3803, 625, 500),
    "G": (-1.5606, 52.3839, 625, 500),
}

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
    "Gibbet Hill Road", "University Road", "Scarman Road", "Kirby Corner Road",
    "Lord Bhattacharyya Way", "Library Road", "Lynchgate Road", "Charter Avenue",
    "Westwood Heath Road", "Leighfield Road", "Millburn Hill Road", "Sir William Lyons Road",
    "Health Centre Road", "Mitchell Avenue", "Stoneleigh Road", "Kenilworth Road",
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

def ring_to_path(pts, close=True, min_seg=0.8):
    if len(pts) < 2:
        return ""
    out = [pts[0]]
    for p in pts[1:]:
        if abs(p[0] - out[-1][0]) + abs(p[1] - out[-1][1]) >= min_seg:
            out.append(p)
    if close:
        if len(out) < 3: return ""
        if out[0] == out[-1]: out = out[:-1]
        if len(out) < 3: return ""
        return "M" + " ".join(f"{fmt(x)},{fmt(y)}" for x, y in out) + "Z"
    else:
        if len(out) < 2: return ""
        return "M" + " ".join(f"{fmt(x)},{fmt(y)}" for x, y in out)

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

def poly_intersects_box(pts, hw, hh):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return not (max(xs) < -hw or min(xs) > hw or max(ys) < -hh or min(ys) > hh)

def poly_area_m(pts):
    if len(pts) < 3: return 0.0
    s = 0.0; n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return abs(s) * 0.5

def est_text_width(text, fsize):
    w = 0.0
    for ch in text:
        if ord(ch) > 127: w += fsize * 1.02
        elif ch in "ilIj1.,:;!'| ": w += fsize * 0.34
        elif ch in "mwMW@%": w += fsize * 0.85
        elif ch.isupper(): w += fsize * 0.68
        else: w += fsize * 0.54
    return w

# Parse OSM once for all 3 frames!
print("Parsing warwick_all.osm once...")
OSM_NODES = {}
OSM_WAYS = {}
OSM_RELS = []
for event, elem in ET.iterparse(RAW, events=("end",)):
    t = elem.tag
    if t == "node":
        OSM_NODES[elem.attrib["id"]] = (float(elem.attrib["lon"]), float(elem.attrib["lat"]))
        elem.clear()
    elif t == "way":
        wid = elem.attrib["id"]
        nds, tags = [], {}
        for c in elem:
            if c.tag == "nd": nds.append(c.attrib["ref"])
            elif c.tag == "tag": tags[c.attrib["k"]] = c.attrib["v"]
        if wid not in OSM_WAYS or (tags and not OSM_WAYS[wid][1]):
            OSM_WAYS[wid] = (nds, tags)
        elem.clear()
    elif t == "relation":
        rid = elem.attrib["id"]
        members, tags = [], {}
        for c in elem:
            if c.tag == "member": members.append((c.attrib["type"], c.attrib["ref"], c.attrib.get("role", "")))
            elif c.tag == "tag": tags[c.attrib["k"]] = c.attrib["v"]
        if tags:
            OSM_RELS.append((rid, members, tags))
        elem.clear()

SEL_OIDS = {oid for it in ITEMS for oid in it["oids"]}

def extract_base_layers(site):
    lon0, lat0, W, H = LOCS[site]
    kx, ky = wgs84_ll(lon0, lat0)
    proj = lambda lon, lat: ((lon - lon0) * kx, (lat0 - lat) * ky)
    hw, hh = W / 2.0 + 40.0, H / 2.0 + 40.0
    is_main = (site == "W")
    min_seg = 0.9 if is_main else 0.4

    layers = defaultdict(list)
    tree_pts = []

    def classify_area(tags, rid=None):
        if rid in ("2437023", "2437030"):
            return "campus"
        if tags.get("amenity") == "university" and "building" not in tags:
            return "campus"
        if "building" in tags and tags["building"] not in ("no", "roof", "bridge", "carport", "shed", "canopy"):
            return "bld"
        if tags.get("natural") == "water" or tags.get("waterway") == "riverbank":
            return "water"
        if tags.get("leisure") in ("pitch", "track"):
            return "pitch"
        if (tags.get("leisure") in ("park", "garden", "nature_reserve", "common", "recreation_ground", "golf_course")
            or tags.get("landuse") in ("grass", "forest", "meadow", "village_green", "recreation_ground", "farmland", "orchard")
            or tags.get("natural") in ("wood", "grassland", "scrub", "heath", "wetland")):
            return "park"
        return None

    for rid, members, tags in OSM_RELS:
        if tags.get("type") != "multipolygon":
            continue
        oid = f"R{rid}"
        if oid in SEL_OIDS:
            continue
        kind = classify_area(tags, rid=rid)
        if not kind:
            continue
        outers_n = [OSM_WAYS[ref][0] for t, ref, role in members if t == "way" and role in ("outer", "") and ref in OSM_WAYS]
        inners_n = [OSM_WAYS[ref][0] for t, ref, role in members if t == "way" and role == "inner" and ref in OSM_WAYS]
        orings = [[proj(*OSM_NODES[n]) for n in r if n in OSM_NODES] for r in stitch_ways(outers_n)]
        irings = [[proj(*OSM_NODES[n]) for n in r if n in OSM_NODES] for r in stitch_ways(inners_n)]
        orings = [r for r in orings if len(r) >= 4 and poly_intersects_box(r, hw, hh)]
        if not orings:
            continue
        d_parts = [ring_to_path(r, True, min_seg) for r in orings] + [ring_to_path(r, True, min_seg) for r in irings if len(r) >= 4]
        d = "".join(p for p in d_parts if p)
        if d:
            layers[kind].append(d)

    for wid, (nds, tags) in OSM_WAYS.items():
        oid = f"W{wid}"
        if oid in SEL_OIDS:
            continue
        pts = [proj(*OSM_NODES[n]) for n in nds if n in OSM_NODES]
        if len(pts) < 2 or not poly_intersects_box(pts, hw, hh):
            continue
        is_closed = (nds[0] == nds[-1] and len(pts) >= 4)
        kind = classify_area(tags) if is_closed else None
        if kind:
            area = poly_area_m(pts)
            if kind == "bld" and area < 28: continue
            if kind == "park" and area < 180: continue
            d = ring_to_path(pts, True, min_seg)
            if d:
                layers[kind].append(d)
                # Tree stipple on woods / parks
                is_wood = tags.get("natural") == "wood" or tags.get("landuse") == "forest" or tags.get("leisure") == "nature_reserve"
                if kind == "park" and (is_wood or area > 3500):
                    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
                    minx, maxx = max(min(xs), -W/2), min(max(xs), W/2)
                    miny, maxy = max(min(ys), -H/2), min(max(ys), H/2)
                    step = (46 if is_wood else 68) if is_main else (20 if is_wood else 32)
                    gx = math.floor(minx / step) * step + step * 0.5
                    while gx < maxx:
                        gy = math.floor(miny / step) * step + step * 0.5
                        while gy < maxy:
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
                                f1 = h1 - math.floor(h1); f2 = h2 - math.floor(h2)
                                thresh = 0.72 if is_wood else 0.45
                                if f1 < thresh:
                                    jx = (f1 / thresh - 0.5) * step * 0.8
                                    jy = (f2 - 0.5) * step * 0.8
                                    r = (7.2 + f2 * 4.8) if is_main else (3.4 + f2 * 2.2)
                                    tree_pts.append((gx + jx, gy + jy, r))
                            gy += step
                        gx += step
        elif tags.get("area") != "yes":
            hw_tag = tags.get("highway", "")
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
                d = ring_to_path(pts, False, min_seg)
                if d: layers[rk].append(d)
            elif ww_tag in ("river", "canal", "stream", "drain") and not tags.get("tunnel"):
                d = ring_to_path(pts, False, min_seg)
                if d: layers["canal"].append(d)

    return layers, tree_pts

# Curated zero-overlap callout labels for W (1:8000 Main), C (1:5000 Central Core), G (1:5000 WMG/STEM)
# Format: (item_id, label_text, pill_anchor_x, pill_anchor_y, side ['L'|'R'], is_bold)
LABELS = {
    "W": [
        # TOP-LEFT & WEST COLUMN (ordered strictly top-to-bottom to prevent any leader crossing)
        ("W76", "Westwood Residences (9 Blocks)",   -230, -965, "L", False),
        ("W80", "WMG Academy (Partner UTC)",        -665, -885, "L", False),
        ("W65", "Warwick Tennis Centre",            -370, -700, "L", True),
        ("W66", "Westwood Games Hall",              -370, -618, "L", False),
        ("W64", "Millburn House (NMR)",             -370, -536, "L", True),
        ("W30", "University House",                 -410, -430, "L", True),
        ("W16", "Lord Bhattacharyya Bldg (NAIC)",   -420, -340, "L", True),
        ("W38", "Scarman House",                    -545, -180, "L", False),
        ("W08", "Warwick Business School (WBS)",    -545,  -95, "L", True),
        ("W49", "Sherbourne Residences (1–9)",      -695,  -15, "L", True),
        ("W48", "Lakeside Residences",              -725,  380, "L", True),
        ("W47", "Heronbank Residences",             -725,  458, "L", True),
        ("W50", "Sports and Wellness Hub",          -675,  645, "L", True),
        ("W54", "Cryfield Energy Centre",           -700,  725, "L", False),
        ("W52", "Cryfield Village",                 -445,  795, "L", True),
        ("W51", "Cryfield Sports Pavilion",         -445,  878, "L", True),

        # TOP-RIGHT & RIGHT COLUMN (ordered cleanly top-to-bottom)
        ("W73", "IT Services & WarwickPrint",        335, -965, "R", False),
        ("W68", "Westwood Teaching & Educ.",         335, -885, "R", False),
        ("W77", "Argent Court",                      470, -750, "R", False),
        ("W79", "Science Park Core (Partner)",       470, -490, "R", True),
        ("W26", "Degree Apprenticeship Ctr",         470, -395, "R", False),
        ("W18", "Zeeman Building (Maths)",           470, -315, "R", True),
        ("W17", "Int'l Manufacturing Ctr (IMC)",     470, -235, "R", True),
        ("W46", "Claycroft Residences (1–3)",        545, -140, "R", True),
        ("W21", "Int'l Digital Lab (IDL)",           545,  -60, "R", False),
        ("W28", "The Junction",                      545,   20, "R", True),
        ("W45", "Tocil Residences",                  545,  100, "R", False),
        ("W03", "Faculty of Arts Bldg (FAB)",        545,  180, "R", True),
        ("W44", "Arthur Vick Residences",            545,  260, "R", False),
        ("W04", "The Oculus",                        545,  340, "R", True),
        ("W43", "Jack Martin Residences",            545,  420, "R", False),
        ("W41", "Bluebell Residences (1–4)",         425,  505, "R", True),
        ("W40", "Rootes Residences (A–P)",           425,  585, "R", True),

        # CENTRAL CORE CALLOUTS (staggered cleanly left-to-right so ZERO leaders cross!)
        ("W37", "Radcliffe House",                  -385,  245, "L", False),
        ("W05", "Social Sciences",                  -335,  325, "L", True),
        ("W01", "Main Library",                     -305,  405, "L", True),
        ("W02", "Warwick Arts Centre",               -45,  705, "L", True),
        ("W29", "Senate House",                      -45,  785, "L", True),
        ("W32", "Students' Union & Rootes",          -45,  865, "L", True),

        # GIBBET HILL CAMPUS (Bottom-right, pulled cleanly LEFT into open parkland)
        ("W57", "Life Sciences Teaching Labs",       485,  665, "L", False),
        ("W58", "IBRB (Biomedical Research)",        485,  745, "L", True),
        ("W56", "Warwick Medical School",            485,  835, "L", True),
        ("W59", "Clinical Trials Unit & CMCB",       485,  935, "L", False),
    ],
    "C": [
        # Left column — ordered strictly top-to-bottom matching target Y, pushed cleanly to left edge
        ("W12", "Physics & Physical Sci",           -182, -225, "L", True),
        ("W13", "MAS Building",                     -182, -185, "L", False),
        ("W08", "Warwick Business School",          -192, -110, "L", True),
        ("W07", "Ramphal Building",                 -182,  -62, "L", False),
        ("W37", "Radcliffe House",                  -182,   72, "L", True),
        ("W05", "Social Sciences",                  -162,  122, "L", True),
        ("W09", "WBS Teaching Centre",              -162,  166, "L", False),
        ("W53", "Cryfield Cottages",                -162,  212, "L", False),
        # Right column — ordered strictly top-to-bottom matching target Y, pushed cleanly right
        ("W14", "School of Engineering",              96, -225, "R", True),
        ("W11", "Chemistry & Concourse",             128, -182, "R", True),
        ("W06", "Humanities & Psychology",           168, -142, "R", True),
        ("W28", "The Junction",                      225,  -95, "R", True),
        ("W01", "Main Library",                      205,  -48, "R", True),
        ("W03", "Faculty of Arts (FAB)",             205,   -2, "R", True),
        ("W29", "Senate House",                      218,   45, "R", True),
        ("W04", "The Oculus",                        218,   94, "R", True),
        ("W02", "Warwick Arts Centre",               165,  158, "R", True),
        ("W32", "Students' Union & SUHQ",            165,  210, "R", True),
    ],
    "G": [
        # Left column — clean non-crossing progression down west margin
        ("W30", "University House",                 -165, -220, "L", True),
        ("W16", "Lord Bhattacharyya (NAIC)",        -172, -125, "L", True),
        ("W15", "Energy Innovation Ctr",            -155,   72, "L", True),
        ("W12", "Physics & Physical Sci",           -175,  145, "L", False),
        ("W13", "MAS Building",                     -185,  212, "L", False),
        # Right column — clean non-crossing progression down east margin
        ("W79", "Science Park Core (Partner)",        88, -222, "R", True),
        ("W78", "Riley Court",                       115, -175, "R", False),
        ("W26", "Degree Apprenticeship (DAC)",       172, -128, "R", True),
        ("W18", "Zeeman Building (Maths)",           185,  -80, "R", True),
        ("W19", "Mathematical Sciences (MSB)",       185,  -34, "R", True),
        ("W24", "MEC & IINM (WMG)",                  198,   12, "R", False),
        ("W22", "IIPSI & Computer Science",          198,   58, "R", False),
        ("W21", "Int'l Digital Lab (IDL)",           188,  106, "R", True),
        ("W23", "AMMC (Advanced Materials)",         188,  152, "R", False),
        ("W17", "Int'l Manufacturing (IMC)",         140,  195, "R", True),
        ("W14", "School of Engineering",              95,  232, "R", True),
    ],
}

PLACES = {
    "W": [
        ("Central Campus",           -185, -145, "zone", 0),
        ("Lakeside Village",         -780,  205, "zone", 0),
        ("Cryfield Village",         -140,  615, "zone", 0),
        ("Westwood Campus",           -35, -750, "zone", 0),
        ("Science Park",              270, -565, "zone", 0),
        ("Gibbet Hill Campus",        760,  890, "zone", 0),
        ("Tocil Wood",                685,   65, "land", 0),
        ("Cryfield Playing Fields",  -195,  965, "land", 0),
        ("Westwood Track & Fields",  -375, -795, "land", 0),
        ("Gibbet Hill Road",          335,  605, "road", 28),
        ("Kirby Corner Road",        -485, -265, "road", -42),
        ("Charter Avenue",            390, -1015, "road", 5),
        ("Scarman Road",             -375,   15, "road", -52),
        ("Leighfield Road",          -350,  635, "road", 0),
    ],
    "C": [
        ("Library Road",               -45,   48, "road", -44),
        ("University Road",            112,  112, "road", -45),
        ("Scarman Road",              -152,   22, "road", 76),
    ],
    "G": [
        ("Lord Bhattacharyya Way",     -78,   38, "road", -42),
        ("Lynchgate Road",             168, -195, "road", 16),
    ],
}

SURROUNDING = {
    "W": [
        ("Cannon Park Shopping Ctr",   480, -640, 498, -640, 480, -611),
        ("Xcel Leisure Centre",      -1055, -985, None, None, None, None),
        ("Kenilworth Rd (A429) →",     765, 1020, None, None, None, None),
    ],
    "C": [],
    "G": [],
}

def render_site_svg(site):
    lon0, lat0, W, H = LOCS[site]
    kx, ky = wgs84_ll(lon0, lat0)
    proj = lambda lon, lat: ((lon - lon0) * kx, (lat0 - lat) * ky)
    hw, hh = W / 2.0, H / 2.0
    is_main = (site == "W")
    min_seg = 0.9 if is_main else 0.4

    print(f"Rendering Site {site} ({W}x{H}m)...")
    layers, tree_pts = extract_base_layers(site)

    # Which items intersect this frame?
    site_items = []
    item_paths = {}
    item_anchors = {}
    zone_polys = defaultdict(list)

    for it in ITEMS:
        d_list = []
        any_in = False
        for oid in it["oids"]:
            g = GEOMS[oid]
            for r in g["outer"]:
                pts = [proj(p[0], p[1]) for p in r]
                if poly_intersects_box(pts, hw + 30, hh + 30):
                    any_in = True
                d_list.append(ring_to_path(pts, True, min_seg))
            for r in g["inner"]:
                pts = [proj(p[0], p[1]) for p in r]
                d_list.append(ring_to_path(pts, True, min_seg))
        if not any_in:
            continue
        site_items.append(it)
        item_paths[it["id"]] = "".join(p for p in d_list if p)
        # Anchor at centroid of largest constituent polygon (or weighted centroid)
        g0 = GEOMS[it["oids"][0]]
        pts0 = [proj(p[0], p[1]) for p in g0["outer"][0]]
        cx = sum(p[0] for p in pts0[:-1]) / max(1, len(pts0) - 1)
        cy = sum(p[1] for p in pts0[:-1]) / max(1, len(pts0) - 1)
        # Keep anchor clamped slightly inside if multi-part extends outside C/G
        if not (-hw <= cx <= hw and -hh <= cy <= hh):
            cx, cy = proj(it["cx"], it["cy"])
        item_anchors[it["id"]] = (cx, cy)
        if not it["partner"]:
            zone_polys[it["cat"]].append((cx, cy, math.sqrt(max(200, it["val"]))))

    out = []
    cid = f"w{site}-clip"
    hid = f"w{site}-hatch"
    out.append(f'<svg xmlns="http://www.w3.org/2000/svg" class="campus-svg" data-site="{site}" viewBox="{-hw:g} {-hh:g} {W} {H}" stroke-linejoin="round" stroke-linecap="round" fill-rule="evenodd" preserveAspectRatio="xMidYMid meet">')
    out.append(f'<defs><clipPath id="{cid}"><rect x="{-hw:g}" y="{-hh:g}" width="{W}" height="{H}"/></clipPath>')
    h_sz = 14 if is_main else 8
    h_sw = 2.6 if is_main else 1.5
    out.append(f'<pattern id="{hid}" width="{h_sz}" height="{h_sz}" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)"><line x1="0" y1="0" x2="0" y2="{h_sz}" stroke="#FAF8F2" stroke-width="{h_sw}" stroke-opacity="0.60"/></pattern></defs>')
    out.append(f'<g clip-path="url(#{cid})">')

    # 1. Background ground
    out.append(f'<rect x="{-hw:g}" y="{-hh:g}" width="{W}" height="{H}" fill="#EAE6DC"/>')

    # 2. Ground layer: campus boundary & green parkland/woods
    out.append('<g class="layer-ground">')
    if layers["campus"]:
        out.append('<path d="' + "".join(layers["campus"]) + f'" fill="#FAF8F2" stroke="#B7C4BC" stroke-width="{2.4 if is_main else 1.4}"/>')
    if layers["park"]:
        out.append('<path d="' + "".join(layers["park"]) + f'" fill="#D5E3CE" stroke="#BDD1B4" stroke-width="{1.0 if is_main else 0.6}"/>')
    out.append('</g>')

    if tree_pts:
        out.append('<g class="layer-trees" fill="#89AC7C" opacity="0.34">')
        step_skip = max(1, len(tree_pts) // (520 if is_main else 260))
        for tx, ty, tr in tree_pts[::step_skip]:
            out.append(f'<circle cx="{fmt(tx)}" cy="{fmt(ty)}" r="{fmt(tr)}"/>')
        out.append('</g>')

    # 3. Soft functional zone halos
    out.append('<g class="layer-halos">')
    for z, pts_r in zone_polys.items():
        wash = CAT_COLORS[z][2]
        out.append(f'<g class="zone-wash" data-zone="{z}" opacity="0.58">')
        for cx, cy, rad in pts_r:
            hr = max(36.0, rad * 1.15) if is_main else max(18.0, rad * 0.68)
            out.append(f'<circle cx="{fmt(cx)}" cy="{fmt(cy)}" r="{fmt(hr)}" fill="{wash}"/>')
        out.append('</g>')
    out.append('</g>')

    # 4. Sports pitches & athletics track
    out.append('<g class="layer-sports" data-zone="体育">')
    if layers["pitch"]:
        out.append('<path d="' + "".join(layers["pitch"]) + f'" fill="#B5D1A2" stroke="#6E9954" stroke-width="{1.4 if is_main else 0.9}"/>')
    out.append('</g>')

    # 5. Water & Streams (Lakeside artificial lakes & Canley Brook!)
    if layers["water"]:
        out.append('<path d="' + "".join(layers["water"]) + f'" fill="#B3D1DC" stroke="#7FA9BA" stroke-width="{2.2 if is_main else 1.2}"/>')
    if layers["canal"]:
        out.append('<path d="' + "".join(layers["canal"]) + f'" fill="none" stroke="#9AC2D1" stroke-width="{4.6 if is_main else 2.6}"/>')

    # 6. Roads (5 tiers, cased strokes — scaled nicely for 1:8000 vs 1:5000!)
    s_fac = 1.0 if is_main else 0.52
    road_specs = [
        ("path",    3.4*s_fac, "#D8D3C8", 2.0*s_fac, "#F5F2EA"),
        ("drive",   5.6*s_fac, "#CFCAC0", 4.0*s_fac, "#FAF8F2"),
        ("road",    9.2*s_fac, "#C3BFB6", 7.4*s_fac, "#FCFBF7"),
        ("bigroad", 13.4*s_fac, "#B4B6B0", 11.2*s_fac, "#FFFFFF"),
        ("axis",    15.4*s_fac, "#8E9FA8", 12.8*s_fac, "#FFFFFF"),
    ]
    for rk, sw_o, c_o, sw_i, c_i in road_specs:
        if layers[rk]:
            d = "".join(layers[rk])
            out.append(f'<path d="{d}" fill="none" stroke="{c_o}" stroke-width="{sw_o:.1f}"/>')
            out.append(f'<path d="{d}" fill="none" stroke="{c_i}" stroke-width="{sw_i:.1f}"/>')

    # 7. Context (non-campus & multi-storey car parks) buildings
    out.append('<g class="layer-context">')
    if layers["bld"]:
        out.append('<path d="' + "".join(layers["bld"]) + f'" fill="#DCD8CE" stroke="#C6C1B5" stroke-width="{1.0 if is_main else 0.6}"/>')
    out.append('</g>')

    # 8. Campus building subtle drop shadows
    sh_off = 6.0 if is_main else 3.0
    out.append(f'<g class="layer-shadows" transform="translate({sh_off},{sh_off})" fill="#32473D" opacity="0.16">')
    all_c_d = "".join(item_paths[it["id"]] for it in site_items if item_paths.get(it["id"]))
    if all_c_d:
        out.append(f'<path d="{all_c_d}"/>')
    out.append('</g>')

    # 9. Campus buildings (interactive, colored by functional zone)
    out.append('<g class="campus-bld">')
    for it in site_items:
        uid = it["id"]
        d = item_paths[uid]
        z = it["cat"]
        fc, sc, _ = CAT_COLORS[z]
        sw = "1.4" if is_main else "0.9"
        out.append(f'<g class="building" data-id="{uid}" data-zone="{z}"><title>{escape(uid + " · " + it["name"] + "（" + it["name_cn"] + "）")}</title>')
        out.append(f'<path class="b-shape" d="{d}" fill="{fc}" stroke="{sc}" stroke-width="{sw}"/>')
        if it["partner"]:
            out.append(f'<path class="b-hatch" d="{d}" fill="url(#{hid})" pointer-events="none"/>')
        out.append('</g>')
    out.append('</g>')

    # 10. Internal subtle grid crosses (matching Manchester's 360 m grid on Main Map W)
    if is_main:
        out.append('<g class="layer-grid" stroke="#8C9EA6" stroke-width="1.1" opacity="0.58" pointer-events="none">')
        for i in range(1, 6):
            for j in range(1, 6):
                gx = -hw + W * i / 6.0
                gy = -hh + H * j / 6.0
                out.append(f'<path d="M{fmt(gx-8)},{fmt(gy)}h16M{fmt(gx)},{fmt(gy-8)}v16"/>')
        out.append('</g>')

    # 11. Place / District / Road labels
    out.append('<g class="place" pointer-events="none">')
    for txt, px, py, style, ang in PLACES[site]:
        if style == "zone":
            fs = 24.0 if is_main else 11.5
            tw = est_text_width(txt, fs) + (26 if is_main else 14)
            th = fs * 1.52
            rot = f" rotate({ang})" if ang else ""
            out.append(f'<g transform="translate({fmt(px)} {fmt(py)}){rot}"><rect x="{fmt(-tw/2)}" y="{fmt(-th/2)}" width="{fmt(tw)}" height="{fmt(th)}" rx="{6 if is_main else 3}" fill="#FAF8F2" fill-opacity="0.90" stroke="#B7C2C4" stroke-width="{1.3 if is_main else 0.8}"/><text x="0" y="{1 if is_main else 0.5}" text-anchor="middle" dominant-baseline="central" font-size="{fs}" font-weight="700" letter-spacing="{0.8 if is_main else 0.4}" fill="#2A4252">{escape(txt)}</text></g>')
        elif style == "land":
            fs = 22.5 if is_main else 10.5
            out.append(f'<text x="{fmt(px)}" y="{fmt(py)}" text-anchor="middle" dominant-baseline="central" font-size="{fs}" font-weight="600" font-style="italic" fill="#466B42" opacity="0.90">{escape(txt)}</text>')
        elif style == "road":
            fs = 19.5 if is_main else 9.5
            tw = est_text_width(txt, fs) + (16 if is_main else 9)
            th = fs * 1.35
            rot = f" rotate({ang})" if ang else ""
            out.append(f'<g transform="translate({fmt(px)} {fmt(py)}){rot}"><rect x="{fmt(-tw/2)}" y="{fmt(-th/2)}" width="{fmt(tw)}" height="{fmt(th)}" rx="{4 if is_main else 2}" fill="#FCFBF7" fill-opacity="0.86"/><text x="0" y="0.4" text-anchor="middle" dominant-baseline="central" font-size="{fs}" font-weight="600" fill="#4E6674">{escape(txt)}</text></g>')
    out.append('</g>')

    # 12. Callout Leaders & Building Name Pills (with automatic collision check!)
    fs = 24.5 if is_main else 10.2
    pill_h = 36.5 if is_main else 15.8
    dot_r = 4.2 if is_main else 2.0
    stub = 18.0 if is_main else 8.0
    l_w_bg = 4.6 if is_main else 2.2
    l_w_fg = 1.75 if is_main else 0.90
    anc_r = 4.8 if is_main else 2.3

    leaders_svg = []
    pills_svg = []
    placed_boxes = []

    item_by_id = {x["id"]: x for x in site_items}
    for uid, label_txt, lx, ly, side, bold in LABELS[site]:
        if uid not in item_by_id:
            print(f"  [WARN {site}] Label {uid} not in frame items!")
            continue
        it = item_by_id[uid]
        z = it["cat"]
        fc = CAT_COLORS[z][0]
        ax, ay = item_anchors[uid]
        tw = est_text_width(label_txt, fs) + (34.0 if is_main else 17.0)
        pad_edge = 14.0 if is_main else 7.0
        if side == "L":
            rx = max(-hw + pad_edge, lx - tw)
            ex = rx + tw
            sx = ex + stub
        else:
            rx = min(hw - pad_edge - tw, lx)
            ex = rx
            sx = ex - stub
        ry = max(-hh + (12.0 if is_main else 6.0), min(hh - (12.0 if is_main else 6.0) - pill_h, ly - pill_h / 2.0))
        cy_pill = ry + pill_h / 2.0

        box = (rx, ry, rx + tw, ry + pill_h)
        tol = 4.0 if is_main else 1.5
        for p_uid, pb in placed_boxes:
            if not (box[2] < pb[0] + tol or box[0] > pb[2] - tol or box[3] < pb[1] + tol*0.5 or box[1] > pb[3] - tol*0.5):
                print(f"  [OVERLAP {site}] {uid} ({label_txt}) overlaps {p_uid} box={[round(v,1) for v in box]} vs {[round(v,1) for v in pb]}")
        placed_boxes.append((uid, box))

        leaders_svg.append(
            f'<g class="leader" data-zone="{z}" data-ref="{uid}" pointer-events="none">'
            f'<path d="M{fmt(ex)},{fmt(cy_pill)}L{fmt(sx)},{fmt(cy_pill)}L{fmt(ax)},{fmt(ay)}" fill="none" stroke="#FAF8F2" stroke-width="{l_w_bg}" opacity="0.92"/>'
            f'<path d="M{fmt(ex)},{fmt(cy_pill)}L{fmt(sx)},{fmt(cy_pill)}L{fmt(ax)},{fmt(ay)}" fill="none" stroke="#364D5B" stroke-width="{l_w_fg}"/>'
            f'<circle cx="{fmt(ax)}" cy="{fmt(ay)}" r="{anc_r}" fill="{fc}" stroke="#FAF8F2" stroke-width="{2.0 if is_main else 1.1}"/>'
            f'</g>'
        )
        fw = "700" if bold else "600"
        dx_dot = rx + (14.0 if is_main else 7.2)
        dx_txt = rx + (25.0 if is_main else 13.0)
        pills_svg.append(
            f'<g class="mapname" data-ref="{uid}" data-zone="{z}">'
            f'<rect x="{fmt(rx)}" y="{fmt(ry)}" width="{fmt(tw)}" height="{fmt(pill_h)}" rx="{5.5 if is_main else 3.0}" fill="#FCFBF7" fill-opacity="0.95" stroke="{fc}" stroke-opacity="0.55" stroke-width="{1.5 if is_main else 0.9}"/>'
            f'<circle cx="{fmt(dx_dot)}" cy="{fmt(cy_pill)}" r="{dot_r}" fill="{fc}"/>'
            f'<text x="{fmt(dx_txt)}" y="{fmt(cy_pill + (0.8 if is_main else 0.4))}" dominant-baseline="central" font-size="{fs}" font-weight="{fw}" fill="#162530">{escape(label_txt)}</text>'
            f'</g>'
        )

    # 13. Surrounding non-campus landmark diamonds (grey)
    s_fs = 23.0 if is_main else 11.0
    s_ph = 34.5 if is_main else 16.5
    for label_txt, lx, ly, sx, sy, ax, ay in SURROUNDING[site]:
        tw = est_text_width(label_txt, s_fs) + (32.0 if is_main else 16.0)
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
        ddx = rx + 14.0
        dtx = rx + 25.0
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

    if site == "W":
        ov_paths = []
        for it in site_items:
            fc = CAT_COLORS[it["cat"]][0]
            ov_paths.append(
                f'<path class="ov-w" data-id="{it["id"]}" data-zone="{it["cat"]}" d="{item_paths[it["id"]]}" fill="{fc}" stroke="#10494A" stroke-width="1.1"/>'
            )
        with open(os.path.join(OUT, "ov_W_paths.txt"), "w") as f:
            f.write("".join(ov_paths))
        print(f"  Saved overlay paths for W ({len(ov_paths)} buildings)")

for s in ("W", "C", "G"):
    render_site_svg(s)
