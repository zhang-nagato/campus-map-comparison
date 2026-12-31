#!/usr/bin/env python3
"""Generate:
1. Multi-sheet formatted Excel workbook: 曼大与牛津大学主要建筑与空间指标对照.xlsx
2. Complete Markdown analytical report: 曼大与牛津大学校园建筑清单与空间布局对比报告.md
"""
import json
import os
import zipfile

BASE = "/Users/zhangqiyue/Desktop/room/oxford_manchester_work"
OUT_DIR = "/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与英国牛津大学_终版"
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
    "生活": "生活及书院",
    "体育": "体育",
    "文博": "图书及文化",
    "医疗": "医疗健康",
}

uom_items = [x for x in ITEMS if x["school"] == "UOM"]
oxf_items = [x for x in ITEMS if x["school"] == "OXF"]
U, O = MACRO["UOM"], MACRO["OXF"]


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
  <fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF1C2A35"/></fgColor></patternFill></fill></fills>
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


sh1_macro = [
    ["对比维度", "曼彻斯特大学 (UoM)", "英国牛津大学 (Oxford)", "牛津 / 曼大倍率", "数据来源与统计口径说明"],
    ["校园空间原型", "开放式红砖都市主轴走廊 + 远郊宿舍飞地", "千年无围墙联邦书院制大学城（校城一体）", "—", "曼大沿牛津路 2km 线性发展；牛津 38+4 所书院与中央院系嵌入整座古城"],
    ["核心运营用地（万㎡）", U["land_w"], O["land_w"], round(O["land_w"] / U["land_w"], 2), "曼大为前次终版市区四片区 89.04 万㎡；牛津为 OSM 中央校产+大学公园+伊夫利+植物园（不含东郊海丁顿临床园）"],
    ["清单统计建筑/书院项数", U["n_own"], O["n_own"], round(O["n_own"] / U["n_own"], 2), "曼大沿用终版 84 项；牛津含 50 处中央教研文博体医行政楼群 + 38 所核心书院 + 4 所永久私人学堂（1,228 个多边形）"],
    ["清单建筑总占地（㎡）", U["fp_list"], O["fp_list"], round(O["fp_list"] / U["fp_list"], 2), "WGS84 椭球投影鞋带法 + 零重叠网格并集实测，均取整至 10 ㎡（开放图估算）"],
    ["全校口径建筑基底（万㎡）", U["fp_w"], O["fp_w"], round(O["fp_w"] / U["fp_w"], 2), "牛津其中中央大学 50 项占 16.22 万㎡，38+4 所独立自治书院占 25.41 万㎡"],
    ["估算总建筑面积（万㎡）", U["gfa_w"], O["gfa_w"], round(O["gfa_w"] / U["gfa_w"], 2), "牛津中央 50 项 54.10 万㎡（加海丁顿临床园吻合 HESA 官方 66.34 万㎡ GIA）+ 独立书院 64.83 万㎡"],
    ["建筑覆盖率（%）", U["cov"], O["cov"], round(O["cov"] / U["cov"], 2), "曼大主轴高达 37.3%，全校平均 27.8%；牛津坐拥大学公园与大片书院花园，平均 22.3%"],
    ["估算综合容积率（FAR）", U["far"], O["far"], round(O["far"] / U["far"], 2), "曼大主轴 1.61、全校 1.12；牛津古城严格限高保护天际线，综合 FAR 约 0.64"],
    ["平均等效建筑层数（层）", U["floors"], O["floors"], round(O["floors"] / U["floors"], 2), "曼大多为 4–8 层现代框架楼；牛津书院多为 2.5–3.2 层历史方庭，科学区新楼达 4.5–6 层"],
    ["在籍学生规模（约人）", 46000, 27000, 0.59, "曼大约 4.6 万（英国最大单校之一）；牛津约 2.7 万（本科约 1.25 万、研究生约 1.38 万）"],
    ["生均估算建面（㎡/人）", round(U["gfa_tot"] / 46000, 1), round(O["gfa_tot"] / 27000, 1), round((O["gfa_tot"] / 27000) / (U["gfa_tot"] / 46000), 2), "牛津生均空间达曼大约 2.0 倍，且每名学生均归属自治书院并享有独立庭院/餐厅/图书馆"],
]

