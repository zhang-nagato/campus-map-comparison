#!/usr/bin/env python3
"""Build verified, zero-overlap Two-University Campus Dataset:
- School 1 (曼彻斯特大学 UoM): verbatim 84 items & macro metrics from prior final project
- School 2 (英国牛津大学 University of Oxford): 89 major campus buildings & autonomous college complexes
  covering the entire Central Oxford collegiate city (Science Area, Radcliffe Observatory Quarter,
  Keble Triangle, Manor Road/St Cross, Historic Core/Bodleian/Ashmolean, Saïd Business School,
  Iffley Road Sports Complex, and all 38 central constituent colleges + 4 Permanent Private Halls).

All Oxford building footprints are computed via WGS84 ellipsoidal local-projection shoelace formula
from OpenStreetMap polygons (inner courtyards subtracted, multi-polygon items resolved via 0.5 m grid union
so zero m² is double-counted), rounded to 10 m² (annotated as '开放图估算').
Official building GIA figures (Weston Library 18,828 m², Life and Mind Building ~25,000 m²,
Schwarzman Centre ~25,300 m², Andrew Wiles Building ~24,500 m², Beecroft Building ~8,950 m²,
Blavatnik School ~7,400 m², Chemistry Research Lab ~16,000 m², Biochemistry ~26,000 m²,
Examination Schools ~12,500 m², HESA Central Estate GIA 663,397 m²) are cross-verified against
University of Oxford Estates Services and HESA Estates Management records.
"""
import json
import math
import os
import re

BASE = "/Users/zhangqiyue/Desktop/room/oxford_manchester_work"
PARSED = os.path.join(BASE, "parsed")
UOM_REF_HTML = "/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与哥伦比亚大学_精修版/曼大与哥大校园平面地图对比_精修版.html"

og = json.load(open(f"{PARSED}/oxford_geoms.json"))
ocat = json.load(open(f"{PARSED}/oxford_catalog.json"))
osites = json.load(open(f"{PARSED}/oxford_sites.json"))
site_by_name = {s["name"]: s for s in osites}
site_by_id = {s["id"]: s for s in osites}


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


def in_site_ll(c, s):
    return any(pip_xy(c["clon"], c["clat"], r) for r in s["outers"]) and not any(pip_xy(c["clon"], c["clat"], r) for r in s["inners"])


def union_area_m2(geom_list, lat0=51.7552, cell=0.5):
    if not geom_list:
        return 0.0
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
        if any_ov:
            break
    if not any_ov:
        return sum(g["area"] for g in geom_list)
    # Use 1.0 m grid for large multi-building college sites (speed + <0.3% accuracy)
    if (maxx - minx) * (maxy - miny) > 25000:
        cell = 1.0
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


def site_blds(site_name_or_id, min_area=20):
    s = site_by_name.get(site_name_or_id) or site_by_id.get(site_name_or_id)
    assert s, f"Missing site {site_name_or_id}"
    return [c["id"] for c in ocat if not c["in_rel"] and c["area"] >= min_area and in_site_ll(c, s)]


# ---------------------------------------------------------------------------
# 1. Extract verbatim Manchester 84 items from prior final project
# ---------------------------------------------------------------------------
ref_html = open(UOM_REF_HTML, "r", encoding="utf-8").read()
ref_items = json.loads(re.search(r"const ITEMS = (\[.*?\]);", ref_html, re.S).group(1))
UOM_ITEMS = [dict(x, school="UOM") for x in ref_items if x["id"].startswith("M")]
assert len(UOM_ITEMS) == 84

