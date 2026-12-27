#!/usr/bin/env python3
"""Build complete, verified 3D interactive campus map dataset for The University of Manchester.

Strictly follows the measured boundaries from the prior final project (89.0 ha active urban estate /
97.0 ha including 8.0 ha Sister Innovation District; 84 listed core buildings M01-M84 + 14 named
enclave halls/facilities in Victoria Park and Fallowfield = 98 interactive buildings), enriched
with full OSM contextual buildings, roads, footpaths, sports pitches, canals, parking lots,
stylized 3D tree placements, Oxford Road transit routes, utility pins, and real OSM walk/drive
routing graphs across all four measured enclaves:
  1. Oxford Road & Sackville Street Main Campus (r14322640: 60.33 ha, split into active 53.3 ha & Sister 8.0 ha)
  2. Victoria Park Enclave (Hulme Hall, Dalton-Ellis Hall, Saint Anselm Hall, Canterbury Court, Brook Hall: ~6.9 ha)
  3. Fallowfield Campus (way 289948104: 28.91 ha, Armitage Sports Centre + residences + 18 sports pitches)
  4. Deansgate Enclave (John Rylands Research Institute and Library: 0.115 ha)
"""
import json
import math
import os
import random
import xml.etree.ElementTree as ET
from collections import defaultdict

WORK = "/Users/zhangqiyue/Desktop/room/manchester_3d_map"
C21 = "/Users/zhangqiyue/Desktop/room/campus21"
MERGER = "/Users/zhangqiyue/Desktop/room/manchester_merger_work"
os.makedirs(WORK, exist_ok=True)

# Exact WGS84 local projection origin from the prior final project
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
    # x = East (+), y = South (+) (maps directly to Three.js +X East, +Z South)
    return ((lon - LON0) * KX, (LAT0 - lat) * KY)


def to_ll(x, y):
    return (LON0 + x / KX, LAT0 - y / KY)


def r1(v):
    return round(float(v), 1)


def poly_area(pts):
    if len(pts) < 3:
        return 0.0
    s = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return abs(s) * 0.5


def poly_centroid(pts):
    if len(pts) < 3:
        return (0.0, 0.0)
    a = cx = cy = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        cr = x0 * y1 - x1 * y0
        a += cr
        cx += (x0 + x1) * cr
        cy += (y0 + y1) * cr
    if abs(a) < 1e-6:
        return (sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n)
    return (cx / (3.0 * a), cy / (3.0 * a))


def poly_bbox(pts):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def bbox_overlap(b1, b2, pad=0.0):
    return not (
        b1[2] + pad < b2[0]
        or b1[0] - pad > b2[2]
        or b1[3] + pad < b2[1]
        or b1[1] - pad > b2[3]
    )


def pip(pt, poly):
    x, y = pt
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if ((y1 > y) != (y2 > y)) and (x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1):
            inside = not inside
    return inside


def seg_intersect(a1, a2, b1, b2):
    def orient(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    o1 = orient(a1, a2, b1)
    o2 = orient(a1, a2, b2)
    o3 = orient(b1, b2, a1)
    o4 = orient(b1, b2, a2)
    return (o1 * o2 < -1e-6) and (o3 * o4 < -1e-6)


def pt_seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    if l2 < 1e-12:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def poly_min_dist(p1, p2):
    md = 1e9
    n1, n2 = len(p1), len(p2)
    for i in range(n1):
        x, y = p1[i]
        for j in range(n2):
            d = pt_seg_dist(x, y, p2[j][0], p2[j][1], p2[(j + 1) % n2][0], p2[(j + 1) % n2][1])
            if d < md:
                md = d
    for j in range(n2):
        x, y = p2[j]
        for i in range(n1):
            d = pt_seg_dist(x, y, p1[i][0], p1[i][1], p1[(i + 1) % n1][0], p1[(i + 1) % n1][1])
            if d < md:
                md = d
    return md


def shrink_poly(poly, eps=0.55):
    n = len(poly)
    if n < 3:
        return poly
    sa = 0.0
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        sa += x1 * y2 - x2 * y1
    sgn = 1.0 if sa > 0 else -1.0
    out = []
    for i in range(n):
        p0 = poly[(i - 1) % n]
        p1 = poly[i]
        p2 = poly[(i + 1) % n]
        e1x, e1y = p1[0] - p0[0], p1[1] - p0[1]
        e2x, e2y = p2[0] - p1[0], p2[1] - p1[1]
        l1 = math.hypot(e1x, e1y) or 1.0
        l2 = math.hypot(e2x, e2y) or 1.0
        n1x, n1y = -e1y / l1 * sgn, e1x / l1 * sgn
        n2x, n2y = -e2y / l2 * sgn, e2x / l2 * sgn
        nx, ny = n1x + n2x, n1y + n2y
        nl = math.hypot(nx, ny)
        if nl < 1e-4:
            out.append(p1)
        else:
            step = min(eps, min(l1, l2) * 0.25)
            out.append([p1[0] + nx / nl * step, p1[1] + ny / nl * step])
    return out


def polys_overlap_strict(p1, p2, buffer_m=1.5):
    """Test ALL vertices, edge midpoints, centroid, edge intersections, and buffer proximity."""
    for a, b in ((p1, p2), (p2, p1)):
        na = len(a)
        if na < 3:
            continue
        if pip(poly_centroid(a), b):
            return True
        for i in range(na):
            if pip(a[i], b):
                return True
            p_next = a[(i + 1) % na]
            if pip(((a[i][0] + p_next[0]) * 0.5, (a[i][1] + p_next[1]) * 0.5), b):
                return True
    n1, n2 = len(p1), len(p2)
    for i in range(n1):
        a1, a2 = p1[i], p1[(i + 1) % n1]
        for j in range(n2):
            if seg_intersect(a1, a2, p2[j], p2[(j + 1) % n2]):
                return True
    if buffer_m > 0.0 and poly_min_dist(p1, p2) < buffer_m:
        return True
    return False


def polys_interior_overlap(p1, p2, inset_m=0.55):
    """Detect true interior polygon overlap (OSM building vs building:part / duplicates)
    while preserving side-by-side terraced houses sharing only a boundary edge."""
    for a, b in ((p1, p2), (p2, p1)):
        if len(a) < 3 or len(b) < 3:
            continue
        if pip(poly_centroid(a), b):
            return True
        sa = shrink_poly(a, inset_m)
        ns = len(sa)
        for i in range(ns):
            if pip(sa[i], b):
                return True
            p_next = sa[(i + 1) % ns]
            if pip(((sa[i][0] + p_next[0]) * 0.5, (sa[i][1] + p_next[1]) * 0.5), b):
                return True
    s1 = shrink_poly(p1, inset_m)
    s2 = shrink_poly(p2, inset_m)
    n1, n2 = len(s1), len(s2)
    for i in range(n1):
        a1, a2 = s1[i], s1[(i + 1) % n1]
        for j in range(n2):
            if seg_intersect(a1, a2, s2[j], s2[(j + 1) % n2]):
                return True
    return False


def simplify_ring(pts, min_dist=1.0, closed=True):
    if len(pts) < 2:
        return []
    pts = list(pts)
    if closed and len(pts) > 1 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 0.05:
        pts = pts[:-1]
    out = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) >= min_dist:
            out.append(p)
    if closed:
        if len(out) >= 3 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < min_dist * 0.5:
            out = out[:-1]
        if len(out) < 3:
            return []
    elif len(out) < 2:
        return []
    return [[r1(p[0]), r1(p[1])] for p in out]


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
                    cur.extend(s[1:])
                    segs.pop(idx)
                    changed = True
                    break
                elif s[-1] == cur[-1]:
                    cur.extend(list(reversed(s[:-1])))
                    segs.pop(idx)
                    changed = True
                    break
                elif s[-1] == cur[0]:
                    cur = s[:-1] + cur
                    segs.pop(idx)
                    changed = True
                    break
                elif s[0] == cur[0]:
                    cur = list(reversed(s[1:])) + cur
                    segs.pop(idx)
                    changed = True
                    break
        if len(cur) >= 4 and cur[0] == cur[-1]:
            rings.append(cur)
    return rings


def rot_rect(cx, cy, w, h, deg=0.0):
    th = math.radians(deg)
    ca, sa = math.cos(th), math.sin(th)
    hw, hh = w * 0.5, h * 0.5
    pts = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
    return [[r1(cx + lx * ca - ly * sa), r1(cy + lx * sa + ly * ca)] for lx, ly in pts]


# ------------------------------------------------------------------------------
# 1. Load all 8 local Manchester OSM files + r14322640.osm
# ------------------------------------------------------------------------------
print("1. Parsing 9 local Manchester OSM files...")
OSM_NODES = {}
OSM_WAYS = {}
OSM_RELS = {}
OSM_TREES = []

OSM_FILES = [
    "r14322640.osm",
    "manc.osm",
    "brook.osm",
    "west.osm",
    "east.osm",
    "south.osm",
    "southeast.osm",
    "armitage.osm",
    "rylands.osm",
]

for fn in OSM_FILES:
    path = os.path.join(C21, fn)
    for ev, el in ET.iterparse(path, events=("end",)):
        t = el.tag
        if t == "node":
            nid = el.attrib["id"]
            lon, lat = float(el.attrib["lon"]), float(el.attrib["lat"])
            OSM_NODES[nid] = (lon, lat)
            for c in el:
                if c.tag == "tag" and c.attrib.get("k") == "natural" and c.attrib.get("v") == "tree":
                    tx, ty = to_m(lon, lat)
                    OSM_TREES.append((tx, ty))
            el.clear()
        elif t == "way":
            wid = el.attrib["id"]
            nds, tags = [], {}
            for c in el:
                if c.tag == "nd":
                    nds.append(c.attrib["ref"])
                elif c.tag == "tag":
                    tags[c.attrib["k"]] = c.attrib["v"]
            if wid not in OSM_WAYS:
                OSM_WAYS[wid] = (nds, tags)
            else:
                old_nds, old_tags = OSM_WAYS[wid]
                merged_tags = {**old_tags, **tags} if tags else old_tags
                best_nds = nds if len(nds) >= len(old_nds) else old_nds
                OSM_WAYS[wid] = (best_nds, merged_tags)
            el.clear()
        elif t == "relation":
            rid = el.attrib["id"]
            mems, tags = [], {}
            for c in el:
                if c.tag == "member":
                    mems.append((c.attrib["type"], c.attrib["ref"], c.attrib.get("role", "")))
                elif c.tag == "tag":
                    tags[c.attrib["k"]] = c.attrib["v"]
            if tags.get("type") == "multipolygon":
                if rid not in OSM_RELS:
                    OSM_RELS[rid] = (mems, tags)
                else:
                    old_mems, old_tags = OSM_RELS[rid]
                    merged_tags = {**old_tags, **tags} if tags else old_tags
                    best_mems = mems if len(mems) >= len(old_mems) else old_mems
                    OSM_RELS[rid] = (best_mems, merged_tags)
            el.clear()

print(f"   Loaded {len(OSM_NODES):,} nodes, {len(OSM_WAYS):,} ways, {len(OSM_RELS):,} multipolygons, {len(OSM_TREES):,} OSM tree nodes.")


def way_to_ring(wid, min_dist=0.8):
    if wid not in OSM_WAYS:
        return []
    nds, _ = OSM_WAYS[wid]
    pts = [to_m(*OSM_NODES[n]) for n in nds if n in OSM_NODES]
    return simplify_ring(pts, min_dist=min_dist, closed=True)


# ------------------------------------------------------------------------------
# 2. Extract exact measured boundary polygons from prior final project
# ------------------------------------------------------------------------------
print("2. Extracting exact measured campus boundaries...")
THREE = json.load(open(f"{MERGER}/three_schools_data.json", encoding="utf-8"))
C21_OFF = json.load(open(f"{C21}/official.json", encoding="utf-8"))
MAN_OFF = json.load(open(f"{C21}/manofficial.geojson", encoding="utf-8"))

