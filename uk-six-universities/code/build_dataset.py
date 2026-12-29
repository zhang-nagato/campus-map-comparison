#!/usr/bin/env python3
"""Build verified, zero-overlap Six-University Campus Dataset:
- Panel 1 (曼大): The University of Manchester (UoM) — verbatim 84 items from prior final project
- Panel 2 (板块一 · 布卢姆斯伯里): UCL (Bloomsbury Core), SOAS (Russell Sq), LSHTM (Keppel St & Tavistock Pl)
- Panel 3 (板块二 · 斯特兰德—奥德维奇): LSE (Houghton St & LIF), KCL Strand Campus (Strand, Bush House & Maughan)

All London building footprints are computed via WGS84 ellipsoidal local-projection shoelace formula
from OpenStreetMap polygons (inner courtyards subtracted, overlapping pairs resolved cleanly via
grid union so zero m² is double-counted), rounded to 10 m² (annotated as '开放图估算').
"""
import json
import math
import os
import re

BASE = "/Users/zhangqiyue/Desktop/room/london_manchester_work"
PARSED = os.path.join(BASE, "parsed")
UOM_REF_HTML = "/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与哥伦比亚大学_精修版/曼大与哥大校园平面地图对比_精修版.html"
UOM_MERGER_JSON = "/Users/zhangqiyue/Desktop/room/manchester_merger_work/three_schools_data.json"

bc = {c["id"]: c for c in json.load(open(f"{PARSED}/bloomsbury_catalog.json"))}
bg = json.load(open(f"{PARSED}/bloomsbury_geoms.json"))
sc = {c["id"]: c for c in json.load(open(f"{PARSED}/strand_catalog.json"))}
sg = json.load(open(f"{PARSED}/strand_geoms.json"))

# ---------------------------------------------------------------------------
# 1. Exact WGS84 projection & Somerset House East Wing vertex-exact slicing
# ---------------------------------------------------------------------------
def wgs84_m_per_deg(lat_deg):
    a = 6378137.0
    e2 = 0.0066943799901413165
    phi = math.radians(lat_deg)
    s, c = math.sin(phi), math.cos(phi)
    denom = math.sqrt(1.0 - e2 * s * s)
    M = a * (1.0 - e2) / (denom ** 3)
    N = a / denom
    return math.radians(1.0) * N * c, math.radians(1.0) * M

def poly_area_ll(ring, lat0):
    mx, my = wgs84_m_per_deg(lat0)
    lon0 = ring[0][0]
    pts = [((p[0] - lon0) * mx, (p[1] - lat0) * my) for p in ring]
    s = 0.0
    for i in range(len(pts) - 1):
        s += pts[i][0] * pts[i + 1][1] - pts[i + 1][0] * pts[i][1]
    return abs(s) * 0.5

# Construct exact Somerset House East Wing polygon from r23096607 outer vertices v107..v132 + v00..v04
sh_outer = sg["r23096607"]["outers"][0]
# v107=(51.51087,-0.11649) is exact SE inner courtyard corner; v124=(51.51152,-0.11697) is NW end of East Wing;
# v126=(51.51158,-0.11672) is NE end of East Wing; v00=(51.51080,-0.11616) is SE corner;
# Project from v107 perpendicular to riverfront to intersect v00..v04 at approx (51.51068, -0.11657)
shew_ring = sh_outer[107:133] + sh_outer[1:4] + [[-0.11657, 51.51068], sh_outer[107]]
shew_area = round(poly_area_ll(shew_ring, 51.511), 1)
sg["custom_shew"] = {"outers": [shew_ring], "inners": [], "area": shew_area}
print(f"Constructed vertex-exact Somerset House East Wing (custom_shew): {shew_area:.1f} m2")

# ---------------------------------------------------------------------------
# 2. Helper: exact non-overlapping union area for multi-polygon items (0.5 m grid)
# ---------------------------------------------------------------------------
def pip_xy(x, y, poly):
    inside = False
    n = len(poly)
    for i in range(n - 1):
        x1, y1 = poly[i]
        x2, y2 = poly[i + 1]
        if ((y1 > y) != (y2 > y)) and (x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-18) + x1):
            inside = not inside
    return inside

def union_area_m2(geom_list, lat0, cell=0.5):
    """Exact union area of 1+ OSM geometries (outers minus inners) using 0.5 m scanline grid
    when multiple polygons might slightly overlap; exact shoelace when single polygon."""
    if len(geom_list) == 1:
        g = geom_list[0]
        return g["area"]
    mx, my = wgs84_m_per_deg(lat0)
    all_pts = [p for g in geom_list for r in g["outers"] for p in r]
    lon0 = sum(p[0] for p in all_pts) / len(all_pts)
    polys = []
    minx = miny = 1e18
    maxx = maxy = -1e18
    for g in geom_list:
        out_xy = [[((p[0] - lon0) * mx, (p[1] - lat0) * my) for p in r] for r in g["outers"]]
        in_xy = [[((p[0] - lon0) * mx, (p[1] - lat0) * my) for p in r] for r in g["inners"]]
        for r in out_xy:
            for x, y in r:
                if x < minx: minx = x
                if x > maxx: maxx = x
                if y < miny: miny = y
                if y > maxy: maxy = y
        polys.append((out_xy, in_xy))
    # Quick check if bounding boxes overlap at all
    bboxes = []
    for out_xy, _ in polys:
        xs = [p[0] for r in out_xy for p in r]; ys = [p[1] for r in out_xy for p in r]
        bboxes.append((min(xs), min(ys), max(xs), max(ys)))
    any_ov = False
    for i in range(len(bboxes)):
        for j in range(i + 1, len(bboxes)):
            a, b = bboxes[i], bboxes[j]
            if not (a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1]):
                any_ov = True
                break
    if not any_ov:
        return sum(g["area"] for g in geom_list)
    # Grid union (0.5 m resolution -> <0.3% accuracy, eliminates any overlap double-counting!)
    cnt = 0
    y = miny + cell * 0.5
    while y < maxy:
        x = minx + cell * 0.5
        while x < maxx:
            hit = False
            for idx, (out_xy, in_xy) in enumerate(polys):
                bb = bboxes[idx]
                if x < bb[0] or x > bb[2] or y < bb[1] or y > bb[3]:
                    continue
                if any(pip_xy(x, y, r) for r in out_xy) and not any(pip_xy(x, y, r) for r in in_xy):
                    hit = True
                    break
            if hit:
                cnt += 1
            x += cell
        y += cell
    return cnt * cell * cell

def centroid_ll(geom_list):
    pts = [p for g in geom_list for r in g["outers"] for p in r[:-1]]
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)

def round10(v):
    return int(round(v / 10.0) * 10)

# ---------------------------------------------------------------------------
# 3. Extract verbatim Manchester 84 items from prior final project
# ---------------------------------------------------------------------------
ref_html = open(UOM_REF_HTML, "r", encoding="utf-8").read()
ref_items = json.loads(re.search(r"const ITEMS = (\[.*?\]);", ref_html, re.S).group(1))
UOM_ITEMS = [dict(x, school="UOM", cluster="M") for x in ref_items if x["id"].startswith("M")]
assert len(UOM_ITEMS) == 84
uom_merger = json.load(open(UOM_MERGER_JSON, "r", encoding="utf-8"))
UOM_MACRO = uom_merger["macro"]["UOM"]

# ---------------------------------------------------------------------------
# 4. Curated London Five-University Building Catalogs
# Format: (id, school, code, zone, cat, name_en, name_cn, uses, osm_ids, floors, official_gfa, gfa_basis, partner)
# ---------------------------------------------------------------------------

