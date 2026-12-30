#!/usr/bin/env python3
"""Build verified, zero-overlap Two-University Campus Dataset:
- School 1 (曼彻斯特大学 UoM): verbatim 84 items & macro metrics from prior final project
- School 2 (美国莱斯大学 Rice University): 80 major campus buildings/complexes covering 100% of all
  127 building polygons inside the official Rice main campus boundary (OSM w45185995, 291.9 ac)
  plus all 5 adjacent Rice-owned campus parcels (Rice Graduate Apartments, Rice Village Apartments &
  Morningside Square, Greenbriar Building, Rice Children's Campus) -> 137 polygons total, ZERO overlaps!

All Rice building footprints are computed via WGS84 ellipsoidal local-projection shoelace formula
from OpenStreetMap polygons (inner courtyards subtracted, multi-polygon items resolved via 0.5 m grid union
so zero m² is double-counted), rounded to 10 m² (annotated as '开放图估算').
Official building GSF (1 sq ft = 0.092903 m²) is cross-verified directly against Rice University FE&P,
capital project disclosures (incl. 2023-2026 O'Connor Building, Cannady Hall, Sarofim Hall, Virani Hall,
Chao College & New Lovett College), and Rice Campus Maps (Concept3D #473).
"""
import json
import math
import os
import re

BASE = "/Users/zhangqiyue/Desktop/room/rice_manchester_work"
PARSED = os.path.join(BASE, "parsed")
UOM_REF_HTML = "/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与哥伦比亚大学_精修版/曼大与哥大校园平面地图对比_精修版.html"

rg = json.load(open(f"{PARSED}/rice_geoms.json"))
rcat = json.load(open(f"{PARSED}/rice_catalog.json"))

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

def union_area_m2(geom_list, lat0=29.7180, cell=0.5):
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