# Rylands & Armitage exact footprints from official.json
RYLANDS_POLY = simplify_ring([to_m(x, y) for x, y in C21_OFF["159"]["outer"][0]], 0.5, True)
ARMITAGE_POLY = simplify_ring([to_m(x, y) for x, y in C21_OFF["155"]["outer"][0]], 0.5, True)

# Exact OSM r14322640 rings
B_MAIN_OXFORD = way_to_ring("136464779", 1.2)
B_MAIN_OXFORD_HOLES = [way_to_ring("136502893", 1.0), way_to_ring("1096343264", 0.8)]
B_MAIN_SACKVILLE = way_to_ring("136370285", 1.2)
B_MAIN_WHITWORTH = way_to_ring("1287501682", 1.2)
B_UOM_ACTIVE = [[r1(x), r1(y)] for x, y in THREE["boundaries"]["uom_2026_main"]]
B_SISTER_2026 = [[r1(x), r1(y)] for x, y in THREE["boundaries"]["sister_2026"]]

# Fallowfield exact OSM way 289948104 (28.91 ha)
B_FALLOWFIELD = way_to_ring("289948104", 1.5)

# Victoria Park exact measured parcels (Hulme Hall 2.75 ha + Dalton-Ellis 2.23 ha + St Anselm & Canterbury ~1.88 ha + Brook Hall)
B_VP_HULME = way_to_ring("193934901", 1.2)
B_VP_DALTON = way_to_ring("193678826", 1.2)
# Saint Anselm Hall & Canterbury Court parcels centered cleanly around their verified official.json/manofficial coords
B_VP_ANSELM_CANTERBURY = [
    [1065.0, 1445.0], [1235.0, 1435.0], [1248.0, 1585.0], [1072.0, 1595.0]
]
# Brook Hall parcel (M74)
BROOK_RING = way_to_ring("1330216573", 0.8)
if BROOK_RING:
    bb_br = poly_bbox(BROOK_RING)
    B_VP_BROOK = [
        [r1(bb_br[0] - 12), r1(bb_br[1] - 12)],
        [r1(bb_br[2] + 12), r1(bb_br[1] - 12)],
        [r1(bb_br[2] + 12), r1(bb_br[3] + 12)],
        [r1(bb_br[0] - 12), r1(bb_br[3] + 12)],
    ]
else:
    B_VP_BROOK = [[605.0, 775.0], [745.0, 775.0], [745.0, 895.0], [605.0, 895.0]]

# Deansgate Rylands parcel (tight curtilage around M83)
bb_ry = poly_bbox(RYLANDS_POLY)
B_DEANSGATE = [
    [r1(bb_ry[0] - 14), r1(bb_ry[1] - 14)],
    [r1(bb_ry[2] + 14), r1(bb_ry[1] - 14)],
    [r1(bb_ry[2] + 14), r1(bb_ry[3] + 14)],
    [r1(bb_ry[0] - 14), r1(bb_ry[3] + 14)],
]

BOUNDARIES = {
    "main_oxford": {"outer": B_MAIN_OXFORD, "holes": B_MAIN_OXFORD_HOLES, "area_ha": 46.62, "label": "牛津路主校区 (Oxford Road Main)"},
    "main_whitworth": {"outer": B_MAIN_WHITWORTH, "holes": [], "area_ha": 1.37, "label": "惠特沃思美术馆片区 (The Whitworth)"},
    "main_sackville": {"outer": B_MAIN_SACKVILLE, "holes": [], "area_ha": 12.37, "label": "萨克维尔街北区 (Sackville St)"},
    "uom_2026_active": {"outer": B_UOM_ACTIVE, "holes": [], "area_ha": 53.30, "label": "曼大2026在用主校区界线 (Active Main)"},
    "sister_2026": {"outer": B_SISTER_2026, "holes": [], "area_ha": 8.00, "label": "Sister 创新区划转界线 (Former UMIST North)"},
    "vp_hulme": {"outer": B_VP_HULME, "holes": [], "area_ha": 2.75, "label": "维多利亚公园 · 休姆宿舍 (Hulme Hall)"},
    "vp_dalton": {"outer": B_VP_DALTON, "holes": [], "area_ha": 2.23, "label": "维多利亚公园 · 道尔顿-埃利斯宿舍 (Dalton-Ellis)"},
    "vp_anselm": {"outer": B_VP_ANSELM_CANTERBURY, "holes": [], "area_ha": 1.88, "label": "维多利亚公园 · 圣安瑟姆与坎特伯雷宿舍"},
    "vp_brook": {"outer": B_VP_BROOK, "holes": [], "area_ha": 0.93, "label": "维多利亚公园 · 布鲁克公寓 (Brook Hall)"},
    "fallowfield": {"outer": B_FALLOWFIELD, "holes": [], "area_ha": 28.91, "label": "法洛菲尔德片区 (Fallowfield Campus)"},
    "deansgate": {"outer": B_DEANSGATE, "holes": [], "area_ha": 0.12, "label": "丁斯盖特 · 约翰·赖兰兹特藏馆"},
}

CAMPUS_TURF_POLYS = [
    B_MAIN_OXFORD,
    B_MAIN_WHITWORTH,
    B_MAIN_SACKVILLE,
    B_VP_HULME,
    B_VP_DALTON,
    B_VP_ANSELM_CANTERBURY,
    B_VP_BROOK,
    B_FALLOWFIELD,
    B_DEANSGATE,
]

# ------------------------------------------------------------------------------
# 3. Build 98 Interactive UoM Buildings (84 core M01-M84 + 14 enclave buildings)
# ------------------------------------------------------------------------------
print("3. Assembling 98 interactive UoM buildings with architectural styles...")

CN_NAMES = {
    "M01": "韦斯顿学生公寓",
    "M02": "曼彻斯特会议中心与钟摆酒店",
    "M03": "约翰·加赛德楼（生物技术研究所）",
    "M04": "乔治·贝格楼",
    "M05": "马斯达尔楼（石墨烯工程创新中心 GEIC）",
    "M06": "萨格登体育中心",
    "M07": "奥德费洛斯楼（道尔顿核研究所）",
    "M08": "南希·罗斯韦尔大楼（MECD 工程主楼）",
    "M09": "工程 B 楼",
    "M10": "布斯东街楼（通勤学生中心）",
    "M11": "约克街楼（高电压实验室）",
    "M12": "联盟曼彻斯特商学院（AMBS）",
    "M13": "克劳福德楼",
    "M14": "克劳福德阶梯教室",
    "M15": "普罗斯佩克特楼",
    "M16": "布里奇福德街人文楼",
    "M17": "阿瑟·刘易斯大楼（社会科学）",
    "M18": "大学广场综合教学楼",
    "M19": "滑铁卢广场办公楼",
    "M20": "基尔伯恩楼（计算机科学）",
    "M21": "信息技术楼",
    "M22": "曼彻斯特牙科医院",
    "M23": "马丁·哈里斯音乐与戏剧中心",
    "M24": "科普兰 1 号楼",
    "M25": "曼彻斯特博物馆",
    "M26": "卢瑟福楼（历史物理与地理）",
    "M27": "艾伦·图灵大楼（数学与天体物理）",
    "M28": "科普兰 3 号楼",
    "M29": "约翰·欧文斯主行政楼（老四方院）",
    "M30": "拜耳楼（老四方院）",
    "M31": "惠特沃思大礼堂（老四方院）",
    "M32": "惠特沃思钟楼（老四方院）",
    "M33": "威廉姆森大楼（地学与法学）",
    "M34": "罗斯科公共教学楼",
    "M35": "舒斯特物理大楼",
    "M36": "曼彻斯特大学主图书馆",
    "M37": "埃迪·纽科姆楼",
    "M38": "克里斯蒂楼（老四方院）",
    "M39": "西蒙大楼",
    "M40": "佐科尼斯楼（心理学）",
    "M41": "化学大楼",
    "M42": "德莱顿街托儿所",
    "M43": "艾伦·吉尔伯特学习共享中心",
    "M44": "环境与后勤维护楼",
    "M45": "曼斯菲尔德·库珀楼",
    "M46": "斯蒂芬·约瑟夫排练工作室",
    "M47": "塞缪尔·亚历山大大楼（文学院）",
    "M48": "曼彻斯特大学学生会",
    "M49": "威廉·凯楼（Unit M）",
    "M50": "多佛街大楼",
    "M51": "迈克尔·史密斯生命科学大楼",
    "M52": "沃恩楼",
    "M53": "阿维拉楼（天主教牧灵中心）",
    "M54": "圣名教堂",
    "M55": "A.V. 希尔神经科学大楼",
    "M56": "AQA 评估机构大楼",
    "M57": "埃伦·威尔金森大楼（教育学）",
    "M58": "曼彻斯特学院演艺厅",
    "M59": "斯托普福德医学大楼",
    "M60": "霍尼曼公寓楼",
    "M61": "曼彻斯特生物医药孵化楼",
    "M62": "惠特沃思公园学生公寓群",
    "M63": "格罗夫宿舍管理楼",
    "M64": "惠特沃思美术馆",
    "M65": "核心技术科研平台大楼",
    "M66": "丹麦路设施运维楼",
    "M67": "凯瑞斯·班尼斯特视光大楼",
    "M68": "詹姆斯·查德威克化工实验楼",
    "M69": "国家石墨烯研究院（NGI）",
    "M70": "麦克杜格尔中心",
    "M71": "简·麦克法兰护理与健康大楼",
    "M72": "乔治·凯尼恩 15 层学生公寓",
    "M73": "丹麦路本科生公寓",
    "M74": "布鲁克学生公寓",
    "M75": "NIHR / 威康临床研究设施",
    "M76": "曼彻斯特凯悦酒店（19 层）",
    "M77": "商学院高管教育中心",
    "M78": "亨利·罗伊斯先进材料国家研究所",
    "M79": "克里斯塔贝尔·潘克赫斯特研究院",
    "M80": "萨克维尔街主楼（原 UMIST 主楼 · Sister）",
    "M81": "雷诺兹大楼（Sister 创新枢纽）",
    "M82": "曼彻斯特水上运动中心",
    "M83": "约翰·赖兰兹研究图书馆（丁斯盖特）",
    "M84": "阿米蒂奇体育中心（法洛菲尔德）",
}

