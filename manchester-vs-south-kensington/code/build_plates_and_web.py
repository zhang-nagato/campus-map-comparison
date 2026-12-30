#!/usr/bin/env python3
"""Build:
1. A2 Landscape 3-Page Strict-Scale Vector Atlas -> PDF + 3 x 4K PNGs (via Chrome headless + Ghostscript):
   - 曼大与南肯辛顿三校校园平面地图对比_终版.pdf
   - 曼大与南肯辛顿三校校园平面对比_01_同比例双板块主图.png (strict 1:8,000: UoM 2,160x2,160m vs South Kensington 2,240x2,160m!)
   - 曼大与南肯辛顿三校校园平面对比_02_南肯辛顿双核放大与指标汇总.png (strict 1:3,000 twin zooms + strict 1:8,000 UoM enclaves + tables!)
   - 曼大与南肯辛顿三校校园平面对比_03_四校全建筑与文博地标索引.png (128 university items + 15 separated museum/cultural landmarks)
2. Interactive Four-University + Albertopolis Museums Same-Scale Web Atlas:
   - 曼大与南肯辛顿三校校园平面地图对比_终版.html
"""
import json
import os
import re
import subprocess
from html import escape

BASE = "/Users/zhangqiyue/Desktop/room/sk_manchester_work"
SVG_DIR = os.path.join(BASE, "svgs")
OUT_DIR = "/Users/zhangqiyue/Desktop/room/output/曼大与南肯辛顿三校校园对比_终版"
os.makedirs(OUT_DIR, exist_ok=True)

REF_HTML_PATH = "/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与哥伦比亚大学_精修版/曼大与哥大校园平面地图对比_精修版.html"

DATA = json.load(open(os.path.join(BASE, "four_schools_data.json"), encoding="utf-8"))
META = DATA["school_meta"]
MACRO = DATA["macro"]
ITEMS = DATA["items"]
CULTURAL = DATA["cultural"]

SCHOOL_ORDER = ["UOM", "ICL", "RCM", "RCA"]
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

# Extract verbatim Manchester SVGs (M 2160x2160m, R Deansgate 896x768m, A Fallowfield 896x768m) & ovBase
ref_html = open(REF_HTML_PATH, encoding="utf-8").read()
def extract_ref_svg(code):
    m = re.search(rf'<svg[^>]*data-site="{code}"[^>]*>.*?</svg>', ref_html, re.S)
    assert m, f"Missing ref svg {code}"
    return re.sub(r'data-id="w[A-Z]-([A-Z]\d+)"', r'data-id="\1"', m.group(0))

SVG_M = extract_ref_svg("M")
SVG_R = extract_ref_svg("R")
SVG_A = extract_ref_svg("A")
OV_M = re.search(r'<g id="ovBase"[^>]*>(.*?)</g>', ref_html, re.S).group(1)

SVG_SK_8000 = open(os.path.join(SVG_DIR, "svg_sk_8000.svg"), encoding="utf-8").read()
SVG_SK_N3000 = open(os.path.join(SVG_DIR, "svg_sk_north_3000.svg"), encoding="utf-8").read()
SVG_SK_S3000 = open(os.path.join(SVG_DIR, "svg_sk_south_3000.svg"), encoding="utf-8").read()
OV_SK = open(os.path.join(SVG_DIR, "ov_SK_paths.txt"), encoding="utf-8").read()
OV_CUL = open(os.path.join(SVG_DIR, "ov_CUL_paths.txt"), encoding="utf-8").read()

def ns_svg(svg_str, tag):
    s = re.sub(r'id="(ht-[^"]+|clip[^"]*)"', rf'id="\1-{tag}"', svg_str)
    s = re.sub(r'url\(#(ht-[^)]+|clip[^)]*)\)', rf'url(#\1-{tag})', s)
    return s

# ------------------------------------------------------------------------------
# SCALE BARS & COMPASS SVGs (Strict Physical Millimeters for A2 Print!)
# ------------------------------------------------------------------------------
# 1:8,000 -> 100 m = 12.5 mm -> 0..400 m = 50.0 mm
SCALE_BAR_8000 = """<svg width="58mm" height="9mm" viewBox="0 0 58 9">
  <g font-family="Avenir Next, sans-serif" font-size="2.55" fill="#4B5D69" text-anchor="middle" font-weight="600">
    <text x="2.0" y="3.2">0</text><text x="14.5" y="3.2">100</text><text x="27.0" y="3.2">200</text>
    <text x="39.5" y="3.2">300</text><text x="51.5" y="3.2">400 m</text>
  </g>
  <rect x="2.0"  y="4.8" width="12.5" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="14.5" y="4.8" width="12.5" height="1.7" fill="#FAF8F2" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="27.0" y="4.8" width="12.5" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="39.5" y="4.8" width="12.5" height="1.7" fill="#FAF8F2" stroke="#1C2A35" stroke-width="0.22"/>
</svg>"""

# 1:3,000 -> 50 m = 16.67 mm -> 0..150 m = 50.0 mm
SCALE_BAR_3000 = """<svg width="58mm" height="9mm" viewBox="0 0 58 9">
  <g font-family="Avenir Next, sans-serif" font-size="2.55" fill="#4B5D69" text-anchor="middle" font-weight="600">
    <text x="2.0" y="3.2">0</text><text x="18.67" y="3.2">50</text><text x="35.33" y="3.2">100</text>
    <text x="51.5" y="3.2">150 m</text>
  </g>
  <rect x="2.0"   y="4.8" width="16.67" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="18.67" y="4.8" width="16.67" height="1.7" fill="#FAF8F2" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="35.33" y="4.8" width="16.67" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
</svg>"""

NORTH_SVG = """<svg width="8mm" height="11mm" viewBox="0 0 16 22">
  <text x="8" y="5" text-anchor="middle" font-family="Avenir Next, sans-serif" font-size="5" font-weight="700" fill="#1C2A35">N</text>
  <polygon points="8,7 12.2,20 8,17.2 3.8,20" fill="#1C2A35"/>
  <polygon points="8,8.2 11.4,19 8,16.6" fill="#FAF8F2"/>
</svg>"""

