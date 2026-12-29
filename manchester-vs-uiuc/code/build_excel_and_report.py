#!/usr/bin/env python3
"""Generate:
1. Multi-sheet formatted Excel workbook: 曼大与UIUC主要建筑与空间指标对照.xlsx
2. Complete Markdown analytical report: 曼大与UIUC校园建筑清单与空间布局对比报告.md
"""
import json
import os
import zipfile

BASE = "/Users/zhangqiyue/Desktop/room/uiuc_manchester_work"
OUT_DIR = "/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与伊利诺伊大学香槟分校_终版"
os.makedirs(OUT_DIR, exist_ok=True)

DATA = json.load(open(os.path.join(BASE, "two_schools_data.json"), encoding="utf-8"))
META = DATA["school_meta"]
MACRO = DATA["macro"]
ITEMS = DATA["items"]

CAT_ORDER = ["教学", "科研", "行政", "生活", "体育", "文博", "医疗"]
CAT_LABEL = {
    "教学": "教学",
    "科研": "科研",
    "行政": "行政",
    "生活": "生活及活动",
    "体育": "体育",
    "文博": "图书及文化",
    "医疗": "医疗及兽医",
}

uom_items  = [x for x in ITEMS if x["school"] == "UOM"]
uiuc_items = [x for x in ITEMS if x["school"] == "UIUC"]
U, I = MACRO["UOM"], MACRO["UIUC"]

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

sh1 = [
    ["高校名称", "主清单校有项数", "核心校园用地 (万㎡)", "清单建筑占地 (㎡)", "总建筑占地 (万㎡)", "估算总建筑面积 (万㎡)", "建筑覆盖率 (%)", "估算容积率 (FAR)", "等效地上层数", "用地与核算口径说明"],
    ["曼彻斯特大学 (UoM)", U["n_own"], U["land_w"], U["fp_list"], U["fp_w"], U["gfa_w"], U["cov"], U["far"], U["floors"], U["note_land"]],
    ["伊利诺伊大学香槟分校 (UIUC · 核心建成区)", I["n_own"], I["land_w"], I["fp_list"], I["fp_w"], I["gfa_w"], I["cov"], I["far"], I["floors"], I["note_land"]],
    ["UIUC 官方主校总规口径 (全 650+ 栋)", "650+", I["land_mp_w"], "", "", I["gfa_official_w"], "", I["far_mp"], "", "官方总体规划核心校 1,783 英亩 (721.55 万㎡) / F&S 总空间约 2,400 万 GSF (223.0 万㎡)；含南区农田全校产 6,370 英亩 (2,578 万㎡)"],
]

sh2 = [["功能分区", "曼大项数", "曼大占地(㎡)", "曼大占比", "UIUC项数", "UIUC占地(㎡)", "UIUC占比", "UIUC参考建面(㎡)", "UIUC / 曼大占地倍率"]]
for c in CAT_ORDER:
    uc, ic = U["cats"][c], I["cats"][c]
    sh2.append([CAT_LABEL[c], uc["n"], uc["fp"], f"{uc['pct']}%", ic["n"], ic["fp"], f"{ic['pct']}%", ic["gfa"], round(ic["fp"]/uc["fp"], 2)])
sh2.append(["校有主体合计", U["n_own"], U["fp_list"], "100.0%", I["n_own"], I["fp_list"], "100.0%", I["gfa_list"], round(I["fp_list"]/U["fp_list"], 2)])

def build_bld_sheet(items_list):
    rows = [["编号", "高校", "官方代码/图号", "图幅网格", "片区", "功能分区", "建筑名称（英文）", "建筑中文名", "具体用途", "实际占地估算 (㎡)", "占地口径", "估算层数", "参考建筑面积 (㎡)", "建筑面积口径/说明"]]
    for r in items_list:
        sk = r["school"]
        gfa_v = r.get("gfa") or ""
        gfa_b = r.get("gfabasis") or (f"未公开（约 {r.get('floors','')} 层）" if r.get("floors") else "未公开")
        rows.append([
            r["id"], META[sk]["short"], r.get("num",""), r.get("cell",""),
            r.get("area",""), CAT_LABEL[r["cat"]], r["name"], r.get("name_cn", r["name"]),
            r["uses"], r["val"], f"约/估算（{r.get('fbasis','开放图估算')}）",
            r.get("floors",""), gfa_v, gfa_b
        ])
    return rows

