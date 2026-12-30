#!/usr/bin/env python3
"""Build:
1. A2 Landscape 3-Page Strict-Scale Vector Atlas -> PDF + 3 x 4K PNGs (via Chrome headless + Ghostscript):
   - 曼大与莱斯大学校园平面地图对比_终版.pdf
   - 曼大与莱斯大学校园平面对比_01_同比例双校主图.png (strict 1:8,000: UoM 2,160x2,160m vs Rice complete 2,280x2,160m!)
   - 曼大与莱斯大学校园平面对比_02_莱斯双核放大与曼大飞地指标.png (strict 1:4,000 Rice twin zooms + strict 1:8,000 UoM enclaves + tables!)
   - 曼大与莱斯大学校园平面对比_03_两校全建筑分类索引.png (164-item full two-university visual directory)
2. Interactive Two-University Same-Scale Web Atlas:
   - 曼大与莱斯大学校园平面地图对比_终版.html
"""
import json
import os
import re
import subprocess
from html import escape

BASE = "/Users/zhangqiyue/Desktop/room/rice_manchester_work"
SVG_DIR = os.path.join(BASE, "svgs")
OUT_DIR = "/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与美国莱斯大学_终版"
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
    "生活": ("#D8932F", "#946017", "生活及活动", "Living & Colleges"),
    "体育": ("#5E8F43", "#3B5E28", "体育", "Sports & Athletics"),
    "文博": ("#764F9A", "#4C3068", "图书及文化", "Libraries & Culture"),
    "医疗": ("#BA4472", "#7D284A", "医疗健康", "Health & Medicine"),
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

SVG_RICE_8000 = open(os.path.join(SVG_DIR, "svg_rice_8000.svg"), encoding="utf-8").read()
SVG_RICE_NORTH = open(os.path.join(SVG_DIR, "svg_rice_north_4000.svg"), encoding="utf-8").read()
SVG_RICE_SOUTH = open(os.path.join(SVG_DIR, "svg_rice_south_4000.svg"), encoding="utf-8").read()
OV_RICE = open(os.path.join(SVG_DIR, "ov_RICE_paths.txt"), encoding="utf-8").read()

def ns_svg(svg_str, tag):
    s = re.sub(r'id="(ht-[^"]+|clip[^"]*)"', rf'id="\1-{tag}"', svg_str)
    s = re.sub(r'url\(#(ht-[^)]+|clip[^)]*)\)', rf'url(#\1-{tag})', s)
    return s

# ------------------------------------------------------------------------------
# SCALE BARS & COMPASS SVGs (Strict Physical Millimeters for A2 Print!)
# ------------------------------------------------------------------------------
SCALE_BAR_8000 = """<svg width="56mm" height="9mm" viewBox="0 0 56 9">
  <g font-family="Avenir Next, sans-serif" font-size="2.55" fill="#4B5D69" text-anchor="middle" font-weight="600">
    <text x="2.0" y="3.2">0</text><text x="14.5" y="3.2">100</text><text x="27.0" y="3.2">200</text>
    <text x="39.5" y="3.2">300</text><text x="51.2" y="3.2">400 m</text>
  </g>
  <rect x="2.0"  y="4.8" width="12.5" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="14.5" y="4.8" width="12.5" height="1.7" fill="#FAF8F2" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="27.0" y="4.8" width="12.5" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="39.5" y="4.8" width="12.5" height="1.7" fill="#FAF8F2" stroke="#1C2A35" stroke-width="0.22"/>
</svg>"""

