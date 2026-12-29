#!/usr/bin/env python3
"""Build:
1. A2 Landscape 3-Page Strict-Scale Vector Atlas -> PDF + 3 x 4K PNGs (via Chrome headless + Ghostscript):
   - 曼大与波士顿双校校园平面地图对比_终版.pdf
   - 曼大与波士顿双校校园平面对比_01_同比例双板块主图.png (strict 1:10,000: 曼大 | 板块：波士顿大学 + 麻省理工学院, 100% true Charles River width)
   - 曼大与波士顿双校校园平面对比_02_BU与MIT核心放大与汇总.png (strict 1:6,000 + 曼大远郊分图 + 三校总表)
   - 曼大与波士顿双校校园平面对比_03_三校全建筑分类索引.png (227-item full three-university visual directory)
2. Interactive Three-University Same-Scale Web Atlas:
   - 曼大与波士顿双校校园平面地图对比_终版.html
"""
import json
import os
import re
import subprocess
from html import escape

BASE = "/Users/zhangqiyue/Desktop/room/boston_manchester_work"
SVG_DIR = os.path.join(BASE, "svgs")
OUT_DIR = "/Users/zhangqiyue/Desktop/room/output/曼大与波士顿双校校园对比_终版"
os.makedirs(OUT_DIR, exist_ok=True)

UOM_SOLO_PATH = "/Users/zhangqiyue/Desktop/room/manchester_merger_work/svgs/svg_uom_solo.svg"
REF_HTML_PATH = "/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与哥伦比亚大学_精修版/曼大与哥大校园平面地图对比_精修版.html"

DATA = json.load(open(os.path.join(BASE, "three_schools_data.json"), encoding="utf-8"))
META = DATA["school_meta"]
MACRO = DATA["macro"]
ITEMS = DATA["items"]

SCHOOL_ORDER = ["UOM", "BU", "MIT"]
CAT_ORDER = ["教学", "科研", "行政", "生活", "体育", "文博", "医疗"]
CAT_META = {
    "教学": ("#2E5E99", "#1C3D66", "教学", "Academic"),
    "科研": ("#1D7E76", "#11524D", "科研", "Research"),
    "行政": ("#C45A3B", "#873822", "行政", "Administration"),
    "生活": ("#D8932F", "#946017", "生活及活动", "Living & Student Life"),
    "体育": ("#5E8F43", "#3B5E28", "体育", "Sports & Athletics"),
    "文博": ("#764F9A", "#4C3068", "图书及文化", "Libraries & Culture"),
    "医疗": ("#BA4472", "#7D284A", "医疗及医学", "Medicine & Health"),
}

# Combined Boston Cluster aggregate metrics
BOS_OWN = MACRO["BU"]["n_own"] + MACRO["MIT"]["n_own"]
BOS_LAND_W = round(MACRO["BU"]["land_w"] + MACRO["MIT"]["land_w"], 2)
BOS_FP_LIST = MACRO["BU"]["fp_list"] + MACRO["MIT"]["fp_list"]
BOS_FP_W = round(BOS_FP_LIST / 1e4, 2)
BOS_GFA = MACRO["BU"]["gfa_tot"] + MACRO["MIT"]["gfa_tot"]
BOS_GFA_W = round(BOS_GFA / 1e4, 2)
BOS_COV = round(BOS_FP_LIST / (BOS_LAND_W * 1e4) * 100, 1)
BOS_FAR = round(BOS_GFA / (BOS_LAND_W * 1e4), 2)
BOS_FLR = round(BOS_GFA / BOS_FP_LIST, 1)

# Load Manchester verbatim SVG and cleanly expand viewBox to 1,640 x 2,100 m
# so it matches BU+MIT's exact 2,100 m height at strict 1:10,000 (zero distortion, zero blank strips!)
SVG_UOM_RAW = open(UOM_SOLO_PATH, encoding="utf-8").read()
SVG_UOM = (
    SVG_UOM_RAW
    .replace('viewBox="-720 -1000 1560 1920"', 'viewBox="-760 -1115 1640 2100"', 1)
    .replace('<rect x="-740" y="-1020" width="1600" height="1960" fill="#F4F1EA"/>',
             '<rect x="-780" y="-1135" width="1680" height="2140" fill="#F4F1EA"/>', 1)
)
assert 'viewBox="-760 -1115 1640 2100"' in SVG_UOM, "Failed to expand Manchester viewBox"

SVG_BOS_10000 = open(os.path.join(SVG_DIR, "svg_bos_10000.svg"), encoding="utf-8").read()
SVG_BU_6000 = open(os.path.join(SVG_DIR, "svg_bu_6000.svg"), encoding="utf-8").read()
SVG_MIT_6000 = open(os.path.join(SVG_DIR, "svg_mit_6000.svg"), encoding="utf-8").read()
OV_BOS = open(os.path.join(SVG_DIR, "ov_BOS_paths.txt"), encoding="utf-8").read()
OV_BU = open(os.path.join(SVG_DIR, "ov_BU_paths.txt"), encoding="utf-8").read()
OV_MIT = open(os.path.join(SVG_DIR, "ov_MIT_paths.txt"), encoding="utf-8").read()

ref_html = open(REF_HTML_PATH, encoding="utf-8").read()
def extract_ref_svg(code):
    m = re.search(rf'<svg[^>]*data-site="{code}"[^>]*>.*?</svg>', ref_html, re.S)
    assert m, f"Missing ref svg {code}"
    return re.sub(r'data-id="w[A-Z]-([A-Z]\d+)"', r'data-id="\1"', m.group(0))

SVG_R = extract_ref_svg("R")
SVG_A = extract_ref_svg("A")
OV_M = re.search(r'<g id="ovBase"[^>]*>(.*?)</g>', ref_html, re.S).group(1)

def ns_svg(svg_str, tag):
    return re.sub(r'id="(ht-[^"]+)"', rf'id="\1-{tag}"', re.sub(r'url\(#(ht-[^)]+)\)', rf'url(#\1-{tag})', svg_str))

# ------------------------------------------------------------------------------
# SCALE BARS & COMPASS SVGs (Strict Physical Millimeters for A2 Print!)
# ------------------------------------------------------------------------------
# 1:10,000 -> 100 m = 10.0 mm -> 0..500 m = 50.0 mm (5 segments x 10.0 mm)
SCALE_BAR_10000 = """<svg width="56mm" height="9mm" viewBox="0 0 56 9">
  <g font-family="Avenir Next, sans-serif" font-size="2.55" fill="#4B5D69" text-anchor="middle" font-weight="600">
    <text x="1.5" y="3.2">0</text><text x="11.5" y="3.2">100</text><text x="21.5" y="3.2">200</text>
    <text x="31.5" y="3.2">300</text><text x="41.5" y="3.2">400</text><text x="51.2" y="3.2">500 m</text>
  </g>
  <rect x="1.5" y="4.8" width="10.0" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="11.5" y="4.8" width="10.0" height="1.7" fill="#FAF8F2" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="21.5" y="4.8" width="10.0" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="31.5" y="4.8" width="10.0" height="1.7" fill="#FAF8F2" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="41.5" y="4.8" width="10.0" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
</svg>"""

# 1:6,000 -> 50 m = 8.333 mm -> 0..300 m = 50.0 mm (6 segments x 8.333 mm)
SCALE_BAR_6000 = """<svg width="56mm" height="9mm" viewBox="0 0 56 9">
  <g font-family="Avenir Next, sans-serif" font-size="2.55" fill="#4B5D69" text-anchor="middle" font-weight="600">
    <text x="1.5" y="3.2">0</text><text x="9.83" y="3.2">50</text><text x="18.17" y="3.2">100</text>
    <text x="26.5" y="3.2">150</text><text x="34.83" y="3.2">200</text><text x="43.17" y="3.2">250</text><text x="51.2" y="3.2">300 m</text>
  </g>
  <rect x="1.5" y="4.8" width="8.333" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="9.833" y="4.8" width="8.333" height="1.7" fill="#FAF8F2" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="18.167" y="4.8" width="8.333" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="26.5" y="4.8" width="8.333" height="1.7" fill="#FAF8F2" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="34.833" y="4.8" width="8.333" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="43.167" y="4.8" width="8.333" height="1.7" fill="#FAF8F2" stroke="#1C2A35" stroke-width="0.22"/>
</svg>"""

NORTH_SVG = """<svg width="8mm" height="11mm" viewBox="0 0 16 22">
  <text x="8" y="5" text-anchor="middle" font-family="Avenir Next, sans-serif" font-size="5" font-weight="700" fill="#1C2A35">N</text>
  <polygon points="8,7 12.2,20 8,17.2 3.8,20" fill="#1C2A35"/>
  <polygon points="8,8.2 11.4,19 8,16.6" fill="#FAF8F2"/>
</svg>"""

def page_header(no, title, scale_sub, scale_big, bar_svg):
    return f"""<header class="p-hd">
      <div class="p-hd-l">
        <div class="p-kicker">COMPARATIVE CAMPUS CARTOGRAPHY · SAME-SCALE THREE-UNIVERSITY ARCHITECTURAL ATLAS</div>
        <div class="p-title-row">
          <h1>{title}</h1>
          <span class="p-vrule"></span>
          <span class="p-schools">曼彻斯特大学（UoM） &nbsp;/&nbsp; 板块：波士顿大学（BU）+ 麻省理工学院（MIT）</span>
        </div>
      </div>
      <div class="p-hd-r">
        <div class="p-scale-lbl"><span>{scale_sub}</span><b>{scale_big}</b></div>
        {bar_svg}
        {NORTH_SVG}
        <div class="p-vrule"></div>
        <div class="p-num"><b>0{no}</b><span>/ 03</span></div>
      </div>
    </header>"""

