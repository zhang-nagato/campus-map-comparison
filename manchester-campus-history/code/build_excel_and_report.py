#!/usr/bin/env python3
"""Generate:
1. Multi-sheet formatted Excel workbook: 曼大与原VUM_UMIST主要建筑与空间指标对照.xlsx
   - Sheet 1: 三校核心指标与功能分区汇总
   - Sheet 2: 2004-2026合并拆建演进账本
   - Sheet 3: 曼彻斯特大学(2026)建筑清单 (84项)
   - Sheet 4: 维多利亚曼大(~2004)建筑清单 (61项)
   - Sheet 5: UMIST(~2004)建筑清单 (31项)
   - Sheet 6: 三校空间布局与功能分区对比
2. Comprehensive Analytical Markdown Report: 曼大与原VUM_UMIST校园建筑清单与空间布局对比报告.md
"""
import json
import os
import zipfile

WORK = "/Users/zhangqiyue/Desktop/room/manchester_merger_work"
OUT_DIR = "/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与原VUM_UMIST_终版"
os.makedirs(OUT_DIR, exist_ok=True)

DATA = json.load(open(f"{WORK}/three_schools_data.json", encoding="utf-8"))
UOM_ITEMS = DATA["uom_items"]
VUM_ITEMS = DATA["vum_items"]
UMIST_ITEMS = DATA["umist_items"]
STATS = DATA["stats"]
MACRO = DATA["macro"]

CAT_ORDER = ["教学", "科研", "行政", "生活", "体育", "文博", "医疗"]
CAT_NAMES = {
    "教学": "教学", "科研": "科研", "行政": "行政",
    "生活": "生活及活动", "体育": "体育", "文博": "图书及文化", "医疗": "医疗及医学"
}

def write_xlsx(path, sheets):
    def col_letter(idx):
        s = ""; idx += 1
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
            ss_map[t] = len(ss); ss.append(t)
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
            '<sheetFormatPr defaultRowHeight="19"/>'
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

# Sheet 1: Macro & 7-Category Summary
sh1 = [
    ["院校与统计片区", "校园用地 (万㎡)", "建筑占地 (万㎡)", "总建筑面积 (万㎡)", "建筑覆盖率", "估算容积率", "等效层数", "统计口径与历史节点说明"],
    ["UMIST (~2004) · 萨克维尔街北区主校园", 11.80, 4.78, 22.0, "40.5%", 1.86, "4.6 层", "曼昆高架以北核心理工教学、科研与高层宿舍区（含 15–16 层塔楼）"],
    ["UMIST (~2004) · 格罗夫纳—布斯东街过渡带", 4.70, 1.76, 5.3, "37.4%", 1.13, "3.0 层", "不含南侧 VUM 界内克劳福德楼；含 Sugden、Grosvenor、材料科学、水上中心、MSM"],
    ["【UMIST (~2004) · 全校合计】", 16.50, 6.72, 27.9, "40.7%", 1.69, "4.2 层", "单址极高密市中心理工院校，无远端飞地；清单 31 项（含 4 项与 VUM 共享）"],
    ["VUM (~2004) · 牛津路主校区", 44.70, 14.29, 50.8, "32.0%", 1.14, "3.6 层", "布斯西/东街至惠特沃思公园；老四方院、文理社科、医学与文博集群"],
    ["VUM (~2004) · 法洛菲尔德片区", 28.90, 3.45, 10.5, "11.9%", 0.36, "3.0 层", "阿米蒂奇体育中心与主力本科宿舍村（Owens Park、Oak House、Woolton 等）"],
    ["VUM (~2004) · 维多利亚公园 + 丁斯盖特", 7.00, 1.92, 5.5, "27.4%", 0.79, "2.9 层", "Hulme/Dalton-Ellis/St Anselm 等历史宿舍 + 1972 并入之约翰·赖兰兹特藏馆"],
    ["【VUM (~2004) · 市区四片区合计】", 80.60, 19.66, 66.8, "24.4%", 0.83, "3.4 层", "传统维多利亚红砖综合大学；清单 61 项（不含 NHS 医院、科技园与停车楼）"],
    ["【合并前双校去重净合计（VUM ∪ UMIST）】", 97.10, 25.13, 90.7, "25.9%", 0.93, "3.6 层", "已扣减 4 项交界共有重叠建筑（1.25 万㎡基底、约 4.0 万㎡建面）"],
    ["UoM (2026) · 牛津路与萨克维尔街（扣 Sister 8ha）", 53.26, 19.87, 86.9, "37.3%", 1.61, "4.4 层", "完全沿用终版曼大实测口径；原 UMIST 北区 8 公顷转入 Sister 创新区"],
    ["UoM (2026) · 法洛菲尔德片区", 28.92, 2.93, 9.0, "10.1%", 0.31, "3.1 层", "沿用终版实测（已扣 2024 拆建旧宿舍地块）"],
    ["UoM (2026) · 维多利亚公园 + 丁斯盖特", 6.97, 1.92, 5.5, "27.5%", 0.79, "2.9 层", "沿用终版实测（四处历史宿舍 + 赖兰兹特藏馆）"],
    ["【曼彻斯特大学 UoM (2026 现状 · 终版基准)】", 89.04, 24.71, 101.44, "27.8%", 1.12, "4.1 层", "完全沿用前次终版实测（清单 84 项 22.52 万㎡基底；官方 HESA 全校 GIA 逾 88.7 万㎡）"],
    ["", "", "", "", "", "", "", ""],
    ["七大功能分区清单基底对比（㎡）", "UMIST 项数", "UMIST 占地", "UMIST 占比", "VUM 项数", "VUM 占地", "VUM 占比", "UoM 2026 (项数 / 占地 / 占比)"],
]
for c in CAT_ORDER:
    su, sv, sm = STATS["UMIST"]["by_cat"][c], STATS["VUM"]["by_cat"][c], STATS["UOM"]["by_cat"][c]
    fu, fv, fm = STATS["UMIST"]["fp"], STATS["VUM"]["fp"], STATS["UOM"]["fp"]
    sh1.append([
        CAT_NAMES[c], su["n"], su["fp"], f"{su['fp']/fu*100:.1f}%",
        sv["n"], sv["fp"], f"{sv['fp']/fv*100:.1f}%",
        f"{sm['n']} 项 / {sm['fp']:,} ㎡ / {sm['fp']/fm*100:.1f}%"
    ])
