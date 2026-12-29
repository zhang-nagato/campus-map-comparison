#!/usr/bin/env python3
"""Build:
1. A2 Landscape 3-Page Strict-Scale Vector Atlas -> PDF + 3 x 4K PNGs (via Chrome headless + Ghostscript):
   - 曼大与匹兹堡双校校园平面地图对比_终版.pdf
   - 曼大与匹兹堡双校校园平面对比_01_同比例双板块主图.png (strict 1:8,000: 曼大 | 板块：匹兹堡大学 + CMU)
   - 曼大与匹兹堡双校校园平面对比_02_匹大与CMU核心放大与汇总.png (strict 1:4,000 + 曼大远郊分图 + 三校总表)
   - 曼大与匹兹堡双校校园平面对比_03_三校全建筑分类索引.png (222-item full three-university visual directory)
2. Interactive Three-University Same-Scale Web Atlas:
   - 曼大与匹兹堡双校校园平面地图对比_终版.html
"""
import json
import os
import re
import subprocess
from html import escape

BASE = "/Users/zhangqiyue/Desktop/room/pittsburgh_manchester_work"
SVG_DIR = os.path.join(BASE, "svgs")
OUT_DIR = "/Users/zhangqiyue/Desktop/room/output/曼大与匹兹堡双校校园对比_终版"
os.makedirs(OUT_DIR, exist_ok=True)

UOM_SOLO_PATH = "/Users/zhangqiyue/Desktop/room/manchester_merger_work/svgs/svg_uom_solo.svg"
REF_HTML_PATH = "/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与哥伦比亚大学_精修版/曼大与哥大校园平面地图对比_精修版.html"

DATA = json.load(open(os.path.join(BASE, "three_schools_data.json"), encoding="utf-8"))
META = DATA["school_meta"]
MACRO = DATA["macro"]
ITEMS = DATA["items"]

SCHOOL_ORDER = ["UOM", "PITT", "CMU"]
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

# Combined Pittsburgh Cluster aggregate metrics
PGH_OWN = MACRO["PITT"]["n_own"] + MACRO["CMU"]["n_own"]
PGH_LAND_W = round(MACRO["PITT"]["land_w"] + MACRO["CMU"]["land_w"], 2)
PGH_FP_LIST = MACRO["PITT"]["fp_list"] + MACRO["CMU"]["fp_list"]
PGH_FP_W = round(PGH_FP_LIST / 1e4, 2)
PGH_GFA = MACRO["PITT"]["gfa_tot"] + MACRO["CMU"]["gfa_tot"]
PGH_GFA_W = round(PGH_GFA / 1e4, 2)
PGH_COV = round(PGH_FP_LIST / (PGH_LAND_W * 1e4) * 100, 1)
PGH_FAR = round(PGH_GFA / (PGH_LAND_W * 1e4), 2)
PGH_FLR = round(PGH_GFA / PGH_FP_LIST, 1)

# Load SVGs
SVG_UOM = open(UOM_SOLO_PATH, encoding="utf-8").read()
SVG_PGH_8000 = open(os.path.join(SVG_DIR, "svg_pgh_8000.svg"), encoding="utf-8").read()
SVG_PITT_4000 = open(os.path.join(SVG_DIR, "svg_pitt_4000.svg"), encoding="utf-8").read()
SVG_CMU_4000 = open(os.path.join(SVG_DIR, "svg_cmu_4000.svg"), encoding="utf-8").read()
OV_PGH = open(os.path.join(SVG_DIR, "ov_PGH_paths.txt"), encoding="utf-8").read()
OV_PITT = open(os.path.join(SVG_DIR, "ov_PITT_paths.txt"), encoding="utf-8").read()
OV_CMU = open(os.path.join(SVG_DIR, "ov_CMU_paths.txt"), encoding="utf-8").read()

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
SCALE_BAR_8000 = """<svg width="67mm" height="9mm" viewBox="0 0 67 9">
  <g font-family="Avenir Next, sans-serif" font-size="2.55" fill="#4B5D69" text-anchor="middle" font-weight="600">
    <text x="1.5" y="3.2">0</text><text x="14.0" y="3.2">100</text><text x="26.5" y="3.2">200</text>
    <text x="39.0" y="3.2">300</text><text x="51.5" y="3.2">400</text><text x="62.2" y="3.2">500 m</text>
  </g>
  <rect x="1.5" y="4.8" width="12.5" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="14.0" y="4.8" width="12.5" height="1.7" fill="#FAF8F2" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="26.5" y="4.8" width="12.5" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="39.0" y="4.8" width="12.5" height="1.7" fill="#FAF8F2" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="51.5" y="4.8" width="12.5" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
</svg>"""

