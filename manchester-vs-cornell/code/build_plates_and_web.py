#!/usr/bin/env python3
"""Build:
1. A2 Landscape 3-Page Strict-Scale Vector Atlas -> PDF + 3 x 4K PNGs (via Chrome headless + Ghostscript):
   - 曼大与康奈尔校园平面地图对比_终版.pdf
   - 曼大与康奈尔校园平面对比_01_同比例双校主图.png (strict 1:10,000: ALL 4 UoM zones + complete 3.36x3.00km Cornell Ithaca campus!)
   - 曼大与康奈尔校园平面对比_02_康奈尔双核放大与指标汇总.png (strict 1:5,000 2.0x twin-core enlargement + 7-cat & precinct tables!)
   - 曼大与康奈尔校园平面对比_03_两校全建筑分类索引.png (196-item exact 28-row symmetric two-university visual directory!)
2. Interactive Two-University Same-Scale Web Atlas:
   - 曼大与康奈尔校园平面地图对比_终版.html
"""
import json
import os
import re
import subprocess
from html import escape

BASE = "/Users/zhangqiyue/Desktop/room/cornell_manchester_work"
SVG_DIR = os.path.join(BASE, "svgs")
OUT_DIR = "/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与康奈尔大学_终版"
os.makedirs(OUT_DIR, exist_ok=True)

REF_HTML_PATH = "/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与哥伦比亚大学_精修版/曼大与哥大校园平面地图对比_精修版.html"

DATA = json.load(open(os.path.join(BASE, "two_schools_data.json"), encoding="utf-8"))
META = DATA["school_meta"]
MACRO = DATA["macro"]
ITEMS = DATA["items"]

CAT_ORDER = ["教学", "科研", "行政", "生活", "体育", "文博", "医疗"]
CAT_META = {
    "教学": ("#2E5E99", "#1C3D66", "教学", "Academic"),
    "科研": ("#1D7E76", "#11524D", "科研", "Research"),
    "行政": ("#C45A3B", "#873822", "行政", "Administration"),
    "生活": ("#D8932F", "#946017", "生活及活动", "Living & Student Life"),
    "体育": ("#5E8F43", "#3B5E28", "体育", "Sports & Athletics"),
    "文博": ("#764F9A", "#4C3068", "图书及文化", "Libraries & Culture"),
    "医疗": ("#BA4472", "#7D284A", "医疗及兽医", "Health & Vet Med"),
}

# Load verbatim Manchester SVGs (M 2160x2160m, R Deansgate 896x768m, A Fallowfield 896x768m) & ovBase
ref_html = open(REF_HTML_PATH, encoding="utf-8").read()
def extract_ref_svg(code):
    m = re.search(rf'<svg[^>]*data-site="{code}"[^>]*>.*?</svg>', ref_html, re.S)
    assert m, f"Missing ref svg {code}"
    return re.sub(r'data-id="w[A-Z]-([A-Z]\d+)"', r'data-id="\1"', m.group(0))

SVG_M = extract_ref_svg("M")
SVG_R = extract_ref_svg("R")
SVG_A = extract_ref_svg("A")
OV_M = re.search(r'<g id="ovBase"[^>]*>(.*?)</g>', ref_html, re.S).group(1)

SVG_CU_10000 = open(os.path.join(SVG_DIR, "svg_cornell_10000.svg"), encoding="utf-8").read()
SVG_CU_WEST  = open(os.path.join(SVG_DIR, "svg_cornell_west_5000.svg"), encoding="utf-8").read()
SVG_CU_EAST  = open(os.path.join(SVG_DIR, "svg_cornell_east_5000.svg"), encoding="utf-8").read()
OV_CU        = open(os.path.join(SVG_DIR, "ov_CU_paths.txt"), encoding="utf-8").read()

def ns_svg(svg_str, tag):
    s = re.sub(r'id="(ht-[^"]+|clip[^"]*)"', rf'id="\1-{tag}"', svg_str)
    s = re.sub(r'url\(#(ht-[^)]+|clip[^)]*)\)', rf'url(#\1-{tag})', s)
    return s

# ------------------------------------------------------------------------------
# SCALE BARS & COMPASS SVGs (Strict Physical Millimeters for A2 Print!)
# ------------------------------------------------------------------------------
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

SCALE_BAR_5000 = """<svg width="56mm" height="9mm" viewBox="0 0 56 9">
  <g font-family="Avenir Next, sans-serif" font-size="2.55" fill="#4B5D69" text-anchor="middle" font-weight="600">
    <text x="1.5" y="3.2">0</text><text x="11.5" y="3.2">50</text><text x="21.5" y="3.2">100</text>
    <text x="31.5" y="3.2">150</text><text x="41.5" y="3.2">200</text><text x="51.2" y="3.2">250 m</text>
  </g>
  <rect x="1.5" y="4.8" width="10.0" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="11.5" y="4.8" width="10.0" height="1.7" fill="#FAF8F2" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="21.5" y="4.8" width="10.0" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="31.5" y="4.8" width="10.0" height="1.7" fill="#FAF8F2" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="41.5" y="4.8" width="10.0" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
</svg>"""

NORTH_SVG = """<svg width="8mm" height="11mm" viewBox="0 0 16 22">
  <text x="8" y="5" text-anchor="middle" font-family="Avenir Next, sans-serif" font-size="5" font-weight="700" fill="#1C2A35">N</text>
  <polygon points="8,7 12.2,20 8,17.2 3.8,20" fill="#1C2A35"/>
  <polygon points="8,8.2 11.4,19 8,16.6" fill="#FAF8F2"/>
</svg>"""

