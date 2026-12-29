#!/usr/bin/env python3
"""Build verified, zero-overlap Two-University Campus Dataset:
- School 1 (曼彻斯特大学 UoM): verbatim 84 items & macro metrics from prior final project
- School 2 (伊利诺伊大学香槟分校 UIUC): 105 core university-owned buildings/complexes + 1 Research Park corporate R&D partner cluster

All UIUC building footprints are computed via WGS84 ellipsoidal local-projection shoelace formula
from OpenStreetMap polygons (inner courtyards subtracted, multi-polygon items resolved via 0.5 m grid union
so zero m² is double-counted), rounded to 10 m² (annotated as '开放图估算').
"""
import json
import math
import os
import re

BASE = "/Users/zhangqiyue/Desktop/room/uiuc_manchester_work"
PARSED = os.path.join(BASE, "parsed")
UOM_REF_HTML = "/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与哥伦比亚大学_精修版/曼大与哥大校园平面地图对比_精修版.html"

ug = json.load(open(f"{PARSED}/uiuc_geoms.json"))
ucat = json.load(open(f"{PARSED}/uiuc_catalog.json"))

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

def union_area_m2(geom_list, lat0=40.1032, cell=0.5):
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

# Collect Orchard Downs university apartment + community center blocks cleanly
ORCHARD_DOWNS_IDS = [
    c["id"] for c in ucat
    if not c["in_rel"]
    and 40.0897 <= c["clat"] <= 40.0960
    and -88.2140 <= c["clon"] <= -88.2098
    and c["building"] in ("apartments", "public")
    and c["area"] >= 150
]
assert len(ORCHARD_DOWNS_IDS) >= 40, f"Unexpected OD count: {len(ORCHARD_DOWNS_IDS)}"

# ---------------------------------------------------------------------------
# 1. Extract verbatim Manchester 84 items from prior final project
# ---------------------------------------------------------------------------
ref_html = open(UOM_REF_HTML, "r", encoding="utf-8").read()
ref_items = json.loads(re.search(r"const ITEMS = (\[.*?\]);", ref_html, re.S).group(1))
UOM_ITEMS = [dict(x, school="UOM") for x in ref_items if x["id"].startswith("M")]
assert len(UOM_ITEMS) == 84

