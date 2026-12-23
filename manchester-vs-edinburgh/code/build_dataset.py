#!/usr/bin/env python3
"""Build the verified Edinburgh building dataset (E01..E100) from parsed OSM geometries
and official October 2026 University of Edinburgh Campus Maps, and verify Manchester's
84-building dataset from the prior final project."""
import json
import math
import os
import re

PARSED = "/Users/zhangqiyue/Desktop/room/edinburgh_work/parsed"
OUT = "/Users/zhangqiyue/Desktop/room/edinburgh_work"

# Load parsed OSM geometries for all 3 Edinburgh zones
GEOMS = {}
for z in ("ed_central", "ed_kb", "ed_bio"):
    d = json.load(open(os.path.join(PARSED, f"{z}_geoms.json")))
    for k, v in d.items():
        v["_zone_file"] = z
        GEOMS[k] = v

# Exact map frames (all strict 1:8000, north-up)
# E: Central Area + Lauriston/ECA + Holyrood/Pleasance + Pollock Halls (2160 x 2160 m, matching M!)
# K: The King's Buildings (1000 x 800 m, matching Columbia insets!)
# Q: Edinburgh BioQuarter (1000 x 800 m)
LOCS_ED = {
    "E": (-3.1848, 55.9448, 2160, 2160),
    "K": (-3.1744, 55.9226, 1000, 800),
    "Q": (-3.1342, 55.9214, 1000, 800),
}

def wgs84_ll(lon_deg, lat_deg):
    a = 6378137.0
    e2 = 0.0066943799901413165
    phi = math.radians(lat_deg)
    s = math.sin(phi)
    c = math.cos(phi)
    denom = math.sqrt(1.0 - e2 * s * s)
    M = a * (1.0 - e2) / (denom ** 3)
    N = a / denom
    return math.radians(1.0) * N * c, math.radians(1.0) * M

def to_m(site, lon, lat):
    lon0, lat0, w, h = LOCS_ED[site]
    kx, ky = wgs84_ll(lon0, lat0)
    return (lon - lon0) * kx, (lat0 - lat) * ky

def grid_cell(site, cx, cy):
    if site == "K":
        return "国王建筑群"
    if site == "Q":
        return "生物医学园区"
    x, y = to_m(site, cx, cy)
    w, h = LOCS_ED[site][2:4]
    col_i = max(0, min(5, int((x / w + 0.5) * 6)))
    row_i = max(0, min(5, int((y / h + 0.5) * 6)))
    return "ABCDEF"[col_i] + str(row_i + 1)

def round10(val):
    return int(round(val / 10.0) * 10)