LEGEND_BAR = """<div class="p-legend">
  <div class="p-leg-l">
    <span><i style="background:#2E5E99"></i><b>教学</b> Academic</span>
    <span><i style="background:#1D7E76"></i><b>科研</b> Research</span>
    <span><i style="background:#C45A3B"></i><b>行政</b> Admin</span>
    <span><i style="background:#D8932F"></i><b>生活及活动</b> Living</span>
    <span><i style="background:#5E8F43"></i><b>体育</b> Sports</span>
    <span><i style="background:#764F9A"></i><b>图书及文化</b> Libraries</span>
    <span><i style="background:#BA4472"></i><b>医疗及医学</b> Medicine</span>
  </div>
  <div class="p-leg-r">
    <span><b class="bdg" style="background:#6B4E91">UoM</b> 曼彻斯特大学</span>
    <span><b class="bdg" style="background:#CC0000">BU</b> 波士顿大学</span>
    <span><b class="bdg" style="background:#0F5A6E">MIT</b> 麻省理工学院</span>
    <span><i class="ht-sw"></i>独立合作科研（Broad/Whitehead/Draper）</span>
    <span><i class="riv-sw"></i>查尔斯河（100%真实河宽未压缩）</span>
  </div>
</div>"""

def grid_frame(cols, rows, w_mm, h_mm, svg_content):
    ch_spans = "".join(f"<span>{c}</span>" for c in cols)
    rv_spans = "".join(f"<span>{r}</span>" for r in rows)
    return f"""<div class="g-wrap" style="width:{w_mm+4.6:.1f}mm;">
      <div class="g-top" style="padding:0 2.3mm;">{ch_spans}</div>
      <div class="g-mid">
        <div class="g-side">{rv_spans}</div>
        <div class="g-box" style="width:{w_mm:.1f}mm;height:{h_mm:.1f}mm;">{svg_content}</div>
        <div class="g-side">{rv_spans}</div>
      </div>
      <div class="g-bot" style="padding:0 2.3mm;">{ch_spans}</div>
    </div>"""

# ==============================================================================
# PAGE 1: STRICT 1:10,000 TWO-PANEL SIDE-BY-SIDE COMPARISON (ZERO RIVER COMPRESSION!)
# Left Panel (曼大): 1,640 × 2,100 m -> 164.0 × 210.0 mm (+4.6mm rails = 168.6mm)
# Right Panel (板块：BU + MIT + full Charles River): 3,860 × 2,100 m -> 386.0 × 210.0 mm (+4.6mm rails = 390.6mm)
# Total = 559.2 mm inside 568 mm usable width (8.8mm center gutter), IDENTICAL 210.0 mm height!
# ==============================================================================
def build_metric_bars_html():
    rows_data = [
        ("曼大 (UoM)", "#6B4E91", MACRO["UOM"]["n_own"], MACRO["UOM"]["land_w"], MACRO["UOM"]["fp_w"], MACRO["UOM"]["gfa_w"], MACRO["UOM"]["cov"], MACRO["UOM"]["far"], MACRO["UOM"]["floors"], False),
        ("波士顿大学 (BU)", "#CC0000", MACRO["BU"]["n_own"], MACRO["BU"]["land_w"], MACRO["BU"]["fp_w"], MACRO["BU"]["gfa_w"], MACRO["BU"]["cov"], MACRO["BU"]["far"], MACRO["BU"]["floors"], False),
        ("麻省理工 (MIT)", "#0F5A6E", MACRO["MIT"]["n_own"], MACRO["MIT"]["land_w"], MACRO["MIT"]["fp_w"], MACRO["MIT"]["gfa_w"], MACRO["MIT"]["cov"], MACRO["MIT"]["far"], MACRO["MIT"]["floors"], False),
        ("板块合计 (BU+MIT)", "#263845", BOS_OWN, BOS_LAND_W, BOS_FP_W, BOS_GFA_W, BOS_COV, BOS_FAR, BOS_FLR, True),
    ]
    max_gfa = BOS_GFA_W
    max_far = max(r[7] for r in rows_data)
    trs = []
    for name, col, n_own, land_w, fp_w, gfa_w, cov, far, flr, is_tot in rows_data:
        w_gfa = max(4, gfa_w / max_gfa * 100)
        w_far = max(6, far / max_far * 100)
        cls = ' class="tot"' if is_tot else ""
        trs.append(f"""<tr{cls}>
          <td><span class="sdot" style="background:{col}"></span><b>{name}</b></td>
          <td class="r">{n_own}</td>
          <td class="r">{land_w:.2f}</td>
          <td class="r">{fp_w:.2f}</td>
          <td><div class="bar-tr"><div class="bar-fi" style="width:{w_gfa:.1f}%;background:{col}"></div><span>{gfa_w:.1f} 万㎡</span></div></td>
          <td class="r">{cov:.1f}%</td>
          <td><div class="bar-tr"><div class="bar-fi" style="width:{w_far:.1f}%;background:{col};opacity:.78"></div><span>{far:.2f}</span></div></td>
          <td class="r">{flr:.1f} 层</td>
        </tr>""")

    # Stacked 7-category mix comparison strip right below macro table!
    mix_rows = []
    for lbl, col, src_cats, tot_fp in [
        ("曼大 UoM", "#6B4E91", MACRO["UOM"]["cats"], MACRO["UOM"]["fp_list"]),
        ("波大 BU",  "#CC0000", MACRO["BU"]["cats"],  MACRO["BU"]["fp_list"]),
        ("麻省 MIT", "#0F5A6E", MACRO["MIT"]["cats"], MACRO["MIT"]["fp_list"]),
        ("板块合计", "#263845", {c: {"fp": MACRO["BU"]["cats"][c]["fp"] + MACRO["MIT"]["cats"][c]["fp"]} for c in CAT_ORDER}, BOS_FP_LIST),
    ]:
        segs = []
        for c in CAT_ORDER:
            pct = src_cats[c]["fp"] / tot_fp * 100.0
            if pct >= 0.4:
                txt = f"{pct:.0f}%" if pct >= 6.8 else ""
                segs.append(f'<div class="stk-seg" style="width:{pct:.2f}%;background:{CAT_META[c][0]}">{txt}</div>')
        mix_rows.append(f'<div class="stk-row"><span class="stk-lbl" style="color:{col}">{lbl}</span><div class="stk-bar">{"".join(segs)}</div></div>')

    return f"""<table class="p1-tbl">
      <thead><tr><th>高校 / 板块</th><th class="r">校有项</th><th class="r">用地(万㎡)</th><th class="r">占地(万㎡)</th><th>估算总建面 GFA 对比</th><th class="r">覆盖率</th><th>估算容积率 FAR</th><th class="r">等效层</th></tr></thead>
      <tbody>{"".join(trs)}</tbody>
    </table>
    <div class="stk-box">
      <div class="stk-hd"><b>七大功能分区建筑基底占比结构对比（%）</b><span>教 / 研 / 行 / 生 / 体 / 文 / 医</span></div>
      {"".join(mix_rows)}
    </div>"""

PAGE1 = f"""<section class="page">
  {page_header(1, "三校校园平面与功能分区同比例对照", "A2 横向原尺寸严格同比例", "1 : 10 000", SCALE_BAR_10000)}
  {LEGEND_BAR}
  <div class="p1-maps">
    <div class="p1-col">
      <div class="m-hd" style="border-bottom-color:#6B4E91">
        <div><b style="color:#6B4E91">曼大 · 曼彻斯特大学</b> <small>UoM</small></div>
        <span>1,640 × 2,100 m · 1:10,000（终版实测）</span>
      </div>
      {grid_frame("ABCD", "123456", 164.0, 210.0, ns_svg(SVG_UOM, "p1"))}
    </div>
    <div class="p1-col">
      <div class="m-hd" style="border-bottom-color:#CC0000">
        <div><b style="color:#CC0000">板块 · 波士顿大学</b> <b style="color:#5D6F7A;font-weight:500">+</b> <b style="color:#0F5A6E">麻省理工学院</b> <small>Boston University + MIT (Charles River Twin-Bank Academic Corridor)</small></div>
        <span>3,860 × 2,100 m · 严格 1:10,000 · 查尔斯河 100% 真实河宽未压缩</span>
      </div>
      {grid_frame("ABCDEFGHIJ", "123456", 386.0, 210.0, ns_svg(SVG_BOS_10000, "p1"))}
    </div>
  </div>
  <div class="p1-bot">
    <div class="p1-cards">
      <div class="p-card" style="border-top-color:#6B4E91">
        <h3>曼大：沿牛津路贯通 2 公里的全科都市单轴</h3>
        <p>市区四片区总用地 <b>89.04 万㎡</b>，清单 84 项基底 <b>22.52 万㎡</b>（总基底 24.71 万㎡，总建面 <b>101.44 万㎡</b>）。建筑覆盖率 27.8%、FAR <b>1.12</b>、等效 4.1 层，七大功能均衡铺开，另设法洛菲尔德宿舍体育飞地。</p>
        <ul class="p-bul">
          <li><b>空间轴心</b>：牛津路南北主廊串联 MECD 工程园、国家石墨烯所、维多利亚四合院与 Stopford 医学区。</li>
          <li><b>结构特征</b>：教研基底达 <b>56.7%</b>、文博 <b>8.9%</b>、医疗 <b>7.5%</b>，三校中用地最舒展且七大功能最均衡。</li>
        </ul>
        <div class="p-kpis"><span><b>89.0 万㎡</b> 校园用地</span><span><b>24.7 万㎡</b> 建筑占地</span><span><b>FAR 1.12</b> · 4.1 层</span></div>
      </div>
      <div class="p-card" style="border-top-color:#CC0000">
        <h3>波士顿大学：2.4 km 极狭带状河滨都市走廊</h3>
        <p>查尔斯河主校区 <b>54.63 万㎡</b>（135 英亩），沿联邦大道东西延展 <b>2.42 公里</b>、南北仅约 300 米。65 项核心校有基底 <b>19.09 万㎡</b>（估算建面 <b>78.75 万㎡</b>，覆盖率 34.9%、FAR <b>1.44</b>）。</p>
        <ul class="p-bul">
          <li><b>空间轴心</b>：北倚湾州路棕石街坊与查尔斯河，中轴以 19 层 CDS 积木塔、17 层法学塔、18 层沃伦三塔垂直突围。</li>
          <li><b>结构特征</b>：西校区连成全美标杆级 NCAA 体育城（体育基底占 <b>18.9%</b>）与 18–26 层高耸学生村；医学院外置南端 BUMC。</li>
        </ul>
        <div class="p-kpis"><span><b>54.6 万㎡</b> 主校用地</span><span><b>19.1 万㎡</b> 核心基底</span><span><b>FAR 1.44</b> · 4.1 层</span></div>
      </div>
      <div class="p-card" style="border-top-color:#0F5A6E">
        <h3>麻省理工：168 英亩高密网格超级理工极核</h3>
        <p>剑桥主校区 <b>67.99 万㎡</b>（168 英亩），75 项校有主体基底高达 <b>29.55 万㎡</b>、总建面 <b>127.96 万㎡</b>（与官方 1,390 万 GSF 误差不足 1%），覆盖率 <b>43.5%</b>、FAR <b>1.88</b> 三校居首。</p>
        <ul class="p-bul">
          <li><b>空间轴心</b>：麻省大道严格分置东西——西侧一线河景全部留给宿舍与体育群，东侧无限长廊直通肯德尔硬科技广场。</li>
          <li><b>结构特征</b>：独立科研基底占 <b>28.7%</b>（8.48 万㎡，含 MIT.nano、核聚变、脑认知与癌症所），另邻 Broad/Whitehead/Draper。</li>
        </ul>
        <div class="p-kpis"><span><b>68.0 万㎡</b> 剑桥用地</span><span><b>29.6 万㎡</b> 校有基底</span><span><b>FAR 1.88</b> · 4.3 层</span></div>
      </div>
    </div>
    <div class="p1-metrics">
      {build_metric_bars_html()}
    </div>
  </div>
  <footer class="p-ft">
    <div><b>同比例与查尔斯河未压缩说明</b> 左右两幅主图严格正北朝上、统一 <b>1 : 10 000</b> 物理比例尺（纵跨均 2,100 m），查尔斯河完全保持 <b>100% 真实地理河宽（未做任何变窄处理）</b>；右侧板块以朱红虚线标示 BU 南岸带状领地、深青虚线标示 MIT 北岸领地，斜线标示肯德尔广场三座独立合作研究所（Broad / Whitehead / Draper）。</div>
    <div><b>资料来源</b> 曼大前次终版实测（2026.10）· BU 官方查尔斯河校图与 IMP · MIT 2026.07 官方校图与索引 · © OpenStreetMap contributors　｜　2026.12.29</div>
  </footer>
</section>"""

