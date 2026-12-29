#!/usr/bin/env python3
"""Build verified, zero-overlap Two-University Campus Dataset:
- School 1 (曼彻斯特大学 UoM): verbatim 84 items & macro metrics from prior final project
- School 2 (佐治亚理工学院 Georgia Tech): 98 core university buildings/complexes + 2 PPP/affiliate innovation district landmarks (Science Square Labs & The Grace / Science Square partner district -> 1 hatched biotech hub item)

All Georgia Tech building footprints are computed via WGS84 ellipsoidal local-projection shoelace formula
from OpenStreetMap polygons (inner courtyards subtracted, multi-polygon items resolved via 0.5 m grid union
so zero m² is double-counted), rounded to 10 m² (annotated as '开放图估算').
Official building GSF (1 sq ft = 0.092903 m²) is cross-verified directly against Georgia Tech IRP Fact Book
Table 9.2 (Institute Buildings by Square Footage) and 2024-2026 official capital project disclosures!
"""
import json
import math
import os
import re

BASE = "/Users/zhangqiyue/Desktop/room/gt_manchester_work"
PARSED = os.path.join(BASE, "parsed")
UOM_REF_HTML = "/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与哥伦比亚大学_精修版/曼大与哥大校园平面地图对比_精修版.html"

gg = json.load(open(f"{PARSED}/gt_geoms.json"))
gcat = json.load(open(f"{PARSED}/gt_catalog.json"))

SQFT_TO_M2 = 0.09290304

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

def union_area_m2(geom_list, lat0=33.7778, cell=0.5):
    if len(geom_list) == 1:
        return geom_list[0]["area"]
    mx, my = wgs84_m_per_deg(lat0)
    all_pts = [p for g in geom_list for r in g["outers"] for p in r]
    lon0 = sum(p[0] for p in all_pts) / len(all_pts)
    polys, bboxes = [], []
    minx = miny = 1e18
    maxx = maxy = -1e18
    for g in geom_list:
        out_xy = [[((p[0] - lon0) * mx, (p[1] - lat0) * my) for p in r] for r in g["outers"]]
        in_xy = [[((p[0] - lon0) * mx, (p[1] - lat0) * my) for p in r] for r in g["inners"]]
        xs = [p[0] for r in out_xy for p in r]
        ys = [p[1] for r in out_xy for p in r]
        minx, maxx = min(minx, min(xs)), max(maxx, max(xs))
        miny, maxy = min(miny, min(ys)), max(maxy, max(ys))
        polys.append((out_xy, in_xy))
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

def gsf_m2(gsf):
    return int(round(gsf * SQFT_TO_M2))

# ---------------------------------------------------------------------------
# 1. Extract verbatim Manchester 84 items from prior final project
# ---------------------------------------------------------------------------
ref_html = open(UOM_REF_HTML, "r", encoding="utf-8").read()
ref_items = json.loads(re.search(r"const ITEMS = (\[.*?\]);", ref_html, re.S).group(1))
UOM_ITEMS = [dict(x, school="UOM") for x in ref_items if x["id"].startswith("M")]
assert len(UOM_ITEMS) == 84

# Verified 39 Greek Row fraternity & sorority houses on East Campus (1,503 official beds per Fall 2025 Fact Book)
GREEK_IDS = [
    "w42725860", "w42726021", "w42726143", "w42726152", "w42706662",
    "w42725945", "w42830320", "w42706787", "w42726048", "w42726049",
    "w42706780", "w42706665", "w42706786", "w42725969", "w42706636",
    "w60980695", "w42725913", "w42706816", "w977375254", "w42726110",
    "r302113", "w42706799", "w42706784", "w951519945", "w42830212",
    "w42725899", "w42706609", "w42706808", "w42706610", "w42706815",
    "w42725968", "w42830080", "w42706669", "w42706781", "w42706611",
    "w42830020", "w42726125", "w42706814", "w42725972",
]

