#!/usr/bin/env python3
"""Generate:
1. Multi-sheet formatted Excel workbook: 曼大与佐治亚理工主要建筑与空间指标对照.xlsx
2. Complete Markdown analytical report: 曼大与佐治亚理工校园建筑清单与空间布局对比报告.md
"""
import json
import os
import zipfile

BASE = "/Users/zhangqiyue/Desktop/room/gt_manchester_work"
OUT_DIR = "/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与佐治亚理工学院_终版"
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
    "医疗": "医疗健康",
}

uom_items = [x for x in ITEMS if x["school"] == "UOM"]
gt_items  = [x for x in ITEMS if x["school"] == "GT"]
U, G = MACRO["UOM"], MACRO["GT"]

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
    ["佐治亚理工学院 (Georgia Tech · 亚特兰大运营区)", G["n_own"], G["land_w"], G["fp_list"], G["fp_w"], G["gfa_w"], G["cov"], G["far"], G["floors"], G["note_land"]],
    ["GT 官方 Fall 2025 Fact Book 口径 (253 栋 / 400 英亩)", "253 栋", G["land_main_w"], "", "", G["gfa_official_w"], "", G["far_main"], "", "Fall 2025 IRP Fact Book 官方统计：校产 253 栋合计 15,318,523 GSF（142.31 万㎡），主校对外口径 400 英亩（161.87 万㎡），不含 2026 新投用 Tech Square 3 期及部分基金会/PPP 建筑"],
]

sh2 = [["功能分区", "曼大项数", "曼大占地(㎡)", "曼大占比", "GT项数", "GT占地(㎡)", "GT占比", "GT参考建面(㎡)", "GT / 曼大占地倍率"]]
for c in CAT_ORDER:
    uc, gc = U["cats"][c], G["cats"][c]
    sh2.append([CAT_LABEL[c], uc["n"], uc["fp"], f"{uc['pct']}%", gc["n"], gc["fp"], f"{gc['pct']}%", gc["gfa"], round(gc["fp"]/uc["fp"], 2)])
sh2.append(["校有主体合计", U["n_own"], U["fp_list"], "100.0%", G["n_own"], G["fp_list"], "100.0%", G["gfa_list"], round(G["fp_list"]/U["fp_list"], 2)])

def build_bld_sheet(items_list):
    rows = [["编号", "高校", "官方楼号/图号", "图幅网格", "片区", "功能分区", "建筑名称（英文）", "建筑中文名", "具体用途", "实际占地估算 (㎡)", "占地口径", "估算层数", "参考建筑面积 (㎡)", "建筑面积口径/说明"]]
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

W_BLD = [8, 18, 12, 10, 14, 12, 46, 32, 58, 15, 18, 10, 16, 48]
xlsx_path = os.path.join(OUT_DIR, "曼大与佐治亚理工主要建筑与空间指标对照.xlsx")
write_xlsx(xlsx_path, [
    ("两校宏观空间指标总表", sh1, [38, 14, 16, 16, 15, 18, 14, 15, 12, 66]),
    ("七大功能分区占地对照", sh2, [14, 10, 14, 10, 10, 14, 10, 16, 18]),
    ("曼大清单(84项)", build_bld_sheet(uom_items), W_BLD),
    ("佐治亚理工清单(101项)", build_bld_sheet(gt_items), W_BLD),
    ("两校全量总清单(185项)", build_bld_sheet(ITEMS), W_BLD),
])
print(f"Saved Excel workbook: {xlsx_path} ({os.path.getsize(xlsx_path):,} bytes)")