# ==============================================================================
# PAGE 2: STRICT 1:6,000 BU & MIT CORE 1.67x ENLARGEMENTS + UOM INSETS + TABLES
# Top: 275.0×205.0 mm (BU 1,650×1,230 m) + 275.0×205.0 mm (MIT 1,650×1,230 m)
# ==============================================================================
cat_rows_p2 = []
for c in CAT_ORDER:
    col = CAT_META[c][0]
    u_d = MACRO["UOM"]["cats"][c]
    b_d = MACRO["BU"]["cats"][c]
    t_d = MACRO["MIT"]["cats"][c]
    bos_c_fp = b_d["fp"] + t_d["fp"]
    bos_c_pct = round(bos_c_fp / BOS_FP_LIST * 100, 1)
    cat_rows_p2.append(f"""<tr>
      <td><i style="background:{col}"></i><b>{CAT_META[c][2]}</b></td>
      <td class="r">{u_d['fp']:,} <small>({u_d['pct']:.1f}%)</small></td>
      <td class="r">{b_d['fp']:,} <small>({b_d['pct']:.1f}%)</small></td>
      <td class="r">{t_d['fp']:,} <small>({t_d['pct']:.1f}%)</small></td>
      <td class="r"><b>{bos_c_fp:,}</b> <small>({bos_c_pct:.1f}%)</small></td>
    </tr>""")
cat_rows_p2.append(f"""<tr class="tot">
  <td><b>校有主体合计</b></td>
  <td class="r"><b>{MACRO['UOM']['fp_list']:,}</b></td>
  <td class="r"><b>{MACRO['BU']['fp_list']:,}</b></td>
  <td class="r"><b>{MACRO['MIT']['fp_list']:,}</b></td>
  <td class="r"><b>{BOS_FP_LIST:,}</b></td>
</tr>""")

macro_rows_p2 = [
    ("曼大 (UoM)", "#6B4E91", MACRO["UOM"]["land_w"], MACRO["UOM"]["fp_w"], MACRO["UOM"]["gfa_w"], MACRO["UOM"]["cov"], MACRO["UOM"]["far"], MACRO["UOM"]["floors"], "都市单轴全科廊道", False),
    ("波士顿大学 (BU)", "#CC0000", MACRO["BU"]["land_w"], MACRO["BU"]["fp_w"], MACRO["BU"]["gfa_w"], MACRO["BU"]["cov"], MACRO["BU"]["far"], MACRO["BU"]["floors"], "2.4km带状河岸+体育城", False),
    ("麻省理工 (MIT)", "#0F5A6E", MACRO["MIT"]["land_w"], MACRO["MIT"]["fp_w"], MACRO["MIT"]["gfa_w"], MACRO["MIT"]["cov"], MACRO["MIT"]["far"], MACRO["MIT"]["floors"], "高密网格+无限长廊核", False),
    ("板块合计 (BU+MIT)", "#263845", BOS_LAND_W, BOS_FP_W, BOS_GFA_W, BOS_COV, BOS_FAR, BOS_FLR, "查尔斯河双岸超级廊", True),
]
macro_trs_p2 = []
for nm, col, lw, fw, gw, cov, far, flr, para, is_t in macro_rows_p2:
    cls = ' class="tot"' if is_t else ""
    macro_trs_p2.append(f"""<tr{cls}>
      <td><span class="sdot" style="background:{col}"></span><b>{nm}</b></td>
      <td class="r">{lw:.2f}</td>
      <td class="r">{fw:.2f}</td>
      <td class="r">{gw:.1f}</td>
      <td class="r">{cov:.1f}%</td>
      <td class="r"><b>{far:.2f}</b></td>
      <td class="r">{flr:.1f}层</td>
      <td>{para}</td>
    </tr>""")

PAGE2 = f"""<section class="page">
  {page_header(2, "波士顿大学与麻省理工核心 1.67× 详图、曼大飞地与三校汇总总表", "核心详图 1.67× 放大", "1 : 6 000", SCALE_BAR_6000)}
  {LEGEND_BAR}
  <div class="p2-top">
    <div class="p2-det">
      <div class="m-hd" style="border-bottom-color:#CC0000">
        <div><b style="color:#CC0000">波士顿大学核心详图 · 查尔斯河主轴（1.67× 放大）</b> <small>Agganis/FitRec · CFA/GSU/法学塔 · CDS积木塔/Warren/光子学 · Questrom</small></div>
        <span>1,650 × 1,230 m · 严格 1 : 6 000</span>
      </div>
      {grid_frame("ABCDEF", "1234", 275.0, 205.0, ns_svg(SVG_BU_6000, "p2"))}
    </div>
    <div class="p2-det">
      <div class="m-hd" style="border-bottom-color:#0F5A6E">
        <div><b style="color:#0F5A6E">麻省理工学院核心详图 · 剑桥主校区与肯德尔广场（1.67× 放大）</b> <small>西区滨河宿舍/体育群 · 无限长廊主楼 · Stata/MIT.nano/45/46 · 肯德尔/斯隆</small></div>
        <span>1,650 × 1,230 m · 严格 1 : 6 000</span>
      </div>
      {grid_frame("ABCDEF", "1234", 275.0, 205.0, ns_svg(SVG_MIT_6000, "p2"))}
    </div>
  </div>
  <div class="p2-bot">
    <div class="p2-insets">
      <div class="sub-hd"><b>曼大两处远郊飞地（沿用终版）</b><span>同比例补充</span></div>
      <div class="ins-pair">
        <div class="ins-box">
          <div class="ins-t">丁斯盖特 · 约翰·赖兰兹馆 (M83)</div>
          <div class="ins-svg">{ns_svg(SVG_R, "p2")}</div>
          <div class="ins-cap">距牛津路主馆 2.0 km · 特藏图书馆约 1,150 ㎡</div>
        </div>
        <div class="ins-box">
          <div class="ins-t">法洛菲尔德 · 阿米蒂奇体育/宿舍 (M84)</div>
          <div class="ins-svg">{ns_svg(SVG_A, "p2")}</div>
          <div class="ins-cap">距主馆 2.8 km · 28.9 万㎡ 宿舍与室外球场群</div>
        </div>
      </div>
    </div>
    <div class="p2-tblbox">
      <div class="sub-hd"><b>三校七大功能分区建筑占地与占比对比</b><span>单位：㎡（校有主体 · WGS84 开放图估算）</span></div>
      <table class="mini-tbl">
        <thead><tr><th>功能分区</th><th class="r">曼大 (UoM)</th><th class="r">波大 (BU)</th><th class="r">麻省 (MIT)</th><th class="r">板块合计 (BU+MIT)</th></tr></thead>
        <tbody>{"".join(cat_rows_p2)}</tbody>
      </table>
      <div class="t-foot">注：BU 医学院位于 3.5 km 外南端医学分校（BUMC），主校区医疗基底为 0 ㎡；MIT 另毗邻 Broad、Whitehead、Draper 三大独立合作研究所（合计基底 16,790 ㎡，斜线标示，未计入 MIT 校有主体）。</div>
    </div>
    <div class="p2-tblbox">
      <div class="sub-hd"><b>三校与板块宏观用地、建面及密度总览</b><span>单位：万㎡（官方净用地口径）</span></div>
      <table class="mini-tbl">
        <thead><tr><th>高校 / 板块</th><th class="r">用地</th><th class="r">占地</th><th class="r">GFA</th><th class="r">覆盖率</th><th class="r">FAR</th><th class="r">层数</th><th>空间形态范式</th></tr></thead>
        <tbody>{"".join(macro_trs_p2)}</tbody>
      </table>
      <div class="t-foot">官方总量核验：曼大 HESA GIA 逾 88.7 万㎡；BU 查尔斯河主校区官方总建面约 1,260 万 GSF（含 ~150 栋小型棕石，本清单 65 项主力楼覆盖约 67%）；MIT 官方 1,390 万 GSF（129.1 万㎡），本清单 75 项估算 <b>127.96 万㎡</b> 误差不足 1%！</div>
    </div>
  </div>
  <footer class="p-ft">
    <div><b>详图阅读指引</b> 第 02 页两幅波士顿核心详图严格按 <b>1 : 6 000</b>（主图 1.67 倍）同比例并列，左图完整展示 BU 从西区 Agganis/FitRec 经 BU 桥（含北岸 DeWolfe 赛艇馆）至 Questrom 商学院的核心主轴，右图完整展现 MIT 从西区 Simmons/Briggs 经无限长廊至肯德尔广场与斯隆商学院的全部建筑编号。</div>
    <div>第 02 / 03 页 · 完整三校 227 项全建筑分类网格索引见第 03 页　｜　2026.12.29</div>
  </footer>
</section>"""

