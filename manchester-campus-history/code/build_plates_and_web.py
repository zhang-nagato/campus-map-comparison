#!/usr/bin/env python3
"""Build:
1. 4-Page A2 Landscape Vector Atlas (PDF + 4 x 4K PNGs via Chrome headless + Ghostscript)
2. Interactive Multi-View Web Atlas HTML (North-up synced dual pane, Horizontal stacked pane,
   Before/After Curtain Slider overlay, 3-School Standalone side-by-side, Remote Enclaves,
   and full searchable 176-building database).
"""
import json
import math
import os
import re
import subprocess
from html import escape

WORK = "/Users/zhangqiyue/Desktop/room/manchester_merger_work"
SVG_DIR = f"{WORK}/svgs"
OUT_DIR = "/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与原VUM_UMIST_终版"
REF_HTML = "/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与华威大学_终版/曼大与华威校园平面地图对比_终版.html"
os.makedirs(OUT_DIR, exist_ok=True)

DATA = json.load(open(f"{WORK}/three_schools_data.json", encoding="utf-8"))
UOM_ITEMS = DATA["uom_items"]
VUM_ITEMS = DATA["vum_items"]
UMIST_ITEMS = DATA["umist_items"]
STATS = DATA["stats"]
MACRO = DATA["macro"]

# Extract verbatim Manchester remote enclave SVGs (R = Deansgate John Rylands, A = Fallowfield Armitage)
ref_html = open(REF_HTML, encoding="utf-8").read()
def extract_ref_svg(site_code):
    m = re.search(rf'<svg[^>]*data-site="{site_code}"[^>]*>.*?</svg>', ref_html, re.S)
    assert m, f"Missing SVG {site_code}"
    return m.group(0)

SVG_R = extract_ref_svg("R")
SVG_A = extract_ref_svg("A")

def load_svg(name):
    return open(f"{SVG_DIR}/{name}.svg", encoding="utf-8").read()

SVG_PRE_N = load_svg("svg_pre2004_north")
SVG_POST_N = load_svg("svg_post2026_north")
SVG_PRE_H = load_svg("svg_pre2004_horiz")
SVG_POST_H = load_svg("svg_post2026_horiz")
SVG_UMIST_S = load_svg("svg_umist_solo")
SVG_VUM_S = load_svg("svg_vum_solo")
SVG_UOM_S = load_svg("svg_uom_solo")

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

# ------------------------------------------------------------------------------
# HELPER COMPONENTS FOR A2 PRINT PLATES
# ------------------------------------------------------------------------------
SCALE_BAR_8000 = """<svg width="66mm" height="9mm" viewBox="0 0 66 9">
  <g font-family="Avenir Next, sans-serif" font-size="2.55" fill="#4B5D69" text-anchor="middle" font-weight="600">
    <text x="1.2" y="3.2">0</text><text x="13.7" y="3.2">100</text><text x="26.2" y="3.2">200</text>
    <text x="38.7" y="3.2">300</text><text x="51.2" y="3.2">400</text><text x="61.8" y="3.2">500 m</text>
  </g>
  <rect x="1.2" y="4.8" width="12.5" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="13.7" y="4.8" width="12.5" height="1.7" fill="#FAF8F2" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="26.2" y="4.8" width="12.5" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="38.7" y="4.8" width="12.5" height="1.7" fill="#FAF8F2" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="51.2" y="4.8" width="12.5" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
</svg>"""

# Exact 1:6000 scale bar: 100 m = 16.667 mm -> 300 m = 50.00 mm (3 segments of 16.667 mm)
SCALE_BAR_6000 = """<svg width="56mm" height="9mm" viewBox="0 0 56 9">
  <g font-family="Avenir Next, sans-serif" font-size="2.55" fill="#4B5D69" text-anchor="middle" font-weight="600">
    <text x="1.5" y="3.2">0</text><text x="18.17" y="3.2">100</text><text x="34.83" y="3.2">200</text><text x="50.5" y="3.2">300 m</text>
  </g>
  <rect x="1.5" y="4.8" width="16.67" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="18.17" y="4.8" width="16.67" height="1.7" fill="#FAF8F2" stroke="#1C2A35" stroke-width="0.22"/>
  <rect x="34.83" y="4.8" width="16.67" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
</svg>"""

NORTH_UP_SVG = """<svg width="8mm" height="11mm" viewBox="0 0 16 22">
  <text x="8" y="5" text-anchor="middle" font-family="Avenir Next, sans-serif" font-size="5" font-weight="700" fill="#1C2A35">N</text>
  <polygon points="8,7 12.2,20 8,17.2 3.8,20" fill="#1C2A35"/>
  <polygon points="8,8.2 11.4,19 8,16.6" fill="#FAF8F2"/>
</svg>"""

NORTH_LEFT_SVG = """<svg width="14mm" height="9mm" viewBox="0 0 28 18">
  <text x="3.5" y="10.8" text-anchor="middle" font-family="Avenir Next, sans-serif" font-size="5.5" font-weight="700" fill="#1C2A35">N</text>
  <polygon points="8,9 24,4.2 20.8,9 24,13.8" fill="#1C2A35"/>
  <polygon points="9.4,9 22.8,5.1 20.1,9" fill="#FAF8F2"/>
</svg>"""

def page_header(no, title, scale_sub, scale_big, bar_svg, north_svg):
    return f"""<header class="p-hd">
      <div class="p-hd-l">
        <div class="p-kicker">HISTORICAL CAMPUS EVOLUTION ATLAS · PRE-MERGER (~2004) VS. POST-MERGER (2026)</div>
        <div class="p-title-row">
          <h1>{title}</h1>
          <span class="p-vrule"></span>
          <span class="p-schools">曼彻斯特大学 (UoM) &nbsp;/&nbsp; 维多利亚曼大 (VUM) &nbsp;/&nbsp; 曼彻斯特理工 (UMIST)</span>
        </div>
      </div>
      <div class="p-hd-r">
        <div class="p-scale-lbl"><span>{scale_sub}</span><b>{scale_big}</b></div>
        {bar_svg}
        {north_svg}
        <div class="p-vrule"></div>
        <div class="p-num"><b>0{no}</b><span>/ 04</span></div>
      </div>
    </header>"""

LEGEND_HTML = """<div class="p-legend">
  <div class="p-leg-l">
    <span><i style="background:#2E5E99"></i><b>教学</b> Academic</span>
    <span><i style="background:#1D7E76"></i><b>科研</b> Research</span>
    <span><i style="background:#C45A3B"></i><b>行政</b> Admin</span>
    <span><i style="background:#D8932F"></i><b>生活及活动</b> Living</span>
    <span><i style="background:#5E8F43"></i><b>体育</b> Sports</span>
    <span><i style="background:#764F9A"></i><b>图书及文化</b> Culture</span>
    <span><i style="background:#BA4472"></i><b>医疗及医学</b> Medicine</span>
  </div>
  <div class="p-leg-r">
    <span><b class="b-umist"></b>UMIST 边界 (~2004)</span>
    <span><b class="b-vum"></b>VUM 边界 (~2004)</span>
    <span><b class="b-uom"></b>UoM 主校界 (2026)</span>
    <span><b class="b-sis"></b>Sister 旧址区</span>
    <span><i class="ht"></i>共享/旧址建筑</span>
  </div>
</div>"""

FOOTER_HTML = """<footer class="p-ft">
  <span><b>资料来源</b> 曼大终版实测（2026.10 校图）· VUM 官方校图（~2004, victoria.pdf）· UMIST 官方 OS 校图（~2004, umist_map.pdf, © Crown Copyright）· HESA Estates Record</span>
  <span>© OpenStreetMap contributors · ODbL / www.openstreetmap.org/copyright</span>
  <span>2026.12.23 · 曼大合并演进专题图集</span>
</footer>"""

def short_name(nm, max_len=32):
    s = (nm.replace("Manchester Conference Centre and Pendulum Hotel", "Conf. Ctr & Pendulum Hotel")
           .replace("Alliance Manchester Business School Executive Education Centre", "AMBS Exec Education Ctr")
           .replace("Alliance Manchester Business School", "Alliance MBS")
           .replace("NIHR / Wellcome Trust Clinical Research Facility", "NIHR / Wellcome Clinical Ctr")
           .replace("John Rylands Research Institute and Library", "John Rylands Library (Deansgate)")
           .replace("John Rylands University Library (Main & Muriel Stott #19)", "Main Library & Muriel Stott")
           .replace("John Rylands University Library (Deansgate)", "John Rylands (Deansgate)")
           .replace("UMIST Main Building (Sackville Street Building)", "UMIST Main Bldg (Sackville St)")
           .replace("Barnes Wallis Building & Wright Robinson Hall", "Barnes Wallis & Wright Robinson")
           .replace("Chemical Engineering Pilot Plant (Morton Lab)", "Pilot Plant (Morton Lab)")
           .replace("Faraday Building & Chemistry Undergraduate Building", "Faraday & Chemistry UG Bldg")
           .replace("Maths & Social Sciences Building (M&SS Tower)", "Maths & Social Sciences 15F")
           .replace("Crawford House & Federal School Lecture Theatre", "Crawford House & Federal LT")
           .replace("Arrival Point & Security Lodge (The Gatehouse)", "Arrival Point / Gatehouse")
           .replace("Precinct Centre / Harold Hankins / Devonshire House", "Precinct Ctr / Harold Hankins")
           .replace("Manchester Business School (PG, Original Bldg)", "Old Manchester Business School")
           .replace("Coupland Building 1 (incl. Historic Physics Wing)", "Coupland 1 (+ Physics Wing)")
           .replace("Pharmacy Link Building / Student Services Centre", "Pharmacy Link / Student Svcs")
           .replace("Crawford House Lecture Theatres / Federal School (Joint)", "Crawford & Federal Lecture Th.")
           .replace("Manchester Innovations / Manchester Biotech Ltd", "Man. Innovations / Biotech")
           .replace("Materials Science Building (Joint VUM/UMIST)", "Materials Science [Joint]")
           .replace("Materials Science Centre (Joint VUM/UMIST)", "Materials Science [Joint]")
           .replace("Grosvenor Place & Grosvenor Extension", "Grosvenor Place & Ext.")
           .replace("Manchester Aquatics Centre (Joint)", "Aquatics Centre [Joint]")
           .replace("Crawford House (Joint VUM/UMIST)", "Crawford House [Joint]")
           .replace("Maths Building (Mathematics Tower)", "Maths Tower (21F)")
           .replace("Linac Building & Engineering Stores", "Linac Bldg & Eng. Stores")
           .replace("St Peter's House / University Chaplaincy", "St Peter's Chaplaincy")
           .replace("Martin Harris Centre for Music and Drama", "Martin Harris Music & Drama")
           .replace("Music and Drama Building (Coupland 2)", "Music & Drama (Coupland 2)")
           .replace("Architecture and Planning Building", "Architecture & Planning Bldg")
           .replace("University Refectory & Staff House", "Refectory & Staff House")
           .replace("Whitworth Park Residences (#33/#34)", "Whitworth Park Residences")
           .replace("Manchester School of Management (MSM)", "Man. School of Mgmt (MSM)")
           .replace("Armitage Sports Centre (Fallowfield)", "Armitage Sports (Fallowfield)")
           .replace("Christabel Pankhurst Institute", "Christabel Pankhurst Inst.")
           .replace("Alan Gilbert Learning Commons", "Alan Gilbert Learning Commons")
           .replace("George Kenyon Building and Hall", "George Kenyon Bldg & Hall")
           .replace("Manchester Incubator Building", "Man. Incubator Building")
           .replace("National Graphene Institute", "National Graphene Inst. (NGI)"))
    return s[:max_len] + ("…" if len(s) > max_len else "")