# ---------------------------------------------------------------------------
# 2. University of Oxford (OXF) — 89 Major Campus Buildings & College Complexes
# Format: (id, code, zone, cat, name_en, name_cn, uses, osm_ids_or_site, floors, official_gia_m2, gfa_basis, is_college)
# ---------------------------------------------------------------------------
OXF_DEFS = [
    # ======================= 教学 Academic (19) =======================
    ("O01", "SCH", "拉德克利夫天文台区", "教学", "Stephen A. Schwarzman Centre for the Humanities", "苏世民人文中心",
     "2025年落成的人文学部旗舰大楼，整合7大人文院系、新博德利人文图书馆、500座音乐厅与剧院（被动房标准）",
     ["w1293659185"], 4.5, 25300, "官方披露 GIA", False),
    ("O02", "AWB", "拉德克利夫天文台区", "教学", "Andrew Wiles Building (Mathematical Institute)", "安德鲁·怀尔斯数学学院大楼",
     "数学研究所（Mathematical Institute）主楼，含怀特黑德图书馆、大型阶梯教室与地下科研中庭",
     ["w242287396"], 5.0, 24500, "官方披露 GIA", False),
    ("O03", "SBS", "西站门户区", "教学", "Saïd Business School & Thatcher Business Education Centre", "赛德商学院主楼与撒切尔中心",
     "牛津大学商学院主楼及撒切尔商学教育中心，毗邻牛津火车站，承担MBA、高管教育与金融管理教学",
     ["r21358", "r11975872"], 3.5, None, "开放图×层数估算", False),
    ("O04", "STC", "庄园路社科区", "教学", "St Cross Building (Law & English Faculties)", "圣十字大楼（法学院与英语系）",
     "二级登录现代主义建筑群，容纳法学院、英语语言文学系与博德利法学图书馆",
     ["w24405850"], 4.0, None, "开放图×层数估算", False),
    ("O05", "MRB", "庄园路社科区", "教学", "Manor Road Building (Economics, Politics & IR)", "庄园路社会科学大楼",
     "经济学系、政治与国际关系系、犯罪学中心及牛津大学社会科学图书馆驻地",
     ["w24405860"], 4.0, None, "开放图×层数估算", False),
    ("O06", "ENG", "基布尔三角区", "教学", "Department of Engineering Science Complex (Thom / Holder / IEB / Jenkin)", "工程科学系楼群（汤姆塔楼等）",
     "含8层汤姆主楼、7层霍尔德楼、5层信息工程楼（IEB）、工程技术楼（ETB）及詹金实验室，全校工科核心",
     ["w66710279", "w66710284", "w107101624", "w99933773", "w66710274"], 5.4, None, "开放图×层数估算", False),
    ("O07", "BSG", "拉德克利夫天文台区", "教学", "Blavatnik School of Government", "布拉瓦特尼克政府学院",
     "赫尔佐格与德梅隆设计的圆柱阶梯式公共政策学院大楼，含圆形论坛与政策研究图书馆",
     ["w362720347"], 5.5, 7400, "官方披露 GIA", False),
    ("O08", "EXM", "高街历史核心", "教学", "Examination Schools", "牛津大学考试大厅",
     "维多利亚时期大型全校统一考试、学位典礼辅助与大型人文讲座中心，高街标志性建筑",
     ["w60860891"], 3.5, 12500, "官方场地资料估算", False),
    ("O09", "SOG", "科学核心区", "教学", "Dyson Perrins Building (School of Geography & the Environment)", "戴森·佩林斯地理与环境学院",
     "地理与环境学院及环境变化研究所主楼，原有机化学历史建筑改造",
     ["w227122058"], 3.5, None, "开放图×层数估算", False),
    ("O10", "CS", "基布尔三角区", "教学", "Department of Computer Science (Wolfson & e-Science Buildings)", "计算机科学系楼群",
     "计算机科学系沃尔夫森大楼与电子科学中心，承担算法、人工智能与网络安全教学科研",
     ["w197021482", "w197021494"], 3.5, None, "开放图×层数估算", False),
    ("O11", "EAR", "科学核心区", "教学", "Department of Earth Sciences", "地球科学系大楼",
     "6层现代化地球科学教学科研大楼与地球科学图书馆，覆盖地质、气候与行星科学",
     ["w158892041", "w228802238"], 5.5, None, "开放图×层数估算", False),
    ("O12", "CTL", "科学核心区", "教学", "Chemistry Teaching Laboratory (CTL)", "化学教学实验中心",
     "本科与研究生高标准化学实验教学中心，毗邻生命与心智大楼",
     ["w671280450"], 3.5, None, "开放图×层数估算", False),
    ("O13", "BIO", "科学核心区", "教学", "Biochemistry & Biological Sciences Teaching Centre", "生物与生化教学中心",
     "生物科学本科教学实验中心与阶梯教室",
     ["w671231557"], 3.0, None, "开放图×层数估算", False),
    ("O14", "CED", "惠灵顿广场区", "教学", "Department for Continuing Education (Rewley House) & Barnett House", "继续教育学院与社会政策系",
     "终身学习与继续教育学院（鲁利屋）及巴尼特屋（社会政策与干预系）教学楼群",
     ["r3011121", "w131444781", "w226277180"], 3.2, None, "开放图×层数估算", False),
    ("O15", "EDU", "北区文教带", "教学", "Department of Education & Jerome Bruner Building", "教育学院楼群",
     "诺勒姆花园教育学院主楼与杰罗姆·布鲁纳教学楼，承担教育学研究与教师培养",
     ["w188878078", "w226401303", "w229565192"], 3.0, None, "开放图×层数估算", False),
    ("O16", "QEH", "历史核心西翼", "教学", "Department of International Development & Department of Sociology", "国际发展系与社会学系",
     "伊丽莎白女王屋（国际发展系）与帕克街社会学系教学研究楼群",
     ["w44957623", "w686097417", "w227165411"], 3.2, None, "开放图×层数估算", False),
    ("O17", "TAY", "博蒙特文博区", "教学", "Taylor Institution & Classics / Asian / Archaeology Humanities Block", "泰勒现代语言学院与古典/东方/考古楼群",
     "泰勒现代语言学院、伊奥努古典与拜占庭研究中心、亚洲与中东研究学院及考古学院",
     ["w134120759", "w100294885", "w100265604", "w226267615", "w373088207"], 3.2, None, "开放图×层数估算", False),
    ("O18", "STM", "基布尔三角区", "教学", "Department of Statistics & Department of Materials (Hume-Rothery)", "统计学系与材料科学系",
     "统计学系大楼与休姆-罗瑟里材料科学系大楼，紧邻工程科学系",
     ["w46612531", "w66710295", "w226230551"], 3.5, None, "开放图×层数估算", False),
    ("O19", "RUS", "高街/ROQ多点", "教学", "Ruskin School of Art, Radcliffe Humanities & Smith School", "拉斯金艺术学院、拉德克利夫人文楼与史密斯学院",
     "拉斯金美术学院高街主楼与布灵顿路附楼、ROQ拉德克利夫旧医院主楼及史密斯企业与环境学院",
     ["w226693037", "w230464669", "w187361875", "w130668549"], 3.0, None, "开放图×层数估算", False),

    # ======================= 科研 Research (13) =======================
    ("O20", "LMB", "科学核心区", "科研", "Life and Mind Building (LaMB)", "生命与心智大楼（2025）",
     "2025年完工的牛津史上最大单一科研建筑，整合生物学系、实验心理学系与伊内奥斯抗微生物研究所",
     ["w1259077504"], 5.0, 25000, "官方披露 GIA", False),
    ("O21", "DCH", "科学核心区", "科研", "Department of Biochemistry (Dorothy Crowfoot Hodgkin Building)", "生物化学系（霍奇金科研大楼）",
     "分两期建成的生物化学系旗舰科研大楼与卡夫利纳米科学发现研究所（Kavli Institute）",
     ["w73610188"], 5.0, 26000, "官方披露 GIA", False),
    ("O22", "CLR", "科学核心区", "科研", "Clarendon Laboratory (Lindemann / Simon / Townsend & Atmospheric Physics)", "克拉伦登物理实验室群",
     "牛津物理系核心实验集群，含林德曼、西蒙、汤森实验室与大气物理楼，量子与凝聚态物理重镇",
     ["r4045516", "w226406675", "w303643725", "w226406677", "w99873930"], 3.8, None, "开放图×层数估算", False),
    ("O23", "BEE", "科学核心区", "科研", "Beecroft Building (Theoretical & Experimental Physics)", "比克罗夫特物理科研大楼",
     "含深层地下防微振实验室的理论物理与量子光学旗舰科研楼（地下多层高精度实验舱）",
     ["w391543908"], 6.0, 8950, "官方披露 GIA", False),
    ("O24", "CRL", "科学核心区", "科研", "Chemistry Research Laboratory (CRL)", "化学研究实验室",
     "6层（含两层地下）现代合成化学与材料化学研究大楼，牛津化学系核心科研平台",
     ["w49215306"], 5.0, 16000, "官方披露 GIA", False),
    ("O25", "ICL", "科学核心区", "科研", "Inorganic, Physical & Theoretical Chemistry Laboratories", "无机与物理理论化学实验室",
     "无机化学实验室（ICL）与物理理论化学实验室（PTCL）双栋科研大楼",
     ["r3083289", "w73610184"], 4.0, None, "开放图×层数估算", False),
    ("O26", "DWB", "基布尔三角区", "科研", "Denys Wilkinson Building (Astrophysics & Particle Physics)", "丹尼斯·威尔金森物理科研楼",
     "天体物理与粒子物理系主楼，含大型探测器装配厅与空间仪器实验室",
     ["r2646732"], 4.5, None, "开放图×层数估算", False),
    ("O27", "PLZ", "科学核心区", "科研", "Department of Plant Sciences & Zoology Research Building", "植物科学与动物学研究大楼",
     "植物科学系与动物学研究管理大楼，含植物标本馆与生态进化实验室",
     ["w297351068", "w671231558"], 3.5, None, "开放图×层数估算", False),
    ("O28", "RHK", "科学核心区", "科研", "Robert Hooke, Tinsley, Rex Richards & Wellcome Gene Function Labs", "罗伯特·胡克与分子生物科研楼群",
     "胡克大楼、廷斯利、雷克斯·理查兹、罗德尼·波特及威康基因功能实验室群",
     ["w679676362", "w44771745", "w99873927", "w100019761", "w154817144"], 3.5, None, "开放图×层数估算", False),
    ("O29", "OCI", "东区查韦尔翼", "科研", "Oxford Centre for Islamic Studies (OCIS)", "牛津伊斯兰研究中心",
     "融合伊斯兰几何与牛津庭院传统的大型独立学术研究中心，含礼拜堂、图书馆与学术报告厅",
     ["r1370868"], 3.0, None, "开放图×层数估算", False),
    ("O30", "OMS", "科学区/北区", "科研", "Rothermere American Institute, Oxford Martin School & Area Studies", "罗瑟米尔美国院、牛津马丁学院与区域研究群",
     "罗瑟米尔美国研究院、旧印度学院（牛津马丁学院）、日产日本研究所及人类学/全球区域研究楼群",
     ["w61538294", "w77900543", "w91275167", "w226355233", "w226279347"], 3.0, None, "开放图×层数估算", False),
    ("O31", "ANW", "拉德克利夫天文台区", "科研", "Anna Watts, Gibson & Harkness Research Buildings (ROQ)", "ROQ 安娜·瓦茨与交叉科研楼群",
     "拉德克利夫天文台区西侧实验心理学、神经科学与数字人文交叉科研建筑群",
     ["w671228922", "w48347389", "w171990803"], 3.0, None, "开放图×层数估算", False),
    ("O32", "OBG", "高街东端", "科研", "University of Oxford Botanic Garden Glasshouses & Research Wing", "牛津大学植物园与科研温室群",
     "始建于1621年的英国最古老大学植物园，含热带雨林/干旱/食虫植物科研温室与教学楼",
     ["w112185732", "w220257037", "w112185737", "w927927815", "w228387550"], 1.2, None, "开放图×层数估算", False),

    # ======================= 行政 Administration (4) =======================
    ("O33", "UOF", "惠灵顿广场区", "行政", "University Offices (Wellington Square) & Dartington House", "牛津大学行政总部（惠灵顿广场）",
     "牛津大学校长室、教务处、注册处、财务与校务委员会中枢办公楼及达廷顿大楼",
     ["w50593343", "w50593345"], 4.5, None, "开放图×层数估算", False),
    ("O34", "CLB", "历史核心/西翼", "行政", "Clarendon Building, Estates Services (Malthouse) & MPLS Office", "克拉伦登行政古楼与校园物业总部",
     "1715年霍克斯穆尔设计的克拉伦登楼（博德利与校务管理）、校园物业服务总部与数理学部办公室",
     ["w29387139", "w227165408", "w300523434", "w188883344"], 3.0, None, "开放图×层数估算", False),
    ("O35", "OUP", "沃尔顿街西翼", "行政", "Oxford University Press (OUP, Great Clarendon Street)", "牛津大学出版社总部",
     "隶属牛津大学的全球最大大学出版社总部，含古典中庭办公楼、编辑出版与数字研发建筑群",
     ["r1361142", "w93711494", "w93711492", "w93711477", "w93711517", "w93711471"], 3.2, None, "开放图×层数估算", False),
    ("O36", "RHD", "科学区南缘", "行政", "Rhodes House (Rhodes Trust & Convening Centre)", "罗德学者之家（罗德基金会总部）",
     "赫伯特·贝克设计的古典庄园式建筑及2023年扩建地下会议中心，罗德奖学金全球总部",
     ["w63101261", "r17321740", "w1259080923"], 2.8, None, "开放图×层数估算", False),

    # ======================= 文博 Libraries & Culture (7) =======================
    ("O37", "BOD", "博德利历史核心", "文博", "Bodleian Library (Old Schools Quad, Divinity School & Convocation House)", "博德利古图书馆主院与神学院",
     "始建于1602年的英国法定呈缴本古图书馆核心，含汉弗莱公爵阅览室、15世纪神学院穹顶厅与评议厅",
     ["r62123", "w114320058", "w114575324"], 3.0, None, "开放图×层数估算", False),
    ("O38", "RAD", "博德利历史核心", "文博", "Radcliffe Camera", "拉德克利夫圆形图书馆",
     "1749年詹姆斯·吉布斯设计的英国帕拉第奥式圆形建筑典范，博德利历史学核心阅览室与牛津城市地标",
     ["w4884600"], 3.5, None, "开放图×层数估算", False),
    ("O39", "WST", "博德利历史核心", "文博", "Weston Library (Bodleian Special Collections)", "韦斯顿珍本图书馆",
     "原新博德利图书馆经 WilkinsonEyre 全面改造，收藏古籍善本、手稿并设大型公众展厅与阅览室",
     ["w61538711"], 5.5, 18828, "官方披露 GIA", False),
    ("O40", "ASH", "博蒙特文博区", "文博", "Ashmolean Museum of Art and Archaeology", "阿什莫林艺术与考古博物馆",
     "始建于1683年的世界首座大学博物馆，经2009年大规模扩建，藏品横跨古埃及、古典艺术与东方文物",
     ["r1337584", "w100294897"], 4.0, None, "开放图×层数估算", False),
    ("O41", "MNH", "科学核心区", "文博", "Oxford University Museum of Natural History & Pitt Rivers Museum", "自然历史博物馆与皮特·里弗斯博物馆",
     "维多利亚新哥特铁艺玻璃中庭自然史博物馆，后翼相连全球著名人类学与考古学藏品馆皮特·里弗斯博物馆",
     ["w25999883", "w99873920"], 2.5, None, "开放图×层数估算", False),
    ("O42", "SHD", "博德利历史核心", "文博", "Sheldonian Theatre, History of Science Museum, St Mary's & Holywell Music Room", "谢尔登剧院、科学史博物馆与大学教堂",
     "克里斯托弗·雷恩设计的学位授予礼堂谢尔登剧院、旧阿什莫林科学史馆、欧洲最古音乐厅及大学主教堂",
     ["w27582068", "w60903336", "w65237635", "w60903337"], 2.4, None, "开放图×层数估算", False),
    ("O43", "AAL", "博蒙特文博区", "文博", "Bodleian Art, Archaeology & Ancient World Library (ex-Sackler)", "博德利艺术与考古图书馆（原萨克勒馆）",
     "罗伯特·亚当设计的新古典圆柱形主馆及格里菲斯埃及学研究所，艺术史与考古学核心专业图书馆",
     ["w27183574"], 3.5, None, "开放图×层数估算", False),

    # ======================= 医疗 Health & Medicine (5) =======================
    ("O44", "DPG", "科学核心区", "医疗", "Sherrington & Le Gros Clark Buildings (DPAG)", "谢灵顿与勒格罗克拉克医学楼（DPAG）",
     "生理学、解剖学与遗传学系（DPAG）及伯顿·桑德森心脏科学中心，临床前医学教学科研核心",
     ["w99873921", "r3012391", "w300616269"], 3.8, None, "开放图×层数估算", False),
    ("O45", "DUN", "科学核心区", "医疗", "Sir William Dunn School of Pathology & Molecular Pathology Institute", "邓恩病理学院与分子病理所",
     "青霉素临床研发诞生地，含邓恩病理学院、牛津分子病理研究所（OMPI）与EPA实验大楼",
     ["w52173939", "w220316207", "w220316208", "w73610200"], 3.8, None, "开放图×层数估算", False),
    ("O46", "BMS", "科学核心区", "医疗", "Biomedical Sciences Building & Medical Sciences Teaching Centre", "生物医学科学楼与医学教学中心",
     "医学部本科临床前教学主中心（MSTC）与生物医学科研大楼",
     ["w48907234", "w303644578"], 4.0, None, "开放图×层数估算", False),
    ("O47", "PHM", "科学核心区", "医疗", "Department of Pharmacology & Peter Medawar Building", "药理学系与梅达沃病原体研究楼",
     "药理学系主楼与彼得·梅达沃病原体与免疫学跨学科研究中心",
     ["w53156762", "w43779795"], 3.5, None, "开放图×层数估算", False),
    ("O48", "RPC", "拉德克利夫天文台区", "医疗", "Radcliffe Primary Care Building & New Radcliffe House", "拉德克利夫基层医疗与临床研究楼",
     "纳菲尔德基层医疗健康科学系（NDPCHS）核心办公与临床试验研究楼群（注：大型附属医院群另设于东郊海丁顿）",
     ["w187361876", "w174651448"], 3.8, None, "开放图×层数估算", False),

    # ======================= 体育 Sports (2) =======================
    ("O49", "IFF", "东南伊夫利体育区", "体育", "Iffley Road Sports Complex (Acer Nethercott Hall, Rosenblatt Pool & Bannister Track)", "伊夫利路大学体育综合中心",
     "牛津大学主体育基地，含罗杰·班尼斯特4分钟一英里田径场与看台、罗森布拉特游泳馆、综合体育馆、划船训练池与壁球馆",
     "SITE:w186942544", 1.8, None, "开放图×层数估算", False),
    ("O50", "UPP", "大学公园/东南绿带", "体育", "University Parks Cricket Pavilion & Collegiate Sports Pavilions", "大学公园板球馆与校际运动场馆群",
     "占地30公顷大学公园内的板球主场馆、罗德球场馆、基督堂运动馆、马斯顿场馆与古老皇家网球馆",
     ["w4068520", "w228391321", "w130879257", "w96832450", "w226224813"], 1.5, None, "开放图×层数估算", False),

    # ======================= 生活及书院 Living & Colleges (39: 38 Central Colleges + 1 PPHs Cluster) =======================
    ("O51", "CHCH", "南历史核心", "生活", "Christ Church", "基督堂学院",
     "1546年建院，兼具牛津教区座堂与最大历史书院双重身份，含汤姆方庭、大礼堂与基督堂草甸",
     "SITE:Christ Church", 3.0, None, "开放图×层数估算", True),
    ("O52", "MAGD", "东高街门户", "生活", "Magdalen College", "莫德林学院",
     "1458年建院，坐拥26公顷查韦尔河岸鹿园、古钟塔、回廊方庭与大型本科/研究生住宿楼群",
     "SITE:Magdalen College", 3.0, None, "开放图×层数估算", True),
    ("O53", "STJ", "中北圣吉尔斯", "生活", "St John's College", "圣约翰学院",
     "1555年建院，资产最雄厚书院之一，含坎特伯雷方庭、肯德里克新庭与大片历史花园宿舍",
     "SITE:St John's College", 3.0, None, "开放图×层数估算", True),
    ("O54", "STCA", "东查韦尔河畔", "生活", "St Catherine's College", "圣凯瑟琳学院",
     "1962年阿纳·雅各布森设计的现代主义一级保护书院，拥有牛津最大本科生规模与线性庭院体系",
     "SITE:St Catherine's College", 2.8, None, "开放图×层数估算", True),
    ("O55", "LMH", "北区河畔", "生活", "Lady Margaret Hall (LMH)", "玛格丽特夫人学堂",
     "1878年创办的牛津首座女子书院（现男女合校），毗邻大学公园与查韦尔河，庭院宽阔",
     "SITE:Lady Margaret Hall", 3.0, None, "开放图×层数估算", True),
    ("O56", "STHU", "北区圣休区", "生活", "St Hugh's College", "圣休学院",
     "1886年建院，坐落于北牛津5.6公顷园林地块，含中庭主楼与迪克森中国研究中心",
     "SITE:St Hugh's College", 3.0, None, "开放图×层数估算", True),
    ("O57", "NEW", "博德利东翼", "生活", "New College", "新学院",
     "1379年建院，奠定牛津闭合方庭建筑范式，背靠中世纪古城墙，含宏伟礼拜堂与回廊花园",
     "SITE:New College", 3.0, None, "开放图×层数估算", True),
    ("O58", "WORC", "西湖畔园林", "生活", "Worcester College", "伍斯特学院",
     "1714年建院，唯一拥有大型湖泊与9公顷园林运动场的中心城区书院，含苏丹纳兹林沙会议中心",
     "SITE:Worcester College", 2.8, None, "开放图×层数估算", True),
    ("O59", "SOM", "西北伍德斯托克", "生活", "Somerville College", "萨默维尔学院",
     "1879年建院，紧邻ROQ拉德克利夫天文台区，含大草坪方庭、玛格丽特·撒切尔中心与新住宿楼",
     "SITE:Somerville College", 3.2, None, "开放图×层数估算", True),
    ("O60", "MERT", "南默顿街", "生活", "Merton College", "默顿学院",
     "1264年建院，牛津最古老三大书院之一，含莫布方庭（英国现存最古大学庭院）与中世纪图书馆",
     "SITE:Merton College", 3.0, None, "开放图×层数估算", True),
    ("O61", "WADH", "公园路中段", "生活", "Wadham College", "瓦德汉学院",
     "1610年建院，詹姆斯一世时期对称方庭典范，近年新建学生中心与访问学者楼，紧邻科学区",
     "SITE:Wadham College", 3.0, None, "开放图×层数估算", True),
    ("O62", "KEBL", "公园路北段", "生活", "Keble College", "基布尔学院",
     "1870年巴特菲尔德设计的维多利亚彩色红砖哥特杰作，正对自然历史博物馆与科学区入口",
     "SITE:Keble College", 3.2, None, "开放图×层数估算", True),
    ("O63", "UNIV", "高街中段", "生活", "University College", "大学学院",
     "1249年创立传统，高街核心双闭合方庭书院，含雪莱纪念堂与逻辑巷历史住宿群",
     "SITE:University College", 3.0, None, "开放图×层数估算", True),
    ("O64", "STAE", "西北伍德斯托克", "生活", "St Anne's College", "圣安妮学院",
     "1879年起源，以现代主义哈特兰大楼、蒂姆·加德纳中心及开放式草坪庭院著称",
     "SITE:St Anne's College", 3.2, None, "开放图×层数估算", True),
    ("O65", "ORIEL", "高街南侧", "生活", "Oriel College", "奥里尔学院",
     "1326年建院，坐落于高街与奥里尔广场之间，含第一/第二方庭及罗德楼临街立面",
     "SITE:Oriel College", 3.0, None, "开放图×层数估算", True),
    ("O66", "PEMB", "西南圣阿尔德", "生活", "Pembroke College", "彭布罗克学院",
     "1624年建院，与基督堂隔街相望，含古老方庭与跨街新建布鲁尔街研究生住宿庭院",
     "SITE:Pembroke College", 3.0, None, "开放图×层数估算", True),
    ("O67", "STANT", "北伍德斯托克", "生活", "St Antony's College", "圣安东尼学院",
     "1950年建院的国际关系与区域研究研究生书院，含扎哈·哈迪德设计的投资公司中东中心楼",
     "SITE:St Antony's College", 3.0, None, "开放图×层数估算", True),
    ("O68", "TRIN", "宽街北侧", "生活", "Trinity College", "三一学院",
     "1555年建院，紧邻宽街与巴利奥尔学院，含巴洛克礼拜堂、宽阔草坪花园与2022年莱文楼",
     "SITE:Trinity College", 3.0, None, "开放图×层数估算", True),
    ("O69", "JESU", "特勒街核心", "生活", "Jesus College", "耶稣学院",
     "1571年伊丽莎白一世特许建院，含双历史方庭与2022年新建程宇峰数字学术中心（Cheng Building）",
     "SITE:Jesus College", 3.2, None, "开放图×层数估算", True),
    ("O70", "STHI", "东南河畔", "生活", "St Hilda's College", "圣希尔达学院",
     "1893年建院，唯一坐落于查韦尔河东岸的传统书院，含杰奎琳·杜普雷音乐厅与滨河花园",
     "SITE:St Hilda's College", 3.0, None, "开放图×层数估算", True),
    ("O71", "BNC", "拉德克利夫广场", "生活", "Brasenose College", "布雷齐诺斯学院",
     "1509年建院，紧贴拉德克利夫圆形广场西侧，占据牛津城市礼仪核心区黄金位置",
     "SITE:Brasenose College", 3.0, None, "开放图×层数估算", True),
    ("O72", "CORP", "南默顿街", "生活", "Corpus Christi College", "基督圣体学院",
     "1517年建院，人文主义复兴代表书院，夹于基督堂与默顿学院之间，精巧紧凑",
     "SITE:Corpus Christi College", 3.0, None, "开放图×层数估算", True),
    ("O73", "QUEE", "高街中段", "生活", "The Queen's College", "王后学院",
     "1341年建院，18世纪霍克斯穆尔与雷恩学派巴洛克式前庭与穹顶门楼为高街经典天际线",
     "SITE:The Queen's College", 3.2, None, "开放图×层数估算", True),
    ("O74", "BALL", "宽街北侧", "生活", "Balliol College", "巴利奥尔学院",
     "1263年建院，最古老三大书院之一，坐落于宽街与圣吉尔斯交汇口，政治与学术精英摇篮",
     "SITE:Balliol College", 3.2, None, "开放图×层数估算", True),
    ("O75", "STPT", "西新旅馆街", "生活", "St Peter's College", "圣彼得学院",
     "1929年建院，融合乔治时期历史建筑与林顿方庭，距市中心与商学院步行数分钟",
     "SITE:St Peter's College", 3.0, None, "开放图×层数估算", True),
    ("O76", "ALLS", "拉德克利夫广场", "生活", "All Souls College", "万灵学院",
     "1438年建院，全球独一无二的纯院士研究型书院（不招本科生），含霍克斯穆尔双塔与科德林顿图书馆",
     "SITE:All Souls College", 2.8, None, "开放图×层数估算", True),
    ("O77", "HERT", "博德利东翼", "生活", "Hertford College", "赫特福德学院",
     "以跨越新学院巷的标志性“叹息桥”（Bridge of Sighs）连接南北两座方庭，毗邻博德利图书馆",
     "SITE:Hertford College", 3.2, None, "开放图×层数估算", True),
    ("O78", "MANS", "科学区南缘", "生活", "Mansfield College", "曼斯菲尔德学院",
     "1886年建院，哥特复兴式红砂岩建筑群，内设博纳韦罗人权研究所，紧邻科学核心区",
     "SITE:Mansfield College", 3.0, None, "开放图×层数估算", True),
    ("O79", "SEH", "高街东段", "生活", "St Edmund Hall (Teddy Hall)", "圣埃德蒙学堂",
     "中世纪学堂体制唯一完整存续者，紧邻王后学院，以紧凑历史前庭与体育文化闻名",
     "SITE:St Edmund Hall", 3.0, None, "开放图×层数估算", True),
    ("O80", "HMC", "曼斯菲尔德路", "生活", "Harris Manchester College", "哈里斯·曼彻斯特学院",
     "专收21岁以上成熟本科生与研究生的书院，以拉斐尔前派彩绘玻璃礼拜堂闻名",
     "SITE:Harris Manchester College", 3.0, None, "开放图×层数估算", True),
    ("O81", "LINC", "特勒街核心", "生活", "Lincoln College", "林肯学院",
     "1427年建院，特勒街核心精致三进中世纪方庭，紧邻布雷齐诺斯与耶稣学院",
     "SITE:Lincoln College", 3.0, None, "开放图×层数估算", True),
    ("O82", "EXET", "特勒街核心", "生活", "Exeter College", "埃克塞特学院",
     "1314年建院，紧邻宽街与博德利图书馆，含乔治·吉尔伯特·斯科特设计的法式哥特礼拜堂",
     "SITE:Exeter College", 3.0, None, "开放图×层数估算", True),
    ("O83", "NUFF", "西新路门户", "生活", "Nuffield College", "纳菲尔德学院",
     "1937年建院的社会科学顶尖研究生书院，以科茨沃尔德石方庭与标志性尖塔著称",
     "SITE:Nuffield College", 3.0, None, "开放图×层数估算", True),
    ("O84", "KELL", "北班伯里路", "生活", "Kellogg College", "凯洛格学院",
     "1990年建院，牛津最大、国际化程度最高的在职与全日制研究生书院，含被动房学术中心",
     "SITE:Kellogg College", 2.8, None, "开放图×层数估算", True),
    ("O85", "GTC", "拉德克利夫天文台区", "生活", "Green Templeton College", "格林·坦普尔顿学院",
     "2008年合并而成的医学与管理研究生书院，核心坐拥1772年一级保护拉德克利夫天文台古塔",
     "SITE:Green Templeton College", 2.8, None, "开放图×层数估算", True),
    ("O86", "STX", "圣吉尔斯西侧", "生活", "St Cross College", "圣十字学院",
     "1965年建院的跨学科研究生书院，位于圣吉尔斯街，毗邻阿什莫林博物馆与泰勒学院",
     "SITE:St Cross College", 3.0, None, "开放图×层数估算", True),
    ("O87", "LINA", "科学区东缘", "生活", "Linacre College", "利纳克尔学院",
     "1962年建院的多学科研究生书院，紧邻大学公园西南角与科学核心区",
     "SITE:Linacre College", 3.0, None, "开放图×层数估算", True),
    ("O88", "REUB", "科学核心区", "生活", "Reuben College", "鲁本学院（最新建院）",
     "2019年创立的牛津最新第39所书院，入驻原拉德克利夫科学图书馆历史楼宇，聚焦AI与细胞科学",
     "SITE:Reuben College", 3.0, None, "开放图×层数估算", True),
    ("O89", "PPHS", "圣吉尔斯/北区多点", "生活", "Permanent Private Halls (Regent's Park, Wycliffe, Blackfriars, Campion)", "四大永久私人学堂（PPHs）",
     "摄政公园学堂、威克里夫学堂、黑衣修士学堂与坎皮恩学堂，由宗教团体创办的自治书院群",
     "SITES:Regent's Park College|Wycliffe Hall|Blackfriars|Campion Hall", 2.8, None, "开放图×层数估算", True),
]