def page_header(no, title, scale_sub, scale_big, bar_svg):
    return f"""<header class="p-hd">
      <div class="p-hd-l">
        <div class="p-kicker">COMPARATIVE CAMPUS CARTOGRAPHY · SAME-SCALE FOUR-UNIVERSITY &amp; ALBERTOPOLIS CULTURAL ATLAS</div>
        <div class="p-title-row">
          <h1>{title}</h1>
          <span class="p-vrule"></span>
          <span class="p-schools">曼彻斯特大学 (UoM) &nbsp;/&nbsp; 南肯辛顿板块（帝国理工 ICL · 皇家音乐学院 RCM · 皇家艺术学院 RCA + 周边四大文博地标）</span>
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
    <span><b class="bdg" style="background:#6B4E91">UoM</b> 曼大</span>
    <span><b class="bdg" style="background:#003E74">ICL</b> 帝国理工</span>
    <span><b class="bdg" style="background:#8B1E3F">RCM</b> 皇家音乐学院</span>
    <span><b class="bdg" style="background:#C86D1F">RCA</b> 皇家艺术学院</span>
    <span class="mus-leg"><i class="mus-sw"></i><b>周边博物馆 / 文化地标（非校产）</b></span>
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

sk_land = round(sum(MACRO[k]["land_w"] for k in ("ICL", "RCM", "RCA")), 2)
sk_fp = sum(MACRO[k]["fp_list"] for k in ("ICL", "RCM", "RCA"))
sk_gfa = sum(MACRO[k]["gfa_tot"] for k in ("ICL", "RCM", "RCA"))
cul_fp = sum(c["val"] for c in CULTURAL)
big4_fp = sum(c["val"] for c in CULTURAL[:4])

# ==============================================================================
# PAGE 1: STRICT 1:8,000 SYMMETRICAL TWO-PANEL SIDE-BY-SIDE COMPARISON
# Left: UoM 2,160 x 2,160 m -> 270.0 x 270.0 mm
# Right: South Kensington 2,240 x 2,160 m -> 280.0 x 270.0 mm
# ==============================================================================
def build_p1_metrics_html():
    rows = []
    max_gfa = max(MACRO[k]["gfa_w"] for k in SCHOOL_ORDER)
    max_far = max(MACRO[k]["far"] for k in SCHOOL_ORDER)
    for sk in SCHOOL_ORDER:
        m = MACRO[sk]
        col = META[sk]["color"]
        w_gfa = max(3, m["gfa_w"] / max_gfa * 100)
        w_far = max(8, m["far"] / max_far * 100)
        rows.append(f"""<tr>
          <td><span class="sdot" style="background:{col}"></span><b>{META[sk]['short']}</b></td>
          <td class="r">{m['n_own']}</td>
          <td class="r">{m['land_w']:.2f}</td>
          <td class="r">{m['fp_w']:.2f}</td>
          <td><div class="bar-tr"><div class="bar-fi" style="width:{w_gfa:.1f}%;background:{col}"></div><span>{m['gfa_w']:.1f} 万㎡</span></div></td>
          <td class="r">{m['cov']:.1f}%</td>
          <td><div class="bar-tr"><div class="bar-fi" style="width:{w_far:.1f}%;background:{col};opacity:.8"></div><span>{m['far']:.2f}</span></div></td>
          <td class="r">{m['floors']:.1f}层</td>
        </tr>""")
    rows.append(f"""<tr class="subrow">
      <td><span class="sdot" style="background:#3B5263"></span><b>南肯三校合计</b></td>
      <td class="r"><b>44</b></td><td class="r"><b>{sk_land:.2f}</b></td><td class="r"><b>{sk_fp/1e4:.2f}</b></td>
      <td><div class="bar-tr"><div class="bar-fi" style="width:{sk_gfa/1e4/max_gfa*100:.1f}%;background:#3B5263"></div><span><b>{sk_gfa/1e4:.1f} 万㎡</b></span></div></td>
      <td class="r"><b>{sk_fp/(sk_land*1e4)*100:.1f}%</b></td>
      <td><div class="bar-tr"><div class="bar-fi" style="width:{sk_gfa/(sk_land*1e4)/max_far*100:.1f}%;background:#3B5263;opacity:.75"></div><span><b>{sk_gfa/(sk_land*1e4):.2f}</b></span></div></td>
      <td class="r"><b>{sk_gfa/sk_fp:.1f}层</b></td>
    </tr>""")
    rows.append(f"""<tr class="culrow">
      <td><i class="mus-sw-sm"></i><b>四大文博（非校产）</b></td>
      <td class="r">4</td><td class="r">—</td><td class="r"><b>{big4_fp/1e4:.2f}</b></td>
      <td colspan="4" style="font-size:2.35mm;color:#5D4E3A">V&amp;A 3.01 + NHM 2.86 + 科学馆 1.20 + 阿尔伯特厅 0.58 万㎡（<b>超三校总占地 16.6%</b>）</td>
    </tr>""")
    return f"""<table class="p1-tbl">
      <thead><tr><th>高校 / 板块（非校产单列）</th><th class="r">项数</th><th class="r">用地(万㎡)</th><th class="r">占地(万㎡)</th><th>总建面 GFA 对比</th><th class="r">覆盖率</th><th>容积率 FAR 对比</th><th class="r">等效层</th></tr></thead>
      <tbody>{"".join(rows)}</tbody>
    </table>"""

PAGE1 = f"""<section class="page">
  {page_header(1, "四校校园平面与功能分区同比例对照", "A2 横向原尺寸严格同比例", "1 : 8 000", SCALE_BAR_8000)}
  {LEGEND_BAR}
  <div class="p1-maps">
    <div class="p1-col">
      <div class="m-hd" style="border-bottom-color:#6B4E91">
        <div><b style="color:#6B4E91">曼大 · 曼彻斯特大学</b> <small>The University of Manchester (Oxford Rd Corridor)</small></div>
        <span>2,160 × 2,160 m · 严格 1:8,000（沿用终版实测；远郊双飞地见 02 页）</span>
      </div>
      {grid_frame("ABCDEF", "123456", 270.0, 270.0, ns_svg(SVG_M, "p1"))}
    </div>
    <div class="p1-col">
      <div class="m-hd" style="border-bottom-color:#003E74">
        <div><b style="color:#003E74">板块 · 南肯辛顿三校与阿尔伯特城文博群</b> <small>Imperial (SK) · RCM · RCA + Museums</small></div>
        <span>2,240 × 2,160 m · 严格 1:8,000（砂岩斜线为非校产公共博物馆与文化地标）</span>
      </div>
      {grid_frame("ABCDEFG", "123456", 280.0, 270.0, ns_svg(SVG_SK_8000, "p1"))}
    </div>
  </div>
  <div class="p1-bot">
    <div class="p1-cards">
      <div class="p-card" style="border-top-color:#6B4E91">
        <h3>曼大：沿牛津路贯通 2 公里的全科都市单轴</h3>
        <p>市区四片区净用地 <b>89.0 万㎡</b>（南肯三校净地总和的 <b>7.3 倍</b>），总建筑基底 <b>24.7 万㎡</b>、总建面 <b>101.4 万㎡</b>。覆盖率 27.8%、FAR 1.12、等效 4.1 层，七大功能均衡完备（教研 56.7%、生活 14.4%、体育 6.1%），自拥曼大博物馆与惠特沃斯美术馆。</p>
        <div class="p-kpis"><span><b>89.0 万㎡</b> 用地</span><span><b>24.7 万㎡</b> 占地</span><span><b>FAR 1.12</b> · 4.1层</span></div>
      </div>
      <div class="p-card" style="border-top-color:#003E74">
        <h3>南肯辛顿三校：高度垂直的“理工+音乐+艺术”聚落</h3>
        <p><b>帝国理工</b>（34 项，5.80 万㎡，教研医占 68.1%，以空中连廊+王子花园宿舍/Ethos 体育中心集约布局）三面包围 <b>RCM</b>（6 项，0.33 万㎡，演艺文博占 51.5%，向地下深挖 More Music 并拓杰伊巷别馆）；西侧 <b>RCA 肯辛顿</b>（4 项，0.42 万㎡）以 8 层达尔文大楼垂直叠加工坊。</p>
        <div class="p-kpis"><span><b>12.2 万㎡</b> 三校净地</span><span><b>6.55 万㎡</b> 三校占地</span><span><b>FAR 2.70</b> · 5.0层</span></div>
      </div>
      <div class="p-card" style="border-top-color:#6E5D46">
        <h3>阿尔伯特城奇观：非校产文博巨舰环抱三校</h3>
        <p>1851 年世博遗泽造就全球罕见的“以博托校”矩阵：<b>V&amp;A（3.01 万㎡）</b>、<b>自然历史博物馆（2.86 万㎡）</b>、<b>科学博物馆（1.20 万㎡）</b>与<b>皇家阿尔伯特音乐厅（0.58 万㎡）</b>四馆基底合计 <b>7.64 万㎡</b>，体量反超三校之和，连同皇家地理学会与法德波文化院所（总计 8.93 万㎡）构成世界级公共文化基底。</p>
        <div class="p-kpis"><span><b>7.64 万㎡</b> 四大文博</span><span><b>8.93 万㎡</b> 15处地标</span><span><b>非校产单列</b></span></div>
      </div>
    </div>
    <div class="p1-metrics">
      {build_p1_metrics_html()}
    </div>
  </div>
  <footer class="p-ft">
    <div><b>同比例与区分说明</b> 左右两幅全景严守正北朝上与 <b>1 : 8 000</b> 物理比例尺（100 m = 12.5 mm，纵跨均 2,160 m）；高校校有建筑以七大功能色块着色并配彩色虚线校界，周边 15 处非校产博物馆与文化地标统一以<b>暖砂岩斜线纹理 + 青铜双边框 + 菱形标牌</b>彻底区分。</div>
    <div><b>资料来源</b> 曼大前次终版实测（2026.10 校图）· Imperial 官方 SouthKensingtonCampus.pdf · RCM / RCA 官方指南 · HESA Estates · © OpenStreetMap contributors　｜　2026.12.30</div>
  </footer>
</section>"""

# ==============================================================================
# PAGE 2: STRICT 1:3,000 TWIN DETAIL ZOOMS (2.67x) + UOM ENCLAVES (1:8,000) + SUMMARY TABLES
# ==============================================================================
cat_rows_p2 = []
for c in CAT_ORDER:
    col = CAT_META[c][0]
    sk_c = sum(MACRO[k]["cats"][c]["fp"] for k in ("ICL", "RCM", "RCA"))
    tds = []
    for sk in SCHOOL_ORDER:
        d = MACRO[sk]["cats"][c]
        tds.append(f'<td class="r">{d["fp"]:,} <small>({d["pct"]:.0f}%)</small></td>')
    tds.append(f'<td class="r"><b>{sk_c:,}</b> <small>({sk_c/sk_fp*100:.0f}%)</small></td>')
    cat_rows_p2.append(f'<tr><td><i style="background:{col}"></i><b>{CAT_META[c][2]}</b></td>{"".join(tds)}</tr>')
tot_tds_p2 = "".join(f'<td class="r"><b>{MACRO[sk]["fp_list"]:,}</b></td>' for sk in SCHOOL_ORDER) + f'<td class="r"><b>{sk_fp:,}</b></td>'
cat_rows_p2.append(f'<tr class="tot"><td><b>校有主体合计</b></td>{tot_tds_p2}</tr>')

paradigms = {
    "UOM": "都市单轴全科廊道",
    "ICL": "立体连廊理工巨构",
    "RCM": "深挖中庭音乐城堡",
    "RCA": "高层立体艺术工坊",
}
macro_rows_p2 = []
for sk in SCHOOL_ORDER:
    m = MACRO[sk]
    macro_rows_p2.append(f"""<tr>
      <td><span class="sdot" style="background:{META[sk]['color']}"></span><b>{META[sk]['short']}</b></td>
      <td class="r">{m['land_w']:.2f}</td>
      <td class="r">{m['fp_w']:.2f}</td>
      <td class="r">{m['gfa_w']:.1f}</td>
      <td class="r">{m['cov']:.1f}%</td>
      <td class="r"><b>{m['far']:.2f}</b></td>
      <td class="r">{m['floors']:.1f}层</td>
      <td>{paradigms[sk]}</td>
    </tr>""")
macro_rows_p2.append(f"""<tr class="tot">
  <td><span class="sdot" style="background:#3B5263"></span><b>南肯三校合计</b></td>
  <td class="r"><b>{sk_land:.2f}</b></td><td class="r"><b>{sk_fp/1e4:.2f}</b></td><td class="r"><b>{sk_gfa/1e4:.1f}</b></td>
  <td class="r"><b>{sk_fp/(sk_land*1e4)*100:.1f}%</b></td><td class="r"><b>{sk_gfa/(sk_land*1e4):.2f}</b></td><td class="r"><b>{sk_gfa/sk_fp:.1f}层</b></td>
  <td>阿尔伯特城学术核</td>