def status_badge(item):
    sc = item["school_code"]
    if sc == "UOM":
        o = item["origin_2004"]
        if "新建" in o or "重建" in o or "新增" in o: return ('新', 'st-new')
        if "Sister" in o: return ('旧', 'st-sis')
        if "共建" in o: return ('共', 'st-shr')
        if "UMIST" in o: return ('U', 'st-u')
        return ('V', 'st-v')
    else:
        st = item["status_2026"]
        if "拆除" in st: return ('拆', 'st-dem')
        if "Sister" in st: return ('转', 'st-sis')
        if "私有" in st or "退出" in st: return ('退', 'st-out')
        if "转型" in st or "更名" in st or "分编" in st or "扩建" in st or "改造" in st: return ('改', 'st-mod')
        return ('存', 'st-keep')

def make_index_cols(items, ncols, accent_color):
    per = math.ceil(len(items) / ncols)
    cols = []
    for c in range(ncols):
        chunk = items[c * per : (c + 1) * per]
        rows = []
        for i, r in enumerate(chunk):
            fc = CAT_META[r["cat"]][0]
            btxt, bcls = status_badge(r)
            cl = r.get("cell", "")
            if r["id"] in ("M83", "V60"): cl = "分图1"
            elif r["id"] in ("M84", "V61"): cl = "分图2"
            rows.append(
                f'<div class="ix-row{(" sep" if i > 0 and i % 7 == 0 else "")}">'
                f'<i class="ix-sw" style="background:{fc}"></i>'
                f'<span class="ix-id">{r["id"]}</span>'
                f'<span class="ix-nm">{escape(short_name(r["name"], 30))}</span>'
                f'<span class="ix-ar">{r["val"]:,}</span>'
                f'<span class="ix-st {bcls}">{btxt}</span>'
                f'<span class="ix-cl">{escape(cl)}</span>'
                f'</div>'
            )
        cols.append(f'<div class="ix-col" style="border-top-color:{accent_color}">{"".join(rows)}</div>')
    return "".join(cols)

# ------------------------------------------------------------------------------
# BUILD 4-PAGE A2 LANDSCAPE PRINT ATLAS HTML
# ------------------------------------------------------------------------------
ticks_x6 = "".join(f"<span>{c}</span>" for c in "ABCDEF")
ticks_y6 = "".join(f"<span>{n}</span>" for n in "123456")

# Page 1: North-Up Side-by-Side Same-Frame (1:8000)
page1_html = f"""<section class="a2-page" id="page1">
  {page_header(1, "合并前后同坐标对照 · 正北朝上左右并列", "A2 横向严格原比例", "1 : 8 000", SCALE_BAR_8000, NORTH_UP_SVG)}
  {LEGEND_HTML}

  <div class="p-maps-2">
    <div class="p-map-col">
      <div class="p-mast">
        <div><h2>图 1 · 合并前（~2004 年）</h2><em>Victoria University of Manchester &amp; UMIST</em></div>
        <span class="tag-pre">蓝界 UMIST + 红界 VUM · 同框同比例</span>
      </div>
      <div class="p-frame-wrap">
        <div class="ticks-x">{ticks_x6}</div>
        <div class="frame-mid">
          <div class="ticks-y">{ticks_y6}</div>
          <div class="map-box-main">{SVG_PRE_N}</div>
          <div class="ticks-y">{ticks_y6}</div>
        </div>
        <div class="ticks-x">{ticks_x6}</div>
      </div>
    </div>

    <div class="p-map-col">
      <div class="p-mast">
        <div><h2>图 2 · 合并后现状（2026 年）</h2><em>The University of Manchester (Post-Merger Estate)</em></div>
        <span class="tag-post">紫界曼大整合主校 + Sister 旧址（沿用终版实测）</span>
      </div>
      <div class="p-frame-wrap">
        <div class="ticks-x">{ticks_x6}</div>
        <div class="frame-mid">
          <div class="ticks-y">{ticks_y6}</div>
          <div class="map-box-main">{SVG_POST_N}</div>
          <div class="ticks-y">{ticks_y6}</div>
        </div>
        <div class="ticks-x">{ticks_x6}</div>
      </div>
    </div>
  </div>

  <div class="p1-summary">
    <div class="sum-side">
      <h3><i class="bar-pre"></i>合并前（~2004）：双校贴邻并立、南北双核分治</h3>
      <p><b>UMIST（蓝界）</b>以 16.5 万㎡ 极高密度单址扎根萨克维尔街（覆盖率 41%、容积率 1.69），并以粗野主义塔楼与高密工科楼南跨曼昆高架至布斯东街；<b>VUM（红界）</b>以 80.6 万㎡ 延展牛津路并外置法洛菲尔德/维多利亚公园宿舍，文博（13.6%）与医学（10.5%）底蕴雄厚。两校在材料中心、水上中心与克劳福德楼形成先期共享过渡带。</p>
      <div class="sum-badges"><span>UMIST 31项 · 7.09万㎡基底</span><span>VUM 61项 · 14.68万㎡基底</span><span>去重合计 20.51万㎡</span></div>
    </div>

    <div class="sum-center">
      <div class="sc-hd">
        <span class="dot-u"><i></i>UMIST ~2004</span>
        <span class="dot-v"><i></i>VUM ~2004</span>
        <span class="dot-m"><i></i>UoM 2026</span>
      </div>
      <div class="tri-row"><span class="tri-lbl">市区用地</span><div class="tri-bars"><div class="tb-u" style="width:18.5%">16.5万㎡</div><div class="tb-v" style="width:90.6%">80.6万㎡</div><div class="tb-m" style="width:100%">89.0万㎡</div></div></div>
      <div class="tri-row"><span class="tri-lbl">建筑占地</span><div class="tri-bars"><div class="tb-u" style="width:27.2%">6.72万㎡</div><div class="tb-v" style="width:79.6%">19.66万㎡</div><div class="tb-m" style="width:100%">24.71万㎡</div></div></div>
      <div class="tri-row"><span class="tri-lbl">总建面 GFA</span><div class="tri-bars"><div class="tb-u" style="width:27.5%">27.9万㎡</div><div class="tb-v" style="width:65.9%">66.8万㎡</div><div class="tb-m" style="width:100%">101.4万㎡</div></div></div>
      <div class="tri-row"><span class="tri-lbl">覆盖率/FAR</span><div class="tri-bars"><div class="tb-u" style="width:100%">40.7% · FAR 1.69</div><div class="tb-v" style="width:60.0%">24.4% · FAR 0.83</div><div class="tb-m" style="width:68.3%">27.8% · FAR 1.12</div></div></div>
    </div>

    <div class="sum-side">
      <h3><i class="bar-post"></i>合并后（2026）：南移缝合牛津路、北区活化 Sister</h3>
      <p>2004 年 10 月合并后历经 22 年逾 10 亿英镑总规改造：拆除两校 2.60 万㎡ 老化粗野主义楼宇与停车场，新建/重建 <b>24 项旗舰建筑（+6.55 万㎡ 基底）</b>——MECD 工程主楼、AMBS、石墨烯院、罗伊斯中心、图灵楼、迈克尔·史密斯楼拔地而起，彻底缝合原双校断层；原 UMIST 北区 8 公顷则移交 <b>Sister 创新区</b>转型科创城。</p>
      <div class="sum-badges"><span>UoM 84项 · 22.52万㎡基底</span><span>科研占比跃升至 25.9%</span><span>总建面突破 101.4万㎡</span></div>
    </div>
  </div>

  <div class="p1-notes">
    <div><b>严格同框对照</b> 左右两图尺寸（270×270 mm）、比例尺（1:8,000）、中心坐标（53.46807°N, 2.23152°W）与 6×6 网格（每格 360 m）完全一致，可直接左右平行定位任意地块变迁。</div>
    <div><b>双色相校界说明</b> 图 1 以<b>钴蓝实线</b>标示 UMIST 2004 校界（萨克维尔主区+格罗夫纳南延带），以<b>砖红虚线</b>标示 VUM 2004 校界，两色交叠斜线区为合并前即已共建/共享之过渡带。</div>
    <div><b>历史轮廓保真</b> 存续建筑严格复用 2026 终版 WGS84 实测轮廓实现零漂移；2004 后拆除的 UMIST 旧楼提取自官方 OS 矢量校图（配准残差 1–4 m），VUM 拆除楼依官方校图锚定真实街区重建。</div>
    <div><b>后续图版导航</b> 第 02 页为<b>横置走廊上下叠放同坐标图（1:6,000）</b>；第 03 页为<b>三校同比例独立并排平面图（1:8,000）与远端飞地分图</b>；第 04 页为三校 176 项完整建筑索引与演进台账。</div>
  </div>
  {FOOTER_HTML}
</section>"""

