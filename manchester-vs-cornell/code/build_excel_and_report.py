#!/usr/bin/env python3
"""Generate:
1. Multi-sheet formatted Excel workbook: 曼大与康奈尔主要建筑与空间指标对照.xlsx
2. Complete Markdown analytical report: 曼大与康奈尔校园建筑清单与空间布局对比报告.md
"""
import json
import os
import zipfile

BASE = "/Users/zhangqiyue/Desktop/room/cornell_manchester_work"
OUT_DIR = "/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与康奈尔大学_终版"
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

uom_items = [x for x in ITEMS if x["school"] == "UOM"]
cu_items  = [x for x in ITEMS if x["school"] == "CU"]
U, C = MACRO["UOM"], MACRO["CU"]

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
  <fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF1C2A35"/></fgColor></fill></fills>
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
    ["高校名称", "主清单校有项数", "核心校园用地 (万㎡)", "清单建筑占地 (㎡)", "总建筑占地 (万㎡)", "总建筑面积 GFA (万㎡)", "建筑覆盖率 (%)", "估算容积率 (FAR)", "等效地上层数", "用地与核算口径说明"],
    ["曼彻斯特大学 (UoM)", U["n_own"], U["land_w"], U["fp_list"], U["fp_w"], U["gfa_w"], U["cov"], U["far"], U["floors"], U["note_land"]],
    ["康奈尔大学 (Cornell · 伊萨卡核心主校 745 英亩)", C["n_own"], C["land_w"], C["fp_list"], C["fp_w"], C["gfa_w"], C["cov"], C["far"], C["floors"], C["note_land"]],
    ["康奈尔 OSM 连片校园口径（含双峡谷/植物园/高尔夫）", "548 栋", C["land_osm_w"], 521897, 52.19, C["gfa_w"], 9.4, C["far_osm"], C["floors"], "OSM r11625564 实测连片校园 555.14 万㎡（1,371.8 英亩）；官方广义东山校地 2,300 英亩（930.78 万㎡），不含远郊 Arnot Forest 及 Geneva AgriTech 校区"],
]

sh2 = [["功能分区", "曼大项数", "曼大占地(㎡)", "曼大占比", "康奈尔项数", "康奈尔占地(㎡)", "康奈尔占比", "康奈尔官方建面(㎡)", "康奈尔 / 曼大占地倍率"]]
for c in CAT_ORDER:
    uc, cc = U["cats"][c], C["cats"][c]
    sh2.append([CAT_LABEL[c], uc["n"], uc["fp"], f"{uc['pct']}%", cc["n"], cc["fp"], f"{cc['pct']}%", cc["gfa"], round(cc["fp"] / uc["fp"], 2)])
sh2.append(["校有主体合计", U["n_own"], U["fp_list"], "100.0%", C["n_own"], C["fp_list"], "100.0%", C["gfa_list"], round(C["fp_list"] / U["fp_list"], 2)])

def build_bld_sheet(items_list):
    rows = [["编号", "高校", "官方楼号/图号", "图幅网格", "片区", "所有制分区", "功能分区", "建筑名称（英文）", "建筑中文名", "具体用途", "实际占地估算 (㎡)", "占地口径", "估算层数", "参考建筑面积 (㎡)", "建筑面积口径/说明"]]
    for r in items_list:
        sk = r["school"]
        gfa_v = r.get("gfa") or ""
        gfa_b = r.get("gfabasis") or (f"未公开（约 {r.get('floors','')} 层）" if r.get("floors") else "未公开")
        rows.append([
            r["id"], META[sk]["short"], r.get("num", ""), r.get("cell", ""),
            r.get("area", ""), r.get("cu_tier", "UoM" if sk == "UOM" else ""),
            CAT_LABEL[r["cat"]], r["name"], r.get("name_cn", r["name"]),
            r["uses"], r["val"], f"约/估算（{r.get('fbasis', '开放图估算')}）",
            r.get("floors", ""), gfa_v, gfa_b
        ])
    return rows