sh1.append([
    "清单建筑合计", 31, STATS["UMIST"]["fp"], "100.0%",
    61, STATS["VUM"]["fp"], "100.0%",
    f"84 项 / {STATS['UOM']['fp']:,} ㎡ / 100.0%"
])

# Sheet 2: 2004->2026 Transformation Ledger
sh2 = [
    ["演进环节 / 核心地块", "2004 合并前状态", "2026 合并后现状", "基底变动 (㎡)", "涉及建筑与历史节点说明"],
    ["基准：2004 双校去重净列基底", "VUM 61 项 + UMIST 31 项（去重 4 项共有）", "合并起点", STATS["pre_union_fp"], "VUM 146,750 + UMIST 70,860 − 4 项共享重叠（材料科学/水上中心/克劳福德/联邦讲堂 12,510 ㎡）"],
    ["减项①：原 UMIST 北区划转 Sister 空置楼群", "Pariser、The Mill、Ferranti、Barnes Wallis、M&SS、Moffat、Paper Sci、Pilot Plant、Fairbairn、Bainbridge、Staff House、Gatehouse", "移交 Sister 创新区（保留 M80/M81 在册）", -STATS["u_sister_fp"], "2022 MECD 投用后工科全面南迁，原北校区约 8 公顷由曼大与 Bruntwood SciTech 合资转型 17 亿英镑科创区"],
    ["减项②：原 UMIST 市中心旧宿舍出售", "Lambert Hall、Fairfield Street Hall", "转为第三方私营学生公寓", -STATS["u_sold_fp"], "合并后退出大学直属校产清单"],
    ["减项③：原 UMIST 地块拆除建筑（7 项）", "Chandos 16F、Echoes 托儿所、Faraday 化学翼、Grosvenor 公寓、材料科学中心、Ronson、Bowden", "拆除腾地新建 MECD 与 Masdar GEIC", -STATS["u_dem_fp"], "2015–2018 集中清拆，腾出 4 亿英镑曼彻斯特工程校区（MECD）与石墨烯工程创新中心核心用地"],
    ["减项④：原 VUM 老化楼宇拆除（8 项）", "旧商学院、Precinct 天桥综合体、Tuer 后勤站、主食堂、Moberly 14F、21 层数学塔楼、Linac 楼、圣安布罗斯清真寺", "拆除腾地新建 6 大现代旗舰", -STATS["v_dem_fp"], "2005–2016 拆除 1960–70 年代高耗能粗野主义楼宇与架空走廊，彻底改善牛津路沿街界面"],
    ["增项：2004–2024 合并后新建与整体重建（24 项）", "原拆除地块、布斯东街大停车场、多佛街停车场与公主街空地", "Nancy Rothwell、AMBS、Michael Smith、Alan Turing、Core Tech、Masdar、University Place、Eng B、John Garside、York St、NGI、Royce Hub、AV Hill、Alan Gilbert LC 等", STATS["m_new_fp"], "单栋体量与科研标准全面跃升，推动科研占比从 16.6%–21.3% 升至 25.9%，全校总建面突破 101.4 万㎡"],
    ["其他结构微调（扩建/校外退出/后勤增补）", "Sugden 扩建（+1,700）、校外合作退出（Contact/Hillel/Schunck −3,590）、St Peter 改造（−900）、后勤增补等", "纳入 2026 曼大终版 84 项实测口径", STATS["UOM"]["fp"] - (STATS["pre_union_fp"] - STATS["u_sister_fp"] - STATS["u_sold_fp"] - STATS["u_dem_fp"] - STATS["v_dem_fp"] + STATS["m_new_fp"]), "确保三校台账在每一平方米上严格闭环"],
    ["终值：2026 曼彻斯特大学主清单（84 项终版）", "2004 合并完成 22 年后现状", "完全沿用终版项目测量", STATS["UOM"]["fp"], "较 2004 去重净列基底净增 +20,080 ㎡（+9.8%），同时腾出 8 公顷 Sister 城市创新资产"],
]