SCALE_BAR_4000 = """<svg width="67mm" height="9mm" viewBox="0 0 67 9">
  <g font-family="Avenir Next, sans-serif" font-size="2.55" fill="#4B5D69" text-anchor="middle" font-weight="600">
    <text x="1.5" y="3.2">0</text><text x="14.0" y="3.2">50</text><text x="26.5" y="3.2">100</text>
    <text x="39.0" y="3.2">150</text><text x="51.5" y="3.2">200</text><text x="62.2" y="3.2">250 m</text>
  </g>
  <rect x="1.5" y="4.8" width="12.5" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="14.0" y="4.8" width="12.5" height="1.7" fill="#FAF8F2" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="26.5" y="4.8" width="12.5" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="39.0" y="4.8" width="12.5" height="1.7" fill="#FAF8F2" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="51.5" y="4.8" width="12.5" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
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
          <span class="p-schools">曼彻斯特大学（UoM） &nbsp;/&nbsp; 板块：匹兹堡大学（Pitt）+ 卡内基梅隆大学（CMU）</span>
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
    <span><b class="bdg" style="background:#003594">Pitt</b> 匹兹堡大学</span>
    <span><b class="bdg" style="background:#C41230">CMU</b> 卡内基梅隆大学</span>
    <span><i class="ht-sw"></i>UPMC 合作医院 / 在建（RKM）</span>
    <span><i class="civ-sw"></i>公共文化地标（卡内基博物馆等）</span>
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
# PAGE 1: STRICT 1:8,000 TWO-PANEL SIDE-BY-SIDE COMPARISON
# Left Panel (曼大): 1,560 × 1,920 m -> 195.0 × 240.0 mm (+4.6mm rails = 199.6mm)
# Right Panel (板块：匹大 + CMU): 2,840 × 1,920 m -> 355.0 × 240.0 mm (+4.6mm rails = 359.6mm)
# Total = 559.2 mm inside 568 mm usable width (13mm margins, 8.8mm center gutter)!
# ==============================================================================
def build_metric_bars_html():
    rows_data = [
        ("曼大 (UoM)", "#6B4E91", MACRO["UOM"]["n_own"], MACRO["UOM"]["land_w"], MACRO["UOM"]["fp_w"], MACRO["UOM"]["gfa_w"], MACRO["UOM"]["cov"], MACRO["UOM"]["far"], MACRO["UOM"]["floors"], False),
        ("匹兹堡大学 (Pitt)", "#003594", MACRO["PITT"]["n_own"], MACRO["PITT"]["land_w"], MACRO["PITT"]["fp_w"], MACRO["PITT"]["gfa_w"], MACRO["PITT"]["cov"], MACRO["PITT"]["far"], MACRO["PITT"]["floors"], False),
        ("卡内基梅隆 (CMU)", "#C41230", MACRO["CMU"]["n_own"], MACRO["CMU"]["land_w"], MACRO["CMU"]["fp_w"], MACRO["CMU"]["gfa_w"], MACRO["CMU"]["cov"], MACRO["CMU"]["far"], MACRO["CMU"]["floors"], False),
        ("板块合计 (Pitt+CMU)", "#263845", PGH_OWN, PGH_LAND_W, PGH_FP_W, PGH_GFA_W, PGH_COV, PGH_FAR, PGH_FLR, True),
    ]
    max_gfa = PGH_GFA_W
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
    return f"""<table class="p1-tbl">
      <thead><tr><th>高校 / 板块</th><th class="r">校有项</th><th class="r">用地(万㎡)</th><th class="r">占地(万㎡)</th><th>估算总建面 GFA 对比</th><th class="r">覆盖率</th><th>估算容积率 FAR</th><th class="r">等效层</th></tr></thead>
      <tbody>{"".join(trs)}</tbody>
    </table>"""

PAGE1 = f"""<section class="page">
  {page_header(1, "三校校园平面与功能分区同比例对照", "A2 横向原尺寸严格同比例", "1 : 8 000", SCALE_BAR_8000)}
  {LEGEND_BAR}
  <div class="p1-maps">
    <div class="p1-col">
      <div class="m-hd" style="border-bottom-color:#6B4E91">
        <div><b style="color:#6B4E91">曼大 · 曼彻斯特大学</b> <small>The University of Manchester</small></div>
        <span>1,560 × 1,920 m · 严格 1:8,000（沿用终版实测）</span>
      </div>
      {grid_frame("ABCD", "123456", 195.0, 240.0, ns_svg(SVG_UOM, "p1"))}
    </div>
    <div class="p1-col">
      <div class="m-hd" style="border-bottom-color:#003594">
        <div><b style="color:#003594">板块 · 匹兹堡大学</b> <b style="color:#5D6F7A;font-weight:500">+</b> <b style="color:#C41230">卡内基梅隆大学</b> <small>University of Pittsburgh + Carnegie Mellon University (Oakland–Squirrel Hill)</small></div>
        <span>2,840 × 1,920 m · 严格 1:8,000 · 东—西无缝毗邻学术走廊</span>
      </div>
      {grid_frame("ABCDEFGH", "123456", 355.0, 240.0, ns_svg(SVG_PGH_8000, "p1"))}
    </div>
  </div>
  <div class="p1-bot">
    <div class="p1-cards">
      <div class="p-card" style="border-top-color:#6B4E91">
        <h3>曼大：沿牛津路贯通 2 公里的全科都市单轴</h3>
        <p>市区四片区总用地 <b>89.04 万㎡</b>，清单 84 项基底 <b>22.52 万㎡</b>（总基底 24.71 万㎡，总建面 <b>101.44 万㎡</b>）。覆盖率 27.8%、FAR <b>1.12</b>、等效 4.1 层，七大功能高度均衡（教学科研 56.7%、生活 14.4%、文博 8.9%、医疗 7.5%、体育 6.1%）。</p>
        <div class="p-kpis"><span><b>89.0 万㎡</b> 校园用地</span><span><b>24.7 万㎡</b> 建筑占地</span><span><b>FAR 1.12</b> · 4.1 层</span></div>
      </div>
      <div class="p-card" style="border-top-color:#003594">
        <h3>匹兹堡大学：三级坡地台地、校医共生与体育堡垒</h3>
        <p>奥克兰核心用地 <b>53.42 万㎡</b>（132 英亩），75 项校有主体基底 <b>23.11 万㎡</b>（总建面约 <b>109.3 万㎡</b>，覆盖率 43.3%、FAR <b>2.05</b>）。西上坡聚集 NCAA 巨型体育群（占基底 <b>28.8%</b>），中坡与 4 座 UPMC 合作医院（斜线标示，4.23 万㎡）深度咬合，下坡以 42 层学习大教堂锚定城市天际线。</p>
        <div class="p-kpis"><span><b>53.4 万㎡</b> 净用地</span><span><b>23.1 万㎡</b> 校有基底</span><span><b>FAR 2.05</b> · 4.7 层</span></div>
      </div>
      <div class="p-card" style="border-top-color:#C41230">
        <h3>卡内基梅隆：学院双轴绿廊与峡谷前沿理工核</h3>
        <p>匹兹堡主校区 <b>57.87 万㎡</b>（143 英亩），58 项现用校有基底 <b>14.88 万㎡</b>（总建面约 <b>56.1 万㎡</b>，另有 RKM 科学楼在建），覆盖率 25.7%、FAR <b>0.97</b>。依托 The Mall 与 The Cut 经典绿廊舒展布局，西侧向边界街峡谷与克雷格街延伸，在梅隆研究所与卡内基博物馆处同匹大零缝隙对接。</p>
        <div class="p-kpis"><span><b>57.9 万㎡</b> 主校用地</span><span><b>14.9 万㎡</b> 校有基底</span><span><b>FAR 0.97</b> · 3.8 层</span></div>
      </div>
    </div>
    <div class="p1-metrics">
      {build_metric_bars_html()}
    </div>
  </div>
  <footer class="p-ft">
    <div><b>同比例与图例说明</b> 左右两幅主图严格正北朝上、统一 <b>1 : 8 000</b> 物理比例尺（纵跨均 1,920 m），直观呈现曼大单校 vs. 匹大+CMU 2.5 公里双校联动板块的真实空间尺度；右侧板块内以蓝色虚线标示匹大领地、红色虚线标示 CMU 领地，斜线标示 UPMC 合作医院与 CMU 在建科学大楼（RKM）。</div>
    <div><b>资料来源</b> 曼大前次终版实测（2026.10 校图）· University of Pittsburgh 官方奥克兰校图与 IMP · CMU 2025.08 官方校图与 CDFD · © OpenStreetMap contributors　｜　2026.12.29</div>
  </footer>
