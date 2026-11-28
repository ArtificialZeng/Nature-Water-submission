"""Step 05 (v8): Assemble the self-contained reviewer-uploadable reproducibility package
(`reviewer_reproducibility_package/`) AND build the workspace cryptographic manifest (`SHA256SUMS.json`),
verifying that ALL THREE prior versions (`v5`, `v6`, AND `v7`) remain 100% untouched on disk!
"""
from __future__ import annotations

import hashlib
import json
import shutil
from datetime import UTC, datetime
from pathlib import Path

V5_PDF = Path(r"D:\AI_Science\antigravity\d4_boost_nocturnal_river_hypoxia_20261125\manuscript_d4_boost.pdf")
V5_SHA_EXPECTED = "fa232d98697dd01054a985aca99cd2c76f8834500f48ebdc72ac092c388fe7fe"

V6_PDF = Path(r"D:\AI_Science\antigravity\d4_v6_nature_water_20261128\manuscript_d4_v6_nature_water.pdf")
V6_SHA_EXPECTED = "c40aebf1f375108132d155e1ff8dd74ecc40afcd17b29ce3bc05fbcd9a27e372"

V7_PDF = Path(r"D:\AI_Science\antigravity\d4_v7_nature_water_20261128\manuscript_d4_v7_nature_water.pdf")
V7_SHA_EXPECTED = "8e7f2609a79b8c00a855d2b94d41f24e31914cb30634f71bc6b1a657f35b66b5"

