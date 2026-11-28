# Nature Water 投稿合集仓库

> **语言 / Language:** [English (README.md)](./README.md) | **简体中文**

本仓库用于统一归档和管理面向 ***Nature Water*** 的多篇投稿项目，完整收录每篇稿件的**全流程分析源代码、零缺失源数据表格、发表级矢量/高清图表、自动化检验测试套件以及投稿 PDF（含双盲投稿版与实名归档版）**，并为后续新增 *Nature Water* 稿件预留了标准化扩展结构。

---

## 稿件总览（Manuscript Registry）

| 序号 | 目录 | 论文标题 | 稿件类型 | 评审模式 | 状态 | 快捷入口 |
|---|---|---|---|---|---|---|
| **01** | [`manuscripts/01_nocturnal_river_hypoxia_monitoring/`](./manuscripts/01_nocturnal_river_hypoxia_monitoring/) | *Equal-budget monitoring protocols for nocturnal river hypoxia across U.S. and English networks*（美英河网夜间缺氧等预算监测方案分析） | **Analysis** | 双盲评审（DAPR） | **投稿完成 / 就绪** | [论文说明 (中文)](./manuscripts/01_nocturnal_river_hypoxia_monitoring/README_zh.md) · [Paper README (EN)](./manuscripts/01_nocturnal_river_hypoxia_monitoring/README.md) · [双盲主稿 PDF](./manuscripts/01_nocturnal_river_hypoxia_monitoring/submission_dapr/Manuscript_Nocturnal_River_Hypoxia_DAPR.pdf) · [双盲 SI PDF](./manuscripts/01_nocturnal_river_hypoxia_monitoring/submission_dapr/Supplementary_Information_Nocturnal_River_Hypoxia_DAPR.pdf) |
| **02** | [`manuscripts/02_upcoming_nature_water_submission/`](./manuscripts/02_upcoming_nature_water_submission/) | *（为后续第二篇 Nature Water 投稿预留目录）* | 待定（`Article` / `Analysis`） | 待定 | **预留占位** | [占位说明 (中文)](./manuscripts/02_upcoming_nature_water_submission/README_zh.md) · [Slot README (EN)](./manuscripts/02_upcoming_nature_water_submission/README.md) |

---

## 多稿件仓库目录结构

```text
Nature-Water-submission/
├── README.md                                            # 总览说明（英文）
├── README_zh.md                                         # 总览说明（简体中文）
├── LICENSE                                              # MIT（代码）与 CC-BY-4.0（文档/表格）
├── .gitignore                                           # 过滤虚拟环境与超大原始 API 缓存
└── manuscripts/
    ├── 01_nocturnal_river_hypoxia_monitoring/           # 第 1 篇（完整源码、图表、表格、PDF）
    │   ├── README.md / README_zh.md                     # 单篇中英文说明文档
    │   ├── submission_dapr/                             # 双盲（DAPR）投稿全套 PDF、Cover Letter、复现 ZIP
    │   ├── manuscript_named_archive/                    # 实名终版 PDF 归档与校验清单
    │   ├── figures/                                     # 4 张主图（PNG + PDF 矢量）与 4 张 SI 图
    │   ├── tables/                                      # 全部 16 份零缺失 CSV 表格（含 450 行预算总账）
    │   ├── results/                                     # 各阶段结构化 JSON 审计回执（Stage 1–4）
    │   ├── data/                                        # Crossref 文献核验与公开 API 数据下载指南
    │   └── pipeline_src/                                # 端到端完整 Python 源代码与 pytest 测试套件
    └── 02_upcoming_nature_water_submission/             # 第 2 篇 Nature Water 投稿标准化预留目录
```

## 后续新增 *Nature Water* 投稿指南

1. 将 `manuscripts/02_upcoming_nature_water_submission/` 重命名或复制为 `manuscripts/02_<简短主题名>/`（更多稿件按 `03_`、`04_` 递增编号）。
2. 将双盲投稿 PDF 放入 `submission_dapr/`，源表放入 `tables/`，高清图放入 `figures/`，全部源码与测试放入 `pipeline_src/`。
3. 同步更新根目录 [`README.md`](./README.md) 与 [`README_zh.md`](./README_zh.md) 的稿件总览表即可。

## 通讯作者与双盲提示

- **通讯作者：** Zijian Zeng（曾子健）— 马来西亚 UCSI 大学计算机科学与数字创新学院（`zijianzeng@foxmail.com`；`1002266693@ucsiuniversity.edu.my`）
- **双盲评审提醒：** 若某篇稿件正处于 *Nature Water* **双盲评审（Double-Anonymized Peer Review, DAPR）**阶段，建议在审稿结束前将 GitHub 仓库设为 **Private（私有）**，待正式录用后再公开，以免审稿人通过标题检索获知作者身份。