</tr>""")
macro_rows_p2.append(f"""<tr class="culrow">
  <td><i class="mus-sw-sm"></i><b>周边文博(15处)</b></td>
  <td class="r">—</td><td class="r"><b>{cul_fp/1e4:.2f}</b></td><td class="r">—</td>
  <td class="r">—</td><td class="r">—</td><td class="r">—</td>
  <td>非校产公共文博群</td>
</tr>""")

PAGE2 = f"""<section class="page">
  {page_header(2, "南肯辛顿双核 2.67× 精密放大、曼大飞地与四校数据总表", "上方详图严格放大比例", "1 : 3 000", SCALE_BAR_3000)}
  {LEGEND_BAR}
  <div class="p2-top">
    <div class="p2-det">
      <div class="m-hd" style="border-bottom-color:#003E74">
        <div><b style="color:#003E74">北核详图 · 南肯辛顿三校学术核心（2.67× 放大）</b> <small>帝国理工主校区/王子花园 · 皇家音乐学院 · 皇家艺术学院 · 阿尔伯特音乐厅</small></div>
        <span>825 × 600 m · 严格 1 : 3 000</span>
      </div>
      {grid_frame("ABCDE", "1234", 275.0, 200.0, ns_svg(SVG_SK_N3000, "p2"))}
    </div>
    <div class="p2-det">
      <div class="m-hd" style="border-bottom-color:#6E5D46">
        <div><b style="color:#6E5D46">南核详图 · 展览路世界级文博群与帝国理工南缘（2.67× 放大）</b> <small>V&amp;A · 自然历史博物馆(NHM) · 科学博物馆 · 帝国理工南排实验楼</small></div>
        <span>825 × 600 m · 严格 1 : 3 000</span>
      </div>
      {grid_frame("ABCDE", "1234", 275.0, 200.0, ns_svg(SVG_SK_S3000, "p2"))}
    </div>
  </div>
  <div class="p2-bot">
    <div class="p2-insets">
      <div class="sub-hd" style="border-bottom-color:#6B4E91"><b style="color:#6B4E91">曼大两处远郊飞地 · 严格同主图 1 : 8,000</b><span>100 m = 12.5 mm 无缩放</span></div>
      <div class="ins-pair">
        <div class="ins-box">
          <div class="ins-t">丁斯盖特 · 约翰·赖兰兹馆 (M83)</div>
          <div class="ins-svg">{ns_svg(SVG_R, "p2")}</div>
          <div class="ins-cap">896×768 m · 距主馆 2.0 km · 特藏馆约 1,150 ㎡</div>
        </div>
        <div class="ins-box">
          <div class="ins-t">法洛菲尔德 · 阿米蒂奇体育/宿舍 (M84)</div>
          <div class="ins-svg">{ns_svg(SVG_A, "p2")}</div>
          <div class="ins-cap">896×768 m · 距主馆 2.8 km · 28.9 万㎡ 宿舍球场</div>
        </div>
      </div>
    </div>
    <div class="p2-tblbox">
      <div class="sub-hd"><b>四校七大功能分区建筑占地与占比对照</b><span>单位：㎡（校有主体 · WGS84 零重叠实测）</span></div>
      <table class="mini-tbl">
        <thead><tr><th>功能分区</th><th class="r">曼大 UoM</th><th class="r">帝国理工</th><th class="r">RCM</th><th class="r">RCA</th><th class="r">南肯三校合计</th></tr></thead>
        <tbody>{"".join(cat_rows_p2)}</tbody>
      </table>
      <div class="t-foot">注：帝国理工体育依托室内 Ethos（2.7%），RCM/RCA 无自有体育楼与南肯宿舍（主要依赖哈默史密斯宿舍、独立慈善公寓 Queen Alexandra's House 与海德公园）。</div>
    </div>
    <div class="p2-tblbox">
      <div class="sub-hd"><b>四校与周边文博群宏观密度总览</b><span>单位：万㎡（HESA GIA 交叉核验）</span></div>
      <table class="mini-tbl">
        <thead><tr><th>机构 / 板块</th><th class="r">用地</th><th class="r">占地</th><th class="r">GFA</th><th class="r">覆盖率</th><th class="r">FAR</th><th class="r">层数</th><th>空间形态范式</th></tr></thead>
        <tbody>{"".join(macro_rows_p2)}</tbody>
      </table>
      <div class="t-foot">官方 HESA GIA 核验：曼大 &gt;88.7 万㎡；帝国理工全校 58.21 万㎡（南肯约占 51%，其余在白城/医院）；RCM 全校 1.82 万㎡；RCA 全校 5.11 万㎡（肯辛顿占约 38%，巴特西 2.6 万㎡）。</div>
    </div>
  </div>
  <footer class="p-ft">
    <div><b>详图阅读指引</b> 上排两幅详图严守 <b>1 : 3 000</b>（主图 2.67 倍），左图逐一标出帝国理工 33 处核心建筑、RCM 全 6 栋及 RCA 全 4 栋单体编号；右图完整呈现 V&amp;A 中庭、NHM 达尔文中心、科学博物馆与帝国理工南排实验楼的背靠背衔接；下排左侧曼大双飞地严守 <b>1 : 8 000</b>。</div>
    <div>第 02 / 03 页 · 四校全量 128 项建筑与 15 处周边文博地标网格索引见第 03 页　｜　2026.12.30</div>
  </footer>
