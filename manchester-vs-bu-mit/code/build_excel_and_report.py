#!/usr/bin/env python3
"""Generate:
1. Multi-sheet formatted Excel workbook: 曼大与波士顿双校主要建筑与空间指标对照.xlsx
2. Complete Markdown analytical report: 曼大与波士顿双校校园建筑清单与空间布局对比报告.md
"""
import json
import os
import zipfile

BASE = "/Users/zhangqiyue/Desktop/room/boston_manchester_work"
OUT_DIR = "/Users/zhangqiyue/Desktop/room/output/曼大与波士顿双校校园对比_终版"
os.makedirs(OUT_DIR, exist_ok=True)

DATA = json.load(open(os.path.join(BASE, "three_schools_data.json"), encoding="utf-8"))
META = DATA["school_meta"]
MACRO = DATA["macro"]
ITEMS = DATA["items"]

SCHOOL_ORDER = ["UOM", "BU", "MIT"]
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

bos_own = MACRO["BU"]["n_own"] + MACRO["MIT"]["n_own"]
bos_land = round(MACRO["BU"]["land_w"] + MACRO["MIT"]["land_w"], 2)
bos_fp = MACRO["BU"]["fp_list"] + MACRO["MIT"]["fp_list"]
bos_gfa = MACRO["BU"]["gfa_tot"] + MACRO["MIT"]["gfa_tot"]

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
  <numFmts count="2"><numFmt numFmtId="164" formatCode="#,##0"/><numFmt numFmtId="165" formatCode="0.00"/></numFmts>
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
    "板块合计", "查尔斯河两岸双校板块合计 (BU + MIT)", bos_own, bos_land, bos_fp,
    round(bos_fp/1e4, 2), round(bos_gfa/1e4, 2),
    round(bos_fp/(bos_land*1e4)*100, 1), round(bos_gfa/(bos_land*1e4), 2), round(bos_gfa/bos_fp, 1),
    "波士顿查尔斯河两岸双校核心校产净用地与现用校有基底加总（不含 BU 南端医学分校 BUMC 与肯德尔广场 3 座独立合作研究所）"
])

# Sheet 2: 7-Category breakdown
sh2 = [["功能分区", "曼大项数", "曼大占地(㎡)", "曼大占比", "BU项数", "BU占地(㎡)", "BU占比", "MIT项数", "MIT占地(㎡)", "MIT占比", "板块合计占地(㎡)", "板块合计占比"]]
for c in CAT_ORDER:
    u_c = MACRO["UOM"]["cats"][c]
    b_c = MACRO["BU"]["cats"][c]
    t_c = MACRO["MIT"]["cats"][c]
    comb_fp = b_c["fp"] + t_c["fp"]
    comb_pct = round(comb_fp / bos_fp * 100, 1)
    sh2.append([
        CAT_LABEL[c],
        u_c["n"], u_c["fp"], f"{u_c['pct']}%",
        b_c["n"], b_c["fp"], f"{b_c['pct']}%",
        t_c["n"], t_c["fp"], f"{t_c['pct']}%",
        comb_fp, f"{comb_pct}%"
    ])
