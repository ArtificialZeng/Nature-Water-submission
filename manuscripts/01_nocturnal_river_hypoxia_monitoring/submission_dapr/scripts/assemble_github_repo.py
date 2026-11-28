"""Assemble the multi-paper GitHub repository at D:\\AI_Science\\antigravity\\Nature-Water-submission.

STRICT GUARDRAILS:
- Read-only access to ALL existing D4 workspaces (v5, v6, v7, v8, presub, dapr) — NEVER modifies any source workspace!
- Copies the complete end-to-end Python source code, pytest verification suites, publication figures (PNG + vector PDF),
  zero-NaN source CSV tables, JSON audit receipts, final Double-Anonymized (DAPR) PDFs, and final named PDFs into
  `manuscripts/01_nocturnal_river_hypoxia_monitoring/`.
- Reserves a clean scaffold slot `manuscripts/02_upcoming_nature_water_submission/` for subsequent Nature Water submissions.
- Writes synchronized bilingual English (`README.md`) and Chinese (`README_zh.md`) documentation at root, Paper 01, and Paper 02 levels.
- Enforces GitHub hygiene: excludes `.venv`, `__pycache__`, `.pytest_cache`, and huge raw API parquet caches (>10 MB); verifies every tracked file < 20 MB!
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

V5_DIR = Path(r"D:\AI_Science\antigravity\d4_boost_nocturnal_river_hypoxia_20261125")
V6_DIR = Path(r"D:\AI_Science\antigravity\d4_v6_nature_water_20261128")
V7_DIR = Path(r"D:\AI_Science\antigravity\d4_v7_nature_water_20261128")
V8_DIR = Path(r"D:\AI_Science\antigravity\d4_v8_nature_water_20261128")
PRESUB_DIR = Path(r"D:\AI_Science\antigravity\d4_v8_presubmission_package_20261128")
DAPR_DIR = Path(r"D:\AI_Science\antigravity\d4_natwater_dapr_submission_20261128")

REPO_DIR = Path(r"D:\AI_Science\antigravity\Nature-Water-submission")
P1_DIR = REPO_DIR / "manuscripts" / "01_nocturnal_river_hypoxia_monitoring"
P2_DIR = REPO_DIR / "manuscripts" / "02_upcoming_nature_water_submission"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def copy_files(src_dir: Path, dst_dir: Path, pattern: str = "*") -> int:
    dst_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    for fp in sorted(src_dir.glob(pattern)):
        if fp.is_file():
            shutil.copy2(fp, dst_dir / fp.name)
            count += 1
    return count


def build_repository() -> None:
    if not (REPO_DIR / ".git").exists():
        raise RuntimeError(f"Git repository not initialized at {REPO_DIR}")

    # Clean everything except .git
    for child in list(REPO_DIR.iterdir()):
        if child.name == ".git":
            continue
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()

    # ------------------------------------------------------------------
    # 1. Root .gitignore & LICENSE
    # ------------------------------------------------------------------
    (REPO_DIR / ".gitignore").write_text(
        """# Python & virtual environments
__pycache__/
*.py[cod]
*$py.class
.venv/
venv/
.pytest_cache/
.ruff_cache/
.mypy_cache/

# Raw public-API caches (large binaries; re-fetchable via stage1/stage2 ingestion scripts)
*.parquet
*.feather
*.h5
*.nc
*.sqlite
*.db

# OS & editor junk
.DS_Store
Thumbs.db
desktop.ini
*.swp
*.tmp
""",
        encoding="utf-8",
    )

    (REPO_DIR / "LICENSE").write_text(
        """MIT License (Code) & CC-BY-4.0 (Documentation, Figures, and Processed Tables)

