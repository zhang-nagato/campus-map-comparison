#!/usr/bin/env python3
"""Assemble all final deliverables comparing The University of Manchester (using exact
measurements & SVGs from the prior final project) and The University of Edinburgh:
1. Interactive Web Atlas: 曼大与爱大校园平面地图对比_终版.html
2. Print-ready A2 Landscape 2-Page Vector Plates (HTML -> PDF + 4K PNGs via Chrome):
   - 曼大与爱大校园平面地图对比_终版.pdf
   - 曼大与爱大校园平面对比_主图.png
   - 曼大与爱大校园平面对比_分图与索引.png
3. Multi-sheet Formatted Excel Workbook: 曼大与爱大主要建筑与空间指标对照.xlsx
4. Detailed Analytical Report: 曼大与爱大校园建筑清单与空间布局对比报告.md
"""
import json
import math
import os
import re
import zipfile
from collections import defaultdict
from html import escape

REF_HTML = "/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与哥伦比亚大学_精修版/曼大与哥大校园平面地图对比_精修版.html"
ED_ITEMS_PATH = "/Users/zhangqiyue/Desktop/room/edinburgh_work/edinburgh_items.json"
ED_SVGS_DIR = "/Users/zhangqiyue/Desktop/room/edinburgh_work/svgs"
OUT_DIR = "/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与爱丁堡大学_终版"
os.makedirs(OUT_DIR, exist_ok=True)

# 1. Extract verbatim Manchester items, SVGs (M, R, A), and overlay paths from prior final HTML
ref_html = open(REF_HTML, "r", encoding="utf-8").read()
ref_items = json.loads(re.search(r"const ITEMS = (\[.*?\]);", ref_html, re.S).group(1))
M_ITEMS = [x for x in ref_items if x["id"].startswith("M")]
assert len(M_ITEMS) == 84, f"Expected 84 Manchester items, got {len(M_ITEMS)}"

def extract_svg(site_code):
    m = re.search(rf'<svg[^>]*data-site="{site_code}"[^>]*>.*?</svg>', ref_html, re.S)
    assert m, f"Missing SVG for site {site_code}"
    # Normalize data-id="wM-M01" -> data-id="M01" so interactive click/selection works 100% cleanly!
    return re.sub(r'data-id="w[A-Z]-([A-Z]\d+)"', r'data-id="\1"', m.group(0))

SVG_M = extract_svg("M")
SVG_R = extract_svg("R")
SVG_A = extract_svg("A")

# Extract Manchester overlay paths (#ovBase)
ov_base_m = re.search(r'<g id="ovBase"[^>]*>(.*?)</g>', ref_html, re.S)
assert ov_base_m, "Missing ovBase in ref HTML"
OV_M_PATHS = ov_base_m.group(1)

# 2. Load Edinburgh items & SVGs, compute anchor coords for interactive zoom/pin
ED_ITEMS_RAW = json.load(open(ED_ITEMS_PATH, "r", encoding="utf-8"))
LOCS_ED = {
    "E": (-3.1848, 55.9448, 2160, 2160),
    "K": (-3.1744, 55.9226, 1000, 800),
    "Q": (-3.1342, 55.9214, 1000, 800),
}
def wgs84_ll(lon_deg, lat_deg):
    a, e2 = 6378137.0, 0.0066943799901413165
    phi = math.radians(lat_deg)
    s, c = math.sin(phi), math.cos(phi)
    denom = math.sqrt(1.0 - e2 * s * s)
    return math.radians(1.0) * (a / denom) * c, math.radians(1.0) * (a * (1.0 - e2) / (denom ** 3))

def ed_to_m(site, lon, lat):
    lon0, lat0, _, _ = LOCS_ED[site]
    kx, ky = wgs84_ll(lon0, lat0)
    return round((lon - lon0) * kx, 1), round((lat0 - lat) * ky, 1)

E_ITEMS = []
for x in ED_ITEMS_RAW:
    ax, ay = ed_to_m(x["site"], x["cx"], x["cy"])
    rec = dict(x)
    rec["anchor"] = [ax, ay]
    rec["gfa_est"] = x["gfa"]
    rec["gfa_basis"] = x["gfabasis"]
    rec["hatch"] = bool(x["partner"])
    rec["kind"] = x["type"]
    rec["display_name"] = f"{x['name']}（{x['name_cn']}）"
    E_ITEMS.append(rec)

def load_ed_svg(code):
    s = open(os.path.join(ED_SVGS_DIR, f"svg_{code}.svg"), "r", encoding="utf-8").read()
    return re.sub(r'data-id="w[A-Z]-([A-Z]\d+)"', r'data-id="\1"', s)

SVG_E = load_ed_svg("E")
SVG_K = load_ed_svg("K")
SVG_Q = load_ed_svg("Q")
OV_E_PATHS = open(os.path.join(ED_SVGS_DIR, "ov_E_paths.txt"), "r", encoding="utf-8").read()

ALL_ITEMS = M_ITEMS + E_ITEMS
assert len(ALL_ITEMS) == 184

# Category summary statistics for both universities (uni-owned only for totals!)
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
E_CAT = cat_stats(E_ITEMS, exclude_partner=True)
M_FP_LIST = sum(v[1] for v in M_CAT.values())
E_FP_LIST = sum(v[1] for v in E_CAT.values())
E_GFA_LIST = sum(v[2] for v in E_CAT.values())
assert sum(v[0] for v in M_CAT.values()) == 84 and M_FP_LIST == 225180
assert sum(v[0] for v in E_CAT.values()) == 99 and E_FP_LIST == 206220

