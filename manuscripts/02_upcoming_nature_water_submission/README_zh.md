# 论文 02：后续 *Nature Water* 投稿（预留目录）

> **语言 / Language:** [English (README.md)](./README.md) | **简体中文** · [← 返回仓库根目录](../../README_zh.md)

本目录专为本仓库后续的第二篇 ***Nature Water*** 投稿预先搭建标准化结构。

## 标准目录规范

- `submission_dapr/` — 最终投稿 PDF（主稿、SI、Cover Letter、Reporting Summary、复现 ZIP、`SHA256SUMS.json`）。
- `figures/` — 发表级高清图与矢量 PDF。
- `tables/` — 与正文和补充材料表格一一对应的零缺失 CSV 源表。
- `results/` — 结构化 JSON 审计回执与分析输出。
- `data/` — 公开数据获取说明（`DATA_SOURCES.md`）与文献核验元数据。
- `pipeline_src/` — 端到端完整源代码与 `pytest` 自动化验证测试。

后续启动第二篇投稿时，将本目录重命名为 `02_<简短主题名>/` 并同步更新根目录的 [`README.md`](../../README.md) 与 [`README_zh.md`](../../README_zh.md) 即可。
