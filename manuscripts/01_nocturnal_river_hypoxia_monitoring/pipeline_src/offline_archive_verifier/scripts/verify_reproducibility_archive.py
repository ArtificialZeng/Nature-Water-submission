"""Standalone offline verification script for the DAPR Reproducibility Archive.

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
    k40 = s9[s9["cohort_or_scenario"].str.contains(r"Cost Band \(K40")]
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