# ==============================================================================
# PAGE 3: FULL 227-BUILDING THREE-UNIVERSITY DIRECTORY & GRID INDEX
# UoM (84 -> 3 cols x 28), BU (65 -> 2 cols x 33), MIT (78 -> 3 cols x 26)
# ==============================================================================
def build_index_rows(items_list, show_cn=True):
    out = []
    for r in items_list:
        col = CAT_META[r["cat"]][0]
        if not show_cn:
            nm = r["name"]
        else:
            cn = r["name_cn"]
            code = r.get("num", "")
            nm = f"{cn}（{code}）" if code and code not in cn and len(cn) <= 16 else cn
        cell = r.get("cell", "—")
        fp = f"约{r['val']:,}"
        out.append(f'<div class="ix-row"><i class="ix-sw" style="background:{col}"></i><span class="ix-id">{r["id"]}</span><span class="ix-nm">{escape(nm)}</span><span class="ix-fp">{fp}</span><span class="ix-cl">{escape(cell)}</span></div>')
    return out

def chunk_cols(rows, ncols):
    per = (len(rows) + ncols - 1) // ncols
    cols = []
    for i in range(ncols):
        sl = rows[i*per:(i+1)*per]
        cols.append(f'<div class="ix-col">{"".join(sl)}</div>')
    return "".join(cols)

uom_ix = build_index_rows([x for x in ITEMS if x["school"] == "UOM"], show_cn=False)
bu_ix = build_index_rows([x for x in ITEMS if x["school"] == "BU"], show_cn=True)
mit_ix = build_index_rows([x for x in ITEMS if x["school"] == "MIT"], show_cn=True)

PAGE3 = f"""<section class="page">
  {page_header(3, "三校全量 227 项主要建筑分类、占地估算与网格索引", "完整图幅目录索引", "227 项", SCALE_BAR_10000)}
  {LEGEND_BAR}
  <div class="p3-grid">
    <div class="p3-sec">
      <div class="ix-hd" style="border-bottom-color:#6B4E91"><b style="color:#6B4E91">曼大 · 曼彻斯特大学（M01–M84，共 84 项 · 约 225,180 ㎡）</b><span>沿用终版实测 · 单位 ㎡</span></div>
      <div class="ix-cols-3">{chunk_cols(uom_ix, 3)}</div>
    </div>
    <div class="p3-sec">
      <div class="ix-hd" style="border-bottom-color:#CC0000"><b style="color:#CC0000">板块 · 波士顿大学（B01–B65，共 65 项 · 约 190,900 ㎡）</b><span>单位 ㎡ · 网格</span></div>
      <div class="ix-cols-2">{chunk_cols(bu_ix, 2)}</div>
    </div>
    <div class="p3-sec">
      <div class="ix-hd" style="border-bottom-color:#0F5A6E"><b style="color:#0F5A6E">板块 · 麻省理工学院（T01–T75 校有约 295,540 ㎡；T76–T78 合作所）</b><span>2026 校图 · 网格</span></div>
      <div class="ix-cols-3">{chunk_cols(mit_ix, 3)}</div>
    </div>
  </div>
  <footer class="p-ft">
    <div><b>索引与口径说明</b> 本索引涵盖三校全部 227 项（224 项现用校有主体 + 3 项肯德尔广场独立合作研究所 Broad/Whitehead/Draper），占地面积均为 WGS84 闭合轮廓实测估算值（取整至 10 ㎡，261 个多边形经零重叠校验）；完整中英文名、具体用途、估算层数与官方 GSF/GFA 核验详载于配套 Excel 数据簿与 Markdown 报告。</div>
    <div>第 03 / 03 页 · 曼彻斯特大学与波士顿双校（BU+MIT）校园空间布局终版图集　｜　2026.12.29</div>
  </footer>
</section>"""

