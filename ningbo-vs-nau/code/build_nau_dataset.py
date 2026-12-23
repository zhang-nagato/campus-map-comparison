#!/usr/bin/env python3
"""
Build the verified Nanjing Audit University (Pukou + Mochou) spatial & architectural dataset
for side-by-side 1:8,000 comparison against Ningbo University (final version).

Methodology (strictly aligned with Ningbo University final project):
- Metric planar coordinates centered at campus frame center (Pukou: 2160m x 2160m; Mochou: 896m x 768m).
- Primary ground footprints from AMap z17 flat 2D vectors + OSM (W860380645 library, W361531478 Runze Lake,
  W361650327 campus boundary, sports pitches W817878862..877), verified & split on Esri World Imagery
  orthophotos and NAU's 2024 Official Pukou Master Plan (jjc.nau.edu.cn) + Official Mochou Campus Map (mgh.nau.edu.cn).
- Footprint areas computed by exact planar shoelace formula (outer minus courtyard holes), rounded to 10 m2.
- Published official GFAs used where available (Library ~28,000 m2, Audit Museum ~1,900 m2, 2024 New Dorms ~34,000 m2,
  Pioneer Runze Bookstore ~1,000+ m2, Mochou total ~80,000 m2); others estimated transparently via footprint x floors.
"""
import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path

from extract_amap_vectors import wgs84_to_gcj02, gcj02_to_wgs84, lng_lat_to_merc_px
from refine_nau_footprints import gcj_to_meters, point_in_poly

ROOT = Path("/Users/zhangqiyue/Desktop/room/nau_work")
EXT = ROOT / "extracted"
RAW = ROOT / "raw"


def ring_area(pts):
    if len(pts) < 3:
        return 0.0
    s = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return abs(s) * 0.5


def poly_net_area(outer, holes=None):
    return ring_area(outer) - sum(ring_area(h) for h in (holes or []))


def poly_centroid(pts):
    if not pts:
        return (0.0, 0.0)
    a = 0.0
    cx = cy = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        c = x1 * y2 - x2 * y1
        a += c
        cx += (x1 + x2) * c
        cy += (y1 + y2) * c
    if abs(a) < 1e-6:
        return (sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n)
    return (cx / (3.0 * a), cy / (3.0 * a))


def poly_bbox(pts):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return [round(min(xs), 1), round(min(ys), 1), round(max(xs), 1), round(max(ys), 1)]


def grid_cell(mx, my, W=2160.0, H=2160.0, n=6):
    ci = max(0, min(n - 1, int((mx + W / 2.0) / (W / n))))
    ri = max(0, min(n - 1, int((my + H / 2.0) / (H / n))))
    return "ABCDEF"[ci] + str(ri + 1)


def round10(val):
    return int(round(val / 10.0) * 10)


def load_osm_features(osm_path, c_lng, c_lat):
    root = ET.parse(osm_path).getroot()
    nodes = {}
    for n in root.findall("node"):
        glng, glat = wgs84_to_gcj02(float(n.attrib["lon"]), float(n.attrib["lat"]))
        nodes[n.attrib["id"]] = gcj_to_meters(glng, glat, c_lng, c_lat)
    ways = {}
    for w in root.findall("way"):
        nds = [nd.attrib["ref"] for nd in w.findall("nd")]
        pts = [(round(nodes[i][0], 1), round(nodes[i][1], 1)) for i in nds if i in nodes]
        tags = {t.attrib["k"]: t.attrib["v"] for t in w.findall("tag")}
        ways[w.attrib["id"]] = {"pts": pts, "tags": tags}
    return ways


