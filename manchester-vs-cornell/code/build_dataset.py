#!/usr/bin/env python3
"""Build verified, zero-overlap Two-University Campus Dataset:
- School 1 (曼彻斯特大学 UoM): verbatim 84 items & macro metrics from prior final project
- School 2 (康奈尔大学 Cornell University): 111 core Cornell-owned buildings/complexes + 1 USDA-ARS Federal Research Center on campus (Robert W. Holley Center, hatched partner item) = 112 items total (196 items across both universities -> exact 28-row symmetric Page 3 index!)

All Cornell University building footprints are computed via WGS84 ellipsoidal local-projection shoelace formula
from Cornell Facilities & Campus Services (FCS) Production GIS survey polygons (inner courtyards subtracted,
multi-polygon items resolved via 0.5 m grid union so zero m² is double-counted — e.g. automatically resolving
the 3,252 m² vertical overlap between Human Ecology Building #1011 and underlying Forest Home Drive Garage #1011P!),
rounded to 10 m² (annotated as 'FCS GIS估算').
Official building Gross Square Footage (1 sq ft = 0.09290304 m²) is sourced directly from Cornell University's live
official Facilities Inventory database (findfacilities-prod.fcs.cornell.edu) across 100% of Cornell-owned entries!
"""
import json
import math
import os
import re

BASE = "/Users/zhangqiyue/Desktop/room/cornell_manchester_work"
PARSED = os.path.join(BASE, "parsed")
UOM_REF_HTML = "/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与哥伦比亚大学_精修版/曼大与哥大校园平面地图对比_精修版.html"

fg = json.load(open(os.path.join(PARSED, "fcs_geoms.json")))
fdet = json.load(open(os.path.join(PARSED, "fcs_facility_details.json")))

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

def union_area_m2(geom_list, lat0=42.4470, cell=0.5):
    if len(geom_list) == 1:
        return geom_list[0]["area"]
    mx, my = wgs84_m_per_deg(lat0)
    all_pts = [p for g in geom_list for r in g["outers"] for p in r]
    lon0 = sum(p[0] for p in all_pts) / len(all_pts)
    polys, bboxes = [], []
    for g in geom_list:
        out_xy = [[((p[0] - lon0) * mx, (p[1] - lat0) * my) for p in r] for r in g["outers"]]
        in_xy = [[((p[0] - lon0) * mx, (p[1] - lat0) * my) for p in r] for r in g["inners"]]
        xs = [p[0] for r in out_xy for p in r]
        ys = [p[1] for r in out_xy for p in r]
        polys.append((out_xy, in_xy, g["area"]))
        bboxes.append((min(xs), min(ys), max(xs), max(ys)))
    # Find connected components of overlapping bboxes so isolated buildings sum in O(1)
    n = len(bboxes)
    adj = [[] for _ in range(n)]
    for i in range(n):
        a = bboxes[i]
        for j in range(i + 1, n):
            b = bboxes[j]
            if not (a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1]):
                adj[i].append(j); adj[j].append(i)
    seen = [False] * n
    total = 0.0
    for i in range(n):
        if seen[i]: continue
        comp, stk = [], [i]
        seen[i] = True
        while stk:
            u = stk.pop(); comp.append(u)
            for v in adj[u]:
                if not seen[v]:
                    seen[v] = True; stk.append(v)
        if len(comp) == 1:
            total += polys[comp[0]][2]
            continue
        minx = min(bboxes[u][0] for u in comp); maxx = max(bboxes[u][2] for u in comp)
        miny = min(bboxes[u][1] for u in comp); maxy = max(bboxes[u][3] for u in comp)
        cnt = 0
        y = miny + cell * 0.5
        while y < maxy:
            x = minx + cell * 0.5
            while x < maxx:
                hit = False
                for u in comp:
                    bb = bboxes[u]
                    if x < bb[0] or x > bb[2] or y < bb[1] or y > bb[3]:
                        continue
                    out_xy, in_xy, _ = polys[u]
                    if any(pip_xy(x, y, r) for r in out_xy) and not any(pip_xy(x, y, r) for r in in_xy):
                        hit = True
                        break
                if hit:
                    cnt += 1
                x += cell
            y += cell
        total += cnt * cell * cell
    return total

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

# Dynamic cluster facility code helpers (verified exact against fcs_geoms.json)
HASBROUCK_FCS = sorted([fc for fc in fg if fg[fc]["map_cu"] == "Yes" and (fc.startswith("34") or fc == "3131")])
TOWNHOUSE_FCS = sorted([fc for fc in fg if fg[fc]["map_cu"] == "Yes" and fc.startswith("3030")])
EASTHILL_PLAZA_FCS = sorted([fc for fc in fg if fg[fc]["map_cu"] == "Yes" and (fc.startswith("6583") or fc.startswith("2583"))])
TOWERE_GH_FCS = sorted([fc for fc in fg if fg[fc]["map_cu"] == "Yes" and any(fc.startswith(p) for p in ("1045", "1060", "1061", "1134", "1135", "1136", "1137"))])
CALDWELL_GH_FCS = sorted([fc for fc in fg if fg[fc]["map_cu"] == "Yes" and ((fc.startswith("1068") and fc != "1068B") or fc == "1913")])
EQUINE_PARK_FCS = sorted([fc for fc in fg if fg[fc]["map_cu"] == "Yes" and fc.startswith("1141")])
GREEK_CU_FCS = sorted([fc for fc in fg if fg[fc]["map_cu"] == "Yes" and fc.startswith("47") and fc not in ("4706", "4703", "4736", "4740", "4767", "4741", "4748", "4758", "4761", "4764", "4778")])
COOP_CU_FCS = sorted([fc for fc in ("2501", "2525", "2564", "2582", "3022", "3121", "3122", "4741", "4748", "4758", "4761", "4764", "4767", "4778") if fc in fg and fg[fc]["map_cu"] == "Yes"])