# ==============================================================================
# 2. COMPREHENSIVE MARKDOWN ANALYTICAL REPORT
# ==============================================================================
md = [
    "# 曼彻斯特大学（UoM）与佐治亚理工学院（Georgia Tech）主要建筑清单、占地测算与校园空间布局对比报告",
    "",
    "2026 年 12 月 29 日　｜　依据曼彻斯特大学前次终版项目测量（2026.10 校图）、佐治亚理工学院官方校园地图（`map.gatech.edu`）及 Institutional Research & Planning（IRP）历年官方《Georgia Tech Fact Book》（含 2025 版总量与 Table 9.2 单体建筑 GSF/ASF 清册），结合 OpenStreetMap WGS84 建筑闭合轮廓实测整理",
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
    f"| **佐治亚理工学院（GT · 运营总用地）** | {G['n_own']} | 约 {G['land_w']:.2f} | 约 {G['fp_list']:,} | 约 {G['fp_w']:.2f} | 约 {G['gfa_w']:.2f} | 约 {G['cov']:.1f}% | 约 {G['far']:.2f} | 约 {G['floors']:.1f} 层 |",
    f"| *GT 官方 2025 Fact Book 口径（400 英亩主校）* | *253 栋* | *约 {G['land_main_w']:.2f}（400 英亩）* | *—* | *—* | *约 {G['gfa_official_w']:.2f}（1,532 万 GSF）* | *—* | *约 {G['far_main']:.2f}* | *—* |",
    "",
    "> **测算口径、估算说明与官方总量交叉核验**：",
    "> 1. **曼彻斯特大学（UoM）**：完全沿用前次终版项目测量结果（主清单 84 项占地 225,180 ㎡；市区四大片区总用地 89.04 万㎡，含牛津路 53.3 万㎡、法洛菲尔德 28.9 万㎡、维多利亚公园与丁斯盖特 6.9 万㎡；总建筑基底 24.71 万㎡，总建面 101.44 万㎡，对应 HESA 官方 GIA 逾 88.7 万㎡）。",
    "> 2. **佐治亚理工单体占地面积（约/估算值）**：佐治亚理工官方空间清册（INSITE Net-FM 与 IRP Fact Book）公开发布各建筑总建筑面积（GSF）与净使用面积（ASF），未公开单体精确基底占地面积（footprint）。本文对佐治亚理工全部 **101 项**（100 项校有主力建筑/组团 + 1 项校企合作生命科学创新塔 `G53 Science Square Labs`）均基于 **OpenStreetMap WGS84 闭合建筑轮廓（扣减内院并经 0.5 米网格并集去重，严格校验全部 238 个多边形零重叠、零重复计数，例如自动消除北大道北楼与北大道食堂 780 ㎡垂直叠影）**，采用椭球局部投影鞋带公式计算并取整至 10 ㎡，表中均注明为 **约/估算值（开放图估算）**。",
    "> 3. **佐治亚理工参考建筑面积（GFA）与官方 Fact Book 交叉核验**：本清单中 **92 项**以上直接采信佐治亚理工 IRP Fact Book Table 9.2 官方逐栋 GSF 档案及 2024–2026 基建公报（1 sq ft = 0.092903 ㎡）——如 **North Avenue Apartments** 966,203 GSF（89,763 ㎡）、**Bobby Dodd Stadium + Edge/Rice** 459,618 GSF（42,700 ㎡，2026 范宁中心扩建至 ~56 万 GSF）、**Klaus Advanced Computing** 417,422 GSF（38,780 ㎡）、**George & Scheller Towers（2026）** 416,500 GSF（38,694 ㎡）、**Coda GT 承租超算/计算空间** ~400,000 GSF（37,161 ㎡）、**CRC + 1996 奥运泳馆** 308,514 GSF（28,662 ㎡）、**Robinson (MoSE)** 292,838 GSF（27,206 ㎡）、**Ford ES&T** 292,144 GSF（27,141 ㎡）、**Scheller 商学院一期** 264,432 GSF（24,567 ㎡）、**John Lewis 学生中心** 232,350 GSF（21,586 ㎡）、**Clough 本科学习中心** 229,919 GSF（21,360 ㎡）、**Krone EBB** 223,183 GSF（20,734 ㎡）、**TSRB** 215,248 GSF（19,997 ㎡）、**McCamish 球馆** 203,836 GSF（18,937 ㎡）、**Centennial Research (GTRI)** 198,621 GSF（18,452 ㎡）、**Marcus 纳米科技楼** 194,850 GSF（18,102 ㎡）。清单 100 项校有主体估算总建面 **158.94 万㎡（1,711 万 GSF）**，扣除 2026 新投用 Tech Square 3 期及基金会/兄弟会物业后约 **1,516 万 GSF**，与 Fall 2025 官方 Fact Book 校产总量 **1,531.9 万 GSF（253 栋）** 吻合度达 **99.0%**，且运营容积率（**0.88**）与官方 400 英亩主校容积率（**0.88**）完全一致。",
    "> 4. **权属边界与动态更新说明**：位于校园西南北大道与北侧大道交汇处的 **Science Square Labs**（2024 启用，13 层 36.8 万 GSF，占地 2,560 ㎡，`G53`）属佐治亚理工与 Trammell Crow 校企合作（PPP）生命科学创新区，在图中以**斜线填充标示且不计入校有主体合计**；2026 年 1 月分期启用、9 月正式揭幕的 **Tech Square Phase 3（George Tower | Scheller Tower）** 已纳入最新测算。",
    "",
    "### 1.2 两校七大功能分区占地结构明细对照（校有主体，单位：㎡）",
    "",
    "| 功能分区 | 曼大项数 | 曼大占地 (㎡) | 曼大占比 | GT 项数 | GT 占地 (㎡) | GT 占比 | GT 参考建面 (㎡) | GT / 曼大占地倍率 |",
    "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
]
for c in CAT_ORDER:
    uc, gc = U["cats"][c], G["cats"][c]
    md.append(f"| **{CAT_LABEL[c]}** | {uc['n']} | {uc['fp']:,} | {uc['pct']:.1f}% | {gc['n']} | {gc['fp']:,} | {gc['pct']:.1f}% | {gc['gfa']:,} | {gc['fp']/uc['fp']:.2f}× |")