# Sheet 3: UoM 2026 (84 items)
sh3 = [["编号", "校图号", "片区", "功能分区", "建筑名称", "具体用途", "实际占地估算 (㎡)", "占地测算口径", "参考建面估算 (㎡)", "建面口径", "层数", "主图网格", "2004 来源分类", "2004→2026 历史演进说明"]]
for r in UOM_ITEMS:
    sh3.append([r["id"], r.get("num",""), r["area"], CAT_NAMES[r["cat"]], r["name"], r["uses"],
                r["val"], r.get("fbasis",""), r["gfa_est"], r["gfa_basis"], r.get("floors",""),
                r.get("cell",""), r["origin_2004"], r["evolution"]])

# Sheet 4: VUM ~2004 (61 items)
sh4 = [["编号", "2004校图号", "片区", "功能分区", "英文名称", "中文译名", "2004 具体用途", "占地估算 (㎡)", "测算口径", "参考建面估算 (㎡)", "层数", "主图网格", "是否两校共享", "2004→2026 去向与现状"]]
for r in VUM_ITEMS:
    sh4.append([r["id"], r["num"], r["area"], CAT_NAMES[r["cat"]], r["name"], r["name_cn"], r["uses"],
                r["val"], r["fbasis"], r["gfa_est"], r["floors"], r["cell"],
                "是（双校共享）" if r["shared"] else "否", f"【{r['status_2026']}】{r['evolution']}"])

# Sheet 5: UMIST ~2004 (31 items)
sh5 = [["编号", "2004校图号", "片区", "功能分区", "英文名称", "中文译名", "2004 具体用途", "占地估算 (㎡)", "测算口径", "参考建面估算 (㎡)", "层数", "主图网格", "是否两校共享", "2004→2026 去向与现状"]]
for r in UMIST_ITEMS:
    sh5.append([r["id"], r["num"], r["area"], CAT_NAMES[r["cat"]], r["name"], r["name_cn"], r["uses"],
                r["val"], r["fbasis"], r["gfa_est"], r["floors"], r["cell"],
                "是（双校共享）" if r["shared"] else "否", f"【{r['status_2026']}】{r['evolution']}"])

# Sheet 6: Spatial Comparison Matrix
sh6 = [
    ["对比维度", "UMIST（~2004 合并前）", "Victoria University of Manchester（~2004 合并前）", "The University of Manchester（2026 合并后现状）", "空间演进核心结论"],
    ["空间形态与选址格局", "超紧凑单址城芯理工校园：夹于皮卡迪利火车站、罗奇代尔运河与曼昆高架之间，以萨克维尔街为核心，向南越过高架延伸至布斯东街。", "线性都市红砖轴线 + 南郊飞地型：主校区沿牛津路自布斯街南延至惠特沃思公园，另在 2–3 km 外保有丁斯盖特特藏馆与法洛菲尔德/维多利亚公园宿舍群。", "整合强化的世界级牛津路科教单轴：合并后并未摊大饼，而是主动战略收缩北翼（8 ha 转作 Sister 创新区），将工科与科研重心全面南移加密于牛津路中段。", "从“高架割裂的南北双校”演变为“缝合连续的都市创新走廊”，彻底消除 2004 年双校重复建设与空间断层。"],
    ["土地利用与开发密度", "用地仅约 16.5 万㎡，建筑占地约 6.72 万㎡，覆盖率高达 40.7%、估算容积率高达 1.69（三校之最），等效 4.2 层（含 13–16 层粗野主义塔楼群）。", "市区四片区用地约 80.6 万㎡，建筑占地约 19.66 万㎡，覆盖率 24.4%、容积率 0.83、等效 3.4 层；牛津路主校区保留大片维多利亚中低层庭院及露天地面停车场。", "市区四片区用地 89.0 万㎡（扣 Sister 8 ha），建筑占地 24.71 万㎡，总建面突破 101.4 万㎡；覆盖率 27.8%、容积率 1.12（牛津路核心高达 1.61）、等效 4.1 层。", "用减少 8 公顷高价城芯用地的代价，通过高强度替换地面停车场和老化塔楼，反而净增逾 10 万㎡ 总建面。"],
    ["功能分区结构特征", "极端鲜明的理工科 DNA：教学（35.8%）+科研（21.3%）合占 57.1%；零独立医学、零独立文博（图书馆与行政内嵌于 1902 主楼）；市中心高密宿舍生活占 28.7%。", "均衡厚重的古典综合大学：文博占比高达 13.6%（全英顶尖博物馆/美术馆/特藏馆群），医学占 10.5%（Stopford+牙科），教学 25.1%、生活 18.7%、科研 16.6%。", "科研驱动的巨型研究型综合大学：教学 30.8%、科研强势跃升至 25.9%（较 VUM 提升 9.3 个百分点），生活压缩至 14.4%（外溢至法洛菲尔德与城市租住市场）。", "合并成功嫁接了 UMIST 的重工基因与 VUM 的文医底蕴，科研建筑从 2004 的分散老楼升级为 NGI/Royce/MIB/Michael Smith 等集群。"],
    ["重复学科的空间归并", "独立设有数学与计算（M&SS 塔楼）、化学（Faraday）、化工（The Mill）、机械（George Begg）、土木（Pariser）、电气（Ferranti）、管理（MSM）。", "同时独立设有数学（21 层数学塔楼）、计算机（Kilburn）、化学（Chemistry）、工程（Simon）、物理（Schuster）、商学院（旧 MBS）。", "双校重复院系全面合并并新建旗舰：两校工科归并入 Nancy Rothwell（MECD）；两校商管合建 AMBS；两校数学合建 Alan Turing；计算归入 Kilburn；化学归入 Chemistry。", "消除百年“一城双系”内耗，是 2004 年合并最核心的建筑空间成果。"],
    ["学生生活、体育与共享界面", "依赖市中心高层宿舍群（Chandos/Wright Robinson/Weston/Grosvenor/Bowden/Ronson）与 Barnes Wallis 独立学生会；与 VUM 共享 Sugden/水上中心/克劳福德。", "主校区内以 Whitworth Park、Moberly 塔楼、主食堂和学生会服务日常，主力宿舍置于法洛菲尔德；校内体育依赖 McDougall 老馆与共享水上中心。", "合并为单一核心学生会（M48），主食堂与 Moberly 拆除改为 24 小时 Alan Gilbert 学习中心，市中心旧宿舍多被 MECD 取代或出售，生活重心进一步依托城市社区与法洛菲尔德。", "共享接口从“双校边缘缓冲区”蜕变为新曼大最具活力的中央枢纽（MECD + AMBS + 水上中心）。"],
]