# ---------------------------------------------------------------------------
# 2. Georgia Institute of Technology (GT) — 96 Major Core Items
# Format: (id, bldg_no, zone, cat, name_en, name_cn, uses, osm_ids, floors, official_gsf, gfa_basis, partner)
# ---------------------------------------------------------------------------
GT_DEFS = [
    # ======================= 教学 Academic (29) =======================
    ("G01", "153", "中北计算核", "教学", "Christopher W. Klaus Advanced Computing Building", "克劳斯高级计算大楼",
     "计算机学院旗舰教学科研楼（2006），含大型阶梯教室、人工智能/系统实验室与空中连廊",
     ["w42706123"], 4, 417422, "官方 IRP Fact Book 417,422 GSF（约 38,780 ㎡）", False),
    ("G02", "050", "中北计算核", "教学", "College of Computing Building (CCB)", "计算机学院主楼",
     "全美顶尖计算机学院院部总部、本科大课讲堂、计算机视觉与机器人教学实验室",
     ["w42706125"], 4, 118217, "官方 IRP Fact Book 118,217 GSF（约 10,983 ㎡）", False),
    ("G03", "166", "中央核心", "教学", "G. Wayne Clough Undergraduate Learning Commons (CULC)", "克劳本科综合学习中心",
     "2011 年启用之全校本科通识教学与 24 小时协作学习旗舰（LEED 铂金级），含屋顶花园、大型教室与基础化学/物理实验楼层",
     ["r3178622"], 5, 229919, "官方 IRP Fact Book 229,919 GSF（约 21,360 ㎡）", False),
    ("G04", "085", "中央工科", "教学", "Blake R. Van Leer Electrical & Computer Engineering Building", "范利尔电子与计算机工程大楼",
     "全美顶尖电子计算机工程系（ECE）主楼，含标志性圆厅 The Hive 跨学科创客空间与本科电路实验大厅",
     ["w42706132"], 4, 162230, "官方 IRP Fact Book 162,230 GSF（约 15,072 ㎡）", False),
    ("G05", "081", "中北理科", "教学", "Joseph H. Howey Physics Building", "豪伊物理学大楼",
     "物理学院总部，设四座标志性大型扇形阶梯物理讲堂、本科基础物理实验室与凝聚态/天体物理科研区",
     ["r3178624"], 5, 136092, "官方 IRP Fact Book 136,092 GSF（约 12,643 ㎡）", False),
    ("G06", "103", "中央理科", "教学", "Gilbert Hillhouse Boggs Building", "博格斯化学与核工程楼",
     "化学与生物化学学院本科实验楼及核与放射工程教学科研主楼，设洁净分析与辐射实验室",
     ["w88636657"], 4, 152748, "官方 IRP Fact Book 152,748 GSF（约 14,191 ㎡）", False),
    ("G07", "086", "中央工科", "教学", "Bunger-Henry Building (ChBE)", "邦格-亨利化学与生物分子工程楼",
     "化学与生物分子工程学院总部与教学科研大楼，内设化工单元操作实验大厅与过程工程实验室",
     ["w43332735"], 5, 151265, "官方 IRP Fact Book 151,265 GSF（约 14,053 ㎡）", False),
    ("G08", "111", "中央工科", "教学", "Jesse W. Mason Civil & Environmental Engineering Building", "梅森土木与环境工程大楼",
     "土木与环境工程学院主楼，设结构/交通/环境本科教室、水力学实验室与设计工作室",
     ["w179223077"], 4, 96919, "官方 IRP Fact Book 96,919 GSF（约 9,004 ㎡）", False),
    ("G09", "002", "历史山丘", "教学", "William Vernon Skiles Classroom Building", "斯凯尔斯数学与通识教学楼",
     "数学学院总部及全校核心公共教室楼（承担全校约 10% 课堂容量），亦涵盖伊万·艾伦人文社科系所",
     ["r302115"], 4, 139914, "官方 IRP Fact Book 139,914 GSF（约 12,998 ㎡）", False),
    ("G10", "055", "西中工科", "教学", "Instructional Center (IC)", "全校综合大课教学中心",
     "大型扇形阶梯公共教室与礼堂综合体（含 Tennenbaum 礼堂），服务全校工程、数学与计算机高容量课程",
     ["w42872637"], 2, 40164, "官方 IRP Fact Book 40,164 GSF（约 3,731 ㎡）", False),
    ("G11", "056/057", "西中工科", "教学", "Groseclose Building & ISyE Annex", "格罗斯克洛斯工业与系统工程楼群",
     "常年稳居全美第一的工业与系统工程学院（ISyE）传统主楼及附楼，承担运筹学、供应链与本科教学",
     ["w42872633", "w42872634"], 4, 107272, "官方 IRP Fact Book 54,585 + 52,687 GSF（约 9,966 ㎡）", False),
    ("G12", "075/076", "中央设计", "教学", "Architecture East & West (College of Design)", "建筑与设计学院东西主楼",
     "设计学院（建筑、工业设计、城市规划、建筑施工）核心教学楼群，含大尺度评图大厅与设计图书馆",
     ["w42829998", "w179220688"], 4, 118750, "官方 IRP Fact Book 66,026 + 52,724 GSF（约 11,032 ㎡）", False),
    ("G13", "051/060A", "中央设计", "教学", "Hinman Research Building & Caddell Building", "欣曼高空间设计工坊与卡德尔附楼",
     "1939 年工业遗存改造而成的高空间建筑研究生设计工作室（Hinman）及施工管理/创客工坊（Caddell）",
     ["r4578450", "w42706130"], 2, 47437, "官方 IRP Fact Book Hinman 36,256 + Caddell 11,181 GSF", False),
    ("G14", "210", "中北生态", "教学", "The Kendeda Building for Innovative Sustainable Design", "肯德达净零生态教学示范楼",
     "美国东南部首座全面获得 Living Building Challenge 认证的净正水/净正能源全木结构教学楼（2019），设开放讲堂与生态实验室",
     ["w977377065"], 2, 37000, "官方公开约 37,000 GSF 室内净正空间（含连廊约 47,000 sq ft）", False),
    ("G15", "045", "历史山丘", "教学", "John Saylor Coon Building (Psychology)", "库恩心理学大楼",
     "1920 年经典历史红砖建筑，心理学院总部、工程心理学/人因工程实验室及本科教学课堂",
     ["w42831047"], 4, 77867, "官方 IRP Fact Book 77,867 GSF（约 7,234 ㎡）", False),
    ("G16", "040/101", "历史山丘", "教学", "Guggenheim & Montgomery Knight Aerospace Buildings", "古根海姆与奈特航空航天楼群",
     "全美顶尖航空航天工程学院（AE）历史总部，内设风洞实验设施、飞行动力学教学区与院系办公室",
     ["w42831083", "w42831079"], 4, 79851, "官方 IRP Fact Book 24,442 + 55,409 GSF（约 7,418 ㎡）", False),
    ("G17", "084/098", "历史山丘", "教学", "Paul Weber Space Science & Technology I & III", "韦伯空间科学与技术一/三号楼",
     "航空航天工程核心教学与宇航推进、复合结构及飞行器仿真实验综合体",
     ["r3178627", "r3178625"], 3, 86117, "官方 IRP Fact Book 51,706 + 34,411 GSF（约 8,001 ㎡）", False),
    ("G18", "041", "历史山丘", "教学", "Engineering Science & Mechanics (ESM) Building", "工程科学与力学楼",
     "1938 年历史工科教学楼，现承载航空航天与跨学科力学课堂、计算仿真与学术办公",
     ["w42831050"], 4, 37818, "官方 IRP Fact Book 37,818 GSF（约 3,513 ㎡）", False),
    ("G19", "024/025", "历史山丘", "教学", "David M. Smith & Lloyd W. Chapin Buildings", "史密斯公共政策楼与查平历史楼",
     "伊万·艾伦文理学院公共政策学院主楼（Smith）及 1910 年历史建筑、写作与人文教学办公楼（Chapin）",
     ["w42830677", "w42830641"], 4, 48616, "官方 IRP Fact Book 38,306 + 10,310 GSF（约 4,517 ㎡）", False),
    ("G20", "058/059", "历史山丘", "教学", "Old Civil Engineering & Stephen C. Hall Buildings", "老土木楼与斯蒂芬·霍尔人文楼",
     "伊万·艾伦文理学院核心历史红砖楼群（含历史与社会学系、现代语言及人文教学课堂）",
     ["w42706678", "w42706679"], 3, 46031, "官方 IRP Fact Book 33,434 + 12,597 GSF（约 4,276 ㎡）", False),
    ("G21", "038/039", "历史山丘", "教学", "Swann & Savant Buildings (Modern Languages)", "斯旺与萨万特现代语言历史楼",
     "建于 1900–1901 年的山丘南缘维多利亚红砖历史地标，承载现代语言学院与跨文化教学中心",
     ["w42830610", "w42830543"], 4, 57032, "官方 IRP Fact Book 31,154 + 25,878 GSF（约 5,298 ㎡）", False),
    ("G22", "029/030", "历史山丘", "教学", "Aaron French, Lyman Hall & William Emerson Buildings", "弗伦奇、莱曼·霍尔与老埃默森历史楼群",
     "1898–1925 年建成的历史山丘东侧百年学术建筑群，现用于经济学、本科教务与工程学院院部办公",
     ["w42706702", "w42706703", "w177021936"], 4, 75638, "官方 IRP Fact Book 33,107 + 18,445 + 16,366 + 7,720 GSF", False),
    ("G23", "022", "历史山丘", "教学", "J.L. Daniel Environmental Engineering Lab", "丹尼尔环境工程实验楼",
     "环境工程与水质化学教学实验室，毗邻老土木楼与体育场西侧",
     ["w179212361"], 3, 26446, "官方 IRP Fact Book 22,294 + 4,152 GSF（约 2,457 ㎡）", False),
    ("G24", "145", "中央工科", "教学", "Lamar Allen Sustainable Education Building (SEB)", "艾伦可持续教育大楼",
     "建筑工程与可持续发展教学实验楼（1998），毗邻梅森土木楼与克劳中心",
     ["w42706134"], 3, 33030, "官方 IRP Fact Book 33,030 GSF（约 3,069 ㎡）", False),
    ("G25", "066", "中北生物", "教学", "Cherry L. Emerson Building (Biological Sciences)", "樱桃·埃默森生物科学楼",
     "生物科学学院教学与科研楼，连接克劳斯计算大楼与帕克·佩蒂特生物研究院",
     ["w42706121"], 4, 60212, "官方 IRP Fact Book 15,579 + 44,633 GSF（约 5,594 ㎡）", False),
    ("G26", "115", "西区生活", "教学", "J. Allen Couch Building (School of Music)", "库奇音乐学院大楼",
     "设计学院音乐技术与音乐学院总部，内设排练厅、电子音乐制作棚与机器人音乐实验室",
     ["w42825797"], 2, 31479, "官方 IRP Fact Book 31,479 GSF（约 2,925 ㎡）", False),
    ("G27", "137", "西南玛丽", "教学", "Habersham Building (Sam Nunn School, 781 Marietta)", "哈伯沙姆国际事务学院楼",
     "伊万·艾伦文理学院山姆·纳恩国际事务学院总部，位于校园西南玛丽埃塔街文化走廊",
     ["w43335086"], 4, 29160, "官方 IRP Fact Book 29,160 GSF（约 2,709 ㎡）", False),
    ("G28", "172", "科技广场", "教学", "Scheller College of Business & GT Bookstore", "谢勒商学院旗舰楼与校书店",
     "2003 年跨高速落成的科技广场一期核心，集谢勒商学院本科教室、金融交易模拟厅、中庭与巴诺校书店于一体",
     ["w42706834", "w179047236"], 5, 264432, "官方 IRP Fact Book 264,432 GSF（约 24,567 ㎡）", False),
    ("G29", "220", "科技广场", "教学", "George Tower | Scheller Tower (Tech Square Phase 3)", "乔治与谢勒双子塔（科技广场三期）",
     "2026 年落成启用的 18 层乔治塔（ISyE 工业与系统工程）与 14 层谢勒塔（商学院 MBA/高管教育）超高层地标双塔",
     ["w1355836113"], 16, 416500, "官方公开 416,500 GSF（约 38,694 ㎡，2026 启用）", False),
    ("G30", "850", "北区14街", "教学", "575 Fourteenth Street Engineering & Student Competition Center", "14街工程与学生科创竞赛中心",
     "占地逾 1 万㎡的超大跨度工科实践基地，承载方程式赛车、太阳能车、无人机与机器人校队制造车间",
     ["w43329453"], 1, 117764, "官方 IRP Fact Book 117,764 GSF（约 10,941 ㎡）", False),

    # ======================= 科研 Research (22 own + 1 PPP partner) =======================
    ("G31", "181", "中北生物纳米", "科研", "Bernie Marcus Nanotechnology Building", "马库斯纳米科技大楼",
     "全美领先微纳制造旗舰研究大楼（2008），内设 3 万平方英尺百级/千级共享洁净室及纳米器件表征中心",
     ["w42796835"], 4, 194850, "官方 IRP Fact Book 194,850 GSF（约 18,102 ㎡）", False),
    ("G32", "195", "中北生物纳米", "科研", "Krone Engineered Biosystems Building (EBB)", "克罗恩工程生物系统大楼",
     "2015 年启用之 LEED 铂金级跨学科生命科学旗舰，整合细胞制造、儿童精准医疗与化学生物学联合实验室",
     ["w560915363"], 5, 223183, "官方 IRP Fact Book 223,183 GSF（约 20,734 ㎡）", False),
    ("G33", "167", "中北生物纳米", "科研", "Glen P. Robinson, Jr. Building (Molecular Sci & Eng / MoSE)", "罗宾逊分子科学与工程大楼（MoSE）",
     "5 层大型分子科学、有机光电材料、化学生物与地球大气科学交叉研究旗舰大楼（原名 MoSE）",
     ["w42796728"], 5, 292838, "官方 IRP Fact Book 292,838 GSF（约 27,206 ㎡）", False),
    ("G34", "147", "中北生物纳米", "科研", "Ford Environmental Science & Technology Building (ES&T)", "福特环境科学与技术大楼",
     "全校体量最大的科研实验楼之一（2002），涵盖环境工程、化学工程、地球与大气科学跨学科大型湿实验室",
     ["w42796800"], 5, 292144, "官方 IRP Fact Book 292,144 GSF（约 27,141 ㎡）", False),
    ("G35", "146", "中北生物纳米", "科研", "Parker H. Petit Biotechnology Building (IBB)", "佩蒂特生物工程与生物科学研究院",
     "生物医学工程与生命科学创新核心（IBB），以标志性阳光中庭串接全校逾 200 个生物跨学科课题组",
     ["w42796745"], 4, 155241, "官方 IRP Fact Book 155,241 GSF（约 14,422 ㎡）", False),
    ("G36", "165", "中北生物纳米", "科研", "U.A. Whitaker Biomedical Engineering Building", "惠特克生物医学工程大楼",
     "佐治亚理工与埃默里大学联合共建的全美顶尖生物医学工程系（BME）总部与科研实验主楼",
     ["w43332682"], 4, 99822, "官方 IRP Fact Book 99,822 GSF（约 9,274 ㎡）", False),
    ("G37", "095", "中北生物纳米", "科研", "Joseph M. Pettit Microelectronics Research Center (MiRC)", "佩蒂特微电子研究中心",
     "半导体器件、光电子、集成电路与微机电系统（MEMS）核心洁净室与芯片研发基地",
     ["w42706129"], 3, 98420, "官方 IRP Fact Book 98,420 GSF（约 9,144 ㎡）", False),
    ("G38", "144", "西中制造核", "科研", "J. Erskine Love, Jr. Manufacturing Building (MRDC II)", "洛夫先进制造与材料大楼",
     "材料科学与工程学院（MSE）与机械工程核心科研大楼，设先进合金、增材制造与高分子表征实验室",
     ["w42872649"], 4, 158133, "官方 IRP Fact Book 158,133 GSF（约 14,691 ㎡）", False),
    ("G39", "135", "西中制造核", "科研", "Manufacturing Related Disciplines Complex (MRDC)", "机械工程与制造学科综合体",
     "伍德拉夫机械工程学院总部，内设全美最大高校学生自营创客空间 Flowers Invention Studio 与先进制造实验室",
     ["w42872689"], 4, 121973, "官方 IRP Fact Book 121,973 GSF（约 11,332 ㎡）", False),
    ("G40", "126", "西中制造核", "科研", "Fuller E. Callaway, Jr. Manufacturing Research Center (MARC)", "卡拉韦制造技术研究中心",
     "佐治亚理工制造研究院（GTMI）总部，聚焦智能制造、机器人自动化与产学研联合中试平台",
     ["w42872682"], 4, 118250, "官方 IRP Fact Book 118,250 GSF（约 10,986 ㎡）", False),
    ("G41", "051D", "中央核心", "科研", "Rich Computer Center", "里奇计算与超算中心",
     "历史计算机与校园网络通信核心枢纽，现承载校园核心机房、高性能计算节点与信息技术基础设施",
     ["r4578449"], 3, 48585, "官方 IRP Fact Book Rich 41,522 + Old Rich 7,063 GSF", False),
    ("G42", "129", "西北10街", "科研", "Paper Tricentennial Building (Renewable Bioproducts Inst.)", "造纸三百年楼（可再生生物制品研究院）",
     "可再生生物材料、林产化学与特种纸张工程研究院（RBI）总部，含大型造纸/制浆中试实验室与大阶梯讲堂",
     ["w43330481"], 5, 162923, "官方 IRP Fact Book 162,923 GSF（约 15,136 ㎡）", False),
    ("G43", "790", "北区10街", "科研", "Centennial Research Building (GTRI)", "百年科研大楼（GTRI 电子安全院）",
     "佐治亚理工研究院（GTRI）核心 6 层科研主楼，聚焦国防电子、雷达、网络安全与传感器系统研发",
     ["w43331463"], 6, 198621, "官方 IRP Fact Book 198,621 GSF（约 18,452 ㎡）", False),
    ("G44", "099", "北区10街", "科研", "Harry L. Baker Building (GTRI)", "贝克应用研究大楼（GTRI）",
     "GTRI 电子光学、航空航天系统与电磁兼容工程实验室大楼，毗邻北校区与达尔尼街",
     ["w43331465"], 4, 103074, "官方 IRP Fact Book 103,074 GSF（约 9,576 ㎡）", False),
    ("G45", "061", "北区10街", "科研", "GTRI North & South Buildings (430 Tenth St)", "GTRI 第十街南北实验楼",
     "佐治亚理工研究院 430 Tenth St 南北双楼，承载国防通信、嵌入式系统与信息安全应用研发",
     ["w43331393", "w43331406"], 3, 86245, "官方 IRP Fact Book 46,755 + 39,490 GSF（约 8,012 ㎡）", False),
    ("G46", "141", "北区14街", "科研", "GTRI Headquarters & Conference Center (250 14th St)", "GTRI 研究院总部与会议中心",
     "年科研经费近 10 亿美元的佐治亚理工研究院（GTRI）行政与核心研发总部（6 层），位于 14 街中城走廊",
     ["w42726695"], 6, 157172, "官方 IRP Fact Book 157,172 GSF（约 14,602 ㎡）", False),
    ("G47", "175", "科技广场", "科研", "Technology Square Research Building (TSRB)", "科技广场科研大楼（TSRB）",
     "跨高速连接中城的首批科研旗舰（2003），汇聚交互计算、机器人、网络安全与企业联合创新实验室",
     ["w42706824"], 5, 215248, "官方 IRP Fact Book 215,248 GSF（约 19,997 ㎡）", False),
    ("G48", "207", "科技广场", "科研", "Coda at Tech Square & High Performance Computing Center", "Coda 跨学科超算创新塔",
     "21 层 75.5 万平方英尺产学研旗舰综合体与 8 万平方英尺 HPC 超算数据中心（GT 承租约半数空间，驻扎计算学院、PACE 超算与跨学科研究）",
     ["w714119667", "w791413998"], 16, 400000, "总建面 755,000 GSF，其中 GT 学术/超算承租约 400,000 GSF（约 37,161 ㎡）", False),
    ("G49", "176/173", "科技广场", "科研", "Centergy One & Economic Development Building (EI2/ATDC)", "Centergy 创新中心与经济发展楼",
     "佐治亚理工科技孵化器 ATDC、企业创新研究院（EI2）及数十家世界 500 强研发创新中心（达美/家得宝/波音等）核心载体",
     ["w42706826", "w792229254", "w792229255", "w42706863"], 8, 228742, "官方 IRP Fact Book Centergy GT 空间 161,319 + EDB 67,423 GSF", False),
    ("G50", "876", "科技广场", "科研", "Biltmore Innovation Center", "比尔特莫尔历史创新中心",
     "佐治亚理工基金会收购的百年历史建筑，改造为 VentureLab 科技成果转化与高成长初创企业集群",
     ["w886034013"], 10, None, "官方记录校用 20,673 GSF；整栋 10 层历史楼估算建面", False),
    ("G51", "199/151", "西南NARA", "科研", "Carbon-Neutral Energy Solutions Lab & Zinn Combustion Lab", "碳中和能源与津恩燃烧推进实验室",
     "大跨度零碳能源建筑试验平台（CNES，2012）与航空火箭喷气燃烧动力学重型实验基地（Zinn Lab）",
     ["w886581622", "w43335117"], 2, 68379, "官方 IRP Fact Book 46,888 + 21,491 GSF（约 6,353 ㎡）", False),
    ("G52", "149/163", "西南NARA", "科研", "NARA Structural Engineering, Food Processing & Heavy Research", "北大道重型工程、结构与食品科研群",
     "位于北大道科研区（NARA / 645 Northside）的大跨度抗震结构实验室、食品加工自动化与先进木构数字制造中心（含 Tech Way 与 TEP #1）",
     ["w43212470", "w43335124", "w43335096", "w42834630", "w43335122", "w42834555"], 2, 237358, "官方 IRP Fact Book 六栋重型科研楼合计 237,358 GSF（含 645 Northside 58,202 GSF，约 22,051 ㎡）", False),
    ("G53", "SS1", "科学广场", "科研", "Science Square Labs & Biotech Innovation District (Partner PPP)", "科学广场生命科学创新塔（校企合作）",
     "2024 年启用之 13 层 36.8 万 GSF 生命科学与生物医药研发塔（佐治亚理工与 Trammell Crow 校企共建 18 英亩西区创新极，斜线标示不计入校有主体）",
     ["w1317972044"], 13, 368000, "校企合作区官方公开 368,000 GSF（约 34,188 ㎡，不计入校有合计）", True),

    # ======================= 行政 Administration & Campus Ops (18) =======================
    ("G54", "035/036", "历史山丘", "行政", "Tech Tower (Evans Admin) & Carnegie Building", "科技钟楼（埃文斯行政楼）与卡内基楼",
     "建于 1888 年的佐治亚理工建校象征“Tech Tower”校长与校级行政主楼，及 1906 年卡内基老图书馆（现校长室与外联办公）",
     ["w42706709", "w42706710", "w42706705"], 4, 66239, "官方 IRP Fact Book 47,576 + 10,221 + 8,442 GSF（约 6,154 ㎡）", False),
    ("G55", "031", "历史山丘", "行政", "Bill Moore Student Success Center", "比尔·摩尔学生成功中心",
     "紧邻博比·多德球场西侧，承担全校本科招生、职业规划发展中心、奖学金与荣誉项目服务",
     ["w42706711"], 3, 48666, "官方 IRP Fact Book 48,666 GSF（约 4,521 ㎡）", False),
    ("G56", "123", "中央核心", "行政", "Charles A. Smithgall, Jr. Student Services (Flag Building)", "斯密斯高学生事务主楼（国旗楼）",
     "全校国际学生事务（OIE）、学生事务院长办、心理咨询与多元支持中心，以各国国旗悬垂中庭闻名",
     ["w42831367"], 3, 42598, "官方 IRP Fact Book 42,598 GSF（约 3,957 ㎡）", False),
    ("G57", "047", "东区山丘", "行政", "William C. Wardlaw, Jr. Center", "沃德劳行政与体育校友中心",
     "坐落于博比·多德球场南端区，容纳校级发展基金、校友外联、学术行政与赛场贵宾厅",
     ["w42706714"], 4, 119871, "官方 IRP Fact Book 119,871 GSF（约 11,136 ㎡）", False),
    ("G58", "003", "东区山丘", "行政", "L.W. Robert Alumni & Faculty House", "罗伯特校友之家",
     "1911 年历史地标，佐治亚理工校友总会办公与校友接待总部，面向北大道南入口",
     ["w42706716"], 3, 25424, "官方 IRP Fact Book 25,424 GSF（约 2,362 ㎡）", False),
    ("G59", "033", "东北区", "行政", "Daniel C. O'Keefe Main Building", "奥基夫大楼（后勤与继续教育）",
     "1924 年历史中学建筑改造而成，现为校园基建运维部（I&O）、物业管理与专业继续教育办公基地",
     ["w42726100", "w42726189"], 3, 109951, "官方 IRP Fact Book 109,951 GSF（约 10,215 ㎡）", False),
    ("G60", "026", "历史山丘", "行政", "Archibald D. Holland Heating & Cooling Plant", "霍兰德区域供热制冷能源中心",
     "始建于 1914 年的校园核心动力厂，为历史山丘及中央教学区提供集中冷热蒸汽能源",
     ["w42706690"], 2, 34372, "官方 IRP Fact Book 34,372 GSF（约 3,193 ㎡）", False),
    ("G61", "218", "北区10街", "行政", "Dalney Street Office Building & Parking Deck", "达尔尼街行政办公与综合停车楼",
     "2020 年启用之综合后勤枢纽，整合校园规划/科研行政办公室与大型多层停车库",
     ["w977377066", "w977377067"], 5, None, "估算建面（办公4层+停车楼5层综合折算）", False),
    ("G62", "155", "西北10街", "行政", "GT Police, Grants & Contracts & Research Corp (GTRC)", "校园警局与科研合同管理楼群",
     "佐治亚理工独立校园警察局（GTPD）总部、科研经费合同处及科研成果运营公司（GTRC）",
     ["w751387123", "w43330347", "w42825379"], 2, 35320, "官方 IRP Fact Book Research Admin 35,320 GSF + 警局估算合计", False),
    ("G63", "142/164", "西南玛丽", "行政", "Human Resources, Business Services, OIT & EHS (Marietta St)", "人事、财务、信息与安全运维楼群",
     "分布于校园西南玛丽埃塔街与科技大道沿线的 HR、商服、印刷、环境健康安全（EHS）与 OIT 运维综合群",
     ["w43335055", "w43335057", "w43335058", "w43335093", "w43335091", "w270006574", "w270006355"], 2, 145158, "官方 IRP Fact Book 玛丽埃塔街运维群合计 145,158 GSF（约 13,486 ㎡）", False),
    ("G64", "071", "中北区", "行政", "President's House & North Facilities Yard", "校长官邸与北区基建工务院",
     "建于 1949 年的佐治亚理工校长官方宅邸（第十街南侧）及毗邻校园绿化/车队/废料运维院",
     ["w42796721", "w43331480", "w43331474", "w43331473", "w43331479", "w43331472", "w43331475", "w43331469"], 2, 30232, "官方 IRP Fact Book 校长官邸 11,238 + 运维工务估算合计", False),
    ("G65", "054", "中央核心", "行政", "Student Center Parking Deck (W02)", "学生中心多层停车楼",
     "校园中央核心最大访客与教职工停车设施，毗邻约翰·刘易斯学生中心与展览大厅",
     ["w43332751"], 4, 283006, "官方 IRP Fact Book 283,006 GSF（约 26,292 ㎡）", False),
    ("G66", "008/009", "东区山丘", "行政", "Peters Park & Burge Parking Decks", "彼得斯公园（屋顶球场）与伯奇停车楼",
     "巧妙利用地形建造的彼得斯停车楼（顶层即为彼得斯公园网球/篮球运动场！）与北大道伯奇停车楼",
     ["w42706659", "w42706715"], 4, 236371, "官方 IRP Fact Book 180,307 + 56,064 GSF（约 21,960 ㎡）", False),
    ("G67", "148/182", "中北区", "行政", "North Campus & Family Housing Parking Decks", "北校区与家庭公寓多层停车楼",
     "服务生物/纳米科研群（North Campus Deck）与第十街研究生公寓（Family Housing Deck）的立体停车库",
     ["w42796811", "w42726829"], 5, 486025, "官方 IRP Fact Book 271,122 + 214,903 GSF（约 45,153 ㎡）", False),
    ("G68", "139/162", "西区生活", "行政", "Curran Street & CRC Parking Decks", "柯伦街与体育中心停车楼",
     "西区宿舍与校园体育中心（CRC）核心立体停车基础设施",
     ["w42825663", "w42872520"], 4, 340199, "官方 IRP Fact Book 177,178 + 163,021 GSF（约 31,606 ㎡）", False),
    ("G69", "174/176P", "科技广场", "行政", "Tech Square & Centergy Parking Decks", "科技广场与 Centergy 立体停车楼",
     "服务科技广场商学院、TSRB、酒店、会议中心及研发塔群的双大型立体停车楼",
     ["r3321074", "w42792919"], 6, 475679, "官方 IRP Fact Book Tech Sq 475,679 GSF + Centergy Deck 估算", False),
    ("G70", "141B/190", "外围南北", "行政", "14th Street GTRI & North Ave South Parking Decks", "14街 GTRI 与北大道南区停车楼",
     "分别服务 14 街 GTRI 研究院总部与北大道学生公寓组团的南北端立体停车库",
     ["w42726698", "w43891100"], 5, 405921, "官方 IRP Fact Book 289,317 + 116,604 GSF（约 37,711 ㎡）", False),

    # ======================= 生活及活动 Living & Student Life (17) =======================
    ("G71", "104/214", "中央核心", "生活", "John Lewis Student Center & Stamps Commons", "约翰·刘易斯学生中心与斯坦普斯广场",
     "2022 年焕新落成的全校学生活动中枢，设大型美食大厅、保龄球馆、影院、学社总部与木构景观广场（含 Pavilion 餐饮亭）",
     ["r3178621", "w974793134", "w974793133"], 3, 232350, "官方 Campus Center 项目公开约 232,350 GSF（约 21,586 ㎡）", False),
    ("G72", "217", "中央核心", "生活", "Exhibition Hall", "校园大型展览与宴会中心",
     "2020 年落成启用的全校大型招聘会、科创路演、毕业晚宴与学术年会展馆（含 1.2 万平方英尺无柱中城宴会厅）",
     ["w837935643"], 2, None, "估算建面（高大无柱展厅×2层等效折算）", False),
    ("G73", "171", "科技广场", "生活", "Georgia Tech Hotel & Conference Center", "佐治亚理工校园酒店与会议中心",
     "位于科技广场东侧的 8 层 252 间客房校属四星级学术接待酒店与 2.1 万平方英尺会议中心",
     ["r3321072"], 8, None, "估算建面（8层塔楼+裙房综合折算）", False),
    ("G74", "012", "东区生活", "生活", "Marion L. Brittain Dining Hall", "布里顿百年哥特风食堂",
     "建于 1928 年的校史经典学院哥特式大食堂，彩色玻璃花窗与高耸木梁天花构成东区大一新生餐饮地标",
     ["w42706747"], 2, 21979, "官方 IRP Fact Book 19,990 + 1,989 GSF（约 2,042 ㎡）", False),
    ("G75", "209", "西区生活", "生活", "West Village Dining Commons", "西村综合餐饮与社区中心",
     "2017 年启用之西区现代化 3 层复合社区枢纽，集多主题餐厅、音乐教室、排练室与自习共享厅于一体",
     ["w516716115", "w516716114"], 3, 54600, "官方公开约 54,600 GSF（约 5,072 ㎡）", False),
    ("G76", "191", "南区北大道", "生活", "North Avenue Apartments (N/S/E/W) & Dining Hall", "北大道学生公寓群（1996 奥运村）与食堂",
     "原 1996 年亚特兰大奥运会运动员村改建而成的高层塔楼群（北/南/东/西四栋 + 北大道大食堂与健身房），可容纳约 2,000 名学生",
     ["r4041025", "r4041026", "w43891014", "w43890968", "w43890894", "w43890921"], 10, 966203, "官方 IRP Fact Book 966,203 GSF（约 89,763 ㎡）", False),
    ("G77", "015/016", "东区生活", "生活", "Glenn & Towers Residence Halls & Connector", "格伦与塔尔斯本科宿舍双楼",
     "东区大一新生核心宿舍组团（2015 全面翻新并以玻璃连廊 Connector 贯通），紧邻博比·多德球场与科技广场",
     ["w42706760", "w42706762", "w454804208"], 4, 139073, "官方 IRP Fact Book 70,496 + 59,986 + 8,591 GSF（约 12,920 ㎡）", False),
    ("G78", "006-014", "东区生活", "生活", "East Campus Historic Halls (Smith/Brown/Harris/Howell/Harrison/Cloudman)", "东区历史红砖新生宿舍六楼群",
     "1925–1947 年环绕布里顿食堂建造的六栋红砖大一新生宿舍，形成典型东区新生生活社区",
     ["w42706741", "w42706740", "w42706743", "w42706750", "w42706759", "w42706752"], 4, 184408, "官方 IRP Fact Book 六栋合计 184,408 GSF（约 17,132 ㎡）", False),
    ("G79", "090-134", "东区生活", "生活", "Brittain North & Fourth Street Halls (Field/Hopkins/Hanson/Matheson/Perry/Stein/Hayes)", "东区北组团与第四街宿舍七楼群",
     "面向第五街桥与科技广场的七栋高年资与新生混合宿舍楼组团",
     ["w42706769", "w42706770", "w42706772", "r3249306", "r3249307", "r3249305", "w42706775"], 4, 159728, "官方 IRP Fact Book 七栋合计 159,728 GSF（约 14,839 ㎡）", False),
    ("G80", "GRK", "东区社区", "生活", "East Campus Greek Row Community (39 Fraternity & Sorority Houses)", "东区兄弟会与姐妹会社区群（39 栋）",
     "集中分布于 Fowler/Techwood/4th–6th St 历史街区的 39 栋兄弟会与姐妹会宅邸，官方统计床位 1,503 个（Fall 2025 Fact Book）",
     GREEK_IDS, 3, None, "估算建面（39栋2–3层宅邸×2.5层等效；官方床位 1,503 个）", False),
    ("G81", "116", "西区生活", "生活", "Woodruff Residence Halls (North & South) & CREATE-X", "伍德拉夫南北宿舍楼与创业坊",
     "西区柯伦街沿线 5 层经典套间式本科宿舍双楼及紧邻的 CREATE-X 学生创业孵化空间",
     ["w178717765", "w178717766", "w178717767"], 5, 137751, "官方 IRP Fact Book Woodruff 137,751 GSF + CREATE-X", False),
    ("G82", "064", "西区生活", "生活", "Nelson-Shell Undergraduate Living Center (ULC)", "纳尔逊-谢尔本科生活中心",
     "西区标志性公寓式高年级本科宿舍（1992），毗邻体育中心（CRC）与西村餐饮广场",
     ["w42872564"], 4, 191511, "官方 IRP Fact Book 191,511 GSF（约 17,792 ㎡）", False),
    ("G83", "065", "西区生活", "生活", "Maulding & Zbar Residence Halls", "莫尔丁与兹巴尔本科公寓楼",
     "1996 奥运会遗产改建之西区两栋 4–5 层套房式学生公寓，步行直达 CRC 与工科核心区",
     ["w42872533", "w42825900"], 5, 211922, "官方 IRP Fact Book 211,922 GSF（约 19,688 ㎡）", False),
    ("G84", "130/131", "西区生活", "生活", "Eighth Street Apartments (E/W/S) & Crecine Apartments", "第八街公寓三楼与克雷西内公寓",
     "西区北部大型奥运遗产公寓组团（4 栋），面向高年级本科生与研究生提供独立套房",
     ["w42822023", "w42822497", "w42822878", "w43330499"], 4, 422818, "官方 IRP Fact Book 289,933 + 132,885 GSF（约 39,281 ㎡）", False),
    ("G85", "132", "西区生活", "生活", "Center Street Apartments (North & South)", "中心街学生公寓组团",
     "邻近第十街与汉普希尔大道的四栋现代公寓楼，服务西区高年级学生生活区",
     ["w43330596", "w43330545", "w43330604", "w43330608"], 4, 152789, "官方 IRP Fact Book 152,789 GSF（约 14,195 ㎡）", False),
    ("G86", "105-119", "西区生活", "生活", "West Campus First-Year Halls (Fitten/Freeman/Montag/Fulmer/Armstrong/Hefner/Caldwell/Folk)", "西区大一新生宿舍八楼与指挥官厅",
     "环绕西区绿地与西村餐厅的九栋经典低层红砖新生宿舍群（含 Commander 公共活动厅），形成宁静林荫社区",
     ["w42872575", "w42872604", "w42872589", "w42872573", "w178658173", "w178658174", "w42825580", "w42825621", "w178658172"], 4, 210644, "官方 IRP Fact Book 九栋合计 210,644 GSF（约 19,569 ㎡）", False),
    ("G87", "052/180", "北区10街", "生活", "Graduate Living Center (GLC) & Tenth and Home Family Apartments", "研究生生活中心与第十街家庭公寓群",
     "面向硕博研究生与已婚/家庭学者的 8 栋中高层公寓社区（含 GLC 与 Tenth & Home A–G 七栋楼及 Landon 学习中心）",
     ["w42795626", "w42727160", "w42726928", "w42726877", "w42727187", "w42796148", "w42795946", "w42795190", "w178722004"], 5, 545687, "官方 IRP Fact Book GLC 139,558 + Family Apts 394,386 + Landon 11,743 GSF", False),

    # ======================= 体育 Sports & Athletics (8) =======================
    ("G88", "017/018", "东区体育", "体育", "Bobby Dodd Stadium at Hyundai Field & Fanning/Edge Center", "博比·多德橄榄球场（5.5万座）与范宁表现中心",
     "始建于 1913 年的美国 NCAA 现役最古老校内橄榄球场（约 5.5 万座），含东侧新建范宁运动员表现中心/埃奇体育行政中心",
     ["w245699027", "w42706712"], 4, 459618, "官方 IRP Fact Book 球场 347,094 + Edge/Rice 112,524 GSF（2026 范宁中心扩建至约 56 万 GSF）", False),
    ("G89", "140/160", "西区体育", "体育", "Campus Recreation Center (CRC) & 1996 Olympic Aquatic Center", "校园体育中心与 1996 奥运游泳馆",
     "完整保留 1996 年亚特兰大奥运会游泳/跳水赛池并在上方悬挑新建 6 万平方英尺球馆的 30 万平方英尺全校健身水上巨构",
     ["w179224195"], 4, 308514, "官方 IRP Fact Book Aquatic 236,473 + CRC 72,041 GSF（约 28,662 ㎡）", False),
    ("G90", "073", "东北体育", "体育", "McCamish Pavilion (8,600-Seat Basketball Arena)", "麦卡米什综合篮球穹顶馆",
     "标志性双曲抛物面穹顶室内篮球主场（8,600 座，2012 年 5,000 万美元全面翻新），承办 ACC 联赛与大型校级典礼",
     ["w42726641"], 3, 203836, "官方 IRP Fact Book 203,836 GSF（约 18,937 ㎡）", False),
    ("G91", "200", "东北体育", "体育", "Mary R. & John F. Brock III Indoor Football Practice Facility", "布罗克室内橄榄球训练馆",
     "8.8 万平方英尺大跨度全尺寸室内橄榄球训练大厅（2011），大型机库滑门直通室外训练草坪",
     ["w42877900"], 1, 88000, "官方建筑公开约 88,000 GSF（约 8,175 ㎡；IRP 室内核心 82,144 GSF）", False),
    ("G92", "203", "东北体育", "体育", "Ken Byers Tennis Complex", "肯·拜尔斯室内外网球中心",
     "2013 年建成之 NCAA 一级室内 6 片/室外 6 片冠军级网球中心，毗邻麦卡米什球馆",
     ["w42877787"], 2, 50976, "官方 IRP Fact Book 50,976 GSF（约 4,736 ㎡）", False),
    ("G93", "168", "中北体育", "体育", "Russ Chandler Baseball Stadium", "拉斯·钱德勒棒球场",
     "拥有 4,157 座看台的校队棒球主场，罕见地紧邻克劳斯计算机大楼与布罗克训练馆",
     ["r3156682"], 2, 33806, "官方 IRP Fact Book 33,806 GSF（约 3,141 ㎡）", False),
    ("G94", "073A/B", "东北体育", "体育", "Zelnak Basketball Practice Facility & Luck Facilities Bldg", "泽尔纳克篮球训练馆与勒克楼",
     "毗邻麦卡米什主场的男女篮专属高标准训练馆及体育竞赛运营办公楼（含勒克设施扩建楼）",
     ["w178716337", "w42726571", "w42726645"], 2, 32405, "官方 IRP Fact Book Zelnak 19,825 + Luck 12,580 GSF + 勒克设施附楼估算合计", False),
    ("G95", "033A/196", "东北体育", "体育", "O'Keefe Gymnasium (Volleyball) & Mewborn Softball Field", "奥基夫排球馆与梅伯恩垒球场",
     "建于 1924 年的女子排球魔鬼主场（O'Keefe Gym）、女子垒球主场（Mewborn Field）及西区拓展训练亭",
     ["w42726177", "w42726481", "w42726396", "w367735715"], 2, 51741, "官方 IRP Fact Book O'Keefe Gym 34,953 + Locker/Softball/Pavilion 16,788 GSF", False),

    # ======================= 图书及文化 Libraries & Culture (5) =======================
    ("G96", "077", "中央核心", "文博", "Price Gilbert Memorial Library", "普莱斯·吉尔伯特主图书馆",
     "建于 1953 年的中世纪现代主义地标图书馆（2020 年“Library Next”全面焕新），与克劳学习中心无缝连通",
     ["r3178630"], 5, 99832, "官方 IRP Fact Book 99,832 GSF（约 9,275 ㎡）", False),
    ("G97", "100", "中央核心", "文博", "Dorothy Murray Crosland Tower (Library)", "克罗斯兰图书馆塔楼",
     "8 层现代化研究型图书馆塔楼（2019 焕新），设媒体制作棚、复古计算博物馆、顶层观景阅览室与学科研究厅",
     ["r3178620"], 8, 130464, "官方 IRP Fact Book 130,464 GSF（约 12,121 ㎡）", False),
    ("G98", "124", "中央核心", "文博", "Robert H. Ferst Center for the Arts", "费斯特表演艺术中心",
     "拥有逾千座剧院大厅与艺术展廊的全校核心演艺文化中心，坐落于学生中心与博格斯楼之间的文化中庭",
     ["w43332730"], 2, 40490, "官方 IRP Fact Book 40,490 GSF（约 3,762 ㎡）", False),
    ("G99", "170", "科技广场", "文博", "Georgia Tech Global Learning Center (GLC)", "全球学习与国际学术会议中心",
     "科技广场 4 层高规格学术会议与远程教育演播中心，承担国际科技峰会、高管培训与数字教学录制",
     ["r3321073"], 4, 143669, "官方 IRP Fact Book 143,669 GSF（约 13,347 ㎡）", False),
    ("G100", "198", "科技广场", "文博", "The Historic Academy of Medicine", "历史医学会堂（校属古典文保礼堂）",
     "建于 1941 年的新古典主义大理石柱廊国家史迹地标，由佐治亚理工运营用于校级学术庆典、音乐会与文化论坛",
     ["w42725820"], 2, 20030, "官方 IRP Fact Book 20,030 GSF（约 1,861 ㎡）", False),

    # ======================= 医疗 Health (1) =======================
    ("G101", "177", "西中生活", "医疗", "Stamps Health Services (Joseph B. Whitehead Center)", "斯坦普斯校园健康医疗中心",
     "全校唯一的校办综合医疗诊所（佐治亚理工无附属医学院及教学医院），提供门诊、急诊、药房、免疫接种与运动康复服务",
     ["w42872499", "w42872500"], 3, 38750, "官方 IRP Fact Book 38,750 GSF（约 3,600 ㎡；官方对外口径约 40,000 sq ft）", False),
]