# Page 2: Horizontal 90-CCW Stacked Same-Frame (1:6000) + Transformation Waterfall Panel
ruler_ticks = "".join(f'<span>{m} m</span>' for m in range(0, 2401, 300))
page2_html = f"""<section class="a2-page" id="page2">
  {page_header(2, "合并前后同坐标对照 · 横置走廊上下叠放", "A2 横向原比例 · 正北朝左 (← N)", "1 : 6 000", SCALE_BAR_6000, NORTH_LEFT_SVG)}
  {LEGEND_HTML}

  <div class="p2-horiz-grid">
    <div class="p2-h-maps">
      <div class="h-block">
        <div class="h-mast">
          <div><b>图 1 · 合并前横置全廊（~2004 年：UMIST 蓝界 + VUM 红界）</b><span>正北朝左 ← N · 东朝上 · 西朝下 · 视域 2,400 × 930 m（400 × 155 mm）</span></div>
          <span class="h-badge pre">虚线框标注 2004 后拆除建筑</span>
        </div>
        <div class="h-frame">{SVG_PRE_H}</div>
      </div>

      <div class="h-ruler">
        <div class="hr-ticks">{ruler_ticks}</div>
        <div class="hr-zones">
          <span style="left:11%;width:21%;background:#DCEAF4;color:#145A8E;border-color:#145A8E">① 原 UMIST 北区 → Sister 创新区</span>
          <span style="left:36%;width:15%;background:#E6DFEE;color:#593B6E;border-color:#593B6E">② 格罗夫纳/材料 → MECD</span>
          <span style="left:51%;width:14%;background:#F5E0DD;color:#B8342A;border-color:#B8342A">③ 数学塔/停车场 → 图灵/NGI/UP</span>
          <span style="left:66%;width:18%;background:#F5E8D3;color:#8D5B14;border-color:#C7882A">④ 老四方院与医学文博核 → 延续增密</span>
        </div>
      </div>

      <div class="h-block">
        <div class="h-frame">{SVG_POST_H}</div>
        <div class="h-mast bot">
          <div><b>图 2 · 合并后横置全廊（2026 年现状：曼彻斯特大学 UoM）</b><span>与上图尺寸、比例（1:6,000）与米制坐标严格垂直对齐 · 视线垂直下移即见同地块拆建演变</span></div>
          <span class="h-badge post">实框标注合并后新建旗舰建筑</span>
        </div>
      </div>
    </div>

    <aside class="p2-h-side">
      <div class="side-card">
        <div class="sc-kicker">MERGER ESTATE WATERFALL (2004 → 2026)</div>
        <h3>合并 22 年建筑基底净变账本</h3>
        <p class="side-lead">以三校主清单实测基底（㎡）核算，合并并非简单叠加，而是“<b>拆旧建新 + 北区腾退 + 牛津路缝合加密</b>”的剧烈空间重组：</p>
        <div class="wf-list">
          <div class="wf-row base"><span>2004 双校去重净列基底</span><b>205,100 ㎡</b></div>
          <div class="wf-sub">VUM 146,750 + UMIST 70,860 − 4 项共有重叠 12,510</div>
          <div class="wf-row minus"><span>− 移交 Sister 北区旧楼（除 M80/M81）</span><b>−20,220 ㎡</b></div>
          <div class="wf-row minus"><span>− 原 UMIST 市中心旧宿舍出售转私有</span><b>−1,080 ㎡</b></div>
          <div class="wf-row minus"><span>− 原 UMIST 地块拆除（Grosvenor 等 7 项）</span><b>−10,380 ㎡</b></div>
          <div class="wf-row minus"><span>− 原 VUM 老化楼宇拆除（数学塔等 8 项）</span><b>−15,580 ㎡</b></div>
          <div class="wf-row plus"><span>+ 合并后新建与整体重建旗舰（24 项）</span><b>+65,510 ㎡</b></div>
          <div class="wf-row net"><span>2026 曼大主清单合计（84 项终版）</span><b>225,180 ㎡</b></div>
        </div>
        <div class="wf-note">注：含 Sugden 扩建（+1,700）、校外合作退出（Contact/Hillel/Schunck −3,590）及后勤增补微调，净增 +20,080 ㎡（+9.8%），全校总建面从双校合计约 94.7 万㎡ 跃升至 <b>101.4 万㎡</b>。</div>
      </div>

      <div class="side-card">
        <div class="sc-kicker">KEY PARCEL TRANSFORMATIONS</div>
        <h3>七大核心地块“拆旧换新”对照</h3>
        <table class="evo-tbl">
          <thead><tr><th>原 2004 旧址</th><th>→ 2026 现状旗舰</th><th class="r">新建基底</th></tr></thead>
          <tbody>
            <tr><td>Grosvenor/材料中心/Bowden/Ronson</td><td><b>Nancy Rothwell (MECD) + Eng B</b></td><td class="r">11,420</td></tr>
            <tr><td>VUM 旧商学院 + Precinct 天桥综合体</td><td><b>Alliance MBS + Exec + Hyatt</b></td><td class="r">12,130</td></tr>
            <tr><td>VUM 布斯东街地面大停车场</td><td><b>Alan Turing + NGI + Royce Hub</b></td><td class="r">8,200</td></tr>
            <tr><td>VUM 多佛街及 Stopford 东停车场</td><td><b>Michael Smith + Core Tech + AV Hill</b></td><td class="r">11,300</td></tr>
            <tr><td>VUM 21 层数学塔楼 + Linac 楼</td><td><b>University Place + Jean McFarlane</b></td><td class="r">4,640</td></tr>
            <tr><td>UMIST Faraday 东翼 + 公主街空地</td><td><b>Masdar GEIC + John Garside MIB</b></td><td class="r">6,190</td></tr>
            <tr><td>VUM 主食堂 + Moberly 14 层塔楼</td><td><b>Alan Gilbert Learning Commons</b></td><td class="r">1,730</td></tr>
          </tbody>
        </table>
      </div>

      <div class="side-card">
        <div class="sc-kicker">MERGER MILESTONES (2004 – 2026)</div>
        <h3>合并后校园重构关键节点</h3>
        <div class="tl-list">
          <div><b>2004.10</b><span>VUM 与 UMIST 正式合并；同期启用迈克尔·史密斯生命科学楼</span></div>
          <div><b>2005–08</b><span>爆破拆除 21 层数学塔楼与 Moberly 塔楼；建成 MIB、图灵楼、Arthur Lewis 与 University Place</span></div>
          <div><b>2009–15</b><span>落成 Alan Gilbert 学习中心、国家石墨烯研究院（NGI）及惠特沃思美术馆玻璃扩翼</span></div>
          <div><b>2015–19</b><span>拆除 Precinct 天桥综合体与旧商学院，建成 AMBS；拆 Faraday 东翼建 Masdar（GEIC）；拆 Chandos</span></div>
          <div><b>2020–24</b><span>罗伊斯中心与 £4 亿 MECD（Nancy Rothwell）投用，原 UMIST 北区 8 ha 移交 Sister 创新区</span></div>
        </div>
      </div>

      <div class="side-card compact">
        <div class="sc-kicker">SPATIAL SHIFT SUMMARY</div>
        <p class="side-lead" style="margin:0">通过横置上下叠放可直观看出：2004 年<b>曼昆高架（Mancunian Way）</b>将 UMIST 主区与 VUM 明显割裂；2026 年曼大将工科主体跨过高架南迁至 MECD，同时将牛津路东侧低效地面停车场转化为石墨烯、材料、数理与生物医学科研高地，完成从“<b>双校拼盘</b>”向“<b>世界级科教走廊</b>”的质变。</p>
      </div>
    </aside>
  </div>
  {FOOTER_HTML}
</section>"""

# Page 3: Three Standalone Same-Scale (1:8000) Side-by-Side Plans + Remote Enclaves + Comparative Tables
def cat_row_html(c):
    su = STATS["UMIST"]["by_cat"][c]
    sv = STATS["VUM"]["by_cat"][c]
    sm = STATS["UOM"]["by_cat"][c]
    fu, fv, fm = STATS["UMIST"]["fp"], STATS["VUM"]["fp"], STATS["UOM"]["fp"]
    return (
        f'<tr><td><i style="background:{CAT_META[c][0]}"></i>{CAT_META[c][2]}</td>'
        f'<td class="r">{su["n"]}</td><td class="r">{su["fp"]:,}</td><td class="r">{su["fp"]/fu*100:.1f}%</td>'
        f'<td class="r">{sv["n"]}</td><td class="r">{sv["fp"]:,}</td><td class="r">{sv["fp"]/fv*100:.1f}%</td>'
        f'<td class="r">{sm["n"]}</td><td class="r">{sm["fp"]:,}</td><td class="r"><b>{sm["fp"]/fm*100:.1f}%</b></td></tr>'
    )

cat_rows_all = "".join(cat_row_html(c) for c in CAT_ORDER)

page3_html = f"""<section class="a2-page" id="page3">
  {page_header(3, "三校同比例尺独立并排平面图与空间指标对照", "三校主图与远端飞地分图均严格统一比例", "1 : 8 000", SCALE_BAR_8000, NORTH_UP_SVG)}
  {LEGEND_HTML}

  <div class="p3-top">
    <div class="solo-card" style="width:150mm">
      <div class="solo-hd"><b style="color:#145A8E">UMIST (~2004)</b><span>1,200 × 1,920 m · 1:8,000</span></div>
      <div class="solo-box" style="width:150mm;height:240mm">{SVG_UMIST_S}</div>
      <div class="solo-cap">单址极高密理工校园（16.5 万㎡用地，建筑覆盖率 <b>40.7%</b>、容积率 <b>1.69</b>），全部 31 栋楼宇紧凑落位于北部半幅，无远端飞地。</div>
    </div>

    <div class="solo-card" style="width:175mm">
      <div class="solo-hd"><b style="color:#B8342A">维多利亚曼彻斯特大学 VUM (~2004)</b><span>1,400 × 1,920 m · 1:8,000</span></div>
      <div class="solo-box" style="width:175mm;height:240mm">{SVG_VUM_S}</div>
      <div class="solo-cap">牛津路维多利亚红砖综合大学（含远端总用地 80.6 万㎡），老四方院、图书馆、文博与医学轴线沿南部三分之二展开，北端与 UMIST 衔接。</div>
    </div>

    <div class="solo-card" style="width:195mm">
      <div class="solo-hd"><b style="color:#6B4E91">曼彻斯特大学 UoM (2026 现状)</b><span>1,560 × 1,920 m · 1:8,000</span></div>
      <div class="solo-box" style="width:195mm;height:240mm">{SVG_UOM_S}</div>
      <div class="solo-cap">合并整合后的旗舰城市走廊（市区四片区 89.0 万㎡，建面 <b>101.4 万㎡</b>）：中部工科/商学/科研全面加密，原北校区 8 公顷转入 Sister 创新区。</div>
    </div>
  </div>

  <div class="p3-bottom">
    <div class="p3-enclaves">
      <div class="enc-item">
        <div class="enc-hd"><b>远端分图 1 · 丁斯盖特</b><span>VUM→UoM · 1:8,000</span></div>
        <div class="enc-box">{SVG_R}</div>
        <div class="enc-cap">约翰·赖兰兹特藏馆（V60/M83，1,150 ㎡）：1972 年归入 VUM，距主馆西北 2.0 km。</div>
      </div>
      <div class="enc-item">
        <div class="enc-hd"><b>远端分图 2 · 法洛菲尔德</b><span>VUM→UoM · 1:8,000</span></div>
        <div class="enc-box">{SVG_A}</div>
        <div class="enc-cap">阿米蒂奇体育中心（V61/M84，2,700 ㎡）与主力学生村（28.9 万㎡），原属 VUM，距主馆东南 2.8 km。</div>
      </div>
    </div>

    <div class="p3-tbls">
      <div class="t-box">
        <div class="t-hd"><b>三校七大功能分区基底面积与占比对照（清单校有及共享主体）</b><span>单位：㎡</span></div>
        <table class="mini-tbl">
          <thead>
            <tr>
              <th rowspan="2">功能分区</th>
              <th colspan="3" class="c th-u">UMIST (~2004 · 31项)</th>
              <th colspan="3" class="c th-v">VUM (~2004 · 61项)</th>
              <th colspan="3" class="c th-m">UoM (2026 · 84项)</th>
            </tr>
            <tr>
              <th class="r">项</th><th class="r">占地</th><th class="r">占比</th>
              <th class="r">项</th><th class="r">占地</th><th class="r">占比</th>
              <th class="r">项</th><th class="r">占地</th><th class="r">占比</th>
            </tr>
          </thead>
          <tbody>
            {cat_rows_all}
            <tr class="tot">
              <td><b>清单合计</b></td>
              <td class="r"><b>31</b></td><td class="r"><b>{STATS["UMIST"]["fp"]:,}</b></td><td class="r"><b>100%</b></td>
              <td class="r"><b>61</b></td><td class="r"><b>{STATS["VUM"]["fp"]:,}</b></td><td class="r"><b>100%</b></td>
              <td class="r"><b>84</b></td><td class="r"><b>{STATS["UOM"]["fp"]:,}</b></td><td class="r"><b>100%</b></td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="t-box">
        <div class="t-hd"><b>三校宏观用地、建筑面积与空间密度总览（同口径核算）</b><span>单位：万㎡</span></div>
        <table class="mini-tbl">
          <thead><tr><th>院校与统计口径</th><th class="r">用地</th><th class="r">建筑占地</th><th class="r">总建面</th><th class="r">覆盖率</th><th class="r">容积率</th><th class="r">等效层数</th></tr></thead>
          <tbody>
            <tr><td><b style="color:#145A8E">UMIST (~2004)</b> · 单址高密理工校</td><td class="r">16.5</td><td class="r">6.72</td><td class="r">27.9</td><td class="r"><b>40.7%</b></td><td class="r"><b>1.69</b></td><td class="r">4.2 层</td></tr>
            <tr><td><b style="color:#B8342A">VUM (~2004)</b> · 牛津路+法洛菲尔德+维园</td><td class="r">80.6</td><td class="r">19.66</td><td class="r">66.8</td><td class="r">24.4%</td><td class="r">0.83</td><td class="r">3.4 层</td></tr>
            <tr><td>双校合并前去重净合计（扣 1.25 万㎡重叠）</td><td class="r">97.1</td><td class="r">25.13</td><td class="r">90.7</td><td class="r">25.9%</td><td class="r">0.93</td><td class="r">3.6 层</td></tr>
            <tr class="tot"><td><b style="color:#6B4E91">UoM (2026)</b> · 扣 Sister 8ha 终版实测</td><td class="r"><b>89.0</b></td><td class="r"><b>24.71</b></td><td class="r"><b>101.4</b></td><td class="r"><b>27.8%</b></td><td class="r"><b>1.12</b></td><td class="r"><b>4.1 层</b></td></tr>
          </tbody>
        </table>
        <div class="t-foot">UMIST 零独立文博与医学建筑、以 57.1% 学研与 28.7% 市中心高密宿舍立校；VUM 文博+医学合占 24.1%；UoM 合并重构后科研跃升至 25.9% 且总建面突破百万㎡。</div>
      </div>
    </div>
  </div>
  {FOOTER_HTML}
</section>"""

