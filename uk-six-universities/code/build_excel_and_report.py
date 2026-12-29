#!/usr/bin/env python3
"""Generate:
1. Multi-sheet formatted Excel workbook: 曼大与伦敦五校主要建筑与空间指标对照.xlsx
2. Complete Markdown analytical report: 曼大与伦敦五校校园建筑清单与空间布局对比报告.md
"""
import json
import os
import zipfile

BASE = "/Users/zhangqiyue/Desktop/room/london_manchester_work"
OUT_DIR = "/Users/zhangqiyue/Desktop/room/output/曼大与伦敦五校校园对比_终版"
os.makedirs(OUT_DIR, exist_ok=True)

DATA = json.load(open(os.path.join(BASE, "six_schools_data.json"), encoding="utf-8"))
META = DATA["school_meta"]
MACRO = DATA["macro"]
ITEMS = DATA["items"]

SCHOOL_ORDER = ["UOM", "UCL", "SOAS", "LSHTM", "LSE", "KCL"]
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
# Cluster subtotals
c1_land = round(sum(MACRO[k]["land_w"] for k in ("UCL","SOAS","LSHTM")), 2)
c1_fp = sum(MACRO[k]["fp_list"] for k in ("UCL","SOAS","LSHTM"))
c1_gfa = sum(MACRO[k]["gfa_tot"] for k in ("UCL","SOAS","LSHTM"))
sh1.append(["板块一合计", "布卢姆斯伯里三校合计 (UCL+SOAS+LSHTM)", sum(MACRO[k]["n_own"] for k in ("UCL","SOAS","LSHTM")), c1_land, c1_fp, round(c1_fp/1e4,2), round(c1_gfa/1e4,2), round(c1_fp/(c1_land*1e4)*100,1), round(c1_gfa/(c1_land*1e4),2), round(c1_gfa/c1_fp,1), "伦敦布卢姆斯伯里毗邻三校核心校产净地与基底加总（不含 UCLH NHS 合作医院）"])
c2_land = round(sum(MACRO[k]["land_w"] for k in ("LSE","KCL")), 2)
c2_fp = sum(MACRO[k]["fp_list"] for k in ("LSE","KCL"))
c2_gfa = sum(MACRO[k]["gfa_tot"] for k in ("LSE","KCL"))
sh1.append(["板块二合计", "斯特兰德—奥德维奇双校合计 (LSE+KCL Strand)", sum(MACRO[k]["n_own"] for k in ("LSE","KCL")), c2_land, c2_fp, round(c2_fp/1e4,2), round(c2_gfa/1e4,2), round(c2_fp/(c2_land*1e4)*100,1), round(c2_gfa/(c2_land*1e4),2), round(c2_gfa/c2_fp,1), "伦敦斯特兰德—奥德维奇紧邻双校核心校产净地与基底加总"])

# Sheet 2: 7-Category breakdown
sh2 = [["功能分区", "曼大项数", "曼大占地(㎡)", "曼大占比", "UCL项数", "UCL占地(㎡)", "UCL占比", "SOAS占地(㎡)", "SOAS占比", "LSHTM占地(㎡)", "LSHTM占比", "LSE占地(㎡)", "LSE占比", "KCL Strand占地(㎡)", "KCL占比"]]
for c in CAT_ORDER:
    row = [CAT_LABEL[c]]
    row += [MACRO["UOM"]["cats"][c]["n"], MACRO["UOM"]["cats"][c]["fp"], f"{MACRO['UOM']['cats'][c]['pct']}%"]
    row += [MACRO["UCL"]["cats"][c]["n"], MACRO["UCL"]["cats"][c]["fp"], f"{MACRO['UCL']['cats'][c]['pct']}%"]
    for sk in ("SOAS", "LSHTM", "LSE", "KCL"):
        row += [MACRO[sk]["cats"][c]["fp"], f"{MACRO[sk]['cats'][c]['pct']}%"]
    sh2.append(row)
