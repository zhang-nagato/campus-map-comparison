# Campus Map Comparison（高校校园平面与三维地图对比集）

本项目收录八组同比例尺高校校园平面地图对比、历史演进与三维交互校园地图研究的完整成果，包括交互式 2D/3D HTML 地图、高分辨率主图与分图索引、矢量 SVG、PDF 图册、校园占地面积/建筑面积/容积率估算报告与 Excel 明细表，以及制图与三维引擎源码。

## 🌐 在线预览（GitHub Pages）

- **项目导航首页**：https://zhang-nagato.github.io/campus-map-comparison/
- **项目一 · 宁波大学 vs 曼彻斯特大学（终版互动地图）**：https://zhang-nagato.github.io/campus-map-comparison/ningbo-vs-manchester/
- **项目二 · 曼彻斯特大学 vs 哥伦比亚大学（精修版互动地图）**：https://zhang-nagato.github.io/campus-map-comparison/manchester-vs-columbia/
- **项目三 · 宁波大学 vs 南京审计大学（终版互动地图）**：https://zhang-nagato.github.io/campus-map-comparison/ningbo-vs-nau/
- **项目四 · 曼彻斯特大学 vs 爱丁堡大学（终版互动地图）**：https://zhang-nagato.github.io/campus-map-comparison/manchester-vs-edinburgh/
- **项目五 · 曼彻斯特大学 vs 华威大学（终版互动地图）**：https://zhang-nagato.github.io/campus-map-comparison/manchester-vs-warwick/
- **项目六 · 曼彻斯特大学与原 VUM / UMIST 历史演进与对照（终版互动地图）**：https://zhang-nagato.github.io/campus-map-comparison/manchester-campus-history/
- **项目七 · 台湾大学（校总区）vs 东京大学（本乡地区）校园地图对比**：https://zhang-nagato.github.io/campus-map-comparison/ntu-vs-utokyo/
- **项目八 · 曼彻斯特大学 3D 交互式校园地图**：https://zhang-nagato.github.io/campus-map-comparison/manchester-3d-map/

---

## 📂 仓库结构

### 1. [`ningbo-vs-manchester/`](./ningbo-vs-manchester/) — 宁波大学与曼彻斯特大学校园平面地图对比（终版）
- **主成果**：`两校校园平面地图对比_终版.html`（及 `index.html`）、PDF、主图与分图 PNG、`docs/`、`code/`

### 2. [`manchester-vs-columbia/`](./manchester-vs-columbia/) — 曼彻斯特大学与哥伦比亚大学校园平面地图对比
- **主成果**：`曼大与哥大校园平面地图对比_精修版.html`（及 `index.html`）、PDF、主图与分图 PNG、MD/Excel、`standard/`、`code/`

### 3. [`ningbo-vs-nau/`](./ningbo-vs-nau/) — 宁波大学与南京审计大学校园平面地图对比（终版）
- **主成果**：`宁大与南审校园平面地图对比_终版.html`（及 `index.html`）、PDF、主图与分图 PNG、MD/Excel、`code/`

### 4. [`manchester-vs-edinburgh/`](./manchester-vs-edinburgh/) — 曼彻斯特大学与英国爱丁堡大学校园平面地图对比（终版）
- **主成果**：`曼大与爱大校园平面地图对比_终版.html`（及 `index.html`）、PDF、主图与分图 PNG、MD/Excel、`code/`

### 5. [`manchester-vs-warwick/`](./manchester-vs-warwick/) — 曼彻斯特大学与英国华威大学校园平面地图对比（终版）
- **主成果**：`曼大与华威校园平面地图对比_终版.html`（及 `index.html`）、PDF、主图与分图 PNG、MD/Excel、`code/`

### 6. [`manchester-campus-history/`](./manchester-campus-history/) — Manchester University Campus History And Comparison（曼大与原 VUM / UMIST 历史演进与对照）
- **主成果**：`曼大与原VUM_UMIST校园平面地图对比_终版.html`（及 `index.html`）、四页 A2 PDF、4 张高分辨率图版、MD/Excel、`sources/`、`code/`

### 7. [`ntu-vs-utokyo/`](./ntu-vs-utokyo/) — 台湾大学（校总区）与东京大学（本乡地区）校园地图对比分析
- **主成果**：`ntu_utokyo_campus_comparison.html`（及 `index.html`）、同比例尺 PNG 与无损矢量 SVG、`data/`（`ntu_osm.json`、`utokyo_osm.json`）

### 8. [`manchester-3d-map/`](./manchester-3d-map/) — 曼彻斯特大学 3D 交互式校园地图
- **在线应用与单文件包**
  - [`index.html`](./manchester-3d-map/index.html)（模块化 WebGL / Three.js 3D 交互式校园地图，实测边界 89.0 万㎡，覆盖 98 栋核验建筑）
  - [`曼彻斯特大学3D交互式校园地图.html`](./manchester-3d-map/曼彻斯特大学3D交互式校园地图.html)（单文件自包含离线版本）
- **三维引擎与前端源码**
  - `app.js`、`app.css`、`arch_engine.js`、`arch_landmarks_heritage.js`、`arch_landmarks_modern.js`、`materials_and_arch.js`、`three.min.js`
- **数据构建与打包脚本及建筑档案**
  - `build_map_data.py`、`bundle.py`
  - `uom_3d_data.json`、`arch_dossier.json`、`verified_98_specs.json`、`specs_core.json`、`specs_north.json`、`specs_south.json`、`specs_enclaves.json`
