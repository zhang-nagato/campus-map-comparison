#!/usr/bin/env python3
"""
Generate comprehensive Markdown building list & spatial layout comparison report
AND styled 4-sheet OOXML Excel workbook (.xlsx) using pure Python stdlib.
"""
import json
import zipfile
from html import escape
from pathlib import Path

ROOT = Path("/Users/zhangqiyue/Desktop/room/nau_work")
OUT_DIR = Path("/Users/zhangqiyue/Desktop/room/output/宁波大学与南京审计大学_终版")
OUT_DIR.mkdir(parents=True, exist_ok=True)

CAT_ORDER = ["教学", "科研", "行政", "生活", "体育", "文博", "医疗"]
CAT_DISPLAY = {
    "教学": "教学", "科研": "科研", "行政": "行政",
    "生活": "生活及活动", "体育": "体育", "文博": "图书及文化", "医疗": "医疗及医学",
}


def nbu_fp_val(x):
    fc = x.get("final_calc") or {}
    v = fc.get("net_footprint")
    if v is not None and v > 0:
        return int(round(v / 10.0) * 10)
    if x.get("val"):
        return int(x["val"])
    return None


def nbu_gfa_val(x):
    fc = x.get("final_calc") or {}
    if fc.get("single_gfa"):
        return int(round(fc["single_gfa"]))
    if fc.get("calc_gfa"):
        return int(round(fc["calc_gfa"]))
    return None


