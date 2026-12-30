#!/usr/bin/env python3
"""Generate:
1. Multi-sheet formatted Excel workbook: 曼大与南肯辛顿三校主要建筑与空间指标对照.xlsx
2. Complete Markdown analytical report: 曼大与南肯辛顿三校校园建筑清单与空间布局对比报告.md
"""
import json
import os
import zipfile

BASE = "/Users/zhangqiyue/Desktop/room/sk_manchester_work"
OUT_DIR = "/Users/zhangqiyue/Desktop/room/output/曼大与南肯辛顿三校校园对比_终版"
os.makedirs(OUT_DIR, exist_ok=True)

DATA = json.load(open(os.path.join(BASE, "four_schools_data.json"), encoding="utf-8"))
META = DATA["school_meta"]
MACRO = DATA["macro"]
ITEMS = DATA["items"]
CULTURAL = DATA["cultural"]

SCHOOL_ORDER = ["UOM", "ICL", "RCM", "RCA"]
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

sk_land = round(sum(MACRO[k]["land_w"] for k in ("ICL", "RCM", "RCA")), 2)
sk_fp = sum(MACRO[k]["fp_list"] for k in ("ICL", "RCM", "RCA"))
sk_gfa = sum(MACRO[k]["gfa_tot"] for k in ("ICL", "RCM", "RCA"))
cul_fp = sum(c["val"] for c in CULTURAL)
big4_fp = sum(c["val"] for c in CULTURAL[:4])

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

sh1 = [["所属板块", "高校 / 机构群", "清单项数", "核心用地 (万㎡)", "清单建筑占地 (㎡)", "总建筑占地 (万㎡)", "估算总建面 (万㎡)", "建筑覆盖率 (%)", "估算容积率 (FAR)", "等效层数", "口径与官方数据交叉核验说明"]]
for sk in SCHOOL_ORDER:
    m = MACRO[sk]
    sh1.append([META[sk]["panel"], f"{META[sk]['name']} ({sk})", m["n_own"], m["land_w"], m["fp_list"], m["fp_w"], m["gfa_w"], m["cov"], m["far"], m["floors"], m["note_land"]])
sh1.append(["板块合计", "南肯辛顿三校合计 (ICL+RCM+RCA)", 44, sk_land, sk_fp, round(sk_fp/1e4,2), round(sk_gfa/1e4,2), round(sk_fp/(sk_land*1e4)*100,1), round(sk_gfa/(sk_land*1e4),2), round(sk_gfa/sk_fp,1), "帝国理工南肯辛顿+皇家音乐学院+皇家艺术学院肯辛顿三校净用地与建筑总计（不含周边公共博物馆）"])
sh1.append(["周边文博（非校产）", "四大旗舰文博（V&A+NHM+科学馆+阿尔伯特厅）", 4, "", big4_fp, round(big4_fp/1e4,2), "", "", "", "", "非高校校产，单列对照：四大国家级文博建筑基底 7.64 万㎡，已超过毗邻三校总基底（6.55 万㎡）16.6%"])
sh1.append(["周边文博（非校产）", "周边全部公共博物馆与文化地标（C01–C15）", 15, "", cul_fp, round(cul_fp/1e4,2), "", "", "", "", "含四大文博及皇家地理学会、布朗普顿圣堂、伊斯梅利中心、法德波文化院所、蛇形南馆等，与高校严格区分"])

