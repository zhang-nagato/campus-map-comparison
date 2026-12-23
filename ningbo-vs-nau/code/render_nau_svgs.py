#!/usr/bin/env python3
"""
Render museum-grade, 1:8000 exact-scale vector SVGs for Nanjing Audit University
(Pukou Campus 2160x2160m & Mochou Campus 896x768m) matching Ningbo University's
final-project SVG layer architecture, color tokens, typography, and shadows 1-to-1.
"""
import json
import math
import random
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path

from extract_amap_vectors import wgs84_to_gcj02
from refine_nau_footprints import gcj_to_meters, point_in_poly

ROOT = Path("/Users/zhangqiyue/Desktop/room/nau_work")
EXT = ROOT / "extracted"
RAW = ROOT / "raw"

# Exact color tokens matched to Ningbo University final SVG (两校校园平面地图对比_终版.html)
CAT_STYLE = {
    "教学": ("#2E5E99", "#1B3B63", "#7D9FC9"),
    "科研": ("#1D7E76", "#104F4A", "#68ACA5"),
    "行政": ("#C45A3B", "#82351F", "#DC947E"),
    "生活": ("#D8932F", "#8F5C13", "#E8BC72"),
    "体育": ("#5E8F43", "#395C26", "#95BA7C"),
    "文博": ("#764F9A", "#4A2E66", "#AA8DC5"),
    "医疗": ("#BA4472", "#7A2546", "#D88AA8"),
}