V8_DIR = Path(r"D:\AI_Science\antigravity\d4_v8_nature_water_20261128")
PKG_DIR = V8_DIR / "reviewer_reproducibility_package"


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def build_reviewer_package() -> None:
    if PKG_DIR.exists():
        shutil.rmtree(PKG_DIR)
    for sub in ("tables", "results", "scripts", "tests", "data"):
        (PKG_DIR / sub).mkdir(parents=True, exist_ok=True)

    # Copy all final zero-NaN CSV tables (including table_v8_full_annual_cost_ledger.csv!)
    for fp in sorted((V8_DIR / "tables").glob("*.csv")):
        shutil.copy2(fp, PKG_DIR / "tables" / fp.name)

    # Copy key JSON audit receipts & verified references
    for fp in sorted((V8_DIR / "results").glob("*.json")):
        shutil.copy2(fp, PKG_DIR / "results" / fp.name)
    for fp in sorted((V8_DIR / "data").glob("*.json")):
        shutil.copy2(fp, PKG_DIR / "data" / fp.name)

    # Copy core v8 verification & pipeline scripts + test suite
    for fp in sorted((V8_DIR / "scripts").glob("*.py")):
        shutil.copy2(fp, PKG_DIR / "scripts" / fp.name)
    for fp in sorted((V8_DIR / "tests").glob("*.py")):
        shutil.copy2(fp, PKG_DIR / "tests" / fp.name)

    readme_txt = """# Reviewer Reproducibility Package — Equal-Budget Monitoring Protocols for Nocturnal River Hypoxia (`D4 v8`, *Nature Water* `Analysis`)

**Corresponding Author:** Zijian Zeng (`zijianzeng@foxmail.com`; `1002266693@ucsiuniversity.edu.my`)  
**Affiliation:** Institute of Computer Science and Digital Innovation, UCSI University, Kuala Lumpur, 56000, MALAYSIA  

This self-contained companion archive accompanies our *Nature Water* (`Analysis`) submission for editorial and peer-review verification without requiring pre-acceptance public posting (permanent open archival on Zenodo with a persistent DOI is scheduled upon acceptance).

## Contents

- `README_REVIEWER.md` — This reviewer guide.
- `REPRODUCIBILITY.md` — Software environment, public API endpoints, and step-by-step verification commands.
- `tables/` — All 16 zero-NaN source CSV tables mapped 1-to-1 to Main Tables 1–3 and Supplementary Tables S1–S12, plus the complete 450-row annual cost ledger:
  - `table_v8_full_annual_cost_ledger.csv` (450 rows; zero overspend `paid <= B_t` verified to `1e-6`, explicit `N_with_prior` / `N_no_prior`, `6 + 3 = 9 sonde-years`, `43` non-sonde grab allocation rule, and `54.80 + 38.00 = 92.80` startup derivation)
  - `table1_nw_v8_loro_cross_network.csv`, `table2_nw_v8_robustness_and_validation.csv`, `table3_nw_v8_factorial_itt.csv`
  - `table_s1_v8_station_coverage_attrition.csv` through `table_s12_v8_archived_thermal_decoupling.csv` (including reconciled unified `K = 24–60` Table S9 and explicit per-arm denominator Table S10)
- `results/` — Structured JSON audit receipts (`01_v8_closed_budget_audit.json`, `02_v8_reconciled_itt_and_kband.json`).
- `data/` — Crossref-verified bibliography receipt (`verified_references_v8.json`).
- `scripts/` — End-to-end Python audit, figure/table generation, document assembly, PDF compilation, and packaging scripts (`01`–`05`).
- `tests/` — Automated verification test suite (`test_d4_v8_pipeline.py`).
- `SHA256SUMS_REVIEWER.json` — Cryptographic SHA-256 manifest of every file inside this package.
"""
    (PKG_DIR / "README_REVIEWER.md").write_text(readme_txt, encoding="utf-8")

    repro_txt = """# Reproducibility & Verification Guide (`D4 v8`)

## 1. Software Environment

- **Python:** `3.12.16` (managed via `uv`)
- **Core Packages:** `numpy==2.5.5`, `pandas==3.1.1`, `pyarrow==26.0.1`, `scipy==1.18.1`, `matplotlib==3.11.2`, `pypdf==7.2.0`, `pymupdf==2.2`, `pytest==9.2.0`, `ruff==0.17.6`
- **Deterministic Random Seed:** `RNG_SEED = 20261128`

## 2. Public Government Data Sources (Open Access, No Restricted Agreements)

1. **USGS Water Data STAC Continuous DO (`00300`):** `https://api.waterdata.usgs.gov/stac-files/continuous/`
2. **USGS NWIS Instantaneous Values & OGC API:** `https://waterservices.usgs.gov/nwis/iv/`, `https://api.waterdata.usgs.gov/ogcapi/v0/`
3. **U.S. Water Quality Portal (`resultPhysChem`):** `https://www.waterqualitydata.us/`
4. **UK Environment Agency Hydrology API:** `https://environment.data.gov.uk/hydrology/id/stations`
5. **UK EA Water Quality Archive API v1.3.1:** `https://environment.data.gov.uk/water-quality/`

## 3. Standalone Reviewer Verification Commands (No External Network Required)

From inside `reviewer_reproducibility_package/`:

```bash
# 1. Verify cryptographic integrity of every file in this companion archive
python -c "import hashlib, json, pathlib; m=json.loads(pathlib.Path('SHA256SUMS_REVIEWER.json').read_text()); assert all(hashlib.sha256(pathlib.Path(k).read_bytes()).hexdigest()==v['sha256'] for k,v in m['files'].items()); print('OK:', len(m['files']), 'files verified')"

# 2. Verify zero-overspend arithmetic closure across all 450 rows of table_v8_full_annual_cost_ledger.csv
python -c "import pandas as pd; df=pd.read_csv('tables/table_v8_full_annual_cost_ledger.csv'); assert len(df)==450 and df.isna().sum().sum()==0; assert (df['paid_budget_dayeq'] <= df['realized_budget_dayeq'] + 1e-6).all(); print('OK: 450/450 rows zero overspend; exact zero remainder:', int(df['exact_zero_remainder'].sum()))"

# 3. Verify Table S9 exact K40 reconciliation & Factor A vs Factor B Delta-Cov separation
python -c "import pandas as pd; s9=pd.read_csv('tables/table_s9_v8_factorial_contrasts_and_itt_sensitivity.csv'); print(s9[s9['cohort_or_scenario'].str.contains('K40')][['network','factor','rate_a','rate_ref','basin_ci95_lo','basin_ci95_hi','cov_diff_pp','cov_basin_ci95_lo','cov_basin_ci95_hi']].to_string(index=False))"

# 4. Verify Table S10 explicit per-arm actual denominators
python -c "import pandas as pd; s10=pd.read_csv('tables/table_s10_v8_unified_lifecycle_budgets.csv'); print(s10[s10['accounting_view'].str.startswith('Amortized')][['network','horizon','protocol','arm_per_site_denominator_dayeq','arm_total_cohort_denominator_dayeq','true_ep_per_100_eq']].to_string(index=False))"
```
"""
    (PKG_DIR / "REPRODUCIBILITY.md").write_text(repro_txt, encoding="utf-8")

    # Hash all files inside reviewer_reproducibility_package/
    pkg_files = sorted(p for p in PKG_DIR.rglob("*") if p.is_file() and p.name != "SHA256SUMS_REVIEWER.json")
    pkg_hashed = {}
    for fp in pkg_files:
        rel = fp.relative_to(PKG_DIR).as_posix()
        pkg_hashed[rel] = {"bytes": fp.stat().st_size, "sha256": sha256_file(fp)}
    pkg_manifest = {
        "generated_utc": datetime.now(UTC).isoformat(),
        "package_version": "D4_v8_nature_water",
        "n_files_hashed": len(pkg_hashed),
        "files": pkg_hashed,
    }
    (PKG_DIR / "SHA256SUMS_REVIEWER.json").write_text(json.dumps(pkg_manifest, indent=2) + "\n", encoding="utf-8")
    print(f"[DONE] Assembled reviewer_reproducibility_package/ ({len(pkg_hashed)} files hashed)", flush=True)