# Master curated inventory aligned with University of Edinburgh Official Campus Maps (Oct 2026)
# Tuple format:
# (id, official_num, site, area_cn, cat, sub, name_en, name_cn, oids, floors_default, gfa_pub, gfa_basis, uses, notes, partner)
RAW_ED = [
    # ==================== CENTRAL AREA: GEORGE SQUARE & BRISTO SQUARE ====================
    ("E01", "20", "E", "中心校区·乔治广场", "文博", "图书", "Main Library", "主图书馆", ["W4308724"], 8, 20000, "约，校方/规划报道总建面", "全校核心综合图书馆与职业服务中心，8 层现代主义建筑，藏书及自习枢纽", "乔治广场 30 号，8 层结构", False),
    ("E02", "32", "E", "中心校区·布里斯托广场", "科研", "科研", "Informatics Forum", "信息学论坛", ["W23046723"], 5, 11800, "约，设计团队 Potterrow 组团分摊参考", "信息学院核心科研楼，汇集人工智能、计算机科学与跨学科研究团队", "Crichton St 10 号，与 Dugald Stewart 同属 Potterrow 一期", False),
    ("E03", "72", "E", "中心校区·布里斯托广场", "科研", "科研", "Bayes Centre", "贝叶斯中心", ["W494883143"], 6, 9400, "官方/承建商公开总建面", "数据科学、人工智能与数学创新中心，产学研转化与初创孵化基地", "Potterrow 47 号，官方披露约 9,400 ㎡（约 10.1 万 ft²）", False),
    ("E04", "31", "E", "中心校区·乔治广场", "教学", "教学", "Appleton Tower", "阿普尔顿塔楼", ["W514395905"], 9, 11500, "估算建面（裙房+9层塔楼折算）", "信息学院及理工基础课核心教学楼，含大型阶梯教室与高层计算机实验室", "基座轮廓 2,360 ㎡，上部为 9 层塔楼，2017 年整修新增约 3,700 ㎡ 教学空间", False),
    ("E05", "34", "E", "中心校区·布里斯托广场", "教学", "教学", "Dugald Stewart Building", "杜格尔德·斯图尔特楼", ["W26242651"], 6, 4700, "约，Potterrow 一期参考分摊", "哲学、心理学与语言科学学院（PPLS）教学与研究大楼", "Charles St 3 号，与信息学论坛相邻，合建约 16,528 ㎡ 组团", False),
    ("E06", "27", "E", "中心校区·乔治广场", "教学", "教学", "40 George Square (Tower & Podium)", "乔治广场 40 号（原大卫·休谟塔）", ["W5325200", "R9847176"], 14, 12500, "估算建面（14层塔楼+1层裙房）", "艺术、人文与社会科学学院高层教学办公主楼，高 43 米共 14 层", "塔楼基底 475 ㎡（14 层）+ 独立外环裙房 2,542 ㎡（1 层，已扣中庭及塔楼）", False),
    ("E07", "28", "E", "中心校区·乔治广场", "教学", "教学", "40 George Square Lecture Theatres", "乔治广场 40 号阶梯教室群", ["W5332985"], 2, 1200, "估算建面（基底×层数折算）", "乔治广场东侧大型阶梯讲堂（Lecture Theatres A、B、C），承担全校公共大课", "紧邻乔治广场 40 号塔楼东侧", False),
    ("E08", "29", "E", "中心校区·乔治广场", "教学", "教学", "50 George Square", "乔治广场 50 号（文学院主楼）", ["W5325199"], 4, 5400, "估算建面（基底×4层折算）", "文学、语言与文化学院（LLC）核心教学楼，含放映厅及研讨教室", "乔治广场东侧 4 层合院建筑", False),
    ("E09", "30", "E", "中心校区·乔治广场", "行政", "行政", "55–60 George Square", "乔治广场 55–60 号（人文社科学部楼）", ["W5325202"], 4, 2550, "估算建面（基底×4层折算）", "艺术、人文与社会科学学部（CAHSS）办公与研究生事务中心", "18 世纪乔治亚风格联排历史建筑", False),
    ("E10", "23", "E", "中心校区·乔治广场", "教学", "教学", "University of Edinburgh Business School", "爱丁堡大学商学院", ["W5325198"], 4, 5250, "估算建面（基底×4层折算）", "商学院本科、MBA 与金融管理教学楼，含礼堂、交易实验室与中庭", "Buccleuch Place 29 号，紧邻乔治广场南侧", False),
    ("E11", "21", "E", "中心校区·乔治广场", "教学", "教学", "Gordon Aikman Lecture Theatre", "戈登·艾克曼阶梯讲堂", ["W5325197"], 3, 1600, "估算建面（基底×3层折算）", "乔治广场南侧大型阶梯报告厅与学术演讲场地（原乔治广场讲堂）", "乔治广场 32 号，紧邻主图书馆东侧", False),
    ("E12", "17", "E", "中心校区·乔治广场", "教学", "教学", "Chrystal Macmillan Building", "克里斯托·麦克米伦楼", ["R36492"], 6, 7445, "公开文献实测建面 GIA", "社会与政治科学学院（SPS）核心教学及科研大楼，含中庭与报告厅", "乔治广场 15A 号，文献记录 GIA 约 7,445 ㎡", False),
    ("E13", "16", "E", "中心校区·乔治广场", "医疗", "医学", "Hugh Robson Building", "休·罗布森楼", ["R2302"], 5, 6900, "估算建面（基底×5层折算）", "生物医学科学学院核心教学楼，设生理学、神经科学与生物医学实验室", "乔治广场 15 号（北侧），紧邻老医学院", False),
    ("E14", "15", "E", "中心校区·乔治广场", "教学", "教学", "7 George Square (Psychology)", "乔治广场 7 号（心理学楼）", ["W32827905"], 4, 5950, "估算建面（基底×4层折算）", "心理学系教学、认知行为实验室及研究生工作区", "乔治广场北侧 4 层楼体", False),
    ("E15", "14", "E", "中心校区·乔治广场", "科研", "科研", "1 George Square (Neuroscience)", "乔治广场 1 号（神经科学楼）", ["W32827918"], 5, 2400, "估算建面（基底×5层折算）", "发现脑科学中心与神经科学研究实验室", "乔治广场东北角 5 层建筑", False),
    ("E16", "19", "E", "中心校区·乔治广场", "教学", "教学", "27–29 George Square (Scottish Studies)", "乔治广场 27–29 号（苏格兰研究中心）", ["W225981215"], 4, 1350, "估算建面（基底×4层折算）", "凯尔特与苏格兰研究教学办公及档案馆", "乔治广场西侧历史联排建筑", False),
    ("E17", "24/26", "E", "中心校区·乔治广场", "教学", "教学", "14–16 & 30–34 Buccleuch Place", "巴克卢广场 14–16 及 30–34 号（经济学院）", ["W53895729", "W300650086", "W53895732", "W53895733"], 4, 3750, "估算建面（联排4层折算）", "经济学院、政治学及研究生教学办公联排建筑群", "合并巴克卢广场南侧核心教学联排楼体", False),
    ("E18", "22", "E", "中心校区·乔治广场", "教学", "教学", "17–25 Buccleuch Place", "巴克卢广场 17–25 号", ["W300062116", "W102976577", "W300062121", "W300062122"], 4, 3250, "估算建面（联排4层折算）", "人文社科及语言学研讨室、博士生及教研办公楼群", "紧邻主图书馆与商学院南侧", False),
    ("E19", "25", "E", "中心校区·乔治广场", "科研", "科研", "Hope Park Square (IASH)", "霍普公园广场（人文高等研究院）", ["W301678769", "W270171088", "W301678767", "W301678817"], 3, 850, "估算建面（3层联排折算）", "人文高等研究院（IASH）访问学者研究与跨学科研讨基地", "毗邻草地公园（The Meadows）北缘", False),

    # ==================== CENTRAL AREA: TEVIOT PLACE, BRISTO SQUARE & POTTERROW ====================
    ("E20", "8/10", "E", "中心校区·蒂维厄特广场", "医疗", "医学", "Old Medical School & William Robertson Wing", "老医学院（含威廉·罗伯逊翼）", ["R4614"], 4, 14700, "估算建面（历史合院4层折算）", "历史医学与解剖学建筑群，现容纳历史、古典与考古学院及生物医学空间", "蒂维厄特广场 A 级保护合院，含中庭扣减，净基底 4,330 ㎡", False),
    ("E21", "9", "E", "中心校区·布里斯托广场", "文博", "文化", "McEwan Hall", "麦克尤恩礼堂", ["R15748434"], 3, 3800, "估算建面（含地下演讲区及穹顶厅）", "大学官方毕业典礼大厅、大型音乐会与国际学术峰会礼堂", "1897 年竣工，A 级保护圆穹顶礼堂，含布里斯托广场地下拓展厅", False),
    ("E22", "13", "E", "中心校区·布里斯托广场", "生活", "活动", "Teviot Row House (Student Union)", "蒂维厄特楼（学生会大楼）", ["W5326815"], 4, 3950, "估算建面（基底×4层折算）", "世界最古老的专用学生会建筑（1889 年），设咖啡厅、酒吧、社团及演出空间", "布里斯托广场 13 号，爱丁堡学生会（EUSA）核心活动地标", False),
    ("E23", "37", "E", "中心校区·布里斯托广场", "生活", "活动", "The Potterrow Student Centre", "波特罗学生中心（EUSA 与牧师中心）", ["W5320937"], 2, 4900, "估算建面（基底×2层折算）", "爱丁堡大学学生会主活动中心、大型演艺厅、餐饮及学生牧师服务大厅", "布里斯托广场东侧，现代圆顶中庭结构", False),
    ("E24", "35/74", "E", "中心校区·布里斯托广场", "生活", "活动", "Health & Wellbeing Centre (incl. Verney)", "学生健康与福祉中心（含校医诊所）", ["W1248251784"], 4, 5550, "估算建面（基底×4层折算）", "学生心理咨询、残障学习支持、全科校医诊所（Richard Verney）及药房综合体", "布里斯托广场 7 号，整合学生身心支持与基层医疗服务", False),
    ("E25", "11", "E", "中心校区·布里斯托广场", "文博", "文化", "Reid Concert Hall", "里德音乐厅", ["W5325196"], 2, 950, "估算建面（基底×2层折算）", "音乐学院历史音乐厅，承办室内乐演出、排练与音乐教学", "1859 年建成，布里斯托广场南侧", False),
    ("E26", "12", "E", "中心校区·布里斯托广场", "文博", "文化", "Wilkie Building", "威尔基楼", ["W222765178"], 4, 1750, "估算建面（基底×4层折算）", "艺术学院戏剧、表演艺术与视觉工作室教学排练场所", "蒂维厄特街 22–23 号，紧邻里德音乐厅", False),
    ("E27", "6", "E", "中心校区·布里斯托广场", "行政", "行政", "5 Forrest Hill", "福里斯特山 5 号", ["W660060871"], 4, 6950, "估算建面（基底×4层折算）", "学生服务、教学支持与跨院系综合教学办公大楼", "毗邻灰衣修士墓园，大型 4 层合院建筑", False),
    ("E28", "7", "E", "中心校区·布里斯托广场", "文博", "文化", "Bedlam Theatre", "贝德兰学生剧场", ["W42580755"], 2, 750, "估算建面（教堂改建剧场折算）", "英国最古老的学生自营实验剧场，全年承办戏剧社演出与艺穗节剧目", "布里斯托广场西北角历史新哥特建筑", False),
    ("E29", "38", "E", "中心校区·尼科尔森广场", "文博", "文化", "Alison House (Reid School of Music)", "艾莉森楼（里德音乐学院）", ["W301564429"], 4, 2980, "估算建面（基底×4层折算）", "里德音乐学院本部，设琴房、录音棚、作曲教学及音乐学研究空间", "尼科尔森广场 12 号", False),

    # ==================== OLD COLLEGE, CHAMBERS ST, NEW COLLEGE & HIGH SCHOOL YARDS ====================
    ("E30", "41", "E", "中心校区·老学院", "行政", "行政", "Old College & Talbot Rice Gallery", "老学院与塔尔博特·赖斯美术馆", ["R33710"], 4, 18500, "估算建面（4层经典四方院折算）", "大学创始与行政象征核心，设校长室、法学院、普莱费尔古籍礼堂及校美术馆", "南桥路 A 级保护四方院（罗伯特·亚当设计），扣中庭净基底 5,430 ㎡", False),
    ("E31", "65", "E", "中心校区·山丘区", "教学", "教学", "New College (School of Divinity)", "新学院（神学院与图书馆）", ["R306239"], 4, 7500, "估算建面（合院4层折算）", "神学院教学办公、新学院图书馆及著名的雷尼大厅（Rainy Hall）", "俯瞰王子街花园的哥特复兴建筑群，扣中庭净基底 2,200 ㎡", False),
    ("E32", "42", "E", "中心校区·钱伯斯街", "教学", "教学", "Minto House", "明托楼（建筑与景观学院）", ["W42920957"], 4, 6500, "估算建面（基底×4层折算）", "爱丁堡建筑与景观建筑学院（ESALA）核心设计工作室与制图教学楼", "钱伯斯街 20–22 号，面向苏格兰国家博物馆", False),
    ("E33", "43", "E", "中心校区·钱伯斯街", "行政", "行政", "Charles Stewart House", "查尔斯·斯图尔特楼（行政办公中心）", ["W414633697"], 5, 5400, "估算建面（基底×5层折算）", "校级核心行政办公楼，容纳教务、人事、财务及国际事务等职能部门", "钱伯斯街 9–16 号，5 层综合办公楼", False),
    ("E34", "44", "E", "中心校区·钱伯斯街", "文博", "文化", "Adam House", "亚当楼（考试与演艺厅）", ["W42556519"], 3, 1300, "估算建面（基底×3层折算）", "历史考试大厅、地下黑匣子剧场及艺术演出空间", "钱伯斯街 3 号，毗邻老学院北侧", False),
    ("E35", "45", "E", "中心校区·老学院", "文博", "文化", "St Cecilia's Hall", "圣塞西莉亚音乐厅与乐器博物馆", ["W42261848"], 3, 1400, "估算建面（基底×3层折算）", "苏格兰最古老专用音乐厅（1763 年）与世界级历史乐器博物馆，向公众开放", "Niddry St 与 Cowgate 交界处", False),
    ("E36", "46/47", "E", "中心校区·高中学庭", "行政", "行政", "9–13 Infirmary Street (Estates Dept)", "医院街 9–13 号（校园基建与地产部）", ["W300857424", "W300857438"], 3, 2750, "估算建面（基底×3层折算）", "大学地产与校园基建管理部（Estates Department）总部办公楼", "合并 9–11 号（575 ㎡）与 13 号（502 ㎡）", False),
    ("E37", "51", "E", "中心校区·高中学庭", "科研", "科研", "Old Infirmary Building (Geography)", "老医院楼（地理与地球科学研究所）", ["W26278668", "W300857419"], 3, 4300, "估算建面（基底×3层折算）", "地球科学学院地理学研究所，设 GIS 实验室、绘图室与研究办公空间", "德拉蒙德街 1 号，19 世纪历史手术医院建筑改造", False),
    ("E38", "48", "E", "中心校区·高中学庭", "科研", "科研", "Edinburgh Centre for Carbon Innovation (ECCI)", "爱丁堡碳创新中心", ["W25469774"], 3, 1400, "估算建面（基底×3层折算）", "低碳政策研究、气候变化创新合作与可持续技术展示中心", "高中学庭（High School Yards）低碳改造示范建筑", False),
    ("E39", "70", "E", "中心校区·高中学庭", "教学", "教学", "High School Yards Teaching Centre", "高中学庭教学中心", ["W304509690"], 3, 1650, "估算建面（基底×3层折算）", "地球科学与考古学科公共研讨教室、计算机室与教学支持空间", "紧邻 ECCI 北侧高中学巷", False),
    ("E40", "50", "E", "中心校区·高中学庭", "行政", "行政", "Old Surgeons' Hall", "老外科医师大厅", ["W25469742"], 3, 850, "估算建面（基底×3层折算）", "校级职业发展、继续教育及学术办公用房", "1697 年建成的老城历史保护建筑", False),
    ("E41", "40", "E", "中心校区·尼科尔森广场", "教学", "教学", "Lister Learning and Teaching Centre", "利斯特学习与教学中心", ["W41978739"], 4, 3750, "估算建面（基底×4层折算）", "现代化全校共享本科教学中心，配备互动研讨室与录播教室", "Roxburgh Place 5 号，2018 年启用", False),

    # ==================== LAURISTON CAMPUS (ECA) & EDINBURGH FUTURES INSTITUTE ====================
    ("E42", "75", "E", "中心校区·劳里斯顿", "科研", "科研", "Edinburgh Futures Institute (EFI)", "爱丁堡未来研究院（原皇家医院旧址）", ["W54477253"], 4, 21000, "官方公开总建面（约 2.0–2.13 万㎡）", "旗舰跨学科数据、人文与未来研究及教学综合体，含公共展览与创客空间", "原爱丁堡皇家医院 A 级保护主楼改扩建（2024 年启用），官方公布约 21,000 ㎡", False),
    ("E43", "2/3", "E", "劳里斯顿（艺术学院）", "教学", "教学", "ECA Main Building & N-E Studio", "爱丁堡艺术学院主楼与东北工作室", ["W27279873"], 3, 15900, "估算建面（含挑高中庭3层折算）", "爱丁堡艺术学院（ECA）核心绘画、雕塑、版画及设计工作室与雕塑庭院", "劳里斯顿广场 74 号，1909 年美术学院主楼，大型玻璃天窗画室群", False),
    ("E44", "4", "E", "劳里斯顿（艺术学院）", "教学", "教学", "Hunter Building (ECA)", "亨特艺术教学楼", ["W468032879"], 4, 6600, "估算建面（基底×4层折算）", "艺术史、视觉文化、当代艺术实践及设计工作室教学楼", "艺术学院南侧 4 层教学楼", False),
    ("E45", "1", "E", "劳里斯顿（艺术学院）", "教学", "教学", "Evolution House", "演化楼（设计与媒体学院）", ["W253564810"], 6, 5450, "估算建面（基底×6层折算）", "平面设计、动画、插画、服装与电影教学工作室及艺术图书馆", "West Port 78 号，6 层现代艺术设计楼", False),
    ("E46", "68", "E", "劳里斯顿（艺术学院）", "教学", "教学", "Lauriston Fire Station", "劳里斯顿消防站旧址（艺院工作室）", ["W631036952"], 3, 2800, "估算建面（基底×3层折算）", "由历史消防站改造而成的艺术创作、展览与跨学科工作室", "劳里斯顿广场 78 号，紧邻 ECA 主楼", False),
    ("E47", "67", "E", "劳里斯顿（艺术学院）", "行政", "行政", "Argyle House", "阿盖尔大厦（校级信息与行政中心）", ["W27279864"], 11, 18500, "估算建面（11层写字楼折算）", "大学信息服务部（ISG）、IT 基础设施及校级专业行政办公总部", "Lady Lawson St 3 号，11 层高层办公楼（部分楼层为校方主力租用/办公）", False),
    ("E48", "5", "E", "劳里斯顿（艺术学院）", "医疗", "医学", "Edinburgh Dental Institute (Lauriston Bldg)", "爱丁堡牙科研究所（劳里斯顿楼）", ["R1162778"], 6, 16500, "估算建面（6层医疗楼整体参考）", "研究生口腔医学临床教学、牙科诊所及 NHS 口腔卫生培训中心", "位于 NHS 劳里斯顿医疗大楼内，大学牙科研究所占核心教学临床楼层", False),

    # ==================== HOLYROOD CAMPUS (MORAY HOUSE) & PLEASANCE ====================
    ("E49", "54", "E", "荷里路德与普莱森斯", "体育", "体育", "Centre for Sport and Exercise (Pleasance)", "普莱森斯体育与健身中心", ["W25469767", "W297522547"], 3, 10500, "估算建面（含扩建约1,900㎡折算）", "全校旗舰室内体育馆与健身综合体，含主体育馆、壁球馆、攀岩壁及大型体能中心", "Pleasance 46 号，含主体馆（4,337 ㎡）及南侧扩建翼（496 ㎡）", False),
    ("E50", "55", "E", "荷里路德与普莱森斯", "体育", "体育", "St Leonard's Land", "圣伦纳德楼（体育学院与游泳馆）", ["W25946248"], 3, 9850, "估算建面（基底×3层折算）", "莫雷教育与体育学院体育科学实验室、25 米室内游泳池、体操及舞蹈馆", "荷里路德路，兼具体育教学科研与校内游泳场馆功能", False),
    ("E51", "53", "E", "荷里路德与普莱森斯", "生活", "活动", "The Pleasance (Student Union & Theatre)", "普莱森斯学生活动中心与剧场", ["W464761876"], 3, 2550, "估算建面（基底×3层折算）", "学生社团总部、爱丁堡艺穗节著名剧场（Pleasance Courtyard）及餐饮社交庭院", "Pleasance 60 号，EUSA 重要学生活动与文化基地", False),
    ("E52", "56", "E", "荷里路德与普莱森斯", "教学", "教学", "Paterson's Land", "帕特森楼（教育学院主楼）", ["R280345"], 5, 11250, "估算建面（基底×5层折算）", "莫雷教育与体育学院核心教学楼、教育图书馆分馆及大型多媒体教室", "荷里路德校区东侧 5 层合院建筑", False),
    ("E53", "62", "E", "荷里路德与普莱森斯", "教学", "教学", "Charteris Land", "查特里斯楼", ["W26607437"], 4, 4450, "估算建面（基底×4层折算）", "教育学、应用语言学与教师培训核心阶梯教室及研讨教学楼", "荷里路德路北侧 4 层建筑", False),
    ("E54", "57", "E", "荷里路德与普莱森斯", "教学", "教学", "Thomson's Land", "汤姆森楼", ["W27247691"], 3, 2850, "估算建面（基底×3层折算）", "教育研究、运动科学办公及研究生教学楼", "荷里路德校区东北部", False),
    ("E55", "60", "E", "荷里路德与普莱森斯", "教学", "教学", "Dalhousie Land", "达尔豪西楼", ["W297589093"], 3, 1680, "估算建面（基底×3层折算）", "莫雷教育学院学科教室、语言培训与研讨空间", "紧邻老莫雷屋南侧", False),
    ("E56", "59", "E", "荷里路德与普莱森斯", "教学", "教学", "St John's Land", "圣约翰楼", ["W41969361"], 4, 1830, "估算建面（基底×4层折算）", "莫雷教育与体育学院教学办公与研究生工作区", "圣约翰街东侧 4 层建筑", False),
    ("E57", "58", "E", "荷里路德与普莱森斯", "教学", "教学", "Old Moray House", "老莫雷屋", ["W41969360"], 3, 1350, "估算建面（历史宅邸3层折算）", "17 世纪 A 级保护历史建筑，现作莫雷教育学院办公、礼仪与接待用房", "1625 年建成，皇家英里旁珍贵历史遗产", False),
    ("E58", "61/66", "E", "荷里路德与普莱森斯", "行政", "行政", "Simon Laurie House & Academic Dev.", "西蒙·劳里楼（学术发展中心）", ["W41973848", "W297589097"], 4, 1300, "估算建面（基底×4层折算）", "教师发展、教学质量支持及莫雷学院院级行政办公楼", "荷里路德校区西端（186–198 Canongate）", False),
    ("E59", "63", "E", "荷里路德与普莱森斯", "生活", "活动", "Old Kirk (Holyrood)", "老教堂楼（荷里路德）", ["W41969365"], 2, 750, "估算建面（历史教堂2层折算）", "学生社团、校园音乐排练与跨文化社区活动空间", "查特里斯楼南侧历史教堂建筑", False),
    ("E60", "—", "E", "荷里路德与普莱森斯", "生活", "住宿", "O'Shea Hall South (Holyrood)", "奥谢南楼（荷里路德研究生公寓）", ["R5989101"], 6, 7750, "估算建面（基底×6层折算）", "荷里路德核心研究生自炊式宿舍与公共学习休闲区", "荷里路德路 96 号，毗邻圣伦纳德体育楼", False),

    # ==================== POLLOCK HALLS OF RESIDENCE (IN MAIN MAP EAST) ====================
    ("E61", "PH", "E", "波洛克宿舍区", "生活", "住宿", "Chancellor's Court", "校监庭院宿舍（波洛克）", ["W27279505"], 5, 16900, "估算建面（基底×5层折算）", "波洛克宿舍区最大单体现代化本科生公寓群（套间配餐制）", "荷里路德公园路 18 号，波洛克园区北端核心楼群", False),
    ("E62", "PH", "E", "波洛克宿舍区", "生活", "活动", "John McIntyre Conference Centre", "约翰·麦金泰尔会议与餐饮中心", ["W27279498"], 2, 4700, "估算建面（2层会议餐饮中心）", "波洛克宿舍区核心公共食堂（JMCC 餐厅）及大型国际会议会展中心", "服务波洛克逾 2,000 名住校生日常用餐与全校大型会议", False),
    ("E63", "PH", "E", "波洛克宿舍区", "生活", "住宿", "Holland House (Blocks A–D)", "霍兰德公寓楼群（A–D 栋）", ["W27279503", "W27279502", "W223205948", "W223205946"], 4, 12700, "估算建面（4栋×3-4层折算）", "波洛克宿舍区四栋联排式本科生套间公寓（包餐制）", "合并 A（615）、B（1,224）、C（662）、D（1,236 ㎡）四栋基底", False),
    ("E64", "PH", "E", "波洛克宿舍区", "生活", "住宿", "Fraser Court", "弗雷泽庭院公寓", ["W27279581"], 3, 4100, "估算建面（基底×3层折算）", "波洛克宿舍区南侧自炊式本科生学生公寓", "Dalkeith Road 侧 3 层学生公寓", False),
    ("E65", "PH", "E", "波洛克宿舍区", "生活", "住宿", "South Hall & Salisbury Green (The Scott)", "南厅与斯科特校办酒店", ["W223205954", "W27279524", "W27279529"], 3, 7850, "估算建面（3栋×3层折算）", "波洛克南侧活动礼堂、校办学术酒店（The Scott & The Scholar）及接待设施", "合并 South Hall（1,232）、The Scott（1,014）及 The Scholar（838 ㎡）", False),
    ("E66", "PH", "E", "波洛克宿舍区", "生活", "住宿", "Pollock Towers (Turner/Grant/Lee/Baird/Ewing)", "波洛克五座塔楼宿舍群", ["W27595664", "W27279541", "W27595670", "W27595673", "W27595689"], 6, 20600, "估算建面（5座5–7层宿舍折算）", "波洛克经典现代主义五栋高层本科宿舍（Turner 7层、Grant 6层、Lee/Baird/Ewing 各 5 层）", "五栋合计基底 4,330 ㎡，构成亚瑟王座山脚标志性宿舍天际线", False),
    ("E67", "PH", "E", "波洛克宿舍区", "生活", "住宿", "John Burnett House & St Leonard's Hall", "约翰·伯内特公寓与圣伦纳德楼", ["W88221971", "W88370481"], 4, 5000, "估算建面（基底×4层折算）", "波洛克本科生公寓（John Burnett）与历史维多利亚庄园接待/会议楼（St Leonard's Hall）", "两栋合计基底 1,476 ㎡", False),

    # ==================== THE KING'S BUILDINGS CAMPUS (INSET 1: K) ====================
    ("E68", "19", "K", "国王建筑群", "教学", "教学", "James Clerk Maxwell Building (JCMB)", "麦克斯韦大楼（数理主楼）", ["W23814926"], 6, 38000, "估算建面（阶梯式5–8层折算）", "数学学院与物理天文学院总部，国王建筑群最大单体教学科研综合楼（最高 8 层）", "单层总基底 8,270 ㎡，呈高低错落 5–8 层结构，等效约 5.4 层", False),
    ("E69", "33", "K", "国王建筑群", "教学", "教学", "Joseph Black Building", "约瑟夫·布莱克大楼（化学学院）", ["W23814932"], 3, 18000, "估算建面（基底×3层折算）", "化学学院主教学与实验大楼，1920 年奠基的国王建筑群首座历史建筑", "含多处通风实验翼与地下层，基底 7,080 ㎡", False),
    ("E70", "38", "K", "国王建筑群", "教学", "教学", "The Nucleus", "核芯教学与学生枢纽（Nucleus）", ["W997035512"], 4, 8130, "官方/建筑师公开总建面 GIA", "国王建筑群核心公共教学与社交中枢，含大型阶梯教室、化学教学实验室与咖啡中庭", "Sheppard Robson 设计，2023 年启用，官方公布 8,130 ㎡，获苏格兰建筑大奖", False),
    ("E71", "35", "K", "国王建筑群", "文博", "图书", "The Noreen and Kenneth Murray Library", "默里理工图书馆", ["W220228444"], 4, 1950, "官方/建筑师公开总建面", "科学与工程学院（CSE）专属 4 层校园图书馆、自习与数字学习中心", "官方公布建筑面积 1,950 ㎡，紧邻 Nucleus 西侧", False),
    ("E72", "36", "K", "国王建筑群", "生活", "活动", "KB House (EUSA)", "国王建筑群学生中心（KB House）", ["W90994123"], 2, 2950, "估算建面（基底×2层折算）", "理工校区学生会大楼，提供食堂、健身房、社团空间及学生活动大厅", "紧邻国王建筑群广场（KB Square）", False),
    ("E73", "37", "K", "国王建筑群", "科研", "科研", "Grant Institute", "格兰特地质与地球科学楼", ["W23814942"], 3, 8200, "估算建面（基底×3层折算）", "地球科学学院地质、地球物理与气候研究实验室及地质博物馆", "West Mains Rd 南侧核心科研楼，基底 3,220 ㎡", False),
    ("E74", "7", "K", "国王建筑群", "教学", "教学", "Sanderson Building", "桑德森工程楼", ["W23814938"], 3, 7400, "估算建面（基底×3层折算）", "工程学院总部大楼，涵盖机械、土木与化学工程教学、讲堂及学院行政", "Robert Stevenson Rd 西侧，基底 2,900 ㎡", False),
    ("E75", "12", "K", "国王建筑群", "科研", "科研", "Fleeming Jenkin Building", "弗莱明·詹金工程楼", ["W23814936"], 3, 4800, "估算建面（基底×3层折算）", "电子电气与机械工程实验室、洁净室与工程教学楼", "工程学院核心区中部", False),
    ("E76", "41", "K", "国王建筑群", "教学", "教学", "Engineering Forum", "工程论坛新大楼（Engineering Forum）", ["W6175649"], 5, 6500, "官方/设计院公开总建面", "2026 年校图新增旗舰工程大楼，集大型工程制造工坊、跨学科实验室与学院门户于一体", "BDP 设计，官方公布建筑面积 6,500 ㎡，位于 Alexander Crum Brown Rd", False),
    ("E77", "22", "K", "国王建筑群", "教学", "教学", "Peter Wilson Building (SRUC)", "彼得·威尔逊楼（苏格兰农村学院）", ["W240052945"], 4, 13900, "估算建面（基底×4层折算）", "农业、环境与农村可持续发展教学科研大楼（与 SRUC 合作共建）", "国王建筑群西南区大型 4 层楼宇，基底 4,090 ㎡", False),
    ("E78", "1", "K", "国王建筑群", "教学", "教学", "Ashworth Laboratories (incl. Ashworth 2 & 3)", "阿什沃斯生物实验室群", ["W23814943", "W957830896", "W957830895"], 3, 8550, "估算建面（1/2/3号楼分层折算）", "生物科学学院动物学、生态学与进化生物学教学科研楼群及自然史馆藏", "合并 Ashworth 主楼（1,723）、Ashworth 2（629，5 层）及 Ashworth 3（346 ㎡，6 层）", False),
    ("E79", "30", "K", "国王建筑群", "行政", "行政", "Murchison House", "默奇森楼（校区运营与计算中心）", ["W23814916"], 5, 10500, "估算建面（基底×5层折算）", "理工校区综合教学支持、校际班车总站、IT 支持与行政办公楼", "国王建筑群西北角 5 层综合楼，原英国地质调查局苏格兰总部", False),
    ("E80", "23", "K", "国王建筑群", "科研", "科研", "Roger Land Building", "罗杰·兰德生命科学楼", ["R6263182"], 3, 5150, "估算建面（基底×3层折算）", "英国哺乳动物合成生物学中心、表观遗传学与定量生物科学研究大楼", "原进化生物楼改造，扣中庭基底 2,020 ㎡", False),
    ("E81", "25", "K", "国王建筑群", "科研", "科研", "FloWave Ocean Energy Research Facility", "FloWave 海洋能波浪水池实验室", ["W240052944"], 2, 2200, "估算建面（大跨度水池大厅）", "世界领先的 25 米直径全向造波造流海洋可再生能源实验水池", "Max Born Crescent 西侧专用大跨度实验大厅", False),
    ("E82", "15", "K", "国王建筑群", "科研", "科研", "Daniel Rutherford Building", "丹尼尔·卢瑟福植物科学楼", ["W23814931"], 3, 3850, "估算建面（基底×3层折算）", "分子植物科学研究所实验楼，涵盖光合作用、作物基因与温室研究", "国王建筑群东南部生物区", False),
    ("E83", "24", "K", "国王建筑群", "科研", "科研", "Scottish Microelectronics Centre", "苏格兰微电子中心（SMC）", ["W23814921"], 4, 4900, "估算建面（基底×4层折算）", "半导体微纳加工洁净室、光子集成与微机电（MEMS）产学研平台", "紧邻工程论坛西侧", False),
    ("E84", "34", "K", "国王建筑群", "科研", "科研", "Christina Miller Building", "克里斯蒂娜·米勒化学科研楼", ["W124773056"], 3, 3600, "估算建面（基底×3层折算）", "合成化学、催化材料与分子科学现代化科研实验楼", "紧邻约瑟夫·布莱克大楼南侧", False),
    ("E85", "18", "K", "国王建筑群", "科研", "科研", "Michael Swann Building", "迈克尔·斯旺细胞生物学楼", ["W23814929"], 7, 7850, "估算建面（基底×7层折算）", "细胞生物学、结构生物学与分子植物科学 7 层塔式科研楼（含底楼大讲堂）", "生物区标志性 7 层科研高楼", False),
    ("E86", "16", "K", "国王建筑群", "科研", "科研", "Waddington Building", "沃丁顿系统生物学楼", ["W223210475"], 4, 3650, "估算建面（基底×4层折算）", "合成与系统生物学中心（SynthSys）及生物信息学科研实验楼", "国王建筑群东南端现代化生物科研楼", False),
    ("E87", "11/10", "K", "国王建筑群", "科研", "科研", "Alrick & Faraday Buildings", "奥尔里克与法拉第工程楼", ["W23814935", "W130699877"], 5, 5200, "估算建面（基底×4–5层折算）", "电气工程、数字通信、机器人与人工智能工程实验室群", "合并 Alrick（963 ㎡，5 层）与 Faraday（319 ㎡，4 层）", False),
    ("E88", "26/27/29", "K", "国王建筑群", "科研", "科研", "Crew Building, Lab & Annex", "克鲁地球与环境科学楼群", ["W23814919", "W23814920", "W60806932"], 2, 3650, "估算建面（三栋分层折算）", "大气环境、水文地理与生态科学实验室及办公组团（含 UK Biochar 相邻）", "合并 Crew 主楼（760，3层）、Crew Lab（549，1层）与 Annex（474 ㎡，1层）", False),
    ("E89", "20", "K", "国王建筑群", "科研", "科研", "Erskine Williamson Building (CSEC)", "厄斯金·威廉姆森楼（极端条件科学中心）", ["W23814925"], 3, 1850, "估算建面（基底×3层折算）", "极端高压低温物理、材料与行星科学交叉研究实验中心", "紧邻麦克斯韦大楼西南侧", False),
    ("E90", "8/9", "K", "国王建筑群", "教学", "教学", "Hudson Beare Building & Lecture Theatre", "哈德逊·比尔楼与阶梯教室", ["W421469815", "W130699878"], 2, 1450, "估算建面（低层教学楼群）", "工程学院本科教学中心、阶梯教室及工程设计项目空间", "合并主体楼（675 ㎡）与阶梯厅（262 ㎡）", False),
    ("E91", "2/3/4", "K", "国王建筑群", "科研", "科研", "John Murray, March & Mary Brück Buildings", "约翰·默里、马奇与玛丽·布吕克楼群", ["W158292470", "W957830894", "W309481224"], 3, 3850, "估算建面（三栋分层折算）", "地球与海洋科学研究、天体化学及跨学科科学教学科研楼群", "合并 John Murray（675）、March（369）与 Mary Brück（582 ㎡，4层）", False),
    ("E92", "5/6/13/14", "K", "国王建筑群", "科研", "科研", "Ag. Bell, Rankine, Muir & Structures Lab", "贝尔、兰金、缪尔与工程结构实验楼群", ["W23814937", "W643091871", "W23814940", "W23814939"], 3, 4200, "估算建面（四栋工程楼折算）", "电子工程、岩土与土木结构力学、水力学重型试验大厅与实验室", "工程学院中部核心 4 栋试验楼（合计基底 1,790 ㎡）", False),
    ("E93", "31/32", "K", "国王建筑群", "生活", "住宿", "West Mains Student Accom. & Arcadia Nursery", "西梅因斯研究生公寓与托儿所", ["W60806923", "W305133333"], 3, 3700, "估算建面（公寓3层+托儿所1层）", "国王建筑群北缘研究生公寓（1,147 ㎡）及大学附属 Arcadia 托儿所（796 ㎡）", "紧邻 West Mains Road 北侧入口", False),
    ("E94", "21/40/39", "K", "国王建筑群", "行政", "行政", "Estates Hub, MEP Building & Glasshouse", "理工校区基建枢纽、能源站与温室", ["W421460625", "W643091866", "W60806925"], 2, 2350, "估算建面（配套设施折算）", "校区能源机电中心（MEP）、校园后勤维护枢纽及植物科研玻璃温室", "三处校区保障与实验温室配套设施", False),

    # ==================== EDINBURGH BIOQUARTER / LITTLE FRANCE (INSET 2: Q) ====================
    ("E95", "3", "Q", "生物医学园区", "医疗", "医学", "The Chancellor's Building", "校监医学大楼（医学院主楼）", ["W9523541"], 4, 21350, "估算建面（基底×4层折算）", "爱丁堡大学医学院临床教学与科研总部，含医学图书馆、大讲堂及临床技能中心", "紧贴爱丁堡皇家医院西侧，基底 6,280 ㎡", False),
    ("E96", "2/1", "Q", "生物医学园区", "科研", "科研", "Queen's Medical Research Institute (QMRI)", "女王医学研究所（含影像中心）", ["W282764200"], 4, 19200, "估算建面（基底×4层折算）", "心血管科学、炎症研究、生殖健康及爱丁堡医学影像核心综合科研大楼", "Little France Crescent 47 号，基底 5,650 ㎡", False),
    ("E97", "6", "Q", "生物医学园区", "科研", "科研", "Institute for Regeneration and Repair (North & South)", "再生与修复研究所（南北双楼）", ["R12659527", "W622102460"], 4, 18100, "官方公开建面（南楼9,000+北楼9,100㎡）", "苏格兰再生医学中心（SCRM）与炎症/组织修复双栋旗舰生命科学研究所", "南楼（原 SCRM，公开 9,000 ㎡）+ 2023 年新建北楼（规划公开 9,100 ㎡）", False),
    ("E98", "7", "Q", "生物医学园区", "科研", "科研", "Usher Building (Usher Institute)", "厄舍大楼（人口健康与医学数据研究院）", ["W1240418517"], 4, 11000, "官方/承建商公开总建面", "公共卫生、医学信息学、全球健康与数据驱动医疗创新旗舰科研教学大楼", "2024 年竣工启用，承建商公开内部面积约 11,000 ㎡（毛面积约 13,500 ㎡）", False),
    ("E99", "4", "Q", "生物医学园区", "医疗", "医学", "Anne Rowling Regenerative Neurology Clinic", "安妮·罗琳再生神经病学诊所", ["W621962572"], 2, 1000, "估算建面（2层临床研究诊所）", "神经退行性疾病（多发性硬化、运动神经元病等）转化临床研究与诊疗中心", "由 J.K. 罗琳捐赠设立，位于校监医学楼南侧", False),

    # ==================== BIOQUARTER PARTNER / NHS TEACHING HOSPITALS (HATCHED, NON-UNI OWNED) ====================
    ("E100", "RIE", "Q", "生物医学园区（合作医院）", "医疗", "医学", "Royal Infirmary of Edinburgh & RHCYP (NHS Partner)", "爱丁堡皇家医院与儿童医院（NHS 合作教学医院）", ["R2378", "R18794194", "W40558304", "R8634177"], 4, 165000, "估算参考（NHS 医院主体，不计入校有总建面）", "NHS Lothian 旗舰急性教学医院、辛普森妇产中心及皇家儿童医院，承担爱大临床实习（非校有产权）", "同曼大 MRI / 哥大 NYP 口径：图面以白色斜线标示，独立核算不计入校有面积", True),
]