def write_markdown(nbu, nau):
    kpi_n = nau["kpi"]["nbu"]
    kpi_a = nau["kpi"]["nau"]
    nau_items = nau["items"]

    # Category summary
    def cat_agg(items, get_fp, get_gfa):
        out = {c: {"cnt": 0, "fp": 0, "gfa": 0} for c in CAT_ORDER}
        for x in items:
            c = x["cat"]
            out[c]["cnt"] += 1
            out[c]["fp"] += (get_fp(x) or 0)
            out[c]["gfa"] += (get_gfa(x) or 0)
        return out

    cn = cat_agg(nbu, nbu_fp_val, nbu_gfa_val)
    ca = cat_agg(nau_items, lambda x: x["val"], lambda x: x["est_gfa"])
    tot_n_fp = sum(v["fp"] for v in cn.values())
    tot_a_fp = sum(v["fp"] for v in ca.values())

    lines = [
        "# 宁波大学与南京审计大学主要建筑清单、占地测算及校园空间布局对比",
        "",
        "> **编制日期**：2026 年 12 月 23 日  ｜  **核心参考底图**：宁波大学终版地图复算项目（`两校校园平面地图对比_终版.html` 与 `终版地图重算_两校校园面积与容积率.xlsx`）、南京审计大学基建处 2024 年《浦口校区总平面图》、南京审计大学莫愁校区官方校园地图、OpenStreetMap（ODbL）、高德开放平台 POI/z17 底图及 Esri World Imagery 卫星正射影像。",
        "",
        "---",
        "",
        "## 一、两校校园总体规模与开发强度对比",
        "",
        "| 对比指标 | 宁波大学（主校区 + 梅山校区，终版口径） | 南京审计大学（浦口校区 + 莫愁校区） | 差异简析 |",
        "|---|---:|---:|---|",
        f"| **校园总用地（官方 / 图内复算）** | 207.8 万㎡（3,117 亩） / **204.6 万㎡** | **120.0 万㎡**（约 1,800 亩） / 136.9 万㎡（含浦口西北预留山地） | 宁大总用地约为南审有效用地的 1.7 倍 |",
        f"| **主校区用地（图内净界）** | 主校区（东/西/北区）163.68 万㎡ | 浦口主校区 128.76 万㎡（扣除西北预留山地约 113 万㎡） | 均采用大尺度郊区滨水/依山主校区 |",
        f"| **分校区用地及距主馆距离** | 梅山校区 40.89 万㎡（距真诚图书馆东南约 33.7 km） | 莫愁校区 8.12 万㎡ / 约 100 余亩（距得一图书馆东南约 13.8 km） | 宁大为远郊滨海新校区，南审为主城老校区 |",
        f"| **建筑总占地（水平投影净面积）** | **约 30.31 万㎡**（索引 21.91 万㎡ + 补绘 8.41 万㎡） | **约 17.20 万㎡**（浦口 15.02 万㎡ + 莫愁 2.18 万㎡） | 宁大综合学科体量大，建筑基底为南审 1.76 倍 |",
        f"| **总建筑面积（估算/官方校验）** | **约 150.64 万㎡**（含 N44 研3号楼约 154.18 万㎡） | **约 78.57 万㎡**（浦口约 69.95 万㎡ + 莫愁约 8.62 万㎡，官方改造约 8.0 万㎡） | 宁大总建面约南审 1.9 倍 |",
        f"| **建筑覆盖率** | **约 14.8%**（按终版复算用地） | **约 14.3%**（按官方 120 万㎡；含山地为 12.6%） | 两校整体低密度、高绿化生态水平接近 |",
        f"| **估算容积率** | **约 0.74**（主校区 0.77 / 梅山 0.60） | **约 0.65**（浦口有效用地约 0.62 / 莫愁老校区约 1.06） | 莫愁主城老校区开发强度显著高于浦口 |",
        f"| **等效地上平均层数** | **约 5.0 层** | **约 4.6 层**（浦口 4.7 层 / 莫愁 4.0 层） | 均以 4–6 层多层教学/宿舍建筑为主体 |",
        f"| **主要建筑清单收录项** | **100 项**（主校区 78 项 + 梅山 22 项） | **61 项**（浦口校区 47 项 + 莫愁校区 14 项） | 均覆盖全部教学、科研、行政、文体与主力生活设施 |",
        "",
        "> **面积测算口径说明**：单体占地面积均指建筑在地面上的水平投影净面积（扣除可识别内院，普通图形取整至 10 ㎡）。凡官方未公开精确单体占地面积者，均按地图轮廓与正射影像测算并标注为“约/估算值”；同时列出官方公开的单体/项目建筑面积（如宁大真诚图书馆 40,000 ㎡、雅戈尔医学楼群 75,863 ㎡；南审图书馆总馆舍 28,208 ㎡、审计博物馆 1,900 ㎡、2024 沁园新建公寓 34,000 ㎡、先锋润泽书局约 1,000+ ㎡、莫愁校区综合改造约 80,000 ㎡）。",
        "",
        "---",
        "",
        "## 二、七大功能分区建筑占地结构对比（索引建筑统计）",
        "",
        "| 功能分区 | 宁大索引项数 | 宁大索引占地（㎡） | 宁大占比 | 南审索引项数 | 南审索引占地（㎡） | 南审占比 | 功能结构解读 |",
        "|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    cat_notes = {
        "教学": "宁大含包氏 12 翼、北区公教及梅山共享教学；南审高度集中于“竞、敏、文、致”四大教学楼群与莫愁综合楼",
        "科研": "宁大工理海医齐全（船模拖曳水池、建工/理科/医学/中试楼群占 28.1%）；南审以财经审计智库及经管研究为主，无需重型湿实验大楼",
        "行政": "南审因校园内合署中共审计署党校（审计署审计干部教育学院）大型主楼，行政与干部培训占比更高",
        "生活": "宁大另有 8.41 万㎡补绘公寓（计入后全校生活类约 43.6%）；南审实行四大书院制且含泓园学员公寓，生活社区占比达 57.4%",
        "体育": "两校室内体育与大型运动场配比极为接近（约 9.3% vs 9.7%），南审新体育健身中心单体体量突出",
        "文博": "两校均以中心大馆为空间地标（真诚图书馆 vs 得一图书馆/审计博物馆），并配大型礼堂与文化建筑",
        "医疗": "宁大含雅戈尔医学楼群（医学部）与校医院；南审无医学院，仅设医务所与后勤保障用房",
    }
    for c in CAT_ORDER:
        nv, av = cn[c], ca[c]
        lines.append(
            f"| **{CAT_DISPLAY[c]}** | {nv['cnt']} | {nv['fp']:,} | {nv['fp']/tot_n_fp*100:.1f}% | "
            f"{av['cnt']} | {av['fp']:,} | {av['fp']/tot_a_fp*100:.1f}% | {cat_notes[c]} |"
        )
    lines.append(f"| **索引合计** | **100** | **{tot_n_fp:,}** | **100.0%** | **61** | **{tot_a_fp:,}** | **100.0%** | 宁大另含 99 处补绘宿舍/连廊 84,065 ㎡；南审另含 6 处小型辅助建筑 1,718 ㎡ |")
    lines += [
        "",
        "---",
        "",
        "## 三、典型同功能标志性建筑并排对照",
        "",
        "| 功能角色 | 宁波大学代表建筑 | 宁大占地（估算） | 宁大参考建面 | 南京审计大学代表建筑 | 南审占地（估算） | 南审参考建面 |",
        "|---|---|---:|---:|---|---:|---:|",
        "| 综合图书馆 | 真诚图书馆（N13） | 约 9,620 ㎡ | 40,000 ㎡（官方） | 得一图书馆含审计博物馆（A01） | 约 6,940 ㎡ | 主馆约 23,000 ㎡（全校三馆 28,208 ㎡） |",
        "| 核心教学楼群 | 包玉刚教学楼群 1–6 号（N01–N06） | 约 8,680 ㎡（含连廊） | 约 3.1 万㎡（估） | 竞慧东西楼 + 竞秀南北楼（A02–A05） | 约 10,100 ㎡ | 约 5.05 万㎡（估） |",
        "| 重点专业教学 | 李达三外语楼（N20） / 绣山工程楼（N21） | 约 1,460 / 1,950 ㎡ | 约 7,300 / 9,750 ㎡ | 致明楼（A16） / 敏达楼（A09） | 约 2,410 / 1,880 ㎡ | 约 14,460 / 9,400 ㎡ |",
        "| 重点科研建筑 | 思禹建工楼（N22） / 甬港同心楼（N71） | 约 3,680 / 4,770 ㎡ | 约 22,070 / 23,840 ㎡ | 敏行楼（A11） / 位育楼（A15） | 约 2,020 / 900 ㎡ | 约 10,100 / 4,500 ㎡ |",
        "| 行政中枢大楼 | 安中大楼（N15，10 层） | 约 2,170 ㎡ | 约 21,660 ㎡ | 中和楼（A14，6 层） / 审计署党校（A25） | 约 2,310 / 5,040 ㎡ | 约 13,860 / 25,200 ㎡ |",
        "| 礼堂与报告厅 | 林杏琴会堂（N17） | 约 2,030 ㎡ | 约 6,080 ㎡ | 审计署干部学院国际报告厅（A26） | 约 3,580 ㎡ | 约 10,740 ㎡ |",
        "| 文化与博物馆 | 包玉刚图书馆含校史馆（N14） | 约 1,790 ㎡ | 约 5,370 ㎡（展厅1,500） | 先锋润泽书局（A21） / 审计博物馆 | 约 490 ㎡（书局） | 书局约 1,000+ ㎡ / 博物馆约 1,900 ㎡ |",
        "| 学生活动中心 | 锦绣学生活动中心（N19） | 约 2,800 ㎡ | 约 14,020 ㎡ | 大学生活动中心（A13） | 约 3,440 ㎡ | 约 10,320 ㎡ |",
        "| 主力室内体育馆 | 周亦卿综合体育馆（N36） | 约 9,610 ㎡（图测；报道 5,100 ㎡） | 约 19,230 ㎡（估） | 体育健身中心主馆（A28）+附馆（A29） | 约 7,270 + 3,760 ㎡ | 约 22,060 ㎡（估） |",
        "| 主力学生餐厅 | 第五餐厅（N95） / 第一餐厅（N38） | 约 3,380 / 3,480 ㎡ | 约 6,770 / 10,430 ㎡ | 润园餐厅（A32） / 泽园餐厅（A33） | 约 3,420 / 3,330 ㎡ | 约 10,260 / 9,990 ㎡ |",
        "",
        "---",
        "",
        "## 四、宁波大学主要建筑清单（100 项，严格沿用终版项目复算结果）",
        "",
        "| 编号 | 所在片区 | 功能分区 | 建筑名称 | 具体用途 | 占地面积（㎡，估算/终版净测） | 参考建筑面积 / 备注 |",
        "|---|---|---|---|---|---:|---|",
    ]
    for x in nbu:
        fp = nbu_fp_val(x)
        fp_s = f"约 {fp:,}" if fp else "未单独计（场地/门廊/待核）"
        fc = x.get("final_calc") or {}
        if fc.get("single_gfa"):
            gfa_s = f"官方/项目建面 {int(round(fc['single_gfa'])):,} ㎡"
        elif fc.get("calc_gfa"):
            fl = fc.get("floors_calc") or x.get("floors")
            gfa_s = f"约 {int(round(fc['calc_gfa'])):,} ㎡（估算 {int(fl) if fl else '?'} 层）"
        else:
            gfa_s = fc.get("method") or x.get("notes") or "—"
        if x["id"] == "N36":
            gfa_s += "；报道占地口径约 5,100 ㎡"
        elif x["id"] == "N44":
            gfa_s = "官方项目总建面约 35,400 ㎡（16 层，粗估基底约 2,200 ㎡）"
        elif x["id"] == "N61":
            gfa_s = "官方楼群总建面 75,863 ㎡（项目用地 24,543 ㎡）"
        lines.append(
            f"| {x['id']} | {x['area']} | {CAT_DISPLAY.get(x['cat'], x['cat'])} | **{x['name']}** | {x['uses']} | {fp_s} | {gfa_s} |"
        )

    lines += [
        "",
        "---",
        "",
        "## 五、南京审计大学主要建筑清单（61 项，浦口校区 + 莫愁校区）",
        "",
        "| 编号 | 所在片区 | 功能分区 | 建筑名称 | 具体用途 | 占地面积（㎡，约/估算值） | 参考建筑面积 / 口径说明 |",
        "|---|---|---|---|---|---:|---|",
    ]
    for x in nau_items:
        fp_s = f"约 {x['val']:,}"
        if x["gfa"]:
            gfa_s = f"约 {x['gfa']:,} ㎡（官方参考）；{x['notes']}"
        else:
            gfa_s = f"约 {x['est_gfa']:,} ㎡（估算 {x['floors']} 层）；{x['notes']}"
        lines.append(
            f"| {x['id']} | {x['area']} | {CAT_DISPLAY.get(x['cat'], x['cat'])} | **{x['name']}** | {x['uses']} | {fp_s} | {gfa_s} |"
        )

    lines += [
        "",
        "---",
        "",
        "## 六、两校校园空间布局与功能分区差异对比",
        "",
        "1. **宏观选址与双校区空间结构对比**",
        "   - **宁波大学（滨江平原多区展开 + 远郊海洋分校）**：主校区坐落于宁波甬江北岸开阔平原，被城市主干道**风华路**自然划分为东、西、北三大片区；核心轴线由老校区“大草坪—包氏教学楼群”演进至面向甬江的“真诚图书馆—南大门”新轴线，整体格局大气平展。另于 33.7 km 外滨海新设**梅山校区**，专门承接海洋、海运与食品等重实验、大设施学科。",
        "   - **南京审计大学（老山南麓山水谷地 + 主城历史发源地）**：浦口主校区依老山余脉（龙脉山、梅花山、小南山、小北山）与**润泽湖—半霞池—印月潭—朗溪**水系展开，呈“山环水抱、中心低谷聚核、外围台地围合”的有机山水格局。距浦口东南 13.8 km 的**莫愁校区**坐落于南京鼓楼区莫愁湖畔核心老城区，用地仅约 100 余亩却经 2023 年整体焕新达到约 8 万㎡高密度建面，专注国际化本科、研究生与 MBA 教育。",
        "2. **教学科研分区与学科特性的空间映射**",
        "   - **宁波大学**：作为“双一流”综合性大学，**科研与大型工程/医学实验建筑**是其最鲜明的空间骨架——思禹建工楼、龙赛理科楼、曹光彪科技楼、雅戈尔医学楼群、科创中心以及梅山的船模拖曳水池实验室、甬港同心楼等大尺度科研楼体在主校区三区与梅山校区形成连片科研走廊（索引建筑占地占比高达 **28.1%**）。",
        "   - **南京审计大学**：作为以审计、会计、金融、经管法见长的行业特色型高校，无需巨型工科湿实验厂房，其教学与科研高度凝练于润泽湖核心圈层——北侧**竞慧东西楼**、东岸**竞秀南北楼**、西北**文心/文济楼**、西南**敏达/敏行/敏知楼**及东区**致明/致远/位育/崇实崇仁楼**均尺度适中、步行 5–8 分钟可达，围绕得一图书馆形成紧凑高效的“人文商科学术核”。",
        "3. **生活社区组织模式：传统组团片区 vs “双院制”四大书院环抱**",
        "   - **宁波大学**：学生生活区呈**三大集中片区**分布——主校区东南角**甬江生活区**、风华路北侧**学生二村**及东门公寓，与教学区相对独立分区，跨区通勤主要依靠风华路人行天桥/地铁站与校内干道。",
        "   - **南京审计大学**：以独具特色的**书院制（润园、泽园、澄园、沁园）**重构校园空间——四大书院分别占据浦口校区北、西、西南、东四个外围扇面，每个书院均成套配备宿舍楼群、主力餐厅（润园/泽园/澄园/沁园餐厅）、书院社区空间及专属运动场（润园操场、泽园操场、沁园操场），形成“**四园环湖、生活即育人**”的多中心圈层结构，全校生活类建筑占地占比高达 **57.4%**。",
        "4. **行政与行业特色设施的空间锚点**",
        "   - **宁波大学**：行政办公（安中大楼、黄陈月莉楼）紧邻东区核心教学区与宁大宾馆，周边环绕大量“宁波帮”乡贤捐建的冠名教学文化建筑（包玉刚、包玉书、李达三、曹光彪、林杏琴等），体现浓郁的侨乡捐资助学文化脉络。",
        "   - **南京审计大学**：校本行政中枢（中和楼）位于核心湖区以东，而在浦口校区最南端专门划设**审计署用地**，独立布局对称院落式的**中国共产党审计署党校（审计署审计干部教育学院）教学主楼、国际报告厅及泓园学员公寓**，与紧邻的**体育健身中心（新体育馆）**共同构成极具辨识度的国家级审计干部教育与文体南门户。",
        "",
    ]

    md_path = OUT_DIR / "宁大与南审主要建筑清单与空间对比.md"
    md_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Saved Markdown report: {md_path} ({len(lines)} lines)")