sh2 = [["功能分区", "曼大项数", "曼大占地(㎡)", "曼大占比", "帝国理工项数", "帝国理工占地(㎡)", "帝国理工占比", "RCM占地(㎡)", "RCM占比", "RCA占地(㎡)", "RCA占比", "南肯三校合计(㎡)", "三校占比"]]
for c in CAT_ORDER:
    sk_c = sum(MACRO[k]["cats"][c]["fp"] for k in ("ICL", "RCM", "RCA"))
    sh2.append([
        CAT_LABEL[c],
        MACRO["UOM"]["cats"][c]["n"], MACRO["UOM"]["cats"][c]["fp"], f"{MACRO['UOM']['cats'][c]['pct']}%",
        MACRO["ICL"]["cats"][c]["n"], MACRO["ICL"]["cats"][c]["fp"], f"{MACRO['ICL']['cats'][c]['pct']}%",
        MACRO["RCM"]["cats"][c]["fp"], f"{MACRO['RCM']['cats'][c]['pct']}%",
        MACRO["RCA"]["cats"][c]["fp"], f"{MACRO['RCA']['cats'][c]['pct']}%",
        sk_c, f"{sk_c/sk_fp*100:.1f}%"
    ])
sh2.append(["校有主体合计", 84, MACRO["UOM"]["fp_list"], "100.0%", 34, MACRO["ICL"]["fp_list"], "100.0%", MACRO["RCM"]["fp_list"], "100.0%", MACRO["RCA"]["fp_list"], "100.0%", sk_fp, "100.0%"])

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

sh_cul = [["编号", "属性分类（非高校校产）", "图幅网格", "地标名称（英文）", "地标中文名", "建筑功能与历史定位", "建筑基底估算 (㎡)", "占地与规模说明"]]
for c in CULTURAL:
    sh_cul.append([c["id"], c["kind"], c.get("cell",""), c["name"], c["name_cn"], c["uses"], c["val"] if c["val"] else "点状纪念碑", c["ref_note"]])

W_BLD = [8, 12, 16, 12, 10, 14, 12, 38, 28, 50, 15, 18, 10, 16, 38]
xlsx_path = os.path.join(OUT_DIR, "曼大与南肯辛顿三校主要建筑与空间指标对照.xlsx")
write_xlsx(xlsx_path, [
    ("四校与周边文博宏观总表", sh1, [14, 34, 10, 14, 15, 14, 14, 13, 14, 10, 56]),
    ("七大功能分区占地对照", sh2, [14, 10, 13, 10, 12, 15, 12, 13, 10, 13, 10, 15, 10]),
    ("曼大清单(84项)", build_bld_sheet(by_school["UOM"]), W_BLD),
    ("南肯辛顿_帝国理工(34项)", build_bld_sheet(by_school["ICL"]), W_BLD),
    ("南肯辛顿_RCM与RCA(10项)", build_bld_sheet(by_school["RCM"] + by_school["RCA"]), W_BLD),
    ("周边博物馆与文化地标(15项_非校产)", sh_cul, [8, 16, 10, 36, 28, 52, 15, 44]),
    ("四校全量校有清单(128项)", build_bld_sheet(ITEMS), W_BLD),
])
print(f"Saved Excel workbook: {xlsx_path} ({os.path.getsize(xlsx_path):,} bytes)")

# ==============================================================================
# 2. COMPREHENSIVE MARKDOWN ANALYTICAL REPORT
# ==============================================================================
md = [
    "# 曼彻斯特大学与南肯辛顿三校（帝国理工 · 皇家音乐学院 · 皇家艺术学院）主要建筑清单、周边博物馆及校园空间布局对比报告",
    "",
    "2026 年 12 月 30 日　｜　依据曼彻斯特大学前次终版项目测量（2026.10 校图）、帝国理工学院官方南肯辛顿校园地图（`SouthKensingtonCampus.pdf`）、皇家音乐学院（RCM）与皇家艺术学院（RCA）官方校区指南、英国 HESA 高校地产统计与 OpenStreetMap WGS84 闭合轮廓零重叠实测整理",
    "",
    "---",
    "",
    "## 一、四校宏观空间指标、周边文博群与功能分区对比总览",
    "",
    "### 1.1 四校核心校园空间指标汇总（含周边非校产博物馆对照）",
    "",
    "| 板块 / 属性 | 高校 / 机构群 | 清单项数 | 核心校园用地 (万㎡) | 清单建筑占地估算 (㎡) | 总建筑占地 (万㎡) | 估算总建面 GFA (万㎡) | 建筑覆盖率 | 估算容积率 (FAR) | 等效层数 |",
    "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
]
for sk in SCHOOL_ORDER:
    m = MACRO[sk]
    md.append(f"| {META[sk]['panel']} | **{META[sk]['name']}（{sk}）** | {m['n_own']} | 约 {m['land_w']:.2f} | 约 {m['fp_list']:,} | 约 {m['fp_w']:.2f} | 约 {m['gfa_w']:.2f} | 约 {m['cov']:.1f}% | 约 {m['far']:.2f} | 约 {m['floors']:.1f} 层 |")