W_BLD = [8, 18, 12, 10, 14, 12, 44, 30, 56, 15, 18, 10, 16, 44]
xlsx_path = os.path.join(OUT_DIR, "曼大与UIUC主要建筑与空间指标对照.xlsx")
write_xlsx(xlsx_path, [
    ("两校宏观空间指标总表", sh1, [34, 14, 16, 16, 15, 18, 14, 15, 12, 62]),
    ("七大功能分区占地对照", sh2, [14, 10, 14, 10, 10, 14, 10, 16, 18]),
    ("曼大清单(84项)", build_bld_sheet(uom_items), W_BLD),
    ("UIUC清单(106项)", build_bld_sheet(uiuc_items), W_BLD),
    ("两校全量总清单(190项)", build_bld_sheet(ITEMS), W_BLD),
])
print(f"Saved Excel workbook: {xlsx_path} ({os.path.getsize(xlsx_path):,} bytes)")

# ==============================================================================
# 2. COMPREHENSIVE MARKDOWN ANALYTICAL REPORT
# ==============================================================================
md = [
    "# 曼彻斯特大学（UoM）与伊利诺伊大学香槟分校（UIUC）主要建筑清单、占地测算与校园空间布局对比报告",
    "",
    "2026 年 12 月 29 日　｜　依据曼彻斯特大学前次终版项目测量（2026.10 校图）、伊利诺伊大学香槟分校（UIUC）Facilities & Services 官方校园地图（`GIS_333` 核心校区图 / `GIS_148` 全校图）及 F&S 空间清册，结合 OpenStreetMap WGS84 建筑闭合轮廓实测整理",
    "",
    "---",
    "",
    "## 一、两校宏观空间指标与功能分区对比总览",
    "",
    "### 1.1 两校核心校园空间指标汇总（同口径对照）",
    "",
    "| 高校名称 | 主清单校有项数 | 核心校园用地 (万㎡) | 清单建筑占地估算 (㎡) | 总建筑占地 (万㎡) | 估算总建面 GFA (万㎡) | 建筑覆盖率 | 估算容积率 (FAR) | 等效地上层数 |",
    "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    f"| **曼彻斯特大学（UoM）** | {U['n_own']} | 约 {U['land_w']:.2f} | 约 {U['fp_list']:,} | 约 {U['fp_w']:.2f} | 约 {U['gfa_w']:.2f} | 约 {U['cov']:.1f}% | 约 {U['far']:.2f} | 约 {U['floors']:.1f} 层 |",
    f"| **伊利诺伊大学香槟分校（UIUC · 核心建成区）** | {I['n_own']} | 约 {I['land_w']:.2f} | 约 {I['fp_list']:,} | 约 {I['fp_w']:.2f} | 约 {I['gfa_w']:.2f} | 约 {I['cov']:.1f}% | 约 {I['far']:.2f} | 约 {I['floors']:.1f} 层 |",
    f"| *UIUC 官方主校总规口径（全 650+ 栋）* | *650+* | *约 {I['land_mp_w']:.2f}（1,783 英亩）* | *—* | *—* | *约 {I['gfa_official_w']:.2f}（2,400 万 GSF）* | *—* | *约 {I['far_mp']:.2f}* | *—* |",
    "",
    "> **测算口径、估算说明与官方总量交叉核验**：",
    "> 1. **曼彻斯特大学（UoM）**：完全沿用前次终版项目测量结果（主清单 84 项占地 225,180 ㎡；市区四大片区总用地 89.04 万㎡，含牛津路 53.3 万㎡、法洛菲尔德 28.9 万㎡、维多利亚公园与丁斯盖特 6.9 万㎡；总建筑基底 24.71 万㎡，总建面 101.44 万㎡，对应 HESA 官方 GIA 逾 88.7 万㎡）。",
    "> 2. **UIUC 单体占地面积（约/估算值）**：UIUC 官方空间清册以总建筑面积（GSF）和净使用面积（NASF）为主要管理指标，未逐栋公开发布单体精确基底占地面积（footprint）。本文对 UIUC 全部 **106 项**（105 项校有主力建筑/组团 + 1 项研究园校企联合研发集群 `I58`）均基于 **OpenStreetMap WGS84 闭合建筑轮廓（扣减内院并经 0.5 米网格并集去重，严格校验全部 273 个多边形零重叠、零重复计数）**，采用椭球局部投影鞋带公式精确计算并取整至 10 ㎡，表中均注明为 **约/估算值（开放图估算）**。",
    "> 3. **UIUC 建筑面积（GFA）与官方总量交叉核验**：优先采用 UIUC F&S 及校董会官方公开单体 GSF（1 sq ft = 0.092903 ㎡）——如 **Memorial Stadium** 717,511 GSF（66,659 ㎡）、**ARC** 340,000 GSF（31,587 ㎡）、**Illini Union** 320,000 GSF（29,729 ㎡）、**Beckman Institute** 313,000 GSF（29,079 ㎡）、**State Farm Center** 311,866 GSF（28,973 ㎡）、**Krannert Center** 300,000 sq ft（27,871 ㎡）、**Roger Adams Lab** 280,130 GSF（26,025 ㎡）、**Siebel CS** 266,825 GSF（24,789 ㎡）、**ECEB** 235,000 GSF（21,832 ㎡）、**Noyes + Annex** 207,466 sq ft（19,274 ㎡）、**Woese IGB** 186,000 GSF（17,280 ㎡）、**Huff Hall** 177,139 GSF（16,457 ㎡）、**Lincoln Hall** 175,848 GSF（16,337 ㎡）、**BIF** 164,300 GSF（15,264 ㎡）、**Henry Admin** 164,173 GSF（15,252 ㎡）、**English Bldg** 156,145 GSF（14,506 ㎡）、**Psychology** 136,000 GSF（12,635 ㎡）、**Everitt Lab** 124,206 sq ft（11,539 ㎡）、**CIF** 124,130 GSF（11,532 ㎡）、**NCSA** 123,000 GSF（11,427 ㎡）、**Medical Sciences** 114,784 GSF（10,664 ㎡）、**CRCE** 107,147 GSF（9,954 ㎡）、**Wymer Hall** 100,000 GSF（9,290 ㎡）及兽医学院综合群逾 50 万 GSF。本清单 105 项校有主力建筑合计估算建面 **170.17 万㎡（约 1,832 万 GSF）**，已覆盖 UIUC 全校 650+ 栋总建面（约 2,400 万 GSF / 223.0 万㎡）的 **76.3%**，且核心建成区容积率（**0.32**）与官方 1,783 英亩总规口径容积率（**0.31**）几乎完全一致。",
    "> 4. **权属边界与动态说明**：UIUC 研究园内由世界 500 强企业入驻的 10 栋产业研发楼（`I58`，占地 26,630 ㎡）在图中以**斜线填充标示且不计入校有主体合计**；主草坪西北角原 Illini Hall 正重建 6 层 14 万平方英尺数据科学新楼（2025 开工、2026 封顶），未计入现存完工基底。",
    "",
    "### 1.2 两校七大功能分区占地结构明细对照（校有主体，单位：㎡）",
    "",
    "| 功能分区 | 曼大项数 | 曼大占地 (㎡) | 曼大占比 | UIUC 项数 | UIUC 占地 (㎡) | UIUC 占比 | UIUC 参考建面 (㎡) | UIUC / 曼大占地倍率 |",
    "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
]
for c in CAT_ORDER:
    uc, ic = U["cats"][c], I["cats"][c]
    md.append(f"| **{CAT_LABEL[c]}** | {uc['n']} | {uc['fp']:,} | {uc['pct']:.1f}% | {ic['n']} | {ic['fp']:,} | {ic['pct']:.1f}% | {ic['gfa']:,} | {ic['fp']/uc['fp']:.2f}× |")
