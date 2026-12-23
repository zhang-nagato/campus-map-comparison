#!/usr/bin/env python3
"""
Build standalone interactive dual-campus comparison HTML atlas for
Ningbo University (final) vs. Nanjing Audit University (Pukou + Mochou).
Zero external network requests; 100% self-contained.
"""
import json
import re
from pathlib import Path

ROOT = Path("/Users/zhangqiyue/Desktop/room/nau_work")
OUT_DIR = Path("/Users/zhangqiyue/Desktop/room/output/宁波大学与南京审计大学_终版")
OUT_DIR.mkdir(parents=True, exist_ok=True)
NBU_SRC_HTML = Path("/Users/zhangqiyue/Desktop/room/output/两校校园平面对比_终版/两校校园平面地图对比_终版.html")


def extract_nbu_svgs():
    txt = NBU_SRC_HTML.read_text(encoding="utf-8")
    m_n = re.search(r'<svg[^>]*data-site="N"[^>]*>.*?</svg>', txt, re.S)
    m_s = re.search(r'<svg[^>]*data-site="S"[^>]*>.*?</svg>', txt, re.S)
    return m_n.group(0), m_s.group(0)


def main():
    nbu_n_svg, nbu_s_svg = extract_nbu_svgs()
    nau_p_svg = (ROOT / "nau_pukou.svg").read_text(encoding="utf-8")
    nau_c_svg = (ROOT / "nau_mochou.svg").read_text(encoding="utf-8")
    nbu_raw = json.loads((ROOT / "nbu_final.json").read_text(encoding="utf-8"))
    nau_raw = json.loads((ROOT / "nau_final.json").read_text(encoding="utf-8"))

    # Compact unified item index for interactive JS
    items = []
    for x in nbu_raw:
        fc = x.get("final_calc") or {}
        fp = fc.get("net_footprint") or x.get("val")
        fp_int = int(round(fp / 10.0) * 10) if fp else None
        gfa = fc.get("single_gfa") or fc.get("calc_gfa") or x.get("gfa")
        items.append({
            "id": x["id"], "school": "宁波大学", "name": x["name"], "area": x["area"],
            "cat": x["cat"], "site": x["site"], "cell": x["cell"],
            "val": fp_int, "gfa": int(round(gfa)) if gfa else None,
            "floors": fc.get("floors_calc") or x.get("floors"),
            "uses": x["uses"], "notes": x.get("notes", ""),
            "anchor": x.get("anchor", [0, 0]),
        })
    for x in nau_raw["items"]:
        items.append({
            "id": x["id"], "school": "南京审计大学", "name": x["name"], "area": x["area"],
            "cat": x["cat"], "site": x["site"], "cell": x["cell"],
            "val": x["val"], "gfa": x["est_gfa"], "floors": x["floors"],
            "uses": x["uses"], "notes": f"{x['gfabasis']}；{x['notes']}",
            "anchor": x["anchor"],
        })

    # Extract lightweight building-only paths for Same-Scale Overlay mode!
    def extract_overlay_shapes(svg_str, cls_prefix):
        # Campus boundary + building shapes
        bpaths = re.findall(r'class="b-shape"[^>]*d="([^"]+)"', svg_str)
        if not bpaths:
            bpaths = re.findall(r'd="([^"]+)"[^>]*class="b-shape"', svg_str)
        supp = re.findall(r'class="supp-areas"[^>]*><path[^>]*d="([^"]+)"', svg_str)
        return bpaths, supp

    nbu_ov_b, nbu_ov_s = extract_overlay_shapes(nbu_n_svg, "nbu")
    nau_ov_b, nau_ov_s = extract_overlay_shapes(nau_p_svg, "nau")
    # Note: NBU main viewBox is -1080 -1260 2160 2160 (shifted +180 y so center is (0, -180)), so shift NBU overlay by (0, +180) to align centers!
    ov_svg = (
        '<svg id="ovSvg" viewBox="-1100 -1100 2200 2200" fill-rule="evenodd" stroke-linejoin="round">'
        '<rect x="-1100" y="-1100" width="2200" height="2200" fill="#F4F1E9"/>'
        '<g stroke="#B8C2C6" stroke-width="1" opacity="0.45">'
        + "".join(f'<line x1="{v}" y1="-1100" x2="{v}" y2="1100"/><line x1="-1100" y1="{v}" x2="1100" y2="{v}"/>' for v in (-720, -360, 0, 360, 720))
        + '</g>'
        f'<g id="ovNbu" transform="translate(0 180)" fill="#1D6965" fill-opacity="0.62" stroke="#10423F" stroke-width="1">'
        f'<path d="{"".join(nbu_ov_s)}" fill-opacity="0.32"/>'
        f'<path d="{"".join(nbu_ov_b)}"/></g>'
        f'<g id="ovNau" transform="translate(0 0)" fill="#B84B2A" fill-opacity="0.62" stroke="#6E2812" stroke-width="1">'
        f'<path d="{"".join(nau_ov_s)}" fill-opacity="0.32"/>'
        f'<path d="{"".join(nau_ov_b)}"/></g>'
        '</svg>'
    )

    pairs = [
        ("综合图书馆", "N13", "A01"),
        ("核心教学群", "N02", "A04"),
        ("重点科研楼", "N22", "A11"),
        ("行政主楼", "N15", "A14"),
        ("礼堂/报告厅", "N17", "A26"),
        ("学生活动", "N19", "A13"),
        ("室内体育馆", "N36", "A28"),
        ("主力餐厅", "N95", "A32"),
    ]
    pair_btns = "".join(
        f'<button class="pair-chip" data-n="{nid}" data-a="{aid}" data-role="{role}">{role}</button>'
        for role, nid, aid in pairs
    )

    html = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>宁波大学与南京审计大学 · 同比例尺校园平面对比图集</title>