def col_letter(idx):
    s = ""
    n = idx + 1
    while n > 0:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def write_xlsx(nbu, nau):
    """Build a clean, multi-sheet styled OOXML .xlsx workbook using pure Python stdlib."""
    kpi_n = nau["kpi"]["nbu"]
    kpi_a = nau["kpi"]["nau"]
    nau_items = nau["items"]

    # Sheet 1: Overview
    s1 = [
        ["宁波大学与南京审计大学 · 校园面积、密度与功能分区总览", "", "", ""],
        ["指标", "宁波大学（主+梅山，终版口径）", "南京审计大学（浦口+莫愁）", "备注说明"],
        ["校园总用地 · 官方口径（万㎡）", kpi_n["land_wan_official"], kpi_a["land_wan_official"], "宁大 3,117 亩；南审约 1,800 亩"],
        ["校园总用地 · 图内复算（万㎡）", kpi_n["land_wan_map"], kpi_a["land_wan_map"], "南审图内含浦口西北教育预留山地约 15 万㎡"],
        ["主校区图内净用地（万㎡）", kpi_n["main_land_wan"], kpi_a["pukou_land_wan_map"], "宁大主校区 vs 南审浦口校区"],
        ["分校区图内净用地（万㎡）", kpi_n["meishan_land_wan"], kpi_a["mochou_land_wan_map"], "梅山校区（东南 33.7km）vs 莫愁校区（东南 13.8km）"],
        ["建筑总占地 · 净投影（万㎡）", kpi_n["fp_wan_map"], kpi_a["fp_wan_map"], "按终版轮廓扣除内院后合并测算"],
        ["主校区建筑占地（万㎡）", kpi_n["main_fp_wan"], kpi_a["pukou_fp_wan"], "含索引建筑与补绘辅助建筑"],
        ["分校区建筑占地（万㎡）", kpi_n["meishan_fp_wan"], kpi_a["mochou_fp_wan"], "梅山 5.11 万㎡ vs 莫愁 2.18 万㎡"],
        ["总建筑面积估算（万㎡）", kpi_n["gfa_wan_map"], kpi_a["gfa_wan_map"], "优先采用官方单体/项目建面，其余按基底×层数估算"],
        ["建筑覆盖率（%）", kpi_n["coverage_pct_map"], kpi_a["coverage_pct_official"], "宁大按图内净用地，南审按官方 120 万㎡用地"],
        ["估算容积率", kpi_n["far_map"], kpi_a["far_official"], "总建筑面积 / 校园用地"],
        ["等效地上平均层数（层）", kpi_n["eq_floors"], kpi_a["eq_floors"], "总建筑面积 / 总建筑占地"],
        ["建筑清单索引项数", kpi_n["indexed_count"], kpi_a["indexed_count"], "宁大 100 项（主 78 + 梅 22）；南审 61 项（浦 47 + 莫 14）"],
    ]

    # Sheet 2: Category breakdown
    s2 = [
        ["两校七大功能分区建筑占地结构对比（索引建筑统计）", "", "", "", "", "", ""],
        ["功能分区", "宁大项数", "宁大索引占地(㎡)", "宁大占比(%)", "南审项数", "南审索引占地(㎡)", "南审占比(%)"],
    ]
    tot_n = sum(nbu_fp_val(x) or 0 for x in nbu)
    tot_a = sum(x["val"] for x in nau_items)
    for c in CAT_ORDER:
        nl = [x for x in nbu if x["cat"] == c]
        al = [x for x in nau_items if x["cat"] == c]
        nfp = sum(nbu_fp_val(x) or 0 for x in nl)
        afp = sum(x["val"] for x in al)
        s2.append([CAT_DISPLAY[c], len(nl), nfp, round(nfp / tot_n * 100, 1), len(al), afp, round(afp / tot_a * 100, 1)])
    s2.append(["索引合计", len(nbu), tot_n, 100.0, len(nau_items), tot_a, 100.0])

    # Sheet 3: NBU 100 items
    s3 = [
        ["宁波大学主要建筑清单（100 项 · 沿用终版地图复算数据）", "", "", "", "", "", "", "", ""],
        ["编号", "校区/片区", "网格位置", "功能分区", "建筑名称", "具体用途", "终版净占地(㎡)", "估算/官方层数", "参考建筑面积(㎡)", "口径与备注"],
    ]
    for x in nbu:
        fp = nbu_fp_val(x)
        gfa = nbu_gfa_val(x)
        fc = x.get("final_calc") or {}
        cell = "待核" if x["id"] in ("N44", "N62") else (f"梅 {x['cell']}" if x["site"] == "S" else x["cell"])
        s3.append([
            x["id"], x["area"], cell, CAT_DISPLAY.get(x["cat"], x["cat"]), x["name"], x["uses"],
            fp if fp is not None else "",
            fc.get("floors_calc") or x.get("floors") or "",
            gfa if gfa is not None else "",
            (fc.get("method") or "") + ("；" + fc.get("calc_note", "") if fc.get("calc_note") else ""),
        ])

    # Sheet 4: NAU 61 items
    s4 = [
        ["南京审计大学主要建筑清单（61 项 · 浦口校区与莫愁校区）", "", "", "", "", "", "", "", "", ""],
        ["编号", "校区/片区", "网格位置", "功能分区", "建筑名称", "具体用途", "占地估算(㎡)", "估算层数", "参考建筑面积(㎡)", "测绘依据与备注"],
    ]
    for x in nau_items:
        s4.append([
            x["id"], x["area"], x["cell"], CAT_DISPLAY.get(x["cat"], x["cat"]), x["name"], x["uses"],
            x["val"], x["floors"], x["est_gfa"], f"{x['gfabasis']}；{x['notes']}",
        ])

    sheets = [
        ("总览与密度对比", s1, [28, 22, 22, 42]),
        ("功能分区结构对比", s2, [16, 12, 18, 14, 12, 18, 14]),
        ("宁波大学建筑清单(100项)", s3, [8, 14, 10, 13, 28, 44, 15, 13, 16, 40]),
        ("南京审计大学建筑清单(61项)", s4, [8, 18, 10, 13, 30, 46, 15, 11, 16, 42]),
    ]

    def build_sheet_xml(rows, widths):
        cols_xml = "".join(f'<col min="{i+1}" max="{i+1}" width="{w}" customWidth="1"/>' for i, w in enumerate(widths))
        body = []
        for r_idx, row in enumerate(rows, 1):
            style = "1" if r_idx == 1 else ("2" if r_idx == 2 else "3")
            ht = ' ht="26" customHeight="1"' if r_idx == 1 else (' ht="22" customHeight="1"' if r_idx == 2 else "")
            cells = []
            for c_idx, val in enumerate(row):
                ref = f"{col_letter(c_idx)}{r_idx}"
                if isinstance(val, (int, float)) and not isinstance(val, bool):
                    st = "4" if style == "3" else style
                    cells.append(f'<c r="{ref}" s="{st}"><v>{val}</v></c>')
                else:
                    sval = escape(str(val))
                    cells.append(f'<c r="{ref}" t="inlineStr" s="{style}"><is><t>{sval}</t></is></c>')
            body.append(f'<row r="{r_idx}"{ht}>{"".join(cells)}</row>')
        merge = f'<mergeCells count="1"><mergeCell ref="A1:{col_letter(len(widths)-1)}1"/></mergeCells>'
        return (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            f'<cols>{cols_xml}</cols><sheetData>{"".join(body)}</sheetData>{merge}</worksheet>'
        )

    styles_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <fonts count="4">
    <font><sz val="10"/><name val="PingFang SC"/></font>
    <font><b/><sz val="13"/><color rgb="FF1C2A35"/><name val="PingFang SC"/></font>
    <font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="PingFang SC"/></font>
    <font><sz val="10"/><color rgb="FF1C2A35"/><name val="PingFang SC"/></font>
  </fonts>
  <fills count="4">
    <fill><patternFill patternType="none"/></fill>
    <fill><patternFill patternType="gray125"/></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFF0ECE2"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FF1D6965"/></patternFill></fill>
  </fills>
  <borders count="2">
    <border><left/><right/><top/><bottom/><diagonal/></border>
    <border><left style="thin"><color rgb="FFD8D2C6"/></left><right style="thin"><color rgb="FFD8D2C6"/></right><top style="thin"><color rgb="FFD8D2C6"/></top><bottom style="thin"><color rgb="FFD8D2C6"/></bottom><diagonal/></border>
  </borders>
  <cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
  <cellXfs count="5">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
    <xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="center"/></xf>
    <xf numFmtId="0" fontId="2" fillId="3" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="center" wrapText="1"/></xf>
    <xf numFmtId="0" fontId="3" fillId="0" borderId="1" xfId="0" applyFont="1" applyBorder="1" applyAlignment="1"><alignment vertical="center" wrapText="1"/></xf>
    <xf numFmtId="3" fontId="3" fillId="0" borderId="1" xfId="0" applyFont="1" applyBorder="1" applyNumberFormat="1" applyAlignment="1"><alignment horizontal="right" vertical="center"/></xf>
  </cellXfs>
