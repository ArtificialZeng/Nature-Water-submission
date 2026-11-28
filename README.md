# Nature Water Submissions Portfolio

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