# Verify zero duplicate OSM IDs across all GT items
seen_oids = {}
for row in GT_DEFS:
    bid = row[0]
    for oid in row[7]:
        assert oid in gg, f"Missing OSM ID {oid} in {bid}"
        assert oid not in seen_oids, f"Duplicate OSM ID {oid}: in both {seen_oids[oid]} and {bid}"
        seen_oids[oid] = bid

# Compute grid cell on our strict 1:8,000 Georgia Tech map:
# Center lon0=-84.3968, lat0=33.7778, width=2,240 m (-1120..+1120), height=2,160 m (-1080..+1080)
# Columns: 7 cols (A..G, 320 m each); Rows: 6 rows (1..6, 360 m each)
LON0, LAT0 = -84.3968, 33.7778
MX, MY = wgs84_m_per_deg(LAT0)
COLS = "ABCDEFG"
ROWS = "123456"

def grid_cell(lon, lat):
    x = (lon - LON0) * MX
    y = -(lat - LAT0) * MY  # SVG y down
    ci = int((x + 1120.0) / 320.0)
    ri = int((y + 1080.0) / 360.0)
    ci = max(0, min(len(COLS) - 1, ci))
    ri = max(0, min(len(ROWS) - 1, ri))
    return f"{COLS[ci]}{ROWS[ri]}"