</section>"""

# ==============================================================================
# PAGE 3: FULL 128-BUILDING FOUR-UNIVERSITY DIRECTORY + 15 SEPARATED CULTURAL LANDMARKS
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

def build_cul_index_rows():
    out = []
    for c in CULTURAL:
        fp = f"约{c['val']:,}" if c["val"] else "纪念碑"
        out.append(
            f'<div class="cul-card">'
            f'<div class="ix-row cul-ix"><i class="ix-sw-mus"></i><span class="ix-id" style="color:#6E5D46">{c["id"]}</span>'
            f'<span class="ix-nm"><b>{escape(c["name_cn"])}</b> <small style="color:#7A6A53">[{escape(c["kind"])}]</small></span>'
            f'<span class="ix-fp" style="color:#5D4E3A">{fp}</span><span class="ix-cl" style="color:#6E5D46">{escape(c.get("cell","—"))}</span></div>'
            f'<div class="cul-sub">{escape(c["ref_note"])}</div>'
            f'</div>'
        )
    return out

def chunk_cols(rows, ncols):
    per = (len(rows) + ncols - 1) // ncols
    return "".join(f'<div class="ix-col">{"".join(rows[i*per:(i+1)*per])}</div>' for i in range(ncols))

uom_ix = build_index_rows([x for x in ITEMS if x["school"] == "UOM"], show_cn=False)
icl_ix = build_index_rows([x for x in ITEMS if x["school"] == "ICL"], show_cn=True)
rcm_ix = build_index_rows([x for x in ITEMS if x["school"] == "RCM"], show_cn=True)
rca_ix = build_index_rows([x for x in ITEMS if x["school"] == "RCA"], show_cn=True)
cul_ix = build_cul_index_rows()

PAGE3 = f"""<section class="page">
  {page_header(3, "四校全量 128 项建筑与 15 处周边文博地标分类网格索引", "四校建筑 + 周边非校产文博", "128 + 15 项", SCALE_BAR_8000)}
  {LEGEND_BAR}
  <div class="p3-grid">
    <div class="p3-sec">
      <div class="ix-hd" style="border-bottom-color:#6B4E91"><b style="color:#6B4E91">曼大 · 曼彻斯特大学（M01–M84，共 84 项 · 约 225,180 ㎡）</b><span>沿用终版实测 · 单位 ㎡</span></div>
      <div class="ix-cols-3">{chunk_cols(uom_ix, 3)}</div>
    </div>
    <div class="p3-sec">
      <div class="ix-hd" style="border-bottom-color:#003E74"><b style="color:#003E74">南肯辛顿板块 · 帝国理工学院（I01–I34，共 34 项 · 约 58,030 ㎡）</b><span>单位 ㎡ · 1:8,000 网格</span></div>
      <div class="ix-cols-2">{chunk_cols(icl_ix, 2)}</div>
      <div class="p3-subpair">
        <div>
          <div class="ix-hd" style="border-bottom-color:#8B1E3F;margin-top:4mm"><b style="color:#8B1E3F">皇家音乐学院 RCM（R01–R06 · 约 3,260 ㎡）</b><span>6 项</span></div>
          <div class="ix-col">{"".join(rcm_ix)}</div>
        </div>
        <div>
          <div class="ix-hd" style="border-bottom-color:#C86D1F;margin-top:4mm"><b style="color:#C86D1F">皇家艺术学院 RCA 肯辛顿（A01–A04 · 约 4,240 ㎡）</b><span>4 项</span></div>
          <div class="ix-col">{"".join(rca_ix)}</div>
        </div>
      </div>
      <div class="p3-compare">
        <div class="ix-hd" style="border-bottom-color:#1C2A35;margin-top:4.5mm"><b>四校校园空间形态与功能分区核心差异精要</b><span>规划结构对比</span></div>
        <div class="cmp-grid">
          <div class="cmp-item"><b style="color:#6B4E91">1. 用地体量与垂直密度</b><span>曼大市区净地 89.04 万㎡（南肯三校总和 12.22 万㎡的 7.3 倍），呈低密平展单轴（覆盖 27.8%、FAR 1.12）；南肯三校以 53.6%–74.1% 高覆盖与 4.3–5.1 层垂直叠合（FAR 2.65–3.33）实现极限集约。</span></div>
          <div class="cmp-item"><b style="color:#003E74">2. 学科与功能配比分化</b><span>曼大七大功能均衡完备（教研 56.7%）；帝国理工理工医占比高达 68.1%（含 14 层 EEE 科研塔与空中连廊）；RCM（51.5%）与 RCA（43.2%）则由音乐厅、歌剧院、画廊与展馆主导校园核心。</span></div>
          <div class="cmp-item"><b style="color:#8B1E3F">3. 居住与体育配置策略</b><span>曼大将大片本科宿舍与室外球场外置法洛菲尔德飞地（体育 6.1%）；帝国理工跨展览路于王子花园集中布置宿舍与室内 Ethos 体育馆（2.7%）；RCM/RCA 在南肯无自有体育楼与宿舍，依托远郊宿舍、独立慈善公寓与海德公园。</span></div>
          <div class="cmp-item"><b style="color:#6E5D46">4. “大学内嵌文博” vs “以博托校”</b><span>曼大自拥曼大博物馆与惠特沃斯美术馆；南肯辛顿则形成 1851 阿尔伯特城奇观——V&amp;A、NHM、科学馆与阿尔伯特厅四大非校产公共建筑占地 7.64 万㎡，反超毗邻三校总占地（6.55 万㎡），三校无缝共享世界级公共文化基础设施。</span></div>
        </div>
      </div>
    </div>
    <div class="p3-sec cul-sec">
      <div class="ix-hd" style="border-bottom-color:#6E5D46"><b style="color:#6E5D46">周边公共博物馆与文化地标（C01–C15 · 非校产）</b><span>约 89,310 ㎡ · 单独列示</span></div>
      <div class="cul-note">以下 15 处公共博物馆、音乐厅与国际文化机构均为<b>独立于高校之外的公共/社会建筑</b>，不计入四校校有统计；在地图上以暖砂岩斜线纹理与菱形标牌明确区隔。</div>
      <div class="ix-col">{"".join(cul_ix)}</div>
      <div class="cul-stat">
        <div><span>四大旗舰文博基底（V&amp;A + NHM + 科学馆 + 阿尔伯特厅）</span><b>约 76,380 ㎡</b></div>
        <div><span>15 处周边文博地标基底总计</span><b>约 89,310 ㎡</b></div>
        <div><span>对比：南肯辛顿三校校有建筑基底总计</span><b>约 65,530 ㎡</b></div>
      </div>
    </div>
  </div>
  <footer class="p-ft">
    <div><b>索引与口径说明</b> 左侧及中栏列出四校全部 128 项校有建筑，右栏单独列出 15 处周边非校产博物馆与文化地标；所有占地面积均为 WGS84 零重叠开放图/校图估算值（取整至 10 ㎡）；完整中英文名称、具体用途、估算层数与官方 HESA GIA 核验详见配套 Excel 与 Markdown 报告。</div>
    <div>第 03 / 03 页 · 曼彻斯特大学与南肯辛顿三校校园空间布局终版图集　｜　2026.12.30</div>
  </footer>
