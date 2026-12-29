#!/usr/bin/env python3
"""Build verified, zero-overlap Three-University Campus Dataset:
- Panel 1 (曼大): The University of Manchester (UoM) — verbatim 84 items from prior final project
- Panel 2 (板块 · 波士顿查尔斯河两岸双校群):
    * Boston University (BU, Charles River Campus): 66 major core buildings/complexes
    * Massachusetts Institute of Technology (MIT, Cambridge Main Campus): 73 own core buildings + 3 affiliated Kendall research institutes (Broad, Whitehead, Draper)

All BU & MIT building footprints are computed via WGS84 ellipsoidal local-projection shoelace formula
from OpenStreetMap polygons (inner courtyards subtracted, multi-polygon items resolved via 0.5 m grid union
so zero m² is double-counted), rounded to 10 m² (annotated as '开放图估算').
"""
import json
import math
import os
import re

BASE = "/Users/zhangqiyue/Desktop/room/boston_manchester_work"
PARSED = os.path.join(BASE, "parsed")
UOM_REF_HTML = "/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与哥伦比亚大学_精修版/曼大与哥大校园平面地图对比_精修版.html"
UOM_MERGER_JSON = "/Users/zhangqiyue/Desktop/room/manchester_merger_work/three_schools_data.json"

bg = json.load(open(f"{PARSED}/boston_geoms.json"))

def wgs84_m_per_deg(lat_deg):
    a = 6378137.0
    e2 = 0.0066943799901413165
    phi = math.radians(lat_deg)
    s, c = math.sin(phi), math.cos(phi)
    denom = math.sqrt(1.0 - e2 * s * s)
    M = a * (1.0 - e2) / (denom ** 3)
    N = a / denom
    return math.radians(1.0) * N * c, math.radians(1.0) * M

def pip_xy(x, y, poly):
    inside = False
    n = len(poly)
    for i in range(n - 1):
        x1, y1 = poly[i]
        x2, y2 = poly[i + 1]
        if ((y1 > y) != (y2 > y)) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-18) + x1:
            inside = not inside
    return inside

def union_area_m2(geom_list, lat0=42.3555, cell=0.5):
    if len(geom_list) == 1:
        return geom_list[0]["area"]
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
    bboxes = []
    for out_xy, _ in polys:
        xs = [p[0] for r in out_xy for p in r]
        ys = [p[1] for r in out_xy for p in r]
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
# 1. Extract verbatim Manchester 84 items from prior final project
# ---------------------------------------------------------------------------
ref_html = open(UOM_REF_HTML, "r", encoding="utf-8").read()
ref_items = json.loads(re.search(r"const ITEMS = (\[.*?\]);", ref_html, re.S).group(1))
UOM_ITEMS = [dict(x, school="UOM", cluster="M") for x in ref_items if x["id"].startswith("M")]
assert len(UOM_ITEMS) == 84