# ---------------------------------------------------------------------------
# 2. Cornell University (Ithaca) — 112 Major Items (111 CU-Owned + 1 USDA Partner)
# Format: (id, code_label, zone, cat, name_en, name_cn, uses, fac_codes, extra_gsf, floors_hint, partner)
# ---------------------------------------------------------------------------
CU_DEFS = [
    # ======================= 教学 Academic (34) =======================
    ("C01", "2013", "文理四方院", "教学", "Goldwin Smith Hall", "戈德温·史密斯楼",
     "文理学院（Arts & Sciences）历史主楼（1892），设古典学、历史、哲学、比较文学与旗舰人文讲堂",
     ["2013"], 0, 3, False),
    ("C02", "2013A", "文理四方院", "教学", "Klarman Hall", "克拉曼人文大楼",
     "2016 年落成之文理学院旗舰人文馆，以挑高玻璃中庭无缝衔接戈德温·史密斯楼，含大型阶梯礼堂",
     ["2013A"], 0, 3, False),
    ("C03", "2087", "中央核心", "教学", "Uris Hall", "尤里斯社科大楼",
     "经济学、心理学与社会学核心教学研究大楼，毗邻钟楼与图书馆广场（1973）",
     ["2087"], 0, 5, False),
    ("C04", "2014", "文理四方院", "教学", "Rockefeller Hall", "洛克菲勒物理与亚洲研究楼",
     "1904 年洛克菲勒捐建，今为物理系本科大课讲堂、亚洲研究系与语言中心所在地",
     ["2014"], 0, 4, False),
    ("C05", "2001/02/03", "文理四方院", "教学", "Morrill, White & McGraw Halls (Stone Row)", "创校三石楼（莫里尔/怀特/麦格劳）",
     "1866–1868 年建校最早的三座国家历史地标“石楼行”，今为政府学、历史、人类学、语言学与心理系",
     ["2003", "2001", "2002"], 0, 4, False),
    ("C06", "2008", "文理四方院", "教学", "Lincoln Hall", "林肯音乐学院楼",
     "音乐系总部，内设音乐图书馆、演奏厅与排练琴房（1888）",
     ["2008"], 0, 4, False),
    ("C07", "2004", "文理四方院", "教学", "Sibley Hall", "西布利建筑艺术规划院主楼",
     "全美顶尖建筑、艺术与规划学院（AAP）总部及圆顶报告厅，雄踞文理四方院北端（1870）",
     ["2004"], 0, 4, False),
    ("C08", "3802", "文理四方院", "教学", "Milstein Hall", "米尔斯坦悬挑建筑设计馆",
     "雷姆·库哈斯（OMA）设计之 2011 年建筑地标，巨型无柱悬挑板跨越大学道连接西布利与兰德楼",
     ["3802"], 0, 2, False),
    ("C09", "2017/07/15", "文理四方院", "教学", "Rand Hall, Olive Tjaden Hall & The Foundry", "兰德、蒂亚登与铸造艺术楼群",
     "建筑艺术学院艺术图书馆、视觉艺术画室、版画摄影暗房及数字建造/木工金工雕塑工坊（1880–1911）",
     ["2017", "2007", "2015"], 0, 3, False),
    ("C10", "2011", "中央核心", "教学", "Stimson Hall", "斯廷森生物与预科医学楼",
     "1903 年初建为伊萨卡医学院楼，今为本科生物科学教学中心与健康职业指导总部",
     ["2011"], 0, 4, False),
    ("C11", "2081", "中央核心", "教学", "Malott Hall", "马洛特数学大楼",
     "数学系总部及巴切勒礼堂，衔接文理四方院与农学院四方院（1963）",
     ["2081"], 0, 5, False),
    ("C12", "3002", "中央南核", "教学", "Sage Hall (SC Johnson Business)", "塞奇楼（约翰逊商学院）",
     "1872 年维多利亚哥特式建筑瑰宝（原全美首座女校舍），1998 年改造为约翰逊管理研究生院旗舰",
     ["3002"], 0, 4, False),
    ("C13", "2033", "中央南核", "教学", "Statler Hall & Auditorium", "斯塔特勒酒店管理学院大楼",
     "全美排名第一之诺兰酒店管理学院（Nolan Hotel School）教学与 700 座礼堂主体（1949）",
     ["2033"], 0, 4, False),
    ("C14", "3914", "大学镇南缘", "教学", "Breazzano Family Center for Business Education", "布雷扎诺商学教育中心",
     "康奈尔商学院（SC Johnson College of Business）位于大学镇之现代六层案例教学与实训大厦",
     ["3914"], 0, 6, False),
    ("C15", "2021/21A", "西南法学院", "教学", "Myron Taylor Hall & Jane Foster Library", "迈伦·泰勒法学院大楼",
     "1932 年学院哥特式康奈尔法学院总部，含模拟法庭、法学图书馆与 1989 年福斯特扩建翼",
     ["2021", "2021A"], 0, 4, False),
    ("C16", "1009等", "中央核心", "教学", "Ives Hall & ILR School Complex", "艾夫斯劳资关系学院楼群",
     "纽约州立契约学院——工业与劳资关系学院（ILR）完整教研与会议楼群（含 1009/1008/1003/King-Shaw/Dolgen）",
     ["1009", "1008", "1008A", "1003", "1007A", "1007E", "1007R"], 0, 4, False),
    ("C17", "2044", "工程四方院", "教学", "Bill & Melinda Gates Hall", "比尔及梅琳达·盖茨计算大楼",
     "汤姆·梅恩（Morphosis）设计之 2014 年先锋地标，康奈尔鲍尔斯计算与信息科学学院（CIS）总部",
     ["2044"], 0, 4, False),
    ("C18", "2044A", "工程四方院", "教学", "Computing & Information Science Building", "新计算与信息科学大楼（2025）",
     "2024–2025 年最新启用之鲍尔斯 CIS 学院第二旗舰楼（13.2 万 GSF），聚焦人工智能、数据科学与机器人",
     ["2044A"], 0, 4, False),
    ("C19", "2051", "工程四方院", "教学", "Frank H. T. Rhodes Hall", "罗兹工程与运筹大楼",
     "运筹学与信息工程（ORIE）、应用数学及高性能计算中心（CAC）六层旗舰工程楼（1990）",
     ["2051"], 0, 6, False),
    ("C20", "2045", "工程四方院", "教学", "Upson Hall", "厄普森机械与航宇工程楼",
     "西布利机械与航空航天工程学院（MAE）核心教学科研主楼，2017 年获 LEED 铂金级深度焕新",
     ["2045"], 0, 5, False),
    ("C21", "2039H", "工程四方院", "教学", "Phillips Hall", "菲利普斯电子与计算机工程楼",
     "电子与计算机工程学院（ECE）总部，正通过 2025–2027 年杜菲尔德东扩工程与之全面联通",
     ["2039H"], 0, 4, False),
    ("C22", "2024", "工程四方院", "教学", "Olin Hall", "奥林化学与生物分子工程楼",
     "史密斯化学与生物分子工程学院主楼，俯瞰霍伊广场与工程四方院北端（1941）",
     ["2024"], 0, 4, False),
    ("C23", "2046/49", "工程四方院", "教学", "Hollister & Snee Halls", "霍利斯特土木与斯尼地球科学楼",
     "工程四方院西翼双核：土木与环境工程学院（Hollister，11.5 万 GSF）及地球与大气科学系（Snee，7.4 万 GSF）",
     ["2046", "2049"], 0, 4, False),
    ("C24", "2042", "工程四方院", "教学", "Carpenter Hall", "卡彭特工程学术与行政楼",
     "工程学院本科生教务、学术辅导与原工程图书馆改造之开放式创新学习中心（1956）",
     ["2042"], 0, 3, False),
    ("C25", "2037T等", "工程四方院", "教学", "Tang, Kimball, Bard & Grumman Halls", "唐氏/金博尔/巴德/格鲁曼工科南群",
     "工程四方院南翼四栋连体楼，汇聚生物医学工程、材料科学与工程及机械航空大型实验车间",
     ["2037T", "2037K", "2070", "2043"], 0, 4, False),
    ("C26", "1015A等", "农学与人生态", "教学", "Martha Van Rensselaer Hall (MVR)", "玛莎·范伦斯勒人类生态学院主楼",
     "纽约州立契约学院——人类生态学院（HumEc）百年旗舰楼群（含 1933 主楼与东西翼，25.0 万 GSF）",
     ["1015A", "1015W", "1015E"], 0, 5, False),
    ("C27", "1011/11P", "农学与人生态", "教学", "Human Ecology Building & Forest Home Garage", "人类生态大楼（含下沉车库）",
     "2011 年 LEED 铂金级设计与环境分析/纤维科学教学楼，顺应峡谷坡地与下层森林家车库垂直叠建（并集去重实测）",
     ["1011", "1011P"], 0, 4, False),
    ("C28", "2032/32A", "农学与人生态", "教学", "Savage & Kinzelberg Halls", "萨维奇与金泽尔伯格营养科学楼",
     "全美顶尖营养科学部（Division of Nutritional Sciences）教研总部（1948/1988）",
     ["2032", "2032A"], 0, 4, False),
    ("C29", "1022/23", "农业四方院", "教学", "Plant Science Building & Purple Conservatory", "植物科学大楼与紫罗兰温室",
     "1930 年建于农院四方院南侧之综合植物科学学院（SIPS）旗舰大楼及附属科研展示温室",
     ["1022", "1023H", "1023K"], 0, 4, False),
    ("C30", "1026", "农业四方院", "教学", "Warren Hall", "沃伦戴森商学院大楼",
     "查尔斯·戴森应用经济与管理学院（Dyson School）核心教研楼，坐镇农院四方院北翼（1933）",
     ["1026"], 0, 4, False),
    ("C31", "1080S/N", "农业四方院", "教学", "Kennedy & Roberts Halls", "肯尼迪与罗伯茨农院总部楼",
     "纽约州立农业与生命科学学院（CALS）院长办公室、大礼堂与农业四方院西门户（1990）",
     ["1080S", "1080N"], 0, 4, False),
    ("C32", "1041等", "塔路东农业带", "教学", "Stocking Hall & Cornell Dairy Bar", "斯托金食品科学大楼与康奈尔奶吧",
     "食品科学系及全美著名乳品加工厂/网红康奈尔自产冰淇淋奶吧所在地（1923–2010 四翼连体）",
     ["1041A", "1063", "1063A", "1041"], 0, 3, False),
    ("C33", "1064/62", "塔路东农业带", "教学", "Morrison & Riley-Robb Halls", "莫里森动物科学与莱利-罗布生工楼",
     "动物科学系（Morrison，13.8 万 GSF）与生物与环境工程系（Riley-Robb，11.4 万 GSF）大型教研双楼",
     ["1064", "1062"], 0, 3, False),
    ("C34", "1028E等", "农业四方院", "教学", "Emerson, Fernow, Caldwell, Rice, Beebe, Wing & Africana", "埃默森/费诺/考德威尔/翼楼与非裔研究群",
     "环绕农院四方院、植物园入口及北校的非裔研究（4706）、土壤、自然资源、能源、生科教学楼群",
     ["1028E", "1029", "1025", "1040", "1033", "1042A", "1042W", "4706"], 0, 3, False),

    # ======================= 科研 Research (20: 19 Own + 1 USDA Partner) =======================
    ("C35", "1014", "生物科研带", "科研", "Weill Hall", "威尔生命科学旗舰大楼",
     "理查德·迈耶（Richard Meier）设计之 2008 年标志性纯白科研殿堂（28.0 万 GSF），威尔细胞与分子生物学研究所总部",
     ["1014"], 0, 5, False),
    ("C36", "1018", "生物科研带", "科研", "Biotechnology Building", "生物技术研究院大楼",
     "跨学院生物技术研究所、分子生物学与遗传学及蛋白质组学公共科研平台（1986，17.4 万 GSF）",
     ["1018"], 0, 5, False),
    ("C37", "2082", "理科科研核", "科研", "Clark Hall", "克拉克物理与材料科学大楼",
     "应用与工程物理、原子与固体物理实验室（LASSP）及康奈尔材料研究中心（CCMR）旗舰楼（23.7 万 GSF）",
     ["2082"], 0, 5, False),
    ("C38", "2019/83", "理科科研核", "科研", "Baker Laboratory & S.T. Olin Chemistry Lab", "贝克化学主楼与 S.T. 奥林科研塔",
     "化学与化学生物学系核心教研双翼（1921/1967，合计 34.3 万 GSF），毗邻瀑布溪峡谷南崖",
     ["2019", "2083"], 0, 6, False),
    ("C39", "2076", "理科科研核", "科研", "Physical Sciences Building", "物理科学跨学科研究大楼",
     "2010 年启用之 20.3 万 GSF 尖端洁净室与低噪物理/化学实验大楼，以玻璃中庭联通贝克与克拉克楼",
     ["2076"], 0, 5, False),
    ("C40", "2000", "工程四方院", "科研", "Duffield Hall (Cornell NanoScale Facility)", "杜菲尔德微纳科技科研楼",
     "2004 年启用之全美顶尖微纳制造中心（CNF），内设超大中庭与高洁净度半导体微纳加工实验室",
     ["2000"], 0, 4, False),
    ("C41", "1037", "塔路科研带", "科研", "Atkinson Hall (2025)", "阿特金森可持续与公共卫生大楼（2025）",
     "2025 年最新投用之 10.7 万 GSF 跨学科科研大厦，汇聚阿特金森可持续发展中心与公共卫生硕士部",
     ["1037"], 0, 4, False),
    ("C42", "1028B", "农业四方院", "科研", "Bradfield Hall", "布拉德菲尔德十一层无窗科研塔",
     "1968 年落成之康奈尔标志性 11 层恒温无窗砖塔（16.0 万 GSF），专注农学、大气、基因育种与微生物科研",
     ["1028B"], 0, 11, False),
    ("C43", "1019E等", "生物科研带", "科研", "Corson-Mudd Biological Sciences Complex", "科森-穆德生态与神经生物楼群",
     "生态与进化生物学、神经生物学与行为学核心科研复合体（1981，13.3 万 GSF）",
     ["1019W", "1019E", "1019A"], 0, 4, False),
    ("C44", "1081", "生物科研带", "科研", "Comstock Hall", "康斯托克昆虫学科研大楼",
     "全美顶尖昆虫学系总部与康奈尔大学珍稀昆虫标本馆（1985，11.0 万 GSF）",
     ["1081"], 0, 4, False),
    ("C45", "2085等", "体育与东科研", "科研", "Wilson Synchrotron Laboratory (CHESS)", "威尔逊同步辐射加速器实验室",
     "康奈尔高能同步辐射光源（CHESS）与周长 768 米地下电子储存环控制大厅（位于校友球场正下方！）",
     ["2085", "2085C", "6095", "6040", "2085A"], 0, 3, False),
    ("C46", "2029/84", "理科科研核", "科研", "Newman Laboratory & Space Sciences Building", "纽曼粒子物理与空间科学楼",
     "粒子与加速器物理研究院（CLASSE）及卡尔·萨根曾任教之行星与射电天文学科研主楼",
     ["2029", "2029A", "2084"], 0, 5, False),
    ("C47", "1076", "东区科研带", "科研", "Boyce Thompson Institute (BTI)", "博伊斯·汤普森植物研究所",
     "纽约州立校产承载之世界顶尖独立植物科学研究所，聚焦植物基因组、作物抗逆与药物代谢（11.7 万 GSF）",
     ["1076"], 0, 3, False),
    ("C48", "1165", "东区兽医带", "科研", "East Campus Research Facility (ECRF)", "东校生物医学研究设施",
     "2007 年投用之高生物安全等级生命科学、动物模型与跨学院转化医学研究大楼（8.2 万 GSF）",
     ["1165"], 0, 3, False),
    ("C49", "1068B等", "东区科研带", "科研", "Guterman Bioclimatic Lab & Caldwell Greenhouses", "古特曼生物气候室与考德威尔温室群",
     "大型气候模拟培养室、作物生理实验室与考德威尔路红/橙科研温室群（占地逾 1.05 万㎡）",
     ["1068B"] + CALDWELL_GH_FCS, 0, 2, False),
    ("C50", "1045等", "塔路东农业带", "科研", "Tower Road East Research Greenhouses & Insectary", "塔路东科研温室与昆虫培养群（23栋）",
     "含 Kenneth Post 实验室、Dimock 环境控制室、植物病毒与线虫实验室及绿/黄/蓝三组大型温室",
     TOWERE_GH_FCS, 0, 1, False),
    ("C51", "1901等", "东区科研带", "科研", "Agronomy & Plant Breeding Labs (Leland/Love/Muenscher)", "农学与植物育种东区实验群（9栋）",
     "含 Leland 农学室、Love 育种室、Muenscher 毒草室、土槽楼与田间试验棚，衔接东山农田",
     ["1901", "1902", "1904", "1905", "1906", "1908", "1909", "1911B", "1911C"], 0, 1, False),
    ("C52", "1167等", "东区农业带", "科研", "Teaching Dairy Barn, Livestock Pavilion & Orchards", "教学乳牛场、畜牧展厅与果园研基地",
     "2012 年现代化教学乳牛场（1167）、百年畜牧馆（1043）、马代谢室、教学牧棚与康奈尔果园冷库",
     ["1167", "1043", "1058", "1100", "1085A", "1085B", "1085C", "1101F", "1102", "2540B", "2543A", "1048"], 0, 1, False),
    ("C53", "2061等", "分散科研点", "科研", "Ward Ctr, Bruckner, High Voltage, Ecology & Fuertes Obs.", "沃德/布鲁克纳/高压电/生态与天文台",
     "含原核反应堆 Ward 中心、Bruckner 水生室、CALS 科研周转楼、高压电室、生态毒理室与 1916 年富尔特斯天文台",
     ["2061", "1070", "1047", "2036", "2031", "1013B", "2018"], 0, 2, False),
    ("C54", "2725等", "东区科研带", "科研", "Robert W. Holley Center (USDA-ARS Partner)", "美国农业部霍利农健中心（联邦合作）",
     "美国联邦农业部农业研究局（USDA-ARS）驻康奈尔校内独立植物/土壤/人类营养研究中心及温室（不计入校有合计）",
     ["2725", "2726", "2729"], 0, 2, True),

    # ======================= 行政与基础设施 Administration & Infrastructure (10) =======================
    ("C55", "2026", "中央核心", "行政", "Day Hall (Central Administration)", "戴氏校行政总部大楼",
     "康奈尔大学校长办公室、教务长室、校董会秘书处与学生注册/财务核心行政枢纽（1947）",
     ["2026"], 0, 5, False),
    ("C56", "2776", "工程与体育核", "行政", "Hoy Road Parking Garage", "霍伊路多层停车楼",
     "校园中南部核心大型多层立体停车楼（29.0 万 GSF，紧邻工程院、CIS 与谢尔科普夫球场）",
     ["2776"], 0, 5, False),
    ("C57", "2023", "德莱顿后勤带", "行政", "Humphreys Service Building", "汉弗莱斯校园设施服务总部",
     "设施与校园服务部（FCS）、工程项目管理与校舍运维指挥中心（1940，7.4 万 GSF）",
     ["2023"], 0, 2, False),
    ("C58", "5510B等", "能源基础设施", "行政", "Central Heating Plant, Chilled Water & Filter Plants", "中央热电厂、制冷站与净水厂群",
     "校内自给自足之热电联产中心（CHP）、Weinhold 及 2/3 号制冷站（对接卡尤加湖深水冷源 LSC）与净水厂",
     ["5510B", "5510A", "5510F", "5111", "5101", "5160", "5210", "5230", "5325", "5377"], 0, 2, False),
    ("C59", "1016", "农业四方院", "行政", "Computing & Communications Center (CCC)", "计算与通信中心（历史楼）",
     "1912 年原家政学院历史楼，今为康奈尔信息技术部（CIT）及数字教学支持核心办公楼",
     ["1016"], 0, 4, False),
    ("C60", "4005等", "东区后勤带", "行政", "East Campus Service Center, FM Shops, EHS & Recycling", "东校设施运维车间、环保安全与仓储群",
     "设施木工/涂装/钣金车间、园林基地、校书店仓库、校园回收中心与环境健康安全部（EHS，8 栋）",
     ["4008", "4005", "4009", "4011", "4006", "4007", "2410", "2101"], 0, 1, False),
    ("C61", "2921/4501", "东山办公区", "行政", "East Hill Office Building & 391 Pine Tree Rd", "东山行政办公大楼与松树路办公楼",
     "人力资源、采购财务、审计、法务与校产运营等校级行政后勤东山基地（8.4 万 GSF）",
     ["2921", "4501"], 0, 3, False),
    ("C62", "6583等", "东山办公区", "行政", "East Hill Plaza (University Support & Retail)", "东山校产商业与办公广场（19栋）",
     "康奈尔自持之东山社区服务与行政支持综合广场（含部分校级办公室与生活配套）",
     EASTHILL_PLAZA_FCS, 0, 1, False),
    ("C63", "3010B等", "德莱顿后勤带", "行政", "Maple Ave IT/Transportation, Print Services & Machine Lab", "枫树街交通信息楼、印务与机械工坊",
     "含 120/116/110 枫树街 CIT 与交通配送部、康奈尔印刷服务中心（2048）与机械试验工坊（2060）",
     ["3010B", "3010A", "3016", "2580B", "2080C", "2089", "2048", "2060"], 0, 2, False),
    ("C64", "4740等", "北校与中核", "行政", "Undergraduate Admissions, Academic Surge A/B & 726 Univ", "本科招生办与学术周转办公群",
     "北校瑟斯顿大道 410 号本科招生办、塔路学术周转楼 A/B（6127/6129）及大学道 726 号文理办公楼",
     ["4740", "6127", "6129", "4703"], 0, 2, False),

    # ======================= 生活及活动 Living & Student Life (24) =======================
    ("C65", "2020", "中央核心", "生活", "Willard Straight Hall (Student Union)", "威拉德·斯特雷特学生活动中心",
     "1923 年全美最早一批学院哥特式学生活动中心，含电影院、Okenshields 食堂、音乐厅与社团空间",
     ["2020"], 0, 4, False),
    ("C66", "2033A", "中央南核", "生活", "The Statler Hotel & Executive Education Center", "斯塔特勒校园教学酒店",
     "四钻级校内教学酒店与万豪高管教育中心，由酒店管理学院学生参与一线实战运营（15.0 万 GSF）",
     ["2033A"], 0, 8, False),
    ("C67", "3032", "西区书院群", "生活", "Carl Becker House", "卡尔·贝克尔住宿书院",
     "2006 年启用之西区五大本科高年级住宿书院旗舰，含书院餐厅、院长官邸与学术讨论室（16.8 万 GSF）",
     ["3032"], 0, 5, False),
    ("C68", "3033", "西区书院群", "生活", "Hans Bethe House", "汉斯·贝特住宿书院",
     "以诺奖物理学家命名的西区住宿书院，整合餐厅、研讨室与哥特楼群（2007，14.3 万 GSF）",
     ["3033"], 0, 5, False),
    ("C69", "3034", "西区书院群", "生活", "William T. Keeton House", "威廉·基顿住宿书院",
     "2005 年落成之西区大型书院社区，紧邻坡道与体育健身中心（13.5 万 GSF）",
     ["3034"], 0, 5, False),
    ("C70", "3035", "西区书院群", "生活", "Flora Rose House", "弗洛拉·罗斯住宿书院",
     "2006 年落成之西区书院主楼，配属罗斯餐厅及三座历史哥特式附楼（8.1 万 GSF）",
     ["3035"], 0, 5, False),
    ("C71", "3031", "西区书院群", "生活", "Alice H. Cook House", "爱丽丝·库克住宿书院",
     "2004 年首个启用的西区新建住宿书院，与贝克塔历史哥特四方院连成一体（7.7 万 GSF）",
     ["3031"], 0, 5, False),
    ("C72", "3004T等", "西区书院群", "生活", "Baker Court & War Memorial Gothic Halls", "贝克塔与一战纪念历史哥特宿舍群（10栋）",
     "1913–1931 年康奈尔最具标志性的西区石砌哥特宿舍群：Baker Tower/N/S、Founders、Boldt、Lyon、McFaddin、Mennen 与 War Memorial",
     ["3004T", "3004N", "3004S", "3005", "3006H", "3006T", "3011", "3012", "3013", "3014"], 0, 4, False),
    ("C73", "3036", "西区书院群", "生活", "Noyes Community & Recreation Center", "诺伊斯西区社区与健身中心",
     "2007 年启用之西区生活枢纽，内设健身房、篮球场、Jansen's 便利店与学生活动厅",
     ["3036"], 0, 3, False),
    ("C74", "3221", "北区宿舍城", "生活", "Toni Morrison Hall & Morrison Dining", "托尼·莫里森宿舍与旗舰大食堂（2021）",
     "北区住宅扩建计划（NCRE）旗舰项目，底层为全校最大现代化莫里森自助餐厅，上层为本科宿舍（17.9 万 GSF）",
     ["3221"], 0, 5, False),
    ("C75", "3222", "北区宿舍城", "生活", "Ganędagǫ: Hall", "加内达戈大一宿舍楼（2021）",
     "2021 年 NCRE 落成之卡尤加原住民命名新建大一宿舍旗舰（19.1 万 GSF，逾 500 床位）",
     ["3222"], 0, 5, False),
    ("C76", "3224", "北区宿舍城", "生活", "Ruth Bader Ginsburg Hall", "金斯伯格宿舍楼（2022）",
     "以校友大法官命名的 2022 年 NCRE 新建本科大一宿舍双翼楼（16.3 万 GSF）",
     ["3224"], 0, 5, False),
    ("C77", "3223/25", "北区宿舍城", "生活", "Hu Shih & Barbara McClintock Halls", "胡适与麦克林托克大一宿舍双楼（2022）",
     "以著名校友胡适博士及诺奖得主麦克林托克命名的 2022 年 NCRE 东翼双子宿舍（合计 24.3 万 GSF）",
     ["3223", "3225"], 0, 4, False),
    ("C78", "3009", "北区宿舍城", "生活", "Balch Hall", "巴尔奇百年哥特女校舍",
     "1929 年建造之北区地标庭院式哥特宿舍（16.8 万 GSF，2024 年完成全面翻新）",
     ["3009"], 0, 4, False),
    ("C79", "3018", "北区宿舍城", "生活", "Clara Dickson Hall", "克拉拉·迪克森大一宿舍",
     "1946 年落成之北区传统最大单人大一宿舍楼及多元文化学习社区（McLLU，16.9 万 GSF）",
     ["3018"], 0, 5, False),
    ("C80", "3026", "北区宿舍城", "生活", "Mary Donlon Hall", "玛丽·唐伦 Y 形大一宿舍",
     "1961 年经典 Y 形六层大一宿舍，社区氛围浓厚，紧邻 RPCC 与草坪（13.0 万 GSF）",
     ["3026"], 0, 6, False),
    ("C81", "3003/07", "北区宿舍城", "生活", "Prudence Risley Residential College & Anna Comstock", "里斯利艺术住宿学院与安娜·康斯托克楼",
     "1913 年仿汉普顿宫哥特艺术主题书院（含大餐厅、剧院、黑箱工坊）及拉丁裔文化屋",
     ["3003", "3007"], 0, 4, False),
    ("C82", "3203/02", "北区宿舍城", "生活", "Mews Hall & Court-Kay-Bauer Halls", "缪斯与考特-凯-鲍尔套间宿舍群",
     "2000–2001 年北区四栋现代化空调本科宿舍组团（合计 17.7 万 GSF）",
     ["3203", "3202", "3202A", "3202K"], 0, 4, False),
    ("C83", "3212/04", "北区宿舍城", "生活", "Robert Purcell Community Center (RPCC) & Appel Commons", "珀塞尔与阿佩尔北区双生活中心",
     "北区传统双核学生社区中心，集餐饮、快递站、自习室、音乐排练与学生服务于一体（14.9 万 GSF）",
     ["3212", "3204"], 0, 3, False),
    ("C84", "3201等", "北区宿舍城", "生活", "North Campus Low Rises 6–10 & High Rise 5 / Jameson", "北区低层 6–10 号与高层 5 号/詹姆斯宿舍群",
     "含国际村（HILC）、音乐屋（JAM）、非裔 Ujamaa 社区及两座 7 层高层宿舍塔（7 栋合计 33.4 万 GSF）",
     ["3206", "3207", "3208", "3209", "3210", "3201", "3205"], 0, 4, False),
    ("C85", "3030A–K", "北区宿舍城", "生活", "North Campus Townhouse Community", "北区联排别墅本科宿舍群（10栋）",
     "1989 年建于杰瑟普运动场北侧之联排公寓式高年级本科社区及社区活动中心（11.1 万 GSF）",
     TOWNHOUSE_FCS, 0, 2, False),
    ("C86", "34xx/3131", "东北住宿区", "生活", "Hasbrouck Apartments (Graduate & Family Village)", "哈斯布鲁克研究生与家庭公寓村（29栋）",
     "占地 1.31 万㎡之康奈尔核心研究生、博士后与家庭公寓社区及配套社区中心（28.9 万 GSF）",
     HASBROUCK_FCS, 0, 2, False),
    ("C87", "3001等", "大学镇南缘", "生活", "Cascadilla, Sheldon Court, Hughes & Schuyler/Sage", "卡斯卡迪拉/谢尔顿/休斯与舒勒宿舍群",
     "1866 年创校级建筑 Cascadilla Hall、大学镇谢尔顿楼、301 学院大道、法学院休斯宿舍与山坡舒勒宿舍",
     ["3001", "3090", "3028", "3927", "2701", "2702", "2703"], 0, 4, False),
    ("C88", "47xx等", "西北社区带", "生活", "University-Owned Greek, Co-ops, Ecology, Akwe:kon & Welcome", "校有兄弟会/合作社、生态/原住民屋与迎宾育儿群",
     "12 栋校有兄弟会/姐妹会、14 栋学生合作社、Ecology 生态屋、Akwe:kon 原住民屋、唐氏迎宾中心（3126）、大红谷仓（2040）及幼托中心（2116）",
     GREEK_CU_FCS + COOP_CU_FCS + ["3127", "3091", "3126", "2040", "2116", "4736"], 0, 3, False),

    # ======================= 体育 Sports & Athletics (10) =======================
    ("C89", "1001", "体育与中核", "体育", "Barton Hall", "巴顿巨型室内田径与操练大厅",
     "1915 年纽约州建成的宏伟钢拱室内体育与军训大厅（8,882 ㎡ 基底），现设 200 米室内田径场、ROTC 与校警总部",
     ["1001"], 0, 2, False),
    ("C90", "2631G", "体育竞技区", "体育", "Meinig Fieldhouse (2026)", "梅尼格室内草坪体育馆（2026 新落成）",
     "2026 年最新投用之 10.0 万 GSF 巨型室内全尺寸草坪竞技训练馆（8,158 ㎡ 基底），攻克伊萨卡漫长严冬训练瓶颈",
     ["2631G"], 0, 1, False),
    ("C91", "2603B等", "体育竞技区", "体育", "Schoellkopf Crescent, Memorial Hall & Fischell Band Ctr", "谢尔科普夫橄榄球场与乐队中心",
     "1914 年依卡斯卡迪拉峡谷崖壁而建之 25,597 座新月形常春藤橄榄球主场、纪念楼、车库顶新闻塔与军乐队中心",
     ["2603B", "2602B", "2602A", "2603C"], 7294, 2, False),
    ("C92", "2631/31A", "体育竞技区", "体育", "Bartels Hall (Newman Arena) & Friedman Strength Ctr", "巴特尔斯篮球馆与体能训练中心",
     "4,473 座纽曼篮球/排球主场、林塞斯攀岩墙、体能中心与大型多功能室内场地（16.2 万 GSF）",
     ["2631", "2631A"], 0, 2, False),
    ("C93", "2613", "体育竞技区", "体育", "Lynah Rink", "莱纳冰球传奇主场馆",
     "1956 年落成之 4,267 座常春藤最具传奇色彩的大学冰球主场（Big Red Ice Hockey，5,606 ㎡）",
     ["2613"], 0, 2, False),
    ("C94", "2611", "体育竞技区", "体育", "Teagle Hall", "蒂格尔游泳与综合体育中心",
     "主校游泳池、双层健身房、赛艇室内划船池及体育部行政总部（1951，8.6 万 GSF）",
     ["2611"], 0, 3, False),
    ("C95", "2616", "北区宿舍城", "体育", "Helen Newman Hall", "海伦·纽曼北区体育与保龄球馆",
     "服务北区宿舍城的游泳馆、篮球场、健身房、舞蹈室及特色校内保龄球馆（1963，6.8 万 GSF）",
     ["2616"], 0, 2, False),
    ("C96", "2667", "东山体育区", "体育", "Reis Tennis Center", "赖斯室内外网球中心",
     "6 片室内硬地与 6 片室外锦标赛级校队网球场馆，位于松树路与东山体育带南端（5,778 ㎡）",
     ["2667"], 0, 1, False),
    ("C97", "2664/65", "东山体育区", "体育", "John T. Oxley Equestrian Center", "奥克斯利马球与马术竞技中心",
     "全美顶尖大学马球与马术校队室内竞技馆与马厩群（4,903 ㎡，5.0 万 GSF）",
     ["2664", "2665"], 0, 1, False),
    ("C98", "2638等", "体育竞技区", "体育", "Friedman Wrestling, Grumman Squash, Booth Field & Moakley Golf", "摔跤/壁球/球场基地与高尔夫会所",
     "常春藤摔跤霸主基地 Friedman 馆、Grumman 壁球馆、2023 年 Booth 场队楼及罗伯特·特伦特·琼斯高尔夫会所",
     ["2638", "2610", "2671", "2609", "2633A"], 0, 2, False),

    # ======================= 图书及文化 Libraries & Culture (8) =======================
    ("C99", "2047/47A", "文理四方院", "文博", "John M. Olin & Carl A. Kroch Libraries", "奥林总图书馆与地下克罗赫珍本/亚洲馆",
     "人文社科总馆（24.0 万 GSF）与草坪下方深埋三层的克罗赫东亚/珍本图书馆（10.0 万 GSF，合计 34.0 万 GSF）",
     ["2047"], 99754, 7, False),
    ("C100", "2010", "文理四方院", "文博", "Uris Library & McGraw Tower", "尤里斯百年图书馆与麦格劳钟楼",
     "1891 年罗马式地标，含著名的“哈利波特阅览室”（A.D. White Library）与 53 米康奈尔精神图腾麦格劳钟楼",
     ["2010"], 0, 5, False),
    ("C101", "1027/27A", "农业四方院", "文博", "Albert R. Mann Library & Addition", "曼恩生命科学与农业总图书馆",
     "农院四方院东端旗舰图书馆，全美顶尖农业、生命科学与人类生态文献中心（24.7 万 GSF）",
     ["1027", "1027A"], 0, 5, False),
    ("C102", "4001/01A", "东区仓储带", "文博", "Library Annex High-Density Storage Facility", "康奈尔高密度恒温图书典藏库",
     "馆藏逾 400 万册图书、档案与视听资料的大型自动化恒温典藏库（5,773 ㎡ / 8.9 万 GSF）",
     ["4001", "4001A"], 0, 2, False),
    ("C103", "2086", "文理四方院", "文博", "Herbert F. Johnson Museum of Art", "贝聿铭·约翰逊艺术博物馆",
     "贝聿铭（I.M. Pei）1973 年粗野主义建筑杰作，盘踞文理四方院西北角俯瞰卡尤加湖，藏品逾 4 万件（8.1 万 GSF）",
     ["2086"], 0, 6, False),
    ("C104", "2016", "大学镇南缘", "文博", "Schwartz Center for the Performing Arts", "施瓦茨表演艺术中心",
     "1988 年詹姆斯·斯特林设计之表演与媒体艺术系旗舰剧院，矗立于卡斯卡迪拉峡谷南桥头（10.3 万 GSF）",
     ["2016"], 0, 4, False),
    ("C105", "1024等", "中央核心", "文博", "Bailey Hall, Sage Chapel, Anabel Taylor, Barnes & A.D. White", "贝利音乐厅、塞奇礼拜堂、安娜贝尔泰勒与古迹群",
     "1,300 座贝利交响音乐厅（1024）、1872 年塞奇哥特礼拜堂（2005）、宗教与和平中心（2038）、巴恩斯厅及首任校长故居 A.D. White House",
     ["1024", "1024A", "2005", "2038", "2009", "2006"], 0, 3, False),
    ("C106", "2444等", "植物园核心", "文博", "Cornell Botanic Gardens (Nevin Welcome & Hort. Ctr)", "康奈尔植物园内文迎宾中心与园艺馆群",
     "LEED 金级绿色屋顶内文迎宾中心（2444）、刘易斯教育馆与植物园园艺温室群，统领比比湖东岸植物园与树木园",
     ["2444", "2506", "2598", "2821", "2822", "1032", "1038", "1038A"], 0, 1, False),

    # ======================= 医疗及兽医 Health & Veterinary Medicine (6) =======================
    ("C107", "1164", "东区兽医城", "医疗", "Veterinary Medical Center (VMC)", "康奈尔兽医医疗中心（全校最大单体）",
     "1995 年落成之全美排名第一兽医学院旗舰教学医院（12,316 ㎡ 基底 / 32.3 万 GSF），含大小动物急诊与外科中心",
     ["1164"], 0, 3, False),
    ("C108", "1170等", "东区兽医城", "医疗", "CVM Center, Schurman, Basic Science, Moore & Vet Ed.", "兽医学院教学中心与舒尔曼基础医学群",
     "2017 年现代玻璃中庭 CVM Center 串联舒尔曼楼、基础医学楼、摩尔实验室与兽医教育中心（7 栋合计 21.8 万 GSF）",
     ["1170", "1150C", "1150D", "1150E", "1150F", "1150G", "1163"], 0, 3, False),
    ("C109", "1166", "东区兽医城", "医疗", "New York State Veterinary Diagnostic Laboratory", "纽约州动物健康与兽医诊断实验室",
     "2010 年投用之全美国家级动物疫病监测与生物安全诊断枢纽（13.1 万 GSF）",
     ["1166"], 0, 4, False),
    ("C110", "1140", "东区兽医城", "医疗", "Veterinary Research Tower", "兽医科研十层地标塔",
     "1974 年建成的东校区十层标志性兽医生物医学研究高塔（12.7 万 GSF）",
     ["1140"], 0, 10, False),
    ("C111", "1151等", "东区兽医城", "医疗", "Vet Clinical Programs, Small Animal Practice & Equine Park", "兽医临床外科群、小动物诊所与马医研究园",
     "含临床外科与多用途楼、小动物社区诊所（1168）、兽医运动医学中心、反刍营养/大动物教学及东北马医研究园（30 栋）",
     ["1151", "1152", "1153H", "1153I", "1153J", "1153K", "1153L", "1153M", "1159", "1160", "1162B", "1168", "1084A", "1084B"] + EQUINE_PARK_FCS, 0, 2, False),
    ("C112", "2704", "中央南核", "医疗", "Ceriale Center for Cornell Health", "康奈尔校园健康医疗中心",
     "紧邻霍伊广场之全校综合医疗、急诊、心理咨询与公共卫生服务医院（2017 扩建，10.6 万 GSF）",
     ["2704"], 0, 4, False),
]