ARCH_STYLE = {
    # Victorian Gothic (golden sandstone / dark slate pitched roofs / spires & towers)
    "M25": "victorian_gothic",
    "M29": "victorian_gothic",
    "M30": "victorian_gothic",
    "M31": "victorian_gothic",
    "M32": "victorian_gothic",
    "M38": "victorian_gothic",
    "M54": "victorian_gothic",
    "M83": "victorian_gothic",
    # Edwardian Red-brick & Neoclassical Limestone
    "M07": "edwardian_redbrick",
    "M15": "edwardian_redbrick",
    "M19": "edwardian_redbrick",
    "M24": "edwardian_redbrick",
    "M26": "edwardian_redbrick",
    "M37": "edwardian_redbrick",
    "M45": "edwardian_redbrick",
    "M47": "neoclassical_stone",
    "M53": "edwardian_redbrick",
    "M63": "edwardian_redbrick",
    "M64": "edwardian_redbrick",
    "M70": "edwardian_redbrick",
    "M80": "edwardian_redbrick",
    # Modern Glass & Contemporary Flagships
    "M03": "modern_glass",
    "M05": "modern_glass",
    "M08": "modern_glass",
    "M09": "modern_glass",
    "M11": "modern_glass",
    "M12": "modern_stone_glass",
    "M17": "modern_glass",
    "M18": "modern_drum",
    "M27": "modern_terracotta",
    "M43": "modern_bronze",
    "M51": "modern_terracotta",
    "M55": "modern_glass",
    "M65": "modern_glass",
    "M67": "modern_glass",
    "M68": "modern_glass",
    "M69": "graphene_dark",
    "M71": "modern_terracotta",
    "M72": "modern_tower",
    "M73": "modern_brick",
    "M74": "modern_brick",
    "M75": "modern_glass",
    "M76": "modern_tower",
    "M77": "modern_stone_glass",
    "M78": "modern_glass",
    "M79": "modern_glass",
    # Sports / Civic Curved & Clerestory
    "M06": "sports_civic",
    "M58": "sports_civic",
    "M82": "sports_wave",
    "M84": "sports_civic",
    # Mid-century Warm Brick / Concrete / Brutalist
    "M01": "midcentury_brick",
    "M02": "midcentury_brick",
    "M04": "midcentury_stone",
    "M10": "midcentury_stone",
    "M13": "midcentury_stone",
    "M14": "midcentury_stone",
    "M16": "midcentury_brick",
    "M20": "midcentury_stone",
    "M21": "midcentury_stone",
    "M22": "midcentury_stone",
    "M23": "midcentury_brick",
    "M28": "midcentury_brick",
    "M33": "midcentury_stone",
    "M34": "midcentury_stone",
    "M35": "midcentury_stone",
    "M36": "midcentury_stone",
    "M39": "midcentury_stone",
    "M40": "midcentury_brick",
    "M41": "midcentury_stone",
    "M42": "midcentury_brick",
    "M44": "midcentury_brick",
    "M46": "midcentury_brick",
    "M48": "midcentury_stone",
    "M49": "midcentury_brick",
    "M50": "midcentury_brick",
    "M52": "midcentury_brick",
    "M56": "midcentury_brick",
    "M57": "midcentury_brick",
    "M59": "midcentury_brick",
    "M60": "midcentury_brick",
    "M61": "modern_glass",
    "M62": "midcentury_brick",
    "M66": "midcentury_brick",
    "M81": "midcentury_stone",
}

SPECIAL_LANDMARKS = {
    "M08": "mecd_skylights",
    "M18": "uni_place_drum",
    "M25": "museum_gothic",
    "M29": "john_owens_gables",
    "M30": "beyer_gothic",
    "M31": "whitworth_hall",
    "M32": "whitworth_tower",
    "M38": "christie_gothic",
    "M47": "sam_alex_portico",
    "M54": "holy_name_spire",
    "M59": "stopford_stepped",
    "M64": "whitworth_gallery",
    "M69": "ngi_hex_veil",
    "M80": "sackville_palace",
    "M82": "aquatics_wave",
    "M83": "rylands_gothic",
}

CAT_EN = {
    "教学": "Academic",
    "科研": "Research",
    "行政": "Admin & Services",
    "生活": "Student Life & Halls",
    "体育": "Sports & Rec",
    "文博": "Libraries & Culture",
    "医疗": "Medicine & Health",
}

ZONE_EN = {
    "牛津路": "Oxford Road",
    "萨克维尔街": "Sackville Street",
    "维多利亚公园": "Victoria Park",
    "法洛菲尔德": "Fallowfield",
    "丁斯盖特": "Deansgate",
}

BUILDINGS = []
BUILDING_BBOXES = []


def add_building(rec, outers, inners):
    clean_outers = [simplify_ring(r, 0.45, True) for r in outers]
    clean_outers = [r for r in clean_outers if len(r) >= 3]
    clean_inners = [simplify_ring(r, 0.45, True) for r in inners]
    clean_inners = [r for r in clean_inners if len(r) >= 3]
    if not clean_outers:
        return
    # Compute weighted centroid across outer rings
    tot_a = 0.0
    cx = cy = 0.0
    all_pts = []
    for r in clean_outers:
        a = poly_area(r)
        rcx, rcy = poly_centroid(r)
        tot_a += a
        cx += rcx * a
        cy += rcy * a
        all_pts.extend(r)
    if tot_a > 0:
        cx /= tot_a
        cy /= tot_a
    else:
        cx, cy = poly_centroid(clean_outers[0])
    lon, lat = to_ll(cx, cy)
    bb = poly_bbox(all_pts)
    rec["cx"] = r1(cx)
    rec["cy"] = r1(cy)
    rec["lon"] = round(lon, 5)
    rec["lat"] = round(lat, 5)
    rec["bbox"] = [r1(bb[0]), r1(bb[1]), r1(bb[2]), r1(bb[3])]
    rec["outers"] = clean_outers
    rec["inners"] = clean_inners
    BUILDINGS.append(rec)
    BUILDING_BBOXES.append((bb, clean_outers))


for item in THREE["uom_items"]:
    mid = item["id"]
    if mid == "M83":
        outers, inners = [RYLANDS_POLY], []
    elif mid == "M84":
        outers, inners = [ARMITAGE_POLY], []
    else:
        g = THREE["uom_geoms"][mid]
        outers, inners = g["outers"], g["inners"]

    floors = int(item.get("floors") or 3)
    h = float(item.get("high") or max(8.5, floors * 4.0))
    zone_cn = item.get("area") or "牛津路"
    cat_cn = item.get("cat") or "教学"
    rec = {
        "id": mid,
        "num": str(item.get("num") or ""),
        "name": item["name"],
        "name_cn": CN_NAMES.get(mid, item["name"]),
        "zone": zone_cn,
        "zone_en": ZONE_EN.get(zone_cn, zone_cn),
        "cat": cat_cn,
        "cat_en": CAT_EN.get(cat_cn, cat_cn),
        "floors": floors,
        "h": r1(h),
        "val": int(item.get("val") or 0),
        "gfa": int(item.get("gfa_est") or item.get("gfa") or 0),
        "uses": item.get("uses") or "",
        "origin": item.get("origin_2004") or "原VUM存续",
        "evolution": item.get("evolution") or "",
        "listed": True,
        "sister": mid in ("M80", "M81"),
        "arch": ARCH_STYLE.get(mid, "midcentury_brick"),
        "special": SPECIAL_LANDMARKS.get(mid, ""),
    }
    add_building(rec, outers, inners)


# Helper: collect all OSM building rings inside a polygon
def osm_buildings_inside(bound_poly, min_area=60.0):
    bb = poly_bbox(bound_poly)
    out = []
    for wid, (nds, tags) in OSM_WAYS.items():
        if len(nds) >= 4 and nds[0] == nds[-1] and "building" in tags and tags["building"] not in ("no", "roof", "shed", "garage", "garages"):
            pts = [to_m(*OSM_NODES[n]) for n in nds if n in OSM_NODES]
            if len(pts) < 4:
                continue
            wb = poly_bbox(pts)
            if not bbox_overlap(bb, wb):
                continue
            c = poly_centroid(pts)
            if pip(c, bound_poly):
                a = poly_area(pts)
                if a >= min_area:
                    out.append((wid, pts, tags, a))
    return out


# Add 14 named enclave campus halls & facilities strictly inside Victoria Park & Fallowfield measured boundaries!
# Victoria Park: Hulme Hall (VP01), Dalton-Ellis Hall (VP02), Saint Anselm Hall (VP03), Canterbury Court (VP04), Burkhardt House (VP05)
# Exclude way 188055742 (Burkhardt House) from VP01 so it is never duplicated with VP05!
vp_hulme_blds = [pts for wid, pts, _, _ in osm_buildings_inside(B_VP_HULME, 80.0) if wid != "188055742"]
if vp_hulme_blds:
    add_building({
        "id": "VP01", "num": "VP", "name": "Hulme Hall", "name_cn": "休姆学生公寓群（维多利亚公园）",
        "zone": "维多利亚公园", "zone_en": "Victoria Park", "cat": "生活", "cat_en": "Student Life & Halls",
        "floors": 3, "h": 12.5, "val": 7800, "gfa": 19890,
        "uses": "1887 年创立的历史传统宿舍群，位于维多利亚公园绿树成荫的花园庭院内，含礼堂、餐厅与多栋宿舍楼",
        "origin": "维多利亚公园实测片区", "evolution": "计入终版 6.86 万㎡ 维多利亚公园片区（OSM 边界 2.75 公顷）",
        "listed": False, "sister": False, "arch": "edwardian_redbrick", "special": "",
    }, vp_hulme_blds, [])

vp_dalton_blds = [pts for _, pts, _, _ in osm_buildings_inside(B_VP_DALTON, 80.0)]
if vp_dalton_blds:
    add_building({
        "id": "VP02", "num": "VP", "name": "Dalton-Ellis Hall", "name_cn": "道尔顿-埃利斯宿舍群（维多利亚公园）",
        "zone": "维多利亚公园", "zone_en": "Victoria Park", "cat": "生活", "cat_en": "Student Life & Halls",
        "floors": 3, "h": 12.0, "val": 5340, "gfa": 13620,
        "uses": "建于 1876 年的曼大历史最悠久的学生宿舍之一，配餐式传统红砖庭院宿舍群",
        "origin": "维多利亚公园实测片区", "evolution": "计入终版 6.86 万㎡ 维多利亚公园片区（OSM 边界 2.23 公顷）",
        "listed": False, "sister": False, "arch": "edwardian_redbrick", "special": "",
    }, vp_dalton_blds, [])

# Saint Anselm Hall from manofficial.geojson
st_anselm_rings = []
for f in MAN_OFF["features"]:
    nm = (f.get("properties") or {}).get("name", "")
    if nm == "Saint Anselm Hall":
        coords = f["geometry"]["coordinates"]
        ring = coords[0] if f["geometry"]["type"] == "Polygon" else coords[0][0]
        pts = [to_m(x, y) for x, y in ring]
        if len(pts) >= 4:
            st_anselm_rings.append(pts)
if st_anselm_rings:
    add_building({
        "id": "VP03", "num": "VP", "name": "Saint Anselm Hall", "name_cn": "圣安瑟姆学生公寓（维多利亚公园）",
        "zone": "维多利亚公园", "zone_en": "Victoria Park", "cat": "生活", "cat_en": "Student Life & Halls",
        "floors": 3, "h": 12.0, "val": 2220, "gfa": 5660,
        "uses": "1907 年创立的传统园林式配餐本科生宿舍，设图书馆、公共厅与礼拜堂",
        "origin": "维多利亚公园实测片区", "evolution": "计入终版维多利亚公园补充宿舍范围（18,030 ㎡ 四大历史宿舍群之一）",
        "listed": False, "sister": False, "arch": "edwardian_redbrick", "special": "",
    }, st_anselm_rings, [])

# Canterbury Court (two residential blocks centered at official coords)
canterbury_rings = [
    rot_rect(1165.0, 1479.0, 56.0, 18.0, -14.0),
    rot_rect(1110.0, 1519.0, 52.0, 18.0, -14.0),
]
add_building({
    "id": "VP04", "num": "VP", "name": "Canterbury Court", "name_cn": "坎特伯雷庭院公寓（维多利亚公园）",
    "zone": "维多利亚公园", "zone_en": "Victoria Park", "cat": "生活", "cat_en": "Student Life & Halls",
    "floors": 4, "h": 13.5, "val": 1940, "gfa": 6600,
    "uses": "维多利亚公园片区现代自炊式带独立卫浴本科生公寓，毗邻圣安瑟姆宿舍",
    "origin": "维多利亚公园实测片区", "evolution": "计入终版维多利亚公园补充宿舍范围",
    "listed": False, "sister": False, "arch": "modern_brick", "special": "",
}, canterbury_rings, [])