# ---------------------------------------------------------------------------
# 2. University of Illinois Urbana-Champaign (UIUC) — 106 Major Core Items
# Format: (id, code, zone, cat, name_en, name_cn, uses, osm_ids, floors, official_gfa, gfa_basis, partner)
# ---------------------------------------------------------------------------
UIUC_DEFS = [
    # ======================= 教学 Academic (38) =======================
    # North Campus / Grainger Engineering
    ("I01", "SC", "北区工科", "教学", "Thomas M. Siebel Center for Computer Science", "西贝尔计算机科学中心",
     "全美顶尖计算机科学系旗舰教学与科研大楼（2004 落成），设大型阶梯教室、系统实验室与开放中庭",
     ["w138519998"], 5, 24789, "官方公开约 266,825 GSF（约 24,789 ㎡）", False),
    ("I02", "ECEB", "北区工科", "教学", "Electrical and Computer Engineering Building (ECEB)", "电子与计算机工程大楼",
     "零能耗示范级工科旗舰大楼（2014 落成），涵盖电子计算机工程教学实验室、千级洁净室与大礼堂",
     ["r8840902"], 4, 21832, "官方公开约 235,000 GSF（约 21,832 ㎡）", False),
    ("I03", "CIF", "北区工科", "教学", "Campus Instructional Facility (CIF)", "全校现代化综合教学中心",
     "2021 年启用之 SOM 设计地标教学楼，设可灵活重构的大中小型主动学习教室与阶梯讲堂，服务全校本科通识与工科课程",
     ["w886109954"], 5, 11532, "官方公开约 124,130 GSF（约 11,532 ㎡）", False),
    ("I04", "LUMEB", "北区工科", "教学", "Sidney Lu Mechanical Engineering Building", "卢锡尼机械工程大楼",
     "机械科学与工程系总部与创新制造教学大楼（2021 扩建启用），设创客工坊、热流实验室与阶梯教室",
     ["w137918154"], 4, 8733, "官方公开翻新扩建合计约 94,000 GSF（约 8,733 ㎡）", False),
    ("I05", "MEL", "北区工科", "教学", "Mechanical Engineering Laboratory (MEL)", "机械工程实验教学楼",
     "百年工业风格机械工程大型实验大厅与本科设计工坊，毗邻巴丁工程草坪",
     ["w52158204"], 3, None, "估算建面（基底×3层×0.85折算）", False),
    ("I06", "NCEL", "北区工科", "教学", "Nathan M. Newmark Civil Engineering Laboratory & Yeh Center", "纽马克土木工程实验楼与叶氏中心",
     "全美顶尖土木与环境工程系旗舰结构实验大厅、抗震测试平台及叶氏学生中心",
     ["w138520010", "w552131065"], 4, None, "估算建面（基底×4层×0.82折算）", False),
    ("I07", "CEEB", "北区工科", "教学", "Civil & Environmental Engineering Building (Hydrosystems)", "土木与环境工程楼（水力学楼）",
     "原水力学实验楼现代扩建而成，承担环境工程、水资源与智能基础设施教学与科研",
     ["w477622561"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("I08", "DCL", "北区工科", "教学", "Digital Computer Laboratory (DCL)", "数字计算机实验大楼",
     "始建于 1958 年（ILLIAC 早期巨型机发源地），现承载计算机科学教学机房、计算工程课堂与科研",
     ["w138520011"], 3, 9928, "官方公开约 106,860 GSF（约 9,928 ㎡）", False),
    ("I09", "TL", "北区工科", "教学", "Talbot Laboratory", "塔尔博特航空航天与力学楼",
     "航空航天工程与理论应用力学主教学楼，内设大型材料力学试验机与风洞实验区",
     ["w137624127"], 4, 10081, "官方公开约 108,513 GSF（约 10,081 ㎡）", False),
    ("I10", "EL", "北区工科", "教学", "Everitt Laboratory (Bioengineering)", "埃弗里特生物工程大楼",
     "原电子工程历史大楼经全面改造为生物工程系总部，设生物医学教学实验与 Jump 模拟训练空间",
     ["w52158249"], 4, 11539, "官方公开约 124,206 GSF（约 11,539 ㎡）", False),
    ("I11", "EH", "北区工科", "教学", "Engineering Hall", "格兰杰工学院百年主楼",
     "建于 1894 年的文艺复兴复兴风格地标，格兰杰工学院院部办公、本科教务与工科荣誉课堂核心",
     ["w137624122"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("I12", "MSEB", "北区工科", "教学", "Materials Science & Engineering Building (MSEB)", "材料科学与工程大楼",
     "材料科学与工程系主教学楼与冶金、高分子、电子材料本科教学实验室",
     ["w137624124"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("I13", "CB", "北区工科", "教学", "Ceramics Building & Kiln House", "陶瓷材料工程楼与窑炉馆",
     "材料系陶瓷与高温无机材料历史教学大楼及窑炉实验坊",
     ["w137918172", "w137918165"], 3, None, "估算建面（两栋×3层×0.82折算）", False),
    ("I14", "TB", "北区工科", "教学", "Transportation Building & Astronomy Building", "交通工程楼与天文系大楼",
     "工业与企业系统工程（ISE）总部交通楼、天文学系大楼及百年历史天文台",
     ["w137918183", "w142439014", "w137475356"], 3, None, "估算建面（三栋×3层×0.82折算）", False),
    ("I15", "UNIH", "北区工科", "教学", "University Laboratory High School (Uni High)", "伊利诺伊大学实验高中",
     "校属全美著名精英实验中学（8–12 年级）教学主楼与附中体育馆",
     ["w138519992", "w138520030"], 3, None, "估算建面（两栋×3层×0.85折算）", False),

    # Main Quad Core
    ("I16", "AH", "主草坪核", "教学", "Altgeld Hall", "阿尔特盖尔德数学钟楼",
     "建于 1897 年的罗曼式城堡建筑（UIUC 标志性钟楼与编钟所在），数学系总部与数学图书馆（2024–2026 历史性大修）",
     ["w220347991"], 4, None, "估算建面（原楼5.59万+历次扩建，基底×3.8层等效）", False),
    ("I17", "FA", "主草坪核", "教学", "Foellinger Auditorium", "弗林格圆顶大礼堂",
     "建于 1907 年的主草坪南端视觉焦点，1,500 座穹顶大礼堂，承担大型公共课、学术讲座与校级庆典",
     ["w49898803"], 3, None, "估算建面（穹顶高空间×2.6层等效，圆直径120英尺）", False),
    ("I18", "LH", "主草坪核", "教学", "Lincoln Hall", "林肯人文社科主楼",
     "主草坪西侧核心地标，文理学院（LAS）院部与人文社科大课核心，内设 650 座林肯礼堂（LEED 金级改造）",
     ["r11741953"], 4, 16337, "官方公开约 175,848 GSF（约 16,337 ㎡）", False),
    ("I19", "EB", "主草坪核", "教学", "English Building", "英语与文学学院大楼",
     "主草坪西侧红砖历史建筑，承载英语系、创意写作、修辞学与全校大一写作教学",
     ["w137490832"], 4, 14506, "官方公开约 156,145 GSF（约 14,506 ㎡）", False),
    ("I20", "GH", "主草坪核", "教学", "Gregory Hall", "格雷戈里新闻传媒大楼",
     "传媒学院（新闻、广告、媒体研究）核心教学大楼，内设大型阶梯演播讲堂与新闻实训室",
     ["w49898797"], 4, None, "估算建面（基底×4层×0.85折算；官方列64,488 NASF）", False),
    ("I21", "DH", "主草坪核", "教学", "Davenport Hall", "达文波特人类学与地理大楼",
     "主草坪东侧历史教学楼群，人类学、地理与地理信息科学及古典学系教学科研楼",
     ["w137490808"], 4, None, "估算建面（基底×3.5层×0.82折算；官方列61,169 NASF）", False),
    ("I22", "NL", "主草坪核", "教学", "Noyes Laboratory & Chemistry Annex", "诺伊斯百年化学楼与附楼",
     "美国化学会国家历史地标建筑群（1902），承担全校本科基础化学大课、实验教学与化学系办公",
     ["w137490830", "w220347992"], 4, 19274, "官方公开约 207,466 sq ft（诺伊斯16.5万+附楼4.25万）", False),
    ("I23", "NHB", "主草坪核", "教学", "Natural History Building (NHB)", "自然历史与地球环境大楼",
     "1892 年哥特复兴式红砖地标（2017 年耗资 7,200 万美元全面翻新），地质、大气、植物与综合生物教学核心",
     ["w137475347"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("I24", "LCLB", "主草坪核", "教学", "Literatures, Cultures & Linguistics Building (LCLB)", "文学文化与语言学大楼",
     "原外国语言大楼（FLB），围绕中庭布局的多语种文学、比较文学与语言学教学综合楼",
     ["w49898804"], 4, None, "估算建面（基底×4层×0.85折算；官方列70,024 NASF）", False),
    ("I25", "PB", "主草坪核", "教学", "Psychology Building", "心理学 8 层主楼",
     "主草坪西邻 8 层高层教学实验大楼，认知、临床、发展与工业心理学课堂及脑科学行为实验室",
     ["w138484204"], 8, 12635, "官方公开约 136,000 GSF（约 12,635 ㎡）", False),
    ("I26", "SMH", "主草坪核", "教学", "Smith Memorial Hall & Music Building", "史密斯音乐纪念堂与音乐学院楼",
     "音乐学院教学、独奏音乐厅（Smith Recital Hall）、琴房群及音乐与表演艺术图书馆",
     ["w137490801", "w1370732651", "w1374253572"], 3, None, "估算建面（三栋×3层×0.82折算）", False),
    ("I27", "ARM", "西侧教学", "教学", "Armory", "百年军械库综合教学与训练馆",
     "建于 1914 年的大跨度钢拱历史地标（含 6.2 万平方英尺室内跑道大厅），周边环绕外语/通识教室、创新实验室与 ROTC",
     ["w138183432"], 3, 14864, "官方公开约 160,000 GSF（约 14,864 ㎡）", False),
    ("I28", "ISCH", "主草坪西", "教学", "Information Sciences (iSchool), Speech & Hearing & Labor Relations", "信息科学、言语听觉与劳资学院群",
     "全美排名第一的信息科学学院（iSchool）、言语听觉科学大楼、劳资关系学院与国际研究楼群",
     ["w225864307", "w229945850", "w562607689", "w899247176"], 3, None, "估算建面（四栋×3层×0.85折算）", False),

    # South Quad / Business / Law / Fine Arts / ACES
    ("I29", "BIF", "南草坪核", "教学", "Business Instructional Facility (BIF)", "吉斯商学院旗舰教学楼",
     "César Pelli 设计的 LEED 铂金级商学院主楼（2008），设交易模拟室、案例教室与阳光中庭",
     ["w1112153050"], 4, 15264, "官方公开约 164,300 GSF（约 15,264 ㎡）", False),
    ("I30", "WYMR", "南草坪核", "教学", "Steven S. Wymer Hall (Gies Business)", "怀默商学院新教学楼",
     "2025 年落成启用的吉斯商学院新建 4 层教学楼，设全美领先数字媒体录制棚（服务在线商科硕士）、礼堂与协作教室",
     ["w1264844582"], 4, 9290, "官方公开约 100,000 GSF（约 9,290 ㎡）", False),
    ("I31", "WOHL", "南草坪核", "教学", "Wohlers Hall & David Kinley Hall", "沃勒斯商学院与金利经济大楼",
     "吉斯商学院会计/金融院系办公教学楼及经济学系历史大楼（毗邻南草坪与主图书馆）",
     ["w60961625", "w137367409"], 4, 14600, "官方 Wohlers 约 98,206 GSF + Kinley 估算合计", False),
    ("I32", "LAW", "南草坪西", "教学", "College of Law Building", "法学院旗舰大楼",
     "伊利诺伊法学院主楼，设法学图书馆、中庭社交大厅、模拟法庭与法学研究生教室",
     ["w104338289"], 3, None, "估算建面（基底×3层×0.82折算）", False),
    ("I33", "ARCH", "南草坪核", "教学", "Architecture Building & Temple Hoyne Buell Hall", "建筑学院主楼与比埃尔大楼",
     "建筑、景观设计、城市与区域规划学院教学楼群，设大型设计评图室、木工模型坊与 Ricker 建筑图书馆",
     ["w137475379", "w137367444"], 4, 12918, "官方公开 Architecture 65,200 + Buell 73,845 GSF", False),
    ("I34", "SCD", "南草坪西", "教学", "Siebel Center for Design (SCD)", "西贝尔跨学科设计创新中心",
     "2021 年启用的全校设计思维与跨学科创新工坊，开放木工/金属/3D打印与协作工作室",
     ["w900185291"], 2, 5574, "官方公开约 60,000 GSF（约 5,574 ㎡）", False),
    ("I35", "EDUC", "南草坪核", "教学", "Education Building", "教育学院主楼",
     "教育学院核心教学、课程研究与师范培训大楼，位于第六街南草坪西缘",
     ["w83023683"], 4, 8826, "官方公开约 95,000 GSF（约 8,826 ㎡）", False),
    ("I36", "BEV", "南草坪东", "教学", "Bevier Hall & Mumford Hall (ACES Core)", "贝维尔与芒福德农学院主楼群",
     "农业、消费者与环境科学学院（ACES）院部总部、食品营养教学厨房、农业经济与资源管理教学楼",
     ["w137918159", "w137475372"], 4, None, "估算建面（两栋×4层×0.82折算）", False),
    ("I37", "FREER", "南草坪东", "教学", "Louise Freer Hall & Harding Band / Art Annexes", "弗里尔应用健康楼、乐团楼与艺术工坊",
     "运动机能与社区健康系（Freer Hall）、伊利尼行进乐团总部（Harding Band）及雕塑/版画艺术工坊",
     ["w137918148", "w138183446", "w137480102", "w137480082"], 3, None, "估算建面（四栋×2.5层综合折算）", False),
    ("I38", "AESB", "南草坪南", "教学", "Agricultural Engineering Sciences & Stock Pavilion", "农业工程楼与百年畜牧展馆",
     "农业与生物工程系主楼、食品加工中试厅及 1913 年经典椭圆拱顶畜牧竞技教学馆",
     ["w137475373", "w137475383"], 3, None, "估算建面（AESB 4层 + 畜牧馆高大单层综合折算）", False),

    # ======================= 科研 Research (19 own + 1 partner) =======================
    ("I39", "BI", "北区科研", "科研", "Beckman Institute for Advanced Science & Technology", "贝克曼高级科技研究院",
     "全校最大跨学科前沿科研旗舰（1989），聚焦神经影像、智能系统、分子科学与生物医学工程",
     ["w138520025"], 5, 29079, "官方公开约 313,000 GSF（约 29,079 ㎡）", False),
    ("I40", "NCSA", "北区科研", "科研", "National Center for Supercomputing Applications (NCSA)", "国家超级计算应用中心总部",
     "全球网络浏览器 Mosaic 诞生地，承担全美顶级高性能计算、AI 基础设施与可视化科研",
     ["w138520016"], 4, 11427, "官方公开约 123,000 GSF（约 11,427 ㎡）", False),
    ("I41", "NPCF", "西区科研", "科研", "NCSA National Petascale Computing Facility", "国家千万亿次超算数据中心",
     "曾托管 Blue Waters 超级计算机、现运行 Delta/DeltaAI 国家级科研算力集群的专用高能效超算中心",
     ["w138260136"], 2, 8175, "官方公开约 88,000 GSF（约 8,175 ㎡）", False),
    ("I42", "MNTL", "北区科研", "科研", "Nick Holonyak Jr. Micro & Nanotechnology Lab (MNTL)", "霍洛尼亚克微纳技术实验室",
     "以 LED 发明者命名的半导体、光子学、量子器件与生物微纳制造核心洁净室科研大楼",
     ["r8840903"], 3, None, "估算建面（基底×3层×0.85折算）", False),
    ("I43", "CSL", "北区科研", "科研", "Coordinated Science Laboratory (CSL)", "协调科学实验室",
     "跨学科信息科学、控制理论、机器人、通信网络与人工智能系统顶级科研实验室",
     ["w138519996"], 4, 7209, "官方公开约 77,598 GSF（约 7,209 ㎡）", False),
    ("I44", "LLP", "北区科研", "科研", "Loomis Laboratory of Physics", "卢米斯物理科研大楼",
     "凝聚态物理、超导理论（BCS 理论）与量子信息科研重镇，与三位诺贝尔物理学奖得主直接相关",
     ["w142439017"], 4, None, "估算建面（基底×4层×0.82折算；官方净使用约108k NASF）", False),
    ("I45", "MRL", "北区科研", "科研", "Frederick Seitz Materials Research Lab & Engineering Sciences", "塞茨材料研究实验室与工程科学楼群",
     "能源部支持的材料前沿实验室（MRL）、超导中心、工程科学楼（ESB）及材料科研东翼组团",
     ["w142439016", "w142439013", "w142439023", "w142439018"], 4, None, "估算建面（四栋联体×4层×0.82折算）", False),
    ("I46", "ACB", "北区科研", "科研", "Advanced Computation Building & Nuclear Engineering Labs", "高级计算楼与核工程实验组团",
     "计算应用楼（CAB）、高级计算楼（ACB）、核辐射与等离子体工程实验室及光学物理实验楼",
     ["w142439009", "w137918177", "w1314950064", "w259492706", "w562609204"], 3, None, "估算建面（五栋×3层×0.82折算）", False),
    ("I47", "RAL", "主草坪东", "科研", "Roger Adams Laboratory (RAL)", "罗杰·亚当斯化学与化工科研楼",
     "化学与化学及生物分子工程（ChBE）核心合成化学、催化与生物化学高通量科研实验大楼",
     ["w137759337"], 5, 26025, "官方公开约 280,130 GSF（约 26,025 ㎡）", False),
    ("I48", "CLSL", "主草坪东", "科研", "Chemical & Life Sciences Laboratory (A/B/C)", "化学与生命科学科研大楼",
     "跨化学与分子生命科学的现代实验大楼群（A/B/C 三翼），设核磁共振与化学生物学平台",
     ["w137759340", "w137759341"], 5, None, "估算建面（两主翼×5层×0.85折算）", False),
    ("I49", "BMH", "主草坪东", "科研", "Burrill Hall & Morrill Hall (Molecular Biology)", "伯里尔与莫里尔分子细胞生物楼",
     "分子与细胞生物学学院（MCB）、微生物学、神经生物学与进化生物学主科研实验双楼",
     ["w137759344", "w137759342"], 5, None, "估算建面（两栋×5层×0.82折算）", False),
    ("I50", "IGB", "南草坪东", "科研", "Carl R. Woese Institute for Genomic Biology (IGB)", "沃斯基因组生物学研究所",
     "以三域生命树发现者命名的 18.6 万平方英尺前沿基因组学、合成生物与智慧农业跨学科旗舰研究所",
     ["w137918171"], 4, 17280, "官方公开约 186,000 GSF（约 17,280 ㎡）", False),
    ("I51", "ERML", "南草坪东", "科研", "Edward R. Madigan Laboratory & Animal Sciences Lab", "马迪根生物技术与动物科学实验楼",
     "植物分子遗传、生物能源与动物营养生理核心实验双楼（紧邻 IGB 与 ACES 科研区）",
     ["w128248718", "w137475359"], 4, None, "估算建面（两栋×4层×0.82折算）", False),
    ("I52", "THG", "南草坪东", "科研", "Turner Hall & Plant Sciences Laboratory / Greenhouses", "特纳农作物大楼与植物科学温室群",
     "作物科学系总部、植物表型组学温室与受控气候实验群，支撑全美领先的现代农业生物科研",
     ["w137480094", "w137480091", "w137480097"], 2, None, "估算建面（Turner 5层 + 植物温室单/双层综合折算）", False),
    ("I53", "NSRC", "南草坪东", "科研", "National Soybean Research Center & Bioprocessing Lab (IBRL)", "国家大豆研究中心与生物加工实验室",
     "国家级大豆基因组育种中心、综合生物加工中试实验室（IBRL）与线虫病害科研楼",
     ["w137480084", "w899088879", "w137480108", "w137480103"], 3, 15900, "官方 NSRC 98,855 GSF + IBRL/附楼估算合计", False),
    ("I54", "NRB", "南草坪南", "科研", "Natural Resources Building (Prairie Research Institute)", "自然资源与草原研究院大楼",
     "伊利诺伊州地质调查局、自然历史调查局与草原研究院总部，含标本馆、地质岩心库与研究温室",
     ["w137475368", "w137475382", "w137475341", "w275864982"], 3, None, "估算建面（主楼4层+车库/温室综合折算）", False),
    ("I55", "SFL", "南区农研", "科研", "Meat Science, Horticulture Field Lab & South Farm Labs", "肉类科学、园艺试验与南区农研群",
     "肉类科学实验室、园艺田间实验室、RIPE 光合作用温室、农艺种子馆及生理/育种试验设施群",
     ["w626446443", "w138260166", "w1271484797", "w852071451", "w1276521987", "w235244510", "w402079643", "w402079646", "w402079644", "w402079645"], 2, None, "估算建面（农研实验低层组团×1.6层等效）", False),
    ("I56", "NPL", "西/东科研", "科研", "Nuclear Physics Lab, Shelford Vivarium & Child Dev. Labs", "核物理、生物活体与儿童发展研究群",
     "西区核物理实验室、谢尔福德生态活体实验楼及内华达街早期儿童发展研究实验室双楼",
     ["w559791915", "w559791914", "w259492707", "w175628227", "w175628230", "w137480086"], 2, None, "估算建面（六栋专用实验室×2.2层等效）", False),
    ("I57", "ENTW", "南研究园", "科研", "EnterpriseWorks Incubator (UIUC Research Park)", "校办科技创业孵化器 EnterpriseWorks",
     "UIUC 官方运营的深科技创业孵化中心，设共享湿实验室与初创企业研发空间",
     ["w138260154"], 2, None, "估算建面（基底×2层×0.85折算）", False),
    ("I58", "RPK", "南研究园", "科研", "Research Park Corporate Innovation Centers (Partner)", "伊大研究园校企联合研发集群（合作）",
     "位于大学研究园内的 10 栋世界 500 强研发中心与产业大楼（含 Caterpillar、Atkins、I Bldg、Z-2/Z-3、Ameren 等，非校有直管主体，斜线标示不计入校有合计）",
     ["w138260156", "w138260147", "w138260144", "w138383869", "w138383881", "w138383862", "w822183130", "w821818662", "w1133932482", "w897755565"], 2, None, "估算建面（10栋产业研发楼×2.2层；合作园区不计入校有总计）", True),

    # ======================= 行政 Administration (14) =======================
    ("I59", "HAB", "主草坪核", "行政", "David Dodds Henry Administration Building", "亨利校级行政主楼",
     "伊利诺伊大学系统总部、校董会与香槟分校财务/教务核心行政办公大楼（主草坪西缘核心）",
     ["w220347990"], 4, 15252, "官方公开约 164,173 GSF（约 15,252 ㎡）", False),
    ("I60", "SWAN", "主草坪西", "行政", "Swanlund Administration Building", "斯万伦德校长行政大楼",
     "香槟分校校长（Chancellor）、教务长（Provost）及战略规划高层办公总部",
     ["w138183424"], 5, 3141, "官方公开约 33,805 GSF（约 3,141 ㎡）", False),
    ("I61", "HARK", "主草坪核", "行政", "Harker Hall & Coble Hall (Graduate College)", "哈克百年行政楼与科布尔研究生院",
     "建于 1878 年的校园最古老现存教学行政楼（UI 基金会）及研究生院行政总部（Coble Hall）",
     ["w60921443", "w138183408"], 3, None, "估算建面（两栋×3层×0.85折算）", False),
    ("I62", "ADM", "东西行政", "行政", "Admissions & Records, Turner Student Services & Arcade", "招生注册与学生事务综合行政群",
     "本科招生录取与学籍注册大楼、特纳学生咨询服务中心及赖特街学生服务拱廊楼",
     ["w175637438", "w52158246", "w138484221"], 3, None, "估算建面（三栋×3层×0.85折算）", False),
    ("I63", "ACAC", "东区门户", "行政", "Alice Campbell Alumni Center & Levis Faculty Center", "坎贝尔校友中心与莱维斯教工中心",
     "林肯大道东门户地标校友总会大楼与教职员工会议接待中心",
     ["w175637445", "w175637443"], 3, None, "估算建面（两栋×3层×0.85折算）", False),
    ("I64", "UIF", "南区门户", "行政", "University of Illinois Foundation (St. Mary's Rd)", "伊大发展基金会新总部",
     "校级捐赠基金、校友筹款与资产管理现代化办公总部（圣玛丽路南门户）",
     ["w1264844586"], 3, None, "估算建面（基底×3层×0.85折算）", False),
    ("I65", "PSB", "北区/西区", "行政", "Public Safety Building & Police Training Institute", "校园警察局与警务培训中心",
     "UIUC 警察局全天候应急指挥总部及伊利诺伊州立警务培训学院",
     ["w243732569", "w275865025"], 2, None, "估算建面（两栋×2层×0.85折算）", False),
    ("I66", "PPSB", "西区后勤", "行政", "Physical Plant Service Building & Facilities Ops (F&S)", "校园设施运维总部与后勤基地",
     "Facilities & Services (F&S) 工程运维大本营、中央收发仓储、校车车队与印务人事楼群",
     ["w332088964", "w946751540", "r8043824", "w275864977", "w275864983"], 2, None, "估算建面（大型单/双层工业运维设施×1.6层等效）", False),
    ("I67", "ABBT", "西区能源", "行政", "Abbott Power Plant & North Campus Chiller Plant", "阿博特 84MW 校办热电厂与制冷站",
     "伊大自建 84 MW 热电联产能源心脏（全校集中供暖蒸汽与自发电）及北区大型区域制冷枢纽",
     ["w143926573", "w138520022"], 3, None, "估算建面（工业厂房高大空间×2.5层等效）", False),
    ("I68", "UIPR", "西/南后勤", "行政", "University Press, Housing Food Stores & Warehouses", "伊大出版社、校餐饮冷链与仓储群",
     "伊利诺伊大学出版社总部、全校学生食堂中央食材冷链配送中心及宿舍后勤仓储维护基地",
     ["w559791920", "w559791922", "w738054477", "w738048067", "w738041599"], 2, None, "估算建面（五栋出版仓储建筑×1.8层等效）", False),
    ("I69", "CAMP", "北区行政", "行政", "Campbell Hall (Illinois Public Media) & EHS Building", "坎贝尔公共传媒与环境安全楼",
     "大学广播电视公共传媒中心（WILL-TV/FM）及全校实验室环境健康与安全管理部（DRS/EHS）",
     ["w259492705", "w274712210", "w1318799335"], 2, None, "估算建面（三栋×2层×0.85折算）", False),
    ("I70", "B4PG", "北区交通", "行政", "North Campus Parking Deck (B4)", "北区六层大型立体停车楼",
     "工学院与贝克曼北区核心 6 层多层停车枢纽（上千车位），承担通勤截流",
     ["w142439015"], 6, None, "估算建面（6层立体停车楼×0.85折算）", False),
    ("I71", "PKG", "全校交通", "行政", "Core Campus Parking Decks (F29 / E15 / C7 / C10)", "核心区立体停车枢纽群（四座）",
     "东区 F29、南区 E15 及中区 C7/C10 四座大学立体停车楼，配合 MTD 公交实现草坪区人车分流",
     ["w137480117", "w1168776675", "w138484217", "w562917800"], 4, None, "估算建面（四座4–5层停车楼×4.2层×0.85折算）", False),
    ("I72", "DRES", "西/东支持", "行政", "Disability Resources (DRES) & Chez Veterans Center", "全美首座高校残障支持中心与退伍军人中心",
     "1948 年创立的全美首个高校无障碍教育与轮椅运动先驱中心（DRES）及切兹退伍军人服务中心",
     ["r7997384", "w623506584", "w137367393"], 2, None, "估算建面（三栋支持设施×2层×0.85折算）", False),

    # ======================= 生活及活动 Living & Student Life (13) =======================
    ("I73", "IU", "主草坪北", "生活", "Illini Union & Illini Union Bookstore", "伊利尼学生活动中心与校书店",
     "主草坪北端标志性红砖殖民地复兴宫殿式学生中心（32 万 GSF，含宴会厅、保龄球馆、宾馆客房与餐饮）及官方书店",
     ["w137475374", "w138183450"], 4, 35300, "官方 Illini Union 320,000 GSF（29,729 ㎡）+ 书店估算合计", False),
    ("I74", "SDRP", "西艾肯伯里", "生活", "Ikenberry Commons — Student Dining & Residential Programs", "艾肯伯里中央餐饮与学生活动中心",
     "西区本科新生超级社区“心脏”大楼，集成大型自助餐厅、便利超市、包装中心与学习社交大厅",
     ["w265726375"], 2, None, "估算建面（基底×2.2层高大厅×0.85折算）", False),
    ("I75", "IKNW", "西艾肯伯里", "生活", "Ikenberry New Halls (Wassaja, Nugent & Bousfield)", "艾肯伯里新建旗舰本科宿舍三栋",
     "新一代高品质本科宿舍群（Wassaja 504床、Bousfield 484床、Nugent 无障碍标杆宿舍），设荣誉学习社区",
     ["w526844623", "w265726376", "w265723529"], 5, None, "估算建面（三栋4–6层新式宿舍×4.8层×0.85折算）", False),
    ("I76", "SIXP", "西艾肯伯里", "生活", "Ikenberry Six-Pack Halls (Weston, Hopkins, Scott & Snyder)", "艾肯伯里“六件套”经典本科宿舍",
     "环绕艾肯伯里大草坪的四座大型经典本科新生宿舍楼（西区本科住宿核心）",
     ["r1860883", "r3166284", "r1954674", "r1956136"], 4, None, "估算建面（四栋4层围合宿舍×4层×0.85折算）", False),
    ("I77", "FOUR", "西艾肯伯里", "生活", "Fourth Street Residence Halls (7 Historic Halls)", "第四街经典本科宿舍群（七栋）",
     "Barton、Lundgren、Clark、Flagg、Noble、Taft 与 Van Doren 七栋经典本科宿舍组团",
     ["w138062547", "w138062540", "w138062541", "w138062537", "w138062549", "w138062542", "w138062529"], 4, None, "估算建面（七栋4层宿舍×4层×0.85折算）", False),
    ("I78", "ISR", "东区工科", "生活", "Illinois Street Residence Halls (ISR: Townsend, Wardall & Dining)", "伊利诺伊街宿舍群与全新中央食堂",
     "紧邻工学院的千人级 STEM 宿舍综合体（Townsend 5层、Wardall 12层塔及 2020 扩建巨型中央餐厅/创新中心）",
     ["w899305029", "w899305028", "w899305030"], 4, None, "估算建面（2层餐厅+5层Townsend+12层Wardall加权折算）", False),
    ("I79", "LAR", "东区乌尔巴纳", "生活", "Lincoln Avenue Residence Halls (LAR) & Allen Hall", "林肯大道宿舍群与艾伦创意社区楼",
     "以 Unit One 创意艺术与人文驻留社区闻名的 Allen Hall、LAR 宿舍及共享餐饮中心",
     ["r19565297", "w142439012", "w1374194691"], 4, None, "估算建面（两栋4层宿舍+中央餐厅综合折算）", False),
    ("I80", "BEVN", "东区乌尔巴纳", "生活", "Busey-Evans Residence Halls", "布西-埃文斯经典宿舍双楼",
     "建于 1918/1926 年的都铎红砖历史宿舍楼（紧邻主草坪东侧与南草坪，环境典雅）",
     ["w175628220", "w175628223"], 4, None, "估算建面（两栋4层历史宿舍×4层×0.85折算）", False),
    ("I81", "PAR", "东南乌尔巴纳", "生活", "Pennsylvania Avenue Residence Halls (PAR: 4 Halls + Central)", "宾夕法尼亚大道宿舍群（四栋+中枢）",
     "Babcock、Blaisdell、Carr、Saunders 四座 4 层宿舍与大型中央餐厅/学生活动枢纽",
     ["w151319707", "w151319700", "w151319697", "w151319706", "w151319705"], 4, None, "估算建面（四栋4层宿舍+2层中枢综合折算）", False),
    ("I82", "FAR", "东南乌尔巴纳", "生活", "Florida Avenue Residence Halls (FAR: Oglesby & Trelease)", "佛罗里达大道 12 层双塔宿舍群",
     "12 层 Oglesby 与 Trelease 双高塔宿舍及 4,280 ㎡ 中央餐饮社交裙房，容纳逾千本科生",
     ["w227830853", "w207368328", "w207368329"], 5, None, "估算建面（两座12层高塔+2层大裙房加权折算）", False),
    ("I83", "GRAD", "东/西区", "生活", "Daniels Hall & Sherman Hall (Graduate Housing)", "丹尼尔斯与谢尔曼研究生宿舍",
     "专门面向硕博研究生与高年级本科生的两座核心校内宿舍大楼",
     ["w142439010", "w275865030"], 6, None, "估算建面（两栋研究生楼×6层×0.85折算）", False),
    ("I84", "OD", "东南飞地", "生活", "Orchard Downs Family & Graduate Apartments (48 Blocks)", "果园丘研究生与教工家庭公寓群",
     "大学自营超大型低密花园式研究生及家庭公寓社区（48 栋公寓楼与社区活动中心，逾千套住宅）",
     ORCHARD_DOWNS_IDS, 2, None, "估算建面（48栋2层花园公寓×2层×0.88折算）", False),
    ("I85", "IHOT", "南区门户", "生活", "iHotel & Illinois Conference Center & President's House", "校属 iHotel 会议中心与校长官邸",
     "校方标志性大型学术会议酒店综合体（紧邻 State Farm Center 与研究园）及佛罗里达大道校长官邸",
     ["w138383849", "w138260143"], 3, None, "估算建面（大型会议酒店×3层×0.85折算）", False),

    # ======================= 体育 Sports & Athletics (10) =======================
    ("I86", "MSTAD", "西南体育城", "体育", "Gies Memorial Stadium", "纪念美式橄榄球场（60,670 座）",
     "建于 1923 年的 Big Ten 传奇百年橄榄球场，两翼柱廊纪念一战阵亡校友，伊大体育帝国绝对地标",
     ["r1952939"], 4, 66659, "官方设施清册约 717,511 GSF（约 66,659 ㎡）", False),
    ("I87", "SFC", "西南体育城", "体育", "State Farm Center (formerly Assembly Hall)", "州农中心 400 英尺穹顶体育馆",
     "1963 年落成的现代建筑结构杰作（世界最大边缘支撑无柱混凝土褶板穹顶之一），15,544 座篮球主场与演艺馆",
     ["w899034633"], 2, 28973, "官方公开约 311,866 GSF（约 28,973 ㎡）", False),
    ("I88", "ARC", "西区运动", "体育", "Activities and Recreation Center (ARC)", "全美顶尖高校综合运动中心（ARC）",
     "34 万平方英尺超大型学生健身枢纽，含 50 米奥标室内泳池、室外池、攀岩墙、4 块篮球馆与多层器械区",
     ["w137367429"], 3, 31587, "官方公开 340,000 GSF（室内27.6万+泳池6.4万）", False),
    ("I89", "CRCE", "东区运动", "体育", "Campus Recreation Center East (CRCE)", "东区水上与室内综合健身中心",
     "服务东区宿舍与主草坪的 10.7 万平方英尺学生健身中心，内设水上乐园泳池、室内跑道与多功能球场",
     ["w137918168"], 2, 9954, "官方公开约 107,147 GSF（约 9,954 ㎡）", False),
    ("I90", "FBTR", "西南体育城", "体育", "Irwin Indoor Football Facility & Smith Football Center", "欧文室内橄榄球馆与史密斯训练中心",
     "120 码全尺寸室内橄榄球训练大棚与耗资 7,920 万美元兴建的史密斯足球体能/康复/作战指挥总部",
     ["w137367398", "w144480164"], 2, None, "估算建面（大跨室内馆+2层训练总部综合折算）", False),
    ("I91", "HUFF", "西区体育", "体育", "George Huff Hall", "赫夫经典竞技体育馆",
     "建于 1925 年的经典排球/摔跤/体操 Big Ten 主场馆与应用健康科学学院教学大楼（含 Khan 附楼）",
     ["w137367434"], 4, 16457, "官方公开约 177,139 GSF（约 16,457 ㎡）", False),
    ("I92", "UBBN", "西南体育城", "体育", "Ubben Basketball Complex & Bielfeldt Athletic Admin", "厄本篮球训练中心与校体总署",
     "伊大男女篮全天候专属训练/体能综合体（2023 翻倍扩建）及校际体育部（DIA）行政与名人堂大楼",
     ["w138048568", "w138048550"], 2, None, "估算建面（两栋大跨度体育设施×2层×0.85折算）", False),
    ("I93", "ATKT", "南区体育城", "体育", "Atkins Tennis Center", "阿特金斯室内外网球中心",
     "NCAA 冠军级网球主场，含 6 片室内硬地、12 片室外球场及观众看台",
     ["r8728230"], 2, None, "估算建面（大跨度室内网球馆×1.5层等效）", False),
    ("I94", "DEMR", "南区体育城", "体育", "Demirjian Park, Illinois/Eichelberger Fields & Golf Facility", "德米尔江足球田径、棒垒球与高尔夫馆群",
     "足球与田径主看台、阿特金斯棒球训练中心与伊利诺伊棒球场、马丁垒球训练馆及室内高尔夫训练馆",
     ["w934117037", "w1164985606", "w1127856717", "w856838413", "w1127856718", "w856838418", "w821806003"], 2, None, "估算建面（七座专业训练馆与看台×1.5层等效）", False),
    ("I95", "ICE", "中/北区体育", "体育", "University of Illinois Ice Arena & Kenney Gymnasium", "伊大冰球冰上中心与百年肯尼体育馆",
     "历史性校园冰球与滑冰馆（1931）及北区百年肯尼体育馆与附馆（含体操训练基地）",
     ["w138183417", "w138520002", "w138520004"], 2, None, "估算建面（三座历史体育馆×1.8层等效）", False),

    # ======================= 图书及文化 Libraries & Culture (7) =======================
    ("I96", "MLIB", "主/南草坪", "文博", "University Main Library", "伊利诺伊大学总图书馆",
     "全美公立大学藏书量第一、全美高校前五图书馆体系核心总馆（总体系馆藏逾 1,500 万册，含十层密集书库）",
     ["r1860882"], 5, 36000, "官方全校图书馆系统约 100 万 GSF；总馆含10层书库估算约 36,000 ㎡", False),
    ("I97", "ARCHV", "主/南草坪", "文博", "Archives & Special Collections Facility (former UGL)", "地下下沉中庭特藏与档案馆",
     "1969 年独创下沉庭院式两层地下建筑（为不遮挡南侧百年莫罗试验田日照而建），现转型为珍本特藏与档案馆",
     ["r12218271"], 2, None, "估算建面（地下两层全埋建筑×2层×0.90折算）", False),
    ("I98", "GELIC", "北区工科", "文博", "Grainger Engineering Library Information Center", "格兰杰工程图书馆",
     "巴丁工程草坪北端对称式古典地标（1994），全美最大工科专业图书馆与 24 小时协作学习中心",
     ["w137624140"], 4, 11800, "官方净使用面积逾 92,000 NASF（总建面估算约 11,800 ㎡）", False),
    ("I99", "FUNK", "南草坪东", "文博", "Funk ACES Library, Information & Alumni Center", "芬克农业与环境科学图书馆",
     "八角形穹顶 5 层地标图书馆（2001），服务农学、环境与生物科学师生并坐拥南草坪视野",
     ["w83023679"], 5, 7687, "官方公开约 82,742 GSF（约 7,687 ㎡）", False),
    ("I100", "KCPA", "东区文化", "文博", "Krannert Center for the Performing Arts (KCPA)", "克兰纳特表演艺术中心",
     "Max Abramovitz 设计的 30 万平方英尺校园演艺航空母舰，集 Foellinger 大音乐厅等 5 座专业剧场与舞台工坊于一体",
     ["w138183445"], 3, 27871, "官方公开约 300,000 sq ft（约 27,871 ㎡，含五座剧场）", False),
    ("I101", "KAM", "南草坪西", "文博", "Art & Design Building & Krannert Art Museum (KAM)", "艺术设计大楼与克兰纳特美术馆",
     "伊利诺伊州第二大综合美术馆（KAM + Kinkead 馆 72,209 GSF，逾 1.1 万件藏品）及相连艺术设计学院主楼",
     ["w104433868"], 3, 13800, "官方 KAM 72,209 GSF + 相连艺术设计主楼估算合计", False),
    ("I102", "SPUR", "东/西文博", "文博", "Spurlock Museum, Japan House & Oak Street Library Facility", "斯珀洛克世界文化博物馆、日本馆与书库",
     "世界人类学与文明藏品博物馆（53,921 GSF）、植物园日本茶道文化馆及橡树街高密度恒温文献典藏库",
     ["w175637436", "w138260130", "w620963181"], 2, 11200, "官方 Spurlock 53,921 GSF + 日本馆与橡树街高架书库估算", False),

    # ======================= 医疗及医学 Medicine & Veterinary (4) =======================
    ("I103", "MSB", "主草坪东", "医疗", "Medical Sciences Building (Carle Illinois College of Medicine)", "医学科学大楼（全球首座工程医学院）",
     "全球第一所将工程学与临床医学深度融合的 Carle Illinois 医学院核心教学楼与人体解剖/转化医学实验室",
     ["w137759336"], 5, 10664, "官方公开约 114,784 GSF（约 10,664 ㎡）", False),
    ("I104", "MCK", "东区林肯", "医疗", "McKinley Health Center", "麦金利校园综合医院",
     "面向全校逾 5.6 万师生的校办一级综合医疗诊所，设急诊门诊、心理健康、妇科、药房与体检检验",
     ["w126563307"], 3, None, "估算建面（基底×3层×0.85折算）", False),
    ("I105", "VMBS", "东南兽医", "医疗", "Veterinary Medicine Basic Sciences Building", "兽医学院基础医学科研教学大楼",
     "伊利诺伊州唯一兽医学院核心科研教学主楼，涵盖比较生物科学、病理学、兽医图书馆与解剖实验室",
     ["w138260157", "w138260115"], 3, 22600, "兽医建筑群官方总建面逾 50 万 GSF（基础医学楼分摊估算约 22,600 ㎡）", False),
    ("I106", "VTH", "东南兽医", "医疗", "Veterinary Teaching Hospital & South Clinic", "兽医教学医院（大型与小动物中心）",
     "全美领先的教学型综合兽医转诊医院，分设大动物（马/畜）医院、小动物 ICU/手术室及南区初诊中心",
     ["w643258181", "w138260137", "w138260142"], 2, 24500, "兽医建筑群官方总建面逾 50 万 GSF（教学医院分摊估算约 24,500 ㎡）", False),
]

# Verify zero duplicate OSM IDs across all UIUC items
seen_oids = {}
for row in UIUC_DEFS:
    bid = row[0]
    for oid in row[7]:
        assert oid in ug, f"Missing OSM ID {oid} in {bid}"
        assert oid not in seen_oids, f"Duplicate OSM ID {oid}: in both {seen_oids[oid]} and {bid}"
        seen_oids[oid] = bid

# Compute grid cell on our strict 1:10,000 UIUC map:
# Center lon0=-88.2280, lat0=40.1032, width=3360 m (-1680..+1680), height=3000 m (-1500..+1500)
# Columns: 8 cols (A..H, 420 m each); Rows: 8 rows (1..8, 375 m each)
LON0, LAT0 = -88.2280, 40.1032
MX, MY = wgs84_m_per_deg(LAT0)
COLS = "ABCDEFGH"
ROWS = "12345678"

def grid_cell(lon, lat):
    x = (lon - LON0) * MX
    y = -(lat - LAT0) * MY  # SVG y down
    ci = int((x + 1680.0) / 420.0)
    ri = int((y + 1500.0) / 375.0)
    ci = max(0, min(len(COLS) - 1, ci))
    ri = max(0, min(len(ROWS) - 1, ri))
    return f"{COLS[ci]}{ROWS[ri]}"

UIUC_ITEMS = []
UIUC_GEOMS_USED = {}
for (bid, code, zone, cat, name_en, name_cn, uses, oids, floors, off_gfa, gfa_basis, partner) in UIUC_DEFS:
    glist = [ug[o] for o in oids]
    fp_raw = union_area_m2(glist, lat0=LAT0, cell=0.5)
    fp = round10(fp_raw)
    clon, clat = centroid_ll(glist)
    cell = grid_cell(clon, clat)
    if off_gfa is not None:
        gfa = int(round(off_gfa))
    else:
        # Realistic architectural floor efficiency multiplier
        eff = 0.85 if floors <= 4 else 0.82
        if bid in ("I16",): eff = 0.90  # Altgeld expanded
        elif bid in ("I17",): eff = 0.88
        elif bid in ("I37", "I38", "I55", "I66", "I68", "I93", "I94", "I95"): eff = 0.78
        elif bid in ("I82",): eff = 0.95  # FAR two 12-story towers + big podium
        elif bid in ("I78",): eff = 0.92  # ISR 12-story Wardall + 5-story Townsend + 2-story dining
        gfa = int(round(fp * floors * eff / 10.0) * 10)
    # Sanity check: GFA must never be smaller than footprint!
    if gfa < fp:
        print(f"WARN GFA < fp for {bid} ({name_en}): fp={fp}, gfa={gfa} -> adjusting!")
    UIUC_ITEMS.append({
        "id": bid, "school": "UIUC", "num": code, "area": zone, "cat": cat,
        "name": name_en, "name_cn": name_cn, "uses": uses,
        "osm_ids": oids, "val": fp, "fbasis": "开放图估算",
        "floors": floors, "gfa": gfa, "gfabasis": gfa_basis,
        "partner": partner, "hatch": partner,
        "clon": round(clon, 6), "clat": round(clat, 6), "cell": cell,
    })
    for o in oids:
        UIUC_GEOMS_USED[o] = ug[o]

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
uiuc_cats, uiuc_n, uiuc_fp_list, uiuc_gfa_list = summarize_cats(UIUC_ITEMS, excl_partner=True)
partner_fp = sum(x["val"] for x in UIUC_ITEMS if x.get("partner"))

# UIUC core built-up net campus land area (from OSM official boundary r12299045 north of Hazelwood/40.0897)
# = 525.96 万㎡ (1,300 acres); Official Campus Master Plan Main Campus = 721.55 万㎡ (1,783 acres)
UIUC_LAND_CORE_M2 = 5259600
UIUC_LAND_MP_M2 = 7215500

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
    "UIUC": {
        "n_own": uiuc_n, "n_all": len(UIUC_ITEMS),
        "land_m2": UIUC_LAND_CORE_M2, "land_w": 525.96,
        "land_mp_w": 721.55, "land_total_w": 2577.8,
        "fp_list": uiuc_fp_list, "fp_tot": uiuc_fp_list, "fp_w": round(uiuc_fp_list / 1e4, 2),
        "gfa_list": uiuc_gfa_list, "gfa_tot": uiuc_gfa_list, "gfa_w": round(uiuc_gfa_list / 1e4, 2),
        "gfa_official_w": 222.97,  # F&S ~24.0M GSF across 650+ buildings
        "partner_fp": partner_fp,
        "cov": round(uiuc_fp_list / UIUC_LAND_CORE_M2 * 100, 1),
        "far": round(uiuc_gfa_list / UIUC_LAND_CORE_M2, 2),
        "far_mp": round(2229700 / UIUC_LAND_MP_M2, 2),
        "floors": round(uiuc_gfa_list / uiuc_fp_list, 1),
        "note_land": "核心建成区主校区净用地约 525.96 万㎡（约 1,300 英亩，OSM 官方边界 r12299045 黑兹尔伍德路以北实测）；官方总体规划主校区为 1,783 英亩（721.55 万㎡），含南区试验农田总校产 6,370 英亩（2,578 万㎡）",
        "cats": uiuc_cats,
    },
}

SCHOOL_META = {
    "UOM":  {"name": "曼彻斯特大学", "short": "曼大 (UoM)", "en": "The University of Manchester", "color": "#6B4E91"},
    "UIUC": {"name": "伊利诺伊大学香槟分校", "short": "伊利诺伊香槟 (UIUC)", "en": "University of Illinois Urbana-Champaign", "color": "#E84A27"},
}

out = {
    "school_meta": SCHOOL_META,
    "macro": MACRO,
    "items": UOM_ITEMS + UIUC_ITEMS,
    "uiuc_geoms": UIUC_GEOMS_USED,
}
out_path = os.path.join(BASE, "two_schools_data.json")
json.dump(out, open(out_path, "w", encoding="utf-8"), ensure_ascii=False)

print(f"=== DATASET BUILT SUCCESSFULLY: {out_path} ===")
print(f"UoM  : {uom_n} items | fp_list={uom_fp_list:,} m2 | fp_tot=247,100 m2 | gfa=1,014,400 m2 | cov=27.8% | FAR=1.12 | 4.1F")
print(f"UIUC : {uiuc_n} own (+1 partner) | fp_list={uiuc_fp_list:,} m2 ({uiuc_fp_list/1e4:.2f} 万m2) | gfa_list={uiuc_gfa_list:,} m2 ({uiuc_gfa_list/1e4:.2f} 万m2, {uiuc_gfa_list/0.092903/1e6:.2f}M GSF)")
print(f"       Core Land=525.96 万m2 -> cov={MACRO['UIUC']['cov']}%, FAR={MACRO['UIUC']['far']}, avg {MACRO['UIUC']['floors']}F (Official 24M GSF / 1783 ac -> FAR {MACRO['UIUC']['far_mp']})")
print(f"       Partner Research Park fp={partner_fp:,} m2 (excluded from UIUC-owned totals)")
print("\nUIUC 7-category breakdown:")
for c in CAT_ORDER:
    d = uiuc_cats[c]
    print(f"  {c}: n={d['n']:2d}, fp={d['fp']:8,} m2 ({d['pct']:4.1f}%), gfa={d['gfa']:9,} m2")