# Page 4: Complete 176-Building Three-School Index & Evolution Ledger
page4_html = f"""<section class="a2-page" id="page4">
  {page_header(4, "三校主要建筑全索引与 2004 → 2026 合并演进台账", "全集收录 UoM 84 项 · VUM 61 项 · UMIST 31 项", "共 176 项", SCALE_BAR_8000, NORTH_UP_SVG)}

  <div class="p4-badge-bar">
    <span><b>建筑演进状态徽章说明：</b></span>
    <span><i class="ix-st st-v">V</i>原 VUM 存续</span>
    <span><i class="ix-st st-u">U</i>原 UMIST 存续</span>
    <span><i class="ix-st st-shr">共</i>双校共建存续</span>
    <span><i class="ix-st st-new">新</i>2004 合并后新建/重建</span>
    <span><i class="ix-st st-sis">旧</i>划转 Sister 创新区</span>
    <span class="sep-bar">|</span>
    <span><i class="ix-st st-keep">存</i>2004→2026 原址存续</span>
    <span><i class="ix-st st-mod">改</i>更名/扩建/转型</span>
    <span><i class="ix-st st-dem">拆</i>已拆除或部分拆除</span>
    <span><i class="ix-st st-sis">转</i>空置移交 Sister</span>
    <span><i class="ix-st st-out">退</i>出售/退出主校清单</span>
  </div>

  <div class="p4-indices">
    <div class="p4-col-grp uom-grp">
      <div class="ix-hd"><b style="color:#6B4E91">一、曼彻斯特大学 UoM (2026 现状 · 84 项，沿用终版实测)</b><span>编号 · 名称 · 基底(㎡) · 来源 · 网格</span></div>
      <div class="ix-grid-3">{make_index_cols(UOM_ITEMS, 3, "#6B4E91")}</div>
    </div>

    <div class="p4-col-grp pre-grp">
      <div class="ix-hd"><b style="color:#B8342A">二、维多利亚曼大 VUM (~2004 · 61 项，依官方 victoria.pdf)</b><span>编号 · 名称 · 基底(㎡) · 去向 · 网格</span></div>
      <div class="ix-grid-2">{make_index_cols(VUM_ITEMS, 2, "#B8342A")}</div>
    </div>

    <div class="p4-col-grp umist-grp">
      <div class="ix-hd"><b style="color:#145A8E">三、UMIST (~2004 · 31 项)</b><span>编号·名称·基底·去向·网格</span></div>
      <div class="ix-grid-1">{make_index_cols(UMIST_ITEMS, 1, "#145A8E")}</div>
    </div>
  </div>

  <div class="p4-foot-notes">
    <div><b>口径与透明说明</b> ① VUM 与 UMIST 官方 2004 校图共同标注的 4 项交界设施（材料科学中心 V52/U26、水上中心 V59/U29、克劳福德楼与联邦讲堂 V33+V55/U31，合计 12,510 ㎡）在两校独立清单中均如实列载以保持各校校图完整，而在双校合并前净合计中严格去重扣减。② VUM 校图所列 NHS 曼彻斯特皇家医院/眼科/圣玛丽医院（#59–61/#69）、曼城科技园（#31）及布斯东街多层停车楼（#66，3,545 ㎡）按与 2026 曼大终版完全一致之原则作周边合作/基础设施表达，不计入校有主体面积。③ 网格坐标严格对应第 01 页 1:8,000 主图 6×6 网格（A–F / 1–6，每格 360 m）。</div>
  </div>
  {FOOTER_HTML}
</section>"""