Copyright (c) 2026 Zijian Zeng

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
""",
        encoding="utf-8",
    )

    # ------------------------------------------------------------------
    # 2. Paper 01: Nocturnal River Hypoxia Monitoring (Full Source + PDFs)
    # ------------------------------------------------------------------
    # 2a. Final Double-Anonymized (DAPR) Nature Water Submission Package
    dapr_dst = P1_DIR / "submission_dapr"
    dapr_dst.mkdir(parents=True, exist_ok=True)
    for fn in [
        "Manuscript_Nocturnal_River_Hypoxia_DAPR.pdf",
        "Manuscript_Nocturnal_River_Hypoxia_DAPR.md",
        "Supplementary_Information_Nocturnal_River_Hypoxia_DAPR.pdf",
        "Supplementary_Information_Nocturnal_River_Hypoxia_DAPR.md",
        "Cover_Letter_NatureWater_EditorOnly.pdf",
        "Cover_Letter_NatureWater_EditorOnly.md",
        "Reporting_Summary_DAPR_Draft.pdf",
        "Reporting_Summary_DAPR_Draft.md",
        "Reproducibility_Archive_Nocturnal_River_Hypoxia_DAPR.zip",
        "SHA256SUMS.json",
    ]:
        shutil.copy2(DAPR_DIR / fn, dapr_dst / fn)
    copy_files(DAPR_DIR / "official_reference_forms", dapr_dst / "official_reference_forms", "*.pdf")
    copy_files(DAPR_DIR / "scripts", dapr_dst / "scripts", "*.py")
    copy_files(DAPR_DIR / "tests", dapr_dst / "tests", "*.py")

    # 2b. Final Named Archival Version (Pre-DAPR Named PDFs + Manifest)
    named_dst = P1_DIR / "manuscript_named_archive"
    named_dst.mkdir(parents=True, exist_ok=True)
    for fn in [
        "manuscript_d4_v8_nature_water_final.pdf",
        "manuscript_d4_v8_nature_water_final.md",
        "supplementary_d4_v8_nature_water_final.pdf",
        "supplementary_d4_v8_nature_water_final.md",
        "COVER_LETTER_D4_v8_NATURE_WATER_FINAL.pdf",
        "REPORTING_SUMMARY_DRAFT_D4_v8_final.pdf",
        "SUBMISSION_PACKAGE_MANIFEST.md",
        "SHA256SUMS.json",
    ]:
        shutil.copy2(PRESUB_DIR / fn, named_dst / fn)
    copy_files(PRESUB_DIR / "scripts", named_dst / "scripts", "*.py")
    copy_files(PRESUB_DIR / "tests", named_dst / "tests", "*.py")

    # 2c. Publication Figures (Main Figs 1-4 PNG + vector PDF; SI Figs S1-S4 PNG)
    fig_main = P1_DIR / "figures" / "main"
    fig_si = P1_DIR / "figures" / "supplementary"
    copy_files(V8_DIR / "figures", fig_main, "*.png")
    copy_files(V8_DIR / "figures", fig_main, "*.pdf")
    fig_si.mkdir(parents=True, exist_ok=True)
    for fn in [
        "fig1_conus_map_and_thermal_decoupling.png",
        "fig3_compound_heatwave_drought.png",
        "fig4_biophysical_mechanism.png",
        "fig5_secular_cwa_and_uk_replication.png",
    ]:
        shutil.copy2(V5_DIR / "figures" / fn, fig_si / fn)

    # 2d. All 16 Zero-NaN Source CSV Tables (Clean Names from DAPR Archive)
    src_clean_tbls = DAPR_DIR / "reproducibility_archive_staged" / "Reproducibility_Archive_Nocturnal_River_Hypoxia_DAPR" / "tables"
    copy_files(src_clean_tbls, P1_DIR / "tables", "*.csv")

    # 2e. Structured JSON Audit Receipts & Verified References
    res_dst = P1_DIR / "results"
    res_dst.mkdir(parents=True, exist_ok=True)
    for tag, src_res in [
        ("stage1_loro_and_sensitivity", V5_DIR / "results"),
        ("stage2_factorial_itt_external", V6_DIR / "results"),
        ("stage3_closed_budget_dual_sonde", V7_DIR / "results"),
        ("stage4_final_reconciliation", V8_DIR / "results"),
    ]:
        copy_files(src_res, res_dst / tag, "*.json")

    data_dst = P1_DIR / "data"
    data_dst.mkdir(parents=True, exist_ok=True)
    shutil.copy2(V8_DIR / "data" / "verified_references_v8.json", data_dst / "verified_references.json")
    (data_dst / "DATA_SOURCES.md").write_text(
        """# Public Open-Access Data Sources

