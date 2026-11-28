"""Comprehensive automated verification suite for D4 v5 (Nature Water Analysis submission-ready revision)."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from pypdf import PdfReader

BASE_DIR = Path(r"D:\AI_Science\antigravity\d4_boost_nocturnal_river_hypoxia_20261125")
PROC_DIR = BASE_DIR / "data" / "processed"
RES_DIR = BASE_DIR / "results"
TBL_DIR = BASE_DIR / "tables"
FIG_DIR = BASE_DIR / "figures"

KNOWN_FORENSIC_EXCLUDED = {
    "0212880025", "03220510", "421401121480900", "03036000",
    "02292900", "02266495", "02079500", "03431091", "05406479",
    "02110704", "01477050", "02110701", "02135060",
}


def _load_module(script_name: str):
    path = BASE_DIR / "scripts" / script_name
    spec = importlib.util.spec_from_file_location(script_name.replace(".py", ""), path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------------------
# 1. Mathematical, Solar Geometry, Kaplan-Meier & True Contiguous Episode Unit Tests
# ---------------------------------------------------------------------------
def test_solar_boundaries_and_equinox_solstice_symmetry() -> None:
    mod11 = _load_module("11_loro_and_sensitivity_analysis.py")
    sr_eq, ss_eq = mod11.solar_boundaries(40.0, pd.Timestamp("2023-03-21"))
    assert 340.0 < sr_eq < 380.0
    assert 1060.0 < ss_eq < 1100.0
    sr_28, ss_28 = mod11.solar_boundaries(28.0, pd.Timestamp("2023-06-21"))
    sr_52, ss_52 = mod11.solar_boundaries(52.0, pd.Timestamp("2023-06-21"))
    assert sr_52 < sr_28 < 330.0
    assert ss_52 > ss_28 > 1110.0


def test_kaplan_meier_and_true_contiguous_vs_adjacent_night_episodes_unit() -> None:
    mod11 = _load_module("11_loro_and_sensitivity_analysis.py")
    mod12 = _load_module("12_operational_protocol_decision_analysis.py")

    # KM sanity
    km = mod11.kaplan_meier_quantiles(np.array([2.0, 4.0, 6.0, 8.0]), np.array([1, 1, 1, 1]))
    assert km["median_hr"] == 4.0
    assert km["censored_pct"] == 0.0
    km_c = mod11.kaplan_meier_quantiles(np.array([2.0, 4.0, 6.0]), np.array([0, 0, 0]))
    assert km_c["median_hr"] is None
    assert km_c["surv_at_6h_pct"] == 100.0

    # Adjacent-night cluster IDs merge consecutive days
    days = np.array([10, 11, 12, 13, 15, 16])
    mask = np.array([True, True, True, False, True, True])
    ncl_ids = mod12.assign_adjacent_night_cluster_ids(days, mask)
    np.testing.assert_array_equal(ncl_ids, np.array([1, 1, 1, 0, 2, 2]))

    # True contiguous cross-midnight episode IDs:
    # Bout 1 spans midnight continuously (23:45 to 00:30); recovers at 00:45; Bout 2 starts at 01:00; gap breaks Bout 3!
    solar = np.array([1425.0, 1440.0, 1455.0, 1470.0, 1485.0, 1500.0, 1515.0, 1600.0, 1615.0])
    vals = np.array([4.2, 4.1, 4.0, 4.3, 6.2, 4.5, 4.4, 4.1, 4.2])
    true_ids = mod12.assign_true_contiguous_episode_ids(solar, vals, threshold=5.0, max_gap_min=22.5)
    np.testing.assert_array_equal(true_ids, np.array([1, 1, 1, 1, 0, 2, 2, 3, 3]))


def test_benson_krause_and_fwl_econometric_unit_guards() -> None:
    mod5 = _load_module("05_econometric_hydrologic_suite.py")
    temps = np.array([0.0, 10.0, 20.0, 30.0])
    calc = mod5.benson_krause_do_sat_1atm(temps)
    np.testing.assert_allclose(calc, np.array([14.621, 11.288, 9.092, 7.559]), atol=0.015)

    rng = np.random.default_rng(42)
    n = 360
    ym = np.repeat([f"2021-{m:02d}" for m in range(5, 11)], n // 6)
    temp = rng.normal(22.0, 3.0, n)
    log_q = rng.normal(6.0, 0.8, n)
    y = -0.22 * temp + 0.12 * log_q + rng.normal(0.0, 0.2, n)
    df = pd.DataFrame({"ym": ym, "temp": temp, "log_q": log_q, "y": y})
    fwl_res = mod5.fit_within_ym_full_betas(df, ["y"], ["temp", "log_q"], min_days=100)
    assert fwl_res is not None
    X_sm = pd.concat([df[["temp", "log_q"]], pd.get_dummies(df["ym"], dtype=float)], axis=1)
    sm_fit = sm.OLS(df["y"], X_sm).fit()
    np.testing.assert_allclose(fwl_res["y"], sm_fit.params[["temp", "log_q"]].values, atol=1e-10)


# ---------------------------------------------------------------------------
# 2. Data Hygiene & Screened Network Integrity
# ---------------------------------------------------------------------------
def test_screened_networks_free_of_forensic_dams_and_salinity() -> None:
    meta = pd.read_csv(PROC_DIR / "conus_valid_rivers_meta.csv", dtype={"site_no": str, "huc2": str})
    iv_meta = pd.read_csv(PROC_DIR / "conus_iv_rivers_meta.csv", dtype={"site_no": str, "huc2": str})
    assert len(meta) == 397
    assert len(iv_meta) == 139
    assert (meta["site_tp_cd"] == "ST").all()
    assert (meta["is_brackish_spcond_gt5000"] == 0).all()
    for df_chk in (meta, iv_meta):
        assert not KNOWN_FORENSIC_EXCLUDED.intersection(set(df_chk["site_no"].str.strip()))


# ---------------------------------------------------------------------------
# 3. Round-2 v5 Core Invariants: LORO, WQP Metadata & Site-Night Denominators, UK EA Clock
# ---------------------------------------------------------------------------
def test_v5_loro_parity_and_wqp_metadata_and_site_night_denominators() -> None:
    r11 = json.loads((RES_DIR / "11_loro_and_sensitivity.json").read_text(encoding="utf-8"))
    us = r11["loro_primary"]["USGS"]
    uk = r11["loro_primary"]["EA"]
    assert us["n_sites"] == 139 and us["n_nights"] == 87_785
    assert uk["n_sites"] == 65 and uk["n_nights"] == 27_635

    us5, uk5 = us["thresholds"]["5"], uk["thresholds"]["5"]
    assert us5["shared_n_ref_pos"] == 8499 and us5["loro_n_ref_pos"] == 8462 and us5["shared_minus_loro_dropped_nights"] == 37
    assert uk5["shared_n_ref_pos"] == 2472 and uk5["loro_n_ref_pos"] == 2360 and uk5["shared_minus_loro_dropped_nights"] == 112
    assert abs(us5["loro_dawn_minus_afternoon_95_pp"][0] - 49.47) < 0.02
    assert abs(uk5["loro_dawn_minus_afternoon_95_pp"][0] - 35.13) < 0.02

    # WQP strict Accepted + Routine + Water audit & exact Round-2 denominators
    wqp = r11["real_wqp_grab_audit"]
    assert wqp["raw_iv_metadata_filter_audit"]["n_sediment_rows_excluded"] == 2
    ca = wqp["colocated_audit"]
    assert ca["raw_unfiltered_v4_parity"]["n_pairs"] == 1287
    assert ca["raw_unfiltered_v4_parity"]["same_minute_n"] == 730
    assert ca["raw_unfiltered_v4_parity"]["same_minute_and_identical_n"] == 210
    assert ca["clean_accepted_routine_water_all"]["n_pairs"] == 851
    assert abs(ca["clean_accepted_routine_water_all"]["pearson_r"] - 0.967) < 0.002
    assert ca["clean_accepted_routine_water_all"]["predawn_2h_4_to_6_mgL_n"] == 0
    assert ca["clean_cross_section_methods_only"]["n_pairs"] > 700
    assert ca["clean_cross_section_non_identical"]["pearson_r"] > 0.94
    assert ca["threshold_neighborhood_4_to_6_mgL_clean"]["n_pairs"] >= 80
    assert ca["threshold_neighborhood_4_to_6_mgL_clean"]["binary_lt5_agreement_pct"] > 85.0

    # Exact deduplicated site-night denominators (raw parity + clean)
    raw_d = wqp["actual_agency_visit_detection_raw_v4_parity"]
    assert raw_d["n_matched_visits"] == 1112 and raw_d["n_distinct_site_solar_days"] == 936
    assert raw_d["visit_level_lt5_positive_visits"] == 82 and raw_d["lt5_n_distinct_site_nights"] == 72
    assert raw_d["visit_level_actionable_2h_visits"] == 71 and raw_d["actionable_2h_n_distinct_site_nights"] == 62

    cl_d = wqp["actual_agency_visit_detection_clean_accepted_routine_water"]
    assert cl_d["n_distinct_site_solar_days"] == 635
    assert cl_d["lt5_n_distinct_site_nights"] == 49
    assert cl_d["actionable_2h_n_distinct_site_nights"] == 43

    # Official UK Environment Agency WQA clock (zero U.S. borrowing!)
    uk_c = wqp["uk_ea_wqa_clock"]
    assert uk_c["available"] is True
    assert uk_c["routine_statutory_2012_2024"]["n_visits"] > 200_000
    assert uk_c["routine_statutory_2012_2024"]["pct_work_08_17_local"] > 95.0


# ---------------------------------------------------------------------------
# 4. Round-2 v5 True Contiguous Episodes, Deduplicated KM Bounds, Confirmation Delays & Drift
# ---------------------------------------------------------------------------
def test_v5_true_episodes_dedup_km_confirmation_delays_and_fault_injection() -> None:
    r11 = json.loads((RES_DIR / "11_loro_and_sensitivity.json").read_text(encoding="utf-8"))
    te_us = r11["true_contiguous_episodes_and_delays"]["USGS"]
    te_uk = r11["true_contiguous_episodes_and_delays"]["EA"]

    # Exact consecutive-night temporal disconnection verification (matches Round-2 audit!)
    assert te_us["consecutive_actionable_night_audit"]["consecutive_night_pairs"] == 6207
    assert te_us["consecutive_actionable_night_audit"]["temporally_separated_pairs"] == 4438
    assert te_uk["consecutive_actionable_night_audit"]["consecutive_night_pairs"] == 1646
    assert te_uk["consecutive_actionable_night_audit"]["temporally_separated_pairs"] == 978

    # Deduplicated cross-day KM duration with bootstrap CIs & missingness lower/upper bounds
    for te in (te_us, te_uk):
        d5 = te["deduplicated_cross_day_by_threshold"]["5"]
        lo = d5["missingness_lower_median_iqr_hr"][1]
        mid = d5["midpoint_median_iqr_hr"][1]
        hi = d5["missingness_upper_median_iqr_hr"][1]
        km_med = d5["km_dedup_cross_day"]["median_hr"]
        bci = d5["km_dedup_cross_day"]["bootstrap_ci95"]["median_hr"]
        assert lo <= mid <= hi
        assert bci[0] <= km_med <= bci[1]
        assert km_med >= 8.0

    # Confirmation delays (30 / 60 / 120 min): 120m eliminates short <2h FA and matches ~3.0h US / ~2.0h England
    del_us = te_us["telemetry_confirmation_delay_audit_lt5"]["by_delay_min"]
    del_uk = te_uk["telemetry_confirmation_delay_audit_lt5"]["by_delay_min"]
    assert abs(del_us["120"]["matched_night_nominal_median_lead_nadir_hr"] - 3.0) < 0.05
    assert abs(del_uk["120"]["matched_night_nominal_median_lead_nadir_hr"] - 2.0) < 0.05
    assert del_us["120"]["short_lt2h_false_alarm_rate_pct"] == 0.0
    assert del_uk["120"]["short_lt2h_false_alarm_rate_pct"] == 0.0
    assert del_us["30"]["short_lt2h_false_alarm_rate_pct"] > del_us["60"]["short_lt2h_false_alarm_rate_pct"] > 0.0

    # Nadir drift & synthetic fault injection
    assert r11["cadence_downsampling"]["USGS"]["nadir_timing_drift"]["15m_to_60m"]["abs_median_min"] >= 15.0
    assert r11["cadence_downsampling"]["USGS"]["fault_injection"]["burst2h_10pct"]["loro_dawn_minus_afternoon_95_pp"][0] > 48.0


# ---------------------------------------------------------------------------
# 5. Round-2 v5 Leak-Free Real-Calendar Operational Scenarios & Strategy-Specific Lead Times
# ---------------------------------------------------------------------------
def test_v5_leakfree_real_calendar_scenarios_and_strategy_specific_lead_times() -> None:
    r12 = json.loads((RES_DIR / "12_operational_protocol_decision.json").read_text(encoding="utf-8"))
    t3 = pd.read_csv(TBL_DIR / "table3_nw_equal_budget_protocols.csv")

    for net in ("USGS", "EA"):
        sc = r12["networks"][net]
        # Verify strict annual data-freeze invariant (<= Year t-1, NO mean_temp or median_spcond!)
        for frow in sc["data_freeze_table"]:
            eval_yr = int(frow["eval_year"])
            assert frow["decision_date"] == f"{eval_yr}-04-01"
            assert int(frow["clock_train_years"][1]) <= eval_yr - 1
            assert int(frow["risk_train_years"][1]) <= eval_yr - 1
            assert "mean_temp" not in frow["geo_static_features"]
            assert "median_spcond" not in frow["geo_static_features"]

        b24 = sc["equal_dollar_budget"]["budget_24_dayeq"]
        g = b24["grab_by_night_multiplier"]["m_1p75"]
        pci = b24["paired_diff_ci_vs_country_clock_b24"]

        # Outage days actually incurred visit costs (>0% outage visits!)
        assert g["empirical_country_clock"]["outage_visit_fraction_pct"] > 3.0

        # Dark pre-dawn loses to official country clock at 1.75x; first-light beats both!
        assert g["predawn_sr_m30"]["true_episodes_per_100_dayeq"] < g["empirical_country_clock"]["true_episodes_per_100_dayeq"]
        assert g["first_light_sr_p30"]["true_episodes_per_100_dayeq"] > g["empirical_country_clock"]["true_episodes_per_100_dayeq"]

        # Deployable Year-1 finite-visit screening beats BOTH official clock AND random sonde placement with Basin x Year CI > 0!
        y1_ci_rnd = pci["sonde_prior_finite_visit_top20pct_plus_firstlight"]["vs_random_sonde_basin_year_cr1"]
        y1_ci_clk = pci["sonde_prior_finite_visit_top20pct_plus_firstlight"]["vs_country_clock_basin_year_cr1"]
        assert y1_ci_rnd["ci95"][0] > 0.0 and y1_ci_clk["ci95"][0] > 0.0

        # Leak-free static geography does NOT falsely claim significance over random sonde placement!
        geo_ci_rnd = pci["sonde_loor_prior_static_geo_top20pct"]["vs_random_sonde_basin_year_cr1"]
        assert geo_ci_rnd["ci95"][0] < 0.0 < geo_ci_rnd["ci95"][1]

        # Strategy-specific lead time invariant: hybrid strategies MUST NOT all share an identical copied value!
        sub_hyb = t3[(t3["network"].str.contains("United" if net == "USGS" else "England")) & (t3["protocol_type"] == "Hybrid Sonde")]
        assert sub_hyb["lead_nadir_60m_hr"].nunique() >= 2, f"Copied lead times detected in Table 3 for {net}!"
        assert sub_hyb["pre_nadir_60m_pct"].nunique() >= 3

    # England explicit daytime window sensitivity grid present
    assert "uk_window_09_16_uniform" in r12["networks"]["EA"]["equal_dollar_budget"]["budget_24_dayeq"]["uk_daytime_window_sensitivity"]


# ---------------------------------------------------------------------------
# 6. Zero-NaN Tables, Strict Nature Water Analysis Limits, Authorship, DOIs, PDF Zero-Leaks & SHA-256
# ---------------------------------------------------------------------------
def test_all_v5_tables_zero_nans() -> None:
    v5_tables = [
        "table1_nw_loro_cross_network.csv",
        "table2_nw_robustness_holdout_cadence.csv",
        "table3_nw_equal_budget_protocols.csv",
        "table_s1_station_coverage_attrition.csv",
        "table_s2_coverage_by_cadence_month.csv",
        "table_s3_censoring_km_duration.csv",
        "table_s4_cost_sensitivity_grid.csv",
        "table_s5_wqp_metadata_audit.csv",
        "table_s6_data_freeze_and_confirm_delays.csv",
    ]
    for fn in v5_tables:
        p = TBL_DIR / fn
        assert p.exists(), f"Missing table: {fn}"
        df = pd.read_csv(p)
        assert len(df) > 0
        assert int(df.isna().sum().sum()) == 0, f"NaNs found in {fn}"


def test_nature_water_format_limits_authorship_parity_and_dois() -> None:
    md = (BASE_DIR / "manuscript_d4_boost.md").read_text(encoding="utf-8")

    # Strict Nature Water Analysis Abstract (100-150 words, unreferenced) & Main Body (<=4,000 words)
    abs_sec = md.split("## Abstract\n\n", 1)[1].split("\n\n---", 1)[0].strip()
    wc_abs = len(abs_sec.split())
    assert 100 <= wc_abs <= 150, f"Markdown Abstract word count {wc_abs} outside 100-150!"
    assert "et al." not in abs_sec and "doi.org" not in abs_sec

    body_sec = md.split("## Introduction", 1)[1].split("## Methods", 1)[0]
    body_lines = [ln for ln in body_sec.splitlines() if not ln.startswith(("|", "<!--", "**Table ", "*Notes:*"))]
    wc_body = len("\n".join(body_lines).split())
    assert wc_body <= 4000, f"Main body word count {wc_body} exceeds 4,000!"

    # <= 8 Main display items (4 Figures + 3 Tables = 7)
    n_figs = len(re.findall(r"<!--\s*FIGURE:", md))
    n_tbls = len(re.findall(r"^\*\*Table \d+\.", md, re.MULTILINE))
    assert n_figs == 4 and n_tbls == 3 and (n_figs + n_tbls) <= 8

    # Exact required authorship block and zero leaked internal metadata
    assert "Zijian Zeng" in md
    assert "Institute of Computer Science and Digital Innovation, UCSI University, Kuala Lumpur, 56000, MALAYSIA" in md
    assert "zijianzeng@foxmail.com; 1002266693@ucsiuniversity.edu.my" in md
    for forbidden in ("Target Venue", "Target Journal", "Target Format", "Track A", "Track B", "Manuscript ID", "matching the ±0.20", "matching the $\\pm 0.20"):
        assert forbidden not in md, f"Forbidden text leaked in manuscript: {forbidden}"

    # Required citations (Blaszczak 2023, Elfferich 2024, USGS TM1-D3 & TM9-A6.2, Ontario guidance)
    assert "ontario.ca/page/aquatic-ecosystem-assessments-rivers" in md
    refs = json.loads((PROC_DIR / "verified_references.json").read_text(encoding="utf-8"))
    verified_dois = {str(v["doi"]).lower() for v in refs.values() if v.get("doi")}
    cited_dois = {d.lower().rstrip(".,);") for d in re.findall(r"https://doi\.org/([^\s)]+)", md)}
    assert len(cited_dois) >= 16
    assert not (cited_dois - verified_dois), f"Unverified DOIs cited: {cited_dois - verified_dois}"
    for req_doi in ("10.1002/lol2.10297", "10.1016/j.scitotenv.2024.176626", "10.3133/tm1d3", "10.3133/tm9a6.2"):
        assert req_doi in cited_dois


def test_v5_figures_pdfs_abstract_pdf_wordcount_zero_leaks_and_sha256() -> None:
    for stem in (
        "fig1_nw_monitoring_clock_and_coverage",
        "fig2_nw_loro_cross_network_validation",
        "fig3_nw_censoring_duration_and_leadtime",
        "fig4_nw_equal_budget_protocol_frontier",
    ):
        assert (FIG_DIR / f"{stem}.png").stat().st_size > 60_000
        assert (FIG_DIR / f"{stem}.pdf").stat().st_size > 15_000

    for pdf_name, min_pages in [
        ("manuscript_d4_boost.pdf", 10),
        ("manuscript_d4_nature_water.pdf", 10),
        ("supplementary_d4_nature_water.pdf", 6),
    ]:
        pdf_p = BASE_DIR / pdf_name
        assert pdf_p.exists() and pdf_p.stat().st_size > 200_000
        reader = PdfReader(str(pdf_p))
        assert len(reader.pages) >= min_pages
        txt = "\n".join((p.extract_text() or "") for p in reader.pages)
        for pat in (r"\\[A-Za-z]+", r"\$\$", r"\*\*", r"\|---", r"&amp;", r"Track\s+[AB]", r"Target\s+Journal"):
            assert not re.search(pat, txt), f"Leaked token {pat} in {pdf_name}"
        if pdf_name == "manuscript_d4_boost.pdf":
            p1 = reader.pages[0].extract_text() or ""
            m_abs = re.search(r"Abstract\s+(.*?)\s+Introduction", p1, re.DOTALL)
            assert m_abs is not None
            pdf_abs_wc = len(m_abs.group(1).strip().split())
            assert 100 <= pdf_abs_wc <= 150, f"PDF-extracted Abstract word count {pdf_abs_wc} outside 100-150!"

    manifest = json.loads((BASE_DIR / "SHA256SUMS.json").read_text(encoding="utf-8"))
    assert manifest["n_files_hashed"] >= 40
    for rel, info in manifest["files"].items():
        fp = BASE_DIR / rel
        assert fp.exists(), f"Missing hashed file: {rel}"
        assert hashlib.sha256(fp.read_bytes()).hexdigest() == info["sha256"], f"SHA-256 mismatch: {rel}"