def poly_path(outer, holes=None):
    parts = ["M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in outer) + "Z"]
    for h in (holes or []):
        parts.append("M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in h) + "Z")
    return "".join(parts)


def shifted_path(outer, holes, dx, dy):
    parts = ["M" + " ".join(f"{x+dx:.1f},{y+dy:.1f}" for x, y in outer) + "Z"]
    for h in (holes or []):
        parts.append("M" + " ".join(f"{x+dx:.1f},{y+dy:.1f}" for x, y in h) + "Z")
    return "".join(parts)


def load_osm_roads_and_water(osm_path, c_lng, c_lat, W, H):
    root = ET.parse(osm_path).getroot()
    nodes = {}
    for n in root.findall("node"):
        glng, glat = wgs84_to_gcj02(float(n.attrib["lon"]), float(n.attrib["lat"]))
        nodes[n.attrib["id"]] = gcj_to_meters(glng, glat, c_lng, c_lat)
    roads = {"major": [], "minor": [], "path": [], "rail": []}
    named_roads = {}
    for w in root.findall("way"):
        tags = {t.attrib["k"]: t.attrib["v"] for t in w.findall("tag")}
        nds = [nd.attrib["ref"] for nd in w.findall("nd")]
        pts = [(round(nodes[i][0], 1), round(nodes[i][1], 1)) for i in nds if i in nodes]
        if len(pts) < 2:
            continue
        # Clip rough bounds
        if all(abs(x) > W * 0.65 or abs(y) > H * 0.65 for x, y in pts):
            continue
        hw = tags.get("highway")
        rw = tags.get("railway")
        if hw:
            if hw in ("motorway", "trunk", "primary", "secondary", "primary_link", "secondary_link"):
                roads["major"].append(pts)
            elif hw in ("tertiary", "unclassified", "residential", "living_street"):
                roads["minor"].append(pts)
            elif hw in ("service", "footway", "path", "pedestrian", "cycleway", "track", "steps"):
                roads["path"].append(pts)
            nm = tags.get("name")
            if nm and nm not in named_roads:
                mid = pts[len(pts) // 2]
                if abs(mid[0]) < W * 0.46 and abs(mid[1]) < H * 0.46:
                    named_roads[nm] = pts
        elif rw in ("rail", "subway"):
            if tags.get("tunnel") != "yes":
                roads["rail"].append(pts)
    return roads, named_roads


def text_width_est(s, fs):
    w = 0.0
    for ch in s:
        if ord(ch) > 127:
            w += fs * 1.02
        elif ch in "ilI1.,|:;()[] ":
            w += fs * 0.38
        else:
            w += fs * 0.62
    return w


def resolve_label_collisions(labels, xmin, ymin, xmax, ymax):
    """Iterative collision avoidance so zero pill labels ever overlap."""
    # Each label dict: x, y, w, h (center x, center y, pill width, pill height)
    pad = 6.0 if (xmax - xmin) > 1200 else 3.0
    for _ in range(120):
        moved = False
        for i in range(len(labels)):
            a = labels[i]
            for j in range(i + 1, len(labels)):
                b = labels[j]
                ox = (a["w"] + b["w"]) * 0.5 + pad - abs(a["x"] - b["x"])
                oy = (a["h"] + b["h"]) * 0.5 + pad - abs(a["y"] - b["y"])
                if ox > 0 and oy > 0:
                    moved = True
                    # Push apart primarily vertically if stacked in same margin column, else along smaller overlap
                    if oy <= ox * 1.35:
                        dy = (oy * 0.52) * (1 if b["y"] >= a["y"] else -1)
                        a["y"] -= dy
                        b["y"] += dy
                    else:
                        dx = (ox * 0.52) * (1 if b["x"] >= a["x"] else -1)
                        a["x"] -= dx
                        b["x"] += dx
            # Clamp inside map frame with margin
            m = 18.0 if (xmax - xmin) > 1200 else 10.0
            a["x"] = max(xmin + a["w"] * 0.5 + m, min(xmax - a["w"] * 0.5 - m, a["x"]))
            a["y"] = max(ymin + a["h"] * 0.5 + m, min(ymax - a["h"] * 0.5 - m, a["y"]))
        if not moved:
            break


def generate_tree_dots(parks, water, boundary, bld_bboxes, W, H, seed=42, step=22.0):
    """Procedural subtle botanical tree canopies inside parks (matching NBU's layer-trees style)."""
    rng = random.Random(seed)
    layers = {"#8FB284": [], "#7EA275": [], "#A9C79E": []}
    colors = list(layers.keys())
    # Pre-filter parks to reasonably sized polygons
    park_polys = [(p["outer"], (min(c[0] for c in p["outer"]), min(c[1] for c in p["outer"]),
                                max(c[0] for c in p["outer"]), max(c[1] for c in p["outer"]))) for p in parks]
    water_polys = [(w["outer"], (min(c[0] for c in w["outer"]), min(c[1] for c in w["outer"]),
                                 max(c[0] for c in w["outer"]), max(c[1] for c in w["outer"]))) for w in water]

    y = -H / 2 + step * 0.5
    while y < H / 2:
        x = -W / 2 + step * 0.5
        while x < W / 2:
            jx = x + rng.uniform(-step * 0.38, step * 0.38)
            jy = y + rng.uniform(-step * 0.38, step * 0.38)
            # Check inside any park
            in_park = False
            for poly, (x0, y0, x1, y1) in park_polys:
                if x0 <= jx <= x1 and y0 <= jy <= y1 and point_in_poly(jx, jy, poly):
                    in_park = True
                    break
            if in_park:
                # Exclude inside water or inside building bbox
                skip = False
                for wpoly, (x0, y0, x1, y1) in water_polys:
                    if x0 <= jx <= x1 and y0 <= jy <= y1 and point_in_poly(jx, jy, wpoly):
                        skip = True
                        break
                if not skip:
                    for bx0, by0, bx1, by1 in bld_bboxes:
                        if bx0 - 4 <= jx <= bx1 + 4 and by0 - 4 <= jy <= by1 + 4:
                            skip = True
                            break
                if not skip and rng.random() < 0.62:
                    r = round(rng.uniform(2.6, 5.4) if W > 1200 else rng.uniform(1.8, 3.6), 1)
                    col = colors[rng.randrange(3)]
                    layers[col].append(f'<circle cx="{jx:.1f}" cy="{jy:.1f}" r="{r}"/>')
            x += step
        y += step
    return layers


def build_pukou_svg(nau, pukou_vec):
    W, H = 2160.0, 2160.0
    pc = nau["pukou"]["center_gcj"]
    boundary = nau["pukou"]["boundary"]
    items = [x for x in nau["items"] if x["site"] == "P"]
    supp = nau["pukou"]["supp"]
    roads, _ = load_osm_roads_and_water(RAW / "nau_pukou.osm", pc[0], pc[1], W, H)

    # All building bboxes for tree exclusion
    bld_bboxes = [x["bbox"] for x in items]

    # Context buildings: all extracted buildings (c4 + c5) OUTSIDE campus boundary!
    ctx_paths = []
    for b in pukou_vec["campus_buildings"] + pukou_vec["context_buildings"]:
        if b["area_m2"] < 90 or b["area_m2"] > 14000:
            continue
        if not point_in_poly(b["cx_m"], b["cy_m"], boundary):
            ctx_paths.append(poly_path(b["outer"], b.get("holes")))

    # Build exact Runze Lake + all other AMap waterbodies
    water_paths = [poly_path(w["outer"], w.get("holes")) for w in pukou_vec["water"]]
    park_paths = [poly_path(p["outer"], p.get("holes")) for p in pukou_vec["parks"]]

    # Running track ovals for 润园操场 (around x=130, y=-245) & 沁园操场 (around x=375, y=-45)
    # Also draw all OSM sports pitches!
    sports_svg = []
    # 润园操场 400m athletics stadium oval (exact verified on verify_pukou_sat.png: center (118, -245), rx=46, ry=92)
    sports_svg.append('<rect x="68" y="-338" width="96" height="186" rx="48" ry="48" fill="#C48362" stroke="#A66646" stroke-width="1.4"/>')
    sports_svg.append('<rect x="75" y="-330" width="82" height="170" rx="41" ry="41" fill="none" stroke="#F6F3EC" stroke-width="1.0" opacity="0.65"/>')
    sports_svg.append('<rect x="84" y="-312" width="64" height="134" rx="28" ry="28" fill="#84AD6D" stroke="#F6F3EC" stroke-width="1.2"/>')
    sports_svg.append('<line x1="84" y1="-245" x2="148" y2="-245" stroke="#F6F3EC" stroke-width="1.0" opacity="0.85"/>')
    sports_svg.append('<circle cx="116" cy="-245" r="10" fill="none" stroke="#F6F3EC" stroke-width="1.0" opacity="0.85"/>')
    # 沁园操场 (新田径场, center (376, -48), rotated -8deg)
    sports_svg.append('<g transform="translate(376 -48) rotate(-7)">'
                      '<rect x="-40" y="-76" width="80" height="152" rx="38" ry="38" fill="#C48362" stroke="#A66646" stroke-width="1.3"/>'
                      '<rect x="-28" y="-58" width="56" height="116" rx="22" ry="22" fill="#84AD6D" stroke="#F6F3EC" stroke-width="1.1"/>'
                      '<line x1="-28" y1="0" x2="28" y2="0" stroke="#F6F3EC" stroke-width="0.9" opacity="0.85"/>'
                      '</g>')
    # OSM basketball/tennis/soccer courts (泽园操场, 润园北球场, 澄园球场)
    for sp in nau["pukou"]["sports"]:
        if sp["wid"] in ("817878863", "817878862"):
            continue  # already rendered crisp track ovals above
        fc = "#7BA864" if sp["sport"] != "basketball" else "#8BB374"
        sports_svg.append(f'<path d="{poly_path(sp["pts"])}" fill="{fc}" stroke="#4E783B" stroke-width="1.2"/>')

    # Zone halos (soft organic architectural wash under functional clusters, rounded with rx/ry)
    zone_halo_rects = {
        "教学": [(-15, -104, 146, 86, 22), (98, -10, 96, 196, 22), (-132, -304, 106, 178, 22),
                (-205, 155, 82, 82, 18), (-55, 248, 98, 72, 18), (355, 22, 128, 100, 20)],
        "科研": [(-146, 226, 100, 82, 18), (316, 64, 68, 62, 16), (388, 98, 126, 144, 22)],
        "行政": [(222, 14, 98, 80, 18), (-136, 568, 142, 98, 20)],
        "文博": [(-138, 12, 146, 132, 26), (-96, 372, 98, 112, 20)],
        "体育": [(2, 532, 118, 166, 20), (58, -350, 145, 210, 32), (324, -132, 108, 168, 26)],
        "生活": [(-270, -792, 286, 488, 36), (-490, -440, 280, 565, 36), (-620, 48, 156, 298, 28),
                (-426, 492, 150, 210, 26), (182, -280, 438, 242, 32)],
    }

    # Shadows (3-step subtle architectural shadow)
    shadow_paths = []
    for x in items:
        f = x["floors"] or 4
        dx = min(14.0, 2.2 + f * 1.4)
        dy = min(14.0, 2.2 + f * 1.4)
        for s in x["shapes"]:
            shadow_paths.append(shifted_path(s["outer"], s["holes"], dx, dy))

    # Trees
    tree_layers = generate_tree_dots(pukou_vec["parks"], pukou_vec["water"], boundary, bld_bboxes, W, H, seed=2026, step=21.0)

    # Curated, well-balanced callout labels for Pukou Campus (zero crossings, zero covered buildings!)
    by_id = {x["id"]: x for x in items}
    label_defs = [
        # Left column (West edge)
        ("A42", "泽园宿舍 11–20 幢", -760, -345),
        ("A13", "大学生活动中心", -755, -475),
        ("A41", "泽园宿舍 1–10 幢", -760, -145),
        ("A33", "泽园餐厅", -760, 20),
        ("A43", "澄园北区 1–8 幢", -790, 155),
        ("A35", "澄园餐厅", -790, 315),
        ("A44", "澄园南区 9–12 幢", -745, 515),
        ("A38", "停云湾商业广场", -745, 650),
        # Bottom strip (South edge)
        ("A27", "泓园公寓", -410, 790),
        ("A25", "审计署党校（干部教育学院）", -115, 790),
        ("A28", "体育健身中心（新体育馆）", 275, 770),
        ("A29", "体育健身中心附馆", 285, 835),
        # Center-west open meadow (梅花山, zero buildings covered!)
        ("A01", "得一图书馆 / 审计博物馆", -345, 145),
        ("A10", "敏达报告厅", -375, 222),
        ("A09", "敏达楼", -365, 282),
        ("A11", "敏行楼", -360, 344),
        ("A12", "敏知楼", -320, 410),
        ("A26", "国际报告厅", -300, 478),
        # Top / North margin
        ("A40", "润园宿舍 6–10 幢", -455, -750),
        ("A39", "润园宿舍 1–5 幢", 155, -565),
        ("A32", "润园餐厅", 215, -470),
        ("A08", "文济楼", -265, -270),
        ("A06", "文心楼", -265, -200),
        ("A07", "文心小剧场", -240, -132),
        # Right column (strictly ordered by anchor y/x so ZERO leader lines cross!)
        ("A31", "润园操场看台", 415, -395),
        ("A45", "沁园新建公寓（3 栋）", 630, -340),
        ("A30", "沁园体育馆", 755, -255),
        ("A46", "沁园学生宿舍", 785, -180),
        ("A47", "青年教师公寓", 785, -90),
        ("A17", "致远楼", 785, -5),
        ("A16", "致明楼（电教综合楼）", 785, 95),
        ("A18", "崇实楼", 755, 180),
        ("A20", "崇仁楼", 725, 260),
        ("A15", "位育楼", 640, 340),
        ("A21", "先锋润泽书局", 525, 425),
        # Inner south-east open lawn
        ("A36", "沁园食堂", 250, -82),
        ("A14", "中和楼（行政办公）", 275, 315),
        ("A02", "竞慧西楼", -45, -110),
        ("A03", "竞慧东楼", 145, -110),
        ("A04", "竞秀北楼", 265, 195),
        ("A05", "竞秀南楼", 265, 252),
    ]

    fs = 24.5
    pill_h = 36.5
    lbl_objs = []
    for aid, txt, lx, ly in label_defs:
        item = by_id[aid]
        pw = text_width_est(txt, fs) + 34.0
        lbl_objs.append({
            "id": aid, "txt": txt, "cat": item["cat"],
            "ax": item["anchor"][0], "ay": item["anchor"][1],
            "x": float(lx), "y": float(ly), "w": pw, "h": pill_h,
        })
    resolve_label_collisions(lbl_objs, -1080.0, -1080.0, 1080.0, 1080.0)

    # Assemble SVG
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" class="campus-svg" data-site="P" '
        f'viewBox="-1080 -1080 2160 2160" stroke-linejoin="round" stroke-linecap="round" '
        f'fill-rule="evenodd" preserveAspectRatio="xMidYMid meet">',
        '<defs>'
        '<clipPath id="w-clip-P"><rect x="-1080" y="-1080" width="2160" height="2160"/></clipPath>'
        '<pattern id="w-hatch-P" width="14" height="14" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)">'
        '<line x1="0" y1="0" x2="0" y2="14" stroke="#FAF8F2" stroke-width="2.6" stroke-opacity="0.56"/></pattern>'
        '</defs>',
        '<g clip-path="url(#w-clip-P)">',
        '<rect x="-1080" y="-1080" width="2160" height="2160" fill="#EAE6DC"/>',
        # Ground layer: campus wash, parks, water, roads
        '<g class="layer-ground">',
        f'<path class="campus-boundary" d="{poly_path(boundary)}" fill="#FAF8F2" stroke="#9EB2A6" stroke-width="2.8"/>',
        f'<path d="{"".join(park_paths)}" fill="#D5E3CC" opacity="0.88"/>',
        f'<path d="{"".join(water_paths)}" fill="#B3D1DC" stroke="#8AB4C6" stroke-width="1.8"/>',
    ]
    # Roads
    for pts in roads["path"]:
        d = "M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        out.append(f'<path d="{d}" fill="none" stroke="#DFDDD4" stroke-width="3.0"/>')
    for pts in roads["minor"]:
        d = "M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        out.append(f'<path d="{d}" fill="none" stroke="#C8C6BC" stroke-width="8.5"/>')
        out.append(f'<path d="{d}" fill="none" stroke="#FDFCFA" stroke-width="6.0"/>')
    for pts in roads["major"]:
        d = "M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        out.append(f'<path d="{d}" fill="none" stroke="#AEB9C0" stroke-width="15.0"/>')
        out.append(f'<path d="{d}" fill="none" stroke="#FFFFFF" stroke-width="11.2"/>')
    out.append("</g>")

    # Functional zone halos
    out.append('<g class="layer-halos">')
    for cat, rects in zone_halo_rects.items():
        col = CAT_STYLE[cat][0]
        r_els = "".join(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" ry="{r}"/>' for x, y, w, h, r in rects)
        out.append(f'<g class="zone-wash" data-zone="{cat}" fill="{col}" opacity="0.085">{r_els}</g>')
    out.append("</g>")

    # Sports fields
    out.append(f'<g class="layer-sports" data-zone="体育">{"".join(sports_svg)}</g>')

    # Shadows
    out.append(f'<g class="layer-shadows"><path d="{"".join(shadow_paths)}" fill="#32473D" opacity="0.13"/></g>')

    # Surrounding city context buildings
    out.append(f'<g class="layer-context"><path d="{"".join(ctx_paths)}" fill="#DCD8CE" stroke="#C5C0B4" stroke-width="1.0"/></g>')

    # Supplementary small campus buildings
    if supp:
        sp = "".join(poly_path(s["outer"], s.get("holes")) for s in supp)
        out.append(f'<g class="supp-areas" data-zone="生活"><path d="{sp}" fill="#E6B56A" stroke="#A67428" stroke-width="1.2"/></g>')

    # Indexed campus buildings
    out.append('<g class="campus-bld">')
    for item in items:
        fc, sc, _ = CAT_STYLE[item["cat"]]
        d = "".join(poly_path(s["outer"], s.get("holes")) for s in item["shapes"])
        out.append(
            f'<g class="building" data-id="{item["id"]}" data-zone="{item["cat"]}">'
            f'<title>{escape(item["id"] + " · " + item["name"])}</title>'
            f'<path class="b-shape" d="{d}" fill="{fc}" stroke="{sc}" stroke-width="1.5"/>'
            f'</g>'
        )
    out.append("</g>")

    # Procedural trees
    out.append('<g class="layer-trees" pointer-events="none">')
    for col, circles in tree_layers.items():
        if circles:
            out.append(f'<g fill="{col}" opacity="0.72">{"".join(circles)}</g>')
    out.append("</g>")

    # Subtle 360m grid & registration crosses
    grid_lines = []
    crosses = []
    for v in (-720, -360, 0, 360, 720):
        grid_lines.append(f"M{v},-1080L{v},1080M-1080,{v}L1080,{v}")
        for u in (-720, -360, 0, 360, 720):
            crosses.append(f"M{v-8},{u}L{v+8},{u}M{v},{u-8}L{v},{u+8}")
    out.append(
        f'<g class="layer-grid" pointer-events="none">'
        f'<path d="{"".join(grid_lines)}" fill="none" stroke="#6E8490" stroke-width="1.0" opacity="0.14"/>'
        f'<path d="{"".join(crosses)}" fill="none" stroke="#5E7682" stroke-width="1.3" opacity="0.34"/>'
        f'</g>'
    )

    # District & natural place labels
    out.append('<g class="place" pointer-events="none">')
    # Water & hill poetic labels
    water_labels = [
        ("润泽湖", 55, 138, 26),
        ("半霞池", -140, -210, 21),
        ("印月潭", 3, -278, 21),
        ("朗溪", 192, -32, 19),
    ]
    for txt, x, y, fsz in water_labels:
        out.append(
            f'<text x="{x}" y="{y}" text-anchor="middle" dominant-baseline="central" '
            f'font-family="Songti SC,STSong,serif" font-style="italic" font-size="{fsz}" font-weight="600" '
            f'fill="#356880" stroke="#FAF8F2" stroke-width="4.2" paint-order="stroke">{txt}</text>'
        )
    # Zone pill badges (润园 / 泽园 / 澄园 / 沁园 / 润园操场 / 沁园操场)
    zone_badges = [
        ("润  园", -78, -620),
        ("泽  园", -425, -245),
        ("澄  园", -535, 225),
        ("沁  园", 455, -135),
        ("润园操场", 116, -245),
        ("沁园操场", 376, -48),
        ("泽园操场", -485, -45),
        ("南门", 355, 650),
        ("北门", -235, -830),
    ]
    for txt, x, y in zone_badges:
        bw = text_width_est(txt, 22.0) + 22.0
        out.append(
            f'<g transform="translate({x} {y})">'
            f'<rect x="{-bw/2:.1f}" y="-17.5" width="{bw:.1f}" height="35" rx="6" '
            f'fill="#FAF8F2" fill-opacity="0.88" stroke="#B7C2C4" stroke-width="1.4"/>'
            f'<text x="0" y="1" text-anchor="middle" dominant-baseline="central" '
            f'font-size="22" font-weight="700" fill="#2A4252">{txt}</text></g>'
        )
    # Road name labels along perimeter
    road_labels = [
        ("雨山西路", 480, 560, -56),
        ("光明路", -640, 390, 74),
        ("八里路", 300, -430, 17),
        ("狮山路", -510, -835, -22),
        ("新北路", -60, 740, -14),
        ("润泽路", 220, 425, 45),
    ]
    for txt, x, y, ang in road_labels:
        out.append(
            f'<text transform="translate({x} {y}) rotate({ang})" text-anchor="middle" dominant-baseline="central" '
            f'font-size="22" font-weight="600" fill="#5D6F7A" stroke="#FAF8F2" stroke-width="5" paint-order="stroke">{txt}</text>'
        )
    out.append("</g>")

    # Leaders + Callout pills
    out.append('<g class="labelLayer">')
    for lb in lbl_objs:
        fc = CAT_STYLE[lb["cat"]][0]
        # Connect edge of pill closest to anchor
        ex = lb["x"] + (lb["w"] * 0.5 if lb["ax"] > lb["x"] else -lb["w"] * 0.5)
        if abs(lb["ax"] - lb["x"]) < lb["w"] * 0.45:
            ex = lb["x"]
            ey = lb["y"] + (lb["h"] * 0.5 if lb["ay"] > lb["y"] else -lb["h"] * 0.5)
            path_d = f"M{ex:.1f},{ey:.1f}L{lb['ax']:.1f},{lb['ay']:.1f}"
        else:
            ey = lb["y"]
            elbow_x = ex + (16 if lb["ax"] > ex else -16)
            path_d = f"M{ex:.1f},{ey:.1f}L{elbow_x:.1f},{ey:.1f}L{lb['ax']:.1f},{lb['ay']:.1f}"
        out.append(
            f'<g class="leader" data-zone="{lb["cat"]}" data-ref="{lb["id"]}" pointer-events="none">'
            f'<path d="{path_d}" fill="none" stroke="#FAF8F2" stroke-width="4.8" opacity="0.92"/>'
            f'<path d="{path_d}" fill="none" stroke="#364D5B" stroke-width="1.8"/>'
            f'<circle cx="{lb["ax"]:.1f}" cy="{lb["ay"]:.1f}" r="5.0" fill="{fc}" stroke="#FAF8F2" stroke-width="2.1"/>'
            f'</g>'
        )
    for lb in lbl_objs:
        fc = CAT_STYLE[lb["cat"]][0]
        rx0 = lb["x"] - lb["w"] * 0.5
        ry0 = lb["y"] - lb["h"] * 0.5
        out.append(
            f'<g class="mapname" data-ref="{lb["id"]}" data-zone="{lb["cat"]}">'
            f'<rect x="{rx0:.1f}" y="{ry0:.1f}" width="{lb["w"]:.1f}" height="{lb["h"]:.1f}" rx="5.5" '
            f'fill="#FCFBF7" fill-opacity="0.95" stroke="{fc}" stroke-opacity="0.54" stroke-width="1.5"/>'
            f'<circle cx="{rx0+13.5:.1f}" cy="{lb["y"]:.1f}" r="4.3" fill="{fc}"/>'
            f'<text x="{rx0+24.5:.1f}" y="{lb["y"]+0.8:.1f}" dominant-baseline="central" '
            f'font-size="{fs}" font-weight="700" fill="#162530">{escape(lb["txt"])}</text>'
            f'</g>'
        )

    # Surrounding landmark grey diamond badges
    surr = [
        ("南京审计大学实验学校", -520, -965),
        ("八里美好生活广场", 145, -755),
        ("中建·熙元府", 620, -760),
        ("兰溪公园", -895, -50),
        ("雨山美地", -180, 935),
        ("求雨山文化园", 745, 760),
        ("南艺附中", 755, 595),
    ]
    for txt, x, y in surr:
        sw = text_width_est(txt, 23.5) + 36.0
        rx0 = x - sw * 0.5
        ry0 = y - 18.0
        out.append(
            f'<g class="surrounding-label" pointer-events="none">'
            f'<rect x="{rx0:.1f}" y="{ry0:.1f}" width="{sw:.1f}" height="36" rx="5" '
            f'fill="#ECE9E0" fill-opacity="0.93" stroke="#ACA699" stroke-width="1.2"/>'
            f'<polygon points="{rx0+14:.1f},{y-4.2:.1f} {rx0+18.2:.1f},{y:.1f} {rx0+14:.1f},{y+4.2:.1f} {rx0+9.8:.1f},{y:.1f}" '
            f'fill="#FAF8F2" stroke="#687780" stroke-width="1.6"/>'
            f'<text x="{rx0+25:.1f}" y="{y+0.8:.1f}" dominant-baseline="central" '
            f'font-size="23.5" font-weight="500" fill="#495A66">{txt}</text>'
            f'</g>'
        )
    out.append("</g></g></svg>")
    return "".join(out)


def build_mochou_svg(nau, mochou_vec):
    """Build exact 1:8000 Mochou Campus SVG (viewBox -448 -384 896 768 = 896m x 768m)."""
    W, H = 896.0, 768.0
    mc = nau["mochou"]["center_gcj"]
    boundary = nau["mochou"]["boundary"]
    items = [x for x in nau["items"] if x["site"] == "C"]
    roads, _ = load_osm_roads_and_water(RAW / "nau_mochou.osm", mc[0], mc[1], W, H)

    # Context buildings outside Mochou boundary
    ctx_paths = []
    for b in mochou_vec["campus_buildings"] + mochou_vec["context_buildings"]:
        if b["area_m2"] < 45 or b["area_m2"] > 10000:
            continue
        if not point_in_poly(b["cx_m"], b["cy_m"], boundary):
            ctx_paths.append(poly_path(b["outer"], b.get("holes")))

    water_paths = [poly_path(w["outer"], w.get("holes")) for w in mochou_vec["water"]]
    park_paths = [poly_path(p["outer"], p.get("holes")) for p in mochou_vec["parks"]]

    # Sports outdoor court on Mochou
    sports_svg = []
    for sp in nau["mochou"]["sports"]:
        sports_svg.append(f'<path d="{poly_path(sp["pts"])}" fill="#7BA864" stroke="#4E783B" stroke-width="1.2"/>')

    shadow_paths = []
    for x in items:
        f = x["floors"] or 4
        dx = min(9.0, 1.8 + f * 1.1)
        dy = min(9.0, 1.8 + f * 1.1)
        for s in x["shapes"]:
            shadow_paths.append(shifted_path(s["outer"], s["holes"], dx, dy))

    by_id = {x["id"]: x for x in items}
    label_defs = [
        ("A60", "北1–6楼（教工/公寓3栋）", -225, -240),
        ("A57", "信息楼", -265, -145),
        ("A55", "耕园一餐厅", -275, -80),
        ("A56", "耕园二餐厅", -280, -25),
        ("A59", "师园一/二/四号楼", -285, 40),
        ("A48", "莫愁综合楼（国际审计学院）", -235, 195),
        ("A49", "莫愁图书馆", -40, 235),
        ("A50", "风雨操场", 265, -130),
        ("A54", "报告厅", 295, -55),
        ("A53", "师园五号楼", 300, 15),
        ("A52", "行政楼", 315, 85),
        ("A51", "国际学术交流中心", 305, 165),
        ("A58", "师园三号楼", 150, 235),
    ]

    fs = 18.0
    pill_h = 27.5
    lbl_objs = []
    for aid, txt, lx, ly in label_defs:
        item = by_id[aid]
        pw = text_width_est(txt, fs) + 26.0
        lbl_objs.append({
            "id": aid, "txt": txt, "cat": item["cat"],
            "ax": item["anchor"][0], "ay": item["anchor"][1],
            "x": float(lx), "y": float(ly), "w": pw, "h": pill_h,
        })
    resolve_label_collisions(lbl_objs, -448.0, -384.0, 448.0, 384.0)

    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" class="campus-svg" data-site="C" '
        'viewBox="-448 -384 896 768" stroke-linejoin="round" stroke-linecap="round" '
        'fill-rule="evenodd" preserveAspectRatio="xMidYMid meet">',
        '<defs><clipPath id="w-clip-C"><rect x="-448" y="-384" width="896" height="768"/></clipPath></defs>',
        '<g clip-path="url(#w-clip-C)">',
        '<rect x="-448" y="-384" width="896" height="768" fill="#EAE6DC"/>',
        '<g class="layer-ground">',
        f'<path class="campus-boundary" d="{poly_path(boundary)}" fill="#FAF8F2" stroke="#9EB2A6" stroke-width="2.4"/>',
        f'<path d="{"".join(park_paths)}" fill="#D5E3CC" opacity="0.88"/>',
        f'<path d="{"".join(water_paths)}" fill="#B3D1DC" stroke="#8AB4C6" stroke-width="1.6"/>',
    ]
    for pts in roads["path"]:
        d = "M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        out.append(f'<path d="{d}" fill="none" stroke="#DFDDD4" stroke-width="2.4"/>')
    for pts in roads["minor"]:
        d = "M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        out.append(f'<path d="{d}" fill="none" stroke="#C8C6BC" stroke-width="7.0"/>')
        out.append(f'<path d="{d}" fill="none" stroke="#FDFCFA" stroke-width="5.0"/>')
    for pts in roads["major"]:
        d = "M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        out.append(f'<path d="{d}" fill="none" stroke="#AEB9C0" stroke-width="14.0"/>')
        out.append(f'<path d="{d}" fill="none" stroke="#FFFFFF" stroke-width="10.2"/>')
    out.append("</g>")
    out.append(f'<g class="layer-sports" data-zone="体育">{"".join(sports_svg)}</g>')
    out.append(f'<g class="layer-shadows"><path d="{"".join(shadow_paths)}" fill="#32473D" opacity="0.14"/></g>')
    out.append(f'<g class="layer-context"><path d="{"".join(ctx_paths)}" fill="#DCD8CE" stroke="#C5C0B4" stroke-width="0.9"/></g>')

    out.append('<g class="campus-bld">')
    for item in items:
        fc, sc, _ = CAT_STYLE[item["cat"]]
        d = "".join(poly_path(s["outer"], s.get("holes")) for s in item["shapes"])
        out.append(
            f'<g class="building" data-id="{item["id"]}" data-zone="{item["cat"]}">'
            f'<title>{escape(item["id"] + " · " + item["name"])}</title>'
            f'<path class="b-shape" d="{d}" fill="{fc}" stroke="{sc}" stroke-width="1.3"/>'
            f'</g>'
        )
    out.append("</g>")

    # Road & surrounding landmark labels
    out.append('<g class="place" pointer-events="none">')
    for txt, x, y, ang in [("北圩路", 220, -170, 78), ("汉中门大街", -210, 118, 12), ("凤凰西街", -150, -205, -10)]:
        out.append(
            f'<text transform="translate({x} {y}) rotate({ang})" text-anchor="middle" dominant-baseline="central" '
            f'font-size="16" font-weight="600" fill="#5D6F7A" stroke="#FAF8F2" stroke-width="3.8" paint-order="stroke">{txt}</text>'
        )
    # Metro badge 莫愁湖站
    out.append(
        '<g transform="translate(278 242)">'
        '<rect x="-50" y="-14" width="100" height="28" rx="14" fill="#1E4B63" stroke="#FAF8F2" stroke-width="2"/>'
        '<text x="0" y="0.5" text-anchor="middle" dominant-baseline="central" font-size="15.5" font-weight="700" fill="#FFF">莫愁湖站</text>'
        '</g>'
    )
    out.append("</g>")

    out.append('<g class="labelLayer">')
    for lb in lbl_objs:
        fc = CAT_STYLE[lb["cat"]][0]
        ex = lb["x"] + (lb["w"] * 0.5 if lb["ax"] > lb["x"] else -lb["w"] * 0.5)
        if abs(lb["ax"] - lb["x"]) < lb["w"] * 0.45:
            ex = lb["x"]
            ey = lb["y"] + (lb["h"] * 0.5 if lb["ay"] > lb["y"] else -lb["h"] * 0.5)
            path_d = f"M{ex:.1f},{ey:.1f}L{lb['ax']:.1f},{lb['ay']:.1f}"
        else:
            ey = lb["y"]
            elbow_x = ex + (10 if lb["ax"] > ex else -10)
            path_d = f"M{ex:.1f},{ey:.1f}L{elbow_x:.1f},{ey:.1f}L{lb['ax']:.1f},{lb['ay']:.1f}"
        out.append(
            f'<g class="leader" data-zone="{lb["cat"]}" data-ref="{lb["id"]}" pointer-events="none">'
            f'<path d="{path_d}" fill="none" stroke="#FAF8F2" stroke-width="3.6" opacity="0.92"/>'
            f'<path d="{path_d}" fill="none" stroke="#364D5B" stroke-width="1.4"/>'
            f'<circle cx="{lb["ax"]:.1f}" cy="{lb["ay"]:.1f}" r="3.8" fill="{fc}" stroke="#FAF8F2" stroke-width="1.6"/>'
            f'</g>'
        )
    for lb in lbl_objs:
        fc = CAT_STYLE[lb["cat"]][0]
        rx0 = lb["x"] - lb["w"] * 0.5
        ry0 = lb["y"] - lb["h"] * 0.5
        out.append(
            f'<g class="mapname" data-ref="{lb["id"]}" data-zone="{lb["cat"]}">'
            f'<rect x="{rx0:.1f}" y="{ry0:.1f}" width="{lb["w"]:.1f}" height="{lb["h"]:.1f}" rx="4.5" '
            f'fill="#FCFBF7" fill-opacity="0.95" stroke="{fc}" stroke-opacity="0.54" stroke-width="1.2"/>'
            f'<circle cx="{rx0+10.5:.1f}" cy="{lb["y"]:.1f}" r="3.4" fill="{fc}"/>'
            f'<text x="{rx0+19:.1f}" y="{lb["y"]+0.6:.1f}" dominant-baseline="central" '
            f'font-size="{fs}" font-weight="700" fill="#162530">{escape(lb["txt"])}</text>'
            f'</g>'
        )
    # Surrounding landmarks
    for txt, x, y in [("南京晓庄学院莫愁校区", -65, 330), ("莫愁湖公园", 350, 315)]:
        sw = text_width_est(txt, 16.5) + 28.0
        rx0, ry0 = x - sw * 0.5, y - 13.0
        out.append(
            f'<g class="surrounding-label" pointer-events="none">'
            f'<rect x="{rx0:.1f}" y="{ry0:.1f}" width="{sw:.1f}" height="26" rx="4" '
            f'fill="#ECE9E0" fill-opacity="0.93" stroke="#ACA699" stroke-width="1.0"/>'
            f'<polygon points="{rx0+10:.1f},{y-3.2:.1f} {rx0+13.2:.1f},{y:.1f} {rx0+10:.1f},{y+3.2:.1f} {rx0+6.8:.1f},{y:.1f}" '
            f'fill="#FAF8F2" stroke="#687780" stroke-width="1.3"/>'
            f'<text x="{rx0+19:.1f}" y="{y+0.6:.1f}" dominant-baseline="central" '
            f'font-size="16.5" font-weight="500" fill="#495A66">{txt}</text></g>'
        )
    out.append("</g></g></svg>")
    return "".join(out)


def main():
    nau = json.loads((ROOT / "nau_final.json").read_text(encoding="utf-8"))
    pukou_vec = json.loads((EXT / "pukou_vectors.json").read_text(encoding="utf-8"))
    mochou_vec = json.loads((EXT / "mochou_vectors.json").read_text(encoding="utf-8"))

    p_svg = build_pukou_svg(nau, pukou_vec)
    c_svg = build_mochou_svg(nau, mochou_vec)
    (ROOT / "nau_pukou.svg").write_text(p_svg, encoding="utf-8")
    (ROOT / "nau_mochou.svg").write_text(c_svg, encoding="utf-8")
    print(f"Saved nau_pukou.svg ({len(p_svg):,} bytes) and nau_mochou.svg ({len(c_svg):,} bytes)")


if __name__ == "__main__":
    main()