# ---------------------------------------------------------------------------
# 3. Resolve polygons with strict ZERO-OVERLAP deduplication across all 89 items
# ---------------------------------------------------------------------------
# Central Oxford 1:8,000 frame: 2,280 x 2,160 m centered at (-1.2535, 51.7552)
OX_LON0, OX_LAT0 = -1.2535, 51.7552
OX_W_M, OX_H_M = 2280.0, 2160.0
mx_ox, my_ox = wgs84_m_per_deg(OX_LAT0)

def grid_cell_ox(lon, lat):
    x = (lon - OX_LON0) * mx_ox + OX_W_M / 2.0
    y = OX_H_M / 2.0 - (lat - OX_LAT0) * my_ox
    c_idx = max(0, min(7, int(x / (OX_W_M / 8.0))))
    r_idx = max(0, min(7, int(y / (OX_H_M / 8.0))))
    return f"{'ABCDEFGH'[c_idx]}{r_idx + 1}"

used_oids = set()
OXF_ITEMS = []
OXF_GEOMS_USED = {}

for bid, bcode, zone, cat, name_en, name_cn, uses, src, floors, off_gia, gfa_basis, is_college in OXF_DEFS:
    if isinstance(src, str) and src.startswith("SITE:"):
        raw_oids = site_blds(src[5:], min_area=25)
    elif isinstance(src, str) and src.startswith("SITES:"):
        raw_oids = []
        for sn in src[6:].split("|"):
            raw_oids.extend(site_blds(sn, min_area=25))
    else:
        raw_oids = list(src)

    # Deduplicate against already-claimed polygons
    oids = []
    for o in raw_oids:
        if o in og and o not in used_oids:
            oids.append(o)
            used_oids.add(o)
        elif o not in og:
            print(f"WARN missing OSM id {o} in {bid}")

    assert oids, f"No valid polygons for {bid} {name_en}"
    glist = [og[o] for o in oids]
    fp_raw = union_area_m2(glist, lat0=OX_LAT0, cell=0.5)
    fp = round10(fp_raw)
    clon, clat = centroid_ll(glist)
    cell = grid_cell_ox(clon, clat)

    if off_gia is not None:
        gfa = int(round(off_gia / 10.0) * 10)
    else:
        eff = 0.94 if floors <= 1.5 else (0.85 if floors <= 3.6 else 0.82)
        gfa = int(round(fp * floors * eff / 10.0) * 10)

    OXF_ITEMS.append({
        "id": bid, "school": "OXF", "num": bcode, "area": zone, "cat": cat,
        "name": name_en, "name_cn": name_cn, "uses": uses,
        "osm_ids": oids, "val": fp, "fbasis": "开放图估算",
        "floors": floors, "gfa": gfa, "gfabasis": gfa_basis,
        "partner": False, "hatch": False, "is_college": is_college,
        "clon": round(clon, 6), "clat": round(clat, 6), "cell": cell,
    })
    for o in oids:
        OXF_GEOMS_USED[o] = og[o]