SCALE_BAR_4000 = """<svg width="56mm" height="9mm" viewBox="0 0 56 9">
  <g font-family="Avenir Next, sans-serif" font-size="2.55" fill="#4B5D69" text-anchor="middle" font-weight="600">
    <text x="2.0" y="3.2">0</text><text x="14.5" y="3.2">50</text><text x="27.0" y="3.2">100</text>
    <text x="39.5" y="3.2">150</text><text x="51.2" y="3.2">200 m</text>
  </g>
  <rect x="2.0"  y="4.8" width="12.5" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="14.5" y="4.8" width="12.5" height="1.7" fill="#FAF8F2" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="27.0" y="4.8" width="12.5" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="39.5" y="4.8" width="12.5" height="1.7" fill="#FAF8F2" stroke="#1C2A35" stroke-width="0.22"/>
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
          <span class="p-schools">曼彻斯特大学（UoM） &nbsp;/&nbsp; 美国莱斯大学（Rice University）</span>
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
    <span><i style="background:#D8932F"></i><b>生活及活动</b> Living & Colleges</span>
    <span><i style="background:#5E8F43"></i><b>体育</b> Sports</span>
    <span><i style="background:#764F9A"></i><b>图书及文化</b> Libraries & Culture</span>
    <span><i style="background:#BA4472"></i><b>医疗健康</b> Health</span>
  </div>
  <div class="p-leg-r">
    <span><b class="bdg" style="background:#6B4E91">UoM</b> 曼彻斯特大学</span>
    <span><b class="bdg" style="background:#00205B">Rice</b> 美国莱斯大学</span>
    <span><i class="rl-sw"></i>Main St 轻轨红线</span>
    <span><i class="bd-sw"></i>莱斯主校边界（OSM w45185995 · 292 英亩）</span>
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
# PAGE 1: STRICT 1:8,000 SIDE-BY-SIDE FULL-CAMPUS COMPARISON
# Left  (UoM Main Campus):  2,160 x 2,160 m -> 270.0 x 270.0 mm + 4.6mm rails = 274.6 mm
# Right (Rice Complete):    2,280 x 2,160 m -> 285.0 x 270.0 mm + 4.6mm rails = 289.6 mm
# Gap = 6.8 mm -> 274.6 + 6.8 + 289.6 = 571.0 mm (EXACT A2 usable width with 11.5mm L/R margins!)
# ==============================================================================
U = MACRO["UOM"]
R = MACRO["RICE"]

def p1_bar_row(label, u_val, u_txt, r_val, r_txt, max_v):
    uw = max(4.0, u_val / max_v * 100)
    rw = max(4.0, r_val / max_v * 100)
    return f"""<div class="cmp-row">
      <div class="cmp-l"><span>{u_txt}</span><div class="cmp-tr cmp-tr-l"><div class="cmp-fi" style="width:{uw:.1f}%;background:#6B4E91"></div></div></div>
      <div class="cmp-m">{label}</div>
      <div class="cmp-r"><div class="cmp-tr"><div class="cmp-fi" style="width:{rw:.1f}%;background:#00205B"></div></div><span>{r_txt}</span></div>
    </div>"""

P1_BARS = "".join([
    p1_bar_row("核心用地",   U["land_w"], f"约 {U['land_w']:.1f} 万㎡", R["land_w"], f"约 {R['land_w']:.1f} 万㎡", 135.0),
    p1_bar_row("建筑占地",   U["fp_w"],   f"约 {U['fp_w']:.2f} 万㎡",   R["fp_w"],   f"约 {R['fp_w']:.2f} 万㎡",   28.0),
    p1_bar_row("估算总建面", U["gfa_w"],  f"约 {U['gfa_w']:.1f} 万㎡",  R["gfa_w"],  f"约 {R['gfa_w']:.1f} 万㎡*", 110.0),
    p1_bar_row("建筑覆盖率", U["cov"],    f"约 {U['cov']:.1f}%",        R["cov"],    f"约 {R['cov']:.1f}%",        32.0),
    p1_bar_row("估算容积率", U["far"],    f"约 {U['far']:.2f}",         R["far"],    f"约 {R['far']:.2f}",         1.25),
    p1_bar_row("等效层数",   U["floors"], f"约 {U['floors']:.1f} 层",   R["floors"], f"约 {R['floors']:.1f} 层",   4.6),
])

PAGE1 = f"""<section class="page">
  {page_header(1, "两校校园平面与功能分区同比例对照", "A2 横向原尺寸严格同比例", "1 : 8 000", SCALE_BAR_8000)}
  {LEGEND_BAR}
  <div class="p1-maps">
    <div class="p1-col" style="width:274.6mm;">
      <div class="m-hd" style="border-bottom-color:#6B4E91">
        <div><b style="color:#6B4E91">曼彻斯特大学</b> <small>The University of Manchester (UoM)</small></div>
        <span>牛津路主校区 2,160 × 2,160 m · 严格 1:8,000（远郊双飞地见第 02 页同比例）</span>
      </div>
      {grid_frame("ABCDEF", "123456", 270.0, 270.0, ns_svg(SVG_M, "p1m"))}
    </div>

    <div class="p1-col" style="width:289.6mm;">
      <div class="m-hd" style="border-bottom-color:#00205B">
        <div><b style="color:#00205B">美国莱斯大学</b> <small>Rice University (Houston, TX)</small></div>
        <span>休斯顿主校全景 2,280 × 2,160 m · 严格 1:8,000（含 12 所书院、BRC 与南北西研宿，毗邻赫曼公园与 TMC）</span>
      </div>
      {grid_frame("ABCDEFG", "123456", 285.0, 270.0, ns_svg(SVG_RICE_8000, "p1r"))}
    </div>
  </div>

  <div class="p1-bot">
    <div class="p1-card" style="border-left-color:#6B4E91">
      <div class="pc-top"><b>曼大 · 牛津路高密织补的英式都市走廊校</b><span>84 项校有 · 等效 4.1 层</span></div>
      <p>市区四大片区总用地 <b>89.04 万㎡</b>，清单 84 项占地 <b>22.52 万㎡</b>（全校总基底 <b>24.71 万㎡</b>，估算总建面 <b>101.44 万㎡</b>）。教学（30.8%）与科研（25.9%）合计占 <b>56.7%</b>，并拥有庞大的医学（7.5%）与文博（8.9%）板块；依托 27.8% 覆盖率与 <b>1.12 容积率</b>在市中心高密叠合，大宗本科宿舍与球场外移南郊法洛菲尔德飞地（见第 02 页）。</p>
    </div>
    <div class="p1-cmp">
      <div class="cmp-hd"><b style="color:#6B4E91">● 曼大 (UoM)</b><span>“基底近乎等大、密度与功能截然相反”</span><b style="color:#00205B">莱斯大学 (Rice) ●</b></div>
      {P1_BARS}
    </div>
    <div class="p1-card" style="border-left-color:#00205B">
      <div class="pc-top"><b>莱斯 · 橡树林轴线中的美式住宿书院园</b><span>80 项校有 · 等效 2.5 层</span></div>
      <p>休斯顿运营总用地 <b>123.00 万㎡</b>（303.9 英亩，官方口径 300 英亩），80 项校有建筑基底 <b>24.76 万㎡</b>（与曼大总基底 <b>1.00× 近乎完全相等</b>！），但总建面仅 <b>61.72 万㎡</b>（*约 664 万 GSF，含地下车库等吻合官方 675 万+ GSF）。覆盖率 20.1%、FAR 仅 <b>0.50</b>；<b>生活书院（25.9%）与体育场馆（25.1%）合计过半（51.0%）</b>，4,300 余株橡树围合出低密精英书院绿洲。</p>
    </div>
  </div>
  <footer class="p-ft">
    <div><b>同比例与数据说明</b> 本页两幅全景平面图严守 <b>1 : 8 000</b>（100 m = 12.5 mm）；曼大完全沿用前次终版实测（84 项 / 22.52 万㎡）；莱斯大学 80 项完整覆盖主校边界内全部 127 个及毗邻校产 10 个共 137 个 OSM WGS84 闭合轮廓（零重叠校验并取整至 10 ㎡，均注明约/估算值），并已纳入 2026 年启用的 Chao 书院、新 Lovett 书院、Virani 商学院与 Sarofim 艺术楼。</div>
    <div>资料来源：曼大前次终版实测（2026.10 校图） · Rice 官方地图（map.rice.edu / Concept3D #473）与 FE&P 档案 · OSM　｜　第 01 / 03 页 · 2026.12.30</div>
  </footer>
</section>"""

# ==============================================================================
# PAGE 2: STRICT 1:4,000 (2.0x) RICE TWIN-CORE ENLARGEMENTS + STRICT 1:8,000 UoM ENCLAVES + TABLES
# ==============================================================================
cat_trs = []
for c in CAT_ORDER:
    uc = U["cats"][c]
    rc = R["cats"][c]
    ratio = rc["fp"] / uc["fp"] if uc["fp"] else 0
    cat_trs.append(f"""<tr>
      <td><i style="background:{CAT_META[c][0]}"></i><b>{CAT_META[c][2]}</b></td>
      <td class="r">{uc['n']}</td>
      <td class="r">{uc['fp']:,} <small>({uc['pct']:.1f}%)</small></td>
      <td class="r">{rc['n']}</td>
      <td class="r">{rc['fp']:,} <small>({rc['pct']:.1f}%)</small></td>
      <td class="r">{ratio:.2f}×</td>
    </tr>""")
cat_trs.append(f"""<tr class="tot">
  <td><b>校有主体合计</b></td>
  <td class="r"><b>{U['n_own']}</b></td>
  <td class="r"><b>{U['fp_list']:,}</b> <small>(100%)</small></td>
  <td class="r"><b>{R['n_own']}</b></td>
  <td class="r"><b>{R['fp_list']:,}</b> <small>(100%)</small></td>
  <td class="r"><b>{R['fp_list']/U['fp_list']:.2f}×</b></td>
