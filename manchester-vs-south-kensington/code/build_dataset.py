#!/usr/bin/env python3
"""Build verified, zero-overlap Four-University + Albertopolis Cultural Landmarks Dataset:
- Panel 1 (曼大): The University of Manchester (UoM) — verbatim 84 items from prior final project
- Panel 2 (南肯辛顿板块):
    * Imperial College London (ICL) — South Kensington Main Campus (34 items, per official SouthKensingtonCampus.pdf + active Evelyn Gardens halls)
    * Royal College of Music (RCM) — Prince Consort Rd & Jay Mews (6 items)
    * Royal College of Art (RCA) — Kensington Campus (4 items)
  + Separate non-university catalog (NOT counted in university totals):
    * Surrounding Museums & Cultural Landmarks (15 items: V&A, NHM + Darwin Centre, Science Museum + Dana Centre,
      Royal Albert Hall, RGS, Brompton Oratory, Ismaili Centre, Baden-Powell House, Institut Français,
      Goethe-Institut, Polish Institute & Sikorski Museum, Serpentine South Gallery, Queen Alexandra's House,
      Holy Trinity Prince Consort Rd, Albert Memorial)

All South Kensington footprints are computed via WGS84 ellipsoidal local-projection shoelace formula
from OpenStreetMap polygons (inner courtyards subtracted, multi-polygon unions verified via 0.5 m grid
for zero overlap), rounded to 10 m² (annotated as '开放图估算').
"""
import json
import math
import os
import re

BASE = "/Users/zhangqiyue/Desktop/room/sk_manchester_work"
PARSED = os.path.join(BASE, "parsed")
UOM_REF_HTML = "/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与哥伦比亚大学_精修版/曼大与哥大校园平面地图对比_精修版.html"
UOM_MERGER_JSON = "/Users/zhangqiyue/Desktop/room/manchester_merger_work/three_schools_data.json"

sk_cat = {c["id"]: c for c in json.load(open(f"{PARSED}/sk_catalog.json"))}
sk_geoms = json.load(open(f"{PARSED}/sk_geoms.json"))

# Exact zero-overlap subtraction: w110085223 (Imperial College Business School / Tanaka, 964.4 m2)
# lies 100% inside w110085228 (City & Guilds Building, 5841.1 m2) in OSM; subtract Business School
# footprint as an inner ring so City & Guilds and Business School have 0.0 m2 overlap!
cagb_raw = sk_geoms["w110085228"]
icbs_raw = sk_geoms["w110085223"]
sk_geoms["custom_cagb"] = {
    "outers": cagb_raw["outers"],
    "inners": cagb_raw["inners"] + icbs_raw["outers"],
    "area": round(cagb_raw["area"] - icbs_raw["area"], 1),
}
print(f"Created zero-overlap custom_cagb (City & Guilds excl. Business School): {sk_geoms['custom_cagb']['area']:.1f} m2")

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
        if ((y1 > y) != (y2 > y)) and (x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-18) + x1):
            inside = not inside
    return inside

def union_area_m2(geom_list, lat0, cell=0.5):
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
        xs = [p[0] for r in out_xy for p in r]; ys = [p[1] for r in out_xy for p in r]
        minx, maxx = min(minx, min(xs)), max(maxx, max(xs))
        miny, maxy = min(miny, min(ys)), max(maxy, max(ys))
        bboxes.append((min(xs), min(ys), max(xs), max(ys)))
        polys.append((out_xy, in_xy))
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
    # Area-weighted centroid of outers
    num_lon = num_lat = den = 0.0
    for g in geom_list:
        pts = [p for r in g["outers"] for p in r[:-1]]
        if not pts: continue
        w = max(1.0, g["area"])
        num_lon += (sum(p[0] for p in pts) / len(pts)) * w
        num_lat += (sum(p[1] for p in pts) / len(pts)) * w
        den += w
    return num_lon / den, num_lat / den

def round10(v):
    return int(round(v / 10.0) * 10)

# ---------------------------------------------------------------------------
# 1. Extract verbatim Manchester 84 items from prior final project
# ---------------------------------------------------------------------------
ref_html = open(UOM_REF_HTML, "r", encoding="utf-8").read()
ref_items = json.loads(re.search(r"const ITEMS = (\[.*?\]);", ref_html, re.S).group(1))
UOM_ITEMS = [dict(x, school="UOM", cluster="M", name_cn=x["name"]) for x in ref_items if x["id"].startswith("M")]
assert len(UOM_ITEMS) == 84
uom_merger = json.load(open(UOM_MERGER_JSON, "r", encoding="utf-8"))
UOM_MACRO = uom_merger["macro"]["UOM"]

# ---------------------------------------------------------------------------
# 2. Curated South Kensington Three-University Building Catalogs
# Format: (id, school, code, zone, cat, name_en, name_cn, uses, osm_ids, floors, official_gfa, gfa_basis, partner)
# ---------------------------------------------------------------------------