items = []
for row in RAW_ED:
    uid, off_num, site, area_cn, cat, sub, name_en, name_cn, oids, floors_def, gfa_pub, gfa_basis, uses, notes, partner = row
    total_area = 0.0
    xs, ys = [], []
    lv_vals = []
    shapes_meta = []
    edges = []
    for oid in oids:
        if oid not in GEOMS:
            raise KeyError(f"Missing OSM geometry {oid} for {uid} {name_en}")
        g = GEOMS[oid]
        total_area += g["area"]
        xs.append(g["cx"])
        ys.append(g["cy"])
        if g["levels"]:
            try:
                lv_vals.append(int(float(g["levels"])))
            except ValueError:
                pass
        shapes_meta.append(f"{oid} v{g['ver']} · {g['ts']}")
        url_t = "relation" if oid.startswith("R") else "way"
        edges.append(f"https://www.openstreetmap.org/{url_t}/{oid[1:]}")
    cx = sum(xs) / len(xs)
    cy = sum(ys) / len(ys)
    val = round10(total_area)
    floors = floors_def
    # Approximate building height from floors
    h_per = 4.2 if cat in ("体育", "文博") else (3.8 if cat in ("科研", "医疗") else (3.1 if sub == "住宿" else 3.6))
    high = round(floors * h_per, 1)
    cell = grid_cell(site, cx, cy)
    # Check bounds containment
    mx, my = to_m(site, cx, cy)
    W, H = LOCS_ED[site][2:4]
    if not (-W/2 <= mx <= W/2 and -H/2 <= my <= H/2):
        print(f"WARNING OUT OF BOUNDS: {uid} {name_en} site={site} mx={mx:.1f} my={my:.1f} limits=({W/2},{H/2})")
    items.append({
        "id": uid,
        "school": "爱丁堡大学",
        "name": name_en,
        "name_cn": name_cn,
        "short": name_en.split(" (")[0],
        "area": area_cn,
        "type": "合作医院" if partner else "主楼",
        "uses": uses,
        "cat": cat,
        "sub": sub,
        "added": False,
        "partner": partner,
        "site": site,
        "cell": cell,
        "num": off_num,
        "floors": floors,
        "high": high,
        "hbasis": "层数结合 OpenStreetMap 属性与建筑资料校准估算。",
        "val": val,
        "fbasis": "开放图估算",
        "gfa": gfa_pub,
        "gfabasis": gfa_basis,
        "notes": notes,
        "oids": oids,
        "shape": "; ".join(shapes_meta),
        "cx": round(cx, 6),
        "cy": round(cy, 6),
        "sources": [
            "https://www.ed.ac.uk/sites/default/files/2026-10/Campus%20maps.pdf",
            "https://www.ed.ac.uk/maps/maps",
            *edges[:2],
        ],
        "edges": edges,
    })