# ==============================================================================
# DELIVERABLE 1: INTERACTIVE WEB ATLAS (曼大与爱大校园平面地图对比_终版.html)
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
<g id="ovTop" opacity="0.78">{OV_E_PATHS}</g>
</svg>"""

PAIRS_DATA = [
    {"role": "综合图书馆",   "m": "M36", "e": "E01"},
    {"role": "历史行政核心", "m": "M29", "e": "E30"},
    {"role": "毕业礼堂",     "m": "M31", "e": "E21"},
    {"role": "商学院大楼",   "m": "M12", "e": "E10"},
    {"role": "信息与数据",   "m": "M20", "e": "E02"},
    {"role": "跨学科旗舰",   "m": "M69", "e": "E42"},
    {"role": "老医学院",     "m": "M59", "e": "E20"},
    {"role": "学生活动中心", "m": "M48", "e": "E23"},
    {"role": "室内体育馆",   "m": "M06", "e": "E49"},
    {"role": "学生公寓区",   "m": "M62", "e": "E61"},
]

pair_chips_html = "".join(
    f'<button type="button" class="pair-chip" data-m="{p["m"]}" data-e="{p["e"]}" data-role="{p["role"]}">{p["role"]}</button>'
    for p in PAIRS_DATA
)

# Build interactive HTML using the refined design system (Manchester Purple #6B4E91 vs Edinburgh Crimson #A62639)
INTERACTIVE_HTML = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>两校校园平面地图对比 · 曼彻斯特大学 / 爱丁堡大学</title>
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
  --uoe: #A62639;
  --uoe-soft: #F7E4E7;
  --shadow: 0 10px 32px rgba(24, 38, 48, 0.12);
}}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; background: var(--paper); color: var(--ink); font: 14px/1.5 "PingFang SC", "Hiragino Sans GB", "Avenir Next", -apple-system, sans-serif; -webkit-font-smoothing: antialiased; }}
h1, h2, h3, p {{ margin: 0; }}
button, input, select {{ font: inherit; color: inherit; }}
a {{ color: #8C1D2E; text-underline-offset: 3px; text-decoration-color: #D8A2AB; }}
button {{
  background: var(--card); border: 1px solid var(--rule); border-radius: 6px;
  padding: 6px 11px; cursor: pointer; white-space: nowrap;
  display: inline-flex; align-items: center; gap: 6px; font-weight: 500;
}}
button:hover {{ background: #F0ECE2; border-color: #A6B2B4; }}
button:focus-visible, input:focus-visible, select:focus-visible {{ outline: 2px solid var(--uoe); outline-offset: 2px; }}
button:disabled {{ opacity: .38; pointer-events: none; }}
button[aria-pressed="true"] {{ background: var(--uoe-soft); border-color: #D48C97; color: #7C1928; font-weight: 600; }}
[hidden] {{ display: none !important; }}

.shell {{ max-width: 1920px; margin: 0 auto; padding: 14px clamp(14px, 2.2vw, 38px) 26px; }}

.masthead {{
  display: flex; align-items: flex-end; justify-content: space-between; gap: 16px; flex-wrap: wrap;
  padding-bottom: 13px; border-bottom: 2px solid var(--ink); position: relative;
}}
.masthead::after {{ content: ""; position: absolute; left: 0; right: 0; bottom: -5px; height: 1px; background: var(--rule-strong); }}
.mh-kicker {{ font-family: "Avenir Next", sans-serif; font-size: 10.5px; letter-spacing: .16em; color: var(--uoe); font-weight: 700; text-transform: uppercase; margin-bottom: 3px; }}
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
.kc-who .de {{ background: var(--uoe); }}
.kc-nums {{ display: flex; align-items: baseline; justify-content: space-between; gap: 4px; font-variant-numeric: tabular-nums; font-family: "Avenir Next", "PingFang SC", sans-serif; }}
.kc-nums b {{ font-size: 14.5px; font-weight: 700; white-space: nowrap; }}
.kc-nums b span {{ font-size: 11px; font-weight: 500; color: var(--muted); margin-left: 2px; }}
.kc-nums .cm {{ color: var(--uom); }}
.kc-nums .ce {{ color: var(--uoe); }}
.kc-nums .vs {{ font-style: normal; font-size: 11px; color: #9BA5AC; }}
.kc-bars {{ display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }}
.kb-l, .kb-r {{ height: 5px; background: #E9E4D9; border-radius: 3px; overflow: hidden; display: flex; }}
.kb-l {{ justify-content: flex-end; }}
.kb-l span {{ display: block; height: 100%; background: linear-gradient(90deg, #8F70B5, var(--uom)); border-radius: 3px; }}
.kb-r span {{ display: block; height: 100%; background: linear-gradient(90deg, var(--uoe), #C94A5C); border-radius: 3px; }}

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
.sw-hatch {{ background: repeating-linear-gradient(-45deg, #BA4472, #BA4472 3px, #FAF8F2 3px, #FAF8F2 5px); border-color: #7D284A; }}
.sw-dm {{ width: 9px; height: 9px; background: #FAF8F2; border: 1.6px solid #62717A; transform: rotate(45deg); display: inline-block; margin: 0 2px; flex: none; }}
#catSummary {{ font-weight: 600; color: var(--uoe); }}

.pair-bar {{ margin-top: 9px; display: flex; align-items: center; gap: 7px; flex-wrap: wrap; font-size: 12.5px; color: var(--sub); }}
.pair-bar-lbl {{ font-weight: 700; color: var(--ink); margin-right: 2px; }}
.pair-chip {{ font-size: 12px; padding: 4px 10px; border-radius: 99px; background: var(--card); border: 1px solid var(--rule); color: var(--sub); }}
.pair-chip:hover {{ border-color: var(--uoe); color: var(--uoe); background: var(--uoe-soft); }}
.pair-chip[aria-pressed=true] {{ background: var(--ink); color: #FAF8F2; border-color: var(--ink); }}

.stage-pair {{ margin-top: 12px; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: clamp(12px, 1.5vw, 24px); }}
.stage-aux {{ margin-top: 12px; display: grid; grid-template-columns: minmax(0, 896fr) minmax(0, 1000fr); gap: clamp(12px, 1.4vw, 20px); align-items: start; }}
.map-pane {{ min-width: 0; background: var(--card); border: 1px solid var(--rule-strong); border-radius: 10px; overflow: hidden; box-shadow: 0 3px 14px rgba(28, 42, 53, 0.06); display: flex; flex-direction: column; }}
.pane-hd {{ padding: 10px 15px; border-bottom: 1px solid var(--rule); display: flex; align-items: baseline; justify-content: space-between; gap: 8px; flex-wrap: wrap; background: linear-gradient(180deg, #FDFCF9, #F7F4EC); }}
.pane-title {{ display: flex; align-items: baseline; gap: 9px; }}
.pane-title h2 {{ font-family: "Songti SC", "STSong", "PingFang SC", serif; font-size: clamp(17px, 1.35vw, 22px); font-weight: 700; }}
.pane-en {{ font-family: "Baskerville", "Georgia", serif; font-style: italic; font-size: 13px; color: var(--muted); }}
.pane-tag {{ font-size: 12px; font-weight: 600; color: var(--uom); }}
.map-pane.uoe-pane .pane-tag {{ color: var(--uoe); }}

.viewport {{ position: relative; width: 100%; aspect-ratio: 1 / 1; overflow: hidden; background: #EAE6DC; cursor: grab; user-select: none; -webkit-user-select: none; touch-action: none; }}
.map-pane.aux-uk .viewport {{ aspect-ratio: 896 / 768; }}
.map-pane.aux-ed .viewport {{ aspect-ratio: 1000 / 800; }}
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
.ov-mono #ovTop .ov-e {{ fill: #A62639 !important; stroke: #631320; stroke-width: 1.1; }}
.overlay-panel {{ background: var(--card); border: 1px solid var(--rule-strong); border-radius: 10px; padding: 15px 16px; display: flex; flex-direction: column; gap: 13px; }}
.overlay-panel h3 {{ font-family: "Songti SC", "STSong", "PingFang SC", serif; font-size: 17px; border-bottom: 1px solid var(--rule); padding-bottom: 8px; }}
.ov-desc {{ font-size: 12.5px; color: var(--sub); line-height: 1.55; }}
.ov-ctrl {{ display: flex; flex-direction: column; gap: 5px; font-size: 12.5px; }}
.ov-ctrl label {{ display: flex; justify-content: space-between; font-weight: 600; color: var(--ink); }}
.ov-ctrl.m input[type=range] {{ width: 100%; accent-color: var(--uom); }}
.ov-ctrl.e input[type=range] {{ width: 100%; accent-color: var(--uoe); }}
.ov-presets {{ display: grid; grid-template-columns: 1fr; gap: 6px; }}
.ov-presets button {{ justify-content: flex-start; font-size: 12.5px; padding: 7px 10px; }}
.ov-readout {{ background: var(--surface); border: 1px solid var(--rule); border-radius: 6px; padding: 8px 10px; font-size: 12px; color: var(--sub); font-variant-numeric: tabular-nums; }}
.ov-legend {{ display: flex; gap: 14px; font-size: 12.5px; font-weight: 600; }}
.ov-legend span {{ display: inline-flex; align-items: center; gap: 6px; }}
.ov-legend i {{ width: 12px; height: 12px; border-radius: 3px; display: inline-block; }}

#readout {{ position: fixed; right: 20px; bottom: 20px; z-index: 40; width: min(460px, 94vw); max-height: 58vh; overflow: auto; background: var(--card); border: 1px solid var(--rule-strong); border-top: 4px solid var(--accent, var(--uoe)); border-radius: 10px; padding: 15px 18px 16px; box-shadow: var(--shadow); }}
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
.pr-side.e h4 {{ color: var(--uoe); }}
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
.tag-part {{ font-size: 10px; font-weight: 700; color: #9C2F59; background: #F7E4EC; border: 1px solid #DFB1C3; border-radius: 3px; padding: 1px 4px; margin-left: 4px; }}

#aboutDlg {{ width: min(820px, 94vw); overflow: auto; }}
#aboutDlg h4 {{ margin: 14px 0 5px; font-size: 14.5px; color: var(--uoe); }}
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
        <span class="mh-sub">曼彻斯特大学 / 爱丁堡大学</span>
      </div>
    </div>
    <div class="mh-actions">
      <div class="mode-tabs" role="tablist" aria-label="对比视图模式">
        <button id="tabPair" type="button" aria-pressed="true">并排主校区</button>
        <button id="tabOverlay" type="button" aria-pressed="false">1:1 叠合透视</button>
        <button id="tabAux" type="button" aria-pressed="false">四大分图同比例</button>
      </div>
      <button id="btnKpiToggle" type="button" class="icon-btn" aria-pressed="true">数据对比</button>
      <button id="btnDir" type="button" class="icon-btn">建筑清单 (184)</button>
      <button id="btnAbout" type="button" class="icon-btn">空间布局与核算口径</button>
    </div>
  </header>

  <section class="kpi-strip" id="kpiStrip" aria-label="两校空间尺度与密度对比">
    <div class="kpi-card">
      <div class="kc-title"><span>市区主片区用地</span><span class="kc-who"><i class="dm"></i>曼大 · 爱大<i class="de"></i></span></div>
      <div class="kc-nums"><b class="cm">89.0<span>万㎡</span></b><i class="vs">vs</i><b class="ce">约 64.7<span>万㎡</span></b></div>
      <div class="kc-bars"><div class="kb-l"><span style="width:100.0%"></span></div><div class="kb-r"><span style="width:72.7%"></span></div></div>
    </div>
    <div class="kpi-card">
      <div class="kc-title"><span>建筑占地（基底）</span><span class="kc-who"><i class="dm"></i>曼大 · 爱大<i class="de"></i></span></div>
      <div class="kc-nums"><b class="cm">约 24.7<span>万㎡</span></b><i class="vs">vs</i><b class="ce">约 21.7<span>万㎡</span></b></div>
      <div class="kc-bars"><div class="kb-l"><span style="width:100.0%"></span></div><div class="kb-r"><span style="width:87.8%"></span></div></div>
    </div>
    <div class="kpi-card">
      <div class="kc-title"><span>市区总建筑面积</span><span class="kc-who"><i class="dm"></i>曼大 · 爱大<i class="de"></i></span></div>
      <div class="kc-nums"><b class="cm">约 101.4<span>万㎡</span></b><i class="vs">vs</i><b class="ce">约 72.5<span>万㎡</span></b></div>
      <div class="kc-bars"><div class="kb-l"><span style="width:100.0%"></span></div><div class="kb-r"><span style="width:71.5%"></span></div></div>
    </div>
    <div class="kpi-card">
      <div class="kc-title"><span>建筑覆盖率</span><span class="kc-who"><i class="dm"></i>曼大 · 爱大<i class="de"></i></span></div>
      <div class="kc-nums"><b class="cm">约 28%</b><i class="vs">vs</i><b class="ce">约 34%</b></div>
      <div class="kc-bars"><div class="kb-l"><span style="width:82.9%"></span></div><div class="kb-r"><span style="width:100.0%"></span></div></div>
    </div>
    <div class="kpi-card">
      <div class="kc-title"><span>估算容积率 (FAR)</span><span class="kc-who"><i class="dm"></i>曼大 · 爱大<i class="de"></i></span></div>
      <div class="kc-nums"><b class="cm">约 1.12</b><i class="vs">vs</i><b class="ce">约 1.11</b></div>
      <div class="kc-bars"><div class="kb-l"><span style="width:100.0%"></span></div><div class="kb-r"><span style="width:99.1%"></span></div></div>
    </div>
  </section>

  <div class="toolbar" id="toolbarMap">
    <div class="search-wrap" id="searchWrap">
      <svg width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 20 20"><circle cx="8.5" cy="8.5" r="5.5"/><path d="M13 13l4.5 4.5"/></svg>
      <input id="q" type="search" autocomplete="off" placeholder="搜索 184 项建筑、编号或用途（⌘K），如 Old College、JCMB、Nucleus、Stopford" aria-label="搜索建筑">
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
      <span class="leg-ctx"><i class="sw" style="background:#DCD8CE;border-color:#B5B0A3"></i>周边建筑</span>
      <span class="leg-ctx"><i class="sw-dm"></i>周边地标（灰色）</span>
      <span class="leg-ctx"><i class="sw" style="background:#C9DCBF;border-color:#93B387"></i>绿地乔木</span>
      <span class="leg-ctx"><i class="sw" style="background:#B3D1DC;border-color:#7FA9BA"></i>水域</span>
      <span class="leg-ctx"><i class="sw sw-hatch"></i>合作医院/旧址</span>
      <span id="catSummary">共收录 184 项（曼大 84 · 爱大 100）</span>
    </div>
  </div>

  <div class="pair-bar" id="pairBar">
    <span class="pair-bar-lbl">典型建筑 1:1 联动直达：</span>
    {pair_chips_html}
  </div>

  <!-- MODE 1: SIDE-BY-SIDE MAIN CAMPUSES -->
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
        <span class="pf-note">沿牛津路单轴走廊串联工程、科研、老四方院与医学院；主图收录 82 项（全表 84 项）</span>
        <span class="pf-span" id="spanM">视野宽 2,160 m</span>
      </div>
    </article>

    <article class="map-pane uoe-pane" data-pane="E">
      <div class="pane-hd">
        <div class="pane-title"><h2>爱丁堡大学</h2><span class="pane-en">The University of Edinburgh</span></div>
        <span class="pane-tag">中心校区、劳里斯顿、荷里路德与波洛克宿舍区</span>
      </div>
      <div class="viewport" id="viewE" aria-label="爱丁堡大学平面图">
        {SVG_E}
        <div class="hud-compass" title="正北朝上">{COMPASS_SVG}</div>
        <div class="hud-scale"><i id="barE" class="scale-line"></i><span id="lenE">200 m</span></div>
        <div class="hud-ruler-badge" id="rbadgeE" hidden></div>
      </div>
      <div class="pane-foot">
        <span class="pf-note">老城多组团嵌入历史肌理：乔治广场、老/新学院、艺术学院、荷里路德与波洛克宿舍区同框（67 项）</span>
        <span class="pf-span" id="spanE">视野宽 2,160 m</span>
      </div>
    </article>
  </section>

  <!-- MODE 2: 1:1 DRAGGABLE METRIC OVERLAY -->
  <section class="overlay-stage" id="stageOverlay" hidden>
    <div class="overlay-canvas-card">
      <div class="pane-hd">
        <div class="pane-title"><h2>两校 1:1 真实尺度叠合透视</h2><span class="pane-en">Direct Metric Footprint Overlay</span></div>
        <span class="pane-tag" style="color:var(--uoe)">拖动爱丁堡大学轮廓自由叠合 · 滚轮缩放</span>
      </div>
      <div class="overlay-viewport" id="ovViewport">
        {OV_SVG}
        <div class="hud-compass">{COMPASS_SVG}</div>
        <div class="hud-scale"><i id="barOV" class="scale-line"></i><span id="lenOV">200 m</span></div>
      </div>
    </div>
    <aside class="overlay-panel">
      <h3>叠合控制台</h3>
      <p class="ov-desc">两校建筑轮廓均按严格米制平面坐标绘制（每格网格 200 m）。可直接拖动深红色的爱丁堡大学中心片区与波洛克宿舍轮廓叠合在紫色的曼彻斯特大学牛津路走廊之上，直观体会“东西向多组团分散嵌入”与“南北向线性廊道串联”的空间尺度差异。</p>
      <div class="ov-legend">
        <span><i style="background:#7E4E9E"></i>曼彻斯特大学主校区</span>
        <span><i style="background:#A62639"></i>爱丁堡大学中心+波洛克</span>
      </div>
      <div class="ov-ctrl m">
        <label><span>曼彻斯特大学透明度</span><span id="ovOpMVal">86%</span></label>
        <input id="ovOpM" type="range" min="0.1" max="1" step="0.02" value="0.86">
      </div>
      <div class="ov-ctrl e">
        <label><span>爱丁堡大学透明度</span><span id="ovOpEVal">78%</span></label>
        <input id="ovOpE" type="range" min="0.1" max="1" step="0.02" value="0.78">
      </div>
      <button id="ovMonoBtn" type="button" aria-pressed="true">双色轮廓模式（点击切换功能色）</button>
      <div class="ov-presets">
        <button type="button" data-ov="center">复位 · 两校图幅中心对齐</button>
        <button type="button" data-ov="quad">爱大老学院（Old College）→ 叠合曼大老四方院</button>
        <button type="button" data-ov="lib">爱大主图书馆 → 叠合曼大主图书馆</button>
        <button type="button" data-ov="efi">爱大未来研究院（EFI）→ 叠合曼大商学院</button>
      </div>
      <div class="ov-readout" id="ovOffset">爱大相对曼大偏移：ΔX = 0 m，ΔY = 0 m（1 : 1 真实米制叠合）</div>
    </aside>
  </section>

  <!-- MODE 3: FOUR SAME-SCALE INSET CAMPUSES -->
  <section class="stage-aux" id="stageAux" hidden>
    <article class="map-pane uom-pane aux-uk" data-pane="R">
      <div class="pane-hd">
        <div class="pane-title"><h2>曼大 · 丁斯盖特</h2><span class="pane-en">Deansgate</span></div>
        <span class="pane-tag">距主馆西北约 2.0 km · 宽 896 m</span>
      </div>
      <div class="viewport" id="viewR" aria-label="曼大 · 丁斯盖特平面图">
        {SVG_R}
        <div class="hud-compass" title="正北朝上">{COMPASS_SVG}</div>
        <div class="hud-scale"><i id="barR" class="scale-line"></i><span id="lenR">200 m</span></div>
        <div class="hud-ruler-badge" id="rbadgeR" hidden></div>
      </div>
      <div class="pane-foot">
        <span class="pf-note">约翰·赖兰兹图书馆（M83），市中心特藏阅览与手稿档案空间</span>
        <span class="pf-span" id="spanR">视野宽 896 m</span>
      </div>
    </article>

    <article class="map-pane uoe-pane aux-ed" data-pane="K">
      <div class="pane-hd">
        <div class="pane-title"><h2>爱大 · 国王建筑群</h2><span class="pane-en">The King's Buildings Campus</span></div>
        <span class="pane-tag">距乔治广场南约 2.4 km · 宽 1,000 m</span>
      </div>
      <div class="viewport" id="viewK" aria-label="爱大 · 国王建筑群平面图">
        {SVG_K}
        <div class="hud-compass" title="正北朝上">{COMPASS_SVG}</div>
        <div class="hud-scale"><i id="barK" class="scale-line"></i><span id="lenK">200 m</span></div>
        <div class="hud-ruler-badge" id="rbadgeK" hidden></div>
      </div>
      <div class="pane-foot">
        <span class="pf-note">独立郊区理工核心园区：数理（JCMB）、化学、生物、工程与核芯枢纽（E68–E94）</span>
        <span class="pf-span" id="spanK">视野宽 1,000 m</span>
      </div>
    </article>

    <article class="map-pane uom-pane aux-uk" data-pane="A">
      <div class="pane-hd">
        <div class="pane-title"><h2>曼大 · 法洛菲尔德</h2><span class="pane-en">Fallowfield</span></div>
        <span class="pane-tag">距主馆东南约 2.8 km · 宽 896 m</span>
      </div>
      <div class="viewport" id="viewA" aria-label="曼大 · 法洛菲尔德平面图">
        {SVG_A}
        <div class="hud-compass" title="正北朝上">{COMPASS_SVG}</div>
        <div class="hud-scale"><i id="barA" class="scale-line"></i><span id="lenA">200 m</span></div>
        <div class="hud-ruler-badge" id="rbadgeA" hidden></div>
      </div>
      <div class="pane-foot">
        <span class="pf-note">阿米蒂奇体育中心（M84）、室外球场及南部学生公寓区</span>
        <span class="pf-span" id="spanA">视野宽 896 m</span>
      </div>
    </article>

    <article class="map-pane uoe-pane aux-ed" data-pane="Q">
      <div class="pane-hd">
        <div class="pane-title"><h2>爱大 · 生物医学园区</h2><span class="pane-en">Edinburgh BioQuarter · Little France</span></div>
        <span class="pane-tag">距乔治广场东南约 4.2 km · 宽 1,000 m</span>
      </div>
      <div class="viewport" id="viewQ" aria-label="爱大 · 生物医学园区平面图">
        {SVG_Q}
        <div class="hud-compass" title="正北朝上">{COMPASS_SVG}</div>
        <div class="hud-scale"><i id="barQ" class="scale-line"></i><span id="lenQ">200 m</span></div>
        <div class="hud-ruler-badge" id="rbadgeQ" hidden></div>
      </div>
      <div class="pane-foot">
        <span class="pf-note">校监医学楼、QMRI、IRR 再生医学与厄舍大楼（斜线为 NHS 皇家医院与儿童医院）</span>
        <span class="pf-span" id="spanQ">视野宽 1,000 m</span>
      </div>
    </article>
  </section>

  <footer class="page-footer">
    <span>资料来源：<a href="https://documents.manchester.ac.uk/display.aspx?DocID=6507#page=1" target="_blank" rel="noreferrer">曼大校园总图 10.26</a> · <a href="https://www.manchester.ac.uk/about/maps/interactive-map/" target="_blank" rel="noreferrer">曼大互动地图</a> · <a href="https://www.ed.ac.uk/sites/default/files/2026-10/Campus%20maps.pdf" target="_blank" rel="noreferrer">爱大官方校园总图 10.26</a> · <a href="https://www.ed.ac.uk/maps/maps" target="_blank" rel="noreferrer">爱大互动地图</a> · <a href="https://www.ed.ac.uk/estates" target="_blank" rel="noreferrer">Edinburgh Estates Vision</a></span>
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
  <div class="dlg-hd"><h3>两校主要建筑总览与定位索引（共 184 项）</h3><button id="btnCloseDir" type="button" class="close-x">×</button></div>
  <div class="dir-bar">
    <select id="dirScope" aria-label="范围">
      <option value="all">全部校区（184）</option>
      <option value="M">曼彻斯特大学（84）</option>
      <option value="E">爱丁堡大学全部（100）</option>
      <option value="E_c">爱大 · 中心/劳里斯顿/荷里路德（60）</option>
      <option value="E_p">爱大 · 波洛克宿舍区（7）</option>
      <option value="E_k">爱大 · 国王建筑群（27）</option>
      <option value="E_q">爱大 · 生物医学园区（6）</option>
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
  <h4>一、核心空间指标对照（市区主要校区同口径）</h4>
  <table>
    <thead><tr><th>学校与片区</th><th class="num">校园用地(万㎡)</th><th class="num">建筑占地(万㎡)</th><th class="num">总建面(万㎡)</th><th class="num">覆盖率</th><th class="num">容积率</th><th class="num">等效层数</th></tr></thead>
    <tbody>
      <tr><td><b>曼彻斯特大学（市区四大片区 · 终版基准）</b></td><td class="num">89.0</td><td class="num">24.7</td><td class="num">101.4</td><td class="num">28%</td><td class="num"><b>1.12</b></td><td class="num">4.1 层</td></tr>
      <tr><td><b>爱丁堡大学（市区四大片区校有主体 · 基准）</b></td><td class="num">64.7</td><td class="num">21.7</td><td class="num">72.5</td><td class="num">34%</td><td class="num"><b>1.11</b></td><td class="num">3.3 层</td></tr>
      <tr><td>　├ 中心校区、劳里斯顿与荷里路德</td><td class="num">27.7</td><td class="num">10.9</td><td class="num">38.6</td><td class="num">39%</td><td class="num">1.39</td><td class="num">3.5 层</td></tr>
      <tr><td>　├ 波洛克宿舍区（Pollock Halls）</td><td class="num">10.2</td><td class="num">2.2</td><td class="num">7.4</td><td class="num">22%</td><td class="num">0.73</td><td class="num">3.4 层</td></tr>
      <tr><td>　├ 国王建筑群（核心建成区；总地产约35万㎡）</td><td class="num">18.9</td><td class="num">6.3</td><td class="num">19.2</td><td class="num">33%</td><td class="num">1.01</td><td class="num">3.0 层</td></tr>
      <tr><td>　└ 生物医学园区校有主体（不含 NHS 医院）</td><td class="num">7.9</td><td class="num">2.3</td><td class="num">7.3</td><td class="num">29%</td><td class="num">0.93</td><td class="num">3.2 层</td></tr>
    </tbody>
  </table>
  <h4>二、曼彻斯特大学测量口径（100% 沿用前次终版实测）</h4>
  <p>直接继承前次终版项目数据（M01–M84 共 84 项，清单实测基底合计 225,180 ㎡；市区四大片区用地 89.04 万㎡、总建筑占地约 24.71 万㎡、总建面约 101.44 万㎡，扣地下 1.30 万㎡后估算容积率约 1.12），不含焦德雷尔班克天文台等郊外地产（全校地产总计约 270 公顷，官方全校 GIA 逾 88.7 万㎡）。</p>
  <h4>三、爱丁堡大学测量口径与官方数据交叉核验</h4>
  <p>以 2026 年 10 月爱丁堡大学官方校园总图（Campus maps.pdf）及波洛克宿舍目录为基准，选取 100 项代表建筑（99 项校有主体 + 1 项 NHS 合作教学医院综合体 E100）。单体占地采用 OpenStreetMap 建筑物闭合轮廓按 WGS84 椭球局部投影鞋带公式测算并取整至 10 ㎡（内院扣减），99 项校有楼宇基底合计 206,220 ㎡；参考建筑面积优先采用校方/设计院公开建面（如主图书馆 20,000 ㎡、EFI 21,000 ㎡、Bayes 9,400 ㎡、Nucleus 8,130 ㎡、Engineering Forum 6,500 ㎡、IRR 18,100 ㎡、Usher 11,000 ㎡、Chrystal Macmillan 7,445 ㎡、Murray Library 1,950 ㎡），其余按层数与英式历史/现代建筑折减系数（0.85）保守估算，四大片区校有总建面约 72.5 万㎡，占爱大 Estates Vision 公布全校约 550 栋楼总 GIA 86.4 万㎡（含郊区 Easter Bush 兽医学院、Western General 临床区及散落公寓）的 83.9%，宏观高度自洽。</p>
  <h4>四、两校校园空间布局与功能分区核心差异</h4>
  <p>两校同属英国老牌城市研究型大学，市区综合容积率几乎一致（1.12 vs 1.11），但空间组织范式截然不同：<b>曼彻斯特大学</b>呈“单轴线性廊道融合型”，工、理、文、商、医高度密集地串联于牛津路—萨克维尔街单一主轴；<b>爱丁堡大学</b>受城堡山崖、草地公园与亚瑟王座地形制约，演化出“老城历史组团 + 多核郊区专业卫星园”格局——人文社科、法神艺教、信息数据与室内体育深嵌联合国世界遗产老城肌理（覆盖率高达 39%），而基础理工（国王建筑群）与现代临床转化医学（生物医学园区）则外迁至城市南翼独立园区。</p>
</dialog>

<script>
const ITEMS = {json.dumps(ALL_ITEMS, ensure_ascii=False)};
const BY_ID = Object.fromEntries(ITEMS.map(r => [r.id, r]));
const PAL = {{"教学":{{"fill":"#2E5E99","stroke":"#1C3D66","wash":"#DCE7F4","label":"教学","en":"Academic"}},"科研":{{"fill":"#1D7E76","stroke":"#11524D","wash":"#D5EAE7","label":"科研","en":"Research"}},"行政":{{"fill":"#C45A3B","stroke":"#873822","wash":"#F3DDD5","label":"行政","en":"Administration"}},"生活":{{"fill":"#D8932F","stroke":"#946017","wash":"#F6E8CE","label":"生活及活动","en":"Living & Student Life"}},"体育":{{"fill":"#5E8F43","stroke":"#3B5E28","wash":"#DFEAD7","label":"体育","en":"Sports & Athletics"}},"文博":{{"fill":"#764F9A","stroke":"#4C3068","wash":"#E7DEF0","label":"图书及文化","en":"Libraries & Culture"}},"医疗":{{"fill":"#BA4472","stroke":"#7D284A","wash":"#F2D8E2","label":"医疗及医学","en":"Medicine & Health"}}}};
const FRAMES = {{"M":[0,0,2160,2160],"E":[0,0,2160,2160],"R":[0,0,896,768],"A":[0,0,896,768],"K":[0,0,1000,800],"Q":[0,0,1000,800]}};
const NS = 'http://www.w3.org/2000/svg';

const $ = id => document.getElementById(id);
const $$ = sel => Array.from(document.querySelectorAll(sel));
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const esc = s => String(s ?? '').replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');

const ALIASES = {{
  M36: '主馆 主图书馆 曼大图书馆 main library',
  M25: '曼彻斯特博物馆 曼大博物馆 museum',
  M31: '惠特沃思礼堂 毕业典礼 老四方院 whitworth hall',
  M29: '约翰欧文斯 老四方院 行政主楼 john owens',
  M12: '曼彻斯特商学院 ambs business school',
  M08: '南希 罗斯韦尔 工程楼 mecd nancy rothwell',
  M69: '国家石墨烯研究院 graphene ngi',
  M59: '医学楼 医学院 stopford',
  M48: '学生会 学生活动中心 students union',
  M06: '萨格登体育中心 sugden sports',
  M83: '约翰 赖兰兹 图书馆 特藏 john rylands',
  M84: '阿米蒂奇体育中心 法洛菲尔德 armitage fallowfield',
  E01: '主图书馆 乔治广场 30 号 main library george square',
  E02: '信息学论坛 计算机 人工智能 informatics forum',
  E03: '贝叶斯中心 数据科学 bayes centre',
  E04: '阿普尔顿塔楼 appleton tower',
  E06: '乔治广场 40 号 大卫休谟塔 david hume tower 40 george square',
  E10: '爱丁堡商学院 business school',
  E20: '老医学院 old medical school teviot',
  E21: '麦克尤恩礼堂 毕业大厅 mcewan hall',
  E22: '蒂维厄特学生会 teviot row house',
  E23: '波特罗学生中心 potterrow eusa',
  E30: '老学院 法学院 塔尔博特赖斯美术馆 old college talbot rice playfair',
  E31: '新学院 神学院 new college divinity mound',
  E42: '爱丁堡未来研究院 原皇家医院 efi edinburgh futures institute',
  E43: '爱丁堡艺术学院 eca main building lauriston',
  E49: '普莱森斯体育中心 健身房 pleasance sports centre exercise',
  E50: '圣伦纳德楼 游泳馆 体育学院 st leonards land',
  E61: '波洛克宿舍 校监庭院 pollock halls chancellors court',
  E68: '麦克斯韦大楼 数学 物理 jcmb james clerk maxwell',
  E69: '约瑟夫布莱克 化学楼 joseph black chemistry',
  E70: '核芯教学枢纽 nucleus kings buildings',
  E71: '默里图书馆 murray library',
  E76: '工程论坛 新工程楼 engineering forum',
  E95: '校监医学楼 医学院 chancellors building bioquarter',
  E96: '女王医学研究所 qmri',
  E97: '再生与修复研究所 干细胞 irr scrm',
  E98: '厄舍大楼 公共卫生 usher building institute',
  E100: '爱丁堡皇家医院 儿童医院 royal infirmary rie nhs'
}};

let mode = 'pair';
let zoom = 1;
let focusCat = '';
let selectedIds = new Set();
let rulerOn = false;
const fields = {{}};
const rulerState = {{}};

function activeFields() {{
  if (mode === 'pair') return [fields.M, fields.E];
  if (mode === 'aux') return [fields.R, fields.K, fields.A, fields.Q];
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
  const showAdaptive = (zoom > 1.75 || !!focusCat) && !document.body.classList.contains('hide-labels');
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
    if (label.length > 32) label = label.replace('Alliance Manchester Business School', 'AMBS').replace('University of Edinburgh Business School', 'Business School');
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
    const eCnt = ITEMS.filter(r => r.id.startsWith('E') && r.cat === cat).length;
    $('catSummary').textContent = `${{PAL[cat].label}}：曼大 ${{mCnt}} 项 / 爱大 ${{eCnt}} 项`;
  }} else {{
    $('catSummary').textContent = '共收录 184 项（曼大 84 · 爱大 100）';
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
    const targetMode = 'ME'.includes(r.site) ? 'pair' : 'aux';
    if (mode !== targetMode) switchMode(targetMode);
    const p = fields[r.site];
    p.x = r.anchor[0]; p.y = r.anchor[1];
    setZoom(Math.max(zoom, 2.5));
  }}
  if (focusCat && r.cat !== focusCat) setCategory('');
  if (r.site && fields[r.site]) {{
    const el = fields[r.site].svg.querySelector(`.building[data-id="${{id}}"]`);
    el?.classList.add('selected');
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
  $('rdTop').innerHTML = `<span><b>${{r.id}}</b>${{r.num ? ' · 图号 ' + esc(r.num) : ''}} · ${{esc(r.school)}} · ${{esc(r.area)}} · 网格 <b>${{esc(r.cell)}}</b>${{r.partner ? ' · 合作机构' : ''}}</span>`;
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

function comparePair(role, mid, eid, btn) {{
  if (mode !== 'pair') switchMode('pair');
  closeDetail();
  const mr = BY_ID[mid], er = BY_ID[eid];
  if (!mr || !er) return;
  if (focusCat) setCategory('');
  selectedIds.add(mid); selectedIds.add(eid);
  btn?.setAttribute('aria-pressed', 'true');
  fields.M.x = mr.anchor[0]; fields.M.y = mr.anchor[1];
  fields.E.x = er.anchor[0]; fields.E.y = er.anchor[1];
  setZoom(2.85);
  fields.M.svg.querySelector(`.building[data-id="${{mid}}"]`)?.classList.add('selected');
  fields.E.svg.querySelector(`.building[data-id="${{eid}}"]`)?.classList.add('selected');
  addPin('M', mr.anchor, PAL[mr.cat].fill);
  addPin('E', er.anchor, PAL[er.cat].fill);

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
    `<div class="pr-side e"><h4>${{er.id}} · ${{esc(er.name)}}${{er.name_cn ? '（' + esc(er.name_cn) + '）' : ''}}</h4><div class="pr-stat">${{fmtStat(er)}}</div><p>${{esc(er.uses)}}</p></div>`;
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
    g.innerHTML = `<circle cx="${{pt.x.toFixed(1)}}" cy="${{pt.y.toFixed(1)}}" r="9" fill="#A62639" stroke="#FFF" stroke-width="3"/>`;
    p.svg.appendChild(g);
    rulerState[p.k] = {{ p1: pt, p2: null, g }};
    $('rbadge' + p.k).textContent = '已选起点 · 点击第二点测距';
    $('rbadge' + p.k).hidden = false;
  }} else {{
    st.p2 = pt;
    const dist = Math.hypot(pt.x - st.p1.x, pt.y - st.p1.y);
    const walkMin = Math.max(1, Math.round(dist / 78));
    st.g.innerHTML =
      `<line x1="${{st.p1.x.toFixed(1)}}" y1="${{st.p1.y.toFixed(1)}}" x2="${{pt.x.toFixed(1)}}" y2="${{pt.y.toFixed(1)}}" stroke="#FFF" stroke-width="8" opacity="0.9"/>` +
      `<line x1="${{st.p1.x.toFixed(1)}}" y1="${{st.p1.y.toFixed(1)}}" x2="${{pt.x.toFixed(1)}}" y2="${{pt.y.toFixed(1)}}" stroke="#C45A3B" stroke-width="3.5" stroke-dasharray="10 6"/>` +
      `<circle cx="${{st.p1.x.toFixed(1)}}" cy="${{st.p1.y.toFixed(1)}}" r="8" fill="#C45A3B" stroke="#FFF" stroke-width="2.5"/>` +
      `<circle cx="${{pt.x.toFixed(1)}}" cy="${{pt.y.toFixed(1)}}" r="8" fill="#C45A3B" stroke="#FFF" stroke-width="2.5"/>`;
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
  $('ovOffset').textContent = `爱大相对曼大偏移：ΔX = ${{Math.round(ov.dx)}} m，ΔY = ${{Math.round(ov.dy)}} m（1 : 1 真实米制叠合）`;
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
  $('ovOpE').addEventListener('input', e => {{ $('ovTop').style.opacity = e.target.value; $('ovOpEVal').textContent = Math.round(e.target.value * 100) + '%'; }});
  $('ovMonoBtn').onclick = () => {{
    const on = $('ovMonoBtn').getAttribute('aria-pressed') !== 'true';
    $('ovMonoBtn').setAttribute('aria-pressed', String(on));
    $('ovSvg').classList.toggle('ov-mono', on);
  }};
  $$('[data-ov]').forEach(b => b.onclick = () => {{
    const p = b.dataset.ov;
    if (p === 'center') {{ ov.dx = 0; ov.dy = 0; ov.zoom = 1; }}
    else if (p === 'quad') {{ const m = BY_ID.M29.anchor, e = BY_ID.E30.anchor; ov.dx = m[0] - e[0]; ov.dy = m[1] - e[1]; ov.zoom = 1.45; }}
    else if (p === 'lib') {{ const m = BY_ID.M36.anchor, e = BY_ID.E01.anchor; ov.dx = m[0] - e[0]; ov.dy = m[1] - e[1]; ov.zoom = 1.55; }}
    else if (p === 'efi') {{ const m = BY_ID.M12.anchor, e = BY_ID.E42.anchor; ov.dx = m[0] - e[0]; ov.dy = m[1] - e[1]; ov.zoom = 1.45; }}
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
    if (sc === 'E' && !r.id.startsWith('E')) return false;
    if (sc === 'E_c' && !(r.site === 'E' && r.area !== '波洛克宿舍区')) return false;
    if (sc === 'E_p' && r.area !== '波洛克宿舍区') return false;
    if (sc === 'E_k' && r.site !== 'K') return false;
    if (sc === 'E_q' && r.site !== 'Q') return false;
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

'MERAKQ'.split('').forEach(bindViewport);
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
  comparePair(b.dataset.role, b.dataset.m, b.dataset.e, b);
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

html_out = os.path.join(OUT_DIR, "曼大与爱大校园平面地图对比_终版.html")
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
                nm = nm.replace("Alliance Manchester Business School", "AMBS").replace("Manchester Conference Centre and Pendulum Hotel", "Conference Ctr & Pendulum Hotel").replace("NIHR / Wellcome Trust Clinical Research Facility", "NIHR / Wellcome Clinical Research").replace("University of Edinburgh Business School", "UoE Business School").replace("The Noreen and Kenneth Murray Library", "Noreen & Kenneth Murray Library").replace("Institute for Regeneration and Repair (North & South)", "Inst. for Regeneration & Repair (IRR)").replace("Royal Infirmary of Edinburgh & RHCYP (NHS Partner)", "Royal Infirmary & RHCYP (NHS)").replace("Anne Rowling Regenerative Neurology Clinic", "Anne Rowling Neurology Clinic").replace("FloWave Ocean Energy Research Facility", "FloWave Ocean Energy Facility").replace("Edinburgh Centre for Carbon Innovation (ECCI)", "Edinburgh Ctr Carbon Innov. (ECCI)").replace("Pollock Towers (Turner/Grant/Lee/Baird/Ewing)", "Pollock Towers (5 Halls)").replace("John Murray, March & Mary Brück Buildings", "John Murray, March & Mary Brück").replace("Ag. Bell, Rankine, Muir & Structures Lab", "Bell, Rankine, Muir & Structures").replace("West Mains Student Accom. & Arcadia Nursery", "West Mains Accom. & Nursery").replace("Estates Hub, MEP Building & Glasshouse", "Estates Hub, MEP & Glasshouse").replace("Old Medical School & William Robertson Wing", "Old Medical School & Robertson Wing").replace("Ashworth Laboratories (incl. Ashworth 2 & 3)", "Ashworth Laboratories (1–3)").replace("John Burnett House & St Leonard's Hall", "John Burnett & St Leonard's Hall").replace("South Hall & Salisbury Green (The Scott)", "South Hall & The Scott").replace("Hudson Beare Building & Lecture Theatre", "Hudson Beare Bldg & Theatre").replace("Centre for Sport and Exercise (Pleasance)", "Pleasance Sports Complex (CSE)").replace("Queen's Medical Research Institute (QMRI)", "Queen's Medical Research Inst. (QMRI)")
            cell = r["cell"]
            if r["id"] == "M83": cell = "分图1"
            elif r["id"] == "M84": cell = "分图2"
            elif cell == "国王建筑群": cell = "国王"
            elif cell == "生物医学园区": cell = "医学"
            badge = " ▤" if (r.get("partner") or r["id"] in ("M80", "M81")) else ""
            sep = ' class="sep"' if (idx > 0 and idx % 7 == 0) else ""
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
    """Build exact 594mm x 420mm A2 Landscape print plates (1:8000 strict scale)."""
    # Exact 1:8000 scale math on A2 (594mm x 420mm):
    # 2160 m / 8000 = 270.0 mm !!
    # 896 m / 8000 = 112.0 mm (width), 768 m / 8000 = 96.0 mm (height) !!
    # 1000 m / 8000 = 125.0 mm (width), 800 m / 8000 = 100.0 mm (height) !!
    # Scale bar 500 m / 8000 = 62.5 mm (five 12.5 mm segments = 100m each) !!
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

    def page_header(no, title):
        return f"""<header class="p-hd">
          <div class="p-hd-l">
            <div class="p-kicker">COMPARATIVE CAMPUS CARTOGRAPHY · SAME-SCALE ARCHITECTURAL PLAN ATLAS</div>
            <div class="p-title-row">
              <h1>{title}</h1>
              <span class="p-vrule"></span>
              <span class="p-schools">曼彻斯特大学 &nbsp;/&nbsp; 爱丁堡大学</span>
            </div>
          </div>
          <div class="p-hd-r">
            <div class="p-scale-lbl"><span>A2 横向原尺寸</span><b>1 : 8 000</b></div>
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
          <span><i style="background:#DCD8CE;border:0.3mm solid #B5B0A3"></i>周边建筑</span>
          <span><em class="dm"></em>周边地标（灰色）</span>
          <span><i style="background:#C9DCBF"></i>绿地与乔木</span>
          <span><i style="background:#B3D1DC"></i>水域</span>
          <span><i class="ht"></i>合作医院或旧址</span>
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
            <div><h2>爱丁堡大学</h2><em>The University of Edinburgh</em></div>
            <span class="tag-e">中心校区、劳里斯顿、荷里路德与波洛克宿舍片区</span>
          </div>
          <div class="p-frame-wrap">
            <div class="ticks-x">{ticks_top}</div>
            <div class="frame-mid">
              <div class="ticks-y">{ticks_side}</div>
              <div class="map-box-main">{SVG_E}</div>
              <div class="ticks-y">{ticks_side}</div>
            </div>
            <div class="ticks-x">{ticks_top}</div>
          </div>
        </div>
      </div>

      <div class="p1-summary">
        <div class="sum-side">
          <h3><i class="bar-m"></i>沿牛津路串联的单轴城市廊道</h3>
          <p>工程与石墨烯科研楼群密集分布于牛津路北段与萨克维尔街片区；向南沿牛津路线性串联博物馆、老四方院、主图书馆、学生会、医学院与惠特沃思公园，形成高连续性、低中层（等效 4.1 层）的开放城市校园廊道。</p>
          <div class="sum-badges"><span>主图收录 82 项（全表 84 项）</span><span>等效地上约 4.1 层</span></div>
        </div>

        <div class="sum-center">
          <div class="sc-hd"><span class="m-dot"><i></i>曼彻斯特大学（市区四片区）</span><b>规模与空间密度对照</b><span class="e-dot">爱丁堡大学（市区四片区）<i></i></span></div>
          <div class="sc-row"><b class="vm">89.0 万㎡</b><div class="sc-bar-l"><span style="width:100%"></span></div><span class="sc-lbl">校园用地</span><div class="sc-bar-r"><span style="width:72.7%"></span></div><b class="ve">约 64.7 万㎡</b></div>
          <div class="sc-row"><b class="vm">约 24.7 万㎡</b><div class="sc-bar-l"><span style="width:100%"></span></div><span class="sc-lbl">建筑占地</span><div class="sc-bar-r"><span style="width:87.8%"></span></div><b class="ve">约 21.7 万㎡</b></div>
          <div class="sc-row"><b class="vm">约 101.4 万㎡</b><div class="sc-bar-l"><span style="width:100%"></span></div><span class="sc-lbl">总建筑面积</span><div class="sc-bar-r"><span style="width:71.5%"></span></div><b class="ve">约 72.5 万㎡</b></div>
          <div class="sc-row"><b class="vm">约 28%</b><div class="sc-bar-l"><span style="width:82.9%"></span></div><span class="sc-lbl">建筑覆盖率</span><div class="sc-bar-r"><span style="width:100%"></span></div><b class="ve">约 34%</b></div>
          <div class="sc-row"><b class="vm">约 1.12</b><div class="sc-bar-l"><span style="width:100%"></span></div><span class="sc-lbl">估算容积率</span><div class="sc-bar-r"><span style="width:99.1%"></span></div><b class="ve">约 1.11</b></div>
        </div>

        <div class="sum-side">
          <h3><i class="bar-e"></i>嵌入老城肌理的多核组团与卫星园区</h3>
          <p>中心片区沿乔治广场、老/新学院、劳里斯顿艺术学院与荷里路德深嵌世界遗产老城街廓（建筑覆盖率 39%），东缘衔接波洛克宿舍区；理工（国王建筑群）与现代医学（生物医学园区）独立外迁，见第 02 页分图。</p>
          <div class="sum-badges"><span>主图收录 67 项（全表 100 项）</span><span>等效地上约 3.3 层</span></div>
        </div>
      </div>

      <div class="p1-notes">
        <div><b>读图与比例</b> 两幅主图均为正北朝上、严格 1 : 8 000 同比例，图幅各为 2.16 × 2.16 公里（每格 360 米）；四幅同比例远端分图与完整索引见第 02 页。</div>
        <div><b>着色与区分</b> 校属建筑按七类主要用途着色；周边非校属建筑保持浅暖灰，重要城市地标（爱丁堡城堡、威弗利站、苏格兰国家博物馆、RNCM、MRI 等）以灰色菱形 ◇ 标示区分。</div>
        <div><b>面积与容积率口径</b> 曼大沿用前次终版市区四片区口径（89.0 万㎡ / 101.4 万㎡ / 1.12）；爱大统计中心区+波洛克+国王建筑群核心+生物医学园区校有主体（64.7 万㎡ / 72.5 万㎡ / 1.11，占官方全校 86.4 万㎡ 的 84%）。</div>
        <div><b>斜线与边界</b> 白色斜线标示曼大原北校区转入 Sister 的历史建筑（M80/M81）及爱大生物医学园区 NHS 合作教学医院（E100，不计入校有面积）；所有图框仅作布局对照，不代表法定校界。</div>
      </div>

      <footer class="p-ft">
        <span><b>资料来源</b> 曼大校园总图 10.26 · 曼大互动地图 · 爱大官方校园总图 10.26（Campus maps.pdf）· 爱大互动地图 · Edinburgh Estates Vision</span>
        <span>© OpenStreetMap contributors · ODbL / www.openstreetmap.org/copyright</span>
        <span>2026.12.23 · 校园平面图集</span>
      </footer>
    </section>"""

    page2_html = f"""<section class="a2-page" id="page2">
      {page_header(2, "分图、空间核算与建筑索引")}

      <div class="p2-insets">
        <div class="ins-card ins-uk">
          <div class="ins-hd"><b>曼大分图 1 · 丁斯盖特</b><span>Deansgate · 1 : 8 000</span></div>
          <div class="ins-box-uk">{SVG_R}</div>
          <div class="ins-cap">约翰·赖兰兹图书馆（M83）：市中心特藏阅览与手稿档案空间，位于主馆西北约 2.0 公里。</div>
        </div>

        <div class="ins-card ins-uk">
          <div class="ins-hd"><b>曼大分图 2 · 法洛菲尔德</b><span>Fallowfield · 1 : 8 000</span></div>
          <div class="ins-box-uk">{SVG_A}</div>
          <div class="ins-cap">阿米蒂奇体育中心（M84）：球类运动、健身场馆与南部学生宿舍区，位于主馆东南约 2.8 公里。</div>
        </div>

        <div class="ins-guide">
          <div class="ig-k">SAME-SCALE INSET GUIDE</div>
          <h4>四幅分图空间导览</h4>
          <div class="ig-blk">
            <div class="ig-t m">● 曼大远端片区（宽 896 m）</div>
            <div><span>丁斯盖特 · 特藏图书馆</span><b>2.0 km</b></div>
            <div><span>法洛菲尔德 · 宿舍与体育</span><b>2.8 km</b></div>
          </div>
          <div class="ig-blk">
            <div class="ig-t e">● 爱大远端片区（宽 1,000 m）</div>
            <div><span>国王建筑群 · 理工园区</span><b>2.4 km</b></div>
            <div><span>生物医学园区 · 小法兰西</span><b>4.2 km</b></div>
          </div>
          <p class="ig-note"><b>严格同比例：</b>四幅分图与第 01 页主图均保持 1 : 8 000、正北朝上，可直接跨校直观量度园区尺幅。爱大远郊兽医校区（Easter Bush，距中心约 10 km）与佩弗米尔室外球场（Peffermill，约 2.6 km）同曼大焦德雷尔班克口径，不纳入市区主核算。</p>
        </div>

        <div class="ins-card ins-ed">
          <div class="ins-hd"><b>爱大分图 1 · 国王建筑群</b><span>The King's Buildings · 1 : 8 000</span></div>
          <div class="ins-box-ed">{SVG_K}</div>
          <div class="ins-cap">独立理工教学科研园区（E68–E94）：数理、化学、生物、工程及核芯枢纽，位于乔治广场南约 2.4 公里。</div>
        </div>

        <div class="ins-card ins-ed">
          <div class="ins-hd"><b>爱大分图 2 · 生物医学园区</b><span>Edinburgh BioQuarter · 1 : 8 000</span></div>
          <div class="ins-box-ed">{SVG_Q}</div>
          <div class="ins-cap">临床医学与转化研究园区（E95–E100）：位于乔治广场东南约 4.2 公里；斜线为 NHS 皇家医院与儿童医院。</div>
        </div>
      </div>

      <div class="p2-tables">
        <div class="t-box">
          <div class="t-hd"><b>典型功能建筑占地与建面速览</b><span>单位：㎡（占地为轮廓估算，建面含官方公开及层数折算）</span></div>
          <table class="mini-tbl">
            <thead><tr><th>主要功能</th><th>曼彻斯特大学</th><th class="r">占地</th><th>爱丁堡大学</th><th class="r">占地</th><th class="r">参考建面</th></tr></thead>
            <tbody>
              <tr><td><i style="background:#764F9A"></i>图书及文化</td><td>M36 Main Library</td><td class="r">5,230</td><td>E01 Main Library（主图书馆）</td><td class="r">4,290</td><td class="r">20,000</td></tr>
              <tr><td><i style="background:#BA4472"></i>医疗及医学</td><td>M59 Stopford Building</td><td class="r">13,130</td><td>E95 Chancellor's Building（校监医学楼）</td><td class="r">6,280</td><td class="r">21,350</td></tr>
              <tr><td><i style="background:#2E5E99"></i>教学</td><td>M08 Nancy Rothwell Bldg</td><td class="r">8,370</td><td>E68 James Clerk Maxwell Bldg（JCMB）</td><td class="r">8,270</td><td class="r">38,000</td></tr>
              <tr><td><i style="background:#1D7E76"></i>科研</td><td>M69 National Graphene Inst.</td><td class="r">1,990</td><td>E42 Edinburgh Futures Inst.（EFI）</td><td class="r">5,060</td><td class="r">21,000</td></tr>
              <tr><td><i style="background:#C45A3B"></i>行政</td><td>M29 John Owens Building</td><td class="r">2,260</td><td>E30 Old College（老学院）</td><td class="r">5,430</td><td class="r">18,500</td></tr>
              <tr><td><i style="background:#D8932F"></i>生活及活动</td><td>M62 Whitworth Park</td><td class="r">8,960</td><td>E61 Chancellor's Court（波洛克）</td><td class="r">3,980</td><td class="r">16,900</td></tr>
              <tr><td><i style="background:#5E8F43"></i>体育</td><td>M06 Sugden Sports Centre</td><td class="r">5,150</td><td>E49 Pleasance Sports Complex</td><td class="r">4,830</td><td class="r">10,500</td></tr>
            </tbody>
          </table>
          <div class="t-foot">两校同类旗舰建筑单栋基底尺幅相近；爱大将理工与医学科研大型综合体（JCMB、QMRI、IRR）布局于南翼专业卫星园区。</div>
        </div>

        <div class="t-box">
          <div class="t-hd"><b>两校分片区用地、建筑面积与容积率核算</b><span>基准口径：市区核心校有片区</span></div>
          <table class="mini-tbl">
            <thead><tr><th>学校与片区</th><th class="r">用地(万㎡)</th><th class="r">占地(万㎡)</th><th class="r">建面(万㎡)</th><th class="r">覆盖率</th><th class="r">容积率</th></tr></thead>
            <tbody>
              <tr><td>曼大 · 牛津路与萨克维尔街</td><td class="r">53.3</td><td class="r">19.87</td><td class="r">86.9</td><td class="r">37%</td><td class="r"><b>1.61</b></td></tr>
              <tr><td>曼大 · 法洛菲尔德片区</td><td class="r">28.9</td><td class="r">2.93</td><td class="r">9.0</td><td class="r">10%</td><td class="r">0.31</td></tr>
              <tr><td>曼大 · 维多利亚公园 + 丁斯盖特</td><td class="r">7.0</td><td class="r">1.92</td><td class="r">5.5</td><td class="r">27%</td><td class="r">0.79</td></tr>
              <tr class="tot"><td><b>曼彻斯特大学 · 市区合计</b></td><td class="r"><b>89.0</b></td><td class="r"><b>24.71</b></td><td class="r"><b>101.4</b></td><td class="r"><b>28%</b></td><td class="r"><b>1.12</b></td></tr>
              <tr><td>爱大 · 中心校区、劳里斯顿与荷里路德</td><td class="r">27.7</td><td class="r">10.90</td><td class="r">38.6</td><td class="r">39%</td><td class="r"><b>1.39</b></td></tr>
              <tr><td>爱大 · 波洛克宿舍区（Pollock Halls）</td><td class="r">10.2</td><td class="r">2.18</td><td class="r">7.4</td><td class="r">22%</td><td class="r">0.73</td></tr>
              <tr><td>爱大 · 国王建筑群（核心建成区）</td><td class="r">18.9</td><td class="r">6.32</td><td class="r">19.2</td><td class="r">33%</td><td class="r">1.01</td></tr>
              <tr><td>爱大 · 生物医学园区（校有主体）</td><td class="r">7.9</td><td class="r">2.30</td><td class="r">7.3</td><td class="r">29%</td><td class="r">0.93</td></tr>
              <tr class="tot"><td><b>爱丁堡大学 · 四大片区合计</b></td><td class="r"><b>64.7</b></td><td class="r"><b>21.70</b></td><td class="r"><b>72.5</b></td><td class="r"><b>34%</b></td><td class="r"><b>1.11</b></td></tr>
            </tbody>
          </table>
          <div class="t-foot">爱大基准口径约占官方全校 550 栋总 GIA（86.4 万㎡）的 84%；若国王建筑群按广义历史地产 35 万㎡计，爱大四片区综合覆盖率约 27%、容积率约 0.89。</div>
        </div>
      </div>

      <div class="p2-indices">
        <div class="ix-block">
          <div class="ix-hd"><b>曼彻斯特大学建筑索引</b><span>M01–M82 主图 · M83–M84 对应分图 · 共 84 项（沿用终版）</span></div>
          <div class="ix-grid">{make_index_cols(M_ITEMS, 3)}</div>
        </div>
        <div class="ix-block">
          <div class="ix-hd"><b>爱丁堡大学建筑索引</b><span>E01–E67 主图 · E68–E94 国王建筑群 · E95–E100 生物医学园区 · 共 100 项</span></div>
          <div class="ix-grid">{make_index_cols(E_ITEMS, 3)}</div>
        </div>
      </div>

      <div class="p2-subnote">
        <span>色块与第 01 页图例一致；▤ 标示合作/共享设施及历史旧址（曼大含 Sister 旧址 M80/M81 及 7 处合作/共享机构；爱大含 NHS 合作教学医院 E100）。</span>
        <span>网格按建筑中心定位；跨格建筑可能延伸至相邻网格，部分长建筑名采用简称。</span>
      </div>

      <footer class="p-ft">
        <span><b>资料来源</b> 曼大校园总图 10.26 · 曼大互动地图 · 爱大官方校园总图 10.26 · 爱大互动地图 · Edinburgh Estates Vision</span>
        <span>© OpenStreetMap contributors · ODbL / www.openstreetmap.org/copyright</span>
        <span>2026.12.23 · 校园平面图集</span>
      </footer>
    </section>"""

    body_content = page1_html if page_mode == "p1" else (page2_html if page_mode == "p2" else page1_html + page2_html)

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>曼彻斯特大学与爱丁堡大学 · 校园平面与功能分区图集 (1:8000)</title>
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

/* Header */
.p-hd {{ display: flex; justify-content: space-between; align-items: flex-end; padding-bottom: 3.5mm; border-bottom: 0.55mm solid #1C2A35; }}
.p-kicker {{ font-family: "Avenir Next", sans-serif; font-size: 2.8mm; letter-spacing: 0.45mm; font-weight: 700; color: #0E706A; margin-bottom: 1.4mm; }}
.p-title-row {{ display: flex; align-items: baseline; gap: 4.5mm; }}
.p-title-row h1 {{ font-family: "Songti SC", "STSong", "PingFang SC", serif; font-size: 9.2mm; font-weight: 700; line-height: 1.05; letter-spacing: 0.3mm; }}
.p-vrule {{ width: 0.35mm; height: 6.5mm; background: #B8B1A3; display: inline-block; align-self: center; }}
.p-schools {{ font-size: 4.5mm; font-weight: 600; color: #455B6A; }}
.p-hd-r {{ display: flex; align-items: center; gap: 4.5mm; }}
.p-scale-lbl {{ text-align: right; line-height: 1.15; }}
.p-scale-lbl span {{ display: block; font-size: 2.5mm; color: #6C7D87; }}
.p-scale-lbl b {{ font-family: "Avenir Next", sans-serif; font-size: 5.8mm; font-weight: 700; letter-spacing: 0.2mm; }}
.p-num {{ font-family: "Avenir Next", sans-serif; display: flex; align-items: baseline; gap: 1mm; }}
.p-num b {{ font-size: 7.4mm; font-weight: 700; color: #0E706A; }}
.p-num span {{ font-size: 3.4mm; color: #6C7D87; }}

/* Legend */
.p-legend {{ display: flex; justify-content: space-between; align-items: center; padding: 2.4mm 0 2.0mm; border-bottom: 0.25mm solid #CFC8BA; font-size: 2.9mm; }}
.p-leg-l, .p-leg-r {{ display: flex; align-items: center; gap: 5.5mm; }}
.p-leg-l span, .p-leg-r span {{ display: inline-flex; align-items: center; gap: 1.6mm; color: #455B6A; }}
.p-leg-l b {{ color: #1C2A35; font-weight: 700; }}
.p-legend i {{ width: 3.6mm; height: 3.6mm; border-radius: 0.6mm; display: inline-block; }}
.p-legend i.ht {{ background: repeating-linear-gradient(-45deg, #BA4472, #BA4472 0.8mm, #FAF8F2 0.8mm, #FAF8F2 1.5mm); border: 0.25mm solid #7D284A; }}
.p-legend em.dm {{ width: 2.7mm; height: 2.7mm; background: #FAF8F2; border: 0.45mm solid #62717A; transform: rotate(45deg); display: inline-block; margin: 0 0.5mm; }}

/* Page 1 Main Maps: Strict 270mm x 270mm (2160m at 1:8000) */
.p-maps-2 {{ display: flex; justify-content: space-between; align-items: flex-start; margin-top: 2.5mm; }}
.p-map-col {{ width: 277.2mm; }}
.p-mast {{ display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 1.5mm; padding: 0 3.6mm; }}
.p-mast h2 {{ font-family: "Songti SC", "STSong", "PingFang SC", serif; font-size: 5.8mm; font-weight: 700; display: inline; margin-right: 2.5mm; }}
.p-mast em {{ font-family: "Baskerville", "Georgia", serif; font-size: 3.5mm; color: #6C7D87; }}
.tag-m {{ font-size: 3.0mm; font-weight: 700; color: #6B4E91; }}
.tag-e {{ font-size: 3.0mm; font-weight: 700; color: #A62639; }}
.p-frame-wrap {{ display: flex; flex-direction: column; align-items: center; }}
.ticks-x {{ width: 270mm; display: grid; grid-template-columns: repeat(6, 1fr); text-align: center; font-family: "Avenir Next", sans-serif; font-size: 2.5mm; font-weight: 600; color: #6C7D87; line-height: 3.4mm; }}
.frame-mid {{ display: flex; align-items: stretch; }}
.ticks-y {{ width: 3.6mm; height: 270mm; display: grid; grid-template-rows: repeat(6, 1fr); align-items: center; text-align: center; font-family: "Avenir Next", sans-serif; font-size: 2.5mm; font-weight: 600; color: #6C7D87; }}
.map-box-main {{ width: 270mm; height: 270mm; border: 0.35mm solid #9BA9AD; background: #EAE6DC; overflow: hidden; }}
.map-box-main svg {{ width: 100%; height: 100%; display: block; font-family: "PingFang SC", "Avenir Next", sans-serif; }}

/* Page 1 Bottom Comparative Summary */
.p1-summary {{ display: grid; grid-template-columns: 1fr 196mm 1fr; gap: 6mm; margin-top: 3.2mm; padding: 3.2mm 0 2.8mm; border-top: 0.3mm solid #C5BEB0; border-bottom: 0.25mm solid #D3CCC0; }}
.sum-side h3 {{ font-size: 3.9mm; font-weight: 700; display: flex; align-items: center; gap: 2mm; margin-bottom: 1.6mm; }}
.sum-side i.bar-m {{ width: 1.2mm; height: 4.2mm; background: #6B4E91; display: inline-block; }}
.sum-side i.bar-e {{ width: 1.2mm; height: 4.2mm; background: #A62639; display: inline-block; }}
.sum-side p {{ font-size: 2.85mm; color: #455B6A; line-height: 1.5; }}
.sum-badges {{ display: flex; gap: 2.5mm; margin-top: 2.2mm; }}
.sum-badges span {{ background: #ECE8DE; border: 0.2mm solid #C9C1B3; border-radius: 0.8mm; padding: 0.6mm 2.2mm; font-size: 2.55mm; font-weight: 600; color: #2F4350; }}

.sum-center {{ background: #FCFBF7; border: 0.28mm solid #CCC4B6; border-radius: 1.5mm; padding: 2.4mm 4.5mm; }}
.sc-hd {{ display: flex; justify-content: space-between; align-items: center; font-size: 2.75mm; margin-bottom: 2.2mm; }}
.sc-hd b {{ font-size: 3.1mm; color: #1C2A35; }}
.sc-hd .m-dot, .sc-hd .e-dot {{ display: inline-flex; align-items: center; gap: 1.4mm; font-weight: 600; color: #4B5D69; }}
.sc-hd .m-dot i {{ width: 2.4mm; height: 2.4mm; background: #6B4E91; display: inline-block; border-radius: 0.4mm; }}
.sc-hd .e-dot i {{ width: 2.4mm; height: 2.4mm; background: #A62639; display: inline-block; border-radius: 0.4mm; }}
.sc-row {{ display: grid; grid-template-columns: 23mm 1fr 22mm 1fr 23mm; align-items: center; gap: 2.2mm; margin: 1.15mm 0; font-size: 2.85mm; font-variant-numeric: tabular-nums; }}
.sc-row b.vm {{ text-align: right; color: #6B4E91; font-family: "Avenir Next", "PingFang SC", sans-serif; }}
.sc-row b.ve {{ text-align: left; color: #A62639; font-family: "Avenir Next", "PingFang SC", sans-serif; }}
.sc-lbl {{ text-align: center; font-size: 2.65mm; color: #516470; font-weight: 600; }}
.sc-bar-l, .sc-bar-r {{ height: 2.3mm; background: #EAE5DA; border-radius: 1mm; overflow: hidden; display: flex; }}
.sc-bar-l {{ justify-content: flex-end; }}
.sc-bar-l span {{ background: #7D5BA6; height: 100%; border-radius: 1mm; }}
.sc-bar-r span {{ background: #B4374A; height: 100%; border-radius: 1mm; }}

.p1-notes {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 5mm; padding: 2.2mm 0 1.5mm; font-size: 2.55mm; color: #546875; line-height: 1.48; }}
.p1-notes b {{ color: #1C2A35; }}

/* Footer */
.p-ft {{ display: flex; justify-content: space-between; align-items: center; padding-top: 1.8mm; border-top: 0.25mm solid #C5BEB0; font-size: 2.45mm; color: #6C7D87; }}
.p-ft b {{ color: #1C2A35; margin-right: 1.5mm; }}

/* Page 2: 4 Insets at strict 1:8000 (112x96mm and 125x100mm) */
.p2-insets {{ display: grid; grid-template-columns: 112mm 112mm 1fr 125mm 125mm; gap: 4.5mm; margin-top: 2.8mm; align-items: start; }}
.ins-card {{ display: flex; flex-direction: column; }}
.ins-hd {{ display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 1.3mm; }}
.ins-hd b {{ font-size: 3.35mm; color: #1C2A35; }}
.ins-hd span {{ font-family: "Avenir Next", sans-serif; font-size: 2.55mm; color: #6C7D87; }}
.ins-box-uk {{ width: 112mm; height: 96mm; border: 0.3mm solid #9BA9AD; background: #EAE6DC; overflow: hidden; }}
.ins-box-ed {{ width: 125mm; height: 100mm; border: 0.3mm solid #9BA9AD; background: #EAE6DC; overflow: hidden; }}
.ins-box-uk svg, .ins-box-ed svg {{ width: 100%; height: 100%; display: block; font-family: "PingFang SC", "Avenir Next", sans-serif; }}
.ins-cap {{ font-size: 2.45mm; color: #516470; margin-top: 1.3mm; line-height: 1.38; }}

.ins-guide {{ background: #FCFBF7; border: 0.28mm solid #CCC4B6; border-radius: 1.5mm; padding: 3.2mm 3.8mm; height: 105mm; display: flex; flex-direction: column; justify-content: space-between; }}
.ig-k {{ font-family: "Avenir Next", sans-serif; font-size: 2.3mm; letter-spacing: 0.3mm; font-weight: 700; color: #0E706A; }}
.ins-guide h4 {{ font-family: "Songti SC", "STSong", serif; font-size: 4.1mm; margin: 0.6mm 0 1.5mm; }}
.ig-blk {{ border-top: 0.2mm solid #DDD6C8; padding-top: 1.6mm; margin-bottom: 1.5mm; font-size: 2.65mm; }}
.ig-blk > div {{ display: flex; justify-content: space-between; margin: 0.7mm 0; color: #455B6A; }}
.ig-blk .ig-t {{ font-weight: 700; margin-bottom: 1mm; }}
.ig-blk .ig-t.m {{ color: #6B4E91; }}
.ig-blk .ig-t.e {{ color: #A62639; }}
.ig-note {{ font-size: 2.35mm; color: #5E707D; line-height: 1.45; border-top: 0.2mm solid #DDD6C8; padding-top: 1.8mm; }}

/* Page 2 Middle Tables */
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

/* Page 2 Building Indices */
.p2-indices {{ display: grid; grid-template-columns: 1fr 1fr; gap: 7mm; margin-top: 3mm; padding-top: 2.6mm; border-top: 0.3mm solid #C5BEB0; flex: 1; }}
.ix-hd {{ display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 1.5mm; }}
.ix-hd b {{ font-size: 3.8mm; }}
.ix-hd span {{ font-size: 2.45mm; color: #6C7D87; }}
.ix-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 3.5mm; }}
.ix-col {{ border-top: 0.4mm solid #0E706A; padding-top: 1mm; }}
.ix-row {{ display: flex; align-items: center; gap: 1.2mm; font-size: 2.35mm; line-height: 3.65mm; color: #243642; }}
.ix-row.sep {{ border-top: 0.16mm solid #DCD5C7; margin-top: 0.4mm; padding-top: 0.4mm; }}
.ix-sw {{ width: 2.1mm; height: 2.1mm; border-radius: 0.35mm; flex: none; }}
.ix-id {{ font-family: "Avenir Next", sans-serif; font-weight: 700; color: #6C7D87; width: 6.4mm; flex: none; font-size: 2.15mm; }}
.ix-nm {{ flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.ix-cl {{ font-family: "Avenir Next", "PingFang SC", sans-serif; font-weight: 700; color: #0E706A; flex: none; font-size: 2.15mm; }}

.p2-subnote {{ display: flex; justify-content: space-between; font-size: 2.35mm; color: #647682; margin-top: 1.2mm; }}
</style>
</head>
<body>
{body_content}
</body>
</html>"""