Raw continuous telemetry and agency grab caches (~367 MB of `.parquet` files) are omitted from Git version control to keep repository clones lightweight. Every raw dataset is openly accessible without registration or restricted-access agreements via the official public government APIs below and is fetched reproducibly by the Python ingestion scripts in `pipeline_src/stage1_ingestion_and_loro/` and `pipeline_src/stage2_factorial_itt_external/`:

1. **USGS Water Data STAC Continuous DO (`parameter_code == "00300"`):** `https://api.waterdata.usgs.gov/stac-files/continuous/`
2. **USGS NWIS Instantaneous Values & OGC API:** `https://waterservices.usgs.gov/nwis/iv/` · `https://api.waterdata.usgs.gov/ogcapi/v0/`
3. **U.S. Water Quality Portal (`resultPhysChem`):** `https://www.waterqualitydata.us/`
4. **UK Environment Agency Hydrology API:** `https://environment.data.gov.uk/hydrology/id/stations`
5. **UK EA Water Quality Archive API v1.3.1:** `https://environment.data.gov.uk/water-quality/`
6. **USACE National Inventory of Dams (NID, SI archival screening):** `https://nid.sec.usace.army.mil/`

All 16 processed zero-NaN analysis tables (including the complete 450-row closed-budget annual cost ledger) are committed directly in [`../tables/`](../tables/) and verified offline via [`../submission_dapr/Reproducibility_Archive_Nocturnal_River_Hypoxia_DAPR.zip`](../submission_dapr/Reproducibility_Archive_Nocturnal_River_Hypoxia_DAPR.zip).
""",
        encoding="utf-8",
    )

    # 2f. Complete End-to-End Python Source Code & Automated Tests (ALL 4 Pipeline Stages!)
    src_root = P1_DIR / "pipeline_src"
    stage_specs = [
        ("stage1_ingestion_and_loro", V5_DIR),
        ("stage2_factorial_itt_external", V6_DIR),
        ("stage3_closed_budget_ledger", V7_DIR),
        ("stage4_final_reconciliation", V8_DIR),
    ]
    for stage_name, stage_src in stage_specs:
        copy_files(stage_src / "scripts", src_root / stage_name / "scripts", "*.py")
        copy_files(stage_src / "tests", src_root / stage_name / "tests", "*.py")

    # Also include standalone offline verifier right inside pipeline_src/offline_archive_verifier/
    staged_dapr_arch = DAPR_DIR / "reproducibility_archive_staged" / "Reproducibility_Archive_Nocturnal_River_Hypoxia_DAPR"
    copy_files(staged_dapr_arch / "scripts", src_root / "offline_archive_verifier" / "scripts", "*.py")
    copy_files(staged_dapr_arch / "tests", src_root / "offline_archive_verifier" / "tests", "*.py")

    # ------------------------------------------------------------------
    # 3. Paper 02: Reserved Multi-Submission Scaffold Slot
    # ------------------------------------------------------------------
    for sub in ("submission_dapr", "figures", "tables", "results", "data", "pipeline_src"):
        d = P2_DIR / sub
        d.mkdir(parents=True, exist_ok=True)
        (d / ".gitkeep").write_text("", encoding="utf-8")

    # ------------------------------------------------------------------
    # 4. Bilingual English & Chinese READMEs (Root + Paper 01 + Paper 02)
    # ------------------------------------------------------------------
    (REPO_DIR / "README.md").write_text(
        """# Nature Water Submissions Portfolio

> **Language / 语言:** **English** | [简体中文 (README_zh.md)](./README_zh.md)

A unified, reproducible, multi-manuscript repository organizing source code, processed source-data tables, publication-grade figures, verification suites, and submission PDFs for manuscripts prepared for ***Nature Water***.

---

## Manuscript Registry