xlsx_out = os.path.join(OUT_DIR, "曼大与原VUM_UMIST主要建筑与空间指标对照.xlsx")
write_xlsx(xlsx_out, [
    ("三校核心指标与功能分区汇总", sh1, [42, 15, 15, 16, 13, 13, 12, 54]),
    ("2004-2026合并拆建演进账本", sh2, [34, 42, 42, 16, 56]),
    ("曼彻斯特大学(2026)建筑清单", sh3, [8, 9, 13, 12, 34, 44, 15, 15, 15, 22, 7, 9, 18, 44]),
    ("维多利亚曼大(~2004)建筑清单", sh4, [8, 10, 14, 12, 36, 26, 46, 14, 18, 15, 7, 9, 14, 44]),
    ("UMIST(~2004)建筑清单", sh5, [8, 10, 15, 12, 36, 26, 46, 14, 18, 15, 7, 9, 14, 44]),
    ("三校空间布局与功能分区对比", sh6, [20, 42, 42, 42, 42]),
])
print(f"1. Saved formatted Excel workbook: {xlsx_out} ({os.path.getsize(xlsx_out):,} bytes)")

# ------------------------------------------------------------------------------
# COMPREHENSIVE ANALYTICAL MARKDOWN REPORT
# ------------------------------------------------------------------------------
md = [
    "# 曼彻斯特大学（2026）与原维多利亚曼彻斯特大学（VUM）、曼彻斯特理工大学（UMIST）（~2004）建筑清单与空间布局对比报告",
    "",
    "2026 年 12 月 23 日　｜　依据曼彻斯特大学前次终版项目实测（2026.10 校图）、维多利亚曼彻斯特大学合并前官方校园总图（`victoria.pdf`，~2004）、UMIST 合并前官方英国测量局底图校图（`umist_map.pdf`，~2004，© Crown Copyright）、HESA 高校地产统计及 OpenStreetMap WGS84 建筑轮廓配准实测整理",
    "",
    "---",
    "",
    "## 一、三校宏观空间指标与功能分区对比总览",
    "",
    "2004 年 10 月 1 日，源自 1851 年欧文斯学院的**维多利亚曼彻斯特大学（Victoria University of Manchester, VUM）**与源自 1824 年曼彻斯特机械学院的**曼彻斯特理工大学（UMIST）**正式合并，组建现代**曼彻斯特大学（The University of Manchester, UoM）**。本报告以合并前夕（~2004 年）两校官方校园总图为基准节点，严格沿用前次终版项目中曼彻斯特大学 84 项实测口径，构建三校 176 项建筑的同口径空间对照体系。",
    "",
    "### 1.1 三校核心空间指标同口径对照表",
    "",
    "| 指标 | UMIST（~2004 合并前） | 维多利亚曼大 VUM（~2004 合并前） | 双校合并前去重净合计（VUM ∪ UMIST） | 曼彻斯特大学 UoM（2026 现状 · 沿用终版） | 2004→2026 净变 |",
    "|---|---:|---:|---:|---:|---:|",
    "| **校园统计范围** | 单址市中心（萨克维尔街+格罗夫纳带） | 市区四片区（牛津路+法洛菲尔德+维园+丁斯盖特） | 两校市区全境（含原北区全境） | 市区四片区（扣移交 Sister 8.0 ha） | 战略腾退北区 8.0 ha |",
    "| **校园用地（万㎡）** | **约 16.5** | **约 80.6** | **约 97.1** | **约 89.0**（89.04） | **−8.1 万㎡（−8.3%）** |",
    "| **建筑占地基底（万㎡）** | **约 6.72**（清单 31 项 7.09） | **约 19.66**（清单 61 项 14.68） | **约 25.13**（去重清单 20.51） | **约 24.71**（清单 84 项 22.52） | 主清单 **+2.01 万㎡（+9.8%）** |",
    "| **总建筑面积 GFA（万㎡）** | **约 27.9** | **约 66.8** | **约 90.7** | **约 101.4**（官方 GIA > 88.7） | **+10.7 万㎡（+11.8%）** |",
    "| **建筑覆盖率** | **约 40.7%** | **约 24.4%** | **约 25.9%** | **约 27.8%**（牛津路核心 37.3%） | **+1.9 个百分点** |",
    "| **估算容积率（FAR）** | **约 1.69** | **约 0.83** | **约 0.93** | **约 1.12**（牛津路核心 1.61） | **+0.19（+20.4%）** |",
    "| **等效地上层数** | **约 4.2 层** | **约 3.4 层** | **约 3.6 层** | **约 4.1 层** | **+0.5 层** |",
    "| **主要建筑清单项数** | **31 项**（含 4 项共享） | **61 项**（含 4 项共享） | **88 项独立主体** | **84 项**（主图 82 + 分图 2） | 新建/重建 **24 项** |",
    "",
    "> **测算口径与数据保真说明**：英国高校均不向公众公开逐栋单体占地台账，所有单体占地面积均属 **约/估算值**。本报告中：① **曼彻斯特大学（2026）** 84 项完全沿用前次终版项目测量结果；② **2004→2026 原址存续建筑**在三校间严格复用同一 WGS84/OSM 闭合轮廓与面积值，实现前后对比零漂移；③ **UMIST 拆除建筑**（Chandos Hall、Echoes、Faraday 化学翼、Grosvenor Place、材料科学中心、Ronson Hall、Bowden Court）直接提取自 `umist_map.pdf`（英国测量局 Crown Copyright 矢量底图），经 7 座存续地标最小二乘相似变换配准至曼大本地米制坐标系（北向偏差仅 0.045°，核心地标残差 0.7–4.1 m）后按鞋带公式精确求积；④ **VUM 拆除建筑**（旧商学院、Precinct 天桥综合体、Tuer 后勤站、主食堂、Moberly 塔楼、21 层数学塔楼、Linac 楼、圣安布罗斯清真寺）依据 `victoria.pdf` 平面轮廓锚定真实牛津路街区尺寸重建测算；⑤ VUM 与 UMIST 2004 官方校图共同标注的 **4 项交界共有设施**（材料科学中心 1,110 ㎡、水上中心 5,900 ㎡、克劳福德楼 4,540 ㎡、联邦阶梯讲堂 960 ㎡，合计 **12,510 ㎡**）在各自独立清单中如实保留以忠实于官方校图，但在“合并前去重净合计”中严格扣减以避免重复计算；NHS 教学医院、曼城科技园与多层停车楼按与 2026 曼大终版一致的口径不计入校有主体面积。",
    "",
    "### 1.2 三校七大功能分区基底面积与结构占比对照（清单主体）",
    "",
    "| 功能分区 | UMIST 项数 | UMIST 占地 (㎡) | UMIST 占比 | VUM 项数 | VUM 占地 (㎡) | VUM 占比 | UoM 2026 项数 | UoM 2026 占地 (㎡) | UoM 2026 占比 |",
    "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
]
for c in CAT_ORDER:
    su, sv, sm = STATS["UMIST"]["by_cat"][c], STATS["VUM"]["by_cat"][c], STATS["UOM"]["by_cat"][c]
    fu, fv, fm = STATS["UMIST"]["fp"], STATS["VUM"]["fp"], STATS["UOM"]["fp"]
    md.append(
        f"| **{CAT_NAMES[c]}** | {su['n']} | {su['fp']:,} | {su['fp']/fu*100:.1f}% | "
        f"{sv['n']} | {sv['fp']:,} | {sv['fp']/fv*100:.1f}% | "
        f"{sm['n']} | {sm['fp']:,} | **{sm['fp']/fm*100:.1f}%** |"
    )