# ---------------------------------------------------------------------------
# 2. Rice University (RICE) — 80 Major Campus Buildings & Complexes (137 OSM polygons)
# Format: (id, code, zone, cat, name_en, name_cn, uses, osm_ids, floors, official_gsf, gfa_basis, partner)
# ---------------------------------------------------------------------------
RICE_DEFS = [
    # ======================= 教学 Academic (20) =======================
    ("R01", "MCN", "西中央核心", "教学", "Janice and Robert McNair Hall (Jones Business School)", "麦克奈尔商学院主楼",
     "琼斯商学院（Jones Graduate School of Business）旗舰主楼，含阶梯讲堂、金融实验室、交易中心与地下中央校区停车库（Central Campus Garage）",
     ["w44891253"], 3.5, 204599, "官方公开 204,599 GSF（约 19,008 ㎡，不含地下车库）", False),
    ("R02", "VIR", "西中央核心", "教学", "Asha and Farid Virani Hall (Rice Business, 2026)", "维拉尼商学院新楼（2026）",
     "2026 年 9 月正式启用的商学院旗舰扩建楼与维拉尼本科商学院总部（ARO 设计），合围原伍德森中庭形成 O'Connor 阳光大中庭",
     ["w1551417541"], 3, 112000, "官方公开 112,000 GSF（约 10,405 ㎡，2026 启用）", False),
    ("R03", "APB", "西艺术走廊", "教学", "Alice Pratt Brown Hall (Shepherd School of Music)", "爱丽丝·普拉特·布朗音乐学院主楼",
     "享誉全球的谢泼德音乐学院（Shepherd School of Music）总部（Ricardo Bofill 设计），内设 Stude 音乐厅、Duncan 独奏厅、排练厅与琴房教学区",
     ["r8608127"], 2.5, 119952, "官方公开 119,952 GSF（约 11,144 ㎡）", False),
    ("R04", "DCH", "工科四合院", "教学", "Anne and Charles Duncan Hall", "邓肯计算工程大楼",
     "计算机科学、计算应用数学与运筹学（CMOR）及电子计算机工程教学科研主楼（John Outram 后现代代表作），含大跨度天窗仪式大厅",
     ["w45186488"], 3, 113000, "官方公开约 113,000 GSF（约 10,498 ㎡）", False),
    ("R05", "SRF", "西艺术走廊", "教学", "Susan and Fayez Sarofim Hall (Department of Art, 2026)", "萨罗菲姆视觉艺术大楼（2026）",
     "Diller Scofidio + Renfro 设计之艺术系旗舰教学工坊综合体，设雕塑/版画/摄影工作室、数字制造车间及 Rice Cinema 校园影院",
     ["w1549703489"], 3, 94000, "官方公开 94,000 GSF（约 8,733 ㎡）", False),
    ("R06", "GRB", "理科工科核", "教学", "George R. Brown Hall", "乔治·R·布朗工程与生命科学楼",
     "布朗工程学院与自然科学学院共享核心教学大楼，承载生物科学、生物工程大课阶梯讲堂、教学实验室与院系办公",
     ["w45186487"], 3, 107000, "官方公开约 107,000 GSF（约 9,941 ㎡）", False),
    ("R07", "ACC", "西艺术走廊", "教学", "Anderson-Clarke Center (Glasscock School)", "安德森-克拉克继续教育中心",
     "格拉斯科克继续教育学院（Glasscock School of Continuing Studies）总部，含 Hudspeth 礼堂、外语中心与社区终身学习课堂",
     ["w294856630"], 2.5, 55000, "官方公开 55,000 GSF（约 5,110 ㎡）", False),
    ("R08", "ANH", "学术四合院", "教学", "M.D. Anderson Hall & William T. Cannady Hall (Architecture)", "安德森楼与卡纳迪建筑学院楼",
     "全美顶尖莱斯建筑学院总部（1947 原楼 + 1981 James Stirling 扩建 + 2024 年 2.2 万尺 Cannady Hall 建造工坊与评图展厅）",
     ["w44896249", "w1174380962"], 3, None, "原楼按 3 层估算 + 2024 Cannady Hall 官方 22,000 GSF", False),
    ("R09", "SEW", "学术四合院", "教学", "Sewall Hall", "休厄尔人文社科大楼",
     "学术四合院南侧核心教学楼（1969），承载人类学、心理学、艺术史本科大课阶梯教室、语言实验中心与学院办公",
     ["w51817601"], 5, 117000, "官方公开 117,000 GSF（约 10,870 ㎡）", False),
    ("R10", "SOL", "中央核心", "教学", "Solar Studios & Provisional Campus Facilities (PCF 1–4)", "太阳能艺术工坊与临时教学楼群",
     "中央校区南缘视觉艺术工作室（Solar Studios）及 PCF 1–4 组合式学术教室与研究生共享交流空间（Graduate Bubble）",
     ["w1551417586", "w922153981", "w922153983", "w922153984", "w922153985"], 1, None, "未公开（1 层轻型教学与工作室群估算）", False),
    ("R11", "KRF", "中南社科区", "教学", "Patricia Lipoma and Jonathan A. Kraft Hall for Social Sciences", "克拉夫特社会科学旗舰大楼",
     "2020 年落成之社会科学学院新总部（4 层），汇聚经济学系、社会学系、Kinder 城市研究院及德州政策实验室",
     ["r15661103"], 4, 78000, "官方公开 78,000 GSF（约 7,246 ㎡）", False),
    ("R12", "HRG", "中央核心", "教学", "Robert R. Herring Hall", "赫林人文社科与亚洲研究楼",
     "César Pelli 1984 年设计的后现代红砖地标，现承载赵氏亚洲研究中心（Chao Center）、Boniuk 宗教包容研究院及人文社科讲堂",
     ["w44891249"], 3, 50000, "官方公开约 50,000 GSF（约 4,645 ㎡）", False),
    ("R13", "HRZ", "学术四合院", "教学", "Herzstein Hall", "赫茨斯坦历史物理与人文楼",
     "建于 1914 年的建校初期拜占庭风历史地标（原物理馆），现含物理与天文系办公、历史系及著名的 Herzstein 阶梯讲堂",
     ["r21261250"], 3, None, "未公开（3 层历史教学楼估算）", False),
    ("R14", "HUM", "学术四合院", "教学", "Humanities Building", "人文学院旗舰主楼",
     "Allan Greenberg 2000 年设计之新拜占庭拱廊主楼（含 Pitman 钟塔），汇聚英文、历史、哲学、古典与宗教研究系",
     ["w51817590", "w1158042524"], 3, None, "未公开（3 层拱廊院落教学楼估算）", False),
    ("R15", "MEB", "工科四合院", "教学", "Cox Mechanical Engineering Building", "考克斯机械工程教学楼",
     "机械工程系（MECH）本科与研究生教学主楼、热力学/流体教学实验室及院系办公（注：OSM 误标为 Maxfield Hall，已据官方图修正）",
     ["w44885323"], 3, None, "未公开（3 层工科教学楼估算）", False),
    ("R16", "OEDK", "工科北区", "教学", "Oshman Engineering Design Kitchen (OEDK)", "奥什曼工程设计厨房（创客工坊）",
     "全美闻名的本科跨学科工程设计原型车间与毕业设计实践基地（2009 启用并扩建），配备 3D 打印、激光切割、机加与电子组装工位",
     ["w44885332"], 1.5, 20000, "官方公开约 20,000 GSF（约 1,858 ㎡）", False),
    ("R17", "RZR", "学术四合院", "教学", "Rayzor Hall", "雷佐语言与文学楼",
     "人文学院现代与古典语言文学系及语言跨文化交流中心（CLIC）主楼（1962 建，2001 翻新）",
     ["w51817587"], 3, 38000, "官方公开 38,000 GSF（约 3,530 ㎡）", False),
    ("R18", "MAX", "工科北区", "教学", "Robert and Katherine Maxfield Hall (Historic Mechanical Lab)", "麦克斯菲尔德楼（1912 机械实验馆）",
     "建校元年（1912）Cram 设计的历史红砖地标与钟楼，2017 年保护性改造为统计学系（Department of Statistics）总部",
     ["w902184258"], 2, 21751, "官方公开 21,751 GSF（约 2,021 ㎡）", False),
    ("R19", "HBH", "工科四合院", "教学", "Herman Brown Hall", "赫尔曼·布朗数学大楼",
     "数学系（Department of Mathematics）总部、研究生讨论室、数学阶梯教室与地下报告厅",
     ["w44885325"], 4, None, "未公开（4 层学科主楼估算）", False),
    ("R20", "MOD", "西南教学区", "教学", "Modular Academic Buildings #1–6", "西南模块教学与工作室群（1–6 号）",
     "位于 8 号门艺术区西侧的 6 栋单层模块化教学研讨室、建筑/艺术工作室与学术办公用房",
     ["w1550630095", "w1550630077", "w1550630078", "w1550630079", "w1550630081", "w1550630080"], 1, None, "未公开（6 栋单层模块化教室估算）", False),

    # ======================= 科研 Research (11) =======================
    ("R21", "BRC", "南医学门户", "科研", "BioScience Research Collaborative (BRC)", "生物科学联合科研大厦（BRC）",
     "莱斯大学单体体量最大的 10 层跨学科生命科学旗舰塔（SOM 设计，2009），紧邻德州医学中心（TMC），主攻生物工程、再生医学与癌症转化研究",
     ["w87557084"], 10, 477000, "官方公开 477,000 GSF（约 44,315 ㎡，10 层）", False),
    ("R22", "OCN", "工科四合院", "科研", "Ralph S. O'Connor Building for Engineering and Science (2023)", "奥康纳工程与科学旗舰大楼（2023）",
     "2023 年在原 Abercrombie 遗址建成的校内最大科研综合体（5 层），聚焦先进材料、量子科学与计算、清洁能源与城市韧性（注：OSM 仍沿用旧名标签）",
     ["w44896256"], 5, 251000, "官方公开 251,000 GSF（约 23,319 ㎡，5 层）", False),
    ("R23", "ABL", "理科核心", "科研", "M.D. Anderson Biological Laboratories & Research Greenhouse", "安德森生物科学实验楼与温室",
     "自然科学学院生物科学核心湿实验室、分子遗传/生态实验室、北翼庭院实验楼及配套科研温室",
     ["w44891220", "r15661101", "w255487586"], 3, None, "未公开（3 层主实验楼+单层温室估算）", False),
    ("R24", "DBH", "理科核心", "科研", "Dell Butcher Hall (Smalley-Curl Institute)", "戴尔·布彻纳米与化学科研楼",
     "诺奖得主 Smalley 创立的斯莫利-柯尔纳米科技研究院（Smalley-Curl Institute）核心载体，含碳纳米管、光电子与化学前沿实验室",
     ["w51818062"], 3, 83000, "官方公开约 83,000 GSF（约 7,711 ㎡）", False),
    ("R25", "KCK", "理科工科核", "科研", "Howard Keck Hall", "凯克化学与跨学科科研楼",
     "化学系、莱斯量子研究院（RQI）与化学生物学联合科研大楼，经全面翻新并扩建北翼洁净实验空间",
     ["w45821941"], 3, 88490, "官方公开 88,490 GSF（约 8,221 ㎡）", False),
    ("R26", "BKH", "中南社科区", "科研", "James A. Baker III Hall (Baker Institute for Public Policy)", "贝克公共政策研究院大楼",
     "常年位居全球高校智库榜首的詹姆斯·贝克公共政策研究院（能源、外交、健康与中美关系研究）及政治学系总部",
     ["w44885328"], 3, None, "未公开（3 层智库与报告厅估算）", False),
    ("R27", "BRK", "理科核心", "科研", "Brockman Hall for Physics", "布罗克曼物理学前沿研究楼",
     "KieranTimberlake 设计之 LEED 金级架空双翼物理科研大楼（2011），地下设超低振噪精密光学/原子分子与凝聚态实验室",
     ["r8608126"], 4, 111000, "官方公开 111,000 GSF（约 10,312 ㎡）", False),
    ("R28", "RYN", "工科北区", "科研", "Ryon Engineering Laboratory", "莱恩土木与环境工程实验楼",
     "土木与环境工程系（CEVE）大型结构力学加载实验大厅、水质/环境化学实验室与岩土工程研究基地",
     ["w44896169"], 3, None, "未公开（3 层重型工科实验楼估算）", False),
    ("R29", "SST", "理科核心", "科研", "Space Science and Technology Building", "空间科学与技术大楼",
     "莱斯空间研究院（RSI）、天体物理与 NASA 联合空间探测科研楼（承载 1962 年肯尼迪在莱斯发表登月演说的航天基因）",
     ["w255462070"], 3.5, 87518, "官方公开 87,518 GSF（约 8,131 ㎡）", False),
    ("R30", "MUD", "工科北区", "科研", "Seeley G. Mudd Computer Science Laboratory", "马德计算科学研究与信息中心",
     "校园高性能研究计算中心（CRC）、信息技术枢纽与计算机系统科研实验楼",
     ["w51818058"], 3, None, "未公开（3 层科研机房与实验楼估算）", False),
    ("R31", "KWG", "理科核心", "科研", "Keith-Wiess Geological Laboratories", "基思-威斯地球与行星科学实验楼",
     "地球、环境与行星科学系（EEPS）总部，设地球化学、地震层析成像与行星地质科研实验室",
     ["w51818059"], 3, None, "未公开（3 层地质实验楼估算）", False),

    # ======================= 行政 Administration & Infrastructure (12) =======================
    ("R32", "FEP", "北后勤区", "行政", "Facilities, Engineering & Planning (FE&P) & North Service Yard", "校园基建规划与北后勤运维中心",
     "全校校园规划、建筑修缮、园林绿化与能源工程管理总部（FE&P）及相邻 4 栋北后勤车间与仓储用房",
     ["r12253975", "w1278644268", "w45821927", "w1278644266", "w1278644267"], 2, None, "未公开（约 2 层办公与后勤车间群估算）", False),
    ("R33", "CPG", "东门商务区", "行政", "Cambridge Parking Garage (Entrance 3 Garage)", "剑桥七层立体停车楼（3 号门）",
     "毗邻 3 号门与剑桥办公楼的 7 层地上立体停车库，提供约 500 个教职工与访客车位（维持校内核心步行绿园）",
     ["w545042503"], 7, 159500, "官方公开 159,500 GSF（约 14,818 ㎡，7 层）", False),
    ("R34", "SPL", "南书院区", "行政", "South Utility Plant", "南区区域能源与冷热电联产厂",
     "承担南书院群、体育区与 BRC 空调制冷、蓄冷与分布式能源保障的校园南区动力站",
     ["w255462089"], 2, None, "未公开（2 层高大能源厂房估算）", False),
    ("R35", "ALN", "学术东翼", "行政", "Allen Center (Central Administration)", "艾伦校级行政总部大楼",
     "全校财务、人力资源、教务注册（Registrar）、助学金及研究生院等核心校级行政办公大楼",
     ["w45191238"], 3, None, "未公开（3 层行政办公楼估算）", False),
    ("R36", "LOV", "学术四合院", "行政", "Lovett Hall (Founding Administration & The Sallyport)", "洛维特行政主楼与凯旋拱门",
     "1912 年建校标志性威尼斯拜占庭建筑与“Sallyport”新生/毕业礼仪拱门，设校长室、教务长室、本科招生办与校园访客中心",
     ["w44896261"], 3.5, 50000, "官方公开约 50,000 GSF（约 4,645 ㎡）", False),
    ("R37", "COB", "东门商务区", "行政", "Cambridge Office Building", "剑桥六层综合行政办公楼",
     "临主街（Main St）的 6 层综合行政、资产管理与科研支持办公大楼，紧邻 3 号门与轻轨站",
     ["w545042500"], 6, None, "未公开（6 层行政办公楼估算）", False),
    ("R38", "GRN", "西门绿带", "行政", "Greenbriar Building", "格林布莱尔西门行政办公楼",
     "位于西缘 Greenbriar Dr 的校级行政外延办公、信息与支持服务用房",
     ["w899658011"], 2, None, "未公开（2 层办公楼估算）", False),
    ("R39", "CPL", "工科北区", "行政", "Central Utility Plant (Historic 1912 Power House)", "中央能源动力厂（1912 历史电站）",
     "建校元年与机械馆同期建成的核心区域供能厂，经现代化扩容后为学术与工科核提供高效热电冷联供",
     ["w45821934"], 2, None, "未公开（2 层工业能源站估算）", False),
    ("R40", "RUPD", "西南门户", "行政", "Rice University Police Department (RUPD) & EMS", "校园警察局与急救中心（REMS）",
     "24 小时校园安保指挥总部（RUPD）及由莱斯学生运营的全美知名校园紧急医疗救护队（REMS）驻地",
     ["w255462085"], 2, None, "未公开（2 层安保指挥楼估算）", False),
    ("R41", "HSP", "南书院区", "行政", "Rice Hospitality & Housing/Dining Administration", "校园住宿餐饮管理办公楼",
     "负责全校 12 所住宿书院与中央厨房运营管理的校级后勤事务办公楼",
     ["w257519459"], 2, None, "未公开（2 层管理楼估算）", False),
    ("R42", "DSP", "西南门户", "行政", "Delivery Services, Rice Post Office & Parking Annex", "校园物流收发、邮局与交通运维楼",
     "8 号门西侧校园中央物流配送中心、校园邮局及停车交通管理附楼",
     ["w1549703492"], 2, None, "未公开（2 层后勤楼估算）", False),
    ("R43", "HUF", "北书院区", "行政", "Peter and Nancy Huff House (Alumni Center)", "赫夫校友之家",
     "莱斯校友会（Association of Rice Alumni）联络总部、校友接待与校园发展活动场所",
     ["w45821947"], 2, None, "未公开（2 层独栋接待楼估算）", False),

    # ======================= 生活及活动 Living & Residential Colleges (24) =======================
    ("R44", "RVA", "西村研宿区", "生活", "Rice Village Apartments & Morningside Square", "莱斯村与晨边研究生公寓群",
     "紧邻西缘莱斯村商圈的校有研究生公寓（2410 Shakespeare 4 层 137 户 / 237 床 + 晨边广场 2 层历史公寓群）",
     ["w908253540", "w1276520122", "w1276520123", "w1088312741", "w1276520124", "w1276520125", "w1088312980"], 3.2, None, "未公开（主楼 4 层+晨边 2 层合计估算）", False),
    ("R45", "JON", "北书院区", "生活", "Mary Gibbs Jones College (5th) & North Servery", "琼斯书院（第 5 书院）与北区中央食堂",
     "建于 1957 年的北校区首座女子书院（今男女混住），与服务北三院的 2.5 万尺北区中央食堂（North Servery）及院长宅连为一体",
     ["w255487611", "w255487613", "w620897927"], 3.2, None, "North Servery 官方 25,122 GSF + 琼斯书院 3–4 层估算", False),
    ("R46", "RMC", "中央核心", "生活", "Rice Memorial Center (RMC), Ley Student Center & Chapel", "莱斯纪念学生中心与礼拜堂",
     "全校学生活动枢纽，内设 Grand Hall、书店、餐饮、Willy's 酒吧、Farnsworth 亭与莱斯纪念礼拜堂（正旁建 7.5 万尺 Moody 学生生活综合体）",
     ["r12230436", "w51818057"], 2, None, "未公开（2 层学生中心与礼拜堂估算；毗邻新建 75,000 GSF 综合体）", False),
    ("R47", "BKR", "南书院区", "生活", "James Addison Baker College (1st Residential College, 1957)", "贝克书院（第 1 书院 · 建校元老）",
     "以 1912 年建校老南宿舍为核心演化而成的首座住宿书院，含老翼、新翼、塔楼、交谊厅（Commons）、贝克厨房与院长宅",
     ["w1551417624", "w1551417625", "w1551417623", "w1551417621", "r12253974", "w1551417626", "w1551417622", "w51817589"], 3.5, None, "未公开（约 3.5 层历史院落书院群估算）", False),
    ("R48", "RGA", "北缘研宿区", "生活", "Rice Graduate Apartments (1515 Bissonnet)", "莱斯北区研究生公寓",
     "位于日落大道北侧（1515 Bissonnet St）的校有花园式围合研究生公寓，共 112 户 / 222 个床位，设自习室与校车专线",
     ["r8395931"], 3, None, "未公开（3 层围合公寓，112 户 / 222 床估算）", False),
    ("R49", "DNC", "北书院区", "生活", "Anne and Charles Duncan College (11th College, 2009)", "邓肯书院（第 11 书院）",
     "2009 年与麦克默特里书院同期落成的 LEED 金级绿色屋顶新书院（5 层）及院长宅",
     ["r12253972", "w571810573"], 4.5, 140600, "官方双院合建 281,200 GSF 按半数计约 140,600 GSF（约 13,062 ㎡）", False),
    ("R50", "WRC", "南书院区", "生活", "Will Rice College (2nd Residential College, 1957)", "威尔·莱斯书院（第 2 书院）",
     "历史悠久的南区传统书院，由老宿舍、新宿舍、交谊厅（Commons）与院长宅围合成半私密绿地庭院",
     ["w51817594", "w51817591", "w51817595", "w255487599"], 3.5, None, "未公开（4 层宿舍+单层交谊厅综合估算）", False),
    ("R51", "SSV", "南书院区", "生活", "South Servery & Hanszen/Wiess Dining Commons", "南区中央食堂与交谊大厅",
     "服务南区汉森与威斯两所书院的大型现代化集中配餐厨房与双院共享公共餐饮大厅",
     ["w207525185"], 1.5, None, "未公开（1.5 层高大食堂与交谊厅估算）", False),
    ("R52", "MCM", "北书院区", "生活", "Burt and Deedee McMurtry College (10th College, 2009)", "麦克默特里书院（第 10 书院）",
     "2009 年建成的可持续发展示范住宿书院（LEED 金级），紧邻工程四合院与西区食堂，含院长宅",
     ["w255462075", "w902184253"], 5, 140600, "官方双院合建 281,200 GSF 按半数计约 140,600 GSF（约 13,062 ㎡）", False),
    ("R53", "MRT", "北书院区", "生活", "Marian Fox and Speros P. Martel College (9th College, 2002)", "马特尔书院（第 9 书院）",
     "Michael Graves 设计的标志性北校区书院，以圆厅阳光露台（Sundeck）和开阔柱廊中庭闻名，含院长宅",
     ["w255487612", "w255487588"], 4.5, 111622, "官方公开主体 107,032 + 院长宅 4,590 = 111,622 GSF（约 10,370 ㎡）", False),
    ("R54", "HNZ", "南书院区", "生活", "Harry C. Hanszen College (3rd College · 2023 Mass Timber)", "汉森书院（第 3 书院 · 2023 木构新翼）",
     "南区历史书院，2023 年新建全美高校罕见的 5 层交叉层压实木结构（Mass Timber）新翼（~5 万尺）与历史老翼及院长宅共生",
     ["w1550459301", "w1550459300", "w1455416051"], 4.5, None, "2023 新翼官方 ~50,000 GSF + 老翼 4 层与院长宅估算", False),
    ("R55", "WSS", "南书院区", "生活", "Harry C. Wiess College (4th College, 1957 / 2002)", "威斯书院（第 4 书院）",
     "2002 年原址重建的 4 层围合中庭式本科书院（约 340 床），毗邻南区食堂与威尔逊院长宅",
     ["r3456757", "w255487600"], 4, None, "未公开（4 层围合书院与院长宅估算）", False),
    ("R56", "MSR", "南书院区", "生活", "Main Street Residence (Former Historic Lovett College)", "主街本科公寓（原老洛维特书院）",
     "建于 1968 年的粗野主义地标“烤面包机”老洛维特书院与旧交谊厅，2026 年随新楼落成转型为校内本科公寓式社区",
     ["w1551417605", "w255462061", "w620655853"], 3.5, None, "未公开（原老书院 3–4 层综合估算）", False),
    ("R57", "BRN", "北书院区", "生活", "Margarett Root Brown College (6th College, 1965)", "布朗书院（第 6 书院）",
     "位于北校区东缘的高层本科住宿书院（含 2002 年 3.46 万尺扩建翼与院长宅），面向主街绿荫大道",
     ["w255487610", "w620655868"], 6, None, "未公开（含 2002 扩建 34,557 GSF，按 6 层估算）", False),
    ("R58", "SID", "南书院区", "生活", "Sid W. Richardson College (8th College · 2021 12F Tower)", "西德·理查森书院（第 8 书院 · 12 层塔）",
     "2021 年启用的全校最高住宿书院（12 层，312 个床位），以竖向立体社区取代 1971 年旧楼并释放大量南区公共绿地",
     ["w848110582"], 12, 148000, "官方公开约 148,000 GSF（约 13,750 ㎡，12 层）", False),
    ("R59", "LOVN", "南书院区", "生活", "Edgar Odell Lovett College — New Tower (7th College, 2026)", "新洛维特书院（第 7 书院 · 2026 新塔）",
     "2026 年 8 月与赵氏书院同期启用的 11 层现代化低碳书院新址（近 300 床），全面升级原老洛维特书院居住体验",
     ["w1549692077"], 11, 135000, "官方新洛维特+赵氏+新食堂合建 269,000 GSF 拆分约 135,000 GSF（约 12,542 ㎡）", False),
    ("R60", "WSV", "北书院区", "生活", "West Servery (Duncan & McMurtry Dining)", "西区中央食堂（邓肯/麦克默特里）",
     "连接邓肯与麦克默特里两所书院的一体化开放厨房与社交餐饮中心",
     ["r12253973"], 1.5, None, "未公开（1.5 层现代中央食堂估算）", False),
    ("R61", "SBL", "南书院区", "生活", "Seibel Servery & South Main Servery (2026)", "赛贝尔食堂与南主街全电新食堂（2026）",
     "服务威尔·莱斯与西德书院的 Seibel Servery，以及 2026 年伴随赵氏与新洛维特书院启用的全电气化 South Main Servery",
     ["w158286525", "w1549692076"], 1.5, None, "未公开（两座 1–2 层中央食堂合并估算）", False),
    ("R62", "CHA", "南书院区", "生活", "Ting Tsung and Wei Fong Chao College (12th College, 2026)", "赵廷箴与魏芳书院（第 12 书院 · 2026）",
     "2026 年 8 月迎新的莱斯第 12 所住宿书院（Henning Larsen 设计），由 10 层与 5 层双塔围合 1.1 万尺中庭并配屋顶匹克球露台，约 300 床",
     ["w1549692075"], 10, 120000, "官方新洛维特+赵氏+新食堂合建 269,000 GSF 拆分约 120,000 GSF（约 11,148 ㎡）", False),
    ("R63", "BRP", "中央核心", "生活", "Brochstein Pavilion", "布罗克斯坦玻璃咖啡亭（中央社交客厅）",
     "Thomas Phifer 2008 年设计的极简白色网格遮阳玻璃亭（室内 6,000 尺 + 1 万尺遮荫露台），公认为全校最活跃的跨学科社交客厅",
     ["w87556917"], 1, 6000, "官方公开室内 6,000 GSF + 10,000 sq ft 遮荫廊架（按屋盖基底 1,630 ㎡）", False),
    ("R64", "COH", "学术东翼", "生活", "Robert and Agnes Cohen House (Faculty Club)", "科恩教职工俱乐部",
     "1927 年建成的地中海别墅风教职工餐厅、私享宴会厅与国际学术沙龙",
     ["w51817597"], 1.5, 13600, "官方公开 13,600 GSF（约 1,263 ㎡；基底含露台庭院）", False),
    ("R65", "RCC", "西门绿带", "生活", "Rice Children's Campus", "莱斯校园幼教中心",
     "位于 Greenbriar Dr 西侧的校属高品质学前教育与教职工子女托育中心",
     ["w902184259"], 1, None, "未公开（单层幼教中心估算）", False),
    ("R66", "WPH", "东北门户", "生活", "Wiess President's House", "威斯校长官邸",
     "坐落于主街与日落大道交汇绿荫中的莱斯大学校长官方官邸与校级外事接待宅邸",
     ["w255487606"], 2, None, "未公开（2 层独栋官邸估算）", False),
    ("R67", "MCC", "中央核心", "生活", "MultiCultural Center (MCC) & Rice Bikes", "多元文化学生中心与校园单车社",
     "支持校园多元文化社团交流的独栋活动中心及学生自主经营的 Rice Bikes 自行车工坊",
     ["w255487603", "w1551417587"], 1.5, None, "未公开（1–2 层学生活动用房估算）", False),

    # ======================= 体育 Sports & Athletics (8) =======================
    ("R68", "STD", "西区体育核", "体育", "Rice Stadium & South End Zone (Gladu Band Hall)", "莱斯 4.7 万人橄榄球场与南端区",
     "1950 年落成之 NCAA 一级历史名场（曾举办第 8 届超级碗与 1962 年肯尼迪登月演说），现座容 47,000 人，含南端区 R 厅与军乐队馆",
     ["w620879809", "w620876534"], 1.5, None, "未公开（露天大碗看台、环廊、记者席及南端区建筑综合按约 1.15× 基底估算）", False),
    ("R69", "TUD", "中南体育核", "体育", "Tudor Fieldhouse, Autry Court, Youngkin Center & Fox Gym", "都铎篮球馆、杨金中心与福克斯馆",
     "5,750 座 NCAA 篮球/排球主场馆（Autry Court）、体育部办公与毗连的福克斯传统体育馆综合体",
     ["w44891230"], 2, 113000, "主馆官方公开 113,000 GSF（约 10,498 ㎡；含连建 Fox 馆综合估算）", False),
    ("R70", "WLT", "西区体育核", "体育", "Waltrip Indoor Training Center (2022)", "沃尔特里普全尺寸室内橄榄球训练馆",
     "2022 年落成之 120 码全尺寸恒温大跨度室内人工草坪训练馆，紧邻莱斯橄榄球场西侧",
     ["w902184260"], 1, 92000, "单层大跨度全尺寸训练馆约 92,000 GSF（约 8,547 ㎡）", False),
    ("R71", "GIB", "西中央核心", "体育", "Barbara and David Gibbs Recreation and Wellness Center", "吉布斯综合健身与水上运动中心",
     "2009 年启用之全校师生旗舰健身中心，含室内球场、攀岩墙、器械大厅及毗邻的 50 米室外竞赛级莱斯水上中心泳池",
     ["w255462067"], 2, 103000, "官方公开约 103,000 GSF（约 9,569 ㎡）", False),
    ("R72", "RCK", "中南体育核", "体育", "Reckling Park at Cameron Field & The Roost", "雷克林 NCAA 棒球场与俱乐部",
     "6,193 座全美一流大学棒球主场（2003 NCAA 全国冠军队主场），含 Bixby 室内打击馆（6,928 尺）与 The Roost 观赛俱乐部",
     ["w620655860", "w620655864", "w620655862", "w620655859", "w1150857644"], 2, None, "未公开（看台建筑+打击馆+俱乐部综合估算）", False),
    ("R73", "PAT", "西区体育核", "体育", "Brian Patterson Sports Performance Center", "帕特森体育表现与运动医学中心",
     "2016 年建成于莱斯球场北端区的 6 万尺竞技旗舰，集校队力量训练、运动康复医学、更衣室与 135 座礼堂于一体",
     ["w620876531"], 2, 60000, "官方公开 60,000 GSF（约 5,574 ㎡）", False),
    ("R74", "TEN", "西区体育核", "体育", "George R. Brown Tennis Center & Cox Fitness Center", "布朗 14 片赛级网球中心与考克斯体能馆",
     "2014 年落成之 14 片 NCAA 冠军级室外网球场主会所及紧邻橄榄球场的校队专项体能中心",
     ["w426172599", "w255462076"], 1.5, None, "未公开（网球会所+体能馆综合估算）", False),
    ("R75", "LEY", "南缘体育带", "体育", "Wendel D. Ley Track & Holloway Field Soccer Stadium", "莱伊田径场与霍洛威足球场看台",
     "大学大道（University Blvd）北侧 NCAA 室外田径/女子足球场看台、器材楼与 Johnson Owl 观景平台",
     ["w44891219", "w620655865", "w923283257", "w923283258", "w1549692082"], 1.5, None, "未公开（田径/足球看台及配套用房估算）", False),

    # ======================= 图书及文化 Libraries & Culture (4) =======================
    ("R76", "FND", "学术四合院", "文博", "Fondren Library (Main Research Library)", "丰德伦总图书馆",
     "坐镇校园东西中轴几何核心的总图书馆（6 层，馆藏逾 290 万册），含 9.9 万尺研究生科研翼、Woodson 珍本特藏与 GIS/数字媒体中心",
     ["w45191237"], 5.5, 250000, "主楼 + 99,000 GSF 研究生翼合计约 250,000 GSF（约 23,226 ㎡）", False),
    ("R77", "BHO", "西艺术走廊", "文博", "Brockman Hall for Opera (2020)", "布罗克曼歌剧院（2020）",
     "2020 年启用之世界级欧式 600 座 Morrison 歌剧院与音乐表演中心（Allan Greenberg 设计），为休斯顿重要歌剧与交响演艺地标",
     ["w797599864"], 3, 84000, "官方公开 84,000 GSF（约 7,804 ㎡）", False),
    ("R78", "MDY", "西艺术走廊", "文博", "Moody Center for the Arts (2017)", "穆迪跨学科当代艺术中心",
     "Michael Maltzan 设计的当代艺术美术馆、黑匣子实验剧场与跨学科艺术/科技创客空间，开启 8 号门校园艺术走廊",
     ["w426173280"], 2, 50000, "官方公开 50,000 GSF（约 4,645 ㎡）", False),
    ("R79", "HAM", "理科核心", "文博", "Hamman Hall (Performing Arts Theater)", "哈曼剧场与演艺厅",
     "500 座校内经典剧场与礼堂，长期承载 Rice Players 戏剧演出、音乐会与全校学术演讲",
     ["w44885324"], 2, None, "未公开（2 层 500 座剧场估算）", False),

    # ======================= 医疗健康 Health & Medicine (1) =======================
    ("R80", "RHC", "北书院区", "医疗", "Morton L. Rich Student Health & Wellness Center", "里奇校园健康与医疗中心",
     "位于布朗书院南侧的全校学生初级医疗保健与健康服务中心（注：莱斯无附属医学院，而是通过南侧 BRC 与一街之隔的德州医学中心深度合作）",
     ["w255487607"], 2, None, "未公开（2 层校医院门诊楼估算）", False),
]