if "188055742" in OSM_WAYS:
    bh_pts = [to_m(*OSM_NODES[n]) for n in OSM_WAYS["188055742"][0] if n in OSM_NODES]
    add_building({
        "id": "VP05", "num": "VP", "name": "Burkhardt House", "name_cn": "伯克哈特宿舍（休姆北翼）",
        "zone": "维多利亚公园", "zone_en": "Victoria Park", "cat": "生活", "cat_en": "Student Life & Halls",
        "floors": 4, "h": 14.0, "val": int(poly_area(bh_pts)), "gfa": int(poly_area(bh_pts) * 3.4),
        "uses": "维多利亚公园片区现代自炊式学生公寓，紧邻休姆宿舍北缘",
        "origin": "维多利亚公园实测片区", "evolution": "维多利亚公园学生住宿组团组成部分",
        "listed": False, "sister": False, "arch": "modern_brick", "special": "",
    }, [bh_pts], [])

# Fallowfield Enclave named buildings (strictly inside way 289948104!)
FF_GROUPS = [
    ("FF01", "Ashburne Hall", "阿什伯恩历史宿舍", "生活", 3, 12.5, "edwardian_redbrick",
     ["77837267", "77837341"], "1899 年创立的二级保护爱德华时代红砖宿舍与花园草坪（含 Behrens House）"),
    ("FF02", "Sheavyn House", "谢文学生公寓", "生活", 4, 14.0, "modern_brick",
     ["77836046"], "法洛菲尔德片区现代套间式自炊本科生公寓，毗邻阿什伯恩花园"),
    ("FF03", "Unsworth Park Residences", "昂斯沃思公园现代公寓群", "生活", 5, 18.0, "modern_brick",
     ["770681939", "770681938", "770681940", "770681941", "770681944", "770681942", "770681943", "839293263"],
     "2019 年启用的法洛菲尔德核心新建公寓群（Tawny/Bumble/Heath/Honey/Bilberry/Marsham/Carder/Mason 八栋组团）"),
    ("FF04", "Richmond Park Residences", "里士满公园学生公寓", "生活", 4, 14.0, "modern_brick",
     ["77910530"], "法洛菲尔德接待中心与里士满公园套间式学生宿舍组团"),
    ("FF05", "Uttley House & Woolton Residences", "厄特利楼与伍尔顿组团", "生活", 3, 12.0, "midcentury_brick",
     ["77342820", "77706258", "77706260", "77706259", "77706263", "77706262"],
     "法洛菲尔德中南部学生公寓群（注：终版面积核算已按校方更新进度扣减拆建旧楼）"),
    ("FF06", "Oak House Courts (Redevelopment Site)", "橡树公寓庭院（更新片区）", "生活", 4, 13.5, "midcentury_brick",
     ["77808315", "77808312", "77808251", "77808242", "77808248", "77808244"],
     "法洛菲尔德西南侧原橡树庭院公寓地块，纳入 2024–2028 校方重建规划范围"),
    ("FF07", "Squirrels Bar & Student Hub", "松鼠酒吧与学生活动中心", "生活", 2, 8.0, "midcentury_brick",
     ["77808365"], "法洛菲尔德学生社交、休闲餐饮与迎新活动核心场所"),
    ("FF08", "Firs Pavilion", "冷杉运动场看台亭", "体育", 2, 8.5, "sports_civic",
     ["77910799"], "法洛菲尔德户外草地与曲棍球/足球综合球场配套更衣与观赛亭"),
    ("FF09", "Firs Botanical Grounds & Greenhouses", "曼大植物实验温室群", "科研", 1, 6.5, "modern_glass",
     ["958956795", "958956797"], "地球与环境科学系实验温室与植物生态研究基地（Elizabeth G. Cutter Greenhouse）"),
]

# Also include Richmond Park official.geojson blocks in FF04
richmond_extra = []
for f in MAN_OFF["features"]:
    if (f.get("properties") or {}).get("name") == "Richmond Park":
        coords = f["geometry"]["coordinates"]
        ring = coords[0] if f["geometry"]["type"] == "Polygon" else coords[0][0]
        pts = [to_m(x, y) for x, y in ring]
        if len(pts) >= 4:
            richmond_extra.append(pts)

FF_USED_WIDS = {"77910776", "956120933", "188055742"}  # Armitage (M84), ground podium under Bilberry, Burkhardt (VP05)
for fid, nen, ncn, cat_cn, fl, h, arch, wids, uses in FF_GROUPS:
    rings = []
    for wid in wids:
        FF_USED_WIDS.add(wid)
        if wid in OSM_WAYS:
            pts = [to_m(*OSM_NODES[n]) for n in OSM_WAYS[wid][0] if n in OSM_NODES]
            if len(pts) >= 4:
                rings.append(pts)
    if fid == "FF04" and richmond_extra:
        for extra_r in richmond_extra:
            if not any(polys_interior_overlap(extra_r, ex, 0.45) for ex in rings):
                rings.append(extra_r)
    if rings:
        fp = sum(poly_area(r) for r in rings)
        add_building({
            "id": fid, "num": "FF", "name": nen, "name_cn": ncn,
            "zone": "法洛菲尔德", "zone_en": "Fallowfield", "cat": cat_cn, "cat_en": CAT_EN[cat_cn],
            "floors": fl, "h": h, "val": int(round(fp / 10.0) * 10), "gfa": int(round(fp * fl * 0.85 / 10.0) * 10),
            "uses": uses, "origin": "法洛菲尔德实测片区（28.91 ha）",
            "evolution": "计入终版法洛菲尔德片区实测边界（OSM way 289948104）",
            "listed": False, "sister": False, "arch": arch, "special": "",
        }, rings, [])

print(f"   Assembled {len(BUILDINGS)} interactive UoM buildings ({sum(1 for b in BUILDINGS if b['listed'])} core M01-M84 + {sum(1 for b in BUILDINGS if not b['listed'])} enclave facilities).")


# ------------------------------------------------------------------------------
# 3b. Extract OSM 3D Sub-Volumes (osm_parts) & Building Architectural Tags (osm_tags)
# ------------------------------------------------------------------------------
print("3b. Extracting OSM 3D building:part sub-volumes and architectural tags...")

COMPASS_DEG = {
    "N": 0.0, "NNE": 22.5, "NE": 45.0, "ENE": 67.5,
    "E": 90.0, "ESE": 112.5, "SE": 135.0, "SSE": 157.5,
    "S": 180.0, "SSW": 202.5, "SW": 225.0, "WSW": 247.5,
    "W": 270.0, "WNW": 292.5, "NW": 315.0, "NNW": 337.5,
}


def parse_osm_float(val):
    if val is None:
        return None
    s = str(val).strip()
    if not s:
        return None
    # Handle semicolon-delimited values like "3;1" (take first valid numeric component)
    for chunk in s.split(";"):
        tok = chunk.strip().lower()
        if not tok:
            continue
        is_ft = tok.endswith("ft") or tok.endswith("'")
        cleaned = tok.replace("meters", "").replace("metres", "").replace("ft", "").replace("m", "").replace("'", "").strip()
        if not cleaned:
            continue
        head = cleaned.split()[0]
        try:
            v = float(head)
            if math.isfinite(v):
                return v * 0.3048 if is_ft else v
        except ValueError:
            continue
    return None


def parse_osm_direction(val):
    if val is None:
        return None
    s = str(val).strip().upper()
    if not s:
        return None
    if s in COMPASS_DEG:
        return COMPASS_DEG[s]
    v = parse_osm_float(s)
    if v is not None:
        return r1(v % 360.0)
    return None


def pt_in_rings(pt, outers, inners=()):
    if not any(pip(pt, r) for r in outers):
        return False
    if inners and any(pip(pt, r) for r in inners):
        return False
    return True


def build_osm_part_entry(wid, pts, tags, parent_h):
    ring = simplify_ring(pts, min_dist=0.4, closed=True)
    if len(ring) < 3:
        ring = simplify_ring(pts, min_dist=0.1, closed=True)
    if len(ring) < 3:
        return None
    area = poly_area(ring)
    if area < 1.0:
        return None

    raw_h = parse_osm_float(tags.get("height"))
    levels = parse_osm_float(tags.get("building:levels"))
    raw_min_h = parse_osm_float(tags.get("min_height"))
    min_levels = parse_osm_float(tags.get("building:min_level"))

    if raw_min_h is not None:
        min_h = max(0.0, raw_min_h)
    elif min_levels is not None:
        min_h = max(0.0, min_levels * 3.6)
    else:
        min_h = 0.0

    if raw_h is not None:
        h_val = raw_h
    elif levels is not None:
        h_val = levels * 3.6
        # Guard against OSM S3DB tagging where building:levels is storey count above min_level
        # (e.g. Renold Building podium tagged levels=1, min_level=1 -> non-zero 1-storey elevated volume)
        if min_h > 0.0 and h_val <= min_h + 0.05:
            h_val = min_h + levels * 3.6
    else:
        h_val = float(parent_h)

    roof_shape = (tags.get("roof:shape") or "").strip().lower()
    raw_roof_h = parse_osm_float(tags.get("roof:height"))
    roof_levels = parse_osm_float(tags.get("roof:levels"))
    if raw_roof_h is not None:
        roof_h = max(0.0, raw_roof_h)
    elif roof_levels is not None:
        roof_h = max(0.0, roof_levels * 3.2)
    else:
        roof_h = 0.0

    roof_dir = parse_osm_direction(tags.get("roof:direction"))
    roof_orient = (tags.get("roof:orientation") or "").strip().lower()
    colour = (tags.get("building:colour") or "").strip()
    material = (tags.get("building:material") or "").strip().lower()
    roof_colour = (tags.get("roof:colour") or "").strip()
    name = (tags.get("name") or tags.get("addr:housename") or "").strip()

    return {
        "wid": str(wid),
        "r": ring,
        "h": r1(h_val),
        "min_h": r1(min_h),
        "levels": round(levels, 2) if levels is not None else None,
        "roof_shape": roof_shape,
        "roof_h": r1(roof_h),
        "roof_dir": roof_dir,
        "roof_orient": roof_orient,
        "colour": colour,
        "material": material,
        "roof_colour": roof_colour,
        "name": name,
        "area": r1(area),
    }


# Precompute footprint area per UoM building and initialize osm_parts / osm_tags
BLD_AREAS = {}
for b in BUILDINGS:
    b["osm_parts"] = []
    b["osm_tags"] = {}
    a_out = sum(poly_area(r) for r in b["outers"])
    a_in = sum(poly_area(r) for r in b["inners"])
    BLD_AREAS[b["id"]] = max(1.0, a_out - a_in)

# Index all OSM building ways & multipolygon relations for building-level tag & multi-wing matching
OSM_BLDG_OBJECTS = []
for wid, (nds, tags) in OSM_WAYS.items():
    if (
        "building" in tags
        and tags["building"] != "no"
        and "building:part" not in tags
        and len(nds) >= 4
        and nds[0] == nds[-1]
    ):
        pts = [to_m(*OSM_NODES[n]) for n in nds if n in OSM_NODES]
        if len(pts) >= 4:
            a = poly_area(pts)
            if a >= 10.0:
                OSM_BLDG_OBJECTS.append({
                    "oid": f"w{wid}",
                    "wid": wid,
                    "outers": [pts],
                    "inners": [],
                    "bbox": poly_bbox(pts),
                    "area": a,
                    "tags": tags,
                })

for rid, (mems, tags) in OSM_RELS.items():
    if tags.get("type") == "multipolygon" and "building" in tags and tags["building"] != "no":
        outers_w = [OSM_WAYS[mref][0] for mt, mref, mrole in mems if mt == "way" and mref in OSM_WAYS and mrole != "inner"]
        inners_w = [OSM_WAYS[mref][0] for mt, mref, mrole in mems if mt == "way" and mref in OSM_WAYS and mrole == "inner"]
        o_rings = []
        all_pts = []
        for rn in stitch_ways(outers_w):
            pts = [to_m(*OSM_NODES[n]) for n in rn if n in OSM_NODES]
            if len(pts) >= 4:
                o_rings.append(pts)
                all_pts.extend(pts)
        i_rings = []
        for rn in stitch_ways(inners_w):
            pts = [to_m(*OSM_NODES[n]) for n in rn if n in OSM_NODES]
            if len(pts) >= 4:
                i_rings.append(pts)
        if o_rings:
            a = max(1.0, sum(poly_area(r) for r in o_rings) - sum(poly_area(r) for r in i_rings))
            OSM_BLDG_OBJECTS.append({
                "oid": f"r{rid}",
                "wid": None,
                "outers": o_rings,
                "inners": i_rings,
                "bbox": poly_bbox(all_pts),
                "area": a,
                "tags": tags,
            })