</tr>""")

def stacked_bar(lbl, col, cats, tot_fp):
    segs = []
    for c in CAT_ORDER:
        pct = cats[c]["fp"] / tot_fp * 100.0
        txt = f"{pct:.0f}%" if pct >= 5.5 else ""
        segs.append(f'<div class="stk-seg" style="width:{pct:.2f}%;background:{CAT_META[c][0]}">{txt}</div>')
    return f'<div class="stk-row"><span class="stk-lbl" style="color:{col}">{lbl}</span><div class="stk-bar">{"".join(segs)}</div></div>'

STK_MIX = stacked_bar("曼大 UoM", "#6B4E91", U["cats"], U["fp_list"]) + stacked_bar("莱斯大学", "#00205B", R["cats"], R["fp_list"])

rice_items = [x for x in ITEMS if x["school"] == "RICE"]
def sum_zones(zones):
    sub = [x for x in rice_items if x["area"] in zones]
    return sum(x["val"] for x in sub) / 1e4, sum(x["gfa"] for x in sub) / 1e4

r_acad_fp, r_acad_gfa = sum_zones({"学术四合院", "学术东翼", "中央核心", "西中央核心", "中南社科区", "工科四合院", "工科北区", "理科核心", "理科工科核", "北后勤区", "东门商务区"})
r_col_fp,  r_col_gfa  = sum_zones({"北书院区", "南书院区", "东北门户"})
r_art_fp,  r_art_gfa  = sum_zones({"西艺术走廊", "西南教学区", "西南门户", "南医学门户"})
r_ath_fp,  r_ath_gfa  = sum_zones({"西区体育核", "中南体育核", "南缘体育带"})
r_adj_fp,  r_adj_gfa  = sum_zones({"北缘研宿区", "西村研宿区", "西门绿带"})

DIST_ROWS = [
    ("曼大 · 牛津路及萨克维尔主轴", "53.30", "19.87", "86.9", "37.3%", "1.61"),
    ("曼大 · 法洛菲尔德飞地（宿/体）", "28.90", "2.93",  "9.0",  "10.1%", "0.31"),
    ("曼大 · 维多利亚公园与丁斯盖特", "6.84",  "1.91",  "5.5",  "27.9%", "0.80"),
    ("曼大市区四片区总计（终版实测）", "89.04", "24.71", "101.4","27.8%", "1.12"),
    ("莱斯 · 学术/工理四合院与中轴核", "37.50", f"{r_acad_fp:.2f}", f"{r_acad_gfa:.1f}", f"{r_acad_fp/37.50*100:.1f}%", f"{r_acad_gfa/37.50:.2f}"),
    ("莱斯 · 南北 12 书院与五大食堂群", "26.20", f"{r_col_fp:.2f}",  f"{r_col_gfa:.1f}",  f"{r_col_fp/26.20*100:.1f}%",  f"{r_col_gfa/26.20:.2f}"),
    ("莱斯 · 8号门艺术走廊与南门 BRC", "14.24", f"{r_art_fp:.2f}",  f"{r_art_gfa:.1f}",  f"{r_art_fp/14.24*100:.1f}%",  f"{r_art_gfa/14.24:.2f}"),
    ("莱斯 · 西区 NCAA 体育核与大草坪", "40.20", f"{r_ath_fp:.2f}",  f"{r_ath_gfa:.1f}",  f"{r_ath_fp/40.20*100:.1f}%",  f"{r_ath_gfa/40.20:.2f}"),
    ("莱斯 · 毗邻研宿与格林布莱尔外沿", "4.86",  f"{r_adj_fp:.2f}",  f"{r_adj_gfa:.1f}",  f"{r_adj_fp/4.86*100:.1f}%",   f"{r_adj_gfa/4.86:.2f}"),
    ("莱斯休斯顿运营总计（80 项校有）", "123.00", f"{R['fp_w']:.2f}", f"{R['gfa_w']:.1f}", f"{R['cov']:.1f}%", f"{R['far']:.2f}"),
]
dist_trs = []
for idx, (nm, ld, fp, gfa, cov, far) in enumerate(DIST_ROWS):
    cls = ' class="tot"' if idx in (3, 9) else ""
    dist_trs.append(f'<tr{cls}><td>{nm}</td><td class="r">{ld}</td><td class="r">{fp}</td><td class="r">{gfa}</td><td class="r">{cov}</td><td class="r">{far}</td></tr>')

PAGE2 = f"""<section class="page">
  {page_header(2, "莱斯大学双核 2.0× 放大、曼大双飞地与指标汇总", "上方详图严格放大比例", "1 : 4 000", SCALE_BAR_4000)}
  {LEGEND_BAR}
  <div class="p2-top">
    <div class="p2-det" style="width:279.6mm;">
      <div class="m-hd" style="border-bottom-color:#00205B">
        <div><b style="color:#00205B">莱斯中北核 · 学术/工理四合院与北五书院（2.0×）</b> <small>Academic & Eng. Quads, Fondren & North Colleges</small></div>
        <span>1,100 × 800 m · 严格 1:4,000</span>
      </div>
      {grid_frame("ABCDE", "1234", 275.0, 200.0, ns_svg(SVG_RICE_NORTH, "p2n"))}
    </div>
    <div class="p2-det" style="width:279.6mm;">
      <div class="m-hd" style="border-bottom-color:#1D7E76">
        <div><b style="color:#1D7E76">莱斯西南核 · 南七书院(2026)、艺术走廊、商院与 BRC（2.0×）</b> <small>South Colleges, Arts Corridor, Business & BRC</small></div>
        <span>1,100 × 800 m · 严格 1:4,000</span>
      </div>
      {grid_frame("ABCDE", "1234", 275.0, 200.0, ns_svg(SVG_RICE_SOUTH, "p2s"))}
    </div>
  </div>

  <div class="p2-bot">
    <div class="p2-encl-col" style="width:228.0mm;">
      <div class="sub-hd" style="border-bottom-color:#6B4E91"><b style="color:#6B4E91">曼大远郊双飞地 · 严格同主图 1 : 8,000 实景对照</b><span>100 m = 12.5 mm 无缩放</span></div>
      <div class="encl-pair">
        <div class="encl-item" style="width:112.0mm;">
          <div class="encl-svg" style="width:112.0mm;height:96.0mm;">{ns_svg(SVG_R, "p2r")}</div>
          <div class="encl-tag">丁斯盖特 · John Rylands 古籍馆（896×768 m · 距 2.0 km）</div>
        </div>
        <div class="encl-item" style="width:112.0mm;">
          <div class="encl-svg" style="width:112.0mm;height:96.0mm;">{ns_svg(SVG_A, "p2a")}</div>
          <div class="encl-tag">法洛菲尔德 · 本科宿舍与 Armitage 体育中心（距 2.8 km）</div>
        </div>
      </div>
      <div class="diff-grid-4">
        <div class="d-mini" style="border-left-color:#2E5E99"><b>1. 空间原型：都市线性走廊 vs 鲍扎轴线绿园</b><p>曼大沿牛津路 2 km 与城市街网开放混融；莱斯严守 1910 年 Cram 规划，以 <b>Lovett 拱门—Fondren—中央草坪</b>构筑仪典中轴，外环 2.93 英里橡树跑道围合独立绿园。</p></div>
        <div class="d-mini" style="border-left-color:#D8932F"><b>2. 居住组织：外置飞地宿舍 vs 校内十二书院</b><p>曼大生活基底仅占 14.4% 且大宗宿舍外移 2.8 km 飞地；莱斯将 <b>12 所自治住宿书院（含 2026 Chao/新 Lovett）+ 5 大中央食堂</b>对称落位南北两翼，生活占地达 <b>25.9%</b>。</p></div>
        <div class="d-mini" style="border-left-color:#5E8F43"><b>3. 体育与体量：同基底 24.7 万㎡，强度减半</b><p>两校建筑基底竟几乎等大（24.71 vs 24.76 万㎡），但莱斯西侧 <b>4.7 万人球场+室内训练馆+棒球/篮球/健身群</b>独揽 <b>25.1%（曼大 4.5×）</b>，全校 FAR 仅 0.50（曼大 1.12）。</p></div>
        <div class="d-mini" style="border-left-color:#BA4472"><b>4. 医疗与生均：自带医院 vs 借势 TMC 飞地合作</b><p>曼大在籍约 4.6 万人、自持 Stopford 等大型医学楼群（占 7.5%）；莱斯仅约 9,500 名精英师生（<b>生均建面 ~65 ㎡，曼大 3×</b>），无自建医院而以南端 10 层 <b>BRC</b> 直联世界最大德州医学中心。</p></div>
      </div>
    </div>

    <div class="p2-tbl-col" style="width:166.0mm;">
      <div class="sub-hd"><b>七大功能分区建筑占地对比（㎡）</b><span>校有主体对照</span></div>
      <table class="mini-tbl">
        <thead><tr><th>功能分区</th><th class="r">曼大</th><th class="r">曼大占地(占比)</th><th class="r">莱斯</th><th class="r">莱斯占地(占比)</th><th class="r">倍率</th></tr></thead>
        <tbody>{"".join(cat_trs)}</tbody>
      </table>
      <div class="stk-box">
        <div class="stk-hd"><b>七大功能占地结构占比（%）</b><span>教/研/行/生/体/文/医</span></div>
        {STK_MIX}
      </div>
      <div class="t-foot" style="margin-top:2.2mm;"><b>核心反转规律：</b>曼大呈典型的欧洲综合大学<b>“教研 56.7% 绝对主导 + 文博医疗 16.4%”</b>结构；而莱斯恰好相反——<b>生活书院（25.9%）与 NCAA 体育（25.1%）合计高达 51.0%</b>，教研基底占 36.7% 但通过 <b>BRC（10层 4.43 万㎡）与 O'Connor（5层 2.33 万㎡）</b>实现垂直集约，令科研等效层数达全校最高的 <b>3.7 层</b>！</div>
    </div>

    <div class="p2-tbl-col" style="width:166.0mm;">
      <div class="sub-hd"><b>分片区用地、建面与容积率核算</b><span>单位：万㎡</span></div>
      <table class="mini-tbl">
        <thead><tr><th>高校 / 空间片区</th><th class="r">用地</th><th class="r">占地</th><th class="r">建面</th><th class="r">覆盖率</th><th class="r">FAR</th></tr></thead>
        <tbody>{"".join(dist_trs)}</tbody>
      </table>
      <div class="t-foot" style="margin-top:2.2mm;"><b>官方 FE&P 总量交叉核验：</b>曼大 HESA 官方 GIA 逾 88.7 万㎡，终版总建面估算 101.4 万㎡；莱斯大学 FE&P 官方口径长期公布 <b>300 英亩（121.41 万㎡）校园、90+ 栋建筑合计逾 675 万 GSF（约 62.71 万㎡）</b>。本清单 80 项（137 个地上多边形）实测总建面 <b>61.72 万㎡（约 664 万 GSF）</b>，若再计入 McNair 地下中央车库、BRC 地下车库及校外书库/中城 The Ion，与官方建面口径吻合度超 <b>98%</b>！</div>
    </div>
  </div>
  <footer class="p-ft">
    <div><b>详图阅读指引</b> 上排两幅莱斯大学详图严守 <b>1 : 4 000</b>（主图 2.0 倍），清晰标出中北学术/工理四合院（Fondren/Lovett/O'Connor/Duncan/Brockman/Keck）与北五书院，以及南七书院（含 2026 Chao & 新 Lovett 书院）、8 号门艺术走廊（Shepherd Music/Opera/Moody/Sarofim）与 BRC；下排左侧曼大两幅飞地严守 <b>1 : 8 000</b>。</div>
    <div>第 02 / 03 页 · 完整两校 164 项全建筑分类网格索引见第 03 页　｜　2026.12.30</div>
  </footer>
