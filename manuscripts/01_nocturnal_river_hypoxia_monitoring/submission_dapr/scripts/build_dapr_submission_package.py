"""Build the clean Double-Anonymized Peer Review (DAPR) Nature Water submission package.

STRICT GUARDRAILS:
- Read-only access to ALL 5 prior directories (v5, v6, v7, v8, and d4_v8_presubmission_package_20261128).
- ZERO scientific, numerical, table-cell, or figure alterations.
- Full compliance with Nature Water Analysis guidelines + Nature Portfolio DAPR checklist
  (np-double-anon-peer-review.pdf) + Nature Water Cover Letter policy.
- Strips ALL PDF /Info and XMP metadata from every blinded PDF.
"""
from __future__ import annotations

import base64
import hashlib
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import pymupdf
from pypdf import PdfReader

V5_DIR = Path(r"D:\AI_Science\antigravity\d4_boost_nocturnal_river_hypoxia_20261125")
V6_DIR = Path(r"D:\AI_Science\antigravity\d4_v6_nature_water_20261128")
V7_DIR = Path(r"D:\AI_Science\antigravity\d4_v7_nature_water_20261128")
V8_DIR = Path(r"D:\AI_Science\antigravity\d4_v8_nature_water_20261128")
PRESUB_DIR = Path(r"D:\AI_Science\antigravity\d4_v8_presubmission_package_20261128")
DAPR_ROOT = Path(r"D:\AI_Science\antigravity\d4_natwater_dapr_submission_20261128")
EDGE_EXE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")

PINNED_PRIOR_SHAS: dict[str, tuple[Path, str]] = {
    "v5_manuscript_pdf": (
        V5_DIR / "manuscript_d4_boost.pdf",
        "fa232d98697dd01054a985aca99cd2c76f8834500f48ebdc72ac092c388fe7fe",
    ),
    "v6_manuscript_pdf": (
        V6_DIR / "manuscript_d4_v6_nature_water.pdf",
        "c40aebf1f375108132d155e1ff8dd74ecc40afcd17b29ce3bc05fbcd9a27e372",
    ),
    "v7_manuscript_pdf": (
        V7_DIR / "manuscript_d4_v7_nature_water.pdf",
        "8e7f2609a79b8c00a855d2b94d41f24e31914cb30634f71bc6b1a657f35b66b5",
    ),
    "v8_manuscript_pdf": (
        V8_DIR / "manuscript_d4_v8_nature_water.pdf",
        "2ea80801435e1227418359abf982b55f0ba0931371cf136186191883d71f6a04",
    ),
    "v8_supplementary_pdf": (
        V8_DIR / "supplementary_d4_v8_nature_water.pdf",
        "82a67477687ca0a4c6653c7f6f47f9163237fa01928327fba207214606c3bd95",
    ),
    "v8_sha256sums_json": (
        V8_DIR / "SHA256SUMS.json",
        "ede9280f41ec1c260c7bdcee6000643a487d09effa46bc3fcc2f8775a266e3e2",
    ),
    "presub_manuscript_pdf": (
        PRESUB_DIR / "manuscript_d4_v8_nature_water_final.pdf",
        "1e38d9b7bcd6c90deb04ec360d8b4a4ad2fe8d4c71a31d5ef4b2b5f3bd1c1b06",
    ),
    "presub_supplementary_pdf": (
        PRESUB_DIR / "supplementary_d4_v8_nature_water_final.pdf",
        "47a22be4e50382be26a5f7f570bb6f50be3c983bd6e6cf969122e2fa04791035",
    ),
    "presub_cover_letter_pdf": (
        PRESUB_DIR / "COVER_LETTER_D4_v8_NATURE_WATER_FINAL.pdf",
        "e8f9253b50f4a7a1f850047e3a36f2b62458e375690d499b9879fb50d883f3c3",
    ),
    "presub_sha256sums_json": (
        PRESUB_DIR / "SHA256SUMS.json",
        "ab950ec3613efcbacab2b6502c4e9a58198ff0e6bb1cfa11a3f6146ce5ef3cf9",
    ),
}

SOLE_AUTHOR_VERBATIM = (
    "Zijian Zeng, Institute of Computer Science and Digital Innovation, "
    "UCSI University, Kuala Lumpur, 56000, MALAYSIA; "
    "zijianzeng@foxmail.com; 1002266693@ucsiuniversity.edu.my"
)

# Clean public-facing filenames (ZERO internal version codes or author PII)
MS_PDF_NAME = "Manuscript_Nocturnal_River_Hypoxia_DAPR.pdf"
SI_PDF_NAME = "Supplementary_Information_Nocturnal_River_Hypoxia_DAPR.pdf"
CL_PDF_NAME = "Cover_Letter_NatureWater_EditorOnly.pdf"
RS_PDF_NAME = "Reporting_Summary_DAPR_Draft.pdf"
ZIP_ROOT_NAME = "Reproducibility_Archive_Nocturnal_River_Hypoxia_DAPR"
ZIP_FILENAME = f"{ZIP_ROOT_NAME}.zip"
ZIP_DT = (2026, 11, 28, 0, 0, 0)

TABLE_RENAME_MAP: dict[str, str] = {
    "table1_nw_v8_loro_cross_network.csv": "table1_loro_cross_network.csv",
    "table2_nw_v8_robustness_and_validation.csv": "table2_robustness_and_validation.csv",
    "table3_nw_v8_factorial_itt.csv": "table3_factorial_itt.csv",
    "table_s1_v8_station_coverage_attrition.csv": "table_s1_station_coverage_attrition.csv",
    "table_s2_v8_coverage_by_cadence_month.csv": "table_s2_coverage_by_cadence_month.csv",
    "table_s3_v8_wqp_metadata_audit.csv": "table_s3_wqp_metadata_audit.csv",
    "table_s4_v8_dual_sonde_exclusion_funnel.csv": "table_s4_dual_sonde_exclusion_funnel.csv",
    "table_s5_v8_dual_sonde_unfiltered_vs_filtered.csv": "table_s5_dual_sonde_unfiltered_vs_filtered.csv",
    "table_s6_v8_archived_visit_replay_summary.csv": "table_s6_archived_visit_replay_summary.csv",
    "table_s7_v8_censoring_km_duration.csv": "table_s7_censoring_km_duration.csv",
    "table_s8_v8_itt_reconciliation_and_freeze.csv": "table_s8_itt_reconciliation_and_freeze.csv",
    "table_s9_v8_factorial_contrasts_and_itt_sensitivity.csv": "table_s9_factorial_contrasts_and_itt_sensitivity.csv",
    "table_s10_v8_unified_lifecycle_budgets.csv": "table_s10_unified_lifecycle_budgets.csv",
    "table_s11_v8_external_validation.csv": "table_s11_external_validation.csv",
    "table_s12_v8_archived_thermal_decoupling.csv": "table_s12_archived_thermal_decoupling.csv",
    "table_v8_full_annual_cost_ledger.csv": "table_full_annual_cost_ledger.csv",
}

CLEAN_REFERENCES_MD = """## References

1. Odum, H. T. Primary Production in Flowing Waters. *Limnology and Oceanography* **1**, 102–117 (1956). https://doi.org/10.4319/lo.1956.1.2.0102
2. Bernhardt, E. S. et al. The metabolic regimes of flowing waters. *Limnology and Oceanography* **63**, S99–S118 (2018). https://doi.org/10.1002/lno.10726
3. Battin, T. J. et al. River ecosystem metabolism and carbon biogeochemistry in a changing world. *Nature* **613**, 449–459 (2023). https://doi.org/10.1038/s41586-022-05500-8
4. Benson, B. B. & Krause, D. The concentration and isotopic fractionation of oxygen dissolved in freshwater and seawater in equilibrium with the atmosphere. *Limnology and Oceanography* **29**, 620–632 (1984). https://doi.org/10.4319/lo.1984.29.3.0620
5. Pörtner, H.-O. Oxygen- and capacity-limitation of thermal tolerance: a matrix for integrating climate-related stressor effects in marine ecosystems. *Journal of Experimental Biology* **213**, 881–893 (2010). https://doi.org/10.1242/jeb.037523
6. van Vliet, M. T. H. et al. Global river water quality under climate change and hydroclimatic extremes. *Nature Reviews Earth & Environment* **4**, 687–702 (2023). https://doi.org/10.1038/s43017-023-00472-3
7. Zhi, W., Klingler, C., Liu, J. & Li, L. Widespread deoxygenation in warming rivers. *Nature Climate Change* **13**, 1105–1113 (2023). https://doi.org/10.1038/s41558-023-01793-3
8. Graham, D. J., Bierkens, M. F. P., Jones, E. R., Sutanudjaja, E. H. & van Vliet, M. T. H. Climate change drives low dissolved oxygen and increased hypoxia rates in rivers worldwide. *Nature Climate Change* **15**, 1348–1354 (2025). https://doi.org/10.1038/s41558-025-02483-y
9. Zhou, Y. et al. Widespread deoxygenation of freshwater ecosystems regularly reversed by nutrient management. *Nature Geoscience* **19**, 922–930 (2026). https://doi.org/10.1038/s41561-026-02024-y
10. Appling, A. P. et al. The metabolic regimes of 356 rivers in the United States. *Scientific Data* **5**, 180292 (2018). https://doi.org/10.1038/sdata.2018.292
11. Blaszczak, J. R. et al. Extent, patterns, and drivers of hypoxia in the world's streams and rivers. *Limnology and Oceanography Letters* **8**, 453–463 (2023). https://doi.org/10.1002/lol2.10297
12. Elfferich, I. et al. Interpretation of river water quality data is strongly controlled by measurement time and frequency. *Science of The Total Environment* **954**, 176626 (2024). https://doi.org/10.1016/j.scitotenv.2024.176626
13. Ontario Ministry of Natural Resources and Forestry. Aquatic Ecosystem Assessments for Rivers. Government of Ontario (2023). https://www.ontario.ca/page/aquatic-ecosystem-assessments-rivers
14. Wagner, R. J., Boulger, R. W., Oblinger, C. J. & Smith, B. A. Guidelines and standard procedures for continuous water-quality monitors: Station operation, record computation, and data reporting. *U.S. Geological Survey Techniques and Methods* 1-D3 (2006). https://doi.org/10.3133/tm1D3
15. Rounds, S. A., Wilde, F. D. & Ritz, G. F. Chapter A6.2. Dissolved oxygen (ver. 4.0): U.S. Geological Survey Techniques of Water-Resources Investigations, book 9. *U.S. Geological Survey Techniques and Methods* (2020). https://doi.org/10.3133/tm9A6.2
16. Kaplan, E. L. & Meier, P. Nonparametric Estimation from Incomplete Observations. *Journal of the American Statistical Association* **53**, 457–481 (1958). https://doi.org/10.1080/01621459.1958.10501452
17. Cameron, A. C. & Miller, D. L. A Practitioner’s Guide to Cluster-Robust Inference. *Journal of Human Resources* **50**, 317–372 (2015). https://doi.org/10.3368/jhr.50.2.317
18. Iqbal, M. *An Introduction to Solar Radiation* (Academic Press, 1983). https://doi.org/10.1016/B978-0-12-373750-2.X5001-0
"""


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_prior_versions_untouched() -> dict[str, dict[str, object]]:
    checks: dict[str, dict[str, object]] = {}
    for key, (path, expected) in PINNED_PRIOR_SHAS.items():
        if not path.exists():
            raise FileNotFoundError(f"Pinned prior artifact missing: {path}")
        actual = sha256_file(path)
        if actual != expected:
            raise RuntimeError(f"IMMUTABILITY VIOLATION for {key} ({path}): {actual} != {expected}")
        checks[key] = {
            "path": str(path),
            "bytes": path.stat().st_size,
            "sha256": actual,
            "matches_exact_pinned_sha": True,
        }
    return checks