md += [
    f"| **南肯辛顿三校合计** | **帝国理工 + 皇家音乐学院 + 皇家艺术学院** | **44** | **约 {sk_land:.2f}** | **约 {sk_fp:,}** | **约 {sk_fp/1e4:.2f}** | **约 {sk_gfa/1e4:.2f}** | **约 {sk_fp/(sk_land*1e4)*100:.1f}%** | **约 {sk_gfa/(sk_land*1e4):.2f}** | **约 {sk_gfa/sk_fp:.1f} 层** |",
    f"| *周边文博（非校产）* | *四大旗舰文博（V&A + NHM + 科学博物馆 + 皇家阿尔伯特音乐厅）* | *4* | *—（公共用地）* | *约 {big4_fp:,}* | *约 {big4_fp/1e4:.2f}* | *—* | *—* | *—* | *—* |",
    f"| *周边文博（非校产）* | *板块内全部周边公共博物馆与文化地标（C01–C15）* | *15* | *—（公共用地）* | *约 {cul_fp:,}* | *约 {cul_fp/1e4:.2f}* | *—* | *—* | *—* | *—* |",
    "",
    "> **测算口径、零重叠核验与官方总量交叉校核**：",
    "> 1. **曼彻斯特大学（UoM）**：完全沿用前次终版项目测量结果（84 项主清单建筑占地约 225,180 ㎡；市区四大片区总用地 89.04 万㎡、总基底 24.71 万㎡、总建面 101.44 万㎡，对应 HESA 官方 GIA 逾 88.7 万㎡）。",
    "> 2. **南肯辛顿三校单体占地（约/估算值）**：三校官方均未公开发布逐栋精确基底占地台账。本文对全部 44 项高校建筑及 15 项周边文博地标均基于 **OpenStreetMap WGS84 椭球局部投影鞋带公式**精确测算（已扣减 Huxley 双内院、V&A 约翰·马德伊斯基中庭、Ismaili 内庭；并将 OSM 中嵌套于 City & Guilds 轮廓内的帝国理工商学院 964 ㎡ 精准扣减，经 2 m 网格成对检测确认 **0 处多边形重叠**），结果统一取整至 10 ㎡ 并标注为 **约/估算值（开放图估算）**。",
    "> 3. **建筑面积与英国 HESA 官方 GIA 交叉核验**：",
    ">    - **帝国理工学院（ICL）**：HESA 统计全校多校区总 GIA 为 **582,134 ㎡**（总地产 139.7 公顷，含南肯辛顿、白城 White City、Silwood Park 及 St Mary's / Hammersmith / Charing Cross 临床医院）。本图聚焦南肯辛顿主校区（官方约 25 英亩/10.1 公顷核心区，连同贝特院、王子花园与伊夫林花园在用宿舍净地约 11.20 万㎡），估算总建面约 **29.65 万㎡**（约占全校总 GIA 的 51%）；其中商学院田中大楼（5,885 ㎡）与戴森设计工程大楼（3,400 ㎡）采用官方/建筑师公开实测建面。",
    ">    - **皇家音乐学院（RCM）**：HESA 统计全校总 GIA 为 **18,158 ㎡**。本文依据王子辅政路历史主院（含 2021 年深挖 3,000 m³ 土方建成的 More Music 玻璃中庭与地下演出/博物馆区约 2,300 ㎡）及杰伊巷 39/41–43 号别馆（原英国国家芭蕾舞团总部 Markova House）核算基底约 **3,260 ㎡**，地上与地下有效建面约 **1.39–1.82 万㎡**，与 HESA 官方 GIA 高度吻合。",
    ">    - **皇家艺术学院（RCA）**：HESA 统计全校多校区总 GIA 为 **51,082 ㎡**（涵盖肯辛顿历史校区、巴特西约 2.6 万㎡ 主新校区及白城校区）。本图聚焦肯辛顿历史校区（Darwin 8 层主楼、Frayling & 古尔本基安展馆、Stevens 大楼及杰伊巷工坊，合计基底约 **4,240 ㎡**），估算肯辛顿建面约 **1.93 万㎡**（占全校总 GIA 约 38%）。",
    "> 4. **高校校产与周边公共博物馆的严格区分**：科学博物馆、自然历史博物馆（NHM）、维多利亚与阿尔伯特博物馆（V&A）、皇家阿尔伯特音乐厅、英国皇家地理学会、布朗普顿圣堂、伊斯梅利中心、法国文化中心、歌德学院、波兰学院与西科尔斯基博物馆等 **15 处周边文化地标均独立于高校产权之外**，不计入任何一所大学的占地或建面指标；在同比例平面图上，它们以**暖砂岩斜线纹理 + 青铜双线框 + 菱形`[公共文博]`标牌**呈现，与高校七大功能分区鲜明色块彻底区隔。",
    "",
    "### 1.2 四校七大功能分区建筑占地明细对照（校有主体，单位：㎡）",
    "",
    "| 功能分区 | 曼大 (UoM) | 曼大占比 | 帝国理工 (ICL) | 帝国理工占比 | 皇家音乐学院 (RCM) | RCM占比 | 皇家艺术学院 (RCA) | RCA占比 | 南肯辛顿三校合计 | 三校占比 |",
    "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
]
for c in CAT_ORDER:
    sk_c = sum(MACRO[k]["cats"][c]["fp"] for k in ("ICL", "RCM", "RCA"))
    cells = [f"**{CAT_LABEL[c]}**"]
    for sk in SCHOOL_ORDER:
        cells += [f"{MACRO[sk]['cats'][c]['fp']:,}", f"{MACRO[sk]['cats'][c]['pct']:.1f}%"]
    cells += [f"{sk_c:,}", f"{sk_c/sk_fp*100:.1f}%"]
    md.append("| " + " | ".join(cells) + " |")