sh2.append(["校有主体合计", MACRO["UOM"]["n_own"], MACRO["UOM"]["fp_list"], "100.0%", MACRO["UCL"]["n_own"], MACRO["UCL"]["fp_list"], "100.0%", MACRO["SOAS"]["fp_list"], "100.0%", MACRO["LSHTM"]["fp_list"], "100.0%", MACRO["LSE"]["fp_list"], "100.0%", MACRO["KCL"]["fp_list"], "100.0%"])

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

W_BLD = [8, 10, 16, 12, 10, 14, 12, 36, 28, 48, 15, 18, 10, 16, 36]
xlsx_path = os.path.join(OUT_DIR, "曼大与伦敦五校主要建筑与空间指标对照.xlsx")
write_xlsx(xlsx_path, [
    ("六校宏观空间指标总表", sh1, [12, 30, 13, 15, 15, 15, 17, 13, 14, 12, 54]),
    ("七大功能分区占地对照", sh2, [14, 10, 13, 10, 10, 13, 10, 13, 10, 13, 10, 13, 10, 15, 10]),
    ("曼大清单(84项)", build_bld_sheet(by_school["UOM"]), W_BLD),
    ("板块一_UCL清单(59项)", build_bld_sheet(by_school["UCL"]), W_BLD),
    ("板块一_SOAS与LSHTM(10项)", build_bld_sheet(by_school["SOAS"] + by_school["LSHTM"]), W_BLD),
    ("板块二_LSE清单(27项)", build_bld_sheet(by_school["LSE"]), W_BLD),
    ("板块二_KCL_Strand(15项)", build_bld_sheet(by_school["KCL"]), W_BLD),
    ("六校全量总清单(195项)", build_bld_sheet(ITEMS), W_BLD),
])
print(f"Saved Excel workbook: {xlsx_path} ({os.path.getsize(xlsx_path):,} bytes)")

# ==============================================================================
# 2. COMPREHENSIVE MARKDOWN ANALYTICAL REPORT
# ==============================================================================
md = [
    "# 曼彻斯特大学与伦敦五校（板块一、板块二）主要建筑清单、占地测算与校园空间布局对比报告",
    "",
    "2026 年 12 月 29 日　｜　依据曼彻斯特大学前次终版项目测量（2026.10 校图）、UCL / SOAS / LSHTM / LSE（2025 官方校图 `25-0219-campus-Map.pdf`）/ KCL Strand 官方校园地图及设施指南、英国 HESA 高校地产统计与 OpenStreetMap WGS84 建筑轮廓实测整理",
    "",
    "---",
    "",
    "## 一、六校宏观空间指标与功能分区对比总览",
    "",
    "### 1.1 六校核心校园空间指标汇总（同口径对照）",
    "",
    "| 板块 | 高校名称 | 主清单校有项数 | 核心校园用地 (万㎡) | 清单建筑占地估算 (㎡) | 总建筑占地 (万㎡) | 估算总建面 GFA (万㎡) | 建筑覆盖率 | 估算容积率 (FAR) | 等效地上层数 |",
    "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
]
for sk in SCHOOL_ORDER:
    m = MACRO[sk]
    md.append(f"| {META[sk]['panel']} | **{META[sk]['name']}（{sk}）** | {m['n_own']} | 约 {m['land_w']:.2f} | 约 {m['fp_list']:,} | 约 {m['fp_w']:.2f} | 约 {m['gfa_w']:.2f} | 约 {m['cov']:.1f}% | 约 {m['far']:.2f} | 约 {m['floors']:.1f} 层 |")