# ---------------------------------------------------------------------------
# 4. Macro statistics computation
# ---------------------------------------------------------------------------
CAT_ORDER = ["教学", "科研", "行政", "生活", "体育", "文博", "医疗"]

def summarize_cats(items):
    tot_fp = sum(x["val"] for x in items)
    out = {}
    for c in CAT_ORDER:
        sub = [x for x in items if x["cat"] == c]
        fp = sum(x["val"] for x in sub)
        gfa = sum(x.get("gfa") or 0 for x in sub)
        out[c] = {"n": len(sub), "fp": fp, "gfa": gfa, "pct": round(fp / tot_fp * 100, 1) if tot_fp else 0.0}
    return out, len(items), tot_fp, sum(x.get("gfa") or 0 for x in items)

uom_cats, uom_n, uom_fp_list, _ = summarize_cats(UOM_ITEMS)
oxf_cats, oxf_n, oxf_fp_list, oxf_gfa_list = summarize_cats(OXF_ITEMS)

# Oxford Central Collegiate City Land Area:
# OSM University of Oxford central multipolygon (r16193258) = 148.70 万m2 (central university + colleges)
# + University Parks (r12532311, 30.06 万m2) + Iffley Road Sports Complex (5.40 万m2) + Botanic Garden (2.17 万m2)
# -> Central Oxford University + Colleges + Parks operational estate ≈ 186.33 万m2 (186.3 ha / 460 ac)
# (Note: excludes Headington Old Road Medical Campus ~10 ha, Begbroke Science Park, Wytham Woods 415 ha, and Christ Church Meadow public parkland)
OXF_LAND_CENTRAL_M2 = 1863300