tot_cells = ["**校有主体合计**"]
for sk in SCHOOL_ORDER:
    tot_cells += [f"**{MACRO[sk]['fp_list']:,}**", "**100.0%**"]
tot_cells += [f"**{sk_fp:,}**", "**100.0%**"]
md.append("| " + " | ".join(tot_cells) + " |")
md += [
    "",
    "> *注：本图集沿用前次曼大终版项目七大标准功能色系，覆盖题目要求的**教学、科研、行政、生活、体育**五大基础功能，并单列高校自有的**图书及文化**（如曼大主馆/惠特沃斯美术馆、帝国理工阿卜杜勒·萨拉姆主图书馆与女王塔、RCM 弗莱明音乐厅/布里顿歌剧院/RCM 博物馆、RCA 古尔本基安展馆与图书馆）及**医疗及医学**（如曼大医学集群、帝国理工亚历山大·弗莱明医学院）。*",
    "",
    "---",
    "",
]

def emit_school_table(sec_title, sk, include_cn=True):
    rows = by_school[sk]
    md.append(f"## {sec_title}（共 {len(rows)} 项，合计占地约 {MACRO[sk]['fp_list']:,} ㎡）")
    md.append("")
    if include_cn:
        md.append("| 编号 | 代码 | 网格 | 片区 | 功能分区 | 建筑名称（中英文） | 具体用途 | 实际占地估算 (㎡) | 参考建筑面积 / 口径 |")
        md.append("|---|---|---|---|---|---|---|---:|---|")
        for r in rows:
            md.append(f"| {r['id']} | {r.get('num','')} | {r.get('cell','')} | {r['area']} | {CAT_LABEL[r['cat']]} | {r['name']}（{r['name_cn']}） | {r['uses']} | 约 {r['val']:,}（{r['fbasis']}） | 约 {r['gfa']:,} ㎡（{r['gfabasis']}） |")
    else:
        md.append("| 编号 | 校图号 | 片区 | 功能分区 | 建筑名称 | 具体用途 | 实际占地估算 (㎡) | 参考建面 / 口径说明 |")
        md.append("|---|---|---|---|---|---|---:|---|")
        for r in rows:
            gfa_s = f"{r['gfa']:,} ㎡（{r['gfabasis']}）" if r.get("gfa") else f"未公开（约 {r.get('floors','')} 层）"
            md.append(f"| {r['id']} | {r.get('num','')} | {r['area']} | {CAT_LABEL[r['cat']]} | {r['name']} | {r['uses']} | 约 {r['val']:,}（{r.get('fbasis','估算')}） | {gfa_s} |")
    md.append("")
    md.append("---")
    md.append("")