md += [
    f"| **板块一合计** | **布卢姆斯伯里三校（UCL+SOAS+LSHTM）** | **{sum(MACRO[k]['n_own'] for k in ('UCL','SOAS','LSHTM'))}** | **约 {c1_land:.2f}** | **约 {c1_fp:,}** | **约 {c1_fp/1e4:.2f}** | **约 {c1_gfa/1e4:.2f}** | **约 {c1_fp/(c1_land*1e4)*100:.1f}%** | **约 {c1_gfa/(c1_land*1e4):.2f}** | **约 {c1_gfa/c1_fp:.1f} 层** |",
    f"| **板块二合计** | **斯特兰德—奥德维奇双校（LSE+KCL Strand）** | **{sum(MACRO[k]['n_own'] for k in ('LSE','KCL'))}** | **约 {c2_land:.2f}** | **约 {c2_fp:,}** | **约 {c2_fp/1e4:.2f}** | **约 {c2_gfa/1e4:.2f}** | **约 {c2_fp/(c2_land*1e4)*100:.1f}%** | **约 {c2_gfa/(c2_land*1e4):.2f}** | **约 {c2_gfa/c2_fp:.1f} 层** |",
    "",
    "> **测算口径、估算说明与官方总量交叉核验**：",
    "> 1. **曼彻斯特大学（UoM）**：完全沿用前次终版项目测量结果（84 项清单占地 225,180 ㎡，市区四大片区用地 89.04 万㎡、总基底 24.71 万㎡、总建面 101.44 万㎡，对应 HESA 官方 GIA 逾 88.7 万㎡）。",
    "> 2. **伦敦五校单体基底（约/估算值）**：五校官方均未向公众逐栋发布单体精确占地面积台账。本文对伦敦五校全部 111 项建筑（110 项校有核心建筑 + 1 项 UCLH NHS 合作医院）均基于 **OpenStreetMap WGS84 闭合轮廓（已扣内院并经 0.5 米网格并集去重，零重叠）** 以椭球局部投影鞋带公式精确测算并取整至 10 ㎡，均标注为 **约/估算值（开放图估算）**；其中 KCL 承租的 **萨默塞特府东翼（SHEW）** 系沿萨默塞特府总轮廓内院东墙精准切分（约 1,900 ㎡），SOAS 承租的 **保罗·韦布利翼（参议院大楼北翼）** 严格区分于伦敦大学中央参议院南楼。",
    "> 3. **建筑面积（GFA）与官方 GIA 核验**：优先采用各校地产台账或建筑师公开 GIA——如 **LSE**（LRB 19,705 ㎡、MAR 19,106 ㎡、CBG 15,373 ㎡、CKK 12,804 ㎡、61A 22,534 ㎡、35L 规划 12,540 ㎡、SAW 6,010 ㎡、CLM 5,697 ㎡，全校总 GIA 258,783 ㎡ 中约 70% 集中于本图核心区）、**SOAS**（保罗·韦布利翼 7,110 ㎡；全校估算建面 3.08 万㎡ 对比 2023–2028 地产战略官方现用核心 GIA 28,550 ㎡，比值仅 1.08×）、**LSHTM**（TP2 公开 3,819 ㎡ / 41,107 sq ft）、**UCL**（Sainsbury Wellcome 14,000 ㎡、Zayed 13,000 ㎡、Bartlett 22 Gordon St 8,887 ㎡、Student Centre 5,300 ㎡；布卢姆斯伯里核心估算 34.7 万㎡ 占全英 60 万㎡+ 校产近六成，其余为 UCL East 东区及医院/外围宿舍）、**KCL Strand**（Maughan 18,000 ㎡、Bush House 核心 ~27,870 ㎡ + SW 翼 13,533 ㎡；Strand 校区估算 14.7 万㎡ 占 KCL 伦敦五校区逾 50 万㎡ 校产约三成）。",
    "> 4. **伦敦中心区用地界定**：伦敦一区高校无封闭围墙绿地，校园嵌于市政道路与乔治亚公共广场之间，故本文“核心校园用地”统一按**校产建筑地块 + 校属封闭内院/步行广场**核算（扣除市政机动车道及罗素广场、戈登广场、林肯广场等市政公园绿地），真实反映伦敦一区 55%–78% 的超高覆盖率与 2.1–4.4 的超高容积率。",
    "",
    "### 1.2 六校七大功能分区占地结构明细对照（清单校有主体，单位：㎡）",
    "",
    "| 功能分区 | 曼大 (UoM) | 曼大占比 | UCL (布区) | UCL占比 | SOAS | SOAS占比 | LSHTM | LSHTM占比 | LSE | LSE占比 | KCL Strand | KCL占比 |",
    "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
]
for c in CAT_ORDER:
    cells = [f"**{CAT_LABEL[c]}**"]
    for sk in SCHOOL_ORDER:
        cells += [f"{MACRO[sk]['cats'][c]['fp']:,}", f"{MACRO[sk]['cats'][c]['pct']:.1f}%"]
    md.append("| " + " | ".join(cells) + " |")
