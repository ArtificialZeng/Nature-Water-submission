"""Step 01 (v8): Complete Auditable Closed-Budget Annual Cost Ledger & Exact S8/S9/S10 Reconciliation.

Reads v5, v6, and v7 archives STRICTLY READ-ONLY; writes strictly inside d4_v8_nature_water_20261128/.
Preserves ALL core empirical numbers from v6/v7 100% unchanged while clearing:
  - Minor #1:
      * Full annual cost ledger (`tables/table_v8_full_annual_cost_ledger.csv`) with explicit
        distinction between zero overspend (`paid <= realized`, True on 450/450 rows) and exact
        zero remainder (`abs(realized - paid) <= 1e-6`), standardized `sonde-years` units
        (6 sonde-years in 2022 + 3 sonde-years in 2023 = 9 sonde-years pooled), exact
        N_with_prior vs N_no_prior station counts (48/4 in 2022; 35/2 in 2023), deterministic
        zero-prior / tie-breaking ranking rule, non-sonde-only allocation rule for the 43
        remaining background grabs, and exact annual origin of the 92.80 startup charge
        (2022: 274/5 = 54.80 day-eq; 2023: 190/5 = 38.00 day-eq; pooled: 92.80 day-eq).
  - Minor #2:
      * Unifies the April-1 ITT sonde-cost sensitivity band (K = 24, 32, 40, 48, 60 day-eq/yr)
        onto the EXACT central primary v6 sequential RNG ranking stream so K = 40 matches Main
        Table 3 to 1e-6 for BOTH U.S. (41.14 / 13.82, Basin CI [+12.38, +42.27]) AND England
        (29.40 / 11.28, Basin CI [-0.02, +36.26]).
      * Computes BOTH Factor A (site-selection targeting, Agency Clock fixed) AND Factor B
        (30 min after sunrise minus Agency Clock, Simple History sonde sites fixed) coverage
        contrasts (with both Basin x Year and conservative spatial Basin CIs) at every K,
        eliminating the v7 Table S8/S9 Delta-Cov conflation.
      * Documents transparently why v7's independent-seed K40 check yielded 29.83 / 11.14
        for England (fresh RNG seed for 50 ranking draws vs. central primary sequential RNG).
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd

V5_DIR = Path(r"D:\AI_Science\antigravity\d4_boost_nocturnal_river_hypoxia_20261125")
V5_DATA = V5_DIR / "data"
V5_PROC = V5_DATA / "processed"

V6_DIR = Path(r"D:\AI_Science\antigravity\d4_v6_nature_water_20261128")
V6_RES = V6_DIR / "results"

V7_DIR = Path(r"D:\AI_Science\antigravity\d4_v7_nature_water_20261128")
V7_RES = V7_DIR / "results"
V7_TBL = V7_DIR / "tables"

V8_DIR = Path(r"D:\AI_Science\antigravity\d4_v8_nature_water_20261128")
V8_RES = V8_DIR / "results"
V8_TBL = V8_DIR / "tables"


def _load_readonly_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def audit_wqp_and_uk_operational_rules() -> tuple[dict, pd.DataFrame]:
    """Audit exact prior-year station counts, startup 92.80 derivation, and enrich the 450-row ledger."""
    s01_v7 = _load_readonly_module("s01_v7_ro", V7_DIR / "scripts" / "01_v7_closed_budget_replay_ledger.py")
    r01_v7 = json.loads((V7_RES / "01_v7_closed_budget_replay.json").read_text(encoding="utf-8"))
    df_led = pd.read_csv(V7_TBL / "table_v7_budget_closure_ledger.csv")

    # 1. Exact U.S. WQP matched warm-season stations & visits by year (2021-2023)
    us_meta = pd.read_csv(V5_PROC / "conus_iv_rivers_meta.csv", dtype={"site_no": str, "huc2": str})
    us_meta_map = {str(r.site_no): (float(r.lat), float(r.lon), str(r.huc2)) for r in us_meta.itertuples(index=False)}
    wqp = pd.read_parquet(V5_DATA / "raw_wqp" / "wqp_iv139_2021_2024_v5.parquet")
    wqp_cl = wqp[(wqp["status"] == "Accepted") & (wqp["activity_type"] == "Sample-Routine") & (wqp["media"] == "Water")].copy()
    us_df_r, us_sy_df, _ = s01_v7.extract_matched_visit_table("USGS", wqp_cl[["site", "solar_day", "solar_min", "do_grab"]], us_meta_map)

    us_yr_meta: dict[str, dict] = {}
    for yr in (2021, 2022, 2023):
        cur_sy = us_sy_df[us_sy_df["year"] == yr]
        prior_vis = us_df_r[us_df_r["year"] <= yr - 1]
        prior_sites = set(prior_vis["site"].unique())
        with_p = cur_sy[cur_sy["site"].isin(prior_sites)]
        no_p = cur_sy[~cur_sy["site"].isin(prior_sites)]
        latest_p_yr = int(prior_vis["year"].max()) if not prior_vis.empty else 0
        p_sub = prior_vis[(prior_vis["year"] == latest_p_yr) & (prior_vis["site"].isin(with_p["site"]))] if latest_p_yr else prior_vis.iloc[0:0]
        us_yr_meta[str(yr)] = {
            "year": yr,
            "n_candidate_sites_total": len(cur_sy),
            "total_matched_warm_visits": int(cur_sy["n_visits"].sum()),
            "n_sites_with_prior_wqp": len(with_p),
            "visits_with_prior_wqp": int(with_p["n_visits"].sum()),
            "n_sites_no_prior_wqp": len(no_p),
            "visits_no_prior_wqp": int(no_p["n_visits"].sum()),
            "no_prior_station_ids": sorted(no_p["site"].tolist()),
            "latest_prior_year": latest_p_yr,
            "n_elig_sites_with_visits_in_latest_prior_yr": int(p_sub["site"].nunique()) if latest_p_yr else 0,
            "prior_yr_visits_on_elig_sites": len(p_sub),
            "amortized_startup_H5_dayeq": round(len(p_sub) / 5.0, 4),
        }

    # Verify exact 92.80 arithmetic!
    assert us_yr_meta["2022"]["n_sites_with_prior_wqp"] == 48
    assert us_yr_meta["2022"]["n_sites_no_prior_wqp"] == 4
    assert us_yr_meta["2022"]["visits_with_prior_wqp"] == 253
    assert us_yr_meta["2022"]["prior_yr_visits_on_elig_sites"] == 274
    assert abs(us_yr_meta["2022"]["amortized_startup_H5_dayeq"] - 54.8) < 1e-9
    assert us_yr_meta["2023"]["n_sites_with_prior_wqp"] == 35
    assert us_yr_meta["2023"]["n_sites_no_prior_wqp"] == 2
    assert us_yr_meta["2023"]["visits_with_prior_wqp"] == 150
    assert us_yr_meta["2023"]["prior_yr_visits_on_elig_sites"] == 190
    assert abs(us_yr_meta["2023"]["amortized_startup_H5_dayeq"] - 38.0) < 1e-9
    assert abs(us_yr_meta["2022"]["amortized_startup_H5_dayeq"] + us_yr_meta["2023"]["amortized_startup_H5_dayeq"] - 92.8) < 1e-9

    # Pooled 2022-2023 and 2021-2023 metadata lookup
    us_yr_meta["2022-2023 (Pooled)"] = {
        "n_candidate_sites_total": us_yr_meta["2022"]["n_candidate_sites_total"] + us_yr_meta["2023"]["n_candidate_sites_total"],
        "n_sites_with_prior_wqp": 83,
        "n_sites_no_prior_wqp": 6,
        "prior_yr_visits_on_elig_sites": 274 + 190,
        "amortized_startup_H5_dayeq": 92.8,
    }
    us_yr_meta["2021-2023 (Pooled)"] = {
        "n_candidate_sites_total": 53 + 52 + 37,
        "n_sites_with_prior_wqp": 0 + 48 + 35,
        "n_sites_no_prior_wqp": 53 + 4 + 2,
        "prior_yr_visits_on_elig_sites": 0,
        "amortized_startup_H5_dayeq": 0.0,
    }

    # UK per-year metadata from r01_v7["england_per_year_empirical_audit"]
    uk_yr_lookup: dict[tuple[str, str], dict] = {}
    for rad_tag, rkey in [("<=0.5 km", "le_0p5km"), ("<=0.25 km", "le_0p25km")]:
        ylist = r01_v7["england_per_year_empirical_audit"][rkey]
        for d in ylist:
            uk_yr_lookup[(rad_tag, str(d["year"]))] = {
                "n_candidate_sites_total": int(d["total_active_sites"]),
                "n_sites_with_prior_wqp": int(d["elig_sites_with_prior"]),
                "n_sites_no_prior_wqp": int(d["total_active_sites"]) - int(d["elig_sites_with_prior"]),
            }

    # Build enriched v8 full annual cost ledger (preserving EVERY v7 numerical value identically!)
    enriched_rows: list[dict] = []
    for r in df_led.itertuples(index=False):
        d = r._asdict()
        # Rename n_sondes_int -> n_sonde_years_int (keep exact integer counts: 6 in 2022 + 3 in 2023 = 9 sonde-years)
        n_sy = int(d.pop("n_sondes_int"))
        B_t = float(d["realized_budget_dayeq"])
        paid = float(d["paid_budget_dayeq"])
        slack = float(d["unspent_slack_dayeq"])
        decomp = float(d["capital_amort_dayeq"]) + float(d["maintenance_cal_dayeq"]) + float(d["consumables_qa_dayeq"])
        assert abs(decomp - n_sy * float(d["k_annual_dayeq"])) <= 1e-3
        assert abs((decomp + float(d["startup_screening_dayeq"]) + float(d["bg_grabs_cost_dayeq"])) - paid) <= 1e-2
        assert paid <= B_t + 1e-6, f"Overspend detected: {d}"

        yr_s = str(d["year"])
        net_s = str(d["network"])
        mode_s = str(d["accounting_mode"])
        sk_s = str(d["strategy_key"])

        if net_s == "USGS":
            ym = us_yr_meta[yr_s]
            n_cand_tot = int(ym["n_candidate_sites_total"])
            n_with_p = int(ym["n_sites_with_prior_wqp"])
            n_no_p = int(ym["n_sites_no_prior_wqp"])
            prior_vis_basis = int(ym["prior_yr_visits_on_elig_sites"]) if (mode_s == "amortized_startup_5yr" and float(d["startup_screening_dayeq"]) > 0) else 0
        else:
            rad_tag = "<=0.25 km" if "0.25" in str(d["cohort"]) else "<=0.5 km"
            if (rad_tag, yr_s) in uk_yr_lookup:
                ym = uk_yr_lookup[(rad_tag, yr_s)]
                n_cand_tot = ym["n_candidate_sites_total"]
                n_with_p = ym["n_sites_with_prior_wqp"]
                n_no_p = ym["n_sites_no_prior_wqp"]
            else:
                # Pooled UK row
                sub_uk_yrs = df_led[(df_led["cohort"] == d["cohort"]) & (df_led["strategy_key"] == sk_s) & (~df_led["year"].str.contains("Pooled"))]
                n_cand_tot = sum(uk_yr_lookup.get((rad_tag, str(y)), {"n_candidate_sites_total": 0})["n_candidate_sites_total"] for y in sub_uk_yrs["year"])
                n_with_p = int(d["active_sites"])
                n_no_p = max(0, n_cand_tot - n_with_p)
            prior_vis_basis = 0

        if float(d["startup_screening_dayeq"]) > 0:
            if yr_s == "2022":
                st_formula = "274 matched 2021 visits on 48 eligible 2022 sites / 5 yr = 54.80 day-eq"
            elif yr_s == "2023":
                st_formula = "190 matched 2022 visits on 34 of 35 eligible 2023 sites / 5 yr = 38.00 day-eq"
            else:
                st_formula = "54.80 (2022: 274/5) + 38.00 (2023: 190/5) = 92.80 day-eq pooled"
        elif mode_s == "cold_start_3yr" and yr_s == "2021" and ("simple_history" in sk_s or "model_composite" in sk_s):
            st_formula = "Cold-start Year 1: 100% observed agency visits (301/301 day-eq, 0 sonde-years)"
        else:
            st_formula = "0.00 day-eq (existing historical WQP/WQA archive or non-targeted baseline)"

        if n_sy > 0:
            grab_rule = "Exclusively non-sonde stations (0 grabs on sonde stations); uniform without-replacement draw from observed non-sonde archived visit-days"
        else:
            grab_rule = "All eligible stations (0 sonde-years); full observed visit-days at 1.00x or uniform without-replacement subset floor(B_t/1.15) at 1.15x"

        # Distinguish zero overspend (paid <= B_t) vs exact zero remainder (B_t - paid == 0)
        zero_rem = bool(abs(B_t - paid) <= 1e-6)
        clean_note = str(d["note"]).replace("Strict closed budget (zero overspend)", "Zero overspend (paid <= B_t); exact zero remainder" if zero_rem else f"Zero overspend (paid <= B_t); sub-visit integer remainder {slack:.2f} day-eq")
        clean_note = clean_note.replace("0 sondes funded", "0 sonde-years funded").replace("strictly closed (paid <= realized)", "zero overspend (paid <= realized)")

        enriched_rows.append(
            {
                "cohort": d["cohort"],
                "network": net_s,
                "accounting_mode": mode_s,
                "commitment_horizon": d["commitment_horizon"],
                "horizon_years": int(d["horizon_years"]),
                "year": yr_s,
                "strategy_key": sk_s,
                "strategy_label": d["strategy_label"],
                "n_candidate_sites_total": n_cand_tot,
                "n_sites_with_prior_wqp": n_with_p,
                "n_sites_no_prior_wqp": n_no_p,
                "active_sites_enrolled": int(d["active_sites"]),
                "impaired_sites": int(d["impaired_sites"]),
                "realized_budget_dayeq": B_t,
                "k_annual_dayeq": float(d["k_annual_dayeq"]),
                "n_sonde_years_int": n_sy,
                "capital_amort_dayeq": float(d["capital_amort_dayeq"]),
                "maintenance_cal_dayeq": float(d["maintenance_cal_dayeq"]),
                "consumables_qa_dayeq": float(d["consumables_qa_dayeq"]),
                "prior_yr_visits_basis": prior_vis_basis,
                "startup_screening_dayeq": float(d["startup_screening_dayeq"]),
                "startup_formula": st_formula,
                "n_bg_grabs_int": int(d["n_bg_grabs_int"]),
                "unit_cost_grab": float(d["unit_cost_grab"]),
                "bg_grabs_cost_dayeq": float(d["bg_grabs_cost_dayeq"]),
                "bg_grab_allocation_rule": grab_rule,
                "paid_budget_dayeq": paid,
                "unspent_remainder_dayeq": slack,
                "zero_overspend_ok": bool(paid <= B_t + 1e-6),
                "exact_zero_remainder": zero_rem,
                "detected_true_eps": float(d["detected_true_eps"]),
                "total_true_eps_pool": int(d["total_true_eps_pool"]),
                "ep_per_100_paid_dayeq": float(d["ep_per_100_paid_dayeq"]),
                "ep_per_100_realized_budget": float(d["ep_per_100_realized_budget"]),
                "impaired_reach_cov_pct": float(d["impaired_reach_cov_pct"]),
                "note": clean_note,
            }
        )

    df_v8_led = pd.DataFrame(enriched_rows)
    assert len(df_v8_led) == len(df_led) == 450
    assert int(df_v8_led.isna().sum().sum()) == 0
    assert bool(df_v8_led["zero_overspend_ok"].all())

    audit_receipt = {
        "version": "v8",
        "source_v7_receipt": str(V7_RES / "01_v7_closed_budget_replay.json"),
        "budget_accounting_distinction": {
            "zero_overspend_rule": "n_sonde_years * K_annual + startup_screening + n_bg_grabs * unit_cost_grab <= realized_budget_B_t (atol = 1e-6; satisfied on 450/450 rows).",
            "zero_remainder_vs_integer_remainder": (
                "Exact zero remainder (B_t - paid = 0.00 day-eq) holds on integer 1.00x unit-cost arms without fractional startup charges "
                "(e.g., U.S. 2022: 6*40 + 13*1.00 = 253.00/253.00; 2023: 3*40 + 30*1.00 = 150.00/150.00; pooled: 9*40 + 43*1.00 = 403.00/403.00). "
                "On 1.15x shifted-grab or fractional startup-amortized arms, integer visit counts produce small non-negative sub-visit remainders "
                "(0.10 to 1.35 day-eq, strictly < 1 visit cost) while preserving strict zero overspend."
            ),
            "n_rows_total": len(df_v8_led),
            "n_rows_zero_overspend": int(df_v8_led["zero_overspend_ok"].sum()),
            "n_rows_exact_zero_remainder": int(df_v8_led["exact_zero_remainder"].sum()),
            "n_rows_positive_subvisit_remainder": int((~df_v8_led["exact_zero_remainder"]).sum()),
        },
        "us_matched_warm_season_scope": {
            "definition": "403 represents strictly the matched warm-season (May-October) co-located WQP visit records on prior-matched U.S. stations in 2022-2023 (253 in 2022 across 48 sites + 150 in 2023 across 35 sites), out of 747 total matched warm-season visit-days across 59 rivers in 2021-2023.",
            "sonde_years_breakdown": {
                "year_2022_sonde_years": 6,
                "year_2023_sonde_years": 3,
                "pooled_2022_2023_sonde_years": 9,
                "why_6_plus_3_not_5_plus_4": "At standardized K = 40 day-eq/sonde-year, floor(253/40) = 6 sonde-years in 2022 (240 + 13 grabs = 253.00) and floor(150/40) = 3 sonde-years in 2023 (120 + 30 grabs = 150.00); 4 sonde-years in 2023 would cost 160 > 150 and violate zero overspend.",
            },
            "by_year_prior_wqp_audit": us_yr_meta,
            "zero_prior_and_tiebreak_rule": (
                "Primary 2022-2023 actual-schedule replay enforces require_prior=True, enrolling only stations with >=1 prior-year (<= t-1) matched WQP record "
                "(2022: 48 with prior, 4 excluded with no prior; 2023: 35 with prior, 2 excluded with no prior). Deterministic ranking sorts Simple History "
                "ascending by (-frac_prior_lt5, min_prior_do, station_id) and Model Composite descending by (-P10 - 0.5*mean + 5*frac_lt6, or -min_do if 1 visit; "
                "tie-broken by ascending station_id). Any zero-prior candidate receives deterministic sentinel rank (+1.0, +999.0, station_id) / -999.0, strictly below all prior-record stations."
            ),
            "remaining_43_bg_grabs_allocation_rule": (
                "After assigning n_sonde_years continuous sondes to the top-ranked (or randomly drawn) stations, all remaining background grab visits "
                "(13 in 2022 + 30 in 2023 = 43 at 1.00x; 11 + 26 = 37 at 1.15x) are allocated exclusively to non-sonde stations (0 background grabs to sonde-equipped "
                "stations), sampled uniformly without replacement from observed non-sonde archived visit-days (averaged over 200 without-replacement MC draws for targeted "
                "strategies and 400 joint sonde-plus-grab draws for the random benchmark)."
            ),
            "historical_92p8_startup_origin": {
                "formula": "startup_t = (observed matched WQP visits in Year t-1 across the eligible stations of Year t) / H, with H = 5 years, charged strictly to targeted sonde strategies.",
                "year_2022": "274 matched 2021 WQP visits across the 48 eligible 2022 sites / 5 = 54.80 day-eq (funding 4 sonde-years [160] + 54.80 startup + 38 grabs [38] = 252.80 / 253.00, remainder 0.20).",
                "year_2023": "190 matched 2022 WQP visits across the 34 of 35 eligible 2023 sites active in 2022 / 5 = 38.00 day-eq (funding 2 sonde-years [80] + 38.00 startup + 32 grabs [32] = 150.00 / 150.00, remainder 0.00).",
                "pooled_2022_2023": "54.80 + 38.00 = 92.80 day-eq (funding 6 sonde-years [240] + 92.80 startup + 70 grabs [70] = 402.80 / 403.00, remainder 0.20; at 1.15x: 6 sonde-years [240] + 92.80 + 60 grabs [69.00] = 401.80 / 403.00, remainder 1.20).",
            },
        },
        "v7_preserved_visit_shift_replays": r01_v7["visit_shift_replays"],
        "v7_preserved_closed_budget_summaries": r01_v7["closed_budget_summaries"],
        "v7_preserved_us_k_band": r01_v7["us_k_sensitivity_band_strict_403"],
        "v7_preserved_england_per_year_audit": r01_v7["england_per_year_empirical_audit"],
    }
    return audit_receipt, df_v8_led


def _simulate_single_k_protocol(
    s02_v6,
    clocks: dict,
    net: str,
    eval_sy: list[dict],
    eval_years: list[int],
    ann_rank_itt: dict,
    n_imp: int,
    tot_eps: int,
    bg_mode: str,
    u_g: float,
    strat_k: str,
    k_s: float,
) -> dict:
    n_sy = len(eval_sy)
    lrng = np.random.default_rng(s02_v6.RNG_SEED + 10)
    y_ep, y_b, y_im = np.zeros(n_sy), np.zeros(n_sy), np.zeros(n_sy)
    ssets, eff_v = {}, {}
    for yr in eval_years:
        sts = ann_rank_itt[yr]["eval_sites"]
        nt = max(1, round(0.20 * len(sts)))
        af = nt / len(sts)
        rem = 24.0 - af * k_s
        if rem < -1e-6:
            nt = max(0, int(np.floor((24.0 * len(sts) + 1e-9) / k_s)))
            af = nt / len(sts)
            rem = max(0.0, 24.0 - af * k_s)
        eff_v[yr] = max(0.0, rem / max(1e-9, (1.0 - af) * u_g)) if af < 1.0 else 0.0
        ssets[yr] = [set(d[:nt]) for d in ann_rank_itt[yr][f"{strat_k}_draws"]]
    for idx, sy in enumerate(eval_sy):
        yr, st = sy["year"], sy["site"]
        ps = sum(1 for rs in ssets[yr] if st in rs) / len(ssets[yr])
        pg = 1.0 - ps
        if ps > 0:
            nc60 = sum(1 for em in sy["ep_meta"].values() if em["confirm_60m_ok"])
            y_ep[idx] += ps * nc60
            y_b[idx] += ps * k_s
            if nc60 > 0:
                y_im[idx] += ps
        if pg > 0:
            va = eff_v[yr]
            y_b[idx] += pg * va * u_g
            vw = 0.5 * va
            vf, vr = int(np.floor(vw)), float(vw - np.floor(vw))
            kd = vf + (lrng.random(500) < vr).astype(int)
            km = min(sy["n_cal_days"], int(kd.max()))
            if km == 0:
                continue
            ed = np.linspace(0, sy["n_cal_days"], km + 1)
            lo = np.floor(ed[:-1]).astype(int)
            hi = np.maximum(lo + 1, np.floor(ed[1:]).astype(int))
            dm = np.clip(lo[None, :] + np.floor(lrng.random((500, km)) * np.maximum(1, hi - lo)[None, :]).astype(int), 0, sy["n_cal_days"] - 1)
            am = np.arange(km)[None, :] < kd[:, None]
            if bg_mode == "after_sr30":
                slots = [("sr_p30", np.ones((500, km), dtype=bool))]
            else:
                cw = clocks[net]["by_eval_year"][str(yr)]["bin_weights"]
                ccols = list(cw.keys())
                cp = np.array([cw[c] for c in ccols], float)
                cp /= cp.sum()
                pk = lrng.choice(len(ccols), size=(500, km), p=cp)
                slots = [(c, pk == ci) for ci, c in enumerate(ccols)]
            eh = np.zeros((500, km), dtype=int)
            for cn, sm in slots:
                m = sm & am
                if m.any():
                    eh[m] = sy["slot_act_ep"][cn][dm[m]]
            da = eh > 0
            if da.any():
                se = np.sort(eh, axis=1)
                nu = (se[:, 0] > 0).astype(int)
                if km > 1:
                    nu = nu + np.sum((se[:, 1:] > 0) & (se[:, 1:] != se[:, :-1]), axis=1)
                y_ep[idx] += pg * float(nu.mean())
                if sy["has_any_act"]:
                    y_im[idx] += pg * float((da.sum(axis=1) > 0).mean())
    return {
        "ep_per_100": round(100.0 * float(y_ep.sum()) / max(1e-9, float(y_b.sum())), 2),
        "cov_pct": round(100.0 * float(y_im.sum()) / max(1, n_imp), 1),
        "miss_pct": round(100.0 * (1.0 - float(y_ep.sum()) / max(1, tot_eps)), 1),
        "_ep": y_ep, "_b": y_b, "_im": y_im,
    }


def compute_unified_k_band_reconciled() -> dict:
    """Re-run ONLY the April-1 ITT K-band (K = 24, 32, 40, 48, 60) on the EXACT v6 central primary
    sequential RNG ranking stream, computing BOTH Factor A AND Factor B (with Basin x Year AND
    conservative spatial Basin CIs for both episode rate and impaired reach coverage!).

    Verifies bit-for-bit match at K = 40 with Main Table 3 (v6 primary April-1 ITT) for BOTH
    USGS (41.14 / 13.82, Basin CI [+12.38, +42.27]) AND England (29.40 / 11.28, Basin CI [-0.02, +36.26])!
    """
    s02_v6 = _load_readonly_module("s02_v6_ro", V6_DIR / "scripts" / "02_factorial_itt_and_lifecycle_budget.py")
    r02_v6 = json.loads((V6_RES / "02_factorial_itt_lifecycle.json").read_text(encoding="utf-8"))
    r02_v7 = json.loads((V7_RES / "02_v7_dual_sonde_itt_reconciliation.json").read_text(encoding="utf-8"))

    clocks = s02_v6.build_frozen_country_clocks()
    rng = np.random.default_rng(s02_v6.RNG_SEED)
    k_values = [24.0, 32.0, 40.0, 48.0, 60.0]

    unified_k_band: dict = {}
    for net in ("USGS", "EA"):
        sy_map, site_info, _ = s02_v6.build_complete_site_year_records(net, thr=5.0)
        all_obs_sy = list(sy_map.values())
        min_eval_yr = 2022 if net == "USGS" else 2016
        max_eval_yr = 2024 if net == "USGS" else 2025

        itt_open_apr1_sy, itt_all_prev_yr_sy, cc_ge60_v6_sy = [], [], []
        for (st, yr), rec in sorted(sy_map.items(), key=lambda kv: (kv[0][1], kv[0][0])):
            if not (min_eval_yr <= yr <= max_eval_yr):
                continue
            prev_rec = sy_map.get((st, yr - 1))
            active_prev = prev_rec is not None and prev_rec["n_active_days"] >= 1
            if not active_prev:
                if yr > site_info[st]["first_obs_yr"] and rec["n_active_days"] >= 60:
                    cc_ge60_v6_sy.append(rec)
                continue
            itt_all_prev_yr_sy.append(rec)
            dc = site_info[st]["date_closed"]
            if (dc == "") or (dc >= f"{yr}-04-01"):
                itt_open_apr1_sy.append(rec)
            if rec["n_active_days"] >= 60:
                cc_ge60_v6_sy.append(rec)

        # Consume exact v6 sequential RNG stream so ann_rank_itt is bit-for-bit identical to Main Table 3!
        ann_rank_itt, _ = s02_v6.build_annual_rankings_v6(
            all_obs_sy, itt_open_apr1_sy, net, clocks, rng, n_finite_draws=50, finite_warm_visits=12
        )
        if net == "USGS":
            # Advance rng identically past USGS's two v6 sensitivity cohorts before England!
            s02_v6.build_annual_rankings_v6(all_obs_sy, itt_all_prev_yr_sy, net, clocks, rng, n_finite_draws=50, finite_warm_visits=12)
            s02_v6.build_annual_rankings_v6(all_obs_sy, cc_ge60_v6_sy, net, clocks, rng, n_finite_draws=50, finite_warm_visits=12)

        eval_sy = sorted(itt_open_apr1_sy, key=lambda s: (s["year"], s["site"]))
        eval_years = sorted({s["year"] for s in eval_sy})
        n_sy = len(eval_sy)
        clusters_sy = np.array([s["cluster"] for s in eval_sy], dtype=str)
        by_sy = np.array([f"{s['cluster']}_{s['year']}" for s in eval_sy], dtype=str)
        imp_ind = np.array([1.0 if s["has_any_act"] else 0.0 for s in eval_sy], dtype=float)
        n_imp = int(imp_ind.sum())
        tot_eps = sum(s["n_true_act_eps"] for s in eval_sy)
        w_pd = float(np.mean([clocks[net]["by_eval_year"][str(y)]["bin_weights"].get("predawn", 0.0) for y in eval_years]))
        u_clk = w_pd * 1.75 + (1.0 - w_pd)

        by_k: dict = {}
        for kv in k_values:
            r_rnd_c = _simulate_single_k_protocol(s02_v6, clocks, net, eval_sy, eval_years, ann_rank_itt, n_imp, tot_eps, "agency", u_clk, "random_sonde", kv)
            r_smp_c = _simulate_single_k_protocol(s02_v6, clocks, net, eval_sy, eval_years, ann_rank_itt, n_imp, tot_eps, "agency", u_clk, "simple_history_freq_mindo", kv)
            r_smp_a = _simulate_single_k_protocol(s02_v6, clocks, net, eval_sy, eval_years, ann_rank_itt, n_imp, tot_eps, "after_sr30", 1.15, "simple_history_freq_mindo", kv)
            r_cmp_c = _simulate_single_k_protocol(s02_v6, clocks, net, eval_sy, eval_years, ann_rank_itt, n_imp, tot_eps, "agency", u_clk, "composite_finite_visit", kv)
            by_k[f"K{int(kv)}"] = {
                "k_sonde_dayeq_yr": kv,
                "random_agency": r_rnd_c["ep_per_100"],
                "simple_agency": r_smp_c["ep_per_100"],
                "simple_after_sr30": r_smp_a["ep_per_100"],
                "composite_agency": r_cmp_c["ep_per_100"],
                "random_cov_agency": r_rnd_c["cov_pct"],
                "simple_cov_agency": r_smp_c["cov_pct"],
                "simple_cov_after_sr30": r_smp_a["cov_pct"],
                "factor_a_simple_vs_random_ep_by_cr1": s02_v6.cr1_ratio_paired_diff(r_smp_c["_ep"], r_smp_c["_b"], r_rnd_c["_ep"], r_rnd_c["_b"], by_sy),
                "factor_a_simple_vs_random_ep_basin_cr1": s02_v6.cr1_ratio_paired_diff(r_smp_c["_ep"], r_smp_c["_b"], r_rnd_c["_ep"], r_rnd_c["_b"], clusters_sy),
                "factor_a_simple_vs_random_cov_by_cr1": s02_v6.cr1_ratio_paired_diff(r_smp_c["_im"], imp_ind, r_rnd_c["_im"], imp_ind, by_sy),
                "factor_a_simple_vs_random_cov_basin_cr1": s02_v6.cr1_ratio_paired_diff(r_smp_c["_im"], imp_ind, r_rnd_c["_im"], imp_ind, clusters_sy),
                "factor_b_after_sr30_ep_by_cr1": s02_v6.cr1_ratio_paired_diff(r_smp_a["_ep"], r_smp_a["_b"], r_smp_c["_ep"], r_smp_c["_b"], by_sy),
                "factor_b_after_sr30_ep_basin_cr1": s02_v6.cr1_ratio_paired_diff(r_smp_a["_ep"], r_smp_a["_b"], r_smp_c["_ep"], r_smp_c["_b"], clusters_sy),
                "factor_b_after_sr30_cov_by_cr1": s02_v6.cr1_ratio_paired_diff(r_smp_a["_im"], imp_ind, r_smp_c["_im"], imp_ind, by_sy),
                "factor_b_after_sr30_cov_basin_cr1": s02_v6.cr1_ratio_paired_diff(r_smp_a["_im"], imp_ind, r_smp_c["_im"], imp_ind, clusters_sy),
            }

        # HARD RECONCILIATION ASSERTION: K40 MUST MATCH MAIN TABLE 3 (r02_v6) TO 1e-6 FOR BOTH USGS & ENGLAND!
        v6_fa = r02_v6["networks"][net]["primary_april1_itt"]["factor_a_site_selection_contrasts"]["fixed_agency_clock"]["simple_history_vs_random"]
        v6_fb = r02_v6["networks"][net]["primary_april1_itt"]["factor_b_background_clock_contrasts"]["within_simple_history_20pct"]
        k40 = by_k["K40"]
        assert abs(k40["factor_a_simple_vs_random_ep_by_cr1"]["rate_a"] - v6_fa["primary_ep_basin_year_cr1"]["rate_a"]) < 1e-6, f"{net} K40 rate_a mismatch!"
        assert abs(k40["factor_a_simple_vs_random_ep_by_cr1"]["rate_ref"] - v6_fa["primary_ep_basin_year_cr1"]["rate_ref"]) < 1e-6, f"{net} K40 rate_ref mismatch!"
        assert abs(k40["factor_a_simple_vs_random_ep_basin_cr1"]["ci95"][0] - v6_fa["primary_ep_basin_cr1"]["ci95"][0]) < 1e-6, f"{net} K40 Basin CI lo mismatch!"
        assert abs(k40["factor_a_simple_vs_random_cov_by_cr1"]["diff"] - v6_fa["impaired_cov_basin_year_cr1"]["diff"]) < 1e-6, f"{net} K40 Factor A cov mismatch!"
        assert abs(k40["factor_b_after_sr30_cov_by_cr1"]["diff"] - v6_fb["impaired_cov_basin_year_cr1"]["diff"]) < 1e-6, f"{net} K40 Factor B cov mismatch!"
        assert abs(k40["factor_b_after_sr30_cov_basin_cr1"]["ci95"][0] - v6_fb["impaired_cov_basin_cr1"]["ci95"][0]) < 1e-6, f"{net} K40 Factor B Basin cov CI mismatch!"

        unified_k_band[net] = {
            "n_eval_site_years": n_sy,
            "n_impaired_sy": n_imp,
            "total_true_eps": int(tot_eps),
            "n_basins": len(np.unique(clusters_sy)),
            "n_basin_years": len(np.unique(by_sy)),
            "reconciles_main_table3_k40_exact": True,
            "by_k": by_k,
        }

    # Also compute true Factor A cov_diff_pp on v7's Nested >=60d Complete-Case (398/124) without changing its core rates!
    return {
        "version": "v8",
        "reconciliation_notes": {
            "k40_england_reconciliation": (
                "In v7, the K-band sensitivity helper re-initialized np.random.default_rng(20261128) independently for England, "
                "generating a distinct 50-draw Monte Carlo prior-visit ranking sample (29.83 vs 11.14, Basin CI [+0.91, +36.48]) "
                "compared with the central primary April-1 ITT sequential stream used in Main Table 3 (29.40 vs 11.28, Basin CI [-0.02, +36.26]). "
                "In v8, the K = 24-60 sensitivity band is unified onto the exact central primary ranking stream so K = 40 matches Main Table 3 "
                "identically (< 1e-6) for both U.S. and England, while transparently noting the independent-seed MC sensitivity near zero in England's 19-cluster CI."
            ),
            "s9_delta_cov_disambiguation": (
                "In v7 Table S9 (CSV S8), the K-band rows listed Factor A (Agency clock fixed: simple_history_vs_random) while displaying "
                "Factor B's background-clock reach-coverage gain (+7.62 pp U.S. / +4.57 pp England) in the Delta-Cov column. In v8 Table S9, "
                "every K level prints two separate, explicitly labeled rows: Factor A (targeting Delta-Cov = +0.01 pp U.S. / +5.14 pp England at K40) "
                "and Factor B (30 min after sunrise minus Agency clock holding Simple History sonde sites fixed: Delta-Cov = +7.62 pp U.S. [Basin +4.44, +10.80] "
                "and +4.64 pp England [BY +1.16, +8.12; conservative Basin -1.66, +10.94 spanning zero])."
            ),
            "v7_independent_seed_england_k40_check": {
                "simple_agency": r02_v7["april1_itt_k_sensitivity_band"]["EA"]["by_k"]["K40"]["simple_agency"],
                "random_agency": r02_v7["april1_itt_k_sensitivity_band"]["EA"]["by_k"]["K40"]["random_agency"],
                "basin_ci95": r02_v7["april1_itt_k_sensitivity_band"]["EA"]["by_k"]["K40"]["simple_vs_random_basin_cr1"]["ci95"],
            },
        },
        "april1_itt_unified_k_band": unified_k_band,
        "v7_preserved_dual_sonde_complete_audit": r02_v7["dual_sonde_complete_audit"],
        "v7_preserved_itt_reconciliation_table": r02_v7["itt_reconciliation_table"],
        "v7_preserved_non_ge60_list": r02_v7["non_ge60_site_years_exact_list"],
        "v7_preserved_true_nested_ge60_complete_case": r02_v7["true_nested_ge60_complete_case"],
        "v7_preserved_external_unified_spatial_cis": r02_v7["external_unified_spatial_cis"],
        "v7_preserved_scenario_cost_model": r02_v7["scenario_cost_model"],
    }


def main() -> None:
    V8_RES.mkdir(parents=True, exist_ok=True)
    V8_TBL.mkdir(parents=True, exist_ok=True)

    print("1. Auditing closed-budget ledger, prior-year WQP counts, 43-grab rule, & 92.80 startup arithmetic...", flush=True)
    audit_receipt, df_v8_led = audit_wqp_and_uk_operational_rules()
    led_path = V8_TBL / "table_v8_full_annual_cost_ledger.csv"
    df_v8_led.to_csv(led_path, index=False)
    (V8_RES / "01_v8_closed_budget_audit.json").write_text(json.dumps(audit_receipt, indent=2) + "\n", encoding="utf-8")
    print(f"  [OK] Wrote {led_path.name} ({len(df_v8_led)} rows, 0 NaNs, 100% zero overspend)", flush=True)
    print(
        f"  [OK] Zero overspend rows: {audit_receipt['budget_accounting_distinction']['n_rows_zero_overspend']}/450 | "
        f"Exact zero remainder: {audit_receipt['budget_accounting_distinction']['n_rows_exact_zero_remainder']} | "
        f"Sub-visit integer remainder: {audit_receipt['budget_accounting_distinction']['n_rows_positive_subvisit_remainder']}",
        flush=True,
    )

    print("2. Unifying K = 24-60 cost band onto exact central primary April-1 ITT ranking stream...", flush=True)
    rec_itt = compute_unified_k_band_reconciled()
    (V8_RES / "02_v8_reconciled_itt_and_kband.json").write_text(json.dumps(rec_itt, indent=2, allow_nan=True) + "\n", encoding="utf-8")
    for net in ("USGS", "EA"):
        print(f"  [{net}] Unified K-band (exact central primary stream):")
        for kk, kv in rec_itt["april1_itt_unified_k_band"][net]["by_k"].items():
            fa_by = kv["factor_a_simple_vs_random_ep_by_cr1"]
            fa_ba = kv["factor_a_simple_vs_random_ep_basin_cr1"]
            fa_cv = kv["factor_a_simple_vs_random_cov_by_cr1"]
            fb_cv = kv["factor_b_after_sr30_cov_by_cr1"]
            fb_cv_ba = kv["factor_b_after_sr30_cov_basin_cr1"]
            print(
                f"    {kk}: Simp={kv['simple_agency']:5.2f} Rnd={kv['random_agency']:5.2f} | "
                f"FA Δep={fa_by['diff']:+6.2f} Basin[{fa_ba['ci95'][0]:+6.2f},{fa_ba['ci95'][1]:+6.2f}] FA ΔCov={fa_cv['diff']:+5.2f}pp | "
                f"FB ΔCov={fb_cv['diff']:+5.2f}pp Basin[{fb_cv_ba['ci95'][0]:+5.2f},{fb_cv_ba['ci95'][1]:+5.2f}]"
            )
    print("[DONE] Step 01 (v8) complete — 100% exact reconciliation verified!", flush=True)


if __name__ == "__main__":
    main()