W_BLD = [8, 18, 13, 9, 14, 16, 12, 46, 32, 58, 15, 18, 9, 16, 50]
xlsx_path = os.path.join(OUT_DIR, "曼大与康奈尔主要建筑与空间指标对照.xlsx")
write_xlsx(xlsx_path, [
    ("两校宏观空间指标总表", sh1, [40, 14, 16, 16, 15, 18, 14, 15, 12, 68]),
    ("七大功能分区占地对照", sh2, [14, 10, 14, 10, 12, 16, 11, 18, 20]),
    ("曼大清单(84项)", build_bld_sheet(uom_items), W_BLD),
    ("康奈尔清单(112项)", build_bld_sheet(cu_items), W_BLD),
    ("两校全量总清单(196项)", build_bld_sheet(ITEMS), W_BLD),
])
print(f"Saved Excel workbook: {xlsx_path} ({os.path.getsize(xlsx_path):,} bytes)")

# ==============================================================================
# 2. COMPREHENSIVE MARKDOWN ANALYTICAL REPORT
# ==============================================================================
md = [
    "# 曼彻斯特大学（UoM）与美国康奈尔大学（Cornell University）主要建筑清单、占地测算与校园空间布局对比报告",
    "",
    "2026 年 12 月 30 日　｜　依据曼彻斯特大学前次终版项目测量（2026.10 校图）、康奈尔大学官方 2026 年 2 月版校园地图（`cornell_campus_map_2026.pdf`）、康奈尔设施与校园服务部（FCS）生产级地理信息数据库（`gis.fcs.cornell.edu` Production Buildings FeatureServer）及官方设施清册（`findfacilities-prod.fcs.cornell.edu` 逐栋 GSF/ASF 档案），结合 20 块 OpenStreetMap 伊萨卡地形水系瓦片交叉核验整理",
    "",
    "---",
    "",
    "## 一、两校宏观空间指标与功能分区对比总览",
    "",
    "### 1.1 两校核心校园空间指标汇总（同口径对照）",
    "",
    "| 高校名称 | 主清单校有项数 | 核心校园用地 (万㎡) | 清单建筑占地估算 (㎡) | 总建筑占地 (万㎡) | 总建筑面积 GFA (万㎡) | 建筑覆盖率 | 估算容积率 (FAR) | 等效地上层数 |",
    "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    f"| **曼彻斯特大学（UoM）** | {U['n_own']} | 约 {U['land_w']:.2f} | 约 {U['fp_list']:,} | 约 {U['fp_w']:.2f} | 约 {U['gfa_w']:.2f} | 约 {U['cov']:.1f}% | 约 {U['far']:.2f} | 约 {U['floors']:.1f} 层 |",
    f"| **康奈尔大学（Cornell · 核心主校 745 英亩）** | {C['n_own']} | 约 {C['land_w']:.2f} | 约 {C['fp_list']:,} | 约 {C['fp_w']:.2f} | 约 {C['gfa_w']:.2f} | 约 {C['cov']:.1f}% | 约 {C['far']:.2f} | 约 {C['floors']:.1f} 层 |",
    f"| *康奈尔 OSM 连片校园口径（含峡谷/植物园/高尔夫）* | *548 栋* | *约 {C['land_osm_w']:.2f}（1,372 英亩）* | *约 521,897* | *约 52.19* | *约 {C['gfa_w']:.2f}* | *约 9.4%* | *约 {C['far_osm']:.2f}* | *约 {C['floors']:.1f} 层* |",
    "",
    "> **测算口径、估算说明与官方总量交叉核验**：",
    "> 1. **曼彻斯特大学（UoM）**：完全沿用前次终版项目测量结果（主清单 84 项占地 225,180 ㎡；市区四大片区总用地 89.04 万㎡，含牛津路 53.3 万㎡、法洛菲尔德 28.9 万㎡、维多利亚公园与丁斯盖特 6.9 万㎡；总建筑基底 24.71 万㎡，总建面 101.44 万㎡，对应 HESA 官方 GIA 逾 88.7 万㎡）。",
    "> 2. **康奈尔大学单体占地面积（约/估算值）**：康奈尔官方设施清册（Facilities Inventory）公开发布每栋建筑的总建筑面积（Gross Area, GSF）与净使用面积（Net Area, ASF），未在文字目录中单列单体基底占地面积（footprint）。本文直接调用康奈尔官方 **FCS Production GIS 测绘建筑轮廓层（407 个闭合多边形）**，扣减内院天井并经 **0.5 米网格并集去重与全量两两零重叠校验**（例如自动消除 `C27` 人类生态大楼 `#1011` 与坡地下方森林家车库 `#1011P` 之间 **3,226 ㎡** 垂直叠影，以及将坐落于霍伊停车楼顶棚的谢尔科普夫新闻塔 `#2629` 仅计建面 7,294 GSF 而不重复计占地），采用 WGS84 椭球局部投影鞋带公式计算并取整至 10 ㎡，表中均注明为 **约/估算值（FCS GIS估算）**。",
    "> 3. **康奈尔参考建筑面积（GFA）100% 官方实测核验**：本清单中全部 **111 项校有主体**均直接取自康奈尔官方 `findfacilities-prod.fcs.cornell.edu` 实时数据库逐栋 **Gross Area (GSF)**（1 sq ft = 0.09290304 ㎡），如 **Veterinary Medical Center** 323,122 GSF（30,019 ㎡）、**Olin + 地下 Kroch 图书馆** 339,639 GSF（31,553 ㎡）、**Baker + S.T. Olin 化学双翼** 343,392 GSF（31,902 ㎡）、**Hoy Road 停车楼** 289,666 GSF（26,911 ㎡）、**Weill Hall** 279,779 GSF（25,992 ㎡）、**Mann 图书馆（含扩建）** 247,182 GSF（22,964 ㎡）、**Clark Hall** 237,445 GSF（22,059 ㎡）、**Rhodes Hall** 213,948 GSF（19,876 ㎡）、**Physical Sciences Building** 202,960 GSF（18,856 ㎡），以及最新建成的 **Computing & Information Science Building（2024–2025）** 132,191 GSF、**Atkinson Hall（2025）** 107,024 GSF 与 **Meinig Fieldhouse（2026）** 100,448 GSF。清单 111 项校有主体合计 **1,643 万 GSF（152.64 万㎡）**，覆盖伊萨卡主校图幅内全部 548 栋校产基底的 **98.8%** 与建筑面积的 **99%+**，并完全吻合校方宣传口径（“主校 745 英亩、逾 260 栋主要建筑、超 1,400–1,600 万平方英尺”）。",
    "> 4. **权属边界与公私双轨说明**：位于塔路东侧的 **Robert W. Holley Center（`C54`，`#2725/2726/2729`，占地 1,620 ㎡）** 属美国联邦农业部农业研究局（USDA-ARS）所有与运营，在图中以**斜线填充标示且不计入康奈尔校有合计**；清单同时精准标注每栋建筑的康奈尔特有所有制分区——**私立捐赠学院（Endowed，60.31 万㎡）**、**纽约州立契约学院（SUNY Contract College，40.73 万㎡）**与**学生生活与体育区（SCL Zone，47.93 万㎡）**。",
    "",
    "### 1.2 两校七大功能分区占地结构明细对照（校有主体，单位：㎡）",
    "",
    "| 功能分区 | 曼大项数 | 曼大占地 (㎡) | 曼大占比 | 康奈尔项数 | 康奈尔占地 (㎡) | 康奈尔占比 | 康奈尔官方建面 (㎡) | 康奈尔 / 曼大占地倍率 |",
    "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
]
for c in CAT_ORDER:
    uc, cc = U["cats"][c], C["cats"][c]
    md.append(f"| **{CAT_LABEL[c]}** | {uc['n']} | {uc['fp']:,} | {uc['pct']:.1f}% | {cc['n']} | {cc['fp']:,} | {cc['pct']:.1f}% | {cc['gfa']:,} | {cc['fp']/uc['fp']:.2f}× |")
