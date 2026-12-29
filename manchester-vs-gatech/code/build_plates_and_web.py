#!/usr/bin/env python3
"""Build:
1. A2 Landscape 3-Page Strict-Scale Vector Atlas -> PDF + 3 x 4K PNGs (via Chrome headless + Ghostscript):
   - 曼大与佐治亚理工校园平面地图对比_终版.pdf
   - 曼大与佐治亚理工校园平面对比_01_同比例双校主图.png (strict 1:8,000: UoM 2,160x2,160m vs GT complete 2,240x2,160m!)
   - 曼大与佐治亚理工校园平面对比_02_佐治亚理工双核放大与曼大飞地指标.png (strict 1:4,000 GT twin zooms + strict 1:8,000 UoM enclaves + tables!)
   - 曼大与佐治亚理工校园平面对比_03_两校全建筑分类索引.png (185-item full two-university visual directory)
2. Interactive Two-University Same-Scale Web Atlas:
   - 曼大与佐治亚理工校园平面地图对比_终版.html
"""
import json
import os
import re
import subprocess
from html import escape

BASE = "/Users/zhangqiyue/Desktop/room/gt_manchester_work"
SVG_DIR = os.path.join(BASE, "svgs")
OUT_DIR = "/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与佐治亚理工学院_终版"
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

SVG_GT_8000 = open(os.path.join(SVG_DIR, "svg_gt_8000.svg"), encoding="utf-8").read()
SVG_GT_WEST = open(os.path.join(SVG_DIR, "svg_gt_west_4000.svg"), encoding="utf-8").read()
SVG_GT_EAST = open(os.path.join(SVG_DIR, "svg_gt_east_4000.svg"), encoding="utf-8").read()
OV_GT = open(os.path.join(SVG_DIR, "ov_GT_paths.txt"), encoding="utf-8").read()

def ns_svg(svg_str, tag):
    s = re.sub(r'id="(ht-[^"]+|clip[^"]*)"', rf'id="\1-{tag}"', svg_str)
    s = re.sub(r'url\(#(ht-[^)]+|clip[^)]*)\)', rf'url(#\1-{tag})', s)
    return s

# ------------------------------------------------------------------------------
# SCALE BARS & COMPASS SVGs (Strict Physical Millimeters for A2 Print!)
# ------------------------------------------------------------------------------
# 1:8,000 -> 100 m = 12.5 mm -> 0..400 m = 50.0 mm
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

# 1:4,000 -> 50 m = 12.5 mm -> 0..200 m = 50.0 mm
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
          <span class="p-schools">曼彻斯特大学（UoM） &nbsp;/&nbsp; 佐治亚理工学院（Georgia Tech）</span>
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
    <span><i style="background:#BA4472"></i><b>医疗健康</b> Health</span>
  </div>
  <div class="p-leg-r">
    <span><b class="bdg" style="background:#6B4E91">UoM</b> 曼彻斯特大学</span>
    <span><b class="bdg" style="background:#9A741B">GT</b> 佐治亚理工学院</span>
    <span><i class="ht-sw"></i>校企合作区（Sister / Science Square）</span>
    <span><i class="bd-sw"></i>GT 官方校园边界（OSM r3341535）</span>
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
# Left  (UoM Main Campus): 2,160 x 2,160 m -> 270.0 x 270.0 mm + 4.6mm rails = 274.6 x 274.6 mm
# Right (GT Complete Campus): 2,240 x 2,160 m -> 280.0 x 270.0 mm + 4.6mm rails = 284.6 x 274.6 mm
# Gap = 8.8 mm -> 274.6 + 8.8 + 284.6 = 568.0 mm (EXACT A2 usable width!)
# Both maps share IDENTICAL 274.6 mm height, leaving ~88 mm for sleek comparative dashboard!
# ==============================================================================
U = MACRO["UOM"]
G = MACRO["GT"]

def p1_bar_row(label, u_val, u_txt, g_val, g_txt, max_v):
    uw = max(4.0, u_val / max_v * 100)
    gw = max(4.0, g_val / max_v * 100)
    return f"""<div class="cmp-row">
      <div class="cmp-l"><span>{u_txt}</span><div class="cmp-tr cmp-tr-l"><div class="cmp-fi" style="width:{uw:.1f}%;background:#6B4E91"></div></div></div>
      <div class="cmp-m">{label}</div>
      <div class="cmp-r"><div class="cmp-tr"><div class="cmp-fi" style="width:{gw:.1f}%;background:#9A741B"></div></div><span>{g_txt}</span></div>
    </div>"""

