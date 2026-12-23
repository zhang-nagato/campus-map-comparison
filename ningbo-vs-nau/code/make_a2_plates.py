#!/usr/bin/env python3
"""
Generate A2 landscape (594mm x 420mm, exact 1:8000 scale) publication-grade plates
for Ningbo University vs. Nanjing Audit University campus comparison.
Outputs HTML plates ready for headless Chrome high-DPI PNG & 2-page A2 PDF rendering.
"""
import json
import re
from html import escape
from pathlib import Path

ROOT = Path("/Users/zhangqiyue/Desktop/room/nau_work")
OUT_DIR = Path("/Users/zhangqiyue/Desktop/room/output/宁波大学与南京审计大学_终版")
OUT_DIR.mkdir(parents=True, exist_ok=True)
NBU_SRC_HTML = Path("/Users/zhangqiyue/Desktop/room/output/两校校园平面对比_终版/两校校园平面地图对比_终版.html")

CATS = [
    ("教学", "Academic", "#2E5E99"),
    ("科研", "Research", "#1D7E76"),
    ("行政", "Administration", "#C45A3B"),
    ("生活", "Living & Student Life", "#D8932F"),
    ("体育", "Sports & Athletics", "#5E8F43"),
    ("文博", "Libraries & Culture", "#764F9A"),
    ("医疗", "Medicine & Health", "#BA4472"),
]
CAT_LABEL_CN = {
    "教学": "教学", "科研": "科研", "行政": "行政",
    "生活": "生活及活动", "体育": "体育", "文博": "图书及文化", "医疗": "医疗及医学",
}
CAT_COL = {k: c for k, _, c in CATS}


def extract_nbu_svgs():
    txt = NBU_SRC_HTML.read_text(encoding="utf-8")
    m_n = re.search(r'<svg[^>]*data-site="N"[^>]*>.*?</svg>', txt, re.S)
    m_s = re.search(r'<svg[^>]*data-site="S"[^>]*>.*?</svg>', txt, re.S)
    return m_n.group(0), m_s.group(0)


def header_html(page_no, main_title):
    return f"""
  <header class="plate-hd">
    <div class="hd-left">
      <div class="hd-kicker">COMPARATIVE CAMPUS CARTOGRAPHY · SAME-SCALE ARCHITECTURAL PLAN ATLAS</div>
      <div class="hd-title-row">
        <h1>{main_title}</h1>
        <span class="hd-div"></span>
        <span class="hd-schools">宁波大学 / 南京审计大学</span>
      </div>
    </div>
    <div class="hd-right">
      <div class="scale-block">
        <div class="scale-meta">A2 横向原尺寸</div>
        <div class="scale-ratio">1 : 8 000</div>
      </div>
      <div class="scalebar">
        <div class="sb-ticks"><span>0</span><span>100</span><span>200</span><span>300</span><span>400</span><span>500 m</span></div>
        <div class="sb-segs">
          <i class="dk"></i><i class="lt"></i><i class="dk"></i><i class="lt"></i><i class="dk"></i>
        </div>
      </div>
      <div class="compass">
        <div class="n-lbl">N</div>
        <svg viewBox="0 0 20 30" width="14" height="22">
          <polygon points="10,2 18,26 10,21" fill="#1C2A35"/>
          <polygon points="10,2 2,26 10,21" fill="#FAF8F2" stroke="#1C2A35" stroke-width="1.3"/>
        </svg>
      </div>
      <div class="page-no"><strong>0{page_no}</strong><span>/ 02</span></div>
    </div>
  </header>"""


def legend_html():
    items = []
    for key, en, col in CATS:
        items.append(f'<span class="lg-item"><i class="sw" style="background:{col}"></i><b>{CAT_LABEL_CN[key]}</b><em>{en}</em></span>')
    ctx = [
        '<span class="lg-ctx"><i class="sw sw-ctx"></i>周边建筑</span>',
        '<span class="lg-ctx"><i class="sw-dia"></i>周边地标（灰色）</span>',
        '<span class="lg-ctx"><i class="sw sw-green"></i>绿地与乔木</span>',
        '<span class="lg-ctx"><i class="sw sw-water"></i>水域</span>',
        '<span class="lg-ctx"><i class="sw sw-hatch"></i>施工或特殊范围</span>',
    ]
    return f'<div class="legend-strip"><div class="lg-main">{"".join(items)}</div><div class="lg-right">{"".join(ctx)}</div></div>'