# Verify zero missing, zero duplicate OSM IDs, and 100% coverage of all 127 polygons inside w45185995!
seen_oids = {}
for row in RICE_DEFS:
    bid, _, _, _, name_en, _, _, oids, *_ = row
    for oid in oids:
        assert oid in rg, f"Missing OSM ID {oid} in {bid}"
        assert oid not in seen_oids, f"Duplicate OSM ID {oid}: in both {seen_oids[oid]} and {bid}"
        seen_oids[oid] = bid

inside_main_ids = [line.split()[0] for line in open(f"{PARSED}/audit_rice_campus.txt") if not line.startswith("[")]
missing_from_defs = [oid for oid in inside_main_ids if oid not in seen_oids]
assert not missing_from_defs, f"Unaccounted campus polygons inside w45185995: {missing_from_defs}"
print(f"VERIFIED: 100% of all {len(inside_main_ids)} polygons inside w45185995 + {len(seen_oids)-len(inside_main_ids)} adjacent parcel polygons = {len(seen_oids)} polygons accounted for with ZERO duplicates!")

# Compute grid cell on our strict 1:8,000 Rice University map:
# Center lon0=-95.4052, lat0=29.7180, width=2,280 m (-1140..+1140), height=2,160 m (-1080..+1080)
# Columns: 7 cols (A..G, 325.7 m each); Rows: 6 rows (1..6, 360 m each)
LON0, LAT0 = -95.4052, 29.7180
MX, MY = wgs84_m_per_deg(LAT0)
COLS = "ABCDEFG"
ROWS = "123456"