assert len(CU_DEFS) == 112, f"Expected 112 items, got {len(CU_DEFS)}"

# Verify zero duplicate fac_codes across items!
seen_fcs = {}
for row in CU_DEFS:
    bid = row[0]
    for fc in row[7]:
        assert fc in fg, f"Missing fac_code {fc} in fcs_geoms for {bid}"
        assert fc not in seen_fcs, f"Duplicate fac_code {fc} in {bid} and {seen_fcs[fc]}"
        seen_fcs[fc] = bid

# Grid cell mapping for Cornell 1:10,000 map:
# Center lon0=-76.4730, lat0=42.4468 | 3,360 x 3,000 m -> A..H (8 x 420 m) x 1..8 (8 x 375 m)
LON0, LAT0 = -76.4730, 42.4468
VW, VH = 3360.0, 3000.0
MX, MY = wgs84_m_per_deg(LAT0)

def grid_cell(clon, clat):
    dx = (clon - LON0) * MX
    dy = (LAT0 - clat) * MY
    ci = max(0, min(7, int((dx + VW / 2.0) // (VW / 8.0))))
    ri = max(0, min(7, int((dy + VH / 2.0) // (VH / 8.0))))
    return f"{'ABCDEFGH'[ci]}{ri + 1}"

CU_ITEMS = []
CU_GEOMS_USED = {}
for bid, bno, zone, cat, name_en, name_cn, uses, fcs, extra_gsf, floors_hint, partner in CU_DEFS:
    glist = [fg[fc] for fc in fcs]
    raw_sum = sum(g["area"] for g in glist)
    fp_exact = union_area_m2(glist, lat0=LAT0, cell=0.5)
    if abs(raw_sum - fp_exact) > 20:
        print(f"  [UNION DEDUP] {bid} ({name_en}): raw_sum={raw_sum:,.0f} m2 -> exact_union={fp_exact:,.0f} m2 (removed {raw_sum-fp_exact:,.0f} m2 vertical overlap!)")
    fp = round10(fp_exact)
    clon, clat = centroid_ll(glist)
    cell = grid_cell(clon, clat)
    dx_m = (clon - LON0) * MX
    dy_m = (LAT0 - clat) * MY
    if abs(dx_m) > VW / 2.0 - 20 or abs(dy_m) > VH / 2.0 - 20:
        print(f"  WARN near/outside map edge: {bid} {name_en} dx={dx_m:.0f}m dy={dy_m:.0f}m")

    # Official GSF from live Cornell FCS Facilities Inventory
    off_gsf = extra_gsf
    n_with_gsf = 0
    for fc in fcs:
        d = fdet.get(fc) or {}
        if d.get("ok") and d.get("gross_sqft"):
            off_gsf += d["gross_sqft"]
            n_with_gsf += 1
    if off_gsf > 0:
        gfa = gsf_m2(off_gsf)
        if extra_gsf > 0:
            extra_lbl = "地下克罗赫馆" if bid == "C99" else "车库顶新闻塔"
            gfa_basis = f"官方 FCS 清册 {off_gsf:,} GSF（含{extra_lbl} {extra_gsf:,} GSF，约 {gfa:,} ㎡）"
        else:
            gfa_basis = f"官方 FCS 清册 {off_gsf:,} GSF（约 {gfa:,} ㎡）"
        eff_floors = round(max(1.0, gfa / max(fp, 1)), 1)
    else:
        # USDA Holley Center (federal owned, GSF=0 in Cornell FCS -> estimate from 2F + greenhouses)
        gfa = round10(fp * floors_hint * 0.85)
        gfa_basis = f"联邦 USDA 设施未入校产 GSF（按约 {floors_hint} 层估算约 {gfa:,} ㎡）"
        eff_floors = float(floors_hint)

    # Determine ownership zone tag (Endowed / Contract / SCL)
    zones_set = {((fdet.get(fc) or {}).get("zone") or "") for fc in fcs} - {"", "Not Applicable"}
    if "Contract College" in zones_set and "Endowed" in zones_set:
        cu_tier = "Endowed+Contract"
    elif "Contract College" in zones_set:
        cu_tier = "Contract (SUNY)"
    elif "SCL Zone" in zones_set:
        cu_tier = "SCL Zone"
    elif "Endowed" in zones_set:
        cu_tier = "Endowed"
    elif partner:
        cu_tier = "USDA-ARS Federal"
    else:
        cu_tier = "University"

    CU_ITEMS.append({
        "id": bid, "school": "CU", "num": bno, "area": zone, "cat": cat,
        "name": name_en, "name_cn": name_cn, "uses": uses,
        "osm_ids": fcs, "val": fp, "fbasis": "FCS GIS估算",
        "floors": floors_hint, "eff_floors": eff_floors,
        "gsf": off_gsf, "gfa": gfa, "gfabasis": gfa_basis,
        "cu_tier": cu_tier, "partner": partner, "hatch": partner,
        "clon": round(clon, 6), "clat": round(clat, 6), "cell": cell,
    })
    for fc in fcs:
        CU_GEOMS_USED[fc] = fg[fc]

# Cross-check pairwise zero-overlap across ALL 112 items (polygon-level bbox pruning for speed + exactness!)
print(f"\nChecking zero-overlap across all {len(CU_ITEMS)} items ({len(CU_GEOMS_USED)} unique FCS polygons)...")
poly_recs = []
for it in CU_ITEMS:
    for fc in it["osm_ids"]:
        g = fg[fc]
        outs = [[((p[0] - LON0) * MX, (LAT0 - p[1]) * MY) for p in r] for r in g["outers"]]
        ins = [[((p[0] - LON0) * MX, (LAT0 - p[1]) * MY) for p in r] for r in g["inners"]]
        xs = [p[0] for r in outs for p in r]; ys = [p[1] for r in outs for p in r]
        poly_recs.append((it["id"], fc, outs, ins, (min(xs), min(ys), max(xs), max(ys))))

inter_ov = []
for i in range(len(poly_recs)):
    ida, fca, oa, ia, ba = poly_recs[i]
    for j in range(i + 1, len(poly_recs)):
        idb, fcb, ob, ib, bb = poly_recs[j]
        if ida == idb:
            continue
        if ba[2] < bb[0] or bb[2] < ba[0] or ba[3] < bb[1] or bb[3] < ba[1]:
            continue
        ix0, iy0 = max(ba[0], bb[0]), max(ba[1], bb[1])
        ix1, iy1 = min(ba[2], bb[2]), min(ba[3], bb[3])
        if (ix1 - ix0) * (iy1 - iy0) < 15:
            continue
        step = 1.5; cnt = 0
        y = iy0 + step * 0.5
        while y < iy1:
            x = ix0 + step * 0.5
            while x < ix1:
                if (any(pip_xy(x, y, r) for r in oa) and not any(pip_xy(x, y, r) for r in ia)
                    and any(pip_xy(x, y, r) for r in ob) and not any(pip_xy(x, y, r) for r in ib)):
                    cnt += 1
                x += step
            y += step
        if cnt * step * step >= 20:
            inter_ov.append((round(cnt * step * step), ida, fca, idb, fcb))
print(f"Inter-item polygon overlaps (>=20 m2): {len(inter_ov)}", inter_ov)
assert len(inter_ov) == 0, f"Found inter-item overlap: {inter_ov}"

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
cu_cats, cu_n, cu_fp_list, cu_gfa_list = summarize_cats(CU_ITEMS, excl_partner=True)
partner_fp = sum(x["val"] for x in CU_ITEMS if x.get("partner"))
partner_gfa = sum(x["gfa"] for x in CU_ITEMS if x.get("partner"))

# Cornell University Official Land Area & Verification:
# - Official Core Main Ithaca Campus ("745 acres") = 301.49 万m2 (3,014,908 m2)
# - Contiguous East Hill Campus including Gorges, Botanic Gardens, Golf Course & Orchards (OSM r11625564) = 555.14 万m2 (1,371.8 ac)
# - Official Greater Ithaca / East Hill Campus Total ("2,300 acres") = 930.78 万m2
CU_LAND_CORE_M2 = 3014900   # Official 745 acres core Ithaca campus
CU_LAND_OSM_M2  = 5551400   # OSM r11625564 contiguous East Hill territory (1,371.8 acres)
CU_LAND_2300_M2 = 9307800   # Official 2,300 acres greater East Hill campus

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
    "CU": {
        "n_own": cu_n, "n_all": len(CU_ITEMS),
        "land_m2": CU_LAND_CORE_M2, "land_w": 301.49,
        "land_osm_w": 555.14,
        "land_2300_w": 930.78,
        "fp_list": cu_fp_list, "fp_tot": cu_fp_list, "fp_w": round(cu_fp_list / 1e4, 2),
        "gfa_list": cu_gfa_list, "gfa_tot": cu_gfa_list, "gfa_w": round(cu_gfa_list / 1e4, 2),
        "gfa_all_fcs_w": 152.36,  # All 548 mapped FCS buildings (151.43 万m2) + Kroch underground (0.93 万m2)
        "partner_fp": partner_fp, "partner_gfa": partner_gfa,
        "cov": round(cu_fp_list / CU_LAND_CORE_M2 * 100, 1),
        "far": round(cu_gfa_list / CU_LAND_CORE_M2, 2),
        "far_osm": round(cu_gfa_list / CU_LAND_OSM_M2, 2),
        "floors": round(cu_gfa_list / cu_fp_list, 1),
        "note_land": "官方伊萨卡核心主校区 745 英亩（约 301.49 万㎡，涵盖西区/中核/北区/体育/农业与兽医建成区）；含峡谷、植物园、高尔夫球场与果园之 OSM 连片校园 r11625564 约 555.14 万㎡（1,372 英亩），东山广义校地 2,300 英亩（930.78 万㎡）",
        "cats": cu_cats,
    },
}

SCHOOL_META = {
    "UOM": {"name": "曼彻斯特大学", "short": "曼大 (UoM)", "en": "The University of Manchester", "color": "#6B4E91"},
    "CU":  {"name": "康奈尔大学",   "short": "康奈尔 (Cornell)", "en": "Cornell University", "color": "#B31B1B"},
}

out = {
    "school_meta": SCHOOL_META,
    "macro": MACRO,
    "items": UOM_ITEMS + CU_ITEMS,
    "cu_geoms": CU_GEOMS_USED,
}
out_path = os.path.join(BASE, "two_schools_data.json")
json.dump(out, open(out_path, "w", encoding="utf-8"), ensure_ascii=False)

print(f"\n=== DATASET BUILT SUCCESSFULLY: {out_path} ===")
print(f"UoM    : {uom_n} items | fp_list={uom_fp_list:,} m2 | fp_tot=247,100 m2 | gfa=1,014,400 m2 | cov=27.8% | FAR=1.12 | 4.1F")
print(f"Cornell: {cu_n} own (+1 USDA partner) | total FCS polygons={len(CU_GEOMS_USED)} | fp_list={cu_fp_list:,} m2 ({cu_fp_list/1e4:.2f} 万m2)")
print(f"         gfa_list={cu_gfa_list:,} m2 ({cu_gfa_list/1e4:.2f} 万m2, {cu_gfa_list/SQFT_TO_M2/1e6:.2f}M GSF)")
print(f"         Core Land=301.49 万m2 (745 ac) -> cov={MACRO['CU']['cov']}%, FAR={MACRO['CU']['far']}, avg {MACRO['CU']['floors']}F (vs OSM 555.14 万m2 -> FAR {MACRO['CU']['far_osm']})")
print(f"         Partner USDA Holley Center fp={partner_fp:,} m2, gfa={partner_gfa:,} m2 (excluded from CU-owned totals)")
print("\nCornell 7-category breakdown:")
for c in CAT_ORDER:
    d = cu_cats[c]
    print(f"  {c}: n={d['n']:2d}, fp={d['fp']:8,} m2 ({d['pct']:4.1f}%), gfa={d['gfa']:9,} m2")