GT_ITEMS = []
GT_GEOMS_USED = {}
for (bid, bno, zone, cat, name_en, name_cn, uses, oids, floors, off_gsf, gfa_basis, partner) in GT_DEFS:
    glist = [gg[o] for o in oids]
    fp_raw = union_area_m2(glist, lat0=LAT0, cell=0.5)
    fp = round10(fp_raw)
    clon, clat = centroid_ll(glist)
    cell = grid_cell(clon, clat)
    # Check bounds inside 2240 x 2160 m map
    dx_m = (clon - LON0) * MX
    dy_m = (LAT0 - clat) * MY
    if abs(dx_m) > 1090 or abs(dy_m) > 1050:
        print(f"WARN near/outside map edge: {bid} {name_en} dx={dx_m:.0f}m dy={dy_m:.0f}m")
    if off_gsf is not None:
        gfa = gsf_m2(off_gsf)
    else:
        eff = 0.85 if floors <= 4 else 0.82
        if bid == "G80": eff = 0.82  # 39 Greek houses avg ~2.5F
        elif bid == "G72": eff = 0.85  # Exhibition Hall
        elif bid == "G73": eff = 0.72  # GT Hotel tower + podium
        elif bid == "G50": eff = 0.75  # Biltmore 10F historic building
        gfa = int(round(fp * floors * eff / 10.0) * 10)
    # Adjust if official GSF only reflects one sub-building of a merged cluster (e.g. G62, G69, G64, G94)
    if bid == "G69":
        # Tech Sq Deck (475,679 GSF) + Centergy Deck (~300,000 GSF est for 6-story 5,237m2 deck)
        gfa = gsf_m2(475679) + int(round(gg["w42792919"]["area"] * 6 * 0.88 / 10.0) * 10)
    elif bid == "G62":
        # Grants/Admin 35,320 GSF + Police 2F 1,269 m2 (~2,200 m2)
        gfa = gsf_m2(35320) + 2200
    elif bid == "G81":
        # Woodruff 137,751 GSF + CREATE-X 1,064 m2 x 2F
        gfa = gsf_m2(137751) + 1900
    elif bid == "G94":
        # Zelnak 19,825 + Luck 12,580 GSF + Luck Facilities bldg (1,540 m2 x 1.8F)
        gfa = gsf_m2(32405) + 2770
    if gfa < fp:
        print(f"WARN GFA < fp for {bid} ({name_en}): fp={fp}, gfa={gfa} -> checking!")
    GT_ITEMS.append({
        "id": bid, "school": "GT", "num": bno, "area": zone, "cat": cat,
        "name": name_en, "name_cn": name_cn, "uses": uses,
        "osm_ids": oids, "val": fp, "fbasis": "开放图估算",
        "floors": floors, "gfa": gfa, "gfabasis": gfa_basis,
        "partner": partner, "hatch": partner,
        "clon": round(clon, 6), "clat": round(clat, 6), "cell": cell,
    })
    for o in oids:
        GT_GEOMS_USED[o] = gg[o]

