#!/usr/bin/env python3
"""Generate:
1. Multi-sheet formatted Excel workbook: 曼大与莱斯大学主要建筑与空间指标对照.xlsx
2. Complete Markdown analytical report: 曼大与莱斯大学校园建筑清单与空间布局对比报告.md
"""
import json
import os
import zipfile

BASE = "/Users/zhangqiyue/Desktop/room/rice_manchester_work"
OUT_DIR = "/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与美国莱斯大学_终版"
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

uom_items  = [x for x in ITEMS if x["school"] == "UOM"]
rice_items = [x for x in ITEMS if x["school"] == "RICE"]
U, R = MACRO["UOM"], MACRO["RICE"]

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
    ["美国莱斯大学 (Rice University · 休斯顿运营区)", R["n_own"], R["land_w"], R["fp_list"], R["fp_w"], R["gfa_w"], R["cov"], R["far"], R["floors"], R["note_land"]],
    ["Rice 官方 FE&P 公开基线 (300 英亩 / 90+ 栋)", "90+ 栋", R["land_main_w"], "", "", R["gfa_official_w"], "", 0.52, "", "Rice Facilities Engineering & Planning 官方口径：约 300 英亩（121.41 万㎡）校园、90 余栋建筑合计逾 675 万 GSF（62.71 万㎡）；本表地上实测 61.72 万㎡（664 万 GSF），不含地下中央车库与中城 The Ion"],
]

sh2 = [["功能分区", "曼大项数", "曼大占地(㎡)", "曼大占比", "莱斯项数", "莱斯占地(㎡)", "莱斯占比", "莱斯参考建面(㎡)", "莱斯 / 曼大占地倍率"]]
for c in CAT_ORDER:
    uc, rc = U["cats"][c], R["cats"][c]
    sh2.append([CAT_LABEL[c], uc["n"], uc["fp"], f"{uc['pct']}%", rc["n"], rc["fp"], f"{rc['pct']}%", rc["gfa"], round(rc["fp"]/uc["fp"], 2)])
sh2.append(["校有主体合计", U["n_own"], U["fp_list"], "100.0%", R["n_own"], R["fp_list"], "100.0%", R["gfa_list"], round(R["fp_list"]/U["fp_list"], 2)])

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

W_BLD = [8, 18, 12, 10, 14, 12, 48, 32, 60, 15, 18, 10, 16, 48]
xlsx_path = os.path.join(OUT_DIR, "曼大与莱斯大学主要建筑与空间指标对照.xlsx")
write_xlsx(xlsx_path, [
    ("两校宏观空间指标总表", sh1, [38, 14, 16, 16, 15, 18, 14, 15, 12, 68]),
    ("七大功能分区占地对照", sh2, [14, 10, 14, 10, 10, 14, 10, 16, 18]),
    ("曼大清单(84项)", build_bld_sheet(uom_items), W_BLD),
    ("莱斯大学清单(80项)", build_bld_sheet(rice_items), W_BLD),
    ("两校全量总清单(164项)", build_bld_sheet(ITEMS), W_BLD),
])
print(f"Saved Excel workbook: {xlsx_path} ({os.path.getsize(xlsx_path):,} bytes)")

