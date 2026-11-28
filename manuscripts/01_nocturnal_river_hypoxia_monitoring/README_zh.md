# 论文 01：美英河网夜间缺氧的等预算监测方案分析

> **语言 / Language:** [English (README.md)](./README.md) | **简体中文** · [← 返回仓库根目录](../../README_zh.md)

**英文标题：** *Equal-budget monitoring protocols for nocturnal river hypoxia across U.S. and English networks*  
**目标期刊与类型：** *Nature Water* — **Analysis**  
**评审模式：** 双盲评审（Double-Anonymized Peer Review, DAPR）  
**出版选项：** 传统订阅出版（`\$0` 强制版面费，不选付费 OA）

---

## 核心投稿文件（PDF 与复现归档）

### 1. 双盲投稿包（`submission_dapr/`）—— *直接用于 Nature Water MTS 投稿*

| 文件 | 投稿系统角色 | 匿名与元数据状态 | 页数 |
|---|---|---|---|
| [`Manuscript_Nocturnal_River_Hypoxia_DAPR.pdf`](./submission_dapr/Manuscript_Nocturnal_River_Hypoxia_DAPR.pdf) | 主稿（`Analysis`，149 词无引用摘要、2,003 词正文、4 图 + 3 表、18 篇 Crossref 核验文献） | 100% 盲审；PDF `/Info` 与 XMP 已清空 | 12 |
| [`Supplementary_Information_Nocturnal_River_Hypoxia_DAPR.pdf`](./submission_dapr/Supplementary_Information_Nocturnal_River_Hypoxia_DAPR.pdf) | 补充材料（Supplementary Notes 1–10、表 S1–S12、图 S1–S4） | 100% 盲审；PDF `/Info` 与 XMP 已清空 | 11 |
| [`Cover_Letter_NatureWater_EditorOnly.pdf`](./submission_dapr/Cover_Letter_NatureWater_EditorOnly.pdf) | 仅编辑可见投稿信（含实名作者、CRediT 贡献、完整 COI、无资助声明、DAPR 及传统订阅声明） | 实名（仅编辑可见） | 2 |
| [`Reporting_Summary_DAPR_Draft.pdf`](./submission_dapr/Reporting_Summary_DAPR_Draft.pdf) | 审稿用 Reporting Summary 草稿（作者项统一标注 `DAPR`） | 100% 盲审；PDF `/Info` 与 XMP 已清空 | 4 |
| [`Reproducibility_Archive_Nocturnal_River_Hypoxia_DAPR.zip`](./submission_dapr/Reproducibility_Archive_Nocturnal_River_Hypoxia_DAPR.zip) | 24 文件独立审稿复现压缩包（16 份零缺失 CSV 表、脱敏 JSON 回执与离线校验脚本） | 100% 盲审；离线自检全部通过 | — |

### 2. 实名归档版本（`manuscript_named_archive/`）

完整保留实名终版 PDF（`manuscript_d4_v8_nature_water_final.pdf`、`supplementary_d4_v8_nature_water_final.pdf`、`COVER_LETTER_D4_v8_NATURE_WATER_FINAL.pdf`、`REPORTING_SUMMARY_DRAFT_D4_v8_final.pdf`）与 SHA-256 清单以便溯源。

---

## 全流程源代码结构（`pipeline_src/`）

完整收录从原始公开 API 抓取到最终双盲 PDF 编译的全部 **40 个 Python 脚本** 与 **6 套 `pytest` 自动化检验套件**：

1. **`pipeline_src/stage1_ingestion_and_loro/`（15 个脚本 + 测试）：** USGS STAC/NWIS/WQP、英国 EA Hydrology/WQA v1.3.1 与 USACE NID 公开数据抓取、UTC-太阳时转换、主/严格 LORO 召回率评估、三类持续时间 Kaplan–Meier 删失分析、遥测确认延迟权衡与大陆热解耦背景分析（SI Note 9）。
2. **`pipeline_src/stage2_factorial_itt_external/`（12 个脚本 + 测试）：** 2025–2026 回顾性重放、90 个非重叠 USGS 河段验证、22 对双探头候选项审计、4 月 1 日意向处理（ITT）`4 × 2` 析因拆解以及多年度生命周期情景（`H = 3` / `5` 年）。
3. **`pipeline_src/stage3_closed_budget_ledger/`（6 个脚本 + 测试）：** 严格零超支闭环预算（`paid <= B_t`，零冷季外推）的真实历史采样日重放，以及未过滤 / 物理预指定 / 结果过滤三层双探头排查漏斗。
4. **`pipeline_src/stage4_final_reconciliation/`（5 个脚本 + 测试）：** 450 行完整年度预算总账核验、表 S8/S9/S10 精确对齐、发表级主图生成（`figures/main/`）及文档编译。
5. **`submission_dapr/scripts/` 与 `submission_dapr/tests/`：** 双盲打包、PDF 元数据与 XMP 剥离、Crossref 文献规范化及 6 项合规测试。

---

## 离线一键复现校验（无需联网）

```bash
# 解压并校验双盲复现包内全部 16 份 CSV 源表、450/450 行零超支预算闭环及表 S8/S9/S10 恒等式
python -c "import tempfile, zipfile, subprocess, sys; from pathlib import Path; tmp=Path(tempfile.mkdtemp()); zipfile.ZipFile('submission_dapr/Reproducibility_Archive_Nocturnal_River_Hypoxia_DAPR.zip').extractall(tmp); r=subprocess.run([sys.executable, str(tmp/'Reproducibility_Archive_Nocturnal_River_Hypoxia_DAPR'/'scripts'/'verify_reproducibility_archive.py')]); sys.exit(r.returncode)"
```

- **验证环境：** Python `3.12.16` · `numpy==2.5.5`, `pandas==3.1.1`, `pyarrow==26.0.1`, `scipy==1.18.1`, `matplotlib==3.11.2`, `pypdf==7.2.0`, `pymupdf==2.2`, `pytest==9.2.0`, `ruff==0.17.6` · `RNG_SEED = 20261128`。
- **公开数据源说明：** 详见 [`data/DATA_SOURCES.md`](./data/DATA_SOURCES.md)。