# ---------------------------------------------------------------------------
# 2. Boston University (Charles River Campus) — 66 Core Buildings/Complexes
# Format: (id, school, code, zone, cat, name_en, name_cn, uses, osm_ids, floors, official_gfa, gfa_basis, partner)
# ---------------------------------------------------------------------------
BU_DEFS = [
    # --- 教学 Academic (25) ---
    ("B01", "BU", "CDS", "中区主轴", "教学", "Duan Family Center for Computing & Data Sciences (665 Comm Ave)", "计算与数据科学中心（积木塔）",
     "2022 年落成的 19 层地标式悬挑“积木塔”，汇聚计算机科学、数学统计、数据科学学院与 Hariri 计算研究所（全化石燃料零排放）",
     ["w277434241"], 19, 32052, "官方公开约 345,000 GSF（约 32,052 ㎡）", False),
    ("B02", "BU", "CAS", "中区主轴", "教学", "College of Arts & Sciences (705–725 Comm Ave)", "文理学院主楼（含研究生院）",
     "波士顿大学历史最悠久的核心教学主楼群（685–725 号段核心），承担人文、社科、数学与自然科学大班授课与院系办公",
     ["w1007090939"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("B03", "BU", "QST", "东区主轴", "教学", "Questrom School of Business & One Silber Way (595 Comm Ave)", "奎斯特罗姆商学院与一号西尔伯行政楼",
     "9 层商学院旗舰大楼（Hariri Building），设案例教室、商学图书馆与顶层校长/教务长行政层（1 Silber Way）",
     ["w256604722"], 9, None, "估算建面（基底×9层×0.82折算）", False),
    ("B04", "BU", "LAW", "中区主轴", "教学", "School of Law Tower & Sumner M. Redstone Building (765 Comm Ave)", "法学院 17 层主塔与雷石东教学楼",
     "由 Josep Lluís Sert 设计的 17 层现代主义法学主塔与 2014 年落成之 5 层雷石东教学裙楼（含法学图书馆与模拟法庭）",
     ["w485223500", "w485223499", "w29936567"], 10, None, "估算建面（17层塔+5层9.3万sq ft裙楼综合折算）", False),
    ("B05", "BU", "SCI", "东区理科", "教学", "Metcalf Science Center (590 Comm Ave)", "梅特卡夫科学中心",
     "物理、化学与基础理科核心教学与实验室综合大楼，位于联邦大道与布兰德福德街交口",
     ["w29638497"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("B06", "BU", "ENG", "中区工科", "教学", "College of Engineering (44 & 48 Cummington Mall)", "工程学院总部大楼（44/48 号）",
     "工程学院教学、电子与计算机工程（ECE）、机械工程及跨学科工科实验主楼群",
     ["w697017102", "w29825269"], 6, None, "估算建面（双栋高楼×6层×0.85折算）", False),
    ("B07", "BU", "COM", "东区主轴", "教学", "College of Communication (640 Comm Ave)", "传播学院主楼",
     "全美顶尖新闻、影视制作、广告与公共关系学院教学楼，内设演播室、剪辑室与放映厅",
     ["w29787983"], 3, None, "估算建面（基底×3层×0.85折算）", False),
    ("B08", "BU", "CFA", "中区西", "教学", "College of Fine Arts (855 Comm Ave)", "美术学院主楼（含 Stone 画廊）",
     "音乐、视觉艺术与戏剧学院旗舰教学楼，含音乐厅、排练室、艺术工作室及 Stone 当代艺术画廊",
     ["w29680728"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("B09", "BU", "CGS", "中区西", "教学", "College of General Studies (871 Comm Ave)", "通识教育学院大楼",
     "通识学院本科跨学科人文社科教学楼、Jacob Sleeper 大礼堂与教务办公",
     ["w29939094"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("B10", "BU", "SAR", "东区主轴", "教学", "Sargent College of Health & Rehabilitation Sciences (635 Comm Ave)", "萨金特健康与康复科学学院",
     "物理治疗、营养学、言语语言病理学与人类生理学教学实验及临床门诊大楼",
     ["w29579939"], 6, None, "估算建面（基底×6层×0.85折算）", False),
    ("B11", "BU", "WED", "东区主轴", "教学", "Wheelock College of Education & Human Development (2 Silber Way)", "惠洛克教育与人类发展学院",
     "教育学、儿童发展与人类发展研究学院教学办公大楼（毗邻奎斯特罗姆商学院）",
     ["w277435862"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("B12", "BU", "STH", "中区主轴", "教学", "School of Theology & Metropolitan College (745–755 Comm Ave)", "神学院与都会学院历史楼",
     "哥特复兴式联邦大道主轴历史建筑，承载神学院教学、神学图书馆及都会学院（MET）课程",
     ["w1007090933"], 6, None, "估算建面（基底×6层×0.82折算）", False),
    ("B13", "BU", "SSW", "中区湾州路", "教学", "School of Social Work (264–270 Bay State Rd)", "社会工作学院双楼",
     "面向查尔斯河湾州路的社会工作学院教学、临床实习培训与系部研究双楼",
     ["w29631663", "w822626746"], 4, None, "估算建面（两栋×4层×0.85折算）", False),
    ("B14", "BU", "SHA", "西区主轴", "教学", "School of Hospitality Administration (928 Comm Ave)", "酒店管理学院大楼",
     "酒店与体验管理学院教学大楼，设餐饮教学厨房、酒店管理实训室与研讨教室",
     ["w1189678822"], 3, None, "估算建面（基底×3层×0.85折算）", False),
    ("B15", "BU", "STO", "中区主轴", "教学", "Stone Science Building (675 Comm Ave)", "斯通科学大楼",
     "地球与环境科学、考古学与自然科学教学实验室大楼（毗邻 CDS 积木塔与 Tsai 演艺中心）",
     ["w1007090941"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("B16", "BU", "EPIC", "中区工科", "教学", "Engineering Product Innovation Center (750 Comm Ave)", "工程产品创新与制造中心（EPIC）",
     "面向全校工科学生的现代化 CAD/CAM、机器人、金属加工与快速原型制造教学创客中心",
     ["w29513001"], 2, None, "估算建面（基底×2层高大工坊×0.85折算）", False),
    ("B17", "BU", "BUA", "中区西", "教学", "Boston University Academy & Student Activities (1 University Rd)", "波士顿大学附属高中与学生活动楼",
     "BU 附属精英高中（9–12 年级）与大学学生活动设施，紧邻波士顿大学桥头",
     ["w29922737"], 3, None, "估算建面（基底×3层×0.85折算）", False),
    ("B18", "BU", "808", "中区西", "教学", "808 Commonwealth Avenue (BU Visual Arts & Classrooms)", "联邦大道 808 号综合教学与展厅大楼",
     "原汽车展厅改建的 5 层巨型教学楼，容纳视觉艺术工作室、画廊、多学科课堂与行政中心",
     ["r65269"], 5, None, "估算建面（基底×5层×0.82折算）", False),
    ("B19", "BU", "C110", "中区工科", "教学", "Engineering Annexes (64, 96–100 & 110 Cummington Mall)", "卡明顿工科教学与计算组团",
     "工程学院机械、系统、生物医学工程教学教室与研究生办公三栋组团",
     ["w221299025", "w221299026", "w1189269258"], 3, None, "估算建面（三栋×3层×0.85折算）", False),
    ("B20", "BU", "C36", "东区工科", "教学", "Cummington Mall 2 & 30–38 Engineering/Science Buildings", "卡明顿街 2 号及 30–38 号理工楼",
     "生物医学工程、化学与科学教学延伸实验双楼",
     ["w29680831", "w697017103"], 6, None, "估算建面（两栋×6层×0.85折算）", False),
    ("B21", "BU", "CELOP", "西区主轴", "教学", "890 Commonwealth Ave (CELOP & Academic Services)", "英语语言与国际预科中心（890 号）",
     "英语语言与文化适应项目（CELOP）及跨学科语言教学大楼",
     ["w1189678819"], 3, None, "估算建面（基底×3层×0.85折算）", False),
    ("B22", "BU", "MOR", "东区主轴", "教学", "Morse Auditorium (602 Comm Ave)", "莫尔斯大阶梯礼堂",
     "600 座历史性大型阶梯演讲厅与通识大课专用礼堂",
     ["w337210330"], 2, None, "估算建面（礼堂高空间×1.8层等效）", False),
    ("B23", "BU", "STM15", "中区工科", "教学", "15 Saint Mary's Street (Engineering & Systems)", "圣玛丽街 15 号工程与系统大楼",
     "工程学院系统工程、电气工程研究教学室及实验空间",
     ["w1235201681"], 3, None, "估算建面（基底×3层×0.85折算）", False),
    ("B24", "BU", "WIES", "东区湾州路", "教学", "Elie Wiesel Center & Bay State Humanities Row (147, 226–236 Bay State)", "维瑟尔中心与湾州路人文院系群",
     "犹太研究、历史、国际关系（Pardee School）及人文学系历史棕石教学办公楼群",
     ["w697017063", "w29680758", "r11268507", "w822626748"], 4, None, "估算建面（四栋棕石楼×4层×0.85折算）", False),
    ("B25", "BU", "910C", "西区主轴", "教学", "910 & 930–950 Commonwealth Ave Academic Annexes", "联邦大道西段延伸教学楼群",
     "容纳酒店管理延伸课堂、创意工作室与多学科教学空间的西段教学楼群",
     ["w29932285", "w300843497", "w29827118"], 2, None, "估算建面（三栋低层楼×2.3层等效）", False),

    # --- 科研 Research (5) ---
    ("B26", "BU", "CILSE", "东区科研", "科研", "Rajen Kilachand Center for Integrated Life Sciences & Engineering (610 Comm Ave)", "基拉钱德综合生命科学与工程中心",
     "2017 年落成的 9 层前沿交叉科研旗舰，聚焦合成生物学、神经科学与系统生物工程",
     ["w337489367"], 9, 15794, "官方公开约 170,000 sq ft（约 15,794 ㎡）", False),
    ("B27", "BU", "PHO", "中区科研", "科研", "Photonics Center (8 St. Mary's Street)", "光子学研究中心",
     "9 层光电子、纳米光子学、量子光学与光通信旗舰科研实验大楼",
     ["w29581513"], 9, 21832, "官方公开约 235,000 sq ft（约 21,832 ㎡）", False),
    ("B28", "BU", "LSE", "东区科研", "科研", "Life Science & Engineering Building (24 Cummington Mall)", "生命科学与工程科研大楼",
     "10 层生物化学、分子生物学、脑科学与生物工程高通量科研实验楼",
     ["w697017104"], 10, None, "估算建面（基底×10层×0.82折算）", False),
    ("B29", "BU", "PRB", "东区科研", "科研", "Physics & Biology Research Building (3–5 Cummington Mall)", "物理与生物研究大楼（PRB）",
     "高能物理、凝聚态物理及分子生物学核心科研实验室综合楼",
     ["w29630569"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("B30", "BU", "C111", "中区科研", "科研", "111 Cummington Mall (IT, Robotics & Computational Research)", "卡明顿 111 号信息与计算科研楼",
     "大学信息计算服务、数据中心与跨学科计算研究综合楼",
     ["w29680807"], 3, None, "估算建面（基底×3层×0.85折算）", False),

    # --- 行政 Administration & Support (11) ---
    ("B31", "BU", "USC", "中区西", "行政", "881 Commonwealth Ave (Registrar, Financial Aid & Student Health)", "大学综合服务中心（881 号）",
     "教务注册处、财务资助、财务总监及学生健康服务（SHS）一站式核心行政大楼",
     ["w29822911"], 6, None, "估算建面（基底×6层×0.85折算）", False),
    ("B32", "BU", "LEV", "中区湾州路", "行政", "Alan & Sherry Leventhal Center & 121–125 Bay State (Admissions)", "莱文索尔本科招生与访客中心",
     "本科招生接待、校园导览出发中心及历史棕石招生办公组团",
     ["w822625894", "r9685869", "r9685870"], 3, None, "估算建面（三栋×3层×0.85折算）", False),
    ("B33", "BU", "HOUS", "西区主轴", "行政", "25 Buick Street (BU Housing, Dining & Auxiliary Services)", "别克街 25 号后勤与住宿管理中心",
     "大学宿舍管理部、餐饮后勤运营与校产服务总部大楼",
     ["w29888004"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("B34", "BU", "BUPD", "西区", "行政", "Boston University Police Station (32 Harry Agganis Way)", "波士顿大学警察局总部",
     "校园警察局（BUPD）、全天候安防指挥中心与应急调度大楼",
     ["w212129920"], 3, None, "估算建面（基底×3层×0.85折算）", False),
    ("B35", "BU", "FAC", "西区北", "行政", "120 Ashford Street & 300 Babcock Street (Facilities & Operations)", "校园设施运维与仓储后勤双楼",
     "校园工程设施维护（FMS）、校车调度与物资仓储大型后勤基地",
     ["w29940991", "w29887815"], 2, None, "估算建面（两栋工业仓储×2层×0.82折算）", False),
    ("B36", "BU", "LANG", "西区北", "行政", "Langsam Parking Garage (142 Gardner St)", "兰萨姆校园立体停车枢纽",
     "西校区大型多层校园停车综合体，服务 Agganis 体育馆与西区教职工通勤",
     ["w1026274040"], 4, None, "估算建面（4层立体停车楼×0.85折算）", False),
    ("B37", "BU", "888C", "中区西", "行政", "888 & 830–846 Commonwealth Ave (University Offices)", "联邦大道 888 与 830 号行政办公群",
     "人力资源、校友筹款及校级综合行政办公双栋大楼",
     ["w1189678820", "w1189678829"], 3, None, "估算建面（两栋×3层×0.85折算）", False),
    ("B38", "BU", "971C", "西区主轴", "行政", "971–985 & 1010 Commonwealth Ave (Admin & Global Programs)", "联邦大道西段校务与国际事务办公群",
     "国际项目、科研管理与后勤行政延伸办公三栋楼宇",
     ["w408045354", "w29930124", "w29591283"], 3, None, "估算建面（三栋×3层×0.85折算）", False),
    ("B39", "BU", "565C", "东区主轴", "行政", "565 Commonwealth Ave & 677 Beacon St (Admin & IT)", "东区行政与信息服务楼群",
     "肯莫尔广场邻近校务行政办公与大学支持服务双楼",
     ["w316156068", "w300854780"], 3, None, "估算建面（两栋×3层×0.85折算）", False),
    ("B40", "BU", "CHILD", "南校区", "行政", "BU Children's Center & 141 Carlton St", "波士顿大学托育中心与幼教楼",
     "面向教职工与研究生家庭的早期儿童保育与学前教育双楼",
     ["w29793571", "w29635363"], 2, None, "估算建面（两栋×2层×0.85折算）", False),
    ("B41", "BU", "704C", "中区主轴", "行政", "704 & 718 Commonwealth Ave (Academic & Student Support)", "联邦大道 704/718 号教务支持楼",
     "教务支持、院系行政办公与底层校园服务商业双楼",
     ["w1189253166", "w1189253161"], 5, None, "估算建面（两栋×5层×0.85折算）", False),

    # --- 生活及活动 Living & Student Life (16) ---
    ("B42", "BU", "GSU", "中区主轴", "生活", "George Sherman Union (775 Comm Ave)", "乔治·谢尔曼学生活动中心（GSU）",
     "BU 旗舰学生活动中心，含 Metcalf 大宴会厅、中央美食广场、学生社团办公、BU Central 与礼堂",
     ["w130209090"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("B43", "BU", "WARR", "中区主轴", "生活", "Warren Towers (700 Comm Ave)", "沃伦三塔本科新生宿舍",
     "全美第二大非军事本科单体宿舍楼（三座 18 层高塔+4 层食堂裙房，逾 1,800 新生床位）",
     ["r20512578"], 11, 35322, "波士顿规划局档案公开约 380,200 GSF（约 35,322 ㎡）", False),
    ("B44", "BU", "STV2", "西区学生村", "生活", "Student Village II (33 Harry Agganis Way / StuVi2)", "第二学生村 26 层标志公寓塔（StuVi2）",
     "26 层高耸现代高年级公寓塔楼（960 床位），含顶层全景观查尔斯河自习室",
     ["w155291470"], 24, None, "估算建面（26层高塔+低层裙房等效 24 层×0.76折算）", False),
    ("B45", "BU", "STV1", "西区学生村", "生活", "Student Village I (10 Buick Street / StuVi1)", "第一学生村 18 层公寓塔（StuVi1）",
     "18 层现代化套间式高年级学生公寓楼（817 床位），毗邻 FitRec 与 Agganis 体育馆",
     ["w29927783"], 18, None, "估算建面（基底×18层×0.76折算）", False),
    ("B46", "BU", "WEST", "西区宿舍", "生活", "West Campus Residences (Claflin, Sleeper & Rich Halls)", "西校区三栋 12 层新生宿舍群",
     "Claflin、Sleeper、Rich 三座 12 层本科宿舍楼及 West Campus Dining 主餐厅（逾 1,800 床位）",
     ["w29889456", "w813732836", "w29680668", "w813732837"], 10, None, "估算建面（三座12层高楼+餐厅裙房等效10层×0.80折算）", False),
    ("B47", "BU", "YAWK", "东区湾州路", "生活", "Yawkey Center for Student Services (100 Bay State Rd)", "约基学生服务中心（含 Marciano 餐厅）",
     "6 层旗舰学生综合体：一二层为全校最受欢迎的 Marciano Commons 餐厅，高层为职业发展与学业辅导中心",
     ["w316156069"], 6, None, "估算建面（基底×6层×0.85折算）", False),
    ("B48", "BU", "MYLE", "东区肯莫尔", "生活", "Myles Standish Hall (610 Beacon St)", "迈尔斯·斯坦迪什历史公寓大楼",
     "1926 年历史大酒店改建并深度焕新的 9 层 730 床套间式本科学生宿舍楼",
     ["w29557600"], 9, None, "估算建面（基底×9层×0.82折算）", False),
    ("B49", "BU", "TOWR", "东区湾州路", "生活", "The Towers (140 Bay State Rd)", "湾州路双塔学生宿舍",
     "9 层双翼本科学生宿舍楼，面朝查尔斯河并紧邻奎斯特罗姆商学院",
     ["w242272535"], 9, None, "估算建面（基底×9层×0.82折算）", False),
    ("B50", "BU", "HOJO", "东区主轴", "生活", "575 Commonwealth Avenue (HoJo Dormitory)", "联邦大道 575 号学生宿舍",
     "8 层高年级与低年级套间宿舍楼（原 Howard Johnson 酒店改建），毗邻肯莫尔广场",
     ["w316156067"], 8, None, "估算建面（基底×8层×0.85折算）", False),
    ("B51", "BU", "KILA", "东区湾州路", "生活", "Kilachand Hall & Honors College House (91 & 117 Bay State Rd)", "基拉钱德荣誉学院宿舍楼",
     "9 层历史砖石荣誉学院专属住宿社区与 117 号荣誉学院棕石联排",
     ["w29863053", "r9685867"], 8, None, "估算建面（9层主楼+棕石联排等效 8 层×0.82折算）", False),
    ("B52", "BU", "1019", "西区主轴", "生活", "1019 Commonwealth Avenue Residence", "联邦大道 1019 号本科宿舍楼",
     "西校区 6 层套间式本科学生宿舍大楼",
     ["w300840086"], 6, None, "估算建面（基底×6层×0.85折算）", False),
    ("B53", "BU", "SOCA", "南校区", "生活", "South Campus Residences (Buswell, Mountfort, Park Dr & St. Mary's)", "南校区成片棕石学生公寓社区",
     "沿 Buswell St、Mountfort St、Park Dr 与 St. Mary's St 分布的 16 栋 BU 南校区本科公寓楼群",
     ["w1189270380","w29680834","r65258","w1189420784","w1189270381","w29786702","r9685953","w29787697","w29637393","w1189420782","r9685899","w29904193","w29588011","w1189420778","r9685965","w1189420781"],
     4, None, "估算建面（16栋棕石公寓×4层×0.85折算）", False),
    ("B54", "BU", "BSR", "中/东湾州路", "生活", "Bay State Road Residences & Hillel / Alumni Castle", "湾州路历史棕石宿舍、校友古堡与希勒尔中心",
     "沿查尔斯河滨湾州路分布的标志性校友古堡（225 号）、希勒尔文化中心及多栋特色棕石学生宿舍",
     ["w29887049","w495570628","r9685985","r9685873","r9685872","r9685874","r9685995","w1189253160","w1189253159"],
     4, None, "估算建面（9栋棕石与文化活动楼×4层×0.82折算）", False),
    ("B55", "BU", "BOOK", "东区肯莫尔", "生活", "Barnes & Noble at Boston University (660 Beacon St)", "波士顿大学旗舰书店（肯莫尔广场）",
     "肯莫尔广场 6 层校园官方旗舰书店、校名文创中心与咖啡阅读空间",
     ["w29559484"], 5, None, "估算建面（基底×5层×0.85折算）", False),

    # --- 体育 Sports & Athletics (6) ---
    ("B56", "BU", "AGG", "西区体育", "体育", "Agganis Arena (925 Comm Ave)", "阿加尼斯多功能体育竞技馆",
     "6,200–7,200 座冰球主场（BU Terriers 冰球名门）、篮球赛场、演唱会与毕业典礼旗舰场馆",
     ["w102384832"], 4, 26570, "官方公开约 286,000 GSF（约 26,570 ㎡）", False),
    ("B57", "BU", "FIT", "西区体育", "体育", "Fitness & Recreation Center (FitRec, 915 Comm Ave)", "旗舰健身与体育康乐中心（FitRec）",
     "全美高校标杆级学生体育馆，含竞赛与休闲双泳池、攀岩墙、空中跑道、7 块篮球场与健身房",
     ["w102385045"], 4, 25084, "官方公开约 270,000 sq ft（约 25,084 ㎡）", False),
    ("B58", "BU", "TTC", "西区体育", "体育", "Track & Tennis Center (100 Ashford St)", "室内田径与网球中心",
     "世界级 200 米液压倾斜室内田径赛道（屡破全美与世界室内纪录）及室内网球综合馆",
     ["w29930171"], 2, None, "估算建面（大跨室内田径馆×1.5层等效）", False),
    ("B59", "BU", "CASE", "西区体育", "体育", "Case Physical Education Center & Walter Brown Arena (285 Babcock St)", "凯斯体育中心与沃尔特·布朗冰球馆",
     "BU 男子/女子冰球与篮球训练竞技场馆（含 Walter Brown Arena 与体育系总部）",
     ["w29904697"], 3, None, "估算建面（大跨体育场馆×2.2层等效）", False),
    ("B60", "BU", "NICK", "西区体育", "体育", "Nickerson Field Grandstand (285 Babcock St)", "尼克森体育场主看台（不含草坪）",
     "历史性 9,800 座户外综合体育场（原波士顿勇士棒球场遗址）南看台建筑（不含露天人工草坪）",
     ["w29680684"], 2, None, "估算建面（体育场看台结构×1.5层等效）", False),
    ("B61", "BU", "BOAT", "查尔斯河岸", "体育", "DeWolfe Boathouse (Cambridge Bank) & BU Sailing Pavilion", "德沃尔夫赛艇馆与查尔斯河帆船亭",
     "BU 著名赛艇队基地（位于查尔斯河北岸纪念大道 619 号，紧邻 MIT 西端）及南岸帆船亭",
     ["w263551761", "w29786804"], 2, None, "估算建面（北岸3层赛艇馆+南岸单层帆船亭）", False),

    # --- 图书及文化 Libraries & Culture (4) ---
    ("B62", "BU", "MUG", "中区主轴", "文博", "Mugar Memorial Library & Gotlieb Archival Center (771 Comm Ave)", "穆加尔中央纪念图书馆",
     "BU 查尔斯河主校区中央总图书馆及 Howard Gotlieb 现代名人手稿档案研究中心（含马丁·路德·金手稿馆藏）",
     ["w130209089"], 6, 20439, "官方公开 GFA 约 220,000 sq ft（约 20,439 ㎡）", False),
    ("B63", "BU", "BOOT", "中区西", "文博", "Joan & Edgar Booth Theatre (820 Comm Ave)", "布斯现代演艺剧场",
     "2018 年落成的当代黑匣子灵活剧场与戏剧学院舞美制作综合楼",
     ["w825285416"], 3, None, "估算建面（剧场与制作工坊×2.5层等效）", False),
    ("B64", "BU", "TSAI", "中区主轴", "文博", "Tsai Performance Center (685 Comm Ave)", "蔡氏表演艺术中心",
     "685 座校园核心音乐会、学术演讲与高规格演艺厅（嵌入文理学院东翼）",
     ["w1007090940"], 4, None, "估算建面（演艺厅及上层文理教学空间×4层×0.85）", False),
    ("B65", "BU", "MARSH", "中区主轴", "文博", "Marsh Chapel (735 Comm Ave)", "马什哥特纪念礼拜堂",
     "查尔斯河主校区核心哥特式地标礼拜堂（马丁·路德·金博士求学布道处）与 Marsh Plaza 精神轴心",
     ["w1007090937"], 2, None, "估算建面（高大教堂空间×1.5层等效）", False),
]

# ---------------------------------------------------------------------------
# 3. Massachusetts Institute of Technology (Cambridge Main Campus)
# 73 own major campus buildings + 3 affiliated Kendall research institutes (partner=True)
# ---------------------------------------------------------------------------
MIT_DEFS = [
    # --- 教学 Academic (23) ---
    ("T01", "MIT", "1-10", "主楼群/无限长廊", "教学", "Maclaurin & Main Group Core (Buildings 1, 2, 3, 4, 5, 7, 8, 10)", "主楼群（大圆顶 10 号楼与 1–8 号无限长廊核心）",
     "Bosworth 1916 年设计的新古典标志建筑群，串联 251 米“无限长廊”、大圆顶 Barker 工程馆、建规学院、机械/数学/物理系及校长室",
     ["w32517447","w32517707","w32517406","w32517654","w32517556","w32517230","w435078056","w32517839","w32517642"],
     5, None, "估算建面（9栋互联主楼零重叠并集×5层×0.85折算）", False),
    ("T02", "MIT", "6/6C", "主楼群东", "教学", "Eastman Laboratories (Buildings 6 & 6C)", "伊士曼物理与化学实验教学楼（6/6C 号）",
     "主楼群东翼，承载物理、化学与材料科学本科/研究生教学及基础实验室",
     ["w32517817", "w32524914"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("T03", "MIT", "9/11", "麻省大道中", "教学", "Samuel Tak Lee (9) & Homberg (11) Buildings", "9 号建规与 11 号学生事务教学楼",
     "城市研究与规划系、房地产中心、学生服务中心及麻省大道临街核心教学办公双楼",
     ["w32499809", "w32517290"], 5, None, "估算建面（两栋×5层×0.85折算）", False),
    ("T04", "MIT", "13", "中区主楼北", "教学", "Vannevar Bush Building (Building 13)", "布什材料科学教学楼（13 号）",
     "材料科学与工程系（DMSE）与材料研究中心核心教学实验楼",
     ["w32517105"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("T05", "MIT", "16/56", "中区东", "教学", "Dorrance (16) & Whitaker (56) Biological Engineering Complex", "多兰斯与惠特克生物工程大楼（16/56 号）",
     "生物工程系（BE）与环境健康科学教学实验双子塔综合体",
     ["w32526070", "w32526121"], 8, 23226, "官方改造资料公开 16–56 综合体约 250,000 sq ft（约 23,226 ㎡）", False),
    ("T06", "MIT", "18", "中区东", "教学", "Camille Edouard Dreyfus Building (Building 18)", "德雷福斯化学主楼（18 号，贝聿铭设计）",
     "化学系核心教学实验大楼，由贝聿铭（I.M. Pei）设计，设现代合成化学实验室与讲堂",
     ["w24493980"], 6, 12263, "官方改造公开约 132,000 sq ft（约 12,263 ㎡）", False),
    ("T07", "MIT", "24", "中区北", "教学", "Building 24 (Nuclear Science & Engineering)", "24 号核科学与工程主楼",
     "核科学与工程系（NSE）总部及中区核心教学研讨楼",
     ["w29127459"], 6, None, "估算建面（基底×6层×0.85折算）", False),
    ("T08", "MIT", "26", "中区北", "教学", "Karl Taylor Compton Laboratories (Building 26)", "康普顿物理讲堂与实验楼（26 号）",
     "含著名 26-100 大型物理演示阶梯讲堂及核科学实验室",
     ["w32525936"], 6, None, "估算建面（基底×6层×0.85折算）", False),
    ("T09", "MIT", "31/33/35", "中区西北", "教学", "Aero/Astro & Sloan Automotive Complex (Bldgs 17, 31, 33, 35)", "航空航天与斯隆动力工程楼群（17/31/33/35 号）",
     "航空航天工程系（AeroAstro）古根海姆楼、莱特兄弟风洞（17 号）与斯隆推进/制造教学实验室",
     ["w32525033", "w32526782", "w32526807", "w1249521123"], 4, None, "估算建面（四栋互联工科楼×4层×0.82折算）", False),
    ("T10", "MIT", "34/36/38", "中区瓦萨街", "教学", "EECS Fairchild & EG&G Complex (Buildings 34, 36, 38, 39)", "电子工程与计算机科学教学群（34/36/38/39 号）",
     "EECS 系部总部、电子学研究实验室（RLE）、微系统技术实验室与 34-101 大阶梯讲堂",
     ["w32525583", "w29127425", "w32525380", "w32525350"], 7, None, "估算建面（四栋互联高层×7层×0.85折算）", False),
    ("T11", "MIT", "45", "瓦萨街北", "教学", "Stephen A. Schwarzman College of Computing (Building 45)", "苏世民计算学院旗舰大楼（45 号，2024 落成）",
     "2024 年启用的 8 层全校跨学科人工智能与计算学院总部，设共享课堂、算力协作区与报告厅",
     ["w1089241940"], 8, 16537, "官方公开约 178,000 sq ft（约 16,537 ㎡）", False),
    ("T12", "MIT", "54/55", "东中区", "教学", "Cecil & Ida Green Building (54) & Moghadam Bldg (55)", "格林地球与行星科学主塔（54/55 号，贝聿铭设计）",
     "21 层校园最高地标塔楼（贝聿铭设计）及新建 55 号气候与环境科学扩建翼，容纳 EAPS 系",
     ["w24493983", "w1322990414"], 18, 13239, "官方公开约 130,500 + 12,000 sq ft 扩建（约 13,239 ㎡）", False),
    ("T13", "MIT", "66", "东中区", "教学", "Ralph Landau Building (Building 66)", "兰道化学工程大楼（66 号，贝聿铭设计）",
     "化学工程系总部，贝聿铭设计的标志性 30–60–90 度三角形现代建筑",
     ["w24808162"], 6, None, "估算建面（基底×6层×0.85折算）", False),
    ("T14", "MIT", "68", "东中区", "教学", "David H. Koch Biology Building (Building 68)", "科赫生物学主楼（68 号）",
     "生物学系核心教学与科研总部，内设现代生物实验室与学术讲堂",
     ["w1011548273"], 7, 23226, "官方档案公开约 250,000 sq ft（约 23,226 ㎡）", False),
    ("T15", "MIT", "E51", "东区肯德尔", "教学", "Tang Center for Management Education (Building E51)", "唐氏管理教育中心（E51 号）",
     "斯隆管理学院教学大楼、Wong 大阶梯礼堂、科技与社会（STS）及历史学系",
     ["w24494135"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("T16", "MIT", "E52", "东区肯德尔", "教学", "Morris & Sophie Chang Building (Building E52)", "张忠谋夫妇楼（原斯隆老楼，经济系总部）",
     "经济学系总部、斯隆管理学院高管教育、校教职工俱乐部与河景阶梯教室",
     ["w24494137"], 7, None, "估算建面（基底×7层×0.85折算）", False),
    ("T17", "MIT", "E53", "东区肯德尔", "教学", "Grover M. Hermann Building (Building E53)", "赫尔曼政治科学大楼（E53 号）",
     "政治科学系、人类学系与杜威管理及社科图书馆（Dewey Library）",
     ["w24494142"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("T18", "MIT", "E62", "东区肯德尔", "教学", "MIT Sloan School of Management (Building E62)", "斯隆管理学院旗舰大楼（E62 号）",
     "斯隆商学院主力教学大楼，设现代案例圆厅、学术研讨区与底层 100 Main 美食广场",
     ["w1047765109"], 7, 19695, "官方公开约 212,000 sq ft（约 19,695 ㎡）", False),
    ("T19", "MIT", "E66", "东区肯德尔", "教学", "Sloan Executive Education (Building E66 / 1 Memorial Dr)", "斯隆高管教育大楼（E66 号）",
     "纪念大道 1 号高层楼宇内之斯隆商学院高管教育中心与东门户办公空间",
     ["w29947373"], 8, None, "估算建面（校方占用约8层×0.80折算）", False),
    ("T20", "MIT", "W18", "西区艺文", "教学", "Edward & Joyce Linde Music Building (Building W18)", "林德音乐学院新楼（W18 号，2024 落成）",
     "2024 年落成的音乐与戏剧艺术系旗舰建筑，含高性能音乐厅、排练室与数字音频录音棚",
     ["w1299334790"], 2, 3252, "官方公开约 35,000 sq ft（约 3,252 ㎡）", False),
    ("T21", "MIT", "W41", "西区瓦萨街", "教学", "Metropolitan Warehouse (Building W41 — SA+P & Design)", "大都会设计工坊大楼（W41 号）",
     "1895 年历史砖石仓库整体转型之建筑与规划学院（SA+P）与晨兴设计学院（Morningside Design）旗舰创客工坊",
     ["w29803955"], 5, 18395, "官方改造公开约 198,000 GSF（约 18,395 ㎡）", False),
    ("T22", "MIT", "E25", "东区医学工程", "教学", "Whitaker College (Building E25 — Harvard-MIT HST)", "惠特克健康科学与技术学院（E25 号）",
     "哈佛—麻省理工联合健康科学与技术项目（HST）及医学工程与科学研究所（IMES）",
     ["w177921759"], 6, None, "估算建面（基底×6层×0.85折算）", False),
    ("T23", "MIT", "W97", "西端瓦萨街", "教学", "Building W97 (Theater Arts & Performance Complex)", "W97 戏剧艺术表演教学楼",
     "戏剧艺术系专业黑匣子剧场、舞台美术排练厅与演艺教学中心",
     ["w330071069"], 2, None, "估算建面（基底×2层高大空间×0.85折算）", False),

    # --- 科研 Research (18 own + 3 partner) ---
    ("T24", "MIT", "32", "中区北/瓦萨街", "科研", "Ray & Maria Stata Center (Building 32)", "斯塔塔计算机与人工智能中心（32 号，盖里设计）",
     "Frank Gehry 设计的解构主义地标，汇聚 CSAIL（计算机与 AI 实验室）、LIDS 及语言学与哲学系",
     ["w27078002"], 7, 39948, "官方公开地上学术区约 430,000 sq ft（含地下车库共 720,000 sq ft）", False),
    ("T25", "MIT", "12", "中区核心", "科研", "Lisa T. Su Building / MIT.nano (Building 12)", "苏姿丰纳米科研大楼（MIT.nano，12 号）",
     "校园心脏地带 21.6 万平方英尺全开放式超净纳米制造、低温成像与表征科研中枢",
     ["w863570911"], 5, 20067, "官方公开约 216,000 GSF（约 20,067 ㎡）", False),
    ("T26", "MIT", "46", "瓦萨街北", "科研", "Brain & Cognitive Sciences Complex (Building 46)", "脑与认知科学超级科研中心（46 号）",
     "全球规模最大神经科学单体建筑之一，汇聚脑认知系、麦戈文脑研究所与皮考尔学习记忆研究所",
     ["r17804937"], 6, 38183, "官方公开约 411,000 GSF（约 38,183 ㎡）", False),
    ("T27", "MIT", "76", "东区主街", "科研", "Koch Institute for Integrative Cancer Research (Building 76)", "科赫综合癌症研究所（76 号）",
     "将生物学家与工程师深度混编于同一实验层的世界级癌症跨学科科研旗舰大楼",
     ["w46846324"], 8, 33910, "官方公开约 365,000 GSF（约 33,910 ㎡）", False),
    ("T28", "MIT", "E14/E15", "东区埃姆斯街", "科研", "MIT Media Lab & Wiesner Building (Buildings E14 & E15)", "麻省理工媒体实验室与威斯纳艺术楼（E14/E15 号）",
     "享誉全球的跨界创意科技实验室（槇文彦设计 E14 + 贝聿铭设计 E15，含 List 视觉艺术中心与 Bartos 剧场）",
     ["w177921761", "w177921762"], 6, None, "估算建面（E14 公开 163,000 sq ft + E15 综合估算）", False),
    ("T29", "MIT", "37", "中区北", "科研", "Ronald E. McNair Building (Building 37 — Kavli Astrophysics)", "麦克奈尔天体物理与空间科学楼（37 号）",
     "卡弗里天体物理与空间研究所（MKI）及航空航天推进科研实验主楼",
     ["w32525279"], 6, None, "估算建面（基底×6层×0.85折算）", False),
    ("T30", "MIT", "48", "瓦萨街北", "科研", "Ralph M. Parsons Laboratory (Building 48)", "帕森斯水资源与环境科研楼（48 号）",
     "土木与环境工程系水动力学、气候与生态科研实验中心",
     ["w29803755"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("T31", "MIT", "NW14", "西北科研区", "科研", "Francis Bitter Magnet Laboratory (Building NW14)", "比特强磁场国家科研实验室（NW14 号）",
     "强磁场核磁共振、超导磁体与凝聚态物理前沿大型实验中心",
     ["w132600543"], 5, None, "估算建面（基底×5层×0.82折算）", False),
    ("T32", "MIT", "NW16-21", "西北科研区", "科研", "Plasma Science & Fusion Center (NW16, NW17, NW21)", "等离子体科学与核聚变中心群（NW16/17/21）",
     "全美领先的磁约束可控核聚变、托卡马克与高能等离子体科研大型实验厂房群",
     ["w29557595", "w132600544", "w29566343"], 3, None, "估算建面（三栋大型核聚变实验厂房×2.5层等效）", False),
    ("T33", "MIT", "NW12", "西北科研区", "科研", "MIT Nuclear Reactor Laboratory (Building NW12)", "麻省理工研究型核反应堆实验室（NW12 号）",
     "6 兆瓦校内研究型核反应堆（MITR-II），支撑中子散射、核材料与医学同位素科研",
     ["w132600541"], 2, None, "估算建面（特种核实验屏蔽厂房×1.8层等效）", False),
    ("T34", "MIT", "N20", "北区主街", "科研", "Ragon Institute of Mass General, MIT & Harvard (600 Main St)", "拉贡免疫与传染病研究所（N20 号，2024 新址）",
     "2024 年落成的麻总医院—MIT—哈佛联合免疫学与疫苗前沿科研旗舰总部",
     ["w1317036718"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("T35", "MIT", "NE45-49", "科技广场", "科研", "Technology Square MIT Research & Digital Learning (NE45–NE49)", "科技广场 MIT 科研与数字教育群（NE45/47/48/49）",
     "士兵纳米技术研究所（ISN）、开放课件（OCW）、MITx 及科研管理办公四栋高层楼群",
     ["w29842810", "w29609886", "w29650626", "w29740162"], 8, None, "估算建面（科技广场四栋校用楼层等效约 6 层×0.65折算）", False),
    ("T36", "MIT", "E17-19", "东区埃姆斯街", "科研", "Ford & Mudd Buildings (E17, E18, E19 — Energy & IDSS)", "福特与马德综合教研楼群（E17/E18/E19）",
     "MIT 能源计划（MITEI）、数据系统与社会所（IDSS）、J-PAL 贫困行动实验室及国际学生处",
     ["w220082897", "w220076812", "w220076879"], 6, None, "估算建面（三栋×6层×0.85折算）", False),
    ("T37", "MIT", "E40", "东区肯德尔", "科研", "Dwight S. Muckley Building (Building E40 — Entrepreneurship & CIS)", "马可利楼（创业中心与国际研究，E40 号）",
     "Martin Trust MIT 创业中心、国际研究中心（CIS）、运筹研究中心与交通物流中心",
     ["w29618861"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("T38", "MIT", "N51/52", "北区麻省大道", "科研", "MIT D-Lab & Research Annexes (N51, N52, N57)", "D-Lab 发展实验室与麻省大道北科研楼群",
     "草根创新发展实验室（D-Lab）、环境健康安全与跨学科科研空间",
     ["w132600539", "r16848651", "w29870503"], 4, None, "估算建面（三栋×4层×0.85折算）", False),
    ("T39", "MIT", "N9/10", "西北科研区", "科研", "High Voltage & Superconducting Labs (N9, N10, 41)", "高压电与超导测试科研楼群（N9/N10/41）",
     "超导磁体测试、高电压工程与电子材料专门实验设施群",
     ["w29739496", "w29650658", "w29569108"], 2, None, "估算建面（三栋实验厂房×2.2层等效）", False),
    ("T40", "MIT", "NW13-20", "西北科研区", "科研", "Albany Street Research Labs (NW13, NW15, NW20, NW98)", "奥尔巴尼街科研实验群（NW13/15/20/98）",
     "海事科研（Sea Grant）、材料测试与等离子体支持实验室组团",
     ["w132600542", "w29650675", "w132600545", "w29888553"], 2, None, "估算建面（四栋×2.2层等效）", False),
    ("T41", "MIT", "N47/49", "北区主街", "科研", "The Engine & Main St Innovation Annexes (700–750 Main St)", "The Engine 硬科技孵化器与主街科研群",
     "MIT 发起的硬科技（Tough Tech）产业孵化基地与生物计算联合实验室",
     ["w29804458", "w29621406"], 4, None, "估算建面（两栋×3.5层等效×0.82折算）", False),

    # --- 医疗 Health Services (1 own) ---
    ("T42", "MIT", "E23", "东区主干", "医疗", "MIT Health Medical Center (Building E23)", "麻省理工学院医疗健康中心（E23 号）",
     "全校师生综合校医院，设全科门诊、急诊、心理健康、牙科与预防医学中心",
     ["w177921760"], 6, None, "估算建面（基底×6层×0.85折算）", False),

    # --- 行政 Administration & Infrastructure (10) ---
    ("T43", "MIT", "E38", "肯德尔门户", "行政", "MIT Welcome Center & Admissions (Building E38)", "MIT 迎新中心与招生总部（E38 号，2022 落成）",
     "肯德尔地铁站口全新校园门户，集访客迎新展厅、本科招生宣讲厅与开放空间管理于一体",
     ["w1264845023"], 6, None, "估算建面（基底×6层×0.85折算）", False),
    ("T44", "MIT", "E70", "肯德尔门户", "行政", "One Broadway (Building E70 — MITIMCo, MIT Press & Innovation)", "百老汇 1 号（MIT 投资公司与出版社总部）",
     "MIT 捐赠基金投资管理公司（MITIMCo）、麻省理工学院出版社、创新计划与房地产办公高层",
     ["w141434940"], 8, None, "估算建面（校方自用约8层×0.82折算）", False),
    ("T45", "MIT", "W91/92", "西端瓦萨街", "行政", "MIT Police (W91) & Information Systems & Technology (W92)", "校园警察局与信息技术中心（W91/W92）",
     "校园警察局总部（W91）与全校信息网络系统服务部（IS&T，W92）",
     ["w29127330", "w29127327"], 2, None, "估算建面（两栋×2.5层等效）", False),
    ("T46", "MIT", "W98", "西端纪念大道", "行政", "Building W98 (Alumni Association & Resource Development)", "校友总会与资源发展大楼（W98 号）",
     "MIT 校友会总部、校园筹款发展部与企业联络办公室（ILP）",
     ["w29127337"], 7, None, "估算建面（基底×7层×0.85折算）", False),
    ("T47", "MIT", "42/N16", "瓦萨街北", "行政", "Dickson Cogeneration Plant (42/42C/43) & N16 Cooling Tower", "迪克森校园热电联产能源站与冷却塔群",
     "保障 MIT 全校电力、蒸汽供暖与集中制冷的核心校园能源基础设施群",
     ["w132601297", "w1374253188", "w132601298", "w29559726", "w1368163871", "w824942622"], 3, None, "估算建面（能源厂房群×3层×0.78折算）", False),
    ("T48", "MIT", "NW22-23", "西北后勤区", "行政", "MIT Facilities Department (Buildings NW22, NW23, NW32, NW36)", "校园设施管理部后勤群（NW22/23/32/36）",
     "全校建筑运维、修缮工程、物业调度与物资后勤核心基地",
     ["w1007111503", "w29708703", "w29680531", "w863538455"], 2, None, "估算建面（四栋后勤建筑×2.2层等效）", False),
    ("T49", "MIT", "N4", "瓦萨街北", "行政", "Albany Parking Garage (Building N4)", "奥尔巴尼校园立体停车楼（N4 号）",
     "中区北侧 5 层教职工与科研人员主停车楼",
     ["w29618959"], 5, None, "估算建面（5层停车楼×0.85折算）", False),
    ("T50", "MIT", "E48/60", "东区肯德尔", "行政", "Kendall East Campus Admin & Arthur D. Little (E48, E60, NE25)", "肯德尔东区行政与历史办公楼群",
     "238/355 Main St 校务延伸办公及纪念大道 30 号历史建筑（E60）",
     ["w29863317", "w24494174", "w29743556"], 5, None, "估算建面（三栋×5层×0.80折算）", False),
    ("T51", "MIT", "W59/64", "西区瓦萨街", "行政", "Housing/Dining Office & ROTC (W59) & Koch Childcare (W64)", "餐饮住宿管理部（W59）与科赫托育中心（W64）",
     "校内餐饮住宿管理总部、陆海空 ROTC 办公及教职工子女托育中心",
     ["w29681495", "w29890503"], 2, None, "估算建面（两栋×2层×0.85折算）", False),
    ("T52", "MIT", "WW25", "西端韦弗利", "行政", "Building WW25 (Campus Operations & Tech Support)", "WW25 西区校园运维与技术保障中心",
     "西端大型后勤技术支持、实验设备仓储与校产设施中心",
     ["w29924888"], 2, None, "估算建面（基底×2层×0.85折算）", False),

    # --- 生活及活动 Living & Student Life (17) ---
    ("T53", "MIT", "W20", "西区核心", "生活", "Julius A. Stratton Student Center (Building W20)", "斯特拉顿学生活动中心（W20 号）",
     "麻省大道西侧旗舰学生中心，设 Lobdell 餐厅、24 小时自习室、学生社团总部、书店与画廊",
     ["w24494019"], 5, 14864, "建筑资料估算约 160,000 sq ft（约 14,864 ㎡）", False),
    ("T54", "MIT", "50", "东中区滨河", "生活", "Walker Memorial (Building 50)", "沃克纪念大厅（50 号）",
     "1916 年古典纪念建筑，设 Morss 大宴会厅、学生活动室、研究生酒吧与音乐排练空间",
     ["w24494050"], 3, None, "估算建面（高大宴会空间×3层×0.85折算）", False),
    ("T55", "MIT", "W1", "西区滨河", "生活", "Maseeh Hall (Building W1)", "马西本科生宿舍（W1 号）",
     "原 1900 年 Riverbank Court 酒店改建的 MIT 最大本科生宿舍楼（约 460 床位，含主餐厅）",
     ["w1247264070"], 7, None, "估算建面（基底×7层×0.82折算）", False),
    ("T56", "MIT", "W4/W5", "西区滨河", "生活", "McCormick Hall (W4) & Green Hall (W5)", "麦考密克女生宿舍（W4）与格林楼（W5）",
     "MIT 唯一全女生本科宿舍大楼（双塔+中庭餐厅）及紧邻的格林住宿楼",
     ["r65411", "w864631218", "w29803811"], 7, None, "估算建面（三楼合算×6.5层等效×0.82折算）", False),
    ("T57", "MIT", "W7", "西区滨河", "生活", "Baker House (Building W7 — Alvar Aalto)", "贝克蛇形宿舍（W7 号，阿尔瓦·阿尔托设计）",
     "芬兰建筑大师阿尔瓦·阿尔托设计的世界建筑史经典波浪形砖石本科宿舍（约 350 床位）",
     ["w29602186"], 6, 7525, "建筑史档案公开约 81,000 sq ft（约 7,525 ㎡）", False),
    ("T58", "MIT", "W46", "西区瓦萨街", "生活", "New Vassar Residence Hall (Building W46)", "新瓦萨本科生宿舍（W46 号，2021 落成）",
     "2021 年启用的 450 床现代化本科宿舍与餐厅综合体，连接西区体育场与宿舍群",
     ["w765446749"], 5, 16748, "官方公开约 180,280 sq ft（约 16,748 ㎡）", False),
    ("T59", "MIT", "W51", "西区滨河", "生活", "Burton-Conner House (Building W51)", "伯顿—康纳本科宿舍（W51 号）",
     "面向查尔斯河的经典套间式本科生宿舍大楼（近年完成整体焕新）",
     ["w980718777"], 6, None, "估算建面（基底×6层×0.85折算）", False),
    ("T60", "MIT", "W61", "西区滨河", "生活", "MacGregor House (Building W61)", "麦格雷戈高层本科宿舍（W61 号）",
     "16 层高塔与低层庭院翼组成的经典单人间套间本科宿舍",
     ["w1246607679"], 9, None, "估算建面（16层塔+4层裙房等效 9 层×0.78折算）", False),
    ("T61", "MIT", "W70", "西区滨河", "生活", "New House (Building W70 — Cultural Houses)", "新楼文化主题本科宿舍（W70 号）",
     "含法语、德语、西班牙语与国际文化主题住宿社区的弧形本科宿舍楼",
     ["w980619102"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("T62", "MIT", "W71", "西区滨河", "生活", "Next House (Building W71)", "奈克斯特本科宿舍与餐厅（W71 号）",
     "西区滨河大型本科生宿舍楼及全天候学生餐厅",
     ["w27366069"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("T63", "MIT", "W79", "西区瓦萨街", "生活", "Simmons Hall (Building W79 — Steven Holl)", "西蒙斯“海绵”本科宿舍（W79 号，史蒂文·霍尔设计）",
     "10 层多孔“海绵”建筑史地标本科宿舍（350 床位，含大型挑空公共中庭与餐厅）",
     ["w29585286"], 10, 18116, "建筑师官网公开约 195,000 sq ft（约 18,116 ㎡）", False),
    ("T64", "MIT", "W84/85", "西端滨河", "生活", "Tang Residence Hall (W84) & Westgate Apartments (W85)", "唐氏 24 层研究生塔与西门家庭公寓群",
     "24 层单身研究生高塔（W84）及 16 层塔+低层花园家庭研究生公寓社区（W85）",
     ["w29127301", "w262724455", "w29127348", "w29127324", "w29127326", "w29127349"], 9, None, "估算建面（24层/16层双塔+低层公寓综合等效 9 层×0.76折算）", False),
    ("T65", "MIT", "W87/88", "西端瓦萨街", "生活", "Graduate Junction (Buildings W87 & W88, 2024)", "研究生汇点公寓双楼（W87/W88，2024 落成）",
     "2024 年全新落成的近 700 床现代研究生公寓双子楼群",
     ["w1299334791", "w1299334792"], 9, None, "估算建面（两栋9–10层新楼×9层×0.82折算）", False),
    ("T66", "MIT", "NW35/86", "西北宿舍区", "生活", "Ashdown House (NW35), Sidney-Pacific (NW86), Edgerton & Warehouse", "西北研究生宿舍超级社区（NW10/30/35/86/61）",
     "MIT 规模最庞大的研究生住宿片区（Sidney-Pacific 700+ 床、Ashdown 560+ 床、Edgerton、Warehouse 及 Random Hall）",
     ["w29680534", "w25679668", "r17409127", "w29929971", "w29809099"], 6, None, "估算建面（五大宿舍楼群等效 6 层×0.82折算）", False),
    ("T67", "MIT", "E37", "肯德尔门户", "生活", "Graduate Tower at Site 4 (Building E37 — 28 Stories)", "四号地块 28 层研究生塔与创新总部（E37 号）",
     "2020 年落成之 28 层肯德尔门户旗舰塔楼（450 套研究生公寓+底层 MIT 创新总部 iHQ 与托育中心）",
     ["w1264845022"], 24, 33445, "官方开发资料公开约 360,000 sq ft（约 33,445 ㎡）", False),
    ("T68", "MIT", "62/64", "东区宿舍", "生活", "East Campus Alumni Houses (62, 64), 70 Amherst (E2) & Gray House (E1)", "东校区本科宿舍群、70 号研究生楼与校长官邸",
     "独具极客文化的东校区双长楼（62/64 号）、70 Amherst 研究生公寓（E2）及校长官邸 Gray House（E1）",
     ["w29650662", "w24808074", "w980722694", "w980722692"], 5, None, "估算建面（四栋×5层×0.85折算）", False),

    # --- 体育 Sports & Athletics (4) ---
    ("T69", "MIT", "W31-35", "西区体育核", "体育", "Zesiger Sports Center, Johnson Athletic, du Pont & Rockwell Cage (W31–W35)", "西校区中央综合体育建筑群（W31–W35）",
     "MIT 室内体育心脏：含 Zesiger 50 米竞赛泳池与健身中心（12.5 万 sq ft）、Johnson 室内冰球/田径馆、du Pont 体育馆与 Rockwell 篮球馆",
     ["w29127389", "w132601564", "w132601563", "w132601562", "w29127393"], 3, None, "估算建面（五栋相连大跨体育馆×2.4层等效×0.85折算）", False),
    ("T70", "MIT", "W53", "西区体育核", "体育", "J.B. Carr Indoor Tennis Facility (Building W53)", "卡尔室内网球中心（W53 号）",
     "紧邻布里格斯运动场的 4 片全天候标准室内网球场馆",
     ["w29802781"], 1, None, "估算建面（单层大跨室内网球馆）", False),
    ("T71", "MIT", "57", "中区东", "体育", "Alumni Pool & Wang Fitness Center (Building 57)", "校友室内游泳馆（57 号）",
     "紧邻斯塔塔中心与东校区的中区历史性室内泳池与健身房",
     ["w32526333"], 3, None, "估算建面（基底×2.5层等效×0.85折算）", False),
    ("T72", "MIT", "W8/51", "查尔斯河岸", "体育", "Resch Boathouse (W8) & Wood Sailing Pavilion (51)", "雷施赛艇馆（W8）与伍德查尔斯河帆船亭（51）",
     "查尔斯河北岸 MIT 赛艇队百年主馆与全美最活跃高校帆船训练基地",
     ["w29606898", "w32534638"], 2, None, "估算建面（两座滨河水上运动馆×1.8层等效）", False),

    # --- 图书及文化 Libraries & Culture (4) ---
    ("T73", "MIT", "14", "中区滨河", "文博", "Charles Hayden Memorial Library & Humanities (Building 14)", "海登中央纪念图书馆与人文楼（14 号）",
     "MIT 旗舰科学/人文/音乐总图书馆、特藏档案馆、Killian 音乐厅与中庭花园",
     ["r5268202"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("T74", "MIT", "E28", "肯德尔门户", "文博", "MIT Museum & MIT Press Bookstore (Building E28 — 314 Main St)", "MIT 博物馆新馆与出版社书店（E28 号，2022 落成）",
     "2022 年迁入肯德尔广场核心的现代化科技与艺术博物馆新馆（底层三层展馆）及出版社旗舰书店",
     ["w1254628669"], 3, None, "估算建面（裙房三层博物馆与书店约 3 层×0.85折算）", False),
    ("T75", "MIT", "W15/16", "西区礼仪核", "文博", "Kresge Auditorium (W16), MIT Chapel (W15) & Religious Center (W11)", "克雷斯吉穹顶礼堂与 MIT 圆柱教堂（沙里宁设计）",
     "芬兰建筑大师埃罗·沙里宁设计的 1/8 球壳混凝土音乐礼堂（W16）与护城河砖筒教堂（W15）经典组合",
     ["w24494029", "w24562763", "w29611119"], 2, None, "估算建面（礼堂与教堂高大空间×1.8层等效）", False),

    # --- 肯德尔广场深度合作独立科研机构 Affiliated Institutes (3, partner=True, hatched, NOT counted in MIT n_own!) ---
    ("T76", "MIT", "NE30", "肯德尔合作科研", "科研", "Broad Institute of MIT and Harvard (Merkin & Stanley Bldgs)", "博德基因组研究所（MIT—哈佛共建，合作机构）",
     "世界顶尖基因组学与精准医学独立合作研究所（斜线标示，不计入 MIT 校有基底合计）",
     ["w823968922", "w823968940"], 10, None, "MIT—哈佛独立合作科研机构（不计入 MIT 校有合计）", True),
    ("T77", "MIT", "NE31", "肯德尔合作科研", "科研", "Whitehead Institute for Biomedical Research (455 Main St)", "怀特黑德生物医学研究所（合作机构）",
     "人类基因组计划核心策源地之一，与 MIT 生物系深度共建（不计入 MIT 校有合计）",
     ["w29650632"], 7, None, "独立合作生物医学研究所（不计入 MIT 校有合计）", True),
    ("T78", "MIT", "DRAP", "科技广场合作", "科研", "Charles Stark Draper Laboratory (555 Technology Sq)", "德雷珀航天与精密工程实验室（合作机构）",
     "源于 MIT 仪器实验室的阿波罗制导与国防航天独立科研机构（不计入 MIT 校有合计）",
     ["w29716669"], 6, None, "独立非营利合作实验室（不计入 MIT 校有合计）", True),
]

# ---------------------------------------------------------------------------
# 4. Build normalized items & verify ZERO OSM ID collisions across BU & MIT
# ---------------------------------------------------------------------------
def build_school_items(defs, geoms, lat0=42.3555):
    out = []
    for (bid, sch, code, zone, cat, name_en, name_cn, uses, osm_ids, floors, off_gfa, gfa_basis, partner) in defs:
        gs = []
        for oid in osm_ids:
            assert oid in geoms, f"Missing OSM ID {oid} for {bid} {name_en}"
            gs.append(geoms[oid])
        fp_exact = union_area_m2(gs, lat0)
        fp_r = round10(fp_exact)
        clon, clat = centroid_ll(gs)
        if off_gfa is not None:
            gfa = int(off_gfa)
        else:
            factor = 0.85
            if "0.76" in gfa_basis: factor = 0.76
            elif "0.78" in gfa_basis: factor = 0.78
            elif "0.80" in gfa_basis: factor = 0.80
            elif "0.82" in gfa_basis: factor = 0.82
            elif "0.65" in gfa_basis: factor = 0.65
            elif "1.5层" in gfa_basis: factor = 0.75
            elif "1.8层" in gfa_basis: factor = 0.90
            elif "2.2层" in gfa_basis: factor = 0.73
            elif "2.3层" in gfa_basis: factor = 1.15
            elif "2.4层" in gfa_basis: factor = 0.80
            elif "2.5层" in gfa_basis: factor = 0.83
            elif "单层大跨" in gfa_basis: factor = 1.00
            gfa = round10(fp_r * floors * factor)
        out.append({
            "id": bid,
            "school": sch,
            "cluster": "BOS",
            "num": code,
            "area": zone,
            "cat": cat,
            "name": name_en,
            "name_cn": name_cn,
            "short": name_cn.split("（")[0],
            "uses": uses,
            "osm_ids": osm_ids,
            "val": fp_r,
            "val_exact": round(fp_exact, 1),
            "fbasis": "开放图估算",
            "floors": floors,
            "gfa": gfa,
            "gfa_official": off_gfa is not None,
            "gfabasis": gfa_basis,
            "partner": partner,
            "hatch": partner,
            "kind": ("合作科研" if partner else "主楼"),
            "clon": round(clon, 6),
            "clat": round(clat, 6),
        })
    return out

BU_ITEMS = build_school_items(BU_DEFS, bg)
MIT_ITEMS = build_school_items(MIT_DEFS, bg)

seen_oids = {}
for it in BU_ITEMS + MIT_ITEMS:
    for o in it["osm_ids"]:
        assert o not in seen_oids, f"Boston OSM collision: {o} in {seen_oids[o]} and {it['id']}"
        seen_oids[o] = it["id"]
print(f"Verified ZERO OSM ID collisions across {len(seen_oids)} unique polygons ({len(BU_ITEMS)} BU + {len(MIT_ITEMS)} MIT items)!")

# ---------------------------------------------------------------------------
# 5. Compute Three-University Macro Metrics & 7-Category Breakdowns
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

# Official Land Areas:
# - UoM: 89.04 万㎡ (verbatim from prior final project)
# - BU Charles River Campus: 135 acres = 54.63 万㎡ (per BU Institutional Master Plan / Campus Facts; excludes South End BUMC ~14 acres & Fenway)
# - MIT Cambridge Main Campus: 168 acres = 67.99 万㎡ (0.68 km², per MIT Facts)
MACRO = {
    "UOM": summarize(
        UOM_ITEMS, 890400,
        "市区四大片区总用地（沿用前次终版实测 89.04 万㎡，含牛津路 53.3 万㎡、法洛菲尔德 28.9 万㎡、维多利亚公园与丁斯盖特 6.9 万㎡）",
        total_fp_override=247100, total_gfa_override=1014400, cov_override=27.8, far_override=1.12, floors_override=4.1, exclude_partner=False
    ),
    "BU": summarize(
        BU_ITEMS, 546300,
        "查尔斯河主校区官方净用地（约 135 英亩 ≈ 54.63 万㎡，沿联邦大道东西延展 2.4 公里；不含南端医学分校 BUMC 与芬威飞地）"
    ),
    "MIT": summarize(
        MIT_ITEMS, 679900,
        "剑桥主校区官方用地（168 英亩 ≈ 67.99 万㎡ / 0.68 km²，沿查尔斯河北岸纪念大道至肯德尔广场；含约 26 英亩西区草坪球场）"
    ),
}

SCHOOL_META = {
    "UOM": {"name": "曼彻斯特大学", "short": "曼大 (UoM)", "en": "The University of Manchester", "panel": "曼大", "color": "#6B4E91", "soft": "#EDE7F4"},
    "BU":  {"name": "波士顿大学", "short": "波士顿大学 (BU)", "en": "Boston University (Charles River Campus)", "panel": "板块（BU+MIT）", "color": "#CC0000", "soft": "#FCE5E5"},
    "MIT": {"name": "麻省理工学院", "short": "麻省理工 (MIT)", "en": "Massachusetts Institute of Technology", "panel": "板块（BU+MIT）", "color": "#0F5A6E", "soft": "#E0F0F4"},
}

ALL_ITEMS = UOM_ITEMS + BU_ITEMS + MIT_ITEMS
BOS_GEOMS = {oid: bg[oid] for it in BU_ITEMS + MIT_ITEMS for oid in it["osm_ids"]}

OUT_JSON = os.path.join(BASE, "three_schools_data.json")
with open(OUT_JSON, "w", encoding="utf-8") as f:
    json.dump({
        "school_meta": SCHOOL_META,
        "macro": MACRO,
        "items": ALL_ITEMS,
        "bos_geoms": BOS_GEOMS,
    }, f, ensure_ascii=False, indent=1)

print(f"\nSaved {OUT_JSON} (total items = {len(ALL_ITEMS)})")
print("\n=== THREE-UNIVERSITY MACRO SUMMARY ===")
print(f"{'School':8s} {'Own':>4s} {'All':>4s} {'Land(万㎡)':>10s} {'FP(㎡)':>10s} {'GFA(㎡)':>11s} {'Cov%':>6s} {'FAR':>5s} {'Flr':>5s}")
for sk in ["UOM", "BU", "MIT"]:
    m = MACRO[sk]
    print(f"{sk:8s} {m['n_own']:4d} {m['n_all']:4d} {m['land_w']:10.2f} {m['fp_list']:10,d} {m['gfa_tot']:11,d} {m['cov']:6.1f} {m['far']:5.2f} {m['floors']:5.1f}")
bos_land = MACRO["BU"]["land_m2"] + MACRO["MIT"]["land_m2"]
bos_fp = MACRO["BU"]["fp_list"] + MACRO["MIT"]["fp_list"]
bos_gfa = MACRO["BU"]["gfa_tot"] + MACRO["MIT"]["gfa_tot"]
print(f"{'BOS合计':8s} {MACRO['BU']['n_own']+MACRO['MIT']['n_own']:4d} {MACRO['BU']['n_all']+MACRO['MIT']['n_all']:4d} {bos_land/1e4:10.2f} {bos_fp:10,d} {bos_gfa:11,d} {bos_fp/bos_land*100:6.1f} {bos_gfa/bos_land:5.2f} {bos_gfa/bos_fp:5.1f}")

print("\n=== 7-CATEGORY FOOTPRINT BREAKDOWN (㎡ & %) ===")
hdr = f"{'School':8s} " + " ".join(f"{c:>11s}" for c in CAT_ORDER)
print(hdr)
for sk in ["UOM", "BU", "MIT"]:
    m = MACRO[sk]
    row_s = f"{sk:8s} " + " ".join(f"{m['cats'][c]['fp']:6d}({m['cats'][c]['pct']:4.1f}%)" for c in CAT_ORDER)
    print(row_s)