<style>
:root {{
  --paper:#F6F3EC; --card:#FCFBF7; --surface:#EFECE3; --ink:#1C2A35; --sub:#4B5D69; --muted:#6C7D87;
  --rule:#D3CCC0; --rule2:#B4AC9E; --nbu:#1D6965; --nbu-soft:#E1EFEA; --nau:#9C4E2E; --nau-soft:#F5E8E0;
}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:var(--paper);color:var(--ink);font:14px/1.5 "PingFang SC","Hiragino Sans GB","Avenir Next",sans-serif}}
button,input,select{{font:inherit;color:inherit}}
button{{background:var(--card);border:1px solid var(--rule);border-radius:6px;padding:6px 11px;cursor:pointer;display:inline-flex;align-items:center;gap:6px;font-weight:500}}
button:hover{{background:#EFECE3;border-color:#A5AEB2}}
button[aria-pressed="true"]{{background:var(--ink);color:#FAF8F2;border-color:var(--ink)}}
.shell{{max-width:1920px;margin:0 auto;padding:14px clamp(14px,2vw,34px) 28px}}
.masthead{{display:flex;align-items:flex-end;justify-content:space-between;gap:14px;flex-wrap:wrap;padding-bottom:12px;border-bottom:2px solid var(--ink)}}
.kicker{{font-size:10.5px;letter-spacing:.15em;color:var(--nbu);font-weight:700;text-transform:uppercase;margin-bottom:3px}}
.mh-title{{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap}}
.mh-title h1{{font-family:"Songti SC","STSong",serif;font-size:clamp(21px,2vw,30px);font-weight:700}}
.mh-badge{{font-size:12px;font-weight:600;color:var(--nbu);background:var(--nbu-soft);border:1px solid #A8CBC3;padding:2px 8px;border-radius:4px}}
.tabs{{display:flex;gap:4px;background:var(--surface);padding:3px;border-radius:7px;border:1px solid var(--rule2)}}
.tabs button{{border:0;background:transparent;padding:6px 13px;font-size:13px}}
.tabs button[aria-pressed="true"]{{background:var(--ink);color:#FAF8F2}}
.kpis{{margin-top:12px;display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px}}
.kpi{{background:var(--card);border:1px solid var(--rule);border-radius:8px;padding:9px 12px}}
.kpi-t{{font-size:11.5px;color:var(--muted);font-weight:600;display:flex;justify-content:space-between}}
.kpi-v{{display:flex;justify-content:space-between;align-items:baseline;margin:4px 0;font-variant-numeric:tabular-nums}}
.kpi-v b{{font-size:15px}}
.cn{{color:var(--nbu)}} .ca{{color:var(--nau)}}
.kpi-bar{{display:grid;grid-template-columns:1fr 1fr;gap:6px}}
.kb-l,.kb-r{{height:5px;background:#E9E4D9;border-radius:3px;overflow:hidden;display:flex}}
.kb-l{{justify-content:flex-end}}
.kb-l i{{display:block;height:100%;background:var(--nbu)}}
.kb-r i{{display:block;height:100%;background:var(--nau)}}
.toolbar{{margin-top:11px;display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}}
.search-box{{position:relative;flex:1 1 280px;max-width:420px}}
#q{{width:100%;padding:7px 12px;background:var(--card);border:1px solid var(--rule2);border-radius:7px}}
#res{{position:absolute;left:0;right:0;top:calc(100% + 4px);background:var(--card);border:1px solid var(--rule2);border-radius:8px;box-shadow:0 10px 28px rgba(0,0,0,.14);max-height:50vh;overflow:auto;z-index:50}}
#res button{{width:100%;border:0;border-bottom:1px solid #EFECE3;border-radius:0;justify-content:flex-start;text-align:left;padding:7px 10px}}
.tools{{display:flex;align-items:center;gap:6px;flex-wrap:wrap}}
.legend{{margin-top:9px;padding:8px 0;border-top:1px solid var(--rule);border-bottom:1px solid var(--rule);display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}}
.leg-g{{display:flex;gap:5px;flex-wrap:wrap}}
.leg-btn{{font-size:12.5px;padding:4px 9px}}
.sw{{width:11px;height:11px;border-radius:3px;display:inline-block}}
.pairs{{margin-top:8px;display:flex;align-items:center;gap:6px;flex-wrap:wrap;font-size:12.5px}}
.pair-chip{{border-radius:99px;font-size:12px;padding:4px 10px}}
.stage-pair{{margin-top:12px;display:grid;grid-template-columns:1fr 1fr;gap:16px}}
.stage-aux{{margin-top:12px;display:grid;grid-template-columns:1.45fr 1fr;gap:16px}}
.pane{{background:var(--card);border:1px solid var(--rule2);border-radius:10px;overflow:hidden;display:flex;flex-direction:column}}
.pane-hd{{padding:10px 14px;border-bottom:1px solid var(--rule);display:flex;justify-content:space-between;align-items:baseline;background:#FAF8F2}}
.pane-hd h2{{font-family:"Songti SC","STSong",serif;font-size:19px}}
.pane-hd span{{font-size:12.5px;color:var(--sub);font-weight:600}}
.vp{{position:relative;aspect-ratio:1/1;overflow:hidden;background:#EAE6DC;cursor:grab;user-select:none}}
.vp.aux-ms{{aspect-ratio:1344/928}}
.vp.aux-mc{{aspect-ratio:896/768}}
.vp:active{{cursor:grabbing}}
.vp svg.campus-svg{{width:100%;height:100%;display:block;transform-origin:0 0}}
.campus-svg .building{{cursor:pointer;transition:opacity .15s}}
.campus-svg .building:hover .b-shape{{filter:brightness(1.1);stroke:#111;stroke-width:3}}
.campus-svg .building.selected .b-shape{{stroke:#111;stroke-width:4.5}}
.campus-svg .dim{{opacity:.11 !important}}
.hide-lbl .labelLayer,.hide-lbl .place{{display:none}}
.overlay-wrap{{margin-top:12px;display:grid;grid-template-columns:1fr 310px;gap:16px;align-items:start}}
.ov-vp{{background:var(--card);border:1px solid var(--rule2);border-radius:10px;overflow:hidden;aspect-ratio:1/1;max-height:78vh}}
.ov-vp svg{{width:100%;height:100%;display:block}}
.ov-ctrl{{background:var(--card);border:1px solid var(--rule2);border-radius:10px;padding:14px;display:flex;flex-direction:column;gap:12px}}
.ov-ctrl label{{display:flex;flex-direction:column;gap:4px;font-size:13px;font-weight:600}}
#drawer{{position:fixed;right:18px;bottom:18px;width:min(410px,92vw);background:var(--card);border:1px solid var(--rule2);border-radius:10px;box-shadow:0 14px 36px rgba(24,38,48,.18);padding:14px 16px;z-index:80}}
.dw-hd{{display:flex;justify-content:space-between;align-items:flex-start;gap:10px;padding-bottom:8px;border-bottom:1px solid var(--rule)}}
.dw-hd h3{{font-family:"Songti SC",serif;font-size:17px}}
.dw-meta{{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}}
.dw-tag{{font-size:11.5px;padding:2px 8px;border-radius:4px;background:var(--surface);font-weight:600}}
.dw-grid{{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:8px 0;background:#F7F4EC;padding:8px 10px;border-radius:6px;font-size:12.5px}}
.dw-p{{font-size:13px;color:var(--sub);margin-top:6px;line-height:1.55}}
dialog{{margin:auto;width:min(1080px,94vw);max-height:86vh;border:1px solid var(--rule2);border-radius:10px;background:var(--card);padding:0;box-shadow:0 20px 50px rgba(0,0,0,.25)}}
dialog::backdrop{{background:rgba(20,30,38,.45)}}
.dlg-hd{{padding:12px 16px;border-bottom:1px solid var(--rule);display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;background:#FAF8F2}}
.dlg-body{{overflow:auto;max-height:72vh;padding:0 16px 16px}}
table.dir{{width:100%;border-collapse:collapse;font-size:13px}}
table.dir th{{position:sticky;top:0;background:#EFECE3;text-align:left;padding:8px 6px;border-bottom:1px solid var(--rule2)}}
table.dir td{{padding:6px;border-bottom:1px solid #ECE7DC;cursor:pointer}}
table.dir tr:hover td{{background:#F4F1E8}}
[hidden]{{display:none !important}}
@media(max-width:980px){{.kpis{{grid-template-columns:repeat(2,1fr)}}.stage-pair,.stage-aux,.overlay-wrap{{grid-template-columns:1fr}}}}
</style>
</head>
<body>
<div class="shell">
  <header class="masthead">
    <div>
      <div class="kicker">COMPARATIVE CAMPUS CARTOGRAPHY · SAME-SCALE INTERACTIVE ATLAS</div>
      <div class="mh-title">
        <h1>宁波大学 / 南京审计大学 · 同比例校园平面对比</h1>
        <span class="mh-badge">严格 1 : 8 000 同比例 · 2.16 km × 2.16 km</span>
      </div>
    </div>
    <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
      <div class="tabs">
        <button id="tabMain" aria-pressed="true">主校区并排</button>
        <button id="tabAux" aria-pressed="false">分校区（梅山 / 莫愁）</button>
        <button id="tabOv" aria-pressed="false">同比例叠图</button>
      </div>
      <button id="btnDir">建筑目录（161项）</button>
    </div>
  </header>

  <section class="kpis">
    <div class="kpi"><div class="kpi-t"><span>校园用地（两校区）</span><span>宁大 vs 南审</span></div>
      <div class="kpi-v"><b class="cn">204.6 万㎡</b><b class="ca">120.0 万㎡</b></div>
      <div class="kpi-bar"><div class="kb-l"><i style="width:100%"></i></div><div class="kb-r"><i style="width:58.7%"></i></div></div></div>
    <div class="kpi"><div class="kpi-t"><span>建筑总占地（净投影）</span><span>宁大 vs 南审</span></div>
      <div class="kpi-v"><b class="cn">约 30.31 万㎡</b><b class="ca">约 17.20 万㎡</b></div>
      <div class="kpi-bar"><div class="kb-l"><i style="width:100%"></i></div><div class="kb-r"><i style="width:56.7%"></i></div></div></div>
    <div class="kpi"><div class="kpi-t"><span>总建筑面积（估算）</span><span>宁大 vs 南审</span></div>
      <div class="kpi-v"><b class="cn">约 150.6 万㎡</b><b class="ca">约 78.6 万㎡</b></div>
      <div class="kpi-bar"><div class="kb-l"><i style="width:100%"></i></div><div class="kb-r"><i style="width:52.2%"></i></div></div></div>
    <div class="kpi"><div class="kpi-t"><span>建筑覆盖率</span><span>宁大 vs 南审</span></div>
      <div class="kpi-v"><b class="cn">约 14.8%</b><b class="ca">约 14.3%</b></div>
      <div class="kpi-bar"><div class="kb-l"><i style="width:95%"></i></div><div class="kb-r"><i style="width:91.8%"></i></div></div></div>
    <div class="kpi"><div class="kpi-t"><span>估算容积率</span><span>宁大 vs 南审</span></div>
      <div class="kpi-v"><b class="cn">约 0.74</b><b class="ca">约 0.65</b></div>
      <div class="kpi-bar"><div class="kb-l"><i style="width:95%"></i></div><div class="kb-r"><i style="width:83.4%"></i></div></div></div>
  </section>

  <section class="toolbar">
    <div class="search-box">
      <input id="q" type="search" placeholder="搜索两校 161 项建筑名称、用途或编号（如：得一、真诚、敏行、包玉刚、体育）…">
      <div id="res" hidden></div>
    </div>
    <div class="tools">
      <button id="zOut">−</button>
      <span id="zLbl" style="min-width:48px;text-align:center;font-weight:700">100%</span>
      <button id="zIn">+</button>
      <button id="zReset">重置视角</button>
      <button id="btnSync" aria-pressed="true">同步缩放</button>
      <button id="btnLbl" aria-pressed="true">标注开关</button>
    </div>
  </section>

  <section class="legend">
    <div class="leg-g" id="catBar">
      <button class="leg-btn" data-cat="all" aria-pressed="true">全部功能</button>
      <button class="leg-btn" data-cat="教学"><i class="sw" style="background:#2E5E99"></i>教学</button>
      <button class="leg-btn" data-cat="科研"><i class="sw" style="background:#1D7E76"></i>科研</button>
      <button class="leg-btn" data-cat="行政"><i class="sw" style="background:#C45A3B"></i>行政</button>
      <button class="leg-btn" data-cat="生活"><i class="sw" style="background:#D8932F"></i>生活及活动</button>
      <button class="leg-btn" data-cat="体育"><i class="sw" style="background:#5E8F43"></i>体育</button>
      <button class="leg-btn" data-cat="文博"><i class="sw" style="background:#764F9A"></i>图书及文化</button>
      <button class="leg-btn" data-cat="医疗"><i class="sw" style="background:#BA4472"></i>医疗及医学</button>
    </div>
    <span style="font-size:12px;color:var(--muted)">点击地图建筑或标注即可查看占地、建面与用途详情 · 滚轮缩放 / 拖拽平移</span>
  </section>

  <section class="pairs">
    <strong style="margin-right:4px">同功能地标一键定位：</strong>{pair_btns}
  </section>

  <main id="viewMain" class="stage-pair">
    <article class="pane">
      <div class="pane-hd"><h2>宁波大学 · 主校区</h2><span>东区、西区与北区 · 2,160 × 2,160 m（终版）</span></div>
      <div class="vp" data-pane="N">{nbu_n_svg}</div>
    </article>
    <article class="pane">
      <div class="pane-hd"><h2>南京审计大学 · 浦口校区</h2><span>润泽湖轴与四大书院 · 2,160 × 2,160 m</span></div>
      <div class="vp" data-pane="P">{nau_p_svg}</div>
    </article>
  </main>

  <main id="viewAux" class="stage-aux" hidden>
    <article class="pane">
      <div class="pane-hd"><h2>宁波大学 · 梅山校区</h2><span>距主馆东南 33.7 km · 1,344 × 928 m（同比例）</span></div>
      <div class="vp aux-ms" data-pane="S">{nbu_s_svg}</div>
    </article>
    <article class="pane">
      <div class="pane-hd"><h2>南京审计大学 · 莫愁校区</h2><span>距主馆东南 13.8 km · 896 × 768 m（同比例）</span></div>
      <div class="vp aux-mc" data-pane="C">{nau_c_svg}</div>
    </article>
  </main>

  <main id="viewOv" class="overlay-wrap" hidden>
    <div class="ov-vp">{ov_svg}</div>
    <aside class="ov-ctrl">
      <h3 style="font-family:'Songti SC',serif;font-size:18px">同比例尺叠图比对</h3>
      <p style="font-size:12.5px;color:var(--sub)">两校建筑严格按 1:1 米制比例叠加（青绿为宁波大学主校区，砖红为南京审计大学浦口校区），可自由拖动偏移量直观对比校园格局与建筑尺度。</p>
      <label>南审东西平移（米）：<span id="oxVal">0</span><input id="ox" type="range" min="-700" max="700" value="0"></label>
      <label>南审南北平移（米）：<span id="oyVal">0</span><input id="oy" type="range" min="-700" max="700" value="0"></label>
      <label>南审旋转角度（度）：<span id="orVal">0</span><input id="or" type="range" min="-180" max="180" value="0"></label>
      <label>南审不透明度：<span id="opVal">65%</span><input id="op" type="range" min="15" max="95" value="65"></label>
      <button id="ovReset">复位对齐</button>
    </aside>
  </main>
</div>

<div id="drawer" hidden>
  <div class="dw-hd">
    <div><h3 id="dwName"></h3><div style="font-size:12px;color:var(--muted)" id="dwSub"></div></div>
    <button id="dwClose" style="padding:3px 8px">✕</button>
  </div>
  <div class="dw-meta" id="dwTags"></div>
  <div class="dw-grid" id="dwNums"></div>
  <p class="dw-p" id="dwUses"></p>
  <p class="dw-p" id="dwNotes" style="font-size:12px;color:var(--muted)"></p>
</div>

<dialog id="dirDlg">
  <div class="dlg-hd">
    <strong style="font-family:'Songti SC',serif;font-size:17px">两校主要建筑总目录（161 项）</strong>
    <div style="display:flex;gap:8px;flex-wrap:wrap">
      <select id="dSchool"><option value="all">全部学校</option><option value="宁波大学">宁波大学（100）</option><option value="南京审计大学">南京审计大学（61）</option></select>
      <select id="dCat"><option value="all">全部分区</option><option value="教学">教学</option><option value="科研">科研</option><option value="行政">行政</option><option value="生活">生活及活动</option><option value="体育">体育</option><option value="文博">图书及文化</option><option value="医疗">医疗及医学</option></select>
      <input id="dQ" type="search" placeholder="筛选名称或用途…" style="padding:4px 8px;border:1px solid var(--rule2);border-radius:5px">
      <button id="dClose">关闭</button>
    </div>
  </div>
  <div class="dlg-body">
    <table class="dir">
      <thead><tr><th>编号</th><th>学校 / 片区</th><th>分区</th><th>建筑名称</th><th style="text-align:right">占地(㎡)</th><th style="text-align:right">参考建面(㎡)</th><th>用途</th></tr></thead>
      <tbody id="dBody"></tbody>
    </table>
  </div>
</dialog>

<script>
const ITEMS = {json.dumps(items, ensure_ascii=False)};
const BY_ID = Object.fromEntries(ITEMS.map(x => [x.id, x]));
const $ = id => document.getElementById(id);
const $$ = sel => Array.from(document.querySelectorAll(sel));

let sync = true, zoom = 1, activeCat = 'all';
const pan = {{N:[0,0], P:[0,0], S:[0,0], C:[0,0]}};

function applyTransform(k) {{
  const vp = document.querySelector(`.vp[data-pane="${{k}}"]`);
  if (!vp) return;
  const svg = vp.querySelector('svg');
  const [tx, ty] = pan[k];
  svg.style.transform = `translate(${{tx}}px, ${{ty}}px) scale(${{zoom}})`;
}}
function applyAll() {{
  ['N','P','S','C'].forEach(applyTransform);
  $('zLbl').textContent = Math.round(zoom * 100) + '%';
}}

// Pan & zoom interactions
$$('.vp').forEach(vp => {{
  const k = vp.dataset.pane;
  let dragging = false, sx = 0, sy = 0, px0 = 0, py0 = 0;
  vp.addEventListener('pointerdown', e => {{
    if (e.target.closest('.building') || e.target.closest('.mapname')) return;
    dragging = true; sx = e.clientX; sy = e.clientY; [px0, py0] = pan[k];
    vp.setPointerCapture(e.pointerId);
  }});
  vp.addEventListener('pointermove', e => {{
    if (!dragging) return;
    const dx = e.clientX - sx, dy = e.clientY - sy;
    if (sync && (k==='N'||k==='P')) {{ pan.N = [px0+dx, py0+dy]; pan.P = [px0+dx, py0+dy]; applyTransform('N'); applyTransform('P'); }}
    else {{ pan[k] = [px0+dx, py0+dy]; applyTransform(k); }}
  }});
  vp.addEventListener('pointerup', () => dragging = false);
  vp.addEventListener('wheel', e => {{
    e.preventDefault();
    const factor = e.deltaY < 0 ? 1.18 : 1 / 1.18;
    const rect = vp.getBoundingClientRect();
    const mx = e.clientX - rect.left, my = e.clientY - rect.top;
    const nz = Math.max(1, Math.min(6, zoom * factor));
    const ratio = nz / zoom;
    const keys = (sync && (k==='N'||k==='P')) ? ['N','P'] : [k];
    keys.forEach(kk => {{ pan[kk] = [mx - (mx - pan[kk][0]) * ratio, my - (my - pan[kk][1]) * ratio]; }});
    zoom = nz; applyAll();
  }}, {{passive:false}});

  vp.addEventListener('click', e => {{
    const el = e.target.closest('.building, .mapname');
    if (!el) return;
    const id = el.dataset.id || el.dataset.ref;
    if (BY_ID[id]) showDetail(id);
  }});
}});

$('zIn').onclick = () => {{ zoom = Math.min(6, zoom * 1.25); applyAll(); }};
$('zOut').onclick = () => {{ zoom = Math.max(1, zoom / 1.25); if (zoom === 1) {{ pan.N=[0,0]; pan.P=[0,0]; pan.S=[0,0]; pan.C=[0,0]; }} applyAll(); }};
$('zReset').onclick = () => {{ zoom = 1; ['N','P','S','C'].forEach(k => pan[k]=[0,0]); applyAll(); }};
$('btnSync').onclick = e => {{ sync = !sync; e.currentTarget.setAttribute('aria-pressed', sync); }};
$('btnLbl').onclick = e => {{
  const on = e.currentTarget.getAttribute('aria-pressed') !== 'true';
  e.currentTarget.setAttribute('aria-pressed', on);
  $$('.campus-svg').forEach(s => s.classList.toggle('hide-lbl', !on));
}};

// Tabs
function switchTab(t) {{
  $('viewMain').hidden = t !== 'main';
  $('viewAux').hidden = t !== 'aux';
  $('viewOv').hidden = t !== 'ov';
  $('tabMain').setAttribute('aria-pressed', t === 'main');
  $('tabAux').setAttribute('aria-pressed', t === 'aux');
  $('tabOv').setAttribute('aria-pressed', t === 'ov');
}}
$('tabMain').onclick = () => switchTab('main');
$('tabAux').onclick = () => switchTab('aux');
$('tabOv').onclick = () => switchTab('ov');

// Category filter
$('catBar').addEventListener('click', e => {{
  const btn = e.target.closest('button[data-cat]');
  if (!btn) return;
  activeCat = btn.dataset.cat;
  $$('#catBar button').forEach(b => b.setAttribute('aria-pressed', b === btn));
  $$('.building, .zone-wash, .supp-areas, .leader, .mapname').forEach(el => {{
    const z = el.dataset.zone;
    el.classList.toggle('dim', activeCat !== 'all' && z && z !== activeCat);
  }});
}});

function showDetail(id, focus=false) {{
  const x = BY_ID[id]; if (!x) return;
  $$('.building.selected').forEach(el => el.classList.remove('selected'));
  document.querySelectorAll(`.building[data-id="${{id}}"]`).forEach(el => el.classList.add('selected'));
  if (focus) {{
    if (x.site === 'S' || x.site === 'C') switchTab('aux'); else switchTab('main');
  }}
  $('dwName').textContent = `${{x.id}} · ${{x.name}}`;
  $('dwSub').textContent = `${{x.school}} · ${{x.area}} · 网格 ${{x.cell}}`;
  $('dwTags').innerHTML = `<span class="dw-tag">${{x.cat}}</span>` + (x.floors ? `<span class="dw-tag">约 ${{x.floors}} 层</span>` : '');
  $('dwNums').innerHTML = `<div><div style="color:var(--muted);font-size:11px">水平投影占地</div><b>${{x.val ? '约 ' + x.val.toLocaleString() + ' ㎡' : '场地/待核'}}</b></div>` +
    `<div><div style="color:var(--muted);font-size:11px">参考建筑面积</div><b>${{x.gfa ? '约 ' + x.gfa.toLocaleString() + ' ㎡' : '—'}}</b></div>`;
  $('dwUses').textContent = '用途：' + x.uses;
  $('dwNotes').textContent = x.notes ? '说明：' + x.notes : '';
  $('drawer').hidden = false;
}}
$('dwClose').onclick = () => $('drawer').hidden = true;

// Paired landmark compare
$$('.pair-chip').forEach(btn => {{
  btn.onclick = () => {{
    switchTab('main');
    $$('.building.selected').forEach(el => el.classList.remove('selected'));
    [btn.dataset.n, btn.dataset.a].forEach(id => {{
      document.querySelectorAll(`.building[data-id="${{id}}"]`).forEach(el => el.classList.add('selected'));
    }});
    const n = BY_ID[btn.dataset.n], a = BY_ID[btn.dataset.a];
    $('dwName').textContent = `${{btn.dataset.role}} · 双校对照`;
    $('dwSub').textContent = `${{n.id}} ${{n.name}}  vs  ${{a.id}} ${{a.name}}`;
    $('dwTags').innerHTML = `<span class="dw-tag">宁大：约 ${{(n.val||0).toLocaleString()}} ㎡</span><span class="dw-tag">南审：约 ${{(a.val||0).toLocaleString()}} ㎡</span>`;
    $('dwNums').innerHTML = `<div><div style="color:var(--nbu);font-weight:700">宁波大学</div><div>${{n.name}}</div><div>占地：${{n.val?n.val.toLocaleString()+' ㎡':'—'}}</div></div>` +
      `<div><div style="color:var(--nau);font-weight:700">南京审计大学</div><div>${{a.name}}</div><div>占地：${{a.val?a.val.toLocaleString()+' ㎡':'—'}}</div></div>`;
    $('dwUses').textContent = `宁大：${{n.uses}} ｜ 南审：${{a.uses}}`;
    $('dwNotes').textContent = '两栋建筑已在左右同比例底图中同步高亮边框。';
    $('drawer').hidden = false;
  }};
}});

// Search
$('q').addEventListener('input', () => {{
  const v = $('q').value.trim().toLowerCase();
  if (!v) {{ $('res').hidden = true; return; }}
  const hits = ITEMS.filter(x => (x.id + x.name + x.uses + x.area + x.cat).toLowerCase().includes(v)).slice(0, 20);
  $('res').innerHTML = hits.length ? hits.map(x => `<button data-id="${{x.id}}"><b>${{x.id}}</b> <span>${{x.name}} <small style="color:var(--muted)">(${{x.school}} · ${{x.val?x.val.toLocaleString()+'㎡':'—'}})</small></span></button>`).join('') : '<div style="padding:10px;color:var(--muted)">无匹配结果</div>';
  $('res').hidden = false;
}});
$('res').addEventListener('click', e => {{
  const b = e.target.closest('button[data-id]'); if (!b) return;
  $('res').hidden = true; showDetail(b.dataset.id, true);
}});

// Directory modal
function renderDir() {{
  const sc = $('dSchool').value, ct = $('dCat').value, q = $('dQ').value.trim().toLowerCase();
  const rows = ITEMS.filter(x => (sc==='all'||x.school===sc) && (ct==='all'||x.cat===ct) && (!q||(x.id+x.name+x.uses+x.area).toLowerCase().includes(q)));
  $('dBody').innerHTML = rows.map(x => `<tr data-id="${{x.id}}"><td><b>${{x.id}}</b></td><td>${{x.school}}·${{x.area}}</td><td>${{x.cat}}</td><td><b>${{x.name}}</b></td><td style="text-align:right">${{x.val?x.val.toLocaleString():'—'}}</td><td style="text-align:right">${{x.gfa?x.gfa.toLocaleString():'—'}}</td><td>${{x.uses}}</td></tr>`).join('');
}}
$('btnDir').onclick = () => {{ renderDir(); $('dirDlg').showModal(); }};
$('dClose').onclick = () => $('dirDlg').close();
['dSchool','dCat','dQ'].forEach(id => $(id).addEventListener('input', renderDir));
$('dBody').addEventListener('click', e => {{
  const tr = e.target.closest('tr[data-id]'); if (!tr) return;
  $('dirDlg').close(); showDetail(tr.dataset.id, true);
}});

// Overlay controls
function updOv() {{
  const ox = +$('ox').value, oy = +$('oy').value, or = +$('or').value, op = +$('op').value;
  $('oxVal').textContent = ox; $('oyVal').textContent = oy; $('orVal').textContent = or; $('opVal').textContent = op + '%';
  const g = $('ovNau');
  g.setAttribute('transform', `translate(${{ox}} ${{oy}}) rotate(${{or}})`);
  g.setAttribute('fill-opacity', (op / 100).toFixed(2));
}}
['ox','oy','or','op'].forEach(id => $(id).addEventListener('input', updOv));
$('ovReset').onclick = () => {{ $('ox').value=0; $('oy').value=0; $('or').value=0; $('op').value=65; updOv(); }};
</script>
</body>
</html>"""

    out_path = OUT_DIR / "宁大与南审校园平面地图对比_终版.html"
    out_path.write_text(html, encoding="utf-8")
    print(f"Saved interactive HTML atlas: {out_path} ({out_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