def ensure_official_reference_forms() -> dict[str, dict[str, object]]:
    """Copy official Reporting Summary form read-only alongside the downloaded DAPR checklist."""
    ref_dir = DAPR_ROOT / "official_reference_forms"
    ref_dir.mkdir(parents=True, exist_ok=True)
    src_rs = PRESUB_DIR / "official_reference_forms" / "nr-reporting-summary-flat.pdf"
    dst_rs = ref_dir / "nr-reporting-summary-flat.pdf"
    if not dst_rs.exists() or sha256_file(dst_rs) != sha256_file(src_rs):
        shutil.copy2(src_rs, dst_rs)
    dapr_pdf = ref_dir / "np-double-anon-peer-review.pdf"
    if not dapr_pdf.exists():
        raise FileNotFoundError(f"Missing official DAPR guidelines PDF: {dapr_pdf}")
    out: dict[str, dict[str, object]] = {}
    for key, p, exp_pages in [
        ("nr_reporting_summary", dst_rs, 7),
        ("np_double_anon_peer_review", dapr_pdf, 1),
    ]:
        reader = PdfReader(str(p))
        if len(reader.pages) != exp_pages:
            raise RuntimeError(f"Unexpected page count in {p.name}: {len(reader.pages)} != {exp_pages}")
        out[key] = {
            "rel_path": p.relative_to(DAPR_ROOT).as_posix(),
            "pages": len(reader.pages),
            "bytes": p.stat().st_size,
            "sha256": sha256_file(p),
        }
    return out


def _sanitize_json_obj(obj: Any) -> Any:
    """Recursively sanitize local paths and internal version key prefixes while keeping all numeric values untouched."""
    if isinstance(obj, dict):
        new_d: dict[str, Any] = {}
        for k, v in obj.items():
            clean_k = str(k)
            clean_k = re.sub(r"\bv[5678]_preserved_", "archived_", clean_k)
            clean_k = re.sub(r"\bv[5678]_", "", clean_k)
            clean_k = clean_k.replace("_v8", "").replace("_v7", "").replace("_v6", "").replace("_v5", "")
            clean_k = clean_k.replace("d4_v8", "study").replace("D4_v8", "study")
            new_d[clean_k] = _sanitize_json_obj(v)
        return new_d
    if isinstance(obj, list):
        return [_sanitize_json_obj(x) for x in obj]
    if isinstance(obj, str):
        s = obj
        # Strip any local Windows drive/workspace path references
        if re.search(r"[A-Za-z]:\\|AI_Science", s):
            fname = Path(s).name
            fname = TABLE_RENAME_MAP.get(fname, fname)
            fname = re.sub(r"(^|_)v[5678]_", r"\1", fname).replace("_v8", "")
            return f"tables/{fname}" if fname.endswith(".csv") else fname
        for old_fn, new_fn in TABLE_RENAME_MAP.items():
            s = s.replace(old_fn, new_fn)
        s = re.sub(r"\bD4[_\s-]*v[5678]\b", "study", s, flags=re.IGNORECASE)
        s = re.sub(r"\bin v[5678]\b", "in an independent-seed sensitivity check", s, flags=re.IGNORECASE)
        s = re.sub(r"\bv[5678]\b", "baseline", s, flags=re.IGNORECASE)
        return s
    return obj


def _build_archive_verification_script() -> str:
    return '''"""Standalone offline verification script for the DAPR Reproducibility Archive.

Run from inside the unpacked archive root directory:
    python scripts/verify_reproducibility_archive.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_all() -> None:
    # 1. Verify SHA256SUMS_ARCHIVE.json cryptographic integrity
    manifest = json.loads((ROOT / "SHA256SUMS_ARCHIVE.json").read_text(encoding="utf-8"))
    for rel, info in manifest["files"].items():
        fp = ROOT / rel
        assert fp.exists(), f"Missing archived file: {rel}"
        assert sha256_file(fp) == info["sha256"], f"Checksum mismatch: {rel}"

    # 2. Verify all 16 CSV source tables are zero-NaN
    csv_files = sorted((ROOT / "tables").glob("*.csv"))
    assert len(csv_files) == 16, f"Expected 16 CSV tables, found {len(csv_files)}"
    for fp in csv_files:
        df = pd.read_csv(fp)
        assert int(df.isna().sum().sum()) == 0, f"NaN values detected in {fp.name}"

    # 3. Verify strict zero-overspend closure across all 450 rows of the annual cost ledger
    led = pd.read_csv(ROOT / "tables" / "table_full_annual_cost_ledger.csv")
    assert len(led) == 450
    for r in led.itertuples(index=False):
        decomp = r.capital_amort_dayeq + r.maintenance_cal_dayeq + r.consumables_qa_dayeq
        assert abs(decomp - r.n_sonde_years_int * r.k_annual_dayeq) <= 1e-3
        tot_calc = decomp + r.startup_screening_dayeq + r.bg_grabs_cost_dayeq
        assert abs(tot_calc - r.paid_budget_dayeq) <= 1e-2
        assert r.paid_budget_dayeq <= r.realized_budget_dayeq + 1e-6
        assert bool(r.zero_overspend_ok) is True
        assert bool(r.exact_zero_remainder) == (abs(r.realized_budget_dayeq - r.paid_budget_dayeq) <= 1e-6)

    us_p = led[
        (led["network"] == "USGS")
        & (led["accounting_mode"] == "strict_observed_existing_archive_H5")
        & (led["strategy_key"] == "simple_history_sondes__agency")
    ].set_index("year")
    assert (int(us_p.loc["2022", "n_sonde_years_int"]), int(us_p.loc["2022", "n_sites_with_prior_wqp"]), int(us_p.loc["2022", "n_sites_no_prior_wqp"])) == (6, 48, 4)
    assert (int(us_p.loc["2023", "n_sonde_years_int"]), int(us_p.loc["2023", "n_sites_with_prior_wqp"]), int(us_p.loc["2023", "n_sites_no_prior_wqp"])) == (3, 35, 2)
    assert (int(us_p.loc["2022-2023 (Pooled)", "n_sonde_years_int"]), int(us_p.loc["2022-2023 (Pooled)", "n_bg_grabs_int"])) == (9, 43)

    us_st = led[
        (led["network"] == "USGS")
        & (led["accounting_mode"] == "amortized_startup_5yr")
        & (led["strategy_key"] == "simple_history_sondes__agency")
    ].set_index("year")
    assert abs(float(us_st.loc["2022", "startup_screening_dayeq"]) - 54.8) < 1e-6
    assert abs(float(us_st.loc["2023", "startup_screening_dayeq"]) - 38.0) < 1e-6
    assert abs(float(us_st.loc["2022-2023 (Pooled)", "startup_screening_dayeq"]) - 92.8) < 1e-6

    # 4. Verify April-1 ITT exact identity (406 = 398 + 1 + 7 U.S.; 133 = 124 + 3 + 6 England)
    rec = pd.read_csv(ROOT / "tables" / "table_s8_itt_reconciliation_and_freeze.csv")
    for r in rec.itertuples(index=False):
        assert r.enrolled_april1_itt == r.nested_ge60_complete_case + r.partial_1_59_days + r.dark_0_days

    # 5. Verify Table S9 exact K40 reconciliation and Factor A vs Factor B Delta-Cov separation
    s9 = pd.read_csv(ROOT / "tables" / "table_s9_factorial_contrasts_and_itt_sensitivity.csv")
    k40 = s9[s9["cohort_or_scenario"].str.contains(r"Cost Band \\(K40")]
    assert len(k40) == 4
    us_fa = k40[(k40["network"].str.startswith("United")) & (k40["factor"].str.startswith("Factor A"))].iloc[0]
    us_fb = k40[(k40["network"].str.startswith("United")) & (k40["factor"].str.startswith("Factor B"))].iloc[0]
    uk_fa = k40[(k40["network"].str.startswith("England")) & (k40["factor"].str.startswith("Factor A"))].iloc[0]
    uk_fb = k40[(k40["network"].str.startswith("England")) & (k40["factor"].str.startswith("Factor B"))].iloc[0]
    assert (float(us_fa["rate_a"]), float(us_fa["rate_ref"]), float(us_fa["cov_diff_pp"])) == (41.14, 13.82, 0.01)
    assert (float(us_fb["cov_diff_pp"]), float(us_fb["cov_basin_ci95_lo"])) == (7.62, 4.44)
    assert (float(uk_fa["rate_a"]), float(uk_fa["rate_ref"]), float(uk_fa["basin_ci95_lo"]), float(uk_fa["cov_diff_pp"])) == (29.40, 11.28, -0.02, 5.14)
    assert (float(uk_fb["cov_diff_pp"]), float(uk_fb["cov_basin_ci95_lo"])) == (4.64, -1.66)

    # 6. Verify Table S10 explicit per-arm actual denominators
    s10 = pd.read_csv(ROOT / "tables" / "table_s10_unified_lifecycle_budgets.csv")
    am = s10[s10["accounting_view"].str.startswith("Amortized")]
    assert (am[am["protocol"].str.startswith("random_")]["arm_per_site_denominator_dayeq"] == 24.0).all()
    assert (am[(am["horizon"] == "H3") & (~am["protocol"].str.startswith("random_"))]["arm_per_site_denominator_dayeq"] == 28.0).all()
    assert (am[(am["horizon"] == "H5") & (~am["protocol"].str.startswith("random_"))]["arm_per_site_denominator_dayeq"] == 26.4).all()

    print(f"OK: Verified {len(manifest['files'])} files, 16 zero-NaN CSV tables, 450/450 zero-overspend ledger rows, and S8/S9/S10 identities.")


if __name__ == "__main__":
    verify_all()
'''


def _build_archive_pytest() -> str:
    return '''"""Automated pytest checks for the standalone DAPR Reproducibility Archive."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from verify_reproducibility_archive import verify_all


def test_reproducibility_archive_complete_integrity() -> None:
    verify_all()
'''