</section>"""

A2_HTML = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>曼彻斯特大学与南肯辛顿三校（帝国理工 · RCM · RCA）校园平面地图对比 · A2 终版图册</title>
<style>
@page {{ size: 594mm 420mm; margin: 0; }}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; padding: 0; background: #F6F3EC; color: #1C2A35; font-family: "PingFang SC", "Hiragino Sans GB", "Avenir Next", -apple-system, sans-serif; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
.page {{ width: 594mm; height: 420mm; padding: 9.5mm 13mm 8.5mm; background: #F6F3EC; display: flex; flex-direction: column; page-break-after: always; overflow: hidden; }}
.page:last-child {{ page-break-after: auto; }}

.p-hd {{ display: flex; justify-content: space-between; align-items: flex-end; border-bottom: 0.6mm solid #1C2A35; padding-bottom: 2.0mm; }}
.p-kicker {{ font-family: "Avenir Next", sans-serif; font-size: 2.55mm; letter-spacing: 0.13em; font-weight: 700; color: #5A6B76; margin-bottom: 0.7mm; }}
.p-title-row {{ display: flex; align-items: baseline; gap: 3.2mm; }}
.p-title-row h1 {{ margin: 0; font-size: 7.2mm; font-weight: 700; letter-spacing: -0.01em; line-height: 1.08; }}
.p-vrule {{ width: 0.35mm; height: 6.0mm; background: #B8B1A3; display: inline-block; align-self: center; }}
.p-schools {{ font-size: 3.75mm; color: #4A5C68; font-weight: 500; }}
.p-hd-r {{ display: flex; align-items: center; gap: 3.8mm; }}
.p-scale-lbl {{ text-align: right; line-height: 1.1; }}
.p-scale-lbl span {{ display: block; font-size: 2.3mm; color: #6C7D87; }}
.p-scale-lbl b {{ font-family: "Avenir Next", sans-serif; font-size: 5.1mm; font-weight: 700; }}
.p-num {{ font-family: "Avenir Next", sans-serif; display: flex; align-items: baseline; gap: 0.6mm; }}
.p-num b {{ font-size: 7.0mm; font-weight: 700; color: #1C2A35; }}
.p-num span {{ font-size: 3.1mm; color: #7C8B94; }}

.p-legend {{ display: flex; justify-content: space-between; align-items: center; padding: 1.8mm 0; border-bottom: 0.25mm solid #CFC8BA; font-size: 2.6mm; color: #364A57; }}
.p-leg-l, .p-leg-r {{ display: flex; align-items: center; gap: 3.5mm; flex-wrap: nowrap; }}
.p-leg-l span, .p-leg-r span {{ display: inline-flex; align-items: center; gap: 1.0mm; white-space: nowrap; }}
.p-leg-l i {{ width: 2.9mm; height: 2.9mm; border-radius: 0.45mm; display: inline-block; }}
.bdg {{ display: inline-block; padding: 0.2mm 1.3mm; border-radius: 0.6mm; color: #FFF; font-family: "Avenir Next", sans-serif; font-size: 2.1mm; font-weight: 700; }}
.mus-leg {{ padding: 0.35mm 1.8mm; border: 0.25mm dashed #6E5D46; border-radius: 0.7mm; background: #F4EFE2; color: #4A3B28; }}
.mus-sw {{ width: 3.6mm; height: 2.9mm; border-radius: 0.4mm; display: inline-block; border: 0.28mm solid #6E5D46; background: repeating-linear-gradient(45deg, #DDD4C1, #DDD4C1 0.8mm, #9E8F78 0.8mm, #9E8F78 1.25mm); }}
.mus-sw-sm {{ width: 2.6mm; height: 2.3mm; border-radius: 0.35mm; display: inline-block; margin-right: 1.2mm; vertical-align: -0.25mm; border: 0.22mm solid #6E5D46; background: repeating-linear-gradient(45deg, #DDD4C1, #DDD4C1 0.6mm, #9E8F78 0.6mm, #9E8F78 1.0mm); }}

.m-hd {{ display: flex; justify-content: space-between; align-items: baseline; border-bottom: 0.55mm solid #1C2A35; padding-bottom: 0.9mm; margin-bottom: 0.9mm; }}
.m-hd b {{ font-size: 3.7mm; font-weight: 700; }}
.m-hd small {{ font-family: "Avenir Next", sans-serif; font-size: 2.5mm; color: #647682; margin-left: 1.1mm; }}
.m-hd span {{ font-size: 2.4mm; color: #5D6F7A; font-weight: 500; }}

.g-wrap {{ display: flex; flex-direction: column; }}
.g-top, .g-bot {{ display: flex; justify-content: space-around; font-family: "Avenir Next", sans-serif; font-size: 2.05mm; font-weight: 600; color: #6E7E88; line-height: 2.6mm; }}
.g-mid {{ display: flex; align-items: stretch; }}
.g-side {{ width: 2.3mm; display: flex; flex-direction: column; justify-content: space-around; align-items: center; font-family: "Avenir Next", sans-serif; font-size: 2.05mm; font-weight: 600; color: #6E7E88; }}
.g-box {{ overflow: hidden; border: 0.28mm solid #9E978B; background: #F4F1EA; flex: none; }}
.g-box svg {{ width: 100%; height: 100%; display: block; }}

/* PAGE 1 LAYOUT */
.p1-maps {{ display: flex; justify-content: space-between; align-items: flex-start; margin-top: 2.0mm; }}
.p1-col {{ display: flex; flex-direction: column; }}
.p1-bot {{ display: grid; grid-template-columns: 1.38fr 1fr; gap: 5.0mm; margin-top: 3.2mm; flex: 1; align-items: center; }}
.p1-cards {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 3.4mm; height: 59mm; }}
.p-card {{ background: #FCFBF7; border: 0.25mm solid #D6CFC2; border-top: 0.85mm solid #1C2A35; border-radius: 1.0mm; padding: 3.0mm 3.2mm 2.5mm; display: flex; flex-direction: column; justify-content: space-between; }}
.p-card h3 {{ margin: 0 0 1.4mm; font-size: 3.25mm; font-weight: 700; color: #1C2A35; line-height: 1.26; }}
.p-card p {{ margin: 0; font-size: 2.62mm; line-height: 1.50; color: #364955; flex: 1; }}
.p-kpis {{ display: flex; justify-content: space-between; gap: 1.6mm; margin-top: 2.0mm; padding-top: 1.6mm; border-top: 0.2mm solid #E1DACD; font-size: 2.32mm; color: #546672; }}
.p-kpis b {{ color: #1C2A35; font-size: 2.48mm; }}
.p1-metrics {{ background: #FCFBF7; border: 0.25mm solid #D6CFC2; border-radius: 1.0mm; padding: 2.6mm 3.0mm; height: 59mm; display: flex; align-items: center; }}

.p1-tbl {{ width: 100%; border-collapse: collapse; font-size: 2.52mm; }}
.p1-tbl th {{ background: #EFECE3; border-top: 0.35mm solid #1C2A35; border-bottom: 0.25mm solid #BDB6A8; padding: 1.65mm 1.4mm; text-align: left; font-weight: 700; color: #263845; white-space: nowrap; }}
.p1-tbl td {{ border-bottom: 0.16mm solid #E5DFD3; padding: 1.85mm 1.4mm; color: #2C3F4C; white-space: nowrap; }}
.p1-tbl tr.subrow td {{ background: #F0EDE5; border-top: 0.22mm solid #BDB6A8; }}
.p1-tbl tr.culrow td {{ background: #F6F1E5; border-top: 0.22mm dashed #9E8F78; }}
.p1-tbl .r {{ text-align: right; font-variant-numeric: tabular-nums; }}
.sdot {{ width: 2.2mm; height: 2.2mm; border-radius: 50%; display: inline-block; margin-right: 1.2mm; vertical-align: -0.25mm; }}
.bar-tr {{ display: flex; align-items: center; gap: 1.4mm; min-width: 24mm; }}
.bar-fi {{ height: 2.4mm; border-radius: 0.4mm; flex: none; max-width: 16mm; }}
.bar-tr span {{ font-size: 2.35mm; color: #364A57; font-weight: 600; }}

/* PAGE 2 LAYOUT */
.p2-top {{ display: flex; justify-content: space-between; align-items: flex-start; margin-top: 2.2mm; }}
.p2-det {{ display: flex; flex-direction: column; }}
.p2-bot {{ display: grid; grid-template-columns: 236mm minmax(0, 1.06fr) minmax(0, 1.00fr); gap: 4.5mm; margin-top: 3.6mm; flex: 1; align-items: start; }}
.sub-hd {{ display: flex; justify-content: space-between; align-items: baseline; border-bottom: 0.45mm solid #1C2A35; padding-bottom: 1.0mm; margin-bottom: 1.8mm; }}
.sub-hd b {{ font-size: 3.35mm; }}
.sub-hd span {{ font-size: 2.35mm; color: #647682; }}
.ins-pair {{ display: grid; grid-template-columns: 116mm 116mm; gap: 4.0mm; }}
.ins-box {{ background: #FCFBF7; border: 0.22mm solid #D6CFC2; border-radius: 0.8mm; padding: 1.8mm; display: flex; flex-direction: column; align-items: center; }}
.ins-t {{ font-size: 2.5mm; font-weight: 700; color: #1C2A35; margin-bottom: 1.1mm; align-self: flex-start; }}
.ins-svg {{ width: 112.0mm; height: 96.0mm; border: 0.2mm solid #B5AEA1; overflow: hidden; background: #F4F1EA; flex: none; }}
.ins-svg svg {{ width: 100%; height: 100%; display: block; }}
.ins-cap {{ font-size: 2.2mm; color: #5B6D78; margin-top: 1.1mm; align-self: flex-start; }}

.mini-tbl {{ width: 100%; border-collapse: collapse; font-size: 2.45mm; }}
.mini-tbl th {{ background: #ECE8DE; border-top: 0.35mm solid #1C2A35; border-bottom: 0.25mm solid #B8B1A3; padding: 1.8mm 1.2mm; text-align: left; font-weight: 700; color: #263845; white-space: nowrap; }}
.mini-tbl td {{ border-bottom: 0.16mm solid #E3DDD0; padding: 2.0mm 1.2mm; color: #324653; white-space: nowrap; }}
.mini-tbl tr.tot td {{ background: #F2EFE7; border-top: 0.25mm solid #B8B1A3; border-bottom: 0.35mm solid #8E999E; color: #1C2A35; }}
.mini-tbl tr.culrow td {{ background: #F6F1E5; border-top: 0.22mm dashed #9E8F78; color: #4A3B28; }}
.mini-tbl .r {{ text-align: right; font-variant-numeric: tabular-nums; }}
.mini-tbl small {{ color: #6F808A; font-size: 2.05mm; }}
.mini-tbl i:not(.mus-sw-sm) {{ width: 2.2mm; height: 2.2mm; border-radius: 0.4mm; display: inline-block; vertical-align: -0.25mm; margin-right: 1.0mm; }}
.t-foot {{ font-size: 2.35mm; color: #5D6F7A; margin-top: 2.2mm; line-height: 1.48; }}

/* PAGE 3 LAYOUT */
.p3-grid {{ display: grid; grid-template-columns: minmax(0, 1.38fr) minmax(0, 1.14fr) minmax(0, 0.88fr); gap: 5.0mm; margin-top: 3.5mm; flex: 1; overflow: hidden; }}
.p3-sec {{ display: flex; flex-direction: column; min-width: 0; overflow: hidden; }}
.cul-sec {{ background: #FAF6EC; border: 0.3mm dashed #8C7C65; border-radius: 1.2mm; padding: 3.2mm 3.6mm; }}
.cul-note {{ font-size: 2.42mm; color: #5C4D38; line-height: 1.46; margin-bottom: 2.2mm; padding-bottom: 1.8mm; border-bottom: 0.2mm solid #DFD5C2; }}
.cul-card {{ border-bottom: 0.16mm solid #E3DAC8; padding: 1.4mm 0 1.6mm; }}
.cul-sub {{ font-size: 2.18mm; color: #6E5F4B; padding-left: 10.2mm; line-height: 1.35; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.cul-stat {{ margin-top: auto; padding-top: 2.6mm; border-top: 0.3mm solid #B5A68E; display: flex; flex-direction: column; gap: 1.5mm; font-size: 2.5mm; color: #4A3B28; }}
.cul-stat div {{ display: flex; justify-content: space-between; align-items: baseline; }}
.cul-stat b {{ font-size: 2.75mm; color: #362A1B; }}
.ix-hd {{ display: flex; justify-content: space-between; align-items: baseline; border-bottom: 0.55mm solid #1C2A35; padding-bottom: 1.1mm; margin-bottom: 2.0mm; gap: 2mm; }}
.ix-hd b {{ font-size: 3.3mm; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.ix-hd span {{ font-size: 2.3mm; color: #647682; flex: none; }}
.ix-cols-3 {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 3.2mm; }}
.ix-cols-2 {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 3.6mm; }}
.ix-col {{ min-width: 0; overflow: hidden; }}
.p3-subpair {{ display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 3.6mm; margin-top: 2.5mm; }}
.p3-subpair > div {{ min-width: 0; overflow: hidden; }}
.p3-compare {{ margin-top: auto; background: #FCFBF7; border: 0.25mm solid #D6CFC2; border-radius: 1.0mm; padding: 2.8mm 3.4mm 3.2mm; }}
.cmp-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 3.0mm 4.2mm; }}
.cmp-item b {{ display: block; font-size: 2.7mm; margin-bottom: 0.8mm; }}
.cmp-item span {{ display: block; font-size: 2.38mm; line-height: 1.48; color: #3A4E5A; }}
.ix-row {{ display: flex; align-items: center; gap: 1.1mm; font-size: 2.52mm; line-height: 5.55mm; border-bottom: 0.14mm solid #E6E0D4; color: #243642; min-width: 0; }}
.cul-ix {{ line-height: 4.5mm; border-bottom: 0; }}
.ix-sw {{ width: 2.15mm; height: 2.15mm; border-radius: 0.35mm; flex: none; }}
.ix-sw-mus {{ width: 2.25mm; height: 2.25mm; border-radius: 0.3mm; flex: none; border: 0.22mm solid #6E5D46; background: repeating-linear-gradient(45deg, #DDD4C1, #DDD4C1 0.6mm, #9E8F78 0.6mm, #9E8F78 1.0mm); }}
.ix-id {{ font-family: "Avenir Next", sans-serif; font-weight: 700; color: #5A6B76; width: 6.4mm; flex: none; font-size: 2.28mm; }}
.ix-nm {{ flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.ix-fp {{ font-family: "Avenir Next", "PingFang SC", sans-serif; color: #526470; font-size: 2.22mm; flex: none; width: 12.2mm; text-align: right; }}
.ix-cl {{ font-family: "Avenir Next", "PingFang SC", sans-serif; font-weight: 700; color: #2E5E99; font-size: 2.22mm; flex: none; width: 8.6mm; text-align: right; white-space: nowrap; padding-right: 0.3mm; }}

.p-ft {{ display: flex; justify-content: space-between; align-items: baseline; gap: 8mm; border-top: 0.3mm solid #BDB6A8; padding-top: 1.5mm; margin-top: 2.0mm; font-size: 2.3mm; color: #5A6C77; }}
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
pdf_out = os.path.join(OUT_DIR, "曼大与南肯辛顿三校校园平面地图对比_终版.pdf")
subprocess.run([
    CHROME, "--headless=new", "--disable-gpu", "--no-sandbox",
    "--user-data-dir=/tmp/chrome_sk_atlas",
    "--print-to-pdf-no-header",
    f"--print-to-pdf={pdf_out}",
    f"file://{a2_html_path}"
], check=True, capture_output=True)
print(f"Rendered A2 3-page PDF: {pdf_out} ({os.path.getsize(pdf_out):,} bytes)")

png_files = [
    (1, os.path.join(OUT_DIR, "曼大与南肯辛顿三校校园平面对比_01_同比例双板块主图.png")),
    (2, os.path.join(OUT_DIR, "曼大与南肯辛顿三校校园平面对比_02_南肯辛顿双核放大与指标汇总.png")),
    (3, os.path.join(OUT_DIR, "曼大与南肯辛顿三校校园平面对比_03_四校全建筑与文博地标索引.png")),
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
# DELIVERABLE 2: INTERACTIVE FOUR-UNIVERSITY + ALBERTOPOLIS WEB ATLAS (.html)
# ==============================================================================
WEB_ITEMS_JSON = json.dumps([
    {
        "id": x["id"], "school": x["school"], "panel": META[x["school"]]["panel"],
        "sname": META[x["school"]]["short"], "scol": META[x["school"]]["color"],
        "num": x.get("num", ""), "cell": x.get("cell", ""), "area": x.get("area", ""),
        "cat": x["cat"], "catl": CAT_META[x["cat"]][2], "catc": CAT_META[x["cat"]][0],
        "name": x["name"], "cn": x.get("name_cn", x["name"]),
        "uses": x["uses"], "val": x["val"], "fbasis": x.get("fbasis", "估算"),
        "floors": x.get("floors", ""), "gfa": x.get("gfa"), "gfabasis": x.get("gfabasis", ""),
    }
    for x in ITEMS
], ensure_ascii=False)

WEB_CUL_JSON = json.dumps([
    {
        "id": c["id"], "kind": c["kind"], "cell": c.get("cell", ""),
        "name": c["name"], "cn": c["name_cn"], "uses": c["uses"],
        "val": c["val"], "ref_note": c["ref_note"],
    }
    for c in CULTURAL
], ensure_ascii=False)

OV_SVG_HTML = f"""<svg id="ovSvg" viewBox="-1120 -1120 2240 2240" fill-rule="evenodd" stroke-linejoin="round">
<defs><pattern id="ovGrid" width="200" height="200" patternUnits="userSpaceOnUse"><path d="M200 0H0V200" fill="none" stroke="#C5BEB0" stroke-width="1.2" opacity="0.55"/></pattern></defs>
<rect x="-1120" y="-1120" width="2240" height="2240" fill="#F4F1EA"/>
<rect x="-1080" y="-1080" width="2160" height="2160" fill="url(#ovGrid)" stroke="#B7B0A1" stroke-width="2"/>
<line x1="-1080" y1="0" x2="1080" y2="0" stroke="#9EA6AC" stroke-width="1.4" stroke-dasharray="10,8"/>
<line x1="0" y1="-1080" x2="0" y2="1080" stroke="#9EA6AC" stroke-width="1.4" stroke-dasharray="10,8"/>
<g id="ovUom" opacity="0.80">{OV_M}</g>
<g id="ovSKGroup" transform="translate(0,0)" style="cursor:grab">
  <g id="ovCul" opacity="0.82">{OV_CUL}</g>
  <g id="ovSK" opacity="0.90">{OV_SK}</g>