for suffix, pmode in [("both", "both"), ("p1", "p1"), ("p2", "p2")]:
    p_path = os.path.join("/Users/zhangqiyue/Desktop/room/edinburgh_work", f"a2_plate_{suffix}.html")
    with open(p_path, "w", encoding="utf-8") as f:
        f.write(build_a2_plate(pmode))
print("2. Saved A2 print plate HTMLs (ready for PDF & PNG export via Chrome)")

# ==============================================================================
# DELIVERABLE 3: PURE-PYTHON MULTI-SHEET FORMATTED EXCEL WORKBOOK (.xlsx)
# ==============================================================================
def write_xlsx(path, sheets):
    """Write a valid, styled OOXML Excel (.xlsx) workbook using pure Python stdlib zipfile."""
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

    # Shared strings table
    ss = []
    ss_map = {}
    def get_ss(text):
        t = str(text)
        if t not in ss_map:
            ss_map[t] = len(ss)
            ss.append(t)
        return ss_map[t]

    sheet_xmls = []
    for sh_name, rows, col_widths in sheets:
        cols_xml = "".join(
            f'<col min="{i+1}" max="{i+1}" width="{w}" customWidth="1"/>'
            for i, w in enumerate(col_widths)
        )
        rows_xml = []
        for r_idx, row in enumerate(rows):
            r_num = r_idx + 1
            ht = ' ht="24" customHeight="1"' if r_idx == 0 else (' ht="20" customHeight="1"' if r_idx == 1 else "")
            cells_xml = []
            for c_idx, val in enumerate(row):
                ref = f"{col_letter(c_idx)}{r_num}"
                is_header = (r_idx == 0)
                if val is None or val == "":
                    style = 1 if is_header else 0
                    cells_xml.append(f'<c r="{ref}" s="{style}"/>')
                elif isinstance(val, (int, float)) and not isinstance(val, bool) and not is_header:
                    style = 3 if isinstance(val, float) else 2
                    cells_xml.append(f'<c r="{ref}" s="{style}"><v>{val}</v></c>')
                else:
                    style = 1 if is_header else 4
                    si = get_ss(val)
                    cells_xml.append(f'<c r="{ref}" t="s" s="{style}"><v>{si}</v></c>')
            rows_xml.append(f'<row r="{r_num}"{ht}>{"".join(cells_xml)}</row>')

        last_col = col_letter(len(col_widths) - 1)
        last_row = len(rows)
        s_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>'
            '<sheetFormatPr defaultRowHeight="18"/>'
            f'<cols>{cols_xml}</cols>'
            f'<sheetData>{"".join(rows_xml)}</sheetData>'
            f'<autoFilter ref="A1:{last_col}{last_row}"/>'
            '</worksheet>'
        )
        sheet_xmls.append((sh_name, s_xml))

    # Styles: 0=default, 1=header(navy fill white bold), 2=int(#,##0), 3=float(0.00), 4=text wrap
    styles_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <numFmts count="2">
    <numFmt numFmtId="164" formatCode="#,##0"/>
    <numFmt numFmtId="165" formatCode="0.00"/>
  </numFmts>
  <fonts count="2">
    <font><sz val="10"/><name val="PingFang SC"/></font>
    <font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="PingFang SC"/></font>
  </fonts>
  <fills count="3">
    <fill><patternFill patternType="none"/></fill>
    <fill><patternFill patternType="gray125"/></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FF1C2A35"/></patternFill></fill>
  </fills>
  <borders count="2">
    <border><left/><right/><top/><bottom/><diagonal/></border>
    <border><left style="thin"><color rgb="FFD3CCC0"/></left><right style="thin"><color rgb="FFD3CCC0"/></right><top style="thin"><color rgb="FFD3CCC0"/></top><bottom style="thin"><color rgb="FFD3CCC0"/></bottom></border>
  </borders>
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

    wb_sheets = "".join(
        f'<sheet name="{xesc(nm)}" sheetId="{i+1}" r:id="rId{i+1}"/>'
        for i, (nm, _) in enumerate(sheet_xmls)
    )
    wb_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets>{wb_sheets}</sheets></workbook>'
    )
    rels_items = "".join(
        f'<Relationship Id="rId{i+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i+1}.xml"/>'
        for i in range(len(sheet_xmls))
    )
    wb_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'{rels_items}'
        f'<Relationship Id="rId{len(sheet_xmls)+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        f'<Relationship Id="rId{len(sheet_xmls)+2}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/sharedStrings" Target="sharedStrings.xml"/>'
        '</Relationships>'
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        '</Relationships>'
    )
    ct_sheets = "".join(
        f'<Override PartName="/xl/worksheets/sheet{i+1}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        for i in range(len(sheet_xmls))
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        '<Override PartName="/xl/sharedStrings.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/>'
        f'{ct_sheets}</Types>'
    )

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("xl/workbook.xml", wb_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels)
        zf.writestr("xl/styles.xml", styles_xml)
        zf.writestr("xl/sharedStrings.xml", shared_xml)
        for i, (_, s_xml) in enumerate(sheet_xmls):
            zf.writestr(f"xl/worksheets/sheet{i+1}.xml", s_xml)

