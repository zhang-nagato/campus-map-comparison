#!/usr/bin/env python3
"""Build verified, zero-overlap Three-University Campus Dataset:
- Panel 1 (曼大): The University of Manchester (UoM) — verbatim 84 items from prior final project
- Panel 2 (板块 · 匹兹堡奥克兰—松鼠山双校群):
    * University of Pittsburgh (Pitt, Oakland Main Campus): 75 own core buildings + 4 UPMC partner hospitals
    * Carnegie Mellon University (CMU, Pittsburgh Main Campus): 58 own core buildings + 1 under-construction flagship (RKM)

All Pittsburgh building footprints are computed via WGS84 ellipsoidal local-projection shoelace formula
from OpenStreetMap polygons (inner courtyards subtracted, multi-polygon items resolved via 0.5 m grid union
so zero m² is double-counted), rounded to 10 m² (annotated as '开放图估算').
"""
import json
import math
import os
import re

BASE = "/Users/zhangqiyue/Desktop/room/pittsburgh_manchester_work"
PARSED = os.path.join(BASE, "parsed")
UOM_REF_HTML = "/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与哥伦比亚大学_精修版/曼大与哥大校园平面地图对比_精修版.html"
UOM_MERGER_JSON = "/Users/zhangqiyue/Desktop/room/manchester_merger_work/three_schools_data.json"

cat_list = json.load(open(f"{PARSED}/pittsburgh_oakland_cmu_catalog.json"))
pc = {c["id"]: c for c in cat_list}
pg = json.load(open(f"{PARSED}/pittsburgh_oakland_cmu_geoms.json"))

# ---------------------------------------------------------------------------
# 1. Exact WGS84 projection & 0.5 m grid union (zero overlap double-counting)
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

def pip_xy(x, y, poly):
    inside = False
    n = len(poly)
    for i in range(n - 1):
        x1, y1 = poly[i]
        x2, y2 = poly[i + 1]
        if ((y1 > y) != (y2 > y)) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-18) + x1:
            inside = not inside
    return inside

def union_area_m2(geom_list, lat0=40.4435, cell=0.5):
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
# 2. Extract verbatim Manchester 84 items from prior final project
# ---------------------------------------------------------------------------
ref_html = open(UOM_REF_HTML, "r", encoding="utf-8").read()
ref_items = json.loads(re.search(r"const ITEMS = (\[.*?\]);", ref_html, re.S).group(1))
UOM_ITEMS = [dict(x, school="UOM", cluster="M") for x in ref_items if x["id"].startswith("M")]
assert len(UOM_ITEMS) == 84
uom_merger = json.load(open(UOM_MERGER_JSON, "r", encoding="utf-8"))
UOM_MACRO = uom_merger["macro"]["UOM"]

# ---------------------------------------------------------------------------
# 3. Curated University of Pittsburgh (Pitt) & Carnegie Mellon University (CMU) Catalogs
# Format: (id, school, code, zone, cat, name_en, name_cn, uses, osm_ids, floors, official_gfa, gfa_basis, partner)
# ---------------------------------------------------------------------------