def page_header(no, title, scale_sub, scale_big, bar_svg):
    return f"""<header class="p-hd">
      <div class="p-hd-l">
        <div class="p-kicker">COMPARATIVE CAMPUS CARTOGRAPHY · SAME-SCALE TWO-UNIVERSITY ARCHITECTURAL ATLAS</div>
        <div class="p-title-row">
          <h1>{title}</h1>
          <span class="p-vrule"></span>
          <span class="p-schools">曼彻斯特大学（UoM） &nbsp;/&nbsp; 康奈尔大学（Cornell University）</span>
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
    <span><i style="background:#764F9A"></i><b>图书及文化</b> Libraries & Culture</span>
    <span><i style="background:#BA4472"></i><b>医疗及兽医</b> Health & Vet Med</span>
  </div>
  <div class="p-leg-r">
    <span><b class="bdg" style="background:#6B4E91">UoM</b> 曼彻斯特大学</span>
    <span><b class="bdg" style="background:#B31B1B">Cornell</b> 康奈尔大学</span>
    <span><i class="ht-sw"></i>合作科研机构（Sister / USDA 联邦农健中心）</span>
    <span><i class="bd-sw"></i>康奈尔校园边界（OSM r11625564）</span>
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
# PAGE 1: STRICT 1:10,000 SIDE-BY-SIDE FULL-CAMPUS COMPARISON
# Left Column (UoM — ALL FOUR ZONES AT STRICT 1:10,000!):
#   Top:    SVG_M verbatim (2,160 x 2,160 m -> 216.0 x 216.0 mm + 4.6mm rails = 220.6 x 220.6 mm)
#   Bottom: SVG_R (896 x 768 m -> 89.6 x 76.8 mm) + SVG_A (896 x 768 m -> 89.6 x 76.8 mm) + info strip = 216.0mm wide!
# Right Column (Cornell Complete Ithaca Main Campus AT STRICT 1:10,000!):
#   SVG_CU_10000 (3,360 x 3,000 m -> 336.0 x 300.0 mm + 4.6mm rails = 340.6 x 304.6 mm!)
# ==============================================================================
U = MACRO["UOM"]
C = MACRO["CU"]

def p1_bar_row(label, u_val, u_txt, c_val, c_txt, max_v):
    uw = max(3.5, u_val / max_v * 100)
    cw = max(3.5, c_val / max_v * 100)
    return f"""<div class="cmp-row">
      <div class="cmp-l"><span>{u_txt}</span><div class="cmp-tr cmp-tr-l"><div class="cmp-fi" style="width:{uw:.1f}%;background:#6B4E91"></div></div></div>
      <div class="cmp-m">{label}</div>
      <div class="cmp-r"><div class="cmp-tr"><div class="cmp-fi" style="width:{cw:.1f}%;background:#B31B1B"></div></div><span>{c_txt}</span></div>
    </div>"""

P1_BARS = "".join([
    p1_bar_row("核心用地",   U["land_w"], f"约 {U['land_w']:.1f} 万㎡", C["land_w"], f"约 {C['land_w']:.1f} 万㎡", 320.0),
    p1_bar_row("建筑占地",   U["fp_w"],   f"约 {U['fp_w']:.1f} 万㎡",   C["fp_w"],   f"约 {C['fp_w']:.1f} 万㎡",    55.0),
    p1_bar_row("总建筑面积", U["gfa_w"],  f"约 {U['gfa_w']:.1f} 万㎡",  C["gfa_w"],  f"约 {C['gfa_w']:.1f} 万㎡",  160.0),
    p1_bar_row("建筑覆盖率", U["cov"],    f"约 {U['cov']:.1f}%",        C["cov"],    f"约 {C['cov']:.1f}%",         32.0),
    p1_bar_row("估算容积率", U["far"],    f"约 {U['far']:.2f}",         C["far"],    f"约 {C['far']:.2f}",          1.25),
])

PAGE1 = f"""<section class="page">
  {page_header(1, "两校校园平面与功能分区同比例对照", "A2 横向原尺寸严格同比例", "1 : 10 000", SCALE_BAR_10000)}
  {LEGEND_BAR}
  <div class="p1-maps">
    <div class="p1-col" style="width:220.6mm;">
      <div class="m-hd" style="border-bottom-color:#6B4E91">
        <div><b style="color:#6B4E91">曼彻斯特大学</b> <small>The University of Manchester (UoM)</small></div>
        <span>主校区 2,160×2,160 m + 双飞地同按 1:10,000（终版实测）</span>
      </div>
      {grid_frame("ABCDEF", "123456", 216.0, 216.0, ns_svg(SVG_M, "p1m"))}
      <div class="uom-encl">
        <div class="encl-hd">
          <b>曼大远郊双飞地 · 严格同比例 1 : 10,000 实景对照</b>
          <span>均保持 100 m = 10.0 mm 无缩放，可直接对比康奈尔宿舍与体育片区</span>
        </div>
        <div class="encl-row">
          <div class="encl-box" style="width:89.6mm;">
            <div class="encl-svg" style="width:89.6mm;height:76.8mm;">{ns_svg(SVG_R, "p1r")}</div>
            <div class="encl-tag">丁斯盖特 · John Rylands 图书馆（距主轴 2.0 km）</div>
          </div>
          <div class="encl-box" style="width:89.6mm;">
            <div class="encl-svg" style="width:89.6mm;height:76.8mm;">{ns_svg(SVG_A, "p1a")}</div>
            <div class="encl-tag">法洛菲尔德 · 宿舍区与 Armitage 体育中心（距 2.8 km）</div>
          </div>
          <div class="encl-note">
            <div class="en-t">四片区空间关系</div>
            <p>曼大市区主校区沿牛津路南北贯通，核心本科宿舍与大球场外置南郊 <b>法洛菲尔德</b>（28.9 万㎡），百年古籍馆位于市中心 <b>丁斯盖特</b>。</p>
            <p>两幅飞地图幅均为 <b>896×768 m</b>，与主图及右侧康奈尔严守同一 <b>1:10,000</b> 尺幅。</p>
          </div>
        </div>
      </div>
    </div>

    <div class="p1-col" style="width:340.6mm;">
      <div class="m-hd" style="border-bottom-color:#B31B1B">
        <div><b style="color:#B31B1B">康奈尔大学</b> <small>Cornell University · Ithaca Main Campus</small></div>
        <span>伊萨卡主校全景 3,360 × 3,000 m · 严格 1:10,000（双峡谷、五大片区与 2025–2026 新馆全景）</span>
      </div>
      {grid_frame("ABCDEFGH", "12345678", 336.0, 300.0, ns_svg(SVG_CU_10000, "p1c"))}
    </div>
  </div>

  <div class="p1-bot">
    <div class="p1-card" style="border-left-color:#6B4E91">
      <div class="pc-top"><b>曼大 · 沿牛津路高密串联的都市走廊校</b><span>84 项校有 · 等效 4.1 层</span></div>
      <p>市区四片区净用地 <b>89.04 万㎡</b>，清单 84 项占地 <b>22.52 万㎡</b>（全校总基底 24.71 万㎡，总建面 <b>101.44 万㎡</b>）。教研占比高达 <b>56.7%</b>，依托高覆盖率（27.8%）与高容积率（<b>1.12</b>）在市中心紧凑织补；体育（6.1%）与大宗本科住宿外移法洛菲尔德。</p>
    </div>
    <div class="p1-cmp">
      <div class="cmp-hd"><b style="color:#6B4E91">● 曼大 (UoM)</b><span>规模、密度与强度同口径对照</span><b style="color:#B31B1B">康奈尔 ●</b></div>
      {P1_BARS}
    </div>
    <div class="p1-card" style="border-left-color:#B31B1B">
      <div class="pc-top"><b>康奈尔 · 双峡谷环抱的常春藤公私双轨山丘巨校</b><span>111 项校有 + 1 联邦中心 · 等效 3.0 层</span></div>
      <p>伊萨卡官方核心主校 <b>301.49 万㎡</b>（745 英亩；含峡谷/植物园/高尔夫球场 OSM 连片 555.1 万㎡，东山广义 2,300 英亩），111 项校有主力建筑基底 <b>51.58 万㎡</b>，官方 FCS 清册总建面 <b>152.64 万㎡</b>（1,643 万 GSF）。覆盖率 17.1%、FAR <b>0.51</b>，西私东公（Endowed/SUNY）、双峡谷分隔、体育与兽医体量雄厚。</p>
    </div>
  </div>
  <footer class="p-ft">
    <div><b>同比例与数据说明</b> 全页四幅平面图严守 <b>1 : 10 000</b>（100 m = 10.0 mm）；曼大完全沿用前次终版实测（84 项 / 22.52 万㎡）；康奈尔全部 112 项（407 个官方 FCS Production GIS 调查多边形）经 WGS84 椭球投影、0.5 m 网格并集去重与全量零重叠校验实测（含人类生态楼与下沉车库垂直去重 3,226 ㎡），GFA 100% 采信康奈尔官方 FCS Facilities Inventory 逐栋清册，斜线 USDA 联邦霍利中心（1,620 ㎡）不计入校有合计。</div>
    <div>资料来源：曼大前次终版实测（2026.10 校图） · 康奈尔大学官方 2026.02 校园图、FCS GIS 与 Facilities Inventory · OSM　｜　第 01 / 03 页 · 2026.12.30</div>
  </footer>
</section>"""

# ==============================================================================
# PAGE 2: STRICT 1:5,000 (2.0x) CORNELL TWIN-CORE ENLARGEMENTS + ANALYTICAL TABLES
# Left:  West Campus, Arts Quad, Central & Engineering Core (1,375 x 1,050 m -> 275.0 x 210.0 mm)
# Right: Ag Quad, Bio/Life Sci, Athletics Precinct & Vet Medical Core (1,375 x 1,050 m -> 275.0 x 210.0 mm)
# ==============================================================================
cat_trs = []
for c in CAT_ORDER:
    uc = U["cats"][c]
    cc = C["cats"][c]
    ratio = cc["fp"] / uc["fp"] if uc["fp"] else 0
    cat_trs.append(f"""<tr>
      <td><i style="background:{CAT_META[c][0]}"></i><b>{CAT_META[c][2]}</b></td>
      <td class="r">{uc['n']}</td>
      <td class="r">{uc['fp']:,} <small>({uc['pct']:.1f}%)</small></td>
      <td class="r">{cc['n']}</td>
      <td class="r">{cc['fp']:,} <small>({cc['pct']:.1f}%)</small></td>
      <td class="r">{ratio:.1f}×</td>
    </tr>""")
cat_trs.append(f"""<tr class="tot">
  <td><b>校有主体合计</b></td>
  <td class="r"><b>{U['n_own']}</b></td>
  <td class="r"><b>{U['fp_list']:,}</b> <small>(100%)</small></td>
  <td class="r"><b>{C['n_own']}</b></td>
  <td class="r"><b>{C['fp_list']:,}</b> <small>(100%)</small></td>
  <td class="r"><b>{C['fp_list']/U['fp_list']:.2f}×</b></td>