# ==============================================================================
# 2. COMPREHENSIVE MARKDOWN ANALYTICAL REPORT
# ==============================================================================
md = [
    "# 曼彻斯特大学（UoM）与美国莱斯大学（Rice University）主要建筑清单、占地测算与校园空间布局对比报告",
    "",
    "2026 年 12 月 30 日　｜　依据曼彻斯特大学前次终版项目测量（2026.10 校图）、莱斯大学官方互动校园地图（`map.rice.edu` / Concept3D #473，含 2026 年 3 月核验更新）及莱斯基建规划部（FE&P）官方项目档案，结合 OpenStreetMap WGS84 闭合建筑轮廓实测整理",
    "",
    "---",
    "",
    "## 一、两校宏观空间指标与功能分区对比总览",
    "",
    "### 1.1 两校核心校园空间指标汇总（同口径对照）",
    "",
    "| 高校名称 | 主清单校有项数 | 核心校园用地 (万㎡) | 清单建筑占地估算 (㎡) | 总建筑占地 (万㎡) | 估算总建面 GFA (万㎡) | 建筑覆盖率 | 估算容积率 (FAR) | 等效地上层数 | 在校生规模 / 生均建面 |",
    "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    f"| **曼彻斯特大学（UoM）** | {U['n_own']} | 约 {U['land_w']:.2f} | 约 {U['fp_list']:,} | 约 {U['fp_w']:.2f} | 约 {U['gfa_w']:.2f} | 约 {U['cov']:.1f}% | 约 {U['far']:.2f} | 约 {U['floors']:.1f} 层 | 约 4.6 万人 / ~22 ㎡ |",
    f"| **美国莱斯大学（Rice · 运营总用地）** | {R['n_own']} | 约 {R['land_w']:.2f} | 约 {R['fp_list']:,} | 约 {R['fp_w']:.2f} | 约 {R['gfa_w']:.2f} | 约 {R['cov']:.1f}% | 约 {R['far']:.2f} | 约 {R['floors']:.1f} 层 | 约 9,500 人 / ~65 ㎡ |",
    f"| *Rice 官方 FE&P 公开基线（300 英亩）* | *90+ 栋* | *约 {R['land_main_w']:.2f}（300 英亩）* | *—* | *—* | *逾 {R['gfa_official_w']:.2f}（675 万+ GSF）* | *—* | *约 0.52* | *—* | *不含地下车库及 The Ion* |",
    "",
    "> **测算口径、估算说明与官方总量交叉核验**：",
    "> 1. **曼彻斯特大学（UoM）**：完全沿用前次终版项目测量结果（主清单 84 项占地 225,180 ㎡；市区四大片区总用地 89.04 万㎡，含牛津路 53.3 万㎡、法洛菲尔德 28.9 万㎡、维多利亚公园与丁斯盖特 6.9 万㎡；全校总基底 24.71 万㎡，总建面 101.44 万㎡，对应 HESA 官方 GIA 逾 88.7 万㎡）。",
    "> 2. **莱斯大学单体占地面积（约/估算值）**：莱斯大学 FE&P 对外发布校园总量（300 英亩、90 余栋建筑、逾 675 万 GSF）及各新建/改造项目官方总建筑面积（GSF），未公开全部单体建筑精确基底占地面积（footprint）。本文对莱斯大学 **80 项**主力建筑与书院组团（完整覆盖 OSM 官方主校边界 `w45185995` 内全部 **127 个**建筑多边形，加上紧邻校园的北区研究生公寓、西侧莱斯村/晨边研究生公寓、Greenbriar 办公楼与校园幼教中心 **10 个**多边形，合计 **137 个闭合轮廓**）逐一进行零重叠校验（经测算 127 个主校多边形两两几何重叠为 **0 ㎡**），采用 WGS84 椭球局部投影鞋带公式计算并取整至 10 ㎡，表中均注明为 **约/估算值（开放图估算）**。",
    "> 3. **数据纠错与 2026 年最新建设同步**：交叉比对莱斯官方 Concept3D 地图（#473）坐标后，我们修正了 OSM 两处历史标签误差——（a）`w44896256`（5,804 ㎡）在 OSM 仍沿用已拆除的旧名 `Abercrombie Engineering Laboratory`，实为 2023 年原址落成的 **Ralph S. O'Connor Building for Engineering and Science**（251,000 GSF）；（b）`w44885323`（1,504 ㎡）在 OSM 误标为 `Maxfield Hall`，实为 **Cox Mechanical Engineering Building**，而真正由 1912 年机械馆改造的 **Maxfield Hall** 为 `w902184258`（1,073 ㎡，21,751 GSF）。此外，2025–2026 年最新启用的 **Chao College（第 12 书院）**、**New Lovett College（11 层新塔）**、**South Main Servery**、**Asha & Farid Virani Hall（商学院新楼，112,000 GSF）** 及 **Sarofim Hall（艺术大楼，94,000 GSF）** 均已完整纳入并实测。",
    "> 4. **与官方 GSF 基线高度吻合**：本清单 80 项地上参考总建面 **61.72 万㎡（约 664 万 GSF）**，其中逾 30 栋核心旗舰直接采信莱斯官方 GSF（如 **BRC** 477,000 GSF、**O'Connor** 251,000 GSF、**Fondren 图书馆** ~250,000 GSF、**McNair + Virani 商学院** 316,599 GSF、**Chao + New Lovett + 新食堂** 269,000 GSF、**McMurtry + Duncan 双院** 281,200 GSF、**Cambridge 7 层停车楼** 159,500 GSF、**Sid Rich 12 层书院** 148,000 GSF、**Alice Pratt Brown 音乐学院** 119,952 GSF、**Sewall** 117,000 GSF、**Duncan Hall** 113,000 GSF、**Tudor 球馆** 113,000 GSF、**Brockman 物理楼** 111,000 GSF、**Gibbs 健身中心** 103,000 GSF、**Sarofim 艺术楼** 94,000 GSF 等）；若补计 McNair 与 BRC 地下大型停车库及 2.5 km 外中城创新区 **The Ion**（266,000 GSF），与官方“逾 675 万 GSF”口径完全吻合。",
    "",
    "### 1.2 两校七大功能分区占地结构明细对照（校有主体，单位：㎡）",
    "",
    "| 功能分区 | 曼大项数 | 曼大占地 (㎡) | 曼大占比 | 莱斯项数 | 莱斯占地 (㎡) | 莱斯占比 | 莱斯参考建面 (㎡) | 莱斯 / 曼大占地倍率 |",
    "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
]
for c in CAT_ORDER:
    uc, rc = U["cats"][c], R["cats"][c]
    md.append(f"| **{CAT_LABEL[c]}** | {uc['n']} | {uc['fp']:,} | {uc['pct']:.1f}% | {rc['n']} | {rc['fp']:,} | {rc['pct']:.1f}% | {rc['gfa']:,} | {rc['fp']/uc['fp']:.2f}× |")