md.append(f"| **校有主体合计** | **{U['n_own']}** | **{U['fp_list']:,}** | **100.0%** | **{C['n_own']}** | **{C['fp_list']:,}** | **100.0%** | **{C['gfa_list']:,}** | **{C['fp_list']/U['fp_list']:.2f}×** |")

md += [
    "",
    "> *注：为与曼大终版项目保持严格一致，图幅沿用七类标准功能色系，完整涵盖题目要求的**教学、科研、行政、生活及活动、体育**五大基础功能，并单列**图书及文化**与**医疗及兽医**两类关键功能，以凸显康奈尔作为常春藤全科研究型暨土地赠与名校在图书馆/博物馆与全美第一兽医医疗城上的体量特色。*",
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
    "## 三、康奈尔大学（Cornell University）主要建筑清单（111 项校有主体 + 1 项联邦 USDA 合作中心）",
    "",
    "| 编号 | 官方楼号 | 网格 | 片区 | 所有制 | 功能分区 | 建筑名称（英文 / 中文） | 具体用途 | 实际占地估算 (㎡) | 官方参考建面 (㎡) | 建筑面积口径说明 |",
    "|---|---|---|---|---|---|---|---|---:|---:|---|",
]
for r in cu_items:
    tag = " *(联邦合作/不计入校有)*" if r.get("partner") else ""
    md.append(f"| {r['id']} | #{r.get('num','—')} | {r.get('cell','—')} | {r.get('area','')} | {r.get('cu_tier','')} | {CAT_LABEL[r['cat']]} | **{r['name']}**<br>{r['name_cn']}{tag} | {r['uses']} | 约 {r['val']:,} | 约 {r['gfa']:,} | {r['gfabasis']} |")