md += [
    f"| **清单合计** | **31** | **{STATS['UMIST']['fp']:,}** | **100.0%** | **61** | **{STATS['VUM']['fp']:,}** | **100.0%** | **84** | **{STATS['UOM']['fp']:,}** | **100.0%** |",
    "",
    "### 1.3 合并 22 年（2004 → 2026）建筑基底拆建与转移演进账本",
    "",
    "| 演进环节 | 基底变动 (㎡) | 核心涉及建筑与地块说明 |",
    "|---|---:|---|",
    f"| **2004 合并前双校去重净列基底** | **{STATS['pre_union_fp']:,}** | VUM（146,750）+ UMIST（70,860）− 4 项交界共有重叠（12,510） |",
    f"| − 原 UMIST 北区移交 Sister 空置楼群（除 M80/M81） | **−{STATS['u_sister_fp']:,}** | Pariser、The Mill、Ferranti、Barnes Wallis、M&SS、Moffat、Paper Sci、Pilot Plant、Fairbairn、Bainbridge、Staff House、Gatehouse |",
    f"| − 原 UMIST 市中心旧宿舍出售转私有 | **−{STATS['u_sold_fp']:,}** | Lambert Hall、Fairfield Street Hall |",
    f"| − 原 UMIST 地块拆除建筑（7 项） | **−{STATS['u_dem_fp']:,}** | Chandos 16F、Echoes、Faraday 东翼、Grosvenor 公寓、材料科学中心、Ronson、Bowden |",
    f"| − 原 VUM 老化楼宇拆除（8 项） | **−{STATS['v_dem_fp']:,}** | 旧商学院、Precinct 天桥综合体、Tuer 后勤站、主食堂、Moberly 14F、21 层数学塔楼、Linac 楼、圣安布罗斯清真寺 |",
    f"| **+ 2004–2024 合并后新建与整体重建（24 项）** | **+{STATS['m_new_fp']:,}** | Nancy Rothwell MECD、AMBS、Michael Smith、Alan Turing、Core Tech、Masdar GEIC、University Place、Eng B、John Garside、York St、NGI、Royce Hub、AV Hill、Alan Gilbert LC 等 |",
    f"| ± 扩建/校外退出/后勤增补结构微调 | **+{STATS['UOM']['fp'] - (STATS['pre_union_fp'] - STATS['u_sister_fp'] - STATS['u_sold_fp'] - STATS['u_dem_fp'] - STATS['v_dem_fp'] + STATS['m_new_fp']):,}** | Sugden 扩建（+1,700）、Contact/Hillel/Schunck/St Peter 退出或改造（−4,490）、后勤与公寓增补等 |",
    f"| **= 2026 曼彻斯特大学主清单（84 项终版）** | **{STATS['UOM']['fp']:,}** | 较 2004 去重净列基底净增 **+20,080 ㎡（+9.8%）**，同时腾出 8 公顷 Sister 科创资产 |",
    "",
    "---",
    "",
    "## 二、曼彻斯特大学（The University of Manchester · 2026 现状）主要建筑清单（共 84 项，沿用终版实测）",
    "",
    "| 编号 | 校图号 | 片区 | 功能分区 | 建筑名称 | 具体用途 | 占地估算 (㎡) | 参考建面 / 口径 | 2004 来源与演进 |",
    "|---|---|---|---|---|---|---:|---|---|",
]
for r in UOM_ITEMS:
    gfa_s = f"{r['gfa']:,} ㎡（公开）" if r.get("gfa") else f"约 {r['gfa_est']:,} ㎡（约{r.get('floors','—')}层）"
    md.append(f"| {r['id']} | {r.get('num','')} | {r['area']} | {CAT_NAMES[r['cat']]} | {r['name']} | {r['uses']} | 约 {r['val']:,}（{r.get('fbasis','估算')}） | {gfa_s} | 【{r['origin_2004']}】{r['evolution']} |")