md.append(f"| **校有主体合计** | **{U['n_own']}** | **{U['fp_list']:,}** | **100.0%** | **{R['n_own']}** | **{R['fp_list']:,}** | **100.0%** | **{R['gfa_list']:,}** | **{R['fp_list']/U['fp_list']:.2f}×** |")

md += [
    "",
    "> *注：为严格延续曼彻斯特大学前次终版测量体系，图幅与统计沿用七类标准功能色系，完整涵盖**教学、科研、行政、生活及活动、体育**五大基础功能，并单列**图书及文化**（如 Fondren 总图书馆、Brockman 歌剧院、Moody 当代艺术中心）与**医疗健康**两类功能以清晰呈现两校在文博演艺与医学布局上的结构差异。*",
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
    "## 三、美国莱斯大学（Rice University）主要建筑清单（80 项校有主体，涵盖 137 个闭合轮廓）",
    "",
    "| 编号 | 官方代码 | 网格 | 片区 | 功能分区 | 建筑名称（英文 / 中文） | 具体用途 | 实际占地估算 (㎡) | 参考建筑面积 (㎡) | 建筑面积口径说明 |",
    "|---|---|---|---|---|---|---|---:|---:|---|",
]
for r in rice_items:
    md.append(f"| {r['id']} | {r.get('num','—')} | {r.get('cell','—')} | {r.get('area','')} | {CAT_LABEL[r['cat']]} | **{r['name']}**<br>{r['name_cn']} | {r['uses']} | 约 {r['val']:,} | 约 {r['gfa']:,} | {r['gfabasis']} |")