A2_CSS = """
@page { size: 594mm 420mm; margin: 0; }
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { background: #F5F2EB; color: #1C2A35; font-family: "PingFang SC", "Hiragino Sans GB", "Avenir Next", -apple-system, sans-serif; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.a2-page {
  width: 594mm; height: 420mm;
  padding: 10mm 15mm 8.5mm;
  background: #F6F3EC;
  display: flex; flex-direction: column; justify-content: space-between;
  page-break-after: always; overflow: hidden;
}
.a2-page:last-child { page-break-after: auto; }

.p-hd { display: flex; justify-content: space-between; align-items: flex-end; padding-bottom: 3.0mm; border-bottom: 0.55mm solid #1C2A35; }
.p-kicker { font-family: "Avenir Next", sans-serif; font-size: 2.65mm; letter-spacing: 0.42mm; font-weight: 700; color: #145A8E; margin-bottom: 1.2mm; }
.p-title-row { display: flex; align-items: baseline; gap: 4mm; }
.p-title-row h1 { font-family: "Songti SC", "STSong", "PingFang SC", serif; font-size: 8.6mm; font-weight: 700; line-height: 1.05; letter-spacing: 0.25mm; }
.p-vrule { width: 0.35mm; height: 6.2mm; background: #B8B1A3; display: inline-block; align-self: center; }
.p-schools { font-size: 4.1mm; font-weight: 600; color: #455B6A; }
.p-hd-r { display: flex; align-items: center; gap: 4.2mm; }
.p-scale-lbl { text-align: right; line-height: 1.15; }
.p-scale-lbl span { display: block; font-size: 2.4mm; color: #6C7D87; }
.p-scale-lbl b { font-family: "Avenir Next", sans-serif; font-size: 5.2mm; font-weight: 700; letter-spacing: 0.2mm; }
.p-num { font-family: "Avenir Next", sans-serif; display: flex; align-items: baseline; gap: 0.9mm; }
.p-num b { font-size: 7.2mm; font-weight: 700; color: #6B4E91; }
.p-num span { font-size: 3.3mm; color: #6C7D87; }

.p-legend { display: flex; justify-content: space-between; align-items: center; padding: 2.1mm 0 1.8mm; border-bottom: 0.25mm solid #CFC8BA; font-size: 2.75mm; }
.p-leg-l, .p-leg-r { display: flex; align-items: center; gap: 4.6mm; }
.p-leg-l span, .p-leg-r span { display: inline-flex; align-items: center; gap: 1.4mm; color: #455B6A; }
.p-leg-l b { color: #1C2A35; font-weight: 700; }
.p-legend i { width: 3.4mm; height: 3.4mm; border-radius: 0.55mm; display: inline-block; }
.p-legend i.ht { background: repeating-linear-gradient(-45deg, #2E5E99, #2E5E99 0.7mm, #FAF8F2 0.7mm, #FAF8F2 1.4mm); border: 0.25mm solid #1C3D66; }
.p-legend b.b-umist { width: 5.5mm; height: 0; border-top: 0.95mm solid #145A8E; display: inline-block; }
.p-legend b.b-vum { width: 5.5mm; height: 0; border-top: 0.95mm dashed #B8342A; display: inline-block; }
.p-legend b.b-uom { width: 5.5mm; height: 0; border-top: 0.95mm dashed #6B4E91; display: inline-block; }
.p-legend b.b-sis { width: 5.5mm; height: 0; border-top: 0.85mm dashed #7A6A55; display: inline-block; }

/* PAGE 1: NORTH-UP SIDE BY SIDE */
.p-maps-2 { display: flex; justify-content: space-between; align-items: flex-start; margin-top: 2.2mm; }
.p-map-col { width: 277.2mm; }
.p-mast { display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 1.3mm; padding: 0 3.6mm; }
.p-mast h2 { font-family: "Songti SC", "STSong", "PingFang SC", serif; font-size: 5.4mm; font-weight: 700; display: inline; margin-right: 2.2mm; }
.p-mast em { font-family: "Baskerville", "Georgia", serif; font-size: 3.2mm; color: #6C7D87; }
.tag-pre { font-size: 2.85mm; font-weight: 700; color: #145A8E; }
.tag-post { font-size: 2.85mm; font-weight: 700; color: #6B4E91; }
.p-frame-wrap { display: flex; flex-direction: column; align-items: center; }
.ticks-x { width: 270mm; display: grid; grid-template-columns: repeat(6, 1fr); text-align: center; font-family: "Avenir Next", sans-serif; font-size: 2.45mm; font-weight: 600; color: #6C7D87; line-height: 3.2mm; }
.frame-mid { display: flex; align-items: stretch; }
.ticks-y { width: 3.6mm; height: 270mm; display: grid; grid-template-rows: repeat(6, 1fr); align-items: center; text-align: center; font-family: "Avenir Next", sans-serif; font-size: 2.45mm; font-weight: 600; color: #6C7D87; }
.map-box-main { width: 270mm; height: 270mm; border: 0.35mm solid #9BA9AD; background: #EAE6DC; overflow: hidden; }
.map-box-main svg { width: 100%; height: 100%; display: block; font-family: "PingFang SC", "Hiragino Sans GB", "Avenir Next", sans-serif; }

.p1-summary { display: grid; grid-template-columns: 1fr 182mm 1fr; gap: 5.5mm; margin-top: 2.8mm; padding: 2.8mm 0 2.5mm; border-top: 0.3mm solid #C5BEB0; border-bottom: 0.25mm solid #D3CCC0; }
.sum-side h3 { font-size: 3.7mm; font-weight: 700; display: flex; align-items: center; gap: 2mm; margin-bottom: 1.4mm; }
.sum-side i.bar-pre { width: 1.3mm; height: 4.0mm; background: linear-gradient(180deg, #145A8E 50%, #B8342A 50%); display: inline-block; }
.sum-side i.bar-post { width: 1.3mm; height: 4.0mm; background: #6B4E91; display: inline-block; }
.sum-side p { font-size: 2.7mm; color: #455B6A; line-height: 1.48; }
.sum-badges { display: flex; gap: 2.2mm; margin-top: 2.0mm; flex-wrap: wrap; }
.sum-badges span { background: #ECE8DE; border: 0.2mm solid #C9C1B3; border-radius: 0.8mm; padding: 0.5mm 2.0mm; font-size: 2.45mm; font-weight: 600; color: #2F4350; }

.sum-center { background: #FCFBF7; border: 0.28mm solid #CCC4B6; border-radius: 1.5mm; padding: 2.2mm 4.0mm; display: flex; flex-direction: column; justify-content: space-between; }
.sc-hd { display: flex; justify-content: center; gap: 6mm; font-size: 2.55mm; font-weight: 700; margin-bottom: 1.4mm; }
.sc-hd span { display: inline-flex; align-items: center; gap: 1.2mm; }
.sc-hd i { width: 2.4mm; height: 2.4mm; border-radius: 0.4mm; display: inline-block; }
.dot-u { color: #145A8E; } .dot-u i { background: #145A8E; }
.dot-v { color: #B8342A; } .dot-v i { background: #B8342A; }
.dot-m { color: #6B4E91; } .dot-m i { background: #6B4E91; }
.tri-row { display: grid; grid-template-columns: 20mm 1fr; align-items: center; gap: 2.5mm; margin: 0.9mm 0; }
.tri-lbl { font-size: 2.55mm; font-weight: 700; color: #455B6A; text-align: right; }
.tri-bars { display: flex; flex-direction: column; gap: 0.65mm; }
.tri-bars > div { height: 2.75mm; border-radius: 0.6mm; color: #FFFFFF; font-family: "Avenir Next", "PingFang SC", sans-serif; font-size: 2.05mm; font-weight: 700; line-height: 2.75mm; padding: 0 1.6mm; white-space: nowrap; }
.tb-u { background: #1E6EA6; min-width: 22mm; }
.tb-v { background: #C2453A; min-width: 24mm; }
.tb-m { background: #6B4E91; }

.p1-notes { display: grid; grid-template-columns: repeat(4, 1fr); gap: 4.8mm; padding: 1.8mm 0 1.2mm; font-size: 2.45mm; color: #546875; line-height: 1.45; }
.p1-notes b { color: #1C2A35; }

/* PAGE 2: HORIZONTAL STACKED */
.p2-horiz-grid { display: grid; grid-template-columns: 400mm 1fr; gap: 6mm; flex: 1; margin-top: 2.4mm; align-items: start; }
.p2-h-maps { display: flex; flex-direction: column; gap: 1.8mm; }
.h-block { display: flex; flex-direction: column; }
.h-mast { display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 1.1mm; }
.h-mast.bot { margin-bottom: 0; margin-top: 1.1mm; }
.h-mast b { font-size: 3.6mm; color: #1C2A35; margin-right: 2.5mm; }
.h-mast span { font-size: 2.5mm; color: #5B6E7A; }
.h-badge { font-size: 2.35mm; font-weight: 700; padding: 0.4mm 2.0mm; border-radius: 0.8mm; }
.h-badge.pre { background: #F5E0DD; color: #9E2A20; border: 0.25mm dashed #B8342A; }
.h-badge.post { background: #EDE7F4; color: #543778; border: 0.25mm solid #6B4E91; }
.h-frame { width: 400mm; height: 155mm; border: 0.35mm solid #8D9BA0; background: #EAE6DC; overflow: hidden; }
.h-frame svg { width: 100%; height: 100%; display: block; font-family: "PingFang SC", "Hiragino Sans GB", "Avenir Next", sans-serif; }

.h-ruler { width: 400mm; height: 13.5mm; display: flex; flex-direction: column; justify-content: center; gap: 1.2mm; padding: 0.8mm 0; }
.hr-ticks { display: flex; justify-content: space-between; font-family: "Avenir Next", sans-serif; font-size: 2.25mm; font-weight: 700; color: #5B6E7A; border-top: 0.25mm solid #9BA9AD; border-bottom: 0.25mm solid #9BA9AD; padding: 0.5mm 0; background: #EFECE3; }
.hr-zones { position: relative; height: 5.4mm; }
.hr-zones span { position: absolute; top: 0; height: 5.2mm; line-height: 4.8mm; text-align: center; font-size: 2.3mm; font-weight: 700; border: 0.25mm solid; border-radius: 0.8mm; white-space: nowrap; overflow: hidden; }

.p2-h-side { display: flex; flex-direction: column; gap: 3.0mm; height: 344mm; justify-content: space-between; }
.tl-list { display: flex; flex-direction: column; gap: 1.4mm; font-size: 2.38mm; color: #3A4E5C; line-height: 1.38; }
.tl-list > div { display: grid; grid-template-columns: 14.5mm 1fr; gap: 2mm; align-items: baseline; }
.tl-list b { font-family: "Avenir Next", sans-serif; color: #145A8E; font-weight: 700; }
.side-card { background: #FCFBF7; border: 0.28mm solid #CCC4B6; border-radius: 1.5mm; padding: 3.2mm 3.8mm; }
.sc-kicker { font-family: "Avenir Next", sans-serif; font-size: 2.2mm; letter-spacing: 0.35mm; font-weight: 700; color: #145A8E; margin-bottom: 0.8mm; }
.side-card h3 { font-family: "Songti SC", "STSong", serif; font-size: 4.2mm; margin-bottom: 1.5mm; color: #1C2A35; }
.side-lead { font-size: 2.55mm; color: #455B6A; line-height: 1.48; margin-bottom: 2.0mm; }
.wf-list { display: flex; flex-direction: column; gap: 1.1mm; font-size: 2.55mm; font-variant-numeric: tabular-nums; }
.wf-row { display: flex; justify-content: space-between; padding: 1.1mm 2.0mm; border-radius: 0.7mm; }
.wf-row.base { background: #EAE6DC; font-weight: 700; color: #1C2A35; }
.wf-sub { font-size: 2.2mm; color: #6C7D87; padding-left: 2mm; margin-top: -0.6mm; }
.wf-row.minus { background: #FBF1EF; color: #8E2C22; border-left: 0.9mm solid #C44D40; }
.wf-row.plus { background: #EDF7F4; color: #0F594F; border-left: 0.9mm solid #1D7E76; font-weight: 700; }
.wf-row.net { background: #EDE7F4; color: #4B306E; border: 0.3mm solid #6B4E91; font-weight: 700; margin-top: 0.6mm; }
.wf-note { font-size: 2.25mm; color: #5F717E; line-height: 1.42; margin-top: 2.0mm; border-top: 0.2mm solid #DDD6C8; padding-top: 1.5mm; }

.evo-tbl { width: 100%; border-collapse: collapse; font-size: 2.35mm; font-variant-numeric: tabular-nums; }
.evo-tbl th { background: #ECE8DE; border-top: 0.3mm solid #1C2A35; border-bottom: 0.25mm solid #B8B1A3; padding: 1.1mm 1.3mm; text-align: left; }
.evo-tbl td { border-bottom: 0.18mm solid #E3DDD0; padding: 1.1mm 1.3mm; color: #364A57; line-height: 1.3; }
.evo-tbl .r { text-align: right; font-weight: 700; color: #1D7E76; }

/* PAGE 3: THREE STANDALONE SAME-SCALE PLANS */
.p3-top { display: flex; justify-content: space-between; align-items: flex-start; margin-top: 2.4mm; }
.solo-card { display: flex; flex-direction: column; }
.solo-hd { display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 1.2mm; }
.solo-hd b { font-family: "Songti SC", "STSong", serif; font-size: 4.3mm; }
.solo-hd span { font-family: "Avenir Next", sans-serif; font-size: 2.4mm; color: #6C7D87; font-weight: 600; }
.solo-box { border: 0.35mm solid #9BA9AD; background: #EAE6DC; overflow: hidden; }
.solo-box svg { width: 100%; height: 100%; display: block; font-family: "PingFang SC", "Hiragino Sans GB", "Avenir Next", sans-serif; }
.solo-cap { font-size: 2.45mm; color: #4B5D69; line-height: 1.42; margin-top: 1.2mm; }

.p3-bottom { display: grid; grid-template-columns: 184mm 1fr; gap: 6mm; margin-top: 2.8mm; padding-top: 2.5mm; border-top: 0.3mm solid #C5BEB0; align-items: start; }
.p3-enclaves { display: grid; grid-template-columns: 1fr 1fr; gap: 4mm; }
.enc-hd { display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 1.0mm; }
.enc-hd b { font-size: 3.1mm; color: #1C2A35; }
.enc-hd span { font-family: "Avenir Next", sans-serif; font-size: 2.25mm; color: #6C7D87; }
.enc-box { width: 90mm; height: 74mm; border: 0.3mm solid #9BA9AD; background: #EAE6DC; overflow: hidden; }
.enc-box svg { width: 100%; height: 100%; display: block; }
.enc-cap { font-size: 2.25mm; color: #516470; line-height: 1.38; margin-top: 1.0mm; }

.p3-tbls { display: grid; grid-template-columns: 1.15fr 0.95fr; gap: 5.5mm; }
.t-hd { display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 1.2mm; }
.t-hd b { font-size: 3.45mm; }
.t-hd span { font-size: 2.35mm; color: #6C7D87; }
.mini-tbl { width: 100%; border-collapse: collapse; font-size: 2.45mm; font-variant-numeric: tabular-nums; background: #FCFBF7; }
.mini-tbl th { background: #ECE8DE; border-top: 0.32mm solid #1C2A35; border-bottom: 0.22mm solid #B8B1A3; padding: 1.05mm 1.3mm; text-align: left; font-weight: 700; color: #2A3D4A; }
.mini-tbl th.c { text-align: center; }
.mini-tbl th.th-u { background: #E3EFF7; color: #145A8E; }
.mini-tbl th.th-v { background: #F8E5E2; color: #A62B22; }
.mini-tbl th.th-m { background: #EDE7F4; color: #563B7A; }
.mini-tbl td { border-bottom: 0.16mm solid #E3DDD0; padding: 0.95mm 1.3mm; color: #364A57; }
.mini-tbl tr.tot td { background: #F2EFE7; border-top: 0.25mm solid #B8B1A3; border-bottom: 0.32mm solid #8E999E; color: #1C2A35; }
.mini-tbl .r { text-align: right; }
.mini-tbl i { width: 2.3mm; height: 2.3mm; border-radius: 0.35mm; display: inline-block; vertical-align: -0.25mm; margin-right: 1.0mm; }
.t-foot { font-size: 2.3mm; color: #5F717E; margin-top: 1.5mm; line-height: 1.45; }

/* PAGE 4: COMPLETE 176-BUILDING INDEX */
.p4-badge-bar { display: flex; align-items: center; gap: 4.5mm; padding: 2.0mm 0; border-bottom: 0.25mm solid #CFC8BA; font-size: 2.55mm; color: #455B6A; }
.p4-badge-bar > span { display: inline-flex; align-items: center; gap: 1.2mm; }
.sep-bar { color: #B8B1A3; }
.p4-indices { display: grid; grid-template-columns: 3fr 2fr 1.04fr; gap: 5.5mm; flex: 1; margin-top: 2.8mm; }
.ix-hd { display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 1.5mm; white-space: nowrap; gap: 2mm; }
.ix-hd b { font-size: 3.35mm; }
.ix-hd span { font-size: 2.15mm; color: #6C7D87; }
.ix-grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 3.0mm; }
.ix-grid-2 { display: grid; grid-template-columns: repeat(2, 1fr); gap: 3.0mm; }
.ix-grid-1 { display: grid; grid-template-columns: 1fr; }
.ix-col { border-top: 0.45mm solid; padding-top: 1.0mm; }
.ix-row { display: flex; align-items: center; gap: 1.1mm; font-size: 2.38mm; line-height: 9.8mm; height: 9.8mm; color: #243642; border-bottom: 0.14mm solid #EAE4D8; }
.ix-row.sep { border-top: 0.24mm solid #C5BEB0; }
.ix-sw { width: 2.1mm; height: 2.1mm; border-radius: 0.35mm; flex: none; }
.ix-id { font-family: "Avenir Next", sans-serif; font-weight: 700; color: #5F717E; width: 6.2mm; flex: none; font-size: 2.25mm; }
.ix-nm { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.ix-ar { font-family: "Avenir Next", sans-serif; font-variant-numeric: tabular-nums; color: #546875; font-size: 2.15mm; width: 9.5mm; text-align: right; flex: none; }
.ix-st { display: inline-flex; align-items: center; justify-content: center; width: 3.8mm; height: 3.8mm; border-radius: 0.55mm; font-size: 2.0mm; font-weight: 700; flex: none; }
.st-v { background: #F8E5E2; color: #A62B22; }
.st-u { background: #E3EFF7; color: #145A8E; }
.st-shr { background: #EFE6F4; color: #5B387A; }
.st-new { background: #DCF2EE; color: #0E6056; }
.st-sis { background: #EDE6DA; color: #6B5842; }
.st-keep { background: #E5F0E3; color: #2F6029; }
.st-mod { background: #F7ECDA; color: #8A5812; }
.st-dem { background: #FADCD9; color: #A62317; }
.st-out { background: #E6E7E8; color: #59646B; }
.ix-cl { font-family: "Avenir Next", "PingFang SC", sans-serif; font-weight: 700; color: #145A8E; width: 7.2mm; text-align: right; flex: none; font-size: 2.15mm; }

.p4-foot-notes { font-size: 2.4mm; color: #546875; line-height: 1.48; padding: 2.2mm 0 1.4mm; border-top: 0.25mm solid #CFC8BA; }
.p4-foot-notes b { color: #1C2A35; margin-right: 1.5mm; }

.p-ft { display: flex; justify-content: space-between; align-items: center; padding-top: 1.6mm; border-top: 0.25mm solid #C5BEB0; font-size: 2.35mm; color: #6C7D87; }
.p-ft b { color: #1C2A35; margin-right: 1.4mm; }
"""

