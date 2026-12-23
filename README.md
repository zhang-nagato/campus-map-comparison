# Campus Map Comparison（高校校园平面地图同比例尺对比）

本项目收录四组同比例尺高校校园平面地图对比研究的完整成果，包括交互式 HTML 地图、高分辨率主图与分图索引、PDF 图册、校园占地面积/建筑面积/容积率估算报告与 Excel 明细表，以及制图与数据分析源码。

## 🌐 在线预览（GitHub Pages）

- **项目导航首页**：https://zhang-nagato.github.io/campus-map-comparison/
- **项目一 · 宁波大学 vs 曼彻斯特大学（终版互动地图）**：https://zhang-nagato.github.io/campus-map-comparison/ningbo-vs-manchester/
- **项目二 · 曼彻斯特大学 vs 哥伦比亚大学（精修版互动地图）**：https://zhang-nagato.github.io/campus-map-comparison/manchester-vs-columbia/
- **项目三 · 宁波大学 vs 南京审计大学（终版互动地图）**：https://zhang-nagato.github.io/campus-map-comparison/ningbo-vs-nau/
- **项目四 · 曼彻斯特大学 vs 爱丁堡大学（终版互动地图）**：https://zhang-nagato.github.io/campus-map-comparison/manchester-vs-edinburgh/

---

## 📂 仓库结构

### 1. [`ningbo-vs-manchester/`](./ningbo-vs-manchester/) — 宁波大学与曼彻斯特大学校园平面地图对比（终版）

- **终版主成果**：`两校校园平面地图对比_终版.html`（及 `index.html`）、`两校校园平面地图对比_终版.pdf`、`两校校园平面对比_主图.png`、`两校校园平面对比_分图与索引.png`
- **分析报告与明细表（`docs/`）**：`两校占地面积估算.md`、`终版地图重算_两校校园面积与容积率.xlsx`、`两校总建筑面积与容积率估算.xlsx`、`两校主要建筑对比.xlsx`、`两校建筑检索与对照.html`、`campus-footprints.html`、初版 PDF/HTML/PNG
- **代码与结构化数据（`code/`）**：`campus21/`、`recalc-final/`、`area-estimation/`

### 2. [`manchester-vs-columbia/`](./manchester-vs-columbia/) — 曼彻斯特大学与哥伦比亚大学校园平面地图对比

- **精修版主成果**：`曼大与哥大校园平面地图对比_精修版.html`（及 `index.html`）、`曼大与哥大校园平面地图对比_精修版.pdf`、`曼大与哥大校园平面对比_主图.png`、`曼大与哥大校园平面对比_分图与索引.png`、`曼大与哥大校园面积与容积率估算.md`、`曼大与哥大校园面积与容积率估算.xlsx`
- **标准版成果与资料包（`standard/`）**：`两校校园平面互动图.html`、`两校校园平面对照.png`、`曼大与哥大校园平面及建筑对照.pdf`、`曼大与哥大主要建筑对照.xlsx`、`曼大与哥大校园对照_完整资料.zip`
- **代码与结构化数据（`code/mancol22/`）**：底图解析、制图、表格生成与数据校验脚本及 JSON / GeoJSON 数据

### 3. [`ningbo-vs-nau/`](./ningbo-vs-nau/) — 宁波大学与南京审计大学校园平面地图对比（终版）

- **终版主成果**
  - [`宁大与南审校园平面地图对比_终版.html`](./ningbo-vs-nau/宁大与南审校园平面地图对比_终版.html)（亦作为目录默认首页 `index.html`）
  - [`宁大与南审校园平面地图对比_终版.pdf`](./ningbo-vs-nau/宁大与南审校园平面地图对比_终版.pdf)
  - [`宁大与南审校园平面对比_主图.png`](./ningbo-vs-nau/宁大与南审校园平面对比_主图.png)
  - [`宁大与南审校园平面对比_分图与索引.png`](./ningbo-vs-nau/宁大与南审校园平面对比_分图与索引.png)
  - [`宁大与南审主要建筑清单与空间对比.md`](./ningbo-vs-nau/宁大与南审主要建筑清单与空间对比.md)
  - [`宁大与南审主要建筑对比与面积测算.xlsx`](./ningbo-vs-nau/宁大与南审主要建筑对比与面积测算.xlsx)
- **代码与结构化数据（`code/`）**
  - 数据抓取、矢量提取、轮廓精修、SVG 渲染、A2 图版排版、交互式 HTML 与 Excel/Markdown 报表生成脚本（`fetch_*.py`、`extract_amap_vectors.py`、`refine_nau_footprints.py`、`build_nau_dataset.py`、`render_nau_svgs.py`、`make_a2_plates.py`、`make_interactive_html.py`、`make_tables_and_xlsx.py`）
  - 结构化数据与矢量底图：`nau_final.json`、`nbu_final.json`、`nau_pukou.svg`、`nau_mochou.svg`、`extracted/*.json`、`raw/*.json`
  - 注：抓取脚本中的 `AMAP_KEY` 已替换为环境变量 `os.environ.get("AMAP_KEY", "")`。

### 4. [`manchester-vs-edinburgh/`](./manchester-vs-edinburgh/) — 曼彻斯特大学与英国爱丁堡大学校园平面地图对比（终版）

- **终版主成果**
  - [`曼大与爱大校园平面地图对比_终版.html`](./manchester-vs-edinburgh/曼大与爱大校园平面地图对比_终版.html)（亦作为目录默认首页 `index.html`）
  - [`曼大与爱大校园平面地图对比_终版.pdf`](./manchester-vs-edinburgh/曼大与爱大校园平面地图对比_终版.pdf)
  - [`曼大与爱大校园平面对比_主图.png`](./manchester-vs-edinburgh/曼大与爱大校园平面对比_主图.png)
  - [`曼大与爱大校园平面对比_分图与索引.png`](./manchester-vs-edinburgh/曼大与爱大校园平面对比_分图与索引.png)
  - [`曼大与爱大校园建筑清单与空间布局对比报告.md`](./manchester-vs-edinburgh/曼大与爱大校园建筑清单与空间布局对比报告.md)
  - [`曼大与爱大主要建筑与空间指标对照.xlsx`](./manchester-vs-edinburgh/曼大与爱大主要建筑与空间指标对照.xlsx)
- **代码与结构化数据（`code/`）**
  - 数据抓取、OSM 解析、建筑数据集构建、SVG 矢量渲染与全套成果生成脚本（`fetch_edinburgh.py`、`inspect_osm.py`、`build_dataset.py`、`render_edinburgh_svgs.py`、`build_all_outputs.py`、`ref_template_skeleton.html`）
  - 结构化数据与矢量底图：`edinburgh_items.json`、`parsed/*.json`、`svgs/`

---

## 📝 说明

- 为保持仓库轻量与规范，第三方依赖缓存（`node_modules`、`geomlib`、`__pycache__`）、临时二进制缓存（`.pkl`）、中间渲染预览图、卫星底图切片以及体积较大的原始 `.osm` XML 抓取文件未纳入版本库；所有用于复现和查验的结构化 `.json` / `.geojson` / `.svg` 数据与完整源码均已保留。
