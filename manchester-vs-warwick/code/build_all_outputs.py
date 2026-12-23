#!/usr/bin/env python3
"""Assemble all final deliverables comparing The University of Manchester (exact measurements
& SVGs from prior final project) and The University of Warwick (June 2024 Official Master Campus Map
+ OSM WGS84 geometry + HESA Estates data):
1. Interactive Web Atlas: 曼大与华威校园平面地图对比_终版.html
2. Print-ready A2 Landscape 2-Page Vector Plates -> PDF + 4K PNGs:
   - 曼大与华威校园平面地图对比_终版.pdf
   - 曼大与华威校园平面对比_主图.png
   - 曼大与华威校园平面对比_分图与索引.png
3. Multi-sheet Formatted Excel Workbook: 曼大与华威主要建筑与空间指标对照.xlsx
4. Detailed Analytical Report: 曼大与华威校园建筑清单与空间布局对比报告.md
"""
import json
import math
import os
import re
import subprocess
import zipfile
from html import escape

REF_HTML = "/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与哥伦比亚大学_精修版/曼大与哥大校园平面地图对比_精修版.html"
WK_ITEMS_PATH = "/Users/zhangqiyue/Desktop/room/warwick_work/warwick_items.json"
WK_SVGS_DIR = "/Users/zhangqiyue/Desktop/room/warwick_work/svgs"
WORK_DIR = "/Users/zhangqiyue/Desktop/room/warwick_work"
OUT_DIR = "/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与华威大学_终版"
os.makedirs(OUT_DIR, exist_ok=True)

# 1. Extract verbatim Manchester items, SVGs (M, R, A), and overlay paths from prior final project
ref_html = open(REF_HTML, "r", encoding="utf-8").read()
ref_items = json.loads(re.search(r"const ITEMS = (\[.*?\]);", ref_html, re.S).group(1))
M_ITEMS = [x for x in ref_items if x["id"].startswith("M")]
assert len(M_ITEMS) == 84, f"Expected 84 Manchester items, got {len(M_ITEMS)}"

def extract_svg(site_code):
    m = re.search(rf'<svg[^>]*data-site="{site_code}"[^>]*>.*?</svg>', ref_html, re.S)
    assert m, f"Missing SVG for site {site_code}"
    return re.sub(r'data-id="w[A-Z]-([A-Z]\d+)"', r'data-id="\1"', m.group(0))

SVG_M = extract_svg("M")
SVG_R = extract_svg("R")
SVG_A = extract_svg("A")
ov_base_m = re.search(r'<g id="ovBase"[^>]*>(.*?)</g>', ref_html, re.S)
assert ov_base_m, "Missing ovBase in ref HTML"
OV_M_PATHS = ov_base_m.group(1)

# 2. Load Warwick items & SVGs
WK_ITEMS_RAW = json.load(open(WK_ITEMS_PATH, "r", encoding="utf-8"))
W_ITEMS = []
for x in WK_ITEMS_RAW:
    rec = dict(x)
    rec["gfa_est"] = x["gfa"]
    rec["gfa_basis"] = x["gfabasis"]
    rec["hatch"] = bool(x["partner"])
    rec["kind"] = x["type"]
    rec["display_name"] = f"{x['name']}（{x['name_cn']}）"
    W_ITEMS.append(rec)

def load_wk_svg(code):
    return open(os.path.join(WK_SVGS_DIR, f"svg_{code}.svg"), "r", encoding="utf-8").read()

SVG_W = load_wk_svg("W")
SVG_C = load_wk_svg("C")
SVG_G = load_wk_svg("G")
OV_W_PATHS = open(os.path.join(WK_SVGS_DIR, "ov_W_paths.txt"), "r", encoding="utf-8").read()

ALL_ITEMS = M_ITEMS + W_ITEMS
assert len(ALL_ITEMS) == 164  # 84 Manchester + 80 Warwick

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

def cat_stats(items, exclude_partner=False):
    out = {}
    pool = [x for x in items if not (exclude_partner and x.get("partner"))]
    for c in CAT_ORDER:
        sub = [x for x in pool if x["cat"] == c]
        out[c] = (len(sub), sum(x.get("val") or 0 for x in sub), sum(x.get("gfa_est") or x.get("gfa") or 0 for x in sub))
    return out

M_CAT = cat_stats(M_ITEMS, exclude_partner=False)
W_CAT = cat_stats(W_ITEMS, exclude_partner=True)
M_FP_LIST = sum(v[1] for v in M_CAT.values())
W_FP_LIST = sum(v[1] for v in W_CAT.values())
W_GFA_LIST = sum(v[2] for v in W_CAT.values())
assert sum(v[0] for v in M_CAT.values()) == 84 and M_FP_LIST == 225180
assert sum(v[0] for v in W_CAT.values()) == 78 and W_FP_LIST == 247760 and W_GFA_LIST == 630355

# ==============================================================================
# DELIVERABLE 1: INTERACTIVE WEB ATLAS (曼大与华威校园平面地图对比_终版.html)
# ==============================================================================
COMPASS_SVG = """<svg viewBox="0 0 28 36" aria-hidden="true">
  <text x="14" y="8" text-anchor="middle" font-size="8.5" font-weight="700" fill="#1C2A35">N</text>
  <polygon points="14,11 20,31 14,26.5 8,31" fill="#1C2A35"/>
  <polygon points="14,12.5 19,29.5 14,25.5" fill="#FAF8F2"/>
</svg>"""

OV_SVG = f"""<svg id="ovSvg" class="ov-mono" viewBox="-1120 -1120 2240 2240" fill-rule="evenodd" stroke-linejoin="round">
<defs><pattern id="ovGrid" width="200" height="200" patternUnits="userSpaceOnUse"><path d="M200 0H0V200" fill="none" stroke="#C5BEB0" stroke-width="1.2" opacity="0.55"/></pattern></defs>
<rect x="-1120" y="-1120" width="2240" height="2240" fill="#F4F1EA"/>
<rect x="-1080" y="-1080" width="2160" height="2160" fill="url(#ovGrid)" stroke="#B7B0A1" stroke-width="2"/>
<line x1="-1080" y1="0" x2="1080" y2="0" stroke="#9EA6AC" stroke-width="1.4" stroke-dasharray="10,8"/>
<line x1="0" y1="-1080" x2="0" y2="1080" stroke="#9EA6AC" stroke-width="1.4" stroke-dasharray="10,8"/>
<g id="ovBase" opacity="0.86">{OV_M_PATHS}</g>
<g id="ovTop" opacity="0.78">{OV_W_PATHS}</g>
</svg>"""

PAIRS_DATA = [
    {"role": "主图书馆",     "m": "M36", "w": "W01"},
    {"role": "旗舰工科/智造", "m": "M08", "w": "W16"},
    {"role": "商学院",       "m": "M12", "w": "W08"},
    {"role": "文化艺术地标", "m": "M31", "w": "W02"},
    {"role": "校级行政总部", "m": "M29", "w": "W30"},
    {"role": "医学院主体",   "m": "M59", "w": "W56"},
    {"role": "前沿科研中心", "m": "M69", "w": "W17"},
    {"role": "学生会中心",   "m": "M48", "w": "W32"},
    {"role": "旗舰体育馆",   "m": "M06", "w": "W50"},
    {"role": "主力本科宿舍", "m": "M62", "w": "W47"},
]

pair_chips_html = "".join(
    f'<button type="button" class="pair-chip" data-m="{p["m"]}" data-w="{p["w"]}" data-role="{p["role"]}">{p["role"]}</button>'
    for p in PAIRS_DATA
)