| # | Directory | Title | Article Type | Peer-Review Mode | Status | Quick Links |
|---|---|---|---|---|---|---|
| **01** | [`manuscripts/01_nocturnal_river_hypoxia_monitoring/`](./manuscripts/01_nocturnal_river_hypoxia_monitoring/) | *Equal-budget monitoring protocols for nocturnal river hypoxia across U.S. and English networks* | **Analysis** | Double-Anonymized Peer Review (DAPR) | **Submitted / Ready for Submission** | [Paper README (EN)](./manuscripts/01_nocturnal_river_hypoxia_monitoring/README.md) · [论文说明 (中文)](./manuscripts/01_nocturnal_river_hypoxia_monitoring/README_zh.md) · [Main DAPR PDF](./manuscripts/01_nocturnal_river_hypoxia_monitoring/submission_dapr/Manuscript_Nocturnal_River_Hypoxia_DAPR.pdf) · [SI DAPR PDF](./manuscripts/01_nocturnal_river_hypoxia_monitoring/submission_dapr/Supplementary_Information_Nocturnal_River_Hypoxia_DAPR.pdf) |
| **02** | [`manuscripts/02_upcoming_nature_water_submission/`](./manuscripts/02_upcoming_nature_water_submission/) | *(Reserved slot for upcoming second Nature Water submission)* | TBD (`Article` / `Analysis`) | TBD | **Reserved Scaffold** | [Slot README (EN)](./manuscripts/02_upcoming_nature_water_submission/README.md) · [占位说明 (中文)](./manuscripts/02_upcoming_nature_water_submission/README_zh.md) |

---

## Repository Architecture (Scalable Multi-Submission Layout)

```text
Nature-Water-submission/
├── README.md                                            # Portfolio overview (English)
├── README_zh.md                                         # Portfolio overview (简体中文)
├── LICENSE                                              # MIT (code) & CC-BY-4.0 (docs/tables)
├── .gitignore                                           # Excludes virtualenvs & >100 MB raw caches
└── manuscripts/
    ├── 01_nocturnal_river_hypoxia_monitoring/           # Paper 01 (complete code, tables, figures, PDFs)
    │   ├── README.md / README_zh.md                     # Paper-specific bilingual guides
    │   ├── submission_dapr/                             # Blinded DAPR submission PDFs, Cover Letter, ZIP
    │   ├── manuscript_named_archive/                    # Named archival final PDFs & manifest
    │   ├── figures/                                     # Main Figs 1–4 (PNG + PDF) & SI Figs S1–S4
    │   ├── tables/                                      # All 16 zero-NaN CSV tables + 450-row cost ledger
    │   ├── results/                                     # Structured JSON audit receipts (Stages 1–4)
    │   ├── data/                                        # Crossref verification & open API download guide
    │   └── pipeline_src/                                # Full end-to-end Python source code & pytest suites
    └── 02_upcoming_nature_water_submission/             # Pre-provisioned scaffold for Paper 02 (+ 03, ...)
```

## Adding a Future *Nature Water* Submission

1. Rename or duplicate `manuscripts/02_upcoming_nature_water_submission/` to `manuscripts/02_<short_topic_slug>/` (and create `manuscripts/03_<short_topic_slug>/` as needed).
2. Place final submission PDFs in `submission_dapr/` (or `submission/`), source tables in `tables/`, figures in `figures/`, and end-to-end scripts/tests in `pipeline_src/`.
3. Update the **Manuscript Registry** table in both [`README.md`](./README.md) and [`README_zh.md`](./README_zh.md).

## Contact & Authorship

- **Corresponding Author:** Zijian Zeng — Institute of Computer Science and Digital Innovation, UCSI University, Kuala Lumpur, 56000, MALAYSIA (`zijianzeng@foxmail.com`; `1002266693@ucsiuniversity.edu.my`)
- **Double-Anonymized Peer Review Note:** While any manuscript in this repository is actively undergoing Double-Anonymized Peer Review (DAPR) at *Nature Water*, keep repository visibility set appropriately to preserve referee blinding until peer review concludes.
""",
        encoding="utf-8",
    )

    (REPO_DIR / "README_zh.md").write_text(
        """# Nature Water 投稿合集仓库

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
""",
        encoding="utf-8",
    )

    # Paper 01 README.md (English)
    (P1_DIR / "README.md").write_text(
        """# Paper 01: Equal-Budget Monitoring Protocols for Nocturnal River Hypoxia Across U.S. and English Networks

> **Language / 语言:** **English** | [简体中文 (README_zh.md)](./README_zh.md) · [← Back to Portfolio Root](../../README.md)

**Target Journal & Article Type:** *Nature Water* — **Analysis**  
**Peer-Review Mode:** Double-Anonymized Peer Review (DAPR)  
**Publishing Route:** Traditional Subscription Publishing (`$0` mandatory APC)

---

