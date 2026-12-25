# Campus Map Comparison（高校校园平面地图同比例尺对比）

本项目收录七组同比例尺高校校园平面地图对比与历史演进研究的完整成果，包括交互式 HTML 地图、高分辨率主图与分图索引、矢量 SVG、PDF 图册、校园占地面积/建筑面积/容积率估算报告与 Excel 明细表，以及制图与数据分析源码。

## 🌐 在线预览（GitHub Pages）

- **项目导航首页**：https://zhang-nagato.github.io/campus-map-comparison/
- **项目一 · 宁波大学 vs 曼彻斯特大学（终版互动地图）**：https://zhang-nagato.github.io/campus-map-comparison/ningbo-vs-manchester/
- **项目二 · 曼彻斯特大学 vs 哥伦比亚大学（精修版互动地图）**：https://zhang-nagato.github.io/campus-map-comparison/manchester-vs-columbia/
- **项目三 · 宁波大学 vs 南京审计大学（终版互动地图）**：https://zhang-nagato.github.io/campus-map-comparison/ningbo-vs-nau/
- **项目四 · 曼彻斯特大学 vs 爱丁堡大学（终版互动地图）**：https://zhang-nagato.github.io/campus-map-comparison/manchester-vs-edinburgh/
- **项目五 · 曼彻斯特大学 vs 华威大学（终版互动地图）**：https://zhang-nagato.github.io/campus-map-comparison/manchester-vs-warwick/
- **项目六 · 曼彻斯特大学与原 VUM / UMIST 历史演进与对照（终版互动地图）**：https://zhang-nagato.github.io/campus-map-comparison/manchester-campus-history/
- **项目七 · 台湾大学（校总区）vs 东京大学（本乡地区）校园地图对比**：https://zhang-nagato.github.io/campus-map-comparison/ntu-vs-utokyo/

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
- **主成果**
  - [`ntu_utokyo_campus_comparison.html`](./ntu-vs-utokyo/ntu_utokyo_campus_comparison.html)（亦作为目录默认首页 `index.html`）
  - [`ntu_utokyo_campus_comparison_same_scale.png`](./ntu-vs-utokyo/ntu_utokyo_campus_comparison_same_scale.png)（高分辨率同比例尺对比图）
  - [`ntu_utokyo_campus_comparison_same_scale.svg`](./ntu-vs-utokyo/ntu_utokyo_campus_comparison_same_scale.svg)（无损矢量对比图）
- **结构化地理数据（`data/`）**
  - [`ntu_osm.json`](./ntu-vs-utokyo/data/ntu_osm.json)（台大校总区 OSM 结构化建筑与道路数据）
  - [`utokyo_osm.json`](./ntu-vs-utokyo/data/utokyo_osm.json)（东大本乡地区 OSM 结构化建筑与道路数据）