md.append(f"| **校有主体合计** | **{U['n_own']}** | **{U['fp_list']:,}** | **100.0%** | **{I['n_own']}** | **{I['fp_list']:,}** | **100.0%** | **{I['gfa_list']:,}** | **{I['fp_list']/U['fp_list']:.2f}×** |")

md += [
    "",
    "> *注：为与曼大终版项目保持严格一致，图幅沿用七类标准功能色系，覆盖题目要求的**教学、科研、行政、生活及活动、体育**五大基础功能，并单列**图书及文化**与**医疗及兽医**两类旗舰学科功能。*",
    "",
    "---",
    "",
    f"## 二、曼彻斯特大学（UoM）主要建筑清单（共 {len(uom_items)} 项，沿用终版实测）",
    "",
    "| 编号 | 校图号 | 网格 | 片区 | 功能分区 | 建筑名称 | 具体用途 | 占地面积估算 (㎡) | 参考建筑面积 / 说明 |",
    "|---|---|---|---|---|---|---|---:|---|",
]
for r in uom_items:
    gfa_s = f"约 {r['gfa']:,} ㎡（{r.get('gfabasis','公开参考')}）" if r.get("gfa") else f"未公开（约 {r.get('floors','?')} 层）"
    md.append(f"| {r['id']} | {r.get('num','')} | {r.get('cell','')} | {r['area']} | {CAT_LABEL[r['cat']]} | {r['name']} | {r['uses']} | 约 {r['val']:,}（{r.get('fbasis','校图估算')}） | {gfa_s} |")