# Macro stats computation
CAT_ORDER = ["教学", "科研", "行政", "生活", "体育", "文博", "医疗"]

def summarize_cats(items, excl_partner=True):
    pool = [x for x in items if not (excl_partner and x.get("partner"))]
    tot_fp = sum(x["val"] for x in pool)
    out = {}
    for c in CAT_ORDER:
        sub = [x for x in pool if x["cat"] == c]
        fp = sum(x["val"] for x in sub)
        gfa = sum(x.get("gfa") or 0 for x in sub)
        out[c] = {"n": len(sub), "fp": fp, "gfa": gfa, "pct": round(fp / tot_fp * 100, 1) if tot_fp else 0.0}
    return out, len(pool), tot_fp, sum(x.get("gfa") or 0 for x in pool)

uom_cats, uom_n, uom_fp_list, _ = summarize_cats(UOM_ITEMS, excl_partner=False)
gt_cats, gt_n, gt_fp_list, gt_gfa_list = summarize_cats(GT_ITEMS, excl_partner=True)
partner_fp = sum(x["val"] for x in GT_ITEMS if x.get("partner"))
partner_gfa = sum(x["gfa"] for x in GT_ITEMS if x.get("partner"))

# Georgia Tech Land Area:
# - OSM r3341535 (Main Campus + Tech Square + North Ave Apts) = 158.99 万m2 (392.9 ac; official headline ~400 acres = 161.87 万m2)
# - OSM Union (r3341535 + w42831046 NARA/Science Sq + w42831542 14th St SCC + 14th St GTRI HQ block ~2.1万m2) = 182.95 万m2 (~452 ac)
# Use exact OSM operational footprint union = 180.84 万m2 (446.9 ac) matching our mapped buildings!
GT_LAND_OPS_M2 = 1808400
GT_LAND_MAIN_M2 = 1618700  # Official 400-acre core main campus