# Prepare Excel sheets
sh1_rows = [
    ["维度 / 片区", "校园用地 (万㎡)", "建筑占地 (万㎡)", "总建筑面积 (万㎡)", "建筑覆盖率", "估算容积率", "等效层数", "口径与说明"],
    ["曼彻斯特大学 · 牛津路与萨克维尔街主片区", 53.26, 19.87, 86.88, "37.3%", 1.61, "4.4 层", "沿用前次终版实测口径（已扣原北校区转作 Sister 创新区约 8 万㎡）"],
    ["曼彻斯特大学 · 法洛菲尔德片区", 28.92, 2.93, 9.05, "10.1%", 0.31, "3.1 层", "阿米蒂奇体育中心、户外球场及南部学生公寓区"],
    ["曼彻斯特大学 · 维多利亚公园宿舍区", 6.86, 1.80, 5.05, "26.3%", 0.74, "2.8 层", "Hulme / Dalton-Ellis / St Anselm / Canterbury Court 等宿舍"],
    ["曼彻斯特大学 · 丁斯盖特（约翰·赖兰兹）", 0.11, 0.11, 0.46, "100.0%", 4.00, "4.0 层", "市中心独立特藏图书馆"],
    ["【曼彻斯特大学 · 市区合计（终版基准）】", 89.04, 24.71, 101.44, "27.8%", 1.12, "4.1 层", "扣地下约 1.30 万㎡；不含焦德雷尔班克等郊区地产（全校约 270 公顷）"],
    ["爱丁堡大学 · 中心校区、劳里斯顿与荷里路德", 27.72, 10.90, 38.60, "39.3%", 1.39, "3.5 层", "George Sq / Old & New College / ECA / EFI / High School Yards / Pleasance / Moray House"],
    ["爱丁堡大学 · 波洛克宿舍区（Pollock Halls）", 10.16, 2.18, 7.40, "21.5%", 0.73, "3.4 层", "荷里路德公园路 18 号逾 2,000 床位集中宿舍区（OSM 实测用地 10.16 万㎡）"],
    ["爱丁堡大学 · 国王建筑群（核心建成区）", 18.94, 6.32, 19.20, "33.4%", 1.01, "3.0 层", "OSM 核心校园实测 18.94 万㎡（含周边发展/试验田历史地产约 35 万㎡）"],
    ["爱丁堡大学 · 生物医学园区（校有主体）", 7.89, 2.30, 7.30, "29.2%", 0.93, "3.2 层", "Little France + IRR + Usher 校有主体（不含 NHS 皇家医院与儿童医院）"],
    ["【爱丁堡大学 · 四大片区合计（基准口径）】", 64.71, 21.70, 72.50, "33.5%", 1.11, "3.3 层", "扣地下约 0.9 万㎡；占官方全校 550 栋总 GIA（86.4 万㎡）约 83.9%"],
    ["", "", "", "", "", "", "", ""],
    ["功能分区对照（清单校有建筑实测基底）", "曼大项数", "曼大占地 (㎡)", "曼大占比", "爱大项数", "爱大占地 (㎡)", "爱大占比", "爱大清单估算建面 (㎡)"],
]
for c in CAT_ORDER:
    mc, mfp, _ = M_CAT[c]
    ec, efp, egfa = E_CAT[c]
    sh1_rows.append([
        CAT_META[c][2], mc, mfp, f"{mfp/M_FP_LIST*100:.1f}%", ec, efp, f"{efp/E_FP_LIST*100:.1f}%", egfa
    ])