</g>
</svg>"""

school_chips = '<button class="chip on" data-sch="ALL">全部四校 (128)</button>' + "".join(
    f'<button class="chip" data-sch="{sk}"><i style="background:{META[sk]["color"]}"></i>{META[sk]["short"]} ({MACRO[sk]["n_all"]})</button>'
    for sk in SCHOOL_ORDER
)
cat_chips = '<button class="chip on" data-cat="ALL">全部七类功能</button>' + "".join(
    f'<button class="chip" data-cat="{c}"><i style="background:{CAT_META[c][0]}"></i>{CAT_META[c][2]}</button>'
    for c in CAT_ORDER
)

kpi_cards_html = "".join(
    f"""<div class="kpi" style="border-top:3px solid {META[sk]['color']}">
      <div class="kpi-top"><b>{META[sk]['short']}</b><span>{META[sk]['panel']}</span></div>
      <div class="kpi-nums">
        <div><small>用地</small><b>{MACRO[sk]['land_w']:.2f}万㎡</b></div>
        <div><small>基底占地</small><b>{MACRO[sk]['fp_w']:.2f}万㎡</b></div>
        <div><small>估算GFA</small><b>{MACRO[sk]['gfa_w']:.1f}万㎡</b></div>
        <div><small>覆盖 / FAR</small><b>{MACRO[sk]['cov']:.0f}% / {MACRO[sk]['far']:.2f}</b></div>
      </div>
    </div>"""
    for sk in SCHOOL_ORDER
) + f"""<div class="kpi" style="border-top:3px solid #6E5D46;background:#FAF6EC">
  <div class="kpi-top"><b style="color:#5D4E3A">周边文博群（非校产）</b><span>15 处地标</span></div>
  <div class="kpi-nums">
    <div><small>四大文博基底</small><b>{big4_fp/1e4:.2f}万㎡</b></div>
    <div><small>15处合计基底</small><b>{cul_fp/1e4:.2f}万㎡</b></div>
    <div><small>V&amp;A / NHM</small><b>3.01 / 2.86万</b></div>
    <div><small>科学馆 / 阿尔伯特厅</small><b>1.20 / 0.58万</b></div>
  </div>