def map_frame_html(svg_markup, cols, rows, width_mm, height_mm):
    top_cols = "".join(f'<span>{c}</span>' for c in cols)
    side_rows = "".join(f'<span>{r}</span>' for r in rows)
    return f"""
    <div class="map-wrap" style="width:{width_mm}mm;height:{height_mm}mm;">
      <div class="grid-top">{top_cols}</div>
      <div class="grid-bot">{top_cols}</div>
      <div class="grid-left">{side_rows}</div>
      <div class="grid-right">{side_rows}</div>
      <div class="map-inner">{svg_markup}</div>
    </div>"""


def build_plate1(nbu_svg, nau_svg, kpi):
    nb = kpi["nbu"]
    na = kpi["nau"]
    # Comparative bars normalized to max of each pair
    rows = [
        ("校园用地", f'{nb["land_wan_map"]:.1f} 万㎡', f'{na["land_wan_official"]:.1f} 万㎡', nb["land_wan_map"], na["land_wan_official"]),
        ("建筑占地", f'约 {nb["fp_wan_map"]:.2f} 万㎡', f'约 {na["fp_wan_map"]:.2f} 万㎡', nb["fp_wan_map"], na["fp_wan_map"]),
        ("总建筑面积", f'约 {nb["gfa_wan_map"]:.1f} 万㎡', f'约 {na["gfa_wan_map"]:.1f} 万㎡', nb["gfa_wan_map"], na["gfa_wan_map"]),
        ("建筑覆盖率", f'约 {nb["coverage_pct_map"]:.1f}%', f'约 {na["coverage_pct_official"]:.1f}%', nb["coverage_pct_map"], na["coverage_pct_official"]),
        ("估算容积率", f'约 {nb["far_map"]:.2f}', f'约 {na["far_official"]:.2f}', nb["far_map"], na["far_official"]),
    ]
    bars = []
    for label, v_l, v_r, nl, nr in rows:
        mx = max(nl, nr) * 1.08
        pl = nl / mx * 100
        pr = nr / mx * 100
        bars.append(f"""
        <div class="cmp-row">
          <span class="cmp-vl">{v_l}</span>
          <div class="cmp-bl"><i style="width:{pl:.1f}%"></i></div>
          <span class="cmp-lbl">{label}</span>
          <div class="cmp-br"><i style="width:{pr:.1f}%"></i></div>
          <span class="cmp-vr">{v_r}</span>
        </div>""")

    return f"""
<section class="plate" id="plate1">
  {header_html(1, "校园平面与功能分区")}
  {legend_html()}
  <div class="maps-row">
    <div class="map-col">
      <div class="map-mast">
        <div class="mm-l"><h2>宁波大学</h2><span class="mm-en">Ningbo University</span></div>
        <div class="mm-r">主校区 · 东区、西区与北区</div>
      </div>
      {map_frame_html(nbu_svg, "ABCDEF", "123456", 270, 270)}
    </div>
    <div class="map-col">
      <div class="map-mast">
        <div class="mm-l"><h2>南京审计大学</h2><span class="mm-en">Nanjing Audit University</span></div>
        <div class="mm-r mm-r-nau">浦口校区 · 润泽湖轴与四大书院</div>
      </div>
      {map_frame_html(nau_svg, "ABCDEF", "123456", 270, 270)}
    </div>
  </div>

  <div class="summary-strip">
    <div class="sum-card sum-nbu">
      <h3>沿甬江展开的组团式综合大学</h3>
      <p>风华路以北集中北区公共教学、雅戈尔医学楼群与学生二村；路南西区以潘天寿艺术楼、教育楼及科创中心为主，东区围绕大草坪、包氏楼群与真诚图书馆延伸至甬江生活区，兼设 33.7 公里外梅山海洋校区。</p>
      <div class="sum-tags"><span>主图收录 78 项（总索引 100 项）</span><span>等效地上约 5.0 层</span></div>
    </div>

    <div class="sum-center">
      <div class="sc-hd">
        <span class="sc-l"><i class="dot-nbu"></i>宁波大学（主+梅山）</span>
        <strong>规模与空间密度对照</strong>
        <span class="sc-r">南京审计大学（浦口+莫愁）<i class="dot-nau"></i></span>
      </div>
      {"".join(bars)}
    </div>

    <div class="sum-card sum-nau">
      <h3>依山环湖的书院制财经审计校园</h3>
      <p>浦口主校区背靠老山余脉，以得一图书馆（含审计博物馆）、润泽湖与竞敏文致教学组团为中枢，四大书院（润园、泽园、澄园、沁园）呈半环状外围组团分布，南端锚定中共审计署党校与新体育健身中心，另在主城保留莫愁校区。</p>
      <div class="sum-tags sum-tags-nau"><span>主图收录 47 项（总索引 61 项）</span><span>等效地上约 4.6 层</span></div>
    </div>
  </div>

  <div class="notes-strip">
    <div><b>读图与比例</b> 两幅主图均为正北朝上，严格 1 : 8 000 同比例，图幅各为 2.16 × 2.16 公里（每格 360 米）。远端分校区同比例分图与完整建筑索引见第 02 页。</div>
    <div><b>宁大终版口径</b> 宁波大学严格沿用终版地图复算结果：两校区图内净用地 204.6 万㎡（校方 207.8 万㎡），净建筑占地 30.31 万㎡（索引 21.91 万㎡ + 补绘 8.41 万㎡），总建面约 150.64 万㎡。</div>
    <div><b>南审测绘口径</b> 南京审计大学结合 2024 浦口总平面图、莫愁官方地图、高德 z17 轮廓、OSM（图书馆 W860380645、校界 W361650327）及卫星正射影像核验；用地采用校方 120.0 万㎡口径（图内含西北预留山地为 136.9 万㎡）。</div>
    <div><b>着色与分区</b> 严格按主要功能分区着色（教学、科研、行政、生活及活动、体育、图书及文化、医疗及医学）；浅橙为补充宿舍配套，周边城市建筑保持浅灰并以灰色菱形 ◇ 区分非校属地标。</div>
  </div>

  <footer class="plate-ft">
    <div class="ft-l"><b>资料来源</b> 宁波大学终版地图与复算表 · 宁大东区/三区/梅山校图 · 南京审计大学 2024 浦口总平面图（基建处）· 南审莫愁校区官方地图 · 高德开放平台 POI 与底图</div>
    <div class="ft-c">© OpenStreetMap contributors · ODbL / Esri World Imagery 正射核验</div>
    <div class="ft-r">2026.12.23 · 校园平面图集</div>
  </footer>
</section>"""


