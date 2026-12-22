# Campus Map Comparison（高校校园平面地图同比例尺对比）

本项目收录两组同比例尺高校校园平面地图对比研究的完整成果，包括交互式 HTML 地图、高分辨率主图与分图索引、PDF 图册、校园占地面积/建筑面积/容积率估算报告与 Excel 明细表，以及制图与数据分析源码。

## 🌐 在线预览（GitHub Pages）

- **项目导航首页**：https://zhang-nagato.github.io/campus-map-comparison/
- **项目一 · 宁波大学 vs 曼彻斯特大学（终版互动地图）**：https://zhang-nagato.github.io/campus-map-comparison/ningbo-vs-manchester/
- **项目二 · 曼彻斯特大学 vs 哥伦比亚大学（精修版互动地图）**：https://zhang-nagato.github.io/campus-map-comparison/manchester-vs-columbia/

---

## 📂 仓库结构

### 1. [`ningbo-vs-manchester/`](./ningbo-vs-manchester/) — 宁波大学与曼彻斯特大学校园平面地图对比（终版）

- **终版主成果**
  - [`两校校园平面地图对比_终版.html`](./ningbo-vs-manchester/两校校园平面地图对比_终版.html)（亦作为目录默认首页 `index.html`）
  - [`两校校园平面地图对比_终版.pdf`](./ningbo-vs-manchester/两校校园平面地图对比_终版.pdf)
  - [`两校校园平面对比_主图.png`](./ningbo-vs-manchester/两校校园平面对比_主图.png)
  - [`两校校园平面对比_分图与索引.png`](./ningbo-vs-manchester/两校校园平面对比_分图与索引.png)
- **分析报告与明细表（`docs/`）**
  - [`两校占地面积估算.md`](./ningbo-vs-manchester/docs/两校占地面积估算.md)
  - [`终版地图重算_两校校园面积与容积率.xlsx`](./ningbo-vs-manchester/docs/终版地图重算_两校校园面积与容积率.xlsx)
  - [`两校总建筑面积与容积率估算.xlsx`](./ningbo-vs-manchester/docs/两校总建筑面积与容积率估算.xlsx)
  - [`两校主要建筑对比.xlsx`](./ningbo-vs-manchester/docs/两校主要建筑对比.xlsx)
  - [`两校建筑检索与对照.html`](./ningbo-vs-manchester/docs/两校建筑检索与对照.html)
  - [`campus-footprints.html`](./ningbo-vs-manchester/docs/campus-footprints.html)
  - [`两校校园平面与功能分区.pdf`](./ningbo-vs-manchester/docs/两校校园平面与功能分区.pdf)、[`两校校园平面图.html`](./ningbo-vs-manchester/docs/两校校园平面图.html)、[`两校校园平面图对照.png`](./ningbo-vs-manchester/docs/两校校园平面图对照.png)
- **代码与结构化数据（`code/`）**
  - `code/campus21/`：空间几何解析、矢量制图、标注排版、PDF/HTML 生成及校验脚本（Python / Node.js）与解析后 JSON / GeoJSON 数据
  - `code/recalc-final/`：基于终版地图 SVG 矢量底图重算两校用地与容积率的脚本（`measure.py`、`rebuild.mjs`、`revised.json`）
  - `code/area-estimation/`：校园建筑基底投影与总建筑面积/容积率估算脚本及 JSON 数据

---

### 2. [`manchester-vs-columbia/`](./manchester-vs-columbia/) — 曼彻斯特大学与哥伦比亚大学校园平面地图对比

- **精修版主成果**
  - [`曼大与哥大校园平面地图对比_精修版.html`](./manchester-vs-columbia/曼大与哥大校园平面地图对比_精修版.html)（亦作为目录默认首页 `index.html`）
  - [`曼大与哥大校园平面地图对比_精修版.pdf`](./manchester-vs-columbia/曼大与哥大校园平面地图对比_精修版.pdf)
  - [`曼大与哥大校园平面对比_主图.png`](./manchester-vs-columbia/曼大与哥大校园平面对比_主图.png)
  - [`曼大与哥大校园平面对比_分图与索引.png`](./manchester-vs-columbia/曼大与哥大校园平面对比_分图与索引.png)
  - [`曼大与哥大校园面积与容积率估算.md`](./manchester-vs-columbia/曼大与哥大校园面积与容积率估算.md)
  - [`曼大与哥大校园面积与容积率估算.xlsx`](./manchester-vs-columbia/曼大与哥大校园面积与容积率估算.xlsx)
- **标准版成果与资料包（`standard/`）**
  - [`两校校园平面互动图.html`](./manchester-vs-columbia/standard/两校校园平面互动图.html)
  - [`两校校园平面对照.png`](./manchester-vs-columbia/standard/两校校园平面对照.png)
  - [`曼大与哥大校园平面及建筑对照.pdf`](./manchester-vs-columbia/standard/曼大与哥大校园平面及建筑对照.pdf)
  - [`曼大与哥大主要建筑对照.xlsx`](./manchester-vs-columbia/standard/曼大与哥大主要建筑对照.xlsx)
  - [`曼大与哥大校园对照_完整资料.zip`](./manchester-vs-columbia/standard/曼大与哥大校园对照_完整资料.zip)
- **代码与结构化数据（`code/mancol22/`）**
  - 底图解析、坐标对齐、图册生成、Excel 明细生成与数据校验脚本（`atlas2.py`、`catalog.py`、`context.py`、`notes.py`、`base.py`、`points.py`、`validate.py`、`sheet.mjs`、`test.mjs`、`mathcheck.cjs`、`map.html`）及结构化 JSON / GeoJSON 数据

---

## 📝 说明

- 为保持仓库轻量与规范，第三方依赖缓存（`node_modules`、`geomlib`、`__pycache__`）、临时二进制缓存（`.pkl`）以及体积较大的原始 `.osm` XML 抓取文件未纳入版本库；所有用于复现和查验的结构化 `.json` / `.geojson` 数据与脚本均已完整保留。