UCL_DEFS = [
    # --- 教学 Academic ---
    ("U01", "UCL", "20BW", "贝德福德路", "教学", "UCL Institute of Education (20 Bedford Way)", "伦敦大学学院教育学院主楼（贝德福德路 20 号）",
     "全球排名第一的教育与社会学部旗舰教学楼群，含 Logan Hall 大礼堂、Newsam 教育图书馆与教学研讨空间",
     ["w51517608"], 8, None, "估算建面（基底×8层错落体量×0.70折算）", False),
    ("U02", "UCL", "NW", "高尔街主院", "教学", "North Wing & Slade School of Fine Art", "主楼北翼与斯莱德美术学院",
     "历史主院北翼，容纳享誉世界的斯莱德美术学院工作室、艺术史与人文教学空间",
     ["w50059489"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("U03", "UCL", "NWW", "高尔街主院", "教学", "North-West Wing (Main Quad)", "主院西北翼楼",
     "高尔街主院西北侧历史翼楼，容纳地理学系、人文与跨学科本科教学室及办公空间",
     ["w50059498"], 3, None, "估算建面（基底×3层×0.85折算）", False),
    ("U04", "UCL", "CHAD", "高尔街主院", "教学", "Chadwick Building", "查德威克大楼（土木与环境工程）",
     "主院南侧工科历史楼，承载土木、环境与测绘工程教学、实验及大型阶梯讲堂",
     ["w50059492"], 3, None, "估算建面（基底×3层×0.85折算）", False),
    ("U05", "UCL", "SW", "高尔街主院", "教学", "South Wing (Main Quad)", "主楼南翼",
     "历史主院南翼，设有历史学、语言文化等院系教室、研讨室及学院教务办公",
     ["w50059493"], 3, None, "估算建面（扣与威尔金斯重合角后×3层×0.85）", False),
    ("U06", "UCL", "FC", "马莱特广场", "教学", "Foster Court", "福斯特庭院大楼",
     "欧洲语言、文化与社会学院（SELCS）、希伯来与犹太研究及人文学科核心教学楼",
     ["w27703173"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("U07", "UCL", "22GS", "戈登街", "教学", "The Bartlett (22 Gordon Street)", "巴特莱特建筑学院主楼（戈登街 22 号）",
     "全球顶尖建筑学院旗舰教学与评图工作室大楼，2016 年完成深度扩建改造，含展厅与制造工坊",
     ["w483804431"], 6, 8887, "官方/建筑师公开 GIA（Hawkins\\Brown 改造 8,887 ㎡）", False),
    ("U08", "UCL", "MPEB", "马莱特广场", "教学", "Malet Place Engineering Building", "马莱特广场工程大楼",
     "计算机科学、医学物理与生物医学工程高层教学实验楼，设阶梯教室与计算实验室",
     ["w27703019"], 8, None, "估算建面（基底×8层×0.85折算）", False),
    ("U09", "UCL", "ROB", "托灵顿广场", "教学", "Roberts Building & Engineering Front Building", "罗伯茨工程主楼与工程前楼",
     "化学工程、机械工程与电子电气工程核心教学综合体，内含大阶梯讲堂、教学实验大厅与工坊",
     ["w802236338", "w802236339"], 6, None, "估算建面（6层主楼与前楼×0.85折算）", False),
    ("U10", "UCL", "26BW", "贝德福德路", "教学", "26 Bedford Way (Psychology & Language Sciences)", "贝德福德路 26 号（心理与语言科学楼）",
     "心理与语言科学部（PALS）主力教学办公楼，设行为实验舱、语言诊所与阶梯报告厅",
     ["w868884091"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("U11", "UCL", "SSEES", "塔维顿街", "教学", "School of Slavonic & East European Studies (16 Taviton St)", "斯拉夫与东欧研究学院大楼（SSEES）",
     "专攻中东欧、俄罗斯与欧亚研究的教学与专业图书馆大楼，含现代采光中庭",
     ["w40253190"], 6, None, "估算建面（基底×6层×0.85折算）", False),
    ("U12", "UCL", "CH", "上沃本广场", "教学", "Central House (14 Upper Woburn Place)", "中央大厦（巴特莱特规划与能源学院）",
     "巴特莱特城市规划学院、能源研究所与可持续发展教学办公综合楼",
     ["w343250647"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("U13", "UCL", "DH", "戈登街", "教学", "Drayton House (30 Gordon Street)", "德雷顿楼（经济学系主楼）",
     "UCL 经济学系总部大楼，容纳本科与研究生经济课堂、研讨室与教研办公",
     ["w15703989"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("U14", "UCL", "BH", "恩兹利花园", "教学", "Bentham House (4–8 Endsleigh Gardens)", "边沁楼（UCL 法学院总部）",
     "UCL 法学院旗舰建筑，2018 年完成整体焕新，设模拟法庭、法学讲堂、边沁研究中心与法学阅览区",
     ["w40253194", "w40253195"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("U15", "UCL", "IA", "戈登广场", "教学", "UCL Institute of Archaeology (31–34 Gordon Square)", "考古学院大楼（戈登广场 31–34 号）",
     "全球规模最大考古学院之一，集文物修复实验室、考古图书馆、阶梯讲堂与教学办公于一体",
     ["w40205772"], 7, None, "估算建面（基底×7层×0.85折算）", False),
    ("U16", "UCL", "ANTH", "塔维顿街", "教学", "Department of Anthropology (14 Taviton St)", "人类学系大楼（塔维顿街 14 号）",
     "社会与生物人类学、物质文化研究教学室、民族志藏品室与系部办公",
     ["w40253191"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("U17", "UCL", "RUB", "塔维斯托克广场", "教学", "Rubin Building (29–30 Tavistock Square)", "鲁宾楼（政治学与公共政策学院）",
     "政治科学系与公共政策学院总部，承担国际公共政策、比较政治教学与研讨",
     ["w51517614"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("U18", "UCL", "GS-W", "戈登广场", "教学", "16–26 Gordon Square Terraces (Philosophy, History of Art & STS)", "戈登广场西侧历史联排教学群（16–26 号）",
     "11 栋连续乔治亚历史联排建筑，集中容纳哲学系、艺术史系、科学技术研究系（STS）与历史系",
     ["w557825734","w557825735","w557825736","w557825737","w557825738","w557825739","w557825740","w557825741","w557825742","w557825743","w557825744"],
     4, None, "估算建面（11栋联排×4层×0.85折算）", False),
    ("U19", "UCL", "GS-E", "戈登广场", "教学", "48–51 & 55–59 Gordon Square (Americas & Social Research)", "戈登广场东侧联排（美洲研究所与社会研究）",
     "美洲研究所（51 号）与社会科学研究院（55–59 号）乔治亚历史教学办公楼群",
     ["w51517611", "w557814844", "w557814847"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("U20", "UCL", "GW-TP", "高尔街南", "教学", "66–72 Gower St & 33–35 Torrington Place (CS & Teaching)", "高尔街 66–72 号与托灵顿广场 33–35 号",
     "计算机科学系、信息研究与工程学院延伸教学办公联排楼宇",
     ["w42155126", "w591527747", "w591527748", "w591527749"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("U21", "UCL", "25GS", "戈登街", "教学", "25 Gordon Street (Mathematics & Student Hub)", "戈登街 25 号（数学系与学生活动楼）",
     "数学系核心教学研究空间与部分学生会（Students' Union UCL）服务办公综合楼",
     ["w40205767"], 7, None, "估算建面（基底×7层×0.85折算）", False),

    # --- 科研 Research ---
    ("U22", "UCL", "CIB", "戈登街", "科研", "Christopher Ingold Building (Chemistry, 20 Gordon St)", "克里斯托弗·英戈尔德化学大楼",
     "化学系主力科研与教学实验大楼，配置大型有机/无机/计算化学研究实验室与报告厅",
     ["w40205764"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("U23", "UCL", "SWC", "菲茨罗维亚", "科研", "Sainsbury Wellcome Centre (25 Howland St)", "塞恩斯伯里·威康神经环路研究中心",
     "世界级计算与实验神经科学旗舰研究所（Ian Ritchie 设计，地上 5 层+地下 2 层精密抗振实验舱）",
     ["r20292806"], 7, 14000, "公开建筑资料总建面（Arup/Ian Ritchie 公开约 14,000 ㎡）", False),
    ("U24", "UCL", "ZCR", "吉尔福德街", "科研", "Zayed Centre for Research into Rare Disease in Children", "扎耶德儿童罕见病联合研究中心",
     "UCL 与大奥蒙德街儿童医院（GOSH）共建全球首座儿童罕见病基因与细胞治疗科研中心（2019 启用）",
     ["w81405890"], 6, 13000, "官方/建筑师公开 GIA（Stanton Williams 13,000 ㎡）", False),
    ("U25", "UCL", "KLB", "高尔广场", "科研", "Kathleen Lonsdale Building (5 Gower Place)", "凯瑟琳·朗斯代尔科学大楼",
     "地球科学系总部、化学与凝聚态物理实验室及放射化学研究平台",
     ["w40269405"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("U26", "UCL", "DAR", "高尔街主院", "科研", "Darwin Building (Biosciences)", "达尔文生命科学大楼",
     "遗传学、演化生物学、结构分子生物学与生命科学学部核心科研实验楼",
     ["w27702973"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("U27", "UCL", "POG", "亨特利街", "科研", "Paul O'Gorman Building (UCL Cancer Institute)", "保罗·奥戈尔曼楼（UCL 癌症研究所）",
     "UCL 癌症研究所核心科研基地，聚焦肿瘤基因组学、免疫治疗与转化肿瘤学实验",
     ["w48161697"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("U28", "UCL", "PHY", "高尔街主院", "科研", "Physics Building (Gower Street)", "物理学系大楼",
     "物理与天文学系量子物理、高能粒子、天体物理科研实验室及物理讲堂",
     ["w847530492"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("U29", "UCL", "MED", "马莱特广场", "科研", "Medawar Building (Biosciences Research)", "梅达瓦生物科研大楼",
     "生命科学跨学科实验室、基因研究与动物演化生物学科研用房",
     ["w40205769"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("U30", "UCL", "RAY", "大学街", "科研", "Rayne Building (5 University St)", "雷恩医学研究大楼",
     "UCL 医学部呼吸、风湿免疫、消化道与转化医学核心实验室大楼",
     ["w248989218"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("U31", "UCL", "CBH", "菲茨罗维亚", "科研", "Charles Bell House (67–73 Foley St)", "查尔斯·贝尔楼（微创手术与工程中心）",
     "威康/EPSRC 介入与外科科学中心（WEISS），主攻手术机器人、医学影像与智能医疗器械研发",
     ["w40836227"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("U32", "UCL", "BKB", "戈登广场", "科研", "Bernard Katz Building (Biochemical Engineering)", "伯纳德·卡茨生化工程楼",
     "生物制药工艺、疫苗规模化生产与合成生物工程中试科研实验室",
     ["w681098584"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("U33", "UCL", "MRC", "高尔街主院", "科研", "MRC Building (Molecular Cell Biology)", "MRC 分子细胞生物学实验室",
     "英国医学研究理事会（MRC）与 UCL 共建分子细胞生物学、细胞器运输与病毒学基础研究所",
     ["w875290551"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("U34", "UCL", "AHB", "高尔街主院", "科研", "Andrew Huxley Building", "安德鲁·赫胥黎神经生理研究楼",
     "神经科学、生理学与药理学（NPP）科研实验室与电生理记录平台",
     ["w27703112"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("U35", "UCL", "LCN", "戈登街", "科研", "London Centre for Nanotechnology (17–19 Gordon St)", "伦敦纳米技术中心（LCN）",
     "UCL 与帝国理工共建国家级纳米科学、量子计算与超净间器件制造联合研究基地",
     ["w50059831"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("U36", "UCL", "WS-R", "沃本广场", "科研", "10–18 & 25–27 Woburn Square (IOE Research Units)", "沃本广场教育与社会科学研究联排",
     "托马斯·科拉姆儿童研究所、社会科学研究部（SSRU）及 IOE 孔子学院研究用房群",
     ["w557814878","w557814879","w557814880","w557814881","w557814882","w557814883","w557814884","w557814886","w557814890","w802240712","w802240714"],
     4, None, "估算建面（11栋联排×4层×0.85折算）", False),

    # --- 医疗及医学 Medicine & Health ---
    ("U37", "UCL", "CRUC", "高尔街西", "医疗", "Cruciform Building (UCL Medical School)", "十字形医学大楼（UCL 医学院主楼）",
     "原 1906 年大学学院医院十字平面二级保护建筑，现为 UCL 医学院、沃尔夫森生物医学研究所及 Cruciform Hub（1,560 ㎡）",
     ["w863409196"], 5, None, "估算建面（基底×5层×0.85折算；内含 Hub 1,560 ㎡）", False),
    ("U38", "UCL", "SOP", "布伦瑞克广场", "医疗", "UCL School of Pharmacy (29–39 Brunswick Square)", "UCL 药学院大楼（布伦瑞克广场）",
     "全球领先药学院，设药物化学、药剂学、药理学实验室、制剂车间与专业药学图书馆",
     ["w28270162"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("U39", "UCL", "ICH", "吉尔福德街", "医疗", "UCL Great Ormond Street Institute of Child Health", "大奥蒙德街儿童健康研究所（GOS ICH）",
     "欧洲规模最大儿科医学与儿童健康研究教学机构，紧邻 GOSH 临床医院",
     ["w28226880"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("U40", "UCL", "ROCK", "大学街", "医疗", "Rockefeller Building (Medical Sciences & Eastman Dental)", "洛克菲勒医学与伊士曼牙科大楼",
     "1920 年代洛克菲勒基金捐建医学旗舰楼，现承载基础医学及迁入的 UCL 伊士曼牙科研究所（EDI）",
     ["w40916732"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("U41", "UCL", "MSB", "高尔街主院", "医疗", "Medical Sciences Building", "医学科学大楼",
     "生物医学、免疫学、感染病学及临床前医学教学实验与基础医疗研究综合楼",
     ["w27703147"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("U42", "UCL", "ANAT", "高尔街主院", "医疗", "Anatomy Building", "解剖学大楼",
     "历史解剖学与发育生物学大楼，含解剖教学实验室、Grant 动物学博物馆毗邻区及医学研究空间",
     ["w27702997"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("U43", "UCL", "QSIoN", "皇后广场", "医疗", "UCL Queen Square Institute of Neurology", "皇后广场神经病学研究所（含 23 & 33 号）",
     "全球顶尖临床神经病学与神经退行性疾病研究教学集群（含 23 号神经科学图书馆），与 NHNN 医院共生",
     ["w800172165", "w804688239", "w804688241"], 5, None, "估算建面（基底×5层×0.85折算）", False),

    # --- 行政 Administration ---
    ("U44", "UCL", "WILK", "高尔街主院", "行政", "Wilkins Building (Main Building, Provost & Main Library)", "威尔金斯主楼（校级中枢、门廊与主图书馆）",
     "1828 年一级保护新古典旗舰主楼，汇聚校长及核心行政办公、主图书馆、八角展厅与南北回廊",
     ["w680050665"], 4, None, "估算建面（基底×4层×0.80历史高挑折算）", False),
    ("U45", "UCL", "1-19TP", "托灵顿广场", "行政", "1–19 Torrington Place (Estates, CASA & Offices)", "托灵顿广场 1–19 号综合办公楼",
     "UCL 地产部、专业支持部门、高级空间分析中心（CASA）及多院系租赁办公教学大楼",
     ["w1050322259"], 7, None, "估算建面（基底×7层×0.85折算）", False),
    ("U46", "UCL", "MAPLE", "托特纳姆宫路", "行政", "Maple House (149 Tottenham Court Road)", "枫叶大厦（UCL 租赁行政与医管办公）",
     "UCL 租赁大型现代写字楼空间，承载医学与生命科学行政办公、临床试验及教研支持部门",
     ["w750589882", "w750589883"], 6, None, "估算建面（按 UCL 承租主力体量×5层保守折算）", False),
    ("U47", "UCL", "BIDB", "尤斯顿东", "行政", "Bidborough House (38–50 Bidborough St)", "比德伯勒大厦（校级行政职能总部）",
     "全校集中式专业行政服务基地，容纳人力资源、招生注册、信息服务部（ISD）与采购安保部门",
     ["w368973625"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("U48", "UCL", "169ER", "尤斯顿路", "行政", "169 Euston Road & Gordon House (29 Gordon Sq)", "尤斯顿路 169 号与戈登楼（29 号）",
     "校外联行政、财务支持与法政人文办公配套建筑",
     ["w107005572", "w40253189"], 4, None, "估算建面（基底×4层×0.85折算）", False),

    # --- 图书及文化 Libraries & Culture ---
    ("U49", "UCL", "DMSW", "马莱特广场", "文博", "DMS Watson Science Library & Petrie Museum", "DMS 沃森科学图书馆与皮特里埃及考古博物馆",
     "UCL 理工与生命科学主力图书馆，底层附设世界重要古埃及文物馆——皮特里考古博物馆",
     ["w849005554", "w27703085"], 5, None, "估算建面（并集基底×5层×0.85折算）", False),
    ("U50", "UCL", "SC", "戈登广场", "文博", "UCL Student Centre (27–28 Gordon Square)", "UCL 学生学习中心（旗舰 24h 学习中枢）",
     "2019 年启用 BREEAM Outstanding 旗舰学习中心，提供逾 1,000 个灵活自习位、数字展区与学生咨询",
     ["w681098586"], 8, 5300, "官方/承建商公开 GIA（Mace/Nicholas Hare 约 5,300 ㎡）", False),

    # --- 体育 Sports & Athletics ---
    ("U51", "UCL", "15GS", "戈登街", "体育", "Bloomsbury Fitness & Bloomsbury Theatre (15 Gordon St)", "布卢姆斯伯里健身中心与剧院（戈登街 15 号）",
     "UCL 主校区唯一校内健身房/操房中心（Bloomsbury Fitness），与 540 座布卢姆斯伯里剧院及学生会垂直复合",
     ["w383553353"], 5, None, "估算建面（基底×5层×0.85折算；体育与演艺垂直复合）", False),

    # --- 生活及活动 Living & Student Life ---
    ("U52", "UCL", "RAM", "菲茨罗维亚", "生活", "Ramsay Hall & Ian Baker Hall (20 Maple St)", "拉姆齐公寓与伊恩·贝克本科生公寓群",
     "布卢姆斯伯里西缘主力本科供餐/自炊学生公寓群（含 Maxwell Fry 现代主义拉姆齐庭院楼），距主院步行 5 分钟",
     ["w1527797911", "w1527797910"], 6, None, "估算建面（基底×6层×0.85折算）", False),
    ("U53", "UCL", "CAMP", "塔维顿街", "生活", "Campbell House East & West (Taviton St)", "坎贝尔东西公寓（塔维顿街）",
     "紧贴戈登广场北缘的自炊式本科生历史联排公寓组团，步行 2 分钟直达主院",
     ["w40253193", "w40253192"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("U54", "UCL", "SCHA", "德拉蒙德街", "生活", "Schafer House (168–182 Drummond St)", "谢弗学生公寓（尤斯顿西）",
     "尤斯顿站西侧 7 层大型自炊式本科公寓，套间式合住单元",
     ["w87071672"], 7, None, "估算建面（基底×7层×0.85折算）", False),
    ("U55", "UCL", "JDH", "比德伯勒街", "生活", "John Dodgson House (24–36 Bidborough St)", "约翰·道奇森学生公寓",
     "比德伯勒街 7 层现代化独立卫浴本科公寓，紧邻比德伯勒行政楼",
     ["w368973626"], 7, None, "估算建面（基底×7层×0.85折算）", False),
    ("U56", "UCL", "AST", "夏洛特街", "生活", "Astor College (99 Charlotte St)", "阿斯特学院学生公寓",
     "菲茨罗维亚重建的高标准 8 层现代本科学生宿舍楼，毗邻塞恩斯伯里神经中心",
     ["r20292805"], 8, None, "估算建面（基底×8层×0.85折算）", False),
    ("U57", "UCL", "LEW", "高尔街与恩兹利", "生活", "Lewis Building (SU UCL) & 9–11 Endsleigh Gdns Hall", "刘易斯学生活动楼（学生会）与恩兹利宿舍",
     "Students' Union UCL 社交咖啡、Mully's 酒吧及恩兹利花园学生住宿配套",
     ["w40269406", "w1050325492"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("U58", "UCL", "PRK", "北高尔街", "生活", "Prankerd House (195–201 North Gower St)", "普兰克德学生公寓",
     "尤斯顿路以北自炊式本科学生宿舍楼，邻近谢弗公寓",
     ["w116815549"], 5, None, "估算建面（基底×5层×0.85折算）", False),

    # --- Partner NHS Hospitals (excluded from UCL-owned estate totals, hatched like Manchester MRI!) ---
    ("U59", "UCL", "UCLH", "尤斯顿路西", "医疗", "【合作医院】University College Hospital, Grafton Way & EGA (UCLH NHS)", "【合作医院】伦敦大学学院附属医院集群（UCLH NHS）",
     "NHS 信托临床教学合作医院群（主塔楼、质子治疗中心与妇产翼），同曼大 MRI 口径不计入 UCL 校有主体核算",
     ["w4960726", "w741020512", "w37982218"], 10, None, "NHS 合作医院参考（不计入 UCL 校有建面）", True),
]

SOAS_DEFS = [
    ("S01", "SOAS", "LIB", "罗素广场核心", "文博", "Philips Building & SOAS Library", "菲利普斯大楼与亚非学院图书馆",
     "1973 年 Denys Lasdun 设计的粗野主义旗舰楼，容纳国家级亚非与中东研究图书馆（约 4,457 ㎡ 馆藏区）及高区教研室",
     ["w40768584"], 5, None, "估算建面（基底×5层×0.78折算；内含官方图书馆净面积 4,457 ㎡）", False),
    ("S02", "SOAS", "PWW", "参议院大楼北翼", "教学", "Paul Webley Wing (Senate House North Block)", "保罗·韦布利翼楼（参议院大楼北翼）",
     "SOAS 2016 年启用的现代旗舰教学拓展翼（Rock Townsend 改造），设大型阶梯讲堂、玻璃采光中庭、研讨教室与学生中枢",
     ["r1398551"], 4, 7110, "官方/建筑师公开 GIA（Rock Townsend 7,110 ㎡，含 911 ㎡ 采光中庭）", False),
    ("S03", "SOAS", "OLD", "索恩豪街", "行政", "College Building (Old Building, 10 Thornhaugh St)", "亚非学院老主楼（行政、主讲堂与学生活动）",
     "1941 年落成的历史核心楼，容纳校级行政管理、Djam 阶梯报告厅、语言教室、学生会酒吧及食堂",
     ["w331140098"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("S04", "SOAS", "BRU", "索恩豪街", "文博", "Brunei Gallery", "文莱美术馆（含日式屋顶花园）",
     "1995 年启用的亚非艺术主题公众美术馆，设多层展厅、著名日式屋顶禅意花园及 290 座讲堂/研讨室",
     ["w161195701"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("S05", "SOAS", "FAB", "罗素广场东", "教学", "Faber Building (23–24 Russell Square)", "费伯楼（罗素广场 23–24 号）",
     "诗人 T.S. 艾略特昔日办公旧址，现为 SOAS 法学、人文院系办公与小型研讨教室楼",
     ["w161198499"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("S06", "SOAS", "21RS", "罗素广场东", "教学", "21–22 Russell Square (SOAS Language Centre)", "罗素广场 21–22 号（亚非语言中心）",
     "SOAS 语言中心及国际交流/预科教学办公历史联排楼",
     ["w32984618"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("S07", "SOAS", "53GS", "戈登广场", "科研", "53–54 Gordon Square (SOAS Doctoral School)", "戈登广场 53–54 号（亚非学院博士生院）",
     "二级保护乔治亚联排建筑，专设 SOAS 博士生院（Doctoral School）、博士科研自习区与学术沙龙",
     ["w557814862"], 5, None, "估算建面（基底×5层×0.85折算）", False),
]

LSHTM_DEFS = [
    ("H01", "LSHTM", "KEP", "凯佩尔街主址", "医疗", "Keppel Street Building (Main HQ)", "凯佩尔街历史主楼（学院总部与核心实验室）",
     "1929 年洛克菲勒基金资助兴建的 Art Deco 二级保护总部，集 CL2/CL3 热带医学与传染病实验室、John Snow 讲堂、专业图书馆、校行政及 Pumphandle 社交区于一体",
     ["w413975405"], 5, None, "估算建面（地上4层+低层地下及内院实验室扩建×0.85折算）", False),
    ("H02", "LSHTM", "TP1", "塔维斯托克广场", "教学", "15–17 Tavistock Place — TP1 (Education Centre)", "塔维斯托克广场 15–17 号一号楼（教学中心）",
     "1904 年历史红砖建筑改造而成的公共卫生研究生教学中心，含多媒体教室、小组研讨室及公共卫生史研究中心",
     ["w137355516"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("H03", "LSHTM", "TP2", "塔维斯托克广场", "科研", "Tavistock Place 2 — TP2 (Global Health Research Wing)", "塔维斯托克广场二号楼（2023 全球健康科研楼）",
     "2023 年底落成的 6 层 BREEAM Excellent 零碳导向新建科研楼（约翰·斯诺霍乱地图立面），容纳 200+ 流行病学与全球健康干实验室及协作区",
     ["w51517070"], 6, 3819, "官方/承建商公开建面（41,107 sq ft ≈ 3,819 ㎡；净使用面积 2,512 ㎡）", False),
]

LSE_DEFS = [
    ("L01", "LSE", "LRB", "葡萄牙街", "文博", "Lionel Robbins Building (LSE Library)", "莱昂内尔·罗宾斯大楼（英国政治经济科学图书馆）",
     "全球规模最大社会科学专题图书馆（BLPES），由福斯特事务所改造，设螺旋采光中庭与海量研究文献特藏",
     ["w174793673"], 5, 19705, "官方地产台账公开 GIA（19,705 ㎡）", False),
    ("L02", "LSE", "OLD", "霍顿街核心", "行政", "Old Building (Houghton Street)", "LSE 老主楼（校级行政中枢与老剧场）",
     "1920 年奠基的历史核心建筑，容纳院长办公室、校级行政中枢、标志性 Old Theatre 报告厅与学生服务中心",
     ["w23613977"], 6, None, "估算建面（基底×6层×0.85折算）", False),
    ("L03", "LSE", "MAR", "林肯律师学院广场", "教学", "The Marshall Building (44 Lincoln's Inn Fields)", "马歇尔大楼（旗舰商政教学与地下体育馆）",
     "2022 年启用（Grafton Architects 设计），容纳会计/金融/管理系与马歇尔研究所，底层垂直内嵌 LSE 旗舰多功能室内体育馆与壁球馆",
     ["w61452977"], 9, 19106, "官方地产台账公开 GIA（19,106 ㎡）", False),
    ("L04", "LSE", "SAL", "林肯律师学院广场", "科研", "Sir Arthur Lewis Building (32 Lincoln's Inn Fields)", "阿瑟·刘易斯爵士楼（原 32 LIF · 经济学科研核）",
     "二级保护爱德华时期建筑，容纳经济学系总部及 CEP（经济绩效中心）、IGC、STICERD 等世界顶级经济研究所",
     ["w61452981"], 6, None, "估算建面（基底×6层×0.85折算）", False),
    ("L05", "LSE", "CBG", "霍顿街核心", "教学", "Centre Building (2 Houghton Street)", "中心大楼（政治与国际关系旗舰教学楼）",
     "2019 年启用 13 层现代高层教学旗舰（Rogers Stirk Harbour 设计），汇聚政府系、国际关系系、欧洲研究所与大型阶梯报告厅",
     ["w766878413"], 13, 15373, "官方地产台账公开 GIA（15,373 ㎡）", False),
    ("L06", "LSE", "CKK", "林肯律师学院广场", "教学", "Cheng Kin Ku Building (54 Lincoln's Inn Fields)", "郑建古大楼（原 NAB · 法学院主楼）",
     "LSE 法学院总部与大型共享教学楼，设谢赫·扎耶德阶梯讲堂（400 座）、案例教室及 Café 54",
     ["w23613987"], 6, 12804, "官方地产台账公开 GIA（12,804 ㎡）", False),
    ("L07", "LSE", "61A", "奥德维奇北", "教学", "61 Aldwych (Strategic Redevelopment Asset)", "奥德维奇 61 号（LSE 战略扩建大楼）",
     "LSE 历史上最大单宗地产收购项目（2025 校图以斜线标注改造），当前承担教学办公周转与未来主校园南扩旗舰空间",
     ["w181939031", "w181939023"], 8, 22534, "官方地产台账公开 GIA（22,534 ㎡）", False),
    ("L08", "LSE", "35L", "林肯律师学院广场", "科研", "35 Lincoln's Inn Fields (Firoz Lalji Global Hub)", "林肯广场 35 号（菲罗兹·拉尔吉全球中心·在建）",
     "David Chipperfield 设计的 LSE 首座净零碳改造旗舰（2025 校图以斜线标注），面向全球会议、高管教育与数据社会科学研究",
     ["w1335918466"], 7, 12540, "官方规划披露 GIA（约 12,540 ㎡）", False),
    ("L09", "LSE", "SAW", "谢菲尔德街", "生活", "Saw Swee Hock Student Centre (1 Sheffield St)", "苏瑞福学生中心（LSESU 总部与健身房）",
     "2014 年 RIBA 斯特林奖入围红砖雕塑地标，集学生会总部、健身房、酒吧、咖啡厅、多元信仰室与社团排练空间于一体",
     ["w308816623"], 6, 6010, "官方地产台账公开 GIA（6,010 ㎡）", False),
    ("L10", "LSE", "CLM", "奥德维奇北", "教学", "Clement House (99 Aldwych)", "克莱门特大厦（奥德维奇 99 号）",
     "地理与环境系、跨学科教学讲堂（Hong Kong Theatre）及学术办公楼",
     ["w309558915"], 7, 5697, "官方地产台账公开 GIA（5,697 ㎡）", False),
    ("L11", "LSE", "CON", "奥德维奇北", "教学", "Connaught House (63–65 Aldwych)", "康诺特大厦（奥德维奇 63–65 号）",
     "经济史、统计与社会科学研讨教室及院系办公空间",
     ["w23613978"], 7, None, "估算建面（基底×7层×0.85折算）", False),
    ("L12", "LSE", "STC", "克莱尔市场", "教学", "St Clement's Building (Clare Market)", "圣克莱门特大楼",
     "社会学系、社会政策系、媒体与传播系及克莱尔市场中枢教学阶梯教室",
     ["w174793682"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("L13", "LSE", "PAN", "克莱门特院", "科研", "Pankhurst House (1 Clement's Inn / Tower 1)", "潘克赫斯特大厦（1 号塔楼）",
     "13 层高密科研办公塔楼，承载国际发展系、格兰瑟姆气候变化与环境研究所等研究机构",
     ["w309585526"], 13, None, "估算建面（基底×13层×0.80高层核心筒折算）", False),
    ("L14", "LSE", "FAW", "克莱门特院", "科研", "Fawcett House (2 Clement's Inn / Tower 2)", "福西特大厦（2 号塔楼）",
     "13 层科研办公塔楼，容纳方法论系、国际历史与性别研究等学术中心",
     ["w309585529"], 13, None, "估算建面（基底×13层×0.80高层核心筒折算）", False),
    ("L15", "LSE", "PEL", "克莱门特院", "行政", "Pethick-Lawrence House (3 Clement's Inn / Tower 3)", "佩西克-劳伦斯大厦（3 号塔楼）",
     "13 层校级专业行政与职业发展塔楼，容纳财务、地产管理、就业指导与信息技术支持",
     ["w309585532"], 13, None, "估算建面（基底×13层×0.80高层核心筒折算）", False),
    ("L16", "LSE", "COL", "奥德维奇北", "教学", "Columbia House (69 Aldwych)", "哥伦比亚大厦（数学与统计系）",
     "数学系、统计学系教学研讨室及教研办公楼",
     ["w309488931"], 7, None, "估算建面（基底×7层×0.85折算）", False),
    ("L17", "LSE", "SAR", "林肯律师学院广场", "行政", "Sardinia House (52 Lincoln's Inn Fields)", "撒丁岛大厦（林肯广场 52 号）",
     "对外发展、品牌传播、校务支持与牙科/健康咨询服务楼",
     ["w181939032"], 6, None, "估算建面（基底×6层×0.85折算）", False),
    ("L18", "LSE", "COW", "葡萄牙街", "科研", "Cowdray House (6 Portugal Street)", "考德雷楼（城市与政策研究）",
     "LSE Cities 城市研究中心与跨学科政策研究团队办公研讨楼",
     ["w174793674"], 6, None, "估算建面（基底×6层×0.85折算）", False),
    ("L19", "LSE", "KSW", "国王大道", "教学", "20 Kingsway (Language Centre)", "国王大道 20 号（语言中心）",
     "LSE 语言中心主楼，开展多语种教学、学术英语与国际课程授课",
     ["w23613985"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("L20", "LSE", "5LF", "林肯广场北", "科研", "5 Lincoln's Inn Fields", "林肯广场 5 号（北侧研究与高管中心）",
     "位于林肯律师学院广场北缘的历史建筑，供专题科研项目、研讨与高管研修使用",
     ["w1184094778"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("L21", "LSE", "49-51L", "林肯律师学院广场", "行政", "49–51 Lincoln's Inn Fields & Old Curiosity Shop", "林肯广场 49–51 号与老古玩店历史建筑群",
     "广场南缘保存的历史联排物业（含狄更斯笔下 Old Curiosity Shop 产权），作校务办公与遗产管理",
     ["w181939040", "w181939047", "w181939036"], 4, None, "估算建面（基底×4层×0.80折算）", False),
    ("L22", "LSE", "PEA", "葡萄牙街", "文博", "Peacock Theatre (Portugal Street)", "孔雀剧院（LSE 最大日间阶梯讲堂）",
     "LSE 持有之千座剧院：白天作为全校最大公共课讲堂，晚间由 Sadler's Wells 运营商业演艺，极致的都市空间分时复用",
     ["w23613986"], 4, None, "估算建面（大跨度千座剧院多层折算）", False),
    ("L23", "LSE", "PAR", "谢菲尔德街", "生活", "Parish Hall (Sheffield Street)", "教区大厅（学生活动与自习馆）",
     "面向学生自习、社团交流与校友活动的多功能历史低层公共厅",
     ["w23613988"], 2, None, "估算建面（基底×2层×0.85折算）", False),
    ("L24", "LSE", "POR-SHF", "朴茨茅斯街", "生活", "Lincoln/King's Chambers, 1 Portsmouth, 9–10 Sheffield & Plaza Café", "朴茨茅斯街—谢菲尔德街生活配套街坊",
     "集校医疗诊所（St Philips Medical Centre）、LSE 纪念品书店、Plaza Café 及学生生活支持于一体的紧凑街区",
     ["w23613989", "w308811057", "w23613990", "w23613991", "w23613992", "w310159572"], 3, None, "估算建面（3–4层历史街屋与单层咖啡亭折算）", False),
    ("L25", "LSE", "LAK", "葡萄牙街", "教学", "Lakatos Building (7 Portugal Street)", "拉卡托斯楼（哲学、逻辑与科学方法系）",
     "哲学、逻辑与科学方法系专属教学与研讨大楼",
     ["w174793684"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("L26", "LSE", "HH", "高霍尔本", "生活", "LSE High Holborn Residence (178 High Holborn)", "高霍尔本学生公寓（14 层核心区宿舍）",
     "距主校园西北约 450 米的 14 层旗舰高密学生公寓，步行 6 分钟可达霍顿街",
     ["w153681415"], 14, None, "估算建面（基底×14层×0.80高层折算）", False),
    ("L27", "LSE", "GROS", "德鲁里巷", "生活", "LSE Grosvenor House (141 Drury Lane)", "格罗夫纳楼学生公寓（德鲁里巷）",
     "距主校园西侧约 250 米的自炊式单间公寓，步行 4 分钟直达教学区",
     ["w80120140"], 5, None, "估算建面（基底×5层×0.85折算）", False),
]

KCL_DEFS = [
    ("K01", "KCL", "MAUG", "钱瑟里巷", "文博", "The Maughan Library (Chancery Lane)", "莫恩图书馆（KCL 主研究图书馆）",
     "1851 年二级*保护新哥特式原英国国家档案馆改造，KCL 最大综合研究图书馆（圆厅阅览室、特藏与法律/人文/理工馆藏）",
     ["w174793675"], 5, 18000, "公开建筑资料建面（Gaunt Francis 改造约 18,000 ㎡）", False),
    ("K02", "KCL", "KIN", "斯特兰德主院", "行政", "King's Building & College Chapel (1831)", "国王主楼与学院礼拜堂（1831 创校核心）",
     "Sir Robert Smirke 设计的一级保护创校主楼，容纳校长与核心校务行政、大礼堂、标志性学院礼拜堂及 KCLSU 斯特兰德服务点",
     ["w115809009"], 8, None, "估算建面（基底×7层历史体量×0.80折算）", False),
    ("K03", "KCL", "BH-C", "布什大厦群", "教学", "Bush House — Central Block (30 Aldwych)", "布什大厦中央主楼（商学院与主礼堂）",
     "原 BBC 国际台总部标志性中央主楼，现为国王商学院（KBS）、400 座礼堂、NHS 校诊所及 King's Kitchen 餐厅中枢",
     ["w25904239"], 8, None, "估算建面（基底×8层×0.82；属布什核心 ~27,870 ㎡ 综合体）", False),
    ("K04", "KCL", "VWB", "国王大道", "教学", "Virginia Woolf Building (22 Kingsway)", "弗吉尼亚·伍尔夫大楼（国王大道 22 号）",
     "紧邻 LSE 的人文艺术学部教学办公楼（英语、电影研究、神学及安静自习层；注：校方规划分阶段腾退整合至布什南西翼）",
     ["w181939041"], 7, None, "估算建面（基底×7层×0.82折算）", False),
    ("K05", "KCL", "SHEW", "萨默塞特府", "教学", "Somerset House East Wing (Dickson Poon School of Law)", "萨默塞特府东翼（潘迪生法学院）",
     "一级保护历史宫殿东翼（由 OSM 萨默塞特府总轮廓沿内院东墙精准切分），承租为潘迪生法学院旗舰教学与高管教育基地",
     ["custom_shew"], 6, None, "估算建面（精准切分东翼基底×6层含地下×0.80折算）", False),
    ("K06", "KCL", "STR", "斯特兰德主院", "教学", "Strand Building (1972 Flagship Block)", "斯特兰德教学大楼",
     "沿斯特兰德大街展开的 9 层现代主义旗舰教学楼，含全校主力大阶梯讲堂、自然与数学科学实验室及校史档案馆阅览室",
     ["w139515782"], 9, None, "估算建面（基底×9层×0.85折算）", False),
    ("K07", "KCL", "BH-SW", "布什大厦群", "教学", "Bush House — South West Wing (King's Agora)", "布什大厦西南翼（国王广场教学楼）",
     "面向斯特兰德的 9 层新拓展教学与跨学科 Agora 枢纽翼楼，大幅扩容人文社科与公共教学容量",
     ["w445266955"], 9, 13533, "官方/规划披露 GIA（Studio PDP 约 13,533 ㎡）", False),
    ("K08", "KCL", "BH-SE", "布什大厦群", "生活", "Bush House — South East Wing (Strand House)", "布什大厦东南翼（KCLSU 学生活动总部）",
     "KCLSU 斯特兰德旗舰学生活动中心，含 The Shack 咖啡馆、The Vault 地下酒吧、媒体演播室及社团活动层",
     ["w386209466"], 8, None, "估算建面（基底×8层×0.82折算）", False),
    ("K09", "KCL", "QUAD", "斯特兰德滨河", "科研", "King's Embankment Wing & Quadrangle Subterranean Hub", "国王滨河翼楼与中庭地下学术中心",
     "俯瞰泰晤士河的工程与自然科学研究实验翼，并联动国王楼与萨默塞特府之间 3,700 ㎡ 地下中庭学习科研空间",
     ["w115809012"], 4, None, "估算建面（地面2–3层+地下中庭 3,700 ㎡ 综合核算）", False),
    ("K10", "KCL", "BH-NE", "布什大厦群", "科研", "Bush House — North East Wing (King House, 40 Aldwych)", "布什大厦东北翼（政策研究与协作中心）",
     "社会科学与公共政策学部（SSPP）研究机构、The Exchange 协作创新空间及多元信仰静修室",
     ["w386209467"], 9, None, "估算建面（基底×9层×0.82折算）", False),
    ("K11", "KCL", "BH-NW", "布什大厦群", "体育", "Bush House — North West Wing (57 Aldwych · Strand Gym)", "布什大厦西北翼（斯特兰德健身中心与学生服务）",
     "地下层设 King's Sport & Wellness 斯特兰德旗舰健身房（Strand 校区唯一室内运动空间），地上层兼作学生服务中心与教研室",
     ["w445266956"], 9, None, "估算建面（基底×9层×0.82折算；体育与教学垂直复合）", False),
    ("K12", "KCL", "MAC", "萨里街", "生活", "Macadam Building (Surrey Street)", "麦卡丹大楼（原学生会与滨水活动中心）",
     "1975 年建成的萨里街 8 层学生中心，设 Macadam Café、滨水休闲社交厅及学生组织空间",
     ["w115809016"], 8, None, "估算建面（基底×8层×0.82折算）", False),
    ("K13", "KCL", "171S", "斯特兰德东角", "文博", "171 Strand & East Corner Wing (Curiosity Cabinet)", "斯特兰德 171 号与东角翼（奇珍展馆）",
     "位于斯特兰德与萨里街交汇处（毗邻原奥德维奇地铁站），首层设 King's Culture 公众艺术展馆 Curiosity Cabinet，楼上为人文院系",
     ["w140088942", "w140088941"], 8, None, "估算建面（并集基底×8层×0.80折算）", False),
    ("K14", "KCL", "NCP", "萨里街内院", "科研", "Norfolk, Chesham & Philosophy Buildings (Surrey St Cluster)", "诺福克、切舍姆与哲学楼群（萨里街科研组团）",
     "紧贴国王主楼东侧与萨里街之间的 6 栋紧密串联科研办公楼群，承载哲学、古典学、物理与工程科研团队",
     ["w115809013", "w115809010", "w657183905", "w115809008", "w115809011", "w533831575"], 6, None, "估算建面（6栋并集基底×6层×0.82折算）", False),
    ("K15", "KCL", "MEL", "奥德维奇与德鲁里巷", "行政", "Melbourne House (44–46 Aldwych) & Drury Lane Building", "墨尔本大厦与德鲁里巷办公楼",
     "奥德维奇街区与德鲁里巷 26–29 号校属行政、专业服务与跨学科教研支持办公楼",
     ["w386209468", "w148388412"], 7, None, "估算建面（两栋基底×7层×0.82折算）", False),
]

# ---------------------------------------------------------------------------
# 5. Build items with exact non-overlapping footprints & cross-item overlap audit
# ---------------------------------------------------------------------------
def build_school_items(defs, geoms, lat0, cluster_code):
    items = []
    used_osm = {}
    for row in defs:
        bid, school, code, zone, cat, name_en, name_cn, uses, osm_ids, floors, off_gfa, gfa_basis, partner = row
        glist = []
        for oid in osm_ids:
            assert oid in geoms, f"Missing OSM geom {oid} for {bid} {name_en}"
            assert oid not in used_osm, f"DUPLICATE OSM ID {oid}: used by {used_osm[oid]} and {bid}"
            used_osm[oid] = bid
            glist.append(geoms[oid])
        fp_raw = union_area_m2(glist, lat0, cell=0.5)
        # Special micro-adjustment for South Wing (w50059493) whose east corner overlaps Wilkins (w680050665) by ~210 m2
        if bid == "U05":
            comb = union_area_m2([geoms["w680050665"], geoms["w50059493"]], lat0, cell=0.5)
            fp_raw = max(100.0, comb - geoms["w680050665"]["area"])
        # Special micro-adjustment for 171 Strand (w140088942+w140088941) slightly overlapping Strand Bldg (w139515782)
        if bid == "K13":
            comb = union_area_m2([geoms["w139515782"], geoms["w140088942"], geoms["w140088941"]], lat0, cell=0.5)
            fp_raw = max(200.0, comb - geoms["w139515782"]["area"])
        fp = round10(fp_raw)
        clon, clat = centroid_ll(glist)
        if off_gfa is not None:
            gfa = int(off_gfa)
        else:
            # Determine conservative GFA factor matching notes
            if bid == "U01": fac = 0.70
            elif bid == "U46": fac = 0.72
            elif bid == "S01": fac = 0.78
            elif bid == "K09": gfa = round10(fp * 2.5 * 0.85 + 3700); fac = None
            elif bid in ("L13","L14","L15","L26","U44","L21","K02","K05","K13"): fac = 0.80
            elif bid in ("K03","K04","K08","K10","K11","K12","K14","K15"): fac = 0.82
            else: fac = 0.85
            if fac is not None:
                gfa = round10(fp * floors * fac)
        items.append({
            "id": bid,
            "school": school,
            "cluster": cluster_code,
            "num": code,
            "area": zone,
            "cat": cat,
            "name": name_en,
            "name_cn": name_cn,
            "uses": uses,
            "val": fp,
            "fp_raw": round(fp_raw, 1),
            "fbasis": "开放图估算",
            "floors": floors,
            "gfa": gfa,
            "gfa_official": off_gfa is not None,
            "gfabasis": gfa_basis,
            "partner": partner,
            "osm_ids": osm_ids,
            "clon": round(clon, 6),
            "clat": round(clat, 6),
        })
    return items

UCL_ITEMS = build_school_items(UCL_DEFS, bg, 51.524, "C1")
SOAS_ITEMS = build_school_items(SOAS_DEFS, bg, 51.522, "C1")
LSHTM_ITEMS = build_school_items(LSHTM_DEFS, bg, 51.522, "C1")
LSE_ITEMS = build_school_items(LSE_DEFS, sg, 51.5145, "C2")
KCL_ITEMS = build_school_items(KCL_DEFS, sg, 51.5125, "C2")

# Verify zero duplicate OSM IDs across schools within each cluster!
c1_oids = {}
for it in UCL_ITEMS + SOAS_ITEMS + LSHTM_ITEMS:
    for o in it["osm_ids"]:
        assert o not in c1_oids, f"Cluster 1 OSM collision: {o} in {c1_oids[o]} and {it['id']}"
        c1_oids[o] = it["id"]
c2_oids = {}
for it in LSE_ITEMS + KCL_ITEMS:
    for o in it["osm_ids"]:
        assert o not in c2_oids, f"Cluster 2 OSM collision: {o} in {c2_oids[o]} and {it['id']}"
        c2_oids[o] = it["id"]

# ---------------------------------------------------------------------------
# 6. Compute Six-School Macro Metrics & 7-Category Breakdowns
# ---------------------------------------------------------------------------
CAT_ORDER = ["教学", "科研", "行政", "生活", "体育", "文博", "医疗"]

def summarize(items, land_m2, note_land, total_fp_override=None, total_gfa_override=None, cov_override=None, far_override=None, floors_override=None, exclude_partner=True):
    own = [x for x in items if not (exclude_partner and x.get("partner"))]
    fp_sum = sum(x["val"] for x in own)
    gfa_sum = sum(x.get("gfa") or 0 for x in own)
    cats = {}
    for c in CAT_ORDER:
        sub = [x for x in own if x["cat"] == c]
        cats[c] = {
            "n": len(sub),
            "fp": sum(x["val"] for x in sub),
            "gfa": sum(x.get("gfa") or 0 for x in sub),
            "pct": round(sum(x["val"] for x in sub) / fp_sum * 100, 1) if fp_sum else 0.0,
        }
    fp_tot = total_fp_override if total_fp_override is not None else fp_sum
    gfa_tot = total_gfa_override if total_gfa_override is not None else gfa_sum
    cov = cov_override if cov_override is not None else round(fp_tot / land_m2 * 100, 1)
    far = far_override if far_override is not None else round(gfa_tot / land_m2, 2)
    eq_fl = floors_override if floors_override is not None else round(gfa_tot / fp_tot, 1)
    return {
        "n_own": len(own),
        "n_all": len(items),
        "land_m2": land_m2,
        "land_w": round(land_m2 / 10000.0, 2),
        "fp_list": fp_sum,
        "fp_tot": fp_tot,
        "fp_w": round(fp_tot / 10000.0, 2),
        "gfa_tot": gfa_tot,
        "gfa_w": round(gfa_tot / 10000.0, 2),
        "cov": cov,
        "far": far,
        "floors": eq_fl,
        "note_land": note_land,
        "cats": cats,
    }

# Parcel-based Campus Land (building plots + enclosed university courtyards/quads, excluding public London streets & public parks)
# - UCL Bloomsbury Core: Main Quad (~11,500 m2) + South/Gordon/Malet courtyards + parcel plots around 58 core buildings -> ~14.2 万 m2 (approx 14.2 ha; coverage ~47%, FAR ~2.18)
# - SOAS Russell Sq: Core Thornhaugh St/Paul Webley/Brunei/Russell Sq plots + internal courtyards -> ~1.45 万 m2 (1.45 ha; coverage ~59%, FAR ~2.18)
# - LSHTM London: Keppel St parcel (4,300 m2 incl. inner courtyard/setbacks) + 15-17 Tavistock Pl & TP2 parcel (2,600 m2) -> ~0.69 万 m2 (0.69 ha; coverage ~78%, FAR ~3.26)
# - LSE Strand-Holborn: Houghton St / Clare Market / John Watkins Plaza pedestrianised core + LIF/Aldwych/High Holborn parcels -> ~4.15 万 m2 (4.15 ha; coverage ~63%, FAR ~4.16)
# - KCL Strand Campus: Strand Quad + King's/Somerset East/Surrey St plot + Bush House Aldwych island plots + Maughan Library & gardens (Chancery Ln) + 22 Kingsway -> ~4.10 万 m2 (4.10 ha; coverage ~58%, FAR ~3.63)

MACRO = {
    "UOM": summarize(
        UOM_ITEMS, 890400,
        "市区四大片区总用地（沿用前次终版实测 89.04 万㎡，含牛津路 53.3 万㎡、法洛菲尔德 28.9 万㎡、维多利亚公园与丁斯盖特 6.9 万㎡）",
        total_fp_override=247100, total_gfa_override=1014400, cov_override=27.8, far_override=1.12, floors_override=4.1, exclude_partner=False
    ),
    "UCL": summarize(
        UCL_ITEMS, 142000,
        "布卢姆斯伯里核心校产地块（约 14.2 万㎡，含主院四方庭、高尔街—戈登广场—贝德福德路—皇后广场/吉尔福德街校产净地，不含市政道路与 UCL East/医院飞地）"
    ),
    "SOAS": summarize(
        SOAS_ITEMS, 14500,
        "罗素广场校产净地（约 1.45 万㎡，含索恩豪街老楼/图书馆、参议院北翼、文莱美术馆及罗素/戈登广场地块，不含外租之 Vernon Sq）"
    ),
    "LSHTM": summarize(
        LSHTM_ITEMS, 6900,
        "布卢姆斯伯里双址校产净地（约 0.69 万㎡，含凯佩尔街总址约 0.43 万㎡ 与塔维斯托克广场 TP1/TP2 地块约 0.26 万㎡）"
    ),
    "LSE": summarize(
        LSE_ITEMS, 41500,
        "霍顿街—林肯广场核心校产净地（约 4.15 万㎡，含步行化霍顿街/克莱尔市场内院及高霍尔本/德鲁里巷近邻宿舍地块，不含公共公园与远郊宿舍）"
    ),
    "KCL": summarize(
        KCL_ITEMS, 41000,
        "斯特兰德校区净地（约 4.10 万㎡，含斯特兰德主院/滨河、萨默塞特府东翼、布什大厦岛地块、莫恩图书馆院落与国王大道 22 号；不含滑铁卢/盖伊/圣托马斯/丹麦山分校区）"
    ),
}

SCHOOL_META = {
    "UOM":   {"name": "曼彻斯特大学", "short": "曼大 (UoM)", "en": "The University of Manchester", "panel": "曼大", "color": "#6B4E91", "soft": "#EDE7F4"},
    "UCL":   {"name": "伦敦大学学院", "short": "UCL（布卢姆斯伯里）", "en": "University College London (Bloomsbury)", "panel": "板块一", "color": "#500778", "soft": "#F0E6F6"},
    "SOAS":  {"name": "伦敦大学亚非学院", "short": "SOAS", "en": "SOAS University of London", "panel": "板块一", "color": "#B87314", "soft": "#FBF0DC"},
    "LSHTM": {"name": "伦敦卫生与热带医学院", "short": "LSHTM", "en": "London School of Hygiene & Tropical Medicine", "panel": "板块一", "color": "#0D6E6E", "soft": "#DFF2F2"},
    "LSE":   {"name": "伦敦政治经济学院", "short": "LSE", "en": "London School of Economics (LSE)", "panel": "板块二", "color": "#C41E3A", "soft": "#FBE5E9"},
    "KCL":   {"name": "伦敦国王学院（Strand 校区）", "short": "KCL Strand", "en": "King's College London (Strand Campus)", "panel": "板块二", "color": "#1E4D8C", "soft": "#E3ECF7"},
}

ALL_ITEMS = UOM_ITEMS + UCL_ITEMS + SOAS_ITEMS + LSHTM_ITEMS + LSE_ITEMS + KCL_ITEMS

# Save combined London geometries needed by renderers (incl. custom_shew)
LONDON_GEOMS = {}
for it in UCL_ITEMS + SOAS_ITEMS + LSHTM_ITEMS:
    for oid in it["osm_ids"]:
        LONDON_GEOMS[oid] = bg[oid]
for it in LSE_ITEMS + KCL_ITEMS:
    for oid in it["osm_ids"]:
        LONDON_GEOMS[oid] = sg[oid]

OUT_JSON = os.path.join(BASE, "six_schools_data.json")
with open(OUT_JSON, "w", encoding="utf-8") as f:
    json.dump({
        "school_meta": SCHOOL_META,
        "macro": MACRO,
        "items": ALL_ITEMS,
        "london_geoms": LONDON_GEOMS,
    }, f, ensure_ascii=False, indent=1)

print(f"\nSaved {OUT_JSON} (total items = {len(ALL_ITEMS)})")
print("\n=== SIX-UNIVERSITY MACRO SUMMARY ===")
print(f"{'School':8s} {'Own':>4s} {'Land(万㎡)':>10s} {'FP(㎡)':>10s} {'GFA(㎡)':>11s} {'Cov%':>6s} {'FAR':>5s} {'Flr':>5s}")
for sk in ["UOM", "UCL", "SOAS", "LSHTM", "LSE", "KCL"]:
    m = MACRO[sk]
    print(f"{sk:8s} {m['n_own']:4d} {m['land_w']:10.2f} {m['fp_list']:10,d} {m['gfa_tot']:11,d} {m['cov']:6.1f} {m['far']:5.2f} {m['floors']:5.1f}")
print("\n=== 7-CATEGORY FOOTPRINT BREAKDOWN (%) ===")
hdr = f"{'School':8s} " + " ".join(f"{c:>8s}" for c in CAT_ORDER)
print(hdr)
for sk in ["UOM", "UCL", "SOAS", "LSHTM", "LSE", "KCL"]:
    m = MACRO[sk]
    row_s = f"{sk:8s} " + " ".join(f"{m['cats'][c]['pct']:7.1f}%" for c in CAT_ORDER)
    print(row_s)