md.append(f"| **校有主体合计** | **{U['n_own']}** | **{U['fp_list']:,}** | **100.0%** | **{G['n_own']}** | **{G['fp_list']:,}** | **100.0%** | **{G['gfa_list']:,}** | **{G['fp_list']/U['fp_list']:.2f}×** |")

md += [
    "",
    "> *注：为与曼大终版项目保持严格一致，图幅沿用七类标准功能色系，覆盖题目要求的**教学、科研、行政、生活及活动、体育**五大基础功能，并单列**图书及文化**与**医疗健康**两类关键功能以凸显两校在文博图书馆与医学板块上的结构差异。*",
    "",
    "---",
    "",
    "## 二、曼彻斯特大学（UoM）主要建筑清单（84 项，沿用前次终版实测）",
    "",
    "| 编号 | 校图号 | 网格 | 片区 | 功能分区 | 建筑名称 | 具体用途 | 实际占地估算 (㎡) | 口径说明 |",
    "|---|---|---|---|---|---|---|---:|---|",
]
for r in uom_items:
    md.append(f"| {r['id']} | {r.get('num','—')} | {r.get('cell','—')} | {r.get('area','')} | {CAT_LABEL[r['cat']]} | {r['name']} | {r['uses']} | 约 {r['val']:,} | {r.get('fbasis','开放图估算')}（约 {r.get('floors','?')} 层） |")

md += [
    "",
    "---",
    "",
    "## 三、佐治亚理工学院（Georgia Tech）主要建筑清单（100 项校有主体 + 1 项校企合作创新塔）",
    "",
    "| 编号 | 官方楼号 | 网格 | 片区 | 功能分区 | 建筑名称（英文 / 中文） | 具体用途 | 实际占地估算 (㎡) | 参考建筑面积 (㎡) | 建筑面积口径说明 |",
    "|---|---|---|---|---|---|---|---:|---:|---|",
]
for r in gt_items:
    tag = " *(校企合作/不计入校有)*" if r.get("partner") else ""
    md.append(f"| {r['id']} | #{r.get('num','—')} | {r.get('cell','—')} | {r.get('area','')} | {CAT_LABEL[r['cat']]} | **{r['name']}**<br>{r['name_cn']}{tag} | {r['uses']} | 约 {r['val']:,} | 约 {r['gfa']:,} | {r['gfabasis']} |")

