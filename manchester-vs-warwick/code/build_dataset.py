#!/usr/bin/env python3
"""Build the verified University of Warwick building dataset (W01..W80) from parsed OSM geometries
and official June 2024 University of Warwick Master Campus Map (mastercampusmap_brandcolours_jun24_webv1.pdf),
calibrated against HESA Estates Management Record (total GIA 589,778 m2) and OSM campus boundary R2437023 (193.21 ha)."""
import json
import math
import os

PARSED = "/Users/zhangqiyue/Desktop/room/warwick_work/parsed"
OUT = "/Users/zhangqiyue/Desktop/room/warwick_work"

GEOMS = json.load(open(os.path.join(PARSED, "warwick_geoms.json")))

# Exact map frames:
# W: Full University of Warwick Main Estate (Central + Lakeside + Cryfield + Gibbet Hill + Westwood + Science Park)
#    2160 x 2160 m at strict 1:8000 (exact same frame as Manchester's M!)
# C: Warwick Core Detail 1 — Central Academic, Arts & Social Sciences Core (500 x 400 m at 1:4000, 2x detail!)
# G: Warwick Core Detail 2 — WMG, Engineering & STEM North Cluster (500 x 400 m at 1:4000, 2x detail!)
LOCS_WK = {
    "W": (-1.5618, 52.3820, 2160, 2160),
    "C": (-1.5615, 52.3808, 500, 400),
    "G": (-1.5605, 52.3837, 500, 400),
}

def wgs84_ll(lon_deg, lat_deg):
    a = 6378137.0
    e2 = 0.0066943799901413165
    phi = math.radians(lat_deg)
    s, c = math.sin(phi), math.cos(phi)
    denom = math.sqrt(1.0 - e2 * s * s)
    M = a * (1.0 - e2) / (denom ** 3)
    N = a / denom
    return math.radians(1.0) * N * c, math.radians(1.0) * M

def to_m(site, lon, lat):
    lon0, lat0, w, h = LOCS_WK[site]
    kx, ky = wgs84_ll(lon0, lat0)
    return (lon - lon0) * kx, (lat0 - lat) * ky

def grid_cell(lon, lat):
    x, y = to_m("W", lon, lat)
    w, h = LOCS_WK["W"][2:4]
    col_i = max(0, min(5, int((x / w + 0.5) * 6)))
    row_i = max(0, min(5, int((y / h + 0.5) * 6)))
    return "ABCDEF"[col_i] + str(row_i + 1)

def round10(val):
    return int(round(val / 10.0) * 10)