# 1) Assign every OSM building:part way (and implicit 3D sub-part way inside UoM footprints) to its best UoM building
PART_SEEN_WIDS = defaultdict(set)
PART_GLOBAL_ASSIGNED = set()

for wid, (nds, tags) in OSM_WAYS.items():
    if len(nds) < 4 or nds[0] != nds[-1]:
        continue
    is_explicit_part = ("building:part" in tags and tags["building:part"] != "no")
    is_implicit_part = (
        not is_explicit_part
        and "building" not in tags
        and "building:part" not in tags
        and any(k in tags for k in ("building:levels", "roof:shape", "roof:height", "roof:levels"))
        and not any(k in tags for k in ("highway", "barrier", "landuse", "leisure", "natural", "amenity", "man_made", "waterway", "railway"))
    )
    if not (is_explicit_part or is_implicit_part):
        continue

    pts = [to_m(*OSM_NODES[n]) for n in nds if n in OSM_NODES]
    if len(pts) < 4:
        continue
    area = poly_area(pts)
    if area < 1.0:
        continue
    c = poly_centroid(pts)
    wb = poly_bbox(pts)
    verts = pts[:-1]
    n_v = len(verts)
    mids = [((verts[i][0] + verts[(i + 1) % n_v][0]) * 0.5, (verts[i][1] + verts[(i + 1) % n_v][1]) * 0.5) for i in range(n_v)]

    best_b = None
    best_score = 0.0
    for b in BUILDINGS:
        if not bbox_overlap(wb, b["bbox"], pad=2.0):
            continue
        b_area = BLD_AREAS[b["id"]]
        # Reject mega-envelope polygons spanning multiple UoM buildings (e.g. w637894272 covering M23-M26)
        if area > b_area * 1.45:
            continue
        in_c = pt_in_rings(c, b["outers"], b["inners"])
        v_in = sum(1 for p in verts if pt_in_rings(p, b["outers"], b["inners"]))
        m_in = sum(1 for p in mids if pt_in_rings(p, b["outers"], b["inners"]))
        v_frac = v_in / max(1, n_v)
        m_frac = m_in / max(1, n_v)

        if in_c:
            score = 2.0 + v_frac + 0.5 * m_frac
        elif is_explicit_part and (v_frac >= 0.45 or m_frac >= 0.45):
            score = 1.0 + v_frac + 0.5 * m_frac
        elif is_explicit_part and area <= 40.0 and v_in >= 1 and m_in >= 1:
            # Perimeter turrets/bays right on a building edge (e.g. Manchester Museum tower w637899380)
            score = 0.5 + v_frac + 0.5 * m_frac
        else:
            continue

        if score > best_score:
            best_score = score
            best_b = b

    if best_b is not None and wid not in PART_SEEN_WIDS[best_b["id"]] and wid not in PART_GLOBAL_ASSIGNED:
        entry = build_osm_part_entry(wid, pts, tags, best_b["h"])
        if entry is not None:
            best_b["osm_parts"].append(entry)
            PART_SEEN_WIDS[best_b["id"]].add(wid)
            PART_GLOBAL_ASSIGNED.add(wid)

# 2) Match parent OSM building ways/relations to all 98 UoM buildings for osm_tags & multi-wing sub-buildings
SUBWING_3D_KEYS = ("roof:shape", "building:levels", "height", "building:colour", "building:material", "roof:colour")