</tr>""")

def stacked_bar(lbl, col, cats, tot_fp):
    segs = []
    for c in CAT_ORDER:
        pct = cats[c]["fp"] / tot_fp * 100.0
        txt = f"{pct:.0f}%" if pct >= 5.5 else ""
        segs.append(f'<div class="stk-seg" style="width:{pct:.2f}%;background:{CAT_META[c][0]}">{txt}</div>')
    return f'<div class="stk-row"><span class="stk-lbl" style="color:{col}">{lbl}</span><div class="stk-bar">{"".join(segs)}</div></div>'

STK_MIX = stacked_bar("曼大 UoM", "#6B4E91", U["cats"], U["fp_list"]) + stacked_bar("康奈尔 CU", "#B31B1B", C["cats"], C["fp_list"])

DIST_ROWS = [
    ("曼大 · 牛津路及萨克维尔主轴",    "53.30",  "19.87", "86.9",  "37.3%", "1.61"),
    ("曼大 · 法洛菲尔德飞地（宿/体）", "28.90",  "2.93",  "9.0",   "10.1%", "0.31"),
    ("曼大 · 维多利亚公园与丁斯盖特",  "6.84",   "1.91",  "5.5",   "27.9%", "0.80"),
    ("曼大市区四片区总计（终版实测）", "89.04",  "24.71", "101.4", "27.8%", "1.12"),
    ("康奈尔 · 中央核心（文理/工/商/法）", "—",  "14.54", "62.6",  "—",     "4.3层*"),
    ("康奈尔 · 西区书院与北区宿舍城",     "—",   "10.40", "34.7",  "—",     "3.3层*"),
    ("康奈尔 · 南核体育竞技与能源设施",   "—",   "9.12",  "15.0",  "—",     "1.6层*"),
    ("康奈尔 · 农院/东校科研与兽医城",    "—",   "17.53", "40.3",  "—",     "2.3层*"),
    ("康奈尔主校合计（745英亩 / 111项）","301.49","51.58","152.6", "17.1%", "0.51"),
    ("康奈尔 OSM 连片含峡谷植物园高尔夫","555.14","52.19","152.6", "9.4%",  "0.27"),
]
dist_trs = []
for idx, (nm, ld, fp, gfa, cov, far) in enumerate(DIST_ROWS):
    cls = ' class="tot"' if idx in (3, 8) else (' class="sub-tot"' if idx == 9 else "")
    dist_trs.append(f'<tr{cls}><td>{nm}</td><td class="r">{ld}</td><td class="r">{fp}</td><td class="r">{gfa}</td><td class="r">{cov}</td><td class="r">{far}</td></tr>')

PAGE2 = f"""<section class="page">
  {page_header(2, "康奈尔东西双核 2.0× 精密放大与两校空间指标汇总", "核心区严格放大比例", "1 : 5 000", SCALE_BAR_5000)}
  {LEGEND_BAR}
  <div class="p2-top">
    <div class="p2-det" style="width:279.6mm;">
      <div class="m-hd" style="border-bottom-color:#2E5E99">
        <div><b style="color:#2E5E99">康奈尔西中核 · 西区书院、文理/工程双四方院与钟楼（2.0× 放大）</b> <small>West Campus, Arts & Engineering Quads</small></div>
        <span>1,375 × 1,050 m · 严格 1:5,000</span>
      </div>
      {grid_frame("ABCDE", "1234", 275.0, 210.0, ns_svg(SVG_CU_WEST, "p2w"))}
    </div>
    <div class="p2-det" style="width:279.6mm;">
      <div class="m-hd" style="border-bottom-color:#BA4472">
        <div><b style="color:#BA4472">康奈尔中东核 · 农院四方院、生命科学、体育城与兽医城（2.0× 放大）</b> <small>Ag Quad, Athletics & Vet Medical City</small></div>
        <span>1,375 × 1,050 m · 严格 1:5,000</span>
      </div>
      {grid_frame("ABCDE", "1234", 275.0, 210.0, ns_svg(SVG_CU_EAST, "p2e"))}
    </div>
  </div>

  <div class="p2-bot">
    <div class="p2-col">
      <div class="sub-hd"><b>两校七大功能分区建筑占地对比（㎡）</b><span>校有主体 · 含结构堆叠条</span></div>
      <table class="mini-tbl">
        <thead><tr><th>功能分区</th><th class="r">曼大项</th><th class="r">曼大占地(占比)</th><th class="r">康奈尔</th><th class="r">康奈尔占地(占比)</th><th class="r">倍率</th></tr></thead>
        <tbody>{"".join(cat_trs)}</tbody>
      </table>
      <div class="stk-box">
        <div class="stk-hd"><b>七大功能占地结构占比对比（%）</b><span>教 / 研 / 行 / 生 / 体 / 文 / 医</span></div>
        {STK_MIX}
      </div>
    </div>

    <div class="p2-col">
      <div class="sub-hd"><b>两校分片区用地、建面与容积率核算</b><span>单位：万㎡（*为等效层数）</span></div>
      <table class="mini-tbl">
        <thead><tr><th>高校 / 空间片区</th><th class="r">用地</th><th class="r">占地</th><th class="r">建面</th><th class="r">覆盖率</th><th class="r">FAR/层</th></tr></thead>
        <tbody>{"".join(dist_trs)}</tbody>
      </table>
      <div class="t-foot"><b>官方交叉核验与双轨制结构：</b>曼大 HESA GIA 逾 88.7 万㎡，终版总建面估算 101.4 万㎡；康奈尔 111 项校有主力建筑 100% 采信官方 FCS Facilities Inventory 逐栋 GSF，合计 <b>1,643 万 GSF（152.64 万㎡）</b>，覆盖图幅全部 548 栋校产 <b>98.8%</b> 基底与逾 <b>99%</b> 建面。按所有制：<b>私立捐赠学院（Endowed）</b>60.31 万㎡、<b>纽约州立契约学院（SUNY Contract）</b>40.73 万㎡、<b>学生生活与体育（SCL）</b>47.93 万㎡、混合/校产 3.67 万㎡。</div>
    </div>

    <div class="p2-col">
      <div class="sub-hd"><b>空间布局与功能分区四大核心差异</b><span>英式都市单轴 vs 常春藤峡谷双轨</span></div>
      <div class="diff-cards">
        <div class="d-item" style="border-left-color:#2E5E99">
          <b>1. 地形骨架：平坦都市公交主轴 vs 双大峡谷高地四方院</b>
          <p>曼大沿牛津路 2 km 线性织补平地街区（FAR 1.12）；康奈尔雄踞伊萨卡东山坡顶，被<b>瀑布溪与卡斯卡迪拉双深峡谷</b>天然界定，靠 70 余座跨谷桥梁串联西区大草坡、文理/工程/农业三大四方院与北区宿舍城。</p>
        </div>
        <div class="d-item" style="border-left-color:#BA4472">
          <b>2. 独特的“西私东公”双轨体制与医疗空间分化</b>
          <p>康奈尔是常春藤唯一公私合营土地赠与大学：西/中核为私立 Endowed 学院，东翼为纽约州立契约学院（CALS/HumEc/ILR/兽医）；其<b>人医学院（Weill Cornell）远置纽约曼哈顿</b>，伊萨卡主校则坐拥全美第一兽医医疗城（4.42 万㎡基底），与曼大牛津路原位嵌合皇家医院截然不同。</p>
        </div>
        <div class="d-item" style="border-left-color:#D8932F">
          <b>3. 住校书院与体育体量级差：生活 3.5× · 体育 4.8×</b>
          <p>曼大本科住宿与大球场外迁 2.8 km 外法洛菲尔德；康奈尔则凭西区五大住宿书院、2021–2022 北区 NCRE 五座新建大一宿舍与哈斯布鲁克村形成 <b>11.29 万㎡</b> 住校带，并以谢尔科普夫球场、莱纳冰球馆及 2026 梅尼格室内草坪馆成就 <b>6.57 万㎡</b> 体育集群（曼大的 4.78 倍）。</p>
        </div>
        <div class="d-item" style="border-left-color:#1D7E76">
          <b>4. 生态能源自给与高精科研：同步辐射环 + 深水湖冷</b>
          <p>区别于曼大高度依赖城市市政，康奈尔校内自建热电联产厂、卡尤加湖深水制冷站、净水厂与 400 万册典藏库，更在校友球场正下方埋设周长 768 m <b>威尔逊同步辐射加速器环（CHESS）</b>、在文理草坪下深埋三层克罗赫亚洲珍本馆，实现生态与大科学装置共存。</p>
        </div>
      </div>
    </div>
  </div>
  <footer class="p-ft">
    <div><b>详图阅读指引</b> 本页两幅康奈尔详图严格按 <b>1 : 5 000</b>（主图 2.0 倍）构成东西贯通全景走廊：左图精细呈现西区书院群、图书馆大草坡、文理四方院（创校三石楼、奥林/尤里斯/钟楼、贝聿铭美术馆、米尔斯坦馆）及工程四方院（杜菲尔德、盖茨、2025 新 CIS 楼）；右图逐一标注农院四方院、威尔生命科学、谢尔科普夫/莱纳/2026 梅尼格体育城与东区兽医医疗城。</div>
    <div>第 02 / 03 页 · 完整两校 196 项全建筑分类网格索引见第 03 页　｜　2026.12.30</div>
  </footer>