def build_workspace_manifest() -> None:
    v5_sha = sha256_file(V5_PDF)
    v6_sha = sha256_file(V6_PDF)
    v7_sha = sha256_file(V7_PDF)
    assert v5_sha == V5_SHA_EXPECTED, f"CRITICAL: v5 PDF SHA mismatch! {v5_sha}"
    assert v6_sha == V6_SHA_EXPECTED, f"CRITICAL: v6 PDF SHA mismatch! {v6_sha}"
    assert v7_sha == V7_SHA_EXPECTED, f"CRITICAL: v7 PDF SHA mismatch! {v7_sha}"

    files_to_hash: list[Path] = []
    for top in (
        "manuscript_d4_v8_nature_water.md",
        "manuscript_d4_v8_nature_water.pdf",
        "supplementary_d4_v8_nature_water.md",
        "supplementary_d4_v8_nature_water.pdf",
        "REPORTING_SUMMARY_OFFICIAL_D4_v8.md",
        "REPORTING_SUMMARY_OFFICIAL_D4_v8.pdf",
        "COVER_LETTER_D4_v8_NATURE_WATER.md",
        "COVER_LETTER_D4_v8_NATURE_WATER.pdf",
        "REFEREE_RESPONSE_v8.md",
    ):
        fp = V8_DIR / top
        if fp.exists():
            files_to_hash.append(fp)

    for sub, pat in [
        ("scripts", "*.py"),
        ("results", "*.json"),
        ("tables", "*.csv"),
        ("figures", "*.*"),
        ("data", "*.json"),
        ("data_raw", "*.json"),
        ("tests", "*.py"),
        ("audit_renders", "*.png"),
    ]:
        d = V8_DIR / sub
        if d.exists():
            files_to_hash.extend(sorted(p for p in d.glob(pat) if p.is_file()))

    # Include reviewer_reproducibility_package manifest itself
    rev_m = PKG_DIR / "SHA256SUMS_REVIEWER.json"
    if rev_m.exists():
        files_to_hash.append(rev_m)

    hashed = {}
    for fp in files_to_hash:
        rel = fp.relative_to(V8_DIR).as_posix()
        hashed[rel] = {"bytes": fp.stat().st_size, "sha256": sha256_file(fp)}

    manifest = {
        "generated_utc": datetime.now(UTC).isoformat(),
        "workspace": str(V8_DIR),
        "v5_untouched_check": {"path": str(V5_PDF), "sha256": v5_sha, "matches_exact_pinned_sha": v5_sha == V5_SHA_EXPECTED},
        "v6_untouched_check": {"path": str(V6_PDF), "sha256": v6_sha, "matches_exact_pinned_sha": v6_sha == V6_SHA_EXPECTED},
        "v7_untouched_check": {"path": str(V7_PDF), "sha256": v7_sha, "matches_exact_pinned_sha": v7_sha == V7_SHA_EXPECTED},
        "n_files_hashed": len(hashed),
        "files": hashed,
    }
    out_p = V8_DIR / "SHA256SUMS.json"
    out_p.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"[DONE] Hashed {len(hashed)} v8 files -> {out_p} (v5, v6, AND v7 100% untouched verified!)", flush=True)


def main() -> None:
    build_reviewer_package()
    build_workspace_manifest()


if __name__ == "__main__":
    main()