PITT_DEFS = [
    # --- 教学 Academic (18) ---
    ("P01", "PITT", "CL", "下校区核心", "教学", "Cathedral of Learning", "学习大教堂（主楼）",
     "42 层哥特复兴式世界第二高教学楼，容纳 Dietrich 文理学院、荣誉学院、31 间“民族教室”（Nationality Rooms）及教研办公",
     ["w30678664"], 42, 57260, "官方公开室内建面约 616,348 sq ft（约 57,260 ㎡）", False),
    ("P02", "PITT", "WWPH", "下校区核心", "教学", "Wesley W. Posvar Hall", "波斯瓦尔大楼",
     "匹大单体建筑面积最大教学楼，容纳社会科学诸系、公共与国际事务研究生院（GSPIA）及教育学院",
     ["w154268802"], 5, 69184, "官方公开 GFA 约 744,695 sq ft（约 69,184 ㎡）", False),
    ("P03", "PITT", "BENDM", "中校区工科", "教学", "Benedum Hall", "贝内德姆工程大楼",
     "斯旺森工程学院（Swanson School of Engineering）总部，含 12 层主塔、工程图书馆、阶梯礼堂与实验大厅",
     ["r15426132"], 10, 38926, "官方公开 GFA 约 419,000 sq ft（约 38,926 ㎡）", False),
    ("P04", "PITT", "LAWRN", "下校区核心", "教学", "David Lawrence Hall", "大卫·劳伦斯教学楼",
     "全校公共阶梯大教室教学中心（含 120/121 大型阶梯讲堂），承载通识与基础大课授课",
     ["w154279114"], 3, None, "估算建面（基底×3层×0.85折算）", False),
    ("P05", "PITT", "LAW", "下校区核心", "教学", "Barco Law Building", "巴科法学院大楼",
     "匹兹堡大学法学院总部，设模拟法庭、Barco 法学图书馆、阶梯讲堂与法律诊所",
     ["w154421553"], 6, None, "估算建面（基底×6层×0.82折算）", False),
    ("P06", "PITT", "SENSQ", "南奥克兰", "教学", "Sennott Square", "森诺特广场教学楼",
     "计算与信息学院（SCI）计算机科学系、心理学系、商学院本科部及底层商业复合大楼",
     ["w154421796"], 6, 23040, "官方公开 GFA 约 248,000 GSF（约 23,040 ㎡）", False),
    ("P07", "PITT", "MERVS", "下校区核心", "教学", "Mervis Hall", "默维斯商学院大楼",
     "约瑟夫·卡茨商学院（Katz Graduate School of Business）总部，设案例教室、金融实验室与商学分馆",
     ["w154377423"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("P08", "PITT", "CHVRN", "中校区理科", "教学", "Chevron Science Center", "雪佛龙科学中心（化学楼）",
     "化学系 15 层高层教学与研究实验塔楼，含 Ashe 大阶梯报告厅、化学分馆及扩建实验室",
     ["w543158319"], 14, 16846, "官方公开约 181,331 sq ft（含扩建，约 16,846 ㎡）", False),
    ("P09", "PITT", "CLAPP", "北奥克兰理科", "教学", "Clapp Hall", "克拉普生物教学楼",
     "生物科学系核心本科教学与阶梯授课大楼，毗邻第五大道生命科学组团",
     ["w154400669"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("P10", "PITT", "LANGY", "北奥克兰理科", "教学", "Langley Hall", "兰利生命科学楼",
     "生物科学系、神经科学系与心理学系主力教学科研楼，内设 Langley 理科图书馆",
     ["w154400674"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("P11", "PITT", "IS", "北奥克兰", "教学", "Information Sciences Building", "信息科学大楼",
     "计算与信息学院（SCI）信息科学系与图书馆学系高层教学办公楼",
     ["w154905396"], 7, None, "估算建面（基底×7层×0.85折算）", False),
    ("P12", "PITT", "THAW", "中校区理科", "教学", "Thaw Hall", "索尔物理楼",
     "物理与天文学系历史主楼，承担本科物理教学实验、地质与地球科学课堂",
     ["w156000475"], 6, None, "估算建面（基底×6层×0.85折算）", False),
    ("P13", "PITT", "OEH", "中校区理科", "教学", "Old Engineering Hall", "旧工程楼",
     "物理与天文学系、Petersen 纳米科学中心及工科历史教学空间",
     ["w156000474"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("P14", "PITT", "EBERL", "中校区理科", "教学", "Eberly Hall", "埃伯利大楼",
     "化学教学实验与文理学院跨学科教学空间（原 Alumni Hall 历史砖石建筑）",
     ["w207294536"], 3, None, "估算建面（基底×3层×0.85折算）", False),
    ("P15", "PITT", "BELLH", "东奥克兰", "教学", "Bellefield Hall", "贝尔菲尔德大楼",
     "社会工作学院、艺术工作室、贝尔菲尔德礼堂及室内辅助健身空间综合楼",
     ["w154108395"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("P16", "PITT", "FALKS", "上校区北", "教学", "Fanny Edel Falk Laboratory School", "福克实验示范学校",
     "匹大教育学院附属 K–8 实验学校，承担基础教育创新示范与师资临床培养",
     ["r23112572"], 3, None, "估算建面（基底×3层×0.82折算）", False),
    ("P17", "PITT", "MUSIC", "北奥克兰", "教学", "Music Building", "音乐系大楼",
     "音乐系排练厅、Theodore Finney 音乐图书馆、民族音乐学与声学教学楼",
     ["w154464647"], 3, None, "估算建面（基底×3层×0.85折算）", False),
    ("P18", "PITT", "GOLD", "南奥克兰", "教学", "Gold Building (3343 Forbes Ave)", "福布斯 3343 教学办公楼",
     "匹大福布斯大道南段延伸教学与院系研究办公楼",
     ["w535398469"], 3, None, "估算建面（基底×3层×0.85折算）", False),

    # --- 科研 Research (8) ---
    ("P19", "PITT", "BSTWR", "医学健康片区", "科研", "Thomas E. Starzl Biomedical Science Tower (BST 1 & 2)", "斯塔泽尔生物医学科研塔（1/2 号塔）",
     "匹大生物医学旗舰双塔，聚焦器官移植、免疫学、癌症生物学与转化医学高通量实验室",
     ["w535446756"], 14, None, "估算建面（基底×14层阶梯塔楼×0.72折算）", False),
    ("P20", "PITT", "BST3", "医学健康片区", "科研", "Biomedical Science Tower 3 (BST3)", "生物医学科研 3 号塔",
     "10 层尖端生物医学研究楼，容纳结构生物学、疫苗中心、生物工程与脑科学平台",
     ["w535446979"], 10, 30658, "官方公开 GFA 约 330,000 sq ft（约 30,658 ㎡）", False),
    ("P21", "PITT", "CRAWF", "北奥克兰理科", "科研", "Crawford Hall", "克劳福德生物科研楼",
     "生物科学系分子生物学、遗传学与神经科学研究实验室大楼",
     ["w154400671"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("P22", "PITT", "LSANX", "北奥克兰理科", "科研", "Life Science Annex", "生命科学实验附楼",
     "连接 Clapp 与 Langley 的生命科学科研实验与仪器平台附楼",
     ["w154400668"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("P23", "PITT", "ALLEN", "中校区理科", "科研", "Allen Hall", "艾伦物理科研楼",
     "物理与天文学系研究实验楼及匹兹堡量子研究所（PQI）核心实验空间",
     ["w154664983"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("P24", "PITT", "VNGRF", "中校区理科", "科研", "Van de Graaff Building", "范德格拉夫核物理楼",
     "核物理与粒子研究历史实验室建筑（紧邻 Allen Hall）",
     ["w207294546"], 3, None, "估算建面（基底×3层×0.85折算）", False),
    ("P25", "PITT", "SRCC", "中校区理科", "科研", "Space Research Coordination Center (SRCC)", "空间研究协调中心",
     "天体物理、地质行星科学与高性能计算交叉科研楼",
     ["w156000476"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("P26", "PITT", "MURD", "南奥克兰", "科研", "Murdoch Building (LRDC — 3420 Forbes Ave)", "默多克大楼（学习研究与发展中心新址）",
     "2019 年竣工 8 层大楼，匹大承租高层作为学习研究与发展中心（LRDC）与教育认知科研总部",
     ["w1054312730"], 7, 7525, "官方公开校方承租约 81,000 sq ft（全楼 95,000 sq ft）", False),

    # --- 医疗及医学 Medicine & Health Sciences (7 own) ---
    ("P27", "PITT", "SCAIF", "医学健康片区", "医疗", "Alan Magee Scaife Hall (School of Medicine)", "斯凯夫医学院主楼（含西翼扩建）",
     "匹兹堡大学医学院旗舰总部，含 2024 年竣工之 11 万平方英尺西翼扩建、Falk 医学图书馆与临床解剖中心",
     ["w535446758"], 11, None, "估算建面（基底×11层含西翼×0.82折算）", False),
    ("P28", "PITT", "SALK", "医学健康片区", "医疗", "Salk Hall, Salk Pavilion & Annex", "索尔克大楼群（口腔与药学院）",
     "口腔医学院与药学院核心楼群（脊髓灰质炎疫苗诞生地，含 8 万平方英尺 Salk Pavilion 科研扩建）",
     ["w535446762", "w1449439654", "w1447759062"], 6, None, "估算建面（三翼零重叠并集×6层×0.80折算）", False),
    ("P29", "PITT", "PUBHL", "医学健康片区", "医疗", "Public Health Complex (Parran, Crabtree & Lab Pavilion)", "公共卫生学院综合楼群",
     "公共卫生学院主楼群（含 Crabtree 楼与新建实验楼翼），承担流行病学、生物统计与环境健康教研",
     ["w154945606", "w505861382", "w154945603"], 7, 31308, "官方公开综合改造与扩建规模约 337,000 sq ft（约 31,308 ㎡）", False),
    ("P30", "PITT", "VICTO", "医学健康片区", "医疗", "Victoria Building (School of Nursing)", "维多利亚护理学院大楼",
     "全美顶尖护理学院总部，设高仿真临床护理技能模拟实验室与护理科研中心",
     ["w313645798"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("P31", "PITT", "SHRS", "医学健康片区", "医疗", "School of Health & Rehabilitation Sciences (3396 Fifth)", "健康与康复科学学院新大楼",
     "第五大道新建 11 层健康与康复科学学院（SHRS）旗舰教学与康复临床大楼",
     ["w1537282110"], 11, None, "估算建面（基底×11层×0.82折算）", False),
    ("P32", "PITT", "FRTOW", "南奥克兰", "医疗", "Forbes Tower", "福布斯塔（康复科学与健康办公）",
     "健康与康复科学学院（SHRS）传统教学、临床训练与医学支持高层办公楼",
     ["r4727214"], 8, None, "估算建面（基底×8层×0.82折算）", False),
    ("P33", "PITT", "MDART", "医学健康片区", "医疗", "Medical Arts Building", "医学艺术大楼",
     "第五大道医学院临床科室、门诊教学与医学继续教育办公楼",
     ["w240900037"], 5, None, "估算建面（基底×5层×0.85折算）", False),

    # --- 行政 Administration & Support (13) ---
    ("P34", "PITT", "ALUM", "下校区核心", "行政", "Alumni Hall", "校友大厅（招生与资助总部）",
     "新古典历史建筑（原共济会圣殿），现为本科招生办、资助办、校友总会与大型礼堂",
     ["w154203128"], 5, None, "估算建面（基底×5层×0.82折算）", False),
    ("P35", "PITT", "THACK", "中校区核心", "行政", "Thackeray Hall", "萨克雷行政教务楼",
     "校级教务注册处（Registrar）、数学系及本科生学籍事务核心行政办公楼",
     ["w154664992"], 7, None, "估算建面（基底×7层×0.85折算）", False),
    ("P36", "PITT", "GSCC", "中校区核心", "行政", "Gardner Steel Conference Center", "加德纳·斯蒂尔会议中心",
     "校级学术会议、管理培训与大学政务接待中心",
     ["w154664987"], 2, None, "估算建面（基底×2层×0.85折算）", False),
    ("P37", "PITT", "BELLT", "北奥克兰", "行政", "Bellefield Towers", "贝尔菲尔德行政塔楼",
     "校级行政管理、大学计算信息服务（Pitt IT）与职能部门办公楼",
     ["w104205387"], 8, None, "估算建面（基底×8层×0.85折算）", False),
    ("P38", "PITT", "CRAIG", "东奥克兰", "行政", "Craig Hall (200 S. Craig St)", "克雷格行政楼",
     "南克雷格街校属行政、科研管理与职能部门办公楼（毗邻 CMU 克雷格廊道）",
     ["w154387896"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("P39", "PITT", "LOEFF", "南奥克兰", "行政", "Loeffler Building", "洛夫勒办公楼",
     "校级行政支持、研究服务与院系延伸办公楼",
     ["w240900054"], 3, None, "估算建面（基底×3层×0.85折算）", False),
    ("P40", "PITT", "VALE", "南奥克兰", "行政", "Parkvale Building & Annex", "帕克维尔办公楼及附楼",
     "大学行政事务、公共关系与校务职能办公双楼",
     ["w535897445", "w1450679447"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("P41", "PITT", "OXFRD", "南奥克兰", "行政", "Oxford Building (3501 Forbes Ave)", "牛津办公楼",
     "福布斯大道校属行政办公、学术支持与医学院行政机构用房",
     ["w535897618"], 6, None, "估算建面（基底×6层×0.85折算）", False),
    ("P42", "PITT", "IROQU", "南奥克兰", "行政", "Iroquois Building (3600 Forbes Ave)", "易洛魁综合办公楼",
     "福布斯大道 6 层校属与合作机构综合办公及底层服务商业大楼",
     ["w240900043"], 6, None, "估算建面（基底×6层×0.85折算）", False),
    ("P43", "PITT", "UPSB", "南奥克兰", "行政", "University Public Safety Building", "校园公共安全与警务楼",
     "匹兹堡大学警察局（Pitt Police）总部及全校应急安防调度中心",
     ["w535897030"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("P44", "PITT", "EURKA", "南奥克兰", "行政", "Eureka Building", "尤里卡办公楼",
     "福布斯大道校属后勤管理与行政支持办公楼",
     ["w535897057"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("P45", "PITT", "CHDEV", "北奥克兰东", "行政", "University Child Development Center", "大学儿童发展托育中心",
     "匹大教职工与学生子女学前托育、幼儿教育研究与家庭支持中心",
     ["w545283446"], 3, None, "估算建面（基底×3层×0.85折算）", False),
    ("P46", "PITT", "STEAM", "上校区西", "行政", "Carrillo Street Steam & Chilled Water Plants", "校园集中供能与冷水能源站",
     "保障匹大奥克兰主校区与医学片区集中供冷与蒸汽能源供应的后勤基础设施群",
     ["w1539164754", "w810153125"], 2, None, "估算建面（能源厂房×2层×0.80折算）", False),

    # --- 生活及活动 Living & Student Life (18) ---
    ("P47", "PITT", "WPU", "下校区核心", "生活", "William Pitt Union", "威廉·匹特学生活动中心",
     "1898 年申利酒店改建的旗舰学生会，设大宴会厅、社团总部、礼堂与 Nordy's Place 休闲区",
     ["w154245869"], 9, 16165, "官方/建筑资料公开约 174,000 sq ft（约 16,165 ㎡）", False),
    ("P48", "PITT", "OSC", "中校区核心", "生活", "O'Hara Student Center", "奥哈拉学生活动中心",
     "中校区学生活动副中心，设大舞厅、社团会议室与餐饮社交空间",
     ["w154664990"], 3, None, "估算建面（基底×3层×0.85折算）", False),
    ("P49", "PITT", "UCLUB", "中校区核心", "生活", "University Club", "大学俱乐部",
     "历史性教职工俱乐部，设校级餐饮接待厅、学术宴会空间、露台与健身中心",
     ["w154664986"], 7, None, "估算建面（基底×7层×0.82折算）", False),
    ("P50", "PITT", "USOF", "下校区核心", "生活", "University Store on Fifth", "第五大道大学书店",
     "匹大官方旗舰校园书店、教材中心与校名文创零售服务楼",
     ["w535897008"], 2, None, "估算建面（基底×2层×0.85折算）", False),
    ("P51", "PITT", "TOWRS", "下校区核心", "生活", "Litchfield Towers (Towers A, B, C & Eatery)", "利奇菲尔德三塔学生宿舍",
     "三座 16–22 层标志性圆柱塔楼（约 1,800 新生床位）与底部 58,695 sq ft The Eatery 主食堂基座",
     ["w535897027"], 13, None, "估算建面（三座高层圆塔+2层大基座等效 13 层×0.62 折算）", False),
    ("P52", "PITT", "SCHQ", "下校区核心", "生活", "Schenley Quadrangle (Amos, Brackenridge, Bruce, Holland, McCormick)", "申利四合院五栋历史宿舍群",
     "由 5 栋 10–11 层古典砖石学生公寓围合而成的中心宿舍庭院，底层设 Pitt Shop 与泊车服务处",
     ["w154428331", "w154428330", "w154428334", "w154428332", "w154428328"], 10, None, "估算建面（5栋围合宿舍并集×10层×0.85折算）", False),
    ("P53", "PITT", "NORD", "中校区核心", "生活", "Mark A. Nordenberg Hall", "诺登伯格学生宿舍大楼",
     "10 层现代化本科新生宿舍，二层内嵌 26,871 sq ft 学生健康、心理咨询与无障碍服务中心",
     ["w154666270"], 10, 18581, "官方公开 GFA 约 200,000 sq ft（约 18,581 ㎡）", False),
    ("P54", "PITT", "BQGRS", "南奥克兰", "生活", "Bouquet Gardens (Buildings A–J)", "布凯花园学生公寓群（A–J 栋）",
     "南奥克兰 9 栋低层花园式高年级学生套间公寓社区，含内院绿化与生活配套",
     ["w154474787","w154474781","w154474783","w154474791","w154424122","w154424125","w154422016","w154422015","w154476890"],
     4, None, "估算建面（9栋组团零重叠并集×4层×0.85折算）", False),
    ("P55", "PITT", "SUTHD", "上校区", "生活", "Sutherland Hall", "萨瑟兰上校区宿舍楼",
     "上校区荣誉学院与新生双翼大型宿舍（逾 730 床位），内设 The Perch 餐厅与自习廊",
     ["w220389889"], 9, None, "估算建面（基底×9层双翼×0.82折算）", False),
    ("P56", "PITT", "PANTH", "上校区", "生活", "Panther Hall", "黑豹上校区宿舍楼",
     "上校区 10 层现代化套间式本科学生宿舍大楼（约 500 床位）",
     ["w343503082"], 10, None, "估算建面（基底×10层×0.85折算）", False),
    ("P57", "PITT", "IRVIS", "上校区", "生活", "K. Leroy Irvis Hall", "欧维斯上校区宿舍楼",
     "上校区 9 层高年级套间式学生宿舍大楼",
     ["w543156473"], 9, None, "估算建面（基底×9层×0.85折算）", False),
    ("P58", "PITT", "LOTHP", "医学健康片区", "生活", "Lothrop Hall", "洛斯罗普高层宿舍楼",
     "紧邻 UPMC 医院群的 13 层单人间学生公寓，设护理与医学健康住宿学习社区",
     ["w154945605"], 13, None, "估算建面（基底×13层×0.85折算）", False),
    ("P59", "PITT", "RUSKN", "北奥克兰", "生活", "Ruskin Hall", "拉斯金学生公寓",
     "北奥克兰 9 层历史砖石高年级公寓式学生宿舍楼",
     ["w154400675"], 9, None, "估算建面（基底×9层×0.85折算）", False),
    ("P60", "PITT", "PAVLN", "南奥克兰", "生活", "Forbes Hall (Forbes Pavilion)", "福布斯学生宿舍（福布斯馆）",
     "福布斯大道 6 层新生宿舍楼与大学交通泊车服务部",
     ["w535897431"], 6, None, "估算建面（基底×6层×0.85折算）", False),
    ("P61", "PITT", "DSAC", "上校区西", "生活", "Darragh Street Apartment Complex", "达拉街医学研究生公寓",
     "专供医学院、牙医学院与健康科学研究生居住的达拉街双组团公寓社区",
     ["w535446764", "w535446767"], 4, None, "估算建面（双组团×4层×0.85折算）", False),
    ("P62", "PITT", "FRAT", "上校区", "生活", "Fraternity Housing Complex", "上校区兄弟会住宿组团",
     "位于上校区坡地多栋学生兄弟会联排住宿住宅楼群",
     ["w535864555", "w535864398", "w535864397", "w535864399"], 2, None, "估算建面（4栋×2层×0.85折算）", False),
    ("P63", "PITT", "FBCRG", "东/南奥克兰", "生活", "Forbes-Craig, Bates Hill & Oakwood Apartments", "校属高年级学生公寓组团",
     "含福布斯-克雷格公寓、贝茨山公寓与奥克伍德学生公寓三处校属居住楼",
     ["w810153981", "w533711431", "w154536949"], 4, None, "估算建面（三楼合算×4层×0.85折算）", False),
    ("P64", "PITT", "MAYFL", "北奥克兰", "生活", "The Mayflower & Centre Apartments (Pitt Housing)", "五月花校属学生公寓",
     "北迪斯里奇街匹大校属高年级学生公寓住宅楼",
     ["w104205386"], 3, None, "估算建面（基底×3层×0.85折算）", False),

    # --- 体育 Sports & Athletics (7) ---
    ("P65", "PITT", "PCNTR", "上校区体育", "体育", "Petersen Events Center ('The Pete')", "彼得森体育活动中心",
     "12,500 座 NCAA 一级男女篮主场馆、毕业典礼大馆及 Baierl 学生健身中心",
     ["w154420417"], 4, 39948, "官方公开总建面约 430,000 sq ft（约 39,948 ㎡）", False),
    ("P66", "PITT", "VHT", "上校区体育", "体育", "Victory Heights Arena & Sports Performance Center", "胜利高地竞技馆与体能中心",
     "2025–2026 年落成之 3,600 座排球/摔跤/体操主场馆及 21,000+ sq ft 高性能体能训练中心",
     ["w1537228573"], 3, 22297, "官方公开总建面约 240,000 sq ft（约 22,297 ㎡）", False),
    ("P67", "PITT", "RECWC", "中校区核心", "体育", "Campus Recreation and Wellness Center", "校园体育健身与健康中心",
     "2025 年启用之 9 层旗舰学生体育健康综合体，含室内泳池、球场、攀岩墙、缓跑道与营养康体区",
     ["w1537228572"], 9, 25084, "官方公开总建面约 270,000 sq ft（约 25,084 ㎡）", False),
    ("P68", "PITT", "TREES", "上校区体育", "体育", "Trees Hall", "特里斯综合体育馆",
     "大型综合室内体育场馆，设奥林匹克标准游泳馆、体操馆、球类馆与体育教学设施",
     ["r16453998"], 3, None, "估算建面（大跨体育馆×2.5层等效×0.85折算）", False),
    ("P69", "PITT", "COST", "上校区体育", "体育", "Charles L. Cost Sports Center", "科斯特室内运动中心",
     "大跨度全天候室内草坪训练馆与多功能田径球类训练中心",
     ["w51384177"], 2, None, "估算建面（大跨训练馆×1.4层等效）", False),
    ("P70", "PITT", "FHOUS", "上校区体育", "体育", "Fitzgerald Field House", "菲茨杰拉德体育馆",
     "1951 年建成的历史性室内田径、摔跤与多项目大学代表队竞技场馆",
     ["w316624361"], 2, None, "估算建面（大跨度竞技馆×1.6层等效）", False),
    ("P71", "PITT", "DOME", "上校区体育", "体育", "Pitt Sports Dome & Petersen Sports Complex Support", "气膜运动穹顶与彼得森运动场配套楼",
     "全天候充气穹顶训练馆与彼得森室外棒球/垒球/足球综合运动场配套功能楼（不含室外露天草坪）",
     ["w810153739", "w810151888"], 1, None, "估算建面（单层大跨气膜+2层配套楼）", False),

    # --- 图书及文化 Libraries & Culture (4) ---
    ("P72", "PITT", "HLMAN", "下校区核心", "文博", "Hillman Library", "希尔曼中央图书馆",
     "匹大中央主图书馆，近年完成全面焕新改造，设数字学术实验室、特藏部与 24 小时研习区",
     ["w121060908"], 5, 22297, "官方公开约 240,000 sq ft（约 22,297 ㎡）", False),
    ("P73", "PITT", "FKART", "下校区东", "文博", "Frick Fine Arts Building & University Art Gallery", "弗里克美术馆与艺术史大楼",
     "意大利文艺复兴回廊式文化地标，设大学美术馆、Frick 美术图书馆、艺术史系与音乐厅",
     ["w810149910"], 2, None, "估算建面（回廊式建筑×2层×0.85折算）", False),
    ("P74", "PITT", "STEPH", "下校区核心", "文博", "Stephen Foster Memorial", "斯蒂芬·福斯特纪念剧院",
     "哥特式校园演艺剧院（含 Charity Randall 与 Henry Heymann 两座剧场）及美国音乐博物馆",
     ["w121051329"], 3, None, "估算建面（剧院高空间×2.5层等效）", False),
    ("P75", "PITT", "HEINZ", "下校区核心", "文博", "Heinz Memorial Chapel", "亨氏纪念礼拜堂",
     "法国哥特式校园纪念礼拜堂，以 73 英尺高彩绘花窗玻璃、管风琴音乐会与校园典礼闻名",
     ["w30678681"], 2, None, "估算建面（高大教堂空间×1.5层等效）", False),

    # --- 合作教学医院 UPMC Partner Teaching Hospitals (4, partner=True, hatched, NOT counted in Pitt n_own) ---
    ("P76", "PITT", "PRESB", "UPMC合作医学", "医疗", "UPMC Presbyterian Hospital (Partner Teaching Hospital)", "UPMC 长老会教学医院（合作医院）",
     "UPMC 旗舰教学与创伤中心，与匹大医学院、Scaife Hall 及 BST 紧密联动（非校有，仅作教学合作参照）",
     ["r11159774"], 12, None, "合作医疗机构（不计入匹大校有基底与建面合计）", True),
    ("P77", "PITT", "MONF", "UPMC合作医学", "医疗", "UPMC Montefiore Hospital (Partner Teaching Hospital)", "UPMC 蒙特菲奥里教学医院（合作医院）",
     "UPMC 器官移植与临床神经科学教学医院（非校有，仅作教学合作参照）",
     ["w313645797"], 12, None, "合作医疗机构（不计入匹大校有基底与建面合计）", True),
    ("P78", "PITT", "TDH", "UPMC合作医学", "医疗", "UPMC Western Psychiatric Hospital (Thomas Detre Hall)", "UPMC 西部精神医学医院（合作医院）",
     "全美顶尖精神医学诊疗与匹大精神医学系联合教研中心（非校有，仅作教学合作参照）",
     ["w340371016"], 14, None, "合作医疗机构（不计入匹大校有基底与建面合计）", True),
    ("P79", "PITT", "FALKC", "UPMC合作医学", "医疗", "Falk Medical Building & UPMC Eye & Ear Institute", "福克临床大楼与眼耳研究所（合作医疗）",
     "UPMC 门诊临床教学与眼耳专科医疗研究双楼（非校有，仅作教学合作参照）",
     ["w535446759", "w810081482"], 6, None, "合作医疗机构（不计入匹大校有基底与建面合计）", True),
]

CMU_DEFS = [
    # --- 教学 Academic (15) ---
    ("C01", "CMU", "TEP", "福布斯北/泰珀", "教学", "David A. Tepper Quadrangle (Tepper Building)", "泰珀商学院综合大楼",
     "2018 年落成的商学院旗舰大楼，融汇商科课堂、Swartz 创业中心、Simmons 礼堂与全校迎新中庭",
     ["w583510520"], 5, 29264, "官方公开 GFA 约 315,000 sq ft（约 29,264 ㎡）", False),
    ("C02", "CMU", "DH", "主轴草坪/The Mall", "教学", "Doherty Hall", "多尔蒂理工主楼",
     "梅隆理学院化学、化学工程与材料科学核心教学与实验主楼（The Mall 北翼经典建筑）",
     ["w27574545"], 4, 20128, "官方设施台账公开 216,656 GSF（约 20,128 ㎡）", False),
    ("C03", "CMU", "BH", "主轴草坪/The Mall", "教学", "Baker Hall", "贝克人文社科主楼",
     "迪特里希人文与社会科学学院（Dietrich College）旗舰总部，沿 The Mall 南侧延展的经典 Beaux-Arts 教学长楼",
     ["w27590907"], 4, 14864, "据官方 Baker+Porter 合计 281,000 GSF 按基底比例拆分估算", False),
    ("C04", "CMU", "PH", "主轴草坪/The Mall", "教学", "Porter Hall", "波特工程与人文大楼",
     "土木与环境工程、机械工程与人文社科经典阶梯教学主楼（与 Baker Hall 线性相连）",
     ["w27549961"], 4, 11241, "据官方 Baker+Porter 合计 281,000 GSF 按基底比例拆分估算", False),
    ("C05", "CMU", "WEH", "西区理工", "教学", "Wean Hall", "韦恩大楼（计算机与数理）",
     "8 层标志性粗野主义理工教学主楼，容纳计算机科学、数学、物理系及 7500 大阶梯讲堂",
     ["r21724639"], 8, 27406, "市政规划文件公开约 295,000 GSF（约 27,406 ㎡）", False),
    ("C06", "CMU", "HBH", "西区/福布斯", "教学", "Hamburg Hall", "汉堡大楼（海因茨学院）",
     "海因茨信息系统与公共政策学院（Heinz College）总部大楼（原 1914 年美国矿业局历史建筑）",
     ["w27591096"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("C07", "CMU", "HH", "西区峡谷工科", "教学", "Hamerschlag Hall", "哈默施拉格工程主楼",
     "电子与计算机工程（ECE）历史旗舰教学实验大楼，以 Hornbostel 古典圆顶塔楼为标志",
     ["w27551077"], 5, 10673, "官方设施台账公开 114,881 GSF（约 10,673 ㎡）", False),
    ("C08", "CMU", "CFA", "中轴/The Cut", "教学", "College of Fine Arts (CFA)", "美术学院历史主楼",
     "建筑系、艺术系、音乐系与戏剧系旗舰圣殿，设 Kresge 音乐厅、彩绘大中庭与设计评图工作室",
     ["w27591225"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("C09", "CMU", "MM", "东中轴", "教学", "Margaret Morrison Carnegie Hall", "玛格丽特·莫里森设计大楼",
     "设计学院（School of Design）、建筑工作室与跨学科人文艺术历史教学大楼",
     ["w27591314"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("C10", "CMU", "POS", "南中轴", "教学", "Posner Hall", "波斯纳教学大楼",
     "原商学院主楼，现承载工程学院跨学科课堂、人文教学与学术会议空间（毗邻 Posner 珍本中心）",
     ["w27591241"], 3, None, "估算建面（基底×3层×0.85折算）", False),
    ("C11", "CMU", "HOA", "南中轴", "教学", "Hall of the Arts", "艺术工坊大楼",
     "美术学院雕塑、数字制作、版画与跨媒体艺术教学工作室综合楼",
     ["w1002857138"], 3, None, "估算建面（基底×3层×0.85折算）", False),
    ("C12", "CMU", "SH", "西区峡谷工科", "教学", "Alan Magee Scaife Hall (Mechanical Engineering)", "新斯凯夫机械工程大楼",
     "2023 年全新重建落成的机械工程系总部，设尖端机器人/力学教学实验室与高架峡谷景观廊",
     ["w27550292"], 5, 7897, "官方公开 GFA 约 85,000 sq ft（约 7,897 ㎡）", False),
    ("C13", "CMU", "AN", "西区峡谷工科", "教学", "ANSYS Hall", "ANSYS 工程仿真创客大楼",
     "2019 年建成之 4 层工程仿真与跨学科创客制造工坊教学楼",
     ["w1001941217"], 4, 3345, "官方公开 GFA 约 36,000 GSF（约 3,345 ㎡）", False),
    ("C14", "CMU", "INI", "克雷格街廊道", "教学", "Information Networking Institute (4616 Henry St)", "信息网络研究所（INI）",
     "工程学院信息网络、网络安全与移动互联网研究生教学办公楼",
     ["w44156184"], 3, None, "估算建面（基底×3层×0.85折算）", False),
    ("C15", "CMU", "EDS", "西区理工", "教学", "Smith Hall", "史密斯大楼",
     "计算机科学学院（SCS）与机器人交叉课程教学研讨及系部办公楼",
     ["w27591104"], 3, None, "估算建面（基底×3层×0.85折算）", False),

    # --- 科研 Research (10 own) ---
    ("C16", "CMU", "MI", "第五大道/西翼", "科研", "Mellon Institute", "梅隆科学研究所",
     "62 根巨型爱奥尼列柱新古典地标，容纳梅隆理学院前沿化学/生物实验室及匹兹堡超算中心（PSC，与匹大共建）",
     ["r20147694"], 6, 32629, "官方设施台账公开 351,216 GSF（约 32,629 ㎡）", False),
    ("C17", "CMU", "SEI", "第五大道/西翼", "科研", "Software Engineering Institute (SEI)", "软件工程研究所",
     "美国联邦资助研发中心（FFRDC），聚焦关键任务软件工程与 CERT 国家级网络安全研究",
     ["w44150733"], 5, None, "估算建面（基底×5层×0.82折算）", False),
    ("C18", "CMU", "GHC", "中轴/西区核心", "科研", "Gates & Hillman Centers (School of Computer Science)", "盖茨与希尔曼计算机科学中心",
     "全球排名顶尖的计算机科学学院（SCS）旗舰教研综合体，含标志性螺旋斜坡中庭、AI 实验室与 Rashid 礼堂",
     ["r21724636", "r21724638", "r21724637"], 6, 20160, "官方公开 GFA 约 217,000 sq ft（约 20,160 ㎡）", False),
    ("C19", "CMU", "NSH", "西区理工", "科研", "Newell-Simon Hall", "纽厄尔—西蒙机器人大楼",
     "世界闻名的机器人研究所（Robotics Institute）、人机交互研究所与语言技术科研主楼",
     ["w27551590"], 6, 15050, "官方规划公开约 162,000 GSF（约 15,050 ㎡）", False),
    ("C20", "CMU", "CIC", "西区/福布斯", "科研", "Mehrabian Collaborative Innovation Center (CIC)", "梅赫拉比安协同创新中心",
     "产学研深度融合科研大楼，容纳跨学科研究实验室、科技巨头联合研发点及地下/裙房车库",
     ["w27591069"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("C21", "CMU", "TCS", "克雷格街廊道", "科研", "Tata Consultancy Services (TCS) Hall", "TCS 前沿计算科研大楼",
     "2021 年建成之软件与社会系统系（S3D）、数据科学与数字创新旗舰科研大楼",
     ["w946491335"], 5, 8268, "官方公开 GFA 约 89,000 sq ft（约 8,268 ㎡）", False),
    ("C22", "CMU", "SC", "西区峡谷工科", "科研", "Scott Hall", "斯科特前沿工程与纳米大楼",
     "2015 年落成，容纳生物医学工程系、能源创新研究所及 10,000 sq ft Claire & John Bertucci 纳米洁净室",
     ["r13441031"], 5, 11148, "官方公开 GFA 约 120,000 sq ft（约 11,148 ㎡）", False),
    ("C23", "CMU", "REH", "西区峡谷工科", "科研", "Roberts Engineering Hall", "罗伯茨材料与工程科研楼",
     "材料科学与工程、先进制造及跨学科工科研究实验综合楼",
     ["w27590641"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("C24", "CMU", "RA", "第五大道/西翼", "科研", "Rand Building (4570 Fifth Ave)", "兰德大楼（科研与信息延伸）",
     "第五大道 6 层校产科研与软件工程延伸办公楼（紧邻 SEI 与梅隆研究所）",
     ["w44150736"], 6, None, "估算建面（基底×6层×0.85折算）", False),
    ("C25", "CMU", "FRB", "克雷格街廊道", "科研", "4615 Forbes Ave (CTTEC Tech Transfer)", "技术转移与企业孵化大楼（福布斯 4615 号）",
     "大学技术转移与企业孵化中心（CTTEC）总部及产学研商业化支持办公楼",
     ["w44157444"], 3, None, "估算建面（基底×3层×0.85折算）", False),

    # --- 行政 Administration & Operations (11) ---
    ("C26", "CMU", "WH", "中轴/福布斯", "行政", "Warner Hall", "沃纳行政主楼",
     "校长与教务长办公室、本科招生办、The Hub 综合学生事务中心等全校行政中枢",
     ["w27574704"], 6, 4257, "官方设施台账公开约 45,823 GSF（约 4,257 ㎡）", False),
    ("C27", "CMU", "CYH", "中轴/福布斯", "行政", "Cyert Hall", "赛尔特信息技术大楼",
     "大学计算信息服务总部（Computing Services）、核心机房与国际教育办公室（OIE）",
     ["w27574718"], 3, None, "估算建面（基底×3层×0.85折算）", False),
    ("C28", "CMU", "FM", "西区/边界街", "行政", "Facilities Management Services Building (FMS)", "校园设施管理服务大楼",
     "校园基建维护、能源运行、安全合规与后勤服务调度中心",
     ["w27590940"], 3, None, "估算建面（基底×3层×0.85折算）", False),
    ("C29", "CMU", "3SC", "克雷格街廊道", "行政", "300 South Craig Street (Police & HR)", "南克雷格 300 号（校园警务与人事）",
     "卡内基梅隆大学警察局（CMU Police）、人力资源部与校务职能办公大楼",
     ["w34262288"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("C30", "CMU", "CA", "克雷格街廊道", "行政", "311 South Craig Street", "南克雷格 311 号行政楼",
     "校属财务、法务与行政支持综合办公楼（含前后双翼）",
     ["w543159680", "w44156182"], 3, None, "估算建面（基底×3层×0.85折算）", False),
    ("C31", "CMU", "4SC", "克雷格街廊道", "行政", "407 & 417 South Craig Street & BAO", "南克雷格 407/417 号行政办公组团",
     "克雷格街商贸与校务延伸办公楼群（含 407/417 S Craig 及 400 S Craig BAO）",
     ["w44157443", "w172661493", "w121054817"], 3, None, "估算建面（三楼合算×3层×0.85折算）", False),
    ("C32", "CMU", "UT", "克雷格街廊道", "行政", "Henry & Winthrop Support Cluster (4516/4620 Henry, 4609 Winthrop, 205 S. Craig)", "亨利街与温思罗普街校务办公组团",
     "大学技术发展办公（4516 Henry）、邮务中心（4620 Henry）、4609 Winthrop 与 205 S. Craig 办公楼群",
     ["w29094259", "w44156183", "w543159704", "w172944549"], 3, None, "估算建面（四楼合算×3层×0.85折算）", False),
    ("C33", "CMU", "MC", "第五大道北", "行政", "4721 Fifth Avenue (CDFD)", "校园规划与设施开发大楼（第五大道 4721 号）",
     "校园设计与设施开发部（CDFD）及 2022 总体规划基建团队总部",
     ["w545283494"], 3, None, "估算建面（基底×3层×0.85折算）", False),
    ("C34", "CMU", "WQ", "第五大道北", "行政", "WQED Building (4802 Fifth Ave)", "WQED 广播与校园媒体大楼",
     "CMU 收购之第五大道原 WQED 公共电视台大楼，用作媒体制作与行政扩展基地",
     ["w544174673"], 3, None, "估算建面（基底×3层×0.82折算）", False),
    ("C35", "CMU", "AH", "莫尔伍德东", "行政", "Alumni House & Bramer House", "校友之家与布拉默办公楼",
     "校友联络接待之家与校园行政/学术支持历史洋楼",
     ["w27630034", "w27643509"], 2, None, "估算建面（两栋×2.5层×0.85折算）", False),
    ("C36", "CMU", "ECG", "东校区/边界街", "行政", "East Campus Garage & FMS Roads/Grounds", "东校区立体停车枢纽与园林基地",
     "校园核心多层立体停车楼（福布斯大道东口）及边界街校园园林养护站",
     ["w27574237", "w878747158", "w878747159"], 5, None, "估算建面（5层停车楼+单层后勤房）", False),

    # --- 生活及活动 Living & Student Life (18) ---
    ("C37", "CMU", "CUC", "中轴东/The Cut", "生活", "Jared L. Cohon University Center", "科洪大学学生活动中心",
     "CMU 占地面积最大综合体：集学生活动、大宴会厅、书店、餐饮、主游泳馆与室内综合健身场于一体",
     ["w27574394"], 3, None, "估算建面（含 2016 年 62,000 sq ft 扩建，基底×3层×0.82折算）", False),
    ("C38", "CMU", "FBA", "东校区北", "生活", "Forbes Beeler Apartments", "福布斯—比勒学生公寓大楼",
     "2023 年启用之东校区现代化高年级学生公寓与 Scotty's Market 校园超市综合楼",
     ["w1203786280"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("C39", "CMU", "MOR", "莫尔伍德/北校区", "生活", "Morewood Gardens & E-Tower", "莫尔伍德花园与 E 塔宿舍群",
     "CMU 规模最大本科新生宿舍综合体（逾 450 床位），含地下学生公共休闲廊",
     ["w544174675", "w1002531075"], 7, None, "估算建面（主楼与 E 塔合算×7层×0.82折算）", False),
    ("C40", "CMU", "GQ", "莫尔伍德东", "生活", "Greek Quad (Morewood & Devon Houses)", "希腊社区七栋学生住宿群",
     "莫尔伍德大道与德文路 7 栋联排兄弟会/姐妹会学生住宅社区",
     ["w27630030","w27630031","w27630032","w27630033","w27630035","w27630242","w27630262"],
     3, None, "估算建面（7栋×3层×0.85折算）", False),
    ("C41", "CMU", "MUD", "莫尔伍德北", "生活", "Mudge House (Buildings A, B, C)", "马奇庄园学生宿舍群",
     "1920 年代法式庄园建筑扩建而成的庭院式大一本科生宿舍（A/B/C 三翼）",
     ["w27591703", "w27591702", "w27591706"], 3, None, "估算建面（三翼×3层×0.85折算）", False),
    ("C42", "CMU", "FAF", "第五大道北", "生活", "Fairfax Apartments", "费尔法克斯高层学生公寓",
     "第五大道 9 层高年级本科与研究生校属公寓楼",
     ["w152567349"], 9, None, "估算建面（基底×9层×0.85折算）", False),
    ("C43", "CMU", "FCL", "第五大道北", "生活", "Fifth and Clyde House", "第五大道—克莱德学生公寓",
     "2022 年落成之 6 层本科生公寓与第五大道邻里活动共享空间",
     ["w1007453778"], 6, None, "估算建面（基底×6层×0.85折算）", False),
    ("C44", "CMU", "RES", "东校区宿舍", "生活", "Resnik House", "雷斯尼克学生宿舍与餐厅",
     "紧邻格斯林体育场的 5 层本科套间宿舍及东区校园餐饮大厅",
     ["w27591352"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("C45", "CMU", "DON", "东校区宿舍", "生活", "Donner House", "唐纳经典新生宿舍",
     "东校区莫里森街西侧标志性 4 层大一本科生宿舍楼",
     ["w27591346"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("C46", "CMU", "HAM", "东校区宿舍", "生活", "Hamerschlag House", "哈默施拉格学生宿舍",
     "东校区山坡经典 4 层本科生宿舍楼",
     ["w27591466"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("C47", "CMU", "STE", "莫尔伍德北", "生活", "Stever House", "斯蒂弗绿色新生宿舍",
     "莫尔伍德北侧 LEED Gold 认证 5 层现代化大一本科宿舍楼",
     ["w27591700"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("C48", "CMU", "ROF", "第五大道北", "生活", "Residence on Fifth", "第五大道学生公寓",
     "第五大道 6 层高年级套间公寓与校园住宿及餐饮服务中心",
     ["w739910512"], 6, None, "估算建面（基底×6层×0.85折算）", False),
    ("C49", "CMU", "WWG", "东校区宿舍", "生活", "West Wing", "西翼学生宿舍楼",
     "紧邻 Cohon 大学中心与格斯林体育场的 4 层高年级学生宿舍楼",
     ["w27591351"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("C50", "CMU", "FIF", "第五大道北", "生活", "Fifth Neville, Clyde, Highland & Neville Apartments", "第五大道—克莱德北侧学生公寓群",
     "含 Fifth Neville、Clyde House、Highland Apartments 及 617 N. Neville 四栋校属公寓",
     ["w545283450", "w545283472", "w545283486", "w545283419"], 4, None, "估算建面（四栋合算×4层×0.85折算）", False),
    ("C51", "CMU", "BOS", "东校区宿舍", "生活", "Boss House & McGill House", "博斯与麦吉尔双子宿舍",
     "东校区莫里森街南侧经典 4 层本科生双子宿舍楼",
     ["w27591450", "w27591456"], 4, None, "估算建面（两栋×4层×0.85折算）", False),
    ("C52", "CMU", "HEN", "东校区宿舍", "生活", "Henderson, Scobell & Welch Houses", "亨德森—斯科贝尔—韦尔奇宿舍群",
     "东校区南坡 3 栋低层社区式与健康主题本科宿舍楼",
     ["w27591488", "w27591482", "w27591484"], 3, None, "估算建面（三栋×3层×0.85折算）", False),
    ("C53", "CMU", "MMA", "东端松鼠山缘", "生活", "Margaret Morrison Apts, Roselawn, Spirit & Woodlawn", "东端莫里森—罗斯劳恩学生公寓组团",
     "含 Margaret Morrison 公寓、Roselawn 联排、Spirit House、Woodlawn 公寓、Tech House 及无障碍服务楼",
     ["w27591681","w27591588","w27591583","w27591593","w27591674","w27591621","w27591602","w27591497","w27591503","w27591646"],
     3, None, "估算建面（十栋低层公寓组团×3层×0.85折算）", False),
    ("C54", "CMU", "SHR", "北奥克兰/克雷格", "生活", "Shirley Apartments & Whitfield Hall", "雪莉学生公寓与惠特菲尔德楼",
     "北迪斯里奇街与克雷格街校属学生公寓与住宅楼",
     ["w44157438", "w44157441"], 3, None, "估算建面（两栋×3层×0.85折算）", False),

    # --- 体育 Sports & Athletics (2) ---
    ("C55", "CMU", "HMC", "南东区体育", "体育", "Highmark Center for Health, Wellness and Athletics", "海马克体育与健康中心",
     "2024 年秋季启用的 CMU 旗舰综合体育、健身训练、学生医疗保健与身心康乐中心（取代旧 Skibo Gym）",
     ["r22228892"], 4, 14864, "官方公开总建面约 160,000 sq ft（约 14,864 ㎡）", False),
    ("C56", "CMU", "GESL", "东校区体育", "体育", "Gesling Stadium Stands & Tartans Pavilion", "格斯林体育场看台与塔坦运动亭",
     "格斯林橄榄球/田径主赛场看台建筑及塔坦活动亭（仅计建筑基底，不含室外人造草坪赛场）",
     ["w220799870", "w1000419332"], 2, None, "估算建面（看台与活动亭×1.5层等效）", False),

    # --- 图书及文化 Libraries & Culture (2) ---
    ("C57", "CMU", "PCA", "中轴/The Cut", "文博", "Purnell Center for the Arts (incl. Miller ICA)", "珀内尔表演艺术中心与米勒美术馆",
     "戏剧学院旗舰剧场综合体（含 Philip Chosky 剧场、黑匣子剧场及 Miller 当代艺术美术馆）",
     ["w27574406"], 4, None, "估算建面（剧院高空间×3.5层等效×0.85折算）", False),
    ("C58", "CMU", "HL", "南中轴/The Mall", "文博", "Hunt Library", "亨特中央图书馆",
     "CMU 旗舰中央图书馆，设 IDeATe 跨学科创客工坊、善本特藏厅与 24 小时研习空间",
     ["w27574204"], 5, None, "估算建面（基底×5层×0.85折算）", False),

    # --- 在建旗舰 Under Construction (1, partner=True -> hatched, excluded from current active n_own) ---
    ("C59", "CMU", "RKM", "福布斯—克雷格交口", "科研", "Richard King Mellon Hall of Sciences (Under Construction 2024–2027)", "理查德·金·梅隆科学大楼（在建）",
     "位于福布斯大道与南克雷格街交口的 278,000 sq ft 在建跨学科科学旗舰（理学院+计算机学院+新 ICA 美术馆）",
     ["w1511149577"], 7, 25827, "官方规划建面约 278,000 sq ft（在建工程，单列不计入现用基底）", True),
]

# ---------------------------------------------------------------------------
# 4. Build normalized items with exact WGS84 union areas & verify zero collisions
# ---------------------------------------------------------------------------
def build_school_items(defs, geoms, lat0=40.4435):
    out = []
    for (bid, sch, code, zone, cat, name_en, name_cn, uses, osm_ids, floors, off_gfa, gfa_basis, partner) in defs:
        gs = []
        for oid in osm_ids:
            assert oid in geoms, f"Missing OSM ID {oid} for {bid} {name_en}"
            gs.append(geoms[oid])
        fp_exact = union_area_m2(gs, lat0)
        fp_r = round10(fp_exact)
        clon, clat = centroid_ll(gs)
        # Estimate GFA cleanly when official GFA is not published
        if off_gfa is not None:
            gfa = int(off_gfa)
        else:
            factor = 0.85
            if "0.72" in gfa_basis: factor = 0.72
            elif "0.62" in gfa_basis: factor = 0.62
            elif "0.80" in gfa_basis: factor = 0.80
            elif "0.82" in gfa_basis: factor = 0.82
            elif "1.4层" in gfa_basis: factor = 0.70
            elif "1.6层" in gfa_basis: factor = 0.80
            elif "1.5层" in gfa_basis: factor = 0.75
            elif "2.5层" in gfa_basis: factor = 0.83
            elif "3.5层" in gfa_basis: factor = 0.88
            elif "单层大跨" in gfa_basis: factor = 1.05
            gfa = round10(fp_r * floors * factor)
        out.append({
            "id": bid,
            "school": sch,
            "cluster": "PGH",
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
            "kind": ("在建项目" if (partner and sch == "CMU") else ("合作医院" if partner else "主楼")),
            "clon": round(clon, 6),
            "clat": round(clat, 6),
        })
    return out

PITT_ITEMS = build_school_items(PITT_DEFS, pg)
CMU_ITEMS = build_school_items(CMU_DEFS, pg)

# Verify ZERO duplicate OSM IDs across Pitt and CMU!
seen_oids = {}
for it in PITT_ITEMS + CMU_ITEMS:
    for o in it["osm_ids"]:
        assert o not in seen_oids, f"Pittsburgh OSM collision: {o} in {seen_oids[o]} and {it['id']}"
        seen_oids[o] = it["id"]
print(f"Verified ZERO OSM ID collisions across {len(seen_oids)} unique polygons ({len(PITT_ITEMS)} Pitt + {len(CMU_ITEMS)} CMU items)!")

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
# - Pitt: 132 urban acres = 53.42 万㎡ (official University of Pittsburgh Oakland campus acreage per Fact Book / IMP)
# - CMU: 143 urban acres = 57.87 万㎡ (official Carnegie Mellon University Pittsburgh core campus acreage; broader total incl. off-campus 157.2 acres / 63.62 万㎡)
MACRO = {
    "UOM": summarize(
        UOM_ITEMS, 890400,
        "市区四大片区总用地（沿用前次终版实测 89.04 万㎡，含牛津路 53.3 万㎡、法洛菲尔德 28.9 万㎡、维多利亚公园与丁斯盖特 6.9 万㎡）",
        total_fp_override=247100, total_gfa_override=1014400, cov_override=27.8, far_override=1.12, floors_override=4.1, exclude_partner=False
    ),
    "PITT": summarize(
        PITT_ITEMS, 534200,
        "奥克兰主校区官方净用地（132 英亩 ≈ 53.42 万㎡，含上/中/下校区及健康科学片区，不含市政道路、申利公园与 UPMC 合作医院地块）"
    ),
    "CMU": summarize(
        CMU_ITEMS, 578700,
        "匹兹堡核心主校区官方用地（143 英亩 ≈ 57.87 万㎡，含 The Mall/The Cut、泰珀、克雷格街廊道及东区宿舍；若计外围分部总计约 157.2 英亩 / 63.62 万㎡）"
    ),
}

SCHOOL_META = {
    "UOM":  {"name": "曼彻斯特大学", "short": "曼大 (UoM)", "en": "The University of Manchester", "panel": "曼大", "color": "#6B4E91", "soft": "#EDE7F4"},
    "PITT": {"name": "匹兹堡大学", "short": "匹大 (Pitt)", "en": "University of Pittsburgh (Oakland)", "panel": "板块（匹大+CMU）", "color": "#003594", "soft": "#E1EBFA"},
    "CMU":  {"name": "卡内基梅隆大学", "short": "CMU", "en": "Carnegie Mellon University", "panel": "板块（匹大+CMU）", "color": "#C41230", "soft": "#FBE4E8"},
}

ALL_ITEMS = UOM_ITEMS + PITT_ITEMS + CMU_ITEMS

PGH_GEOMS = {}
for it in PITT_ITEMS + CMU_ITEMS:
    for oid in it["osm_ids"]:
        PGH_GEOMS[oid] = pg[oid]

OUT_JSON = os.path.join(BASE, "three_schools_data.json")
with open(OUT_JSON, "w", encoding="utf-8") as f:
    json.dump({
        "school_meta": SCHOOL_META,
        "macro": MACRO,
        "items": ALL_ITEMS,
        "pgh_geoms": PGH_GEOMS,
    }, f, ensure_ascii=False, indent=1)

print(f"\nSaved {OUT_JSON} (total items = {len(ALL_ITEMS)})")
print("\n=== THREE-UNIVERSITY MACRO SUMMARY ===")
print(f"{'School':8s} {'Own':>4s} {'All':>4s} {'Land(万㎡)':>10s} {'FP(㎡)':>10s} {'GFA(㎡)':>11s} {'Cov%':>6s} {'FAR':>5s} {'Flr':>5s}")
for sk in ["UOM", "PITT", "CMU"]:
    m = MACRO[sk]
    print(f"{sk:8s} {m['n_own']:4d} {m['n_all']:4d} {m['land_w']:10.2f} {m['fp_list']:10,d} {m['gfa_tot']:11,d} {m['cov']:6.1f} {m['far']:5.2f} {m['floors']:5.1f}")
pgh_land = MACRO["PITT"]["land_m2"] + MACRO["CMU"]["land_m2"]
pgh_fp = MACRO["PITT"]["fp_list"] + MACRO["CMU"]["fp_list"]
pgh_gfa = MACRO["PITT"]["gfa_tot"] + MACRO["CMU"]["gfa_tot"]
print(f"{'PGH合计':8s} {MACRO['PITT']['n_own']+MACRO['CMU']['n_own']:4d} {MACRO['PITT']['n_all']+MACRO['CMU']['n_all']:4d} {pgh_land/1e4:10.2f} {pgh_fp:10,d} {pgh_gfa:11,d} {pgh_fp/pgh_land*100:6.1f} {pgh_gfa/pgh_land:5.2f} {pgh_gfa/pgh_fp:5.1f}")

print("\n=== 7-CATEGORY FOOTPRINT BREAKDOWN (㎡ & %) ===")
hdr = f"{'School':8s} " + " ".join(f"{c:>11s}" for c in CAT_ORDER)
print(hdr)
for sk in ["UOM", "PITT", "CMU"]:
    m = MACRO[sk]
    row_s = f"{sk:8s} " + " ".join(f"{m['cats'][c]['fp']:6d}({m['cats'][c]['pct']:4.1f}%)" for c in CAT_ORDER)
    print(row_s)