</section>"""

# ==============================================================================
# PAGE 3: FULL 164-BUILDING TWO-UNIVERSITY DIRECTORY & GRID INDEX
# Left: UoM (84 items -> 3 cols x 28 rows)
# Right: Rice (80 items -> 3 cols x 27 rows — ultra crisp & spacious!)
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
            nm = f"{cn}（{code}）" if code and len(code) <= 4 and len(cn) <= 10 else cn
        cell = r.get("cell", "—")
        fp = f"约{r['val']:,}"
        out.append(f'<div class="ix-row"><i class="ix-sw" style="background:{col}"></i><span class="ix-id">{r["id"]}</span><span class="ix-nm">{escape(nm)}</span><span class="ix-fp">{fp}</span><span class="ix-cl">{escape(cell)}</span></div>')
    return out

def chunk_cols(rows, ncols):
    per = (len(rows) + ncols - 1) // ncols
    return "".join(f'<div class="ix-col">{"".join(rows[i*per:(i+1)*per])}</div>' for i in range(ncols))

uom_ix = build_index_rows([x for x in ITEMS if x["school"] == "UOM"], show_cn=False)
rice_ix = build_index_rows([x for x in ITEMS if x["school"] == "RICE"], show_cn=True)

PAGE3 = f"""<section class="page">
  {page_header(3, "两校全量 164 项主要建筑分类、占地估算与网格索引", "完整图幅目录索引", "164 项", SCALE_BAR_8000)}
  {LEGEND_BAR}
  <div class="p3-grid">
    <div class="p3-sec">
      <div class="ix-hd" style="border-bottom-color:#6B4E91"><b style="color:#6B4E91">曼彻斯特大学（M01–M84，共 84 项 · 清单占地约 225,180 ㎡）</b><span>沿用前次终版实测 · 单位 ㎡ · 网格</span></div>
      <div class="ix-cols-3">{chunk_cols(uom_ix, 3)}</div>
    </div>
    <div class="p3-sec">
      <div class="ix-hd" style="border-bottom-color:#00205B"><b style="color:#00205B">美国莱斯大学（R01–R80，共 80 项校有 · 清单占地约 247,560 ㎡）</b><span>137 个 WGS84 闭合轮廓实测 · 单位 ㎡ · 网格</span></div>
      <div class="ix-cols-3">{chunk_cols(rice_ix, 3)}</div>
    </div>
  </div>
  <footer class="p-ft">
    <div><b>索引与口径说明</b> 本索引完整覆盖两校全部 164 项（曼大 84 项全量沿用前次终版实测；莱斯大学 80 项全量覆盖主校边界 w45185995 内 127 个多边形及毗邻 10 个校产多边形，共 137 个多边形经零重叠校验并取整至 10 ㎡）；各建筑完整中英文官方名、代码、具体用途、层数及官方参考建筑面积（GSF/GFA）详载于配套 Excel 数据簿与 Markdown 对比分析报告。</div>
    <div>第 03 / 03 页 · 曼彻斯特大学与美国莱斯大学校园空间布局终版图集　｜　2026.12.30</div>
  </footer>