for b in BUILDINGS:
    bid = b["id"]
    b_area = BLD_AREAS[bid]
    bc = (b["cx"], b["cy"])
    b_ring_centroids = [poly_centroid(r) for r in b["outers"]]

    matched_objs = []
    sub_bldg_candidates = []

    for obj in OSM_BLDG_OBJECTS:
        if not bbox_overlap(b["bbox"], obj["bbox"], pad=1.5):
            continue
        o_in_b_c = any(pt_in_rings(poly_centroid(orng), b["outers"], b["inners"]) for orng in obj["outers"])
        b_in_o_c = pt_in_rings(bc, obj["outers"], obj["inners"]) or any(
            pt_in_rings(rc, obj["outers"], obj["inners"]) for rc in b_ring_centroids
        )

        # Sample slightly inset interior points (vertices + edge midpoints) on BOTH polygons so
        # U-shaped, C-shaped, and courtyard buildings whose centroids fall in courtyards (e.g. M15,
        # M22, M33, M47, M57, FF03 Bilberry) match with ~100% precision while side-by-side neighbors score 0%!
        o_samples = []
        for orng in obj["outers"]:
            sr = shrink_poly(orng[:-1], 0.45)
            ns = len(sr)
            for idx in range(ns):
                p0 = sr[idx]
                p1 = sr[(idx + 1) % ns]
                o_samples.append(p0)
                o_samples.append(((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5))
        ov_in = sum(1 for p in o_samples if pt_in_rings(p, b["outers"], b["inners"])) if o_samples else 0
        ov_frac = ov_in / max(1, len(o_samples))

        b_samples = []
        for br in b["outers"]:
            sr = shrink_poly(br, 0.45)
            ns = len(sr)
            for idx in range(ns):
                p0 = sr[idx]
                p1 = sr[(idx + 1) % ns]
                b_samples.append(p0)
                b_samples.append(((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5))
        bv_in = sum(1 for p in b_samples if pt_in_rings(p, obj["outers"], obj["inners"])) if b_samples else 0
        bv_frac = bv_in / max(1, len(b_samples))

        if o_in_b_c or b_in_o_c or ov_frac >= 0.45 or bv_frac >= 0.45:
            area_ratio = min(obj["area"], b_area) / max(obj["area"], b_area)
            score = (
                (1.5 if o_in_b_c else 0.0)
                + (1.5 if b_in_o_c else 0.0)
                + ov_frac
                + bv_frac
                + 1.2 * area_ratio
            )
            matched_objs.append((score, obj))
            if obj["wid"] is not None and len(obj["outers"]) == 1 and obj["area"] <= b_area * 1.1 and (o_in_b_c or ov_frac >= 0.55):
                sub_bldg_candidates.append(obj)

    matched_objs.sort(key=lambda item: (-item[0], -item[1]["area"], item[1]["oid"]))

    # For multi-wing composite buildings without explicit building:part ways (e.g. VP02 Dalton-Ellis Hall,
    # FF03 Unsworth Park, M27 Alan Turing, FF09 Firs Botanical), promote 1-to-1 wing OSM buildings with 3D tags
    # into osm_parts (avoiding over-chopped terraced slices like M62 Whitworth Park's 53 flat-pair ways!)
    if (
        not b["osm_parts"]
        and len(b["outers"]) >= 2
        and 2 <= len(sub_bldg_candidates) <= len(b["outers"]) + 3
        and any(any(k in obj["tags"] for k in SUBWING_3D_KEYS) for obj in sub_bldg_candidates)
    ):
        for obj in sub_bldg_candidates:
            wid = obj["wid"]
            if wid in PART_SEEN_WIDS[bid]:
                continue
            entry = build_osm_part_entry(wid, obj["outers"][0], obj["tags"], b["h"])
            if entry is not None:
                b["osm_parts"].append(entry)
                PART_SEEN_WIDS[bid].add(wid)

    # Sort osm_parts deterministically: lower base first, then larger footprint area, then way ID
    b["osm_parts"].sort(key=lambda p: (p["min_h"], -p["area"], p["wid"]))

    # Assemble clean building-level osm_tags from matched OSM building ways/relations + child parts summary
    ot = {}
    if matched_objs:
        ot["osm_ids"] = [obj["oid"] for _, obj in matched_objs[:16]]
        # Prefer highest-scoring parent building tags, filling missing attributes from additional matched objects
        for _, obj in matched_objs:
            tg = obj["tags"]
            if "building" not in ot and tg.get("building"):
                ot["building"] = tg["building"].strip()
            if "name" not in ot and tg.get("name"):
                ot["name"] = tg["name"].strip()
            if "height" not in ot:
                hv = parse_osm_float(tg.get("height"))
                if hv is not None:
                    ot["height"] = r1(hv)
            if "levels" not in ot:
                lv = parse_osm_float(tg.get("building:levels"))
                if lv is not None:
                    ot["levels"] = round(lv, 2)
            if "min_level" not in ot:
                mlv = parse_osm_float(tg.get("building:min_level"))
                if mlv is not None:
                    ot["min_level"] = round(mlv, 2)
            if "colour" not in ot and tg.get("building:colour"):
                ot["colour"] = tg["building:colour"].strip()
            if "material" not in ot and tg.get("building:material"):
                ot["material"] = tg["building:material"].strip().lower()
            if "architecture" not in ot and tg.get("building:architecture"):
                ot["architecture"] = tg["building:architecture"].strip().lower()
            if "roof_shape" not in ot and tg.get("roof:shape"):
                ot["roof_shape"] = tg["roof:shape"].strip().lower()
            if "roof_h" not in ot:
                rh = parse_osm_float(tg.get("roof:height"))
                rl = parse_osm_float(tg.get("roof:levels"))
                if rh is not None:
                    ot["roof_h"] = r1(rh)
                elif rl is not None and rl > 0.0:
                    ot["roof_h"] = r1(rl * 3.2)
            if "roof_colour" not in ot and tg.get("roof:colour"):
                ot["roof_colour"] = tg["roof:colour"].strip()
            if "roof_material" not in ot and tg.get("roof:material"):
                ot["roof_material"] = tg["roof:material"].strip().lower()
            if "roof_orient" not in ot and tg.get("roof:orientation"):
                ot["roof_orient"] = tg["roof:orientation"].strip().lower()
            if "roof_dir" not in ot:
                rd = parse_osm_direction(tg.get("roof:direction"))
                if rd is not None:
                    ot["roof_dir"] = rd
            if "start_date" not in ot and tg.get("start_date"):
                ot["start_date"] = tg["start_date"].strip()
            if "architect" not in ot and tg.get("architect"):
                ot["architect"] = tg["architect"].strip()
            if "listed_status" not in ot and tg.get("listed_status"):
                ot["listed_status"] = tg["listed_status"].strip()

        # Preserve unique wing/house names for composite buildings (e.g. Hulme Hall, Whitworth Park, Ashburne)
        sub_names = []
        for _, obj in matched_objs:
            sn = (obj["tags"].get("name") or obj["tags"].get("addr:housename") or "").strip()
            if sn and sn not in sub_names:
                sub_names.append(sn)
        if len(sub_names) >= 2:
            ot["sub_names"] = sub_names

    # Enrich osm_tags with dominant & distinct child part attributes (without overwriting explicit parent tags)
    if b["osm_parts"]:
        parts_by_area = sorted(b["osm_parts"], key=lambda p: -p["area"])
        for field in ("colour", "material", "roof_shape", "roof_colour"):
            if field not in ot:
                for p in parts_by_area:
                    if p[field]:
                        ot[field] = p[field]
                        break
        part_roof_shapes = sorted({p["roof_shape"] for p in b["osm_parts"] if p["roof_shape"]})
        part_colours = sorted({p["colour"] for p in b["osm_parts"] if p["colour"]})
        part_materials = sorted({p["material"] for p in b["osm_parts"] if p["material"]})
        part_roof_colours = sorted({p["roof_colour"] for p in b["osm_parts"] if p["roof_colour"]})
        if part_roof_shapes:
            ot["part_roof_shapes"] = part_roof_shapes
        if part_colours:
            ot["part_colours"] = part_colours
        if part_materials:
            ot["part_materials"] = part_materials
        if part_roof_colours:
            ot["part_roof_colours"] = part_roof_colours

    b["osm_tags"] = ot

blds_with_parts = sum(1 for b in BUILDINGS if b["osm_parts"])
tot_osm_parts = sum(len(b["osm_parts"]) for b in BUILDINGS)
blds_with_tags = sum(1 for b in BUILDINGS if b["osm_tags"])
print(f"   Extracted {tot_osm_parts} deduplicated OSM 3D sub-parts across {blds_with_parts} UoM buildings ({blds_with_tags}/98 buildings matched OSM tags).")


# ------------------------------------------------------------------------------
# 4. Extract Contextual Off-Campus Buildings, Ground, Roads, Parks, Water, Pitches, Parking
# ------------------------------------------------------------------------------
print("4. Extracting contextual city fabric, roads, parks, sports pitches, and parking...")

# Spatial crop window strictly hugging the 4 measured Manchester enclaves with generous contextual padding
# Main + VP + Fallowfield + Deansgate
X_MIN, X_MAX = -1520.0, 1820.0
Y_MIN, Y_MAX = -1720.0, 3100.0


def pt_in_campus_window(x, y):
    # Keep buildings in 3 tight clean regions around our 4 measured zones so JSON stays compact & crisp!
    # Region A: Main Campus + Victoria Park (-1150..1320, -1120..1760)
    if -1150 <= x <= 1320 and -1120 <= y <= 1760:
        return True
    # Region B: Fallowfield (-200m pad around way 289948104: 750..1800, 2240..3080)
    if 750 <= x <= 1800 and 2240 <= y <= 3080:
        return True
    # Region C: Deansgate / Rylands (-1520..-620, -1720..-980)
    if -1520 <= x <= -620 and -1720 <= y <= -980:
        return True
    return False


def overlaps_uom_building(pts, c, buffer_m=1.5):
    """Strict full-polygon overlap & proximity check (vertices, edge midpoints, centroid,
    segment intersections, and 1.5m clearance buffer) against all 98 UoM buildings."""
    bb = poly_bbox(pts)
    for bbb, rings in BUILDING_BBOXES:
        if bbox_overlap(bb, bbb, pad=buffer_m + 0.2):
            for r in rings:
                if polys_overlap_strict(pts, r, buffer_m=buffer_m):
                    return True
    return False


def parse_height(tags):
    if "height" in tags:
        s = tags["height"].replace("m", "").strip().split()[0]
        try:
            v = float(s)
            if 2.5 <= v <= 160:
                return v
        except ValueError:
            pass
    if "building:levels" in tags:
        try:
            lv = float(tags["building:levels"].split(";")[0].strip())
            if 1 <= lv <= 45:
                return max(4.5, lv * 3.5)
        except ValueError:
            pass
    btype = tags.get("building", "")
    if btype in ("hospital", "office", "commercial", "university", "hotel"):
        return 16.0
    if btype in ("apartments", "dormitory"):
        return 13.5
    if btype in ("house", "terrace", "semidetached_house", "residential"):
        return 8.0
    return 10.5


CONTEXT_BLDS = []
PARKS = []
WATER = []
PITCHES = []
PARKING = []
ROADS = defaultdict(list)  # arterial, secondary, local, footpath, rail
ROAD_NAME_SAMPLES = defaultdict(list)

# Build set of ways that belong to multipolygon relations so we don't duplicate
REL_USED_WAYS = set()
for rid, (mems, tags) in OSM_RELS.items():
    if rid == "14322640":
        continue
    btag = tags.get("building")
    is_park = tags.get("leisure") in ("park", "garden", "recreation_ground") or tags.get("landuse") in ("grass", "meadow", "recreation_ground", "village_green", "forest")
    is_water = tags.get("natural") == "water" or tags.get("waterway") == "riverbank"
    if not (btag or is_park or is_water):
        continue
    outers_w = []
    for mt, mref, mrole in mems:
        if mt == "way" and mref in OSM_WAYS and mrole != "inner":
            outers_w.append(OSM_WAYS[mref][0])
            REL_USED_WAYS.add(mref)
    for ring_nds in stitch_ways(outers_w):
        pts = [to_m(*OSM_NODES[n]) for n in ring_nds if n in OSM_NODES]
        if len(pts) < 4:
            continue
        c = poly_centroid(pts)
        if not pt_in_campus_window(c[0], c[1]):
            continue
        area = poly_area(pts)
        ring = simplify_ring(pts, 1.0, True)
        if not ring:
            continue
        if btag and btag not in ("no", "roof") and "building:part" not in tags and area >= 70.0:
            if not overlaps_uom_building(pts, c) and not overlaps_uom_building(ring, c):
                CONTEXT_BLDS.append({"r": ring, "h": r1(parse_height(tags)), "_area": area})
        elif is_water and area >= 120.0:
            WATER.append(ring)
        elif is_park and area >= 250.0:
            PARKS.append(ring)

for wid, (nds, tags) in OSM_WAYS.items():
    if wid in FF_USED_WIDS or wid in REL_USED_WAYS:
        continue
    if len(nds) < 2:
        continue
    pts = [to_m(*OSM_NODES[n]) for n in nds if n in OSM_NODES]
    if len(pts) < 2:
        continue

    is_closed = (nds[0] == nds[-1] and len(pts) >= 4)

    # Roads, footpaths & railways
    hw = tags.get("highway")
    rw = tags.get("railway")
    ww = tags.get("waterway")
    if hw and not is_closed:
        mid = pts[len(pts) // 2]
        if pt_in_campus_window(mid[0], mid[1]):
            if hw in ("motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link"):
                cat_r = "arterial"
                line = simplify_ring(pts, 2.0, False)
            elif hw in ("secondary", "secondary_link", "tertiary", "tertiary_link"):
                cat_r = "secondary"
                line = simplify_ring(pts, 2.0, False)
            elif hw in ("residential", "unclassified", "service", "living_street"):
                cat_r = "local"
                line = simplify_ring(pts, 2.2, False)
            elif hw in ("footway", "path", "pedestrian", "cycleway", "steps"):
                cat_r = "footpath"
                line = simplify_ring(pts, 2.2, False)
            else:
                cat_r = None
                line = []
            if cat_r and len(line) >= 2:
                ROADS[cat_r].append(line)
                nm = tags.get("name")
                if nm and cat_r in ("arterial", "secondary", "local"):
                    ROAD_NAME_SAMPLES[nm].append(line)
    elif rw in ("rail", "light_rail", "tram") and not is_closed:
        mid = pts[len(pts) // 2]
        if pt_in_campus_window(mid[0], mid[1]):
            line = simplify_ring(pts, 3.0, False)
            if len(line) >= 2:
                ROADS["rail"].append(line)
    elif ww in ("canal", "river") and not is_closed:
        mid = pts[len(pts) // 2]
        if pt_in_campus_window(mid[0], mid[1]):
            line = simplify_ring(pts, 3.0, False)
            if len(line) >= 2:
                ROADS["canal"].append(line)

    if not is_closed:
        continue

    c = poly_centroid(pts)
    if not pt_in_campus_window(c[0], c[1]):
        continue
    area = poly_area(pts)

    # Buildings (skip OSM building:part / underground layers to eliminate coplanar overlap)
    if (
        "building" in tags
        and "building:part" not in tags
        and tags.get("location") != "underground"
        and tags["building"] not in ("no", "roof", "bridge", "carport", "shed", "garage", "garages", "canopy")
    ):
        if area >= 65.0 and not overlaps_uom_building(pts, c):
            ring = simplify_ring(pts, 0.9, True)
            if ring and not overlaps_uom_building(ring, c):
                CONTEXT_BLDS.append({"r": ring, "h": r1(parse_height(tags)), "_area": area})
        continue

    # Sports pitches & tracks
    if tags.get("leisure") in ("pitch", "track") and area >= 150.0:
        ring = simplify_ring(pts, 1.0, True)
        if ring:
            PITCHES.append({"r": ring, "sport": tags.get("sport", "soccer")})
        continue

    # Parking areas
    if tags.get("amenity") == "parking" and tags.get("parking") != "multi-storey" and area >= 450.0:
        ring = simplify_ring(pts, 1.4, True)
        if ring:
            pnm = tags.get("name") or tags.get("operator") or "Campus Parking Area"
            PARKING.append({"r": ring, "name": pnm, "cx": r1(c[0]), "cy": r1(c[1]), "area": int(area)})
        continue

    # Water polygons
    if (tags.get("natural") == "water" or tags.get("waterway") == "riverbank") and area >= 100.0:
        ring = simplify_ring(pts, 1.5, True)
        if ring:
            WATER.append(ring)
        continue

    # Parks & green spaces
    if (tags.get("leisure") in ("park", "garden", "recreation_ground")
        or tags.get("landuse") in ("grass", "meadow", "recreation_ground", "village_green", "forest")
        or tags.get("natural") in ("wood", "scrub", "grassland")) and area >= 220.0:
        ring = simplify_ring(pts, 1.8, True)
        if ring:
            PARKS.append(ring)

# Deduplicate overlapping contextual OSM buildings against each other (e.g. outer building vs inner/duplicate ways)
CONTEXT_BLDS.sort(key=lambda item: item["_area"], reverse=True)
DEDUP_CTX = []
CTX_GRID = defaultdict(list)
CTX_CELL = 80.0
ctx_dropped = 0
for cb in CONTEXT_BLDS:
    ring = cb["r"]
    bb = poly_bbox(ring)
    gx0, gy0 = int(math.floor(bb[0] / CTX_CELL)), int(math.floor(bb[1] / CTX_CELL))
    gx1, gy1 = int(math.floor(bb[2] / CTX_CELL)), int(math.floor(bb[3] / CTX_CELL))
    seen_ids = set()
    dup = False
    for gx in range(gx0, gx1 + 1):
        for gy in range(gy0, gy1 + 1):
            for idx in CTX_GRID[(gx, gy)]:
                if idx in seen_ids:
                    continue
                seen_ids.add(idx)
                ob, o_ring, _ = DEDUP_CTX[idx]
                if bbox_overlap(bb, ob, pad=0.1) and polys_interior_overlap(ring, o_ring, inset_m=0.55):
                    dup = True
                    break
            if dup:
                break
        if dup:
            break
    if dup:
        ctx_dropped += 1
        continue
    new_idx = len(DEDUP_CTX)
    DEDUP_CTX.append((bb, ring, cb["h"]))
    for gx in range(gx0, gx1 + 1):
        for gy in range(gy0, gy1 + 1):
            CTX_GRID[(gx, gy)].append(new_idx)

CONTEXT_BLDS = [{"r": ring, "h": h} for _, ring, h in DEDUP_CTX]
print(f"   Deduplicated {ctx_dropped} overlapping contextual OSM buildings (kept {len(CONTEXT_BLDS):,} clean footprints).")

# Add seamless Wilmslow Road Rusholme arterial bridge connecting brook.osm (y~1785) to armitage.osm (y~2270)
# Real Wilmslow Road runs straight SSE from (655, 1785) -> (820, 2275) along Rusholme Curry Mile,
# flanked by Platt Fields Park on the west!
ROADS["arterial"].append([[622.0, 1765.0], [670.0, 1900.0], [728.0, 2045.0], [785.0, 2180.0], [832.0, 2285.0]])
ROADS["footpath"].append([[612.0, 1765.0], [660.0, 1900.0], [718.0, 2045.0], [775.0, 2180.0], [822.0, 2285.0]])
ROADS["secondary"].append([[1030.0, 1760.0], [1075.0, 1940.0], [1115.0, 2110.0], [1160.0, 2280.0]])  # Birchfields/Anson link
# Platt Fields Park northern/eastern lawn edge along Wilmslow Road west side
PARKS.append([[340.0, 1950.0], [670.0, 1940.0], [790.0, 2290.0], [835.0, 2660.0], [420.0, 2660.0]])

print(f"   Context buildings: {len(CONTEXT_BLDS):,}, Parks: {len(PARKS)}, Pitches: {len(PITCHES)}, Parking: {len(PARKING)}")
print(f"   Roads: arterial={len(ROADS['arterial'])}, secondary={len(ROADS['secondary'])}, local={len(ROADS['local'])}, footpath={len(ROADS['footpath'])}, rail={len(ROADS['rail'])}, canal={len(ROADS['canal'])}")


# ------------------------------------------------------------------------------
# 5. Generate Stylized 3D Tree Positions (Avoiding all buildings & major roads!)
# ------------------------------------------------------------------------------
print("5. Placing stylized 3D trees across campus quads, parks, and avenues...")
rng = random.Random(20261226)

ALL_BLD_POLYS = []
for b in BUILDINGS:
    for r in b["outers"]:
        ALL_BLD_POLYS.append((poly_bbox(r), r))
for cb in CONTEXT_BLDS:
    r = cb["r"]
    ALL_BLD_POLYS.append((poly_bbox(r), r))


def near_any_building(x, y, pad=4.0):
    for bb, r in ALL_BLD_POLYS:
        if bb[0] - pad <= x <= bb[2] + pad and bb[1] - pad <= y <= bb[3] + pad:
            if pip((x, y), r):
                return True
            # Also check close to vertices for tiny margin
            for vx, vy in r:
                if abs(vx - x) < pad and abs(vy - y) < pad:
                    return True
    return False


# Collect candidate trees from: (1) real OSM tree nodes, (2) prior M/A/R trees files, (3) curated lawn groves
TREE_CANDS = []
for tx, ty in OSM_TREES:
    if pt_in_campus_window(tx, ty):
        TREE_CANDS.append((tx, ty, rng.uniform(2.6, 4.4), rng.randint(0, 3)))

for tfn, ox, oy in [("M.trees", 0.0, 0.0), ("A.trees", 1320.0, 2685.0), ("R.trees", -1145.0, -1369.0)]:
    tp = os.path.join(C21, "v2work", tfn)
    if os.path.exists(tp):
        arr = json.load(open(tp))
        for t in arr:
            tx, ty, rad, var = t[0], t[1], t[2], t[3]
            if tfn == "M.trees":
                TREE_CANDS.append((tx, ty, max(2.4, min(4.6, rad)), var % 4))
            else:
                # A.trees / R.trees are in local enclave coords; shift to global metric
                gx, gy = tx + ox, ty + oy
                if pt_in_campus_window(gx, gy):
                    TREE_CANDS.append((gx, gy, max(2.4, min(4.6, rad)), var % 4))

# Add lush campus lawn trees inside Victoria Park & Fallowfield & Main Campus green edges
for poly, target_n in [
    (B_MAIN_OXFORD, 280),
    (B_MAIN_WHITWORTH, 45),
    (B_MAIN_SACKVILLE, 65),
    (B_VP_HULME, 65),
    (B_VP_DALTON, 55),
    (B_VP_ANSELM_CANTERBURY, 45),
    (B_FALLOWFIELD, 240),
]:
    bb = poly_bbox(poly)
    tries = 0
    added = 0
    while added < target_n and tries < target_n * 10:
        tries += 1
        x = rng.uniform(bb[0], bb[2])
        y = rng.uniform(bb[1], bb[3])
        if pip((x, y), poly):
            # Avoid Fallowfield playing pitches
            in_pitch = False
            for p in PITCHES:
                if pip((x, y), p["r"]):
                    in_pitch = True
                    break
            if not in_pitch:
                TREE_CANDS.append((x, y, rng.uniform(2.6, 4.6), rng.randint(0, 3)))
                added += 1

# Poisson-disc filter + strict building avoidance
GRID_CELL = 11.0
tree_bins = defaultdict(list)
TREES = []
for tx, ty, rad, var in TREE_CANDS:
    if len(TREES) >= 1750:
        break
    gi, gj = int(math.floor(tx / GRID_CELL)), int(math.floor(ty / GRID_CELL))
    too_close = False
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            for ox, oy, orad in tree_bins[(gi + di, gj + dj)]:
                if math.hypot(tx - ox, ty - oy) < (rad + orad) * 1.45:
                    too_close = True
                    break
            if too_close:
                break
        if too_close:
            break
    if too_close:
        continue
    if near_any_building(tx, ty, pad=3.5):
        continue
    tree_bins[(gi, gj)].append((tx, ty, rad))
    TREES.append([r1(tx), r1(ty), round(rad, 2), int(var)])

print(f"   Placed {len(TREES):,} collision-free 3D stylized trees.")


# ------------------------------------------------------------------------------
# 6. Build Authentic Manchester Campus Transit Routes & Stops
# ------------------------------------------------------------------------------
print("6. Building Oxford Road Corridor & Campus Transit routes...")
# Waypoints trace actual Oxford Road, Sackville St, Upper Brook St, Wilmslow Rd, Princess St, Deansgate coordinates!
TRANSIT_ROUTES = [
    {
        "id": "147",
        "code": "147",
        "name": "Oxford Road – Piccadilly Campus Link",
        "name_cn": "147 校际快线（皮卡迪利 – 萨克维尔 – 牛津路）",
        "color": "#660099",
        "freq": "Every 10 min · Mon–Fri 07:30–19:30",
        "running": True,
        "offset": -4.0,
        "path": [
            [115, -915], [35, -830], [-42, -770], [-145, -708], [-220, -640],
            [-280, -565], [-330, -495], [-365, -400], [-365, -310], [-325, -210],
            [-272, -95], [-225, 10], [-182, 115], [-132, 228], [-76, 355],
            [-18, 488], [40, 622], [105, 760], [162, 872], [235, 965],
            [315, 930], [360, 815], [275, 675], [202, 540], [128, 395],
            [52, 240], [-32, 70], [-115, -105], [-185, -260], [-235, -395],
            [-155, -510], [-65, -625], [25, -735], [115, -915]
        ],
        "stops": [
            {"id": "S_PIC", "name": "Piccadilly Station (Fairfield St)", "x": 92, "y": -890},
            {"id": "S_SACK", "name": "Sackville Street / Sister", "x": -185, "y": -675},
            {"id": "S_MECD", "name": "Nancy Rothwell / Aquatics", "x": -310, "y": -180},
            {"id": "S_AMBS", "name": "Alliance MBS / University Place", "x": -170, "y": 145},
            {"id": "S_QUAD", "name": "Manchester Museum / Old Quad", "x": -108, "y": 285},
            {"id": "S_SU", "name": "Students' Union / Academy", "x": -24, "y": 475},
            {"id": "S_MRI", "name": "Stopford / Royal Infirmary", "x": 115, "y": 780},
        ],
    },
    {
        "id": "142",
        "code": "142",
        "name": "Magic Bus · Oxford Rd – Victoria Park – Fallowfield",
        "name_cn": "142 魔力巴士（牛津路 – 维园 – 法洛菲尔德宿舍直达）",
        "color": "#dc2626",
        "freq": "Every 4–6 min · Daily 06:30–00:30",
        "running": True,
        "offset": 0.0,
        "path": [
            [-545, -880], [-450, -685], [-390, -535], [-365, -400], [-365, -310],
            [-325, -210], [-272, -95], [-225, 10], [-182, 115], [-132, 228],
            [-76, 355], [-18, 488], [40, 622], [105, 760], [168, 888],
            [236, 1020], [322, 1185], [412, 1345], [505, 1520], [588, 1690],
            [645, 1825], [705, 1985], [768, 2138], [830, 2288], [858, 2440],
            [882, 2595], [906, 2765], [935, 2945]
        ],
        "stops": [
            {"id": "S_OXST", "name": "Oxford Road Station", "x": -438, "y": -650},
            {"id": "S_WHIT", "name": "The Whitworth / Whitworth Park", "x": 152, "y": 860},
            {"id": "S_VP", "name": "Victoria Park / Hulme Hall", "x": 425, "y": 1370},
            {"id": "S_OWEN", "name": "Fallowfield Campus / Owens Park", "x": 868, "y": 2515},
            {"id": "S_ARM", "name": "Fallowfield / Moseley Rd (Armitage)", "x": 912, "y": 2825},
        ],
    },
    {
        "id": "43",
        "code": "43",
        "name": "24h Airport – Campus – Fallowfield Line",
        "name_cn": "43 路 24 小时夜班干线（市中心 – 主校区 – 法洛菲尔德）",
        "color": "#15803d",
        "freq": "Every 10 min (24 Hours)",
        "running": True,
        "offset": 4.0,
        "path": [
            [-545, -880], [-450, -685], [-390, -535], [-365, -400], [-365, -310],
            [-325, -210], [-272, -95], [-225, 10], [-182, 115], [-132, 228],
            [-76, 355], [-18, 488], [40, 622], [105, 760], [168, 888],
            [236, 1020], [322, 1185], [412, 1345], [505, 1520], [588, 1690],
            [645, 1825], [705, 1985], [768, 2138], [830, 2288], [858, 2440],
            [882, 2595], [906, 2765], [935, 2945]
        ],
        "stops": [
            {"id": "S_43_1", "name": "Booth St West / Kilburn", "x": -220, "y": 18},
            {"id": "S_43_2", "name": "Rusholme / Platt Fields", "x": 715, "y": 2010},
        ],
    },
    {
        "id": "50",
        "code": "50",
        "name": "Upper Brook St – Victoria Park – MediaCity",
        "name_cn": "50 路东廊线（上布鲁克街 – 工程科研带 – 维多利亚公园）",
        "color": "#d97706",
        "freq": "Every 12 min · Daily 06:00–23:30",
        "running": True,
        "offset": -3.5,
        "path": [
            [-260, -810], [-180, -650], [-98, -485], [-22, -320], [58, -145],
            [138, 25], [220, 195], [308, 370], [415, 535], [545, 710],
            [680, 885], [820, 1065], [970, 1245], [1045, 1420], [1075, 1645]
        ],
        "stops": [
            {"id": "S_50_1", "name": "Upper Brook St / Royce Hub", "x": 165, "y": 78},
            {"id": "S_50_2", "name": "Brook Hall / MRI East", "x": 620, "y": 805},
            {"id": "S_50_3", "name": "Dalton-Ellis / Conyngham Rd", "x": 985, "y": 1275},
        ],
    },
    {
        "id": "FB1",
        "code": "FB1",
        "name": "Free Bus 1 · Piccadilly – Sackville – Deansgate (Rylands)",
        "name_cn": "市中心免费环线 1（皮卡迪利 – 萨克维尔 – 约翰·赖兰兹馆）",
        "color": "#2563eb",
        "freq": "Every 10 min · Free Fare",
        "running": False,
        "offset": 0.0,
        "path": [
            [115, -915], [-42, -770], [-210, -860], [-380, -965], [-560, -1065],
            [-750, -1145], [-920, -1245], [-1075, -1345], [-1155, -1435],
            [-1255, -1350], [-1110, -1210], [-935, -1065], [-730, -945],
            [-545, -880], [-365, -760], [-160, -720], [115, -915]
        ],
        "stops": [
            {"id": "S_RYL", "name": "Deansgate / John Rylands Library", "x": -1112, "y": -1385},
            {"id": "S_STPT", "name": "St Peter's Square Metrolink", "x": -775, "y": -1158},
        ],
    },
]


# ------------------------------------------------------------------------------
# 7. Campus Utility & Access Pins (Matching Rice's 4 quick icon toggles!)
# ------------------------------------------------------------------------------
UTILITIES = [
    # Accessible Entrances & Step-Free Access
    {"type": "accessible", "name": "Old Quadrangle Step-Free Access", "x": -150, "y": 292},
    {"type": "accessible", "name": "Main Library Accessible Lift", "x": -275, "y": 392},
    {"type": "accessible", "name": "Nancy Rothwell (MECD) Accessible Entry", "x": -228, "y": -192},
    {"type": "accessible", "name": "Alliance MBS Step-Free Entry", "x": -248, "y": 65},
    {"type": "accessible", "name": "Alan Gilbert Learning Commons Access", "x": -132, "y": 420},
    {"type": "accessible", "name": "Stopford Building Accessible Bay", "x": 64, "y": 462},
    {"type": "accessible", "name": "The Whitworth Park Step-Free Access", "x": 146, "y": 842},
    {"type": "accessible", "name": "Armitage Sports Centre Accessible Bay", "x": 1285, "y": 2722},
    {"type": "accessible", "name": "John Rylands Accessible Entrance", "x": -1138, "y": -1342},
    # 24h Campus Security & SafeZone Help Points
    {"type": "safepoint", "name": "Campus Security HQ (24/7 SafeZone)", "x": -205, "y": 248},
    {"type": "safepoint", "name": "Oxford Rd / University Place Help Point", "x": -155, "y": 158},
    {"type": "safepoint", "name": "MECD / Booth St East Help Point", "x": -165, "y": -98},
    {"type": "safepoint", "name": "Sackville Gardens Security Point", "x": -235, "y": -665},
    {"type": "safepoint", "name": "Whitworth Park Residences Help Point", "x": -48, "y": 715},
    {"type": "safepoint", "name": "Hulme Hall 24h Reception Security", "x": 525, "y": 1255},
    {"type": "safepoint", "name": "Fallowfield Campus 24h Security Hub", "x": 1175, "y": 2610},
    # Major Campus Gateways / Entrances
    {"type": "entrance", "name": "Queen's Arch · Old Quadrangle Gateway", "x": -132, "y": 272},
    {"type": "entrance", "name": "Oxford Road North Academic Gateway", "x": -242, "y": -52},
    {"type": "entrance", "name": "Sackville Street / Sister Heritage Entry", "x": -248, "y": -835},
    {"type": "entrance", "name": "Whitworth Park South Entrance", "x": 92, "y": 768},
    {"type": "entrance", "name": "Fallowfield Wilmslow Road Main Gate", "x": 888, "y": 2535},
    {"type": "entrance", "name": "Deansgate John Rylands Historic Portal", "x": -1115, "y": -1382},
    # Rail / Transit Hubs
    {"type": "station", "name": "Manchester Piccadilly Station", "x": 148, "y": -955},
    {"type": "station", "name": "Manchester Oxford Road Station", "x": -495, "y": -695},
]


# ------------------------------------------------------------------------------
# 8. Build Real OSM Topological Routing Graph (Walk + Drive/Bus)
# ------------------------------------------------------------------------------
print("7. Building compact real OSM walk/transit routing graph...")

# Quantize road & footpath vertices to 16m grid so crosswalks & parallel walkways merge cleanly!
GRAPH_SNAP = 16.0
g_node_map = {}
g_nodes = []  # [[x, y], ...]
g_adj = defaultdict(dict)  # u -> {v: [dist, is_driveable]}


def get_gnode(x, y):
    key = (int(round(x / GRAPH_SNAP)), int(round(y / GRAPH_SNAP)))
    if key not in g_node_map:
        idx = len(g_nodes)
        g_node_map[key] = idx
        g_nodes.append([r1(key[0] * GRAPH_SNAP), r1(key[1] * GRAPH_SNAP)])
    return g_node_map[key]


def link_gnodes(u, v, driveable):
    if u == v:
        return
    dist = math.hypot(g_nodes[u][0] - g_nodes[v][0], g_nodes[u][1] - g_nodes[v][1])
    old = g_adj[u].get(v)
    if old is None or dist < old[0] or (driveable and not old[1]):
        drv = 1 if (driveable or (old and old[1])) else 0
        g_adj[u][v] = [round(dist, 1), drv]
        g_adj[v][u] = [round(dist, 1), drv]


def add_gpolyline(line, driveable):
    for i in range(len(line) - 1):
        x1, y1 = line[i]
        x2, y2 = line[i + 1]
        d_raw = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(math.ceil(d_raw / 28.0)))
        prev = get_gnode(x1, y1)
        for s in range(1, steps + 1):
            t = s / steps
            nx, ny = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
            cur = get_gnode(nx, ny)
            link_gnodes(prev, cur, driveable)
            prev = cur


for cat_r, driveable in [("arterial", True), ("secondary", True), ("local", True), ("footpath", False)]:
    for line in ROADS[cat_r]:
        add_gpolyline(line, driveable)

# Also stitch transit corridors into the graph and bridge adjacent grid cells (within 24m) to guarantee full road-footpath continuity
for tr in TRANSIT_ROUTES:
    add_gpolyline(tr["path"], True)

# Connect every transit waypoint to nearby existing street nodes within 55m so all 4 enclaves unify cleanly
for tr in TRANSIT_ROUTES:
    for px, py in tr["path"]:
        u = get_gnode(px, py)
        ux, uy = g_nodes[u]
        best_v = -1
        best_d = 55.0
        for v, (vx, vy) in enumerate(g_nodes):
            if v == u or v in g_adj[u]:
                continue
            d = math.hypot(vx - ux, vy - uy)
            if d < best_d:
                best_d = d
                best_v = v
        if best_v >= 0:
            link_gnodes(u, best_v, True)

# Also connect spatial neighbors across adjacent quantized cells (<= 24m) for smooth crosswalk crossings
cell_to_idx = {key: idx for key, idx in g_node_map.items()}
for (gx, gy), u in list(cell_to_idx.items()):
    for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1)):
        v = cell_to_idx.get((gx + dx, gy + dy))
        if v is not None and v not in g_adj[u]:
            link_gnodes(u, v, False)

# Extract the single giant connected component so ZERO dead-end islands remain!
from collections import deque
visited = set()
best_comp = set()
for idx in range(len(g_nodes)):
    if idx in visited:
        continue
    comp = {idx}
    q = deque([idx])
    visited.add(idx)
    while q:
        u = q.popleft()
        for v in g_adj[u]:
            if v not in visited:
                visited.add(v)
                comp.add(v)
                q.append(v)
    if len(comp) > len(best_comp):
        best_comp = comp

old_to_new = {}
compact_nodes = []
for old_i in sorted(best_comp):
    old_to_new[old_i] = len(compact_nodes)
    compact_nodes.append(g_nodes[old_i])

compact_edges = []
for u in best_comp:
    nu = old_to_new[u]
    for v, (dist, drv) in g_adj[u].items():
        if v in best_comp and u < v:
            compact_edges.append([nu, old_to_new[v], dist, drv])

g_nodes = compact_nodes
g_edges = compact_edges

# Snap every interactive building centroid to its nearest node inside the giant connected component!
for b in BUILDINGS:
    bx, by = b["cx"], b["cy"]
    best_i = 0
    best_d = 1e18
    for idx, (nx, ny) in enumerate(g_nodes):
        d = (nx - bx) ** 2 + (ny - by) ** 2
        if d < best_d:
            best_d = d
            best_i = idx
    b["gnode"] = best_i

print(f"   Unified giant routing graph: {len(g_nodes):,} nodes, {len(g_edges):,} edges.")


# ------------------------------------------------------------------------------
# 9. Street & District Labels
# ------------------------------------------------------------------------------
STREET_LABELS = [
    {"text": "Oxford Road", "x": -162, "y": 148, "kind": "road"},
    {"text": "Sackville Street", "x": -205, "y": -735, "kind": "road"},
    {"text": "Mancunian Way (A57M)", "x": -180, "y": -445, "kind": "road"},
    {"text": "Upper Brook Street", "x": 162, "y": 115, "kind": "road"},
    {"text": "Booth Street East", "x": -102, "y": -82, "kind": "road"},
    {"text": "Booth Street West", "x": -338, "y": 24, "kind": "road"},
    {"text": "Wilmslow Road", "x": 725, "y": 2030, "kind": "road"},
    {"text": "Moseley Road", "x": 1245, "y": 2918, "kind": "road"},
    {"text": "Deansgate", "x": -1108, "y": -1425, "kind": "road"},
    {"text": "Old Quadrangle · 老四方院", "x": -175, "y": 290, "kind": "district"},
    {"text": "Sister Innovation District (8.0 ha)", "x": -105, "y": -825, "kind": "district"},
    {"text": "Whitworth Park", "x": 58, "y": 905, "kind": "park"},
    {"text": "Victoria Park Halls · 维园片区", "x": 745, "y": 1290, "kind": "district"},
    {"text": "Fallowfield Campus · 法洛菲尔德 (28.9 ha)", "x": 1310, "y": 2475, "kind": "district"},
    {"text": "John Rylands · 丁斯盖特特藏馆", "x": -1145, "y": -1315, "kind": "district"},
    {"text": "Manchester Royal Infirmary (NHS)", "x": 365, "y": 720, "kind": "context"},
    {"text": "MMU All Saints", "x": -565, "y": -95, "kind": "context"},
]


# ------------------------------------------------------------------------------
# 10. Assemble & Save JSON Dataset
# ------------------------------------------------------------------------------
DATA_OUT = {
    "meta": {
        "lon0": LON0,
        "lat0": LAT0,
        "kx": round(KX, 4),
        "ky": round(KY, 4),
        "estate_active_ha": 89.04,
        "estate_with_sister_ha": 97.04,
        "footprint_w": 24.71,
        "gfa_w": 101.4,
        "coverage_pct": 27.8,
        "far": 1.12,
        "avg_floors": 4.1,
        "listed_count": 84,
        "total_interactive": len(BUILDINGS),
        "bounds_m": [X_MIN, Y_MIN, X_MAX, Y_MAX],
        "zones": [
            {"id": "oxford", "label": "牛津路主校区", "en": "Oxford Road", "x": -115, "y": 245, "zoom": 16.65, "bearing": 18, "pitch": 56},
            {"id": "sackville", "label": "萨克维尔 / Sister", "en": "Sackville St", "x": -175, "y": -720, "zoom": 16.45, "bearing": 14, "pitch": 55},
            {"id": "victoria", "label": "维多利亚公园", "en": "Victoria Park", "x": 785, "y": 1290, "zoom": 15.85, "bearing": 12, "pitch": 54},
            {"id": "fallowfield", "label": "法洛菲尔德", "en": "Fallowfield", "x": 1245, "y": 2610, "zoom": 15.85, "bearing": 10, "pitch": 54},
            {"id": "deansgate", "label": "丁斯盖特特藏馆", "en": "Deansgate", "x": -1145, "y": -1369, "zoom": 17.45, "bearing": 16, "pitch": 57},
            {"id": "overview", "label": "全校实测边界", "en": "Full Estate (89 ha)", "x": 180, "y": 580, "zoom": 13.75, "bearing": 8, "pitch": 48},
        ],
    },
    "boundaries": BOUNDARIES,
    "buildings": BUILDINGS,
    "context_buildings": CONTEXT_BLDS,
    "ground": {
        "turf": CAMPUS_TURF_POLYS,
        "parks": PARKS,
        "pitches": PITCHES,
        "water": WATER,
        "parking": PARKING,
        "roads": dict(ROADS),
    },
    "trees": TREES,
    "transit": TRANSIT_ROUTES,
    "utilities": UTILITIES,
    "street_labels": STREET_LABELS,
    "graph": {
        "nodes": g_nodes,
        "edges": g_edges,
    },
}

out_json = os.path.join(WORK, "uom_3d_data.json")
with open(out_json, "w", encoding="utf-8") as f:
    json.dump(DATA_OUT, f, ensure_ascii=False, separators=(",", ":"))

sz_mb = os.path.getsize(out_json) / (1024 * 1024)
print(f"\nSaved {out_json} ({sz_mb:.2f} MB)!")