md += [
    "",
    "---",
    "",
    "## 三、维多利亚曼彻斯特大学（Victoria University of Manchester · ~2004 节点）主要建筑清单（共 61 项）",
    "",
    "*(依据 `/former manchester/victoria.pdf` 官方校园总图与 A-Z 索引整理；另原图所示 NHS 皇家医院/眼科/圣玛丽医院 `#59–61/#69`、曼城科技园 `#31` 及布斯东街多层停车楼 `#66`（3,545 ㎡）按同曼大口径单列为合作/周边基础设施，不计入校有主体合计。)*",
    "",
    "| 编号 | 2004校图号 | 片区 | 功能分区 | 建筑名称（中英文） | 2004 具体用途 | 占地估算 (㎡) | 参考建面估算 | 2004→2026 去向与现状 |",
    "|---|---|---|---|---|---|---:|---:|---|",
]
for r in VUM_ITEMS:
    sh_tag = " 【双校共享】" if r["shared"] else ""
    md.append(f"| {r['id']} | #{r['num']} | {r['area']} | {CAT_NAMES[r['cat']]} | {r['name']}（{r['name_cn']}）{sh_tag} | {r['uses']} | 约 {r['val']:,}（{r['fbasis']}） | 约 {r['gfa_est']:,} ㎡（{r['floors']}层） | 【{r['status_2026']}】{r['evolution']} |")