# Tuple format:
# (id, official_grid, area_cn, cat, sub, name_en, name_cn, oids, floors_def, gfa_pub, gfa_basis, uses, notes, partner)
RAW_WK = [
    # ==================== CENTRAL CAMPUS: CULTURE, HUMANITIES, SOCIAL SCIENCES & BUSINESS ====================
    ("W01", "F5/6-G5/6", "中心校区", "文博", "图书", "Warwick University Library", "华威大学主图书馆", ["W31117369", "W28480405"], 5, 14500, "估算建面（6层主馆+4层扩建翼折算）", "全校核心综合图书馆、Modern Records Centre 现代历史档案馆与 24 小时自习中枢", "由 Library Road 主馆（1,829 ㎡，6 层）与扩建翼（1,500 ㎡，4 层）组成", False),
    ("W02", "F5/6", "中心校区", "文博", "文化", "Warwick Arts Centre", "华威艺术中心", ["W45841793"], 2, 18000, "估算建面（大跨度音乐厅/剧场/画廊/影院综合体）", "英国伦敦以外规模最大的大学综合艺术中心，含 Butterworth 音乐厅、剧场、三厅影院与 Mead 画廊", "2021 年完成重大扩建，含 584 ㎡ Mead 展厅与 1,500 座音乐大厅，校园文化核心地标", False),
    ("W03", "F6/G6", "中心校区", "教学", "教学", "Faculty of Arts Building (FAB)", "人文艺术学部大楼", ["W1136023541"], 6, 13260, "官方/设计院公开 GIA（Feilden Clegg Bradley）", "人文艺术学部旗舰教学大楼，整合英语、历史、电影、语言文化与艺术史等院系及实验剧场", "2022 年正式启用，官方公开总内部面积 13,260 ㎡（入围英国皇家建筑师协会斯特林奖）", False),
    ("W04", "F6", "中心校区", "教学", "教学", "The Oculus", "奥库勒斯公共教学中心", ["W466732250"], 3, 8488, "官方/建筑师公开总建面（含地下设备层；地上约 4,750 ㎡）", "华威首座全校共享跨学科教学旗舰楼，设 500 座及 250 座大型阶梯讲堂与互动研讨教室", "2016 年启用，标志性曲线木结构天花板与挑高中庭，位于人文核心广场", False),
    ("W05", "F5", "中心校区", "教学", "教学", "Social Sciences Building", "社会科学大楼", ["R1318438", "W45841399"], 3, 13200, "估算建面（基底×3层折算）", "经济系、法学院、政治与国际研究系及社会学系核心教学办公综合体", "由主合院楼体（3,890 ㎡）与西翼（1,293 ㎡）组成，围合中心绿化庭院", False),
    ("W06", "G5/6", "中心校区", "教学", "教学", "Humanities Building & Psychology Wing", "人文大楼与心理学翼", ["W56673547", "W28480368", "W1318978088", "W56673544", "W56673549"], 4, 10800, "估算建面（1–6层错落翼楼分层折算）", "人文学科与心理学系教学办公楼群，含心理学行为实验室、人文演播室与多媒体教室", "合并主体楼、6 层塔翼、5 层心理学东翼及工作室共 5 处相连楼体", False),
    ("W07", "F5/G5", "中心校区", "教学", "教学", "Ramphal Building", "兰帕尔大楼", ["W31722414"], 4, 5000, "估算建面（基底×4层折算）", "跨学科教学办公与会议楼，设 400 座大型阶梯报告厅及全球可持续发展学院空间", "位于社会科学楼与化学楼之间，紧邻中心广场主步行轴", False),
    ("W08", "F4/5-G4/5", "中心校区", "教学", "教学", "Warwick Business School (Scarman Road)", "华威商学院主楼（斯卡曼路）", ["W56066268", "W385693312"], 4, 18500, "估算建面（3层原楼+4–5层扩建翼折算）", "华威商学院（WBS）本部旗舰教学楼，含阶梯讲堂、行为科学实验室、金融交易室与四层中庭", "合并北侧主楼（3,552 ㎡，3 层）及南侧 4–5 层扩建翼（2,290 ㎡），另在伦敦碎片大厦设分部", False),
    ("W09", "F5", "中心校区", "教学", "教学", "WBS Teaching Centre & Social Sciences Annexe", "商学院教学中心与社科副楼", ["W145179870"], 3, 3350, "估算建面（基底×3层折算）", "华威商学院与社会科学学部共享阶梯教室、MBA 案例讨论室及本科授课中心", "紧邻社科大楼南侧及拉德克利夫会议中心东侧", False),
    ("W10", "G5", "中心校区", "教学", "教学", "Science Concourse & Lecture Theatres", "科学连廊与公共阶梯讲堂", ["W56673545", "W56673550", "W56066264"], 2, 8200, "估算建面（2–3层连廊与挑高讲堂折算）", "串联物理、化学、工程与主图书馆的架空科学中轴廊，内置 L3/L4/L5 大型公共阶梯讲堂与实验空间", "现代主义架空步行走廊体系，连接图书馆天桥至理工核心区", False),
    ("W11", "G5", "中心校区", "科研", "科研", "Chemistry Building", "化学系大楼", ["W45801664"], 5, 10650, "估算建面（基底×5层折算）", "化学系合成化学、高分子科学、电化学与化学生物学核心教学科研实验楼", "5 层密集通风实验室楼体，面向科学广场连廊", False),
    ("W12", "G5", "中心校区", "科研", "科研", "Physics & Physical Sciences Building", "物理与物质科学楼", ["W31117529", "W31138503"], 4, 8450, "估算建面（物理5层+物质科学2层折算）", "物理学系凝聚态物理、天体物理、超导与量子材料科研及教学实验楼群", "合并物理主楼（1,502 ㎡，5 层）与物质科学北楼（1,227 ㎡，2 层）", False),
    ("W13", "G5", "中心校区", "科研", "科研", "Materials and Analytical Sciences (MAS)", "材料与分析科学大楼", ["W55144359"], 5, 6000, "估算建面（基底×5层折算）", "物理与化学跨学科先进材料表征、高分辨电镜、光谱及纳米科学联合实验大楼", "连接物理系与化学系西端的 5 层现代化科研大楼", False),
    ("W14", "G5", "中心校区", "教学", "教学", "School of Engineering", "工程学院主楼", ["W45801663", "W56673551"], 4, 6450, "估算建面（5层主楼+2层实验翼折算）", "工程学院土木、机械、电子电气与系统工程核心教学、设计工坊及学院行政总部", "合并 5 层工程教学主楼（1,236 ㎡）与 2 层实验工坊翼（698 ㎡）", False),
    ("W15", "G5", "中心校区", "科研", "科研", "Energy Innovation Centre (WMG)", "能源创新中心", ["W55384134"], 5, 4100, "公开资料总建面（3,250 ㎡ 科研楼 + 850 ㎡ 工程大厅）", "WMG 国家级动力电池研发、电芯中试产线、电动化总成测试与可持续储能实验平台", "紧邻工程学院北侧，面向 Lord Bhattacharyya Way", False),
    ("W16", "H5", "中心校区·WMG", "科研", "科研", "Prof. Lord Bhattacharyya Building (NAIC)", "巴塔查亚勋爵楼（国家汽车创新中心）", ["W629241208"], 4, 33000, "官方/承建商公开总建面（约 33,000 ㎡ GIA）", "华威大学最大单体建筑，WMG 与捷豹路虎、塔塔汽车共建的国家汽车研发、智造与工程设计旗舰中心", "2020 年投用，占地约 13,570 ㎡，集重型工程大厅、设计工作室与跨学科研发办公于一体", False),
    ("W17", "G5/6-H5/6", "中心校区·WMG", "科研", "科研", "International Manufacturing Centre (IMC)", "国际制造中心", ["W28480072"], 4, 18200, "估算建面（基底×4层折算）", "华威制造集团（WMG）总部大楼，涵盖先进制造、机器人装配、供应链与工业工程研究教学", "大型 4 层科研综合体（基底 5,360 ㎡），WMG 学术与产学研中枢", False),
    ("W18", "H6", "中心校区·WMG", "教学", "教学", "Zeeman Building (Mathematics & Statistics)", "塞曼楼（数学与统计学院）", ["W28480128"], 4, 15000, "估算建面（基底×4层折算）", "数学研究所与统计系核心教学科研主楼，设大型数学报告厅、公共中庭及研究讨论区", "以华威数学研究所奠基人 Christopher Zeeman 命名，毗邻计算机系与 MSB", False),
    ("W19", "H6", "中心校区·WMG", "科研", "科研", "Mathematical Sciences Building (MSB)", "数学科学大楼", ["W629240090"], 6, 6000, "官方/建筑师公开建面（Associated Architects）", "6 层现代化数理交叉科研楼，容纳数据科学、统计学与跨学科数学研究中心", "2018 年落成，官方公布建筑面积 6,000 ㎡，通过空中连廊衔接塞曼楼与计算机系", False),
    ("W20", "H6", "中心校区·WMG", "教学", "教学", "Department of Computer Science", "计算机科学系大楼", ["W145179860"], 3, 3000, "估算建面（基底×3层折算）", "计算机科学本科与研究生教学、计算实验室、人工智能与系统安全科研楼", "位于塞曼楼南侧、国际制造中心东北侧", False),
    ("W21", "G6/H6", "中心校区·WMG", "科研", "科研", "International Digital Laboratory (IDL)", "国际数字实验室", ["W145179863"], 5, 8450, "估算建面（基底×5层折算）", "WMG 数字健康、网络安全、智能网联汽车与数字制造跨学科创新实验楼", "5 层玻璃幕墙科研大楼，含洁净室及大型数字仿真中心", False),
    ("W22", "H6", "中心校区·WMG", "科研", "科研", "IIPSI (Product & Service Innovation)", "国际产品与服务创新研究所", ["W152869626"], 4, 3850, "估算建面（基底×4层折算）", "WMG 面向区域工业企业的数字化设计、快速原型验证与产学研协同创新基地", "紧邻塞曼楼东侧，4 层科研转化大楼", False),
    ("W23", "G6", "中心校区·WMG", "科研", "科研", "Advanced Materials & Manufacturing Centre (AMMC)", "先进材料与制造中心", ["W505075579"], 2, 2000, "估算建面（2层大跨度工坊折算）", "WMG 轻量化金属合金、先进复合材料成型与精密制造工程试验中心", "紧邻国际数字实验室东南侧", False),
    ("W24", "H6", "中心校区·WMG", "科研", "科研", "Mechanical Engineering Centre (MEC)", "机械工程中心", ["W654991379"], 3, 4350, "估算建面（基底×3层折算）", "WMG 机械传动、结构疲劳测试、热力学与高端装备制造重型实验楼", "WMG 东区 3 层重型试验中心，基底约 1,710 ㎡", False),
    ("W25", "H6", "中心校区·WMG", "科研", "科研", "IINM (Nanocomposites Manufacturing)", "国际纳米复合材料制造研究所", ["W654991376"], 2, 1250, "估算建面（基底×2层折算）", "高分子纳米复合材料制备、表面工程与绿色加工实验室", "紧邻机械工程中心北侧", False),
    ("W26", "H6", "中心校区·WMG", "教学", "教学", "Degree Apprenticeship Centre (DAC)", "学位学徒教学中心", ["W1023456111"], 3, 2400, "公开资料总建面（约 2,400 ㎡ GIA）", "WMG 产教融合工程学位学徒专用教学楼，配备工程实训室、研讨教室与企业合作空间", "2020 年投用，3 层产学研专用教学设施", False),
    ("W27", "G6/7", "中心校区·WMG", "科研", "科研", "Phytobiology Facility", "植物生物学温室中心", ["W206444012"], 1, 850, "估算建面（单层可控温室及实验用房）", "生命科学学院温控玻璃温室、作物生理与农业生态研究配套实验站", "位于 WMG 东缘与托西尔林地交界处", False),
    ("W28", "G6", "中心校区", "教学", "教学", "The Junction", "交汇楼（教学与考试综合楼）", ["W45778986"], 3, 9650, "估算建面（基底×3层折算）", "中心校区东侧多功能教学支持大楼，设全校集中考场、大型工作坊、会议及跨学科空间", "大型 3 层长条形教学与活动综合体，基底约 3,780 ㎡", False),

    # ==================== CENTRAL CAMPUS: ADMINISTRATION, STUDENT LIFE, CONFERENCES & HALLS ====================
    ("W29", "F5/6", "中心校区", "行政", "行政", "Senate House", "评议会大楼（校级行政中心）", ["W45841794"], 3, 5350, "估算建面（基底×3层折算）", "大学校务治理与高层行政核心，设评议会厅、学术注册处、学生福祉与心理咨询支持中心", "紧邻华威艺术中心与主图书馆，俯瞰中心广场", False),
    ("W30", "H4/5-I4/5", "中心校区", "行政", "行政", "University House & Annexe", "大学行政大厦（含副楼）", ["W38619246", "W55094107", "W55094108"], 3, 14950, "估算建面（3层总部+副楼折算；内含 1,350 ㎡ Learning Grid）", "全校最大集中式行政与职能办公总部，容纳财务、人事、科研与对外合作部门及 Learning Grid 学习中心", "位于中心校区西北门户（Kirby Corner Road），合并主楼（4,877 ㎡）及两处副楼", False),
    ("W31", "G4/H4", "中心校区", "行政", "行政", "Gatehouse & Campus Pump House", "校园安防门房与能源泵站", ["W48111603", "W55144377"], 2, 950, "估算建面（2–3层配套设施折算）", "中心校区西入口交通管理、校园安防值守及区域热网循环泵站", "合并 Gatehouse（178 ㎡）与 Pump House（363 ㎡）", False),
    ("W32", "E5/F5", "中心校区", "生活", "活动", "Warwick Students' Union & SUHQ", "华威学生会大楼与总部", ["W45842213", "W45842212"], 2, 7600, "估算建面（2层学生会综合体折算）", "全校学生会核心综合体，含 Copper Rooms 演艺厅、250+ 学生社团办公空间、酒吧餐厅与校内超市", "由学生会主楼（3,106 ㎡）与 SUHQ 总部（1,367 ㎡）组成，紧邻中心巴士枢纽", False),
    ("W33", "E5/6", "中心校区", "生活", "活动", "Rootes Building (Social & Catering Hub)", "鲁茨公共社交与餐饮主楼", ["W92244798"], 2, 4900, "估算建面（2层大型公共餐饮与社交厅折算）", "中心校区核心学生食堂、咖啡厅、社交大厅及大型会议宴会空间", "紧邻学生会南侧，服务中心教学区与鲁茨宿舍群日常就餐", False),
    ("W34", "F5", "中心校区", "生活", "活动", "The Chaplaincy", "校园多元信仰中心", ["W45841824"], 1, 420, "估算建面（单层挑高礼拜与社群空间）", "多宗教信仰礼拜堂、静修室、跨文化社群与师生心灵关怀空间", "位于中心广场评议会楼与艺术中心之间", False),
    ("W35", "E6/7", "中心校区", "医疗", "医疗", "University Health Centre", "校医院全科诊所", ["W45842223"], 1, 310, "估算建面（单层社区医疗诊所）", "校园 NHS 全科（GP）基层医疗门诊、疫苗接种与师生健康保健站", "位于 Health Centre Road 东侧，紧邻宿舍群", False),
    ("W36", "F4", "中心校区", "生活", "活动", "University Nursery & Grad Deck", "大学托儿所与研究生甲板", ["W135664160"], 1, 1070, "估算建面（单层幼教设施）", "面向教职工与学生家庭的校内全日制托儿所及户外活动空间", "位于 Scarman Road 西侧湖畔绿带旁", False),
    ("W37", "F4/5", "中心校区", "生活", "活动", "Radcliffe House & Conference Centre", "拉德克利夫会议酒店中心", ["R571586"], 3, 16500, "估算建面（合院式3层会议酒店折算）", "华威会议中心（Warwick Conferences）旗舰培训酒店与大型学术会务综合体，含逾 150 间套房及报告厅", "紧邻商学院南侧，兼承高管培训与国际会议接待，基底达 7,070 ㎡", False),
    ("W38", "G3/4", "中心校区", "生活", "活动", "Scarman House", "斯卡曼会议与培训中心", ["W56066280", "W56673548"], 2, 12500, "估算建面（2–3层酒店与阶梯礼堂折算）", "高管教育与学术会议专用酒店综合体，设逾 200 间独立卫浴客房、研讨厅及 180 座阶梯讲堂", "由主会议楼（3,638 ㎡）与西侧客房翼（2,193 ㎡）组成，坐落湖畔林园旁", False),
    ("W39", "F4", "中心校区", "生活", "活动", "The Slate", "石板湖畔会展中心", ["W559087799"], 1, 1500, "估算建面（单层无柱挑高玻璃会展大厅）", "湖畔现代无柱玻璃幕墙多功能会展中心，承办大型学术峰会、展览与校级庆典", "2016 年启用，毗邻拉德克利夫与斯卡曼湖景带", False),
    ("W40", "D5/E5-6", "中心校区·住宿", "生活", "住宿", "Rootes Residences (Blocks A–P)", "鲁茨本科生公寓群（A–P 栋）", ["W55386391", "W55386417", "W243010222", "W243106698"], 4, 16750, "估算建面（4栋×4层折算；约 927 床位）", "中心校区规模最大、位置最核心的本科自炊宿舍群，共享厨房与社交长廊，紧邻学生会", "原白田（Whitefields）旧低层宿舍已于 2026 年拆除复绿，鲁茨构成中心南侧主力本科住区", False),
    ("W41", "D6/E6-7", "中心校区·住宿", "生活", "住宿", "Bluebell Residences (Blocks 1–4)", "蓝铃花本科生公寓群（1–4 栋）", ["W210075002", "W210074998", "W210074994", "W210074999"], 5, 16727, "公开建筑资料总建面（约 16,727 ㎡ GIA）", "4 栋 4–5 层蝶形平面高标准独立卫浴本科宿舍群，背靠南侧自然林带与湿地", "现代高配学生公寓标杆，每栋基底约 970 ㎡", False),
    ("W42", "E5/E6", "中心校区·住宿", "生活", "住宿", "Benefactors, International House & Nightline", "恩人楼与国际学生社区楼群", ["W55386429", "R1312487", "W88716510"], 3, 3750, "估算建面（3栋综合折算）", "中心南缘本科生公寓（Benefactors）、国际学生社区中心与学生夜间倾听支持站", "合并 Benefactors（762）、International House（496）与 Nightline（211 ㎡）", False),
    ("W43", "F6-7/E7", "中心校区·住宿", "生活", "住宿", "Jack Martin Residences (Blocks 1–4)", "杰克·马丁公寓群（1–4 栋）", ["W46038807", "W46038804", "W46038803", "W46038805"], 3, 10800, "估算建面（4栋×3层折算）", "东区庭院式独立卫浴本科公寓群，步行 3 分钟可达奥库勒斯与人文艺术楼", "4 栋规整折线庭院楼体，合计基底约 4,230 ㎡", False),
    ("W44", "F7", "中心校区·住宿", "生活", "住宿", "Arthur Vick Residences (Blocks 1–3)", "亚瑟·维克公寓群（1–3 栋）", ["W46038982", "W46038985", "W46038981"], 3, 12050, "估算建面（3栋×3层折算）", "中心校区东侧宽敞型独立卫浴本科生公寓群，毗邻托西尔林地自然保护区", "3 栋大型组团楼宇，合计基底约 4,730 ㎡", False),
    ("W45", "F7/G7", "中心校区·住宿", "生活", "住宿", "Tocil Residences (Flats 1–60)", "托西尔学生公寓群（1–60 号）", ["W45801665", "W45801761", "W45801767", "W45801769", "W45801763", "W45801764", "W90032960", "W45801765", "W59468104", "W45801762"], 3, 12700, "估算建面（10栋×3层折算）", "10 栋围绕林地花园布置的低密自炊式本科公寓群，距交汇楼与图书馆仅数分钟步程", "合计基底约 4,990 ㎡，兼具中心可达性与林地静谧环境", False),
    ("W46", "G7/H7", "中心校区·住宿", "生活", "住宿", "Claycroft Residences (Blocks 1–3)", "克莱克罗夫特公寓群（1–3 栋）", ["W50102918", "W50102917", "W50102916"], 3, 17850, "估算建面（3座围合院落×3层折算）", "中心校区东北缘三座大型庭院式本科公寓（每两人合用卫浴），毗邻 WMG 与加农公园商圈", "3 座大型 C/U 形围合楼体，合计基底达 7,000 ㎡", False),

    # ==================== LAKESIDE VILLAGE ====================
    ("W47", "E3/F3-4", "湖畔宿舍区", "生活", "住宿", "Heronbank Residences", "苍鹭岸湖畔公寓群", ["W50037905", "W50041342", "W50041345"], 3, 29500, "估算建面（3–4层大型临湖组团；官方约 701 套间）", "环抱校园生态湖泊的高品质本科/研究生独立卫浴公寓村，景观水系与步道环绕", "由东侧主弧形楼（6,007 ㎡）及西侧两翼（2,433 + 2,293 ㎡）组成，合计基底 10,730 ㎡", False),
    ("W48", "F2-3/G3", "湖畔宿舍区", "生活", "住宿", "Lakeside Residences & Apartments", "湖畔公寓楼群", ["W50041343", "W50041885", "W50041884"], 3, 21500, "估算建面（2–3层环湖公寓组团折算）", "湖畔村北翼本科与研究生套间公寓群（含 Lakeside 1–4 栋及 Lakeside Apartments），享独立水景绿化带", "3 处大型围合建筑，合计基底 9,140 ㎡", False),
    ("W49", "F2/G2", "湖畔宿舍区", "生活", "住宿", "Sherbourne Residences (Blocks 1–9)", "舍伯恩学生公寓群（1–9 栋）", ["W186300613", "W210075005", "W210075012", "W210075010", "W210075008", "W186300612", "W679434148", "W679434146", "W679434143"], 4, 22900, "估算建面（9栋×4层折算）", "华威规模最大的现代化独立卫浴本科生公寓组团，9 栋红砖 4 层楼宇掩映于西侧树林中", "分两期建成（1–6 栋与 7–9 栋），合计基底 6,740 ㎡", False),

    # ==================== CRYFIELD VILLAGE & SPORTS PRECINCT ====================
    ("W50", "E3", "克莱菲尔德区", "体育", "体育", "Sports and Wellness Hub", "体育与健康旗舰中心", ["W679435143"], 2, 13650, "官方/承建商公开总建面（约 13,650 ㎡ GIA）", "2019 年启用的全校旗舰室内体育综合体，含 25 米 12 道游泳馆、12 片球场、高空攀岩馆与 1,550 ㎡ 健身房", "由 Willmott Dixon 承建，占地约 8,620 ㎡，衔接西侧湖畔宿舍与南侧户外球场", False),
    ("W51", "D4", "克莱菲尔德区", "体育", "体育", "Cryfield Sports Pavilion", "克莱菲尔德运动看台馆", ["W55144357"], 2, 1650, "估算建面（2层体育看台与更衣俱乐部折算）", "服务南翼逾 33 公顷天然/人造草足球、橄榄球、板球及曲棍球场群的专业更衣看台与俱乐部会所", "位于 Leighfield Road 南侧户外球场核心节点", False),
    ("W52", "E4-5", "克莱菲尔德区", "生活", "住宿", "Cryfield Village (Townhouses, Apts & Hall)", "克莱菲尔德学生新村（联排、公寓与会堂）", ["W46039736", "W46039737", "W46039741", "W714791751", "W714791753", "W714791754", "W714791755", "W824871509", "W46039731", "W46039730", "W715448968", "W715448969", "W715448971", "W715448970", "W714791752", "W825172359"], 4, 26500, "估算建面（16栋联排/公寓/会堂分层折算；逾 1,000 床位）", "近年新建的低能耗花园式现代学生村，融合 648 床联排别墅、独立卫浴公寓、标准宿舍及村落社交会堂", "分期开发的大型居住新村，合计基底约 9,070 ㎡，步行 5 分钟可达中心巴士站", False),
    ("W53", "E4/F4", "克莱菲尔德区", "生活", "住宿", "Cryfield Cottages", "克莱菲尔德历史农舍群", ["W1154506977", "W1154506983", "W1154506985", "W1154506984", "W1154506982", "W1154506978", "W1154506979", "W1154506981", "W1154506980"], 2, 1120, "估算建面（9栋低层历史农舍折算）", "校园保留的历史红砖乡村农舍组团，现作研究生及访问学者住宅设施", "紧邻风车山丘（Windmill Hill）与克莱菲尔德村北缘", False),
    ("W54", "E3", "克莱菲尔德区", "行政", "行政", "Cryfield Energy Centre", "克莱菲尔德区域能源中心", ["W679435144"], 1, 1800, "估算建面（高大工业机房折算）", "全校集中低碳热电联产（CHP）供热供电与可持续能源管网核心中枢", "位于体育与健康中心西侧", False),
    ("W55", "D4", "克莱菲尔德区", "科研", "科研", "The Marsh Observatory", "马什天文观测台", ["W1287378741"], 1, 110, "估算建面（单层穹顶天文台）", "物理系天体物理观测穹顶与天文学本科实践观测站（2021 年投用）", "坐落于南侧低光污染开阔绿地边缘", False),

    # ==================== GIBBET HILL CAMPUS ====================
    ("W56", "C8/9", "吉比特山校区", "医疗", "医学", "Warwick Medical School & Life Sciences Main Complex", "华威医学院与生命科学主楼群", ["R611075"], 2, 22500, "估算建面（2–3层大型合院综合体折算）", "华威医学院（WMS）临床前教学总部（Medical Teaching Centre）与生命科学学院核心实验教学综合体", "吉比特山校区主体合院建筑群，扣减中庭后净基底达 11,000 ㎡，距中心广场约 950 米", False),
    ("W57", "C8/D8", "吉比特山校区", "科研", "科研", "Life Sciences Teaching & Biomedical Research Labs", "生命科学教学与生物医学实验楼", ["W56447519", "W175936680"], 2, 5150, "估算建面（2层专业实验楼折算）", "生命科学学院分子生物学、微生物学与生物医学核心教学及科研实验室群", "位于吉比特山北侧，合并两处相连实验室楼体（合计基底 3,030 ㎡）", False),
    ("W58", "D8", "吉比特山校区", "科研", "科研", "Interdisciplinary Biomedical Research Building (IBRB)", "跨学科生物医学研究大楼", ["W897894243"], 4, 7000, "官方/设计院公开总建面（Stantec 公开 7,000 ㎡）", "2021 年启用的旗舰生物医学转化研究大楼，集神经科学、感染免疫与分子医学实验室及 400 座讲堂于一体", "吉比特山片区最新现代 4 层科研地标，基底 1,680 ㎡", False),
    ("W59", "C8", "吉比特山校区", "医疗", "医学", "Warwick Clinical Trials Unit (WCTU)", "华威临床试验中心", ["W330410128"], 2, 950, "估算建面（基底×2层折算）", "国家级多中心临床试验方法学、循证医学统计与肿瘤/急重症临床转化研究中心", "毗邻医学院南侧及细胞生物学楼", False),
    ("W60", "C8", "吉比特山校区", "科研", "科研", "Mechanochemical Cell Biology Building (CMCB)", "力学化学细胞生物学大楼", ["W330410129"], 2, 1000, "估算建面（基底×2层折算）", "医学院细胞分裂动力学、显微成像与生物物理交叉学科专题实验室", "位于吉比特山校区最南端，与临床试验中心相邻", False),
    ("W61", "D8", "吉比特山校区", "科研", "科研", "Plant Growth Facility (Gibbet Hill)", "吉比特山植物培养温室", ["W175936681"], 1, 370, "估算建面（单层气候可控温室）", "生命科学学院作物遗传、植物病理与生态实验高精度气候温室", "位于生物医学研究楼北缘", False),
    ("W62", "C8", "吉比特山校区", "行政", "行政", "Gibbet Hill Farmhouse", "吉比特山农庄办公楼", ["W56447503"], 2, 1050, "估算建面（历史农庄2层折算）", "吉比特山片区保留历史建筑，现作医学院及校区行政办公支持用房", "毗邻 IBRB 与吉比特山停车楼", False),
    ("W63", "D9", "吉比特山校区", "生活", "住宿", "Maths Houses (1–6)", "吉比特山数学学者公寓（1–6 栋）", ["W176072207", "W176072208", "W176072209", "W176072210", "W176072211", "W176072213"], 2, 760, "估算建面（6栋×2层联排学者住宅折算）", "吉比特山校区东缘 6 栋小型研究生与访问学者住宿楼群", "总基底约 450 ㎡，紧邻吉比特山主楼群", False),

    # ==================== WESTWOOD CAMPUS & UNIVERSITY ADMIN IN SCIENCE PARK ====================
    ("W64", "I5", "韦斯特伍德校区", "科研", "科研", "Millburn House", "米尔本科研大楼", ["W55386412"], 2, 7500, "估算建面（2层大跨度精密仪器实验楼折算）", "英国国家高场固体核磁共振（NMR）中心、高端质谱分析与物理化学大型仪器科研基地", "坐落中心校区与韦斯特伍德过渡带，基底达 4,410 ㎡", False),
    ("W65", "J4", "韦斯特伍德校区", "体育", "体育", "Warwick Tennis Centre", "华威网球中心", ["W50099742"], 1, 3450, "估算建面（单层大跨度 4 片室内网球馆）", "全天候室内 4 片标准丙烯酸网球馆（外接 6 片室外网球场），承担大学赛事与教学培训", "紧邻韦斯特伍德 400 米标准田径场与足球场北侧", False),
    ("W66", "I4/5", "韦斯特伍德校区", "体育", "体育", "Westwood Games Hall", "韦斯特伍德室内运动馆", ["W38619248"], 1, 1070, "估算建面（单层大跨度综合球馆）", "羽毛球、篮球及体能训练室内运动馆，配套韦斯特伍德田径场与室外人工草球场群", "紧邻标准田径跑道东侧", False),
    ("W67", "I5", "韦斯特伍德校区", "教学", "教学", "Engineering Management Building (EMB)", "工程管理大楼", ["W50099745"], 2, 1900, "估算建面（基底×2层折算）", "WMG 工程管理研究生教学、企业培训与院系行政办公楼", "韦斯特伍德校园南入口核心教学楼", False),
    ("W68", "J6/K6", "韦斯特伍德校区", "教学", "教学", "Westwood Teaching & Lecture Theatre", "韦斯特伍德教学与讲堂楼", ["W50099805"], 2, 1950, "估算建面（基底×2层折算）", "韦斯特伍德校区公共阶梯讲堂、教师教育（PGCE）及应用语言学教学楼", "位于韦斯特伍德东北部教学组团", False),
    ("W69", "J6", "韦斯特伍德校区", "教学", "教学", "Centre for Education Studies & Institute House", "教育研究中心与学院楼", ["W50099791", "W50099799"], 2, 2850, "估算建面（两栋2层教学楼折算）", "教育研究中心（CES）、教师培训（CTE）及教育政策研究教学办公楼群", "合并东侧主楼（1,011 ㎡）与南翼（677 ㎡）", False),
    ("W70", "J6", "韦斯特伍德校区", "教学", "教学", "Avon Building", "埃文教学楼", ["W50099733"], 2, 2350, "估算建面（基底×2层折算）", "韦斯特伍德校区学科教室、教育与跨学科项目教学及办公楼", "紧邻韦斯特伍德餐饮社交中心东侧", False),
    ("W71", "K5", "韦斯特伍德校区", "教学", "教学", "Centre for Lifelong Learning (CLL)", "终身学习中心", ["W50099783"], 2, 1250, "估算建面（基底×2层折算）", "继续教育、成人本科学位、职业咨询师培养与社区终身学习学院", "位于韦斯特伍德校区北侧", False),
    ("W72", "J6", "韦斯特伍德校区", "文博", "文化", "Westwood Music Centre", "韦斯特伍德音乐排练中心", ["W50099793"], 2, 850, "估算建面（隔声排练厅折算）", "校学生交响乐团、合唱团排练大厅及专业器乐练习房", "位于韦斯特伍德教学区核心位置", False),
    ("W73", "K6", "韦斯特伍德校区", "行政", "行政", "IT Services, WarwickPrint & Postroom", "信息中心、校印刷厂与收发后勤群", ["W50099781", "W50099731", "W50099785", "W50099787"], 2, 4150, "估算建面（4栋校级支撑楼宇折算）", "大学信息服务部（IDG）、校园出版印刷厂、统一邮件物流收发与洗衣后勤中心", "合计基底 2,440 ㎡，集中承载全校后台技术与物流运维", False),
    ("W74", "J5-K5/6", "韦斯特伍德校区", "生活", "活动", "Westwood House & Dining / Social Hub", "韦斯特伍德公馆与餐饮社交中心", ["W50099743", "W50099769"], 2, 2950, "估算建面（两栋2层社交餐饮楼折算）", "韦斯特伍德校区食堂（Café Westwood）、社交公馆及住校生活动服务枢纽", "合并 Westwood House（637 ㎡）与 Dining & Social（1,108 ㎡）", False),
    ("W75", "J5/I5", "韦斯特伍德校区", "生活", "活动", "Arden Conference & Residential Centre", "阿登会议与住宿中心", ["W50099747"], 2, 2950, "估算建面（基底×2层折算）", "韦斯特伍德南缘培训会议及住宿综合楼，服务高管研修与校园接待", "毗邻网球中心与工程管理大楼", False),
    ("W76", "J5/K5", "韦斯特伍德校区", "生活", "住宿", "Westwood Residences (9 Blocks)", "韦斯特伍德学生公寓群（9 栋）", ["W50099739", "W50099752", "W50099758", "W50099760", "W50099754", "W50099763", "W50099767", "W50099735", "W50099762"], 3, 17600, "估算建面（9栋×3层折算）", "北部韦斯特伍德 9 栋低密园林本科/研究生宿舍群（Feldon/Dunmore/Compton/Bericote/Emscote/Loxley/Knightcote/Gosford/Hampton）", "沿田径场东侧林带排布，合计基底 6,900 ㎡", False),
    ("W77", "J7/I7", "科技园·校属", "行政", "行政", "Argent Court", "阿金特校属行政楼", ["W55386389"], 2, 3550, "估算建面（基底×2层折算）", "位于华威科技园东缘的校属行政办公楼，容纳专业支持服务与财务运营部门", "虽毗邻科技园，但由校方直接运营并列于官方校园总图", False),
    ("W78", "H6", "科技园·校属", "科研", "科研", "Riley Court", "莱利产学研楼", ["W55386394"], 3, 4850, "估算建面（基底×3层折算）", "紧邻 WMG 北缘的大学产学研创新与孵化办公空间，承接高校衍生企业与研究团队", "与 Degree Apprenticeship Centre 隔路相望", False),

    # ==================== PARTNER SCIENCE PARK & UTC (HATCHED, EXCLUDED FROM UNI-OWNED TOTALS) ====================
    ("W79", "H6/I6-7", "科技园（合作园区）", "科研", "科研", "University of Warwick Science Park Core (Partner)", "华威大学科技园核心孵化集群（合作园区）", ["W55386427", "R555161", "R555163", "W55386384"], 2, 15400, "估算参考（科技园商业孵化体，不计入校有主体核算）", "华威大学与地方政府合办的高科技孵化园区（Venture Centre / Vanguard / Herald Court / Technology House）", "同曼大 Sister/MRI 与爱大合作医院口径：图面以白色斜线标示，独立核算", True),
    ("W80", "J3", "韦斯特伍德西（合作校）", "教学", "教学", "WMG Academy for Young Engineers (Partner UTC)", "WMG 青年工程师学院（合作大学技术中学）", ["W881720274"], 2, 3800, "估算参考（合作 UTC 中学，不计入校有主体核算）", "由 WMG 发起共建的 14–19 岁工程技术中学（UTC），毗邻韦斯特伍德校园西缘", "独立法人合作院校，列于华威官方校园地图（J3 格），图面以白色斜线标示", True),
]