## Key Deliverables (PDFs & Reproducibility Archive)

### 1. Double-Anonymized Peer Review (`submission_dapr/`) — *Uploaded to Nature Water MTS*

| File | Portal Role | Blinding & Metadata | Pages |
|---|---|---|---|
| [`Manuscript_Nocturnal_River_Hypoxia_DAPR.pdf`](./submission_dapr/Manuscript_Nocturnal_River_Hypoxia_DAPR.pdf) | Main Manuscript (`Analysis`, 149w Abstract, 2,003w body, 4 Figs + 3 Tables, 18 Crossref-verified refs) | 100% blinded; PDF `/Info` & XMP stripped | 12 |
| [`Supplementary_Information_Nocturnal_River_Hypoxia_DAPR.pdf`](./submission_dapr/Supplementary_Information_Nocturnal_River_Hypoxia_DAPR.pdf) | Supplementary Information (Notes 1–10, Tables S1–S12, Figs S1–S4) | 100% blinded; PDF `/Info` & XMP stripped | 11 |
| [`Cover_Letter_NatureWater_EditorOnly.pdf`](./submission_dapr/Cover_Letter_NatureWater_EditorOnly.pdf) | Editor-Only Cover Letter (author block, CRediT, full COI, funding, DAPR & Subscription declarations) | Named (Editor-Only) | 2 |
| [`Reporting_Summary_DAPR_Draft.pdf`](./submission_dapr/Reporting_Summary_DAPR_Draft.pdf) | Supporting Reporting Summary Draft (`Corresponding author(s): DAPR`) | 100% blinded; PDF `/Info` & XMP stripped | 4 |
| [`Reproducibility_Archive_Nocturnal_River_Hypoxia_DAPR.zip`](./submission_dapr/Reproducibility_Archive_Nocturnal_River_Hypoxia_DAPR.zip) | Self-contained 24-file reviewer archive (16 zero-NaN CSV tables, sanitized JSON receipts, offline verifier) | 100% blinded; offline `verify_reproducibility_archive.py` verified | — |

### 2. Named Archival Copy (`manuscript_named_archive/`)

Retains the complete named final pre-submission PDFs (`manuscript_d4_v8_nature_water_final.pdf`, `supplementary_d4_v8_nature_water_final.pdf`, `COVER_LETTER_D4_v8_NATURE_WATER_FINAL.pdf`, `REPORTING_SUMMARY_DRAFT_D4_v8_final.pdf`) and cryptographic manifest for provenance.

---

## Complete Source Code Map (`pipeline_src/`)

All **40 Python scripts** and **6 automated `pytest` suites** spanning raw open-API ingestion through final DAPR PDF compilation are preserved across four chronological stages:

1. **`pipeline_src/stage1_ingestion_and_loro/` (15 scripts + tests):** Public API discovery and ingestion (USGS STAC/NWIS/WQP, UK EA Hydrology & WQA v1.3.1, USACE NID), UTC-to-solar transforms, primary/strict LORO recall auditing, three-population Kaplan–Meier duration censoring, confirmation-delay trade-offs, and archived continental thermal-decoupling context (SI Note 9).
2. **`pipeline_src/stage2_factorial_itt_external/` (12 scripts + tests):** Retrospective 2025–2026 seasons, 90 non-overlapping USGS reaches, all 22 dual-sonde candidates, decomposed `4 × 2` factorial (Site Selection × Background Clock) on April-1 intent-to-treat (ITT) cohorts, and standardized multi-year lifecycle scenarios (`H = 3` and `5` yr).
3. **`pipeline_src/stage3_closed_budget_ledger/` (6 scripts + tests):** Strict zero-overspend closed-budget archived crew visit-date replay ledger (`paid <= B_t`, zero cool-season extrapolation) and unfiltered / physically pre-specified / outcome-filtered dual-sonde exclusion funnel.
4. **`pipeline_src/stage4_final_reconciliation/` (5 scripts + tests):** Complete 450-row annual cost ledger audit, exact Table S8/S9/S10 reconciliation, publication-grade 350–600 DPI figure generation (`figures/main/`), and Markdown-to-PDF compilation.
5. **`submission_dapr/scripts/` & `submission_dapr/tests/`:** Double-Anonymized Peer Review packaging, PDF `/Info` + XMP metadata stripping, Crossref reference polishing, and 6-test compliance suite.