P1_BARS = "".join([
    p1_bar_row("核心用地",   U["land_w"], f"约 {U['land_w']:.1f} 万㎡", G["land_w"], f"约 {G['land_w']:.1f} 万㎡", 195.0),
    p1_bar_row("建筑占地",   U["fp_w"],   f"约 {U['fp_w']:.1f} 万㎡",   G["fp_w"],   f"约 {G['fp_w']:.1f} 万㎡",   50.0),
    p1_bar_row("估算总建面", U["gfa_w"],  f"约 {U['gfa_w']:.1f} 万㎡",  G["gfa_w"],  f"约 {G['gfa_w']:.1f} 万㎡*", 170.0),
    p1_bar_row("建筑覆盖率", U["cov"],    f"约 {U['cov']:.1f}%",        G["cov"],    f"约 {G['cov']:.1f}%",        32.0),
    p1_bar_row("估算容积率", U["far"],    f"约 {U['far']:.2f}",         G["far"],    f"约 {G['far']:.2f}",         1.25),
    p1_bar_row("等效层数",   U["floors"], f"约 {U['floors']:.1f} 层",   G["floors"], f"约 {G['floors']:.1f} 层",   4.6),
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

    <div class="p1-col" style="width:284.6mm;">
      <div class="m-hd" style="border-bottom-color:#9A741B">
        <div><b style="color:#9A741B">佐治亚理工学院</b> <small>Georgia Institute of Technology (GT)</small></div>
        <span>亚特兰大中城全景 2,240 × 2,160 m · 严格 1:8,000（含跨高速 Tech Square、Science Square 与 14 街 GTRI）</span>
      </div>
      {grid_frame("ABCDEFG", "123456", 280.0, 270.0, ns_svg(SVG_GT_8000, "p1g"))}
    </div>
  </div>

  <div class="p1-bot">
    <div class="p1-card" style="border-left-color:#6B4E91">
      <div class="pc-top"><b>曼大 · 沿牛津路高密串联的英式都市走廊校</b><span>84 项校有 · 等效 4.1 层</span></div>
      <p>市区四大片区总用地 <b>89.04 万㎡</b>，清单 84 项占地 <b>22.52 万㎡</b>（全校总基底 24.71 万㎡，估算总建面 <b>101.44 万㎡</b>）。教学与科研合计占比高达 <b>56.7%</b>，并拥有强大的医学（Stopford/MRI 占 7.5%）与文博（8.9%）板块；通过 27.8% 覆盖率与 <b>1.12 容积率</b>在市中心高密织补，大宗本科宿舍与体育外移南郊法洛菲尔德飞地（详见第 02 页）。</p>
    </div>
    <div class="p1-cmp">
      <div class="cmp-hd"><b style="color:#6B4E91">● 曼大 (UoM)</b><span>规模、密度与强度同口径对照</span><b style="color:#9A741B">佐治亚理工 (GT) ●</b></div>
      {P1_BARS}
    </div>
    <div class="p1-card" style="border-left-color:#9A741B">
      <div class="pc-top"><b>佐治亚理工 · 跨高速缝合的美式都市理工核</b><span>100 项校有 + 1 合作塔 · 等效 3.5 层</span></div>
      <p>亚特兰大中城运营总用地 <b>180.84 万㎡</b>（446.9 英亩，官方主校 400 英亩 / 161.9 万㎡），100 项校有主力建筑基底 <b>45.62 万㎡</b>（曼大 <b>2.03×</b>）、总建面 <b>158.94 万㎡</b>（*Fall 2025 官方 Fact Book 校产 253 栋合计 1531.9 万 GSF / 142.3 万㎡）。覆盖率 25.2%、FAR <b>0.88</b>；教/研/行/生四足均占 ~21%，体育占 <b>13.5%</b>（4.5×），并借第五街桥跨越 I-75/85 高速构建东翼 <b>Tech Square</b> 与西南 <b>Science Square</b> 双创极。</p>
    </div>
  </div>
  <footer class="p-ft">
    <div><b>同比例与数据说明</b> 本页两幅全景平面图严守 <b>1 : 8 000</b>（100 m = 12.5 mm）；曼大完全沿用前次终版实测（84 项 / 22.52 万㎡）；佐治亚理工 101 项（238 个多边形）由 OSM WGS84 闭合轮廓扣减内院并经 0.5 m 网格并集零重叠校验实测（均注明约/估算值），斜线 Science Square Labs（2,560 ㎡）为校企共建区不计入校有合计。</div>
    <div>资料来源：曼大前次终版实测（2026.10 校图） · Georgia Tech 官方地图（map.gatech.edu）与 IRP Fact Book（2015/2025） · OSM　｜　第 01 / 03 页 · 2026.12.29</div>
  </footer>
</section>"""

# ==============================================================================
# PAGE 2: STRICT 1:4,000 (2.0x) GT TWIN-CORE ENLARGEMENTS + STRICT 1:8,000 UoM ENCLAVES + TABLES
# Top row: Two strict 1:4,000 zooms -> 1,100 x 800 m -> 275.0 x 200.0 mm + 4.6mm rails = 279.6 x 204.6 mm each!
#          279.6 + 8.8 + 279.6 = 568.0 mm (EXACT!)
# Bottom row (~158 mm tall):
#   Col 1 (228.0 mm): UoM Enclaves at STRICT 1:8,000 (112.0 x 96.0 mm each!) + 4-point spatial comparison grid below!
#   Col 2 (165.0 mm): 7-category footprint comparison table + stacked proportion bar!
#   Col 3 (165.0 mm): Sub-district land/GFA/FAR accounting table + Official Fact Book cross-check note!
#   Total width = 228.0 + 5.0 + 165.0 + 5.0 + 165.0 = 568.0 mm (EXACT!)
# ==============================================================================
cat_trs = []
for c in CAT_ORDER:
    uc = U["cats"][c]
    gc = G["cats"][c]
    ratio = gc["fp"] / uc["fp"] if uc["fp"] else 0
    cat_trs.append(f"""<tr>
      <td><i style="background:{CAT_META[c][0]}"></i><b>{CAT_META[c][2]}</b></td>
      <td class="r">{uc['n']}</td>
      <td class="r">{uc['fp']:,} <small>({uc['pct']:.1f}%)</small></td>
      <td class="r">{gc['n']}</td>
      <td class="r">{gc['fp']:,} <small>({gc['pct']:.1f}%)</small></td>
      <td class="r">{ratio:.2f}×</td>
    </tr>""")
cat_trs.append(f"""<tr class="tot">
  <td><b>校有主体合计</b></td>
  <td class="r"><b>{U['n_own']}</b></td>
  <td class="r"><b>{U['fp_list']:,}</b> <small>(100%)</small></td>
  <td class="r"><b>{G['n_own']}</b></td>
  <td class="r"><b>{G['fp_list']:,}</b> <small>(100%)</small></td>
  <td class="r"><b>{G['fp_list']/U['fp_list']:.2f}×</b></td>
</tr>""")

def stacked_bar(lbl, col, cats, tot_fp):
    segs = []
    for c in CAT_ORDER:
        pct = cats[c]["fp"] / tot_fp * 100.0
        txt = f"{pct:.0f}%" if pct >= 5.5 else ""
        segs.append(f'<div class="stk-seg" style="width:{pct:.2f}%;background:{CAT_META[c][0]}">{txt}</div>')
    return f'<div class="stk-row"><span class="stk-lbl" style="color:{col}">{lbl}</span><div class="stk-bar">{"".join(segs)}</div></div>'

STK_MIX = stacked_bar("曼大 UoM", "#6B4E91", U["cats"], U["fp_list"]) + stacked_bar("佐治亚理工", "#9A741B", G["cats"], G["fp_list"])

# Compute accurate GT sub-district summaries from GT_ITEMS
gt_items = [x for x in ITEMS if x["school"] == "GT" and not x.get("partner")]
def sum_zones(zones):
    sub = [x for x in gt_items if x["area"] in zones]
    return sum(x["val"] for x in sub) / 1e4, sum(x["gfa"] for x in sub) / 1e4

gt_main_fp, gt_main_gfa = sum_zones({"历史山丘", "中央核心", "中央工科", "中央理科", "中央设计", "中北计算核", "中北理科", "中北生物", "中北生态", "中北生物纳米", "中北区", "西中工科", "西中制造核", "西中生活", "东区山丘", "东区体育", "东区生活", "东区社区", "东北区", "东北体育", "中北体育", "西区生活", "西区体育"})
gt_ts_fp, gt_ts_gfa = sum_zones({"科技广场"})
gt_na_fp, gt_na_gfa = sum_zones({"南区北大道", "西南NARA", "西南玛丽"})
gt_n14_fp, gt_n14_gfa = sum_zones({"北区10街", "西北10街", "北区14街", "外围南北"})

DIST_ROWS = [
    ("曼大 · 牛津路及萨克维尔主轴", "53.30", "19.87", "86.9", "37.3%", "1.61"),
    ("曼大 · 法洛菲尔德飞地（宿/体）", "28.90", "2.93",  "9.0",  "10.1%", "0.31"),
    ("曼大 · 维多利亚公园与丁斯盖特", "6.84",  "1.91",  "5.5",  "27.9%", "0.80"),
    ("曼大市区四片区总计（终版实测）", "89.04", "24.71", "101.4","27.8%", "1.12"),
    ("GT · 中央/山丘/生物纳米/东西主校", "134.50", f"{gt_main_fp:.2f}", f"{gt_main_gfa:.1f}", f"{gt_main_fp/134.50*100:.1f}%", f"{gt_main_gfa/134.50:.2f}"),
    ("GT · 跨高速东翼 Tech Square 创新区", "10.80", f"{gt_ts_fp:.2f}", f"{gt_ts_gfa:.1f}", f"{gt_ts_fp/10.80*100:.1f}%", f"{gt_ts_gfa/10.80:.2f}"),
    ("GT · 南区北大道公寓与西南 NARA", "18.60", f"{gt_na_fp:.2f}", f"{gt_na_gfa:.1f}", f"{gt_na_fp/18.60*100:.1f}%", f"{gt_na_gfa/18.60:.2f}"),
    ("GT · 10街/14街 GTRI 与科创北区", "16.94", f"{gt_n14_fp:.2f}", f"{gt_n14_gfa:.1f}", f"{gt_n14_fp/16.94*100:.1f}%", f"{gt_n14_gfa/16.94:.2f}"),
    ("GT 运营总用地合计（100项校有）",  "180.84", f"{G['fp_w']:.2f}", f"{G['gfa_w']:.1f}", f"{G['cov']:.1f}%", f"{G['far']:.2f}"),
    ("GT 官方 Fact Book 口径（400英亩）", "161.87", "—", "142.3", "—", "0.88"),
]
dist_trs = []
for idx, (nm, ld, fp, gfa, cov, far) in enumerate(DIST_ROWS):
    cls = ' class="tot"' if idx in (3, 8) else (' class="sub-tot"' if idx == 9 else "")
    dist_trs.append(f'<tr{cls}><td>{nm}</td><td class="r">{ld}</td><td class="r">{fp}</td><td class="r">{gfa}</td><td class="r">{cov}</td><td class="r">{far}</td></tr>')

PAGE2 = f"""<section class="page">
  {page_header(2, "佐治亚理工双核 2.0× 放大、曼大双飞地与指标汇总", "上方详图严格放大比例", "1 : 4 000", SCALE_BAR_4000)}
  {LEGEND_BAR}
  <div class="p2-top">
    <div class="p2-det" style="width:279.6mm;">
      <div class="m-hd" style="border-bottom-color:#1D7E76">
        <div><b style="color:#1D7E76">GT 中西核 · 工科制造、生物纳米、学生中心与奥运体育（2.0×）</b> <small>Engineering, Bio/Nano Quad, Student Ctr & CRC</small></div>
        <span>1,100 × 800 m · 严格 1:4,000</span>
      </div>
      {grid_frame("ABCDE", "1234", 275.0, 200.0, ns_svg(SVG_GT_WEST, "p2w"))}
    </div>
    <div class="p2-det" style="width:279.6mm;">
      <div class="m-hd" style="border-bottom-color:#9A741B">
        <div><b style="color:#9A741B">GT 东核 · 历史山丘、博比多德球场与跨高速科技广场（2.0×）</b> <small>Historic Hill, Library, Bobby Dodd & Tech Square</small></div>
        <span>1,100 × 800 m · 严格 1:4,000</span>
      </div>
      {grid_frame("ABCDE", "1234", 275.0, 200.0, ns_svg(SVG_GT_EAST, "p2e"))}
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
        <div class="d-mini" style="border-left-color:#2E5E99"><b>1. 空间骨架：单轴织补 vs 跨高速双创极</b><p>曼大沿牛津路 2 km 线性融合市政街道；GT 借 <b>5th St 桥跨越 14 车道 I-75/85 高速</b>缝合东翼 Tech Square（2026 双子塔/Coda），西拓 Science Square。</p></div>
        <div class="d-mini" style="border-left-color:#5E8F43"><b>2. 体育与奥运遗产：6.1% vs 13.5%（4.5×）</b><p>曼大体育设施紧凑分散且大球场外移法洛菲尔德；GT 校内坐拥 <b>5.5 万人 Bobby Dodd 球场</b>、<b>1996 奥运泳馆 CRC</b> 与 <b>McCamish</b>，体育占地 6.15 万㎡。</p></div>
        <div class="d-mini" style="border-left-color:#BA4472"><b>3. 学科结构：医学/文博重镇 vs 纯理工双核</b><p>曼大医疗（7.5%）与文博（8.9%）体量庞大；GT 无附属医学院（医疗仅 0.4%），将重资产倾注于<b>生物纳米四合院、制造集群与近 10 亿美元 GTRI 研究院</b>。</p></div>
        <div class="d-mini" style="border-left-color:#C45A3B"><b>4. 校园通勤与居住：公交外移 vs 立体停车+万床在籍</b><p>曼大依托公交走廊、本科宿舍外置南郊；GT 校内布局东西/北大道/兄弟会逾 <b>10,313 床位</b>（占 21.3%）与 <b>10 座巨型停车楼</b>（行政后勤占 20.1%）。</p></div>
      </div>
    </div>

    <div class="p2-tbl-col" style="width:165.0mm;">
      <div class="sub-hd"><b>七大功能分区建筑占地对比（㎡）</b><span>校有主体对照</span></div>
      <table class="mini-tbl">
        <thead><tr><th>功能分区</th><th class="r">曼大</th><th class="r">曼大占地(占比)</th><th class="r">GT</th><th class="r">GT 占地(占比)</th><th class="r">倍率</th></tr></thead>
        <tbody>{"".join(cat_trs)}</tbody>
      </table>
      <div class="stk-box">
        <div class="stk-hd"><b>七大功能占地结构占比（%）</b><span>教/研/行/生/体/文/医</span></div>
        {STK_MIX}
      </div>
      <div class="t-foot" style="margin-top:2.2mm;"><b>结构洞察：</b>两校虽同为大都市高密校区（覆盖率 27.8% vs 25.2%），但功能重心迥异——曼大呈<b>“教研 56.7% 绝对主导”</b>，而 GT 呈<b>“研 21.6% / 生 21.3% / 教 20.8% / 行 20.1% 四足均衡 + 体育 13.5%”</b>的高度复合结构；尤其是 <b>Tech Square</b> 局部容积率高达 <b>2.59（约 2.6）</b>，成为全美产学研垂直密集开发典范。</div>
    </div>

    <div class="p2-tbl-col" style="width:165.0mm;">
      <div class="sub-hd"><b>分片区用地、建面与容积率核算</b><span>单位：万㎡</span></div>
      <table class="mini-tbl">
        <thead><tr><th>高校 / 空间片区</th><th class="r">用地</th><th class="r">占地</th><th class="r">建面</th><th class="r">覆盖率</th><th class="r">FAR</th></tr></thead>
        <tbody>{"".join(dist_trs)}</tbody>
      </table>
      <div class="t-foot" style="margin-top:2.2mm;"><b>官方 Fact Book 交叉核验：</b>曼大 HESA GIA 逾 88.7 万㎡，终版总建面估算 101.4 万㎡；GT Fall 2025 官方 Fact Book 校产 <b>253 栋合计 15,318,523 GSF（约 142.31 万㎡）</b>，对应 400 英亩主校容积率 <b>0.88</b>。本清单 100 项主力建筑估算总建面 <b>158.94 万㎡</b>（多出约 16.6 万㎡源自 2026 新投用 Tech Square 3 期 41.65 万尺、Coda 校用租区及基金会/兄弟会社区），与运营总用地 180.84 万㎡计算之 FAR（<b>0.88</b>）完全吻合。</div>
    </div>
  </div>
  <footer class="p-ft">
    <div><b>详图阅读指引</b> 上排两幅 GT 核心详图严守 <b>1 : 4 000</b>（主图 2.0 倍），清晰标出生物纳米区（Marcus/EBB/MoSE/Ford/IBB）、制造群（MRDC/Love/Callaway）、历史山丘（Tech Tower/Skiles/Guggenheim）、Bobby Dodd 与跨高速 Tech Square 全楼；下排左侧曼大两幅飞地严守 <b>1 : 8 000</b>，与第 01 页主图等尺。</div>
    <div>第 02 / 03 页 · 完整两校 185 项全建筑分类网格索引见第 03 页　｜　2026.12.29</div>
  </footer>
</section>"""

# ==============================================================================
# PAGE 3: FULL 185-BUILDING TWO-UNIVERSITY DIRECTORY & GRID INDEX
# Left: UoM (84 items -> 3 cols x 28 rows)
# Right: GT (101 items -> 4 cols x 26 rows)
# ==============================================================================
def build_index_rows(items_list, show_cn=True):
    out = []
    for r in items_list:
        col = CAT_META[r["cat"]][0]
        if not show_cn:
            nm = r["name"]
        else:
            cn = r["name_cn"]
            bno = r.get("num", "")
            nm = f"{cn}（#{bno}）" if bno and len(bno) <= 4 and len(cn) <= 9 else cn
        cell = r.get("cell", "—")
        fp = f"约{r['val']:,}"
        out.append(f'<div class="ix-row"><i class="ix-sw" style="background:{col}"></i><span class="ix-id">{r["id"]}</span><span class="ix-nm">{escape(nm)}</span><span class="ix-fp">{fp}</span><span class="ix-cl">{escape(cell)}</span></div>')
    return out

def chunk_cols(rows, ncols):
    per = (len(rows) + ncols - 1) // ncols
    return "".join(f'<div class="ix-col">{"".join(rows[i*per:(i+1)*per])}</div>' for i in range(ncols))

uom_ix = build_index_rows([x for x in ITEMS if x["school"] == "UOM"], show_cn=False)
gt_ix  = build_index_rows([x for x in ITEMS if x["school"] == "GT"],  show_cn=True)

PAGE3 = f"""<section class="page">
  {page_header(3, "两校全量 185 项主要建筑分类、占地估算与网格索引", "完整图幅目录索引", "185 项", SCALE_BAR_8000)}
  {LEGEND_BAR}
  <div class="p3-grid">
    <div class="p3-sec">
      <div class="ix-hd" style="border-bottom-color:#6B4E91"><b style="color:#6B4E91">曼彻斯特大学（M01–M84，共 84 项 · 清单占地约 225,180 ㎡）</b><span>沿用前次终版实测 · 单位 ㎡ · 网格</span></div>
      <div class="ix-cols-3">{chunk_cols(uom_ix, 3)}</div>
    </div>
    <div class="p3-sec">
      <div class="ix-hd" style="border-bottom-color:#9A741B"><b style="color:#9A741B">佐治亚理工学院（G01–G101，100 项校有约 456,210 ㎡；G53 为校企合作科学广场）</b><span>WGS84 闭合轮廓实测 · 单位 ㎡ · 网格</span></div>
      <div class="ix-cols-4">{chunk_cols(gt_ix, 4)}</div>
    </div>
  </div>
  <footer class="p-ft">
    <div><b>索引与口径说明</b> 本索引涵盖两校全部 185 项（曼大 84 项全量沿用前次终版实测；佐治亚理工 100 项核心校有建筑/组团 + 1 项校企共建生命科学塔 G53，共计 238 个多边形经零重叠校验并取整至 10 ㎡）；各建筑完整英文官方名、官方楼号、具体用途、层数及 IRP Fact Book 官方 GSF/GFA 参考面积详载于配套 Excel 数据簿与 Markdown 分析报告。</div>
    <div>第 03 / 03 页 · 曼彻斯特大学与佐治亚理工学院校园空间布局终版图集　｜　2026.12.29</div>
  </footer>
</section>"""

A2_HTML = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>曼彻斯特大学与佐治亚理工学院校园平面地图对比 · A2 终版图册</title>
<style>
@page {{ size: 594mm 420mm; margin: 0; }}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; padding: 0; background: #F6F3EC; color: #1C2A35; font-family: "PingFang SC", "Hiragino Sans GB", "Avenir Next", -apple-system, sans-serif; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
.page {{ width: 594mm; height: 420mm; padding: 8.5mm 13mm 7.5mm; background: #F6F3EC; display: flex; flex-direction: column; page-break-after: always; overflow: hidden; }}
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
.ht-sw {{ width: 3.4mm; height: 2.9mm; border-radius: 0.5mm; display: inline-block; border: 0.25mm solid #11524D; background: repeating-linear-gradient(45deg, #1D7E76, #1D7E76 0.8mm, #FAF8F2 0.8mm, #FAF8F2 1.5mm); }}
.bd-sw {{ width: 4.0mm; height: 0; border-top: 0.55mm dashed #9A741B; display: inline-block; }}

.m-hd {{ display: flex; justify-content: space-between; align-items: baseline; border-bottom: 0.55mm solid #1C2A35; padding-bottom: 0.8mm; margin-bottom: 1.0mm; }}
.m-hd b {{ font-size: 3.6mm; font-weight: 700; }}
.m-hd small {{ font-family: "Avenir Next", sans-serif; font-size: 2.32mm; color: #647682; margin-left: 0.8mm; }}
.m-hd span {{ font-size: 2.28mm; color: #5D6F7A; font-weight: 500; }}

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
.cmp-hd {{ display: flex; justify-content: space-between; align-items: baseline; font-size: 2.55mm; border-bottom: 0.22mm solid #DDD6C8; padding-bottom: 1.0mm; margin-bottom: 1.2mm; }}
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
.p2-bot {{ display: flex; justify-content: space-between; align-items: stretch; margin-top: 3.8mm; flex: 1; gap: 5.0mm; }}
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
.d-mini > b {{ font-size: 2.38mm; color: #1C2A35; margin-bottom: 0.5mm; }}
.d-mini p {{ margin: 0; font-size: 2.12mm; line-height: 1.44; color: #3D505C; }}

.mini-tbl {{ width: 100%; border-collapse: collapse; font-size: 2.48mm; }}
.mini-tbl th {{ background: #ECE8DE; border-top: 0.35mm solid #1C2A35; border-bottom: 0.25mm solid #B8B1A3; padding: 1.95mm 1.2mm; text-align: left; font-weight: 700; color: #263845; white-space: nowrap; }}
.mini-tbl td {{ border-bottom: 0.16mm solid #E3DDD0; padding: 2.05mm 1.2mm; color: #324653; white-space: nowrap; }}
.mini-tbl tr.tot td {{ background: #F2EFE7; border-top: 0.25mm solid #B8B1A3; border-bottom: 0.32mm solid #8E999E; color: #1C2A35; font-weight: 700; }}
.mini-tbl tr.sub-tot td {{ background: #FAF7F0; color: #4A5C68; font-style: italic; }}
.mini-tbl .r {{ text-align: right; font-variant-numeric: tabular-nums; }}
.mini-tbl small {{ color: #6F808A; font-size: 2.08mm; }}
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

/* PAGE 3 LAYOUT (7 columns total: 3 UoM + 4 GT -> max 28 rows/col!) */
.p3-grid {{ display: grid; grid-template-columns: minmax(0, 0.96fr) minmax(0, 1.38fr); gap: 5.6mm; margin-top: 3.4mm; flex: 1; overflow: hidden; }}
.p3-sec {{ display: flex; flex-direction: column; min-width: 0; overflow: hidden; }}
.ix-hd {{ display: flex; justify-content: space-between; align-items: baseline; border-bottom: 0.55mm solid #1C2A35; padding-bottom: 1.4mm; margin-bottom: 2.4mm; gap: 2mm; }}
.ix-hd b {{ font-size: 3.5mm; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.ix-hd span {{ font-size: 2.45mm; color: #647682; flex: none; }}
.ix-cols-3 {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 3.4mm; }}
.ix-cols-4 {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 3.2mm; }}
.ix-col {{ min-width: 0; overflow: hidden; }}
.ix-row {{ display: flex; align-items: center; gap: 1.2mm; font-size: 2.82mm; line-height: 11.4mm; border-bottom: 0.16mm solid #E3DDD0; color: #243642; min-width: 0; }}
.ix-sw {{ width: 2.4mm; height: 2.4mm; border-radius: 0.4mm; flex: none; }}
.ix-id {{ font-family: "Avenir Next", sans-serif; font-weight: 700; color: #5A6B76; width: 8.2mm; flex: none; font-size: 2.55mm; }}
.ix-nm {{ flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.ix-fp {{ font-family: "Avenir Next", "PingFang SC", sans-serif; color: #526470; font-size: 2.48mm; flex: none; width: 14.5mm; text-align: right; }}
.ix-cl {{ font-family: "Avenir Next", "PingFang SC", sans-serif; font-weight: 700; color: #2E5E99; font-size: 2.48mm; flex: none; width: 7.5mm; text-align: right; white-space: nowrap; }}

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
pdf_out = os.path.join(OUT_DIR, "曼大与佐治亚理工校园平面地图对比_终版.pdf")
subprocess.run([
    CHROME, "--headless=new", "--disable-gpu", "--no-sandbox",
    "--user-data-dir=/tmp/chrome_gt_atlas",
    "--print-to-pdf-no-header",
    f"--print-to-pdf={pdf_out}",
    f"file://{a2_html_path}"
], check=True, capture_output=True)
print(f"Rendered A2 3-page PDF: {pdf_out} ({os.path.getsize(pdf_out):,} bytes)")

png_files = [
    (1, os.path.join(OUT_DIR, "曼大与佐治亚理工校园平面对比_01_同比例双校主图.png")),
    (2, os.path.join(OUT_DIR, "曼大与佐治亚理工校园平面对比_02_佐治亚理工双核放大与曼大飞地指标.png")),
    (3, os.path.join(OUT_DIR, "曼大与佐治亚理工校园平面对比_03_两校全建筑分类索引.png")),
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
        "partner": bool(x.get("partner")),
    }
    for x in ITEMS
], ensure_ascii=False)

PAIRS = [
    ("旗舰总图书馆", "M36", "G96"),
    ("工程/计算旗舰", "M08", "G01"),
    ("纳米/石墨烯",  "M69", "G31"),
    ("商学院旗舰",   "M12", "G28"),
    ("校级行政钟楼", "M29", "G54"),
    ("学生活动中心", "M48", "G71"),
    ("旗舰体育场馆", "M82", "G89"),
    ("橄榄球/大球场", "M84", "G88"),
    ("主力本科社区", "M62", "G76"),
]
pair_btns = "".join(
    f'<button class="chip" data-pm="{m}" data-pg="{g}">{lbl}</button>'
    for lbl, m, g in PAIRS
)

WEB_HTML = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>曼彻斯特大学 × 佐治亚理工学院（Georgia Tech）同比例校园平面地图对比</title>
<style>
:root {{
  --paper: #F6F3EC; --card: #FCFBF7; --ink: #1C2A35; --sub: #4B5D69; --muted: #6C7D87;
  --rule: #D3CCC0; --uom: #6B4E91; --gt: #9A741B;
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

#inspector {{ position: fixed; right: 20px; bottom: 20px; width: 390px; max-width: calc(100vw - 40px); background: var(--card); border: 1px solid #ACA597; border-left: 5px solid var(--ink); border-radius: 8px; box-shadow: 0 12px 32px rgba(20,30,40,.22); padding: 14px 16px; display: none; z-index: 50; }}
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
    <h1>两校校园平面地图同比例交互图集 · 曼彻斯特大学 × 佐治亚理工学院（Georgia Tech）</h1>
    <p>严格同比例尺 1:8,000 主图（曼大四片区 vs 佐治亚理工亚特兰大中城全景） · 1:4,000 双核精密放大 · 1:1 真实米制透明叠合对比 · 185 项建筑交互检索</p>
  </div>
  <div class="tabs">
    <button class="tab on" data-view="v-main">01 · 同比例 1:8,000 并排对照</button>
    <button class="tab" data-view="v-zoom">02 · 佐治亚理工 1:4,000 双核放大</button>
    <button class="tab" data-view="v-ov">03 · 1:1 真实米制叠合比尺</button>
  </div>
</header>

<div class="toolbar">
  <div class="chips" id="schChips">
    <button class="chip on" data-sch="ALL">全部两校 (185)</button>
    <button class="chip" data-sch="UOM"><i style="background:#6B4E91"></i>曼彻斯特大学 (84)</button>
    <button class="chip" data-sch="GT"><i style="background:#9A741B"></i>佐治亚理工 GT (101)</button>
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
        <!-- Strict physical width ratio: Manchester 2160 m vs GT 2240 m -> flex 216 : 224 -->
        <div class="panel-card" style="flex: 216 0 0;">
          <h3 style="border-bottom-color:var(--uom)"><span style="color:var(--uom);font-size:14.5px;font-weight:700">曼彻斯特大学（UoM）</span><span>主校区 2,160×2,160 m + 双飞地同比例 1:8,000</span></h3>
          <div class="svg-host">{ns_svg(SVG_M, "wm")}</div>
          <div class="encl-grid">
            <div class="encl-mini"><small>飞地 1 · 丁斯盖特 Rylands（896×768 m）</small>{ns_svg(SVG_R, "wr")}</div>
            <div class="encl-mini"><small>飞地 2 · 法洛菲尔德宿舍与体育（896×768 m）</small>{ns_svg(SVG_A, "wa")}</div>
          </div>
        </div>
        <div class="panel-card" style="flex: 224 0 0;">
          <h3 style="border-bottom-color:var(--gt)"><span style="color:var(--gt);font-size:14.5px;font-weight:700">佐治亚理工学院（Georgia Tech）</span><span>亚特兰大中城全景 2,240×2,160 m · 严格同比例 1:8,000</span></h3>
          <div class="svg-host">{ns_svg(SVG_GT_8000, "wg")}</div>
        </div>
      </div>
    </div>
  </section>

  <!-- VIEW 2: 1:4,000 GT TWIN-CORE ENLARGEMENTS -->
  <section id="v-zoom" class="view">
    <div class="stage-scroll">
      <div class="stage-inner" style="width:100%;">
        <div class="panel-card" style="flex:1">
          <h3 style="border-bottom-color:#1D7E76"><span style="color:#1D7E76;font-size:14.5px;font-weight:700">GT 中西核 · 工科制造、生物纳米与奥运体育（1:4,000）</span><span>1,100 × 800 m · 2.0× 精密放大</span></h3>
          <div class="svg-host">{ns_svg(SVG_GT_WEST, "ww")}</div>
        </div>
        <div class="panel-card" style="flex:1">
          <h3 style="border-bottom-color:#9A741B"><span style="color:#9A741B;font-size:14.5px;font-weight:700">GT 东核 · 历史山丘、博比多德球场与跨高速 Tech Square（1:4,000）</span><span>1,100 × 800 m · 2.0× 精密放大</span></h3>
          <div class="svg-host">{ns_svg(SVG_GT_EAST, "we")}</div>
        </div>
      </div>
    </div>
  </section>

  <!-- VIEW 3: 1:1 TRUE METER DRAG OVERLAY COMPARATOR -->
  <section id="v-ov" class="view">
    <div class="ov-wrap">
      <div class="ov-ctl">
        <h3 style="margin:0;font-size:15px">1:1 真实米制透明叠合比尺</h3>
        <p style="margin:0;color:var(--sub);line-height:1.55">右侧画布中每格为 <b>200 × 200 米</b>。底图固定为<b>曼大牛津路主校区</b>（紫色轮廓），上层为<b>佐治亚理工完整校园</b>（七色实测轮廓）。鼠标拖拽佐治亚理工，可直观比较“整座亚特兰大中城校园 + 跨高速 Tech Square”相对曼大 2 km 牛津路主轴的真实尺度与紧凑度！</p>
        <label>曼大底图透明度 <input id="opM" type="range" min="15" max="100" value="82"></label>
        <label>佐治亚理工叠层透明度 <input id="opG" type="range" min="20" max="100" value="82"></label>
        <button class="tab" id="ovReset">重置对准中心（Tech Green 对齐曼大主楼）</button>
        <div style="font-size:12px;color:var(--muted);border-top:1px solid var(--rule);padding-top:10px;line-height:1.6">
          <b>体量速览：</b><br>
          · 曼大市区四片区用地 <b>89.04 万㎡</b>，清单基底 22.52 万㎡（FAR 1.12）<br>
          · 佐治亚理工运营总用地 <b>180.84 万㎡</b>（2.03×），清单基底 45.62 万㎡（2.03×，FAR 0.88）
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
          <g id="ovGt" opacity="0.82" transform="translate(0,0)">{OV_GT}</g>
        </svg>
      </div>
    </div>
  </section>

  <!-- COMPLETE SEARCHABLE DATABASE -->
  <section class="tbl-sec">
    <div class="tbl-hd">
      <div><b style="font-size:16px">两校主要建筑完整数据库（曼大 84 项 + 佐治亚理工 101 项）</b> <span id="tblCnt" style="font-size:12.5px;color:var(--muted);margin-left:8px"></span></div>
      <input id="qBox" type="search" placeholder="搜索建筑中英文名、楼号、学院或具体用途...">
    </div>
    <div class="tbl-wrap">
      <table class="dir">
        <thead><tr><th>编号</th><th>高校</th><th>官方楼号</th><th>网格</th><th>功能分区</th><th>建筑名称</th><th>具体用途</th><th class="r">占地估算 (㎡)</th><th class="r">参考建面 / 口径</th></tr></thead>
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
    (x.num ? `<span style="background:#3B505E">楼号 #${{x.num}}</span>` : "") +
    (x.cell ? `<span style="background:#5A6B76">网格 ${{x.cell}}</span>` : "");
  document.getElementById("iUses").textContent = x.uses;
  document.getElementById("iNums").innerHTML =
    `<div><small style="color:#6C7D87">占地估算（${{x.fbasis}}）</small><br><b>约 ${{x.val.toLocaleString()}} ㎡</b></div>` +
    `<div><small style="color:#6C7D87">参考建面 / 层数</small><br><b>${{x.gfa ? '约 ' + x.gfa.toLocaleString() + ' ㎡' : '未公开'}}（约 ${{x.floors || '?'}} 层）</b></div>`;
  box.classList.add("show");
}}

document.querySelectorAll(".pair-bar .chip[data-pm]").forEach(b => b.addEventListener("click", () => {{
  selIds = new Set([b.dataset.pm, b.dataset.pg]);
  applyFilters();
  const xm = BY_ID[b.dataset.pm], xg = BY_ID[b.dataset.pg];
  const box = document.getElementById("inspector");
  box.style.borderLeftColor = "#1C2A35";
  document.getElementById("iName").textContent = `同类型地标配对：${{b.textContent}}`;
  document.getElementById("iTags").innerHTML = `<span style="background:#6B4E91">${{xm.id}} 曼大</span><span style="background:#9A741B">${{xg.id}} 佐治亚理工</span>`;
  document.getElementById("iUses").innerHTML = `<b>曼大：</b>${{xm.name}}（约 ${{xm.val.toLocaleString()}} ㎡）<br><b>佐治亚理工：</b>${{xg.name}}（${{xg.cn}}，约 ${{xg.val.toLocaleString()}} ㎡）`;
  document.getElementById("iNums").innerHTML = `<div><small>曼大占地</small><br><b>约 ${{xm.val.toLocaleString()}} ㎡</b></div><div><small>佐治亚理工占地</small><br><b>约 ${{xg.val.toLocaleString()}} ㎡</b></div>`;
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
const ovSvg = document.getElementById("ovSvg"), ovGt = document.getElementById("ovGt");
ovSvg.addEventListener("pointerdown", e => {{ drag = {{ sx: e.clientX, sy: e.clientY, ox: ovX, oy: ovY }}; ovSvg.setPointerCapture(e.pointerId); }});
ovSvg.addEventListener("pointermove", e => {{
  if (!drag) return;
  const r = ovSvg.getBoundingClientRect();
  const sc = 2800 / r.width;
  ovX = drag.ox + (e.clientX - drag.sx) * sc;
  ovY = drag.oy + (e.clientY - drag.sy) * sc;
  ovGt.setAttribute("transform", `translate(${{ovX.toFixed(1)}},${{ovY.toFixed(1)}})`);
}});
ovSvg.addEventListener("pointerup", () => drag = null);
document.getElementById("opM").addEventListener("input", e => document.getElementById("ovUom").setAttribute("opacity", e.target.value / 100));
document.getElementById("opG").addEventListener("input", e => ovGt.setAttribute("opacity", e.target.value / 100));
document.getElementById("ovReset").addEventListener("click", () => {{ ovX = 0; ovY = 0; ovGt.setAttribute("transform", "translate(0,0)"); }});

applyFilters();
</script>
</body>
</html>"""

web_out = os.path.join(OUT_DIR, "曼大与佐治亚理工校园平面地图对比_终版.html")
with open(web_out, "w", encoding="utf-8") as f:
    f.write(WEB_HTML)
print(f"Saved Interactive Web Atlas: {web_out} ({os.path.getsize(web_out):,} bytes)")
print("ALL GEORGIA TECH - MANCHESTER PLATES & WEB ATLAS GENERATED SUCCESSFULLY!")