# Manchester Purple #6B4E91 vs Warwick Deep Emerald Teal #146E62
INTERACTIVE_HTML = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>两校校园平面地图对比 · 曼彻斯特大学 / 英国华威大学</title>
<style>
:root {{
  --paper: #F6F3EC;
  --card: #FCFBF7;
  --surface: #EFECE3;
  --ink: #1C2A35;
  --sub: #4B5D69;
  --muted: #6C7D87;
  --rule: #D3CCC0;
  --rule-strong: #B4AC9E;
  --uom: #6B4E91;
  --uom-soft: #EDE7F4;
  --uow: #146E62;
  --uow-soft: #E0F1EE;
  --shadow: 0 10px 32px rgba(24, 38, 48, 0.12);
}}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; background: var(--paper); color: var(--ink); font: 14px/1.5 "PingFang SC", "Hiragino Sans GB", "Avenir Next", -apple-system, sans-serif; -webkit-font-smoothing: antialiased; }}
h1, h2, h3, p {{ margin: 0; }}
button, input, select {{ font: inherit; color: inherit; }}
a {{ color: #0F5C52; text-underline-offset: 3px; text-decoration-color: #9AC9C1; }}
button {{
  background: var(--card); border: 1px solid var(--rule); border-radius: 6px;
  padding: 6px 11px; cursor: pointer; white-space: nowrap;
  display: inline-flex; align-items: center; gap: 6px; font-weight: 500;
}}
button:hover {{ background: #F0ECE2; border-color: #A6B2B4; }}
button:focus-visible, input:focus-visible, select:focus-visible {{ outline: 2px solid var(--uow); outline-offset: 2px; }}
button:disabled {{ opacity: .38; pointer-events: none; }}
button[aria-pressed="true"] {{ background: var(--uow-soft); border-color: #7BB7AE; color: #0E4E45; font-weight: 600; }}
[hidden] {{ display: none !important; }}

.shell {{ max-width: 1920px; margin: 0 auto; padding: 14px clamp(14px, 2.2vw, 38px) 26px; }}

.masthead {{
  display: flex; align-items: flex-end; justify-content: space-between; gap: 16px; flex-wrap: wrap;
  padding-bottom: 13px; border-bottom: 2px solid var(--ink); position: relative;
}}
.masthead::after {{ content: ""; position: absolute; left: 0; right: 0; bottom: -5px; height: 1px; background: var(--rule-strong); }}
.mh-kicker {{ font-family: "Avenir Next", sans-serif; font-size: 10.5px; letter-spacing: .16em; color: var(--uow); font-weight: 700; text-transform: uppercase; margin-bottom: 3px; }}
.mh-title {{ display: flex; align-items: baseline; gap: 12px; flex-wrap: wrap; }}
.mh-title h1 {{ font-family: "Songti SC", "STSong", "PingFang SC", serif; font-size: clamp(22px, 2vw, 31px); font-weight: 700; letter-spacing: .03em; line-height: 1.15; }}
.mh-sub {{ font-size: 14px; color: var(--sub); font-weight: 500; }}
.mh-actions {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }}
.mode-tabs {{ display: flex; background: var(--surface); border: 1px solid var(--rule-strong); border-radius: 7px; padding: 2px; gap: 2px; }}
.mode-tabs button {{ border: 0; background: transparent; padding: 6px 13px; border-radius: 5px; font-size: 13px; color: var(--sub); }}
.mode-tabs button[aria-pressed="true"] {{ background: var(--ink); color: #FAF8F2; box-shadow: 0 1px 4px rgba(0,0,0,.15); }}
.icon-btn {{ font-size: 13px; padding: 7px 11px; }}

.kpi-strip {{ margin-top: 14px; display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 10px; }}
.kpi-card {{ background: var(--card); border: 1px solid var(--rule); border-radius: 8px; padding: 9px 12px 8px; display: flex; flex-direction: column; gap: 5px; }}
.kc-title {{ font-size: 11.5px; font-weight: 600; color: var(--muted); display: flex; justify-content: space-between; align-items: center; }}
.kc-who {{ font-size: 10px; font-weight: 500; color: #7C8B94; display: inline-flex; align-items: center; gap: 4px; }}
.kc-who i {{ width: 6px; height: 6px; border-radius: 50%; display: inline-block; }}
.kc-who .dm {{ background: var(--uom); }}
.kc-who .dw {{ background: var(--uow); }}
.kc-nums {{ display: flex; align-items: baseline; justify-content: space-between; gap: 4px; font-variant-numeric: tabular-nums; font-family: "Avenir Next", "PingFang SC", sans-serif; }}
.kc-nums b {{ font-size: 14.5px; font-weight: 700; white-space: nowrap; }}
.kc-nums b span {{ font-size: 11px; font-weight: 500; color: var(--muted); margin-left: 2px; }}
.kc-nums .cm {{ color: var(--uom); }}
.kc-nums .cw {{ color: var(--uow); }}
.kc-nums .vs {{ font-style: normal; font-size: 11px; color: #9BA5AC; }}
.kc-bars {{ display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }}
.kb-l, .kb-r {{ height: 5px; background: #E9E4D9; border-radius: 3px; overflow: hidden; display: flex; }}
.kb-l {{ justify-content: flex-end; }}
.kb-l span {{ display: block; height: 100%; background: linear-gradient(90deg, #8F70B5, var(--uom)); border-radius: 3px; }}
.kb-r span {{ display: block; height: 100%; background: linear-gradient(90deg, var(--uow), #2D9A8B); border-radius: 3px; }}

.toolbar {{ margin-top: 12px; display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }}
.search-wrap {{ position: relative; flex: 1 1 300px; max-width: 460px; z-index: 30; }}
.search-wrap svg {{ position: absolute; left: 11px; top: 50%; transform: translateY(-50%); pointer-events: none; color: var(--muted); }}
#q {{ width: 100%; background: var(--card); border: 1px solid var(--rule-strong); border-radius: 7px; padding: 7px 12px 7px 34px; font-size: 13.5px; color: var(--ink); }}
#results {{ position: absolute; left: 0; right: 0; top: calc(100% + 5px); background: var(--card); border: 1px solid var(--rule-strong); border-radius: 8px; box-shadow: var(--shadow); max-height: 52vh; overflow: auto; padding: 5px; }}
#results button {{ width: 100%; border: 0; text-align: left; justify-content: flex-start; padding: 7px 9px; white-space: normal; border-radius: 5px; }}
#results button:hover {{ background: var(--surface); }}
#results .rid {{ font-family: "Avenir Next", sans-serif; font-size: 12px; font-weight: 700; color: var(--muted); min-width: 38px; }}
#results small {{ display: block; font-size: 11.5px; color: var(--muted); font-weight: 400; }}
#results em {{ display: block; padding: 12px; color: var(--muted); font-style: normal; text-align: center; }}

.tool-group {{ display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }}
.tool-sep {{ width: 1px; height: 22px; background: var(--rule); margin: 0 3px; }}
.step-btn {{ padding: 4px 10px; font-size: 17px; line-height: 1.2; font-weight: 600; }}
#zoomOut {{ font-family: "Avenir Next", sans-serif; font-variant-numeric: tabular-nums; font-size: 13px; font-weight: 700; min-width: 46px; text-align: center; color: var(--ink); }}
.layer-btn {{ font-size: 12.5px; padding: 5px 9px; }}

.legend-row {{ margin-top: 10px; padding: 8px 0 9px; border-top: 1px solid var(--rule); border-bottom: 1px solid var(--rule); display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }}
.legend-btns {{ display: flex; align-items: center; gap: 5px; flex-wrap: wrap; }}
.leg-btn {{ border-color: transparent; background: transparent; padding: 4px 8px; font-size: 12.5px; color: var(--sub); }}
.leg-btn:hover {{ background: var(--surface); border-color: var(--rule); }}
.leg-btn[aria-pressed=true] {{ background: var(--card); border-color: var(--rule-strong); color: var(--ink); box-shadow: 0 1px 3px rgba(0,0,0,.06); }}
i.sw {{ width: 12px; height: 12px; border-radius: 3px; border: 1px solid transparent; display: inline-block; flex: none; }}
.leg-meta {{ font-size: 12px; color: var(--muted); display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }}
.leg-ctx {{ display: inline-flex; align-items: center; gap: 5px; }}
.sw-hatch {{ background: repeating-linear-gradient(-45deg, #1D7E76, #1D7E76 3px, #FAF8F2 3px, #FAF8F2 5px); border-color: #11524D; }}
.sw-dm {{ width: 9px; height: 9px; background: #FAF8F2; border: 1.6px solid #62717A; transform: rotate(45deg); display: inline-block; margin: 0 2px; flex: none; }}
#catSummary {{ font-weight: 600; color: var(--uow); }}

.pair-bar {{ margin-top: 9px; display: flex; align-items: center; gap: 7px; flex-wrap: wrap; font-size: 12.5px; color: var(--sub); }}
.pair-bar-lbl {{ font-weight: 700; color: var(--ink); margin-right: 2px; }}
.pair-chip {{ font-size: 12px; padding: 4px 10px; border-radius: 99px; background: var(--card); border: 1px solid var(--rule); color: var(--sub); }}
.pair-chip:hover {{ border-color: var(--uow); color: var(--uow); background: var(--uow-soft); }}
.pair-chip[aria-pressed=true] {{ background: var(--ink); color: #FAF8F2; border-color: var(--ink); }}

.stage-pair {{ margin-top: 12px; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: clamp(12px, 1.5vw, 24px); }}
.stage-aux {{ margin-top: 12px; display: grid; grid-template-columns: minmax(0, 896fr) minmax(0, 1000fr); gap: clamp(12px, 1.4vw, 20px); align-items: start; }}
.map-pane {{ min-width: 0; background: var(--card); border: 1px solid var(--rule-strong); border-radius: 10px; overflow: hidden; box-shadow: 0 3px 14px rgba(28, 42, 53, 0.06); display: flex; flex-direction: column; }}
.pane-hd {{ padding: 10px 15px; border-bottom: 1px solid var(--rule); display: flex; align-items: baseline; justify-content: space-between; gap: 8px; flex-wrap: wrap; background: linear-gradient(180deg, #FDFCF9, #F7F4EC); }}
.pane-title {{ display: flex; align-items: baseline; gap: 9px; }}
.pane-title h2 {{ font-family: "Songti SC", "STSong", "PingFang SC", serif; font-size: clamp(17px, 1.35vw, 22px); font-weight: 700; }}
.pane-en {{ font-family: "Baskerville", "Georgia", serif; font-style: italic; font-size: 13px; color: var(--muted); }}
.pane-tag {{ font-size: 12px; font-weight: 600; color: var(--uom); }}
.map-pane.uow-pane .pane-tag {{ color: var(--uow); }}

.viewport {{ position: relative; width: 100%; aspect-ratio: 1 / 1; overflow: hidden; background: #EAE6DC; cursor: grab; user-select: none; -webkit-user-select: none; touch-action: none; }}
.map-pane.aux-uk .viewport {{ aspect-ratio: 896 / 768; }}
.map-pane.aux-wk .viewport {{ aspect-ratio: 625 / 500; }}
.viewport.grabbing {{ cursor: grabbing; }}
.viewport.ruler-mode {{ cursor: crosshair !important; }}
.viewport svg.campus-svg {{ display: block; width: 100%; height: 100%; font-family: "PingFang SC", "Hiragino Sans GB", "Avenir Next", sans-serif; }}

.campus-svg .layer-ground, .campus-svg .layer-shadows, .campus-svg .layer-context,
.campus-svg .layer-trees, .campus-svg .layer-grid, .campus-svg .place {{ pointer-events: none; }}
.campus-svg .building {{ cursor: pointer; pointer-events: visiblePainted; transition: opacity .15s ease; }}
.campus-svg .mapname {{ cursor: pointer; pointer-events: all; transition: opacity .15s ease; }}
.campus-svg .building:hover .b-shape {{ filter: brightness(1.08); stroke: #111F29; stroke-width: 3.2; }}
.campus-svg .building.selected .b-shape {{ stroke: #111F29; stroke-width: 4.2; filter: drop-shadow(0 0 6px rgba(255,255,255,0.95)); }}
.campus-svg .dim {{ opacity: 0.12 !important; }}
.campus-svg .leader.dim, .campus-svg .mapname.dim {{ opacity: 0.06 !important; pointer-events: none; }}
.hide-labels .labelLayer, .hide-labels .place, .hide-labels .liveNames {{ display: none; }}
.hide-trees .layer-trees {{ display: none; }}
.hide-shadows .layer-shadows {{ display: none; }}
.hide-grid .layer-grid {{ display: none; }}
.hide-halos .layer-halos {{ display: none; }}
.hide-surr .surrounding-label, .hide-surr .surrounding-leader {{ display: none; }}
.campus-svg.adaptive .labelLayer {{ display: none; }}
.campus-svg .liveNames {{ pointer-events: none; }}
.campus-svg .liveNames .live-pill {{ pointer-events: all; cursor: pointer; }}
.campus-svg .pin-ring {{ fill: none; stroke: #111F29; stroke-width: 3.2; pointer-events: none; }}
.campus-svg .pin-core {{ fill: #FFFFFF; stroke: #111F29; stroke-width: 2.2; pointer-events: none; }}
.campus-svg .ruler-g {{ pointer-events: none; }}

.hud-compass {{ position: absolute; top: 10px; right: 10px; width: 34px; height: 40px; background: rgba(252, 251, 247, 0.92); border: 1px solid var(--rule-strong); border-radius: 7px; display: flex; align-items: center; justify-content: center; box-shadow: 0 2px 8px rgba(0,0,0,.07); pointer-events: none; }}
.hud-compass svg {{ width: 24px; height: 32px; }}
.hud-scale {{ position: absolute; left: 10px; bottom: 10px; background: rgba(252, 251, 247, 0.93); border: 1px solid var(--rule-strong); border-radius: 5px; padding: 4px 9px; display: flex; align-items: center; gap: 7px; font-family: "Avenir Next", "PingFang SC", sans-serif; font-size: 11.5px; font-weight: 700; color: var(--ink); pointer-events: none; box-shadow: 0 2px 6px rgba(0,0,0,.06); }}
.scale-line {{ display: inline-block; height: 6px; border: 1.5px solid var(--ink); border-top: 0; border-bottom-width: 2px; }}
.hud-ruler-badge {{ position: absolute; top: 10px; left: 10px; background: rgba(28, 42, 53, 0.94); color: #FAF8F2; padding: 5px 11px; border-radius: 6px; font-size: 12.5px; font-weight: 600; font-variant-numeric: tabular-nums; box-shadow: 0 3px 12px rgba(0,0,0,.18); }}
.pane-foot {{ padding: 8px 14px; border-top: 1px solid var(--rule); background: #F8F5EE; display: flex; align-items: center; justify-content: space-between; gap: 10px; font-size: 12px; color: var(--sub); }}
.pf-span {{ font-family: "Avenir Next", "PingFang SC", sans-serif; font-weight: 600; color: var(--muted); white-space: nowrap; }}

.overlay-stage {{ margin-top: 12px; display: grid; grid-template-columns: minmax(0, 1fr) 330px; gap: 16px; align-items: start; }}
.overlay-canvas-card {{ background: var(--card); border: 1px solid var(--rule-strong); border-radius: 10px; overflow: hidden; box-shadow: 0 3px 14px rgba(28, 42, 53, 0.06); }}
.overlay-viewport {{ position: relative; width: 100%; height: min(74vh, 780px); background: #EFECE3; overflow: hidden; cursor: move; user-select: none; -webkit-user-select: none; touch-action: none; }}
.overlay-viewport svg {{ display: block; width: 100%; height: 100%; }}
.ov-mono #ovBase .ov-m {{ fill: #7E4E9E !important; stroke: #47255E; stroke-width: 1.1; }}
.ov-mono #ovTop .ov-w {{ fill: #146E62 !important; stroke: #0B4039; stroke-width: 1.1; }}
.overlay-panel {{ background: var(--card); border: 1px solid var(--rule-strong); border-radius: 10px; padding: 15px 16px; display: flex; flex-direction: column; gap: 13px; }}
.overlay-panel h3 {{ font-family: "Songti SC", "STSong", "PingFang SC", serif; font-size: 17px; border-bottom: 1px solid var(--rule); padding-bottom: 8px; }}
.ov-desc {{ font-size: 12.5px; color: var(--sub); line-height: 1.55; }}
.ov-ctrl {{ display: flex; flex-direction: column; gap: 5px; font-size: 12.5px; }}
.ov-ctrl label {{ display: flex; justify-content: space-between; font-weight: 600; color: var(--ink); }}
.ov-ctrl.m input[type=range] {{ width: 100%; accent-color: var(--uom); }}
.ov-ctrl.w input[type=range] {{ width: 100%; accent-color: var(--uow); }}
.ov-presets {{ display: grid; grid-template-columns: 1fr; gap: 6px; }}
.ov-presets button {{ justify-content: flex-start; font-size: 12.5px; padding: 7px 10px; }}
.ov-readout {{ background: var(--surface); border: 1px solid var(--rule); border-radius: 6px; padding: 8px 10px; font-size: 12px; color: var(--sub); font-variant-numeric: tabular-nums; }}
.ov-legend {{ display: flex; gap: 14px; font-size: 12.5px; font-weight: 600; }}
.ov-legend span {{ display: inline-flex; align-items: center; gap: 6px; }}
.ov-legend i {{ width: 12px; height: 12px; border-radius: 3px; display: inline-block; }}

#readout {{ position: fixed; right: 20px; bottom: 20px; z-index: 40; width: min(460px, 94vw); max-height: 58vh; overflow: auto; background: var(--card); border: 1px solid var(--rule-strong); border-top: 4px solid var(--accent, var(--uow)); border-radius: 10px; padding: 15px 18px 16px; box-shadow: var(--shadow); }}
#readout .rd-top {{ display: flex; justify-content: space-between; align-items: center; font-size: 12px; color: var(--muted); }}
#readout h3 {{ font-family: "Songti SC", "STSong", "PingFang SC", serif; font-size: 18.5px; margin: 5px 0 6px; color: var(--ink); }}
#readout .rd-use {{ font-size: 13.5px; color: var(--ink); line-height: 1.5; }}
#readout .rd-metrics {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin: 10px 0; padding: 9px 0; border-block: 1px solid var(--rule); }}
#readout .rd-metrics div small {{ display: block; font-size: 11px; color: var(--muted); }}
#readout .rd-metrics div b {{ font-family: "Avenir Next", "PingFang SC", sans-serif; font-size: 14px; color: var(--ink); font-variant-numeric: tabular-nums; }}
#readout .rd-note {{ font-size: 12px; color: var(--sub); line-height: 1.5; margin-top: 6px; }}
#readout .rd-links {{ display: flex; flex-wrap: wrap; gap: 8px 14px; margin-top: 10px; font-size: 12px; }}
.close-x {{ padding: 1px 8px; font-size: 18px; line-height: 22px; border-color: transparent; background: transparent; }}

#pairReadout {{ position: fixed; left: 50%; bottom: 18px; transform: translateX(-50%); z-index: 38; width: min(800px, 95vw); background: var(--card); border: 1px solid var(--rule-strong); border-top: 3px solid var(--ink); border-radius: 10px; padding: 12px 16px; box-shadow: var(--shadow); }}
.pr-hd {{ display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px; }}
.pr-hd strong {{ font-size: 14px; color: var(--ink); }}
.pr-cols {{ display: grid; grid-template-columns: 1fr 1px 1fr; gap: 14px; align-items: start; }}
.pr-div {{ background: var(--rule); height: 100%; }}
.pr-side h4 {{ margin: 0 0 3px; font-size: 15px; }}
.pr-side.m h4 {{ color: var(--uom); }}
.pr-side.w h4 {{ color: var(--uow); }}
.pr-side .pr-stat {{ font-size: 12px; font-weight: 600; color: var(--sub); margin-bottom: 3px; font-variant-numeric: tabular-nums; }}
.pr-side p {{ font-size: 12px; color: var(--muted); line-height: 1.45; }}

#hover {{ position: fixed; z-index: 50; pointer-events: none; max-width: 360px; background: rgba(24, 38, 48, 0.94); color: #FAF8F2; padding: 6px 11px; border-radius: 6px; font-size: 12.5px; line-height: 1.4; box-shadow: 0 4px 16px rgba(0,0,0,.22); }}
#hover small {{ display: block; color: #C2D0D6; font-size: 11px; }}

dialog {{ margin: auto; border: 1px solid var(--rule-strong); border-radius: 12px; background: var(--card); color: var(--ink); padding: 20px 22px; width: min(1140px, 95vw); max-height: 88vh; overflow: hidden; box-shadow: 0 18px 50px rgba(18,30,40,.28); }}
dialog::backdrop {{ background: rgba(22, 34, 44, 0.48); backdrop-filter: blur(2px); }}
.dlg-hd {{ display: flex; align-items: center; justify-content: space-between; padding-bottom: 10px; border-bottom: 1px solid var(--rule); }}
.dlg-hd h3 {{ font-family: "Songti SC", "STSong", "PingFang SC", serif; font-size: 20px; }}
.dir-bar {{ display: flex; gap: 8px; flex-wrap: wrap; align-items: center; margin: 12px 0; }}
.dir-bar input, .dir-bar select {{ background: #FFF; border: 1px solid var(--rule-strong); border-radius: 6px; padding: 6px 10px; font-size: 13px; }}
.dir-bar input {{ flex: 1 1 200px; }}
.dir-wrap {{ max-height: calc(88vh - 170px); overflow: auto; border: 1px solid var(--rule); border-radius: 7px; }}
.dir-wrap table {{ width: 100%; border-collapse: collapse; font-size: 12.5px; }}
.dir-wrap thead {{ position: sticky; top: 0; background: var(--surface); z-index: 2; }}
.dir-wrap th, .dir-wrap td {{ padding: 8px 10px; text-align: left; border-bottom: 1px solid #EAE5DA; }}
.dir-wrap tbody tr {{ cursor: pointer; }}
.dir-wrap tbody tr:hover {{ background: #F3EFE5; }}
.dir-wrap .num {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
.tag-part {{ font-size: 10px; font-weight: 700; color: #11524D; background: #DDF0ED; border: 1px solid #96CFC7; border-radius: 3px; padding: 1px 4px; margin-left: 4px; }}

#aboutDlg {{ width: min(820px, 94vw); overflow: auto; }}
#aboutDlg h4 {{ margin: 14px 0 5px; font-size: 14.5px; color: var(--uow); }}
#aboutDlg p {{ font-size: 13px; color: var(--sub); line-height: 1.65; margin-bottom: 8px; }}
#aboutDlg table {{ width: 100%; border-collapse: collapse; font-size: 12.5px; margin: 8px 0 10px; font-variant-numeric: tabular-nums; }}
#aboutDlg th, #aboutDlg td {{ padding: 6px 8px; border-bottom: 1px solid var(--rule); text-align: left; }}
#aboutDlg th {{ background: var(--surface); font-weight: 700; }}
#aboutDlg .num {{ text-align: right; }}

.page-footer {{ margin-top: 16px; padding-top: 11px; border-top: 1px solid var(--rule); display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; font-size: 12px; color: var(--muted); }}

@media (max-width: 1100px) {{ .kpi-strip {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }} .overlay-stage {{ grid-template-columns: 1fr; }} }}
@media (max-width: 820px) {{ .kpi-strip {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} .stage-pair, .stage-aux {{ grid-template-columns: 1fr; }} .pr-cols {{ grid-template-columns: 1fr; }} .pr-div {{ display: none; }} }}
</style>
</head>
<body>
<div class="shell">
  <header class="masthead">
    <div>
      <div class="mh-kicker">Comparative Campus Cartography · Same-Scale Interactive Plan Atlas</div>
      <div class="mh-title">
        <h1>两校校园平面地图对比</h1>
        <span class="mh-sub">曼彻斯特大学 / 英国华威大学</span>
      </div>
    </div>
    <div class="mh-actions">
      <div class="mode-tabs" role="tablist" aria-label="对比视图模式">
        <button id="tabPair" type="button" aria-pressed="true">并排主校区 (1:8000)</button>
        <button id="tabOverlay" type="button" aria-pressed="false">1:1 叠合透视</button>
        <button id="tabAux" type="button" aria-pressed="false">曼大分图与华威核心详图</button>
      </div>
      <button id="btnKpiToggle" type="button" class="icon-btn" aria-pressed="true">数据对比</button>
      <button id="btnDir" type="button" class="icon-btn">建筑清单 (164)</button>
      <button id="btnAbout" type="button" class="icon-btn">空间布局与核算口径</button>
    </div>
  </header>

  <section class="kpi-strip" id="kpiStrip" aria-label="两校空间尺度与密度对比">
    <div class="kpi-card">
      <div class="kc-title"><span>主校园用地（同口径）</span><span class="kc-who"><i class="dm"></i>曼大 · 华威<i class="dw"></i></span></div>
      <div class="kc-nums"><b class="cm">89.0<span>万㎡</span></b><i class="vs">vs</i><b class="cw">约 193.2<span>万㎡</span></b></div>
      <div class="kc-bars"><div class="kb-l"><span style="width:46.1%"></span></div><div class="kb-r"><span style="width:100.0%"></span></div></div>
    </div>
    <div class="kpi-card">
      <div class="kc-title"><span>建筑占地（基底）</span><span class="kc-who"><i class="dm"></i>曼大 · 华威<i class="dw"></i></span></div>
      <div class="kc-nums"><b class="cm">约 24.7<span>万㎡</span></b><i class="vs">vs</i><b class="cw">约 24.8<span>万㎡</span></b></div>
      <div class="kc-bars"><div class="kb-l"><span style="width:99.6%"></span></div><div class="kb-r"><span style="width:100.0%"></span></div></div>
    </div>
    <div class="kpi-card">
      <div class="kc-title"><span>总建筑面积（GFA）</span><span class="kc-who"><i class="dm"></i>曼大 · 华威<i class="dw"></i></span></div>
      <div class="kc-nums"><b class="cm">约 101.4<span>万㎡</span></b><i class="vs">vs</i><b class="cw">约 63.0<span>万㎡</span></b></div>
      <div class="kc-bars"><div class="kb-l"><span style="width:100.0%"></span></div><div class="kb-r"><span style="width:62.1%"></span></div></div>
    </div>
    <div class="kpi-card">
      <div class="kc-title"><span>建筑覆盖率</span><span class="kc-who"><i class="dm"></i>曼大 · 华威<i class="dw"></i></span></div>
      <div class="kc-nums"><b class="cm">约 28%</b><i class="vs">vs</i><b class="cw">约 13%</b></div>
      <div class="kc-bars"><div class="kb-l"><span style="width:100.0%"></span></div><div class="kb-r"><span style="width:46.1%"></span></div></div>
    </div>
    <div class="kpi-card">
      <div class="kc-title"><span>估算容积率 (FAR)</span><span class="kc-who"><i class="dm"></i>曼大 · 华威<i class="dw"></i></span></div>
      <div class="kc-nums"><b class="cm">约 1.12</b><i class="vs">vs</i><b class="cw">约 0.32</b></div>
      <div class="kc-bars"><div class="kb-l"><span style="width:100.0%"></span></div><div class="kb-r"><span style="width:28.6%"></span></div></div>
    </div>
  </section>

  <div class="toolbar" id="toolbarMap">
    <div class="search-wrap" id="searchWrap">
      <svg width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 20 20"><circle cx="8.5" cy="8.5" r="5.5"/><path d="M13 13l4.5 4.5"/></svg>
      <input id="q" type="search" autocomplete="off" placeholder="搜索 164 项建筑、编号或用途（⌘K），如 NAIC、Oculus、Arts Centre、WBS、Stopford" aria-label="搜索建筑">
      <div id="results" hidden></div>
    </div>
    <div class="tool-group">
      <button id="btnZoomOut" type="button" class="step-btn" title="同步缩小">−</button>
      <output id="zoomOut">100%</output>
      <button id="btnZoomIn" type="button" class="step-btn" title="同步放大">+</button>
      <button id="btnReset" type="button" class="layer-btn">恢复全图</button>
      <span class="tool-sep"></span>
      <button id="btnRuler" type="button" class="layer-btn" aria-pressed="false" title="在任意地图上点击两点测量直线距离">测距</button>
      <span class="tool-sep"></span>
      <button id="togLabels" type="button" class="layer-btn" aria-pressed="true">标注</button>
      <button id="togTrees" type="button" class="layer-btn" aria-pressed="true">乔木</button>
      <button id="togShadows" type="button" class="layer-btn" aria-pressed="true">阴影</button>
      <button id="togGrid" type="button" class="layer-btn" aria-pressed="true">网格</button>
      <button id="togHalos" type="button" class="layer-btn" aria-pressed="true">底晕</button>
      <button id="togSurr" type="button" class="layer-btn" aria-pressed="true">周边地标</button>
    </div>
  </div>

  <div class="legend-row" id="legendRow">
    <div class="legend-btns">
      <button type="button" class="leg-btn" data-cat="" aria-pressed="true">全部功能</button>
      <button type="button" class="leg-btn" data-cat="教学" aria-pressed="false"><i class="sw" style="background:#2E5E99;border-color:#1C3D66"></i><span>教学</span></button>
      <button type="button" class="leg-btn" data-cat="科研" aria-pressed="false"><i class="sw" style="background:#1D7E76;border-color:#11524D"></i><span>科研</span></button>
      <button type="button" class="leg-btn" data-cat="行政" aria-pressed="false"><i class="sw" style="background:#C45A3B;border-color:#873822"></i><span>行政</span></button>
      <button type="button" class="leg-btn" data-cat="生活" aria-pressed="false"><i class="sw" style="background:#D8932F;border-color:#946017"></i><span>生活及活动</span></button>
      <button type="button" class="leg-btn" data-cat="体育" aria-pressed="false"><i class="sw" style="background:#5E8F43;border-color:#3B5E28"></i><span>体育</span></button>
      <button type="button" class="leg-btn" data-cat="文博" aria-pressed="false"><i class="sw" style="background:#764F9A;border-color:#4C3068"></i><span>图书及文化</span></button>
      <button type="button" class="leg-btn" data-cat="医疗" aria-pressed="false"><i class="sw" style="background:#BA4472;border-color:#7D284A"></i><span>医疗及医学</span></button>
    </div>
    <div class="leg-meta">
      <span class="leg-ctx"><i class="sw" style="background:#DCD8CE;border-color:#B5B0A3"></i>周边建筑/停车楼</span>
      <span class="leg-ctx"><i class="sw-dm"></i>周边地标（灰色）</span>
      <span class="leg-ctx"><i class="sw" style="background:#C9DCBF;border-color:#93B387"></i>绿地林带</span>
      <span class="leg-ctx"><i class="sw" style="background:#B3D1DC;border-color:#7FA9BA"></i>湖泊水系</span>
      <span class="leg-ctx"><i class="sw sw-hatch"></i>合作园区/旧址</span>
      <span id="catSummary">共收录 164 项（曼大 84 · 华威 80）</span>
    </div>
  </div>

  <div class="pair-bar" id="pairBar">
    <span class="pair-bar-lbl">典型建筑 1:1 联动直达：</span>
    {pair_chips_html}
  </div>

  <!-- MODE 1: SIDE-BY-SIDE MAIN CAMPUSES (BOTH STRICT 2160 x 2160 m) -->
  <section class="stage-pair" id="stagePair">
    <article class="map-pane uom-pane" data-pane="M">
      <div class="pane-hd">
        <div class="pane-title"><h2>曼彻斯特大学</h2><span class="pane-en">The University of Manchester</span></div>
        <span class="pane-tag">牛津路与萨克维尔街片区（沿用终版实测）</span>
      </div>
      <div class="viewport" id="viewM" aria-label="曼彻斯特大学平面图">
        {SVG_M}
        <div class="hud-compass" title="正北朝上">{COMPASS_SVG}</div>
        <div class="hud-scale"><i id="barM" class="scale-line"></i><span id="lenM">200 m</span></div>
        <div class="hud-ruler-badge" id="rbadgeM" hidden></div>
      </div>
      <div class="pane-foot">
        <span class="pf-note">城市廊道型：沿牛津路单轴密集串联工理文商医；主图收录 82 项（另 2 处远端飞地见分图）</span>
        <span class="pf-span" id="spanM">视野宽 2,160 m</span>
      </div>
    </article>

    <article class="map-pane uow-pane" data-pane="W">
      <div class="pane-hd">
        <div class="pane-title"><h2>英国华威大学</h2><span class="pane-en">The University of Warwick</span></div>
        <span class="pane-tag">中心校区、湖畔、克莱菲尔德、韦斯特伍德与吉比特山全景</span>
      </div>
      <div class="viewport" id="viewW" aria-label="英国华威大学平面图">
        {SVG_W}
        <div class="hud-compass" title="正北朝上">{COMPASS_SVG}</div>
        <div class="hud-scale"><i id="barW" class="scale-line"></i><span id="lenW">200 m</span></div>
        <div class="hud-ruler-badge" id="rbadgeW" hidden></div>
      </div>
      <div class="pane-foot">
        <span class="pf-note">绿地公园型：全校六大片区完整落位于同一 2.16×2.16 km 园林画幅内（全表 80 项同框）</span>
        <span class="pf-span" id="spanW">视野宽 2,160 m</span>
      </div>
    </article>
  </section>

  <!-- MODE 2: 1:1 DRAGGABLE METRIC OVERLAY -->
  <section class="overlay-stage" id="stageOverlay" hidden>
    <div class="overlay-canvas-card">
      <div class="pane-hd">
        <div class="pane-title"><h2>两校 1:1 真实尺度叠合透视</h2><span class="pane-en">Direct Metric Footprint Overlay</span></div>
        <span class="pane-tag" style="color:var(--uow)">拖动华威大学轮廓自由叠合 · 滚轮缩放</span>
      </div>
      <div class="overlay-viewport" id="ovViewport">
        {OV_SVG}
        <div class="hud-compass">{COMPASS_SVG}</div>
        <div class="hud-scale"><i id="barOV" class="scale-line"></i><span id="lenOV">200 m</span></div>
      </div>
    </div>
    <aside class="overlay-panel">
      <h3>叠合控制台</h3>
      <p class="ov-desc">两校建筑轮廓均按严格米制坐标绘制（网格 200 m）。可直接拖动深青绿色的华威大学全校建筑轮廓叠合于紫色的曼彻斯特大学牛津路走廊之上，直观对比“近乎相等的建筑基底（24.8 vs 24.7 万㎡）”如何在“圈层园林铺展”与“城市走廊集聚”下呈现迥异形态。</p>
      <div class="ov-legend">
        <span><i style="background:#7E4E9E"></i>曼彻斯特大学主校区</span>
        <span><i style="background:#146E62"></i>华威大学全景（六大片区）</span>
      </div>
      <div class="ov-ctrl m">
        <label><span>曼彻斯特大学透明度</span><span id="ovOpMVal">86%</span></label>
        <input id="ovOpM" type="range" min="0.1" max="1" step="0.02" value="0.86">
      </div>
      <div class="ov-ctrl w">
        <label><span>华威大学透明度</span><span id="ovOpWVal">78%</span></label>
        <input id="ovOpW" type="range" min="0.1" max="1" step="0.02" value="0.78">
      </div>
      <button id="ovMonoBtn" type="button" aria-pressed="true">双色轮廓模式（点击切换功能色）</button>
      <div class="ov-presets">
        <button type="button" data-ov="center">复位 · 两校图幅中心对齐</button>
        <button type="button" data-ov="lib">华威主图书馆 → 叠合曼大主图书馆</button>
        <button type="button" data-ov="naic">华威 NAIC（巴塔查亚楼）→ 叠合曼大 Nancy Rothwell 工程楼</button>
        <button type="button" data-ov="wbs">华威商学院（WBS）→ 叠合曼大商学院（AMBS）</button>
        <button type="button" data-ov="arts">华威艺术中心 → 叠合曼大老四方院</button>
      </div>
      <div class="ov-readout" id="ovOffset">华威相对曼大偏移：ΔX = 0 m，ΔY = 0 m（1 : 1 真实米制叠合）</div>
    </aside>
  </section>

  <!-- MODE 3: MANCHESTER INSETS (1:8000) & WARWICK CORE ENLARGEMENTS (1:5000) -->
  <section class="stage-aux" id="stageAux" hidden>
    <article class="map-pane uom-pane aux-uk" data-pane="R">
      <div class="pane-hd">
        <div class="pane-title"><h2>曼大分图 1 · 丁斯盖特</h2><span class="pane-en">Deansgate · 1 : 8 000</span></div>
        <span class="pane-tag">距主馆西北约 2.0 km · 宽 896 m</span>
      </div>
      <div class="viewport" id="viewR" aria-label="曼大 · 丁斯盖特平面图">
        {SVG_R}
        <div class="hud-compass" title="正北朝上">{COMPASS_SVG}</div>
        <div class="hud-scale"><i id="barR" class="scale-line"></i><span id="lenR">200 m</span></div>
        <div class="hud-ruler-badge" id="rbadgeR" hidden></div>
      </div>
      <div class="pane-foot">
        <span class="pf-note">约翰·赖兰兹图书馆（M83），市中心独立特藏阅览与手稿档案空间</span>
        <span class="pf-span" id="spanR">视野宽 896 m</span>
      </div>
    </article>

    <article class="map-pane uow-pane aux-wk" data-pane="C">
      <div class="pane-hd">
        <div class="pane-title"><h2>华威详图 1 · 中心教学与人文艺术核</h2><span class="pane-en">Central Academic Core · 1 : 5 000</span></div>
        <span class="pane-tag">主图中心 1.6× 局部放大 · 宽 625 m</span>
      </div>
      <div class="viewport" id="viewC" aria-label="华威 · 中心教学与人文艺术核">
        {SVG_C}
        <div class="hud-compass" title="正北朝上">{COMPASS_SVG}</div>
        <div class="hud-scale"><i id="barC" class="scale-line"></i><span id="lenC">100 m</span></div>
        <div class="hud-ruler-badge" id="rbadgeC" hidden></div>
      </div>
      <div class="pane-foot">
        <span class="pf-note">细览高密中枢：主图书馆、人文艺术楼、奥库勒斯、艺术中心、评议会楼、社科、商学院与学生会</span>
        <span class="pf-span" id="spanC">视野宽 625 m</span>
      </div>
    </article>

    <article class="map-pane uom-pane aux-uk" data-pane="A">
      <div class="pane-hd">
        <div class="pane-title"><h2>曼大分图 2 · 法洛菲尔德</h2><span class="pane-en">Fallowfield · 1 : 8 000</span></div>
        <span class="pane-tag">距主馆东南约 2.8 km · 宽 896 m</span>
      </div>
      <div class="viewport" id="viewA" aria-label="曼大 · 法洛菲尔德平面图">
        {SVG_A}
        <div class="hud-compass" title="正北朝上">{COMPASS_SVG}</div>
        <div class="hud-scale"><i id="barA" class="scale-line"></i><span id="lenA">200 m</span></div>
        <div class="hud-ruler-badge" id="rbadgeA" hidden></div>
      </div>
      <div class="pane-foot">
        <span class="pf-note">阿米蒂奇体育中心（M84）、室外球场及南部飞地学生宿舍村</span>
        <span class="pf-span" id="spanA">视野宽 896 m</span>
      </div>
    </article>

    <article class="map-pane uow-pane aux-wk" data-pane="G">
      <div class="pane-hd">
        <div class="pane-title"><h2>华威详图 2 · WMG 智造与数理科研群</h2><span class="pane-en">WMG &amp; STEM Innovation Core · 1 : 5 000</span></div>
        <span class="pane-tag">主图北核 1.6× 局部放大 · 宽 625 m</span>
      </div>
      <div class="viewport" id="viewG" aria-label="华威 · WMG与数理科研群">
        {SVG_G}
        <div class="hud-compass" title="正北朝上">{COMPASS_SVG}</div>
        <div class="hud-scale"><i id="barG" class="scale-line"></i><span id="lenG">100 m</span></div>
        <div class="hud-ruler-badge" id="rbadgeG" hidden></div>
      </div>
      <div class="pane-foot">
        <span class="pf-note">细览 WMG 汽车创新中心（NAIC）、IMC、IDL、塞曼数学楼、MSB、计算机系与科技园衔接带</span>
        <span class="pf-span" id="spanG">视野宽 625 m</span>
      </div>
    </article>
  </section>

  <footer class="page-footer">
    <span>资料来源：<a href="https://documents.manchester.ac.uk/display.aspx?DocID=6507#page=1" target="_blank" rel="noreferrer">曼大校园总图 10.26</a> · <a href="https://www.manchester.ac.uk/about/maps/interactive-map/" target="_blank" rel="noreferrer">曼大互动地图</a> · <a href="https://warwick.ac.uk/about/visiting/maps/mastercampusmap_brandcolours_jun24_webv1.pdf" target="_blank" rel="noreferrer">华威官方校园总图 (Jun 2024)</a> · <a href="https://campus.warwick.ac.uk/" target="_blank" rel="noreferrer">华威互动地图 (MazeMap)</a> · HESA Estates Record</span>
    <span>底图数据 <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">© OpenStreetMap contributors · ODbL</a> · 2026.12.23</span>
  </footer>
</div>

<aside id="readout" role="region" aria-live="polite" hidden>
  <div class="rd-top"><span id="rdTop"></span><button id="btnCloseDetail" type="button" class="close-x" aria-label="关闭">×</button></div>
  <div id="rdBody"></div>
</aside>

<aside id="pairReadout" role="region" aria-live="polite" hidden>
  <div class="pr-hd"><strong id="prTitle"></strong><button id="btnClosePair" type="button" class="close-x" aria-label="关闭">×</button></div>
  <div class="pr-cols" id="prBody"></div>
</aside>

<div id="hover" hidden></div>

<dialog id="dirDlg">
  <div class="dlg-hd"><h3>两校主要建筑总览与定位索引（共 164 项）</h3><button id="btnCloseDir" type="button" class="close-x">×</button></div>
  <div class="dir-bar">
    <select id="dirScope" aria-label="范围">
      <option value="all">全部校区（164）</option>
      <option value="M">曼彻斯特大学（84）</option>
      <option value="W">英国华威大学全部（80）</option>
      <option value="W_cen">华威 · 中心校区含 WMG 与中心宿舍（46）</option>
      <option value="W_lak">华威 · 湖畔与克莱菲尔德区（9）</option>
      <option value="W_gib">华威 · 吉比特山医学校区（8）</option>
      <option value="W_wst">华威 · 韦斯特伍德与科技园（17）</option>
    </select>
    <select id="dirCat" aria-label="功能">
      <option value="">全部功能</option>
      <option value="教学">教学</option><option value="科研">科研</option><option value="行政">行政</option>
      <option value="生活">生活及活动</option><option value="体育">体育</option><option value="文博">图书及文化</option><option value="医疗">医疗及医学</option>
    </select>
    <input id="dirQ" type="search" placeholder="筛选编号、名称或用途…">
    <span id="dirCount" style="font-size:12.5px;color:var(--muted)"></span>
  </div>
  <div class="dir-wrap">
    <table>
      <thead><tr><th>编号</th><th>建筑名称（点击定位）</th><th>片区</th><th>用途</th><th class="num">占地 (㎡)</th><th class="num">参考建面 (㎡)</th><th class="num">层/高</th><th class="num">网格</th></tr></thead>
      <tbody id="dirBody"></tbody>
    </table>
  </div>
</dialog>

<dialog id="aboutDlg">
  <div class="dlg-hd"><h3>空间布局差异与用地、占地、容积率核算口径</h3><button id="btnCloseAbout" type="button" class="close-x">×</button></div>
  <h4>一、核心空间指标对照（主校区同口径）</h4>
  <table>
    <thead><tr><th>学校与片区</th><th class="num">校园用地(万㎡)</th><th class="num">建筑占地(万㎡)</th><th class="num">总建面(万㎡)</th><th class="num">覆盖率</th><th class="num">容积率</th><th class="num">等效层数</th></tr></thead>
    <tbody>
      <tr><td><b>曼彻斯特大学（市区四大片区 · 终版基准）</b></td><td class="num">89.0</td><td class="num">24.7</td><td class="num">101.4</td><td class="num">28%</td><td class="num"><b>1.12</b></td><td class="num">4.1 层</td></tr>
      <tr><td><b>英国华威大学（主校园五片区校有主体 · 基准）</b></td><td class="num">193.2</td><td class="num">24.8</td><td class="num">63.0</td><td class="num">13%</td><td class="num"><b>0.32</b></td><td class="num">2.5 层</td></tr>
      <tr><td>　├ 中心校区（教学科研 + WMG + 中心宿舍 + 林地）</td><td class="num">83.2</td><td class="num">15.4</td><td class="num">42.2</td><td class="num">19%</td><td class="num">0.51</td><td class="num">2.7 层</td></tr>
      <tr><td>　├ 湖畔宿舍区（Heronbank / Lakeside / Sherbourne）</td><td class="num">26.0</td><td class="num">2.7</td><td class="num">7.4</td><td class="num">10%</td><td class="num">0.28</td><td class="num">2.8 层</td></tr>
      <tr><td>　├ 克莱菲尔德区（新村 + 体育中心 + 南翼大运动场）</td><td class="num">48.3</td><td class="num">2.0</td><td class="num">4.5</td><td class="num">4%</td><td class="num">0.09</td><td class="num">2.2 层</td></tr>
      <tr><td>　├ 韦斯特伍德校区（教学、米尔本楼、网球田径与宿舍）</td><td class="num">24.5</td><td class="num">2.8</td><td class="num">5.1</td><td class="num">12%</td><td class="num">0.21</td><td class="num">1.8 层</td></tr>
      <tr><td>　└ 吉比特山校区（医学院与生命科学园，核心界 7.3 万㎡）</td><td class="num">11.3</td><td class="num">1.8</td><td class="num">3.9</td><td class="num">16%</td><td class="num">0.34</td><td class="num">2.1 层</td></tr>
    </tbody>
  </table>
  <h4>二、曼彻斯特大学测量口径（100% 沿用前次终版实测）</h4>
  <p>完全沿用前次终版项目数据（M01–M84 共 84 项，清单基底合计 225,180 ㎡；市区四大片区用地 89.04 万㎡、总建筑占地约 24.71 万㎡、总建面约 101.44 万㎡，扣地下 1.30 万㎡后估算容积率约 1.12），不含焦德雷尔班克天文台等远郊地产。</p>
  <h4>三、英国华威大学测量口径与官方 HESA 交叉核验</h4>
  <p>以华威大学官方总图（Jun 2024 Master Campus Map）及 MazeMap 互动目录为基准，剔除 2026 年已拆除复绿的白田（Whitefields）旧低层宿舍及外环 5 座多层停车楼（基底 1.55 万㎡），收录 80 项主要建筑（78 项校有主体 + 2 项合作机构：华威科技园核心 W79 与 WMG 青年工程师学院 W80，以斜线区分不计入校有合计）。78 项校有楼宇 WGS84 轮廓实测基底合计 247,760 ㎡（占 OSM 主校界 R2437023 内非停车建筑总基底的 98.2%）；估算总建面（GFA）630,355 ㎡（优先采用官方公开建面：NAIC 33,000、体育中心 13,650、FAB 13,260、Bluebell 16,727、Oculus 8,488、IBRB 7,000、MSB 6,000、EIC 4,100、DAC 2,400 ㎡），与 HESA 公布全校净内部总面积 GIA 589,778 ㎡ 呈 1.07× 精确外墙/内面积比例（与曼大 GFA/GIA 口径完全一致）。OSM 连续主校界实测用地 193.21 万㎡（193.2 公顷；广义校产含周边农林与 Wellesbourne 分部约 290 公顷）。</p>
  <h4>四、两校校园空间布局与功能分区核心差异</h4>
  <p>两校构成了英国高教校园规划史的经典双极范本：建筑基底总量几乎相等（曼大 24.7 万㎡ vs 华威 24.8 万㎡），但<b>曼彻斯特大学</b>为 19 世纪红砖都市廊道型，在 89 万㎡ 紧凑市区用地内叠建出 101.4 万㎡ 总建面（容积率 1.12、平均 4.1 层），学研功能占比高达 56.7% 而宿舍外溢至 2.8 km 外法洛菲尔德；<b>华威大学</b>为 1965 年“平板玻璃”市郊公园单校型，坐拥 193.2 万㎡ 连续园林用地，以“中心步行学研核 + 环绕式多村落宿舍 + 湖泊湿地与 33 公顷运动场”同心圈层展开，生活住宿占地高达 40.9%（近曼大 3 倍），建筑覆盖率仅 13%、容积率仅 0.32，实现了完整的一体化全寄宿生态社区与产学研（WMG + 科技园）深度融合。</p>
</dialog>

<script>
const ITEMS = {json.dumps(ALL_ITEMS, ensure_ascii=False)};
const BY_ID = Object.fromEntries(ITEMS.map(r => [r.id, r]));
const PAL = {{"教学":{{"fill":"#2E5E99","stroke":"#1C3D66","wash":"#DCE7F4","label":"教学","en":"Academic"}},"科研":{{"fill":"#1D7E76","stroke":"#11524D","wash":"#D5EAE7","label":"科研","en":"Research"}},"行政":{{"fill":"#C45A3B","stroke":"#873822","wash":"#F3DDD5","label":"行政","en":"Administration"}},"生活":{{"fill":"#D8932F","stroke":"#946017","wash":"#F6E8CE","label":"生活及活动","en":"Living & Student Life"}},"体育":{{"fill":"#5E8F43","stroke":"#3B5E28","wash":"#DFEAD7","label":"体育","en":"Sports & Athletics"}},"文博":{{"fill":"#764F9A","stroke":"#4C3068","wash":"#E7DEF0","label":"图书及文化","en":"Libraries & Culture"}},"医疗":{{"fill":"#BA4472","stroke":"#7D284A","wash":"#F2D8E2","label":"医疗及医学","en":"Medicine & Health"}}}};
const FRAMES = {{"M":[0,0,2160,2160],"W":[0,0,2160,2160],"R":[0,0,896,768],"A":[0,0,896,768],"C":[0,0,625,500],"G":[0,0,625,500]}};
const NS = 'http://www.w3.org/2000/svg';

const $ = id => document.getElementById(id);
const $$ = sel => Array.from(document.querySelectorAll(sel));
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const esc = s => String(s ?? '').replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');

const ALIASES = {{
  M36: '主馆 主图书馆 曼大图书馆 main library',
  M12: '曼彻斯特商学院 ambs business school',
  M08: '南希 罗斯韦尔 工程楼 mecd nancy rothwell',
  M69: '国家石墨烯研究院 graphene ngi',
  M59: '医学楼 医学院 stopford',
  M48: '学生会 学生活动中心 students union',
  M06: '萨格登体育中心 sugden sports',
  M83: '约翰 赖兰兹 图书馆 john rylands',
  M84: '阿米蒂奇体育中心 法洛菲尔德 armitage fallowfield',
  W01: '华威图书馆 主图书馆 warwick library',
  W02: '华威艺术中心 音乐厅 arts centre mead gallery butterworth',
  W03: '人文艺术学部 fab faculty of arts',
  W04: '奥库勒斯 公共教学中心 oculus',
  W05: '社会科学 经济 法学院 social sciences',
  W08: '华威商学院 wbs business school scarman',
  W16: '巴塔查亚勋爵楼 国家汽车创新中心 naic wmg bhattacharyya',
  W17: '国际制造中心 imc wmg',
  W18: '塞曼楼 数学 统计 zeeman maths statistics',
  W19: '数学科学楼 msb mathematical sciences',
  W21: '国际数字实验室 idl',
  W29: '评议会楼 行政中心 senate house',
  W30: '大学行政大厦 university house learning grid',
  W32: '学生会 copper rooms students union suhq',
  W40: '鲁茨宿舍 rootes residences',
  W41: '蓝铃花宿舍 bluebell',
  W47: '苍鹭岸 湖畔宿舍 heronbank lakeside',
  W49: '舍伯恩宿舍 sherbourne',
  W50: '体育与健康中心 游泳馆 sports and wellness hub',
  W52: '克莱菲尔德新村 cryfield village townhouses',
  W56: '华威医学院 生命科学 吉比特山 medical school gibbet hill life sciences',
  W58: '生物医学研究大楼 ibrb',
  W64: '米尔本科研楼 核磁共振 millburn house nmr',
  W65: '网球中心 tennis centre',
  W76: '韦斯特伍德宿舍 westwood residences',
  W79: '华威科技园 science park venture centre',
  W80: 'wmg青年工程师学院 utc academy'
}};

let mode = 'pair';
let zoom = 1;
let focusCat = '';
let selectedIds = new Set();
let rulerOn = false;
const fields = {{}};
const rulerState = {{}};

function activeFields() {{
  if (mode === 'pair') return [fields.M, fields.W];
  if (mode === 'aux') return [fields.R, fields.C, fields.A, fields.G];
  return [];
}}

function updateViews() {{
  activeFields().forEach(p => {{
    const w = p.W / zoom, h = p.H / zoom;
    const minX = p.cx - (p.W - w) / 2, maxX = p.cx + (p.W - w) / 2;
    const minY = p.cy - (p.H - h) / 2, maxY = p.cy + (p.H - h) / 2;
    p.x = clamp(p.x, minX, maxX);
    p.y = clamp(p.y, minY, maxY);
    p.svg.setAttribute('viewBox', `${{(p.x - w / 2).toFixed(1)}} ${{(p.y - h / 2).toFixed(1)}} ${{w.toFixed(1)}} ${{h.toFixed(1)}}`);
    const rect = p.svg.getBoundingClientRect();
    if (rect.width > 0) {{
      const pxPerM = rect.width / w;
      const nice = [500, 200, 100, 50, 20, 10].find(v => v * pxPerM <= 110) || 10;
      $('bar' + p.k).style.width = Math.round(nice * pxPerM) + 'px';
      $('len' + p.k).textContent = nice + ' m';
      $('span' + p.k).textContent = `视野宽 ${{Math.round(w).toLocaleString('zh-CN')}} m`;
    }}
    refreshLiveLabels(p);
  }});
  $('zoomOut').textContent = Math.round(zoom * 100) + '%';
  $('btnZoomOut').disabled = zoom <= 1.001;
  $('btnZoomIn').disabled = zoom >= 5.99;
}}

function setZoom(z, pane, normPt) {{
  const prev = zoom;
  zoom = clamp(z, 1, 6);
  if (pane && normPt) {{
    pane.x += normPt[0] * pane.W * (1 / prev - 1 / zoom);
    pane.y += normPt[1] * pane.H * (1 / prev - 1 / zoom);
  }}
  updateViews();
}}

function refreshLiveLabels(p) {{
  const showAdaptive = (zoom > 1.75 || !!focusCat) && !document.body.classList.contains('hide-labels') && ('MWRA'.includes(p.k));
  p.svg.classList.toggle('adaptive', showAdaptive);
  let layer = p.svg.querySelector('.liveNames');
  if (!showAdaptive) {{ layer?.remove(); return; }}
  if (!layer) {{
    layer = document.createElementNS(NS, 'g');
    layer.setAttribute('class', 'liveNames');
    p.svg.appendChild(layer);
  }}
  const vb = p.svg.viewBox.baseVal;
  const rect = p.svg.getBoundingClientRect();
  if (!rect.width) return;
  const pxPerM = rect.width / vb.width;
  const inView = ITEMS.filter(r =>
    r.site === p.k && r.anchor && r.anchor.length === 2 &&
    (!focusCat || r.cat === focusCat) &&
    r.anchor[0] >= vb.x + 12 && r.anchor[0] <= vb.x + vb.width - 12 &&
    r.anchor[1] >= vb.y + 12 && r.anchor[1] <= vb.y + vb.height - 12
  ).sort((a, b) => (selectedIds.has(b.id) ? 1 : 0) - (selectedIds.has(a.id) ? 1 : 0) || (b.val || 0) - (a.val || 0));

  const placed = [];
  const parts = [];
  const fsPx = 11.5;
  const fs = fsPx / pxPerM;
  for (const r of inView) {{
    let label = r.short || r.name.split('（')[0];
    if (label.length > 32) label = label.replace('Alliance Manchester Business School', 'AMBS').replace('Prof. Lord Bhattacharyya Building', 'Lord Bhattacharyya (NAIC)').replace('Warwick Medical School & Life Sciences Main Complex', 'Warwick Medical School');
    const [ax, ay] = r.anchor;
    const sel = selectedIds.has(r.id);
    const approxChars = Array.from(label).reduce((s, ch) => s + (ch.charCodeAt(0) > 127 ? 1 : 0.57), 0);
    const pw = (approxChars * fsPx + 22) / pxPerM;
    const ph = (fsPx + 9) / pxPerM;
    const bx = clamp(ax - pw / 2, vb.x + 6 / pxPerM, vb.x + vb.width - pw - 6 / pxPerM);
    const ly = sel ? ay + (24 / pxPerM) : ay;
    const by = clamp(ly - ph / 2, vb.y + 6 / pxPerM, vb.y + vb.height - ph - 6 / pxPerM);
    const box = [bx, by, bx + pw, by + ph];
    if (!sel && placed.some(b => !(b[2] + 4 / pxPerM < box[0] || box[2] + 4 / pxPerM < b[0] || b[3] + 4 / pxPerM < box[1] || box[3] + 4 / pxPerM < b[1]))) continue;
    placed.push(box);
    const c = PAL[r.cat].fill;
    const cy = by + ph / 2;
    parts.push(
      `<g class="live-pill" data-ref="${{r.id}}">` +
      `<rect x="${{box[0].toFixed(1)}}" y="${{box[1].toFixed(1)}}" width="${{pw.toFixed(1)}}" height="${{ph.toFixed(1)}}" rx="${{(4.5 / pxPerM).toFixed(1)}}" fill="#FCFBF7" fill-opacity="0.96" stroke="${{sel ? '#1C2A35' : c}}" stroke-width="${{(sel ? 2.0 : 1.0) / pxPerM}}"/>` +
      `<circle cx="${{(box[0] + 8.5 / pxPerM).toFixed(1)}}" cy="${{cy.toFixed(1)}}" r="${{(3.3 / pxPerM).toFixed(1)}}" fill="${{c}}"/>` +
      `<text x="${{(box[0] + 15.5 / pxPerM).toFixed(1)}}" y="${{(cy + 0.5 / pxPerM).toFixed(1)}}" dominant-baseline="central" font-size="${{fs.toFixed(2)}}" font-weight="${{sel ? 700 : 600}}" fill="#162530">${{esc(label)}}</text>` +
      `</g>`
    );
  }}
  layer.innerHTML = parts.join('');
}}

function setCategory(cat) {{
  focusCat = cat;
  $$('.leg-btn').forEach(b => b.setAttribute('aria-pressed', b.dataset.cat === cat));
  $$('[data-zone]').forEach(el => el.classList.toggle('dim', !!cat && el.dataset.zone !== cat));
  if (cat) {{
    const mCnt = ITEMS.filter(r => r.id.startsWith('M') && r.cat === cat).length;
    const wCnt = ITEMS.filter(r => r.id.startsWith('W') && r.cat === cat).length;
    $('catSummary').textContent = `${{PAL[cat].label}}：曼大 ${{mCnt}} 项 / 华威 ${{wCnt}} 项`;
  }} else {{
    $('catSummary').textContent = '共收录 164 项（曼大 84 · 华威 80）';
  }}
  activeFields().forEach(refreshLiveLabels);
}}

function clearPins() {{
  $$('.building.selected').forEach(e => e.classList.remove('selected'));
  $$('.pin-group').forEach(e => e.remove());
}}
function addPin(site, anchor, color) {{
  const p = fields[site];
  if (!p || !anchor || anchor.length < 2) return;
  const g = document.createElementNS(NS, 'g');
  g.setAttribute('class', 'pin-group');
  g.innerHTML = `<circle class="pin-ring" cx="${{anchor[0]}}" cy="${{anchor[1]}}" r="20" stroke="${{color}}" opacity="0.65"/><circle class="pin-core" cx="${{anchor[0]}}" cy="${{anchor[1]}}" r="6.5"/>`;
  const ln = p.svg.querySelector('.liveNames');
  p.svg.insertBefore(g, ln || null);
}}

function closeDetail() {{
  selectedIds.clear();
  clearPins();
  $('readout').hidden = true;
  $('pairReadout').hidden = true;
  $$('.pair-chip').forEach(b => b.setAttribute('aria-pressed', 'false'));
  activeFields().forEach(refreshLiveLabels);
}}

function showDetail(rawId, focus = false) {{
  const id = String(rawId || '').replace(/^w[A-Z]-/, '');
  const r = BY_ID[id];
  if (!r) return;
  closeDetail();
  selectedIds.add(id);
  if (focus && r.site) {{
    const targetMode = 'MW'.includes(r.site) ? 'pair' : 'aux';
    if (mode !== targetMode) switchMode(targetMode);
    const p = fields[r.site];
    p.x = r.anchor[0]; p.y = r.anchor[1];
    setZoom(Math.max(zoom, 2.5));
  }}
  if (focusCat && r.cat !== focusCat) setCategory('');
  // Highlight in active viewports containing this id
  Object.values(fields).forEach(p => {{
    const el = p.svg.querySelector(`.building[data-id="${{id}}"]`);
    if (el) el.classList.add('selected');
  }});
  if (r.site && fields[r.site]) {{
    addPin(r.site, r.anchor, PAL[r.cat].fill);
    refreshLiveLabels(fields[r.site]);
  }}
  const fp = r.val ? '约 ' + r.val.toLocaleString('zh-CN') + ' ㎡' : '—';
  const gfaVal = r.gfa_est ? '约 ' + r.gfa_est.toLocaleString('zh-CN') + ' ㎡' : (r.gfa ? '约 ' + r.gfa.toLocaleString('zh-CN') + ' ㎡' : '未公开');
  const flHt = (r.floors ? `${{r.floors}} 层` : '—') + (r.high ? ` / ${{r.high}} m` : '');
  const links = [
    ...(r.sources || []).slice(0, 2).map((u, i) => `<a href="${{esc(u)}}" target="_blank" rel="noreferrer">官方资料 ${{i + 1}} ↗</a>`),
    ...(r.edges || []).slice(0, 2).map((u, i) => `<a href="${{esc(u)}}" target="_blank" rel="noreferrer">地理轮廓 ${{i + 1}} ↗</a>`),
  ].join('');
  const titleStr = r.name_cn ? `${{r.name}}（${{r.name_cn}}）` : r.name;
  $('readout').style.setProperty('--accent', PAL[r.cat].fill);
  $('rdTop').innerHTML = `<span><b>${{r.id}}</b>${{r.num ? ' · 校图 ' + esc(r.num) : ''}} · ${{esc(r.school)}} · ${{esc(r.area)}} · 网格 <b>${{esc(r.cell)}}</b>${{r.partner ? ' · 合作机构' : ''}}</span>`;
  $('rdBody').innerHTML =
    `<h3>${{esc(titleStr)}}</h3>` +
    `<p class="rd-use">${{esc(r.uses)}}</p>` +
    `<div class="rd-metrics">` +
      `<div><small>参考占地（${{esc(r.fbasis || '估算')}}）</small><b>${{fp}}</b></div>` +
      `<div><small>参考总建面</small><b>${{gfaVal}}</b></div>` +
      `<div><small>层数 / 屋高</small><b>${{flHt}}</b></div>` +
    `</div>` +
    (r.gfa_basis ? `<p class="rd-note"><strong>建面口径：</strong>${{esc(r.gfa_basis)}}</p>` : '') +
    (r.notes ? `<p class="rd-note">${{esc(r.notes)}}</p>` : '') +
    (links ? `<div class="rd-links">${{links}}</div>` : '');
  $('readout').hidden = false;
  $('results').hidden = true;
}}

function comparePair(role, mid, wid, btn) {{
  if (mode !== 'pair') switchMode('pair');
  closeDetail();
  const mr = BY_ID[mid], wr = BY_ID[wid];
  if (!mr || !wr) return;
  if (focusCat) setCategory('');
  selectedIds.add(mid); selectedIds.add(wid);
  btn?.setAttribute('aria-pressed', 'true');
  fields.M.x = mr.anchor[0]; fields.M.y = mr.anchor[1];
  fields.W.x = wr.anchor[0]; fields.W.y = wr.anchor[1];
  setZoom(2.85);
  fields.M.svg.querySelector(`.building[data-id="${{mid}}"]`)?.classList.add('selected');
  fields.W.svg.querySelector(`.building[data-id="${{wid}}"]`)?.classList.add('selected');
  addPin('M', mr.anchor, PAL[mr.cat].fill);
  addPin('W', wr.anchor, PAL[wr.cat].fill);
  const fmtStat = r => {{
    const a = r.val ? `占地约 ${{r.val.toLocaleString('zh-CN')}} ㎡` : '—';
    const g = r.gfa_est ? ` · 建面约 ${{r.gfa_est.toLocaleString('zh-CN')}} ㎡` : '';
    const f = r.floors ? ` · ${{r.floors}}层` : '';
    return `${{a}}${{g}}${{f}} · 网格 ${{r.cell}}`;
  }};
  $('prTitle').textContent = `同尺度建筑对照（285%）· ${{role}}`;
  $('prBody').innerHTML =
    `<div class="pr-side m"><h4>${{mr.id}} · ${{esc(mr.name)}}</h4><div class="pr-stat">${{fmtStat(mr)}}</div><p>${{esc(mr.uses)}}</p></div>` +
    `<div class="pr-div"></div>` +
    `<div class="pr-side w"><h4>${{wr.id}} · ${{esc(wr.name)}}${{wr.name_cn ? '（' + esc(wr.name_cn) + '）' : ''}}</h4><div class="pr-stat">${{fmtStat(wr)}}</div><p>${{esc(wr.uses)}}</p></div>`;
  $('pairReadout').hidden = false;
}}

function svgPoint(svg, clientX, clientY) {{
  const pt = svg.createSVGPoint(); pt.x = clientX; pt.y = clientY;
  return pt.matrixTransform(svg.getScreenCTM().inverse());
}}
function clearRuler(k) {{
  const p = fields[k]; if (!p) return;
  p.svg.querySelector('.ruler-g')?.remove();
  $('rbadge' + k).hidden = true;
  delete rulerState[k];
}}
function toggleRuler(on) {{
  rulerOn = on;
  $('btnRuler').setAttribute('aria-pressed', String(on));
  $$('.viewport').forEach(v => v.classList.toggle('ruler-mode', on));
  if (!on) Object.keys(fields).forEach(clearRuler);
}}
function handleRulerClick(p, clientX, clientY) {{
  const pt = svgPoint(p.svg, clientX, clientY);
  const st = rulerState[p.k];
  if (!st || st.p2) {{
    clearRuler(p.k);
    const g = document.createElementNS(NS, 'g');
    g.setAttribute('class', 'ruler-g');
    const rDot = 'CG'.includes(p.k) ? 4 : 9;
    g.innerHTML = `<circle cx="${{pt.x.toFixed(1)}}" cy="${{pt.y.toFixed(1)}}" r="${{rDot}}" fill="#146E62" stroke="#FFF" stroke-width="${{rDot*0.33}}"/>`;
    p.svg.appendChild(g);
    rulerState[p.k] = {{ p1: pt, p2: null, g }};
    $('rbadge' + p.k).textContent = '已选起点 · 点击第二点测距';
    $('rbadge' + p.k).hidden = false;
  }} else {{
    st.p2 = pt;
    const dist = Math.hypot(pt.x - st.p1.x, pt.y - st.p1.y);
    const walkMin = Math.max(1, Math.round(dist / 78));
    const sw = 'CG'.includes(p.k) ? 2.0 : 3.5;
    const rDot = 'CG'.includes(p.k) ? 4 : 8;
    st.g.innerHTML =
      `<line x1="${{st.p1.x.toFixed(1)}}" y1="${{st.p1.y.toFixed(1)}}" x2="${{pt.x.toFixed(1)}}" y2="${{pt.y.toFixed(1)}}" stroke="#FFF" stroke-width="${{sw*2.2}}" opacity="0.9"/>` +
      `<line x1="${{st.p1.x.toFixed(1)}}" y1="${{st.p1.y.toFixed(1)}}" x2="${{pt.x.toFixed(1)}}" y2="${{pt.y.toFixed(1)}}" stroke="#C45A3B" stroke-width="${{sw}}" stroke-dasharray="10 6"/>` +
      `<circle cx="${{st.p1.x.toFixed(1)}}" cy="${{st.p1.y.toFixed(1)}}" r="${{rDot}}" fill="#C45A3B" stroke="#FFF" stroke-width="2"/>` +
      `<circle cx="${{pt.x.toFixed(1)}}" cy="${{pt.y.toFixed(1)}}" r="${{rDot}}" fill="#C45A3B" stroke="#FFF" stroke-width="2"/>`;
    $('rbadge' + p.k).textContent = `直线距离 ${{Math.round(dist).toLocaleString('zh-CN')}} m · 步行约 ${{walkMin}} 分钟（再点重测）`;
    $('rbadge' + p.k).hidden = false;
  }}
}}

function bindViewport(k) {{
  const el = $('view' + k);
  const svg = el.querySelector('svg');
  const [cx, cy, W, H] = FRAMES[k];
  const p = {{ k, el, svg, cx, cy, W, H, x: cx, y: cy }};
  fields[k] = p;
  let drag = null, moved = false;

  el.addEventListener('pointerdown', e => {{
    if (e.button !== 0) return;
    const hit = e.target.closest('.building, .mapname, .live-pill');
    const rawId = hit && (hit.dataset.id || hit.dataset.ref);
    drag = {{ sx: e.clientX, sy: e.clientY, x0: p.x, y0: p.y, id: rawId ? rawId.replace(/^w[A-Z]-/, '') : null }};
    moved = false;
    el.setPointerCapture(e.pointerId);
    $('hover').hidden = true;
  }});
  el.addEventListener('pointermove', e => {{
    if (!drag) {{
      if (rulerOn) {{ $('hover').hidden = true; return; }}
      const hit = e.target.closest('.building, .mapname, .live-pill');
      const rawId = hit && (hit.dataset.id || hit.dataset.ref);
      const r = rawId && BY_ID[rawId.replace(/^w[A-Z]-/, '')];
      if (r && e.pointerType === 'mouse') {{
        const areaStr = r.val ? `占地约 ${{r.val.toLocaleString('zh-CN')}} ㎡` : '—';
        const gfaStr = r.gfa_est ? ` · 建面约 ${{r.gfa_est.toLocaleString('zh-CN')}} ㎡` : '';
        $('hover').innerHTML = `<b>${{r.id}} · ${{esc(r.name)}}${{r.name_cn ? '（' + esc(r.name_cn) + '）' : ''}}</b><small>${{esc(r.cat)}} · ${{esc(r.area)}} · ${{areaStr}}${{gfaStr}}</small>`;
        $('hover').hidden = false;
        $('hover').style.left = Math.min(e.clientX + 14, window.innerWidth - $('hover').offsetWidth - 10) + 'px';
        $('hover').style.top = Math.min(e.clientY + 14, window.innerHeight - $('hover').offsetHeight - 10) + 'px';
      }} else {{ $('hover').hidden = true; }}
      return;
    }}
    const dx = e.clientX - drag.sx, dy = e.clientY - drag.sy;
    if (Math.hypot(dx, dy) > 4) moved = true;
    if (moved && !rulerOn && zoom > 1) {{
      el.classList.add('grabbing');
      p.x = drag.x0 - dx * p.W / (zoom * el.clientWidth);
      p.y = drag.y0 - dy * p.H / (zoom * el.clientHeight);
      updateViews();
    }}
  }});
  el.addEventListener('pointerup', e => {{
    if (drag && !moved) {{
      if (rulerOn) handleRulerClick(p, e.clientX, e.clientY);
      else if (drag.id) showDetail(drag.id, false);
      else closeDetail();
    }}
    drag = null; el.classList.remove('grabbing');
  }});
  el.addEventListener('pointercancel', () => {{ drag = null; el.classList.remove('grabbing'); }});
  el.addEventListener('pointerleave', () => {{ $('hover').hidden = true; }});
  el.addEventListener('dblclick', e => {{
    if (rulerOn) return;
    const b = el.getBoundingClientRect();
    setZoom(zoom * 1.55, p, [(e.clientX - b.left) / b.width - 0.5, (e.clientY - b.top) / b.height - 0.5]);
  }});
  el.addEventListener('wheel', e => {{
    e.preventDefault();
    const b = el.getBoundingClientRect();
    setZoom(zoom * (e.deltaY < 0 ? 1.18 : 1 / 1.18), p, [(e.clientX - b.left) / b.width - 0.5, (e.clientY - b.top) / b.height - 0.5]);
  }}, {{ passive: false }});
}}

const ov = {{ dx: 0, dy: 0, zoom: 1, drag: null }};
function updateOverlay() {{
  const svg = $('ovSvg');
  const w = 2240 / ov.zoom, h = 2240 / ov.zoom;
  svg.setAttribute('viewBox', `${{(-w / 2).toFixed(1)}} ${{(-h / 2).toFixed(1)}} ${{w.toFixed(1)}} ${{h.toFixed(1)}}`);
  $('ovTop').setAttribute('transform', `translate(${{ov.dx.toFixed(1)}} ${{ov.dy.toFixed(1)}})`);
  $('ovOffset').textContent = `华威相对曼大偏移：ΔX = ${{Math.round(ov.dx)}} m，ΔY = ${{Math.round(ov.dy)}} m（1 : 1 真实米制叠合）`;
  const rect = svg.getBoundingClientRect();
  if (rect.width > 0) {{
    const pxPerM = Math.min(rect.width, rect.height) / w;
    const nice = [500, 200, 100, 50].find(v => v * pxPerM <= 120) || 50;
    $('barOV').style.width = Math.round(nice * pxPerM) + 'px';
    $('lenOV').textContent = nice + ' m';
  }}
}}
function initOverlay() {{
  const vp = $('ovViewport');
  vp.addEventListener('pointerdown', e => {{
    if (e.button !== 0) return;
    ov.drag = {{ sx: e.clientX, sy: e.clientY, dx0: ov.dx, dy0: ov.dy }};
    vp.setPointerCapture(e.pointerId);
  }});
  vp.addEventListener('pointermove', e => {{
    if (!ov.drag) return;
    const rect = $('ovSvg').getBoundingClientRect();
    const scale = (2240 / ov.zoom) / Math.min(rect.width, rect.height);
    ov.dx = ov.drag.dx0 + (e.clientX - ov.drag.sx) * scale;
    ov.dy = ov.drag.dy0 + (e.clientY - ov.drag.sy) * scale;
    updateOverlay();
  }});
  vp.addEventListener('pointerup', () => {{ ov.drag = null; }});
  vp.addEventListener('pointercancel', () => {{ ov.drag = null; }});
  vp.addEventListener('wheel', e => {{
    e.preventDefault();
    ov.zoom = clamp(ov.zoom * (e.deltaY < 0 ? 1.15 : 1 / 1.15), 0.75, 4.5);
    updateOverlay();
  }}, {{ passive: false }});
  $('ovOpM').addEventListener('input', e => {{ $('ovBase').style.opacity = e.target.value; $('ovOpMVal').textContent = Math.round(e.target.value * 100) + '%'; }});
  $('ovOpW').addEventListener('input', e => {{ $('ovTop').style.opacity = e.target.value; $('ovOpWVal').textContent = Math.round(e.target.value * 100) + '%'; }});
  $('ovMonoBtn').onclick = () => {{
    const on = $('ovMonoBtn').getAttribute('aria-pressed') !== 'true';
    $('ovMonoBtn').setAttribute('aria-pressed', String(on));
    $('ovSvg').classList.toggle('ov-mono', on);
  }};
  $$('[data-ov]').forEach(b => b.onclick = () => {{
    const p = b.dataset.ov;
    if (p === 'center') {{ ov.dx = 0; ov.dy = 0; ov.zoom = 1; }}
    else if (p === 'lib') {{ const m = BY_ID.M36.anchor, w = BY_ID.W01.anchor; ov.dx = m[0] - w[0]; ov.dy = m[1] - w[1]; ov.zoom = 1.5; }}
    else if (p === 'naic') {{ const m = BY_ID.M08.anchor, w = BY_ID.W16.anchor; ov.dx = m[0] - w[0]; ov.dy = m[1] - w[1]; ov.zoom = 1.5; }}
    else if (p === 'wbs') {{ const m = BY_ID.M12.anchor, w = BY_ID.W08.anchor; ov.dx = m[0] - w[0]; ov.dy = m[1] - w[1]; ov.zoom = 1.5; }}
    else if (p === 'arts') {{ const m = BY_ID.M29.anchor, w = BY_ID.W02.anchor; ov.dx = m[0] - w[0]; ov.dy = m[1] - w[1]; ov.zoom = 1.45; }}
    updateOverlay();
  }});
}}

function switchMode(m) {{
  mode = m;
  closeDetail(); toggleRuler(false);
  $('tabPair').setAttribute('aria-pressed', String(m === 'pair'));
  $('tabOverlay').setAttribute('aria-pressed', String(m === 'overlay'));
  $('tabAux').setAttribute('aria-pressed', String(m === 'aux'));
  $('stagePair').hidden = m !== 'pair';
  $('stageOverlay').hidden = m !== 'overlay';
  $('stageAux').hidden = m !== 'aux';
  $('pairBar').hidden = m !== 'pair';
  $('toolbarMap').hidden = m === 'overlay';
  $('legendRow').hidden = m === 'overlay';
  if (m === 'overlay') requestAnimationFrame(updateOverlay);
  else {{
    zoom = 1;
    activeFields().forEach(p => {{ p.x = p.cx; p.y = p.cy; }});
    requestAnimationFrame(updateViews);
  }}
}}

function resetAll() {{
  closeDetail(); toggleRuler(false); setCategory('');
  $('q').value = ''; $('results').hidden = true;
  zoom = 1;
  activeFields().forEach(p => {{ p.x = p.cx; p.y = p.cy; }});
  updateViews();
}}

function runSearch() {{
  const raw = $('q').value.trim().toLowerCase().replaceAll(' ', '');
  const hits = ITEMS.filter(r =>
    [r.id, r.name, r.name_cn || '', r.short, r.area, r.school, r.cat, r.uses, ALIASES[r.id] || '']
      .join('|').toLowerCase().replaceAll(' ', '').includes(raw)
  ).slice(0, 45);
  $('results').innerHTML = hits.length
    ? hits.map(r =>
        `<button type="button" data-id="${{r.id}}">` +
        `<i class="sw" style="background:${{PAL[r.cat].fill}}"></i>` +
        `<span class="rid">${{r.id}}</span>` +
        `<span>${{esc(r.name)}}${{r.name_cn ? '（' + esc(r.name_cn) + '）' : ''}}<small>${{esc(r.school)}} · ${{esc(r.area)}} · 网格 ${{esc(r.cell)}}</small></span>` +
        `</button>`
      ).join('')
    : '<em>未找到匹配建筑</em>';
  $('results').hidden = false;
}}

function renderDirectory() {{
  const sc = $('dirScope').value;
  const cat = $('dirCat').value;
  const q = $('dirQ').value.trim().toLowerCase();
  const list = ITEMS.filter(r => {{
    if (sc === 'M' && !r.id.startsWith('M')) return false;
    if (sc === 'W' && !r.id.startsWith('W')) return false;
    if (sc === 'W_cen' && !(r.id.startsWith('W') && r.area.startsWith('中心校区'))) return false;
    if (sc === 'W_lak' && !(r.id.startsWith('W') && (r.area === '湖畔宿舍区' || r.area === '克莱菲尔德区'))) return false;
    if (sc === 'W_gib' && r.area !== '吉比特山校区') return false;
    if (sc === 'W_wst' && !(r.id.startsWith('W') && (r.area.includes('韦斯特伍德') || r.area.includes('科技园')))) return false;
    if (cat && r.cat !== cat) return false;
    if (q && ![r.id, r.name, r.name_cn || '', r.area, r.uses, ALIASES[r.id] || ''].join(' ').toLowerCase().includes(q)) return false;
    return true;
  }});
  $('dirCount').textContent = `显示 ${{list.length}} / ${{ITEMS.length}} 项`;
  $('dirBody').innerHTML = list.map(r =>
    `<tr data-id="${{r.id}}">` +
    `<td><b>${{r.id}}</b></td>` +
    `<td><i class="sw" style="background:${{PAL[r.cat].fill}};vertical-align:-2px;margin-right:6px"></i>${{esc(r.name)}}${{r.name_cn ? ' <span style="color:var(--muted)">' + esc(r.name_cn) + '</span>' : ''}}${{r.partner ? '<span class="tag-part">合作</span>' : ''}}</td>` +
    `<td>${{esc(r.area)}}</td>` +
    `<td>${{esc(r.uses)}}</td>` +
    `<td class="num">${{r.val ? r.val.toLocaleString('zh-CN') : '—'}}</td>` +
    `<td class="num">${{r.gfa_est ? r.gfa_est.toLocaleString('zh-CN') : (r.gfa ? r.gfa.toLocaleString('zh-CN') : '—')}}</td>` +
    `<td class="num">${{r.floors ? r.floors + '层' : '—'}}${{r.high ? ' / ' + r.high + 'm' : ''}}</td>` +
    `<td class="num"><b>${{esc(r.cell)}}</b></td>` +
    `</tr>`
  ).join('');
}}

'MWRACG'.split('').forEach(bindViewport);
initOverlay();

$('tabPair').onclick = () => switchMode('pair');
$('tabOverlay').onclick = () => switchMode('overlay');
$('tabAux').onclick = () => switchMode('aux');
$('btnZoomIn').onclick = () => setZoom(zoom * 1.35);
$('btnZoomOut').onclick = () => setZoom(zoom / 1.35);
$('btnReset').onclick = resetAll;
$('btnRuler').onclick = () => toggleRuler(!rulerOn);
$('btnCloseDetail').onclick = closeDetail;
$('btnClosePair').onclick = closeDetail;
$('btnKpiToggle').onclick = () => {{ const s = $('kpiStrip'); const next = !s.hidden; s.hidden = next; $('btnKpiToggle').setAttribute('aria-pressed', String(!next)); }};
[['togLabels','hide-labels'],['togTrees','hide-trees'],['togShadows','hide-shadows'],['togGrid','hide-grid'],['togHalos','hide-halos'],['togSurr','hide-surr']].forEach(([id, cls]) => {{
  $(id).onclick = () => {{
    const on = !document.body.classList.toggle(cls);
    $(id).setAttribute('aria-pressed', String(on));
    if (id === 'togLabels') activeFields().forEach(refreshLiveLabels);
  }};
}});
$$('.leg-btn').forEach(b => b.onclick = () => setCategory(focusCat === b.dataset.cat ? '' : b.dataset.cat));
$$('.pair-chip').forEach(b => b.onclick = () => {{
  if (b.getAttribute('aria-pressed') === 'true') {{ resetAll(); return; }}
  comparePair(b.dataset.role, b.dataset.m, b.dataset.w, b);
}});
$('q').addEventListener('focus', runSearch);
$('q').addEventListener('input', runSearch);
$('q').addEventListener('keydown', e => {{ if (e.key === 'Enter') $('results').querySelector('button')?.click(); }});
$('results').addEventListener('click', e => {{
  const b = e.target.closest('button[data-id]');
  if (!b) return;
  showDetail(b.dataset.id, true);
  $('q').value = BY_ID[b.dataset.id].name;
}});
document.addEventListener('pointerdown', e => {{ if (!$('searchWrap').contains(e.target)) $('results').hidden = true; }});
$('btnDir').onclick = () => {{ renderDirectory(); $('dirDlg').showModal(); }};
$('btnCloseDir').onclick = () => $('dirDlg').close();
$('dirScope').onchange = renderDirectory;
$('dirCat').onchange = renderDirectory;
$('dirQ').oninput = renderDirectory;
$('dirBody').addEventListener('click', e => {{
  const tr = e.target.closest('tr[data-id]');
  if (!tr) return;
  $('dirDlg').close();
  showDetail(tr.dataset.id, true);
}});
$('btnAbout').onclick = () => $('aboutDlg').showModal();
$('btnCloseAbout').onclick = () => $('aboutDlg').close();
document.addEventListener('keydown', e => {{
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {{ e.preventDefault(); $('q').focus(); $('q').select(); }}
  if (e.key === 'Escape') {{ $('results').hidden = true; if (rulerOn) toggleRuler(false); else closeDetail(); }}
}});
window.addEventListener('resize', () => {{ if (mode === 'overlay') updateOverlay(); else updateViews(); }});
updateViews();
const h0 = location.hash.slice(1);
if (h0 === 'overlay') switchMode('overlay');
else if (h0 === 'aux') switchMode('aux');
</script>
</body>
</html>
"""

html_out = os.path.join(OUT_DIR, "曼大与华威校园平面地图对比_终版.html")
with open(html_out, "w", encoding="utf-8") as f:
    f.write(INTERACTIVE_HTML)
print(f"1. Saved interactive HTML: {html_out} ({os.path.getsize(html_out):,} bytes)")

# ==============================================================================
# DELIVERABLE 2: A2 LANDSCAPE 2-PAGE PRINT ATLAS (HTML -> PDF + 4K PNGs)
# ==============================================================================
def make_index_cols(items, ncols=3):
    per = math.ceil(len(items) / ncols)
    cols_html = []
    for c in range(ncols):
        chunk = items[c*per : (c+1)*per]
        rows = []
        for idx, r in enumerate(chunk):
            fc = CAT_META[r["cat"]][0]
            nm = r["name"]
            if len(nm) > 36:
                nm = (nm
                    .replace("Alliance Manchester Business School", "AMBS")
                    .replace("Manchester Conference Centre and Pendulum Hotel", "Conference Ctr & Pendulum Hotel")
                    .replace("NIHR / Wellcome Trust Clinical Research Facility", "NIHR / Wellcome Clinical Research")
                    .replace("Prof. Lord Bhattacharyya Building (NAIC)", "Lord Bhattacharyya Bldg (NAIC)")
                    .replace("Warwick Medical School & Life Sciences Main Complex", "Warwick Medical School & Life Sci")
                    .replace("Life Sciences Teaching & Biomedical Research Labs", "Life Sci & Biomedical Research Labs")
                    .replace("Interdisciplinary Biomedical Research Building (IBRB)", "Interdisciplinary Biomed. Bldg (IBRB)")
                    .replace("Mechanochemical Cell Biology Building (CMCB)", "Mechanochem. Cell Biology (CMCB)")
                    .replace("University of Warwick Science Park Core (Partner)", "Warwick Science Park Core (Partner)")
                    .replace("WMG Academy for Young Engineers (Partner UTC)", "WMG Academy for Young Eng. (UTC)")
                    .replace("Advanced Materials & Manufacturing Centre (AMMC)", "Adv. Materials & Mfg Ctr (AMMC)")
                    .replace("Centre for Education Studies & Institute House", "Education Studies & Institute House")
                    .replace("WBS Teaching Centre & Social Sciences Annexe", "WBS Teaching Ctr & SocSci Annexe")
                    .replace("Benefactors, International House & Nightline", "Benefactors, Int'l House & Nightline")
                    .replace("Cryfield Village (Townhouses, Apts & Hall)", "Cryfield Village (Townhouses/Apts)")
                    .replace("Westwood Teaching & Lecture Theatre", "Westwood Teaching & Theatre")
                    .replace("Westwood House & Dining / Social Hub", "Westwood House & Dining/Social")
                    .replace("Arden Conference & Residential Centre", "Arden Conference & Res. Centre")
                    .replace("Rootes Building (Social & Catering Hub)", "Rootes Building (Social/Catering)")
                    .replace("Warwick Business School (Scarman Road)", "Warwick Business School (WBS)")
                    .replace("Zeeman Building (Mathematics & Statistics)", "Zeeman Building (Maths & Stats)")
                    .replace("Humanities Building & Psychology Wing", "Humanities & Psychology Building")
                    .replace("Science Concourse & Lecture Theatres", "Science Concourse & Theatres")
                    .replace("Materials and Analytical Sciences (MAS)", "Materials & Analytical Sci (MAS)")
                    .replace("International Manufacturing Centre (IMC)", "Int'l Manufacturing Centre (IMC)")
                    .replace("International Digital Laboratory (IDL)", "Int'l Digital Laboratory (IDL)")
                    .replace("IIPSI (Product & Service Innovation)", "IIPSI (Product & Service Innov.)")
                    .replace("IINM (Nanocomposites Manufacturing)", "IINM (Nanocomposites Mfg)")
                    .replace("Radcliffe House & Conference Centre", "Radcliffe House & Conference Ctr")
                    .replace("IT Services, WarwickPrint & Postroom", "IT Services, Print & Postroom")
                )
            cell = r["cell"]
            if r["id"] == "M83": cell = "分图1"
            elif r["id"] == "M84": cell = "分图2"
            badge = " ▤" if (r.get("partner") or r["id"] in ("M80", "M81")) else ""
            rows.append(
                f'<div class="ix-row{(" sep" if idx>0 and idx%7==0 else "")}">'
                f'<i class="ix-sw" style="background:{fc}"></i>'
                f'<span class="ix-id">{r["id"]}</span>'
                f'<span class="ix-nm">{escape(nm)}{badge}</span>'
                f'<span class="ix-cl">{escape(cell)}</span>'
                f'</div>'
            )
        cols_html.append(f'<div class="ix-col">{"".join(rows)}</div>')
    return "".join(cols_html)

def build_a2_plate(page_mode="both"):
    ticks_top = "".join(f'<span>{c}</span>' for c in "ABCDEF")
    ticks_side = "".join(f'<span>{n}</span>' for n in "123456")

    scale_bar_svg = """<svg width="65mm" height="9mm" viewBox="0 0 65 9">
      <g font-family="Avenir Next, sans-serif" font-size="2.6" fill="#4B5D69" text-anchor="middle" font-weight="600">
        <text x="1.2" y="3.2">0</text><text x="13.7" y="3.2">100</text><text x="26.2" y="3.2">200</text>
        <text x="38.7" y="3.2">300</text><text x="51.2" y="3.2">400</text><text x="61.5" y="3.2">500 m</text>
      </g>
      <rect x="1.2" y="4.8" width="12.5" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
      <rect x="13.7" y="4.8" width="12.5" height="1.7" fill="#FAF8F2" stroke="#1C2A35" stroke-width="0.22"/>
      <rect x="26.2" y="4.8" width="12.5" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
      <rect x="38.7" y="4.8" width="12.5" height="1.7" fill="#FAF8F2" stroke="#1C2A35" stroke-width="0.22"/>
      <rect x="51.2" y="4.8" width="12.5" height="1.7" fill="#1C2A35" stroke="#1C2A35" stroke-width="0.22"/>
    </svg>"""

    north_svg = """<svg width="8mm" height="11mm" viewBox="0 0 16 22">
      <text x="8" y="5" text-anchor="middle" font-family="Avenir Next, sans-serif" font-size="5" font-weight="700" fill="#1C2A35">N</text>
      <polygon points="8,7 12.2,20 8,17.2 3.8,20" fill="#1C2A35"/>
      <polygon points="8,8.2 11.4,19 8,16.6" fill="#FAF8F2"/>
    </svg>"""

    def page_header(no, title, scale_sub="A2 横向原尺寸", scale_big="1 : 8 000"):
        return f"""<header class="p-hd">
          <div class="p-hd-l">
            <div class="p-kicker">COMPARATIVE CAMPUS CARTOGRAPHY · SAME-SCALE ARCHITECTURAL PLAN ATLAS</div>
            <div class="p-title-row">
              <h1>{title}</h1>
              <span class="p-vrule"></span>
              <span class="p-schools">曼彻斯特大学 &nbsp;/&nbsp; 英国华威大学</span>
            </div>
          </div>
          <div class="p-hd-r">
            <div class="p-scale-lbl"><span>{scale_sub}</span><b>{scale_big}</b></div>
            {scale_bar_svg}
            {north_svg}
            <div class="p-vrule"></div>
            <div class="p-num"><b>0{no}</b><span>/ 02</span></div>
          </div>
        </header>"""

    page1_html = f"""<section class="a2-page" id="page1">
      {page_header(1, "校园平面与功能分区")}
      <div class="p-legend">
        <div class="p-leg-l">
          <span><i style="background:#2E5E99"></i><b>教学</b> Academic</span>
          <span><i style="background:#1D7E76"></i><b>科研</b> Research</span>
          <span><i style="background:#C45A3B"></i><b>行政</b> Administration</span>
          <span><i style="background:#D8932F"></i><b>生活及活动</b> Living &amp; Student Life</span>
          <span><i style="background:#5E8F43"></i><b>体育</b> Sports &amp; Athletics</span>
          <span><i style="background:#764F9A"></i><b>图书及文化</b> Libraries &amp; Culture</span>
          <span><i style="background:#BA4472"></i><b>医疗及医学</b> Medicine &amp; Health</span>
        </div>
        <div class="p-leg-r">
          <span><i style="background:#DCD8CE;border:0.3mm solid #B5B0A3"></i>周边建筑/停车楼</span>
          <span><em class="dm"></em>周边地标（灰色）</span>
          <span><i style="background:#C9DCBF"></i>绿地与林带</span>
          <span><i style="background:#B3D1DC"></i>湖泊水域</span>
          <span><i class="ht"></i>合作园区或旧址</span>
        </div>
      </div>

      <div class="p-maps-2">
        <div class="p-map-col">
          <div class="p-mast">
            <div><h2>曼彻斯特大学</h2><em>The University of Manchester</em></div>
            <span class="tag-m">牛津路与萨克维尔街片区（沿用终版实测）</span>
          </div>
          <div class="p-frame-wrap">
            <div class="ticks-x">{ticks_top}</div>
            <div class="frame-mid">
              <div class="ticks-y">{ticks_side}</div>
              <div class="map-box-main">{SVG_M}</div>
              <div class="ticks-y">{ticks_side}</div>
            </div>
            <div class="ticks-x">{ticks_top}</div>
          </div>
        </div>

        <div class="p-map-col">
          <div class="p-mast">
            <div><h2>英国华威大学</h2><em>The University of Warwick</em></div>
            <span class="tag-w">中心校区、湖畔、克莱菲尔德、韦斯特伍德与吉比特山全景</span>
          </div>
          <div class="p-frame-wrap">
            <div class="ticks-x">{ticks_top}</div>
            <div class="frame-mid">
              <div class="ticks-y">{ticks_side}</div>
              <div class="map-box-main">{SVG_W}</div>
              <div class="ticks-y">{ticks_side}</div>
            </div>
            <div class="ticks-x">{ticks_top}</div>
          </div>
        </div>
      </div>

      <div class="p1-summary">
        <div class="sum-side">
          <h3><i class="bar-m"></i>沿牛津路密集串联的都市走廊校园</h3>
          <p>工科、石墨烯科研、商学院、博物馆、老四方院、主图书馆与医学院沿牛津路—萨克维尔街主轴高度紧凑集聚（建筑覆盖率 28%、等效 4.1 层），学研占比达 57%；主力本科宿舍与户外球场被迫外置至 2.8 公里外法洛菲尔德飞地。</p>
          <div class="sum-badges"><span>主图收录 82 项（全表 84 项）</span><span>等效地上约 4.1 层</span></div>
        </div>

        <div class="sum-center">
          <div class="sc-hd"><span class="m-dot"><i></i>曼彻斯特大学（市区四片区）</span><b>规模与空间密度对照</b><span class="w-dot">英国华威大学（主校园五片区）<i></i></span></div>
          <div class="sc-row"><b class="vm">89.0 万㎡</b><div class="sc-bar-l"><span style="width:46.1%"></span></div><span class="sc-lbl">校园用地</span><div class="sc-bar-r"><span style="width:100%"></span></div><b class="vw">约 193.2 万㎡</b></div>
          <div class="sc-row"><b class="vm">约 24.7 万㎡</b><div class="sc-bar-l"><span style="width:99.6%"></span></div><span class="sc-lbl">建筑占地</span><div class="sc-bar-r"><span style="width:100%"></span></div><b class="vw">约 24.8 万㎡</b></div>
          <div class="sc-row"><b class="vm">约 101.4 万㎡</b><div class="sc-bar-l"><span style="width:100%"></span></div><span class="sc-lbl">总建筑面积</span><div class="sc-bar-r"><span style="width:62.1%"></span></div><b class="vw">约 63.0 万㎡</b></div>
          <div class="sc-row"><b class="vm">约 28%</b><div class="sc-bar-l"><span style="width:100%"></span></div><span class="sc-lbl">建筑覆盖率</span><div class="sc-bar-r"><span style="width:46.1%"></span></div><b class="vw">约 13%</b></div>
          <div class="sc-row"><b class="vm">约 1.12</b><div class="sc-bar-l"><span style="width:100%"></span></div><span class="sc-lbl">估算容积率</span><div class="sc-bar-r"><span style="width:28.6%"></span></div><b class="vw">约 0.32</b></div>
        </div>

        <div class="sum-side">
          <h3><i class="bar-w"></i>完整落位园林的一体化圈层校园</h3>
          <p>中心步行核聚合人文艺术、社科、商学与 WMG 先进制造科研集群；外圈由湖畔、克莱菲尔德与韦斯特伍德宿舍群（生活占比 41%）及 33 公顷运动场环抱，东南林带衔接吉比特山医学院，六大片区尽收同一 2.16×2.16 km 视野。</p>
          <div class="sum-badges"><span>主图全收 80 项（含 2 合作项）</span><span>等效地上约 2.5 层</span></div>
        </div>
      </div>

      <div class="p1-notes">
        <div><b>读图与比例</b> 两幅主图均为正北朝上、严格 1 : 8 000 同比例，图幅各为 2.16 × 2.16 公里（每格 360 米）；曼大远端飞地分图、华威中心双核心 1 : 5 000 详图与完整索引见第 02 页。</div>
        <div><b>着色与区分</b> 校属建筑按七类主要用途着色；周边非校属建筑与华威外环五座多层停车楼（共 1.55 万㎡）保持浅暖灰；周边重要城市节点（Cannon Park、Xcel、RNCM、MRI 等）以灰色菱形 ◇ 区分。</div>
        <div><b>面积与容积率口径</b> 曼大沿用终版市区四片区口径（89.0 万㎡ / 101.4 万㎡ / 1.12）；华威按 OSM 连续主校界 R2437023（193.2 万㎡）及 78 项校有主体核算（占地 24.8 万㎡、GFA 63.0 万㎡，对应 HESA 全校 GIA 59.0 万㎡）。</div>
        <div><b>斜线与更新</b> 白色斜线标示曼大 Sister 旧址（M80/M81）及华威科技园核心（W79）、WMG 青年工程师学院（W80，独立合作机构不计入校有合计）；原白田（Whitefields）低层宿舍已于 2026 年拆除复绿。</div>
      </div>

      <footer class="p-ft">
        <span><b>资料来源</b> 曼大校园总图 10.26 · 曼大互动地图 · 华威大学官方校园总图（Jun 2024）· 华威互动地图（MazeMap）· HESA Estates Management Record</span>
        <span>© OpenStreetMap contributors · ODbL / www.openstreetmap.org/copyright</span>
        <span>2026.12.23 · 校园平面图集</span>
      </footer>
    </section>"""

    page2_html = f"""<section class="a2-page" id="page2">
      {page_header(2, "分图、核心详图与建筑索引", "曼大分图 1:8000（右尺）/ 华威详图 1:5000", "1 : 8 000 / 1 : 5 000")}

      <div class="p2-insets">
        <div class="ins-card ins-uk">
          <div class="ins-hd"><b>曼大分图 1 · 丁斯盖特</b><span>Deansgate · 1 : 8 000</span></div>
          <div class="ins-box-uk">{SVG_R}</div>
          <div class="ins-cap">约翰·赖兰兹图书馆（M83）：市中心独立特藏阅览与手稿档案空间，位于主馆西北约 2.0 公里。</div>
        </div>

        <div class="ins-card ins-uk">
          <div class="ins-hd"><b>曼大分图 2 · 法洛菲尔德</b><span>Fallowfield · 1 : 8 000</span></div>
          <div class="ins-box-uk">{SVG_A}</div>
          <div class="ins-cap">阿米蒂奇体育中心（M84）：球类运动、健身场馆与南部飞地学生宿舍村，位于主馆东南约 2.8 公里。</div>
        </div>

        <div class="ins-guide">
          <div class="ig-k">INSET &amp; DETAIL GUIDE</div>
          <h4>四幅附图空间导览</h4>
          <div class="ig-blk">
            <div class="ig-t m">● 曼大远端飞地分图（1:8,000）</div>
            <div><span>丁斯盖特 · 特藏馆（宽 896 m）</span><b>2.0 km</b></div>
            <div><span>法洛菲尔德 · 宿舍区（宽 896 m）</span><b>2.8 km</b></div>
          </div>
          <div class="ig-blk">
            <div class="ig-t w">● 华威双核局部详图（1:5,000）</div>
            <div><span>中心教学与人文艺术核（宽 625 m）</span><b>1.6× 放大</b></div>
            <div><span>WMG 智造与数理科研群（宽 625 m）</span><b>1.6× 放大</b></div>
          </div>
          <p class="ig-note"><b>选图说明：</b>因华威大学中心、湖畔、克莱菲尔德、韦斯特伍德与吉比特山六大片区已全部完整收容于第 01 页 1 : 8 000 主图（无需远端飞地分图），本页右侧改以 1 : 5 000 详图放大呈现华威最密集的两大教学科研核，使每栋核心建筑清晰可读。</p>
        </div>

        <div class="ins-card ins-wk">
          <div class="ins-hd"><b>华威详图 1 · 中心教学与人文艺术核</b><span>Central Academic Core · 1 : 5 000</span></div>
          <div class="ins-box-wk">{SVG_C}</div>
          <div class="ins-cap">1.6× 局部详图（625×500 m）：细览图书馆、艺术中心、人文楼、奥库勒斯、社科、评议会楼、WBS 与学生会。</div>
        </div>

        <div class="ins-card ins-wk">
          <div class="ins-hd"><b>华威详图 2 · WMG 智造与数理科研群</b><span>WMG &amp; STEM Core · 1 : 5 000</span></div>
          <div class="ins-box-wk">{SVG_G}</div>
          <div class="ins-cap">1.6× 局部详图（625×500 m）：细览 NAIC 国家汽车创新中心、IMC、IDL、塞曼数学楼、MSB 与科技园衔接带。</div>
        </div>
      </div>

      <div class="p2-tables">
        <div class="t-box">
          <div class="t-hd"><b>七大功能分区典型旗舰建筑与基底占比速览</b><span>单位：㎡（基底为 WGS84 轮廓估算）</span></div>
          <table class="mini-tbl">
            <thead><tr><th>主要功能</th><th>曼大代表建筑（分区占比）</th><th class="r">占地</th><th>华威代表建筑（分区占比）</th><th class="r">占地</th><th class="r">参考建面</th></tr></thead>
            <tbody>
              <tr><td><i style="background:#2E5E99"></i>教学</td><td>M08 Nancy Rothwell（30.8%）</td><td class="r">8,370</td><td>W08 Warwick Business School（18.3%）</td><td class="r">5,840</td><td class="r">18,500</td></tr>
              <tr><td><i style="background:#1D7E76"></i>科研</td><td>M51 Michael Smith（25.9%）</td><td class="r">5,660</td><td>W16 Lord Bhattacharyya NAIC（19.1%）</td><td class="r">13,570</td><td class="r">33,000</td></tr>
              <tr><td><i style="background:#C45A3B"></i>行政</td><td>M29 John Owens Bldg（6.5%）</td><td class="r">2,260</td><td>W30 University House（6.1%）</td><td class="r">5,870</td><td class="r">14,950</td></tr>
              <tr><td><i style="background:#D8932F"></i>生活及活动</td><td>M62 Whitworth Park（14.4%）</td><td class="r">8,960</td><td>W47 Heronbank Residences（40.9%）</td><td class="r">10,730</td><td class="r">29,500</td></tr>
              <tr><td><i style="background:#5E8F43"></i>体育</td><td>M06 Sugden Sports Ctr（6.1%）</td><td class="r">5,150</td><td>W50 Sports &amp; Wellness Hub（5.7%）</td><td class="r">8,620</td><td class="r">13,650</td></tr>
              <tr><td><i style="background:#764F9A"></i>图书及文化</td><td>M36 Main Library（8.9%）</td><td class="r">5,230</td><td>W02 Warwick Arts Centre（5.2%）</td><td class="r">8,940</td><td class="r">18,000</td></tr>
              <tr><td><i style="background:#BA4472"></i>医疗及医学</td><td>M59 Stopford Building（7.5%）</td><td class="r">13,130</td><td>W56 Warwick Medical School（4.8%）</td><td class="r">11,000</td><td class="r">22,500</td></tr>
            </tbody>
          </table>
          <div class="t-foot">最大结构分异：曼大教学与科研合占 56.7%、生活占 14.4%；华威因全寄宿园林模式，生活及会务占比高达 40.9%，且单栋汽车创新中心 NAIC（1.36 万㎡基底）冠绝两校。</div>
        </div>

        <div class="t-box">
          <div class="t-hd"><b>两校分片区用地、建筑面积与容积率核算</b><span>基准口径：主校园校有主体</span></div>
          <table class="mini-tbl">
            <thead><tr><th>学校与片区</th><th class="r">用地(万㎡)</th><th class="r">占地(万㎡)</th><th class="r">建面(万㎡)</th><th class="r">覆盖率</th><th class="r">容积率</th></tr></thead>
            <tbody>
              <tr><td>曼大 · 牛津路与萨克维尔街</td><td class="r">53.3</td><td class="r">19.87</td><td class="r">86.9</td><td class="r">37%</td><td class="r"><b>1.61</b></td></tr>
              <tr><td>曼大 · 法洛菲尔德片区</td><td class="r">28.9</td><td class="r">2.93</td><td class="r">9.0</td><td class="r">10%</td><td class="r">0.31</td></tr>
              <tr><td>曼大 · 维多利亚公园 + 丁斯盖特</td><td class="r">7.0</td><td class="r">1.92</td><td class="r">5.5</td><td class="r">27%</td><td class="r">0.79</td></tr>
              <tr class="tot"><td><b>曼彻斯特大学 · 市区合计</b></td><td class="r"><b>89.0</b></td><td class="r"><b>24.71</b></td><td class="r"><b>101.4</b></td><td class="r"><b>28%</b></td><td class="r"><b>1.12</b></td></tr>
              <tr><td>华威 · 中心校区（含 WMG 与中心宿舍）</td><td class="r">83.2</td><td class="r">15.40</td><td class="r">42.2</td><td class="r">19%</td><td class="r"><b>0.51</b></td></tr>
              <tr><td>华威 · 湖畔宿舍区（Lakeside / Sherbourne）</td><td class="r">26.0</td><td class="r">2.66</td><td class="r">7.4</td><td class="r">10%</td><td class="r">0.28</td></tr>
              <tr><td>华威 · 克莱菲尔德区（含 33 公顷运动场）</td><td class="r">48.3</td><td class="r">2.05</td><td class="r">4.5</td><td class="r">4%</td><td class="r">0.09</td></tr>
              <tr><td>华威 · 韦斯特伍德 + 吉比特山校区</td><td class="r">35.8</td><td class="r">4.67</td><td class="r">9.0</td><td class="r">13%</td><td class="r">0.25</td></tr>
              <tr class="tot"><td><b>英国华威大学 · 主校园合计</b></td><td class="r"><b>193.2</b></td><td class="r"><b>24.78</b></td><td class="r"><b>63.0</b></td><td class="r"><b>13%</b></td><td class="r"><b>0.32</b></td></tr>
            </tbody>
          </table>
          <div class="t-foot">华威主校界 R2437023 实测 193.2 万㎡（不含外围农林与 Wellesbourne 分部；广义总校产约 290 公顷）；估算总建面 63.0 万㎡ 对应官方 HESA 净内部面积 GIA 59.0 万㎡（约 1.07×）。</div>
        </div>
      </div>

      <div class="p2-indices">
        <div class="ix-block">
          <div class="ix-hd"><b>曼彻斯特大学建筑索引</b><span>M01–M82 主图 · M83–M84 对应分图 · 共 84 项（沿用终版）</span></div>
          <div class="ix-grid">{make_index_cols(M_ITEMS, 3)}</div>
        </div>
        <div class="ix-block">
          <div class="ix-hd"><b>英国华威大学建筑索引</b><span>W01–W78 校有主体 · W79–W80 合作园区/学校 · 全部落位主图（共 80 项）</span></div>
          <div class="ix-grid">{make_index_cols(W_ITEMS, 3)}</div>
        </div>
      </div>

      <div class="p2-subnote">
        <span>色块与第 01 页图例一致；▤ 标示合作/共享机构及旧址（曼大含 Sister 旧址 M80/M81；华威含科技园核心 W79 与 WMG 青年工程师学院 W80，均不计入校有主体面积）。</span>
        <span>网格按第 01 页主图 6×6 坐标定位（每格 360 m）；跨格或组团建筑以核心质心标注。</span>
      </div>

      <footer class="p-ft">
        <span><b>资料来源</b> 曼大校园总图 10.26 · 曼大互动地图 · 华威官方总图（Jun 2024）· 华威 MazeMap · HESA Estates Record</span>
        <span>© OpenStreetMap contributors · ODbL / www.openstreetmap.org/copyright</span>
        <span>2026.12.23 · 校园平面图集</span>
      </footer>
    </section>"""

    body_content = page1_html if page_mode == "p1" else (page2_html if page_mode == "p2" else page1_html + page2_html)

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>曼彻斯特大学与英国华威大学 · 校园平面与功能分区图集 (1:8000)</title>
<style>
@page {{ size: 594mm 420mm; margin: 0; }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{ background: #F5F2EB; color: #1C2A35; font-family: "PingFang SC", "Hiragino Sans GB", "Avenir Next", sans-serif; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
.a2-page {{
  width: 594mm; height: 420mm;
  padding: 11mm 16mm 9mm;
  background: #F6F3EC;
  display: flex; flex-direction: column; justify-content: space-between;
  page-break-after: always; overflow: hidden;
}}
.a2-page:last-child {{ page-break-after: auto; }}

.p-hd {{ display: flex; justify-content: space-between; align-items: flex-end; padding-bottom: 3.5mm; border-bottom: 0.55mm solid #1C2A35; }}
.p-kicker {{ font-family: "Avenir Next", sans-serif; font-size: 2.8mm; letter-spacing: 0.45mm; font-weight: 700; color: #146E62; margin-bottom: 1.4mm; }}
.p-title-row {{ display: flex; align-items: baseline; gap: 4.5mm; }}
.p-title-row h1 {{ font-family: "Songti SC", "STSong", "PingFang SC", serif; font-size: 9.2mm; font-weight: 700; line-height: 1.05; letter-spacing: 0.3mm; }}
.p-vrule {{ width: 0.35mm; height: 6.5mm; background: #B8B1A3; display: inline-block; align-self: center; }}
.p-schools {{ font-size: 4.5mm; font-weight: 600; color: #455B6A; }}
.p-hd-r {{ display: flex; align-items: center; gap: 4.5mm; }}
.p-scale-lbl {{ text-align: right; line-height: 1.15; }}
.p-scale-lbl span {{ display: block; font-size: 2.5mm; color: #6C7D87; }}
.p-scale-lbl b {{ font-family: "Avenir Next", sans-serif; font-size: 5.4mm; font-weight: 700; letter-spacing: 0.2mm; }}
.p-num {{ font-family: "Avenir Next", sans-serif; display: flex; align-items: baseline; gap: 1mm; }}
.p-num b {{ font-size: 7.4mm; font-weight: 700; color: #146E62; }}
.p-num span {{ font-size: 3.4mm; color: #6C7D87; }}

.p-legend {{ display: flex; justify-content: space-between; align-items: center; padding: 2.4mm 0 2.0mm; border-bottom: 0.25mm solid #CFC8BA; font-size: 2.9mm; }}
.p-leg-l, .p-leg-r {{ display: flex; align-items: center; gap: 5.5mm; }}
.p-leg-l span, .p-leg-r span {{ display: inline-flex; align-items: center; gap: 1.6mm; color: #455B6A; }}
.p-leg-l b {{ color: #1C2A35; font-weight: 700; }}
.p-legend i {{ width: 3.6mm; height: 3.6mm; border-radius: 0.6mm; display: inline-block; }}
.p-legend i.ht {{ background: repeating-linear-gradient(-45deg, #1D7E76, #1D7E76 0.8mm, #FAF8F2 0.8mm, #FAF8F2 1.5mm); border: 0.25mm solid #11524D; }}
.p-legend em.dm {{ width: 2.7mm; height: 2.7mm; background: #FAF8F2; border: 0.45mm solid #62717A; transform: rotate(45deg); display: inline-block; margin: 0 0.5mm; }}

.p-maps-2 {{ display: flex; justify-content: space-between; align-items: flex-start; margin-top: 2.5mm; }}
.p-map-col {{ width: 277.2mm; }}
.p-mast {{ display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 1.5mm; padding: 0 3.6mm; }}
.p-mast h2 {{ font-family: "Songti SC", "STSong", "PingFang SC", serif; font-size: 5.8mm; font-weight: 700; display: inline; margin-right: 2.5mm; }}
.p-mast em {{ font-family: "Baskerville", "Georgia", serif; font-size: 3.5mm; color: #6C7D87; }}
.tag-m {{ font-size: 3.0mm; font-weight: 700; color: #6B4E91; }}
.tag-w {{ font-size: 3.0mm; font-weight: 700; color: #146E62; }}
.p-frame-wrap {{ display: flex; flex-direction: column; align-items: center; }}
.ticks-x {{ width: 270mm; display: grid; grid-template-columns: repeat(6, 1fr); text-align: center; font-family: "Avenir Next", sans-serif; font-size: 2.5mm; font-weight: 600; color: #6C7D87; line-height: 3.4mm; }}
.frame-mid {{ display: flex; align-items: stretch; }}
.ticks-y {{ width: 3.6mm; height: 270mm; display: grid; grid-template-rows: repeat(6, 1fr); align-items: center; text-align: center; font-family: "Avenir Next", sans-serif; font-size: 2.5mm; font-weight: 600; color: #6C7D87; }}
.map-box-main {{ width: 270mm; height: 270mm; border: 0.35mm solid #9BA9AD; background: #EAE6DC; overflow: hidden; }}
.map-box-main svg {{ width: 100%; height: 100%; display: block; font-family: "PingFang SC", "Avenir Next", sans-serif; }}

.p1-summary {{ display: grid; grid-template-columns: 1fr 196mm 1fr; gap: 6mm; margin-top: 3.2mm; padding: 3.2mm 0 2.8mm; border-top: 0.3mm solid #C5BEB0; border-bottom: 0.25mm solid #D3CCC0; }}
.sum-side h3 {{ font-size: 3.9mm; font-weight: 700; display: flex; align-items: center; gap: 2mm; margin-bottom: 1.6mm; }}
.sum-side i.bar-m {{ width: 1.2mm; height: 4.2mm; background: #6B4E91; display: inline-block; }}
.sum-side i.bar-w {{ width: 1.2mm; height: 4.2mm; background: #146E62; display: inline-block; }}
.sum-side p {{ font-size: 2.85mm; color: #455B6A; line-height: 1.5; }}
.sum-badges {{ display: flex; gap: 2.5mm; margin-top: 2.2mm; }}
.sum-badges span {{ background: #ECE8DE; border: 0.2mm solid #C9C1B3; border-radius: 0.8mm; padding: 0.6mm 2.2mm; font-size: 2.55mm; font-weight: 600; color: #2F4350; }}

.sum-center {{ background: #FCFBF7; border: 0.28mm solid #CCC4B6; border-radius: 1.5mm; padding: 2.4mm 4.5mm; }}
.sc-hd {{ display: flex; justify-content: space-between; align-items: center; font-size: 2.75mm; margin-bottom: 2.2mm; }}
.sc-hd b {{ font-size: 3.1mm; color: #1C2A35; }}
.sc-hd .m-dot, .sc-hd .w-dot {{ display: inline-flex; align-items: center; gap: 1.4mm; font-weight: 600; color: #4B5D69; }}
.sc-hd .m-dot i {{ width: 2.4mm; height: 2.4mm; background: #6B4E91; display: inline-block; border-radius: 0.4mm; }}
.sc-hd .w-dot i {{ width: 2.4mm; height: 2.4mm; background: #146E62; display: inline-block; border-radius: 0.4mm; }}
.sc-row {{ display: grid; grid-template-columns: 23mm 1fr 22mm 1fr 24mm; align-items: center; gap: 2.2mm; margin: 1.15mm 0; font-size: 2.85mm; font-variant-numeric: tabular-nums; }}
.sc-row b.vm {{ text-align: right; color: #6B4E91; font-family: "Avenir Next", "PingFang SC", sans-serif; }}
.sc-row b.vw {{ text-align: left; color: #146E62; font-family: "Avenir Next", "PingFang SC", sans-serif; }}
.sc-lbl {{ text-align: center; font-size: 2.65mm; color: #516470; font-weight: 600; }}
.sc-bar-l, .sc-bar-r {{ height: 2.3mm; background: #EAE5DA; border-radius: 1mm; overflow: hidden; display: flex; }}
.sc-bar-l {{ justify-content: flex-end; }}
.sc-bar-l span {{ background: #7D5BA6; height: 100%; border-radius: 1mm; }}
.sc-bar-r span {{ background: #1A8476; height: 100%; border-radius: 1mm; }}

.p1-notes {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 5mm; padding: 2.2mm 0 1.5mm; font-size: 2.55mm; color: #546875; line-height: 1.48; }}
.p1-notes b {{ color: #1C2A35; }}

.p-ft {{ display: flex; justify-content: space-between; align-items: center; padding-top: 1.8mm; border-top: 0.25mm solid #C5BEB0; font-size: 2.45mm; color: #6C7D87; }}
.p-ft b {{ color: #1C2A35; margin-right: 1.5mm; }}

.p2-insets {{ display: grid; grid-template-columns: 112mm 112mm 1fr 125mm 125mm; gap: 4.5mm; margin-top: 2.8mm; align-items: start; }}
.ins-card {{ display: flex; flex-direction: column; }}
.ins-hd {{ display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 1.3mm; }}
.ins-hd b {{ font-size: 3.35mm; color: #1C2A35; }}
.ins-hd span {{ font-family: "Avenir Next", sans-serif; font-size: 2.45mm; color: #6C7D87; }}
.ins-box-uk {{ width: 112mm; height: 96mm; border: 0.3mm solid #9BA9AD; background: #EAE6DC; overflow: hidden; }}
.ins-box-wk {{ width: 125mm; height: 100mm; border: 0.3mm solid #9BA9AD; background: #EAE6DC; overflow: hidden; }}
.ins-box-uk svg, .ins-box-wk svg {{ width: 100%; height: 100%; display: block; font-family: "PingFang SC", "Avenir Next", sans-serif; }}
.ins-cap {{ font-size: 2.45mm; color: #516470; margin-top: 1.3mm; line-height: 1.38; }}

.ins-guide {{ background: #FCFBF7; border: 0.28mm solid #CCC4B6; border-radius: 1.5mm; padding: 3.2mm 3.8mm; height: 105mm; display: flex; flex-direction: column; justify-content: space-between; }}
.ig-k {{ font-family: "Avenir Next", sans-serif; font-size: 2.3mm; letter-spacing: 0.3mm; font-weight: 700; color: #146E62; }}
.ins-guide h4 {{ font-family: "Songti SC", "STSong", serif; font-size: 4.1mm; margin: 0.6mm 0 1.5mm; }}
.ig-blk {{ border-top: 0.2mm solid #DDD6C8; padding-top: 1.6mm; margin-bottom: 1.5mm; font-size: 2.55mm; }}
.ig-blk > div {{ display: flex; justify-content: space-between; margin: 0.7mm 0; color: #455B6A; }}
.ig-blk .ig-t {{ font-weight: 700; margin-bottom: 1mm; }}
.ig-blk .ig-t.m {{ color: #6B4E91; }}
.ig-blk .ig-t.w {{ color: #146E62; }}
.ig-note {{ font-size: 2.32mm; color: #5E707D; line-height: 1.44; border-top: 0.2mm solid #DDD6C8; padding-top: 1.8mm; }}

.p2-tables {{ display: grid; grid-template-columns: 1fr 1fr; gap: 7mm; margin-top: 3mm; padding-top: 2.8mm; border-top: 0.3mm solid #C5BEB0; }}
.t-hd {{ display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 1.5mm; }}
.t-hd b {{ font-size: 3.8mm; }}
.t-hd span {{ font-size: 2.45mm; color: #6C7D87; }}
.mini-tbl {{ width: 100%; border-collapse: collapse; font-size: 2.65mm; font-variant-numeric: tabular-nums; background: #FCFBF7; }}
.mini-tbl th {{ background: #ECE8DE; border-top: 0.35mm solid #1C2A35; border-bottom: 0.25mm solid #B8B1A3; padding: 1.2mm 1.8mm; text-align: left; font-weight: 700; color: #2A3D4A; }}
.mini-tbl td {{ border-bottom: 0.18mm solid #E3DDD0; padding: 1.05mm 1.8mm; color: #364A57; }}
.mini-tbl tr.tot td {{ background: #F2EFE7; border-top: 0.25mm solid #B8B1A3; border-bottom: 0.35mm solid #8E999E; color: #1C2A35; }}
.mini-tbl .r {{ text-align: right; }}
.mini-tbl i {{ width: 2.5mm; height: 2.5mm; border-radius: 0.4mm; display: inline-block; vertical-align: -0.3mm; margin-right: 1.2mm; }}
.t-foot {{ font-size: 2.35mm; color: #647682; margin-top: 1.2mm; }}

.p2-indices {{ display: grid; grid-template-columns: 1fr 1fr; gap: 7mm; margin-top: 3mm; padding-top: 2.6mm; border-top: 0.3mm solid #C5BEB0; flex: 1; }}
.ix-hd {{ display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 1.5mm; }}
.ix-hd b {{ font-size: 3.8mm; }}
.ix-hd span {{ font-size: 2.45mm; color: #6C7D87; }}
.ix-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 3.5mm; }}
.ix-col {{ border-top: 0.4mm solid #146E62; padding-top: 1mm; }}
.ix-row {{ display: flex; align-items: center; gap: 1.2mm; font-size: 2.4mm; line-height: 4.1mm; color: #243642; }}
.ix-row.sep {{ border-top: 0.16mm solid #DCD5C7; margin-top: 0.4mm; padding-top: 0.4mm; }}
.ix-sw {{ width: 2.1mm; height: 2.1mm; border-radius: 0.35mm; flex: none; }}
.ix-id {{ font-family: "Avenir Next", sans-serif; font-weight: 700; color: #6C7D87; width: 6.4mm; flex: none; font-size: 2.2mm; }}
.ix-nm {{ flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.ix-cl {{ font-family: "Avenir Next", "PingFang SC", sans-serif; font-weight: 700; color: #146E62; flex: none; font-size: 2.2mm; }}

.p2-subnote {{ display: flex; justify-content: space-between; font-size: 2.35mm; color: #647682; margin-top: 1.2mm; }}
</style>
</head>
<body>
{body_content}
</body>
</html>"""

for suffix, pmode in [("both", "both"), ("p1", "p1"), ("p2", "p2")]:
    p_path = os.path.join(WORK_DIR, f"a2_plate_{suffix}.html")
    with open(p_path, "w", encoding="utf-8") as f:
        f.write(build_a2_plate(pmode))
print("2. Saved A2 print plate HTMLs")

# Render PDF via Chrome headless and 4K PNGs via Ghostscript!
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
pdf_out = os.path.join(OUT_DIR, "曼大与华威校园平面地图对比_终版.pdf")
subprocess.run([
    CHROME, "--headless=new", "--disable-gpu", "--no-sandbox",
    "--user-data-dir=/tmp/chrome_warwick_pdf",
    "--print-to-pdf-no-header",
    f"--print-to-pdf={pdf_out}",
    f"file://{os.path.join(WORK_DIR, 'a2_plate_both.html')}"
], check=True, capture_output=True)
print(f"   Rendered A2 2-page PDF: {pdf_out} ({os.path.getsize(pdf_out):,} bytes)")

# Render crisp 4K PNG plates directly from the vector PDF via Ghostscript (180 dpi -> 4210 x 2976 px!)
png_p1 = os.path.join(OUT_DIR, "曼大与华威校园平面对比_主图.png")
png_p2 = os.path.join(OUT_DIR, "曼大与华威校园平面对比_分图与索引.png")
for pno, png_dest in [(1, png_p1), (2, png_p2)]:
    subprocess.run([
        "/usr/local/bin/gs", "-q", "-dSAFER", "-dBATCH", "-dNOPAUSE",
        "-sDEVICE=png16m", "-r180", "-dTextAlphaBits=4", "-dGraphicsAlphaBits=4",
        f"-dFirstPage={pno}", f"-dLastPage={pno}",
        f"-sOutputFile={png_dest}", pdf_out
    ], check=True)
    print(f"   Rendered Page {pno} PNG: {png_dest} ({os.path.getsize(png_dest):,} bytes)")

# ==============================================================================
# DELIVERABLE 3: PURE-PYTHON MULTI-SHEET FORMATTED EXCEL WORKBOOK (.xlsx)
# ==============================================================================
def write_xlsx(path, sheets):
    def col_letter(idx):
        s = ""
        idx += 1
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
            ht = ' ht="24" customHeight="1"' if r_idx == 0 else (' ht="20" customHeight="1"' if r_idx == 1 else "")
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
            '<sheetFormatPr defaultRowHeight="18"/>'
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

sh1_rows = [
    ["维度 / 片区", "校园用地 (万㎡)", "建筑占地 (万㎡)", "总建筑面积 (万㎡)", "建筑覆盖率", "估算容积率", "等效层数", "口径与说明"],
    ["曼彻斯特大学 · 牛津路与萨克维尔街主片区", 53.26, 19.87, 86.88, "37.3%", 1.61, "4.4 层", "沿用前次终版实测口径（已扣原北校区转作 Sister 创新区约 8 万㎡）"],
    ["曼彻斯特大学 · 法洛菲尔德片区", 28.92, 2.93, 9.05, "10.1%", 0.31, "3.1 层", "阿米蒂奇体育中心、户外球场及南部飞地学生公寓区"],
    ["曼彻斯特大学 · 维多利亚公园宿舍区", 6.86, 1.80, 5.05, "26.3%", 0.74, "2.8 层", "Hulme / Dalton-Ellis / St Anselm / Canterbury Court 等宿舍"],
    ["曼彻斯特大学 · 丁斯盖特（约翰·赖兰兹）", 0.11, 0.11, 0.46, "100.0%", 4.00, "4.0 层", "市中心独立特藏图书馆"],
    ["【曼彻斯特大学 · 市区合计（终版基准）】", 89.04, 24.71, 101.44, "27.8%", 1.12, "4.1 层", "扣地下约 1.30 万㎡；不含焦德雷尔班克等郊区地产（全校广义约 270 公顷）"],
    ["英国华威大学 · 中心校区（教学科研 + WMG + 中心宿舍）", 83.16, 15.40, 42.20, "18.5%", 0.51, "2.7 层", "含中心核心、WMG 汽车与制造群、中心五大宿舍区及托西尔自然林地（含校属 Argent/Riley 2 栋）"],
    ["英国华威大学 · 湖畔宿舍区（Lakeside Village）", 26.04, 2.66, 7.39, "10.2%", 0.28, "2.8 层", "Heronbank、Lakeside、Sherbourne 9 栋公寓及人工生态湖水系绿带"],
    ["英国华威大学 · 克莱菲尔德生活与体育片区", 48.27, 2.05, 4.48, "4.2%", 0.09, "2.2 层", "Sports & Wellness Hub、Cryfield Village、能源中心及南翼 33 公顷户外球场群"],
    ["英国华威大学 · 韦斯特伍德校区（Westwood）", 24.46, 2.84, 5.08, "11.6%", 0.21, "1.8 层", "Millburn House、网球中心、400m 田径场、教育/终身学习教学区与 9 栋宿舍"],
    ["英国华威大学 · 吉比特山医学校区（Gibbet Hill）", 11.28, 1.83, 3.88, "16.2%", 0.34, "2.1 层", "华威医学院、生命科学实验室、IBRB、WCTU 等（核心界 R2437030 为 7.27 万㎡，含外围绿带 11.28 万㎡）"],
    ["【英国华威大学 · 主校园合计（校有主体基准）】", 193.21, 24.78, 63.04, "12.8%", 0.32, "2.5 层", "OSM 主校界 R2437023 实测 193.21 ha；不含外环 5 座停车楼（1.55 万㎡）及合作科技园/UTC；对应 HESA GIA 58.98 万㎡"],
    ["", "", "", "", "", "", "", ""],
    ["功能分区对照（清单校有建筑实测基底）", "曼大项数", "曼大占地 (㎡)", "曼大占比", "华威项数", "华威占地 (㎡)", "华威占比", "华威清单参考建面 (㎡)"],
]
for c in CAT_ORDER:
    mc, mfp, _ = M_CAT[c]
    wc, wfp, wgfa = W_CAT[c]
    sh1_rows.append([CAT_META[c][2], mc, mfp, f"{mfp/M_FP_LIST*100:.1f}%", wc, wfp, f"{wfp/W_FP_LIST*100:.1f}%", wgfa])
sh1_rows.append(["清单校有主体合计", len(M_ITEMS), M_FP_LIST, "100.0%", 78, W_FP_LIST, "100.0%", W_GFA_LIST])

sh2_rows = [["编号", "校图号", "片区", "功能大类", "细分用途", "建筑名称", "具体用途", "实际占地面积/估算 (㎡)", "占地测算口径", "参考建筑面积 (㎡)", "建面说明", "层数", "估算屋高 (m)", "网格", "备注"]]
for r in M_ITEMS:
    sh2_rows.append([
        r["id"], r.get("num", ""), r["area"], CAT_META[r["cat"]][2], r.get("sub", ""),
        r["name"], r["uses"], r.get("val"), r.get("fbasis", ""), r.get("gfa"), r.get("gfabasis", ""),
        r.get("floors"), r.get("high"), r.get("cell", ""), r.get("notes", "")
    ])

sh3_rows = [["编号", "官方图格(Jun 2024)", "片区", "功能大类", "细分用途", "英文名称", "中文译名", "具体用途", "实际占地面积/估算 (㎡)", "占地测算口径", "参考建筑面积 (㎡)", "建面说明", "层数", "估算屋高 (m)", "主图网格", "OSM 轮廓记录", "备注"]]
for r in W_ITEMS:
    sh3_rows.append([
        r["id"], r.get("num", ""), r["area"], CAT_META[r["cat"]][2], r.get("sub", ""),
        r["name"], r["name_cn"], r["uses"], r.get("val"), r.get("fbasis", ""), r.get("gfa"), r.get("gfabasis", ""),
        r.get("floors"), r.get("high"), r.get("cell", ""), r.get("shape", ""), r.get("notes", "")
    ])

sh4_rows = [
    ["对比维度", "曼彻斯特大学（University of Manchester）", "英国华威大学（University of Warwick）", "核心差异洞察"],
    ["校园规划范式与总体骨架", "19 世纪红砖都市单轴廊道型：以城市主干道牛津路（Oxford Road）为脊柱南北延展 2 公里，校区与城市街道高度混融，无封闭围墙。", "1965 年“平板玻璃”市郊绿地公园型：在考文垂南郊 193 公顷连续用地上整体规划，呈现“步行中心学研核 + 环状多村落宿舍 + 绿地湖泊运动环”的同心圈层结构。", "同为 2.16×2.16 km 视野，曼大需要额外两幅远端飞地分图，华威六大片区则一次性完整收容于主图。"],
    ["土地利用与开发强度", "市区四片区用地 89.0 万㎡，建筑占地约 24.7 万㎡，总建面约 101.4 万㎡；覆盖率 28%（核心主轴 37%），容积率 1.12，等效 4.1 层。", "主校园五片区用地 193.2 万㎡（曼大 2.17 倍），建筑占地约 24.8 万㎡（与曼大几乎持平），总建面约 63.0 万㎡（HESA GIA 59.0 万㎡）；覆盖率仅 13%，容积率仅 0.32，等效 2.5 层。", "建筑基底几乎相等，但曼大向高空叠加（容积率 3.5 倍于华威），华威向水平园林铺展（人均绿地与开敞度远胜）。"],
    ["教学与科研集群布局", "全学科沿牛津路线性混融：工程（Nancy Rothwell）、石墨烯（NGI/Masdar）、数理化、商学院与人文社科紧密串接，教学+科研合占建筑基底 56.7%。", "形成“南文商 + 中理化 + 北 WMG 智造”三段梯度：人文艺术（FAB/Oculus/Arts Centre）、社科与 WBS 围合中心广场；北翼以巴塔查亚楼 NAIC（1.36 万㎡基底）领衔构建英国最强产学研汽车制造集群，并直接衔接科技园。", "曼大侧重基础科学突破（石墨烯/核能/材料）的都市实验楼群；华威以大跨度工业工程综合体（WMG）和产学研科技园无缝共生著称。"],
    ["生活住宿与校园社区", "典型非寄宿都市大学格局：核心区仅存少数宿舍（Whitworth Park / Weston），生活及活动仅占 14.4%；绝大多数学生租住城区或集中于 2.8 公里外法洛菲尔德飞地。", "高度一体化全寄宿花园社区：校内建有 11 大宿舍村（Rootes、Bluebell、Arthur Vick、Jack Martin、Tocil、Claycroft、Heronbank、Lakeside、Sherbourne、Cryfield、Westwood）及三大旗舰会议酒店，生活及活动占比高达 40.9%（近曼大 3 倍）。", "住宿模式是两校功能结构最大分水岭：华威将“学习—居住—会务”压缩进 10 分钟步行园林圈，曼大则与大曼彻斯特都市租赁市场深度共生。"],
    ["行政与交通组织", "行政以老四方院（John Owens）为历史象征核心，其余职能分散于牛津路沿线 13 栋楼宇；核心轴线为全欧最繁忙公交走廊之一。", "校级行政高度集约（评议会楼治理 + 西北门户 University House 5,870 ㎡ 职能总部 + 韦斯特伍德 IT/后勤基地）；采取“外环 5 座多层停车楼（1.55 万㎡）+ 核心区步行化 + 中心巴士总站”的现代人车分流体系。", "华威借助全新绿地规划实现严格的人车分流与集中式后勤保障；曼大则依托城市公共交通主廊实现开放渗透。"],
    ["医学与生命科学分区", "Stopford 大楼（1.31 万㎡基底）与生物医学科研集群紧邻牛津路南段，与 NHS 曼彻斯特皇家医院（MRI）贴邻共建，与主校园无缝衔接。", "实行“林带隔离的独立医学园”策略：在中心校区东南约 950 米的吉比特山（Gibbet Hill）独立设立华威医学院、生命科学主楼与 IBRB（合计基底 1.83 万㎡），临床医院则依托考文垂大学医院（UHCW）。", "曼大医学内嵌都市主廊且直连大型综合医院；华威医学院与生命科学集中于吉比特山静谧林地，仍保持步行 12 分钟可达主校。"],
    ["体育与公共文化设施", "体育室内外分离（牛津路 Sugden 与城市共享游泳馆 + 2.8 km 外法洛菲尔德室外球场）；文化地标呈“多点市民博物馆群”（曼大博物馆、惠特沃思美术馆、约翰·赖兰兹特藏馆）。", "拥有超大规模一站式校园体育生态：西南部 8,620 ㎡ 体育与健康中心紧邻 33.2 公顷克莱菲尔德连片户外球场，北部韦斯特伍德另配室内网球中心与 400 米标准田径场；文化高度集聚于伦敦外最大校园艺术中心（Warwick Arts Centre，8,940 ㎡ 基底）。", "曼大文化设施面向百年都市公众散点渗透；华威以“大型单核艺术中心 + 超大校园运动绿带”打造自给自足的区域文体中心。"],
]

xlsx_out = os.path.join(OUT_DIR, "曼大与华威主要建筑与空间指标对照.xlsx")
write_xlsx(xlsx_out, [
    ("核心指标与片区汇总", sh1_rows, [40, 16, 16, 18, 14, 14, 14, 56]),
    ("曼彻斯特大学建筑清单", sh2_rows, [8, 9, 14, 12, 10, 36, 44, 16, 14, 16, 22, 8, 12, 10, 34]),
    ("英国华威大学建筑清单", sh3_rows, [8, 14, 16, 12, 10, 38, 28, 48, 16, 14, 16, 28, 8, 12, 10, 24, 38]),
    ("空间布局与功能分区对比", sh4_rows, [20, 48, 48, 46]),
])
print(f"3. Saved formatted Excel workbook: {xlsx_out} ({os.path.getsize(xlsx_out):,} bytes)")

# ==============================================================================
# DELIVERABLE 4: COMPREHENSIVE MARKDOWN REPORT
# ==============================================================================
md_lines = [
    "# 曼彻斯特大学与英国华威大学主要建筑清单、占地测算与校园空间布局对比报告",
    "",
    "2026 年 12 月 23 日　｜　依据曼彻斯特大学前次终版项目实测（2026.10 校图）、英国华威大学官方校园总图（`mastercampusmap_brandcolours_jun24_webv1.pdf` 与 MazeMap 互动地图）、HESA 高校地产统计及 OpenStreetMap WGS84 建筑轮廓实测整理",
    "",
    "---",
    "",
    "## 一、两校宏观空间指标与功能分区对比总览",
    "",
    "### 1.1 主校园核心空间指标对照（同口径）",
    "",
    "| 指标 | 曼彻斯特大学（市区四大片区 · 沿用终版实测） | 英国华威大学（主校园五片区校有主体 · 基准口径） | 对比关系（华威 / 曼大） |",
    "|---|---:|---:|---:|",
    "| **校园用地** | **约 89.0 万㎡**（89.04 万㎡） | **约 193.2 万㎡**（193.21 万㎡；广义校产含农林及 Wellesbourne 约 290 公顷） | **2.17×** |",
    "| **建筑占地（基底投影）** | **约 24.7 万㎡**（24.71 万㎡；清单 84 项 22.52 万㎡） | **约 24.8 万㎡**（清单 78 项校有主体 24.78 万㎡；另 5 座外环多层停车楼 1.55 万㎡） | **1.00×（几乎持平）** |",
    "| **总建筑面积（GFA）** | **约 101.4 万㎡**（101.44 万㎡；官方 GIA 逾 88.7 万㎡） | **约 63.0 万㎡**（63.04 万㎡；对应 HESA 官方全校净内部面积 GIA 58.98 万㎡，比值 1.07×） | **0.62×** |",
    "| **建筑覆盖率** | **约 28%**（27.8%；牛津路主廊道高达 37.3%） | **约 13%**（12.8% 不含停车楼；中心校区 18.5%、克莱菲尔德区仅 4.2%） | **-15.0 个百分点** |",
    "| **估算容积率（FAR）** | **约 1.12**（扣地下 1.3 万㎡） | **约 0.32**（扣地下约 0.4 万㎡；按 HESA GIA 约 0.31） | **0.29×** |",
    "| **等效地上层数** | **约 4.1 层** | **约 2.5 层** | **-1.6 层** |",
    "",
    "> **测算口径与数据核验说明**：两校均未向公众逐栋开放单体建筑精确占地台账，仅在英国高等教育统计局（HESA）地产记录中披露全校宏观总量（曼大 229 栋、总 GIA 逾 88.7 万㎡；华威全校总 GIA 589,778 ㎡、绿地约 178 公顷、户外运动场 33.2 公顷）。本报告曼大 84 项数据完全沿用前次终版项目测量结果；华威 80 项（78 项校有主体 + 2 项合作机构）逐栋基底均采用 **WGS84 椭球局部投影鞋带公式** 对 OpenStreetMap 闭合轮廓（已检核零重叠、扣内院）精确测算并取整至 10 ㎡，属 **约/估算值**；参考建筑面积优先采用校方/设计院公开建面（如 NAIC 33,000 ㎡、Bluebell 16,727 ㎡、Sports & Wellness Hub 13,650 ㎡、FAB 13,260 ㎡、Oculus 8,488 ㎡、IBRB 7,000 ㎡、MSB 6,000 ㎡、EIC 4,100 ㎡、DAC 2,400 ㎡），其余按层数与 0.85 折减系数保守估算，78 项汇总总建面 63.04 万㎡ 与 HESA 官方 GIA 58.98 万㎡ 高度自洽（GFA/GIA ≈ 1.07）。此外，原白田（Whitefields）低层旧宿舍已于 2026 年拆除复绿，外环 5 座多层停车楼（共 15,515 ㎡）按同曼大口径不计入教学/办公主清单，仅在图面以浅灰基础设施表示并在注释中单列说明。",
    "",
    "### 1.2 七大功能分区占地结构对照（清单校有主体）",
    "",
    "| 功能分区 | 曼大项数 | 曼大占地估算 (㎡) | 曼大占比 | 华威项数 | 华威占地估算 (㎡) | 华威占比 | 华威参考总建面 (㎡) |",
    "|---|---:|---:|---:|---:|---:|---:|---:|",
]
for c in CAT_ORDER:
    mc, mfp, _ = M_CAT[c]
    wc, wfp, wgfa = W_CAT[c]
    md_lines.append(f"| **{CAT_META[c][2]}** | {mc} | {mfp:,} | {mfp/M_FP_LIST*100:.1f}% | {wc} | {wfp:,} | {wfp/W_FP_LIST*100:.1f}% | {wgfa:,} |")
md_lines.append(f"| **校有主体合计** | **{len(M_ITEMS)}** | **{M_FP_LIST:,}** | **100.0%** | **78** | **{W_FP_LIST:,}** | **100.0%** | **{W_GFA_LIST:,}** |")

md_lines += [
    "",
    "*(注：华威清单另列 2 项合作机构——`W79` 华威大学科技园核心孵化集群，占地约 9,070 ㎡；`W80` WMG 青年工程师学院合作中学，占地约 2,220 ㎡——在平面图中以白色斜线区分，同曼大 Sister/MRI 口径独立核算，不计入校有主体合计。)*",
    "",
    "---",
    "",
    "## 二、曼彻斯特大学主要建筑清单（共 84 项，沿用终版项目测量）",
    "",
    "| 编号 | 校图号 | 片区 | 功能分区 | 建筑名称 | 具体用途 | 占地面积估算 (㎡) | 参考建面 / 口径说明 |",
    "|---|---|---|---|---|---|---:|---|",
]
for r in M_ITEMS:
    gfa_s = f"{r['gfa']:,} ㎡（{r['gfabasis']}）" if r.get("gfa") else f"未公开（约 {r['floors']} 层）"
    md_lines.append(f"| {r['id']} | {r.get('num','')} | {r['area']} | {CAT_META[r['cat']][2]} | {r['name']} | {r['uses']} | 约 {r['val']:,}（{r.get('fbasis','估算')}） | {gfa_s} |")

md_lines += [
    "",
    "---",
    "",
    "## 三、英国华威大学主要建筑清单（共 80 项，依据 Jun 2024 官方校园总图及 OSM 实测）",
    "",
    "| 编号 | 官方图格 | 片区 | 功能分区 | 建筑名称（中英文） | 具体用途 | 占地面积估算 (㎡) | 参考建筑面积与口径 |",
    "|---|---|---|---|---|---|---:|---|",
]
for r in W_ITEMS:
    partner_tag = "【合作机构】" if r.get("partner") else ""
    md_lines.append(f"| {r['id']} | {r.get('num','')} | {r['area']} | {CAT_META[r['cat']][2]} | {partner_tag}{r['name']}（{r['name_cn']}） | {r['uses']} | 约 {r['val']:,}（{r['fbasis']}） | 约 {r['gfa']:,} ㎡（{r['gfabasis']}） |")

md_lines += [
    "",
    "---",
    "",
    "## 四、两校校园空间布局与功能分区差异深度对比",
    "",
    "### 1. 城市廊道 vs. 绿地公园：同等基底下的两种空间极化范式",
    "- **曼彻斯特大学（都市单轴高密廊道）**：脱胎于 19 世纪维多利亚红砖学院与原 UMIST 理工学院，校园沿牛津路（Oxford Road）主轴南北紧凑延展约 2 公里，与大曼彻斯特城区肌理无缝混融。在 89.0 万㎡ 市区用地内通过 4–9 层中高强度开发叠加出约 **101.4 万㎡** 总建筑面积，核心牛津路走廊建筑覆盖率高达 **37.3%**、容积率达 **1.61**。由于老城土地高度稀缺，特藏图书馆（丁斯盖特，距主馆 2.0 km）与主力本科宿舍/室外球场（法洛菲尔德，距主馆 2.8 km）均被迫呈现离散飞地形态。",
    "- **英国华威大学（市郊同心圈层园林校园）**：作为 1965 年兴建的英国代表性“平板玻璃（Plate-glass）”大学，华威在考文垂南缘 193.2 万㎡ 连续园林用地上实施了完整的总体规划。令人震撼的是，两校校有建筑基底总量几乎完全相等（**曼大 24.7 万㎡ vs. 华威 24.8 万㎡**），但华威凭借 **2.17 倍的校园用地**，将建筑覆盖率压低至 **12.8%**、综合容积率压低至 **0.32**、等效层数降至 **2.5 层**——中心、湖畔、克莱菲尔德、韦斯特伍德与吉比特山全部六大片区一气呵成地落位于同一 **2.16 × 2.16 公里** 的公园绿带之中。",
    "",
    "### 2. 生活住宿占比悬殊（40.9% vs. 14.4%）：全寄宿社区 vs. 都市租赁共生",
    "- 两校七大功能分区中差异最剧烈的并非教学或行政，而是**生活及活动板块**：华威大学生活及活动类建筑基底高达 **101,250 ㎡（占全校校有基底 40.9%）**，几乎达到曼彻斯特大学（32,360 ㎡、14.4%）的 **3.1 倍**。",
    "- 华威通过绕核布局的 **11 大校内宿舍村**（中心区的 Rootes、Bluebell、Jack Martin、Arthur Vick、Tocil、Claycroft；西翼的 Heronbank、Lakeside、Sherbourne；南翼新建的 Cryfield Village；北翼的 Westwood 9 栋公寓）叠加三大自营旗舰会议酒店综合体（Radcliffe、Scarman、The Slate，基底合占 1.44 万㎡），构建出高度自给自足的“10 分钟步行全寄宿学术—会务生态圈”。反观曼大，核心牛津路用地寸土寸金，教学与科研建筑合占 **56.7%**，绝大多数学生居住功能由都市住宅区及 2.8 公里外法洛菲尔德学生村承接。",
    "",
    "### 3. 学科集群与产学研组织：基础科学都市核 vs. WMG 汽车智造重镇",
    "- **曼彻斯特大学**将材料与石墨烯（NGI、Masdar、Royce Hub）、工程（Nancy Rothwell）、数理化与商学、人文紧密混融在牛津路单轴内，强调高密度都市步行可达与跨院系偶遇。",
    "- **华威大学**在中心校区内部演化出清晰的**南北三段学术梯度**：南端围绕中心广场集聚人文艺术（FAB、The Oculus、Warwick Arts Centre）、社会科学与商学院（WBS）；中段通过架空现代主义科学连廊（Science Concourse）串接化学、物理、MAS 与传统工程学院；北翼则依托 **华威制造集团（WMG）** 建起全英罕见的大型产学研工程矩阵——仅 **巴塔查亚勋爵楼 / 国家汽车创新中心（NAIC）** 单栋基底就达 **13,570 ㎡**（GIA 33,000 ㎡，远超曼大任何单一科研或教学楼），并联动 IMC、IDL、MEC、IIPSI、AMMC 与北侧 **华威大学科技园（Science Park）**，形成“基础科研—工程中试—企业孵化”零距离衔接带。",
    "",
    "### 4. 医学、体育与文化地标配置差异",
    "- **医学布局**：曼大 Stopford 医学综合楼（1.31 万㎡）与生物医学科研集群紧贴牛津路南段，与 NHS 曼彻斯特皇家医院（MRI）直接融合；华威则在中心校区东南约 950 米林带之外单设 **吉比特山（Gibbet Hill）医学校区**，集聚华威医学院、生命科学主楼与 IBRB（合计基底 1.83 万㎡），临床医院教学则依托考文垂大学医院（UHCW）。",
    "- **体育设施**：两校室内体育建筑基底总量接近（曼大 13,750 ㎡ vs. 华威 14,070 ㎡），但空间体验截然不同——华威在西南湖畔建成 8,620 ㎡ 旗舰 **体育与健康中心（Sports & Wellness Hub）**，出门即衔接 **33.2 公顷** 连片草坪/人造草球场，北翼韦斯特伍德另配 4 片室内网球馆与 400 米标准田径场；曼大则依托城区室内场馆（Sugden、与市政府共享的 Aquatics Centre）搭配 2.8 公里外法洛菲尔德室外球场。",
    "- **文化与交通**：曼大拥有散落于城区轴线上的百年市民级文博集群（曼彻斯特博物馆、惠特沃思美术馆、约翰·赖兰兹特藏馆）；华威则将演艺文化高度聚焦于中心广场的 **华威艺术中心（8,940 ㎡ 基底，伦敦以外英国最大大学综合艺术中心）**，并借由外环 5 座集中式多层停车楼（共 1.55 万㎡）与中心巴士总站，彻底实现校园核心区的人车分流与宁静步行体验。",
    "",
    "---",
    "",
    "## 五、附：本套终版产出文件清单",
    "",
    "- **交互式双校同比例电子地图集**：`曼大与华威校园平面地图对比_终版.html`（支持同步缩放、测距、7 类功能筛选、10 组典型建筑联动对比、1:1 米制轮廓拖拽叠合、以及曼大分图/华威 1:5000 核心详图切换）",
    "- **A2 横向双页严格比例印刷图册**：`曼大与华威校园平面地图对比_终版.pdf`",
    "- **高分辨率 4K 平面对比图**：`曼大与华威校园平面对比_主图.png`（1:8000 并排主图）与 `曼大与华威校园平面对比_分图与索引.png`（分图、双核 1:5000 详图、核算总表与 164 项全建筑索引）",
    "- **结构化多表对照数据簿**：`曼大与华威主要建筑与空间指标对照.xlsx`",
    "- **完整建筑清单与空间对比报告**：`曼大与华威校园建筑清单与空间布局对比报告.md`",
]

md_out = os.path.join(OUT_DIR, "曼大与华威校园建筑清单与空间布局对比报告.md")
with open(md_out, "w", encoding="utf-8") as f:
    f.write("\n".join(md_lines) + "\n")
print(f"4. Saved Markdown report: {md_out} ({os.path.getsize(md_out):,} bytes)")
print("ALL DELIVERABLES BUILT SUCCESSFULLY!")