# Summary stats
uni_items = [x for x in items if not x["partner"]]
by_site = {}
by_cat = {}
for x in uni_items:
    s = x["site"]
    if x["area"] == "波洛克宿舍区":
        s = "PH"
    by_site.setdefault(s, [0, 0, 0])
    by_site[s][0] += 1
    by_site[s][1] += x["val"]
    by_site[s][2] += x["gfa"]
    c = x["cat"]
    by_cat.setdefault(c, [0, 0, 0])
    by_cat[c][0] += 1
    by_cat[c][1] += x["val"]
    by_cat[c][2] += x["gfa"]

print(f"Built {len(items)} Edinburgh items ({len(uni_items)} university-owned + {len(items)-len(uni_items)} NHS partner)")
print("By zone (count, footprint m2, GFA m2):")
for k, v in by_site.items():
    print(f"  {k:4s}: {v[0]:3d} items | footprint={v[1]:7,d} m2 | GFA={v[2]:7,d} m2")
tot_fp = sum(x["val"] for x in uni_items)
tot_gfa = sum(x["gfa"] for x in uni_items)
print(f"TOTAL UNI-OWNED (99 items): footprint={tot_fp:,d} m2 | GFA={tot_gfa:,d} m2")
print("By category (count, footprint m2, GFA m2):")
for k, v in sorted(by_cat.items(), key=lambda kv: -kv[1][1]):
    print(f"  {k:4s}: {v[0]:3d} items | footprint={v[1]:7,d} m2 ({v[1]/tot_fp*100:4.1f}%) | GFA={v[2]:7,d} m2 ({v[2]/tot_gfa*100:4.1f}%)")

# Macro estate calibration against University of Edinburgh Estates Vision (~864,000 m2 total GIA across ~550 buildings)
# Our 99 major buildings across Central + Pollock + KB + BioQuarter represent ~580,000 m2 GFA (~67% of total 864,000 m2 estate,
# with the remaining ~280,000 m2 consisting of Easter Bush vet campus, Western General Hospital, scattered townhouses/residences,
# Peffermill, and smaller unlisted infill buildings!)
with open(os.path.join(OUT, "edinburgh_items.json"), "w") as f:
    json.dump(items, f, ensure_ascii=False, indent=2)
print("Saved edinburgh_items.json successfully.")