</div>"""

WEB_HTML = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>四校校园平面地图同比例交互图集 · 曼彻斯特大学 / 南肯辛顿板块（帝国理工 · RCM · RCA + 四大博物馆）</title>
<style>
:root {{
  --paper: #F6F3EC; --card: #FCFBF7; --surf: #EFECE3;
  --ink: #1C2A35; --sub: #4B5D69; --muted: #6C7D87; --rule: #D3CCC0;
}}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; background: var(--paper); color: var(--ink); font: 14px/1.5 "PingFang SC", "Hiragino Sans GB", "Avenir Next", -apple-system, sans-serif; }}
button, input {{ font: inherit; color: inherit; }}

.top {{ background: var(--card); border-bottom: 1px solid var(--rule); padding: 16px 24px 14px; }}
.top-in {{ max-width: 1680px; margin: 0 auto; }}
.kicker {{ font-size: 11px; letter-spacing: .12em; font-weight: 700; color: var(--muted); text-transform: uppercase; }}
.top h1 {{ margin: 3px 0 4px; font-size: 22px; font-weight: 700; }}
.top p {{ margin: 0; color: var(--sub); font-size: 13px; }}
.kpis {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 10px; margin-top: 12px; }}
.kpi {{ background: var(--paper); border: 1px solid var(--rule); border-radius: 6px; padding: 8px 10px; }}
.kpi-top {{ display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 6px; }}
.kpi-top b {{ font-size: 13px; }}
.kpi-top span {{ font-size: 11px; color: var(--muted); }}
.kpi-nums {{ display: grid; grid-template-columns: 1fr 1fr; gap: 4px 8px; }}
.kpi-nums small {{ display: block; font-size: 10px; color: var(--muted); }}
.kpi-nums b {{ font-size: 12px; font-variant-numeric: tabular-nums; }}

.bar {{ position: sticky; top: 0; z-index: 30; background: rgba(252,251,247,.96); backdrop-filter: blur(8px); border-bottom: 1px solid var(--rule); padding: 10px 24px; }}
.bar-in {{ max-width: 1680px; margin: 0 auto; display: flex; flex-direction: column; gap: 8px; }}
.row {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; justify-content: space-between; }}
.tabs, .chips {{ display: flex; gap: 6px; flex-wrap: wrap; align-items: center; }}
.tab {{ padding: 6px 13px; border: 1px solid var(--rule); background: var(--paper); border-radius: 6px; cursor: pointer; font-size: 13px; font-weight: 600; }}
.tab.on {{ background: var(--ink); color: #FAF8F2; border-color: var(--ink); }}
.chip {{ display: inline-flex; align-items: center; gap: 5px; padding: 4px 10px; border: 1px solid var(--rule); background: #FFF; border-radius: 999px; cursor: pointer; font-size: 12px; font-weight: 500; }}
.chip i {{ width: 9px; height: 9px; border-radius: 2px; display: inline-block; }}
.chip.on {{ background: #263845; color: #FFF; border-color: #263845; }}
.chip.cul-chip {{ border: 1px dashed #6E5D46; background: #FAF6EC; color: #4A3B28; }}
.chip.cul-chip.on {{ background: #6E5D46; color: #FAF6EC; border-style: solid; }}
.zoom-ctl {{ display: flex; align-items: center; gap: 8px; font-size: 12px; color: var(--sub); }}
.zoom-ctl input[type=range] {{ width: 120px; accent-color: #003E74; }}

.main {{ max-width: 1680px; margin: 16px auto; padding: 0 24px 40px; }}
.view {{ display: none; }}
.view.on {{ display: block; }}

/* Exact proportional 1:8,000 side-by-side grid: 2160fr : 2240fr */
.duo-scale {{ display: grid; grid-template-columns: 2160fr 2240fr; gap: 16px; align-items: start; }}
.duo-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; align-items: start; }}
.panel {{ background: var(--card); border: 1px solid var(--rule); border-radius: 8px; overflow: hidden; box-shadow: 0 4px 18px rgba(24,38,48,.06); }}
.panel-hd {{ padding: 9px 12px; border-bottom: 2px solid var(--ink); display: flex; justify-content: space-between; align-items: baseline; background: #FAF8F3; }}
.panel-hd b {{ font-size: 14px; }}
.panel-hd span {{ font-size: 11px; color: var(--muted); }}
.stage {{ overflow: auto; max-height: 78vh; background: #F4F1EA; position: relative; }}
.stage-inner {{ transform-origin: top left; transition: transform .12s ease; }}
.stage-inner svg {{ width: 100%; height: auto; display: block; }}

/* Interactive building & cultural landmark highlight states */
.building, .cultural-bld {{ cursor: pointer; transition: opacity .15s, filter .15s; }}
.building:hover, .cultural-bld:hover {{ filter: brightness(1.08) drop-shadow(0 0 3px rgba(0,0,0,.35)); }}
.building.dim {{ opacity: 0.14; }}
.cultural-bld.dim {{ opacity: 0.18; }}
.building.sel path {{ stroke: #111 !important; stroke-width: 3.4 !important; filter: drop-shadow(0 0 4px rgba(0,0,0,.45)); }}
.cultural-bld.sel path, .cultural-bld.sel polygon {{ stroke: #3B2814 !important; stroke-width: 4.0 !important; filter: drop-shadow(0 0 5px rgba(90,65,30,.5)); }}

.ov-wrap {{ display: grid; grid-template-columns: 1fr 320px; gap: 16px; align-items: start; }}
.ov-stage {{ background: var(--card); border: 1px solid var(--rule); border-radius: 8px; padding: 10px; }}
.ov-stage svg {{ width: 100%; max-height: 76vh; display: block; }}
.ov-ctrl {{ background: var(--card); border: 1px solid var(--rule); border-radius: 8px; padding: 14px; display: flex; flex-direction: column; gap: 12px; }}
.ov-ctrl label {{ display: flex; align-items: center; justify-content: space-between; font-size: 13px; gap: 8px; }}

#inspector {{ position: fixed; right: 20px; bottom: 20px; width: 370px; background: #FCFBF7; border: 1px solid #B5AEA1; border-left: 5px solid #003E74; border-radius: 8px; padding: 12px 14px; box-shadow: 0 12px 32px rgba(24,38,48,.18); z-index: 60; display: none; }}
#inspector.show {{ display: block; }}
.ins-h {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; }}
.ins-h b {{ font-size: 14px; line-height: 1.3; }}
.ins-x {{ border: 0; background: none; cursor: pointer; font-size: 18px; color: var(--muted); padding: 0 4px; }}
.ins-tags {{ display: flex; gap: 6px; flex-wrap: wrap; margin: 6px 0; font-size: 11px; }}
.ins-tags span {{ padding: 2px 7px; border-radius: 4px; font-weight: 600; color: #FFF; }}
.ins-body {{ font-size: 12.5px; color: var(--sub); line-height: 1.5; }}
.ins-nums {{ display: grid; grid-template-columns: 1fr 1fr; gap: 6px; margin-top: 8px; padding-top: 8px; border-top: 1px solid var(--rule); font-size: 12px; }}

.tbl-sec {{ margin-top: 22px; background: var(--card); border: 1px solid var(--rule); border-radius: 8px; padding: 16px; }}
.tbl-sec.cul-tbl {{ background: #FAF6EC; border: 1px dashed #8C7C65; }}
.tbl-hd {{ display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; margin-bottom: 12px; }}
.tbl-hd input {{ padding: 6px 12px; border: 1px solid var(--rule); border-radius: 6px; width: 300px; background: #FFF; }}
.tbl-wrap {{ overflow-x: auto; max-height: 480px; overflow-y: auto; border: 1px solid var(--rule); border-radius: 6px; background: #FFF; }}
table.dir {{ width: 100%; border-collapse: collapse; font-size: 12.5px; }}
table.dir th {{ position: sticky; top: 0; background: #EFECE3; text-align: left; padding: 8px 10px; border-bottom: 2px solid #B8B1A3; white-space: nowrap; }}
table.dir td {{ padding: 7px 10px; border-bottom: 1px solid #E7E2D6; vertical-align: top; }}
table.dir tr:hover {{ background: #F5F1E8; cursor: pointer; }}
table.dir .r {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
.pill {{ display: inline-block; padding: 1px 6px; border-radius: 4px; color: #FFF; font-size: 11px; font-weight: 600; white-space: nowrap; }}

@media (max-width: 1150px) {{
  .kpis {{ grid-template-columns: repeat(2, 1fr); }}
  .duo-scale, .duo-grid, .ov-wrap {{ grid-template-columns: 1fr; }}
}}
</style>
</head>
<body>
<header class="top">
  <div class="top-in">
    <div class="kicker">COMPARATIVE CAMPUS CARTOGRAPHY · SAME-SCALE FOUR-UNIVERSITY &amp; ALBERTOPOLIS CULTURAL ATLAS</div>
    <h1>曼彻斯特大学与南肯辛顿板块（帝国理工 · RCM · RCA + 周边博物馆）同比例校园平面图集</h1>
    <p>严格 <b>1 : 8 000</b> 双板块并排（曼大 2,160×2,160m ｜ 南肯辛顿板块 2,240×2,160m）+ <b>1 : 3 000</b> 双核 2.67× 放大 + <b>1 : 1</b> 米制轮廓拖拽叠合；高校 128 项建筑与 15 处非校产公共博物馆/文化地标双层视觉彻底区隔</p>
    <div class="kpis">{kpi_cards_html}</div>
  </div>
</header>

<div class="bar">
  <div class="bar-in">
    <div class="row">
      <div class="tabs">
        <button class="tab on" data-view="v-duo">双板块同比例并排 (1:8,000)</button>
        <button class="tab" data-view="v-det">南肯辛顿双核 2.67× 详图 (1:3,000)</button>
        <button class="tab" data-view="v-ov">1:1 米制轮廓拖拽叠合</button>
        <button class="tab" data-view="v-ins">曼大远郊双飞地分图</button>
      </div>
      <div class="zoom-ctl">
        <span>同步缩放</span>
        <input id="zRange" type="range" min="100" max="260" value="100" step="10">
        <b id="zVal">100%</b>
        <button class="chip" id="zReset">重置</button>
      </div>
    </div>
    <div class="row">
      <div class="chips" id="schChips">{school_chips}<button class="chip cul-chip on" id="culToggle">◆ 显示周边公共文博地标 (15)</button></div>
      <div class="chips" id="catChips">{cat_chips}</div>
    </div>
  </div>
</div>

<main class="main">
  <section id="v-duo" class="view on">
    <div class="duo-scale">
      <div class="panel">
        <div class="panel-hd" style="border-bottom-color:#6B4E91"><b style="color:#6B4E91">曼大 · 曼彻斯特大学 (UoM)</b><span>2,160 × 2,160 m · 严格 1:8,000</span></div>
        <div class="stage"><div class="stage-inner">{ns_svg(SVG_M, "w1")}</div></div>
      </div>
      <div class="panel">
        <div class="panel-hd" style="border-bottom-color:#003E74"><b style="color:#003E74">南肯辛顿板块 · 帝国理工 · RCM · RCA + 周边博物馆</b><span>2,240 × 2,160 m · 严格 1:8,000</span></div>
        <div class="stage"><div class="stage-inner">{ns_svg(SVG_SK_8000, "w1")}</div></div>
      </div>
    </div>
  </section>

  <section id="v-det" class="view">
    <div class="duo-grid">
      <div class="panel">
        <div class="panel-hd" style="border-bottom-color:#003E74"><b style="color:#003E74">北核 2.67× 详图（帝国理工 · RCM · RCA · 皇家阿尔伯特音乐厅）</b><span>825 × 600 m · 严格 1:3,000</span></div>
        <div class="stage"><div class="stage-inner">{ns_svg(SVG_SK_N3000, "w2")}</div></div>
      </div>
      <div class="panel">
        <div class="panel-hd" style="border-bottom-color:#6E5D46"><b style="color:#6E5D46">南核 2.67× 详图（V&amp;A · 自然历史博物馆 · 科学博物馆与帝国理工南缘）</b><span>825 × 600 m · 严格 1:3,000</span></div>
        <div class="stage"><div class="stage-inner">{ns_svg(SVG_SK_S3000, "w2")}</div></div>
      </div>
    </div>
  </section>

  <section id="v-ov" class="view">
    <div class="ov-wrap">
      <div class="ov-stage">{OV_SVG_HTML}</div>
      <div class="ov-ctrl">
        <h3 style="margin:0;font-size:15px">1:1 米制轮廓拖拽叠合（每格 200m）</h3>
        <p style="margin:0;font-size:12.5px;color:var(--sub)">底图为 <b>曼彻斯特大学</b>（2.16×2.16 km 视野，紫色）；用鼠标在左侧画布上直接拖拽 <b>南肯辛顿板块</b>（深蓝=帝国理工，酒红=RCM，琥珀=RCA；暖砂岩虚线=V&amp;A/NHM/科学馆/阿尔伯特厅等周边非校产文博），1:1 真实尺度直觉对比！</p>
        <label><input type="checkbox" id="chkSK" checked> 显示三校轮廓（ICL · RCM · RCA）</label>
        <label><input type="checkbox" id="chkCul" checked> 显示周边博物馆轮廓（非校产）</label>
        <label>底图曼大透明度 <input type="range" id="opM" min="15" max="100" value="80"></label>
        <button class="tab" id="ovReset">重置叠合位置</button>
      </div>
    </div>
  </section>

  <section id="v-ins" class="view">
    <div class="duo-grid">
      <div class="panel">
        <div class="panel-hd" style="border-bottom-color:#6B4E91"><b>曼大飞地 1 · 丁斯盖特（约翰·赖兰兹特藏馆）</b><span>896 × 768 m · 距主馆 2.0 km</span></div>
        <div class="stage"><div class="stage-inner">{ns_svg(SVG_R, "w4")}</div></div>
      </div>
      <div class="panel">
        <div class="panel-hd" style="border-bottom-color:#6B4E91"><b>曼大飞地 2 · 法洛菲尔德（阿米蒂奇体育与宿舍区）</b><span>896 × 768 m · 距主馆 2.8 km</span></div>
        <div class="stage"><div class="stage-inner">{ns_svg(SVG_A, "w4")}</div></div>
      </div>
    </div>
  </section>

  <section class="tbl-sec">
    <div class="tbl-hd">
      <div><b style="font-size:16px">四校主要建筑数据库（校有主体）</b> <span id="tblCnt" style="font-size:12.5px;color:var(--muted);margin-left:8px"></span></div>
      <input id="qBox" type="search" placeholder="搜索高校建筑中英文名称、编号、用途或院系...">
    </div>
    <div class="tbl-wrap">
      <table class="dir">
        <thead><tr><th>编号</th><th>高校</th><th>代码</th><th>网格</th><th>功能分区</th><th>建筑名称</th><th>具体用途</th><th class="r">占地估算 (㎡)</th><th class="r">参考建面 / 层数</th></tr></thead>
        <tbody id="tblBody"></tbody>
      </table>
    </div>
  </section>

  <section class="tbl-sec cul-tbl">
    <div class="tbl-hd">
      <div><b style="font-size:16px;color:#5D4E3A">◆ 周边公共博物馆与文化地标清单（15 处 · 非高校校产，单列对照）</b> <span style="font-size:12.5px;color:#7A6A53;margin-left:8px">点击任意行可在地图高亮并查看详情</span></div>
    </div>
    <div class="tbl-wrap">
      <table class="dir">
        <thead><tr><th>编号</th><th>类别（非校产）</th><th>网格</th><th>地标名称</th><th>空间定位与阿尔伯特城功能</th><th class="r">基底估算 (㎡)</th><th>规模与参考说明</th></tr></thead>
        <tbody id="culBody"></tbody>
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
const CULTURAL = {WEB_CUL_JSON};
const BY_ID = Object.fromEntries(ITEMS.map(x => [x.id, x]));
const CUL_BY_ID = Object.fromEntries(CULTURAL.map(x => [x.id, x]));
let curSch = "ALL", curCat = "ALL", curQ = "", selId = null, selCid = null, showCul = true;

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

function renderCulturalTable() {{
  document.getElementById("culBody").innerHTML = CULTURAL.map(c => `<tr data-cid="${{c.id}}">
    <td><b style="color:#6E5D46">${{c.id}}</b></td>
    <td><span class="pill" style="background:#6E5D46">${{c.kind}}</span></td>
    <td>${{c.cell || "—"}}</td>
    <td><b>${{c.cn}}</b><br><small style="color:#7A6A53">${{c.name}}</small></td>
    <td>${{c.uses}}</td>
    <td class="r">${{c.val ? "约 " + c.val.toLocaleString() : "纪念碑"}}</td>
    <td><small style="color:#5D4E3A">${{c.ref_note}}</small></td>
  </tr>`).join("");
}}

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
  document.querySelectorAll(".cultural-bld").forEach(g => {{
    g.style.display = showCul ? "" : "none";
    g.classList.toggle("sel", g.dataset.cid === selCid);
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
  selId = id; selCid = null;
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

function selectCultural(cid) {{
  const c = CUL_BY_ID[cid]; if (!c) return;
  selCid = cid; selId = null;
  applyFilters();
  const box = document.getElementById("inspector");
  box.style.borderLeftColor = "#6E5D46";
  document.getElementById("iName").textContent = `${{c.id}} · ${{c.cn}}`;
  document.getElementById("iTags").innerHTML =
    `<span style="background:#6E5D46">◆ 周边公共文博地标（非校产）</span>` +
    `<span style="background:#8C7C65">${{c.kind}}</span>` +
    (c.cell ? `<span style="background:#5A6B76">网格 ${{c.cell}}</span>` : "");
  document.getElementById("iUses").textContent = c.uses;
  document.getElementById("iNums").innerHTML =
    `<div><small style="color:#6C7D87">建筑基底估算</small><br><b>${{c.val ? "约 " + c.val.toLocaleString() + " ㎡" : "点状纪念碑"}}</b></div>` +
    `<div><small style="color:#6C7D87">英文原名</small><br><b>${{c.name}}</b></div>`;
  box.classList.add("show");
}}

document.getElementById("schChips").addEventListener("click", e => {{
  const b = e.target.closest(".chip"); if (!b) return;
  if (b.id === "culToggle") {{
    showCul = !showCul;
    b.classList.toggle("on", showCul);
    applyFilters();
    return;
  }}
  document.querySelectorAll("#schChips .chip[data-sch]").forEach(x => x.classList.remove("on"));
  b.classList.add("on"); curSch = b.dataset.sch; applyFilters();
}});
document.getElementById("catChips").addEventListener("click", e => {{
  const b = e.target.closest(".chip"); if (!b) return;
  document.querySelectorAll("#catChips .chip").forEach(x => x.classList.remove("on"));
  b.classList.add("on"); curCat = b.dataset.cat; applyFilters();
}});
document.getElementById("qBox").addEventListener("input", e => {{ curQ = e.target.value; applyFilters(); }});
document.getElementById("iClose").addEventListener("click", () => {{ selId = null; selCid = null; document.getElementById("inspector").classList.remove("show"); applyFilters(); }});
document.body.addEventListener("click", e => {{
  const g = e.target.closest(".building");
  if (g && g.dataset.id) selectBuilding(g.dataset.id);
  const cg = e.target.closest(".cultural-bld");
  if (cg && cg.dataset.cid) selectCultural(cg.dataset.cid);
  const tr = e.target.closest("#tblBody tr");
  if (tr && tr.dataset.id) selectBuilding(tr.dataset.id);
  const ctr = e.target.closest("#culBody tr");
  if (ctr && ctr.dataset.cid) selectCultural(ctr.dataset.cid);
}});

// Overlay 1:1 drag controls
let ovX = 0, ovY = 0, drag = null;
const ovSvg = document.getElementById("ovSvg");
ovSvg.addEventListener("pointerdown", e => {{
  drag = {{ sx: e.clientX, sy: e.clientY, ox: ovX, oy: ovY }};
  ovSvg.setPointerCapture(e.pointerId);
}});
ovSvg.addEventListener("pointermove", e => {{
  if (!drag) return;
  const r = ovSvg.getBoundingClientRect();
  const scale = 2240 / Math.min(r.width, r.height);
  ovX = drag.ox + (e.clientX - drag.sx) * scale;
  ovY = drag.oy + (e.clientY - drag.sy) * scale;
  document.getElementById("ovSKGroup").setAttribute("transform", `translate(${{ovX.toFixed(1)}},${{ovY.toFixed(1)}})`);
}});
ovSvg.addEventListener("pointerup", () => drag = null);
document.getElementById("chkSK").addEventListener("change", e => document.getElementById("ovSK").style.display = e.target.checked ? "" : "none");
document.getElementById("chkCul").addEventListener("change", e => document.getElementById("ovCul").style.display = e.target.checked ? "" : "none");
document.getElementById("opM").addEventListener("input", e => document.getElementById("ovUom").setAttribute("opacity", e.target.value / 100));
document.getElementById("ovReset").addEventListener("click", () => {{
  ovX = 0; ovY = 0;
  document.getElementById("ovSKGroup").setAttribute("transform", "translate(0,0)");
}});

renderCulturalTable();
applyFilters();
</script>
</body>
</html>"""

web_out = os.path.join(OUT_DIR, "曼大与南肯辛顿三校校园平面地图对比_终版.html")
with open(web_out, "w", encoding="utf-8") as f:
    f.write(WEB_HTML)
print(f"Saved Interactive Web Atlas: {web_out} ({os.path.getsize(web_out):,} bytes)")
print("ALL PLATES & WEB ATLAS GENERATED SUCCESSFULLY!")