sh1_rows.append(["清单校有主体合计", len(M_ITEMS), M_FP_LIST, "100.0%", 99, E_FP_LIST, "100.0%", E_GFA_LIST])

sh2_rows = [["编号", "校图号", "片区", "功能大类", "细分用途", "建筑名称", "具体用途", "实际占地面积/估算 (㎡)", "占地测算口径", "参考建筑面积 (㎡)", "建面说明", "层数", "估算屋高 (m)", "网格", "备注"]]
for r in M_ITEMS:
    sh2_rows.append([
        r["id"], r.get("num", ""), r["area"], CAT_META[r["cat"]][2], r.get("sub", ""),
        r["name"], r["uses"], r.get("val"), r.get("fbasis", ""), r.get("gfa"), r.get("gfabasis", ""),
        r.get("floors"), r.get("high"), r.get("cell", ""), r.get("notes", "")
    ])

sh3_rows = [["编号", "官方图号(2026.10)", "片区", "功能大类", "细分用途", "英文名称", "中文译名", "具体用途", "实际占地面积/估算 (㎡)", "占地测算口径", "参考建筑面积 (㎡)", "建面说明", "层数", "估算屋高 (m)", "网格", "OSM 轮廓记录", "备注"]]
for r in E_ITEMS:
    sh3_rows.append([
        r["id"], r.get("num", ""), r["area"], CAT_META[r["cat"]][2], r.get("sub", ""),
        r["name"], r["name_cn"], r["uses"], r.get("val"), r.get("fbasis", ""), r.get("gfa"), r.get("gfabasis", ""),
        r.get("floors"), r.get("high"), r.get("cell", ""), r.get("shape", ""), r.get("notes", "")
    ])