md += [
    "",
    "---",
    "",
    f"## 三、伊利诺伊大学香槟分校（UIUC）主要建筑清单（共 {len(uiuc_items)} 项：105 项校有 + 1 项合作研发园）",
    "",
    "| 编号 | 代码 | 网格 | 片区 | 功能分区 | 建筑名称（中英文） | 具体用途 | 占地面积估算 (㎡) | 参考建筑面积 / 口径 |",
    "|---|---|---|---|---|---|---|---:|---|",
]
for r in uiuc_items:
    md.append(f"| {r['id']} | {r.get('num','')} | {r.get('cell','')} | {r['area']} | {CAT_LABEL[r['cat']]} | {r['name']}（{r['name_cn']}） | {r['uses']} | 约 {r['val']:,}（{r['fbasis']}） | 约 {r['gfa']:,} ㎡（{r['gfabasis']}） |")

md += [
    "",
    "---",
    "",
    "## 四、两校校园空间布局与功能分区核心差异对比",
    "",
    "### 1. 宏观尺幅与空间骨架：英式“高密都市走廊” vs 美式“跨双城正交多草坪”",
    "- **曼彻斯特大学（UoM）**：脱胎于 2004 年维多利亚曼大（VUM）与曼彻斯特理工大学（UMIST）的合并，呈现典型的**英国大都市线性织补型校园**。主力建筑沿牛津路（Oxford Road）南北绵延约 2 公里，与曼彻斯特市政交通走廊、医院群（MRI）及城市文化街区无缝混融，空间上高度受限于既成城市肌理；受市区土地稀缺约束，大规模本科住宿与室外球场被迫外迁至 2.8 公里外南郊飞地**法洛菲尔德（Fallowfield）**，古籍珍本馆则独立位于 2.0 公里外市中心**丁斯盖特（Deansgate）**。",
    "- **伊利诺伊大学香槟分校（UIUC）**：作为 1867 年依据《莫里尔法案》建立的美国中西部 Big Ten 旗舰赠地大学（Land-Grant University），其校园建立在广袤平坦的伊利诺伊大草原之上，以赖特街（Wright St）为行政界线横跨香槟（Champaign）与乌尔巴纳（Urbana）两市。全校采取严整的**正南北向正交棋盘街网**，沿中央南北礼仪轴串联起 **Beckman Quad → Bardeen 工程草坪 → Main Quad 主草坪 → South Quad 南草坪** 四级开放绿地系统，核心建成区即达 **525.96 万㎡**（曼大市区四片区的 **5.9 倍**），且可无缝衔接南郊逾 3,000 英亩试验农田与研究园。",
    "",
    "### 2. 开发密度与建筑体量：竖向紧凑（FAR 1.12） vs 水平舒展（FAR 0.32）",
    "- 曼大市区四片区建筑覆盖率达 **27.8%**（牛津路主轴更达 **37%**）、容积率 **1.12**、等效层数 **4.1 层**，校园内单体楼宇（如 MECD 工程大厦、Stopford 医学院）以大进深、高密度复合体为主，街道界面连续紧密。",
    "- UIUC 虽然 105 项核心建筑总基底（**62.39 万㎡**）高达曼大的 **2.77 倍**，但因坐拥超大尺度的礼仪草坪、植物园、运动场与地面缓冲带，核心区建筑覆盖率仅 **11.9%**，容积率 **0.32**（官方 1,783 英亩总规口径 **0.31**），等效地上层数仅 **2.7 层**——在严格 1:10,000 同比例图上，这种“高密线性城市肌理”与“宏大低密草原校园”的视觉反差一目了然。",
    "",
    "### 3. 功能分区逻辑：复合混合织补 vs 清晰六大功能组团",
    "- **教研占比与学科空间分化**：曼大将教学（30.8%）与科研（25.9%）合计 **56.7%** 的基底高强度集中于牛津路—萨克维尔街主轴，国家石墨烯研究所、Royce 中心与文理院系彼此紧邻；UIUC 则形成了极为清晰的**学科板块分区**：格林街以北为世界顶级**工科与超算科研极核**（Beckman、Siebel CS、ECEB、NCSA、MNTL、Loomis、Seitz MRL），主草坪围绕古典人文与基础理科（Altgeld、Lincoln、Noyes、Natural History），南草坪西翼集聚吉斯商学院（BIF + 2025 新建 Wymer Hall）、法学院与艺术设计（Krannert 美术馆 + Siebel 设计中心），南草坪东翼与南延区则是美国顶尖的**现代农业、基因组生物与兽医医学集群**（Woese IGB、国家大豆中心、百年莫罗试验田、兽医学院及教学医院）。",
    "- **体育基础设施的量级鸿沟**：曼大体育建筑占地仅 **13,750 ㎡（6.1%）**，以水上中心和外置法洛菲尔德的 Armitage 中心为主；UIUC 体育建筑基底高达 **114,600 ㎡（18.4%，曼大的 8.3 倍）**，在西南片区形成了完整的 **Big Ten 大学竞技体育城**——60,670 座百年纪念球场、400 英尺穹顶州农中心、34 万尺 ARC 旗舰健身中心、室内橄榄球馆、篮球训练基地、网球与足球田径中心连片布局，深刻体现了美国大型公立大学独特的校园体育文化。",
    "- **生活、能源与交通自给度**：曼大高度依赖城市公共市政电网与牛津路高密度公交走廊，校内行政后勤基底仅占 **6.5%**；而 UIUC 坐落于中小双城环境，必须承担近乎独立市政的运转职能——不仅在东西两翼成片规划了容纳上万学生的本科/研究生生活大社区（西翼 Ikenberry Commons、东翼 ISR / LAR / PAR / FAR 及东南 48 栋果园丘家庭公寓，生活基底 **10.12 万㎡**），更在西区 Oak Street 自建 **84 MW 阿博特热电联产电厂**、庞大 F&S 工程运维基地及全校 **5 座大型多层停车楼**（行政运维基底达 **8.54 万㎡ / 13.7%**），构成了一座高度自给自足的“草原大学城”。",
    "",
    "---",
    "",
    "## 五、同比例可视化成果清单",
    "1. **A2 横向 3 页矢量终版图集（PDF）**：`曼大与UIUC校园平面地图对比_终版.pdf`",
    "2. **4K 审校成品图（3 张 PNG）**：",
    "   - `曼大与UIUC校园平面对比_01_同比例双校主图.png`（严格 **1:10,000**，左含曼大主校区及双飞地全 4 片区，右含 UIUC 3.36×3.00 km 六大板块）",
    "   - `曼大与UIUC校园平面对比_02_UIUC双核放大与指标汇总.png`（严格 **1:5,000** 2.0 倍双核放大 + 七大功能结构对比与分片区指标表）",
    "   - `曼大与UIUC校园平面对比_03_两校全建筑分类索引.png`（两校全部 190 项建筑色标与网格视觉总索引）",
    "3. **同比例交互式网页图集（HTML）**：`曼大与UIUC校园平面地图对比_终版.html`（支持 1:10,000 并排浏览、1:5,000 双核放大、**1:1 真实米制鼠标拖拽叠合对比**、地标一键配对与 190 项实时筛选检索）",
    "4. **多工作表结构化数据簿（Excel）**：`曼大与UIUC主要建筑与空间指标对照.xlsx`",
    "",
]

md_path = os.path.join(OUT_DIR, "曼大与UIUC校园建筑清单与空间布局对比报告.md")
with open(md_path, "w", encoding="utf-8") as f:
    f.write("\n".join(md))
print(f"Saved Markdown report: {md_path} ({os.path.getsize(md_path):,} bytes)")