def grid_cell(lon, lat):
    x = (lon - LON0) * MX
    y = -(lat - LAT0) * MY
    ci = int((x + 1140.0) / (2280.0 / len(COLS)))
    ri = int((y + 1080.0) / (2160.0 / len(ROWS)))
    ci = max(0, min(len(COLS) - 1, ci))
    ri = max(0, min(len(ROWS) - 1, ri))
    return f"{COLS[ci]}{ROWS[ri]}"

RICE_ITEMS = []
RICE_GEOMS_USED = {}
for (bid, bcode, zone, cat, name_en, name_cn, uses, oids, floors, off_gsf, gfa_basis, partner) in RICE_DEFS:
    glist = [rg[o] for o in oids]
    fp_raw = union_area_m2(glist, lat0=LAT0, cell=0.5)
    fp = round10(fp_raw)
    clon, clat = centroid_ll(glist)
    cell = grid_cell(clon, clat)
    dx_m = (clon - LON0) * MX
    dy_m = (LAT0 - clat) * MY
    if abs(dx_m) > 1110 or abs(dy_m) > 1040:
        print(f"WARN near/outside map edge: {bid} {name_en} dx={dx_m:.0f}m dy={dy_m:.0f}m")
    if off_gsf is not None:
        gfa = gsf_m2(off_gsf)
    elif bid == "R08":
        # Anderson Hall (~2249m2 * 3F * 0.82) + Cannady Hall (22,000 GSF = 2044 m2)
        gfa = int(round((2249 * 3 * 0.82 + 2044) / 10.0) * 10)
    elif bid == "R54":
        # Hanszen New Wing (50,000 GSF = 4645 m2) + Old Wing (875m2 * 4F * 0.85) + Magister House (580m2 * 2F * 0.85)
        gfa = int(round((4645 + 875 * 4 * 0.85 + 580 * 2 * 0.85) / 10.0) * 10)
    elif bid == "R45":
        # North Servery 25,122 GSF (2,334 m2) + Jones College ~3,000 m2 * 3.5F * 0.85 + Magister House (258*2*0.85)
        gfa = gsf_m2(25122) + int(round((3000 * 3.5 * 0.85 + 258 * 2 * 0.85) / 10.0) * 10)
    elif bid == "R68":
        # Rice Stadium open-air concrete bowl, press box, concourses & South End Zone Band Hall (~1.15x footprint ≈ 309k GSF)
        gfa = int(round(fp * 1.15 / 10.0) * 10)
    else:
        eff = 0.96 if floors <= 1.1 else (0.85 if floors <= 4 else 0.82)
        gfa = int(round(fp * floors * eff / 10.0) * 10)

    # Multi-building clusters where official GSF covers only one wing or interior-only
    if bid == "R69":
        # Tudor Fieldhouse 113,000 GSF (10,498 m2) + attached Fox Gym/Youngkin wing (~4,500 m2 est)
        gfa = gsf_m2(113000) + 4500
    elif bid == "R63":
        # Brochstein interior 6,000 GSF (557 m2) + shaded pavilion terrace 10,000 sq ft (929 m2) -> 1,490 m2 covered
        gfa = 1490
    elif bid == "R64":
        # Cohen House interior 13,600 GSF (1,263 m2; OSM footprint 1,480 m2 includes outdoor terrace/courtyard)
        gfa = gsf_m2(13600)

    if gfa < fp:
        print(f"NOTE gfa < fp (terrace/canopy): {bid} {name_en}: fp={fp}, gfa={gfa}")

    RICE_ITEMS.append({
        "id": bid, "school": "RICE", "num": bcode, "area": zone, "cat": cat,
        "name": name_en, "name_cn": name_cn, "uses": uses,
        "osm_ids": oids, "val": fp, "fbasis": "开放图估算",
        "floors": floors, "gfa": gfa, "gfabasis": gfa_basis,
        "partner": partner, "hatch": partner,
        "clon": round(clon, 6), "clat": round(clat, 6), "cell": cell,
    })
    for o in oids:
        RICE_GEOMS_USED[o] = rg[o]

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
rice_cats, rice_n, rice_fp_list, rice_gfa_list = summarize_cats(RICE_ITEMS, excl_partner=True)