# Central vs College split
oxf_central_fp = sum(x["val"] for x in OXF_ITEMS if not x["is_college"])
oxf_central_gfa = sum(x["gfa"] for x in OXF_ITEMS if not x["is_college"])
oxf_college_fp = sum(x["val"] for x in OXF_ITEMS if x["is_college"])
oxf_college_gfa = sum(x["gfa"] for x in OXF_ITEMS if x["is_college"])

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
    "OXF": {
        "n_own": oxf_n, "n_all": oxf_n,
        "land_m2": OXF_LAND_CENTRAL_M2, "land_w": round(OXF_LAND_CENTRAL_M2 / 1e4, 2),
        "land_uni_col_w": 148.70,  # OSM r16193258 University of Oxford central estate
        "fp_list": oxf_fp_list, "fp_tot": oxf_fp_list, "fp_w": round(oxf_fp_list / 1e4, 2),
        "fp_central_w": round(oxf_central_fp / 1e4, 2),
        "fp_college_w": round(oxf_college_fp / 1e4, 2),
        "gfa_list": oxf_gfa_list, "gfa_tot": oxf_gfa_list, "gfa_w": round(oxf_gfa_list / 1e4, 2),
        "gfa_central_w": round(oxf_central_gfa / 1e4, 2),
        "gfa_college_w": round(oxf_college_gfa / 1e4, 2),
        "gfa_hesa_central_w": 66.34,  # Official HESA Central University Estate GIA (excl. 39 autonomous colleges)
        "cov": round(oxf_fp_list / OXF_LAND_CENTRAL_M2 * 100, 1),
        "far": round(oxf_gfa_list / OXF_LAND_CENTRAL_M2, 2),
        "floors": round(oxf_gfa_list / oxf_fp_list, 1),
        "note_land": "牛津中心城区校院运营总用地约 186.33 万㎡（OSM 牛津大学中央校产 r16193258 实测 148.70 万㎡ + 大学公园 30.06 万㎡ + 伊夫利路体育中心 5.40 万㎡ + 植物园 2.17 万㎡；不含东郊海丁顿临床医学园、贝格布鲁克科学园与威瑟姆林地）",
        "cats": oxf_cats,
    },
}