</section>"""

# ==============================================================================
# PAGE 3: FULL 196-BUILDING TWO-UNIVERSITY DIRECTORY & GRID INDEX
# Left:  UoM (84 items -> 3 cols x 28 rows)
# Right: Cornell (112 items -> 4 cols x 28 rows) — EXACT 28-ROW SYMMETRY!!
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
            nm = f"{cn}（{code}）" if code and code not in cn and len(cn) <= 13 else cn
        cell = r.get("cell", "—")
        fp = f"约{r['val']:,}"
        out.append(f'<div class="ix-row"><i class="ix-sw" style="background:{col}"></i><span class="ix-id">{r["id"]}</span><span class="ix-nm">{escape(nm)}</span><span class="ix-fp">{fp}</span><span class="ix-cl">{escape(cell)}</span></div>')
    return out

def chunk_cols(rows, ncols):
    per = (len(rows) + ncols - 1) // ncols
    return "".join(f'<div class="ix-col">{"".join(rows[i*per:(i+1)*per])}</div>' for i in range(ncols))

uom_ix = build_index_rows([x for x in ITEMS if x["school"] == "UOM"], show_cn=False)
cu_ix  = build_index_rows([x for x in ITEMS if x["school"] == "CU"],  show_cn=True)

PAGE3 = f"""<section class="page">
  {page_header(3, "两校全量 196 项主要建筑分类、占地估算与网格索引", "完整图幅目录索引", "196 项", SCALE_BAR_10000)}
  {LEGEND_BAR}
  <div class="p3-grid">
    <div class="p3-sec">
      <div class="ix-hd" style="border-bottom-color:#6B4E91"><b style="color:#6B4E91">曼彻斯特大学（M01–M84，共 84 项 · 清单占地约 225,180 ㎡）</b><span>沿用前次终版实测 · 单位 ㎡ · 网格</span></div>
      <div class="ix-cols-3">{chunk_cols(uom_ix, 3)}</div>
    </div>
    <div class="p3-sec">
      <div class="ix-hd" style="border-bottom-color:#B31B1B"><b style="color:#B31B1B">康奈尔大学（C01–C112，111 项校有约 515,810 ㎡；C54 为联邦 USDA 合作）</b><span>FCS GIS 实测 · 单位 ㎡ · 网格</span></div>
      <div class="ix-cols-4">{chunk_cols(cu_ix, 4)}</div>
    </div>
  </div>
  <footer class="p-ft">
    <div><b>索引与口径说明</b> 本索引涵盖两校全部 196 项（曼大 84 项全量沿用前次终版实测；康奈尔 111 项核心校有建筑/组团 + 1 项联邦 USDA 霍利中心 C54，共计 407 个官方 FCS GIS 多边形经零重叠校验并取整至 10 ㎡）；各建筑完整英文官方名、官方楼号、Endowed/Contract/SCL 所有制分区、具体用途与官方 FCS 逐栋 GSF/GFA 详载于配套 Excel 数据簿与 Markdown 报告。</div>
    <div>第 03 / 03 页 · 曼彻斯特大学与康奈尔大学校园空间布局终版图集　｜　2026.12.30</div>
  </footer>