A2_HTML = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>曼彻斯特大学与板块（波士顿大学 + 麻省理工学院）校园平面地图对比 · A2 终版图册</title>
<style>
@page {{ size: 594mm 420mm; margin: 0; }}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; padding: 0; background: #F6F3EC; color: #1C2A35; font-family: "PingFang SC", "Hiragino Sans GB", "Avenir Next", -apple-system, sans-serif; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
.page {{ width: 594mm; height: 420mm; padding: 10mm 13mm 9mm; background: #F6F3EC; display: flex; flex-direction: column; page-break-after: always; overflow: hidden; }}
.page:last-child {{ page-break-after: auto; }}

.p-hd {{ display: flex; justify-content: space-between; align-items: flex-end; border-bottom: 0.6mm solid #1C2A35; padding-bottom: 2.2mm; }}
.p-kicker {{ font-family: "Avenir Next", sans-serif; font-size: 2.65mm; letter-spacing: 0.14em; font-weight: 700; color: #5A6B76; margin-bottom: 0.8mm; }}
.p-title-row {{ display: flex; align-items: baseline; gap: 3.5mm; }}
.p-title-row h1 {{ margin: 0; font-size: 7.4mm; font-weight: 700; letter-spacing: -0.01em; line-height: 1.08; }}
.p-vrule {{ width: 0.35mm; height: 6.2mm; background: #B8B1A3; display: inline-block; align-self: center; }}
.p-schools {{ font-size: 4.0mm; color: #4A5C68; font-weight: 500; }}
.p-hd-r {{ display: flex; align-items: center; gap: 4mm; }}
.p-scale-lbl {{ text-align: right; line-height: 1.1; }}
.p-scale-lbl span {{ display: block; font-size: 2.35mm; color: #6C7D87; }}
.p-scale-lbl b {{ font-family: "Avenir Next", sans-serif; font-size: 5.2mm; font-weight: 700; }}
.p-num {{ font-family: "Avenir Next", sans-serif; display: flex; align-items: baseline; gap: 0.6mm; }}
.p-num b {{ font-size: 7.2mm; font-weight: 700; color: #1C2A35; }}
.p-num span {{ font-size: 3.2mm; color: #7C8B94; }}

.p-legend {{ display: flex; justify-content: space-between; align-items: center; padding: 2.0mm 0; border-bottom: 0.25mm solid #CFC8BA; font-size: 2.65mm; color: #364A57; }}
.p-leg-l, .p-leg-r {{ display: flex; align-items: center; gap: 3.6mm; flex-wrap: nowrap; }}
.p-leg-l span, .p-leg-r span {{ display: inline-flex; align-items: center; gap: 1.1mm; white-space: nowrap; }}
.p-leg-l i {{ width: 3.0mm; height: 3.0mm; border-radius: 0.5mm; display: inline-block; }}
.bdg {{ display: inline-block; padding: 0.2mm 1.3mm; border-radius: 0.6mm; color: #FFF; font-family: "Avenir Next", sans-serif; font-size: 2.15mm; font-weight: 700; }}
.ht-sw {{ width: 3.4mm; height: 3.0mm; border-radius: 0.5mm; display: inline-block; border: 0.25mm solid #11524D; background: repeating-linear-gradient(45deg, #1D7E76, #1D7E76 0.8mm, #FAF8F2 0.8mm, #FAF8F2 1.5mm); }}
.riv-sw {{ width: 3.6mm; height: 2.8mm; border-radius: 0.5mm; display: inline-block; background: #B5D4E0; border: 0.25mm solid #7FA9BC; }}

.m-hd {{ display: flex; justify-content: space-between; align-items: baseline; border-bottom: 0.55mm solid #1C2A35; padding-bottom: 1.0mm; margin-bottom: 1.1mm; }}
.m-hd b {{ font-size: 3.85mm; font-weight: 700; }}
.m-hd small {{ font-family: "Avenir Next", sans-serif; font-size: 2.55mm; color: #647682; margin-left: 1.2mm; }}
.m-hd span {{ font-size: 2.45mm; color: #5D6F7A; font-weight: 500; }}

.g-wrap {{ display: flex; flex-direction: column; }}
.g-top, .g-bot {{ display: flex; justify-content: space-around; font-family: "Avenir Next", sans-serif; font-size: 2.1mm; font-weight: 600; color: #6E7E88; line-height: 2.8mm; }}
.g-mid {{ display: flex; align-items: stretch; }}
.g-side {{ width: 2.3mm; display: flex; flex-direction: column; justify-content: space-around; align-items: center; font-family: "Avenir Next", sans-serif; font-size: 2.1mm; font-weight: 600; color: #6E7E88; }}
.g-box {{ overflow: hidden; border: 0.28mm solid #9E978B; background: #F4F1EA; flex: none; }}
.g-box svg {{ width: 100%; height: 100%; display: block; }}

/* PAGE 1 LAYOUT (maps = 210mm tall -> generous 130mm bottom analytical dashboard!) */
.p1-maps {{ display: flex; justify-content: space-between; align-items: flex-start; margin-top: 2.6mm; }}
.p1-col {{ display: flex; flex-direction: column; }}
.p1-bot {{ display: grid; grid-template-columns: 1.32fr 1fr; gap: 5.5mm; margin-top: 5.5mm; flex: 1; align-items: stretch; }}
.p1-cards {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 4.2mm; height: 100%; }}
.p-card {{ background: #FCFBF7; border: 0.25mm solid #D6CFC2; border-top: 1.0mm solid #1C2A35; border-radius: 1.0mm; padding: 5.2mm 4.6mm 4.4mm; display: flex; flex-direction: column; justify-content: space-between; }}
.p-card h3 {{ margin: 0 0 2.6mm; font-size: 3.9mm; font-weight: 700; color: #1C2A35; line-height: 1.3; }}
.p-card p {{ margin: 0 0 2.8mm; font-size: 3.0mm; line-height: 1.62; color: #364955; }}
.p-bul {{ margin: 0; padding: 2.6mm 0 0 3.6mm; border-top: 0.2mm dashed #DDD6C8; flex: 1; display: flex; flex-direction: column; gap: 2.2mm; font-size: 2.82mm; line-height: 1.56; color: #3E525E; }}
.p-bul li b {{ color: #1C2A35; }}
.p-kpis {{ display: flex; justify-content: space-between; gap: 2mm; margin-top: 3.6mm; padding-top: 2.8mm; border-top: 0.25mm solid #E1DACD; font-size: 2.7mm; color: #546672; }}
.p-kpis b {{ color: #1C2A35; font-size: 2.95mm; }}
.p1-metrics {{ background: #FCFBF7; border: 0.25mm solid #D6CFC2; border-radius: 1.0mm; padding: 4.5mm 4.8mm; height: 100%; display: flex; flex-direction: column; justify-content: space-between; gap: 3.8mm; }}

.p1-tbl {{ width: 100%; border-collapse: collapse; font-size: 3.0mm; }}
.p1-tbl th {{ background: #EFECE3; border-top: 0.4mm solid #1C2A35; border-bottom: 0.28mm solid #BDB6A8; padding: 3.0mm 1.8mm; text-align: left; font-weight: 700; color: #263845; white-space: nowrap; }}
.p1-tbl td {{ border-bottom: 0.18mm solid #E5DFD3; padding: 3.8mm 1.8mm; color: #2C3F4C; white-space: nowrap; }}
.p1-tbl tr.tot td {{ background: #F2EFE7; border-top: 0.25mm solid #B8B1A3; border-bottom: 0.35mm solid #8E999E; color: #1C2A35; }}
.p1-tbl .r {{ text-align: right; font-variant-numeric: tabular-nums; }}
.sdot {{ width: 2.4mm; height: 2.4mm; border-radius: 50%; display: inline-block; margin-right: 1.3mm; vertical-align: -0.25mm; }}
.bar-tr {{ display: flex; align-items: center; gap: 1.5mm; min-width: 28mm; }}
.bar-fi {{ height: 2.8mm; border-radius: 0.4mm; flex: none; max-width: 18mm; }}
.bar-tr span {{ font-size: 2.55mm; color: #364A57; font-weight: 600; }}

.stk-box {{ border-top: 0.28mm solid #DDD6C8; padding-top: 3.2mm; display: flex; flex-direction: column; gap: 2.3mm; }}
.stk-hd {{ display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 0.8mm; }}
.stk-hd b {{ font-size: 3.0mm; color: #1C2A35; }}
.stk-hd span {{ font-size: 2.4mm; color: #647682; }}
.stk-row {{ display: flex; align-items: center; gap: 2.4mm; }}
.stk-lbl {{ width: 16mm; font-size: 2.65mm; font-weight: 700; flex: none; white-space: nowrap; }}
.stk-bar {{ flex: 1; height: 5.0mm; display: flex; border-radius: 0.6mm; overflow: hidden; border: 0.18mm solid #C5BEB0; }}
.stk-seg {{ height: 100%; display: flex; align-items: center; justify-content: center; font-family: "Avenir Next", sans-serif; font-size: 2.2mm; font-weight: 700; color: #FFFFFF; }}

/* PAGE 2 LAYOUT */
.p2-top {{ display: flex; justify-content: space-between; align-items: flex-start; margin-top: 2.8mm; }}
.p2-det {{ display: flex; flex-direction: column; }}
.p2-bot {{ display: grid; grid-template-columns: 1.00fr 1.22fr 1.14fr; gap: 5.5mm; margin-top: 5.2mm; flex: 1; align-items: stretch; }}
.sub-hd {{ display: flex; justify-content: space-between; align-items: baseline; border-bottom: 0.45mm solid #1C2A35; padding-bottom: 1.4mm; margin-bottom: 2.8mm; }}
.sub-hd b {{ font-size: 3.7mm; }}
.sub-hd span {{ font-size: 2.55mm; color: #647682; }}
.ins-pair {{ display: grid; grid-template-columns: 1fr 1fr; gap: 3.4mm; }}
.ins-box {{ background: #FCFBF7; border: 0.22mm solid #D6CFC2; border-radius: 0.8mm; padding: 2.4mm; display: flex; flex-direction: column; }}
.ins-t {{ font-size: 2.75mm; font-weight: 700; color: #1C2A35; margin-bottom: 1.6mm; }}
.ins-svg {{ width: 100%; height: 82mm; border: 0.2mm solid #B5AEA1; overflow: hidden; background: #F4F1EA; }}
.ins-svg svg {{ width: 100%; height: 100%; display: block; }}
.ins-cap {{ font-size: 2.45mm; color: #5B6D78; margin-top: 1.8mm; }}

.mini-tbl {{ width: 100%; border-collapse: collapse; font-size: 2.82mm; }}
.mini-tbl th {{ background: #ECE8DE; border-top: 0.35mm solid #1C2A35; border-bottom: 0.25mm solid #B8B1A3; padding: 2.9mm 1.6mm; text-align: left; font-weight: 700; color: #263845; white-space: nowrap; }}
.mini-tbl td {{ border-bottom: 0.16mm solid #E3DDD0; padding: 3.25mm 1.6mm; color: #324653; white-space: nowrap; }}
.mini-tbl tr.tot td {{ background: #F2EFE7; border-top: 0.25mm solid #B8B1A3; border-bottom: 0.35mm solid #8E999E; color: #1C2A35; }}
.mini-tbl .r {{ text-align: right; font-variant-numeric: tabular-nums; }}
.mini-tbl small {{ color: #6F808A; font-size: 2.35mm; }}
.mini-tbl i {{ width: 2.5mm; height: 2.5mm; border-radius: 0.4mm; display: inline-block; vertical-align: -0.25mm; margin-right: 1.2mm; }}
.t-foot {{ font-size: 2.65mm; color: #4A5C68; margin-top: 3.4mm; line-height: 1.65; background: #FCFBF7; border: 0.2mm solid #DDD6C8; border-radius: 0.8mm; padding: 2.6mm 3.0mm; }}

/* PAGE 3 LAYOUT (8 columns total: 3 UoM + 2 BU + 3 MIT -> max 33 rows/col!) */
.p3-grid {{ display: grid; grid-template-columns: minmax(0, 1.24fr) minmax(0, 0.92fr) minmax(0, 1.24fr); gap: 5.2mm; margin-top: 3.8mm; flex: 1; overflow: hidden; }}
.p3-sec {{ display: flex; flex-direction: column; min-width: 0; overflow: hidden; }}
.ix-hd {{ display: flex; justify-content: space-between; align-items: baseline; border-bottom: 0.55mm solid #1C2A35; padding-bottom: 1.4mm; margin-bottom: 2.4mm; gap: 2mm; }}
.ix-hd b {{ font-size: 3.55mm; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.ix-hd span {{ font-size: 2.5mm; color: #647682; flex: none; }}
.ix-cols-3 {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 3.2mm; }}
.ix-cols-2 {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 3.6mm; }}
.ix-col {{ min-width: 0; overflow: hidden; }}
.ix-row {{ display: flex; align-items: center; gap: 1.2mm; font-size: 2.82mm; line-height: 10.1mm; border-bottom: 0.16mm solid #E3DDD0; color: #243642; min-width: 0; }}
.ix-sw {{ width: 2.4mm; height: 2.4mm; border-radius: 0.4mm; flex: none; }}
.ix-id {{ font-family: "Avenir Next", sans-serif; font-weight: 700; color: #5A6B76; width: 7.4mm; flex: none; font-size: 2.55mm; }}
.ix-nm {{ flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.ix-fp {{ font-family: "Avenir Next", "PingFang SC", sans-serif; color: #526470; font-size: 2.48mm; flex: none; width: 14.2mm; text-align: right; }}
.ix-cl {{ font-family: "Avenir Next", "PingFang SC", sans-serif; font-weight: 700; color: #2E5E99; font-size: 2.48mm; flex: none; width: 8.8mm; text-align: right; white-space: nowrap; }}

.p-ft {{ display: flex; justify-content: space-between; align-items: baseline; gap: 8mm; border-top: 0.3mm solid #BDB6A8; padding-top: 1.6mm; margin-top: 2.4mm; font-size: 2.32mm; color: #5A6C77; }}
</style>
</head>
<body>
{PAGE1}
{PAGE2}
{PAGE3}
</body>
</html>"""

a2_html_path = os.path.join(BASE, "a2_atlas_3p.html")
with open(a2_html_path, "w", encoding="utf-8") as f:
    f.write(A2_HTML)
print(f"Saved A2 print HTML: {a2_html_path} ({os.path.getsize(a2_html_path):,} bytes)")

# Render A2 3-page vector PDF via Chrome headless + 3 x 4K PNGs via Ghostscript!
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
pdf_out = os.path.join(OUT_DIR, "曼大与波士顿双校校园平面地图对比_终版.pdf")
subprocess.run([
    CHROME, "--headless=new", "--disable-gpu", "--no-sandbox",
    "--user-data-dir=/tmp/chrome_bos_atlas",
    "--print-to-pdf-no-header",
    f"--print-to-pdf={pdf_out}",
    f"file://{a2_html_path}"
], check=True, capture_output=True)
print(f"Rendered A2 3-page PDF: {pdf_out} ({os.path.getsize(pdf_out):,} bytes)")

png_files = [
    (1, os.path.join(OUT_DIR, "曼大与波士顿双校校园平面对比_01_同比例双板块主图.png")),
    (2, os.path.join(OUT_DIR, "曼大与波士顿双校校园平面对比_02_BU与MIT核心放大与汇总.png")),
    (3, os.path.join(OUT_DIR, "曼大与波士顿双校校园平面对比_03_三校全建筑分类索引.png")),
]
for pno, png_dest in png_files:
    subprocess.run([
        "/usr/local/bin/gs", "-q", "-dSAFER", "-dBATCH", "-dNOPAUSE",
        "-sDEVICE=png16m", "-r180", "-dTextAlphaBits=4", "-dGraphicsAlphaBits=4",
        f"-dFirstPage={pno}", f"-dLastPage={pno}",
        f"-sOutputFile={png_dest}", pdf_out
    ], check=True)
    print(f"Rendered Page {pno} 4K PNG: {png_dest} ({os.path.getsize(png_dest):,} bytes)")

# ==============================================================================
# DELIVERABLE 2: INTERACTIVE THREE-UNIVERSITY SAME-SCALE WEB ATLAS (.html)
# ==============================================================================
WEB_ITEMS_JSON = json.dumps([
    {
        "id": x["id"], "school": x["school"], "panel": META[x["school"]]["panel"],
        "sname": META[x["school"]]["short"], "scol": META[x["school"]]["color"],
        "num": x.get("num", ""), "cell": x.get("cell", ""), "area": x.get("area", ""),
        "cat": x["cat"], "catl": CAT_META[x["cat"]][2], "catc": CAT_META[x["cat"]][0],
        "name": x["name"], "cn": x.get("name_cn", x["name"]),
        "uses": x["uses"], "val": x["val"], "fbasis": x.get("fbasis", "开放图估算"),
        "floors": x.get("floors", ""), "gfa": x.get("gfa"), "gfabasis": x.get("gfabasis", ""),
        "partner": bool(x.get("partner")),
    }
    for x in ITEMS
], ensure_ascii=False)

OV_SVG_HTML = f"""<svg id="ovSvg" viewBox="-2000 -1160 4000 2320" fill-rule="evenodd" stroke-linejoin="round">
<defs><pattern id="ovGrid" width="200" height="200" patternUnits="userSpaceOnUse"><path d="M200 0H0V200" fill="none" stroke="#C5BEB0" stroke-width="1.4" opacity="0.55"/></pattern></defs>
<rect x="-2000" y="-1160" width="4000" height="2320" fill="#F4F1EA"/>
<rect x="-1920" y="-1100" width="3840" height="2200" fill="url(#ovGrid)" stroke="#B7B0A1" stroke-width="2.2"/>
<line x1="-1920" y1="0" x2="1920" y2="0" stroke="#9EA6AC" stroke-width="1.6" stroke-dasharray="10,8"/>
<line x1="0" y1="-1100" x2="0" y2="1100" stroke="#9EA6AC" stroke-width="1.6" stroke-dasharray="10,8"/>
<g id="ovUom" opacity="0.80">{OV_M}</g>
<g id="ovBOS" opacity="0.86" transform="translate(0,0)" style="cursor:grab">{OV_BOS}</g>
<g id="ovBU" opacity="0.86" transform="translate(-380,320)" style="cursor:grab;display:none">{OV_BU}</g>
<g id="ovMIT" opacity="0.88" transform="translate(360,-240)" style="cursor:grab;display:none">{OV_MIT}</g>
</svg>"""

school_chips = f'<button class="chip on" data-sch="ALL">全部三校 ({len(ITEMS)})</button>' + "".join(
    f'<button class="chip" data-sch="{sk}"><i style="background:{META[sk]["color"]}"></i>{META[sk]["short"]} ({MACRO[sk]["n_all"]})</button>'
    for sk in SCHOOL_ORDER
)
cat_chips = '<button class="chip on" data-cat="ALL">全部七类功能</button>' + "".join(
    f'<button class="chip" data-cat="{c}"><i style="background:{CAT_META[c][0]}"></i>{CAT_META[c][2]}</button>'
    for c in CAT_ORDER
)

kpi_cards_list = [
    ("曼大 (UoM)", "曼大", "#6B4E91", MACRO["UOM"]["land_w"], MACRO["UOM"]["fp_w"], MACRO["UOM"]["gfa_w"], MACRO["UOM"]["cov"], MACRO["UOM"]["far"]),
    ("波士顿大学 (BU)", "板块 · 查尔斯河南岸", "#CC0000", MACRO["BU"]["land_w"], MACRO["BU"]["fp_w"], MACRO["BU"]["gfa_w"], MACRO["BU"]["cov"], MACRO["BU"]["far"]),
    ("麻省理工 (MIT)", "板块 · 查尔斯河北岸", "#0F5A6E", MACRO["MIT"]["land_w"], MACRO["MIT"]["fp_w"], MACRO["MIT"]["gfa_w"], MACRO["MIT"]["cov"], MACRO["MIT"]["far"]),
    ("板块合计 (BU+MIT)", "双岸完整未压缩", "#263845", BOS_LAND_W, BOS_FP_W, BOS_GFA_W, BOS_COV, BOS_FAR),
]
kpi_cards_html = "".join(
    f"""<div class="kpi" style="border-top:3px solid {col}">
      <div class="kpi-top"><b>{nm}</b><span>{sub}</span></div>
      <div class="kpi-nums">
        <div><small>校园用地</small><b>{lw:.2f} 万㎡</b></div>
        <div><small>建筑基底</small><b>{fw:.2f} 万㎡</b></div>
        <div><small>估算GFA</small><b>{gw:.1f} 万㎡</b></div>
        <div><small>覆盖 / FAR</small><b>{cov:.1f}% / {far:.2f}</b></div>
      </div>
    </div>"""
    for nm, sub, col, lw, fw, gw, cov, far in kpi_cards_list
)

WEB_HTML = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>三校校园平面地图同比例交互图集 · 曼彻斯特大学 / 板块（波士顿大学 + 麻省理工学院）</title>
<style>
:root {{
  --paper: #F6F3EC; --card: #FCFBF7; --surf: #EFECE3;
  --ink: #1C2A35; --sub: #4B5D69; --muted: #6C7D87; --rule: #D3CCC0;
}}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; background: var(--paper); color: var(--ink); font: 14px/1.5 "PingFang SC", "Hiragino Sans GB", "Avenir Next", -apple-system, sans-serif; }}
button, input, select {{ font: inherit; color: inherit; }}

.top {{ background: var(--card); border-bottom: 1px solid var(--rule); padding: 16px 24px 14px; }}
.top-in {{ max-width: 1720px; margin: 0 auto; }}
.kicker {{ font-size: 11px; letter-spacing: .12em; font-weight: 700; color: var(--muted); text-transform: uppercase; }}
.top h1 {{ margin: 3px 0 4px; font-size: 22px; font-weight: 700; }}
.top p {{ margin: 0; color: var(--sub); font-size: 13px; }}
.kpis {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-top: 12px; }}
.kpi {{ background: var(--paper); border: 1px solid var(--rule); border-radius: 6px; padding: 9px 12px; }}
.kpi-top {{ display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 6px; }}
.kpi-top b {{ font-size: 13.5px; }}
.kpi-top span {{ font-size: 11px; color: var(--muted); }}
.kpi-nums {{ display: grid; grid-template-columns: 1fr 1fr; gap: 4px 10px; }}
.kpi-nums small {{ display: block; font-size: 10.5px; color: var(--muted); }}
.kpi-nums b {{ font-size: 12.5px; font-variant-numeric: tabular-nums; }}

.bar {{ position: sticky; top: 0; z-index: 30; background: rgba(252,251,247,.96); backdrop-filter: blur(8px); border-bottom: 1px solid var(--rule); padding: 10px 24px; }}
.bar-in {{ max-width: 1720px; margin: 0 auto; display: flex; flex-direction: column; gap: 8px; }}
.row {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; justify-content: space-between; }}
.tabs, .chips {{ display: flex; gap: 6px; flex-wrap: wrap; align-items: center; }}
.tab {{ padding: 6px 13px; border: 1px solid var(--rule); background: var(--paper); border-radius: 6px; cursor: pointer; font-size: 13px; font-weight: 600; }}
.tab.on {{ background: var(--ink); color: #FAF8F2; border-color: var(--ink); }}
.chip {{ display: inline-flex; align-items: center; gap: 5px; padding: 4px 10px; border: 1px solid var(--rule); background: #FFF; border-radius: 999px; cursor: pointer; font-size: 12px; font-weight: 500; }}
.chip i {{ width: 9px; height: 9px; border-radius: 2px; display: inline-block; }}
.chip.on {{ background: #263845; color: #FFF; border-color: #263845; }}
.zoom-ctl {{ display: flex; align-items: center; gap: 8px; font-size: 12px; color: var(--sub); }}
.zoom-ctl input[type=range] {{ width: 120px; accent-color: #2E5E99; }}

.main {{ max-width: 1720px; margin: 16px auto; padding: 0 24px 40px; }}
.view {{ display: none; }}
.view.on {{ display: block; }}

/* Strict proportional side-by-side 2-panel CSS grid: 1640 : 3860 -> exact same 1:10,000 scale! */
.bi-grid {{ display: grid; grid-template-columns: 1640fr 3860fr; gap: 14px; align-items: start; }}
.duo-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; align-items: start; }}
.panel {{ background: var(--card); border: 1px solid var(--rule); border-radius: 8px; overflow: hidden; box-shadow: 0 4px 18px rgba(24,38,48,.06); }}
.panel-hd {{ padding: 9px 12px; border-bottom: 2px solid var(--ink); display: flex; justify-content: space-between; align-items: baseline; background: #FAF8F3; }}
.panel-hd b {{ font-size: 14px; }}
.panel-hd span {{ font-size: 11px; color: var(--muted); }}
.stage {{ overflow: auto; max-height: 76vh; background: #F4F1EA; position: relative; }}
.stage-inner {{ transform-origin: top left; transition: transform .12s ease; }}
.stage-inner svg {{ width: 100%; height: auto; display: block; }}

.building {{ cursor: pointer; transition: opacity .15s, filter .15s; }}
.building:hover {{ filter: brightness(1.12) drop-shadow(0 0 3px rgba(0,0,0,.35)); }}
.building.dim {{ opacity: 0.14; }}
.building.sel path {{ stroke: #111 !important; stroke-width: 3.6 !important; filter: drop-shadow(0 0 4px rgba(0,0,0,.45)); }}

.ov-wrap {{ display: grid; grid-template-columns: 1fr 320px; gap: 16px; align-items: start; }}
.ov-stage {{ background: var(--card); border: 1px solid var(--rule); border-radius: 8px; padding: 10px; }}
.ov-stage svg {{ width: 100%; max-height: 76vh; display: block; }}
.ov-ctrl {{ background: var(--card); border: 1px solid var(--rule); border-radius: 8px; padding: 14px; display: flex; flex-direction: column; gap: 12px; }}
.ov-ctrl label {{ display: flex; align-items: center; justify-content: space-between; font-size: 13px; gap: 8px; }}

#inspector {{ position: fixed; right: 20px; bottom: 20px; width: 360px; background: #FCFBF7; border: 1px solid #B5AEA1; border-left: 5px solid #2E5E99; border-radius: 8px; padding: 12px 14px; box-shadow: 0 12px 32px rgba(24,38,48,.18); z-index: 60; display: none; }}
#inspector.show {{ display: block; }}
.ins-h {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; }}
.ins-h b {{ font-size: 14px; line-height: 1.3; }}
.ins-x {{ border: 0; background: none; cursor: pointer; font-size: 18px; color: var(--muted); padding: 0 4px; }}
.ins-tags {{ display: flex; gap: 6px; flex-wrap: wrap; margin: 6px 0; font-size: 11px; }}
.ins-tags span {{ padding: 2px 7px; border-radius: 4px; font-weight: 600; color: #FFF; }}
.ins-body {{ font-size: 12.5px; color: var(--sub); line-height: 1.5; }}
.ins-nums {{ display: grid; grid-template-columns: 1fr 1fr; gap: 6px; margin-top: 8px; padding-top: 8px; border-top: 1px solid var(--rule); font-size: 12px; }}

.tbl-sec {{ margin-top: 24px; background: var(--card); border: 1px solid var(--rule); border-radius: 8px; padding: 16px; }}
.tbl-hd {{ display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; margin-bottom: 12px; }}
.tbl-hd input {{ padding: 6px 12px; border: 1px solid var(--rule); border-radius: 6px; width: 300px; background: #FFF; }}
.tbl-wrap {{ overflow-x: auto; max-height: 540px; overflow-y: auto; border: 1px solid var(--rule); border-radius: 6px; }}
table.dir {{ width: 100%; border-collapse: collapse; font-size: 12.5px; }}
table.dir th {{ position: sticky; top: 0; background: #EFECE3; text-align: left; padding: 8px 10px; border-bottom: 2px solid #B8B1A3; white-space: nowrap; }}
table.dir td {{ padding: 7px 10px; border-bottom: 1px solid #E7E2D6; vertical-align: top; }}
table.dir tr:hover {{ background: #F5F1E8; cursor: pointer; }}
table.dir .r {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
.pill {{ display: inline-block; padding: 1px 6px; border-radius: 4px; color: #FFF; font-size: 11px; font-weight: 600; white-space: nowrap; }}

@media (max-width: 1150px) {{
  .kpis {{ grid-template-columns: repeat(2, 1fr); }}
  .bi-grid, .duo-grid, .ov-wrap {{ grid-template-columns: 1fr; }}
}}
</style>
</head>
<body>
<header class="top">
  <div class="top-in">
    <div class="kicker">COMPARATIVE CAMPUS CARTOGRAPHY · SAME-SCALE THREE-UNIVERSITY INTERACTIVE ATLAS</div>
    <h1>曼彻斯特大学与板块（波士顿大学 + 麻省理工学院）同比例校园平面图集</h1>
    <p>严格 <b>1 : 10 000</b> 双板块并排（曼大 1,640×2,100m ｜ BU+MIT 板块 3,860×2,100m，<b>查尔斯河 100% 真实河宽未压缩</b>）+ BU/MIT 核心 <b>1 : 6 000</b> 放大 + <b>1 : 1</b> 米制轮廓拖拽叠合 + 227 项全建筑交互检索</p>
    <div class="kpis">{kpi_cards_html}</div>
  </div>
</header>

<div class="bar">
  <div class="bar-in">
    <div class="row">
      <div class="tabs">
        <button class="tab on" data-view="v-bi">双板块同比例并排 (1:10,000)</button>
        <button class="tab" data-view="v-det">BU 与 MIT 1.67× 核心详图 (1:6,000)</button>
        <button class="tab" data-view="v-ov">1:1 米制轮廓拖拽叠合</button>
        <button class="tab" data-view="v-ins">曼大远郊飞地分图</button>
      </div>
      <div class="zoom-ctl">
        <span>同步缩放</span>
        <input id="zRange" type="range" min="100" max="260" value="100" step="10">
        <b id="zVal">100%</b>
        <button class="chip" id="zReset">重置</button>
      </div>
    </div>
    <div class="row">
      <div class="chips" id="schChips">{school_chips}</div>
      <div class="chips" id="catChips">{cat_chips}</div>
    </div>
  </div>
</div>

<main class="main">
  <section id="v-bi" class="view on">
    <div class="bi-grid">
      <div class="panel">
        <div class="panel-hd" style="border-bottom-color:#6B4E91"><b style="color:#6B4E91">曼大 · 曼彻斯特大学 (UoM)</b><span>1,640 × 2,100 m · 严格 1:10,000</span></div>
        <div class="stage"><div class="stage-inner">{ns_svg(SVG_UOM, "w1")}</div></div>
      </div>
      <div class="panel">
        <div class="panel-hd" style="border-bottom-color:#CC0000"><div><b style="color:#CC0000">板块 · 波士顿大学 (BU)</b> + <b style="color:#0F5A6E">麻省理工学院 (MIT)</b></div><span>3,860 × 2,100 m · 严格 1:10,000（查尔斯河未压缩）</span></div>
        <div class="stage"><div class="stage-inner">{ns_svg(SVG_BOS_10000, "w1")}</div></div>
      </div>
    </div>
  </section>

  <section id="v-det" class="view">
    <div class="duo-grid">
      <div class="panel">
        <div class="panel-hd" style="border-bottom-color:#CC0000"><b style="color:#CC0000">波士顿大学核心 1.67× 详图（查尔斯河主轴）</b><span>1,650 × 1,230 m · 严格 1:6,000</span></div>
        <div class="stage"><div class="stage-inner">{ns_svg(SVG_BU_6000, "w2")}</div></div>
      </div>
      <div class="panel">
        <div class="panel-hd" style="border-bottom-color:#0F5A6E"><b style="color:#0F5A6E">麻省理工学院核心 1.67× 详图（剑桥主校区与肯德尔）</b><span>1,650 × 1,230 m · 严格 1:6,000</span></div>
        <div class="stage"><div class="stage-inner">{ns_svg(SVG_MIT_6000, "w2")}</div></div>
      </div>
    </div>
  </section>

  <section id="v-ov" class="view">
    <div class="ov-wrap">
      <div class="ov-stage">{OV_SVG_HTML}</div>
      <div class="ov-ctrl">
        <h3 style="margin:0;font-size:15px">1:1 米制轮廓拖拽叠合（每格 200m）</h3>
        <p style="margin:0;font-size:12.5px;color:var(--sub)">底图为 <b>曼彻斯特大学</b>（紫色）；用鼠标直接拖拽 <b>BU+MIT 整体板块</b>（红+青，保留真实查尔斯河间距）或切换为 <b>单校独立拖拽</b>，1:1 真实米制尺度叠合曼大牛津路，直观比对校园物理体量。</p>
        <label>叠合模式
          <select id="ovMode" style="padding:3px 6px;border:1px solid var(--rule);border-radius:4px">
            <option value="combined">整体板块（BU+MIT 双岸联动）</option>
            <option value="split">双校独立（分别拖拽 BU / MIT）</option>
          </select>
        </label>
        <label id="dragLbl" style="display:none">当前拖拽目标
          <select id="dragTgt" style="padding:3px 6px;border:1px solid var(--rule);border-radius:4px">
            <option value="ovBU">波士顿大学 (BU · 红)</option>
            <option value="ovMIT">麻省理工学院 (MIT · 青)</option>
          </select>
        </label>
        <label>底图曼大透明度 <input type="range" id="opM" min="15" max="100" value="80"></label>
        <button class="tab" id="ovReset">重置叠合位置</button>
      </div>
    </div>
  </section>

  <section id="v-ins" class="view">
    <div class="duo-grid">
      <div class="panel">
        <div class="panel-hd" style="border-bottom-color:#6B4E91"><b>曼大飞地 1 · 丁斯盖特（约翰·赖兰兹特藏馆）</b><span>距主馆 2.0 km</span></div>
        <div class="stage"><div class="stage-inner">{ns_svg(SVG_R, "w4")}</div></div>
      </div>
      <div class="panel">
        <div class="panel-hd" style="border-bottom-color:#6B4E91"><b>曼大飞地 2 · 法洛菲尔德（阿米蒂奇体育与宿舍区）</b><span>距主馆 2.8 km</span></div>
        <div class="stage"><div class="stage-inner">{ns_svg(SVG_A, "w4")}</div></div>
      </div>
    </div>
  </section>

  <section class="tbl-sec">
    <div class="tbl-hd">
      <div><b style="font-size:16px">三校主要建筑完整数据库</b> <span id="tblCnt" style="font-size:12.5px;color:var(--muted);margin-left:8px"></span></div>
      <input id="qBox" type="search" placeholder="搜索建筑中英文名称、编号、用途或院系...">
    </div>
    <div class="tbl-wrap">
      <table class="dir">
        <thead><tr><th>编号</th><th>高校</th><th>代码</th><th>网格</th><th>功能分区</th><th>建筑名称</th><th>具体用途</th><th class="r">占地估算 (㎡)</th><th class="r">参考建面 / 口径</th></tr></thead>
        <tbody id="tblBody"></tbody>
      </table>
    </div>
  </section>
</main>

<div id="inspector">
  <div class="ins-h"><b id="iName">—</b><button class="ins-x" id="iClose">×</button></div>
  <div class="ins-tags" id="iTags"></div>
  <div class="ins-body" id="iUses"></div>
  <div class="ins-nums" id="iNums"></div>
</div>

<script>
const ITEMS = {WEB_ITEMS_JSON};
const BY_ID = Object.fromEntries(ITEMS.map(x => [x.id, x]));
let curSch = "ALL", curCat = "ALL", curQ = "", selId = null;

document.querySelectorAll(".tab[data-view]").forEach(b => b.addEventListener("click", () => {{
  document.querySelectorAll(".tab[data-view]").forEach(x => x.classList.remove("on"));
  document.querySelectorAll(".view").forEach(x => x.classList.remove("on"));
  b.classList.add("on");
  document.getElementById(b.dataset.view).classList.add("on");
}}));

const zRange = document.getElementById("zRange"), zVal = document.getElementById("zVal");
function applyZoom(v) {{
  zRange.value = v; zVal.textContent = v + "%";
  document.querySelectorAll(".stage-inner").forEach(el => {{ el.style.width = v + "%"; }});
}}
zRange.addEventListener("input", e => applyZoom(e.target.value));
document.getElementById("zReset").addEventListener("click", () => applyZoom(100));

function applyFilters() {{
  const q = curQ.trim().toLowerCase();
  const matchSet = new Set();
  const filtered = ITEMS.filter(x => {{
    if (curSch !== "ALL" && x.school !== curSch) return false;
    if (curCat !== "ALL" && x.cat !== curCat) return false;
    if (q && !(x.id + " " + x.name + " " + x.cn + " " + x.uses + " " + x.num + " " + x.sname).toLowerCase().includes(q)) return false;
    matchSet.add(x.id);
    return true;
  }});
  const filtering = (curSch !== "ALL" || curCat !== "ALL" || q !== "");
  document.querySelectorAll(".building").forEach(g => {{
    const id = g.dataset.id;
    g.classList.toggle("dim", filtering && !matchSet.has(id));
    g.classList.toggle("sel", id === selId);
  }});
  document.getElementById("tblCnt").textContent = `当前显示 ${{filtered.length}} / ${{ITEMS.length}} 项`;
  const tb = document.getElementById("tblBody");
  tb.innerHTML = filtered.map(x => `<tr data-id="${{x.id}}">
    <td><b>${{x.id}}</b></td>
    <td><span class="pill" style="background:${{x.scol}}">${{x.sname}}</span></td>
    <td>${{x.num || "—"}}</td>
    <td>${{x.cell || "—"}}</td>
    <td><span class="pill" style="background:${{x.catc}}">${{x.catl}}</span></td>
    <td><b>${{x.name}}</b>${{x.cn && x.cn !== x.name ? '<br><small style="color:#5D6F7A">' + x.cn + '</small>' : ''}}</td>
    <td>${{x.uses}}</td>
    <td class="r">约 ${{x.val.toLocaleString()}}</td>
    <td class="r">${{x.gfa ? '约 ' + x.gfa.toLocaleString() + ' ㎡' : (x.floors ? '约 ' + x.floors + ' 层' : '—')}}</td>
  </tr>`).join("");
}}

function selectBuilding(id) {{
  const x = BY_ID[id]; if (!x) return;
  selId = id;
  applyFilters();
  const box = document.getElementById("inspector");
  box.style.borderLeftColor = x.catc;
  document.getElementById("iName").textContent = `${{x.id}} · ${{x.name}}` + (x.cn && x.cn !== x.name ? `（${{x.cn}}）` : "");
  document.getElementById("iTags").innerHTML =
    `<span style="background:${{x.scol}}">${{x.panel}} · ${{x.sname}}</span>` +
    `<span style="background:${{x.catc}}">${{x.catl}}</span>` +
    (x.cell ? `<span style="background:#5A6B76">网格 ${{x.cell}}</span>` : "");
  document.getElementById("iUses").textContent = x.uses;
  document.getElementById("iNums").innerHTML =
    `<div><small style="color:#6C7D87">占地估算（${{x.fbasis}}）</small><br><b>约 ${{x.val.toLocaleString()}} ㎡</b></div>` +
    `<div><small style="color:#6C7D87">参考建面 / 层数</small><br><b>${{x.gfa ? '约 ' + x.gfa.toLocaleString() + ' ㎡' : '未公开'}}（约 ${{x.floors || '?'}} 层）</b></div>`;
  box.classList.add("show");
}}

document.getElementById("schChips").addEventListener("click", e => {{
  const b = e.target.closest(".chip"); if (!b) return;
  document.querySelectorAll("#schChips .chip").forEach(x => x.classList.remove("on"));
  b.classList.add("on"); curSch = b.dataset.sch; applyFilters();
}});
document.getElementById("catChips").addEventListener("click", e => {{
  const b = e.target.closest(".chip"); if (!b) return;
  document.querySelectorAll("#catChips .chip").forEach(x => x.classList.remove("on"));
  b.classList.add("on"); curCat = b.dataset.cat; applyFilters();
}});
document.getElementById("qBox").addEventListener("input", e => {{ curQ = e.target.value; applyFilters(); }});
document.getElementById("iClose").addEventListener("click", () => {{ selId = null; document.getElementById("inspector").classList.remove("show"); applyFilters(); }});
document.body.addEventListener("click", e => {{
  const g = e.target.closest(".building");
  if (g && g.dataset.id) selectBuilding(g.dataset.id);
  const tr = e.target.closest("#tblBody tr");
  if (tr && tr.dataset.id) selectBuilding(tr.dataset.id);
}});

// Overlay 1:1 drag controls
const ovPos = {{ ovBOS: [0, 0], ovBU: [-380, 320], ovMIT: [360, -240] }};
let drag = null;
const ovSvg = document.getElementById("ovSvg");
const ovMode = document.getElementById("ovMode");
const dragLbl = document.getElementById("dragLbl");
ovMode.addEventListener("change", () => {{
  const split = ovMode.value === "split";
  document.getElementById("ovBOS").style.display = split ? "none" : "";
  document.getElementById("ovBU").style.display = split ? "" : "none";
  document.getElementById("ovMIT").style.display = split ? "" : "none";
  dragLbl.style.display = split ? "flex" : "none";
}});
ovSvg.addEventListener("pointerdown", e => {{
  const tid = ovMode.value === "split" ? document.getElementById("dragTgt").value : "ovBOS";
  drag = {{ tid, sx: e.clientX, sy: e.clientY, ox: ovPos[tid][0], oy: ovPos[tid][1] }};
  ovSvg.setPointerCapture(e.pointerId);
}});
ovSvg.addEventListener("pointermove", e => {{
  if (!drag) return;
  const r = ovSvg.getBoundingClientRect();
  const scale = 4000 / r.width;
  const nx = drag.ox + (e.clientX - drag.sx) * scale;
  const ny = drag.oy + (e.clientY - drag.sy) * scale;
  ovPos[drag.tid] = [nx, ny];
  document.getElementById(drag.tid).setAttribute("transform", `translate(${{nx.toFixed(1)}},${{ny.toFixed(1)}})`);
}});
ovSvg.addEventListener("pointerup", () => drag = null);
document.getElementById("opM").addEventListener("input", e => document.getElementById("ovUom").setAttribute("opacity", e.target.value / 100));
document.getElementById("ovReset").addEventListener("click", () => {{
  ovPos.ovBOS = [0, 0]; ovPos.ovBU = [-380, 320]; ovPos.ovMIT = [360, -240];
  document.getElementById("ovBOS").setAttribute("transform", "translate(0,0)");
  document.getElementById("ovBU").setAttribute("transform", "translate(-380,320)");
  document.getElementById("ovMIT").setAttribute("transform", "translate(360,-240)");
}});

applyFilters();
</script>
</body>
</html>"""

web_out = os.path.join(OUT_DIR, "曼大与波士顿双校校园平面地图对比_终版.html")
with open(web_out, "w", encoding="utf-8") as f:
    f.write(WEB_HTML)
print(f"Saved Interactive Web Atlas: {web_out} ({os.path.getsize(web_out):,} bytes)")
print("ALL BOSTON PLATES & WEB ATLAS GENERATED SUCCESSFULLY!")