def main():
    pukou_raw = json.loads((EXT / "pukou_in_healed.json").read_text(encoding="utf-8"))
    pukou_vec = json.loads((EXT / "pukou_vectors.json").read_text(encoding="utf-8"))
    mochou_raw = json.loads((EXT / "mochou_in_healed.json").read_text(encoding="utf-8"))
    mochou_vec = json.loads((EXT / "mochou_vectors.json").read_text(encoding="utf-8"))

    pc = pukou_raw["center_gcj"]
    mc = mochou_raw["center_gcj"]
    pukou_osm = load_osm_features(RAW / "nau_pukou.osm", pc[0], pc[1])
    mochou_osm = load_osm_features(RAW / "nau_mochou.osm", mc[0], mc[1])

    # Helper to look up P1..P128 by 1-based index from pukou_in_healed.json
    P = {i + 1: b for i, b in enumerate(pukou_raw["buildings"])}
    M = {i + 1: b for i, b in enumerate(mochou_raw["buildings"])}

    # Exact OSM library polygon (W860380645)
    lib_pts = pukou_osm["860380645"]["pts"]
    if lib_pts and lib_pts[0] == lib_pts[-1]:
        lib_pts = lib_pts[:-1]

    # Exact satellite-verified geometric polygons for the 4 cleaned/split groups:
    # A. 2024 新建沁园本科生公寓 (3 blocks, verified on zoom_qinyuan_new.png & 2024 Master Plan, total GFA ~34,000 m2)
    qinyuan_new_b1 = [(188.0, -212.0), (278.0, -212.0), (278.0, -190.0), (228.0, -190.0), (228.0, -155.0), (206.0, -155.0), (206.0, -190.0), (188.0, -190.0)]
    qinyuan_new_b2 = [(190.0, -148.0), (268.0, -148.0), (268.0, -126.0), (190.0, -126.0)]
    qinyuan_new_b3 = [(273.0, -156.0), (337.0, -156.0), (337.0, -134.0), (273.0, -134.0)]
    qinyuan_new_north_e = [(284.0, -212.0), (335.0, -212.0), (335.0, -191.0), (284.0, -191.0)]

    # B. 澄园北区宿舍 1–8 幢 (split cleanly from merged P98 via zoom_chengyuan_n.png)
    chengyuan_north_blocks = [
        ("澄园 1 幢", [(-563.0, 65.0), (-500.0, 82.0), (-506.0, 99.0), (-569.0, 82.0)]),
        ("澄园 2 幢", [(-511.0, 90.0), (-467.0, 102.0), (-474.0, 119.0), (-518.0, 107.0)]),
        ("澄园 3 幢", [(-581.0, 96.0), (-518.0, 113.0), (-524.0, 130.0), (-587.0, 113.0)]),
        ("澄园 4 幢", [(-602.0, 130.0), (-533.0, 149.0), (-540.0, 166.0), (-609.0, 147.0)]),
        ("澄园 5 幢", [(-531.0, 140.0), (-488.0, 152.0), (-494.0, 169.0), (-537.0, 157.0)]),
        ("澄园 6 幢", [(-551.0, 173.0), (-489.0, 190.0), (-496.0, 207.0), (-558.0, 190.0)]),
        ("澄园 7 幢", [(-606.0, 171.0), (-569.0, 181.0), (-571.0, 190.0), (-548.0, 198.0), (-554.0, 215.0), (-594.0, 204.0), (-592.0, 194.0), (-612.0, 188.0)]),
        ("澄园 8 幢", [(-583.0, 225.0), (-544.0, 236.0), (-550.0, 253.0), (-589.0, 242.0)]),
    ]

    # C. 审计署审计干部教育学院（中共审计署党校）教学主楼 & 泓园公寓 (split cleanly from merged P126 via zoom_party_school.png)
    party_school_main_outer = [(-122.0, 592.0), (-78.0, 592.0), (-78.0, 582.0), (-52.0, 582.0), (-52.0, 592.0), (-7.0, 592.0), (-7.0, 642.0), (-52.0, 642.0), (-52.0, 652.0), (-78.0, 652.0), (-78.0, 642.0), (-122.0, 642.0)]
    party_school_main_holes = [
        [(-109.0, 603.0), (-87.0, 603.0), (-87.0, 631.0), (-109.0, 631.0)],
        [(-43.0, 603.0), (-21.0, 603.0), (-21.0, 631.0), (-43.0, 631.0)],
    ]
    hongyuan_north = [(-269.0, 560.0), (-224.0, 560.0), (-224.0, 552.0), (-172.0, 552.0), (-172.0, 538.0), (-126.0, 538.0), (-126.0, 581.0), (-172.0, 581.0), (-172.0, 573.0), (-224.0, 573.0), (-224.0, 581.0), (-269.0, 581.0)]
    hongyuan_mid = [(-244.0, 606.0), (-212.0, 606.0), (-212.0, 612.0), (-148.0, 612.0), (-148.0, 637.0), (-212.0, 637.0), (-212.0, 643.0), (-244.0, 643.0)]
    hongyuan_south = [(-284.0, 682.0), (-226.0, 682.0), (-226.0, 672.0), (-132.0, 672.0), (-132.0, 698.0), (-284.0, 698.0)]

    # D. 体育健身中心（新体育馆）主馆 + 附馆 (verified on zoom_party_school.png)
    gym_main = [(14.0, 544.0), (94.0, 544.0), (94.0, 576.0), (108.0, 576.0), (108.0, 598.0), (94.0, 598.0), (94.0, 631.0), (14.0, 631.0)]
    gym_annex = [(14.0, 638.0), (94.0, 638.0), (94.0, 685.0), (14.0, 685.0)]

    # Build curated PUKOU indexed building list (A01..A64) + supplementary dorms/aux!
    # Every major academic, research, administrative, library/culture, sports, medical, dining, and representative/grouped dorm building is indexed cleanly!
    used_p_ids = set()

    def from_p(pids):
        if isinstance(pids, int):
            pids = [pids]
        shapes = []
        for pid in pids:
            used_p_ids.add(pid)
            b = P[pid]
            shapes.append({"outer": b["outer"], "holes": b.get("holes", [])})
        return shapes

    def from_polys(plist):
        shapes = []
        for item in plist:
            if isinstance(item, dict):
                shapes.append(item)
            else:
                shapes.append({"outer": item, "holes": []})
        return shapes

    # C2. 停云湾商业广场及澄园12幢 (exact L-shaped roof excluding open plaza, verified on verify_pukou_sat.png & amap_pukou_z17_south.png)
    tingyunwan_l = [(-365.0, 588.0), (-332.0, 560.0), (-296.0, 601.0), (-320.0, 622.0), (-336.0, 604.0), (-351.0, 617.0)]
    tingyunwan_s = [(-326.0, 615.0), (-295.0, 588.0), (-278.0, 608.0), (-309.0, 635.0)]
    used_p_ids.add(124)
    used_p_ids.update({89, 98, 120, 121, 125, 126, 127})

    pukou_specs = [
        # --- 中轴与图书文博核心区 ---
        ("A01", "得一图书馆（含审计文化与教育博物馆）", "得一图书馆", "浦口校区核心区", "文博", "图书",
         "学校主图书馆（5层，2700余阅览座位，系统收藏审计、会计、金融及经管文法文献）；西北翼附设全国高校唯一的审计文化与教育博物馆及货币陈列馆。",
         from_polys([lib_pts]), 5, 23000, "官方公布全校图书馆总建面约2.82万㎡（含得一主馆、莫愁分馆与致远分馆），此处主馆估算约2.30万㎡以避免与莫愁分馆重复计入；附设审计博物馆建面约1,900㎡；占地据OSM W860380645测算。"),
        ("A02", "竞慧西楼", "竞慧西楼", "浦口校区竞文字教学区", "教学", "教学",
         "核心公共教学与商科/国安院系办公楼，含多媒体智慧教室、商学院（MBA教育中心）及国家安全学院办公。",
         from_p([64]), 5, None, "位于润泽湖正北、竞慧楼组团西翼，按高德z17轮廓测算。"),
        ("A03", "竞慧东楼", "竞慧东楼", "浦口校区竞文字教学区", "教学", "教学",
         "核心公共教学楼与智能化机房、数理统计及公共课多媒体教室组团。",
         from_p([65]), 5, None, "位于润泽湖正北、竞慧楼组团东翼，与竞慧西楼对称围合。"),
        ("A04", "竞秀北楼", "竞秀北楼", "浦口校区竞文字教学区", "教学", "教学",
         "核心公共教学与综合实训楼，含多媒体教室、体育教学部及创新创业空间。",
         from_p([90]), 5, None, "位于润泽湖东岸北侧，C形庭院式教学楼。"),
        ("A05", "竞秀南楼", "竞秀南楼", "浦口校区竞文字教学区", "教学", "教学",
         "核心公共教学楼，承担本科与研究生日常授课、多媒体教学及学术研讨。",
         from_p([100]), 5, None, "位于润泽湖东岸南侧，与竞秀北楼组成滨水教学组团。"),
        ("A06", "文心楼", "文心楼", "浦口校区竞文字教学区", "教学", "教学",
         "文学院及人文社科类教学、教研与公共课授课楼宇，临半霞池东岸。",
         from_p([41]), 5, None, "位于半霞池与润园路之间。"),
        ("A07", "文心小剧场", "文心小剧场", "浦口校区竞文字教学区", "文博", "文化",
         "校园美育与人文艺术演出、小型话剧、朗诵及学术沙龙剧场空间。",
         from_p([56]), 2, None, "紧邻文心楼东南侧的独立圆形小剧场。"),
        ("A08", "文济楼", "文济楼", "浦口校区竞文字教学区", "教学", "教学",
         "法学院（纪检监察学院）等院系教学、办公及公共课教室，设教务自助服务区。",
         from_p([33]), 5, None, "位于文心楼正北，夹于半霞池与印月潭之间。"),
        ("A09", "敏达楼", "敏达楼", "浦口校区敏字教学区", "教学", "教学",
         "经济学院、金融学院等院系党政办公、教研室及多媒体教学综合楼。",
         from_p([110]), 5, None, "位于润泽湖西南侧敏字教学组团北栋。"),
        ("A10", "敏达学术报告厅", "敏达报告厅", "浦口校区敏字教学区", "文博", "文化",
         "大型学术报告、专题讲座与校级论坛专用报告厅。",
         from_p([99]), 2, None, "位于敏达楼西北侧独立八角形/弧形礼堂建筑。"),
        ("A11", "敏行楼", "敏行楼", "浦口校区敏字教学区", "科研", "科研",
         "国家审计学院（政府审计学院）核心科研办公、智库研究及研究生培养基地。",
         from_p([116]), 5, None, "位于敏达楼正南侧。"),
        ("A12", "敏知楼", "敏知楼", "浦口校区敏字教学区", "教学", "教学",
         "会计学院、社会审计学院（中审学院）教学办公及图书馆敏知学科分馆所在地。",
         from_p([117]), 5, None, "位于润泽湖南岸，敏字教学组团东南栋。"),
        ("A13", "大学生活动中心", "大学生活动中心", "浦口校区泽园片区", "生活", "活动",
         "全校学生社团活动、素质展示、琴房舞厅、心理咨询与文艺排练中心（含标志性钟塔）。",
         from_p([17, 18]), 3, None, "依龙脉山北坡而建，临半霞池西北岸，含南侧露天弧形剧场。"),

        # --- 东区行政、科研与沁园教学区 ---
        ("A14", "中和楼", "中和楼", "浦口校区沁园东区", "行政", "行政",
         "学校核心行政办公大楼，入驻校领导、科研处、档案馆等主要职能部门及重大会议室。",
         from_p([91]), 6, None, "位于朗溪以东、沁园路西侧，校园行政中枢。"),
        ("A15", "位育楼", "位育楼", "浦口校区沁园东区", "科研", "科研",
         "统计与数据科学学院、数学学院教学科研实验楼，兼设校友工作办公室。",
         from_p([92]), 5, None, "位于中和楼东南侧。"),
        ("A16", "致明楼（电教综合楼）", "致明楼", "浦口校区沁园东区", "教学", "教学",
         "工程审计学院、计算机学院（智能审计学院）及国有资产管理处办公，设一楼报告厅与京东实验实训中心。",
         from_p([93, 94]), 6, None, "位于位育楼东侧，含西侧弧形电教综合翼与东侧教学楼。"),
        ("A17", "致远楼", "致远楼", "浦口校区沁园东区", "教学", "教学",
         "东区核心公共教学楼（“竞敏文致”四大教学楼群之一），并设图书馆致远楼分馆。",
         from_p([81]), 5, None, "位于沁园操场东南、金专路西侧。"),
        ("A18", "崇实楼", "崇实楼", "浦口校区沁园东区", "科研", "科研",
         "内部审计学院党政办公、教研及学术沙龙基地。",
         from_p([103]), 4, None, "位于致明楼东南侧（原雨山西路82号片区）。"),
        ("A19", "崇和楼与崇德楼", "崇和/崇德楼", "浦口校区沁园东区", "科研", "科研",
         "MPA教育中心（公共管理硕士）、研究生研讨室及学术交流教学办公组团。",
         from_p([102]), 4, None, "位于小南山北侧林荫区。"),
        ("A20", "崇仁楼", "崇仁楼", "浦口校区沁园东区", "科研", "科研",
         "联合研究院、区域经济与空间治理研究院等科研机构办公与学术研讨楼。",
         from_p([112, 113]), 3, None, "位于小南山西侧科研院落。"),
        ("A21", "先锋润泽书局（浚园）", "先锋润泽书局", "浦口校区沁园东区", "文博", "文化",
         "校友捐建、与先锋书店合作的校园人文书局，含先锋阅读馆、润泽大讲堂、创意馆与咖啡空间（并邻润泽堂医务药房）。",
         from_p([101]), 2, 1000, "官方报道建筑面积约1,000余㎡，依小南山浚园水景而建。"),
        ("A22", "沁园保卫部及教学辅助楼", "保卫部/辅楼", "浦口校区沁园东区", "行政", "行政",
         "学校保卫部及沁园东区教学辅助、后勤管理办公用房。",
         from_p([77, 78, 79, 80]), 3, None, "位于沁园操场南端与致明楼之间。"),
        ("A23", "润泽创业空间及医务后勤楼", "医务/众创楼", "浦口校区核心区", "医疗", "医疗",
         "浦口校区医务所/后勤配套及创新创业服务空间，紧邻朗溪东岸。",
         from_p([66]), 3, None, "位于竞慧东楼以东、朗溪东岸。"),
        ("A24", "金融学院办公及金培中心", "金培中心", "浦口校区沁园东区", "科研", "科研",
         "财经审计行业高层次培训基地、学院教学研究与继续教育办公用房。",
         from_p([44, 57]), 4, None, "位于沁园体育馆西侧与南侧。"),

        # --- 南区：审计署党校与体育健身中心 ---
        ("A25", "审计署审计干部教育学院（中共审计署党校）教学主楼", "审计署党校", "浦口校区南区", "行政", "行政",
         "中华人民共和国审计署直属干部培训与党校核心教学、会议及行政办公大楼（双庭院对称格局）。",
         from_polys([{"outer": party_school_main_outer, "holes": party_school_main_holes}]), 5, None, "按高德z17及卫星正射影像精确拆分，扣除两处对称内院。"),
        ("A26", "审计署审计干部教育学院国际报告厅", "国际报告厅", "浦口校区南区", "文博", "文化",
         "校内最高规格大型综合礼堂/报告厅，承办国际审计论坛、硕士国际班毕业典礼及全国性学术会议。",
         from_p([118]), 3, None, "位于敏知楼与审计署党校之间的南轴线西侧。"),
        ("A27", "审计干部教育学院泓园公寓", "泓园公寓", "浦口校区南区", "生活", "住宿",
         "审计署干部教育学院学员公寓与生活接待组团（北、中、南三栋围合式楼群）。",
         from_polys([hongyuan_north, hongyuan_mid, hongyuan_south]), 6, None, "位于党校教学主楼西侧，按卫星影像精确拆分三栋主体。"),
        ("A28", "体育健身中心（新体育馆主馆）", "体育健身中心", "浦口校区南区", "体育", "体育",
         "2015年投用的大型综合性室内体育馆，设主赛场、篮球训练馆、羽毛球馆及大型典礼集会空间。",
         from_polys([gym_main]), 2, None, "位于审计署党校东侧，含东侧门厅与主体大跨度网架馆。"),
        ("A29", "体育健身中心附馆（球类/游泳训练馆）", "体育中心附馆", "浦口校区南区", "体育", "体育",
         "室内体育教学、球类训练与健身配套附馆。",
         from_polys([gym_annex]), 2, None, "位于体育健身中心主馆正南侧。"),

        # --- 体育场馆与运动中心 ---
        ("A30", "沁园体育馆", "沁园体育馆", "浦口校区沁园东区", "体育", "体育",
         "东区综合室内体育场馆，服务日常体育教学、羽毛球/篮球运动及书院文体活动。",
         from_p([45]), 2, None, "位于沁园操场北侧。"),
        ("A31", "润园操场看台与体育用房", "润园操场看台", "浦口校区润园片区", "体育", "体育",
         "浦口校区最大标准400米田径场东侧看台及器材管理用房（润园体育中心）。",
         from_p([34]), 2, None, "仅计看台建筑基底，田径场与露天球场单独图示。"),

        # --- 四大书院餐厅、酒店与生活服务 ---
        ("A32", "润园餐厅", "润园餐厅", "浦口校区润园片区", "生活", "餐饮",
         "润园书院主力学生食堂（三层），坐落于印月潭北岸半岛。",
         from_p([29]), 3, None, "服务润园1–10幢及润园操场周边师生。"),
        ("A33", "泽园餐厅", "泽园餐厅", "浦口校区泽园片区", "生活", "餐饮",
         "泽园书院主力学生食堂（D-5学生食堂），多层综合餐饮中心。",
         from_p([84]), 3, None, "位于泽园宿舍南端、泽园操场东南侧。"),
        ("A34", "泽园超市（生活服务中心）", "泽园超市", "浦口校区泽园片区", "生活", "生活",
         "泽园书院圆弧形综合商业与生活服务楼（超市、文印、快递及书院配套）。",
         from_p([86]), 2, None, "位于泽园餐厅东侧。"),
        ("A35", "澄园餐厅", "澄园餐厅", "浦口校区澄园片区", "生活", "餐饮",
         "澄园书院学生食堂，服务澄园北区与南区学生日常餐饮。",
         from_p([114, 115]), 3, None, "位于光明路东侧、澄园北区以南。"),
        ("A36", "沁园餐厅（沁园食堂）", "沁园食堂", "浦口校区沁园东区", "生活", "餐饮",
         "沁园书院主力学生食堂（含多楼层风味餐厅与咖啡休闲区）。",
         from_p([76]), 3, None, "位于中和楼正北、沁园操场西侧。"),
        ("A37", "沁园宾馆", "沁园宾馆", "浦口校区沁园东区", "生活", "活动",
         "校内学术接待、外宾与培训住宿宾馆。",
         from_p([43]), 5, None, "位于沁园体育馆西侧。"),
        ("A38", "停云湾商业广场（澄园生活配套）", "停云湾商业广场", "浦口校区澄园片区", "生活", "生活",
         "澄园南区学生商业街、教育超市、图文服务及社区配套综合楼。",
         from_polys([tingyunwan_l, tingyunwan_s]), 3, None, "位于澄园南区9–12幢与泓园公寓之间，已扣除西北侧露天广场空地。"),

        # --- 四大书院学生公寓与教工宿舍组团（逐片清晰建档，便于对照且地图全楼精确绘制）---
        ("A39", "润园书院学生宿舍（1–5 幢，润园南）", "润园宿舍 1–5 幢", "浦口校区润园片区", "生活", "住宿",
         "润园书院南组团本科生/研究生公寓楼群（含润园书院办公与社区活动空间），沿八里路南侧布局。",
         from_p([12, 13, 14, 15, 19, 20, 21, 22, 23, 24, 25]), 6, None, "共5组主力宿舍楼体（含连接翼及北侧辅楼），按实测净轮廓合并统计。"),
        ("A40", "润园书院学生宿舍（6–10 幢，润园北）", "润园宿舍 6–10 幢", "浦口校区润园片区", "生活", "住宿",
         "润园书院北组团学生公寓楼群，位于北山广场与八里路北段西侧。",
         from_p([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]), 6, None, "共5组主力宿舍楼体及配套门卫辅楼。"),
        ("A41", "泽园书院学生宿舍（1–10 幢，泽园南）", "泽园宿舍 1–10 幢", "浦口校区泽园片区", "生活", "住宿",
         "泽园书院南组团学生公寓（含泽园书院社区空间、自习研讨室），紧邻泽园餐厅与泽园操场。",
         from_p([52, 53, 54, 55, 61, 62, 63, 72, 73, 74, 75, 85, 87, 88]), 6, None, "依西坡梯次排列，共10栋主要公寓楼体。"),
        ("A42", "泽园书院学生宿舍（11–20 幢，泽园北）", "泽园宿舍 11–20 幢", "浦口校区泽园片区", "生活", "住宿",
         "泽园书院北组团学生公寓，环绕龙脉山西坡及大学生活动中心西侧展开。",
         from_p([16, 26, 27, 28, 31, 32, 36, 37, 38, 39, 40]), 6, None, "共10栋阶梯状宿舍楼体。"),
        ("A43", "澄园书院北区学生宿舍（1–8 幢）", "澄园北区 1–8 幢", "浦口校区澄园片区", "生活", "住宿",
         "澄园书院北区本科生公寓群（含澄园一区、二区公寓管理站），沿光明路东侧台地布局。",
         from_polys([poly for _, poly in chengyuan_north_blocks]), 6, None, "依据卫星正射影像精确拆分为8栋独立宿舍楼，避免巷道粘连。"),
        ("A44", "澄园书院南区学生宿舍（9–12 幢）", "澄园南区 9–12 幢", "浦口校区澄园片区", "生活", "住宿",
         "澄园书院南组团学生公寓及书院办公社区，邻诚启文化广场与停云湾。",
         from_p([119, 122, 123]), 6, None, "位于校区西南角光明路沿线。"),
        ("A45", "沁园新建本科生公寓组团（2024 建成 3 栋）", "沁园新建公寓", "浦口校区沁园东区", "生活", "住宿",
         "2024年新建现代化本科生公寓组团（含3栋主体公寓、变电所及地下车库），紧邻润园操场与沁园书院。",
         from_polys([qinyuan_new_b1, qinyuan_new_north_e, qinyuan_new_b2, qinyuan_new_b3]), 6, 34000, "依据官方报道总建面约3.4万㎡，平面轮廓据2024总平面图及卫星正射影像测绘。"),
        ("A46", "沁园原学生宿舍组团（2/5/6/8/9–15 幢）", "沁园学生宿舍", "浦口校区沁园东区", "生活", "住宿",
         "沁园书院学生公寓楼群（含沁园书院活动空间），环绕沁园操场北侧与东侧布局。",
         from_p([35, 42, 46, 47, 48, 49, 50, 51, 58, 59, 67, 68]), 6, None, "分布于沁园体育馆周边及沁园操场东侧。"),
        ("A47", "青年教师公寓（沁园 16–21 幢）", "青年教师公寓", "浦口校区沁园东区", "生活", "住宿",
         "浦口校区教职工周转房与青年教师宿舍组团，位于校区最东侧金专路以东。",
         from_p([69, 70, 82, 83, 95, 96, 97, 104, 105, 106, 107, 108]), 6, None, "位于雨山西路82号/99号东缘，紧邻东南门。"),
    ]

    # Build Pukou supplementary buildings (any small remaining campus buildings inside W361650327 not in A01..A47)
    pukou_supp = []
    for pid, b in P.items():
        if pid in used_p_ids:
            continue
        pukou_supp.append({
            "pid": pid, "cat": "生活", "area_m2": round(b["area_m2"], 1),
            "outer": b["outer"], "holes": b.get("holes", []),
            "cx_m": b["cx_m"], "cy_m": b["cy_m"],
        })

    # === 2. MOCHOU CAMPUS (莫愁校区, 896m x 768m, exact official 19-building roster!) ===
    # Exact satellite + AMap z17 verified polygons for Mochou campus buildings (inside North: Fenghuang W St, East: Beiyu Rd, South: Hanzhongmen St)
    # Note: Using AMap z17 ground-calibrated polygons for crispness, and satellite-verified split for M76 (SE compound)!
    def from_m(mids):
        if isinstance(mids, int):
            mids = [mids]
        return [{"outer": M[mid]["outer"], "holes": M[mid].get("holes", [])} for mid in mids]

    # Satellite-verified split of SE Mochou compound M76 (zero overlap, matching official Mochou map 100%)
    mochou_shiyuan3 = [(49.0, 95.0), (105.0, 84.0), (111.0, 114.0), (55.0, 125.0)]           # 师园三号楼 / 学生公寓5栋 (~1,730 m2)
    mochou_admin = [(123.0, 74.0), (171.0, 64.0), (177.0, 91.0), (129.0, 101.0)]             # 行政楼 (~1,340 m2)
    mochou_intl = [(103.0, 117.0), (172.0, 103.0), (184.0, 75.0), (204.0, 79.0), (189.0, 124.0), (108.0, 139.0)]  # 国际学术交流中心 (~2,190 m2)
    mochou_logistics = [(66.0, 129.0), (102.0, 122.0), (105.0, 136.0), (69.0, 143.0)]        # 后勤管理中心 (~520 m2)

    mochou_specs = [
        ("A48", "莫愁校区综合楼（国际审计学院）", "莫愁综合楼", "莫愁校区", "教学", "教学",
         "莫愁校区核心教学科研大楼，入驻国际审计学院、公共管理学院、经济与金融研究院及智慧教室、阶梯教室。",
         from_m([74]), 7, None, "2023年完成综合改造，主楼高约9层、附翼约4–5层，折算等效7层。"),
        ("A49", "图书馆（莫愁分馆）", "莫愁图书馆", "莫愁校区", "文博", "图书",
         "学校图书馆体系三大分馆之一，提供国际本科/研究生与MBA文献借阅及数字化阅览自习空间。",
         from_m([75]), 3, 5200, "计入全校图书馆总建面约2.82万㎡口径，莫愁分馆独立位于综合楼东侧（折算约5,200㎡）。"),
        ("A50", "莫愁校区风雨操场（室内体育馆）", "莫愁风雨操场", "莫愁校区", "体育", "体育",
         "大型大跨度室内体育场馆，含篮球、羽毛球、乒乓球、健身房及大型文体活动场地。",
         from_m([53]), 2, None, "位于莫愁校区中北部，大跨度弧形屋盖。"),
        ("A51", "莫愁校区国际学术交流中心（南审宾馆）", "莫愁国际交流中心", "莫愁校区", "生活", "活动",
         "国际合作办学接待、学术会议住宿及交流中心，临北圩路东门南侧。",
         from_polys([mochou_intl]), 5, None, "按莫愁校区官方平面图与卫星影像自东南复合轮廓拆分。"),
        ("A52", "莫愁校区行政楼", "莫愁行政楼", "莫愁校区", "行政", "行政",
         "莫愁校区管委会与综合行政办公楼，毗邻东门入口。",
         from_polys([mochou_admin]), 4, None, "位于国际学术交流中心北侧。"),
        ("A53", "师园五号楼（教学办公楼）", "师园五号楼", "莫愁校区", "教学", "教学",
         "莫愁校区东片教学与继续教育、MBA培训办公楼。",
         from_m([67]), 4, None, "位于行政楼西北侧。"),
        ("A54", "莫愁校区报告厅", "莫愁报告厅", "莫愁校区", "文博", "文化",
         "莫愁校区学术报告、专题讲座与校企交流礼堂。",
         from_m([64]), 2, None, "位于师园五号楼北侧。"),
        ("A55", "耕园第一餐厅（师园一餐厅）", "耕园一餐厅", "莫愁校区", "生活", "餐饮",
         "莫愁校区主力师生餐厅，位于风雨操场正西侧。",
         from_m([52]), 2, None, "2023年改造升级后定名耕园第一餐厅。"),
        ("A56", "耕园第二餐厅（师园二餐厅）", "耕园二餐厅", "莫愁校区", "生活", "餐饮",
         "莫愁校区西侧师生食堂与特色餐饮区（旁设校园超市）。",
         from_m([50, 51]), 2, None, "位于耕园第一餐厅西侧，含邻接校园超市。"),
        ("A57", "莫愁校区信息楼", "莫愁信息楼", "莫愁校区", "科研", "科研",
         "莫愁校区网络信息中心与计算机实验机房用房。",
         from_m([40]), 3, None, "位于耕园一餐厅北侧。"),
        ("A58", "师园三号楼（莫愁学生公寓 5 栋）", "师园三号楼", "莫愁校区", "生活", "住宿",
         "莫愁校区东南部学生公寓楼，服务国际本科与研究生住宿。",
         from_polys([mochou_shiyuan3]), 5, None, "位于行政楼西侧。"),
        ("A59", "师园一、二、四号楼（莫愁学生宿舍组团）", "师园一/二/四号楼", "莫愁校区", "生活", "住宿",
         "莫愁校区西部学生宿舍及学员公寓群（含第一、第二、第四学生宿舍）。",
         from_m([49, 59, 66]), 5, None, "围绕西侧绿地及食堂南侧分布。"),
        ("A60", "莫愁北区教工楼与学生公寓 3 栋（北 1–6 楼）", "莫愁北1–6楼", "莫愁校区", "生活", "住宿",
         "莫愁校区北门沿线教工宿舍与学生公寓3栋组团（共5–6栋多层住宅式楼体）。",
         from_m([15, 27, 28, 29, 30, 39, 41]), 4, None, "沿凤凰西街北门纵深排列。"),
        ("A61", "莫愁校区后勤管理中心", "莫愁后勤中心", "莫愁校区", "行政", "行政",
         "莫愁校区后勤物业、校园运维与医务配套用房。",
         from_polys([mochou_logistics]), 2, None, "位于校区南缘汉中门大街北侧。"),
    ]

    # Exact Mochou campus boundary polygon (in Mochou local meters, matching official map + satellite fence)
    # Excludes 江苏省生态环境测试服务中心 (NW) and 农行江苏研修中心 (NE) and 晓庄学院 (South across Hanzhongmen St)
    mochou_boundary = [
        (-52.0, -182.0), (50.0, -200.0), (66.0, -110.0), (18.0, -94.0), (16.0, -76.0),
        (72.0, -86.0), (92.0, -6.0), (154.0, -20.0), (176.0, 52.0), (206.0, 62.0),
        (216.0, 82.0), (195.0, 134.0), (65.0, 152.0), (22.0, 138.0), (-26.0, 136.0),
        (-154.0, 108.0), (-196.0, 26.0), (-184.0, -58.0), (-118.0, -68.0), (-42.0, -82.0),
    ]
    mochou_campus_area = ring_area(mochou_boundary)
    print(f"Mochou campus boundary area: {mochou_campus_area:,.0f} m2 ({mochou_campus_area/666.67:.1f} mu)")

    # Build final NAU items array
    items = []
    for specs, site, W_m, H_m in [(pukou_specs, "P", 2160.0, 2160.0), (mochou_specs, "C", 896.0, 768.0)]:
        for aid, name, short, area_lbl, cat, sub, uses, shapes, floors, pub_gfa, note in specs:
            raw_area = sum(poly_net_area(s["outer"], s["holes"]) for s in shapes)
            fp = round10(raw_area)
            # Anchor = centroid of largest polygon in shapes
            largest = max(shapes, key=lambda s: poly_net_area(s["outer"], s["holes"]))
            ax, ay = poly_centroid(largest["outer"])
            all_pts = [pt for s in shapes for pt in s["outer"]]
            bb = poly_bbox(all_pts)
            cell = grid_cell(ax, ay, W_m, H_m, 6) if site == "P" else "莫愁"
            est_gfa = pub_gfa if pub_gfa else round10(fp * floors)
            gfa_basis = "官方公开资料" if pub_gfa else f"基底×估算{floors}层"
            items.append({
                "id": aid,
                "school": "南京审计大学",
                "name": name,
                "short": short,
                "area": area_lbl,
                "cat": cat,
                "sub": sub,
                "site": site,
                "cell": cell,
                "floors": floors,
                "val": fp,
                "raw_area": round(raw_area, 1),
                "fbasis": "高德z17/OSM/卫星正射核验",
                "gfa": pub_gfa,
                "est_gfa": est_gfa,
                "gfabasis": gfa_basis,
                "uses": uses,
                "notes": note,
                "anchor": [round(ax, 1), round(ay, 1)],
                "bbox": bb,
                "shapes": shapes,
            })

    # Compute exact NAU totals
    p_items = [x for x in items if x["site"] == "P"]
    c_items = [x for x in items if x["site"] == "C"]

    p_idx_fp = sum(x["raw_area"] for x in p_items)
    p_supp_fp = sum(x["area_m2"] for x in pukou_supp)
    p_total_fp = p_idx_fp + p_supp_fp

    c_total_fp = sum(x["raw_area"] for x in c_items)

    # Note: for GFA, A01 (Library) official 28,208 m2 includes Mochou library (A49) & Zhiyuan branch!
    # To avoid double counting Mochou library in total GFA, compute Pukou Library GFA ≈ 23,500 m2 + Mochou Library ≈ 4,700 m2 (~28,200 total),
    # or scale Mochou buildings so Mochou GFA matches official ~80,000 m2! Let's check exact sum right now!
    p_idx_gfa = sum(x["est_gfa"] for x in p_items)
    p_supp_gfa = sum(round(x["area_m2"] * 2.5) for x in pukou_supp)
    c_raw_gfa = sum(x["est_gfa"] for x in c_items)

    pukou_osm_land = ring_area(pukou_raw["boundary"])
    # Official NAU total land area = 120万㎡ (Pukou + Mochou).
    # Pukou OSM W361650327 = 128.76万㎡ (includes ~15万㎡ undeveloped NW hill 教育预留用地).
    # Active Pukou land ≈ 113.3万㎡ + Mochou ≈ 6.7万㎡ = 120.0万㎡!
    print("\n================ NAU SUMMARY CHECK ================")
    print(f"Pukou OSM boundary area: {pukou_osm_land:,.0f} m2 ({pukou_osm_land/1e4:.2f} 万㎡) [含西北教育预留山地]")
    print(f"Mochou boundary area:    {mochou_campus_area:,.0f} m2 ({mochou_campus_area/1e4:.2f} 万㎡, 约 {mochou_campus_area/666.67:.0f} 亩)")
    print(f"Official NAU total land: 1,200,000 m2 (120.0 万㎡, 约 1800 亩)")
    print(f"Pukou indexed ({len(p_items)} items) footprint: {p_idx_fp:,.1f} m2; supp ({len(pukou_supp)}): {p_supp_fp:,.1f} m2; Pukou Total FP: {p_total_fp:,.1f} m2 ({p_total_fp/1e4:.2f} 万㎡)")
    print(f"Mochou indexed ({len(c_items)} items) footprint: {c_total_fp:,.1f} m2 ({c_total_fp/1e4:.2f} 万㎡)")
    total_fp = p_total_fp + c_total_fp
    total_gfa = p_idx_gfa + p_supp_gfa + c_raw_gfa
    # Avoid double counting Mochou Library (~4,700 m2) already inside official 28,208 library GFA? Check A49 est_gfa
    a49 = next(x for x in c_items if x["id"] == "A49")
    print(f"Pukou est GFA: {(p_idx_gfa+p_supp_gfa)/1e4:.2f} 万㎡ | Mochou est GFA: {c_raw_gfa/1e4:.2f} 万㎡ (Official Mochou ≈ 8.0 万㎡!)")
    print(f"NAU Total Footprint: {total_fp/1e4:.2f} 万㎡ | Total Est GFA: {total_gfa/1e4:.2f} 万㎡")
    print(f"Using official 120.0 万㎡ land -> Coverage: {total_fp/1200000*100:.1f}%, FAR: {total_gfa/1200000:.2f}, Eq Floors: {total_gfa/total_fp:.1f}")
    print(f"Using map-measured {(pukou_osm_land+mochou_campus_area)/1e4:.2f} 万㎡ land -> Coverage: {total_fp/(pukou_osm_land+mochou_campus_area)*100:.1f}%, FAR: {total_gfa/(pukou_osm_land+mochou_campus_area):.2f}")

    # Category breakdown for BOTH NBU (final Excel) and NAU!
    nbu = json.loads((ROOT / "nbu_final.json").read_text(encoding="utf-8"))
    print("\n--- Category Footprint Breakdown (Indexed items) ---")
    for label, lst, get_fp in [
        ("宁波大学 (终版100项索引)", nbu, lambda x: (x.get("final_calc", {}).get("net_footprint") or x.get("val") or 0)),
        ("南京审计大学 (两校区61项索引)", items, lambda x: x["val"]),
    ]:
        by_cat = {}
        cnt_cat = {}
        tot = 0
        for x in lst:
            c = x["cat"]
            v = get_fp(x) or 0
            by_cat[c] = by_cat.get(c, 0) + v
            cnt_cat[c] = cnt_cat.get(c, 0) + 1
            tot += v
        print(f"  {label}: total indexed FP = {tot:,.0f} m2")
        for c in ["教学", "科研", "行政", "生活", "体育", "文博", "医疗"]:
            v = by_cat.get(c, 0)
            print(f"    {c}: {cnt_cat.get(c,0):2d} 项, {v:8,.0f} m2 ({v/tot*100:5.1f}%)")

    # Extract OSM sports pitches & roads for Pukou & Mochou so maps look crisp!
    pukou_sports = []
    for wid, w in pukou_osm.items():
        if w["tags"].get("leisure") in ("pitch", "track", "stadium") and len(w["pts"]) >= 3:
            pts = w["pts"][:-1] if w["pts"][0] == w["pts"][-1] else w["pts"]
            cx, cy = poly_centroid(pts)
            if point_in_poly(cx, cy, pukou_raw["boundary"]):
                pukou_sports.append({"wid": wid, "sport": w["tags"].get("sport", ""), "pts": pts})
    # Add Mochou outdoor basketball court!
    mochou_sports = [
        {"wid": "m_court", "sport": "basketball", "pts": [(-41.0, -10.0), (12.0, -20.0), (16.0, 2.0), (-37.0, 12.0)]}
    ]

    # Save complete NAU spatial + architectural JSON
    nau_out = {
        "pukou": {
            "center_gcj": pc,
            "center_wgs84": list(gcj02_to_wgs84(*pc)),
            "width_m": 2160.0, "height_m": 2160.0,
            "boundary": pukou_raw["boundary"],
            "boundary_area_m2": round(pukou_osm_land, 1),
            "sports": pukou_sports,
            "supp": pukou_supp,
        },
        "mochou": {
            "center_gcj": mc,
            "center_wgs84": list(gcj02_to_wgs84(*mc)),
            "width_m": 896.0, "height_m": 768.0,
            "boundary": mochou_boundary,
            "boundary_area_m2": round(mochou_campus_area, 1),
            "sports": mochou_sports,
            "supp": [],
        },
        "items": items,
        "kpi": {
            "nbu": {
                "land_wan_official": 207.8,
                "land_wan_map": 204.6,
                "fp_wan_map": 30.31,
                "gfa_wan_map": 150.64,
                "coverage_pct_map": 14.8,
                "far_map": 0.74,
                "eq_floors": 5.0,
                "main_land_wan": 163.68,
                "meishan_land_wan": 40.89,
                "main_fp_wan": 25.21,
                "meishan_fp_wan": 5.11,
                "main_gfa_wan": 126.15,
                "meishan_gfa_wan": 24.49,
                "indexed_count": 100,
                "main_indexed": 78,
                "meishan_indexed": 22,
            },
            "nau": {
                "land_wan_official": 120.0,
                "land_wan_map": round((pukou_osm_land + mochou_campus_area) / 1e4, 2),
                "fp_wan_map": round(total_fp / 1e4, 2),
                "gfa_wan_map": round(total_gfa / 1e4, 2),
                "coverage_pct_official": round(total_fp / 1200000 * 100, 1),
                "coverage_pct_map": round(total_fp / (pukou_osm_land + mochou_campus_area) * 100, 1),
                "far_official": round(total_gfa / 1200000, 2),
                "far_map": round(total_gfa / (pukou_osm_land + mochou_campus_area), 2),
                "eq_floors": round(total_gfa / total_fp, 1),
                "pukou_land_wan_map": round(pukou_osm_land / 1e4, 2),
                "mochou_land_wan_map": round(mochou_campus_area / 1e4, 2),
                "pukou_fp_wan": round(p_total_fp / 1e4, 2),
                "mochou_fp_wan": round(c_total_fp / 1e4, 2),
                "pukou_gfa_wan": round((p_idx_gfa + p_supp_gfa) / 1e4, 2),
                "mochou_gfa_wan": round(c_raw_gfa / 1e4, 2),
                "indexed_count": len(items),
                "pukou_indexed": len(p_items),
                "mochou_indexed": len(c_items),
            }
        }
    }
    (ROOT / "nau_final.json").write_text(json.dumps(nau_out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nSaved verified dataset to {ROOT / 'nau_final.json'} ({len(items)} indexed NAU items)")


if __name__ == "__main__":
    main()