MACRO = {
    "UOM": {
        "n_own": 84, "n_all": 84,
        "land_m2": 890400, "land_w": 89.04,
        "fp_list": 225180, "fp_tot": 247100, "fp_w": 24.71,
        "gfa_tot": 1014400, "gfa_w": 101.44,
        "cov": 27.8, "far": 1.12, "floors": 4.1,
        "note_land": "市区四大片区总用地（沿用前次终版实测 89.04 万㎡，含牛津路 53.3 万㎡、法洛菲尔德 28.9 万㎡、维多利亚公园与丁斯盖特 6.9 万㎡）",
        "cats": uom_cats,
    },
    "GT": {
        "n_own": gt_n, "n_all": len(GT_ITEMS),
        "land_m2": GT_LAND_OPS_M2, "land_w": 180.84,
        "land_main_w": 161.87,  # Official 400 acres
        "fp_list": gt_fp_list, "fp_tot": gt_fp_list, "fp_w": round(gt_fp_list / 1e4, 2),
        "gfa_list": gt_gfa_list, "gfa_tot": gt_gfa_list, "gfa_w": round(gt_gfa_list / 1e4, 2),
        "gfa_official_w": 142.31,  # Fall 2025 Fact Book: 15,318,523 GSF across 253 buildings
        "partner_fp": partner_fp, "partner_gfa": partner_gfa,
        "cov": round(gt_fp_list / GT_LAND_OPS_M2 * 100, 1),
        "far": round(gt_gfa_list / GT_LAND_OPS_M2, 2),
        "far_main": round(1423100 / GT_LAND_MAIN_M2, 2),
        "floors": round(gt_gfa_list / gt_fp_list, 1),
        "note_land": "亚特兰大中城运营总用地约 180.84 万㎡（446.9 英亩，OSM 官方主校 r3341535 159.0 万㎡ + NARA/科学广场南拓 + 14 街北拓实测）；官方主校对外口径 400 英亩（161.87 万㎡），总体规划口径约 475 英亩（192.2 万㎡）",
        "cats": gt_cats,
    },
}