</styleSheet>"""

    ct_overrides = "".join(
        f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        for i in range(1, len(sheets) + 1)
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        f'{ct_overrides}</Types>'
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        '</Relationships>'
    )
    wb_sheets = "".join(
        f'<sheet name="{escape(nm)}" sheetId="{i}" r:id="rId{i}"/>'
        for i, (nm, _, _) in enumerate(sheets, 1)
    )
    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets>{wb_sheets}</sheets></workbook>'
    )
    wb_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + "".join(
            f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>'
            for i in range(1, len(sheets) + 1)
        )
        + f'<Relationship Id="rId{len(sheets)+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        + "</Relationships>"
    )

    xlsx_path = OUT_DIR / "宁大与南审主要建筑对比与面积测算.xlsx"
    with zipfile.ZipFile(xlsx_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", root_rels)
        z.writestr("xl/workbook.xml", workbook_xml)
        z.writestr("xl/_rels/workbook.xml.rels", wb_rels)
        z.writestr("xl/styles.xml", styles_xml)
        for i, (_, rows, widths) in enumerate(sheets, 1):
            z.writestr(f"xl/worksheets/sheet{i}.xml", build_sheet_xml(rows, widths))
    print(f"Saved Excel workbook: {xlsx_path} ({xlsx_path.stat().st_size:,} bytes)")


def main():
    nbu = json.loads((ROOT / "nbu_final.json").read_text(encoding="utf-8"))
    nau = json.loads((ROOT / "nau_final.json").read_text(encoding="utf-8"))
    write_markdown(nbu, nau)
    write_xlsx(nbu, nau)


if __name__ == "__main__":
    main()