</section>"""

# ==============================================================================
# PAGE 2: STRICT 1:4,000 PITT & CMU CORE 2x ENLARGEMENTS + UOM INSETS + SUMMARY TABLES
# Top: 275.0×205.0 mm (Pitt 1,100×820 m) + 275.0×205.0 mm (CMU 1,100×820 m)
# ==============================================================================
cat_rows_p2 = []
for c in CAT_ORDER:
    col = CAT_META[c][0]
    u_d = MACRO["UOM"]["cats"][c]
    p_d = MACRO["PITT"]["cats"][c]
    c_d = MACRO["CMU"]["cats"][c]
    pgh_c_fp = p_d["fp"] + c_d["fp"]
    pgh_c_pct = round(pgh_c_fp / PGH_FP_LIST * 100, 1)
    cat_rows_p2.append(f"""<tr>
      <td><i style="background:{col}"></i><b>{CAT_META[c][2]}</b></td>
      <td class="r">{u_d['fp']:,} <small>({u_d['pct']:.1f}%)</small></td>
      <td class="r">{p_d['fp']:,} <small>({p_d['pct']:.1f}%)</small></td>
      <td class="r">{c_d['fp']:,} <small>({c_d['pct']:.1f}%)</small></td>
      <td class="r"><b>{pgh_c_fp:,}</b> <small>({pgh_c_pct:.1f}%)</small></td>
    </tr>""")
cat_rows_p2.append(f"""<tr class="tot">
  <td><b>校有主体合计</b></td>
  <td class="r"><b>{MACRO['UOM']['fp_list']:,}</b></td>
  <td class="r"><b>{MACRO['PITT']['fp_list']:,}</b></td>
  <td class="r"><b>{MACRO['CMU']['fp_list']:,}</b></td>
  <td class="r"><b>{PGH_FP_LIST:,}</b></td>