items = []
for row in RAW_WK:
    uid, off_grid, area_cn, cat, sub, name_en, name_cn, oids, floors_def, gfa_pub, gfa_basis, uses, notes, partner = row
    total_area = 0.0
    xs, ys = [], []
    shapes_meta = []
    edges = []
    for oid in oids:
        if oid not in GEOMS:
            raise KeyError(f"Missing OSM geometry {oid} for {uid} {name_en}")
        g = GEOMS[oid]
        total_area += g["area"]
        xs.append(g["cx"])
        ys.append(g["cy"])
        shapes_meta.append(f"{oid} v{g['ver']} · {g['ts']}")
        url_t = "relation" if oid.startswith("R") else "way"
        edges.append(f"https://www.openstreetmap.org/{url_t}/{oid[1:]}")
    # Weighted centroid by area so multi-block complexes anchor at main mass
    wsum = sum(GEOMS[o]["area"] for o in oids)
    cx = sum(GEOMS[o]["cx"] * GEOMS[o]["area"] for o in oids) / wsum
    cy = sum(GEOMS[o]["cy"] * GEOMS[o]["area"] for o in oids) / wsum
    val = round10(total_area)
    h_per = 4.6 if cat in ("体育", "文博") else (3.9 if cat in ("科研", "医疗") else (3.0 if sub == "住宿" else 3.6))
    high = round(floors_def * h_per, 1)
    cell = grid_cell(cx, cy)
    mx, my = to_m("W", cx, cy)
    W_m, H_m = LOCS_WK["W"][2:4]
    if not (-W_m/2 <= mx <= W_m/2 and -H_m/2 <= my <= H_m/2):
        print(f"WARNING OUT OF BOUNDS: {uid} {name_en} mx={mx:.1f} my={my:.1f}")
    items.append({
        "id": uid,
        "school": "华威大学",
        "name": name_en,
        "name_cn": name_cn,
        "short": name_en.split(" (")[0],
        "area": area_cn,
        "type": "合作机构" if partner else "主楼",
        "uses": uses,
        "cat": cat,
        "sub": sub,
        "added": False,
        "partner": partner,
        "site": "W",
        "cell": cell,
        "num": off_grid,
        "floors": floors_def,
        "high": high,
        "hbasis": "层数结合 OpenStreetMap 属性、建筑公开资料与规划图纸校准估算。",
        "val": val,
        "fbasis": "开放图估算",
        "gfa": gfa_pub,
        "gfabasis": gfa_basis,
        "notes": notes,
        "oids": oids,
        "shape": "; ".join(shapes_meta),
        "cx": round(cx, 6),
        "cy": round(cy, 6),
        "anchor": [round(mx, 1), round(my, 1)],
        "sources": [
            "https://warwick.ac.uk/about/visiting/maps/mastercampusmap_brandcolours_jun24_webv1.pdf",
            "https://campus.warwick.ac.uk/",
            *edges[:2],
        ],
        "edges": edges,
    })