</section>"""

A2_HTML = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>曼彻斯特大学与美国莱斯大学校园平面地图对比 · A2 终版图册</title>
<style>
@page {{ size: 594mm 420mm; margin: 0; }}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; padding: 0; background: #F6F3EC; color: #1C2A35; font-family: "PingFang SC", "Hiragino Sans GB", "Avenir Next", -apple-system, sans-serif; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
.page {{ width: 594mm; height: 420mm; padding: 8.5mm 11.5mm 7.5mm; background: #F6F3EC; display: flex; flex-direction: column; page-break-after: always; overflow: hidden; }}
.page:last-child {{ page-break-after: auto; }}

.p-hd {{ display: flex; justify-content: space-between; align-items: flex-end; border-bottom: 0.6mm solid #1C2A35; padding-bottom: 1.8mm; }}
.p-kicker {{ font-family: "Avenir Next", sans-serif; font-size: 2.55mm; letter-spacing: 0.14em; font-weight: 700; color: #5A6B76; margin-bottom: 0.6mm; }}
.p-title-row {{ display: flex; align-items: baseline; gap: 3.5mm; }}
.p-title-row h1 {{ margin: 0; font-size: 7.1mm; font-weight: 700; letter-spacing: -0.01em; line-height: 1.06; }}
.p-vrule {{ width: 0.35mm; height: 6.0mm; background: #B8B1A3; display: inline-block; align-self: center; }}
.p-schools {{ font-size: 4.0mm; color: #4A5C68; font-weight: 500; }}
.p-hd-r {{ display: flex; align-items: center; gap: 4mm; }}
.p-scale-lbl {{ text-align: right; line-height: 1.1; }}
.p-scale-lbl span {{ display: block; font-size: 2.3mm; color: #6C7D87; }}
.p-scale-lbl b {{ font-family: "Avenir Next", sans-serif; font-size: 5.0mm; font-weight: 700; }}
.p-num {{ font-family: "Avenir Next", sans-serif; display: flex; align-items: baseline; gap: 0.6mm; }}
.p-num b {{ font-size: 7.0mm; font-weight: 700; color: #1C2A35; }}
.p-num span {{ font-size: 3.1mm; color: #7C8B94; }}

.p-legend {{ display: flex; justify-content: space-between; align-items: center; padding: 1.6mm 0; border-bottom: 0.25mm solid #CFC8BA; font-size: 2.58mm; color: #364A57; }}
.p-leg-l, .p-leg-r {{ display: flex; align-items: center; gap: 3.2mm; flex-wrap: nowrap; }}
.p-leg-l span, .p-leg-r span {{ display: inline-flex; align-items: center; gap: 1.0mm; white-space: nowrap; }}
.p-leg-l i {{ width: 2.9mm; height: 2.9mm; border-radius: 0.5mm; display: inline-block; }}
.bdg {{ display: inline-block; padding: 0.2mm 1.3mm; border-radius: 0.6mm; color: #FFF; font-family: "Avenir Next", sans-serif; font-size: 2.15mm; font-weight: 700; }}
.rl-sw {{ width: 4.0mm; height: 0; border-top: 0.55mm dashed #B84B4B; display: inline-block; }}
.bd-sw {{ width: 4.0mm; height: 0; border-top: 0.55mm dashed #00205B; display: inline-block; }}

.m-hd {{ display: flex; justify-content: space-between; align-items: baseline; border-bottom: 0.55mm solid #1C2A35; padding-bottom: 0.8mm; margin-bottom: 1.0mm; }}
.m-hd b {{ font-size: 3.6mm; font-weight: 700; }}
.m-hd small {{ font-family: "Avenir Next", sans-serif; font-size: 2.32mm; color: #647682; margin-left: 0.8mm; }}
.m-hd span {{ font-size: 2.24mm; color: #5D6F7A; font-weight: 500; }}

.g-wrap {{ display: flex; flex-direction: column; }}
.g-top, .g-bot {{ display: flex; justify-content: space-around; font-family: "Avenir Next", sans-serif; font-size: 2.0mm; font-weight: 600; color: #6E7E88; line-height: 2.3mm; }}
.g-mid {{ display: flex; align-items: stretch; }}
.g-side {{ width: 2.3mm; display: flex; flex-direction: column; justify-content: space-around; align-items: center; font-family: "Avenir Next", sans-serif; font-size: 2.0mm; font-weight: 600; color: #6E7E88; }}
.g-box {{ overflow: hidden; border: 0.28mm solid #9E978B; background: #F4F1EA; flex: none; }}
.g-box svg {{ width: 100%; height: 100%; display: block; }}

/* PAGE 1 LAYOUT */
.p1-maps {{ display: flex; justify-content: space-between; align-items: flex-start; margin-top: 2.2mm; }}
.p1-col {{ display: flex; flex-direction: column; }}
.p1-bot {{ display: grid; grid-template-columns: 1.06fr 1.08fr 1.14fr; gap: 4.8mm; margin-top: 4.2mm; flex: 1; align-items: stretch; }}
.p1-card {{ background: #FCFBF7; border: 0.24mm solid #D6CFC2; border-left: 1.15mm solid #1C2A35; border-radius: 0.8mm; padding: 3.6mm 4.4mm; display: flex; flex-direction: column; justify-content: center; gap: 2.0mm; }}
.pc-top {{ display: flex; justify-content: space-between; align-items: baseline; border-bottom: 0.2mm solid #E3DDD0; padding-bottom: 1.3mm; }}
.pc-top b {{ font-size: 3.45mm; color: #1C2A35; }}
.pc-top span {{ font-size: 2.45mm; color: #60727E; font-weight: 600; }}
.p1-card p {{ margin: 0; font-size: 2.76mm; line-height: 1.62; color: #334652; }}

.p1-cmp {{ background: #FCFBF7; border: 0.24mm solid #D6CFC2; border-radius: 0.8mm; padding: 3.2mm 4.2mm; display: flex; flex-direction: column; justify-content: space-between; }}
.cmp-hd {{ display: flex; justify-content: space-between; align-items: baseline; font-size: 2.50mm; border-bottom: 0.22mm solid #DDD6C8; padding-bottom: 1.0mm; margin-bottom: 1.2mm; }}
.cmp-hd span {{ font-weight: 700; color: #3B4E5A; }}
.cmp-row {{ display: grid; grid-template-columns: 1fr 18mm 1fr; align-items: center; gap: 1.6mm; font-size: 2.45mm; }}
.cmp-m {{ text-align: center; font-weight: 700; color: #263845; white-space: nowrap; }}
.cmp-l, .cmp-r {{ display: flex; align-items: center; gap: 1.5mm; }}
.cmp-l {{ justify-content: flex-end; }}
.cmp-l span, .cmp-r span {{ font-variant-numeric: tabular-nums; font-weight: 600; color: #334652; white-space: nowrap; font-size: 2.38mm; }}
.cmp-tr {{ width: 32mm; height: 2.6mm; background: #EAE5DA; border-radius: 0.4mm; overflow: hidden; display: flex; }}
.cmp-tr-l {{ justify-content: flex-end; }}
.cmp-fi {{ height: 100%; border-radius: 0.4mm; }}

/* PAGE 2 LAYOUT */
.p2-top {{ display: flex; justify-content: space-between; align-items: flex-start; margin-top: 2.2mm; }}
.p2-det {{ display: flex; flex-direction: column; }}
.p2-bot {{ display: flex; justify-content: space-between; align-items: stretch; margin-top: 3.8mm; flex: 1; gap: 5.5mm; }}
.p2-encl-col, .p2-tbl-col {{ display: flex; flex-direction: column; flex: none; }}
.sub-hd {{ display: flex; justify-content: space-between; align-items: baseline; border-bottom: 0.45mm solid #1C2A35; padding-bottom: 1.0mm; margin-bottom: 1.8mm; }}
.sub-hd b {{ font-size: 3.25mm; }}
.sub-hd span {{ font-size: 2.25mm; color: #647682; }}

.encl-pair {{ display: flex; justify-content: space-between; gap: 4.0mm; }}
.encl-item {{ position: relative; flex: none; }}
.encl-svg {{ border: 0.26mm solid #9E978B; overflow: hidden; background: #F4F1EA; }}
.encl-svg svg {{ width: 100%; height: 100%; display: block; }}
.encl-tag {{ position: absolute; left: 1.2mm; bottom: 1.2mm; background: rgba(252,251,247,0.94); border: 0.2mm solid #B8B1A3; border-radius: 0.6mm; padding: 0.45mm 1.3mm; font-size: 1.98mm; font-weight: 600; color: #1C2A35; }}

.diff-grid-4 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 2.2mm; margin-top: 2.4mm; flex: 1; }}
.d-mini {{ background: #FCFBF7; border: 0.2mm solid #D8D1C4; border-left: 0.85mm solid #1C2A35; border-radius: 0.6mm; padding: 1.6mm 2.2mm; display: flex; flex-direction: column; justify-content: center; }}
.d-mini > b {{ font-size: 2.34mm; color: #1C2A35; margin-bottom: 0.5mm; }}
.d-mini p {{ margin: 0; font-size: 2.10mm; line-height: 1.44; color: #3D505C; }}

.mini-tbl {{ width: 100%; border-collapse: collapse; font-size: 2.46mm; }}
.mini-tbl th {{ background: #ECE8DE; border-top: 0.35mm solid #1C2A35; border-bottom: 0.25mm solid #B8B1A3; padding: 1.9mm 1.2mm; text-align: left; font-weight: 700; color: #263845; white-space: nowrap; }}
.mini-tbl td {{ border-bottom: 0.16mm solid #E3DDD0; padding: 2.0mm 1.2mm; color: #324653; white-space: nowrap; }}
.mini-tbl tr.tot td {{ background: #F2EFE7; border-top: 0.25mm solid #B8B1A3; border-bottom: 0.32mm solid #8E999E; color: #1C2A35; font-weight: 700; }}
.mini-tbl .r {{ text-align: right; font-variant-numeric: tabular-nums; }}
.mini-tbl small {{ color: #6F808A; font-size: 2.06mm; }}
.mini-tbl i {{ width: 2.2mm; height: 2.2mm; border-radius: 0.35mm; display: inline-block; vertical-align: -0.25mm; margin-right: 0.9mm; }}

.stk-box {{ margin-top: 2.2mm; background: #FCFBF7; border: 0.22mm solid #DDD6C8; border-radius: 0.7mm; padding: 2.0mm 2.5mm; display: flex; flex-direction: column; gap: 1.6mm; }}
.stk-hd {{ display: flex; justify-content: space-between; align-items: baseline; }}
.stk-hd b {{ font-size: 2.48mm; color: #1C2A35; }}
.stk-hd span {{ font-size: 2.05mm; color: #647682; }}
.stk-row {{ display: flex; align-items: center; gap: 2.0mm; }}
.stk-lbl {{ width: 15.5mm; font-size: 2.35mm; font-weight: 700; flex: none; white-space: nowrap; }}
.stk-bar {{ flex: 1; height: 4.8mm; display: flex; border-radius: 0.5mm; overflow: hidden; border: 0.18mm solid #C5BEB0; }}
.stk-seg {{ height: 100%; display: flex; align-items: center; justify-content: center; font-family: "Avenir Next", sans-serif; font-size: 2.05mm; font-weight: 700; color: #FFFFFF; }}

.t-foot {{ font-size: 2.24mm; color: #4A5C68; line-height: 1.56; background: #FCFBF7; border: 0.2mm solid #DDD6C8; border-radius: 0.7mm; padding: 2.0mm 2.4mm; flex: 1; }}

/* PAGE 3 LAYOUT (6 spacious columns total: 3 UoM + 3 Rice -> max 28 rows/col!) */
.p3-grid {{ display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.06fr); gap: 6.4mm; margin-top: 3.4mm; flex: 1; overflow: hidden; }}
.p3-sec {{ display: flex; flex-direction: column; min-width: 0; overflow: hidden; }}
.ix-hd {{ display: flex; justify-content: space-between; align-items: baseline; border-bottom: 0.55mm solid #1C2A35; padding-bottom: 1.4mm; margin-bottom: 2.4mm; gap: 2mm; }}
.ix-hd b {{ font-size: 3.55mm; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.ix-hd span {{ font-size: 2.45mm; color: #647682; flex: none; }}
.ix-cols-3 {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 3.6mm; }}
.ix-col {{ min-width: 0; overflow: hidden; }}
.ix-row {{ display: flex; align-items: center; gap: 1.2mm; font-size: 2.86mm; line-height: 11.4mm; border-bottom: 0.16mm solid #E3DDD0; color: #243642; min-width: 0; }}
.ix-sw {{ width: 2.4mm; height: 2.4mm; border-radius: 0.4mm; flex: none; }}
.ix-id {{ font-family: "Avenir Next", sans-serif; font-weight: 700; color: #5A6B76; width: 7.8mm; flex: none; font-size: 2.58mm; }}
.ix-nm {{ flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.ix-fp {{ font-family: "Avenir Next", "PingFang SC", sans-serif; color: #526470; font-size: 2.50mm; flex: none; width: 14.5mm; text-align: right; }}
.ix-cl {{ font-family: "Avenir Next", "PingFang SC", sans-serif; font-weight: 700; color: #2E5E99; font-size: 2.50mm; flex: none; width: 7.5mm; text-align: right; white-space: nowrap; }}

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
pdf_out = os.path.join(OUT_DIR, "曼大与莱斯大学校园平面地图对比_终版.pdf")
subprocess.run([
    CHROME, "--headless=new", "--disable-gpu", "--no-sandbox",
    "--user-data-dir=/tmp/chrome_rice_atlas",
    "--print-to-pdf-no-header",
    f"--print-to-pdf={pdf_out}",
    f"file://{a2_html_path}"
], check=True, capture_output=True)
print(f"Rendered A2 3-page PDF: {pdf_out} ({os.path.getsize(pdf_out):,} bytes)")

png_files = [
    (1, os.path.join(OUT_DIR, "曼大与莱斯大学校园平面对比_01_同比例双校主图.png")),
    (2, os.path.join(OUT_DIR, "曼大与莱斯大学校园平面对比_02_莱斯双核放大与曼大飞地指标.png")),
    (3, os.path.join(OUT_DIR, "曼大与莱斯大学校园平面对比_03_两校全建筑分类索引.png")),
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
    }
    for x in ITEMS
], ensure_ascii=False)

PAIRS = [
    ("旗舰总图书馆", "M36", "R76"),
    ("校级行政主楼", "M29", "R36"),
    ("工程旗舰综合体", "M08", "R22"),
    ("生命科学旗舰", "M45", "R21"),
    ("纳米科研中心", "M69", "R24"),
    ("商学院旗舰",   "M12", "R01"),
    ("学生活动中心", "M48", "R46"),
    ("旗舰体育场馆", "M82", "R68"),
    ("主力本科社区", "M62", "R47"),
]
pair_btns = "".join(
    f'<button class="chip" data-pm="{m}" data-pr="{r}">{lbl}</button>'
    for lbl, m, r in PAIRS
)

WEB_HTML = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>曼彻斯特大学 × 美国莱斯大学（Rice University）同比例校园平面地图对比</title>
<style>
:root {{
  --paper: #F6F3EC; --card: #FCFBF7; --ink: #1C2A35; --sub: #4B5D69; --muted: #6C7D87;
  --rule: #D3CCC0; --uom: #6B4E91; --rice: #00205B;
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

#inspector {{ position: fixed; right: 20px; bottom: 20px; width: 395px; max-width: calc(100vw - 40px); background: var(--card); border: 1px solid #ACA597; border-left: 5px solid var(--ink); border-radius: 8px; box-shadow: 0 12px 32px rgba(20,30,40,.22); padding: 14px 16px; display: none; z-index: 50; }}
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
    <h1>两校校园平面地图同比例交互图集 · 曼彻斯特大学 × 美国莱斯大学（Rice University）</h1>
    <p>严格同比例尺 1:8,000 主图（曼大四片区 vs 莱斯大学休斯顿全景） · 1:4,000 双核精密放大 · 1:1 真实米制透明叠合对比 · 164 项建筑交互检索</p>
  </div>
  <div class="tabs">
    <button class="tab on" data-view="v-main">01 · 同比例 1:8,000 并排对照</button>
    <button class="tab" data-view="v-zoom">02 · 莱斯大学 1:4,000 双核放大</button>
    <button class="tab" data-view="v-ov">03 · 1:1 真实米制叠合比尺</button>
  </div>
</header>

<div class="toolbar">
  <div class="chips" id="schChips">
    <button class="chip on" data-sch="ALL">全部两校 (164)</button>
    <button class="chip" data-sch="UOM"><i style="background:#6B4E91"></i>曼彻斯特大学 (84)</button>
    <button class="chip" data-sch="RICE"><i style="background:#00205B"></i>莱斯大学 (80)</button>
  </div>
  <div class="chips" id="catChips">
    <button class="chip on" data-cat="ALL">全部功能</button>
    <button class="chip" data-cat="教学"><i style="background:#2E5E99"></i>教学</button>
    <button class="chip" data-cat="科研"><i style="background:#1D7E76"></i>科研</button>
    <button class="chip" data-cat="行政"><i style="background:#C45A3B"></i>行政</button>
    <button class="chip" data-cat="生活"><i style="background:#D8932F"></i>生活及活动</button>
    <button class="chip" data-cat="体育"><i style="background:#5E8F43"></i>体育</button>
    <button class="chip" data-cat="文博"><i style="background:#764F9A"></i>图书及文化</button>
    <button class="chip" data-cat="医疗"><i style="background:#BA4472"></i>医疗健康</button>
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

  <!-- VIEW 1: 1:8,000 STRICT SAME-SCALE SIDE BY SIDE -->
  <section id="v-main" class="view on">
    <div class="stage-scroll">
      <div class="stage-inner" style="width:100%;">
        <!-- Strict physical width ratio: Manchester 2160 m vs Rice 2280 m -> flex 216 : 228 -->
        <div class="panel-card" style="flex: 216 0 0;">
          <h3 style="border-bottom-color:var(--uom)"><span style="color:var(--uom);font-size:14.5px;font-weight:700">曼彻斯特大学（UoM）</span><span>主校区 2,160×2,160 m + 双飞地同比例 1:8,000</span></h3>
          <div class="svg-host">{ns_svg(SVG_M, "wm")}</div>
          <div class="encl-grid">
            <div class="encl-mini"><small>飞地 1 · 丁斯盖特 Rylands（896×768 m）</small>{ns_svg(SVG_R, "wr")}</div>
            <div class="encl-mini"><small>飞地 2 · 法洛菲尔德宿舍与体育（896×768 m）</small>{ns_svg(SVG_A, "wa")}</div>
          </div>
        </div>
        <div class="panel-card" style="flex: 228 0 0;">
          <h3 style="border-bottom-color:var(--rice)"><span style="color:var(--rice);font-size:14.5px;font-weight:700">美国莱斯大学（Rice University）</span><span>休斯顿主校全景 2,280×2,160 m · 严格同比例 1:8,000</span></h3>
          <div class="svg-host">{ns_svg(SVG_RICE_8000, "wrc")}</div>
        </div>
      </div>
    </div>
  </section>

  <!-- VIEW 2: 1:4,000 RICE TWIN-CORE ENLARGEMENTS -->
  <section id="v-zoom" class="view">
    <div class="stage-scroll">
      <div class="stage-inner" style="width:100%;">
        <div class="panel-card" style="flex:1">
          <h3 style="border-bottom-color:#00205B"><span style="color:#00205B;font-size:14.5px;font-weight:700">莱斯中北核 · 学术/工理四合院与北五书院（1:4,000）</span><span>1,100 × 800 m · 2.0× 精密放大</span></h3>
          <div class="svg-host">{ns_svg(SVG_RICE_NORTH, "wn")}</div>
        </div>
        <div class="panel-card" style="flex:1">
          <h3 style="border-bottom-color:#1D7E76"><span style="color:#1D7E76;font-size:14.5px;font-weight:700">莱斯西南核 · 南七书院(2026)、艺术走廊、商院与 BRC（1:4,000）</span><span>1,100 × 800 m · 2.0× 精密放大</span></h3>
          <div class="svg-host">{ns_svg(SVG_RICE_SOUTH, "ws")}</div>
        </div>
      </div>
    </div>
  </section>

  <!-- VIEW 3: 1:1 TRUE METER DRAG OVERLAY COMPARATOR -->
  <section id="v-ov" class="view">
    <div class="ov-wrap">
      <div class="ov-ctl">
        <h3 style="margin:0;font-size:15px">1:1 真实米制透明叠合比尺</h3>
        <p style="margin:0;color:var(--sub);line-height:1.55">右侧画布中每格为 <b>200 × 200 米</b>。底图固定为<b>曼大牛津路主校区</b>（紫色轮廓），上层为<b>莱斯大学完整休斯顿校园</b>（七色实测轮廓）。鼠标拖拽莱斯大学，可直观体验“总建筑基底几乎完全相等（24.71 vs 24.76 万㎡），但曼大高密压缩在牛津路走廊、莱斯舒展于 300 英亩橡树绿园”的强烈空间反差！</p>
        <label>曼大底图透明度 <input id="opM" type="range" min="15" max="100" value="82"></label>
        <label>莱斯叠层透明度 <input id="opR" type="range" min="20" max="100" value="82"></label>
        <button class="tab" id="ovReset">重置对准中心（Fondren 图书馆对齐曼大主楼）</button>
        <div style="font-size:12px;color:var(--muted);border-top:1px solid var(--rule);padding-top:10px;line-height:1.6">
          <b>体量速览：</b><br>
          · 曼大市区四片区用地 <b>89.04 万㎡</b>，总基底 24.71 万㎡，建面 101.4 万㎡（FAR 1.12）<br>
          · 莱斯休斯顿总用地 <b>123.00 万㎡</b>（1.38×），总基底 24.76 万㎡（1.00×），建面 61.7 万㎡（FAR 0.50）
        </div>
      </div>
      <div class="ov-box">
        <svg id="ovSvg" viewBox="-1400 -1300 2800 2600" fill-rule="evenodd" stroke-linejoin="round">
          <defs><pattern id="ovGrid" width="200" height="200" patternUnits="userSpaceOnUse"><path d="M200 0H0V200" fill="none" stroke="#C5BEB0" stroke-width="1.3" opacity="0.55"/></pattern></defs>
          <rect x="-1400" y="-1300" width="2800" height="2600" fill="#F4F1EA"/>
          <rect x="-1300" y="-1200" width="2600" height="2400" fill="url(#ovGrid)" stroke="#B7B0A1" stroke-width="2.0"/>
          <line x1="-1300" y1="0" x2="1300" y2="0" stroke="#9EA6AC" stroke-width="1.4" stroke-dasharray="12,9"/>
          <line x1="0" y1="-1200" x2="0" y2="1200" stroke="#9EA6AC" stroke-width="1.4" stroke-dasharray="12,9"/>
          <g id="ovUom" opacity="0.82">{OV_M}</g>
          <g id="ovRice" opacity="0.82" transform="translate(0,0)">{OV_RICE}</g>
        </svg>
      </div>
    </div>
  </section>

  <!-- COMPLETE SEARCHABLE DATABASE -->
  <section class="tbl-sec">
    <div class="tbl-hd">
      <div><b style="font-size:16px">两校主要建筑完整数据库（曼大 84 项 + 莱斯大学 80 项）</b> <span id="tblCnt" style="font-size:12.5px;color:var(--muted);margin-left:8px"></span></div>
      <input id="qBox" type="search" placeholder="搜索建筑中英文名、代码、书院或具体用途...">
    </div>
    <div class="tbl-wrap">
      <table class="dir">
        <thead><tr><th>编号</th><th>高校</th><th>代码/图号</th><th>网格</th><th>功能分区</th><th>建筑名称</th><th>具体用途</th><th class="r">占地估算 (㎡)</th><th class="r">参考建面 / 口径</th></tr></thead>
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
    if (q && !(x.id + " " + x.name + " " + x.cn + " " + x.uses + " " + x.num + " " + x.sname).toLowerCase().includes(q)) return false;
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
    (x.num ? `<span style="background:#3B505E">${{x.num}}</span>` : "") +
    (x.cell ? `<span style="background:#5A6B76">网格 ${{x.cell}}</span>` : "");
  document.getElementById("iUses").textContent = x.uses;
  document.getElementById("iNums").innerHTML =
    `<div><small style="color:#6C7D87">占地估算（${{x.fbasis}}）</small><br><b>约 ${{x.val.toLocaleString()}} ㎡</b></div>` +
    `<div><small style="color:#6C7D87">参考建面 / 层数</small><br><b>${{x.gfa ? '约 ' + x.gfa.toLocaleString() + ' ㎡' : '未公开'}}（约 ${{x.floors || '?'}} 层）</b></div>`;
  box.classList.add("show");
}}

document.querySelectorAll(".pair-bar .chip[data-pm]").forEach(b => b.addEventListener("click", () => {{
  selIds = new Set([b.dataset.pm, b.dataset.pr]);
  applyFilters();
  const xm = BY_ID[b.dataset.pm], xr = BY_ID[b.dataset.pr];
  const box = document.getElementById("inspector");
  box.style.borderLeftColor = "#1C2A35";
  document.getElementById("iName").textContent = `同类型地标配对：${{b.textContent}}`;
  document.getElementById("iTags").innerHTML = `<span style="background:#6B4E91">${{xm.id}} 曼大</span><span style="background:#00205B">${{xr.id}} 莱斯</span>`;
  document.getElementById("iUses").innerHTML = `<b>曼大：</b>${{xm.name}}（约 ${{xm.val.toLocaleString()}} ㎡）<br><b>莱斯：</b>${{xr.name}}（${{xr.cn}}，约 ${{xr.val.toLocaleString()}} ㎡）`;
  document.getElementById("iNums").innerHTML = `<div><small>曼大占地</small><br><b>约 ${{xm.val.toLocaleString()}} ㎡</b></div><div><small>莱斯占地</small><br><b>约 ${{xr.val.toLocaleString()}} ㎡</b></div>`;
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
const ovSvg = document.getElementById("ovSvg"), ovRice = document.getElementById("ovRice");
ovSvg.addEventListener("pointerdown", e => {{ drag = {{ sx: e.clientX, sy: e.clientY, ox: ovX, oy: ovY }}; ovSvg.setPointerCapture(e.pointerId); }});
ovSvg.addEventListener("pointermove", e => {{
  if (!drag) return;
  const r = ovSvg.getBoundingClientRect();
  const sc = 2800 / r.width;
  ovX = drag.ox + (e.clientX - drag.sx) * sc;
  ovY = drag.oy + (e.clientY - drag.sy) * sc;
  ovRice.setAttribute("transform", `translate(${{ovX.toFixed(1)}},${{ovY.toFixed(1)}})`);
}});
ovSvg.addEventListener("pointerup", () => drag = null);
document.getElementById("opM").addEventListener("input", e => document.getElementById("ovUom").setAttribute("opacity", e.target.value / 100));
document.getElementById("opR").addEventListener("input", e => ovRice.setAttribute("opacity", e.target.value / 100));
document.getElementById("ovReset").addEventListener("click", () => {{ ovX = 0; ovY = 0; ovRice.setAttribute("transform", "translate(0,0)"); }});

applyFilters();
</script>
</body>
</html>"""

web_out = os.path.join(OUT_DIR, "曼大与莱斯大学校园平面地图对比_终版.html")
with open(web_out, "w", encoding="utf-8") as f:
    f.write(WEB_HTML)
print(f"Saved Interactive Web Atlas: {web_out} ({os.path.getsize(web_out):,} bytes)")
print("ALL RICE - MANCHESTER PLATES & WEB ATLAS GENERATED SUCCESSFULLY!")