def build_anonymized_reproducibility_zip() -> dict[str, object]:
    """Build a 100% anonymized, clean-named, self-contained reviewer reproducibility ZIP."""
    src_pkg = V8_DIR / "reviewer_reproducibility_package"
    staged_base = DAPR_ROOT / "reproducibility_archive_staged"
    staged_dir = staged_base / ZIP_ROOT_NAME

    if staged_base.exists():
        shutil.rmtree(staged_base)
    for sub in ("tables", "results", "data", "scripts", "tests"):
        (staged_dir / sub).mkdir(parents=True, exist_ok=True)

    # 1. Copy & rename all 16 zero-NaN CSV tables (ZERO numeric changes!)
    for old_name, new_name in sorted(TABLE_RENAME_MAP.items()):
        src_csv = src_pkg / "tables" / old_name
        dst_csv = staged_dir / "tables" / new_name
        if new_name == "table_s3_wqp_metadata_audit.csv":
            txt = src_csv.read_text(encoding="utf-8").replace(
                "Raw IV WQP cache (unfiltered v4 parity)",
                "Raw IV WQP cache (unfiltered raw baseline)",
            )
            dst_csv.write_text(txt, encoding="utf-8")
        elif new_name == "table_s4_dual_sonde_exclusion_funnel.csv":
            txt = src_csv.read_text(encoding="utf-8").replace(
                "pass_v6_outcome_filter",
                "pass_outcome_filter",
            )
            dst_csv.write_text(txt, encoding="utf-8")
        else:
            shutil.copy2(src_csv, dst_csv)

    # 2. Sanitize JSON audit receipts (strip local Windows paths & internal version prefixes; preserve ALL numbers)
    for old_j, new_j in [
        ("01_v8_closed_budget_audit.json", "closed_budget_audit.json"),
        ("02_v8_reconciled_itt_and_kband.json", "reconciled_itt_and_kband.json"),
    ]:
        raw = json.loads((src_pkg / "results" / old_j).read_text(encoding="utf-8"))
        clean = _sanitize_json_obj(raw)
        (staged_dir / "results" / new_j).write_text(json.dumps(clean, indent=2) + "\n", encoding="utf-8")

    # 3. Copy Crossref bibliography JSON with clean filename
    shutil.copy2(
        src_pkg / "data" / "verified_references_v8.json",
        staged_dir / "data" / "verified_references.json",
    )

    # 4. Write standalone offline verification script & pytest suite
    (staged_dir / "scripts" / "verify_reproducibility_archive.py").write_text(
        _build_archive_verification_script(), encoding="utf-8"
    )
    (staged_dir / "tests" / "test_archive_verification.py").write_text(
        _build_archive_pytest(), encoding="utf-8"
    )

    # 5. Write anonymized REPRODUCIBILITY.md & README.md
    repro_md = """# Reproducibility & Verification Guide (Double-Anonymized Peer Review Archive)

## 1. Software Environment

- **Python:** `3.12.16`
- **Core Packages:** `numpy==2.5.5`, `pandas==3.1.1`, `pyarrow==26.0.1`, `scipy==1.18.1`, `matplotlib==3.11.2`, `pytest==9.2.0`
- **Deterministic Random Seed:** `RNG_SEED = 20261128`

## 2. Public Government Data Sources (Open Access, No Restricted Agreements)

1. **USGS Water Data STAC Continuous DO (`00300`):** `https://api.waterdata.usgs.gov/stac-files/continuous/`
2. **USGS NWIS Instantaneous Values & OGC API:** `https://waterservices.usgs.gov/nwis/iv/`, `https://api.waterdata.usgs.gov/ogcapi/v0/`
3. **U.S. Water Quality Portal (`resultPhysChem`):** `https://www.waterqualitydata.us/`
4. **UK Environment Agency Hydrology API:** `https://environment.data.gov.uk/hydrology/id/stations`
5. **UK EA Water Quality Archive API v1.3.1:** `https://environment.data.gov.uk/water-quality/`

## 3. Standalone Offline Verification Commands (No Network Access Required)

From inside `Reproducibility_Archive_Nocturnal_River_Hypoxia_DAPR/`:

```bash
# 1. Run complete cryptographic, ledger-closure, and cross-table verification
python scripts/verify_reproducibility_archive.py

# 2. Or execute via pytest
pytest -q
```
"""
    (staged_dir / "REPRODUCIBILITY.md").write_text(repro_md, encoding="utf-8")

    # Build file list before writing README.md
    prelim_rels = sorted(
        p.relative_to(staged_dir).as_posix() for p in staged_dir.rglob("*") if p.is_file()
    )
    all_content_rels = sorted([*prelim_rels, "README.md"])
    file_bullets = "\n".join(
        f"- `{ZIP_ROOT_NAME}/{rel}`" for rel in [*all_content_rels, "SHA256SUMS_ARCHIVE.json"]
    )

    readme_md = f"""# Reviewer Reproducibility Archive — Equal-Budget Monitoring Protocols for Nocturnal River Hypoxia

**Peer-Review Mode:** Prepared strictly for **Double-Anonymized Peer Review (DAPR)** (all author names, affiliations, local paths, and file metadata removed).  
**Archive Root Directory:** `{ZIP_ROOT_NAME}/`  
**Archive File:** `{ZIP_FILENAME}`

This self-contained archive accompanies the manuscript *"Equal-budget monitoring protocols for nocturnal river hypoxia across U.S. and English networks"* (*Nature Water*, Analysis) for editorial and peer-review verification. All 16 zero-NaN source CSV tables map 1-to-1 to Main Tables 1–3, Supplementary Tables S1–S12, and the complete 450-row annual closed-budget cost ledger. Full end-to-end public-API ingestion and analysis code will be deposited in a permanent open Zenodo repository with a persistent DOI upon acceptance.

## Directory Overview

- `README.md` — This anonymized reviewer guide.
- `REPRODUCIBILITY.md` — Software environment (`Python 3.12.16`, `RNG_SEED = 20261128`), public government data URLs, and offline verification commands.
- `tables/` — All 16 zero-NaN CSV source tables aligned 1-to-1 with Main Tables 1–3, Supplementary Tables S1–S12, and the complete 450-row annual cost ledger (`tables/table_full_annual_cost_ledger.csv`).
- `results/` — Structured JSON audit receipts (`results/closed_budget_audit.json`, `results/reconciled_itt_and_kband.json`).
- `data/` — Crossref-verified bibliography metadata (`data/verified_references.json`).
- `scripts/` and `tests/` — Standalone offline Python & `pytest` verification suite validating checksums, zero-NaN tables, 450/450 zero-overspend budget closure, April-1 ITT reconciliation, Table S9 K40 & Factor A/B `ΔCov` separation, and Table S10 per-arm denominators.
- `SHA256SUMS_ARCHIVE.json` — SHA-256 cryptographic manifest of all {len(all_content_rels)} content files.

## Complete File List ({len(all_content_rels) + 1} Files)

{file_bullets}
"""
    (staged_dir / "README.md").write_text(readme_md, encoding="utf-8")

    # 6. Write SHA256SUMS_ARCHIVE.json
    pkg_hashed: dict[str, dict[str, object]] = {}
    for rel in all_content_rels:
        fp = staged_dir / rel
        pkg_hashed[rel] = {"bytes": fp.stat().st_size, "sha256": sha256_file(fp)}

    archive_manifest = {
        "generated_utc": datetime.now(UTC).isoformat(),
        "peer_review_mode": "Double-Anonymized Peer Review (DAPR)",
        "root_folder": ZIP_ROOT_NAME,
        "n_files_hashed": len(pkg_hashed),
        "files": pkg_hashed,
    }
    (staged_dir / "SHA256SUMS_ARCHIVE.json").write_text(
        json.dumps(archive_manifest, indent=2) + "\n", encoding="utf-8"
    )

    # 7. Create deterministic ZIP & test clean unpack + offline script execution
    zip_path = DAPR_ROOT / ZIP_FILENAME
    all_zip_rels = sorted([*all_content_rels, "SHA256SUMS_ARCHIVE.json"])
    with zipfile.ZipFile(zip_path, mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for rel in all_zip_rels:
            src_fp = staged_dir / rel
            zi = zipfile.ZipInfo(filename=f"{ZIP_ROOT_NAME}/{rel}", date_time=ZIP_DT)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o100644 << 16
            zf.writestr(zi, src_fp.read_bytes())

    with tempfile.TemporaryDirectory(prefix="dapr_zip_test_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        with zipfile.ZipFile(zip_path, mode="r") as zf:
            zf.extractall(tmp_path)
        top = sorted(p.name for p in tmp_path.iterdir())
        if top != [ZIP_ROOT_NAME]:
            raise RuntimeError(f"ZIP did not unpack to single root folder: {top}")
        unpacked_root = tmp_path / ZIP_ROOT_NAME
        res = subprocess.run(
            [sys.executable, str(unpacked_root / "scripts" / "verify_reproducibility_archive.py")],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode != 0:
            raise RuntimeError(f"Unpacked archive verification failed:\n{res.stdout}\n{res.stderr}")
        print(f"[DONE] Unpacked ZIP self-check: {res.stdout.strip()}", flush=True)

    return {
        "zip_path": str(zip_path),
        "zip_filename": ZIP_FILENAME,
        "zip_root": ZIP_ROOT_NAME,
        "zip_bytes": zip_path.stat().st_size,
        "zip_sha256": sha256_file(zip_path),
        "n_total_files_in_zip": len(all_zip_rels),
        "n_hashed_content_files": len(all_content_rels),
        "all_zip_rels": all_zip_rels,
    }


def _replace_table_names(text: str) -> str:
    for old_fn, new_fn in TABLE_RENAME_MAP.items():
        text = text.replace(old_fn, new_fn)
    return text


def write_dapr_markdown_documents(zip_info: dict[str, object]) -> None:
    """Create the four spotless DAPR submission Markdown files strictly read-only from frozen v8/presub sources."""
    # ------------------------------------------------------------------
    # 1. Manuscript_Nocturnal_River_Hypoxia_DAPR.md (100% Double-Anonymized)
    # ------------------------------------------------------------------
    ms_src = (PRESUB_DIR / "manuscript_d4_v8_nature_water_final.md").read_text(encoding="utf-8")

    # Strip author block (lines between H1 title and first '---')
    author_block_pat = (
        "\n**Zijian Zeng**  \n"
        "Institute of Computer Science and Digital Innovation, UCSI University, Kuala Lumpur, 56000, MALAYSIA  \n"
        "zijianzeng@foxmail.com; 1002266693@ucsiuniversity.edu.my\n"
    )
    if author_block_pat not in ms_src:
        raise RuntimeError("Could not locate exact author block in source manuscript!")
    ms = ms_src.replace(author_block_pat, "", 1)

    # Clean table filenames and archive path references in body & table notes
    ms = ms.replace(
        "`reviewer_reproducibility_package/tables/table_v8_full_annual_cost_ledger.csv`",
        "`tables/table_full_annual_cost_ledger.csv`",
    )
    ms = _replace_table_names(ms)

    # Split right before Data availability so everything from Title through end of Methods prose stays 100% intact,
    # then append clean Methods subsection on AI-assisted tools, clean end-matter (NO Author contributions / Acknowledgements),
    # minimal DAPR Competing interests, clean Reporting Summary, and Crossref-polished 18 References!
    head_through_methods, _tail = ms.split("\n---\n\n## Data availability", 1)

    end_matter = f"""
### Use of AI-assisted tools

AI-assisted coding, statistical engineering, and editorial tools assisted in constructing Python analysis scripts, automated verification tests, closed-budget ledgers, and manuscript text. Automated checks verify arithmetic budget closure, code linting, and data-to-text consistency; all scientific claims, analytical specifications, and reported findings were verified by the authors, who retain full scientific accountability.

---

## Data availability

All primary and validation datasets are publicly available without restriction from USGS Water Data STAC (`api.waterdata.usgs.gov/stac-files/continuous/`), USGS NWIS Instantaneous Values and OGC API (`waterservices.usgs.gov/nwis/iv/`, `api.waterdata.usgs.gov/ogcapi/v0/`), U.S. Water Quality Portal (`waterqualitydata.us`), UK Environment Agency Hydrology API (`environment.data.gov.uk/hydrology/id/stations`), and UK EA Water Quality Archive API v1.3.1 (`environment.data.gov.uk/water-quality/`). All 16 processed zero-NaN source CSV tables (including the complete 450-row annual cost ledger `tables/table_full_annual_cost_ledger.csv`), structured JSON audit receipts (`results/`), and cryptographic checksums (`SHA256SUMS_ARCHIVE.json`) are bundled in the anonymized companion archive `{ZIP_FILENAME}` for editorial and peer-review inspection (with permanent public Zenodo DOI deposition scheduled upon acceptance).

## Code availability

Standalone offline Python and `pytest` verification scripts validating archive integrity, zero-overspend budget closure, April-1 ITT reconciliation, and factorial table identities (`scripts/verify_reproducibility_archive.py`, `tests/test_archive_verification.py`, documented in `README.md` and `REPRODUCIBILITY.md`) are included in the anonymized companion archive `{ZIP_FILENAME}` for editorial and peer-review verification. The complete end-to-end public-API ingestion, analysis, and figure-generation codebase will be deposited in an open Zenodo repository with a permanent DOI upon acceptance.

## Competing interests

The authors declare no competing interests.

## Reporting Summary

Further information on research design is available in the Nature Portfolio Reporting Summary linked to this article (an anonymized draft prepared under Double-Anonymized Peer Review guidelines accompanies this initial submission as `{RS_PDF_NAME}`; the official Nature Portfolio fillable form will be completed upon invitation to peer review).

---

{CLEAN_REFERENCES_MD}"""

    ms_dapr = head_through_methods.rstrip() + "\n" + end_matter
    (DAPR_ROOT / "Manuscript_Nocturnal_River_Hypoxia_DAPR.md").write_text(ms_dapr, encoding="utf-8")

    # ------------------------------------------------------------------
    # 2. Supplementary_Information_Nocturnal_River_Hypoxia_DAPR.md (100% Double-Anonymized)
    # ------------------------------------------------------------------
    si_src = (PRESUB_DIR / "supplementary_d4_v8_nature_water_final.md").read_text(encoding="utf-8")
    if author_block_pat not in si_src:
        raise RuntimeError("Could not locate exact author block in source SI!")
    si = si_src.replace(author_block_pat, "", 1)

    # Fix internal version strings without altering ANY empirical numbers
    si = si.replace(
        "Self-Contained Reviewer Reproducibility Package (`reviewer_reproducibility_package/`)",
        f"Self-Contained Anonymized Reviewer Reproducibility Archive (`{ZIP_FILENAME}`)",
    )
    si = si.replace(
        "Raw IV WQP cache (unfiltered v4 parity)",
        "Raw IV WQP cache (unfiltered raw baseline)",
    )
    si = si.replace(
        "copied verbatim into `reviewer_reproducibility_package/tables/table_v8_full_annual_cost_ledger.csv`",
        f"archived in `{ZIP_FILENAME}` as `tables/table_full_annual_cost_ledger.csv`",
    )
    si = si.replace(
        "and `reviewer_reproducibility_package/tables/table_v8_full_annual_cost_ledger.csv`",
        f"inside `{ZIP_FILENAME}`",
    )

    old_note6_intro = (
        "Table S9 reconciles two minor-revision audit items cleanly while keeping all core primary numbers 100% unchanged:\n"
        "1. **Unambiguous separation of targeting `ΔCov` (Factor A) vs. background-clock `ΔCov` (Factor B) across all $K = 24\\text{–}60$ cost bands:** Every $K$ level prints **two explicitly labeled rows**—`Factor A (Agency clock fixed): simple_history_vs_random` (targeting `ΔCov = +0.01 pp` U.S. / `+5.14 pp` England at `K40`) and `Factor B (30m after SR - Agency clk, fixed Simple Hist.): within_simple_history_20pct` (clock `ΔCov = +7.62 pp` U.S. [Basin `+4.44, +10.80`] and `+4.64 pp` England [BY `+1.16, +8.12`; conservative Basin `-1.66, +10.94` spanning zero]).\n"
        "2. **Exact England `K40` reconciliation with Main Table 3:** The $K = 24\\text{–}60$ sensitivity band is unified onto the exact central primary sequential RNG ranking stream (`K40 [Central Primary]` reproduces Main Table 3 identically to `< 1e-6`: U.S. `41.14 vs 13.82`, Basin CI `[+12.38, +42.27]`; England `29.40 vs 11.28`, Basin CI `[-0.02, +36.26]`). In `v7`, running an independent fresh-seed 50-draw MC ranking sample for England yielded `29.83 vs 11.14` (Basin CI `[+0.91, +36.48]`), underscoring slight MC ranking sensitivity right at the zero boundary of England's 19-cluster coarse spatial CI; unifying on the central primary specification eliminates table discrepancies while retaining conservative spatial inference."
    )
    new_note6_intro = (
        "Table S9 reports complete Factor A and Factor B paired contrasts across April-1 ITT, true nested ≥60-day complete-case, and unified $K = 24\\text{–}60$ sonde-cost scenarios:\n"
        "1. **Explicit separation of targeting `ΔCov` (Factor A) vs. background-clock `ΔCov` (Factor B) across all $K = 24\\text{–}60$ cost bands:** Every $K$ level reports **two explicitly labeled rows**—`Factor A (Agency clock fixed): simple_history_vs_random` (targeting `ΔCov = +0.01 pp` U.S. / `+5.14 pp` England at `K40`) and `Factor B (30m after SR - Agency clk, fixed Simple Hist.): within_simple_history_20pct` (clock `ΔCov = +7.62 pp` U.S. [Basin `+4.44, +10.80`] and `+4.64 pp` England [BY `+1.16, +8.12`; conservative Basin `-1.66, +10.94` spanning zero]).\n"
        "2. **Exact `K40` alignment with Main Table 3 and Monte Carlo ranking sensitivity:** The $K = 24\\text{–}60$ sensitivity band uses the exact central primary sequential RNG ranking stream (`K40 [Central Primary]` matches Main Table 3 identically to `< 1e-6`: U.S. `41.14 vs 13.82`, Basin CI `[+12.38, +42.27]`; England `29.40 vs 11.28`, Basin CI `[-0.02, +36.26]`). Running an independent fresh-seed 50-draw Monte Carlo ranking sample for England yields `29.83 vs 11.14` (Basin CI `[+0.91, +36.48]`), underscoring slight Monte Carlo ranking sensitivity right at the zero boundary of England's 19-cluster coarse spatial CI; unifying all $K$ levels onto the central primary sequential RNG stream preserves exact cross-table consistency while retaining conservative spatial inference."
    )
    if old_note6_intro not in si:
        raise RuntimeError("Could not locate exact Supplementary Note 6 intro in source SI!")
    si = si.replace(old_note6_intro, new_note6_intro, 1)

    # Replace Supplementary Note 10 cleanly with anonymized DAPR archive manifest
    si_before_note10, _old_note10 = si.split("## Supplementary Note 10.", 1)
    new_note10 = f"""## Supplementary Note 10. Self-Contained Anonymized Reviewer Reproducibility Archive (`{ZIP_FILENAME}`)

A self-contained anonymized companion archive (`{ZIP_FILENAME}`, unpacking cleanly to `{ZIP_ROOT_NAME}/`) accompanies this Double-Anonymized Peer Review submission for editorial and referee verification:
1. `README.md` and `REPRODUCIBILITY.md`: complete directory map, software environment (`Python 3.12.16`, `RNG_SEED = 20261128`), public government data URLs, and offline verification commands.
2. `tables/`: all 16 zero-NaN source CSV tables aligned 1-to-1 with Main Tables 1–3 and Supplementary Tables S1–S12, including the complete 450-row annual cost ledger `tables/table_full_annual_cost_ledger.csv`.
3. `results/`, `data/`, `scripts/`, `tests/`, and `SHA256SUMS_ARCHIVE.json`: sanitized JSON audit receipts, Crossref-verified reference metadata, standalone offline verification script (`scripts/verify_reproducibility_archive.py`), `pytest` verification suite (`tests/test_archive_verification.py`), and cryptographic SHA-256 checksums.
4. **Anonymized Reporting Summary draft:** Prepared under Double-Anonymized Peer Review guidelines as `{RS_PDF_NAME}` (author name replaced with `DAPR`); the official Nature Portfolio fillable Reporting Summary form will be completed upon invitation to peer review.
"""
    si_dapr = _replace_table_names(si_before_note10) + new_note10
    (DAPR_ROOT / "Supplementary_Information_Nocturnal_River_Hypoxia_DAPR.md").write_text(
        si_dapr, encoding="utf-8"
    )

    # ------------------------------------------------------------------
    # 3. Reporting_Summary_DAPR_Draft.md (100% Double-Anonymized: Author = 'DAPR')
    # ------------------------------------------------------------------
    rs_src = (PRESUB_DIR / "REPORTING_SUMMARY_DRAFT_D4_v8_final.md").read_text(encoding="utf-8")
    idx_sep = rs_src.index("\n---\n")
    rs_body = rs_src[idx_sep + 5 :]
    rs_body = _replace_table_names(rs_body)
    rs_body = rs_body.replace(
        "`D4_v8_NatureWater_Reviewer_Reproducibility_Package.zip` (`D4_v8_NatureWater_Reviewer_Reproducibility_Package/`)",
        f"`{ZIP_FILENAME}` (`{ZIP_ROOT_NAME}/`)",
    )
    rs_body = rs_body.replace(
        "(`scripts/`, `tests/test_d4_v8_pipeline.py`)",
        "(`scripts/verify_reproducibility_archive.py`, `tests/test_archive_verification.py`)",
    )
    rs_body = rs_body.replace(
        "archived in read-only predecessor workspaces and verified by SHA-256 manifests.",
        "documented in Methods and verified by SHA-256 manifests.",
    )
    rs_body = rs_body.replace(
        "no new field instruments were deployed by the author.",
        "no new field instruments were deployed.",
    )
    rs_body = rs_body.replace(
        "## AI-Assisted Tools & Corresponding-Author Verification Declaration",
        "## AI-Assisted Tools & Verification Declaration",
    )
    rs_body = rs_body.replace(
        "remain the sole responsibility of the corresponding author (`Zijian Zeng`).",
        "remain the responsibility of the authors.",
    )
    rs_dapr = f"""# Reporting Summary Draft — Double-Anonymized Peer Review (DAPR)

> **DOUBLE-ANONYMIZED PEER REVIEW DRAFT NOTICE:** Prepared strictly in accordance with Nature Portfolio Double-Anonymized Peer Review guidelines (all author names and affiliations replaced with `DAPR`). This author-prepared draft accompanies initial submission for editorial and referee convenience; the official publisher-issued 7-page fillable Reporting Summary PDF (`nr-reporting-summary-flat.pdf`) will be completed and submitted upon invitation to peer review.

**Corresponding author(s):** DAPR  
**Last updated by author(s):** 2026-11-28  
**Manuscript Title:** *Equal-budget monitoring protocols for nocturnal river hypoxia across U.S. and English networks* (*Nature Water*, `Analysis`)  
**Peer-Review Mode:** Double-Anonymized Peer Review (`DAPR`)

---
{rs_body}
"""
    (DAPR_ROOT / "Reporting_Summary_DAPR_Draft.md").write_text(rs_dapr, encoding="utf-8")

    # ------------------------------------------------------------------
    # 4. Cover_Letter_NatureWater_EditorOnly.md (NAMED, EDITOR-ONLY, 100% Mandatory Declarations!)
    # ------------------------------------------------------------------
    zip_files_inline = ", ".join(f"`{rel}`" for rel in zip_info["all_zip_rels"])
    cover_md = f"""# Cover Letter — Submission to *Nature Water* (Analysis; Double-Anonymized Peer Review)

**Date:** 28 November 2026  
**To:** The Editors, *Nature Water*  
**From (Editor-Only — Omitted from Blinded Files):** {SOLE_AUTHOR_VERBATIM}  
**Manuscript Title:** *Equal-budget monitoring protocols for nocturnal river hypoxia across U.S. and English networks*  
**Article Type:** Analysis (`https://www.nature.com/natwater/content`)  
**Peer-Review Option Requested:** **Double-Anonymized Peer Review (DAPR)**  
**Publishing Option Elected:** **Traditional Subscription Publishing (\\$0 USD mandatory APC)** *(optional Gold Open Access is **NOT** elected).*

---

Dear Editors of *Nature Water*,

I am pleased to submit the original **Analysis** manuscript *"Equal-budget monitoring protocols for nocturnal river hypoxia across U.S. and English networks"* for consideration in *Nature Water*, and I formally request **Double-Anonymized Peer Review (DAPR)**. In strict accordance with Nature Portfolio's DAPR guidelines, all author names, affiliations, emails, author contributions, acknowledgements, funding statements, local file paths, and PDF document metadata have been completely removed from the Main Manuscript, Supplementary Information, Figures, Reporting Summary draft, and companion Reproducibility Archive; all identifying author and declaration details are provided strictly in this Cover Letter for editorial use.

While global syntheses show that river hypoxia frequently initiates at night and multi-catchment UK audits (Elfferich et al., 2024) document how daytime measurement clocks bias river water-quality interpretation, water agencies lack non-circular, zero-overspend budget-closed evidence on *which* monitoring redesign maximizes verified hypoxia detection per standardized visit-equivalent—and how much gain arises from sonde placement rules versus shifting background grab sampling clocks. Across a **screened design sample (139 U.S. USGS and 65 English Environment Agency river stations)** paired with 246,517 official routine grab records—extended via retrospective replays frozen on historical observation windows across 2025–2026 seasons, 90 non-overlapping free-flowing USGS reaches, unfiltered and physically pre-specified dual-sonde audits across 22 candidate pairs, and a zero-overspend closed-budget annual cost ledger on exact archived agency crew visit dates—three findings make this Analysis well suited for *Nature Water*:

1. **Clean 4 × 2 Factorial Unbundling with Conservative Spatial Inference:** On retrospective April-1 intent-to-treat cohorts retaining partial (1–59 d) and completely dark (0 d) stations (406 = 398 + 1 + 7 U.S.; 133 = 124 + 3 + 6 England), sorting virtual 12-visit prior-year routine daytime histories by simple hypoxia frequency and minimum DO captures 95%–99% of composite-model yields and drives >98% of episode gains over a transparent random-placement benchmark (41.1 vs 13.8 U.S.; 29.4 vs 11.3 England ep/100 paid day-eq), replicating with strictly positive spatial CIs across USGS 2025 Approved, USGS 2026 Provisional, and 90 non-overlapping USGS reaches while transparently disclosing that conservative coarse-cluster English spatial CIs span zero ([-0.02, +36.26] primary; [-3.95, +60.45] 2026).
2. **Auditable Zero-Overspend Resource Closure Exposes a Budget-Composition Trade-Off:** Closing the observed 2022–2023 U.S. WQP matched warm-season visit budget with strict zero overspend (`paid <= B_t`) and zero cool-season extrapolation (403 matched warm-season visits -> 9 sonde-years [6 in 2022 + 3 in 2023] + 43 non-sonde grabs = 403.00/403.00 at standardized $K = 40$ day-eq sonde-yr$^{{-1}}$) preserves large point-estimate episode gains (120.7 Simple History / 147.1 Model vs 28.1 Random vs 2.48 Actual ep/100 paid day-eq) across 3-year cold-start, startup-amortized (92.80 day-eq), and $K = 24\\text{{–}}60$ cost bands, while honestly disclosing wide CR1 intervals on 9 sonde-years and showing that dedicating 89% of a sparse ~5-visit/site-yr warm-season budget to sondes restricts uninstrumented reach discovery unless background screening visits are protected.
3. **Distinct Operational Roles for 30 min after Sunrise Grabs & Honest Cross-Instrument Boundaries:** Sampling at 30 min after sunrise (unambiguous post-sunrise daylight) outperforms current agency clocks and 30 min before sunrise shifts in grab-only scenarios, and under the fixed-20%-sonde budget scenario lifts impaired reach coverage (+7.6 pp U.S. [Basin +4.4, +10.8]; +4.6 pp England [Basin×Yr +1.2, +8.1; coarse spatial Basin −1.7, +10.9 spanning zero]). Unfiltered and physically pre-specified dual-sonde audits strictly separate simultaneous point-classification false alarms from night-level cross-probe LORO false alarms, transparently separating Passaic's single-reach U.S. near-threshold support ($n = 581$, 71.9% agree, $\\kappa = 0.408$ at 4–6 mg L$^{{-1}}$) from English same-river heterogeneity and outcome-filtered majority-class agreement ($\\kappa = 0.000$).

The manuscript complies fully with *Nature Water* `Analysis` initial formatting requirements: 149-word unreferenced Abstract (100–150 words), unheaded Introduction, Main Body $\\le 4,000$ words, 7 display items (4 Figures + 3 Tables $\\le 8$), Discussion without subheadings, and 18 Crossref-verified references.

## Mandatory Editorial & Double-Anonymized Peer Review Declarations (Editor-Only)

- **Originality & Exclusivity:** This manuscript is original, has not been published previously, and is not under consideration for publication elsewhere.
- **Related Manuscripts:** There are **no** related manuscripts under consideration or in press at *Nature Water* or any other journal.
- **Prior Editorial Discussions:** There have been **no** prior discussions with any *Nature Water* editor regarding this manuscript.
- **Author Information, Author Order & Contributions (CRediT; Omitted from Blinded Manuscript per DAPR):** Sole listed author — **Zijian Zeng** (Institute of Computer Science and Digital Innovation, UCSI University, Kuala Lumpur, 56000, MALAYSIA; `zijianzeng@foxmail.com`; `1002266693@ucsiuniversity.edu.my`). CRediT roles: Conceptualization, Data curation, Formal analysis, Investigation, Methodology, Software, Validation, Visualization, Writing – original draft, Writing – review & editing.
- **Complete Competing Interests Declaration (Omitted in Full from Blinded System per DAPR):** Zijian Zeng declares no competing financial or non-financial interests. In accordance with DAPR guidelines, only the minimal anonymous statement *"The authors declare no competing interests."* appears in the blinded manuscript and submission system.
- **Funding & Acknowledgements (Omitted from Blinded Manuscript per DAPR):** This work received no external funding. No additional individuals require acknowledgement.
- **Disclosure on AI-Assisted Tools:** AI-assisted coding, statistical engineering, and editorial tools assisted in preparing the Python analysis scripts, automated verification tests, and manuscript text. Automated checks verify arithmetic budget closure and internal consistency; manual verification of all scientific claims, methodological choices, and submission approval remain the sole responsibility of the corresponding author.
- **Publishing Route:** **Traditional Subscription Publishing (\\$0 USD mandatory APC)** is elected; optional Gold Open Access is **NOT** elected.

## Submission File Manifest

| File Name | Portal Role | DAPR Blinding Status |
|---|---|---|
| `{MS_PDF_NAME}` | **Main Manuscript** (*Nature Water* Analysis, 4 Figs + 3 Tables) | **Blinded** (0 author/affiliation text; PDF metadata & XMP stripped) |
| `{SI_PDF_NAME}` | **Supplementary Information** (Notes 1–10, Tables S1–S12, Figs S1–S4) | **Blinded** (0 author/affiliation text; PDF metadata & XMP stripped) |
| `{CL_PDF_NAME}` | **Cover Letter** (this document, Editor-Only) | **Named (Editor-Only)** — contains author block, CRediT, full COI, funding |
| `{RS_PDF_NAME}` | **Reporting Summary Draft** (Supporting / Related file) | **Blinded** (author replaced with `DAPR`; official fillable form completed upon peer review) |
| `{ZIP_FILENAME}` | **Reproducibility & Source-Data Archive** (Supporting file; {zip_info['n_total_files_in_zip']} files) | **Blinded** (16 zero-NaN CSV tables, sanitized JSON receipts, offline verifier; Zenodo DOI upon acceptance) |

**Primary Public Government Source-Data Access URLs (Open Access):** USGS Water Data STAC (`https://api.waterdata.usgs.gov/stac-files/continuous/`), USGS NWIS IV & OGC API (`https://waterservices.usgs.gov/nwis/iv/`, `https://api.waterdata.usgs.gov/ogcapi/v0/`), U.S. Water Quality Portal (`https://www.waterqualitydata.us/`), UK Environment Agency Hydrology API (`https://environment.data.gov.uk/hydrology/id/stations`), and UK EA Water Quality Archive API v1.3.1 (`https://environment.data.gov.uk/water-quality/`).

**Archive Member List (`{ZIP_ROOT_NAME}/`):** {zip_files_inline}.

Thank you for considering this manuscript for Double-Anonymized Peer Review in *Nature Water* under the Traditional Subscription Publishing route.

Sincerely,

**Zijian Zeng**  
Institute of Computer Science and Digital Innovation, UCSI University, Kuala Lumpur, 56000, MALAYSIA  
Email: zijianzeng@foxmail.com; 1002266693@ucsiuniversity.edu.my
"""
    (DAPR_ROOT / "Cover_Letter_NatureWater_EditorOnly.md").write_text(cover_md, encoding="utf-8")


# --- HTML / PDF Compilation Engine + Strict Metadata & XMP Stripping ---


def build_figure_blocks() -> dict[str, tuple[str, str]]:
    """Build exact figure captions strictly read-only from frozen v5/v6/v8 JSON/CSV receipts."""
    r11 = json.loads((V5_DIR / "results" / "11_loro_and_sensitivity.json").read_text(encoding="utf-8"))
    r02_v6 = json.loads((V6_DIR / "results" / "02_factorial_itt_lifecycle.json").read_text(encoding="utf-8"))
    r04_v6 = json.loads((V6_DIR / "results" / "04_external_validation_suite.json").read_text(encoding="utf-8"))
    r01_v8 = json.loads((V8_DIR / "results" / "01_v8_closed_budget_audit.json").read_text(encoding="utf-8"))
    r02_v8 = json.loads((V8_DIR / "results" / "02_v8_reconciled_itt_and_kband.json").read_text(encoding="utf-8"))
    df_ledger = pd.read_csv(V8_DIR / "tables" / "table_v8_full_annual_cost_ledger.csv")

    wqp = r11["real_wqp_grab_audit"]
    us_clk = wqp["conus397_2015_2024_clock_clean"]
    uk_clk = wqp["uk_ea_wqa_clock"]["routine_statutory_2012_2024"]
    cl_all = wqp["colocated_audit"]["clean_accepted_routine_water_all"]
    nb = wqp["colocated_audit"]["threshold_neighborhood_4_to_6_mgL_clean"]

    dual_aud = r02_v8["v7_preserved_dual_sonde_complete_audit"]
    du_46 = dual_aud["usgs_dual"]["tiers"]["physical_prespec"]["predawn_2h_4_to_6"]
    dk_46 = dual_aud["uk_ea_dual"]["tiers"]["physical_prespec"]["predawn_2h_4_to_6"]
    us_sh = r01_v8["v7_preserved_visit_shift_replays"]["us_wqp_clean_2021_2023"]
    uk_sh = r01_v8["v7_preserved_visit_shift_replays"]["uk_ea_wqa_le_0p5km"]
    sub_us = df_ledger[
        (df_ledger["network"] == "USGS")
        & (df_ledger["accounting_mode"] == "strict_observed_existing_archive_H5")
        & (df_ledger["year"].str.contains("Pooled"))
    ].set_index("strategy_key")

    us5 = r11["loro_primary"]["USGS"]["thresholds"]["5"]
    uk5 = r11["loro_primary"]["EA"]["thresholds"]["5"]
    cd_us = us5["censoring_and_duration"]
    cd_uk = uk5["censoring_and_duration"]
    ded_us = r11["true_contiguous_episodes_and_delays"]["USGS"]["deduplicated_cross_day_by_threshold"]["5"]
    ded_uk = r11["true_contiguous_episodes_and_delays"]["EA"]["deduplicated_cross_day_by_threshold"]["5"]
    del_us = r11["true_contiguous_episodes_and_delays"]["USGS"]["telemetry_confirmation_delay_audit_lt5"]["by_delay_min"]
    del_uk = r11["true_contiguous_episodes_and_delays"]["EA"]["telemetry_confirmation_delay_audit_lt5"]["by_delay_min"]

    us_itt = r02_v6["networks"]["USGS"]["primary_april1_itt"]
    uk_itt = r02_v6["networks"]["EA"]["primary_april1_itt"]
    us_fa_sr = us_itt["factor_a_site_selection_contrasts"]["fixed_agency_clock"]["simple_history_vs_random"]["primary_ep_basin_year_cr1"]
    uk_fa_sr = uk_itt["factor_a_site_selection_contrasts"]["fixed_agency_clock"]["simple_history_vs_random"]["primary_ep_basin_year_cr1"]
    us_fb_s = us_itt["factor_b_background_clock_contrasts"]["within_simple_history_20pct"]
    uk_fb_s = uk_itt["factor_b_background_clock_contrasts"]["within_simple_history_20pct"]
    us25 = r04_v6["unseen_post_design_seasons"]["usgs_2025_approved_unseen"]
    ho = r04_v6["unseen_heldout_river_network"]

    return {
        "fig1_nw_v8_clocks_dual_sonde_and_closed_replay.png": (
            "Figure 1. Country-specific agency clocks, dual-sonde pre-dawn audit, and zero-overspend closed-budget archived visit-date replay.",
            (
                f"<b>a</b>, Local mean solar hour distributions of {us_clk['n_visits']:,} clean (Accepted, Routine, Water) U.S. WQP warm-season visits across {us_clk['n_sites']} rivers "
                f"(bars; median {us_clk['solar_median_hr']:.2f} h solar) and {uk_clk['n_visits']:,} official routine/statutory English EA WQA visits across {uk_clk['n_sites']:,} rivers "
                f"(step line; median {uk_clk['solar_median_hr']:.2f} h solar; {uk_clk['pct_predawn_2h']:.2f}% pre-dawn). "
                f"<b>b</b>, Daytime WQP co-location (<i>n</i> = {cl_all['n_pairs']} clean pairs, <i>r</i> = {cl_all['pearson_r']:.3f}; 4&ndash;6 mg L<sup>&minus;1</sup> {nb['binary_lt5_agreement_pct']:.1f}% agree, 0 pre-dawn pairs) "
                f"alongside physically pre-specified dual-sonde records showing Passaic (the sole U.S. horizontal reach entering 4&ndash;6 mg L<sup>&minus;1</sup>: <i>n</i> = {du_46['n_pairs']}, "
                f"{du_46['lt5_agree_pct']:.1f}% agree, &kappa; = {du_46['lt5_kappa']:.3f}, bias {du_46['bias_s1_minus_s2_mgL']:+.3f} mg L<sup>&minus;1</sup>) and 7 pre-specified same-river English pairs "
                f"(<i>n</i> = {dk_46['n_pairs']} pre-dawn 4&ndash;6 mg L<sup>&minus;1</sup> pairs across 3 reaches, {dk_46['lt5_agree_pct']:.1f}% agree, &kappa; = {dk_46['lt5_kappa']:.2f}; outcome-filtered UK 5 pairs &kappa; = 0.00). "
                f"<b>c</b>, Exact archived crew visit-date replay across {us_sh['n_real_crew_visit_days']} matched warm-season U.S. WQP ({us_sh['n_sites_with_matched_visits']} rivers) and "
                f"{uk_sh['n_real_crew_visit_days']} English EA WQA ({uk_sh['n_sites_with_matched_visits']} rivers) visit-days separating discrete field-meter readings ({us_sh['actual_field_meter_ep_per_100']:.2f}) "
                f"from same-probe counterfactual replays ({us_sh['actual_same_probe_ep_per_100']:.2f}), 30 min after sunrise (1.00&times; {us_sh['after_sr30_equal_visit_ep_per_100']:.2f}, 1.15&times; {us_sh['after_sr30_cost115x_ep_per_100']:.2f}), "
                f"and 30 min before sunrise (1.75&times; {us_sh['before_sr30_cost175x_ep_per_100']:.2f}); inset shows zero-overspend closed-budget U.S. 2022&ndash;2023 reallocation "
                f"(403/403 matched warm-season visits = 9 sonde-years [6 in 2022 + 3 in 2023] + 43 non-sonde grabs: {sub_us.loc['simple_history_sondes__agency', 'ep_per_100_paid_dayeq']:.1f} Simple / "
                f"{sub_us.loc['model_composite_sondes__agency', 'ep_per_100_paid_dayeq']:.1f} Model vs {sub_us.loc['random_sondes__agency', 'ep_per_100_paid_dayeq']:.1f} Random vs "
                f"{sub_us.loc['actual_agency_same_probe', 'ep_per_100_paid_dayeq']:.2f} Actual ep/100 paid day-eq; wide CR1 CI spans zero)."
            ),
        ),
        "fig2_nw_v8_loro_unseen_and_cross_instrument.png": (
            "Figure 2. Primary, cross-instrument dual-sonde, post-design 2025&ndash;2026, and non-overlapping USGS reach LORO validation.",
            (
                f"<b>a</b>, Primary LORO &lt;5 mg L<sup>&minus;1</sup> recall across four schedules in the screened design sample (U.S. <i>n</i> = {us5['loro_n_ref_pos']:,}; England <i>n</i> = {uk5['loro_n_ref_pos']:,}), "
                f"USGS 2025 Approved archive replay (<i>n</i> = {us25['loro']['n_loro_pos_nights']:,}), and {ho['n_unseen_sites']} non-overlapping reaches from the same USGS archive "
                f"(<i>n</i> = {ho['loro_all_2022_2025']['n_loro_pos_nights']:,}), with CR1 95% CIs. "
                "<b>b</b>, LORO recall curve relative to geometric sunrise showing peak out-of-sample recall at 0 min (sunrise) and a near-peak daylight plateau at 30 min after sunrise. "
                "<b>c</b>, Paired 30 min before sunrise minus 14:30 recall gains across anti-circularity, persistence, probe-noise, cadence downsampling, burst fault injection "
                "(open markers denote sparse English native &le;15-min specifications whose CIs span zero), two-way cross-instrument dual-sonde LORO (Passaic 1-reach &amp; UK 7 pre-specified same-river pairs), "
                "2025/2026 retrospective archive replays, and the 90 non-overlapping USGS reaches."
            ),
        ),
        "fig3_nw_v8_duration_censoring_and_delays.png": (
            "Figure 3. Three-population duration censoring, deduplicated cross-day Kaplan&ndash;Meier bounds, and confirmation-delay trade-offs.",
            (
                f"<b>a</b>, Boundary censoring composition of Population A single-night &lt;5 mg L<sup>&minus;1</sup> runs (only {cd_us['both_closed_pct']:.1f}% U.S. and {cd_uk['both_closed_pct']:.1f}% England close inside darkness). "
                f"<b>b</b>, Survival curves separating Population A naive closed runs (dotted; 1.0&ndash;2.0 h), Population B nocturnal-onset KM right-censored at sunrise (dashed), and Population C deduplicated cross-day episodes "
                f"(solid; {ded_us['n_dedup_episodes_common_nights']:,} U.S. KM median {ded_us['km_dedup_cross_day']['median_hr']:.2f} h; {ded_uk['n_dedup_episodes_common_nights']:,} England median {ded_uk['km_dedup_cross_day']['median_hr']:.2f} h) with shaded gap-bound ribbons. "
                f"<b>c</b>, Strategy-specific episodic (2&ndash;24 h) median lead time to nadir (circle) and recovery (diamond) across 30/60/120-min confirmation delays, "
                f"disclosing both +3.75/+2.00 h (60-min) and +3.00/+1.00 h (120-min) pre-nadir warning alongside &lt;2 h transient false-alarm rates ({del_us['30']['short_lt2h_false_alarm_rate_pct']:.0f}%&rarr;{del_us['60']['short_lt2h_false_alarm_rate_pct']:.0f}%&rarr;0% U.S.; "
                f"{del_uk['30']['short_lt2h_false_alarm_rate_pct']:.0f}%&rarr;{del_uk['60']['short_lt2h_false_alarm_rate_pct']:.0f}%&rarr;0% England)."
            ),
        ),
        "fig4_nw_v8_factorial_itt_lifecycle_and_validation.png": (
            "Figure 4. Decomposed 4 &times; 2 factorial on retrospective April-1 ITT cohorts, standardized lifecycle scenarios, and archive-replay validation.",
            (
                f"<b>a</b>, Complete 4 &times; 2 factorial decomposition (Site Selection &times; Background Clock) on retrospective April-1 ITT cohorts retaining partial (1&ndash;59 d) and 0-day dark stations "
                f"({us_itt['n_eval_site_years']} U.S. SY = 398 + 1 + 7; {uk_itt['n_eval_site_years']} England SY = 124 + 3 + 6). "
                f"Holding background clock fixed, simple operational sorting beats the transparent random 20% benchmark by {us_fa_sr['diff']:+.1f} (U.S., Basin CI &gt; 0) and {uk_fa_sr['diff']:+.1f} (England, conservative Basin CI [&minus;0.02, +36.26] spans zero) ep/100 day-eq, "
                f"whereas shifting background grabs to 30 min after sunrise adds only {us_fb_s['primary_ep_basin_year_cr1']['diff']:+.2f} (U.S.) and {uk_fb_s['primary_ep_basin_year_cr1']['diff']:+.2f} (England) ep/100 day-eq. "
                f"<b>b</b>, Secondary endpoints: episode miss rate vs. impaired reach coverage, showing that under the fixed-20%-sonde scenario 30 min after sunrise background grabs expand reach discovery "
                f"({us_fb_s['impaired_cov_basin_year_cr1']['diff']:+.1f} pp U.S. [Basin +4.4, +10.8], {uk_fb_s['impaired_cov_basin_year_cr1']['diff']:+.1f} pp England [Basin&times;Yr +1.2, +8.1; conservative coarse Basin &minus;1.7, +10.9 spanning zero]). "
                "<b>c</b>, Standardized cold-start multi-year lifecycle scenarios (<i>H</i> = 3 yr [72 day-eq/site, <i>K</i> = 48]; <i>H</i> = 5 yr [120 day-eq/site, <i>K</i> = 40]) "
                "and retrospective replays on USGS 2025 (Approved), USGS 2026 (Provisional), England 2026 (<i>n</i> = 25; CI [&minus;3.95, +60.45] spans zero), and 90 non-overlapping USGS reaches."
            ),
        ),
        "fig1_conus_map_and_thermal_decoupling.png": (
            "Figure S1. Archived continental daily-extremes thermal decoupling across 397 screened U.S. stations (2005&ndash;2025).",
            "Spatial distribution of within-station daily <i>d</i>(DO<sub>min</sub> &minus; DO<sub>max</sub>)/<i>dT</i> (Year &times; Month FE + log(<i>Q</i>) + log(<i>Q</i>)<sup>2</sup>) and specification robustness including USACE NID dam-free subsamples.",
        ),
        "fig3_compound_heatwave_drought.png": (
            "Figure S2. Archived asymmetric daily-extremes collapse under compound heatwave &times; low-flow drought regimes (<i>N</i> = 319 stations).",
            "Comparison of daily DO<sub>min</sub>, DO<sub>mean</sub>, DO<sub>max</sub>, and solubility-adjusted deficits across Hot-Only, Dry-Only, and Compound Hot &times; Dry regimes with HUC-2 clustered 95% CIs.",
        ),
        "fig4_biophysical_mechanism.png": (
            "Figure S3. Archived split-half diurnal amplitude, specific conductance, turbidity, and latitude stratification.",
            "Out-of-sample split-half prediction of late-period daily decoupling from early-period baseline diurnal DO swing (<i>N</i> = 271 stations) and water-chemistry/climate strata.",
        ),
        "fig5_secular_cwa_and_uk_replication.png": (
            "Figure S4. Archived 20-year secular trend audit (2005&ndash;2025, <i>N</i> = 194 stations) and UK daily-extremes 24-hour excess slope comparison.",
            "Clean Water Act baseline confounding stratified by warming rate (panel A) and 24-hour excess temperature sensitivity across 65 screened English stations (panel B).",
        ),
    }


def _extract_braced(s: str, start: int) -> tuple[str, int]:
    depth, i = 0, start
    while i < len(s):
        if s[i] == "{":
            depth += 1
        elif s[i] == "}":
            depth -= 1
            if depth == 0:
                return s[start + 1 : i], i + 1
        i += 1
    return s[start + 1 :], len(s)


def _tex_to_html(expr: str) -> str:
    s = expr.strip()
    while r"\frac{" in s:
        idx = s.index(r"\frac{")
        num, nxt = _extract_braced(s, idx + len(r"\frac"))
        den, end = _extract_braced(s, nxt) if nxt < len(s) and s[nxt] == "{" else ("", nxt)
        s = s[:idx] + f"({num}) / ({den})" + s[end:]
    for macro, pre, post in [
        (r"\text{", '<span class="rm">', "</span>"),
        (r"\mathrm{", '<span class="rm">', "</span>"),
        (r"\mathcal{", '<span class="rm">', "</span>"),
        (r"\mathbf{", "<b>", "</b>"),
    ]:
        while macro in s:
            idx = s.index(macro)
            inner, end = _extract_braced(s, idx + len(macro) - 1)
            s = s[:idx] + f"{pre}{inner}{post}" + s[end:]
    replacements = [
        (r"{,}", ","), (r"^\circ", "&deg;"), (r"^{\circ}", "&deg;"),
        (r"\times", "&times;"), (r"\cdot", "&middot;"), (r"\pm", "&plusmn;"),
        (r"\le", "&le;"), (r"\ge", "&ge;"), (r"\neq", "&ne;"), (r"\approx", "&approx;"),
        (r"\to", "&rarr;"), (r"\rightarrow", "&rarr;"), (r"\in", "&isin;"),
        (r"\lfloor", "&lfloor;"), (r"\rfloor", "&rfloor;"), (r"\mid", "|"),
        (r"\sigma", "&sigma;"), (r"\kappa", "&kappa;"), (r"\mu", "&mu;"),
        (r"\tau", "&tau;"), (r"\lambda", "&lambda;"), (r"\Delta", "&Delta;"),
        (r"\bar{x}", "x&#772;"), (r"\log", "log"), (r"\min", "min"), (r"\max", "max"),
        (r"\{", "{"), (r"\}", "}"), (r"\,", "&thinsp;"), (r"\ ", " "),
    ]
    for old, new in replacements:
        s = s.replace(old, new)
    for sym, tag in [("_", "sub"), ("^", "sup")]:
        while f"{sym}{{" in s:
            idx = s.index(f"{sym}{{")
            inner, end = _extract_braced(s, idx + 1)
            s = s[:idx] + f"<{tag}>{inner}</{tag}>" + s[end:]
    s = re.sub(r"_([A-Za-z0-9+\-]+|&[a-z]+;)", r"<sub>\1</sub>", s)
    s = re.sub(r"\^([A-Za-z0-9+\-*]+)", r"<sup>\1</sup>", s)
    parts = re.split(r"(<[^>]+>)", s)
    for i in range(0, len(parts), 2):
        parts[i] = parts[i].replace("-", "&minus;")
    return "".join(parts)


def _inline_md(text: str) -> str:
    tokens: list[str] = []

    def stash(html_frag: str) -> str:
        idx = len(tokens)
        tokens.append(html_frag)
        return f"\x00TOK{idx}\x00"

    text = text.replace(r"\$", "\x00DOLLAR\x00")
    text = text.replace("`[x]`", stash('<span class="chk chk-on">&#9745;</span>'))
    text = text.replace("`[ ]`", stash('<span class="chk chk-off">&#9744;</span>'))
    text = re.sub(r"<sup>([^<]+)</sup>", lambda m: stash(f'<sup class="cite">{html.escape(m.group(1))}</sup>'), text)
    text = re.sub(r"`([^`]+)`", lambda m: stash(f"<code>{html.escape(m.group(1))}</code>"), text)
    text = re.sub(r"\$([^$\n]+)\$", lambda m: stash(f'<span class="math">{_tex_to_html(m.group(1))}</span>'), text)
    escaped = html.escape(text).replace("\x00DOLLAR\x00", "$")
    escaped = re.sub(r"\*\*\*([^*]+?)\*\*\*", r"<strong><em>\1</em></strong>", escaped)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"(?<!\*)\*([^*]+?)\*(?!\*)", r"<em>\1</em>", escaped)
    for i, frag in enumerate(tokens):
        escaped = escaped.replace(f"\x00TOK{i}\x00", frag)
    return escaped


def _resolve_fig_path(fname: str) -> Path | None:
    p8 = V8_DIR / "figures" / fname
    if p8.exists():
        return p8
    p5 = V5_DIR / "figures" / fname
    if p5.exists():
        return p5
    return None


def _embed_figure_html(fname: str, figure_blocks: dict[str, tuple[str, str]]) -> str:
    img_path = _resolve_fig_path(fname)
    if img_path is None:
        return ""
    b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
    title_html, caption_html = figure_blocks[fname]
    alt_txt = re.sub(r"<[^>]+>", "", title_html)
    return (
        f'<figure class="pub-fig">'
        f'<img src="data:image/png;base64,{b64}" alt="{html.escape(alt_txt)}" />'
        f"<figcaption><strong>{title_html}</strong> {caption_html}</figcaption>"
        f"</figure>"
    )


def convert_md_to_html(
    md_text: str,
    running_header: str,
    doc_title: str,
    figure_blocks: dict[str, tuple[str, str]],
    doc_kind: str = "manuscript",
) -> str:
    lines = md_text.splitlines()
    body: list[str] = []
    if doc_kind == "reporting_summary":
        body.append(
            '<div class="draft-banner">'
            "REPORTING SUMMARY DRAFT &mdash; DOUBLE-ANONYMIZED PEER REVIEW (DAPR)"
            "</div>"
        )
    inserted_figs: set[str] = set()
    i, n = 0, len(lines)

    while i < n:
        stripped = lines[i].strip()
        if not stripped:
            i += 1
            continue
        m_fig = re.match(r"^<!--\s*FIGURE:([A-Za-z0-9_.\-]+)\s*-->$", stripped)
        if m_fig:
            fname = m_fig.group(1)
            if fname in figure_blocks and fname not in inserted_figs and _resolve_fig_path(fname) is not None:
                body.append(_embed_figure_html(fname, figure_blocks))
                inserted_figs.add(fname)
            i += 1
            continue
        if stripped == "---":
            body.append("<hr />")
            i += 1
            continue
        if stripped.startswith("> "):
            bq_lines = []
            while i < n and lines[i].strip().startswith("> "):
                bq_lines.append(_inline_md(lines[i].strip()[2:]))
                i += 1
            body.append(f'<div class="draft-notice">{" ".join(bq_lines)}</div>')
            continue
        if stripped.startswith("$$") and stripped.endswith("$$") and len(stripped) > 4:
            body.append(f'<div class="eq-block">{_tex_to_html(stripped[2:-2].strip())}</div>')
            i += 1
            continue
        m_h = re.match(r"^(#{1,3})\s+(.*)$", stripped)
        if m_h:
            lvl = len(m_h.group(1))
            cls = ' class="paper-title"' if lvl == 1 else ""
            body.append(f"<h{lvl}{cls}>{_inline_md(m_h.group(2))}</h{lvl}>")
            i += 1
            continue
        if stripped.startswith("|") and i + 1 < n and re.match(r"^\|\s*:?---", lines[i + 1].strip()):
            tbl_lines = [stripped]
            i += 1
            while i < n and lines[i].strip().startswith("|"):
                tbl_lines.append(lines[i].strip())
                i += 1
            headers = [c.strip() for c in tbl_lines[0].strip("|").split("|")]
            aligns = [c.strip() for c in tbl_lines[1].strip("|").split("|")]
            col_cls = [
                "center" if (a.startswith(":") and a.endswith(":")) else ("right" if a.endswith(":") else "left")
                for a in aligns
            ]
            th_html = "".join(
                f'<th class="{col_cls[idx] if idx < len(col_cls) else "left"}">{_inline_md(h)}</th>'
                for idx, h in enumerate(headers)
            )
            rows_html = []
            for rln in tbl_lines[2:]:
                cells = [c.strip() for c in rln.strip("|").split("|")]
                row_cls = ' class="subhead-row"' if (len(cells) > 0 and cells[0].startswith("**Panel ")) else ""
                tds = "".join(
                    f'<td class="{col_cls[idx] if idx < len(col_cls) else "left"}">{_inline_md(c)}</td>'
                    for idx, c in enumerate(cells)
                )
                rows_html.append(f"<tr{row_cls}>{tds}</tr>")
            body.append(
                f'<div class="table-wrap"><table><thead><tr>{th_html}</tr></thead>'
                f'<tbody>{"".join(rows_html)}</tbody></table></div>'
            )
            continue
        if stripped.startswith("- "):
            items = []
            while i < n and lines[i].strip().startswith("- "):
                items.append(f"<li>{_inline_md(lines[i].strip()[2:])}</li>")
                i += 1
            body.append(f"<ul>{''.join(items)}</ul>")
            continue
        m_ol = re.match(r"^(\d+)\.\s+", stripped)
        if m_ol:
            start_num = int(m_ol.group(1))
            items = []
            while i < n and re.match(r"^\d+\.\s+", lines[i].strip()):
                items.append(f"<li>{_inline_md(re.sub(r'^\d+\.\s+', '', lines[i].strip()))}</li>")
                i += 1
            start_attr = f' start="{start_num}"' if start_num != 1 else ""
            body.append(f"<ol{start_attr}>{''.join(items)}</ol>")
            continue
        para_lines = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if not nxt or nxt == "---" or nxt.startswith(("#", "|", "- ", "> ", "$$", "<!--")) or re.match(r"^\d+\.\s+", nxt):
                break
            para_lines.append(nxt)
            i += 1
        joined = ""
        for idx_p, pl in enumerate(para_lines):
            if idx_p > 0:
                joined += "<br />" if lines[i - len(para_lines) + idx_p - 1].endswith("  ") else " "
            joined += _inline_md(pl)
        para_raw = " ".join(para_lines)
        p_cls = (
            ' class="table-caption"'
            if para_raw.startswith("**Table ")
            else (
                ' class="table-notes"'
                if para_raw.startswith(("*Notes:*", "*Source:*", "*Two-way", "*Telemetry"))
                else (
                    ' class="manifest-list"'
                    if doc_kind == "cover_letter"
                    and para_raw.startswith(
                        ("**Primary Public Government", "**Archive Member List", "**Date:**")
                    )
                    else ""
                )
            )
        )
        body.append(f"<p{p_cls}>{joined}</p>")

    font_size = "8.75pt" if doc_kind == "cover_letter" else ("8.65pt" if doc_kind == "reporting_summary" else ("9.0pt" if doc_kind == "supplementary" else "9.15pt"))
    line_ht = "1.30" if doc_kind == "cover_letter" else ("1.34" if doc_kind == "supplementary" else "1.38")
    margin_css = "0.52in 0.56in 0.54in 0.56in" if doc_kind == "cover_letter" else ("0.54in 0.48in 0.58in 0.48in" if doc_kind == "supplementary" else "0.58in 0.50in 0.64in 0.50in")
    tbl_font = (
        "5.65pt"
        if doc_kind == "supplementary"
        else ("7.45pt" if doc_kind == "reporting_summary" else ("7.0pt" if doc_kind == "cover_letter" else "6.45pt"))
    )
    title_accent = "#1e3a5f" if doc_kind == "reporting_summary" else "#0b2545"
    cover_extra_css = (
        """
    h2:first-of-type { page-break-before: always; }
    p.manifest-list { text-align: left; font-size: 7.8pt; line-height: 1.32; }
    table td:nth-child(1), table th:nth-child(1) { width: 41%; }
    table td:nth-child(2), table th:nth-child(2) { width: 28%; }
    table td:nth-child(3), table th:nth-child(3) { width: 31%; }
    table td code { font-size: 5.9pt; word-break: normal; overflow-wrap: anywhere; }
    table th, table td { padding: 2.0pt 2.4pt; }
    table { line-height: 1.20; }
    """
        if doc_kind == "cover_letter"
        else ""
    )
    css = f"""
    @page {{
      size: letter;
      margin: {margin_css};
      @top-right {{ content: "{running_header}"; font-family: Georgia, "Times New Roman", serif; font-size: 7.3pt; color: #555; }}
      @bottom-center {{ content: "Page " counter(page) " of " counter(pages); font-family: Georgia, "Times New Roman", serif; font-size: 7.7pt; color: #555; }}
    }}
    @page :first {{ @top-right {{ content: normal; }} }}
    body {{ font-family: Georgia, "Times New Roman", serif; font-size: {font_size}; line-height: {line_ht}; color: #1a1a1a; max-width: 100%; }}
    .draft-banner {{ background: #eff6ff; color: #1e3a5f; border: 1.2pt solid #1e3a5f; font-family: "Segoe UI", Arial, sans-serif; font-size: 8.5pt; font-weight: 700; letter-spacing: 0.4pt; text-align: center; padding: 4.5pt 8pt; margin: 0 0 7pt 0; }}
    .draft-notice {{ background: #f8fafc; border-left: 3pt solid #334155; padding: 5.5pt 8pt; margin: 4pt 0 7pt 0; font-size: 8.1pt; line-height: 1.32; color: #1e293b; text-align: left; }}
    h1.paper-title {{ font-size: {"12.8pt" if doc_kind == "cover_letter" else ("13.2pt" if doc_kind == "reporting_summary" else "14.4pt")}; line-height: 1.24; margin: 0 0 6pt 0; color: {title_accent}; border-bottom: 1.6pt solid {title_accent}; padding-bottom: 5pt; }}
    h2 {{ font-size: {"9.8pt" if doc_kind == "cover_letter" else "10.6pt"}; color: {title_accent}; margin: {"5.5pt" if doc_kind == "cover_letter" else "9.5pt"} 0 4.0pt 0; border-bottom: 0.6pt solid #cbd5e1; padding-bottom: 2pt; page-break-after: avoid; }}
    h3 {{ font-size: 9.4pt; color: #1e3a5f; margin: 7.5pt 0 3pt 0; page-break-after: avoid; }}
    p {{ margin: 0 0 {"4.2pt" if doc_kind == "cover_letter" else "4.6pt"} 0; text-align: justify; }}
    p.table-caption {{ font-size: 8.2pt; margin: 7.5pt 0 3.0pt 0; color: #0b2545; text-align: left; page-break-after: avoid; }}
    p.table-notes {{ font-size: 7.0pt; color: #475569; margin: 2pt 0 6.5pt 0; text-align: left; }}
    ul, ol {{ margin: 3pt 0 5pt 15pt; padding: 0; }}
    li {{ margin: 0 0 2.2pt 0; text-align: left; overflow-wrap: break-word; }}
    code {{ font-family: Consolas, "Courier New", monospace; font-size: {"6.4pt" if doc_kind == "cover_letter" else "7.0pt"}; background: #f1f5f9; padding: 0.4pt 1.4pt; border-radius: 2pt; overflow-wrap: anywhere; }}
    hr {{ border: 0; border-top: 0.6pt solid #cbd5e1; margin: 5.5pt 0; }}
    .chk {{ font-family: "Segoe UI Symbol", "DejaVu Sans", sans-serif; font-size: 10pt; vertical-align: middle; margin-right: 2pt; }}
    .chk-on {{ color: #0f766e; font-weight: bold; }}
    .chk-off {{ color: #64748b; }}
    .math {{ font-family: "Cambria Math", Georgia, serif; font-style: italic; }}
    .math .rm {{ font-style: normal; }}
    sup, sub {{ white-space: nowrap; font-size: 72%; line-height: 0; }}
    sup.cite {{ color: #0b2545; font-weight: 600; }}
    .table-wrap {{ margin: 3.0pt 0 5.0pt 0; }}
    table {{ width: 100%; border-collapse: collapse; font-size: {tbl_font}; line-height: 1.18; border-top: 1.3pt solid #0f172a; border-bottom: 1.3pt solid #0f172a; }}
    thead {{ display: table-header-group; }}
    tr {{ page-break-inside: avoid; }}
    thead tr {{ border-bottom: 0.8pt solid #334155; background: #f8fafc; }}
    tr.subhead-row td {{ background: #eef2f7; font-weight: bold; border-top: 0.7pt solid #94a3b8; }}
    th, td {{ padding: 1.8pt 2.0pt; vertical-align: top; }}
    td .math, th .math {{ white-space: nowrap; }}
    tbody tr:nth-child(even) {{ background: #fbfdff; }}
    th.left, td.left {{ text-align: left; }}
    th.center, td.center {{ text-align: center; }}
    th.right, td.right {{ text-align: right; }}
    figure.pub-fig {{ margin: 7.5pt 0 7.5pt 0; padding: 4.5pt; border: 0.5pt solid #e2e8f0; background: #ffffff; page-break-inside: avoid; text-align: center; }}
    figure.pub-fig img {{ max-width: 100%; max-height: 3.80in; height: auto; display: block; margin: 0 auto 4.0pt auto; }}
    figure.pub-fig figcaption {{ font-size: 7.2pt; line-height: 1.26; color: #334155; text-align: left; }}
    {cover_extra_css}
    """
    return (
        f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8' />"
        f"<title>{html.escape(doc_title)}</title><style>{css}</style></head>"
        f"<body>{''.join(body)}</body></html>"
    )


def strip_pdf_metadata(src_pdf: Path, dst_pdf: Path) -> dict[str, str]:
    """Strip ALL /Info metadata fields and XMP metadata stream for strict DAPR compliance."""
    doc = pymupdf.open(str(src_pdf))
    doc.set_metadata(
        {
            "title": "",
            "author": "",
            "subject": "",
            "keywords": "",
            "creator": "",
            "producer": "",
            "creationDate": "",
            "modDate": "",
        }
    )
    doc.del_xml_metadata()
    doc.save(str(dst_pdf), garbage=4, deflate=True, clean=True)
    doc.close()

    # Re-open and verify clean metadata
    chk = pymupdf.open(str(dst_pdf))
    meta = dict(chk.metadata or {})
    xmp = chk.get_xml_metadata() or ""
    chk.close()
    if xmp.strip():
        raise RuntimeError(f"XMP metadata not stripped in {dst_pdf.name}!")
    for fld in ("author", "creator", "keywords", "subject", "title"):
        if meta.get(fld):
            raise RuntimeError(f"PDF metadata field {fld!r} not empty in {dst_pdf.name}: {meta[fld]!r}")
    return {k: str(v or "") for k, v in meta.items()}


def compile_one_pdf(
    md_path: Path,
    pdf_path: Path,
    running_header: str,
    doc_title: str,
    figure_blocks: dict[str, tuple[str, str]],
    doc_kind: str,
    blinded: bool,
) -> dict[str, object]:
    html_path = md_path.with_suffix(".html")
    md_text = md_path.read_text(encoding="utf-8")
    html_path.write_text(
        convert_md_to_html(md_text, running_header, doc_title, figure_blocks, doc_kind=doc_kind),
        encoding="utf-8",
    )
    with tempfile.TemporaryDirectory(prefix="edge_pdf_dapr_") as tmp_dir:
        raw_pdf = Path(tmp_dir) / "raw.pdf"
        cmd = [
            str(EDGE_EXE),
            "--headless=new",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--user-data-dir={tmp_dir}",
            f"--print-to-pdf={raw_pdf}",
            html_path.as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=90, check=False)
        html_path.unlink(missing_ok=True)
        min_sz = 18_000 if doc_kind in ("cover_letter", "reporting_summary") else 50_000
        if res.returncode != 0 or not raw_pdf.exists() or raw_pdf.stat().st_size < min_sz:
            raise RuntimeError(f"Edge PDF compile failed for {pdf_path.name} rc={res.returncode}: {res.stderr}")
        if blinded:
            meta = strip_pdf_metadata(raw_pdf, pdf_path)
        else:
            shutil.copy2(raw_pdf, pdf_path)
            doc = pymupdf.open(str(pdf_path))
            meta = {k: str(v or "") for k, v in (doc.metadata or {}).items()}
            doc.close()

    reader = PdfReader(str(pdf_path))
    n_pages = len(reader.pages)
    print(
        f"[DONE] Compiled {pdf_path.name} ({pdf_path.stat().st_size:,} B, {n_pages} pp, blinded={blinded})",
        flush=True,
    )
    return {
        "filename": pdf_path.name,
        "path": str(pdf_path),
        "pages": n_pages,
        "bytes": pdf_path.stat().st_size,
        "sha256": sha256_file(pdf_path),
        "blinded": blinded,
        "metadata": meta,
    }


def render_audit_pngs() -> list[Path]:
    """Render 155-DPI visual QA PNGs of key pages across Main DAPR, SI DAPR, RS DAPR, and Cover Letter."""
    out_dir = DAPR_ROOT / "audit_renders"
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rendered: list[Path] = []

    def _render_pages(pdf_name: str, stem: str, indices: list[int]) -> None:
        doc = pymupdf.open(str(DAPR_ROOT / pdf_name))
        for idx in indices:
            real_idx = idx if idx >= 0 else len(doc) + idx
            if 0 <= real_idx < len(doc):
                out_p = out_dir / f"{stem}_p{real_idx + 1:02d}.png"
                doc[real_idx].get_pixmap(dpi=155).save(str(out_p))
                rendered.append(out_p)
        doc.close()

    _render_pages(MS_PDF_NAME, "manuscript_dapr", [0, -2, -1])
    _render_pages(SI_PDF_NAME, "supplementary_dapr", [0, -1])
    _render_pages(RS_PDF_NAME, "reporting_summary_dapr", [0, -1])
    doc_cl = pymupdf.open(str(DAPR_ROOT / CL_PDF_NAME))
    cl_pages = list(range(len(doc_cl)))
    doc_cl.close()
    _render_pages(CL_PDF_NAME, "cover_letter_editor_only", cl_pages)
    print(f"[DONE] Rendered {len(rendered)} visual QA PNGs -> {out_dir}", flush=True)
    return rendered


def write_sha256_manifest(
    prior_checks: dict[str, dict[str, object]],
    ref_forms: dict[str, dict[str, object]],
    zip_info: dict[str, object],
    pdf_meta: dict[str, dict[str, object]],
) -> None:
    files_to_hash: list[Path] = [
        DAPR_ROOT / MS_PDF_NAME,
        DAPR_ROOT / SI_PDF_NAME,
        DAPR_ROOT / CL_PDF_NAME,
        DAPR_ROOT / RS_PDF_NAME,
        DAPR_ROOT / "Manuscript_Nocturnal_River_Hypoxia_DAPR.md",
        DAPR_ROOT / "Supplementary_Information_Nocturnal_River_Hypoxia_DAPR.md",
        DAPR_ROOT / "Cover_Letter_NatureWater_EditorOnly.md",
        DAPR_ROOT / "Reporting_Summary_DAPR_Draft.md",
        DAPR_ROOT / ZIP_FILENAME,
        DAPR_ROOT / "official_reference_forms" / "nr-reporting-summary-flat.pdf",
        DAPR_ROOT / "official_reference_forms" / "np-double-anon-peer-review.pdf",
    ]
    for sub, pat in [("scripts", "*.py"), ("tests", "*.py"), ("audit_renders", "*.png")]:
        d = DAPR_ROOT / sub
        if d.exists():
            files_to_hash.extend(sorted(p for p in d.glob(pat) if p.is_file()))

    hashed = {
        fp.relative_to(DAPR_ROOT).as_posix(): {
            "bytes": fp.stat().st_size,
            "sha256": sha256_file(fp),
        }
        for fp in sorted(files_to_hash, key=lambda p: p.relative_to(DAPR_ROOT).as_posix())
    }
    final_prior = verify_prior_versions_untouched()
    manifest = {
        "generated_utc": datetime.now(UTC).isoformat(),
        "package_root": str(DAPR_ROOT),
        "journal": "Nature Water",
        "article_type": "Analysis",
        "peer_review_mode": "Double-Anonymized Peer Review (DAPR)",
        "publishing_option": "Traditional Subscription ($0 mandatory APC)",
        "prior_versions_immutability_checks": final_prior,
        "official_reference_forms": ref_forms,
        "pdfs": pdf_meta,
        "reproducibility_zip": {
            "filename": zip_info["zip_filename"],
            "bytes": zip_info["zip_bytes"],
            "sha256": zip_info["zip_sha256"],
            "n_total_files_in_zip": zip_info["n_total_files_in_zip"],
        },
        "n_files_hashed": len(hashed),
        "files": hashed,
    }
    (DAPR_ROOT / "SHA256SUMS.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"[DONE] Wrote SHA256SUMS.json ({len(hashed)} files hashed; all 5 prior workspaces 100% untouched!)", flush=True)


def main() -> int:
    if not EDGE_EXE.exists():
        print(f"[ERROR] Microsoft Edge not found at {EDGE_EXE}", file=sys.stderr)
        return 1
    prior_checks = verify_prior_versions_untouched()
    ref_forms = ensure_official_reference_forms()
    zip_info = build_anonymized_reproducibility_zip()
    write_dapr_markdown_documents(zip_info)

    figure_blocks = build_figure_blocks()
    pdf_meta: dict[str, dict[str, object]] = {}
    jobs = [
        (
            "manuscript",
            DAPR_ROOT / "Manuscript_Nocturnal_River_Hypoxia_DAPR.md",
            DAPR_ROOT / MS_PDF_NAME,
            "Equal-budget monitoring protocols for nocturnal river hypoxia",
            "Equal-budget monitoring protocols for nocturnal river hypoxia",
            "manuscript",
            True,
        ),
        (
            "supplementary",
            DAPR_ROOT / "Supplementary_Information_Nocturnal_River_Hypoxia_DAPR.md",
            DAPR_ROOT / SI_PDF_NAME,
            "Supplementary Information — Nocturnal River Hypoxia Monitoring Protocols",
            "Supplementary Information — Nocturnal River Hypoxia Monitoring Protocols",
            "supplementary",
            True,
        ),
        (
            "reporting_summary",
            DAPR_ROOT / "Reporting_Summary_DAPR_Draft.md",
            DAPR_ROOT / RS_PDF_NAME,
            "Reporting Summary Draft (DAPR)",
            "Reporting Summary Draft (DAPR)",
            "reporting_summary",
            True,
        ),
        (
            "cover_letter",
            DAPR_ROOT / "Cover_Letter_NatureWater_EditorOnly.md",
            DAPR_ROOT / CL_PDF_NAME,
            "Cover Letter — Nature Water Analysis (Editor-Only)",
            "Cover Letter — Nature Water Analysis (Editor-Only)",
            "cover_letter",
            False,
        ),
    ]
    for key, md_p, pdf_p, hdr, tit, dk, is_blind in jobs:
        pdf_meta[key] = compile_one_pdf(md_p, pdf_p, hdr, tit, figure_blocks, doc_kind=dk, blinded=is_blind)

    render_audit_pngs()
    write_sha256_manifest(prior_checks, ref_forms, zip_info, pdf_meta)
    return 0


if __name__ == "__main__":
    sys.exit(main())