A2_HTML = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>曼彻斯特大学与原 VUM / UMIST · 校园平面与合并演进专题图集</title>
<style>{A2_CSS}</style>
</head>
<body>
{page1_html}
{page2_html}
{page3_html}
{page4_html}
</body>
</html>"""

a2_html_path = f"{WORK}/a2_atlas_4p.html"
open(a2_html_path, "w", encoding="utf-8").write(A2_HTML)
print(f"1. Saved 4-page A2 print HTML: {a2_html_path}")

# Render 4-page A2 Vector PDF via Chrome headless
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
pdf_out = os.path.join(OUT_DIR, "曼大与原VUM_UMIST校园平面地图对比_终版.pdf")
subprocess.run([
    CHROME, "--headless=new", "--disable-gpu", "--no-sandbox",
    "--user-data-dir=/tmp/chrome_man_merger_pdf",
    "--print-to-pdf-no-header",
    f"--print-to-pdf={pdf_out}",
    f"file://{a2_html_path}",
], check=True, capture_output=True)
print(f"2. Rendered 4-page A2 PDF: {pdf_out} ({os.path.getsize(pdf_out):,} bytes)")

# Render 4 crisp 4K PNGs via Ghostscript (180 dpi = 4210 x 2976 px!)
PNG_NAMES = [
    (1, "曼大与原VUM_UMIST_01_正北并列同坐标对照.png"),
    (2, "曼大与原VUM_UMIST_02_横置叠放同坐标变迁.png"),
    (3, "曼大与原VUM_UMIST_03_三校同比例独立并排.png"),
    (4, "曼大与原VUM_UMIST_04_三校全建筑索引与演进.png"),
]
for pno, fn in PNG_NAMES:
    dest = os.path.join(OUT_DIR, fn)
    subprocess.run([
        "/usr/local/bin/gs", "-q", "-dSAFER", "-dBATCH", "-dNOPAUSE",
        "-sDEVICE=png16m", "-r180", "-dTextAlphaBits=4", "-dGraphicsAlphaBits=4",
        f"-dFirstPage={pno}", f"-dLastPage={pno}",
        f"-sOutputFile={dest}", pdf_out,
    ], check=True)
    print(f"   Rendered Plate 0{pno} 4K PNG: {fn} ({os.path.getsize(dest):,} bytes)")

# ------------------------------------------------------------------------------
# BUILD INTERACTIVE MULTI-VIEW WEB ATLAS HTML
# ------------------------------------------------------------------------------
ALL_ITEMS_JS = json.dumps(UOM_ITEMS + VUM_ITEMS + UMIST_ITEMS, ensure_ascii=False)

PAIRS_JS = json.dumps([
    {"label": "MECD ← Grosvenor & 材料中心", "pre": "U26", "post": "M08"},
    {"label": "Alliance MBS ← 旧商学院 & Precinct", "pre": "V02", "post": "M12"},
    {"label": "University Place ← 21层数学塔楼", "pre": "V37", "post": "M18"},
    {"label": "Alan Gilbert LC ← 主食堂 & Moberly", "pre": "V20", "post": "M43"},
    {"label": "Masdar GEIC ← Faraday 化学东翼", "pre": "U20", "post": "M05"},
    {"label": "Arthur Lewis ← Tuer 后勤站", "pre": "V04", "post": "M17"},
    {"label": "Jean McFarlane ← Linac 加速器楼", "pre": "V38", "post": "M71"},
    {"label": "Alan Turing / NGI ← 布斯东街停车场", "pre": "V36", "post": "M27"},
    {"label": "Sister 创新区 ← UMIST 主楼/Renold", "pre": "U01", "post": "M80"},
    {"label": "McDougall 转型：体育馆 → 礼拜中心", "pre": "V18", "post": "M70"},
], ensure_ascii=False)

INTERACTIVE_HTML = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>曼彻斯特大学与原 VUM / UMIST 校园平面与合并演进交互图集</title>
<style>
:root {{
  --paper:#F6F3EC; --card:#FCFBF7; --surf:#EFECE3; --ink:#1C2A35; --sub:#4B5D69; --muted:#6C7D87;
  --rule:#D3CCC0; --uom:#6B4E91; --vum:#B8342A; --umist:#145A8E; --sis:#7A6A55;
}}
* {{ box-sizing:border-box; }}
html,body {{ margin:0; background:var(--paper); color:var(--ink); font:14px/1.55 "PingFang SC","Hiragino Sans GB","Avenir Next",-apple-system,sans-serif; }}
h1,h2,h3,p {{ margin:0; }}
button,input,select {{ font:inherit; color:inherit; }}

.topbar {{ background:#182834; color:#F6F3EC; padding:16px 26px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:14px; border-bottom:3px solid var(--uom); }}
.tb-kicker {{ font-size:11px; letter-spacing:1.4px; text-transform:uppercase; color:#9BC4DE; font-weight:700; }}
.topbar h1 {{ font-family:"Songti SC","STSong",serif; font-size:24px; font-weight:700; margin-top:2px; }}
.tb-sub {{ font-size:12.5px; color:#C2D0DA; margin-top:2px; }}
.tb-kpis {{ display:flex; gap:10px; flex-wrap:wrap; }}
.kpi {{ background:rgba(255,255,255,0.08); border:1px solid rgba(255,255,255,0.16); border-radius:8px; padding:7px 12px; min-width:128px; }}
.kpi small {{ display:block; font-size:10.5px; color:#B5C6D2; }}
.kpi b {{ font-size:15px; font-weight:700; }}
.kpi.u b {{ color:#7EC4F2; }} .kpi.v b {{ color:#F59B92; }} .kpi.m b {{ color:#D1B4F5; }}

.controls {{ position:sticky; top:0; z-index:40; background:rgba(246,243,236,0.96); backdrop-filter:blur(8px); border-bottom:1px solid var(--rule); padding:10px 24px; display:flex; flex-direction:column; gap:8px; }}
.ctrl-row {{ display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:8px; }}
.tabs {{ display:flex; gap:6px; flex-wrap:wrap; }}
.tab {{ border:1px solid var(--rule); background:var(--card); padding:6px 13px; border-radius:7px; cursor:pointer; font-weight:600; font-size:13px; transition:all .15s; }}
.tab:hover {{ border-color:#8A9AA4; }}
.tab.active {{ background:#1C2A35; color:#FAF8F2; border-color:#1C2A35; }}

.cat-pills {{ display:flex; gap:5px; flex-wrap:wrap; align-items:center; }}
.cat-pill {{ display:inline-flex; align-items:center; gap:5px; border:1px solid var(--rule); background:var(--card); padding:4px 9px; border-radius:99px; font-size:12px; cursor:pointer; font-weight:600; }}
.cat-pill i {{ width:10px; height:10px; border-radius:2px; display:inline-block; }}
.cat-pill.off {{ opacity:0.35; text-decoration:line-through; }}
.btn-sm {{ border:1px solid var(--rule); background:var(--card); padding:4px 10px; border-radius:6px; font-size:12px; cursor:pointer; font-weight:600; }}
.btn-sm:hover {{ background:var(--surf); }}
.btn-sm.on {{ background:#145A8E; color:#fff; border-color:#145A8E; }}

.pair-strip {{ display:flex; gap:6px; flex-wrap:wrap; align-items:center; }}
.pair-strip label {{ font-size:12px; font-weight:700; color:var(--sub); margin-right:4px; }}
.pair-chip {{ border:1px solid #CFC6B7; background:#FFFDF9; padding:3px 9px; border-radius:5px; font-size:11.5px; cursor:pointer; transition:all .15s; }}
.pair-chip:hover,.pair-chip.active {{ background:#6B4E91; color:#fff; border-color:#6B4E91; }}

.stage {{ padding:18px 24px 32px; max-width:1760px; margin:0 auto; }}
.view-pane {{ display:none; }}
.view-pane.active {{ display:block; }}

/* Dual North-Up Pane */
.dual-north {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; }}
.map-card {{ background:var(--card); border:1px solid var(--rule); border-radius:10px; overflow:hidden; box-shadow:0 6px 20px rgba(24,38,48,0.06); }}
.mc-hd {{ padding:10px 14px; border-bottom:1px solid var(--rule); display:flex; justify-content:space-between; align-items:center; background:#F9F7F1; }}
.mc-hd b {{ font-size:15px; }}
.mc-hd span {{ font-size:12px; color:var(--sub); }}
.viewport {{ position:relative; width:100%; aspect-ratio:1/1; overflow:hidden; background:#EAE6DC; cursor:grab; user-select:none; }}
.viewport:active {{ cursor:grabbing; }}
.viewport.horiz {{ aspect-ratio:2400/930; }}
.viewport.solo {{ aspect-ratio:1400/1920; }}
.viewport svg {{ width:100%; height:100%; display:block; transform-origin:0 0; }}
.zoom-tools {{ position:absolute; right:10px; top:10px; z-index:10; display:flex; flex-direction:column; gap:4px; }}
.zoom-tools button {{ width:30px; height:30px; border-radius:6px; border:1px solid #B7B0A1; background:rgba(252,251,247,0.94); font-weight:700; cursor:pointer; font-size:15px; }}
.zoom-tools button:hover {{ background:#1C2A35; color:#fff; }}

/* Stacked Horizontal Pane */
.stack-horiz {{ display:flex; flex-direction:column; gap:10px; }}
.ruler-bar {{ background:#EFECE3; border:1px solid var(--rule); border-radius:8px; padding:6px 14px; display:flex; justify-content:space-between; font-size:11.5px; font-weight:700; color:var(--sub); }}

/* Curtain Slider Overlay */
.curtain-wrap {{ position:relative; max-width:960px; margin:0 auto; background:var(--card); border:1px solid var(--rule); border-radius:10px; overflow:hidden; box-shadow:0 8px 26px rgba(24,38,48,0.09); }}
.curtain-ctrl {{ padding:10px 16px; background:#F9F7F1; border-bottom:1px solid var(--rule); display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:10px; }}
.curtain-stage {{ position:relative; width:100%; aspect-ratio:1/1; overflow:hidden; background:#EAE6DC; }}
.curtain-layer {{ position:absolute; inset:0; }}
.curtain-layer svg {{ width:100%; height:100%; display:block; }}
#curtainTop {{ clip-path:inset(0 50% 0 0); }}
#curtainHandle {{ position:absolute; top:0; bottom:0; left:50%; width:3px; background:#1C2A35; z-index:15; cursor:ew-resize; }}
#curtainHandle::after {{ content:"◀ 2004 | 2026 ▶"; position:absolute; top:50%; left:50%; transform:translate(-50%,-50%); background:#1C2A35; color:#fff; padding:4px 10px; border-radius:99px; font-size:11.5px; font-weight:700; white-space:nowrap; box-shadow:0 4px 14px rgba(0,0,0,0.28); }}

/* Three-School Standalone Grid */
.solo-grid {{ display:grid; grid-template-columns:120fr 140fr 156fr; gap:12px; }}
.enclave-grid {{ display:grid; grid-template-columns:1fr 1fr; gap:14px; margin-top:16px; }}
.enc-vp {{ aspect-ratio:896/768; background:#EAE6DC; overflow:hidden; }}
.enc-vp svg {{ width:100%; height:100%; display:block; }}

/* Inspector Drawer */
.inspector {{ position:fixed; right:20px; bottom:20px; width:360px; max-width:calc(100vw - 40px); background:var(--card); border:1px solid #B4AC9E; border-radius:10px; box-shadow:0 12px 34px rgba(20,35,45,0.18); padding:14px 16px; z-index:60; display:none; }}
.inspector.open {{ display:block; }}
.ins-top {{ display:flex; justify-content:space-between; align-items:flex-start; gap:8px; margin-bottom:8px; }}
.ins-badge {{ display:inline-block; padding:2px 7px; border-radius:4px; font-size:11px; font-weight:700; color:#fff; margin-bottom:4px; }}
.ins-close {{ border:none; background:transparent; font-size:18px; cursor:pointer; color:var(--muted); }}
.ins-meta {{ display:grid; grid-template-columns:1fr 1fr; gap:6px; background:var(--surf); padding:8px 10px; border-radius:7px; font-size:12px; margin:8px 0; }}
.ins-meta b {{ display:block; font-size:13.5px; color:var(--ink); }}
.ins-evo {{ font-size:12px; background:#F4F0FA; border-left:3px solid var(--uom); padding:7px 9px; border-radius:4px; color:#3B2757; margin-top:8px; }}

/* Building Highlight Pulse */
.building {{ cursor:pointer; transition:opacity .15s, filter .15s; }}
.building.dim {{ opacity:0.14; }}
.building.hl path {{ stroke:#FFCC00 !important; stroke-width:5.5 !important; filter:drop-shadow(0 0 8px rgba(255,196,0,0.85)); }}
body.hide-bnds .campus-boundaries, body.hide-bnds .zone-vum-fill, body.hide-bnds .zone-umist-fill, body.hide-bnds .zone-joint-fill, body.hide-bnds .zone-uom-fill, body.hide-bnds .zone-sister-fill {{ display:none; }}

/* Inventory Table Section */
.tbl-sec {{ margin-top:26px; background:var(--card); border:1px solid var(--rule); border-radius:10px; padding:16px 18px; }}
.tbl-bar {{ display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:12px; }}
.tbl-bar input,.tbl-bar select {{ border:1px solid var(--rule); background:#fff; padding:6px 10px; border-radius:6px; font-size:13px; }}
.data-tbl {{ width:100%; border-collapse:collapse; font-size:12.5px; font-variant-numeric:tabular-nums; }}
.data-tbl th {{ background:#ECE8DE; border-top:2px solid #1C2A35; border-bottom:1px solid #B8B1A3; padding:8px 9px; text-align:left; position:sticky; top:0; }}
.data-tbl td {{ border-bottom:1px solid #E5DFD2; padding:7px 9px; vertical-align:top; }}
.data-tbl tr:hover {{ background:#F7F3EA; cursor:pointer; }}
.data-tbl .r {{ text-align:right; white-space:nowrap; }}
.sc-tag {{ display:inline-block; padding:2px 6px; border-radius:4px; font-size:11px; font-weight:700; color:#fff; }}
.sc-UOM {{ background:var(--uom); }} .sc-VUM {{ background:var(--vum); }} .sc-UMIST {{ background:var(--umist); }}
.tbl-scroll {{ max-height:540px; overflow:auto; border:1px solid #E3DDD0; border-radius:6px; }}

@media (max-width:1100px) {{
  .dual-north,.solo-grid,.enclave-grid {{ grid-template-columns:1fr; }}
}}
</style>
</head>
<body>
<header class="topbar">
  <div>
    <div class="tb-kicker">COMPARATIVE CAMPUS ATLAS · SAME-SCALE HISTORICAL EVOLUTION</div>
    <h1>曼彻斯特大学 (2026) 与原 VUM / UMIST (~2004) 校园空间对比交互图集</h1>
    <div class="tb-sub">严格同比例尺 · 同坐标正北左右并列 &amp; 横置上下叠放 · 卷帘实时叠合 · 全集 176 项建筑演进检索</div>
  </div>
  <div class="tb-kpis">
    <div class="kpi u"><small>UMIST (~2004 · 31项)</small><b>16.5万㎡ · 盖40.7%</b></div>
    <div class="kpi v"><small>VUM (~2004 · 61项)</small><b>80.6万㎡ · 盖24.4%</b></div>
    <div class="kpi m"><small>UoM (2026 · 84项)</small><b>89.0万㎡ · 建面101.4万㎡</b></div>
  </div>
</header>

<section class="controls">
  <div class="ctrl-row">
    <div class="tabs" id="viewTabs">
      <button class="tab active" data-view="north">① 正北左右并列 (1:8,000 同坐标)</button>
      <button class="tab" data-view="horiz">② 横置上下叠放 (1:6,000 同坐标)</button>
      <button class="tab" data-view="curtain">③ 卷帘 / 透明度叠合 (2004 ↔ 2026)</button>
      <button class="tab" data-view="solo">④ 三校同比例独立并排 &amp; 远端分图</button>
    </div>
    <div class="cat-pills" id="catPills">
      <button class="btn-sm on" id="toggleBnd">显示双校/整合边界</button>
      <button class="btn-sm" id="resetView">重置缩放与筛选</button>
    </div>
  </div>
  <div class="pair-strip" id="pairStrip">
    <label>重点拆建地块一键联动定位：</label>
  </div>
</section>

<main class="stage">
  <!-- VIEW 1: NORTH-UP SIDE BY SIDE -->
  <div class="view-pane active" id="pane-north">
    <div class="dual-north">
      <div class="map-card">
        <div class="mc-hd">
          <div><b style="color:var(--umist)">图 1 · 合并前 (~2004)：UMIST (蓝界) + VUM (红界)</b></div>
          <span>正北朝上 · 2.16×2.16 km · 同步缩放平移</span>
        </div>
        <div class="viewport" id="vpPreN">
          <div class="zoom-tools"><button data-z="in">+</button><button data-z="out">−</button><button data-z="rst">↺</button></div>
          {SVG_PRE_N}
        </div>
      </div>
      <div class="map-card">
        <div class="mc-hd">
          <div><b style="color:var(--uom)">图 2 · 合并后现状 (2026)：曼彻斯特大学 (UoM)</b></div>
          <span>完全一致尺寸/比例/坐标 · 紫界主校 + Sister 旧址</span>
        </div>
        <div class="viewport" id="vpPostN">
          <div class="zoom-tools"><button data-z="in">+</button><button data-z="out">−</button><button data-z="rst">↺</button></div>
          {SVG_POST_N}
        </div>
      </div>
    </div>
  </div>

  <!-- VIEW 2: HORIZONTAL STACKED -->
  <div class="view-pane" id="pane-horiz">
    <div class="stack-horiz">
      <div class="map-card">
        <div class="mc-hd">
          <div><b style="color:var(--umist)">图 1 · 合并前横置全廊 (~2004)：UMIST (左/蓝界) + VUM (右/红界)</b></div>
          <span>正北朝左 ← N · 2,400 × 930 m · 严格 1:6,000 · 上下同步缩放</span>
        </div>
        <div class="viewport horiz" id="vpPreH">
          <div class="zoom-tools"><button data-zh="in">+</button><button data-zh="out">−</button><button data-zh="rst">↺</button></div>
          {SVG_PRE_H}
        </div>
      </div>
      <div class="ruler-bar">
        <span>← 正北 (0 m · Piccadilly / UMIST)</span>
        <span>600 m · 曼昆高架</span>
        <span>1,200 m · 布斯街 / MECD / AMBS</span>
        <span>1,800 m · 老四方院 / 主图书馆 / 医学院</span>
        <span>2,400 m · 惠特沃思美术馆 (正南 →)</span>
      </div>
      <div class="map-card">
        <div class="mc-hd">
          <div><b style="color:var(--uom)">图 2 · 合并后横置全廊 (2026 现状)：曼彻斯特大学 (UoM)</b></div>
          <span>与上图严格垂直同坐标对齐 · 视线垂直下移即可逐街区对照拆建演变</span>
        </div>
        <div class="viewport horiz" id="vpPostH">
          <div class="zoom-tools"><button data-zh="in">+</button><button data-zh="out">−</button><button data-zh="rst">↺</button></div>
          {SVG_POST_H}
        </div>
      </div>
    </div>
  </div>

  <!-- VIEW 3: CURTAIN SLIDER / OPACITY OVERLAY -->
  <div class="view-pane" id="pane-curtain">
    <div class="curtain-wrap">
      <div class="curtain-ctrl">
        <div><b>同坐标卷帘 / 叠合透视（1:1 精确对齐）</b> <span style="font-size:12px;color:var(--sub)">拖动中间滑杆或下方透明度，实时透视 2004 旧址与 2026 新建建筑重叠关系</span></div>
        <div style="display:flex;align-items:center;gap:12px;font-size:12.5px">
          <label>卷帘位置 <input type="range" id="curtainRange" min="0" max="100" value="50"></label>
          <label>2004 层透明度 <input type="range" id="opRange" min="0" max="100" value="100"></label>
        </div>
      </div>
      <div class="curtain-stage" id="curtainStage">
        <div class="curtain-layer" id="curtainBot">{SVG_POST_N}</div>
        <div class="curtain-layer" id="curtainTop">{SVG_PRE_N}</div>
        <div id="curtainHandle"></div>
      </div>
    </div>
  </div>

  <!-- VIEW 4: THREE STANDALONE SAME-SCALE PLANS + ENCLAVES -->
  <div class="view-pane" id="pane-solo">
    <div class="solo-grid">
      <div class="map-card">
        <div class="mc-hd"><b style="color:var(--umist)">UMIST (~2004)</b><span>1:8,000 · 31 项</span></div>
        <div class="viewport solo">{SVG_UMIST_S}</div>
      </div>
      <div class="map-card">
        <div class="mc-hd"><b style="color:var(--vum)">VUM (~2004)</b><span>1:8,000 · 61 项</span></div>
        <div class="viewport solo">{SVG_VUM_S}</div>
      </div>
      <div class="map-card">
        <div class="mc-hd"><b style="color:var(--uom)">UoM (2026)</b><span>1:8,000 · 84 项</span></div>
        <div class="viewport solo">{SVG_UOM_S}</div>
      </div>
    </div>
    <div class="enclave-grid">
      <div class="map-card">
        <div class="mc-hd"><b>远端分图 1 · 丁斯盖特（约翰·赖兰兹特藏馆）</b><span>原 VUM 1972 并入 → 现 UoM M83 · 1:8,000</span></div>
        <div class="enc-vp">{SVG_R}</div>
      </div>
      <div class="map-card">
        <div class="mc-hd"><b>远端分图 2 · 法洛菲尔德（阿米蒂奇体育与学生村）</b><span>原 VUM 远端飞地 → 现 UoM M84 · 1:8,000</span></div>
        <div class="enc-vp">{SVG_A}</div>
      </div>
    </div>
  </div>

  <!-- SEARCHABLE THREE-SCHOOL BUILDING INVENTORY -->
  <section class="tbl-sec">
    <div class="tbl-bar">
      <div><h2 style="font-size:17px">三校主要建筑清单与演进台账（共 176 项 · 点击任意行在地图高亮定位）</h2></div>
      <div style="display:flex;gap:8px;flex-wrap:wrap">
        <select id="fSchool">
          <option value="ALL">全部三校 (176项)</option>
          <option value="UOM">曼彻斯特大学 UoM 2026 (84项)</option>
          <option value="VUM">维多利亚曼大 VUM ~2004 (61项)</option>
          <option value="UMIST">曼彻斯特理工 UMIST ~2004 (31项)</option>
        </select>
        <select id="fCat">
          <option value="ALL">全部七大功能分区</option>
          <option value="教学">教学</option><option value="科研">科研</option><option value="行政">行政</option>
          <option value="生活">生活及活动</option><option value="体育">体育</option><option value="文博">图书及文化</option><option value="医疗">医疗及医学</option>
        </select>
        <input id="fQuery" type="search" placeholder="搜索建筑名、用途、拆建去向..." style="min-width:230px">
      </div>
    </div>
    <div class="tbl-scroll">
      <table class="data-tbl">
        <thead>
          <tr><th>编号</th><th>院校</th><th>校图号</th><th>片区</th><th>功能</th><th>建筑名称</th><th>具体用途</th><th class="r">占地估算(㎡)</th><th class="r">参考建面(㎡)</th><th>2004→2026 演进状态</th></tr>
        </thead>
        <tbody id="tblBody"></tbody>
      </table>
    </div>
  </section>
</main>

<div class="inspector" id="inspector">
  <div class="ins-top">
    <div>
      <span class="ins-badge" id="insBadge"></span>
      <h3 id="insName" style="font-size:15px"></h3>
      <div id="insSub" style="font-size:12px;color:var(--sub)"></div>
    </div>
    <button class="ins-close" id="insClose">×</button>
  </div>
  <div class="ins-meta">
    <div><span>基底占地估算</span><b id="insVal"></b></div>
    <div><span>参考建面 / 层数</span><b id="insGfa"></b></div>
    <div><span>功能分区 / 网格</span><b id="insCat"></b></div>
    <div><span>数据口径</span><b id="insBasis"></b></div>
  </div>
  <p id="insUses" style="font-size:12.5px;color:var(--ink)"></p>
  <div class="ins-evo" id="insEvo"></div>
</div>

<script>
const ITEMS = {ALL_ITEMS_JS};
const ITEM_MAP = Object.fromEntries(ITEMS.map(x => [x.id, x]));
const PAIRS = {PAIRS_JS};
const CAT_META = {{
  "教学":["#2E5E99","教学"],"科研":["#1D7E76","科研"],"行政":["#C45A3B","行政"],
  "生活":["#D8932F","生活及活动"],"体育":["#5E8F43","体育"],"文博":["#764F9A","图书及文化"],"医疗":["#BA4472","医疗及医学"]
}};

// 1. Tabs
document.querySelectorAll('#viewTabs .tab').forEach(btn => {{
  btn.onclick = () => {{
    document.querySelectorAll('#viewTabs .tab').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.view-pane').forEach(p => p.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById('pane-' + btn.dataset.view).classList.add('active');
  }};
}});

// 2. Category Filter Pills
const activeCats = new Set(Object.keys(CAT_META));
const catBox = document.getElementById('catPills');
Object.entries(CAT_META).forEach(([k, [col, lbl]]) => {{
  const b = document.createElement('button');
  b.className = 'cat-pill';
  b.innerHTML = `<i style="background:${{col}}"></i>${{lbl}}`;
  b.onclick = () => {{
    if (activeCats.has(k)) {{ activeCats.delete(k); b.classList.add('off'); }}
    else {{ activeCats.add(k); b.classList.remove('off'); }}
    applyCatFilter();
  }};
  catBox.insertBefore(b, document.getElementById('toggleBnd'));
}});

function applyCatFilter() {{
  document.querySelectorAll('.building').forEach(el => {{
    el.classList.toggle('dim', !activeCats.has(el.dataset.zone));
  }});
}}

document.getElementById('toggleBnd').onclick = e => {{
  document.body.classList.toggle('hide-bnds');
  e.target.classList.toggle('on', !document.body.classList.contains('hide-bnds'));
}};

// 3. Synchronized Pan & Zoom for Dual North-Up and Dual Horizontal Pairs
function bindSyncedPair(vpIds, zAttr) {{
  const vps = vpIds.map(id => document.getElementById(id));
  const svgs = vps.map(vp => vp.querySelector('svg'));
  let st = {{ k: 1, x: 0, y: 0 }};
  const apply = () => svgs.forEach(s => s.style.transform = `translate(${{st.x}}px,${{st.y}}px) scale(${{st.k}})`);
  const zoomAt = (factor, cx, cy) => {{
    const nk = Math.max(1, Math.min(6, st.k * factor));
    const r = nk / st.k;
    st.x = cx - (cx - st.x) * r;
    st.y = cy - (cy - st.y) * r;
    st.k = nk;
    if (st.k === 1) {{ st.x = 0; st.y = 0; }}
    apply();
  }};
  vps.forEach(vp => {{
    vp.addEventListener('wheel', e => {{
      e.preventDefault();
      const rc = vp.getBoundingClientRect();
      zoomAt(e.deltaY < 0 ? 1.18 : 1 / 1.18, e.clientX - rc.left, e.clientY - rc.top);
    }}, {{ passive: false }});
    let drag = null;
    vp.addEventListener('mousedown', e => {{
      if (e.target.closest('button')) return;
      drag = {{ mx: e.clientX, my: e.clientY, sx: st.x, sy: st.y }};
    }});
    window.addEventListener('mousemove', e => {{
      if (!drag) return;
      st.x = drag.sx + (e.clientX - drag.mx);
      st.y = drag.sy + (e.clientY - drag.my);
      apply();
    }});
    window.addEventListener('mouseup', () => drag = null);
    vp.querySelectorAll(`[data-${{zAttr}}]`).forEach(btn => {{
      btn.onclick = () => {{
        const rc = vp.getBoundingClientRect();
        const act = btn.dataset[zAttr];
        if (act === 'in') zoomAt(1.35, rc.width / 2, rc.height / 2);
        else if (act === 'out') zoomAt(1 / 1.35, rc.width / 2, rc.height / 2);
        else {{ st = {{ k: 1, x: 0, y: 0 }}; apply(); }}
      }};
    }});
  }});
  return {{ reset: () => {{ st = {{ k: 1, x: 0, y: 0 }}; apply(); }} }};
}}
const syncNorth = bindSyncedPair(['vpPreN', 'vpPostN'], 'z');
const syncHoriz = bindSyncedPair(['vpPreH', 'vpPostH'], 'zh');

// 4. Curtain Slider
const cRange = document.getElementById('curtainRange');
const oRange = document.getElementById('opRange');
const cTop = document.getElementById('curtainTop');
const cHandle = document.getElementById('curtainHandle');
const cStage = document.getElementById('curtainStage');
function setCurtain(pct) {{
  pct = Math.max(0, Math.min(100, pct));
  cRange.value = pct;
  cTop.style.clipPath = `inset(0 ${{100 - pct}}% 0 0)`;
  cHandle.style.left = pct + '%';
}}
cRange.oninput = () => setCurtain(+cRange.value);
oRange.oninput = () => cTop.style.opacity = (+oRange.value) / 100;
let cDrag = false;
cHandle.onmousedown = () => cDrag = true;
window.addEventListener('mousemove', e => {{
  if (!cDrag) return;
  const rc = cStage.getBoundingClientRect();
  setCurtain(((e.clientX - rc.left) / rc.width) * 100);
}});
window.addEventListener('mouseup', () => cDrag = false);

// 5. Building Inspector & Transformation Pair Chips
function highlightIds(ids) {{
  document.querySelectorAll('.building.hl').forEach(el => el.classList.remove('hl'));
  ids.forEach(id => {{
    document.querySelectorAll(`.building[data-id="${{id}}"]`).forEach(el => el.classList.add('hl'));
  }});
}}
function showInspector(id) {{
  const it = ITEM_MAP[id];
  if (!it) return;
  const b = document.getElementById('insBadge');
  b.textContent = `${{it.id}} · ${{it.school}}`;
  b.style.background = it.school_code === 'UOM' ? '#6B4E91' : (it.school_code === 'VUM' ? '#B8342A' : '#145A8E');
  document.getElementById('insName').textContent = it.name + (it.name_cn ? `（${{it.name_cn}}）` : '');
  document.getElementById('insSub').textContent = `片区：${{it.area}} · 校图号：${{it.num || '—'}}`;
  document.getElementById('insVal').textContent = `约 ${{it.val.toLocaleString()}} ㎡`;
  document.getElementById('insGfa').textContent = it.gfa ? `${{it.gfa.toLocaleString()}} ㎡ (公开)` : `约 ${{(it.gfa_est||0).toLocaleString()}} ㎡ (${{it.floors||'—'}}层)`;
  document.getElementById('insCat').textContent = `${{CAT_META[it.cat][1]}} · 网格 ${{it.cell || '—'}}`;
  document.getElementById('insBasis').textContent = it.fbasis || '轮廓估算';
  document.getElementById('insUses').textContent = it.uses || '';
  document.getElementById('insEvo').innerHTML = `<b>2004 → 2026 演进：</b>${{it.evolution || it.status_2026 || '—'}}`;
  document.getElementById('inspector').classList.add('open');
}}
document.getElementById('insClose').onclick = () => document.getElementById('inspector').classList.remove('open');

document.addEventListener('click', e => {{
  const g = e.target.closest('.building');
  if (g && g.dataset.id) {{
    highlightIds([g.dataset.id]);
    showInspector(g.dataset.id);
  }}
}});

const pairStrip = document.getElementById('pairStrip');
PAIRS.forEach(p => {{
  const btn = document.createElement('button');
  btn.className = 'pair-chip';
  btn.textContent = p.label;
  btn.onclick = () => {{
    document.querySelectorAll('.pair-chip').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    highlightIds([p.pre, p.post]);
    showInspector(p.post);
  }};
  pairStrip.appendChild(btn);
}});

document.getElementById('resetView').onclick = () => {{
  activeCats.clear(); Object.keys(CAT_META).forEach(k => activeCats.add(k));
  document.querySelectorAll('.cat-pill').forEach(b => b.classList.remove('off'));
  applyCatFilter(); highlightIds([]); syncNorth.reset(); syncHoriz.reset();
  document.querySelectorAll('.pair-chip').forEach(b => b.classList.remove('active'));
  document.getElementById('inspector').classList.remove('open');
}};

// 6. Searchable Inventory Table
const tblBody = document.getElementById('tblBody');
const fSchool = document.getElementById('fSchool');
const fCat = document.getElementById('fCat');
const fQuery = document.getElementById('fQuery');
function renderTable() {{
  const sc = fSchool.value, ct = fCat.value, q = fQuery.value.trim().toLowerCase();
  const rows = ITEMS.filter(x => {{
    if (sc !== 'ALL' && x.school_code !== sc) return false;
    if (ct !== 'ALL' && x.cat !== ct) return false;
    if (q && !(x.id + ' ' + x.name + ' ' + (x.name_cn||'') + ' ' + x.uses + ' ' + (x.evolution||'')).toLowerCase().includes(q)) return false;
    return true;
  }});
  tblBody.innerHTML = rows.map(x => `
    <tr data-id="${{x.id}}">
      <td><b>${{x.id}}</b></td>
      <td><span class="sc-tag sc-${{x.school_code}}">${{x.school_code}}</span></td>
      <td>${{x.num || '—'}}</td>
      <td>${{x.area}}</td>
      <td><span style="color:${{CAT_META[x.cat][0]}};font-weight:700">● ${{CAT_META[x.cat][1]}}</span></td>
      <td><b>${{x.name}}</b>${{x.name_cn ? '<br><span style="color:#5E707D">'+x.name_cn+'</span>' : ''}}</td>
      <td>${{x.uses}}</td>
      <td class="r"><b>约 ${{x.val.toLocaleString()}}</b><br><span style="font-size:11px;color:#6C7D87">${{x.fbasis||''}}</span></td>
      <td class="r">${{x.gfa ? x.gfa.toLocaleString() : '约 '+(x.gfa_est||0).toLocaleString()}}</td>
      <td>${{x.evolution || x.status_2026 || '—'}}</td>
    </tr>`).join('');
}}
tblBody.onclick = e => {{
  const tr = e.target.closest('tr[data-id]');
  if (!tr) return;
  highlightIds([tr.dataset.id]);
  showInspector(tr.dataset.id);
  window.scrollTo({{ top: 0, behavior: 'smooth' }});
}};
fSchool.onchange = fCat.onchange = fQuery.oninput = renderTable;
renderTable();
</script>
</body>
</html>"""

html_out = os.path.join(OUT_DIR, "曼大与原VUM_UMIST校园平面地图对比_终版.html")
open(html_out, "w", encoding="utf-8").write(INTERACTIVE_HTML)
print(f"3. Saved Interactive Web Atlas: {html_out} ({os.path.getsize(html_out):,} bytes)")
print("STEP 4 DELIVERABLES COMPLETE!")