emit_school_table("二、曼彻斯特大学（UoM）主要建筑清单（沿用终版项目测量）", "UOM", include_cn=False)
emit_school_table("三、南肯辛顿板块 · 帝国理工学院（Imperial College London）南肯辛顿主校区主要建筑清单", "ICL", include_cn=True)
emit_school_table("四、南肯辛顿板块 · 皇家音乐学院（Royal College of Music, RCM）主要建筑清单", "RCM", include_cn=True)
emit_school_table("五、南肯辛顿板块 · 皇家艺术学院（Royal College of Art, RCA）肯辛顿校区主要建筑清单", "RCA", include_cn=True)

md += [
    f"## 六、南肯辛顿板块周边主要博物馆与文化地标清单（共 {len(CULTURAL)} 处，非高校校产 · 单独列示）",
    "",
    "| 编号 | 机构类别 | 网格 | 地标名称（中英文） | 空间功能与“阿尔伯特城”定位 | 建筑基底估算 (㎡) | 规模与参考说明 |",
    "|---|---|---|---|---|---:|---|",
]
for c in CULTURAL:
    fp_s = f"约 {c['val']:,}（开放图估算）" if c["val"] else "点状纪念碑"
    md.append(f"| {c['id']} | {c['kind']} | {c.get('cell','')} | {c['name']}（{c['name_cn']}） | {c['uses']} | {fp_s} | {c['ref_note']} |")

