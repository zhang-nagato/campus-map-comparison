# Campus Map Comparison（高校校园平面与三维地图对比集）

本项目收录十组同比例尺高校校园平面地图对比、历史演进与三维交互校园地图研究的完整成果，包括交互式 2D/3D HTML 地图、高分辨率主图与分图索引、矢量 SVG、PDF 图册、校园占地面积/建筑面积/容积率估算报告与 Excel 明细表，以及制图与三维引擎源码。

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
- **项目九 · 英国六校校园对比（曼大与伦敦五校）**：https://zhang-nagato.github.io/campus-map-comparison/uk-six-universities/
- **项目十 · 三校建筑与空间布局对比（曼大 vs 匹兹堡大学 & 卡内基梅隆大学）**：https://zhang-nagato.github.io/campus-map-comparison/manchester-vs-pitt-cmu/

---

## 📂 仓库结构

1. [`ningbo-vs-manchester/`](./ningbo-vs-manchester/) — 宁波大学 vs 曼彻斯特大学（终版）
2. [`manchester-vs-columbia/`](./manchester-vs-columbia/) — 曼彻斯特大学 vs 哥伦比亚大学（精修版 + 标准版）
3. [`ningbo-vs-nau/`](./ningbo-vs-nau/) — 宁波大学 vs 南京审计大学（终版）
4. [`manchester-vs-edinburgh/`](./manchester-vs-edinburgh/) — 曼彻斯特大学 vs 爱丁堡大学（终版）
5. [`manchester-vs-warwick/`](./manchester-vs-warwick/) — 曼彻斯特大学 vs 华威大学（终版）
6. [`manchester-campus-history/`](./manchester-campus-history/) — 曼彻斯特大学与原 VUM / UMIST 历史演进与对照（终版）
7. [`ntu-vs-utokyo/`](./ntu-vs-utokyo/) — 台湾大学（校总区）vs 东京大学（本乡地区）
8. [`manchester-3d-map/`](./manchester-3d-map/) — 曼彻斯特大学 3D 交互式校园地图
9. [`uk-six-universities/`](./uk-six-universities/) — 曼彻斯特大学与伦敦五校（UCL / KCL / LSE / SOAS / LSHTM）
10. [`manchester-vs-pitt-cmu/`](./manchester-vs-pitt-cmu/) — 曼彻斯特大学与匹兹堡双校（匹兹堡大学 Pitt & 卡内基梅隆大学 CMU）
    - **终版主成果**：
      - [`曼大与匹兹堡双校校园平面地图对比_终版.html`](./manchester-vs-pitt-cmu/曼大与匹兹堡双校校园平面地图对比_终版.html)（及目录默认首页 `index.html`）
      - [`曼大与匹兹堡双校校园平面地图对比_终版.pdf`](./manchester-vs-pitt-cmu/曼大与匹兹堡双校校园平面地图对比_终版.pdf)
      - [`曼大与匹兹堡双校校园平面对比_01_同比例双板块主图.png`](./manchester-vs-pitt-cmu/曼大与匹兹堡双校校园平面对比_01_同比例双板块主图.png)
      - [`曼大与匹兹堡双校校园平面对比_02_匹大与CMU核心放大与汇总.png`](./manchester-vs-pitt-cmu/曼大与匹兹堡双校校园平面对比_02_匹大与CMU核心放大与汇总.png)
      - [`曼大与匹兹堡双校校园平面对比_03_三校全建筑分类索引.png`](./manchester-vs-pitt-cmu/曼大与匹兹堡双校校园平面对比_03_三校全建筑分类索引.png)
      - [`曼大与匹兹堡双校校园建筑清单与空间布局对比报告.md`](./manchester-vs-pitt-cmu/曼大与匹兹堡双校校园建筑清单与空间布局对比报告.md)
      - [`曼大与匹兹堡双校主要建筑与空间指标对照.xlsx`](./manchester-vs-pitt-cmu/曼大与匹兹堡双校主要建筑与空间指标对照.xlsx)
    - **代码与结构化数据（`code/`）**：全部 10 个 Python 源码脚本、`three_schools_data.json`、`parsed/`（Oakland & CMU 目录与几何 JSON）、`svgs/`（1:4000 / 1:8000 矢量底图）