def build_plate2(meishan_svg, mochou_svg, nbu_items, nau_items):
    # Typical landmark footprint comparison table (10 paired roles)
    nbu_by_id = {x["id"]: x for x in nbu_items}
    nau_by_id = {x["id"]: x for x in nau_items}

    def nbu_fp(nid):
        x = nbu_by_id[nid]
        v = x.get("final_calc", {}).get("net_footprint") or x.get("val") or 0
        return f"{int(round(v/10)*10):,}"

    def nau_fp(aid):
        return f"{nau_by_id[aid]['val']:,}"

    pairs = [
        ("综合图书馆", "真诚图书馆", nbu_fp("N13"), "得一图书馆（含审计馆）", nau_fp("A01")),
        ("核心教学群", "包玉刚教学楼群(1–6)", "8,680", "竞慧东西楼 + 竞秀南北楼", "10,100"),
        ("专业教学楼", "李达三外语楼", nbu_fp("N20"), "致明楼（电教综合楼）", nau_fp("A16")),
        ("科研实验楼", "思禹建工楼", nbu_fp("N22"), "敏行楼（国家审计学院）", nau_fp("A11")),
        ("行政办公楼", "安中大楼", nbu_fp("N15"), "中和楼", nau_fp("A14")),
        ("礼堂与会堂", "林杏琴会堂", nbu_fp("N17"), "国际报告厅（干部学院）", nau_fp("A26")),
        ("文化与博物", "包玉刚图书馆（校史馆）", nbu_fp("N14"), "先锋润泽书局（浚园）", nau_fp("A21")),
        ("学生活动中心", "锦绣学生活动中心", nbu_fp("N19"), "大学生活动中心", nau_fp("A13")),
        ("主力体育馆", "周亦卿综合体育馆", "9,610*", "体育健身中心（主馆）", nau_fp("A28")),
        ("主力学生食堂", "第五餐厅（北区）", nbu_fp("N95"), "润园餐厅", nau_fp("A32")),
    ]
    pair_rows = "".join(
        f"<tr><td class='pr-role'>{r}</td><td>{n_nm}</td><td class='num'>{n_v}</td><td>{a_nm}</td><td class='num'>{a_v}</td></tr>"
        for r, n_nm, n_v, a_nm, a_v in pairs
    )

    # Render NBU 100-item 3-column index
    def render_index(items, cols_n, is_nbu=True):
        per = (len(items) + cols_n - 1) // cols_n
        out_cols = []
        for ci in range(cols_n):
            chunk = items[ci * per:(ci + 1) * per]
            lis = []
            for x in chunk:
                col = CAT_COL.get(x["cat"], "#666")
                cid = x["id"]
                nm = x["name"]
                if is_nbu:
                    cell = "待核" if cid in ("N44", "N62") else (f"梅 {x['cell']}" if x["site"] == "S" else x["cell"])
                    fp_val = x.get("final_calc", {}).get("net_footprint") or x.get("val")
                    fp_str = f"{int(round(fp_val/10)*10):,}" if fp_val else "—"
                else:
                    cell = x["cell"]
                    fp_str = f"{x['val']:,}"
                # Keep name concise if super long
                if len(nm) > 19:
                    nm = x.get("short") or nm[:18] + "…"
                lis.append(
                    f'<li><i class="sw-sm" style="background:{col}"></i>'
                    f'<span class="idx-id">{cid}</span>'
                    f'<span class="idx-nm">{escape(nm)}</span>'
                    f'<span class="idx-fp">{fp_str}</span>'
                    f'<span class="idx-cell">{cell}</span></li>'
                )
            out_cols.append(f'<ul class="idx-col">{"".join(lis)}</ul>')
        return "".join(out_cols)

    return f"""
<section class="plate" id="plate2">
  {header_html(2, "分图、典型对照与建筑索引")}

  <div class="p2-top">
    <div class="inset-block">
      <div class="inset-hd">
        <h3>宁波大学 · 梅山校区</h3>
        <span>距真诚图书馆东南约 33.7 km · 1 : 8 000</span>
      </div>
      {map_frame_html(meishan_svg, "ABCD", "1234", 168, 116)}
    </div>

    <div class="inset-block">
      <div class="inset-hd inset-hd-nau">
        <h3>南京审计大学 · 莫愁校区</h3>
        <span>距得一图书馆东南约 13.8 km · 1 : 8 000</span>
      </div>
      {map_frame_html(mochou_svg, "", "", 112, 96)}
      <div class="inset-cap">
        <b>莫愁校区（鼓楼区北圩路 77 号）</b>：中国审计高等教育发源地，占地约 100 余亩（图内净界约 8.1 万㎡），2023 年综合改造后总建面约 8 万㎡，现主承国际审计本科/研究生及 MBA 教育。
      </div>
    </div>

    <div class="p2-table-block">
      <div class="tb-hd">
        <h3>典型功能建筑占地速览</h3>
        <span>单位：㎡（水平投影估算）</span>
      </div>
      <table class="pair-tbl">
        <thead>
          <tr><th>功能</th><th>宁波大学</th><th class="num">占地</th><th>南京审计大学</th><th class="num">占地</th></tr>
        </thead>
        <tbody>{pair_rows}</tbody>
      </table>
      <div class="tb-note">
        <b>读图与定位说明：</b> 主图按 A–F 列、1–6 行定位（每格 360 m）；梅山分图按 A–D、1–4 定位；两幅分图与主图严格保持 <b>1 : 8 000</b> 同一比例尺。索引表右两列依次为“占地估算（㎡）”与“网格位置”。宁大各项均严格采用终版地图复算净占地（*周亦卿综合体育馆图测净轮廓约 9,610 ㎡，媒体报道基底口径约 5,100 ㎡）；N44 与 N62 缺独立轮廓仅列索引；南审四大书院宿舍按组团编号，图面逐栋精确绘制。
      </div>
    </div>
  </div>

  <div class="p2-index-row">
    <div class="idx-panel">
      <div class="idx-hd">
        <h3>宁波大学建筑索引（100 项）</h3>
        <span>N01–N62 / N85–N100 查主图 · N63–N84 查梅山分图</span>
      </div>
      <div class="idx-grid idx-grid-3">{render_index(nbu_items, 3, True)}</div>
    </div>
    <div class="idx-panel idx-panel-nau">
      <div class="idx-hd idx-hd-nau">
        <h3>南京审计大学建筑索引（61 项）</h3>
        <span>A01–A47 查浦口主图 · A48–A61 查莫愁分图</span>
      </div>
      <div class="idx-grid idx-grid-2">{render_index(nau_items, 2, False)}</div>
    </div>
  </div>

  <footer class="plate-ft">
    <div class="ft-l"><b>注记说明</b> 索引色块与第 01 页功能分区图例完全一致；占地面积均为地面水平投影净面积（扣除可识别内院，取整至 10 ㎡），详尽用途与建筑面积见配套报告与表格。</div>
    <div class="ft-c">© OpenStreetMap contributors · 高德开放平台 POI 核验</div>
    <div class="ft-r">2026.12.23 · 校园平面图集</div>
  </footer>
</section>"""