sh2_cats = [["功能分区", "曼大项数", "曼大占地估算 (㎡)", "曼大占比 (%)", "牛津项数", "牛津占地估算 (㎡)", "牛津占比 (%)", "牛津估算建面 (㎡)", "占地倍率 (牛津/曼大)"]]
for c in CAT_ORDER:
    uc, oc = U["cats"][c], O["cats"][c]
    sh2_cats.append([CAT_LABEL[c], uc["n"], uc["fp"], uc["pct"], oc["n"], oc["fp"], oc["pct"], oc["gfa"], round(oc["fp"] / uc["fp"], 2)])
sh2_cats.append(["合计", U["n_own"], U["fp_list"], 100.0, O["n_own"], O["fp_list"], 100.0, O["gfa_list"], round(O["fp_list"] / U["fp_list"], 2)])

sh3_oxf = [["编号", "代码", "片区", "网格", "功能分区", "英文官方名称", "中文名称", "具体用途", "实际占地估算 (㎡)", "占地口径", "估算层数", "参考建筑面积 (㎡)", "建面口径", "多边形数"]]
for x in oxf_items:
    sh3_oxf.append([
        x["id"], x["num"], x["area"], x["cell"], CAT_LABEL[x["cat"]],
        x["name"], x["name_cn"], x["uses"], x["val"], x["fbasis"],
        x["floors"], x["gfa"], x["gfabasis"], len(x["osm_ids"])
    ])

sh4_uom = [["编号", "图号", "片区", "网格", "功能分区", "建筑名称（沿用前次终版）", "具体用途", "实际占地估算 (㎡)", "占地口径"]]
for x in uom_items:
    sh4_uom.append([
        x["id"], x.get("num", ""), x.get("area", ""), x.get("cell", ""), CAT_LABEL[x["cat"]],
        x["name"], x["uses"], x["val"], x.get("fbasis", "开放图估算")
    ])

xlsx_path = os.path.join(OUT_DIR, "曼大与牛津大学主要建筑与空间指标对照.xlsx")
write_xlsx(xlsx_path, [
    ("宏观核心指标对照", sh1_macro, [24, 28, 30, 14, 58]),
    ("七大功能分区汇总", sh2_cats, [16, 10, 18, 12, 10, 18, 12, 18, 16]),
    ("牛津大学89项建筑清单", sh3_oxf, [8, 8, 16, 8, 12, 42, 26, 52, 16, 12, 10, 16, 16, 10]),
    ("曼大84项建筑清单", sh4_uom, [8, 8, 16, 8, 12, 40, 50, 16, 14]),
])
print(f"Saved Excel workbook: {xlsx_path} ({os.path.getsize(xlsx_path):,} bytes)")

# ==============================================================================
# 2. COMPLETE MARKDOWN ANALYTICAL REPORT
# ==============================================================================
md = []
md.append("# 曼彻斯特大学与英国牛津大学主要建筑清单与校园空间布局对比报告（终版）\n")
md.append("> **测绘与数据基准说明**：\n"
          "> 1. **曼彻斯特大学（UoM）**：严格沿用前次终版项目全量实测数据（84 项主要建筑，清单基底约 **225,180 ㎡**，全校总基底约 **247,100 ㎡**，市区四大片区总用地约 **89.04 万㎡**，估算总建面约 **101.44 万㎡**）。\n"
          "> 2. **英国牛津大学（University of Oxford）**：对照牛津大学官方交互地图（`maps.ox.ac.uk` / MazeMap）、牛津大学物业处（Estates Services）、博德利图书馆官方地图、HESA 校产统计（中央校产官方 GIA **663,397 ㎡**）及最新 OpenStreetMap 矢量底图（16 景完整切片、104,357 个节点），对中心城区 **89 项主要建筑与书院综合体**（含 **50 处中央教研文博体医行政建筑群** + **38 所核心自治书院** + **4 所永久私人学堂**，合计 **1,228 个闭合建筑多边形**）进行 WGS84 椭球局部投影鞋带法与零重叠并集实测，并取整至 10 ㎡（统一注明“约/开放图估算”）。\n"
          "> 3. **双校同比例制图标准**：配套 A2 终版三页矢量图册（PDF/4K PNG）与交互式 HTML 图集均严守 **1 : 8,000** 全景同比例并排对比（曼大主校区 2,160×2,160 m vs 牛津中心城区 2,280×2,160 m），并提供 **1 : 4,000** 牛津双核放大（科学区+ROQ / 博德利+高街书院群）及 **1 : 1 真实米制拖拽叠合比尺**。\n")