md += [
    "",
    "---",
    "",
    "## 四、两校校园空间布局与功能分区核心差异分析",
    "",
    "### 4.1 宏观形态与城市界面：英式“线性都市走廊” vs 美式“跨高速中城双创核”",
    "- **曼彻斯特大学（开放线性走廊 + 远郊飞地）**：总用地 **89.04 万㎡**，主校区沿 **牛津路（Oxford Road）** 呈约 2 km 南北线性带状延伸，北端整合原 UMIST 萨克维尔街工科片区、中段以老四方院与主图书馆为核心、南端直抵皇家医院医疗区，建筑紧贴市政公交走廊高密织补（主轴覆盖率 37.3%、容积率 **1.61**）。受市中心土地约束，将 28.9 万㎡的本科住宿与大尺度球场整体外置于 2.8 km 外的 **法洛菲尔德飞地**，并将百年古籍馆 **John Rylands Library** 独立嵌入市中心丁斯盖特商业街。",
    "- **佐治亚理工学院（连片中城高地 + 跨高速缝合双翼）**：亚特兰大中城运营总用地 **180.84 万㎡**（曼大的 **2.03 倍**，官方核心校 400 英亩），依托 1888 年建校的“历史山丘（Historic Hill）”向西、向北连续延展，形成被北大道、北侧大道、第十街与 **14 车道 I-75/I-85 市中心高速（Downtown Connector）** 围合的完整独立校园。尤为独特的是，GT 自 2003 年起通过拓宽改造 **第五街步行景观桥（Fifth Street Bridge）** 主动跨越高速屏障，在亚特兰大中城核心建成 **Tech Square（科技广场 1–3 期）**——集商学院、TSRB、Coda 21 层超算塔、Centergy 孵化器及 2026 年落成的 18/14 层 **George & Scheller 双子塔**于一体，局部容积率逾 **2.6**；2024 年又在西南端跨越北大道打造 18 英亩生命科学创新极 **Science Square**，形成极具现代都市活力的“**一核连片、东西双翼产城融合**”格局。",
    "",
    "### 4.2 功能分区比例：曼大“教研单极绝对主导” vs GT“四足均衡 + 体育强项”",
    "- **教学与科研占比（56.7% vs 42.4%）**：曼大主清单中教学（30.8%）与科研（25.9%）合计占 **56.7%**，呈现典型的欧洲研究型综合大学核心区高浓度学术集聚；佐治亚理工教研绝对占地（**19.37 万㎡**）反而达曼大（12.75 万㎡）的 **1.52 倍**，但因校内同时承载大规模住宿、体育与立体停车，教研占比被稀释至 **42.4%**，其中科研占地（98,620 ㎡，21.6%）甚至反超教学（95,090 ㎡，20.8%），高度呼应其 **2025 财年 14.71 亿美元科研经费（GTRI 独占 9.64 亿美元）** 的重科研基因。",
    "- **生活住宿与社区形态（14.4% vs 21.3%）**：曼大校内生活区占地 32,360 ㎡（且主力宿舍在 2.8 km 外法洛菲尔德）；佐治亚理工则在主校东西两翼、北大道奥运村与东区 39 栋兄弟会/姐妹会社区（Greek Row）形成 **97,090 ㎡** 基底、**10,313 个床位**的校内立体居住带，实现“步行 5–10 分钟直达教室、实验室与球场”的紧凑美式住校体验。",
    "- **体育与奥运遗产的巨大落差（6.1% vs 13.5%，4.47×）**：这是两校最悬殊的功能分水岭之一。曼大体育建筑仅占 13,750 ㎡（市中心 Sugden/水上中心 + 法洛菲尔德 Armitage）；佐治亚理工则将 **1996 年亚特兰大奥运会遗产**与 NCAA ACC 联盟顶级竞技深度融入校园——校内坐拥 5.5 万座 **Bobby Dodd 橄榄球场**（19,050 ㎡基底）、保留奥运泳池的 **CRC 体育中心**（12,130 ㎡）、8,600 座 **McCamish 篮球馆**（9,390 ㎡）、**Brock 室内橄榄球训练馆**（7,760 ㎡）及网球/棒球/垒球/排球场馆群，体育占地高达 **61,530 ㎡**，为曼大的 **4.47 倍**。",
    "- **学科光谱差异——医疗与文博（16.4% vs 2.6%）**：曼彻斯特大学作为全科型综合大学，拥有庞大的医学与生命科学楼群（Stopford 等医疗占地 16,900 ㎡，占 **7.5%**）及深厚的人文馆藏（主图书馆、曼大博物馆、惠特沃斯美术馆、John Rylands 合计 20,010 ㎡，占 **8.9%**）；而佐治亚理工作为纯理工特色强校，**不设附属医学院与教学医院**（生物医学工程系与埃默里大学联合办学），校内医疗设施仅 **Stamps Health Services** 校医院 1 栋（1,850 ㎡，占 **0.4%**），文博类以 **Price Gilbert + Crosland 图书馆双核**、**Ferst 艺术中心**及 **Global Learning Center** 为主（10,180 ㎡，占 **2.2%**）。",
    "- **交通基础设施与开发强度（行政后勤 6.5% vs 20.1%，FAR 1.12 vs 0.88）**：曼大依托全英最繁忙的牛津路公交走廊，校内极少兴建大型地面/多层停车库，行政后勤仅占 **6.5%**；而地处汽车主导型美国南部大都市的佐治亚理工，在校园外环与核心节点共建有 **10 座大型多层停车楼**（如 Tech Square、Student Center、Peters Park 屋顶球场停车楼、North Campus、Curran、CRC、GTRI 14 街停车楼等，仅停车楼群即贡献约 6.0 万㎡基底与逾 220 万 GSF 建面），使行政与基础设施占比升至 **20.1%**，同时也将全校建筑覆盖率维持在 **25.2%**、容积率保持在 **0.88**——显著高于美国郊区草原大学（如 UIUC FAR 0.32），成为全美最紧凑、最都市化的公立理工名校之一。",
    "",
    "---",
    "",
    "## 五、交付成果清单",
    "",
    "- **同比例尺矢量图册 PDF（A2 横向 3 页）**：`曼大与佐治亚理工校园平面地图对比_终版.pdf`",
    "- **4K 高清静态平面图（3 张）**：",
    "  - `曼大与佐治亚理工校园平面对比_01_同比例双校主图.png`（严格 **1:8,000** 并排对比两校全景）",
    "  - `曼大与佐治亚理工校园平面对比_02_佐治亚理工双核放大与曼大飞地指标.png`（严格 **1:4,000** GT 双核 2.0× 精密放大 + 严格 **1:8,000** 曼大双飞地 + 完整功能/片区数据表）",
    "  - `曼大与佐治亚理工校园平面对比_03_两校全建筑分类索引.png`（185 项全建筑分类网格索引）",
    "- **交互式同比例网页图集（单文件离线可用）**：`曼大与佐治亚理工校园平面地图对比_终版.html`（支持 1:8,000 / 1:4,000 缩放、七类功能筛选、地标一键配对、**1:1 真实米制透明拖拽叠合比尺**及 185 项检索）",
    "- **多表格式化 Excel 数据簿**：`曼大与佐治亚理工主要建筑与空间指标对照.xlsx`",
    "- **完整 Markdown 对比分析报告**：`曼大与佐治亚理工校园建筑清单与空间布局对比报告.md`",
]

md_path = os.path.join(OUT_DIR, "曼大与佐治亚理工校园建筑清单与空间布局对比报告.md")
with open(md_path, "w", encoding="utf-8") as f:
    f.write("\n".join(md) + "\n")
print(f"Saved Markdown report: {md_path} ({os.path.getsize(md_path):,} bytes)")