sh4_rows = [
    ["对比维度", "曼彻斯特大学（University of Manchester）", "爱丁堡大学（University of Edinburgh）", "核心差异洞察"],
    ["总体空间骨架", "单轴线性城市廊道型：以牛津路（Oxford Road）为主轴南北延展约 2 公里，串联萨克维尔街、主教学科研区至维多利亚公园与法洛菲尔德。", "老城历史组团 + 多核郊区卫星园：主校区嵌入世界遗产老城与乔治亚广场，同时在南郊与东南郊设立国王建筑群和生物医学园区两大专业卫星园。", "曼大强连续性、单走廊聚合；爱大受城堡岩与亚瑟王座地形制约，呈多中心网状分置。"],
    ["土地利用与开发强度", "市区主片区用地 89.0 万㎡，建筑占地约 24.7 万㎡，总建面约 101.4 万㎡，覆盖率 28%，容积率 1.12（等效 4.1 层）。", "市区四大片区用地 64.7 万㎡，建筑占地约 21.7 万㎡，总建面约 72.5 万㎡，覆盖率 34%，容积率 1.11（等效 3.3 层）；中心片区覆盖率高达 39%。", "两校综合容积率几乎相等（~1.11–1.12），但爱大中心区历史街廓覆盖率更高、楼层偏低，曼大主廊道体量更集中。"],
    ["教学与理工科研分区", "工科（Nancy Rothwell）、石墨烯（NGI/Masdar）、数理化（Turing/Schuster/Chemistry）与人文社科均紧密集聚于牛津路核心走廊内，跨学科步行可达。", "文理显著空间分置：中心校区聚焦人文、社科、法神、艺术、教育与信息/数据科学（Informatics/Bayes/EFI），基础数理化生与传统工科整体迁驻 2.4 公里外的国王建筑群。", "曼大“全学科廊道混融”；爱大“文理空间解耦”，依赖高频校际穿梭巴士衔接中心区与国王建筑群。"],
    ["医学与临床教学布局", "Stopford 医学楼及生物医学科研楼群紧邻牛津路南段与曼彻斯特皇家医院（MRI），与主校园无缝衔接。", "实行“历史基础医学 + 现代临床转化”双核布局：老医学院与休·罗布森楼留守中心区，核心医学院（校监楼）、QMRI、IRR、Usher 则与 NHS 皇家医院共建 4.2 公里外的生物医学园区。", "曼大医学内嵌主轴；爱大医学随新医院整体外迁，形成苏格兰规模最大的生命科学转化集群。"],
    ["行政与礼仪象征中心", "老四方院（John Owens Building 与 Whitworth Hall）作为 19 世纪红砖哥特历史核心坐镇牛津路中段，行政办公分散于周边独栋楼宇。", "老学院（Old College，1789 年罗伯特·亚当四方院）位于南桥路老城制高点，与麦克尤恩毕业礼堂、新学院共同构成城市级历史地标；职能行政集中于 Charles Stewart House 与 Argyle House。", "两校均保留维多利亚/启蒙时期四方院作精神图腾，但爱大老城石砌建筑与城市公共遗产结合更深。"],
    ["生活住宿与学生活动", "住宿呈梯度外拓：City（Weston/Whitworth Park）→ 维多利亚公园（1.5 km）→ 法洛菲尔德大型学生村（2.8 km）；学生会与 Academy 位于牛津路核心。", "中心区坐拥世界最古老专用学生会（Teviot Row House）及 Potterrow/Pleasance 三大活动节点；主力本科宿舍高度集中于主图东缘、紧邻荷里路德公园的波洛克宿舍区（逾 2,000 床位，步行 15 分钟可达乔治广场）。", "爱大波洛克宿舍区与主教学区距离较曼大法洛菲尔德更近，且背靠自然火山公园（亚瑟王座）。"],
    ["体育与公共文化设施", "室内外分置：牛津路核心设 Sugden 体育中心与城市共享游泳馆（Aquatics Centre），室外球场集中于法洛菲尔德阿米蒂奇中心；拥有曼彻斯特博物馆、惠特沃思美术馆与约翰·赖兰兹特藏馆三大市民文化地标。", "室内体育紧贴老城东翼（Pleasance 体育综合体 + 圣伦纳德游泳馆，合计基底约 8,700 ㎡），室外球场外置佩弗米尔（Peffermill）；文化设施与爱丁堡国际艺穗节深度共生（McEwan Hall、Pleasance、Bedlam、圣塞西莉亚乐器博物馆、塔尔博特·赖斯美术馆）。", "两校均具备极强的“大学—城市文化共享”属性，体育设施均采取“中心室内健身 + 外围大型球场”双层配置。"],
]

