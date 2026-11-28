# Paper 01: Equal-Budget Monitoring Protocols for Nocturnal River Hypoxia Across U.S. and English Networks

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