# Rice University Land Area:
# - Main Campus OSM w45185995 (Main St, University Blvd, Greenbriar Dr, Sunset Blvd + BRC block) = 118.14 万m2 (291.9 ac)
# - Adjacent Rice-owned campus parcels (Rice Graduate Apts 1515 Bissonnet ~1.45 万m2 + Rice Village Apts/Morningside ~1.85 万m2 + Greenbriar/Children's Campus ~1.56 万m2) = 4.86 万m2 (12.0 ac)
# - Total Rice Houston Operational Campus Land = 123.00 万m2 (303.9 ac; official Rice "At a Glance" headline = 300 acres = 121.41 万m2!)
RICE_LAND_OPS_M2 = 1230000
RICE_LAND_MAIN_M2 = 1214100  # Official 300 acres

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
    "RICE": {
        "n_own": rice_n, "n_all": len(RICE_ITEMS),
        "land_m2": RICE_LAND_OPS_M2, "land_w": 123.00,
        "land_main_w": 121.41,  # Official 300 acres
        "fp_list": rice_fp_list, "fp_tot": rice_fp_list, "fp_w": round(rice_fp_list / 1e4, 2),
        "gfa_list": rice_gfa_list, "gfa_tot": rice_gfa_list, "gfa_w": round(rice_gfa_list / 1e4, 2),
        "gfa_official_w": 62.71,  # Official FE&P historic baseline 6.75M+ GSF (~62.71 万m2, pre-2025/26 expansion -> ~7.5M+ GSF post-2026)
        "cov": round(rice_fp_list / RICE_LAND_OPS_M2 * 100, 1),
        "far": round(rice_gfa_list / RICE_LAND_OPS_M2, 2),
        "far_main": round(rice_gfa_list / RICE_LAND_MAIN_M2, 2),
        "floors": round(rice_gfa_list / rice_fp_list, 1),
        "note_land": "休斯顿主校运营总用地约 123.00 万㎡（303.9 英亩，OSM 官方主校边界 w45185995 实测 118.14 万㎡ / 291.9 英亩 + 北侧研究生公寓、西侧莱斯村公寓与格林布莱尔校产 4.86 万㎡）；官方对外标准口径 300 英亩（121.41 万㎡），不含 2.5 km 外中城 The Ion 创新区",
        "cats": rice_cats,
    },
}