xlsx_out = os.path.join(OUT_DIR, "曼大与爱大主要建筑与空间指标对照.xlsx")
write_xlsx(xlsx_out, [
    ("核心指标与片区汇总", sh1_rows, [38, 16, 16, 18, 14, 14, 14, 52]),
    ("曼彻斯特大学建筑清单", sh2_rows, [8, 9, 14, 12, 10, 36, 44, 16, 14, 16, 22, 8, 12, 10, 34]),
    ("爱丁堡大学建筑清单", sh3_rows, [8, 14, 18, 12, 10, 36, 26, 46, 16, 14, 16, 26, 8, 12, 12, 24, 38]),
    ("空间布局与功能分区对比", sh4_rows, [20, 48, 48, 44]),
])
print(f"3. Saved formatted Excel workbook: {xlsx_out} ({os.path.getsize(xlsx_out):,} bytes)")

# ==============================================================================
# DELIVERABLE 4: COMPREHENSIVE MARKDOWN REPORT
# ==============================================================================
md_lines = [
    "# 曼彻斯特大学与英国爱丁堡大学主要建筑清单、占地测算与校园空间布局对比报告",
    "",
    "2026 年 12 月 23 日　｜　依据曼彻斯特大学前次终版项目实测（2026.10 校图）、爱丁堡大学 2026 年 10 月官方校园总图（`Campus maps.pdf`）及 OpenStreetMap WGS84 建筑轮廓实测整理",
    "",
    "---",
    "",
    "## 一、两校宏观空间指标与功能分区对比总览",
    "",
    "### 1.1 市区主要片区核心指标对照（同口径）",
    "",
    "| 指标 | 曼彻斯特大学（市区四大片区 · 沿用终版实测） | 爱丁堡大学（市区四大片区校有主体 · 基准口径） | 对比关系（爱大 / 曼大） |",
    "|---|---:|---:|---:|",
    "| **校园用地** | **约 89.0 万㎡**（89.04 万㎡） | **约 64.7 万㎡**（64.71 万㎡） | **0.73×** |",
    "| **建筑占地（基底投影）** | **约 24.7 万㎡**（24.71 万㎡；清单 84 项 22.52 万㎡） | **约 21.7 万㎡**（21.70 万㎡；清单 99 项校有 20.62 万㎡） | **0.88×** |",
    "| **总建筑面积（GFA/GIA）** | **约 101.4 万㎡**（101.44 万㎡） | **约 72.5 万㎡**（72.50 万㎡；占官方全校 86.4 万㎡ 约 84%） | **0.71×** |",
    "| **建筑覆盖率** | **约 28%**（27.8%） | **约 34%**（33.5%；中心老城片区高达 39.3%） | **+5.7 个百分点** |",
    "| **估算容积率（FAR）** | **约 1.12**（扣地下 1.3 万㎡） | **约 1.11**（扣地下 0.9 万㎡） | **0.99×（几乎持平）** |",
    "| **等效地上层数** | **约 4.1 层** | **约 3.3 层** | **-0.8 层** |",
    "",
    "> **口径说明**：两校均未向公众开放逐栋建筑精确单体占地台账（仅公布宏观地产总额：曼大全校 229 栋、GIA 逾 88.7 万㎡、总地产 270 公顷；爱大全校约 550 栋、GIA 约 86.4 万㎡）。因此下表逐栋单体占地均采用 **WGS84 椭球局部投影鞋带公式** 对 OpenStreetMap / 校方互动地图建筑外轮廓（扣内院）测算并取整至 10 ㎡，属 **约/估算值**；参考建筑面积优先引用校方/建筑师公开建面，其余按建筑层数与 0.85 折减系数保守估算并明确标注口径。",
    "",
    "### 1.2 七大功能分区占地结构对照（清单校有主体）",
    "",
    "| 功能分区 | 曼大项数 | 曼大占地估算 (㎡) | 曼大占比 | 爱大项数 | 爱大占地估算 (㎡) | 爱大占比 | 爱大参考总建面 (㎡) |",
    "|---|---:|---:|---:|---:|---:|---:|---:|",
]
for c in CAT_ORDER:
    mc, mfp, _ = M_CAT[c]
    ec, efp, egfa = E_CAT[c]
    md_lines.append(f"| **{CAT_META[c][2]}** | {mc} | {mfp:,} | {mfp/M_FP_LIST*100:.1f}% | {ec} | {efp:,} | {efp/E_FP_LIST*100:.1f}% | {egfa:,} |")