tot_cells = ["**校有主体合计**"]
for sk in SCHOOL_ORDER:
    tot_cells += [f"**{MACRO[sk]['fp_list']:,}**", "**100.0%**"]
md.append("| " + " | ".join(tot_cells) + " |")
md += [
    "",
    "> *注：为与前次曼大终版项目保持严格一致并完整呈现六校核心特征，平面图沿用七类标准色系（含题目点名的**教学、科研、行政、生活及活动、体育**五大基础功能，并单列**图书及文化**与**医疗及医学**两类高校标志功能）。另注：伦敦三校（UCL 15 Gordon St、LSE Marshall/Saw Swee Hock、KCL Bush House NW）普遍将健身房/体育馆垂直内嵌于教学或学生会大楼底层，故独立体育建筑基底占比远低于曼大（6.1%）。*",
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
emit_school_table("三、板块一 · 伦敦大学学院（UCL 布卢姆斯伯里核心）主要建筑清单", "UCL", include_cn=True)
emit_school_table("四、板块一 · 伦敦大学亚非学院（SOAS 罗素广场校区）主要建筑清单", "SOAS", include_cn=True)
emit_school_table("五、板块一 · 伦敦卫生与热带医学院（LSHTM 伦敦双址）主要建筑清单", "LSHTM", include_cn=True)
emit_school_table("六、板块二 · 伦敦政治经济学院（LSE 霍顿街—林肯广场校区）主要建筑清单", "LSE", include_cn=True)
emit_school_table("七、板块二 · 伦敦国王学院 Strand 校区（KCL Strand）主要建筑清单", "KCL", include_cn=True)

md += [
    "## 八、六校校园空间布局与功能分区差异深度对比",
    "",
    "### 1. 尺度与密度梯度：从“区域都市廊道”到“伦敦一区立体极密校园”",
    "- **曼彻斯特大学（区域中心高密单轴廊道，FAR ≈ 1.12）**：在同比例尺（1:8,000）三板块并排图面上，曼大的体量优势震撼直观——其市区总用地（**89.0 万㎡**）是伦敦五校核心用地总和（**24.6 万㎡**）的 **3.6 倍**，建筑基底（**24.7 万㎡**）也是五校核心基底之和（**14.3 万㎡**）的 **1.7 倍**。曼大沿牛津路（Oxford Road）南北贯通近 2 公里，得以在中等层高（等效 **4.1 层**）下铺开完整的“工科—理化—人文—商学—医学—文博—室内外体育”全谱系功能链，同时将大型宿舍与室外球场外置至 2.8 公里外法洛菲尔德飞地。",
    "- **板块一 · 布卢姆斯伯里三校（乔治亚方格肌理中的拼图共生，FAR ≈ 2.12–3.20）**：UCL、SOAS 与 LSHTM 共同嵌合于伦敦卡姆登区 18–19 世纪乔治亚规划网格与广场绿带（戈登广场、罗素广场、塔维斯托克广场、皇后广场）之中。受制于历史风貌保护与限高，三校等效层高稳定在 **3.6–4.4 层**（与曼大接近），但建筑覆盖率跃升至 **55%–78%**（约为曼大 27.8% 的 2–2.8 倍），校园呈现出高度碎片化、以历史联排街屋（如戈登广场、沃本广场、罗素广场）与大型标志综合体（Wilkins、Cruciform、IOE 20 Bedford Way、SOAS Philips、LSHTM Keppel St）交替穿插的“细胞式街区织补”形态。",
    "- **板块二 · 斯特兰德—奥德维奇双校（金融法务核心区的垂直拔高，FAR ≈ 3.60–4.40）**：LSE 与 KCL Strand 夹峙于林肯律师学院广场、英国皇家司法院、奥德维奇大道与泰晤士河北岸之间，地价与土地约束达全英之最。两校以 **6.1–7.0 层** 的超高等效层数（LSE 中心大楼与克莱门特三塔高达 13 层、高霍尔本公寓 14 层；KCL 布什大厦群与斯特兰德楼普遍 8–9 层）向空中与地下要空间，容积率飙升至 **3.60（KCL Strand）与 4.40（LSE）**——几乎是曼大（1.12）的 **3.2–3.9 倍**，形成极具压迫感与活力的“全天候立体垂直校园”。",
    "",
    "### 2. 功能分区极化：全科综合体 vs. 高度专业化的“单核/双核”校园",
    "- **曼大（全能均衡型）**：七大功能无一缺位，教学（30.8%）+科研（25.9%）占比 56.7%，生活（14.4%）、文博（8.9%）、医疗（7.5%）、行政（6.5%）、体育（6.1%）比例匀称，具备完整综合型城市大学的空间自洽性。",
    "- **UCL（多学科+超级医学科研双引擎型）**：在布卢姆斯伯里呈现“西医北工中人文东教研”的精细分区——西缘依托十字楼（Cruciform）、洛克菲勒、癌症所、塞恩斯伯里神经中心联动 UCLH 合作医院，东翼延伸至药学院、皇后广场神经病学所、大奥蒙德街儿童健康所与扎耶德中心，使 **科研（23.4%）+ 医疗医学（20.4%）+ 教学（31.9%）** 高达 **75.7%**；同时保留 7 处步行可达的布卢姆斯伯里本科宿舍（8.5%）。",
    "- **SOAS（文博—教学极简人文精品型）**：作为专精亚非与中东研究的精品高校，**图书及文化（47.1%，Philips 图书馆 + 文莱美术馆）** 与 **教学（36.0%，保罗·韦布利翼 + 罗素广场联排）** 合占 **83.1%**；无独立宿舍、无独立体育馆、无医学设施，高度依赖伦敦大学联邦体系（参议院大楼、校际宿舍）与布卢姆斯伯里公共资源。",
    "- **LSHTM（极限专业医学科研单核型）**：仅凭 **3 栋建筑（总基底 0.54 万㎡）** 即撑起世界顶尖公共卫生与热带医学研究重镇——**医疗及医学（64.9%，凯佩尔街 1929 总部）** + **教学（18.1%，TP1）** + **科研（17.0%，2023 年落成的 TP2 零碳新楼）** 占比 **100%**，行政、图书馆与 Pumphandle 社交全部浓缩于总部内部，体现研究生专门学院的极致空间效率。",
    "- **LSE（高密社科教学科研+高频公共复用型）**：**教学（40.6%）+ 科研（19.2%）** 达 **59.8%**，辅以全英最大社科图书馆 LRB（13.1%）与精悍的霍顿街步行社交轴（Saw Swee Hock 学生中心），医学占比 0%；尤为独特的是，LSE 借由 **孔雀剧院日间讲堂/晚间商演** 的分时复用机制与 **61A / 35L** 持续存量更新，将每平方米伦敦一区土地的价值榨取到极致。",
    "- **KCL Strand（多校区体系中的人文法商旗舰核）**：由于国王学院将医学与生命科学布局于泰晤士河南岸的盖伊（Guy's）、圣托马斯（St Thomas'）、滑铁卢（Waterloo）与丹麦山校区，Strand 校区呈现 **0% 医疗、0% 校内宿舍** 的纯学术文商格局——**教学（36.7%）+ 图书文化（21.6%，莫恩主馆）+ 行政（15.7%，1831 国王主楼）+ 科研（14.3%）** 占 88.3%，借助 2016 年整体承租 **布什大厦五翼建筑群** 与 **萨默塞特府东翼**，硬生生在斯特兰德大街两侧拼接出横跨奥德维奇的“双岸历史名建筑校园”。",
    "",
    "### 3. 体育与生活功能的空间分化：“平面铺展”与“垂直内嵌/城市外包”",
    "- **体育设施的戏剧性反差**：曼大拥有 **13,750 ㎡（6.1%）** 独立室内体育建筑（Sugden、与市政共建的水上运动中心、法洛菲尔德 Armitage）及连片草坪球场。反观伦敦五校，**全部五校主校园内均无一片自有室外标准运动场**（室外草坪悉数远迁大伦敦外环 15–30 公里处，如 UCL Shenley、LSE Berrylands、KCL New Malden）；室内健身则完全走向**垂直内嵌模式**——UCL 将 Bloomsbury Fitness 塞入戈登街 15 号剧院楼内（1.7%），KCL 将 Strand Gym 置于布什大厦西北翼地下层（3.4%），LSE 直接在新建 9 层马歇尔教学大楼（MAR）地下室挖出标准室内球馆与壁球场，而 SOAS 与 LSHTM 则完全外包给伦敦大学及社区场馆。",
    "- **生活住宿的城市共生**：曼大在牛津路南端与法洛菲尔德/维多利亚公园保有成片学生村；板块一中的 UCL 仅在校园边缘见缝插针保留 7 处历史/重建宿舍（8.5%），板块二中的 LSE 仅在 250–450 米外保留高霍尔本（14 层）与格罗夫纳两座近邻公寓（核心区生活类占 14.1%），其余绝大多数住宿（含 SOAS、LSHTM、KCL Strand 全部宿舍）均分散于伦敦一至二区各行政区，使伦敦五校主校园呈现鲜明的“**通勤型学术心脏 + 城市共享公共客厅**（大英博物馆、罗素广场、林肯广场、泰晤士河滨）”空间特质。",
    "",
    "### 4. 板块一与板块二的集群协同效应",
    "- **板块一（布卢姆斯伯里学术知识区）**：UCL、SOAS、LSHTM 与伯贝克学院、伦敦大学参议院图书馆、威康收藏馆、大英博物馆在 1.5 公里半径内形成全球罕见的“人文—医学—公共卫生超级知识聚落”，各校无需各自重复建设巨型人文特藏馆或社交广场，借助乔治亚公共绿地广场（Russell Sq / Gordon Sq / Tavistock Sq）作为天然校园“公共草坪”，实现了远超各自校产地块尺度的空间体验。",
    "- **板块二（斯特兰德—奥德维奇法政商走廊）**：LSE 与 KCL Strand 仅隔一条奥德维奇弧形大道（部分楼宇如 KCL Virginia Woolf 楼甚至直接楔入 LSE 国王大道街区，两校直线距离不足 30 米），并背靠皇家司法院（Royal Courts of Justice）、林肯律师学院（Lincoln's Inn）与舰队街金融法务腹地；两校在空间上呈现出极具张力的“**北岸现代高层更新（LSE）vs. 南岸历史遗产宫殿群激活（KCL Strand）**”双镜对照，共同构筑起伦敦市中心学术密度最高的城市片区之一。",
    "",
    "---",
    "",
    "## 九、本套终版产出文件清单",
    "",
    "- **交互式六校同比例电子地图集**：`曼大与伦敦五校校园平面地图对比_终版.html`（支持三板块 1:8,000 同步缩放、伦敦双板块 1:4,000 核心放大、1:1 米制轮廓拖拽叠合、6 校筛选 + 7 类功能筛选与 195 项全库检索）",
    "- **A2 横向三页严格比例印刷图册**：`曼大与伦敦五校校园平面地图对比_终版.pdf`",
    "- **高分辨率 4K 平面对比图（3 张）**：",
    "  - `曼大与伦敦五校校园平面对比_01_同比例三板块主图.png`（严格 1:8,000：曼大 | 板块一 | 板块二 并排对照）",
    "  - `曼大与伦敦五校校园平面对比_02_伦敦双板块核心放大与汇总.png`（严格 1:4,000 伦敦双板块 2× 详图 + 曼大远郊分图 + 六校指标与七类分区总表）",
    "  - `曼大与伦敦五校校园平面对比_03_六校全建筑分类索引.png`（六校 195 项全建筑颜色网格索引总览）",
    "- **结构化多表对照数据簿**：`曼大与伦敦五校主要建筑与空间指标对照.xlsx`（8 个格式化工作表）",
    "- **完整建筑清单与空间对比报告**：`曼大与伦敦五校校园建筑清单与空间布局对比报告.md`",
]

md_path = os.path.join(OUT_DIR, "曼大与伦敦五校校园建筑清单与空间布局对比报告.md")
with open(md_path, "w", encoding="utf-8") as f:
    f.write("\n".join(md) + "\n")
print(f"Saved Markdown report: {md_path} ({os.path.getsize(md_path):,} bytes)")