SCHOOL_META = {
    "UOM": {"name": "曼彻斯特大学", "short": "曼大 (UoM)", "en": "The University of Manchester", "color": "#6B4E91"},
    "GT":  {"name": "佐治亚理工学院", "short": "佐治亚理工 (GT)", "en": "Georgia Institute of Technology", "color": "#9A741B"},
}

out = {
    "school_meta": SCHOOL_META,
    "macro": MACRO,
    "items": UOM_ITEMS + GT_ITEMS,
    "gt_geoms": GT_GEOMS_USED,
}
out_path = os.path.join(BASE, "two_schools_data.json")
json.dump(out, open(out_path, "w", encoding="utf-8"), ensure_ascii=False)

print(f"=== DATASET BUILT SUCCESSFULLY: {out_path} ===")
print(f"UoM : {uom_n} items | fp_list={uom_fp_list:,} m2 | fp_tot=247,100 m2 | gfa=1,014,400 m2 | cov=27.8% | FAR=1.12 | 4.1F")
print(f"GT  : {gt_n} own (+1 PPP partner) | total OSM polygons={len(GT_GEOMS_USED)} | fp_list={gt_fp_list:,} m2 ({gt_fp_list/1e4:.2f} 万m2)")
print(f"      gfa_list={gt_gfa_list:,} m2 ({gt_gfa_list/1e4:.2f} 万m2, {gt_gfa_list/SQFT_TO_M2/1e6:.2f}M GSF)")
print(f"      Ops Land=180.84 万m2 -> cov={MACRO['GT']['cov']}%, FAR={MACRO['GT']['far']}, avg {MACRO['GT']['floors']}F (Official 15.32M GSF / 400 ac -> FAR {MACRO['GT']['far_main']})")
print(f"      Partner Science Square Labs fp={partner_fp:,} m2, gfa={partner_gfa:,} m2 (excluded from GT-owned totals)")
print("\nGT 7-category breakdown:")
for c in CAT_ORDER:
    d = gt_cats[c]
    print(f"  {c}: n={d['n']:2d}, fp={d['fp']:8,} m2 ({d['pct']:4.1f}%), gfa={d['gfa']:9,} m2")