CSS = """
@page { size: 594mm 420mm; margin: 0; }
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body {
  background: #F6F3EC; color: #1C2A35;
  font-family: "PingFang SC", "Hiragino Sans GB", "Avenir Next", -apple-system, sans-serif;
  -webkit-print-color-adjust: exact; print-color-adjust: exact;
}
.plate {
  width: 594mm; height: 420mm; padding: 10mm 18mm 8mm;
  background: #F6F3EC; position: relative;
  display: flex; flex-direction: column; justify-content: space-between;
  page-break-after: always; overflow: hidden;
}
.plate:last-child { page-break-after: auto; }

/* Header */
.plate-hd {
  display: flex; align-items: flex-end; justify-content: space-between;
  padding-bottom: 3.5mm; border-bottom: 0.7mm solid #1C2A35; position: relative;
}
.plate-hd::after {
  content: ""; position: absolute; left: 0; right: 0; bottom: -1.6mm;
  height: 0.25mm; background: #B4AC9E;
}
.hd-kicker { font-size: 2.7mm; letter-spacing: 0.45mm; font-weight: 700; color: #1D6965; margin-bottom: 1.2mm; }
.hd-title-row { display: flex; align-items: center; gap: 5mm; }
.hd-title-row h1 { font-family: "Songti SC", "STSong", "PingFang SC", serif; font-size: 9.8mm; font-weight: 700; letter-spacing: 0.4mm; line-height: 1; }
.hd-div { width: 0.35mm; height: 7.5mm; background: #B4AC9E; }
.hd-schools { font-size: 5.0mm; font-weight: 600; color: #4B5D69; letter-spacing: 0.3mm; }

.hd-right { display: flex; align-items: flex-end; gap: 7mm; }
.scale-block { text-align: right; }
.scale-meta { font-size: 2.8mm; color: #6C7D87; line-height: 1.2; }
.scale-ratio { font-family: "Avenir Next", sans-serif; font-size: 6.2mm; font-weight: 700; color: #1C2A35; line-height: 1.05; }
.scalebar { width: 62.5mm; } /* 500m at 1:8000 = 62.5mm EXACT! */
.sb-ticks { display: flex; justify-content: space-between; font-size: 2.6mm; color: #4B5D69; font-weight: 600; margin-bottom: 0.8mm; }
.sb-segs { display: flex; height: 1.8mm; border: 0.25mm solid #1C2A35; }
.sb-segs i { flex: 1; display: block; }
.sb-segs .dk { background: #1C2A35; }
.sb-segs .lt { background: #FAF8F2; }
.compass { display: flex; flex-direction: column; align-items: center; line-height: 1; }
.compass .n-lbl { font-size: 2.8mm; font-weight: 800; color: #1C2A35; margin-bottom: 0.3mm; }
.page-no { padding-left: 5mm; border-left: 0.3mm solid #C6BFB2; display: flex; align-items: baseline; gap: 1.5mm; }
.page-no strong { font-family: "Avenir Next", sans-serif; font-size: 7.4mm; font-weight: 700; color: #1D6965; line-height: 1; }
.page-no span { font-family: "Avenir Next", sans-serif; font-size: 3.4mm; color: #6C7D87; }

/* Legend */
.legend-strip {
  display: flex; align-items: center; justify-content: space-between;
  padding: 2.6mm 0 1.8mm; border-bottom: 0.25mm solid #D3CCC0;
}
.lg-main, .lg-right { display: flex; align-items: center; gap: 5.5mm; }
.lg-item { display: inline-flex; align-items: center; gap: 1.6mm; font-size: 3.2mm; }
.lg-item b { color: #1C2A35; font-weight: 700; }
.lg-item em { font-style: normal; font-size: 2.65mm; color: #6C7D87; font-family: "Avenir Next", sans-serif; }
.lg-ctx { display: inline-flex; align-items: center; gap: 1.5mm; font-size: 2.9mm; color: #4B5D69; }
.sw { width: 4.0mm; height: 3.2mm; border-radius: 0.5mm; display: inline-block; }
.sw-ctx { background: #DCD8CE; border: 0.2mm solid #B8B3A7; }
.sw-green { background: #C8DFBD; border: 0.2mm solid #9BB98E; }
.sw-water { background: #B3D1DC; border: 0.2mm solid #86B2C4; }
.sw-hatch { background: repeating-linear-gradient(-45deg, #7A8994, #7A8994 0.8mm, #FAF8F2 0.8mm, #FAF8F2 1.4mm); border: 0.2mm solid #5E6E78; }
.sw-dia { width: 2.6mm; height: 2.6mm; transform: rotate(45deg); background: #FAF8F2; border: 0.35mm solid #687780; display: inline-block; margin-right: 0.5mm; }

/* Main Maps Row */
.maps-row { display: flex; justify-content: space-between; gap: 18mm; margin-top: 2mm; }
.map-col { width: 270mm; }
.map-mast { display: flex; align-items: baseline; justify-content: space-between; margin-bottom: 2.2mm; }
.mm-l { display: flex; align-items: baseline; gap: 3.5mm; }
.mm-l h2 { font-family: "Songti SC", "STSong", serif; font-size: 6.4mm; font-weight: 700; color: #1C2A35; }
.mm-en { font-family: "Baskerville", "Georgia", serif; font-style: italic; font-size: 3.8mm; color: #6C7D87; }
.mm-r { font-size: 3.3mm; font-weight: 700; color: #1D6965; }
.mm-r-nau { color: #8A4A2D; }

/* Map Frame + Grid Labels */
.map-wrap { position: relative; border: 0.35mm solid #8E9FA5; background: #EAE6DC; }
.map-inner { width: 100%; height: 100%; overflow: hidden; }
.map-inner svg { display: block; width: 100%; height: 100%; }
.grid-top, .grid-bot {
  position: absolute; left: 0; right: 0; display: flex;
  font-family: "Avenir Next", sans-serif; font-size: 2.5mm; font-weight: 600; color: #687983;
}
.grid-top { top: -3.2mm; }
.grid-bot { bottom: -3.2mm; }
.grid-top span, .grid-bot span { flex: 1; text-align: center; }
.grid-left, .grid-right {
  position: absolute; top: 0; bottom: 0; display: flex; flex-direction: column;
  font-family: "Avenir Next", sans-serif; font-size: 2.5mm; font-weight: 600; color: #687983;
}
.grid-left { left: -3.3mm; width: 2.8mm; }
.grid-right { right: -3.3mm; width: 2.8mm; }
.grid-left span, .grid-right span { flex: 1; display: flex; align-items: center; justify-content: center; }

/* Bottom Summary Strip (Plate 1) */
.summary-strip {
  display: grid; grid-template-columns: 1fr 196mm 1fr; gap: 7mm;
  margin-top: 5.5mm; align-items: stretch;
}
.sum-card {
  background: #FCFBF7; border: 0.28mm solid #D3CCC0; border-radius: 1.8mm;
  padding: 3.4mm 4.2mm; display: flex; flex-direction: column; justify-content: space-between;
}
.sum-card h3 {
  font-size: 4.1mm; font-weight: 700; color: #1C2A35; padding-left: 2.8mm;
  border-left: 1.0mm solid #1D6965; margin-bottom: 1.6mm;
}
.sum-nau h3 { border-left-color: #8A4A2D; }
.sum-card p { font-size: 2.95mm; line-height: 1.48; color: #4B5D69; }
.sum-tags { display: flex; gap: 2.5mm; margin-top: 2.2mm; }
.sum-tags span {
  font-size: 2.6mm; font-weight: 600; color: #1D6965; background: #E3F0EC;
  border: 0.2mm solid #B2D2C9; border-radius: 1mm; padding: 0.6mm 2.2mm;
}
.sum-tags-nau span { color: #7C3D22; background: #F5E8E0; border-color: #DFBFA9; }

.sum-center {
  background: #FCFBF7; border: 0.28mm solid #D3CCC0; border-radius: 1.8mm;
  padding: 3.0mm 5.0mm; display: flex; flex-direction: column; justify-content: space-between;
}
.sc-hd {
  display: flex; align-items: center; justify-content: space-between;
  font-size: 2.9mm; color: #4B5D69; padding-bottom: 1.6mm; border-bottom: 0.2mm solid #E3DDD2;
  margin-bottom: 1.4mm;
}
.sc-hd strong { font-size: 3.5mm; color: #1C2A35; }
.dot-nbu, .dot-nau { display: inline-block; width: 2.2mm; height: 2.2mm; border-radius: 0.4mm; vertical-align: middle; margin: 0 1.4mm; }
.dot-nbu { background: #1D6965; }
.dot-nau { background: #9C4E2E; }
.cmp-row { display: grid; grid-template-columns: 23mm 1fr 22mm 1fr 23mm; align-items: center; gap: 2.2mm; margin: 0.7mm 0; }
.cmp-vl, .cmp-vr { font-family: "Avenir Next", "PingFang SC", sans-serif; font-size: 2.95mm; font-weight: 700; font-variant-numeric: tabular-nums; }
.cmp-vl { text-align: right; color: #1D6965; }
.cmp-vr { text-align: left; color: #9C4E2E; }
.cmp-lbl { text-align: center; font-size: 2.8mm; font-weight: 600; color: #4B5D69; }
.cmp-bl, .cmp-br { height: 2.2mm; background: #EAE4D9; border-radius: 0.6mm; overflow: hidden; display: flex; }
.cmp-bl { justify-content: flex-end; }
.cmp-bl i { display: block; height: 100%; background: linear-gradient(90deg, #328C85, #1D6965); border-radius: 0.6mm; }
.cmp-br i { display: block; height: 100%; background: linear-gradient(90deg, #9C4E2E, #C97648); border-radius: 0.6mm; }

/* Notes & Footer */
.notes-strip {
  display: grid; grid-template-columns: repeat(4, 1fr); gap: 6mm;
  padding-top: 2.6mm; border-top: 0.25mm solid #D3CCC0; font-size: 2.65mm; line-height: 1.45; color: #4B5D69;
}
.notes-strip b { color: #1C2A35; margin-right: 1mm; }
.plate-ft {
  display: flex; align-items: center; justify-content: space-between;
  padding-top: 2.2mm; border-top: 0.35mm solid #B4AC9E; font-size: 2.65mm; color: #5C6E78;
}
.plate-ft b { color: #1C2A35; margin-right: 1.5mm; }

/* Plate 2 Top Row */
.p2-top { display: flex; align-items: flex-start; gap: 11mm; margin-top: 2.5mm; }
.inset-block { flex: none; }
.inset-hd { display: flex; align-items: baseline; justify-content: space-between; margin-bottom: 4.0mm; border-bottom: 0.3mm solid #1D6965; padding-bottom: 1.0mm; }
.inset-hd-nau { border-bottom-color: #9C4E2E; margin-bottom: 2.2mm; }
.inset-hd h3 { font-family: "Songti SC", "STSong", serif; font-size: 4.5mm; font-weight: 700; }
.inset-hd span { font-size: 2.7mm; color: #4B5D69; font-weight: 600; }
.inset-cap { width: 112mm; margin-top: 2.4mm; font-size: 2.6mm; line-height: 1.44; color: #4B5D69; }
.inset-cap b { color: #1C2A35; }

.p2-table-block { flex: 1; min-width: 0; }
.tb-hd { display: flex; align-items: baseline; justify-content: space-between; margin-bottom: 1.6mm; border-bottom: 0.35mm solid #1C2A35; padding-bottom: 1.0mm; }
.tb-hd h3 { font-family: "Songti SC", "STSong", serif; font-size: 4.5mm; font-weight: 700; }
.tb-hd span { font-size: 2.7mm; color: #6C7D87; }
.pair-tbl { width: 100%; border-collapse: collapse; font-size: 2.8mm; background: #FCFBF7; border: 0.25mm solid #D3CCC0; }
.pair-tbl th { background: #EFECE3; color: #4B5D69; font-weight: 700; padding: 1.25mm 2.2mm; text-align: left; border-bottom: 0.3mm solid #B4AC9E; }
.pair-tbl td { padding: 1.15mm 2.2mm; border-bottom: 0.18mm solid #E5DFD4; color: #1C2A35; }
.pair-tbl .pr-role { font-weight: 700; color: #1D6965; background: #F5F3EC; }
.pair-tbl .num { text-align: right; font-family: "Avenir Next", sans-serif; font-variant-numeric: tabular-nums; font-weight: 600; }
.tb-note { margin-top: 2.0mm; font-size: 2.55mm; line-height: 1.44; color: #4B5D69; background: #FCFBF7; border: 0.22mm solid #D3CCC0; border-radius: 1.2mm; padding: 2.0mm 3.0mm; }
.tb-note b { color: #1C2A35; }

/* Plate 2 Index Section */
.p2-index-row { display: grid; grid-template-columns: 1.24fr 1fr; gap: 12mm; margin-top: 2.6mm; flex: 1; min-height: 0; }
.idx-panel { display: flex; flex-direction: column; min-height: 0; }
.idx-hd { display: flex; align-items: baseline; justify-content: space-between; padding-bottom: 1.0mm; border-bottom: 0.45mm solid #1D6965; margin-bottom: 1.6mm; }
.idx-hd-nau { border-bottom-color: #9C4E2E; }
.idx-hd h3 { font-family: "Songti SC", "STSong", serif; font-size: 4.3mm; font-weight: 700; }
.idx-hd span { font-size: 2.65mm; font-weight: 600; color: #1D6965; }
.idx-hd-nau span { color: #9C4E2E; }
.idx-grid { display: grid; gap: 4.2mm; align-items: start; }
.idx-grid-3 { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.idx-grid-2 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.idx-col { list-style: none; border-top: 0.25mm solid #C5BEB2; }
.idx-col li {
  display: grid; grid-template-columns: 2.4mm 7.6mm 1fr 10.5mm 8.5mm;
  align-items: center; gap: 1.1mm; padding: 0.62mm 0;
  border-bottom: 0.14mm solid #E6E0D6; font-size: 2.5mm; line-height: 1.2;
}
.sw-sm { width: 2.3mm; height: 2.3mm; border-radius: 0.4mm; display: block; }
.idx-id { font-family: "Avenir Next", sans-serif; font-weight: 700; color: #6C7D87; font-size: 2.45mm; }
.idx-nm { color: #1C2A35; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.idx-fp { text-align: right; font-family: "Avenir Next", sans-serif; font-variant-numeric: tabular-nums; color: #4B5D69; font-size: 2.45mm; }
.idx-cell { text-align: right; font-weight: 700; color: #1D6965; font-size: 2.45mm; }
.idx-panel-nau .idx-cell { color: #9C4E2E; }
"""