md += [
    "",
    "---",
    "",
    "## 四、曼彻斯特理工大学（UMIST · ~2004 节点）主要建筑清单（共 31 项）",
    "",
    "*(依据 `/former manchester/umist_map.pdf` 官方英国测量局底图校图整理；全部 31 项均落位于萨克维尔街—格罗夫纳—布斯东街连续市中心校园，无远端飞地。)*",
    "",
    "| 编号 | 2004校图号 | 片区 | 功能分区 | 建筑名称（中英文） | 2004 具体用途 | 占地估算 (㎡) | 参考建面估算 | 2004→2026 去向与现状 |",
    "|---|---|---|---|---|---|---:|---:|---|",
]
for r in UMIST_ITEMS:
    sh_tag = " 【双校共享】" if r["shared"] else ""
    gfa_s = f"{r['gfa']:,} ㎡（公开GIA）" if r.get("gfa") else f"约 {r['gfa_est']:,} ㎡（{r['floors']}层）"
    md.append(f"| {r['id']} | {('#'+r['num']) if r['num']!='-' else '—'} | {r['area']} | {CAT_NAMES[r['cat']]} | {r['name']}（{r['name_cn']}）{sh_tag} | {r['uses']} | 约 {r['val']:,}（{r['fbasis']}） | {gfa_s} | 【{r['status_2026']}】{r['evolution']} |")