sh2.append([
    "校有主体合计",
    MACRO["UOM"]["n_own"], MACRO["UOM"]["fp_list"], "100.0%",
    MACRO["BU"]["n_own"], MACRO["BU"]["fp_list"], "100.0%",
    MACRO["MIT"]["n_own"], MACRO["MIT"]["fp_list"], "100.0%",
    bos_fp, "100.0%"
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

W_BLD = [8, 16, 16, 12, 10, 15, 12, 42, 30, 52, 15, 18, 10, 16, 40]
xlsx_path = os.path.join(OUT_DIR, "曼大与波士顿双校主要建筑与空间指标对照.xlsx")
write_xlsx(xlsx_path, [
    ("三校宏观空间指标总表", sh1, [16, 34, 13, 15, 15, 15, 17, 13, 14, 12, 58]),
    ("七大功能分区占地对照", sh2, [14, 10, 13, 10, 10, 13, 10, 10, 13, 10, 16, 12]),
    ("曼大清单(84项)", build_bld_sheet(by_school["UOM"]), W_BLD),
    ("板块_BU清单(65项)", build_bld_sheet(by_school["BU"]), W_BLD),
    ("板块_MIT清单(78项)", build_bld_sheet(by_school["MIT"]), W_BLD),
    ("三校全量总清单(227项)", build_bld_sheet(ITEMS), W_BLD),
])
print(f"Saved Excel workbook: {xlsx_path} ({os.path.getsize(xlsx_path):,} bytes)")

# ==============================================================================
# 2. COMPREHENSIVE MARKDOWN ANALYTICAL REPORT
# ==============================================================================
md = [
    "# 曼彻斯特大学与板块（波士顿大学 + 麻省理工学院）主要建筑清单、占地测算与校园空间布局对比报告",
    "",
    "2026 年 12 月 29 日　｜　依据曼彻斯特大学前次终版项目测量（2026.10 校图）、波士顿大学（Boston University）官方查尔斯河校区地图（`bu_campus_map.pdf`）与 Institutional Master Plan / Campus Facts、麻省理工学院（Massachusetts Institute of Technology）官方 2026.07 校园地图与楼号索引（`mit_campusmap_index.pdf`）及 MIT Facts，以及 OpenStreetMap WGS84 建筑闭合轮廓实测整理",
    "",
    "> **关于查尔斯河宽度的特别说明（回应 PS）**：经精确测算，波士顿大学查尔斯河校区（东西 2.42 km）与麻省理工学院剑桥主校区（东西 2.09 km）连同两校之间完整真实宽度的查尔斯河，总跨度为 `3,483 × 1,924 m`。在 A2 横向图幅严格 **1 : 10,000**（`100 m = 10.0 mm`）统一比例尺下，左侧**曼大**（`1,640 × 2,100 m` = `164 × 210 mm`）与右侧**波士顿双校板块**（`3,860 × 2,100 m` = `386 × 210 mm`）恰好同高并排且余量充裕——因此 **查尔斯河全程保持 100% 真实地理河宽，未做任何变窄压缩处理**，两校隔河相望的真实空间关系完整无损呈现。",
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
    f"| **板块合计** | **查尔斯河两岸双校（BU + MIT）** | **{bos_own}** | **约 {bos_land:.2f}** | **约 {bos_fp:,}** | **约 {bos_fp/1e4:.2f}** | **约 {bos_gfa/1e4:.2f}** | **约 {bos_fp/(bos_land*1e4)*100:.1f}%** | **约 {bos_gfa/(bos_land*1e4):.2f}** | **约 {bos_gfa/bos_fp:.1f} 层** |",
    "",
    "> **测算口径、估算说明与官方总量交叉核验**：",
    "> 1. **曼彻斯特大学（UoM）**：完全沿用前次终版项目测量结果（84 项清单占地 225,180 ㎡，市区四大片区用地 89.04 万㎡、总基底 24.71 万㎡、总建面 101.44 万㎡，对应 HESA 官方 GIA 逾 88.7 万㎡）。",
    "> 2. **BU 与 MIT 单体基底（约/估算值）**：两校官方均未逐栋发布单体精确占地面积（footprint）公开台账。本文对两校全部 143 项（BU 65 项核心校有建筑/组团；MIT 75 项核心校有建筑 + 3 项肯德尔广场深度合作独立研究所）均基于 **OpenStreetMap WGS84 闭合建筑轮廓（扣减内院并经 0.5 米网格并集去重，严格核验 261 个多边形零重叠、零重复计数）**，以椭球局部投影鞋带公式精确测算并取整至 10 ㎡，均注明为 **约/估算值（开放图估算）**。",
    "> 3. **权属与边界清晰切分**：",
    ">    - **波士顿大学（BU）**：聚焦 **查尔斯河主校区（Charles River Campus，135 英亩 ≈ 54.63 万㎡）**；BU 医学院与牙科/公卫学院位于约 3.5 km 外波士顿南端医学分校（BUMC，约 14 英亩），故主校区内医疗基底为 `0 ㎡`。另需说明：BU 主校区官方总建面约 1,260 万 GSF（117.1 万㎡）含约 150 栋分散小型棕石联排，本清单 65 项覆盖其全部大型学院楼、科研中心、体育馆群、高层学生村及主要棕石社区（估算建面 78.75 万㎡ / 848 万 GSF，覆盖核心主力建筑群约 67%）。此外，BU 标志性的 **DeWolfe 赛艇馆（B61）** 位于查尔斯河北岸剑桥侧（毗邻 MIT 西端），地图以红色 `BU` 标签清晰标示。",
    ">    - **麻省理工学院（MIT）**：聚焦 **剑桥主校区（Cambridge Main Campus，168 英亩 ≈ 67.99 万㎡）**。肯德尔广场及科技广场毗邻的 **博德研究所（Broad Institute，T76）、怀特黑德研究所（Whitehead Institute，T77）、德雷珀实验室（Draper Lab，T78）** 虽与 MIT 血脉相连，但在法人上属独立合作研究机构，图中以**斜线填充标示**且**不计入 MIT 校有主体合计**。",
    "> 4. **建筑面积（GFA）与官方总量精准吻合**：优先采用两校官方公开单体 GSF（1 sq ft = 0.092903 ㎡）——如 **BU**（CDS 积木塔 345,000 GSF / 32,052 ㎡、Warren Towers 380,200 GSF / 35,322 ㎡、Agganis Arena 286,000 GSF / 26,570 ㎡、FitRec 270,000 sq ft / 25,084 ㎡、Photonics 235,000 sq ft / 21,832 ㎡、Mugar 图书馆 220,000 sq ft / 20,439 ㎡、Kilachand CILSE 170,000 sq ft / 15,794 ㎡）；**MIT**（Stata 地上 430,000 sq ft / 39,948 ㎡、脑认知 46 号 411,000 GSF / 38,183 ㎡、Koch 76 号 365,000 GSF / 33,910 ㎡、Site 4 塔 E37 360,000 sq ft / 33,445 ㎡、16–56 号 250,000 sq ft / 23,226 ㎡、68 号生物 250,000 sq ft / 23,226 ㎡、MIT.nano 12 号 216,000 GSF / 20,067 ㎡、Sloan E62 212,000 sq ft / 19,695 ㎡、W41 大都会工坊 198,000 GSF / 18,395 ㎡、Simmons W79 195,000 sq ft / 18,116 ㎡、New Vassar W46 180,280 sq ft / 16,748 ㎡、苏世民计算学院 45 号 178,000 sq ft / 16,537 ㎡、Stratton W20 约 160,000 sq ft / 14,864 ㎡、Green 54+55 号 142,500 sq ft / 13,239 ㎡、Dreyfus 18 号 132,000 sq ft / 12,263 ㎡、Baker W7 81,000 sq ft / 7,525 ㎡、Linde W18 35,000 sq ft / 3,252 ㎡）。MIT 75 项校有主体估算总建面 **127.96 万㎡（约 1,377 万 GSF）**，与 MIT 官方公布的 **1,390 万 GSF（129.1 万㎡）** 误差不足 **1%**！",
    "",
    "### 1.2 三校七大功能分区占地结构明细对照（清单校有主体，单位：㎡）",
    "",
    "| 功能分区 | 曼大 (UoM) | 曼大占比 | 波士顿大学 (BU) | BU占比 | 麻省理工 (MIT) | MIT占比 | 板块合计 (BU+MIT) | 板块占比 |",
    "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
]
for c in CAT_ORDER:
    u = MACRO["UOM"]["cats"][c]
    b = MACRO["BU"]["cats"][c]
    t = MACRO["MIT"]["cats"][c]
    comb_fp = b["fp"] + t["fp"]
    comb_pct = round(comb_fp / bos_fp * 100, 1)
    md.append(f"| **{CAT_LABEL[c]}** | {u['fp']:,} | {u['pct']:.1f}% | {b['fp']:,} | {b['pct']:.1f}% | {t['fp']:,} | {t['pct']:.1f}% | **{comb_fp:,}** | **{comb_pct:.1f}%** |")
md.append(f"| **校有主体合计** | **{MACRO['UOM']['fp_list']:,}** | **100.0%** | **{MACRO['BU']['fp_list']:,}** | **100.0%** | **{MACRO['MIT']['fp_list']:,}** | **100.0%** | **{bos_fp:,}** | **100.0%** |")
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
emit_school_table("三、板块 · 波士顿大学（Boston University，查尔斯河主校区）主要建筑清单", "BU", include_cn=True)
emit_school_table("四、板块 · 麻省理工学院（MIT，剑桥主校区）主要建筑清单", "MIT", include_cn=True)

md += [
    "## 五、三校校园空间布局与功能分区差异深度对比",
    "",
    "### 1. 宏观尺度与空间格局：单轴都市廊道 vs. 极端带状河岸走廊 vs. 高密网格超级理工核",
    "- **曼彻斯特大学（平坦都市主干道双侧展开的全科轴线，用地 89.04 万㎡，FAR ≈ 1.12）**：曼大沿牛津路（Oxford Road）南北贯通约 2 公里，单校净用地面积显著高于 BU（54.63 万㎡）或 MIT（67.99 万㎡），但建筑密度最为克制（覆盖率 27.8%、等效 4.1 层、FAR 1.12），将大规模本科宿舍与室外运动场外置至 2.8 公里外法洛菲尔德飞地（28.9 万㎡），城市街区与校园中庭有机穿插。",
    "- **波士顿大学（夹持于查尔斯河与交通廊道之间的 2.4 公里超窄带状都市校园，用地 54.63 万㎡，FAR ≈ 1.44）**：BU 查尔斯河校区是北美最典型的**线性无围墙都市校园**——北临查尔斯河与斯托罗快速路（Storrow Drive），南受麻州高速公路（I-90）与绿线轻轨束缚，校园被迫沿联邦大道（Commonwealth Ave）东西拉长至 **2,417 米**，而南北平均纵深仅约 **250–350 米**！为突破狭长用地的瓶颈，BU 采取了“**三段式纵向分层 + 垂直塔楼突围**”策略：东—中段（肯莫尔至 BU 桥）以 19 层 CDS 积木塔、17 层法学塔、18 层沃伦三塔与 9 层奎斯特罗姆商学院构筑高密教研主轴，北侧湾州路（Bay State Rd）保留安静的棕石历史宿舍与人文街坊，南侧卡明顿街集中理工与光子学实验楼；西段（BU 桥以西）则整体化为巨型 NCAA 体育城（Agganis、FitRec、Track & Tennis、Case、Nickerson）与 18–26 层高耸学生村（StuVi1/StuVi2）。",
    "- **麻省理工学院（查尔斯河北岸 168 英亩高密矩形网格与室内互联超级理工核，用地 67.99 万㎡，FAR ≈ 1.88）**：MIT 以三校中**最高的开发强度（建筑覆盖率 43.5%、容积率 1.88、总建面 127.96 万㎡，甚至单校建面反超用地更大的曼大 26%！）**展现了极致紧凑的理工空间范式。MIT 以麻省大道（Mass Ave）为界形成教科书级的**东西二元功能分置**：大道以西集中全校生活、体育与礼仪艺术区（Baker 蛇形宿舍、Simmons 海绵宿舍、New Vassar、Zesiger/Johnson 超级体育群、Briggs 运动场、Stratton 学生中心及沙里宁 Kresge 礼堂与教堂）；大道以东则以 Bosworth 1916 年“无限长廊”主楼群（1–10 号大圆顶）为基石，向北延伸出全球密度最高的 AI、计算、纳米与脑科学超级科研核（MIT.nano、Stata 32 号、苏世民计算学院 45 号、脑认知 46 号、科赫癌症所 76 号），并在最东端无缝溶入**肯德尔广场（Kendall Square）**——与斯隆商学院、媒体实验室、MIT 博物馆、28 层 Site 4 研究生塔以及 Broad/Whitehead/Draper 等独立科研巨头组成全球首屈一指的“一平方英里硬科技集群”。",
    "",
    "### 2. 功能分区结构性反差：全科均衡 vs. “高密度体育+带状生活” vs. “世界级独立科研+全周期校内住宿”",
    "- **教研占比与科研独立建楼深度**：**MIT 教学（26.0%）+ 科研（28.7%）高达 54.7%（161,540 ㎡）**，其中独立科研楼基底高达 **84,840 ㎡**（占全校近三成，且不含肯德尔广场外围 Broad/Whitehead/Draper 共 16,790 ㎡ 独立合作研究所），涵盖超净纳米芯片厂（MIT.nano）、核聚变托卡马克、校内研究型核反应堆（NW12）、强磁场国家实验室、脑科学中心与癌症研究所；**曼大教学（30.8%）+ 科研（25.9%）达 56.7%（127,490 ㎡）**，比例与 MIT 旗鼓相当，但科研学科覆盖材料（石墨烯）、生命科学、人文与工程更加全科均衡；**BU 查尔斯河校区教学占比 30.6%（58,380 ㎡）、独立科研楼 5.5%（10,440 ㎡）**，因大量生命科学与临床医学科研设于南端医学分校（BUMC），且主校区理化与工程科研高度嵌合于 Metcalf、CAS、ENG、CDS 等教研一体大楼中。",
    "- **体育建筑体量（美式西区体育城 vs. 集中式综合体 vs. 飞地化草坪）**：**BU** 校有室内体育基底高达 **36,010 ㎡（占主校区 18.9%！）**——从 Agganis 冰球/篮球竞技馆（10,700 ㎡）、FitRec 康乐中心（7,970 ㎡）、破世界纪录的室内田径网球中心（7,590 ㎡）到 Case/Walter Brown 冰球馆（4,860 ㎡）与尼克森体育场看台（3,860 ㎡），在西校区连成一座全美罕见的都市体育城；**MIT** 以 **23,350 ㎡（7.9%）** 将 Zesiger/Johnson/du Pont/Rockwell 五馆与 Carr 室内网球紧贴 26 英亩 Briggs 室外草坪布局于西校区，兼顾大跨度室内竞技与广袤户外球场；**曼大** 主校区室内体育仅 **13,750 ㎡（6.1%）**，大面积室外球场外置至法洛菲尔德飞地。",
    "- **住宿密度与“河景居住权”**：**BU（20.9%，39,880 ㎡）与 MIT（20.4%，60,150 ㎡）** 均实现了极高比例的主校区内步行住宿，显著高于曼大主校区（14.4%）。更有意思的是，两校都不约而同把**最珍贵的查尔斯河滨景观线大量让渡给了学生宿舍**——BU 沿北岸湾州路与西区高塔（The Towers、Kilachand、StuVi1/2）面朝查尔斯河，MIT 则将整条纪念大道西段一线河景全部留给了本科宿舍带（Maseeh、McCormick、Baker、Burton-Conner、MacGregor、New House、Next House），并用西北 NW35/86 与肯德尔 28 层 Site 4 承接海量研究生住宿。",
    "- **医疗与医学设施的分异**：**曼大** 主校区内拥有 16,900 ㎡（7.5%）校有医学楼并紧邻曼彻斯特皇家医院（MRI）；**MIT** 不设传统临床医学院，仅在东区保留 1,980 ㎡（0.7%）校医院（E23）及哈佛—MIT 联合医工项目（E25）；**BU** 拥有完整医学院与教学医院，但空间上独立部署于 3.5 km 外波士顿南端（BUMC），主校区医疗基底为 0%。",
    "",
    "### 3. “波士顿查尔斯河双校板块（BU + MIT）”的隔河对话与叠加能级",
    "- 在严格 **1 : 10,000（查尔斯河 100% 真实河宽未压缩）** 同比例主图上，BU 与 MIT 隔着 250–650 米宽的查尔斯河形成极具戏剧张力的**“双岸学术镜像走廊”**：通过 **BU 桥（BU Bridge）** 与 **哈佛桥（Harvard Bridge / Mass Ave）** 两座百年跨河干桥，BU 西区体育/学生村与 MIT 西端研究生/宿舍区在 BU 桥南北两岸直接相望（BU 的 DeWolfe 赛艇馆甚至直接“登陆”北岸紧邻 MIT 西门公寓！）；两校合计校园净用地 **122.62 万㎡**（曼大单校的 1.38 倍）、现用校有基底 **48.64 万㎡**（曼大单校的 **1.97 倍**）、估算总建面高达 **206.71 万㎡**（曼大单校的 **2.04 倍**）！",
    "- **学科与城市功能的跨河互补**：南岸 **BU** 凭借 2.4 公里联邦大道无界街区，提供全科综合型研究大学生态（法学、商学、新闻传播、美术戏剧、人文社科、公共卫生/健康康复与数据科学）与高度活跃的波士顿都市商业文化界面；北岸 **MIT** 则以紧凑高密的理工科研机器、室内贯通长廊与肯德尔广场全球生物医药/AI 创新极核驱动硬科技突破。一河之隔、双桥相连，构成了全球学术地理中最具辨识度的“综合都市大学 × 巅峰理工集群”双核走廊。",
    "",
    "---",
    "",
    "## 六、本套终版产出文件清单",
    "",
    "- **交互式三校同比例电子地图集**：`曼大与波士顿双校校园平面地图对比_终版.html`（支持双板块 1:10,000 严格同比例同步缩放、BU/MIT 1:6,000 核心详图、1:1 米制轮廓整体/单校拖拽叠合、3 校 + 7 类功能筛选与 227 项全库检索）",
    "- **A2 横向三页严格比例印刷图册**：`曼大与波士顿双校校园平面地图对比_终版.pdf`",
    "- **高分辨率 4K 平面对比图（3 张）**：",
    "  - `曼大与波士顿双校校园平面对比_01_同比例双板块主图.png`（严格 1:10,000，查尔斯河 100% 真实河宽未压缩：曼大 ｜ 板块：波士顿大学 + 麻省理工学院 并排对照）",
    "  - `曼大与波士顿双校校园平面对比_02_BU与MIT核心放大与汇总.png`（严格 1:6,000 BU 与 MIT 核心 1.67× 详图 + 曼大远郊分图 + 三校七类分区与宏观指标总表）",
    "  - `曼大与波士顿双校校园平面对比_03_三校全建筑分类索引.png`（三校 227 项全建筑颜色网格索引总览）",
    "- **结构化多表对照数据簿**：`曼大与波士顿双校主要建筑与空间指标对照.xlsx`（6 个格式化工作表）",
    "- **完整建筑清单与空间对比报告**：`曼大与波士顿双校校园建筑清单与空间布局对比报告.md`",
]

md_path = os.path.join(OUT_DIR, "曼大与波士顿双校校园建筑清单与空间布局对比报告.md")
with open(md_path, "w", encoding="utf-8") as f:
    f.write("\n".join(md) + "\n")
print(f"Saved Markdown report: {md_path} ({os.path.getsize(md_path):,} bytes)")