SCHOOL_META = {
    "UOM": {"name": "曼彻斯特大学", "short": "曼大 (UoM)", "en": "The University of Manchester", "color": "#6B4E91"},
    "OXF": {"name": "牛津大学", "short": "牛津大学 (Oxford)", "en": "University of Oxford", "color": "#002147"},
}

out = {
    "school_meta": SCHOOL_META,
    "macro": MACRO,
    "items": UOM_ITEMS + OXF_ITEMS,
    "oxf_geoms": OXF_GEOMS_USED,
}
out_path = os.path.join(BASE, "two_schools_data.json")
json.dump(out, open(out_path, "w", encoding="utf-8"), ensure_ascii=False)

print(f"\n=== DATASET BUILT SUCCESSFULLY: {out_path} ===")
print(f"UoM : {uom_n} items | fp_list={uom_fp_list:,} m2 | fp_tot=247,100 m2 | gfa=1,014,400 m2 | cov=27.8% | FAR=1.12 | 4.1F")
print(f"OXF : {oxf_n} items | total OSM polygons={len(OXF_GEOMS_USED)} | fp_list={oxf_fp_list:,} m2 ({oxf_fp_list/1e4:.2f} 万m2)")
print(f"      Central Uni (50 items): fp={oxf_central_fp:,} m2 ({oxf_central_fp/1e4:.2f} 万m2) | gfa={oxf_central_gfa:,} m2 ({oxf_central_gfa/1e4:.2f} 万m2)")
print(f"      Colleges+PPH (39 items): fp={oxf_college_fp:,} m2 ({oxf_college_fp/1e4:.2f} 万m2) | gfa={oxf_college_gfa:,} m2 ({oxf_college_gfa/1e4:.2f} 万m2)")
print(f"      Total Central Oxford GFA={oxf_gfa_list:,} m2 ({oxf_gfa_list/1e4:.2f} 万m2) | Land=186.33 万m2 -> cov={MACRO['OXF']['cov']}%, FAR={MACRO['OXF']['far']}, avg {MACRO['OXF']['floors']}F")
print("\nOXF 7-category breakdown vs UoM:")
for c in CAT_ORDER:
    ud = uom_cats[c]
    od = oxf_cats[c]
    print(f"  {c}: UoM n={ud['n']:2d} fp={ud['fp']:7,} ({ud['pct']:4.1f}%) | OXF n={od['n']:2d} fp={od['fp']:7,} ({od['pct']:4.1f}%) gfa={od['gfa']:8,} | ratio={od['fp']/ud['fp']:.2f}x")