def wrap_doc(title, body):
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>{CSS}</style>
</head>
<body>{body}</body>
</html>"""


def main():
    nbu_n_svg, nbu_s_svg = extract_nbu_svgs()
    nau_p_svg = (ROOT / "nau_pukou.svg").read_text(encoding="utf-8")
    nau_c_svg = (ROOT / "nau_mochou.svg").read_text(encoding="utf-8")
    nbu_items = json.loads((ROOT / "nbu_final.json").read_text(encoding="utf-8"))
    nau_data = json.loads((ROOT / "nau_final.json").read_text(encoding="utf-8"))

    p1 = build_plate1(nbu_n_svg, nau_p_svg, nau_data["kpi"])
    p2 = build_plate2(nbu_s_svg, nau_c_svg, nbu_items, nau_data["items"])

    (ROOT / "plate1.html").write_text(wrap_doc("宁波大学与南京审计大学 · 主图", p1), encoding="utf-8")
    (ROOT / "plate2.html").write_text(wrap_doc("宁波大学与南京审计大学 · 分图与索引", p2), encoding="utf-8")
    (ROOT / "atlas_2pages.html").write_text(wrap_doc("宁波大学与南京审计大学 · 校园平面地图对比（终版）", p1 + p2), encoding="utf-8")
    print("Wrote plate1.html, plate2.html, atlas_2pages.html")


if __name__ == "__main__":
    main()