md += [
    "",
    "---",
    "",
    "## 四、两校校园空间布局与功能分区核心差异分析",
    "",
    "### 4.1 地形与空间骨架：英式“平坦都市走廊” vs 常春藤“双峡谷高地多四方院”",
    "- **曼彻斯特大学（线性都市走廊 + 远郊飞地）**：市区四片区净用地 **89.04 万㎡**，主校区沿 **牛津路（Oxford Road）** 呈约 2 km 南北线性带状延伸，平地街区与市政干道无缝混融（主轴建筑覆盖率 **37.3%**、容积率 **1.61**、等效 **4.1 层**）。受高密度大都市地价约束，将 28.9 万㎡的本科住宿与大型运动场整体剥离至 2.8 km 外的 **法洛菲尔德飞地**，并将百年古籍馆 **John Rylands Library** 嵌入丁斯盖特商业街。",
    "- **康奈尔大学（双深峡谷界定的连片山丘巨校）**：伊萨卡核心主校用地 **301.49 万㎡（745 英亩，曼大的 3.39 倍）**，若纳入连片峡谷、比比湖、康奈尔植物园、罗伯特·特伦特·琼斯高尔夫球场与果园则达 **555.14 万㎡（OSM 实测 1,372 英亩）**。校园盘踞俯瞰卡尤加湖的东山台地，北有 **瀑布溪大峡谷（Fall Creek Gorge）与比比湖**、南有 **卡斯卡迪拉大峡谷（Cascadilla Gorge）** 天然切割，形成极为壮阔的三级组团布局：经由 70 余座跨谷桥梁，将西坡的 **西区住宿书院**、中央台地的 **文理 / 工程 / 农业三大古典四方院**、北峡谷对岸的 **北区大一宿舍城** 以及东山延伸带的 **植物园与兽医医疗城** 连为一体。整体覆盖率 **17.1%**、FAR **0.51**、等效 **3.0 层**，但在中央教研核心（46 项占地 14.54 万㎡、建面 62.56 万㎡）仍保持高达 **4.3 层** 的学术集聚强度。",
    "",
    "### 4.2 独步常春藤的“公私合营双轨制”在校园空间上的直接投影",
    "- 康奈尔是常春藤联盟中唯一融合**私立捐赠学院（Endowed Colleges）**与**纽约州立土地赠与契约学院（SUNY Statutory/Contract Colleges）**的大学，这一制度基因在我们的平面图与 FCS 清册中呈现出清晰的**“西私东公”东西分异**：",
    "  - **西中核（Endowed，45 项，60.31 万㎡建面）**：以 1866 年创校三石楼（Morrill/White/McGraw）和麦格劳钟楼为起点，环绕文理四方院与工程四方院布局文理、建筑艺术（Sibley/Milstein）、商学院（Sage/Statler）、法学院（Myron Taylor）、工学院（Duffield/Upson/Phillips/Rhodes）及 2014/2025 双计算大楼（Gates + 新 CIS 楼）。",
    "  - **中东与东翼（Contract SUNY，27 项，40.73 万㎡建面）**：由农业四方院向东沿 **Tower Road** 延展至东山，汇聚农业与生命科学学院（CALS）、人类生态学院（MVR/Human Ecology）、劳资关系学院（Ives）、博伊斯·汤普森植物所（BTI）、大型科研温室群、教学乳牛场以及全美第一的兽医学院，形成绵延 1.8 公里的农生与兽医科研走廊。",
    "",
    "### 4.3 功能分区比例对比：教研集约度、住校书院、体育城与医疗版图的四大分野",
    "- **教研占比与绝对体量（曼大 56.7% vs 康奈尔 41.1%）**：曼大主清单中教学（30.8%）与科研（25.9%）占比高达 **56.7%**，呈现典型的欧洲研究型综合大学高浓度核心区特征；康奈尔教研绝对占地（**21.15 万㎡**）和总建面（**73.61 万㎡**）分别达曼大的 **1.66 倍**与更高水平，且在校友球场正下方深埋周长 768 米的 **威尔逊同步辐射加速器（CHESS）**，仅因校内同步承载万床住宿、超大规模体育城与自建能源设施，教研占地占比才降至 **41.1%**。",
    "- **生活住宿与“南北西”三翼住校体系（曼大 14.4% vs 康奈尔 21.9%，3.49×）**：曼大生活建筑基底仅 3.24 万㎡且本科住宿远置法洛菲尔德；康奈尔则构建了全美典范级分层住校体系——大一新生全部聚居瀑布溪北岸 **北区宿舍城**（含 2021–2022 年 NCRE 斥资新建的 Toni Morrison、Ganędagǫ:、RBG、胡适、McClintock 五大现代书院与传统 Balch/Dickson/Donlon/Risley），大二及以上升入图书馆大草坡下方的 **西区五大住宿书院与贝克哥特群**，研究生与家庭聚居 **哈斯布鲁克 29 栋公寓村**，辅以校有兄弟会/合作社与大学镇缘宿舍，合计基底高达 **11.29 万㎡（39.54 万㎡建面）**，为曼大的 **3.49 倍**。",
    "- **体育竞技与极寒气候适应（曼大 6.1% vs 康奈尔 12.7%，4.78×）**：曼大体育建筑仅 1.38 万㎡；康奈尔在卡斯卡迪拉峡谷北岸沿 Campus Road 形成宏大的常春藤竞技体育城——既有 1914 年悬崖看台 **谢尔科普夫 2.5 万人橄榄球场**、1915 年 **巴顿室内田径大厅**、传奇冰球圣殿 **莱纳冰球馆**、**巴特尔斯篮球馆**、**蒂格尔泳馆**与东山 **赖斯网球中心 / 奥克斯利马球馆**，更有 **2026 年最新落成的 8,158 ㎡ 梅尼格室内草坪体育馆（Meinig Fieldhouse）**，以大跨度室内场馆破解纽约上州漫长雪季训练难题，体育基底达 **6.57 万㎡（曼大 4.78 倍）**。",
    "- **医疗与文博板块的结构性反转**：",
    "  - **医疗及兽医（曼大 7.5% vs 康奈尔 8.6%，2.61×）**：曼彻斯特大学将医学院（Stopford）直接嵌入牛津路主轴并与曼彻斯特皇家医院紧邻；康奈尔的人类医学院（**Weill Cornell Medicine**）远驻纽约市曼哈顿上东区，但在伊萨卡主校东翼建成占地 **4.42 万㎡**、建面 **10.04 万㎡** 的世界级 **兽医医疗城**（含全校最大单体 32.3 万 GSF 兽医医疗中心、纽约州兽医诊断室、10 层兽医科研塔与马医研究园）及中心区 **Cornell Health 校医院**。",
    "  - **图书及文化（曼大 8.9% vs 康奈尔 5.8%，1.49×）**：两校皆具深厚人文底蕴——曼大坐拥主图书馆、曼大博物馆、惠特沃斯美术馆与丁斯盖特 John Rylands 古籍馆；康奈尔则以 **奥林 + 地下克罗赫三层珍本/亚洲馆（34.0 万 GSF）**、**尤里斯图书馆与麦格劳钟楼**、**曼恩生命科学总馆（24.7 万 GSF）**、**400 万册高密度典藏库**、**贝聿铭约翰逊艺术博物馆**、**施瓦茨演艺中心**及 **康奈尔植物园** 构成 2.98 万㎡基底、10.85 万㎡建面的世界级文化矩阵。",
    "- **市政依托 vs 独立大学城后勤（行政后勤 6.5% vs 10.0%，3.54×）**：曼大深度依托曼彻斯特市公共交通与市政管网；地处小城伊萨卡的康奈尔则宛如高度自治的独立大学城——校内自建热电联产厂（CHP）、对接卡尤加湖深水冷源（Lake Source Cooling）的制冷站、自来水净水厂、多层停车楼（Hoy/Forest Home）及完整东校运维基地，将气候可持续与大型校园自治融为一体。",
    "",
    "---",
    "",
    "## 五、交付成果清单",
    "",
    "- **同比例尺矢量图册 PDF（A2 横向 3 页）**：`曼大与康奈尔校园平面地图对比_终版.pdf`",
    "- **4K 高清静态平面图（3 张）**：",
    "  - `曼大与康奈尔校园平面对比_01_同比例双校主图.png`（严格 **1:10,000** 并排对比曼大全部四片区与康奈尔伊萨卡全景）",
    "  - `曼大与康奈尔校园平面对比_02_康奈尔双核放大与指标汇总.png`（严格 **1:5,000** 康奈尔东西双核 2.0× 精密放大 + 七大功能与分片区完整对照表）",
    "  - `曼大与康奈尔校园平面对比_03_两校全建筑分类索引.png`（196 项对称 28 行全建筑分类网格索引）",
    "- **交互式同比例网页图集（单文件离线可用）**：`曼大与康奈尔校园平面地图对比_终版.html`（支持 1:10,000 / 1:5,000 缩放、七类功能筛选、地标一键配对、**1:1 真实米制透明拖拽叠合比尺**及 196 项检索）",
    "- **多表格式化 Excel 数据簿**：`曼大与康奈尔主要建筑与空间指标对照.xlsx`",
    "- **完整 Markdown 对比分析报告**：`曼大与康奈尔校园建筑清单与空间布局对比报告.md`",
]

md_path = os.path.join(OUT_DIR, "曼大与康奈尔校园建筑清单与空间布局对比报告.md")
with open(md_path, "w", encoding="utf-8") as f:
    f.write("\n".join(md) + "\n")
print(f"Saved Markdown report: {md_path} ({os.path.getsize(md_path):,} bytes)")