</tr>""")

macro_rows_p2 = [
    ("曼大 (UoM)", "#6B4E91", MACRO["UOM"]["land_w"], MACRO["UOM"]["fp_w"], MACRO["UOM"]["gfa_w"], MACRO["UOM"]["cov"], MACRO["UOM"]["far"], MACRO["UOM"]["floors"], "都市单轴全科廊道", False),
    ("匹兹堡大学 (Pitt)", "#003594", MACRO["PITT"]["land_w"], MACRO["PITT"]["fp_w"], MACRO["PITT"]["gfa_w"], MACRO["PITT"]["cov"], MACRO["PITT"]["far"], MACRO["PITT"]["floors"], "三级台地+校医+体育", False),
    ("卡内基梅隆 (CMU)", "#C41230", MACRO["CMU"]["land_w"], MACRO["CMU"]["fp_w"], MACRO["CMU"]["gfa_w"], MACRO["CMU"]["cov"], MACRO["CMU"]["far"], MACRO["CMU"]["floors"], "双轴绿廊+峡谷理工", False),
    ("板块合计 (Pitt+CMU)", "#263845", PGH_LAND_W, PGH_FP_W, PGH_GFA_W, PGH_COV, PGH_FAR, PGH_FLR, "双校互补超级创新群", True),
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
  {page_header(2, "匹大与卡内基梅隆核心 2× 放大详图、曼大飞地与三校汇总总表", "核心详图 2× 放大", "1 : 4 000", SCALE_BAR_4000)}
  {LEGEND_BAR}
  <div class="p2-top">
    <div class="p2-det">
      <div class="m-hd" style="border-bottom-color:#003594">
        <div><b style="color:#003594">匹兹堡大学核心详图 · 奥克兰主校区（2× 放大）</b> <small>学习大教堂 · 波斯瓦尔/希尔曼 · UPMC/医学片区 · 上校区体育群</small></div>
        <span>1,100 × 820 m · 严格 1 : 4 000</span>
      </div>
      {grid_frame("ABCDEF", "1234", 275.0, 205.0, ns_svg(SVG_PITT_4000, "p2"))}
    </div>
    <div class="p2-det">
      <div class="m-hd" style="border-bottom-color:#C41230">
        <div><b style="color:#C41230">卡内基梅隆大学详图 · 主校区全貌（2× 放大）</b> <small>The Mall/The Cut · Gates/Wean · 泰珀商院 · 梅隆所/克雷格街 · 海马克中心</small></div>
        <span>1,100 × 820 m · 严格 1 : 4 000</span>
      </div>
      {grid_frame("ABCDEF", "1234", 275.0, 205.0, ns_svg(SVG_CMU_4000, "p2"))}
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
        <thead><tr><th>功能分区</th><th class="r">曼大 (UoM)</th><th class="r">匹大 (Pitt)</th><th class="r">CMU</th><th class="r">板块合计 (Pitt+CMU)</th></tr></thead>
        <tbody>{"".join(cat_rows_p2)}</tbody>
      </table>
      <div class="t-foot">注：匹大另与 4 座 UPMC 合作教学医院（基底 42,320 ㎡）紧密联动；CMU 科洪大学中心（CUC）内嵌主泳池与健身馆，另在建 RKM 科学大楼（基底 4,930 ㎡，未计入现用合计）。</div>
    </div>
    <div class="p2-tblbox">
      <div class="sub-hd"><b>三校与板块宏观用地、建面及密度总览</b><span>单位：万㎡（官方净用地口径）</span></div>
      <table class="mini-tbl">
        <thead><tr><th>高校 / 板块</th><th class="r">用地</th><th class="r">占地</th><th class="r">GFA</th><th class="r">覆盖率</th><th class="r">FAR</th><th class="r">层数</th><th>空间形态范式</th></tr></thead>
        <tbody>{"".join(macro_trs_p2)}</tbody>
      </table>
      <div class="t-foot">官方总量核验：曼大 HESA GIA 逾 88.7 万㎡；匹大奥克兰核心规划建面约 1,370 万 sq ft（127.3 万㎡，本清单 75 栋核心楼覆盖约 86%）；CMU 官方约 550–640 万 sq ft（51–60 万㎡，本清单 58 栋估算 56.1 万㎡高度吻合）。</div>
    </div>
  </div>
  <footer class="p-ft">
    <div><b>详图阅读指引</b> 第 02 页两幅匹兹堡核心详图严格按 <b>1 : 4 000</b>（主图 2 倍）同比例并列，清晰呈现匹大与 CMU 每一栋核心教学、科研、医学、宿舍及体育建筑单体轮廓与编号；两幅详图在卡内基博物馆与南贝尔菲尔德大道处几乎无缝衔接。</div>
    <div>第 02 / 03 页 · 完整三校 222 项全建筑分类网格索引见第 03 页　｜　2026.12.29</div>
  </footer>
</section>"""