md += [
    "",
    "---",
    "",
    "## 七、四校校园空间布局、功能分区与城市关系深度对比",
    "",
    "### 1. 宏观尺度的悬殊反差：“两公里都市全科廊道” vs “阿尔伯特城极密学术文化矩阵”",
    "- **用地体量相差 7.3 倍**：曼彻斯特大学市区四大片区（牛津路、北校区、维多利亚公园、法洛菲尔德）总用地达 **89.04 万㎡**，建筑基底 **24.71 万㎡**、总建面 **101.44 万㎡**；而伦敦一区南肯辛顿三校（帝国理工主校区 + RCM + RCA 肯辛顿）净校园用地合计仅 **12.22 万㎡**（仅曼大的 **13.7%**），总建筑占地 **6.55 万㎡**（曼大清单占地的 **29.1%**），却借由 **53.6%–74.1%** 的极高覆盖率与 **5.0 层**（帝国理工 EEE 达 14 层、RCA Darwin 达 8 层、Eastside 达 8 层）的垂直叠加，在弹丸之地挤出了 **32.98 万㎡** 建筑面积，综合容积率 **FAR 2.70**（帝国理工 2.65、RCM 3.16、RCA 3.33），是曼大（FAR 1.12）的 **2.4–3.0 倍**。",
    "- **“以博托校”的独特阿尔伯特城（Albertopolis）结构**：1851 年伦敦万国博览会盈余土地在阿尔伯特亲王主持下被规划为世界独一无二的“艺术、科学与音乐之城”。从同比例平面图可以直观震撼地看到：毗邻三校的**四大国家级文化巨舰**（V&A 基底 3.01 万㎡ + 自然历史博物馆含达尔文中心 2.86 万㎡ + 科学博物馆含 Dana 馆 1.20 万㎡ + 皇家阿尔伯特音乐厅 0.58 万㎡）合计建筑基底达 **7.64 万㎡**——**单是这四座非校产公共建筑的占地，就已经比帝国理工、皇家音乐学院和皇家艺术学院三校建筑占地总和（6.55 万㎡）还要大 16.6%**！如果加上周边皇家地理学会、布朗普顿圣堂、法德波文化院所与蛇形画廊，公共文博建筑基底高达 **8.93 万㎡**。相较之下，曼大虽自拥曼彻斯特博物馆与惠特沃斯美术馆，但文博板块仅占曼大自身基底的 8.9%，呈现“大学主导、文博内嵌”格局；南肯辛顿则是“**国家级博物馆与音乐厅构成巨型城市基底，三所世界顶尖理工/音乐/艺术学府精密嵌入其中**”。",
    "",
    "### 2. 四校空间形态与边界嵌入方式对比",
    "1. **曼彻斯特大学（UoM）—— 沿牛津路线性贯通的“开放式全科都市单轴”**：主校区沿 Oxford Road 纵贯近 2 公里，通过连续的红砖历史庭院（Old Quad）、现代工程巨舰（MECD）与生命科学科研带完成文理工商医全学科覆盖，外加 2.8 km 外占地 28.9 万㎡ 的法洛菲尔德飞地承载大规模本科宿舍与室外运动草坪。",
    "2. **帝国理工学院南肯辛顿主校区（ICL）—— “双街区立体连廊巨构 + 绿地生活东翼”**：受制于北侧肯辛顿花园、南侧科学博物馆与东侧展览路的刚性边界，帝国理工在 Queen's Gate 与 Exhibition Road 之间形成超高密度“理工实验超级街区”（City & Guilds、Skempton、Bessemer、EEE 14 层塔楼、ACEX、Huxley、Blackett 与南侧 RCS1/SAF/Chemistry/Flowers 连片咬合），以 **Sherfield Walkway 空中连廊**与中央 **Dangoor Plaza / 女王塔**串联人流，并将本科宿舍（Eastside / Southside / Weeks）与 **Ethos 室内体育中心**整体跨过展览路布置于东侧王子花园（Prince's Gardens）绿地四周，形成清晰的“**西教研巨构、东居住体育、北贝特学生活动**”微分区。",
    "3. **皇家音乐学院（RCM）—— “被帝国理工三面包围的微型音乐城堡”**：RCM 在空间上最富戏剧性——其王子辅政路历史矩形主院（仅 0.38 万㎡）的西、南、东三面直接贴邻帝国理工的 Bone 大楼、William Penney 实验室与 EEE 塔楼，正北隔街直对皇家阿尔伯特音乐厅。因地表已无寸土可拓，RCM 在 2021 年通过 **More Music 工程深挖中庭地下空间**新建玻璃中庭、乐器博物馆与两座演出厅，同时向西北跨越半个街区租赁原英国国家芭蕾舞团总部（39/41–43 Jay Mews）外迁行政与大型交响排练，展现极致的“**向地下挖潜 + 飞地别馆**”策略。",
    "4. **皇家艺术学院肯辛顿校区（RCA）—— “直面皇家园林的现代主义立体工坊 + 多校区外溢”**：RCA 肯辛顿校区紧贴皇家阿尔伯特音乐厅西侧，由 8 层现代主义“立体工厂” Darwin 大楼、集展馆/图书馆/高教休息室于一体的 Frayling & 古尔本基安翼以及 Stevens 大楼组成（覆盖率高达 73.1%、FAR 3.33）。由于肯辛顿历史街区零扩展余地，RCA 已形成“**肯辛顿作为历史发源地、展览馆与建筑/设计核心 + 巴特西（2.6 万㎡，含赫尔佐格与德梅隆新楼）与白城承接大规模实体工坊**”的伦敦多核分流模式（帝国理工同样借白城 White City 校区承接分子科学与转化创新增量）。",
    "",
    "### 3. 四校功能分区结构的四大本质差异",
    "- **教研占比的“全科均衡” vs “理工极致” vs “展演主导”**：",
    "  - **曼大**呈标准全科研究型大学配比：教学 30.8% + 科研 25.9%（合计 56.7%），生活 14.4%、文博 8.9%、医疗 7.5%、行政 6.5%、体育 6.1%，七大功能无一缺席。",
    "  - **帝国理工**理工医专业纯度极高：教学（41.5%）+ 科研（20.9%）+ 基础医学 SAF（5.7%）合计高达 **68.1%**，是四校中实验与工程教学密度最高的校区；行政（10.4%）集中于 Sherfield 与 Faculty 楼，生活（13.4%）精炼配置于 Beit / Prince's Gardens / Evelyn Gardens，满足大一本科生高比例步行就读。",
    "  - **RCM 与 RCA** 作为世界顶级单一门类艺术/音乐专门学府，其核心空间并非传统教室或湿实验室，而是**演出厅、歌剧院、画廊、展馆与专业乐器/艺术藏品空间**：两校自有**图书及文化展演类**建筑占地分别高达 **51.5%（RCM）** 与 **43.2%（RCA）**，彻底重塑了大学功能配比。",
    "- **体育与生活功能的“城郊分离” vs “室内集约” vs “社会化外包”**：曼大拥有水上运动中心、Sugden 体育馆与法洛菲尔德大片室外草坪球场（体育占 6.1%）；帝国理工在南肯辛顿无室外球场，全靠 4 层高的 **Ethos 室内体育综合体**（泳池+攀岩+球馆，占 2.7%）实现极高空间效率（室外草坪外迁至西郊 Harlington）；而 RCM 与 RCA 在肯辛顿板块内 **体育与自有宿舍占比均为 0%**——学生健身依托海德公园/社区设施或合作协议，住宿则依赖远郊宿舍（如 RCM 哈默史密斯 Prince Consort Village）及毗邻的独立慈善公寓（如 1884 年建的 **亚历山德拉女王之家 Queen Alexandra's House**）与伦敦城市租赁市场。",
    "- **中轴秩序与跨机构协同**：阿尔伯特纪念碑（肯辛顿花园）— 皇家阿尔伯特音乐厅 — 帝国理工女王塔 — 科学博物馆/自然历史博物馆，构成伦敦罕见的 1.2 公里南北向“皇家艺术科学礼仪中轴”，展览路（Exhibition Road）共享步行街则成为连接帝国理工、V&A、科学博物馆与自然历史博物馆的公共客厅。三所大学虽分属独立法人，但事实上共享了世界最顶级的免费博物馆展藏、皇家阿尔伯特音乐厅毕业与演艺舞台、海德公园绿肺以及多国文化院所（法、德、波）的国际生态。",
    "",
]

md_path = os.path.join(OUT_DIR, "曼大与南肯辛顿三校校园建筑清单与空间布局对比报告.md")
with open(md_path, "w", encoding="utf-8") as f:
    f.write("\n".join(md))
print(f"Saved Markdown report: {md_path} ({os.path.getsize(md_path):,} bytes)")