md += [
    "",
    "---",
    "",
    "## 四、两校校园空间布局与功能分区核心差异分析",
    "",
    "### 4.1 令人惊叹的尺度反差：“建筑基底几乎完全等大（24.7 万㎡），却呈现两种截然相反的大学空间哲学”",
    "- **总基底 1.00× 等大，开发强度却相差一倍以上**：本次同口径实测揭示了一个极具洞察力的核心事实——曼彻斯特大学全校建筑总基底为 **24.71 万㎡**，莱斯大学为 **24.76 万㎡**，两校所有建筑投影到地面的面积**几乎完全相等（1.002×）**！然而，曼大将这 24.7 万㎡基底压缩在 **89.04 万㎡** 的城市用地内并向上拔高至等效 **4.1 层**（总建面 **101.44 万㎡**、容积率 **1.12**、主轴高达 **1.61**），服务约 **4.6 万名**师生；而莱斯大学则将同等大小的基底舒展铺陈在 **123.00 万㎡（约 304 英亩）** 的橡树林园中，平均仅 **2.5 层**（总建面 **61.72 万㎡**、覆盖率 **20.1%**、容积率仅 **0.50**），却仅服务约 **9,500 名**师生——莱斯生均建筑面积高达 **约 65 ㎡/人**，达到曼大（约 22 ㎡/人）的 **3.0 倍**，直观诠释了“超大体量公立综合大学”与“低密精英文理研究型私立名校”的本质区别。",
    "",
    "### 4.2 宏观空间骨架：英式“开放都市走廊” vs 美式“鲍扎轴线围合绿园”",
    "- **曼彻斯特大学（线性都市走廊 + 双远郊飞地）**：主校区沿 **牛津路（Oxford Road）** 呈 2 km 开放式带状延伸，与市政公交主干道、医院及城市商业街区无缝咬合，无明显围墙界线；受高密城中心制约，不得不将 28.9 万㎡的本科宿舍与大球场外迁至 2.8 km 外的 **法洛菲尔德飞地**，并将百年古籍馆 **John Rylands Library** 独立嵌入丁斯盖特市中心。",
    "- **莱斯大学（强轴线鲍扎平面 + 2.93 英里橡树绿环）**：完整继承建筑大师 Ralph Adams Cram 1910 年奠定的 **Beaux-Arts 仪典轴线**——从主街（Main St）经 **Lovett Hall 标志性凯旋拱门（Sallyport）** 进入 **学术四合院（Academic Quad）**，直抵几何中心 **Fondren 总图书馆**，再西延经 **Brochstein 玻璃亭**、**中央草坪（Central Quad）**、**McNair/Virani 商学院** 直至 **西区音乐与体育片区**。整个 300 英亩校园被一条享誉休斯顿的 **2.93 英里碎石橡树跑道（Outer Loop Running Trail）** 与 4,300 余株常绿橡树完整环抱，形成“东邻赫曼公园、南接德州医学中心、西连莱斯村商圈、内呈静谧步行绿洲”的经典独立大校园。",
    "",
    "### 4.3 功能分区结构的深度反转：曼大“教研单极主导（56.7%）” vs 莱斯“书院生活+体育过半（51.0%）”",
    "- **生活与住宿书院制度（14.4% vs 25.9%，1.98×）**：生活板块是莱斯大学**占比第一大功能（64,160 ㎡、建面 19.08 万㎡）**。莱斯实行全美最具代表性的本科**住宿书院制（Residential College System）**，不设兄弟会/姐妹会，而是将 **12 所自治书院**（含 2026 年 8 月最新启用的 **Chao 书院**与 **11 层新 Lovett 书院**、2021 年建成的 **12 层 Sid Richardson 书院**及 2023 年 **Hanszen 实木新翼**）与五大中央食堂（Serveries）精准对称地布设在学术核心的**南北两翼**，实现“本科生步行 3–5 分钟从书院直达教室与图书馆”的紧密社群生活；且近五年通过 10–12 层竖向书院塔楼精准扩容，在新增上千床位的同时守护了宝贵的校园草坪。",
    "- **NCAA 一级体育的巨大空间权重（6.1% vs 25.1%，4.51×）**：这是两校差距最悬殊的功能板块。曼大体育建筑仅占 13,750 ㎡（6.1%）；莱斯大学则将整座校园西三分之一（约 40 万㎡）整体辟为低密体育竞技与绿茵草坪区——坐拥 **4.7 万座历史名场莱斯橄榄球场**（24,970 ㎡基底，1962 年肯尼迪登月演说发生地）、**Tudor 篮球馆**（10,620 ㎡）、2022 年落成的 **Waltrip 全尺寸室内橄榄球训练馆**（8,520 ㎡）、**Gibbs 健身与水上中心**（6,040 ㎡）、**Reckling 棒球场**（4,450 ㎡）、**Patterson 表现中心**（4,240 ㎡）及 14 片赛级网球中心，仅体育建筑基底便达 **62,070 ㎡（曼大的 4.51 倍）**。",
    "- **教研的“紧凑垂直化”策略（56.7% vs 36.7%）**：虽然莱斯教学（22.4%）与科研（14.3%）基底占比低于曼大，但莱斯将科研重资产高度垂直浓缩于两大旗舰节点——2023 年启用的 5 层 **O'Connor 工程与科学大楼（25.1 万尺）** 坐镇工科四合院，而 10 层 **生物科学联合科研大厦 BRC（47.7 万尺）** 则直插南端主街门户，使莱斯科研板块平均层数高达 **3.7 层**（全校最高），以仅占 14.3% 的基底贡献了全校 **21.3%** 的建筑面积。",
    "- **医学布局与艺术走廊的差异化演进（医疗 7.5% vs 0.3%；西南 8 号门艺术走廊）**：曼彻斯特大学拥有庞大的自持医学与生命科学楼群（Stopford 等占 7.5%）；莱斯大学则刻意**不设医学院与教学医院**（校内医疗仅 640 ㎡ Rich 校医院，占 0.3%），转而凭借地利在校园南端设立 **BRC** 直接对接一街之隔的**世界最大医学城——德州医学中心（Texas Medical Center）**，形成“借船出海”式医工交叉典范。同时，莱斯近十年沿西南 8 号门持续打造 **艺术走廊（Arts Corridor）**，串联起 **Alice Pratt Brown 音乐学院**、2020 年 **Brockman 歌剧院**、2017 年 **Moody 当代艺术中心**与 2026 年 **Sarofim 视觉艺术大楼**，构筑了可与曼大牛津路博物馆/美术馆群相媲美的世界级艺术建筑矩阵。",
    "- **交通与停车策略（行政占比巧合同为 6.5%）**：与亚特兰大汽车导向型都市理工校（GT 建 10 座巨型地上停车楼、行政占 20.1%）不同，莱斯虽身处休斯顿，却高度克制校内地上停车楼建设——仅在东缘 3 号门建有 **Cambridge 7 层停车楼**（2,260 ㎡），将其余核心停车**深埋地下（McNair 地下中央车库与 BRC 地下车库）**或归置最西端 **West Lot** 地面停车场，并借主街 **METRORail 红线轻轨**连接市区，从而将行政后勤基底压低至与曼大完全相同的 **6.5%**，把地面空间毫无保留地留给草坪、书院与橡树林荫道。",
    "",
    "---",
    "",
    "## 五、交付成果清单",
    "",
    "- **同比例尺矢量图册 PDF（A2 横向 3 页）**：`曼大与莱斯大学校园平面地图对比_终版.pdf`",
    "- **4K 高清静态平面图（3 张）**：",
    "  - `曼大与莱斯大学校园平面对比_01_同比例双校主图.png`（严格 **1:8,000** 并排对比曼大牛津路主校与莱斯休斯顿全景）",
    "  - `曼大与莱斯大学校园平面对比_02_莱斯双核放大与曼大飞地指标.png`（严格 **1:4,000** 莱斯双核 2.0× 精密放大 + 严格 **1:8,000** 曼大双飞地 + 完整功能/片区数据表）",
    "  - `曼大与莱斯大学校园平面对比_03_两校全建筑分类索引.png`（164 项全建筑分类网格索引）",
    "- **交互式同比例网页图集（单文件离线可用）**：`曼大与莱斯大学校园平面地图对比_终版.html`（支持 1:8,000 / 1:4,000 缩放、七类功能筛选、地标一键配对、**1:1 真实米制透明拖拽叠合比尺**及 164 项实时检索）",
    "- **多表格式化 Excel 数据簿**：`曼大与莱斯大学主要建筑与空间指标对照.xlsx`",
    "- **完整 Markdown 对比分析报告**：`曼大与莱斯大学校园建筑清单与空间布局对比报告.md`",
]

md_path = os.path.join(OUT_DIR, "曼大与莱斯大学校园建筑清单与空间布局对比报告.md")
with open(md_path, "w", encoding="utf-8") as f:
    f.write("\n".join(md) + "\n")
print(f"Saved Markdown report: {md_path} ({os.path.getsize(md_path):,} bytes)")
print("EXCEL WORKBOOK & MARKDOWN REPORT GENERATED SUCCESSFULLY!")