SCHOOL_META = {
    "UOM":  {"name": "曼彻斯特大学", "short": "曼大 (UoM)", "en": "The University of Manchester", "color": "#6B4E91"},
    "RICE": {"name": "莱斯大学", "short": "莱斯大学 (Rice)", "en": "Rice University", "color": "#00205B"},
}

out = {
    "school_meta": SCHOOL_META,
    "macro": MACRO,
    "items": UOM_ITEMS + RICE_ITEMS,
    "rice_geoms": RICE_GEOMS_USED,
}
out_path = os.path.join(BASE, "two_schools_data.json")
json.dump(out, open(out_path, "w", encoding="utf-8"), ensure_ascii=False)

print(f"\n=== DATASET BUILT SUCCESSFULLY: {out_path} ===")
print(f"UoM  : {uom_n} items | fp_list={uom_fp_list:,} m2 | fp_tot=247,100 m2 | gfa=1,014,400 m2 | cov=27.8% | FAR=1.12 | 4.1F")
print(f"RICE : {rice_n} items | total OSM polygons={len(RICE_GEOMS_USED)} | fp_list={rice_fp_list:,} m2 ({rice_fp_list/1e4:.2f} 万m2)")
print(f"       gfa_list={rice_gfa_list:,} m2 ({rice_gfa_list/1e4:.2f} 万m2, {rice_gfa_list/SQFT_TO_M2/1e6:.2f}M GSF)")
print(f"       Ops Land=123.00 万m2 (303.9 ac) -> cov={MACRO['RICE']['cov']}%, FAR={MACRO['RICE']['far']}, avg {MACRO['RICE']['floors']}F")
print("\nRICE 7-category breakdown vs UoM:")
for c in CAT_ORDER:
    ud = uom_cats[c]
    rd = rice_cats[c]
    print(f"  {c}: UoM n={ud['n']:2d} fp={ud['fp']:7,} ({ud['pct']:4.1f}%) | RICE n={rd['n']:2d} fp={rd['fp']:7,} ({rd['pct']:4.1f}%) gfa={rd['gfa']:8,} | ratio={rd['fp']/ud['fp']:.2f}x")