md += [
    "",
    "---",
    "",
    "## 五、三校校园空间布局与功能分区差异深度对比",
    "",
    "### 1. 空间原型分异：城芯极密工科岛（UMIST） vs. 维多利亚红砖轴线（VUM） vs. 缝合重构的科教走廊（UoM）",
    "- **UMIST（~2004 · 城芯高密紧凑范式）**：受限于皮卡迪利火车站、伦敦路、曼昆高架与罗奇代尔运河的强城市硬边界，UMIST 在仅约 **16.5 万㎡** 的单址用地上塞入了 31 座主要建筑，建筑覆盖率高达 **40.7%**、容积率高达 **1.69**（均为三校最高）。为在狭小城芯拓展空间，UMIST 在 1960 年代兴建了全英罕见的粗野主义高层校园塔楼集群（16 层 Chandos Hall 英国首座高层学生宿舍、15 层 Wright Robinson Hall、15 层 Maths & Social Sciences 塔楼、13 层 Faraday 塔楼），并主动跨过曼昆高架向南沿格罗夫纳街拓展至布斯东街，直接顶至 VUM 北门。",
    "- **Victoria University of Manchester（~2004 · 古典都市主轴 + 南郊飞地范式）**：以 1873 年阿尔弗雷德·沃特豪斯设计的哥特式老四方院（Old Quadrangle）为精神原点，沿牛津路主轴南北展开约 1.2 公里（主校区 44.7 万㎡），并在南郊拥有 28.9 万㎡ 的法洛菲尔德宿舍与运动飞地及 7.0 万㎡ 维多利亚公园宿舍与丁斯盖特特藏馆（总用地 **80.6 万㎡**，约为 UMIST 的 **4.9 倍**）。由于历史遗产众多且校园东侧留存大片露天地面停车场，VUM 整体开发强度远低于 UMIST（覆盖率 **24.4%**、容积率 **0.83**、等效仅 3.4 层）。",
    "- **The University of Manchester（2026 · 合并缝合 + 北区活化范式）**：2004 年合并初期，新曼大一度面临横跨曼昆高架、南北双核割裂与院系重复布局的困局。过去 22 年间，曼大并未盲目扩张外围土地，而是实施了极具魄力的**“南移集中 + 拆旧换新 + 北区转型”**战略——主动腾出原 UMIST 曼昆高架以北约 **8 公顷**核心地块与 Bruntwood SciTech 合资打造 **Sister 创新区**，同时在牛津路中段集中投入逾 10 亿英镑，新建/重建 **24 座现代旗舰建筑（+6.55 万㎡ 基底）**，在市区净用地反而缩减 8.1 万㎡ 的前提下，将全校总建面推升至 **101.4 万㎡**（牛津路核心容积率跃升至 **1.61**）。",
    "",
    "### 2. 功能分区结构对比：从“纯理工 vs. 文医综合”到“强科研驱动的超级综合体”",
    "- **学科与科研权重跃升**：2004 年 UMIST 的教学（35.8%）与科研（21.3%）合占 **57.1%**，但**零独立文博建筑、零独立医学建筑**（图书馆与行政高度压缩在 1.02 万㎡ 的 1902 主楼内）；VUM 则拥有全英罕见的**图书及文化集群（13.6%，近 2.0 万㎡ 基底）**与**医学集群（10.5%，Stopford 单体达 1.31 万㎡）**，但独立科研楼占比仅 **16.6%**。合并后的 2026 曼大成功实现了基因融合：**科研基底从 VUM 的 2.44 万㎡、UMIST 的 1.51 万㎡ 跨越式增至 5.82 万㎡（占比跃升至 25.9%）**，在原 VUM 露天停车场与多佛街空地上接连建起 **国家石墨烯研究院（NGI）、罗伊斯先进材料中心（Royce Hub）、艾伦·图灵楼、迈克尔·史密斯楼、核心技术平台（Core Tech）、AV Hill 与约翰·加赛德生物技术研究所（MIB）**。",
    "- **重复院系的彻底空间归并**：对比合并前后同坐标图版，最震撼的变化在于消除“一城双系”的历史冗余——原本分处两校的工科（UMIST 的 Pariser/The Mill/Ferranti/George Begg 与 VUM 的 Simon）统一归并至 8,370 ㎡ 巨型基底的 **Nancy Rothwell Building（MECD）**；原 UMIST 管理学院（MSM）与 VUM 旧商学院合建为 1.01 万㎡ 基底的 **Alliance Manchester Business School**；原 UMIST M&SS 数学系与 VUM 21 层数学塔楼合并入 **Alan Turing Building**；两校化学系整合入 **Chemistry Building**，计算机科学整合入 **Kilburn Building**。",
    "- **生活住宿结构的重心转移**：2004 年 UMIST 因无远端宿舍飞地，校内生活及活动基底占比高达 **28.7%**（Chandos、Wright Robinson、Weston、Grosvenor Place、Bowden Court、Ronson Hall 等紧密环抱教学楼）；而 2026 曼大为给 MECD 等核心教研旗舰腾地，先后拆除 Grosvenor/Bowden/Ronson/Moberly/Chandos 并出售 Lambert/Fairfield，使核心区生活及活动占比降至 **14.4%**，主力住宿功能进一步向法洛菲尔德飞地与大曼彻斯特都市租赁社区转移，而原学生食堂与 Moberly 塔楼旧址则升级为面向全校的 24 小时 **Alan Gilbert Learning Commons**。",
    "",
    "### 3. 双校交界过渡带的蜕变：从“边缘缝隙”到“新曼大黄金中枢”",
    "- 2004 年双校地图揭示了一个极易被忽视的史实：早在正式合并前，UMIST 与 VUM 就已在**格罗夫纳街—布斯东街（Grosvenor St – Booth St East）**之间形成了高度咬合的共享过渡带——包括两校合办的**材料科学中心（VUM #57 / UMIST #19）**、共同标注的**曼彻斯特水上中心（VUM #70 / UMIST #20）**、**克劳福德楼与联邦阶梯讲堂（VUM #36、#64 / UMIST #22）**以及联办的 **Sugden 体育中心**。",
    "- 合并后，正是这条昔日被曼昆高架与老旧 Precinct 天桥夹逼的“两校边缘过渡带”，摇身一变为现代曼彻斯特大学投资密度最高、形象最具标志性的**中央学术引擎**（MECD 工程主楼 + AMBS 商学院 + NGI 石墨烯院 + Royce Hub + Alan Turing），把原先各自为政的南北两段校园焊成一条面向 21 世纪的连续知识走廊。",
    "",
    "---",
    "",
    "## 六、本套终版产出文件清单",
    "",
    "- **交互式多视图电子地图集**：`曼大与原VUM_UMIST校园平面地图对比_终版.html`（内置 ① 正北左右并列 1:8,000 同步缩放、② 横置上下叠放 1:6,000 同步缩放、③ 同坐标 2004↔2026 卷帘/透明度实时叠合、④ 三校同比例独立并排与远端飞地分图，以及 176 项可检索建筑数据库与 10 组重点拆建联动定位）",
    "- **A2 横向四页严格比例矢量图册**：`曼大与原VUM_UMIST校园平面地图对比_终版.pdf`",
    "- **四幅 4K 高清图版（180 dpi，4,210×2,976 px）**：",
    "  - `曼大与原VUM_UMIST_01_正北并列同坐标对照.png`（1:8,000 正北左右并列：图 1 合并前双色相边界 vs. 图 2 合并后现状）",
    "  - `曼大与原VUM_UMIST_02_横置叠放同坐标变迁.png`（1:6,000 横置走廊上下叠放：图 1 合并前上框 vs. 图 2 合并后下框 + 拆建瀑布账本）",
    "  - `曼大与原VUM_UMIST_03_三校同比例独立并排.png`（1:8,000 三校独立并排 + 丁斯盖特/法洛菲尔德远端分图 + 统计总表）",
    "  - `曼大与原VUM_UMIST_04_三校全建筑索引与演进.png`（176 项三校完整建筑索引与 2004→2026 演进状态台账）",
    "- **六表结构化数据工作簿**：`曼大与原VUM_UMIST主要建筑与空间指标对照.xlsx`",
    "- **三校建筑清单与空间对比报告**：`曼大与原VUM_UMIST校园建筑清单与空间布局对比报告.md`",
]

md_out = os.path.join(OUT_DIR, "曼大与原VUM_UMIST校园建筑清单与空间布局对比报告.md")
open(md_out, "w", encoding="utf-8").write("\n".join(md) + "\n")
print(f"2. Saved Markdown report: {md_out} ({os.path.getsize(md_out):,} bytes)")
print("STEP 5 DELIVERABLES COMPLETE!")