# ==============================================================================
# PAGE 3: FULL 222-BUILDING THREE-UNIVERSITY DIRECTORY & GRID INDEX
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
            nm = f"{cn}（{code}）" if code and code not in cn and len(cn) <= 18 else cn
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
pitt_ix = build_index_rows([x for x in ITEMS if x["school"] == "PITT"], show_cn=True)
cmu_ix = build_index_rows([x for x in ITEMS if x["school"] == "CMU"], show_cn=True)

PAGE3 = f"""<section class="page">
  {page_header(3, "三校全量 222 项主要建筑分类、占地估算与网格索引", "完整图幅目录索引", "222 项", SCALE_BAR_8000)}
  {LEGEND_BAR}
  <div class="p3-grid">
    <div class="p3-sec">
      <div class="ix-hd" style="border-bottom-color:#6B4E91"><b style="color:#6B4E91">曼大 · 曼彻斯特大学（M01–M84，共 84 项 · 约 225,180 ㎡）</b><span>沿用终版实测 · 单位 ㎡</span></div>
      <div class="ix-cols-3">{chunk_cols(uom_ix, 3)}</div>
    </div>
    <div class="p3-sec">
      <div class="ix-hd" style="border-bottom-color:#003594"><b style="color:#003594">板块 · 匹兹堡大学（P01–P75 校有约 231,070 ㎡；P76–P79 为 UPMC 合作医院）</b><span>单位 ㎡ · 主图网格</span></div>
      <div class="ix-cols-3">{chunk_cols(pitt_ix, 3)}</div>
    </div>
    <div class="p3-sec">
      <div class="ix-hd" style="border-bottom-color:#C41230"><b style="color:#C41230">板块 · 卡内基梅隆大学（C01–C58 校有约 148,790 ㎡；C59 在建）</b><span>2025 校图 · 网格</span></div>
      <div class="ix-cols-2">{chunk_cols(cmu_ix, 2)}</div>
    </div>
  </div>
  <footer class="p-ft">
    <div><b>索引与口径说明</b> 本索引涵盖三校全部 222 项（217 项现用校有主体 + 4 项 UPMC 合作教学医院 + 1 项 CMU 在建科学大楼 RKM），占地面积均为 WGS84 闭合轮廓实测估算值（取整至 10 ㎡）；完整中英文名、具体用途、估算层数与官方 GSF/GFA 核验详载于配套 Excel 数据簿与 Markdown 报告。</div>
    <div>第 03 / 03 页 · 曼彻斯特大学与匹兹堡双校（匹大+CMU）校园空间布局终版图集　｜　2026.12.29</div>
  </footer>
</section>"""