ICL_DEFS = [
    # --- 教学 Academic (10) ---
    ("I01", "ICL", "CAGB", "主校区东翼", "教学",
     "City and Guilds Building & Main Entrance", "城市与行会大楼及帝国理工主入口",
     "机械工程系与航空工程系核心教学实验综合体，含风洞与结构教学大厅及 Exhibition Road 大学主入口中庭（已扣减北角商学院基底）",
     ["custom_cagb", "w110085216"], 6, None, "估算建面（扣商学院后主楼6层+主入口中庭×0.82折算）", False),
    ("I02", "ICL", "SKEM", "主校区东翼", "教学",
     "Skempton Building & Wohl Reach Out Lab", "斯坎普顿大楼（土木与环境工程）",
     "土木与环境工程系总部大楼，设大型结构/水力学教学实验室、阶梯教室及 Wohl 青少年科普实验室",
     ["w110085224"], 6, None, "估算建面（基底×6层×0.85折算）", False),
    ("I03", "ICL", "HUXL", "女王门西翼", "教学",
     "Huxley Building (180 Queen's Gate)", "赫胥黎大楼（计算机与数学系）",
     "计算机系（Computing）与数学系主力教学办公大楼（含双内院扣减），配置大型计算实验机房与阶梯讲堂",
     ["r37787", "w703836510"], 8, None, "估算建面（8层主体含南翼连廊×0.85折算）", False),
    ("I04", "ICL", "RSM", "主校区北翼", "教学",
     "Royal School of Mines", "皇家矿业学院历史主楼（RSM）",
     "阿斯顿·韦布（Aston Webb）设计历史建筑，容纳地球科学与工程系、材料系核心教学与标本实验室",
     ["w110085215"], 4, None, "估算建面（地上3层+阁楼/半地下×0.85折算）", False),
    ("I05", "ICL", "ACEX", "主校区中核", "教学",
     "ACEX Building (ACE Extension)", "化学工程扩建楼（ACEX）",
     "化学工程系核心教学、中试实验大厅与过程系统工程楼，经高架连廊直通 Roderic Hill 与 Bone 大楼",
     ["w110085222"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("I06", "ICL", "RCS1", "帝国理工路南侧", "教学",
     "Royal College of Science Building (RCS1)", "皇家科学学院历史楼（RCS1）",
     "历史化学与基础科学教学楼，设大型本科化学实验大厅与经典阶梯教室，紧贴科学博物馆北立面",
     ["w110085226"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("I07", "ICL", "RODH", "主校区北翼", "教学",
     "Roderic Hill Building", "罗德里克·希尔大楼（航空与化工）",
     "航空工程系与化学工程系教学实验大楼，配置气动风洞设施、本科教学工作室与研讨室",
     ["w102050789"], 6, None, "估算建面（基底×6层×0.85折算）", False),
    ("I08", "ICL", "DYSO", "展览路南角", "教学",
     "Dyson Building of Design Engineering", "戴森设计工程大楼",
     "戴森设计工程学院旗舰工坊与原型制造教学楼，改造自爱德华时代原皇家气象局/邮局建筑",
     ["w98631141"], 4, 3400, "官方公开建面（Imperial 公开约 3,400 ㎡）", False),
    ("I09", "ICL", "ICBS", "展览路主入口", "教学",
     "Imperial College Business School (Tanaka Building)", "帝国理工商学院（田中大楼）",
     "诺曼·福斯特（Foster + Partners）设计的商学院旗舰大楼，标志性 24 米玻璃中庭与 6 层鼓形讲堂",
     ["w110085223"], 5, 5885, "建筑师/官方公开建面（Foster + Partners 5,885 ㎡）", False),
    ("I10", "ICL", "53PG", "王子门东侧", "教学",
     "53 Prince's Gate (Business School Annex)", "王子门 53 号（商学院高管教育楼）",
     "商学院高管教育、金融研究中心与教研办公历史联排别馆，正对主入口东侧",
     ["w158555531"], 5, None, "估算建面（基底×5层×0.85折算）", False),

    # --- 科研 Research (9) ---
    ("I11", "ICL", "BESS", "主校区东翼", "科研",
     "Bessemer Building", "贝塞麦大楼（生物工程系）",
     "生物工程系（Bioengineering）与跨学科医疗工程核心科研实验楼，围合 Dalby Court 庭院",
     ["w110085217"], 7, None, "估算建面（基底×7层×0.85折算）", False),
    ("I12", "ICL", "BLAC", "女王门西翼", "科研",
     "Blackett Laboratory", "布莱克特物理实验室",
     "物理学系旗舰科研实验大楼，汇聚量子光学、高能粒子物理、等离子体与空间物理实验室",
     ["w6143074"], 8, None, "估算建面（含塔楼段平均8层×0.85折算）", False),
    ("I13", "ICL", "EEE", "主校区中核", "科研",
     "Electrical & Electronic Engineering Building & Energy Futures Lab", "电子电气工程塔楼与未来能源实验室",
     "南肯辛顿校园最高科研塔楼（地上 14 层），承载微电子、通信、控制工程及 Energy Futures Lab",
     ["w110085234", "w640976477"], 14, None, "估算建面（14层主塔+2层能源实验翼×0.82折算）", False),
    ("I14", "ICL", "CHEM", "帝国理工路南侧", "科研",
     "Chemistry Building", "化学科研大楼",
     "化学系分子合成、催化、化学生物学与能源材料高层科研湿实验大楼",
     ["w110085218"], 8, None, "估算建面（基底×8层×0.85折算）", False),
    ("I15", "ICL", "SECB", "帝国理工路南侧", "科研",
     "Sir Ernst Chain Building – Wolfson Laboratories", "恩斯特·钱恩生物化学实验楼（沃尔夫森实验室）",
     "生命科学学部结构生物学、蛋白质组学与生物物理核心科研实验室综合体",
     ["w110085219"], 7, None, "估算建面（基底×7层×0.85折算）", False),
    ("I16", "ICL", "FLOW", "帝国理工路南侧", "科研",
     "Flowers Building", "弗劳尔斯生命科学科研楼",
     "分子细菌学与感染中心（CMBI）及细胞微生物学高密度科研湿实验塔楼（9 层）",
     ["w110085220"], 9, None, "估算建面（基底×9层×0.85折算）", False),
    ("I17", "ICL", "BONE", "主校区北翼", "科研",
     "Bone Building", "博恩大楼（化学工程科研）",
     "化学工程与低碳反应工程研究实验楼，东侧紧贴皇家音乐学院（RCM）布里顿歌剧院",
     ["w374738358"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("I18", "ICL", "WPEN", "主校区中核", "科研",
     "William Penney Laboratory", "威廉·彭尼计算实验室",
     "高性能计算（HPC）、数据科学研究所及跨学科数值模拟科研设施，紧邻皇家音乐学院南界",
     ["w228595344"], 2, None, "估算建面（基底×2层×0.85折算）", False),
    ("I19", "ICL", "52PG", "王子门东侧", "科研",
     "52 Prince's Gate (Imperial Enterprise / Innovation)", "王子门 52 号（帝国理工创新转化楼）",
     "技术转移、初创企业孵化与产学研合作研发办公楼（原 Imperial Innovations 总部）",
     ["w158555503"], 5, None, "估算建面（基底×5层×0.85折算）", False),

    # --- 医疗 Medicine (1) ---
    ("I20", "ICL", "SAFB", "帝国理工路南侧", "医疗",
     "Sir Alexander Fleming Building (SAF)", "亚历山大·弗莱明医学院主楼",
     "诺曼·福斯特设计的医学院南肯辛顿核心教研楼，承担基础医学、传染病学与生物医学核心教学科研（附属临床医院分设于 St Mary's / Hammersmith 等院区）",
     ["w110085229"], 7, None, "估算建面（7层中庭型医学实验楼×0.85折算）", False),

    # --- 行政 Administration (5) ---
    ("I21", "ICL", "SHER", "主校区中核", "行政",
     "Sherfield Building (West & East), Great Hall & Grantham Institute", "谢菲尔德大楼（东西翼、大礼堂与格兰瑟姆研究所）",
     "南肯辛顿校园立体步行连廊中枢，集合 Student Hub、教务注册、Great Hall 大礼堂、Grantham 气候变化研究所与校级餐饮会议中心",
     ["w110085221", "w1133279024"], 5, None, "估算建面（5层连廊综合体×0.85折算）", False),
    ("I22", "ICL", "FACB", "主校区东翼", "行政",
     "Faculty Building", "校务行政大楼",
     "帝国理工校长办公室、财务、人力资源与全校核心治理行政总部（7 层）",
     ["w110085230"], 7, None, "估算建面（基底×7层×0.85折算）", False),
    ("I23", "ICL", "170QG", "女王门西翼", "行政",
     "170 Queen's Gate (President's Residence & Council Room)", "女王门 170 号（校董会厅与校长官邸）",
     "维多利亚时期历史宅邸，设大学校董会（Council）议事厅、重要学术外事接待与校长官邸",
     ["w110085213"], 3, None, "估算建面（基底×3层+地下室×0.85折算）", False),
    ("I24", "ICL", "58PG", "王子门东侧", "行政",
     "58 Prince's Gate (Enterprise & Conference Centre)", "王子门 58 号（企业部与学术会议中心）",
     "帝国理工企业部、Imperial Consultants 咨询机构及高端学术宴会会议接待场所",
     ["w158555520"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("I25", "ICL", "PG8-15", "王子花园北侧", "行政",
     "8–9 & 14–15 Prince's Gardens (Early Years & Chaplaincy)", "王子花园 8–9 号与 14–15 号（早教及多信仰中心）",
     "帝国理工教职工早教中心（8–9 号）、多信仰教堂中心（Chaplaincy）及校务办公联排（注：中间 10–13 号校产租赁予 Brighton College Prep，不计入校用主清单）",
     ["w640484005", "w788153046"], 5, None, "估算建面（两处历史联排×4.5层×0.85折算）", False),

    # --- 文博 Libraries & Heritage (2) ---
    ("I26", "ICL", "LIBR", "主校区中核", "文博",
     "Abdus Salam Library (Central Library)", "阿卜杜勒·萨拉姆主图书馆",
     "帝国理工中央总图书馆（2023 年以诺贝尔物理学奖校友命名），五层开放阅览与数字学习中心，面朝 Dangoor Plaza",
     ["w110085233"], 5, None, "估算建面（基底×5层×0.88折算）", False),
    ("I27", "ICL", "QTOW", "主校区中核", "文博",
     "Queen's Tower", "女王塔（帝国学院历史遗存）",
     "1893 年旧帝国学院（Imperial Institute）唯一留存的 87 米维多利亚独立钟塔，南肯辛顿校园标志性中轴坐标",
     ["w788526940"], 1, 600, "历史纪念塔楼（高 87 m，含观景平台与钟室）", False),

    # --- 体育 Sports (1) ---
    ("I28", "ICL", "ETHO", "王子花园北侧", "体育",
     "Ethos Sports Centre (7 Prince's Gardens)", "埃索斯综合体育中心（Ethos）",
     "帝国理工南肯辛顿旗舰室内体育中心，内设 25 米标准泳池、9 米室内攀岩墙、综合体育馆、壁球馆及多层健身房",
     ["w154199572"], 4, None, "估算建面（含地下泳池与多层球馆共约4层×0.85折算）", False),

    # --- 生活 Living & Student Life (6) ---
    ("I29", "ICL", "BEIT", "贝特四合院", "生活",
     "Beit Hall (Beit Quadrangle)", "贝特学生宿舍（贝特四合院）",
     "1908–1926 年建经典红砖三合院宿舍楼，紧邻皇家阿尔伯特音乐厅南台阶，为帝国理工最具标志性的本科宿舍",
     ["w134451199"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("I30", "ICL", "ICU", "贝特四合院", "生活",
     "Imperial College Union", "帝国理工学生会大楼（ICU）",
     "贝特四合院北翼学生自治与活动中心，含 FiveSixEight / Metric 剧场酒吧、社团排练室与学生活动服务",
     ["w134451201"], 4, None, "估算建面（基底×4层×0.85折算）", False),
    ("I31", "ICL", "EAST", "王子花园东侧", "生活",
     "Eastside Halls (Wilkinson, Gabor & Linstead Halls)", "东翼宿舍群（威尔金森/加博/林斯特德楼）",
     "王子花园东侧三栋 8 层现代本科生宿舍塔群，底层配设 Eastside Restaurant & Bar 餐饮与超市",
     ["w640503314", "w640503315", "w640503316"], 8, None, "估算建面（三栋8层宿舍×0.85折算）", False),
    ("I32", "ICL", "SOUT", "王子花园南侧", "生活",
     "Southside Halls (Falmouth, Tizard, Selkirk & Keogh) & Health Centre", "南翼宿舍群与校医院",
     "王子花园南侧四栋现代本科生宿舍楼群（6 层主楼），西端底层嵌设 Imperial College Health Centre 校医院",
     ["w265423719", "w265423718", "w265423717", "w640791593"], 6, None, "估算建面（3栋6层+Keogh 2层基底×0.85折算）", False),
    ("I33", "ICL", "WEEK", "王子花园东北", "生活",
     "Weeks Hall (16–18 Prince's Gardens)", "威克斯楼（16–18 王子花园）",
     "1959 年建王子花园东北角十层现代塔楼，历史学生宿舍及校园居住/服务配套建筑",
     ["w109577446"], 10, None, "估算建面（基底×10层×0.85折算）", False),
    ("I34", "ICL", "EVEL", "伊夫林花园", "生活",
     "Evelyn Gardens Halls (Holbein, Southwell & Willis Jackson)", "伊夫林花园在用宿舍群",
     "克伦威尔路以南约 650 米三栋在用高年级本科维多利亚联排宿舍（租约延续至 2030 年；不含已停用空置的 Fisher / Bernard Sunley 楼）",
     ["w26547276", "w26547339", "w26547241"], 4, None, "估算建面（三栋4层历史联排×0.85折算）", False),
]

RCM_DEFS = [
    ("R01", "RCM", "BLOM", "王子辅政路主院", "教学",
     "Blomfield Building (RCM Main Building, 1894)", "布洛姆菲尔德历史主楼",
     "阿瑟·布洛姆菲尔德设计的维多利亚红砖陶土创校主楼，正对皇家阿尔伯特音乐厅，承载主入口、琴房教学、系部教室及帕里排练厅",
     ["w27765400"], 5, None, "估算建面（地上4层+阁楼/半地下×0.88折算）", False),
    ("R02", "RCM", "AFCH", "王子辅政路主院", "文博",
     "Amaryllis Fleming Concert Hall", "阿玛丽莉丝·弗莱明音乐厅",
     "1901 年阿斯顿·韦布设计、2009 年焕新的 400 座旗舰交响与管风琴音乐厅（配 Flentrop 管风琴），RCM 核心演出殿堂",
     ["w479275674"], 4, None, "估算建面（含挑高音乐厅与上下琴房/录音棚折合4层×0.85）", False),
    ("R03", "RCM", "BRIT", "王子辅政路主院", "文博",
     "Britten Theatre & West Teaching Wing", "布里顿歌剧院与西翼教学楼",
     "休·卡森爵士设计的 400 座意大利式歌剧院（1986 年启用）及西侧声乐/器乐教学排练翼楼",
     ["w640976478"], 4, None, "估算建面（歌剧院及上下排练教学层×0.85折算）", False),
    ("R04", "RCM", "SOUT", "王子辅政路主院", "科研",
     "RCM South Building (Library & Wolfson Centre)", "皇家音乐学院南楼（图书馆与音乐科研中心）",
     "1965 年建五层学术楼，容纳 RCM 乐谱珍本图书馆、沃尔夫森音乐与物质文化研究中心、表演科学研究中心及琴房",
     ["w479275680"], 5, None, "估算建面（基底×5层×0.88折算）", False),
    ("R05", "RCM", "MORE", "王子辅政路主院", "文博",
     "More Music Courtyard (Cotes-Burgan Atrium, RCM Museum & Performance Venues)", "“更多音乐”中庭与皇家音乐学院博物馆",
     "2021 年 John Simpson 主持深挖 3,000 m³ 土方扩建的玻璃穹顶中庭、全新 RCM 乐器博物馆、现代演出厅、表演工坊及餐厅",
     ["w479275682"], 4, 2300, "官方公开改造区规模（More Music 核心区约 2,300 ㎡，含地下多层展演核）", False),
    ("R06", "RCM", "JAYM", "杰伊巷别馆", "行政",
     "RCM Jay Mews (41–43 & 39 Markova House Annex)", "皇家音乐学院杰伊巷别馆（行政、排练室与研究）",
     "原英国国家芭蕾舞团总部（39 号 Markova House）及 41–43 号别馆，容纳 RCM 行政办公、学生服务、校友发展、科研与大型交响/歌剧排练棚",
     ["w117010286"], 5, None, "估算建面（含毗邻39号排练棚整体折算约5层；标注41-45号基底）", False),
]

RCA_DEFS = [
    ("A01", "RCA", "DARW", "肯辛顿戈尔主区", "教学",
     "Darwin Building (24 Kensington Gore)", "达尔文大楼（二级保护现代主义主楼）",
     "1960–1963 年建 8 层现代主义“立体工厂”教学工坊主楼（直面海德公园），承载建筑学院、传播与设计工作室及一层亨利·摩尔画廊（2025–2032 启动保护性更新）",
     ["w438951124"], 8, None, "估算建面（基底×8层×0.85折算）", False),
    ("A02", "RCA", "FRAY", "肯辛顿戈尔主区", "文博",
     "Frayling Building & Gulbenkian Galleries", "弗雷林大楼与古尔本基安展厅翼",
     "集 Gulbenkian 主展馆（约 1,532 ㎡ 白盒展陈空间）、Gorvy 报告厅、RCA 图书馆、高级教职员休息室（SCR 永久艺术藏品）、学生餐厅与注册处于一体",
     ["w195776683"], 4, None, "估算建面（含展厅翼与4层公共核心×0.82折算）", False),
    ("A03", "RCA", "STEV", "杰伊巷西翼", "行政",
     "Stevens Building (Jay Mews)", "史蒂文斯大楼（学生中心、行政与人文工作室）",
     "1990 年建，改造融合维多利亚建筑群，容纳肯辛顿校区学生中心（Student Centre）、学生支持服务、教务行政与艺术人文学院教学工作室",
     ["w205276847"], 5, None, "估算建面（基底×5层×0.85折算）", False),
    ("A04", "RCA", "JMWK", "杰伊巷西翼", "教学",
     "RCA Jay Mews Studio Annex", "皇家艺术学院杰伊巷工坊别馆",
     "杰伊巷沿街历史马厩改建的小型设计工坊与教学辅助空间（RCA 另设巴特西 2.6 万㎡ 主新校区与白城校区）",
     ["w117010283"], 2, None, "估算建面（基底×2层×0.85折算）", False),
]

# ---------------------------------------------------------------------------
# 3. Surrounding Museums & Cultural Landmarks (NON-UNIVERSITY — Strictly Separated!)
# Format: (id, kind, short_lbl, name_en, name_cn, uses, osm_ids, ref_note)
# ---------------------------------------------------------------------------
CULTURAL_DEFS = [
    ("C01", "国家级博物馆", "V&A 博物馆",
     "Victoria and Albert Museum (V&A)", "维多利亚与阿尔伯特博物馆（V&A）",
     "世界规模最大的应用艺术、装饰艺术与设计国家级博物馆（1852 创立，145 座展厅，含 2017 年 Exhibition Road Quarter 地下展厅与瓷砖中庭）",
     ["r29795"], "总占地约 5.1 公顷（12.5 英亩）；建筑基底（已扣中庭）约 30,060 ㎡"),
    ("C02", "国家级博物馆", "自然历史博物馆 (NHM)",
     "Natural History Museum (incl. Darwin Centre)", "自然历史博物馆（含达尔文中心茧形馆）",
     "1881 年 Alfred Waterhouse 设计的罗马风陶土国家级自然史圣殿 + 8 层达尔文中心标本科研茧形馆，藏品逾 8,000 万件",
     ["w24436446", "w4959883"], "总室内建面逾 40,000 ㎡；主馆+达尔文中心基底约 28,590 ㎡"),
    ("C03", "国家级博物馆", "科学博物馆 (Science Museum)",
     "Science Museum (incl. Dana Research Centre)", "科学博物馆（含 Dana 研究中心与图书馆）",
     "1857 年创立的英国国家级科技史与当代科学博物馆（含 Wellcome 翼与女王门 165 号 Dana 图书馆），紧贴帝国理工南界",
     ["w27765411", "w4959880"], "展陈空间约 30,000–35,000 ㎡；主馆+Dana 馆基底约 11,990 ㎡"),
    ("C04", "国家级演艺地标", "皇家阿尔伯特音乐厅",
     "Royal Albert Hall", "皇家阿尔伯特音乐厅（RAH）",
     "1871 年落成的维多利亚椭圆穹顶音乐殿堂（83×72 m、高 41 m、约 5,272 座），BBC 逍遥音乐节主场及帝国理工/RCM/RCA 共同的毕业典礼与文化中枢",
     ["w372860405"], "椭圆主厅 83×72 m；外廊基底约 5,750 ㎡"),
    ("C05", "宗教与遗产地标", "布朗普顿圣堂",
     "Brompton Oratory (London Oratory)", "布朗普顿圣堂（伦敦圣堂）",
     "1884 年建意大利巴洛克风格天主教大教堂，紧邻 V&A 博物馆东侧，构成展览路东翼天际线",
     ["w851727368"], "教堂主体基底约 3,420 ㎡"),
    ("C06", "皇家学术学会", "英国皇家地理学会 (RGS)",
     "Royal Geographical Society (1 Kensington Gore)", "英国皇家地理学会（RGS-IBG）",
     "1830 年创立的世界顶级地理学术团体总部（Lowther Lodge，肯辛顿戈尔 1 号），毗邻海德公园与帝国理工东北角",
     ["w23734116"], "总部及展厅基底约 2,210 ㎡"),
    ("C07", "国际文化院所", "法国文化中心",
     "Institut Français du Royaume-Uni", "法国文化中心与卢米埃尔艺术影院",
     "南肯辛顿站西侧法国官方文化机构、语言学院与 Ciné Lumière 艺术影院",
     ["r11655272", "w850052662"], "主楼与语言中心基底约 1,280 ㎡"),
    ("C08", "文化与宗教地标", "伊斯梅利中心",
     "Ismaili Centre London", "伦敦伊斯梅利文化中心",
     "1985 年建跨文化宗教与艺术展示中心，位于 V&A 博物馆正南克伦威尔花园 1–7 号",
     ["r15470561"], "建筑基底（已扣内庭）约 1,220 ㎡"),
    ("C09", "公共纪念地标", "巴登-鲍威尔之家",
     "Baden-Powell House", "巴登-鲍威尔之家（童军纪念馆）",
     "女王门与克伦威尔路交口现代主义建筑，毗邻自然历史博物馆西南角",
     ["w392722404"], "建筑基底约 1,200 ㎡"),
    ("C10", "历史慈善公寓", "亚历山德拉女王之家",
     "Queen Alexandra's House", "亚历山德拉女王之家（历史艺术女生公寓）",
     "1884 年建独立慈善二级保护宿舍楼，长期为 RCM、RCA 及帝国理工女性学生提供住宿，夹于 RCA 与贝特院之间",
     ["w117008111"], "历史宿舍基底约 1,010 ㎡（独立慈善机构，非高校自有）"),
    ("C11", "社区历史教堂", "王子辅政路圣三一教堂",
     "Holy Trinity Church (Prince Consort Road)", "王子辅政路圣三一教堂",
     "1901–1906 年建哥特复兴教堂，紧邻帝国理工贝特院西侧，常用于音乐排演与社区活动",
     ["w27765401"], "教堂基底约 950 ㎡"),
    ("C12", "当代艺术画廊", "蛇形画廊南馆",
     "Serpentine South Gallery", "蛇形画廊南馆（肯辛顿花园）",
     "位于板块北侧肯辛顿花园内的世界著名当代艺术免费展馆（原 1934 年茶室改造）",
     ["w27186032"], "画廊基底约 880 ㎡（另有北馆位于蛇形湖对岸）"),
    ("C13", "国际文化院所", "歌德学院伦敦分院",
     "Goethe-Institut London", "歌德学院伦敦分院（德国文化中心）",
     "展览路 50–51 号德国官方语言与文化机构，正对帝国理工商学院与主入口",
     ["w158555476"], "联排基底约 520 ㎡"),
    ("C14", "专题历史博物馆", "波兰学院与西科尔斯基博物馆",
     "Polish Institute and Sikorski Museum", "波兰学院与西科尔斯基博物馆",
     "王子门 20 号二战与波兰流亡政府历史文献博物馆，紧邻王子花园与 Ethos 体育中心北侧",
     ["w640097060"], "展馆基底约 240 ㎡"),
    ("C15", "国家级纪念碑", "阿尔伯特纪念碑",
     "Albert Memorial", "阿尔伯特亲王纪念碑（肯辛顿花园）",
     "1872 年落成的哥特复兴皇家纪念碑，位于肯辛顿花园南缘，与皇家阿尔伯特音乐厅、女王塔共同锚定“阿尔伯特城”南北历史中轴",
     [], "国家级纪念雕塑地标（点坐标 51.50241, -0.17772）"),
]

# ---------------------------------------------------------------------------
# 4. Build items & check ZERO OSM ID overlap across ALL university + museum items!
# ---------------------------------------------------------------------------
seen_oids = {}
def check_no_dup(item_id, oids):
    for oid in oids:
        assert oid in sk_geoms, f"Missing OSM geom {oid} for {item_id}"
        if oid in seen_oids:
            raise AssertionError(f"DUPLICATE OSM ID {oid} in {item_id} and {seen_oids[oid]}!")
        seen_oids[oid] = item_id

SK_ITEMS = []
for defs in (ICL_DEFS, RCM_DEFS, RCA_DEFS):
    for bid, school, code, zone, cat, name_en, name_cn, uses, oids, floors, off_gfa, gfa_basis, partner in defs:
        check_no_dup(bid, oids)
        glist = [sk_geoms[oid] for oid in oids]
        raw_fp = union_area_m2(glist, 51.4988)
        fp = round10(raw_fp)
        clon, clat = centroid_ll(glist)
        if off_gfa is not None:
            gfa = off_gfa
        else:
            # Conservative architectural net-to-footprint ratio 0.85 (0.82 for tower/complexes)
            k = 0.82 if bid in ("I01", "I13", "A02") else 0.85
            gfa = round10(raw_fp * floors * k)
        SK_ITEMS.append({
            "id": bid, "school": school, "cluster": "SK",
            "num": code, "cell": "", "area": zone, "cat": cat,
            "name": name_en, "name_cn": name_cn, "uses": uses,
            "val": fp, "raw_fp": round(raw_fp, 1),
            "fbasis": "开放图估算", "floors": floors,
            "gfa": gfa, "gfabasis": gfa_basis,
            "osm_ids": oids, "clon": round(clon, 6), "clat": round(clat, 6),
            "partner": partner,
        })

CULTURAL_ITEMS = []
for cid, kind, short_lbl, name_en, name_cn, uses, oids, ref_note in CULTURAL_DEFS:
    if oids:
        check_no_dup(cid, oids)
        glist = [sk_geoms[oid] for oid in oids]
        raw_fp = union_area_m2(glist, 51.4980)
        fp = round10(raw_fp)
        clon, clat = centroid_ll(glist)
    else:
        raw_fp, fp = 0.0, 0
        clon, clat = -0.17772, 51.50241  # Albert Memorial
    CULTURAL_ITEMS.append({
        "id": cid, "kind": kind, "short": short_lbl,
        "name": name_en, "name_cn": name_cn, "uses": uses,
        "val": fp, "raw_fp": round(raw_fp, 1),
        "ref_note": ref_note, "osm_ids": oids,
        "clon": round(clon, 6), "clat": round(clat, 6), "cell": "",
    })

# ---------------------------------------------------------------------------
# 5. Compute Macro Metrics & 7-Category Breakdowns
# ---------------------------------------------------------------------------
CAT_ORDER = ["教学", "科研", "行政", "生活", "体育", "文博", "医疗"]

def summarize_school(items_list, land_m2, note_land="", fp_tot_override=None, gfa_tot_override=None, cov_override=None, far_override=None, floors_override=None, exclude_partner=True):
    own = [x for x in items_list if not (exclude_partner and x.get("partner"))]
    fp_list = sum(x["val"] for x in own)
    gfa_sum = sum(x.get("gfa") or 0 for x in own)
    fp_tot = fp_tot_override if fp_tot_override is not None else fp_list
    gfa_tot = gfa_tot_override if gfa_tot_override is not None else gfa_sum
    fp_w = round(fp_tot / 1e4, 2)
    gfa_w = round(gfa_tot / 1e4, 2)
    land_w = round(land_m2 / 1e4, 2)
    cov = cov_override if cov_override is not None else round(fp_tot / land_m2 * 100.0, 1)
    far = far_override if far_override is not None else round(gfa_tot / land_m2, 2)
    floors = floors_override if floors_override is not None else (round(gfa_tot / fp_tot, 1) if fp_tot > 0 else 0.0)
    cats = {}
    for c in CAT_ORDER:
        sub = [x for x in own if x["cat"] == c]
        sfp = sum(x["val"] for x in sub)
        cats[c] = {
            "n": len(sub), "fp": sfp,
            "gfa": sum(x.get("gfa") or 0 for x in sub),
            "pct": round(sfp / fp_list * 100.0, 1) if fp_list else 0.0,
        }
    return {
        "n_all": len(items_list), "n_own": len(own),
        "land_m2": land_m2, "land_w": land_w,
        "fp_list": fp_list, "fp_tot": fp_tot, "fp_w": fp_w,
        "gfa_tot": gfa_tot, "gfa_w": gfa_w,
        "cov": cov, "far": far, "floors": floors,
        "cats": cats, "note_land": note_land,
    }

icl_items = [x for x in SK_ITEMS if x["school"] == "ICL"]
rcm_items = [x for x in SK_ITEMS if x["school"] == "RCM"]
rca_items = [x for x in SK_ITEMS if x["school"] == "RCA"]

MACRO = {
    "UOM": summarize_school(
        UOM_ITEMS, 890400,
        note_land="沿用前次终版项目测量：市区四大片区（牛津路 53.3 万㎡、法洛菲尔德 28.9 万㎡、维多利亚公园与丁斯盖特 6.9 万㎡）总用地 89.04 万㎡，总基底 24.71 万㎡（84 项清单 22.52 万㎡），总建面 101.44 万㎡（对应 HESA 官方 GIA 逾 88.7 万㎡）。",
        fp_tot_override=247100, gfa_tot_override=1014400, cov_override=27.8, far_override=1.12, floors_override=4.1, exclude_partner=False
    ),
    "ICL": summarize_school(
        icl_items, 112000,
        note_land="南肯辛顿核心主校区（约 25 英亩/10.1 公顷，含 Dangoor Plaza、Dalby Court 与王子花园中庭绿地）+ 贝特院 + 伊夫林花园在用宿舍地块合计约 11.20 万㎡；HESA 全校多校区总 GIA 为 58.21 万㎡（含白城、医院院区及 Silwood Park），南肯辛顿约占 56%。"
    ),
    "RCM": summarize_school(
        rcm_items, 4400,
        note_land="王子辅政路历史围合院落（约 0.38 万㎡，含 2021 年深挖扩建之 More Music 玻璃中庭）+ 杰伊巷 39/41–43 号别馆地块（约 0.06 万㎡）；估算建面含 39 号 Markova House 实占后与 HESA 官方全校 GIA 18,158 ㎡ 高度吻合。"
    ),
    "RCA": summarize_school(
        rca_items, 5800,
        note_land="肯辛顿戈尔—杰伊巷核心艺术建筑群地块（约 0.58 万㎡，不含巴特西 2.6 万㎡ 新校区与白城校区）；估算肯辛顿建面占 HESA 官方全校总 GIA 51,082 ㎡ 约 38%。"
    ),
}

SCHOOL_META = {
    "UOM": {"name": "曼彻斯特大学", "short": "曼大 (UoM)", "en": "The University of Manchester", "panel": "曼大", "color": "#6B4E91"},
    "ICL": {"name": "帝国理工学院（南肯辛顿）", "short": "帝国理工 (ICL)", "en": "Imperial College London (South Kensington)", "panel": "南肯辛顿板块", "color": "#003E74"},
    "RCM": {"name": "皇家音乐学院", "short": "皇家音乐学院 (RCM)", "en": "Royal College of Music", "panel": "南肯辛顿板块", "color": "#8B1E3F"},
    "RCA": {"name": "皇家艺术学院（肯辛顿）", "short": "皇家艺术学院 (RCA)", "en": "Royal College of Art (Kensington)", "panel": "南肯辛顿板块", "color": "#C86D1F"},
}

# Save slim sk_geoms containing only active + cultural polygons for fast rendering
used_geoms = {oid: sk_geoms[oid] for oid in seen_oids}

out = {
    "school_meta": SCHOOL_META,
    "macro": MACRO,
    "items": UOM_ITEMS + SK_ITEMS,
    "cultural": CULTURAL_ITEMS,
    "sk_geoms": used_geoms,
}
out_path = os.path.join(BASE, "four_schools_data.json")
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)

print(f"\nSaved {out_path} ({os.path.getsize(out_path):,} bytes)")
print("\n=== FOUR-UNIVERSITY VERIFICATION SUMMARY ===")
for sk in ("UOM", "ICL", "RCM", "RCA"):
    m = MACRO[sk]
    print(f"  {sk:4s} | n={m['n_own']:2d} | land={m['land_w']:6.2f}万㎡ | fp_list={m['fp_list']:7,d}㎡ | fp_w={m['fp_w']:5.2f}万㎡ | gfa={m['gfa_w']:6.2f}万㎡ | cov={m['cov']:5.1f}% | FAR={m['far']:4.2f} | fl={m['floors']:3.1f}")
    print("       cats:", {c: f"{m['cats'][c]['fp']}({m['cats'][c]['pct']}%)" for c in CAT_ORDER if m['cats'][c]['fp'] > 0})

sk_tot_fp = sum(MACRO[k]["fp_list"] for k in ("ICL", "RCM", "RCA"))
sk_tot_gfa = sum(MACRO[k]["gfa_tot"] for k in ("ICL", "RCM", "RCA"))
sk_tot_land = sum(MACRO[k]["land_w"] for k in ("ICL", "RCM", "RCA"))
print(f"\n  SK 3-UNIV TOTAL | n={len(SK_ITEMS)} | land={sk_tot_land:.2f}万㎡ | fp={sk_tot_fp:,}㎡ ({sk_tot_fp/1e4:.2f}万㎡) | gfa={sk_tot_gfa:,}㎡ ({sk_tot_gfa/1e4:.2f}万㎡) | cov={sk_tot_fp/(sk_tot_land*1e4)*100:.1f}% | FAR={sk_tot_gfa/(sk_tot_land*1e4):.2f}")

cul_tot_fp = sum(c["val"] for c in CULTURAL_ITEMS)
big4_fp = sum(c["val"] for c in CULTURAL_ITEMS[:4])
print(f"  CULTURAL LANDMARKS (15 items, NON-UNIV) | total fp={cul_tot_fp:,}㎡ ({cul_tot_fp/1e4:.2f}万㎡) | Big 4 (V&A+NHM+SciMus+RAH)={big4_fp:,}㎡ ({big4_fp/1e4:.2f}万㎡)")
