#!/usr/bin/env python3
"""Generate:
1. Multi-sheet formatted Excel workbook: 曼大与匹兹堡双校主要建筑与空间指标对照.xlsx
2. Complete Markdown analytical report: 曼大与匹兹堡双校校园建筑清单与空间布局对比报告.md
"""
import json
import os
import zipfile

BASE = "/Users/zhangqiyue/Desktop/room/pittsburgh_manchester_work"
OUT_DIR = "/Users/zhangqiyue/Desktop/room/output/曼大与匹兹堡双校校园对比_终版"
os.makedirs(OUT_DIR, exist_ok=True)

DATA = json.load(open(os.path.join(BASE, "three_schools_data.json"), encoding="utf-8"))
META = DATA["school_meta"]
MACRO = DATA["macro"]
ITEMS = DATA["items"]

SCHOOL_ORDER = ["UOM", "PITT", "CMU"]
CAT_ORDER = ["教学", "科研", "行政", "生活", "体育", "文博", "医疗"]
CAT_LABEL = {
    "教学": "教学",
    "科研": "科研",
    "行政": "行政",
    "生活": "生活及活动",
    "体育": "体育",
    "文博": "图书及文化",
    "医疗": "医疗及医学",
}

by_school = {sk: [x for x in ITEMS if x["school"] == sk] for sk in SCHOOL_ORDER}

pgh_own = MACRO["PITT"]["n_own"] + MACRO["CMU"]["n_own"]
pgh_land = round(MACRO["PITT"]["land_w"] + MACRO["CMU"]["land_w"], 2)
pgh_fp = MACRO["PITT"]["fp_list"] + MACRO["CMU"]["fp_list"]
pgh_gfa = MACRO["PITT"]["gfa_tot"] + MACRO["CMU"]["gfa_tot"]

# ==============================================================================
# 1. PURE-PYTHON MULTI-SHEET FORMATTED EXCEL WORKBOOK (.xlsx)
# ==============================================================================
def write_xlsx(path, sheets):
    def col_letter(idx):
        s = ""
        idx += 1
        while idx:
            idx, rem = divmod(idx - 1, 26)
            s = chr(65 + rem) + s
        return s

    def xesc(v):
        return (str(v).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                .replace('"', "&quot;").replace("\x0b", " ").replace("\x0c", " "))

    ss, ss_map = [], {}
    def get_ss(text):
        t = str(text)
        if t not in ss_map:
            ss_map[t] = len(ss)
            ss.append(t)
        return ss_map[t]

    sheet_xmls = []
    for sh_name, rows, col_widths in sheets:
        cols_xml = "".join(f'<col min="{i+1}" max="{i+1}" width="{w}" customWidth="1"/>' for i, w in enumerate(col_widths))
        rows_xml = []
        for r_idx, row in enumerate(rows):
            r_num = r_idx + 1
            ht = ' ht="25" customHeight="1"' if r_idx == 0 else ""
            cells_xml = []
            for c_idx, val in enumerate(row):
                ref = f"{col_letter(c_idx)}{r_num}"
                is_header = (r_idx == 0)
                if val is None or val == "":
                    cells_xml.append(f'<c r="{ref}" s="{1 if is_header else 0}"/>')
                elif isinstance(val, (int, float)) and not isinstance(val, bool) and not is_header:
                    cells_xml.append(f'<c r="{ref}" s="{3 if isinstance(val, float) else 2}"><v>{val}</v></c>')
                else:
                    cells_xml.append(f'<c r="{ref}" t="s" s="{1 if is_header else 4}"><v>{get_ss(val)}</v></c>')
            rows_xml.append(f'<row r="{r_num}"{ht}>{"".join(cells_xml)}</row>')
        last_col = col_letter(len(col_widths) - 1)
        s_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>'
            '<sheetFormatPr defaultRowHeight="18"/>'
            f'<cols>{cols_xml}</cols><sheetData>{"".join(rows_xml)}</sheetData>'
            f'<autoFilter ref="A1:{last_col}{len(rows)}"/></worksheet>'
        )
        sheet_xmls.append((sh_name, s_xml))

    styles_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <numFmts count="2"><numFmt numFmtId="164" formatCode="#,##0"/><numFmt numFmtId="165" formatCode="0.00"/></numFmt></numFmts>
  <fonts count="2"><font><sz val="10"/><name val="PingFang SC"/></font><font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="PingFang SC"/></font></fonts>
  <fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF1C2A35"/></patternFill></fill></fills>
  <borders count="2"><border><left/><right/><top/><bottom/><diagonal/></border><border><left style="thin"><color rgb="FFD3CCC0"/></left><right style="thin"><color rgb="FFD3CCC0"/></right><top style="thin"><color rgb="FFD3CCC0"/></top><bottom style="thin"><color rgb="FFD3CCC0"/></bottom></border></borders>
  <cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
  <cellXfs count="5">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0"><alignment vertical="center"/></xf>
    <xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyAlignment="1"><alignment horizontal="center" vertical="center" wrapText="1"/></xf>
    <xf numFmtId="164" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyAlignment="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="165" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyAlignment="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyAlignment="1"><alignment vertical="center" wrapText="1"/></xf>
  </cellXfs>