</section>"""

A2_HTML = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>曼彻斯特大学与康奈尔大学校园平面地图对比 · A2 终版图册</title>
<style>
@page {{ size: 594mm 420mm; margin: 0; }}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; padding: 0; background: #F6F3EC; color: #1C2A35; font-family: "PingFang SC", "Hiragino Sans GB", "Avenir Next", -apple-system, sans-serif; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
.page {{ width: 594mm; height: 420mm; padding: 8.5mm 13mm 7.5mm; background: #F6F3EC; display: flex; flex-direction: column; page-break-after: always; overflow: hidden; }}
.page:last-child {{ page-break-after: auto; }}

.p-hd {{ display: flex; justify-content: space-between; align-items: flex-end; border-bottom: 0.6mm solid #1C2A35; padding-bottom: 1.8mm; }}
.p-kicker {{ font-family: "Avenir Next", sans-serif; font-size: 2.55mm; letter-spacing: 0.14em; font-weight: 700; color: #5A6B76; margin-bottom: 0.6mm; }}
.p-title-row {{ display: flex; align-items: baseline; gap: 3.5mm; }}
.p-title-row h1 {{ margin: 0; font-size: 7.2mm; font-weight: 700; letter-spacing: -0.01em; line-height: 1.06; }}
.p-vrule {{ width: 0.35mm; height: 6.0mm; background: #B8B1A3; display: inline-block; align-self: center; }}
.p-schools {{ font-size: 4.0mm; color: #4A5C68; font-weight: 500; }}
.p-hd-r {{ display: flex; align-items: center; gap: 4mm; }}
.p-scale-lbl {{ text-align: right; line-height: 1.1; }}
.p-scale-lbl span {{ display: block; font-size: 2.3mm; color: #6C7D87; }}
.p-scale-lbl b {{ font-family: "Avenir Next", sans-serif; font-size: 5.0mm; font-weight: 700; }}
.p-num {{ font-family: "Avenir Next", sans-serif; display: flex; align-items: baseline; gap: 0.6mm; }}
.p-num b {{ font-size: 7.0mm; font-weight: 700; color: #1C2A35; }}
.p-num span {{ font-size: 3.1mm; color: #7C8B94; }}

.p-legend {{ display: flex; justify-content: space-between; align-items: center; padding: 1.7mm 0; border-bottom: 0.25mm solid #CFC8BA; font-size: 2.6mm; color: #364A57; }}
.p-leg-l, .p-leg-r {{ display: flex; align-items: center; gap: 3.4mm; flex-wrap: nowrap; }}
.p-leg-l span, .p-leg-r span {{ display: inline-flex; align-items: center; gap: 1.0mm; white-space: nowrap; }}
.p-leg-l i {{ width: 2.9mm; height: 2.9mm; border-radius: 0.5mm; display: inline-block; }}
.bdg {{ display: inline-block; padding: 0.2mm 1.3mm; border-radius: 0.6mm; color: #FFF; font-family: "Avenir Next", sans-serif; font-size: 2.15mm; font-weight: 700; }}
.ht-sw {{ width: 3.4mm; height: 2.9mm; border-radius: 0.5mm; display: inline-block; border: 0.25mm solid #11524D; background: repeating-linear-gradient(45deg, #1D7E76, #1D7E76 0.8mm, #FAF8F2 0.8mm, #FAF8F2 1.5mm); }}
.bd-sw {{ width: 4.0mm; height: 0; border-top: 0.55mm dashed #B31B1B; display: inline-block; }}

.m-hd {{ display: flex; justify-content: space-between; align-items: baseline; border-bottom: 0.55mm solid #1C2A35; padding-bottom: 0.8mm; margin-bottom: 1.0mm; }}
.m-hd b {{ font-size: 3.7mm; font-weight: 700; }}
.m-hd small {{ font-family: "Avenir Next", sans-serif; font-size: 2.4mm; color: #647682; margin-left: 1.0mm; }}
.m-hd span {{ font-size: 2.35mm; color: #5D6F7A; font-weight: 500; }}

.g-wrap {{ display: flex; flex-direction: column; }}
.g-top, .g-bot {{ display: flex; justify-content: space-around; font-family: "Avenir Next", sans-serif; font-size: 2.0mm; font-weight: 600; color: #6E7E88; line-height: 2.3mm; }}
.g-mid {{ display: flex; align-items: stretch; }}
.g-side {{ width: 2.3mm; display: flex; flex-direction: column; justify-content: space-around; align-items: center; font-family: "Avenir Next", sans-serif; font-size: 2.0mm; font-weight: 600; color: #6E7E88; }}
.g-box {{ overflow: hidden; border: 0.28mm solid #9E978B; background: #F4F1EA; flex: none; }}
.g-box svg {{ width: 100%; height: 100%; display: block; }}

/* PAGE 1 LAYOUT */
.p1-maps {{ display: flex; justify-content: space-between; align-items: flex-start; margin-top: 2.0mm; }}
.p1-col {{ display: flex; flex-direction: column; }}
.uom-encl {{ margin-top: 3.6mm; padding-left: 2.3mm; width: 218.3mm; }}
.encl-hd {{ display: flex; justify-content: space-between; align-items: baseline; border-bottom: 0.35mm solid #6B4E91; padding-bottom: 0.7mm; margin-bottom: 1.1mm; }}
.encl-hd b {{ font-size: 2.65mm; color: #6B4E91; }}
.encl-hd span {{ font-size: 2.1mm; color: #627480; }}
.encl-row {{ display: flex; gap: 2.2mm; align-items: stretch; }}
.encl-box {{ position: relative; flex: none; }}
.encl-svg {{ border: 0.26mm solid #9E978B; overflow: hidden; background: #F4F1EA; }}
.encl-svg svg {{ width: 100%; height: 100%; display: block; }}
.encl-tag {{ position: absolute; left: 1.2mm; bottom: 1.2mm; background: rgba(252,251,247,0.93); border: 0.2mm solid #B8B1A3; border-radius: 0.6mm; padding: 0.5mm 1.4mm; font-size: 2.05mm; font-weight: 600; color: #1C2A35; }}
.encl-note {{ flex: 1; background: #FCFBF7; border: 0.22mm solid #D6CFC2; border-radius: 0.7mm; padding: 2.0mm 2.2mm; display: flex; flex-direction: column; justify-content: center; gap: 1.8mm; }}
.en-t {{ font-size: 2.45mm; font-weight: 700; color: #6B4E91; border-bottom: 0.2mm solid #E1DACD; padding-bottom: 0.8mm; }}
.encl-note p {{ margin: 0; font-size: 2.12mm; line-height: 1.5; color: #3D505C; }}

.p1-bot {{ display: grid; grid-template-columns: 1.04fr 1.12fr 1.12fr; gap: 4.5mm; margin-top: 3.4mm; flex: 1; align-items: stretch; }}
.p1-card {{ background: #FCFBF7; border: 0.24mm solid #D6CFC2; border-left: 1.1mm solid #1C2A35; border-radius: 0.8mm; padding: 3.2mm 4.0mm; display: flex; flex-direction: column; justify-content: center; gap: 1.8mm; }}
.pc-top {{ display: flex; justify-content: space-between; align-items: baseline; border-bottom: 0.2mm solid #E3DDD0; padding-bottom: 1.1mm; }}
.pc-top b {{ font-size: 3.2mm; color: #1C2A35; }}
.pc-top span {{ font-size: 2.3mm; color: #60727E; font-weight: 600; }}
.p1-card p {{ margin: 0; font-size: 2.62mm; line-height: 1.56; color: #334652; }}

.p1-cmp {{ background: #FCFBF7; border: 0.24mm solid #D6CFC2; border-radius: 0.8mm; padding: 2.8mm 3.8mm; display: flex; flex-direction: column; justify-content: space-between; }}
.cmp-hd {{ display: flex; justify-content: space-between; align-items: baseline; font-size: 2.45mm; border-bottom: 0.22mm solid #DDD6C8; padding-bottom: 0.9mm; margin-bottom: 1.0mm; }}
.cmp-hd span {{ font-weight: 700; color: #3B4E5A; }}
.cmp-row {{ display: grid; grid-template-columns: 1fr 18mm 1fr; align-items: center; gap: 1.6mm; font-size: 2.38mm; }}
.cmp-m {{ text-align: center; font-weight: 700; color: #263845; white-space: nowrap; }}
.cmp-l, .cmp-r {{ display: flex; align-items: center; gap: 1.4mm; }}
.cmp-l {{ justify-content: flex-end; }}
.cmp-l span, .cmp-r span {{ font-variant-numeric: tabular-nums; font-weight: 600; color: #334652; white-space: nowrap; font-size: 2.28mm; }}
.cmp-tr {{ width: 32mm; height: 2.4mm; background: #EAE5DA; border-radius: 0.4mm; overflow: hidden; display: flex; }}
.cmp-tr-l {{ justify-content: flex-end; }}
.cmp-fi {{ height: 100%; border-radius: 0.4mm; }}

/* PAGE 2 LAYOUT */
.p2-top {{ display: flex; justify-content: space-between; align-items: flex-start; margin-top: 2.4mm; }}
.p2-det {{ display: flex; flex-direction: column; }}
.p2-bot {{ display: grid; grid-template-columns: 1.05fr 1.10fr 1.14fr; gap: 5.0mm; margin-top: 4.2mm; flex: 1; align-items: stretch; }}
.p2-col {{ display: flex; flex-direction: column; }}
.sub-hd {{ display: flex; justify-content: space-between; align-items: baseline; border-bottom: 0.45mm solid #1C2A35; padding-bottom: 1.1mm; margin-bottom: 2.1mm; }}
.sub-hd b {{ font-size: 3.5mm; }}
.sub-hd span {{ font-size: 2.4mm; color: #647682; }}

.mini-tbl {{ width: 100%; border-collapse: collapse; font-size: 2.65mm; }}
.mini-tbl th {{ background: #ECE8DE; border-top: 0.35mm solid #1C2A35; border-bottom: 0.25mm solid #B8B1A3; padding: 2.1mm 1.4mm; text-align: left; font-weight: 700; color: #263845; white-space: nowrap; }}
.mini-tbl td {{ border-bottom: 0.16mm solid #E3DDD0; padding: 2.2mm 1.4mm; color: #324653; white-space: nowrap; }}
.mini-tbl tr.tot td {{ background: #F2EFE7; border-top: 0.25mm solid #B8B1A3; border-bottom: 0.32mm solid #8E999E; color: #1C2A35; font-weight: 700; }}
.mini-tbl tr.sub-tot td {{ background: #FAF7F0; color: #4A5C68; font-style: italic; }}
.mini-tbl .r {{ text-align: right; font-variant-numeric: tabular-nums; }}
.mini-tbl small {{ color: #6F808A; font-size: 2.22mm; }}
.mini-tbl i {{ width: 2.35mm; height: 2.35mm; border-radius: 0.4mm; display: inline-block; vertical-align: -0.25mm; margin-right: 1.0mm; }}

.stk-box {{ margin-top: 3.2mm; background: #FCFBF7; border: 0.22mm solid #DDD6C8; border-radius: 0.8mm; padding: 2.6mm 3.0mm; display: flex; flex-direction: column; gap: 2.0mm; }}
.stk-hd {{ display: flex; justify-content: space-between; align-items: baseline; }}
.stk-hd b {{ font-size: 2.7mm; color: #1C2A35; }}
.stk-hd span {{ font-size: 2.2mm; color: #647682; }}
.stk-row {{ display: flex; align-items: center; gap: 2.2mm; }}
.stk-lbl {{ width: 16mm; font-size: 2.5mm; font-weight: 700; flex: none; white-space: nowrap; }}
.stk-bar {{ flex: 1; height: 5.0mm; display: flex; border-radius: 0.6mm; overflow: hidden; border: 0.18mm solid #C5BEB0; }}
.stk-seg {{ height: 100%; display: flex; align-items: center; justify-content: center; font-family: "Avenir Next", sans-serif; font-size: 2.15mm; font-weight: 700; color: #FFFFFF; }}

.t-foot {{ font-size: 2.48mm; color: #4A5C68; margin-top: 2.4mm; line-height: 1.56; background: #FCFBF7; border: 0.2mm solid #DDD6C8; border-radius: 0.8mm; padding: 2.2mm 2.6mm; flex: 1; }}
.diff-cards {{ display: flex; flex-direction: column; gap: 2.6mm; flex: 1; }}
.d-item {{ background: #FCFBF7; border: 0.2mm solid #D8D1C4; border-left: 0.9mm solid #1C2A35; border-radius: 0.6mm; padding: 2.6mm 3.0mm; flex: 1; display: flex; flex-direction: column; justify-content: center; }}
.d-item > b {{ display: block; font-size: 2.82mm; color: #1C2A35; margin-bottom: 0.9mm; }}
.d-item p {{ margin: 0; font-size: 2.50mm; line-height: 1.54; color: #3D505C; }}

/* PAGE 3 LAYOUT (7 columns total: 3 UoM x 28 rows + 4 Cornell x 28 rows!) */
.p3-grid {{ display: grid; grid-template-columns: minmax(0, 0.95fr) minmax(0, 1.38fr); gap: 5.6mm; margin-top: 3.4mm; flex: 1; overflow: hidden; }}
.p3-sec {{ display: flex; flex-direction: column; min-width: 0; overflow: hidden; }}
.ix-hd {{ display: flex; justify-content: space-between; align-items: baseline; border-bottom: 0.55mm solid #1C2A35; padding-bottom: 1.4mm; margin-bottom: 2.2mm; gap: 2mm; }}
.ix-hd b {{ font-size: 3.45mm; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.ix-hd span {{ font-size: 2.4mm; color: #647682; flex: none; }}
.ix-cols-3 {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 3.4mm; }}
.ix-cols-4 {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 3.1mm; }}
.ix-col {{ min-width: 0; overflow: hidden; }}
.ix-row {{ display: flex; align-items: center; gap: 1.15mm; font-size: 2.76mm; line-height: 11.4mm; border-bottom: 0.16mm solid #E3DDD0; color: #243642; min-width: 0; }}
.ix-sw {{ width: 2.35mm; height: 2.35mm; border-radius: 0.4mm; flex: none; }}
.ix-id {{ font-family: "Avenir Next", sans-serif; font-weight: 700; color: #5A6B76; width: 8.2mm; flex: none; font-size: 2.48mm; }}
.ix-nm {{ flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.ix-fp {{ font-family: "Avenir Next", "PingFang SC", sans-serif; color: #526470; font-size: 2.42mm; flex: none; width: 13.4mm; text-align: right; }}
.ix-cl {{ font-family: "Avenir Next", "PingFang SC", sans-serif; font-weight: 700; color: #2E5E99; font-size: 2.42mm; flex: none; width: 6.2mm; text-align: right; white-space: nowrap; }}

.p-ft {{ display: flex; justify-content: space-between; align-items: baseline; gap: 8mm; border-top: 0.28mm solid #BDB6A8; padding-top: 1.4mm; margin-top: 2.0mm; font-size: 2.22mm; color: #5A6C77; }}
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
pdf_out = os.path.join(OUT_DIR, "曼大与康奈尔校园平面地图对比_终版.pdf")
subprocess.run([
    CHROME, "--headless=new", "--disable-gpu", "--no-sandbox",
    "--user-data-dir=/tmp/chrome_cornell_atlas",
    "--print-to-pdf-no-header",
    f"--print-to-pdf={pdf_out}",
    f"file://{a2_html_path}"
], check=True, capture_output=True)
print(f"Rendered A2 3-page PDF: {pdf_out} ({os.path.getsize(pdf_out):,} bytes)")

png_files = [
    (1, os.path.join(OUT_DIR, "曼大与康奈尔校园平面对比_01_同比例双校主图.png")),
    (2, os.path.join(OUT_DIR, "曼大与康奈尔校园平面对比_02_康奈尔双核放大与指标汇总.png")),
    (3, os.path.join(OUT_DIR, "曼大与康奈尔校园平面对比_03_两校全建筑分类索引.png")),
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
# DELIVERABLE 2: INTERACTIVE TWO-UNIVERSITY SAME-SCALE WEB ATLAS (.html)
# ==============================================================================
WEB_ITEMS_JSON = json.dumps([
    {
        "id": x["id"], "school": x["school"],
        "sname": META[x["school"]]["short"], "scol": META[x["school"]]["color"],
        "num": x.get("num", ""), "cell": x.get("cell", ""), "area": x.get("area", ""),
        "cat": x["cat"], "catl": CAT_META[x["cat"]][2], "catc": CAT_META[x["cat"]][0],
        "name": x["name"], "cn": x.get("name_cn", x["name"]),
        "uses": x["uses"], "val": x["val"], "fbasis": x.get("fbasis", "开放图估算"),
        "floors": x.get("floors", ""), "gfa": x.get("gfa"), "gfabasis": x.get("gfabasis", ""),
        "tier": x.get("cu_tier", ""), "partner": bool(x.get("partner")),
    }
    for x in ITEMS
], ensure_ascii=False)

PAIRS = [
    ("旗舰总图书馆", "M36", "C99"),
    ("工程微纳旗舰", "M08", "C40"),
    ("商学院主楼",   "M12", "C12"),
    ("博物馆与艺术", "M31", "C103"),
    ("校级行政总部", "M29", "C55"),
    ("医疗/兽医旗舰","M59", "C107"),
    ("学生活动中心", "M48", "C65"),
    ("旗舰体育场馆", "M06", "C91"),
    ("主力本科宿舍", "M62", "C74"),
]
pair_btns = "".join(
    f'<button class="chip" data-pm="{m}" data-pc="{c}">{lbl}</button>'
    for lbl, m, c in PAIRS
)

WEB_HTML = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>曼彻斯特大学 × 康奈尔大学（Cornell）同比例校园平面地图对比</title>
<style>
:root {{
  --paper: #F6F3EC; --card: #FCFBF7; --ink: #1C2A35; --sub: #4B5D69; --muted: #6C7D87;
  --rule: #D3CCC0; --uom: #6B4E91; --cu: #B31B1B;
}}
* {{ box-sizing: border-box; }}
body {{ margin: 0; background: var(--paper); color: var(--ink); font-family: "PingFang SC", "Hiragino Sans GB", "Avenir Next", -apple-system, sans-serif; }}
header.top {{ background: var(--card); border-bottom: 2px solid var(--ink); padding: 14px 24px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; position: sticky; top: 0; z-index: 30; }}
.brand h1 {{ margin: 0; font-size: 20px; letter-spacing: -0.01em; }}
.brand p {{ margin: 3px 0 0; font-size: 12.5px; color: var(--sub); }}
.tabs {{ display: flex; gap: 8px; flex-wrap: wrap; }}
.tab {{ border: 1px solid var(--rule); background: #EFECE3; color: var(--ink); padding: 7px 14px; border-radius: 6px; cursor: pointer; font-size: 13px; font-weight: 600; transition: .15s; }}
.tab.on {{ background: var(--ink); color: #FFF; border-color: var(--ink); }}

.toolbar {{ background: #F1EEE6; border-bottom: 1px solid var(--rule); padding: 10px 24px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; }}
.chips {{ display: flex; gap: 6px; flex-wrap: wrap; align-items: center; }}
.chip {{ border: 1px solid var(--rule); background: var(--card); color: var(--ink); padding: 4px 10px; border-radius: 99px; font-size: 12px; cursor: pointer; display: inline-flex; align-items: center; gap: 5px; font-weight: 500; }}
.chip.on {{ background: var(--ink); color: #FFF; border-color: var(--ink); }}
.chip i {{ width: 9px; height: 9px; border-radius: 2px; display: inline-block; }}
.zctrl {{ display: flex; align-items: center; gap: 8px; font-size: 12.5px; color: var(--sub); }}

main {{ max-width: 1720px; margin: 0 auto; padding: 18px 22px 60px; }}
.view {{ display: none; }}
.view.on {{ display: block; }}

.pair-bar {{ background: var(--card); border: 1px solid var(--rule); border-radius: 8px; padding: 9px 14px; margin-bottom: 14px; display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 12.5px; }}
.pair-bar b {{ color: var(--ink); }}

.stage-scroll {{ overflow: auto; border: 1px solid var(--rule); background: #EAE6DC; border-radius: 8px; padding: 12px; }}
.stage-inner {{ display: flex; gap: 14px; align-items: flex-start; min-width: 1050px; transition: width .12s; }}
.panel-card {{ background: var(--card); border: 1px solid var(--rule); border-radius: 6px; padding: 10px; display: flex; flex-direction: column; }}
.panel-card h3 {{ margin: 0 0 6px; font-size: 14px; display: flex; justify-content: space-between; align-items: baseline; border-bottom: 2px solid var(--ink); padding-bottom: 5px; }}
.panel-card h3 span {{ font-size: 11.5px; font-weight: 500; color: var(--muted); }}
.svg-host svg {{ width: 100%; height: auto; display: block; border: 1px solid #B5AEA1; }}
.encl-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-top: 8px; }}
.encl-mini {{ background: #F7F4EC; border: 1px solid #C8C1B4; border-radius: 4px; padding: 5px; }}
.encl-mini small {{ display: block; font-size: 11px; color: var(--sub); margin-bottom: 4px; font-weight: 600; }}
.encl-mini svg {{ width: 100%; height: auto; display: block; }}

.building {{ cursor: pointer; transition: opacity .15s, filter .15s; }}
.building:hover {{ filter: brightness(1.12) drop-shadow(0 0 4px rgba(0,0,0,.35)); }}
.building.dim {{ opacity: 0.14; }}
.building.sel path {{ stroke: #111 !important; stroke-width: 3.4px !important; }}

.ov-wrap {{ display: grid; grid-template-columns: 320px 1fr; gap: 16px; align-items: start; }}
.ov-ctl {{ background: var(--card); border: 1px solid var(--rule); border-radius: 8px; padding: 16px; display: flex; flex-direction: column; gap: 12px; font-size: 13px; }}
.ov-box {{ background: var(--card); border: 1px solid var(--rule); border-radius: 8px; padding: 10px; }}
#ovSvg {{ width: 100%; height: 740px; display: block; cursor: grab; touch-action: none; border: 1px solid #B5AEA1; border-radius: 4px; }}
#ovSvg:active {{ cursor: grabbing; }}

.tbl-sec {{ margin-top: 22px; background: var(--card); border: 1px solid var(--rule); border-radius: 8px; padding: 16px; }}
.tbl-hd {{ display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; margin-bottom: 12px; }}
#qBox {{ padding: 7px 12px; border: 1px solid var(--rule); border-radius: 6px; width: 320px; font-size: 13px; }}
.tbl-wrap {{ overflow-x: auto; max-height: 540px; overflow-y: auto; }}
table.dir {{ width: 100%; border-collapse: collapse; font-size: 12.5px; }}
table.dir th {{ position: sticky; top: 0; background: #EFECE3; border-bottom: 2px solid var(--ink); padding: 8px 8px; text-align: left; z-index: 2; }}
table.dir td {{ border-bottom: 1px solid #E5DFD3; padding: 7px 8px; vertical-align: top; }}
table.dir tr:hover {{ background: #F5F1E8; cursor: pointer; }}
table.dir .r {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
.pill {{ display: inline-block; padding: 2px 7px; border-radius: 4px; color: #FFF; font-size: 11px; font-weight: 700; white-space: nowrap; }}

#inspector {{ position: fixed; right: 20px; bottom: 20px; width: 410px; max-width: calc(100vw - 40px); background: var(--card); border: 1px solid #ACA597; border-left: 5px solid var(--ink); border-radius: 8px; box-shadow: 0 12px 32px rgba(20,30,40,.22); padding: 14px 16px; display: none; z-index: 50; }}
#inspector.show {{ display: block; }}
.ins-h {{ display: flex; justify-content: space-between; gap: 8px; align-items: flex-start; }}
.ins-h b {{ font-size: 14.5px; line-height: 1.35; }}
.ins-x {{ border: none; background: transparent; font-size: 19px; cursor: pointer; color: var(--muted); line-height: 1; }}
.ins-tags {{ display: flex; gap: 6px; margin: 7px 0; flex-wrap: wrap; }}
.ins-tags span {{ font-size: 11px; padding: 2px 7px; border-radius: 4px; color: #FFF; font-weight: 600; }}
.ins-body {{ font-size: 12.5px; color: var(--sub); line-height: 1.55; margin: 6px 0 8px; }}
.ins-nums {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; background: #F2EFE7; padding: 8px 10px; border-radius: 5px; font-size: 12px; }}
</style>
</head>
<body>
<header class="top">
  <div class="brand">
    <h1>两校校园平面地图同比例交互图集 · 曼彻斯特大学 × 康奈尔大学（Cornell）</h1>
    <p>严格同比例尺 1:10,000 主图（含曼大全部四片区与康奈尔伊萨卡双峡谷全景） · 1:5,000 东西双核放大 · 1:1 真实米制叠合比尺 · 196 项建筑交互检索</p>
  </div>
  <div class="tabs">
    <button class="tab on" data-view="v-main">01 · 同比例 1:10,000 并排对照</button>
    <button class="tab" data-view="v-zoom">02 · 康奈尔 1:5,000 东西双核放大</button>
    <button class="tab" data-view="v-ov">03 · 1:1 真实米制叠合比尺</button>
  </div>
</header>

<div class="toolbar">
  <div class="chips" id="schChips">
    <button class="chip on" data-sch="ALL">全部两校 (196)</button>
    <button class="chip" data-sch="UOM"><i style="background:#6B4E91"></i>曼彻斯特大学 (84)</button>
    <button class="chip" data-sch="CU"><i style="background:#B31B1B"></i>康奈尔大学 (112)</button>
  </div>
  <div class="chips" id="catChips">
    <button class="chip on" data-cat="ALL">全部功能</button>
    <button class="chip" data-cat="教学"><i style="background:#2E5E99"></i>教学</button>
    <button class="chip" data-cat="科研"><i style="background:#1D7E76"></i>科研</button>
    <button class="chip" data-cat="行政"><i style="background:#C45A3B"></i>行政</button>
    <button class="chip" data-cat="生活"><i style="background:#D8932F"></i>生活及活动</button>
    <button class="chip" data-cat="体育"><i style="background:#5E8F43"></i>体育</button>
    <button class="chip" data-cat="文博"><i style="background:#764F9A"></i>图书及文化</button>
    <button class="chip" data-cat="医疗"><i style="background:#BA4472"></i>医疗及兽医</button>
  </div>
  <div class="zctrl">
    缩放 <input id="zRange" type="range" min="100" max="240" value="100"> <b id="zVal">100%</b>
    <button class="chip" id="zReset">重置</button>
  </div>
</div>

<main>
  <div class="pair-bar">
    <b>地标一键配对高亮：</b>
    {pair_btns}
    <button class="chip" id="pairClr">清除高亮</button>
  </div>

  <!-- VIEW 1: 1:10,000 STRICT SAME-SCALE SIDE BY SIDE -->
  <section id="v-main" class="view on">
    <div class="stage-scroll">
      <div class="stage-inner" style="width:100%;">
        <div class="panel-card" style="flex: 216 0 0;">
          <h3 style="border-bottom-color:var(--uom)"><span style="color:var(--uom);font-size:14.5px;font-weight:700">曼彻斯特大学（UoM）</span><span>主校区 2,160×2,160 m + 双飞地同比例 1:10,000</span></h3>
          <div class="svg-host">{ns_svg(SVG_M, "wm")}</div>
          <div class="encl-grid">
            <div class="encl-mini"><small>飞地 1 · 丁斯盖特 Rylands（896×768 m）</small>{ns_svg(SVG_R, "wr")}</div>
            <div class="encl-mini"><small>飞地 2 · 法洛菲尔德宿舍与体育（896×768 m）</small>{ns_svg(SVG_A, "wa")}</div>
          </div>
        </div>
        <div class="panel-card" style="flex: 336 0 0;">
          <h3 style="border-bottom-color:var(--cu)"><span style="color:var(--cu);font-size:14.5px;font-weight:700">康奈尔大学（Cornell University）</span><span>伊萨卡主校 3,360×3,000 m · 严格同比例 1:10,000</span></h3>
          <div class="svg-host">{ns_svg(SVG_CU_10000, "wc")}</div>
        </div>
      </div>
    </div>
  </section>

  <!-- VIEW 2: 1:5,000 CORNELL TWIN-CORE ENLARGEMENTS -->
  <section id="v-zoom" class="view">
    <div class="stage-scroll">
      <div class="stage-inner" style="width:100%;">
        <div class="panel-card" style="flex:1">
          <h3 style="border-bottom-color:#2E5E99"><span style="color:#2E5E99;font-size:14.5px;font-weight:700">康奈尔西中核 · 西区书院、文理/工程双四方院（1:5,000）</span><span>1,375 × 1,050 m · 2.0× 精密放大</span></h3>
          <div class="svg-host">{ns_svg(SVG_CU_WEST, "ww")}</div>
        </div>
        <div class="panel-card" style="flex:1">
          <h3 style="border-bottom-color:#BA4472"><span style="color:#BA4472;font-size:14.5px;font-weight:700">康奈尔中东核 · 农院四方院、体育城与兽医城（1:5,000）</span><span>1,375 × 1,050 m · 2.0× 精密放大</span></h3>
          <div class="svg-host">{ns_svg(SVG_CU_EAST, "we")}</div>
        </div>
      </div>
    </div>
  </section>

  <!-- VIEW 3: 1:1 TRUE METER DRAG OVERLAY COMPARATOR -->
  <section id="v-ov" class="view">
    <div class="ov-wrap">
      <div class="ov-ctl">
        <h3 style="margin:0;font-size:15px">1:1 真实米制透明叠合比尺</h3>
        <p style="margin:0;color:var(--sub);line-height:1.55">右侧画布中每格为 <b>200 × 200 米</b>。底图固定为<b>曼大牛津路主校区</b>（紫色轮廓），上层为<b>康奈尔伊萨卡主校</b>（七色实测轮廓）。用鼠标直接拖拽康奈尔，可直观感受西区书院—文理/工程/农业三四方院—兽医医疗城绵延 3.1 公里的真实尺度！</p>
        <label>曼大底图透明度 <input id="opM" type="range" min="15" max="100" value="82"></label>
        <label>康奈尔叠层透明度 <input id="opC" type="range" min="20" max="100" value="82"></label>
        <button class="tab" id="ovReset">重置对准中心（文理/农业核心对齐曼大主楼）</button>
        <div style="font-size:12px;color:var(--muted);border-top:1px solid var(--rule);padding-top:10px;line-height:1.6">
          <b>体量速览：</b><br>
          · 曼大市区四片区用地 <b>89.04 万㎡</b>，清单基底 22.52 万㎡（FAR 1.12）<br>
          · 康奈尔核心主校用地 <b>301.49 万㎡</b>（3.39×），清单基底 51.58 万㎡（2.29×），官方建面 <b>152.64 万㎡</b>（FAR 0.51）
        </div>
      </div>
      <div class="ov-box">
        <svg id="ovSvg" viewBox="-1900 -1700 3800 3400" fill-rule="evenodd" stroke-linejoin="round">
          <defs><pattern id="ovGrid" width="200" height="200" patternUnits="userSpaceOnUse"><path d="M200 0H0V200" fill="none" stroke="#C5BEB0" stroke-width="1.5" opacity="0.55"/></pattern></defs>
          <rect x="-1900" y="-1700" width="3800" height="3400" fill="#F4F1EA"/>
          <rect x="-1800" y="-1600" width="3600" height="3200" fill="url(#ovGrid)" stroke="#B7B0A1" stroke-width="2.2"/>
          <line x1="-1800" y1="0" x2="1800" y2="0" stroke="#9EA6AC" stroke-width="1.6" stroke-dasharray="14,10"/>
          <line x1="0" y1="-1600" x2="0" y2="1600" stroke="#9EA6AC" stroke-width="1.6" stroke-dasharray="14,10"/>
          <g id="ovUom" opacity="0.82">{OV_M}</g>
          <g id="ovCu" opacity="0.82" transform="translate(0,0)">{OV_CU}</g>
        </svg>
      </div>
    </div>
  </section>

  <!-- COMPLETE SEARCHABLE DATABASE -->
  <section class="tbl-sec">
    <div class="tbl-hd">
      <div><b style="font-size:16px">两校主要建筑完整数据库（曼大 84 项 + 康奈尔 112 项）</b> <span id="tblCnt" style="font-size:12.5px;color:var(--muted);margin-left:8px"></span></div>
      <input id="qBox" type="search" placeholder="搜索建筑中英文名、官方楼号、学院或具体用途...">
    </div>
    <div class="tbl-wrap">
      <table class="dir">
        <thead><tr><th>编号</th><th>高校</th><th>楼号</th><th>网格</th><th>功能分区</th><th>建筑名称</th><th>具体用途</th><th class="r">占地估算 (㎡)</th><th class="r">官方建面 / 口径</th></tr></thead>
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
let curSch = "ALL", curCat = "ALL", curQ = "", selIds = new Set();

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
    if (q && !(x.id + " " + x.name + " " + x.cn + " " + x.uses + " " + x.num + " " + x.sname + " " + x.tier).toLowerCase().includes(q)) return false;
    matchSet.add(x.id);
    return true;
  }});
  const filtering = (curSch !== "ALL" || curCat !== "ALL" || q !== "" || selIds.size > 0);
  document.querySelectorAll(".building").forEach(g => {{
    const id = g.dataset.id;
    const isSel = selIds.has(id);
    const keep = selIds.size > 0 ? isSel : matchSet.has(id);
    g.classList.toggle("dim", filtering && !keep);
    g.classList.toggle("sel", isSel);
  }});
  document.getElementById("tblCnt").textContent = `当前显示 ${{filtered.length}} / ${{ITEMS.length}} 项`;
  document.getElementById("tblBody").innerHTML = filtered.map(x => `<tr data-id="${{x.id}}">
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
  selIds = new Set([id]);
  applyFilters();
  const box = document.getElementById("inspector");
  box.style.borderLeftColor = x.catc;
  document.getElementById("iName").textContent = `${{x.id}} · ${{x.name}}` + (x.cn && x.cn !== x.name ? `（${{x.cn}}）` : "");
  document.getElementById("iTags").innerHTML =
    `<span style="background:${{x.scol}}">${{x.sname}}</span>` +
    `<span style="background:${{x.catc}}">${{x.catl}}</span>` +
    (x.num ? `<span style="background:#3B505E">楼号 #${{x.num}}</span>` : "") +
    (x.tier ? `<span style="background:#4A5D4E">${{x.tier}}</span>` : "") +
    (x.cell ? `<span style="background:#5A6B76">网格 ${{x.cell}}</span>` : "");
  document.getElementById("iUses").textContent = x.uses;
  document.getElementById("iNums").innerHTML =
    `<div><small style="color:#6C7D87">占地估算（${{x.fbasis}}）</small><br><b>约 ${{x.val.toLocaleString()}} ㎡</b></div>` +
    `<div><small style="color:#6C7D87">参考建面 / 层数</small><br><b>${{x.gfa ? '约 ' + x.gfa.toLocaleString() + ' ㎡' : '未公开'}}（约 ${{x.floors || '?'}} 层）</b></div>`;
  box.classList.add("show");
}}

document.querySelectorAll(".pair-bar .chip[data-pm]").forEach(b => b.addEventListener("click", () => {{
  selIds = new Set([b.dataset.pm, b.dataset.pc]);
  applyFilters();
  const xm = BY_ID[b.dataset.pm], xc = BY_ID[b.dataset.pc];
  const box = document.getElementById("inspector");
  box.style.borderLeftColor = "#1C2A35";
  document.getElementById("iName").textContent = `同类型地标配对：${{b.textContent}}`;
  document.getElementById("iTags").innerHTML = `<span style="background:#6B4E91">${{xm.id}} 曼大</span><span style="background:#B31B1B">${{xc.id}} 康奈尔</span>`;
  document.getElementById("iUses").innerHTML = `<b>曼大：</b>${{xm.name}}（约 ${{xm.val.toLocaleString()}} ㎡）<br><b>康奈尔：</b>${{xc.name}}（${{xc.cn}}，约 ${{xc.val.toLocaleString()}} ㎡）`;
  document.getElementById("iNums").innerHTML = `<div><small>曼大占地</small><br><b>约 ${{xm.val.toLocaleString()}} ㎡</b></div><div><small>康奈尔占地</small><br><b>约 ${{xc.val.toLocaleString()}} ㎡</b></div>`;
  box.classList.add("show");
}}));
document.getElementById("pairClr").addEventListener("click", () => {{ selIds.clear(); document.getElementById("inspector").classList.remove("show"); applyFilters(); }});

document.getElementById("schChips").addEventListener("click", e => {{
  const b = e.target.closest(".chip"); if (!b) return;
  document.querySelectorAll("#schChips .chip").forEach(x => x.classList.remove("on"));
  b.classList.add("on"); curSch = b.dataset.sch; selIds.clear(); applyFilters();
}});
document.getElementById("catChips").addEventListener("click", e => {{
  const b = e.target.closest(".chip"); if (!b) return;
  document.querySelectorAll("#catChips .chip").forEach(x => x.classList.remove("on"));
  b.classList.add("on"); curCat = b.dataset.cat; selIds.clear(); applyFilters();
}});
document.getElementById("qBox").addEventListener("input", e => {{ curQ = e.target.value; selIds.clear(); applyFilters(); }});
document.getElementById("iClose").addEventListener("click", () => {{ selIds.clear(); document.getElementById("inspector").classList.remove("show"); applyFilters(); }});
document.body.addEventListener("click", e => {{
  const g = e.target.closest(".building");
  if (g && g.dataset.id) selectBuilding(g.dataset.id);
  const tr = e.target.closest("#tblBody tr");
  if (tr && tr.dataset.id) selectBuilding(tr.dataset.id);
}});

// Overlay 1:1 drag controls
let ovX = 0, ovY = 0, drag = null;
const ovSvg = document.getElementById("ovSvg"), ovCu = document.getElementById("ovCu");
ovSvg.addEventListener("pointerdown", e => {{ drag = {{ sx: e.clientX, sy: e.clientY, ox: ovX, oy: ovY }}; ovSvg.setPointerCapture(e.pointerId); }});
ovSvg.addEventListener("pointermove", e => {{
  if (!drag) return;
  const r = ovSvg.getBoundingClientRect();
  const sc = 3800 / r.width;
  ovX = drag.ox + (e.clientX - drag.sx) * sc;
  ovY = drag.oy + (e.clientY - drag.sy) * sc;
  ovCu.setAttribute("transform", `translate(${{ovX.toFixed(1)}},${{ovY.toFixed(1)}})`);
}});
ovSvg.addEventListener("pointerup", () => drag = null);
document.getElementById("opM").addEventListener("input", e => document.getElementById("ovUom").setAttribute("opacity", e.target.value / 100));
document.getElementById("opC").addEventListener("input", e => ovCu.setAttribute("opacity", e.target.value / 100));
document.getElementById("ovReset").addEventListener("click", () => {{ ovX = 0; ovY = 0; ovCu.setAttribute("transform", "translate(0,0)"); }});

applyFilters();
</script>
</body>
</html>"""

web_out = os.path.join(OUT_DIR, "曼大与康奈尔校园平面地图对比_终版.html")
with open(web_out, "w", encoding="utf-8") as f:
    f.write(WEB_HTML)
print(f"Saved Interactive Web Atlas: {web_out} ({os.path.getsize(web_out):,} bytes)")
print("ALL CORNELL - MANCHESTER PLATES & WEB ATLAS GENERATED SUCCESSFULLY!")