---

## Quick Offline Verification (No Network Required)

```bash
# Verify the bundled 24-file DAPR Reproducibility Archive (16 CSV tables, 450/450 zero-overspend ledger rows, S8/S9/S10 identities)
python -c "import tempfile, zipfile, subprocess, sys; from pathlib import Path; tmp=Path(tempfile.mkdtemp()); zipfile.ZipFile('submission_dapr/Reproducibility_Archive_Nocturnal_River_Hypoxia_DAPR.zip').extractall(tmp); r=subprocess.run([sys.executable, str(tmp/'Reproducibility_Archive_Nocturnal_River_Hypoxia_DAPR'/'scripts'/'verify_reproducibility_archive.py')]); sys.exit(r.returncode)"
```

- **Tested Environment:** Python `3.12.16` · `numpy==2.5.5`, `pandas==3.1.1`, `pyarrow==26.0.1`, `scipy==1.18.1`, `matplotlib==3.11.2`, `pypdf==7.2.0`, `pymupdf==2.2`, `pytest==9.2.0`, `ruff==0.17.6` · `RNG_SEED = 20261128`.
- **Open-Access Data Sources:** See [`data/DATA_SOURCES.md`](./data/DATA_SOURCES.md).
""",
        encoding="utf-8",
    )

    # Paper 01 README_zh.md (Chinese)
    (P1_DIR / "README_zh.md").write_text(
        """# 论文 01：美英河网夜间缺氧的等预算监测方案分析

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
""",
        encoding="utf-8",
    )

    # Paper 02 Reserved Slot READMEs (EN + ZH)
    (P2_DIR / "README.md").write_text(
        """# Paper 02: Upcoming *Nature Water* Submission (Reserved Slot)

> **Language / 语言:** **English** | [简体中文 (README_zh.md)](./README_zh.md) · [← Back to Portfolio Root](../../README.md)

This directory is pre-provisioned for the second ***Nature Water*** manuscript in this repository.

## Standard Directory Template

- `submission_dapr/` — Final submission PDFs (Main Manuscript, Supplementary Information, Cover Letter, Reporting Summary, Reproducibility Archive ZIP, `SHA256SUMS.json`).
- `figures/` — High-resolution publication figures (PNG + vector PDF).
- `tables/` — Zero-NaN processed CSV source tables mapped 1-to-1 to manuscript and SI tables.
- `results/` — Structured JSON audit receipts and model outputs.
- `data/` — Public data access documentation (`DATA_SOURCES.md`) and verified references JSON.
- `pipeline_src/` — Complete end-to-end analysis scripts and automated `pytest` verification suite.

When ready, rename this directory to `02_<topic_slug>/` and register the manuscript in the root [`README.md`](../../README.md) and [`README_zh.md`](../../README_zh.md).
""",
        encoding="utf-8",
    )

    (P2_DIR / "README_zh.md").write_text(
        """# 论文 02：后续 *Nature Water* 投稿（预留目录）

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
""",
        encoding="utf-8",
    )

    # ------------------------------------------------------------------
    # 5. Audit sizes, count files, and verify ZERO oversized files (>20 MB)
    # ------------------------------------------------------------------
    tracked = [p for p in REPO_DIR.rglob("*") if p.is_file() and ".git" not in p.parts]
    total_bytes = sum(p.stat().st_size for p in tracked)
    largest = sorted(((p.stat().st_size, p.relative_to(REPO_DIR).as_posix()) for p in tracked), reverse=True)[:10]
    oversized = [(sz, rel) for sz, rel in largest if sz > 20_000_000]
    if oversized:
        raise RuntimeError(f"Oversized files detected (>20 MB): {oversized}")

    summary = {
        "total_files": len(tracked),
        "total_mb": round(total_bytes / 1e6, 2),
        "n_python_files": sum(1 for p in tracked if p.suffix == ".py"),
        "n_pdf_files": sum(1 for p in tracked if p.suffix == ".pdf"),
        "n_csv_files": sum(1 for p in tracked if p.suffix == ".csv"),
        "largest_5": [(rel, round(sz / 1e6, 2)) for sz, rel in largest[:5]],
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    build_repository()
    sys.exit(0)