A2_HTML = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>曼彻斯特大学与板块（匹兹堡大学 + 卡内基梅隆大学）校园平面地图对比 · A2 终版图册</title>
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
.p-leg-l, .p-leg-r {{ display: flex; align-items: center; gap: 3.8mm; flex-wrap: nowrap; }}
.p-leg-l span, .p-leg-r span {{ display: inline-flex; align-items: center; gap: 1.1mm; white-space: nowrap; }}
.p-leg-l i {{ width: 3.0mm; height: 3.0mm; border-radius: 0.5mm; display: inline-block; }}
.bdg {{ display: inline-block; padding: 0.2mm 1.3mm; border-radius: 0.6mm; color: #FFF; font-family: "Avenir Next", sans-serif; font-size: 2.15mm; font-weight: 700; }}
.ht-sw {{ width: 3.4mm; height: 3.0mm; border-radius: 0.5mm; display: inline-block; border: 0.25mm solid #7D284A; background: repeating-linear-gradient(45deg, #BA4472, #BA4472 0.8mm, #FAF8F2 0.8mm, #FAF8F2 1.5mm); }}
.civ-sw {{ width: 3.0mm; height: 3.0mm; border-radius: 0.5mm; display: inline-block; background: #CEC7BA; border: 0.25mm solid #9B9284; }}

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

/* PAGE 1 LAYOUT */
.p1-maps {{ display: flex; justify-content: space-between; align-items: flex-start; margin-top: 2.6mm; }}
.p1-col {{ display: flex; flex-direction: column; }}
.p1-bot {{ display: grid; grid-template-columns: 1.38fr 1fr; gap: 5.5mm; margin-top: 5.5mm; flex: 1; align-items: stretch; }}
.p1-cards {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 4.0mm; height: 100%; }}
.p-card {{ background: #FCFBF7; border: 0.25mm solid #D6CFC2; border-top: 0.95mm solid #1C2A35; border-radius: 1.0mm; padding: 4.4mm 4.2mm 3.6mm; display: flex; flex-direction: column; justify-content: space-between; }}
.p-card h3 {{ margin: 0 0 2.6mm; font-size: 3.7mm; font-weight: 700; color: #1C2A35; line-height: 1.3; }}
.p-card p {{ margin: 0; font-size: 2.95mm; line-height: 1.65; color: #364955; flex: 1; }}
.p-kpis {{ display: flex; justify-content: space-between; gap: 2mm; margin-top: 3.0mm; padding-top: 2.4mm; border-top: 0.22mm solid #E1DACD; font-size: 2.55mm; color: #546672; }}
.p-kpis b {{ color: #1C2A35; font-size: 2.75mm; }}
.p1-metrics {{ background: #FCFBF7; border: 0.25mm solid #D6CFC2; border-radius: 1.0mm; padding: 4.4mm 4.4mm; height: 100%; display: flex; flex-direction: column; justify-content: center; }}

.p1-tbl {{ width: 100%; border-collapse: collapse; font-size: 2.95mm; }}
.p1-tbl th {{ background: #EFECE3; border-top: 0.4mm solid #1C2A35; border-bottom: 0.28mm solid #BDB6A8; padding: 3.2mm 1.8mm; text-align: left; font-weight: 700; color: #263845; white-space: nowrap; }}
.p1-tbl td {{ border-bottom: 0.18mm solid #E5DFD3; padding: 4.2mm 1.8mm; color: #2C3F4C; white-space: nowrap; }}
.p1-tbl tr.tot td {{ background: #F2EFE7; border-top: 0.25mm solid #B8B1A3; border-bottom: 0.35mm solid #8E999E; color: #1C2A35; }}
.p1-tbl .r {{ text-align: right; font-variant-numeric: tabular-nums; }}
.sdot {{ width: 2.3mm; height: 2.3mm; border-radius: 50%; display: inline-block; margin-right: 1.3mm; vertical-align: -0.25mm; }}
.bar-tr {{ display: flex; align-items: center; gap: 1.5mm; min-width: 28mm; }}
.bar-fi {{ height: 2.8mm; border-radius: 0.4mm; flex: none; max-width: 18mm; }}
.bar-tr span {{ font-size: 2.5mm; color: #364A57; font-weight: 600; }}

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

/* PAGE 3 LAYOUT */
.p3-grid {{ display: grid; grid-template-columns: minmax(0, 1.24fr) minmax(0, 1.26fr) minmax(0, 0.96fr); gap: 5.5mm; margin-top: 4.0mm; flex: 1; overflow: hidden; }}
.p3-sec {{ display: flex; flex-direction: column; min-width: 0; overflow: hidden; }}
.ix-hd {{ display: flex; justify-content: space-between; align-items: baseline; border-bottom: 0.55mm solid #1C2A35; padding-bottom: 1.4mm; margin-bottom: 2.8mm; gap: 2mm; }}
.ix-hd b {{ font-size: 3.55mm; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.ix-hd span {{ font-size: 2.5mm; color: #647682; flex: none; }}
.ix-cols-3 {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 3.4mm; }}
.ix-cols-2 {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 3.8mm; }}
.ix-col {{ min-width: 0; overflow: hidden; }}
.ix-row {{ display: flex; align-items: center; gap: 1.2mm; font-size: 2.88mm; line-height: 10.6mm; border-bottom: 0.16mm solid #E3DDD0; color: #243642; min-width: 0; }}
.ix-sw {{ width: 2.5mm; height: 2.5mm; border-radius: 0.4mm; flex: none; }}
.ix-id {{ font-family: "Avenir Next", sans-serif; font-weight: 700; color: #5A6B76; width: 7.5mm; flex: none; font-size: 2.6mm; }}
.ix-nm {{ flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.ix-fp {{ font-family: "Avenir Next", "PingFang SC", sans-serif; color: #526470; font-size: 2.5mm; flex: none; width: 14.2mm; text-align: right; }}
.ix-cl {{ font-family: "Avenir Next", "PingFang SC", sans-serif; font-weight: 700; color: #2E5E99; font-size: 2.5mm; flex: none; width: 8.8mm; text-align: right; white-space: nowrap; }}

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
pdf_out = os.path.join(OUT_DIR, "曼大与匹兹堡双校校园平面地图对比_终版.pdf")
subprocess.run([
    CHROME, "--headless=new", "--disable-gpu", "--no-sandbox",
    "--user-data-dir=/tmp/chrome_pgh_atlas",
    "--print-to-pdf-no-header",
    f"--print-to-pdf={pdf_out}",
    f"file://{a2_html_path}"
], check=True, capture_output=True)
print(f"Rendered A2 3-page PDF: {pdf_out} ({os.path.getsize(pdf_out):,} bytes)")

png_files = [
    (1, os.path.join(OUT_DIR, "曼大与匹兹堡双校校园平面对比_01_同比例双板块主图.png")),
    (2, os.path.join(OUT_DIR, "曼大与匹兹堡双校校园平面对比_02_匹大与CMU核心放大与汇总.png")),
    (3, os.path.join(OUT_DIR, "曼大与匹兹堡双校校园平面对比_03_三校全建筑分类索引.png")),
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

OV_SVG_HTML = f"""<svg id="ovSvg" viewBox="-1500 -1120 3000 2240" fill-rule="evenodd" stroke-linejoin="round">
<defs><pattern id="ovGrid" width="200" height="200" patternUnits="userSpaceOnUse"><path d="M200 0H0V200" fill="none" stroke="#C5BEB0" stroke-width="1.2" opacity="0.55"/></pattern></defs>
<rect x="-1500" y="-1120" width="3000" height="2240" fill="#F4F1EA"/>
<rect x="-1440" y="-1080" width="2880" height="2160" fill="url(#ovGrid)" stroke="#B7B0A1" stroke-width="2"/>
<line x1="-1440" y1="0" x2="1440" y2="0" stroke="#9EA6AC" stroke-width="1.4" stroke-dasharray="10,8"/>
<line x1="0" y1="-1080" x2="0" y2="1080" stroke="#9EA6AC" stroke-width="1.4" stroke-dasharray="10,8"/>
<g id="ovUom" opacity="0.80">{OV_M}</g>
<g id="ovPGH" opacity="0.86" transform="translate(0,0)" style="cursor:grab">{OV_PGH}</g>
<g id="ovPITT" opacity="0.86" transform="translate(-320,0)" style="cursor:grab;display:none">{OV_PITT}</g>
<g id="ovCMU" opacity="0.88" transform="translate(360,0)" style="cursor:grab;display:none">{OV_CMU}</g>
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
    ("匹兹堡大学 (Pitt)", "板块 · 奥克兰", "#003594", MACRO["PITT"]["land_w"], MACRO["PITT"]["fp_w"], MACRO["PITT"]["gfa_w"], MACRO["PITT"]["cov"], MACRO["PITT"]["far"]),
    ("卡内基梅隆 (CMU)", "板块 · 松鼠山缘", "#C41230", MACRO["CMU"]["land_w"], MACRO["CMU"]["fp_w"], MACRO["CMU"]["gfa_w"], MACRO["CMU"]["cov"], MACRO["CMU"]["far"]),
    ("板块合计 (Pitt+CMU)", "双校无缝联动", "#263845", PGH_LAND_W, PGH_FP_W, PGH_GFA_W, PGH_COV, PGH_FAR),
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
<title>三校校园平面地图同比例交互图集 · 曼彻斯特大学 / 板块（匹兹堡大学 + 卡内基梅隆大学）</title>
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

/* Strict proportional side-by-side 2-panel CSS grid: 1560 : 2840 -> exact same scale! */
.bi-grid {{ display: grid; grid-template-columns: 1560fr 2840fr; gap: 14px; align-items: start; }}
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
    <h1>曼彻斯特大学与板块（匹兹堡大学 + 卡内基梅隆大学）同比例校园平面图集</h1>
    <p>严格 <b>1 : 8 000</b> 双板块并排（曼大 1,560×1,920m ｜ 匹大+CMU 板块 2,840×1,920m）+ 匹大/CMU 核心 <b>1 : 4 000</b> 放大 + <b>1 : 1</b> 米制轮廓拖拽叠合 + 222 项全建筑交互检索</p>
    <div class="kpis">{kpi_cards_html}</div>
  </div>
</header>

<div class="bar">
  <div class="bar-in">
    <div class="row">
      <div class="tabs">
        <button class="tab on" data-view="v-bi">双板块同比例并排 (1:8,000)</button>
        <button class="tab" data-view="v-det">匹大与 CMU 2× 核心详图 (1:4,000)</button>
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
        <div class="panel-hd" style="border-bottom-color:#6B4E91"><b style="color:#6B4E91">曼大 · 曼彻斯特大学 (UoM)</b><span>1,560 × 1,920 m · 严格 1:8,000</span></div>
        <div class="stage"><div class="stage-inner">{ns_svg(SVG_UOM, "w1")}</div></div>
      </div>
      <div class="panel">
        <div class="panel-hd" style="border-bottom-color:#003594"><div><b style="color:#003594">板块 · 匹兹堡大学 (Pitt)</b> + <b style="color:#C41230">卡内基梅隆大学 (CMU)</b></div><span>2,840 × 1,920 m · 严格 1:8,000</span></div>
        <div class="stage"><div class="stage-inner">{ns_svg(SVG_PGH_8000, "w1")}</div></div>
      </div>
    </div>
  </section>

  <section id="v-det" class="view">
    <div class="duo-grid">
      <div class="panel">
        <div class="panel-hd" style="border-bottom-color:#003594"><b style="color:#003594">匹兹堡大学核心 2× 详图（奥克兰主校区）</b><span>1,100 × 820 m · 严格 1:4,000</span></div>
        <div class="stage"><div class="stage-inner">{ns_svg(SVG_PITT_4000, "w2")}</div></div>
      </div>
      <div class="panel">
        <div class="panel-hd" style="border-bottom-color:#C41230"><b style="color:#C41230">卡内基梅隆大学 2× 详图（匹兹堡主校区）</b><span>1,100 × 820 m · 严格 1:4,000</span></div>
        <div class="stage"><div class="stage-inner">{ns_svg(SVG_CMU_4000, "w2")}</div></div>
      </div>
    </div>
  </section>

  <section id="v-ov" class="view">
    <div class="ov-wrap">
      <div class="ov-stage">{OV_SVG_HTML}</div>
      <div class="ov-ctrl">
        <h3 style="margin:0;font-size:15px">1:1 米制轮廓拖拽叠合（每格 200m）</h3>
        <p style="margin:0;font-size:12.5px;color:var(--sub)">底图为 <b>曼彻斯特大学</b>（紫色）；用鼠标直接拖拽 <b>匹大+CMU 整体板块</b>（蓝+红）或切换为 <b>单校独立拖拽</b>，1:1 真实米制尺度叠合曼大牛津路，直观比对校园物理体量。</p>
        <label>叠合模式
          <select id="ovMode" style="padding:3px 6px;border:1px solid var(--rule);border-radius:4px">
            <option value="combined">整体板块（匹大+CMU 联动）</option>
            <option value="split">双校独立（分别拖拽 Pitt / CMU）</option>
          </select>
        </label>
        <label id="dragLbl" style="display:none">当前拖拽目标
          <select id="dragTgt" style="padding:3px 6px;border:1px solid var(--rule);border-radius:4px">
            <option value="ovPITT">匹兹堡大学 (Pitt · 蓝)</option>
            <option value="ovCMU">卡内基梅隆 (CMU · 红)</option>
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
const ovPos = {{ ovPGH: [0, 0], ovPITT: [-320, 0], ovCMU: [360, 0] }};
let drag = null;
const ovSvg = document.getElementById("ovSvg");
const ovMode = document.getElementById("ovMode");
const dragLbl = document.getElementById("dragLbl");
ovMode.addEventListener("change", () => {{
  const split = ovMode.value === "split";
  document.getElementById("ovPGH").style.display = split ? "none" : "";
  document.getElementById("ovPITT").style.display = split ? "" : "none";
  document.getElementById("ovCMU").style.display = split ? "" : "none";
  dragLbl.style.display = split ? "flex" : "none";
}});
ovSvg.addEventListener("pointerdown", e => {{
  const tid = ovMode.value === "split" ? document.getElementById("dragTgt").value : "ovPGH";
  drag = {{ tid, sx: e.clientX, sy: e.clientY, ox: ovPos[tid][0], oy: ovPos[tid][1] }};
  ovSvg.setPointerCapture(e.pointerId);
}});
ovSvg.addEventListener("pointermove", e => {{
  if (!drag) return;
  const r = ovSvg.getBoundingClientRect();
  const scale = 3000 / r.width;
  const nx = drag.ox + (e.clientX - drag.sx) * scale;
  const ny = drag.oy + (e.clientY - drag.sy) * scale;
  ovPos[drag.tid] = [nx, ny];
  document.getElementById(drag.tid).setAttribute("transform", `translate(${{nx.toFixed(1)}},${{ny.toFixed(1)}})`);
}});
ovSvg.addEventListener("pointerup", () => drag = null);
document.getElementById("opM").addEventListener("input", e => document.getElementById("ovUom").setAttribute("opacity", e.target.value / 100));
document.getElementById("ovReset").addEventListener("click", () => {{
  ovPos.ovPGH = [0, 0]; ovPos.ovPITT = [-320, 0]; ovPos.ovCMU = [360, 0];
  document.getElementById("ovPGH").setAttribute("transform", "translate(0,0)");
  document.getElementById("ovPITT").setAttribute("transform", "translate(-320,0)");
  document.getElementById("ovCMU").setAttribute("transform", "translate(360,0)");
}});

applyFilters();
</script>
</body>
</html>"""

web_out = os.path.join(OUT_DIR, "曼大与匹兹堡双校校园平面地图对比_终版.html")
with open(web_out, "w", encoding="utf-8") as f:
    f.write(WEB_HTML)
print(f"Saved Interactive Web Atlas: {web_out} ({os.path.getsize(web_out):,} bytes)")
print("ALL PLATES & WEB ATLAS GENERATED SUCCESSFULLY!")