md.append("## 一、两校宏观校园空间指标总览对比\n")
md.append("| 对比维度 | 曼彻斯特大学（UoM） | 英国牛津大学（University of Oxford） | 倍率（牛津/曼大） | 口径说明 |")
md.append("| :--- | ---: | ---: | ---: | :--- |")
for row in sh1_macro[1:]:
    md.append(f"| **{row[0]}** | {row[1]} | {row[2]} | {row[3]} | {row[4]} |")

md.append("\n## 二、七大功能分区建筑占地结构对比\n")
md.append("| 功能分区 | 曼大项数 | 曼大占地估算 (㎡) | 曼大占比 | 牛津项数 | 牛津占地估算 (㎡) | 牛津占比 | 牛津估算建面 (㎡) | 占地倍率 |")
md.append("| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
for row in sh2_cats[1:]:
    b = "**" if row[0] == "合计" else ""
    md.append(f"| {b}{row[0]}{b} | {row[1]} | 约 {row[2]:,} | {row[3]}% | {row[4]} | 约 {row[5]:,} | {row[6]}% | 约 {row[7]:,} | {row[8]}× |")

md.append("\n## 三、英国牛津大学主要建筑与自治书院清单（89 项，1,228 个实测轮廓）\n")
md.append("> 注：官方未逐栋公布单体基底占地面积，下表单体占地均由 OpenStreetMap 闭合轮廓经 WGS84 椭球投影零重叠实测并取整至 10 ㎡（注明“约/估算值”）；苏世民人文中心、生命与心智大楼、怀尔斯数学楼、比克罗夫特楼、布拉瓦特尼克学院、韦斯顿图书馆、化学研究实验室、生化霍奇金大楼等参考建筑面积均已与官方公开 GIA 交叉核验。\n")

for c in CAT_ORDER:
    sub = [x for x in oxf_items if x["cat"] == c]
    sub_fp = sum(x["val"] for x in sub)
    sub_gfa = sum(x["gfa"] for x in sub)
    md.append(f"### 3.{CAT_ORDER.index(c)+1} {CAT_LABEL[c]}（{len(sub)} 项 · 合计占地约 {sub_fp:,} ㎡ · 参考建面约 {sub_gfa:,} ㎡）\n")
    md.append("| 编号 | 代码 | 网格 | 英文官方名称 | 中文名称 | 具体用途 | 实际占地估算 (㎡) | 参考建面 (㎡ / 口径) |")
    md.append("| :--- | :--- | :---: | :--- | :--- | :--- | ---: | ---: |")
    for x in sub:
        md.append(f"| {x['id']} | {x['num']} | {x['cell']} | {x['name']} | {x['name_cn']} | {x['uses']} | 约 {x['val']:,} | 约 {x['gfa']:,}（{x['gfabasis']}） |")
    md.append("")

md.append("## 四、曼彻斯特大学主要建筑清单（84 项，沿用前次终版实测）\n")
md.append("| 编号 | 图号 | 网格 | 功能分区 | 建筑名称 | 具体用途 | 实际占地估算 (㎡) |")
md.append("| :--- | :--- | :---: | :--- | :--- | :--- | ---: |")
for x in uom_items:
    md.append(f"| {x['id']} | {x.get('num','')} | {x.get('cell','')} | {CAT_LABEL[x['cat']]} | {x['name']} | {x['uses']} | 约 {x['val']:,} |")

md.append("\n## 五、两校校园空间布局与功能分区核心差异分析\n")
md.append("""### 1. 空间原型：工业都市线性走廊（曼大） vs 千年无围墙联邦大学城（牛津）
- **曼彻斯特大学**是典型的英国“红砖现代综合大学”，核心校产高度浓缩于 **牛津路（Oxford Road）—萨克维尔街** 长约 2 km 的城市主干道两侧（主轴用地仅 53.30 万㎡，建筑覆盖率高达 **37.3%**、容积率 **1.61**）。校园与城市交通动脉直接咬合，通过高强度竖向开发（平均 4.1 层）承载约 4.6 万名师生。
- **牛津大学**是全球最典范的**中世纪联邦书院制大学城（Collegiate University City）**，没有封闭围墙或单一轴线。其 38 所中心自治书院、4 所永久私人学堂与中央大学 50 处教研/文博/行政楼群无缝织入整个牛津古城街网（中心运营用地 **186.33 万㎡**，为曼大 **2.09 倍**；建筑总基底 **41.63 万㎡**，为曼大 **1.68 倍**），并受历史天际线保护约束保持低矮舒展的古城肌理（平均 2.9 层，综合容积率仅 **0.64**）。

### 2. 功能分区结构反转：教研绝对主导（56.7%） vs 书院生活基底主导（61.0%）
- **曼大**呈现鲜明的现代综合研究型大学结构：**教学（30.8%）+ 科研（25.9%）合计占总基底的 56.7%**，而生活住宿仅占 **14.4%**（3.24 万㎡），且大宗本科生宿舍被推离主校至 2.8 km 外的南郊法洛菲尔德飞地（Fallowfield）。
- **牛津**则呈现出独一无二的**“联邦双层结构”**：全校多达 **61.0%** 的建筑基底（**25.41 万㎡，为曼大生活区的 7.85 倍**）属于 **38+4 所独立自治书院与学堂**，每一所书院都是集宿舍、礼拜堂、大餐厅、图书室、导师辅导室与闭合方庭花园于一体的微型全功能社区，且全部锚定在城市核心；而中央大学的教学（13.8%）、科研（10.3%）、文博（4.6%）、行政（4.4%）、医疗（3.8%）和体育（2.1%）则作为共享公共基础设施嵌入书院群之间。

### 3. 科研与现代扩容策略：主轴插建更新 vs 北翼“科学区 + ROQ”双引擎
- **曼大**近年来通过 **MECD 工程校园（M08）**、**国家石墨烯研究院（M69）** 等大型单体沿主轴原址重建实现高密扩容。
- **牛津**在严格保护高街—宽街—博德利中世纪历史核心的前提下，将现代大规模教研扩容集中布局于古城北翼两大超级增长极：
  1. **科学核心区（Science Area，13.15 万㎡）+ 基布尔三角区**：集聚了 2025 年完工的**生命与心智大楼（LaMB，~25,000 ㎡ GIA）**、**生化霍奇金大楼（~26,000 ㎡）**、**比克罗夫特物理楼（深层地下防微振实验室）**、**化学研究实验室（CRL）**与工程科学系塔楼群；
  2. **拉德克利夫天文台区（ROQ，4.20 万㎡）**：利用旧拉德克利夫医院地块打造 21 世纪人文与数理新核，汇集 **2025 苏世民人文中心（~25,300 ㎡）**、**怀尔斯数学大楼（~24,500 ㎡）**与**布拉瓦特尼克政府学院（~7,400 ㎡）**。

### 4. 文博遗产、生态绿地与医疗布局差异
- **文博与共享文化中枢**：两校文博基底几乎相当（曼大约 2.00 万㎡ vs 牛津约 1.91 万㎡），但牛津以 **博德利古图书馆—拉德克利夫圆馆—韦斯顿珍本馆—谢尔登剧院** 构成世界级历史礼仪轴心，并以 **阿什莫林博物馆**（世界首座大学博物馆）和 **自然历史/皮特·里弗斯博物馆** 为东西双文化门户，形成独步全球的 GLAM 遗产网络。
- **生态与生均空间**：牛津中心城区坐拥 **30.06 万㎡ 大学公园（University Parks）**、**基督堂草甸**、**莫德林鹿园（26 万㎡）**与 **英国最古老植物园（1621）**，结合约 2.7 万在籍学生规模，其生均建面高达 **~44 ㎡/人**（约为曼大 ~22 ㎡/人的 **2.0 倍**）。
- **医学布局**：曼大在牛津路南端紧贴曼彻斯特皇家医院布置 Stopford 等大型医学楼群（占 7.5%）；牛津在科学区保留临床前医学教学与病理/药理研究（占 3.8%），而将大型临床医学中心与附属医院集群（John Radcliffe / Churchill / Old Road Campus）外置于东郊海丁顿高地。
""")

md_path = os.path.join(OUT_DIR, "曼大与牛津大学校园建筑清单与空间布局对比报告.md")
with open(md_path, "w", encoding="utf-8") as f:
    f.write("\n".join(md))
print(f"Saved Markdown report: {md_path} ({os.path.getsize(md_path):,} bytes)")