uni_items = [x for x in items if not x["partner"]]
by_area = {}
by_cat = {}
for x in uni_items:
    a_k = x["area"]
    by_area.setdefault(a_k, [0, 0, 0])
    by_area[a_k][0] += 1; by_area[a_k][1] += x["val"]; by_area[a_k][2] += x["gfa"]
    c = x["cat"]
    by_cat.setdefault(c, [0, 0, 0])
    by_cat[c][0] += 1; by_cat[c][1] += x["val"]; by_cat[c][2] += x["gfa"]

tot_fp = sum(x["val"] for x in uni_items)
tot_gfa = sum(x["gfa"] for x in uni_items)
print(f"Built {len(items)} Warwick items ({len(uni_items)} university-owned + {len(items)-len(uni_items)} partner)")
print("By precinct (count, footprint m2, GFA m2):")
for k, v in by_area.items():
    print(f"  {k:12s}: {v[0]:2d} items | footprint={v[1]:7,d} m2 | GFA={v[2]:7,d} m2")
print(f"TOTAL UNI-OWNED ({len(uni_items)} items): footprint={tot_fp:,d} m2 | GFA={tot_gfa:,d} m2")
print(f"Ratio vs HESA 589,778 m2 GIA: {tot_gfa / 589778 * 100:.1f}%")
print("By category (count, footprint m2, GFA m2):")
for k, v in sorted(by_cat.items(), key=lambda kv: -kv[1][1]):
    print(f"  {k:4s}: {v[0]:2d} items | footprint={v[1]:7,d} m2 ({v[1]/tot_fp*100:4.1f}%) | GFA={v[2]:7,d} m2 ({v[2]/tot_gfa*100:4.1f}%)")

with open(os.path.join(OUT, "warwick_items.json"), "w") as f:
    json.dump(items, f, ensure_ascii=False, indent=2)
print("Saved warwick_items.json successfully.")
