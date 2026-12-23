# Campus Map Comparison（高校校园平面地图同比例尺对比）

本项目收录六组同比例尺高校校园平面地图对比与历史演进研究的完整成果，包括交互式 HTML 地图、高分辨率主图与分图索引、PDF 图册、校园占地面积/建筑面积/容积率估算报告与 Excel 明细表，以及制图与数据分析源码。

## 🌐 在线预览（GitHub Pages）

- **项目导航首页**：https://zhang-nagato.github.io/campus-map-comparison/
- **项目一 · 宁波大学 vs 曼彻斯特大学（终版互动地图）**：https://zhang-nagato.github.io/campus-map-comparison/ningbo-vs-manchester/
- **项目二 · 曼彻斯特大学 vs 哥伦比亚大学（精修版互动地图）**：https://zhang-nagato.github.io/campus-map-comparison/manchester-vs-columbia/
- **项目三 · 宁波大学 vs 南京审计大学（终版互动地图）**：https://zhang-nagato.github.io/campus-map-comparison/ningbo-vs-nau/
- **项目四 · 曼彻斯特大学 vs 爱丁堡大学（终版互动地图）**：https://zhang-nagato.github.io/campus-map-comparison/manchester-vs-edinburgh/
- **项目五 · 曼彻斯特大学 vs 华威大学（终版互动地图）**：https://zhang-nagato.github.io/campus-map-comparison/manchester-vs-warwick/
- **项目六 · 曼彻斯特大学与原 VUM / UMIST 历史演进与对照（终版互动地图）**：https://zhang-nagato.github.io/campus-map-comparison/manchester-campus-history/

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

### 6. [`manchester-campus-history/`](./manchester-campus-history/) — Manchester University Campus History And Comparison（曼大与原 VUM / UMIST 合并前后校园演进与对照）
- **终版主成果**
  - [`曼大与原VUM_UMIST校园平面地图对比_终版.html`](./manchester-campus-history/曼大与原VUM_UMIST校园平面地图对比_终版.html)（亦作为目录默认首页 `index.html`）
  - [`曼大与原VUM_UMIST校园平面地图对比_终版.pdf`](./manchester-campus-history/曼大与原VUM_UMIST校园平面地图对比_终版.pdf)
  - [`曼大与原VUM_UMIST_01_正北并列同坐标对照.png`](./manchester-campus-history/曼大与原VUM_UMIST_01_正北并列同坐标对照.png)
  - [`曼大与原VUM_UMIST_02_横置叠放同坐标变迁.png`](./manchester-campus-history/曼大与原VUM_UMIST_02_横置叠放同坐标变迁.png)
  - [`曼大与原VUM_UMIST_03_三校同比例独立并排.png`](./manchester-campus-history/曼大与原VUM_UMIST_03_三校同比例独立并排.png)
  - [`曼大与原VUM_UMIST_04_三校全建筑索引与演进.png`](./manchester-campus-history/曼大与原VUM_UMIST_04_三校全建筑索引与演进.png)
  - [`曼大与原VUM_UMIST校园建筑清单与空间布局对比报告.md`](./manchester-campus-history/曼大与原VUM_UMIST校园建筑清单与空间布局对比报告.md)
  - [`曼大与原VUM_UMIST主要建筑与空间指标对照.xlsx`](./manchester-campus-history/曼大与原VUM_UMIST主要建筑与空间指标对照.xlsx)
- **历史原始底图（`sources/`）**：`victoria.pdf`（原维多利亚曼彻斯特大学 VUM 地图）、`umist_map.pdf`（原 UMIST 地图）
- **代码与结构化数据（`code/`）**：全部 10 个 Python 源码脚本（PDF 矢量提取、历史地图地理配准、OSM 历史扫描、数据集构建、SVG 渲染、四页 A2 图册与交互网页及报表生成）、6 份结构化 JSON 数据及 `svgs/` 全部 7 张矢量底图

---

## 📝 说明

- 为保持仓库轻量与规范，第三方依赖缓存（`node_modules`、`geomlib`、`__pycache__`）、临时二进制缓存（`.pkl`）、中间渲染预览图、卫星底图切片以及体积较大的原始 `.osm` XML 抓取文件未纳入版本库；所有用于复现和查验的结构化 `.json` / `.geojson` / `.svg` 数据与完整源码均已保留。