md_lines.append(f"| **校有主体合计** | **{len(M_ITEMS)}** | **{M_FP_LIST:,}** | **100.0%** | **99** | **{E_FP_LIST:,}** | **100.0%** | **{E_GFA_LIST:,}** |")

md_lines += [
    "",
    "*(注：爱大清单另列 1 项 NHS Lothian 合作教学医院综合体 `E100` 爱丁堡皇家医院与儿童医院，占地估算 50,190 ㎡，图中以白色斜线区分，同曼大 MRI 医院口径不计入校有主体合计。)*",
    "",
    "---",
    "",
    "## 二、曼彻斯特大学主要建筑清单（共 84 项，沿用终版项目测量）",
    "",
    "| 编号 | 校图号 | 片区 | 功能分区 | 建筑名称 | 具体用途 | 占地面积估算 (㎡) | 参考建面 / 口径说明 |",
    "|---|---|---|---|---|---|---:|---|",
]
for r in M_ITEMS:
    gfa_s = f"{r['gfa']:,} ㎡（{r['gfabasis']}）" if r.get("gfa") else f"未公开（约 {r.get('floors') or '—'} 层）"
    fp_s = f"约 {r['val']:,}（{r.get('fbasis','估算')}）" if r.get("val") else "—"
    md_lines.append(f"| {r['id']} | {r.get('num','—')} | {r['area']} | {CAT_META[r['cat']][2]} | {r['name']} | {r['uses']} | {fp_s} | {gfa_s} |")

md_lines += [
    "",
    "---",
    "",
    "## 三、爱丁堡大学主要建筑清单（共 100 项，依据 2026.10 官方校园总图及 OSM 实测）",
    "",
    "| 编号 | 官方图号 | 片区 | 功能分区 | 建筑名称（中英文） | 具体用途 | 占地面积估算 (㎡) | 参考建筑面积与口径 |",
    "|---|---|---|---|---|---|---:|---|",
]
for r in E_ITEMS:
    gfa_s = f"约 {r['gfa']:,} ㎡（{r['gfabasis']}）"
    fp_s = f"约 {r['val']:,}（开放图估算）"
    nm = f"{r['name']}（{r['name_cn']}）"
    if r.get("partner"):
        nm += " `[合作医院]`"
    md_lines.append(f"| {r['id']} | {r.get('num','—')} | {r['area']} | {CAT_META[r['cat']][2]} | {nm} | {r['uses']} | {fp_s} | {gfa_s} |")

md_lines += [
    "",
    "---",
    "",
    "## 四、两校校园空间布局与功能分区对比分析",
    "",
    "1. **空间骨架：单轴城市走廊 vs. 老城多组团 + 郊区专业卫星园**",
    "   - **曼彻斯特大学**依托牛津路（Oxford Road）形成极具识别度的 **2 公里南北向单轴开放式城市校园走廊**。从北端的萨克维尔街（原 UMIST / 现 Sister 创新区）向南经工程区（Nancy Rothwell）、商学院、老四方院、主图书馆、学生会直至 Stopford 医学院与惠特沃思公园，核心教学科研设施几乎全部串联于同一条城市干道两侧，步行连续性强。",
    "   - **爱丁堡大学**受制于爱丁堡世界遗产老城、城堡火山岩、草地公园（The Meadows）与荷里路德公园（亚瑟王座）的刚性历史与自然地形边界，无法在市中心沿单轴连续扩张，从而演化出 **“中心历史多组团 + 南翼两大独立卫星园”** 的多核格局：中心主图内就囊括了乔治广场、老/新学院、劳里斯顿（艺术学院与未来研究院）、荷里路德（教育与体育）及波洛克宿舍区五大组团；而基础理工与现代临床医学分别外迁至 2.4 公里外的 **国王建筑群** 与 4.2 公里外的 **生物医学园区**。",
    "2. **开发强度：综合容积率惊人趋同（1.12 vs 1.11），但基底肌理截然不同**",
    "   - 市区核心片区汇总后，曼大综合容积率约 **1.12**，爱大约 **1.11**，同属典型的英式城市研究型大学中低层开发强度；但拆解可见，爱大中心片区建筑覆盖率高达 **39.3%**（略超曼大牛津路主片区的 **37.3%**），主要源自 18–19 世纪密集的乔治亚联排与围合式石砌四方院（等效 3.3 层），仅以乔治广场 40 号（14 层）与阿普尔顿塔楼（9 层）构成战后现代主义点状竖向地标；曼大主廊道则以体量更大的现代教学实验板楼为主（等效 4.1 层）。",
    "3. **教学与科研分区：全学科廊道混融 vs. 文理/医教空间解耦**",
    "   - 曼大将工科、材料石墨烯、物理数学、化学、人文社科与生物医学高度混融在牛津路主轴上，有利于跨院系日常交流与设施共享。",
    "   - 爱大在空间上实现了清晰的 **学科功能分置**：中心区保留人文、社科、商科、法学、神学、艺术、教育与信息/数据科学（Informatics Forum、Bayes Centre、Edinburgh Futures Institute 构成市中心极强的数字与跨学科走廊），而需要大型实验大厅、洁净室、造波水池与危化品通风的传统数理化生工学科（JCMB、Joseph Black、Sanderson、FloWave、Engineering Forum）全部集聚于国王建筑群；医学则以老医学院留守人文考古与基础教学，临床与转化研究整体进驻生物医学园区。",
    "4. **行政与文化地标：双校均以 19 世纪四方院为精神图腾，并与城市深度共享**",
    "   - 曼大以 **老四方院（John Owens / Whitworth Hall）** 为行政与礼仪中心，联动曼彻斯特博物馆、惠特沃思美术馆与丁斯盖特约翰·赖兰兹图书馆服务市民。",
    "   - 爱大以罗伯特·亚当设计的 **老学院（Old College）** 与 **麦克尤恩礼堂（McEwan Hall）** 为核心象征，且校园空间与爱丁堡老城公共生活高度交织（如 Pleasance、Teviot、McEwan Hall、Bedlam Theatre 同时也是爱丁堡国际艺穗节的核心演出主场）。",
    "5. **生活与体育配置：梯度外拓学生村 vs. 公园山麓紧凑集中社区**",
    "   - 曼大学生住宿由主轴（Weston / Whitworth Park）经维多利亚公园向南梯度外拓至 2.8 公里外的法洛菲尔德大型学生村（与阿米蒂奇体育中心结合）；中心区依靠 Sugden 与城市共享游泳馆满足室内运动需求。",
    "   - 爱大将主力本科住宿高度集中于紧邻亚瑟王座山麓的 **波洛克宿舍区**（Pollock Halls，逾 2,000 床位，步行 15 分钟即达乔治广场），同时在老城东缘集中建设 **普莱森斯体育综合体** 与 **圣伦纳德游泳/体育楼**（合计占地约 8,700 ㎡），室外大型草坪球场外置 2.6 公里外的佩弗米尔（Peffermill Playing Fields）。",
]

md_out = os.path.join(OUT_DIR, "曼大与爱大校园建筑清单与空间布局对比报告.md")
with open(md_out, "w", encoding="utf-8") as f:
    f.write("\n".join(md_lines) + "\n")
print(f"4. Saved Markdown report: {md_out} ({os.path.getsize(md_out):,} bytes)")