</styleSheet>"""
    # Fix accidental extra </numFmt> tag if any
    styles_xml = styles_xml.replace("</numFmt></numFmts>", "</numFmts>")
    ss_items = "".join(f"<si><t>{xesc(s)}</t></si>" for s in ss)
    shared_xml = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" count="{len(ss)}" uniqueCount="{len(ss)}">{ss_items}</sst>'
    wb_sheets = "".join(f'<sheet name="{xesc(nm)}" sheetId="{i+1}" r:id="rId{i+1}"/>' for i, (nm, _) in enumerate(sheet_xmls))
    wb_xml = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>{wb_sheets}</sheets></workbook>'
    rels_items = "".join(f'<Relationship Id="rId{i+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i+1}.xml"/>' for i in range(len(sheet_xmls)))
    wb_rels = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{rels_items}<Relationship Id="rId{len(sheet_xmls)+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/><Relationship Id="rId{len(sheet_xmls)+2}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/sharedStrings" Target="sharedStrings.xml"/></Relationships>'
    root_rels = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>'
    ct_sheets = "".join(f'<Override PartName="/xl/worksheets/sheet{i+1}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' for i in range(len(sheet_xmls)))
    content_types = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/><Override PartName="/xl/sharedStrings.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/>{ct_sheets}</Types>'
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("xl/workbook.xml", wb_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels)
        zf.writestr("xl/styles.xml", styles_xml)
        zf.writestr("xl/sharedStrings.xml", shared_xml)
        for i, (_, s_xml) in enumerate(sheet_xmls):
            zf.writestr(f"xl/worksheets/sheet{i+1}.xml", s_xml)

# Sheet 1: Macro summary
sh1 = [["所属板块", "高校名称", "主清单校有项数", "核心校园用地 (万㎡)", "清单建筑占地 (㎡)", "总建筑占地 (万㎡)", "估算总建筑面积 (万㎡)", "建筑覆盖率 (%)", "估算容积率 (FAR)", "等效地上层数", "用地与核算口径说明"]]
for sk in SCHOOL_ORDER:
    m = MACRO[sk]
    sh1.append([META[sk]["panel"], f"{META[sk]['name']} ({sk})", m["n_own"], m["land_w"], m["fp_list"], m["fp_w"], m["gfa_w"], m["cov"], m["far"], m["floors"], m["note_land"]])
sh1.append([
    "板块合计", "匹兹堡双校板块合计 (Pitt + CMU)", pgh_own, pgh_land, pgh_fp,
    round(pgh_fp/1e4, 2), round(pgh_gfa/1e4, 2),
    round(pgh_fp/(pgh_land*1e4)*100, 1), round(pgh_gfa/(pgh_land*1e4), 2), round(pgh_gfa/pgh_fp, 1),
    "奥克兰—松鼠山毗邻双校核心校产净地与现用校有基底加总（不含 4 座 UPMC 合作医院及 CMU 在建 RKM 科学大楼）"
])

# Sheet 2: 7-Category breakdown
sh2 = [["功能分区", "曼大项数", "曼大占地(㎡)", "曼大占比", "匹大项数", "匹大占地(㎡)", "匹大占比", "CMU项数", "CMU占地(㎡)", "CMU占比", "板块合计占地(㎡)", "板块合计占比"]]
for c in CAT_ORDER:
    u_c = MACRO["UOM"]["cats"][c]
    p_c = MACRO["PITT"]["cats"][c]
    c_c = MACRO["CMU"]["cats"][c]
    comb_fp = p_c["fp"] + c_c["fp"]
    comb_pct = round(comb_fp / pgh_fp * 100, 1)
    sh2.append([
        CAT_LABEL[c],
        u_c["n"], u_c["fp"], f"{u_c['pct']}%",
        p_c["n"], p_c["fp"], f"{p_c['pct']}%",
        c_c["n"], c_c["fp"], f"{c_c['pct']}%",
        comb_fp, f"{comb_pct}%"
    ])
sh2.append([
    "校有主体合计",
    MACRO["UOM"]["n_own"], MACRO["UOM"]["fp_list"], "100.0%",
    MACRO["PITT"]["n_own"], MACRO["PITT"]["fp_list"], "100.0%",
    MACRO["CMU"]["n_own"], MACRO["CMU"]["fp_list"], "100.0%",
    pgh_fp, "100.0%"
])

def build_bld_sheet(items_list):
    rows = [["编号", "所属板块", "高校", "官方代码/校图号", "图幅网格", "片区", "功能分区", "建筑名称（英文）", "建筑中文名", "具体用途", "实际占地估算 (㎡)", "占地口径", "估算层数", "参考建筑面积 (㎡)", "建筑面积口径/说明"]]
    for r in items_list:
        sk = r["school"]
        gfa_v = r.get("gfa") or ""
        gfa_b = r.get("gfabasis") or (f"未公开（约 {r.get('floors','')} 层）" if r.get("floors") else "未公开")
        rows.append([
            r["id"], META[sk]["panel"], META[sk]["short"], r.get("num",""), r.get("cell",""),
            r.get("area",""), CAT_LABEL[r["cat"]], r["name"], r.get("name_cn", r["name"]),
            r["uses"], r["val"], f"约/估算（{r.get('fbasis','开放图估算')}）",
            r.get("floors",""), gfa_v, gfa_b
        ])
    return rows

W_BLD = [8, 16, 16, 12, 10, 15, 12, 38, 28, 50, 15, 18, 10, 16, 38]
xlsx_path = os.path.join(OUT_DIR, "曼大与匹兹堡双校主要建筑与空间指标对照.xlsx")
write_xlsx(xlsx_path, [
    ("三校宏观空间指标总表", sh1, [16, 30, 13, 15, 15, 15, 17, 13, 14, 12, 56]),
    ("七大功能分区占地对照", sh2, [14, 10, 13, 10, 10, 13, 10, 10, 13, 10, 16, 12]),
    ("曼大清单(84项)", build_bld_sheet(by_school["UOM"]), W_BLD),
    ("板块_匹大清单(79项)", build_bld_sheet(by_school["PITT"]), W_BLD),
    ("板块_CMU清单(59项)", build_bld_sheet(by_school["CMU"]), W_BLD),
    ("三校全量总清单(222项)", build_bld_sheet(ITEMS), W_BLD),
])
print(f"Saved Excel workbook: {xlsx_path} ({os.path.getsize(xlsx_path):,} bytes)")

# ==============================================================================
# 2. COMPREHENSIVE MARKDOWN ANALYTICAL REPORT
# ==============================================================================
md = [
    "# 曼彻斯特大学与板块（匹兹堡大学 + 卡内基梅隆大学）主要建筑清单、占地测算与校园空间布局对比报告",
    "",
    "2026 年 12 月 29 日　｜　依据曼彻斯特大学前次终版项目测量（2026.10 校图）、匹兹堡大学（University of Pittsburgh）官方奥克兰校园地图（`upittcampusmap.pdf`）与 Institutional Master Plan / Fact Book、卡内基梅隆大学（Carnegie Mellon University）官方 2025.08 校园地图（`campus-map.pdf`）与 CDFD 设施台账，以及 OpenStreetMap WGS84 建筑闭合轮廓实测整理",
    "",
    "---",
    "",
    "## 一、三校与双板块宏观空间指标及功能分区对比总览",
    "",
    "### 1.1 三校核心校园空间指标汇总（同口径对照）",
    "",
    "| 所属板块 | 高校名称 | 主清单校有项数 | 核心校园用地 (万㎡) | 清单建筑占地估算 (㎡) | 总建筑占地 (万㎡) | 估算总建面 GFA (万㎡) | 建筑覆盖率 | 估算容积率 (FAR) | 等效地上层数 |",
    "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
]
for sk in SCHOOL_ORDER:
    m = MACRO[sk]
    md.append(f"| {META[sk]['panel']} | **{META[sk]['name']}（{sk}）** | {m['n_own']} | 约 {m['land_w']:.2f} | 约 {m['fp_list']:,} | 约 {m['fp_w']:.2f} | 约 {m['gfa_w']:.2f} | 约 {m['cov']:.1f}% | 约 {m['far']:.2f} | 约 {m['floors']:.1f} 层 |")

md += [
    f"| **板块合计** | **奥克兰—松鼠山双校（Pitt + CMU）** | **{pgh_own}** | **约 {pgh_land:.2f}** | **约 {pgh_fp:,}** | **约 {pgh_fp/1e4:.2f}** | **约 {pgh_gfa/1e4:.2f}** | **约 {pgh_fp/(pgh_land*1e4)*100:.1f}%** | **约 {pgh_gfa/(pgh_land*1e4):.2f}** | **约 {pgh_gfa/pgh_fp:.1f} 层** |",
    "",
    "> **测算口径、估算说明与官方总量交叉核验**：",
    "> 1. **曼彻斯特大学（UoM）**：完全沿用前次终版项目测量结果（84 项清单占地 225,180 ㎡，市区四大片区用地 89.04 万㎡、总基底 24.71 万㎡、总建面 101.44 万㎡，对应 HESA 官方 GIA 逾 88.7 万㎡）。",
    "> 2. **匹兹堡双校单体基底（约/估算值）**：匹大与 CMU 官方均未向公众逐栋发布单体精确占地面积（footprint）台账。本文对两校全部 138 项（匹大 75 项现用校有主体 + 4 项 UPMC 合作教学医院；CMU 58 项现用校有主体 + 1 项在建 RKM 科学大楼）均基于 **OpenStreetMap WGS84 闭合建筑轮廓（已扣内院并经 0.5 米网格并集去重，严格核验 201 个多边形零重叠、零重复计数）**，以椭球局部投影鞋带公式精确测算并取整至 10 ㎡，均注明为 **约/估算值（开放图估算）**。",
    "> 3. **权属边界清晰切分（零双计）**：匹大官方校图东缘标注了 **梅隆研究所（Mellon Institute）** 与 **兰德大楼（Rand Building）**，因两栋校产实属 CMU（梅隆所内设两校共建之匹兹堡超算中心 PSC），本文统一归入 CMU 名下，避免跨校重复计数；**卡内基自然历史/艺术博物馆与总图书馆、菲普斯温室植物园、士兵水手纪念馆** 作为奥克兰市政公共文化地标单独淡石色渲染，不计入两校自有面积；**UPMC 四大教学医院**（长老会、蒙特菲奥里、西部精神病院、福克临床与眼耳所，合计基底 42,320 ㎡）单列为合作医疗机构（斜线标示），不计入匹大校有主体合计。",
    "> 4. **建筑面积（GFA）与官方总量交叉核验**：优先采用官方公开单体 GSF（1 sq ft = 0.092903 ㎡）——如 **匹大**（Posvar 744,695 sq ft / 69,184 ㎡、Cathedral of Learning 616,348 sq ft / 57,260 ㎡、Petersen Events Center 430,000 sq ft / 39,948 ㎡、Benedum 419,000 sq ft / 38,926 ㎡、Public Health 337,000 sq ft / 31,308 ㎡、BST3 330,000 sq ft / 30,658 ㎡、Campus Rec & Wellness 270,000 sq ft / 25,084 ㎡、Sennott Sq 248,000 sq ft / 23,040 ㎡、Victory Heights 240,000 sq ft / 22,297 ㎡、Hillman 240,000 sq ft / 22,297 ㎡、Nordenberg 200,000 sq ft / 18,581 ㎡、Chevron 181,331 sq ft / 16,846 ㎡、William Pitt Union 174,000 sq ft / 16,165 ㎡；75 栋核心楼估算总建面 **109.31 万㎡** / 1,177 万 sq ft，占匹大奥克兰核心规划存量 1,370 万 sq ft 约 86%）；**CMU**（Mellon Institute 351,216 GSF / 32,629 ㎡、Tepper 315,000 sq ft / 29,264 ㎡、Wean 295,000 GSF / 27,406 ㎡、Baker+Porter 281,000 GSF / 26,105 ㎡、Gates-Hillman 217,000 sq ft / 20,160 ㎡、Doherty 216,656 GSF / 20,128 ㎡、Newell-Simon 162,000 GSF / 15,050 ㎡、Highmark 160,000 sq ft / 14,864 ㎡、Scott 120,000 sq ft / 11,148 ㎡、Hamerschlag 114,881 GSF / 10,673 ㎡、TCS 89,000 sq ft / 8,268 ㎡、新 Scaife 85,000 sq ft / 7,897 ㎡、Warner 45,823 GSF / 4,257 ㎡、ANSYS 36,000 GSF / 3,345 ㎡；58 栋现用核心楼估算总建面 **56.10 万㎡** / 604 万 GSF，与 CMU 官方 Factbook 公布的 550–640 万 GSF 吻合度极高）。",
    "",
    "### 1.2 三校七大功能分区占地结构明细对照（清单校有主体，单位：㎡）",
    "",
    "| 功能分区 | 曼大 (UoM) | 曼大占比 | 匹大 (Pitt) | 匹大占比 | CMU | CMU占比 | 板块合计 (Pitt+CMU) | 板块占比 |",
    "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
]
for c in CAT_ORDER:
    u = MACRO["UOM"]["cats"][c]
    p = MACRO["PITT"]["cats"][c]
    cm = MACRO["CMU"]["cats"][c]
    comb_fp = p["fp"] + cm["fp"]
    comb_pct = round(comb_fp / pgh_fp * 100, 1)
    md.append(f"| **{CAT_LABEL[c]}** | {u['fp']:,} | {u['pct']:.1f}% | {p['fp']:,} | {p['pct']:.1f}% | {cm['fp']:,} | {cm['pct']:.1f}% | **{comb_fp:,}** | **{comb_pct:.1f}%** |")
md.append(f"| **校有主体合计** | **{MACRO['UOM']['fp_list']:,}** | **100.0%** | **{MACRO['PITT']['fp_list']:,}** | **100.0%** | **{MACRO['CMU']['fp_list']:,}** | **100.0%** | **{pgh_fp:,}** | **100.0%** |")
md += [
    "",
    "> *注：为与曼大终版项目保持严格一致并完整呈现三校学科特色，沿用七类标准功能色系（涵盖题目要求的**教学、科研、行政、生活及活动、体育**五大基础功能，并单列**图书及文化**与**医疗及医学**两类高校标志功能）。*",
    "",
    "---",
    "",
]

def emit_school_table(sec_title, sk, include_cn=True):
    rows = by_school[sk]
    md.append(f"## {sec_title}（共 {len(rows)} 项）")
    md.append("")
    if include_cn:
        md.append("| 编号 | 代码 | 网格 | 片区 | 功能分区 | 建筑名称（中英文） | 具体用途 | 占地面积估算 (㎡) | 参考建筑面积 / 口径 |")
        md.append("|---|---|---|---|---|---|---|---:|---|")
        for r in rows:
            md.append(f"| {r['id']} | {r.get('num','')} | {r.get('cell','')} | {r['area']} | {CAT_LABEL[r['cat']]} | {r['name']}（{r['name_cn']}） | {r['uses']} | 约 {r['val']:,}（{r['fbasis']}） | 约 {r['gfa']:,} ㎡（{r['gfabasis']}） |")
    else:
        md.append("| 编号 | 校图号 | 片区 | 功能分区 | 建筑名称 | 具体用途 | 占地面积估算 (㎡) | 参考建面 / 口径说明 |")
        md.append("|---|---|---|---|---|---|---:|---|")
        for r in rows:
            gfa_s = f"{r['gfa']:,} ㎡（{r['gfabasis']}）" if r.get("gfa") else f"未公开（约 {r.get('floors','')} 层）"
            md.append(f"| {r['id']} | {r.get('num','')} | {r['area']} | {CAT_LABEL[r['cat']]} | {r['name']} | {r['uses']} | 约 {r['val']:,}（{r.get('fbasis','估算')}） | {gfa_s} |")
    md.append("")
    md.append("---")
    md.append("")

emit_school_table("二、曼彻斯特大学主要建筑清单（沿用终版项目测量）", "UOM", include_cn=False)
emit_school_table("三、板块 · 匹兹堡大学（University of Pittsburgh，奥克兰主校区）主要建筑清单", "PITT", include_cn=True)
emit_school_table("四、板块 · 卡内基梅隆大学（Carnegie Mellon University，匹兹堡主校区）主要建筑清单", "CMU", include_cn=True)

md += [
    "## 五、三校校园空间布局与功能分区差异深度对比",
    "",
    "### 1. 宏观尺度与空间格局：单轴都市全科廊道 vs. 地形塑形的双校毗邻超级板块",
    "- **曼彻斯特大学（沿牛津路延展的平坦线性都市单轴，用地 89.04 万㎡，FAR ≈ 1.12）**：曼大坐落于曼彻斯特中心区以南平坦的牛津路（Oxford Road）干道两侧，主轴南北纵贯近 2 公里，通过中低层连片建筑（覆盖率 27.8%、等效 4.1 层）有序铺开工程、理化、人文、商学、医学与文博功能，并将大规模本科宿舍与室外运动场外置至 2.8 公里外法洛菲尔德飞地（28.9 万㎡）。单校用地规模显著大于匹大（53.42 万㎡）或 CMU（57.87 万㎡），但明显小于匹大+CMU 合并板块（**111.29 万㎡**）。",
    "- **匹兹堡大学（阿巴拉契亚坡地上的三级立体城市校园，用地 53.42 万㎡，FAR ≈ 2.05）**：匹大奥克兰校园在三校中**密度最高、高差最剧烈**——其以仅相当于曼大 60% 的净用地，承载了与曼大相当的建筑基底（**23.11 万㎡**）与更高的总建面（**109.31 万㎡**），建筑覆盖率达 **43.3%**，容积率飙升至 **2.05**（约为曼大 1.8 倍、CMU 2.1 倍）。空间上顺应奥克兰山坡自然分化出清晰的三级台地：**下校区**（第五大道与福布斯大道交汇平坦区）以 42 层“学习大教堂”（Cathedral of Learning）为垂直纪念碑轴心，集聚文理、社科、法商、希尔曼主馆与利奇菲尔德宿舍三塔；**中校区**（山腰斜坡）由 Benedum 工程、Chevron 化学与 2025 年新建 9 层 Rec & Wellness 体育健康大楼过渡至庞大的健康科学医学高地；**上校区**（山顶高地）则展开巨型 NCAA 一级体育堡垒与高年级宿舍群。",
    "- **卡内基梅隆大学（经典 Beaux-Arts 双轴绿廊 + 峡谷理工集聚，用地 57.87 万㎡，FAR ≈ 0.97）**：CMU 在三校中**空间最疏朗、礼仪感最纯正**（覆盖率 25.7%、等效 3.8 层、FAR 0.97）。建筑大师 Henry Hornbostel 奠定的十字正交绿轴——东西向 **The Mall**（北侧 Doherty、南侧 Baker/Porter 与 Hunt 图书馆）与南北向 **The Cut**（西侧 Gates/Purnell、东侧 Cohon 大学中心、南端 CFA 美术学院）——构成了极具识别度的经典学院派核心；其西侧顺应边界街铁路峡谷（Junction Hollow）垂直嵌入 Scott、Roberts、Hamerschlag、新 Scaife、ANSYS 等前沿工科实验室，北侧跨越福布斯大道以泰珀商学院（Tepper Quad）与克雷格街科技走廊（TCS、RKM 在建、SEI、梅隆研究所）向匹大方向无缝对接。",
    "",
    "### 2. 功能分区结构性反差：全科均衡 vs. “体育+医学双峰” vs. “理工+住宿高占比”",
    "- **教学与科研核心**：三校均以教研为基底，但结构迥异。曼大**教学（30.8%）+ 科研（25.9%）达 56.7%**，科研基底独立建楼比例高（石墨烯、生物技术、光子/数学等）；CMU **教学（29.5%）+ 科研（18.9%）达 48.4%**，高度聚焦计算机、机器人、工程与商艺，单栋大跨体量如 Gates-Hillman、Newell-Simon、Wean、Mellon Institute 形成全球罕见的 AI/工程密度；匹大表面上传统“教学+科研”占 28.2%，实则大量科研深度融入 **医疗及医学（12.6%）** 与毗邻的 **UPMC 合作医院体系**，三者相加达 **40.8%**（若计 UPMC 合作医院则医学科研体量遥遥领先）。",
    "- **体育设施的悬殊对比（美式 NCAA D1 大学 vs. 英国与理工强校）**：这是同比例平面图上最具视觉冲击力的差异。匹大在山顶上校区与中校区铺开了高达 **66,440 ㎡（占比 28.8%）** 的校有室内体育建筑群——Petersen 万人篮球馆（16,680 ㎡）、Trees Hall（11,260 ㎡）、气膜运动穹顶（11,190 ㎡）、2025–2026 落成的 Victory Heights 竞技馆（9,880 ㎡）、Cost 室内草坪馆（6,920 ㎡）、Fitzgerald 体育馆（5,700 ㎡）与 9 层 Rec & Wellness 中心（4,810 ㎡），其体育基底面积是**曼大（13,750 ㎡，6.1%）的 4.8 倍**，更是 **CMU（7,690 ㎡，5.2%，含 2024 年新启用的 Highmark 体育健康中心）的 8.6 倍**！",
    "- **医疗与医学的极端分化**：**匹大**坐拥 7 大自有健康科学大楼（29,070 ㎡，12.6%：医学院 Scaife、口腔/药学 Salk、公共卫生、护理 Victoria、新建 SHRS、Forbes Tower、Medical Arts）以及 4 座无缝咬合的 **UPMC 合作教学医院**（长老会、蒙特菲奥里、西部精神病院、福克临床，合计基底 **42,320 ㎡**），形成全美顶级的“校医一体超级学术医疗中心”；**曼大**拥有 16,900 ㎡（7.5%）校有医学楼（Stopford、牙科医院等）并南邻曼彻斯特皇家医院（MRI）；**CMU** 则完全不设医学院（医疗占比 **0.0%**），将 100% 空间资源集中于计算、工程、理学、商学、公共政策与表演艺术。",
    "- **生活住宿与校园边界**：**CMU** 校内生活及活动基底占比高达 **28.2%（42,010 ㎡）**（三校最高），从中心的 Cohon 大学中心向东（Resnik/Donner/Boss/McGill/Forbes Beeler/Margaret Morrison）与向北（Morewood/Stever/Mudge/Greek Quad/Fifth & Clyde/Fairfax）形成环抱式步行居住圈，实现极高的本科校内住宿率；**匹大**同样在主校区内紧凑嵌入 **40,440 ㎡（17.5%）** 高层及花园宿舍（Litchfield 三塔、Schenley Quad、Nordenberg、Sutherland、Bouquet Gardens 等），与奥克兰城市社区街坊高度融合；**曼大**主校区内生活设施占 **14.4%（32,360 ㎡）**，大量本科宿舍则分散于 2.8 公里外法洛菲尔德飞地。",
    "",
    "### 3. 匹兹堡双校“板块”的无缝互补与协同效应",
    "- 在严格 **1 : 8 000** 并排对照图上，匹大与 CMU 组成的“**奥克兰—松鼠山板块**”东西绵延仅 **2.46 公里**（比曼大牛津路单轴略长，但双校基底之和达 **37.99 万㎡**、总建面达 **165.41 万㎡**，分别达到曼大单校的 **1.54 倍与 1.63 倍**）。",
    "- 更具战略价值的是两校在**空间接缝与学科生态上的极致互补**：两校在南贝尔菲尔德大道—克雷格街—梅隆研究所—卡内基自然历史/艺术博物馆与总图书馆一线完全零缝隙拼合（CMU 梅隆研究所与匹大 Bellefield Hall 仅隔一条马路，直线距离不足 40 米；两校共建的匹兹堡超级计算中心 PSC 与神经认知/医学 AI 联合项目即扎根于此），并共享南侧 456 英亩的**申利公园（Schenley Park）**与**菲普斯温室植物园**作为巨型公共绿肺。**匹大提供世界一流的临床医学、公共卫生、生物医药、人文法学与大型公共体育场馆，CMU 提供世界顶尖的人工智能、机器人、计算机、工程、商科与艺术设计**——两者叠加既避免重复建设，又共同铸就了北美极具竞争力的双校联合科技创新极核。",
    "",
    "---",
    "",
    "## 六、本套终版产出文件清单",
    "",
    "- **交互式三校同比例电子地图集**：`曼大与匹兹堡双校校园平面地图对比_终版.html`（支持双板块 1:8,000 同步缩放、匹大/CMU 1:4,000 核心详图、1:1 米制轮廓整体/单校拖拽叠合、3 校 + 7 类功能筛选与 222 项全库检索）",
    "- **A2 横向三页严格比例印刷图册**：`曼大与匹兹堡双校校园平面地图对比_终版.pdf`",
    "- **高分辨率 4K 平面对比图（3 张）**：",
    "  - `曼大与匹兹堡双校校园平面对比_01_同比例双板块主图.png`（严格 1:8,000：曼大 ｜ 板块：匹兹堡大学 + 卡内基梅隆大学 并排对照）",
    "  - `曼大与匹兹堡双校校园平面对比_02_匹大与CMU核心放大与汇总.png`（严格 1:4,000 匹大与 CMU 核心 2× 详图 + 曼大远郊分图 + 三校七类分区与宏观指标总表）",
    "  - `曼大与匹兹堡双校校园平面对比_03_三校全建筑分类索引.png`（三校 222 项全建筑颜色网格索引总览）",
    "- **结构化多表对照数据簿**：`曼大与匹兹堡双校主要建筑与空间指标对照.xlsx`（6 个格式化工作表）",
    "- **完整建筑清单与空间对比报告**：`曼大与匹兹堡双校校园建筑清单与空间布局对比报告.md`",
]

md_path = os.path.join(OUT_DIR, "曼大与匹兹堡双校校园建筑清单与空间布局对比报告.md")
with open(md_path, "w", encoding="utf-8") as f:
    f.write("\n".join(md) + "\n")
print(f"Saved Markdown report: {md_path} ({os.path.getsize(md_path):,} bytes)")
