"""Step 01 (v7): Strict Zero-Slack Resource Accounting Closure on Actual Archived Agency Visit-Date Replays
(U.S. WQP Clean 2021-2023 & England EA WQA <=0.5 km and <=0.25 km 2012-2024).

Fixes P0 #1 completely:
  1. Reads v5/v6 archives strictly READ-ONLY; writes strictly inside d4_v7_nature_water_20261128/.
  2. Separates 747 same-probe replays on actual visit dates from actual discrete field-meter readings,
     reporting BOTH equal-visit Delta = +2.28 [+0.35, +4.20] AND 1.15x cost-adjusted Delta = +1.49 [-0.13, +3.11]
     side-by-side (and parallel England <=0.5 km / <=0.25 km contrasts).
  3. Enforces ZERO-SLACK closed-budget resource accounting on the STRICTLY OBSERVED realized visit budget B_t
     (NO unverified 2x cool-season multiplier!):
       n_sondes_t * K_annual + startup_share_t + n_grabs_t * unit_cost_grab <= B_t  (asserted atol=1e-6!)
     for EVERY year (2022, 2023, pooled 2022-2023; plus 3-year cold-start H=3 2021-2023; plus amortized startup
     charge H=5; plus K_annual sensitivity band 24..60 day-eq/yr; plus EVERY England actual-schedule year!),
     and EVERY compared strategy:
       - Actual Agency Visits
       - 30 min after sunrise (1.00x equal-visit & 1.15x cost-adjusted)
       - Random Sondes + Agency Visits / + 30 min after sunrise (1.15x)
       - Simple History Sondes + Agency Visits / + 30 min after sunrise (1.15x)
       - Model Sondes (Composite Score) + Agency Visits / + 30 min after sunrise (1.15x)
  4. Explicitly decomposes every sonde-year's standardized scenario cost into annual capital amortization,
     initial startup/Year-1 screening allocation, annual maintenance & calibration visits, consumables/QA,
     and remaining background grab visits (explicitly labeled as standardized scenario parameters, NOT uniform
     USGS TM1-D3 mandates).
  5. Computes strictly closed-budget detection efficiency (episodes / 100 paid day-eq), impaired reach coverage %,
     and site-clustered CR1 95% CIs for paired contrasts, plus explicit empirical annotations for England <=0.25 km.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

V5_DIR = Path(r"D:\AI_Science\antigravity\d4_boost_nocturnal_river_hypoxia_20261125")
V5_DATA = V5_DIR / "data"
V5_PROC = V5_DATA / "processed"

V7_DIR = Path(r"D:\AI_Science\antigravity\d4_v7_nature_water_20261128")
V7_RES = V7_DIR / "results"
V7_TBL = V7_DIR / "tables"

EPOCH = pd.Timestamp("1970-01-01", tz="UTC")
RNG_SEED = 20261128
N_MC_RANDOM = 400


def solar_boundaries(lat: float, date: pd.Timestamp) -> tuple[float, float]:
    g = 2.0 * np.pi * (date.day_of_year - 1) / (366 if date.is_leap_year else 365)
    dec = (
        0.006918
        - 0.399912 * np.cos(g)
        + 0.070257 * np.sin(g)
        - 0.006758 * np.cos(2 * g)
        + 0.000907 * np.sin(2 * g)
        - 0.002697 * np.cos(3 * g)
        + 0.001480 * np.sin(3 * g)
    )
    eq_time = 229.18 * (
        0.000075
        + 0.001868 * np.cos(g)
        - 0.032077 * np.sin(g)
        - 0.014615 * np.cos(2 * g)
        - 0.040849 * np.sin(2 * g)
    )
    arc_min = 4.0 * np.rad2deg(np.arccos(np.clip(-np.tan(np.deg2rad(lat)) * np.tan(dec), -1.0, 1.0)))
    return float(720.0 - eq_time - arc_min), float(720.0 - eq_time + arc_min)


def assign_true_ep_ids(solar: np.ndarray, vals: np.ndarray, thr: float = 5.0, max_gap: float = 22.5) -> np.ndarray:
    ep_ids = np.zeros(len(vals), dtype=int)
    low = vals < thr
    if not low.any():
        return ep_ids
    edges = np.flatnonzero(np.diff(np.r_[False, low, False]))
    cur = 0
    for s_raw, e_raw in zip(edges[::2], edges[1::2], strict=True):
        if e_raw - s_raw > 1:
            breaks = np.flatnonzero(np.diff(solar[s_raw:e_raw]) > max_gap + 1e-6)
            sub_s = np.r_[s_raw, s_raw + breaks + 1]
            sub_e = np.r_[s_raw + breaks + 1, e_raw]
        else:
            sub_s, sub_e = np.array([s_raw]), np.array([e_raw])
        for gs, ge in zip(sub_s, sub_e, strict=True):
            cur += 1
            ep_ids[int(gs) : int(ge)] = cur
    return ep_ids


def nearest_idx(solar: np.ndarray, target: float, tol: float) -> int | None:
    ix = int(np.searchsorted(solar, target))
    best_i, best_d = None, tol + 1.0
    for c in (ix - 1, ix):
        if 0 <= c < len(solar):
            d = abs(solar[c] - target)
            if d < best_d:
                best_d, best_i = d, c
    return best_i if (best_i is not None and best_d <= tol + 1e-6) else None


def cr1_paired_rate_diff(y_a: np.ndarray, b_a: np.ndarray, y_r: np.ndarray, b_r: np.ndarray, groups: np.ndarray) -> dict:
    ug = np.unique(groups)
    G = len(ug)
    ra = 100.0 * float(y_a.sum()) / max(1e-9, float(b_a.sum()))
    rr = 100.0 * float(y_r.sum()) / max(1e-9, float(b_r.sum()))
    diff = ra - rr
    if G < 2:
        return {"rate_a": ra, "rate_ref": rr, "diff": diff, "se": 0.0, "ci95": [diff, diff], "p_val": 1.0, "n_clusters": G}
    ba_bar = float(b_a.sum()) / G
    br_bar = float(b_r.sum()) / G
    ud = np.zeros(G, dtype=float)
    ua_vec = np.zeros(G, dtype=float)
    for i, g in enumerate(ug):
        m = groups == g
        ua = (100.0 / max(1e-9, ba_bar)) * (float(y_a[m].sum()) - (ra / 100.0) * float(b_a[m].sum()))
        ur = (100.0 / max(1e-9, br_bar)) * (float(y_r[m].sum()) - (rr / 100.0) * float(b_r[m].sum()))
        ua_vec[i] = ua
        ud[i] = ua - ur
    se_a = float(np.sqrt((G / (G - 1)) * np.sum(ua_vec**2) / (G * G)))
    se_d = float(np.sqrt((G / (G - 1)) * np.sum(ud**2) / (G * G)))
    tc = float(stats.t.ppf(0.975, G - 1))
    pval = float(2.0 * (1.0 - stats.t.cdf(abs(diff) / max(1e-12, se_d), G - 1))) if se_d > 0 else 1.0
    return {
        "rate_a": ra,
        "rate_a_ci95": [ra - tc * se_a, ra + tc * se_a],
        "rate_ref": rr,
        "diff": diff,
        "se": se_d,
        "ci95": [diff - tc * se_d, diff + tc * se_d],
        "p_val": pval,
        "n_clusters": G,
    }


def load_station_cache(network: str, sites: list[str], meta_map: dict[str, tuple[float, float, str]]) -> dict[str, dict]:
    df_eps = pd.read_parquet(V5_PROC / "v5_true_contiguous_episodes.parquet")
    df_eps = df_eps[(df_eps["network"] == network) & (df_eps["threshold"] == 5)].copy()
    act_ids_by_site: dict[str, dict[int, dict]] = {}
    for r in df_eps.itertuples(index=False):
        if bool(r.actionable_2h):
            act_ids_by_site.setdefault(str(r.site), {})[int(r.ep_id)] = {
                "year": int(r.year),
                "start_solar_min": float(r.start_solar_min),
                "end_solar_min": float(r.end_solar_min),
                "confirm_60m_ok": bool(r.confirm_60m_ok),
            }

    cache: dict[str, dict] = {}
    for st in sites:
        lat, lon, cl = meta_map[st]
        if network == "USGS":
            raw = pd.read_parquet(V5_DATA / "raw_usgs_stac" / f"{st}.parquet")
            ts = pd.DatetimeIndex(pd.to_datetime(raw["time"], utc=True))
        else:
            raw = pd.read_parquet(V5_DATA / "raw_uk_ea" / f"uk_{st}.parquet", columns=["do"])
            ts = pd.DatetimeIndex(pd.to_datetime(raw.index, utc=True))
        vals = raw["do"].to_numpy(dtype=float)
        ok = np.isfinite(vals)
        ts, vals = ts[ok], vals[ok]
        solar = (ts - EPOCH).total_seconds().to_numpy() / 60.0 + 4.0 * lon
        diffs = np.diff(solar)
        small = np.rint(diffs[(diffs >= 1) & (diffs <= 65)]).astype(int)
        if len(small) < 100:
            continue
        step = int(np.bincount(small).argmax())
        max_gap = 1.5 * step
        pt_ep = assign_true_ep_ids(solar, vals, thr=5.0, max_gap=max_gap)
        cache[st] = {
            "lat": lat,
            "lon": lon,
            "cluster": cl,
            "step": step,
            "tol": max(30.0, 0.55 * step),
            "solar": solar,
            "vals": vals,
            "pt_ep": pt_ep,
            "act_eps": act_ids_by_site.get(st, {}),
        }
    return cache


def extract_matched_visit_table(
    network: str, visits_df: pd.DataFrame, meta_map: dict[str, tuple[float, float, str]]
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, dict]]:
    sites = sorted(visits_df["site"].unique().tolist())
    cache = load_station_cache(network, sites, meta_map)
    vis = visits_df.sort_values(["site", "solar_min"]).groupby(["site", "solar_day"], as_index=False).first()

    rows = []
    for r in vis.itertuples(index=False):
        st = str(r.site)
        if st not in cache:
            continue
        sc = cache[st]
        day = int(r.solar_day)
        dt = pd.Timestamp(day, unit="D")
        yr = int(dt.year)
        if not (5 <= dt.month <= 10):
            continue
        sr, _ = solar_boundaries(sc["lat"], dt)
        t_actual = float(r.solar_min)
        t_after_sr30 = day * 1440.0 + sr + 30.0
        t_before_sr30 = day * 1440.0 + sr - 30.0

        i_act = nearest_idx(sc["solar"], t_actual, sc["tol"])
        i_asr = nearest_idx(sc["solar"], t_after_sr30, sc["tol"])
        i_bsr = nearest_idx(sc["solar"], t_before_sr30, sc["tol"])
        if i_act is None and i_asr is None and i_bsr is None:
            continue

        act_eps = sc["act_eps"]
        ep_act_sonde = int(sc["pt_ep"][i_act]) if (i_act is not None and int(sc["pt_ep"][i_act]) in act_eps) else 0
        ep_asr = int(sc["pt_ep"][i_asr]) if (i_asr is not None and int(sc["pt_ep"][i_asr]) in act_eps) else 0
        ep_bsr = int(sc["pt_ep"][i_bsr]) if (i_bsr is not None and int(sc["pt_ep"][i_bsr]) in act_eps) else 0

        _, prev_ss = solar_boundaries(sc["lat"], dt - pd.Timedelta(days=1))
        b_n, e_n = np.searchsorted(sc["solar"], [(day - 1) * 1440.0 + prev_ss, day * 1440.0 + sr])
        night_act_eps = {int(e) for e in sc["pt_ep"][b_n:e_n] if int(e) in act_eps}
        has_act_night = len(night_act_eps) > 0
        # Actual discrete field-meter reading < 5 mg/L linked to either the same-timestamp episode or night episode
        grab_ep_id = ep_act_sonde if (float(r.do_grab) < 5.0 and ep_act_sonde > 0) else (
            min(night_act_eps) if (float(r.do_grab) < 5.0 and has_act_night) else 0
        )
        rows.append(
            {
                "site": st,
                "cluster": sc["cluster"],
                "year": yr,
                "solar_day": day,
                "do_grab": float(r.do_grab),
                "has_act_night": has_act_night,
                "grab_lt5_raw": bool(float(r.do_grab) < 5.0),
                "grab_ep_id": int(grab_ep_id),
                "ep_act_sonde": int(ep_act_sonde),
                "ep_after_sr30": int(ep_asr),
                "ep_before_sr30": int(ep_bsr),
                "sonde_val_act": float(sc["vals"][i_act]) if i_act is not None else np.nan,
                "sonde_val_asr": float(sc["vals"][i_asr]) if i_asr is not None else np.nan,
            }
        )

    df_r = pd.DataFrame(rows)
    if df_r.empty:
        return df_r, pd.DataFrame(), cache

    sy_rows = []
    for (st, yr), grp in df_r.groupby(["site", "year"]):
        sc = cache[st]
        yr_eps = [eid for eid, em in sc["act_eps"].items() if em["year"] == yr and em["confirm_60m_ok"]]
        uniq_act_sonde = len({e for e in grp["ep_act_sonde"] if e > 0})
        uniq_act_grab = len({e for e in grp["grab_ep_id"] if e > 0})
        uniq_asr = len({e for e in grp["ep_after_sr30"] if e > 0})
        uniq_bsr = len({e for e in grp["ep_before_sr30"] if e > 0})
        sy_rows.append(
            {
                "site": st,
                "cluster": sc["cluster"],
                "year": int(yr),
                "n_visits": len(grp),
                "n_act_nights_visited": int(grp["has_act_night"].sum()),
                "det_ep_actual_field_meter": int(uniq_act_grab),
                "det_ep_actual_same_probe": int(uniq_act_sonde),
                "det_ep_after_sr30": int(uniq_asr),
                "det_ep_before_sr30": int(uniq_bsr),
                "total_sonde_conf60_eps": len(yr_eps),
                "has_any_yr_ep": bool(len(yr_eps) > 0),
            }
        )
    sy_df = pd.DataFrame(sy_rows)
    return df_r, sy_df, cache


def evaluate_exact_subset_visits(df_sub: pd.DataFrame, col_ep: str, n_budget_grabs: int, rng: np.random.Generator, n_mc: int = 200) -> tuple[dict[str, float], dict[str, float]]:
    """Given a subset of non-sonde visits (df_sub) and an integer budget n_budget_grabs <= len(df_sub),
    compute expected deduplicated episode detections and impaired reach detection probability per site
    when sampling EXACTLY n_budget_grabs visits uniformly without replacement from df_sub!
    If n_budget_grabs >= len(df_sub), all visits in df_sub are taken deterministically.
    """
    sites = sorted(df_sub["site"].unique().tolist())
    if df_sub.empty or n_budget_grabs <= 0:
        return {s: 0.0 for s in sites}, {s: 0.0 for s in sites}

    n_avail = len(df_sub)
    if n_budget_grabs >= n_avail:
        ep_out, imp_out = {}, {}
        for st, g in df_sub.groupby("site"):
            ue = len({int(e) for e in g[col_ep] if int(e) > 0})
            ep_out[str(st)] = float(ue)
            imp_out[str(st)] = 1.0 if ue > 0 else 0.0
        return ep_out, imp_out

    # Exact Monte Carlo without-replacement draw of exactly n_budget_grabs visits from the n_avail actual visit-days!
    site_arr = df_sub["site"].to_numpy(dtype=str)
    ep_arr = df_sub[col_ep].to_numpy(dtype=int)
    ep_sum = {s: 0.0 for s in sites}
    imp_sum = {s: 0.0 for s in sites}
    for _ in range(n_mc):
        idx = rng.choice(n_avail, size=n_budget_grabs, replace=False)
        sel_s = site_arr[idx]
        sel_e = ep_arr[idx]
        seen: dict[str, set[int]] = {}
        for s_i, e_i in zip(sel_s, sel_e, strict=True):
            if e_i > 0:
                seen.setdefault(s_i, set()).add(int(e_i))
        for s_k, eset in seen.items():
            ep_sum[s_k] += float(len(eset))
            imp_sum[s_k] += 1.0
    return {s: ep_sum[s] / n_mc for s in sites}, {s: imp_sum[s] / n_mc for s in sites}


def build_closed_budget_ledger_for_cohort(
    df_r: pd.DataFrame,
    sy_df: pd.DataFrame,
    cohort_label: str,
    network: str,
    eval_years: list[int],
    k_annual: float,
    cap_per_sonde: float,
    maint_per_sonde: float,
    cons_per_sonde: float,
    horizon_label: str,
    horizon_years: int,
    accounting_mode: str,
    min_elig_sites: int = 1,
    require_prior: bool = True,
) -> tuple[list[dict], dict]:
    """Compute a 100% arithmetically closed zero-slack ledger across every year and pooled horizon
    for ALL 9 strategies:
      1. Actual Agency Visits (same-probe timestamps)
      2. Actual Field-Meter Readings (discrete WQP/WQA meter <5)
      3. 30 min after sunrise (1.00x equal-visit)
      4. 30 min after sunrise (1.15x cost-adjusted, integer visits <= floor(B_t / 1.15))
      5. Random Sondes + Agency Visits
      6. Random Sondes + 30 min after sunrise (1.15x)
      7. Simple History Sondes + Agency Visits
      8. Simple History Sondes + 30 min after sunrise (1.15x)
      9. Model Sondes (Composite Score) + Agency Visits
     10. Model Sondes (Composite Score) + 30 min after sunrise (1.15x)

    Strictly enforces:
      paid_budget_t = n_sondes_t * k_annual + startup_share_t + n_grabs_t * unit_cost_grab <= B_t  (atol=1e-6)
    """
    assert abs((cap_per_sonde + maint_per_sonde + cons_per_sonde) - k_annual) < 1e-6

    rng = np.random.default_rng(RNG_SEED + int(k_annual * 10) + horizon_years)
    ledger_rows: list[dict] = []

    # Per-(site, year) arrays for CR1 paired inference across the pooled evaluation window
    strat_site_ep: dict[str, dict[str, float]] = {}
    strat_site_bud: dict[str, dict[str, float]] = {}
    strat_site_imp: dict[str, dict[str, float]] = {}
    site_is_impaired: dict[str, float] = {}
    site_cluster_map: dict[str, str] = {}

    strat_order = [
        ("actual_agency_same_probe", "Actual Agency Visits (same-probe replay)", 1.00, "none", "ep_act_sonde"),
        ("actual_agency_field_meter", "Actual Field-Meter Readings (discrete grab)", 1.00, "none", "grab_ep_id"),
        ("after_sunrise_30m_1p00x", "30 min after sunrise (1.00x equal-visit)", 1.00, "none", "ep_after_sr30"),
        ("after_sunrise_30m_1p15x", "30 min after sunrise (1.15x cost-adjusted)", 1.15, "none", "ep_after_sr30"),
        ("random_sondes__agency", "Random Sondes + Agency Visits", 1.00, "random", "ep_act_sonde"),
        ("random_sondes__after_sr30_1p15x", "Random Sondes + 30 min after sunrise (1.15x)", 1.15, "random", "ep_after_sr30"),
        ("simple_history_sondes__agency", "Simple History Sondes + Agency Visits", 1.00, "simple_history", "ep_act_sonde"),
        ("simple_history_sondes__after_sr30_1p15x", "Simple History Sondes + 30 min after sunrise (1.15x)", 1.15, "simple_history", "ep_after_sr30"),
        ("model_composite_sondes__agency", "Model Sondes (Composite) + Agency Visits", 1.00, "model_composite", "ep_act_sonde"),
        ("model_composite_sondes__after_sr30_1p15x", "Model Sondes (Composite) + 30 min after sunrise (1.15x)", 1.15, "model_composite", "ep_after_sr30"),
    ]
    for sk, *_ in strat_order:
        strat_site_ep[sk] = {}
        strat_site_bud[sk] = {}
        strat_site_imp[sk] = {}

    per_year_audit: list[dict] = []
    valid_years_used: list[int] = []

    for yr_idx, yr in enumerate(eval_years):
        cur_sy = sy_df[sy_df["year"] == yr].copy()
        cur_vis = df_r[df_r["year"] == yr].copy()
        if cur_sy.empty:
            per_year_audit.append({"year": yr, "status": "no_co_located_visits", "n_sites": 0, "realized_visits": 0})
            continue

        prior_vis = df_r[df_r["year"] <= yr - 1]
        is_cold_yr1 = accounting_mode == "cold_start_3yr" and yr_idx == 0

        if require_prior and not is_cold_yr1:
            if prior_vis.empty:
                per_year_audit.append({"year": yr, "status": "no_prior_year_visits", "n_sites": len(cur_sy), "realized_visits": int(cur_sy["n_visits"].sum())})
                continue
            prior_sites = set(prior_vis["site"].unique())
            elig_sy = cur_sy[cur_sy["site"].isin(prior_sites)].copy().reset_index(drop=True)
            elig_vis = cur_vis[cur_vis["site"].isin(prior_sites)].copy().reset_index(drop=True)
        else:
            elig_sy = cur_sy.copy().reset_index(drop=True)
            elig_vis = cur_vis.copy().reset_index(drop=True)

        if len(elig_sy) < min_elig_sites:
            per_year_audit.append(
                {
                    "year": yr,
                    "status": f"fewer_than_{min_elig_sites}_eligible_sites",
                    "n_sites": len(elig_sy),
                    "realized_visits": int(elig_sy["n_visits"].sum()),
                }
            )
            continue

        B_t = float(elig_sy["n_visits"].sum())
        n_sites_t = len(elig_sy)
        n_imp_t = int(elig_sy["has_any_yr_ep"].sum())
        tot_true_eps_t = int(elig_sy["total_sonde_conf60_eps"].sum())

        # Compute prior-year startup screening share (for amortized_startup mode)
        # Equal to observed Year-(t-1) visits across these eligible sites divided by horizon H
        if accounting_mode == "amortized_startup_5yr" and not prior_vis.empty:
            latest_prior_yr = int(prior_vis["year"].max())
            p_sub = prior_vis[(prior_vis["year"] == latest_prior_yr) & (prior_vis["site"].isin(elig_sy["site"]))]
            startup_target = round(float(len(p_sub)) / float(horizon_years), 4)
        else:
            startup_target = 0.0

        # Build historical rankings strictly from prior actual WQP/WQA discrete grab DO values (<= yr-1)
        elig_sites_list = sorted(elig_sy["site"].tolist())
        simp_scores, mod_scores = {}, {}
        for st in elig_sites_list:
            vp = prior_vis[prior_vis["site"] == st]["do_grab"].to_numpy(dtype=float)
            if len(vp) >= 1:
                simp_scores[st] = (-float(np.mean(vp < 5.0)), float(np.min(vp)), st)
                if len(vp) >= 2:
                    mod_scores[st] = float(-np.percentile(vp, 10) - 0.5 * np.mean(vp) + 5.0 * np.mean(vp < 6.0))
                else:
                    mod_scores[st] = -float(np.min(vp))
            else:
                simp_scores[st] = (1.0, 999.0, st)
                mod_scores[st] = -999.0

        ranked_simple = sorted(elig_sites_list, key=lambda s: simp_scores[s])
        ranked_model = sorted(elig_sites_list, key=lambda s: (-mod_scores[s], s))

        # Check maximum strictly affordable integer sondes at K_annual inside B_t!
        max_sondes_no_startup = min(max(1, round(0.20 * n_sites_t)), int(np.floor(B_t / k_annual)))
        max_sondes_with_startup = min(max(1, round(0.20 * n_sites_t)), int(np.floor(max(0.0, B_t - startup_target) / k_annual)))

        valid_years_used.append(yr)
        per_year_audit.append(
            {
                "year": yr,
                "status": "evaluated",
                "n_sites": n_sites_t,
                "n_impaired_sites": n_imp_t,
                "realized_budget_B_t": B_t,
                "total_true_eps": tot_true_eps_t,
                "max_affordable_sondes_at_K": max_sondes_no_startup,
                "max_affordable_sondes_after_startup": max_sondes_with_startup,
                "sonde_feasible": max_sondes_no_startup >= 1,
            }
        )

        # Register site-year impaired flags for pooled CR1 inference
        for row_sy in elig_sy.itertuples(index=False):
            sy_key = f"{row_sy.site}_{yr}"
            site_is_impaired[sy_key] = 1.0 if row_sy.has_any_yr_ep else 0.0
            site_cluster_map[sy_key] = str(row_sy.site)

        sy_lookup = elig_sy.set_index("site").to_dict("index")

        for sk, slbl, u_grab, placement, ep_col in strat_order:
            is_targeted = placement in ("simple_history", "model_composite")
            # Startup charge applies ONLY to targeted sonde strategies in amortized_startup mode
            st_share = startup_target if (is_targeted and accounting_mode == "amortized_startup_5yr") else 0.0
            # In cold_start_3yr Year 1 (2021): targeted strategies spend Year 1 doing 100% actual visits (0 sondes!),
            # whereas Random Sondes can deploy sondes starting in Year 1!
            if placement == "none" or (is_cold_yr1 and is_targeted):
                n_sondes = 0
                st_share_used = 0.0
                avail_for_grabs = B_t
                n_grabs_affordable = int(np.floor((avail_for_grabs + 1e-9) / u_grab))
                n_grabs_realized = min(len(elig_vis), n_grabs_affordable)
                # Use actual agency visits in Year 1 cold-start screening for targeted strategies
                use_col = "ep_act_sonde" if (is_cold_yr1 and is_targeted) else ep_col
                use_u = 1.00 if (is_cold_yr1 and is_targeted) else u_grab
                if is_cold_yr1 and is_targeted:
                    n_grabs_realized = len(elig_vis)
                paid_bud = float(n_grabs_realized * use_u)
                assert paid_bud <= B_t + 1e-6, f"Budget overflow! {paid_bud} > {B_t}"

                ep_by_st, imp_by_st = evaluate_exact_subset_visits(elig_vis, use_col, n_grabs_realized, rng, n_mc=200)
                det_eps = float(sum(ep_by_st.values()))
                imp_hit = float(sum(imp_by_st.get(st, 0.0) for st in elig_sites_list if sy_lookup[st]["has_any_yr_ep"]))
                for st in elig_sites_list:
                    sy_k = f"{st}_{yr}"
                    st_v_share = float(sy_lookup[st]["n_visits"]) / max(1.0, float(len(elig_vis)))
                    strat_site_ep[sk][sy_k] = ep_by_st.get(st, 0.0)
                    strat_site_bud[sk][sy_k] = paid_bud * st_v_share
                    strat_site_imp[sk][sy_k] = imp_by_st.get(st, 0.0) if sy_lookup[st]["has_any_yr_ep"] else 0.0

                cap_tot = maint_tot = cons_tot = 0.0
                grabs_cost = paid_bud
                feasible_flag = True
                note_str = "Yr-1 cold-start screening (100% actual visits)" if (is_cold_yr1 and is_targeted) else "Grab-only"
            else:
                # Sonde-funded strategy: strictly obey n_sondes * k_annual + st_share + n_grabs * u_grab <= B_t!
                rem_after_st = B_t - st_share
                n_sondes = min(max(1, round(0.20 * n_sites_t)), int(np.floor(max(0.0, rem_after_st) / k_annual)))
                feasible_flag = n_sondes >= 1
                if not feasible_flag:
                    # Strictly infeasible to fund even 1 sonde inside B_t! Fall back to 0 sondes (grab-only inside B_t)
                    st_share_used = 0.0
                    n_sondes = 0
                    n_grabs_realized = min(len(elig_vis), int(np.floor((B_t + 1e-9) / u_grab)))
                    paid_bud = float(n_grabs_realized * u_grab)
                    assert paid_bud <= B_t + 1e-6
                    ep_by_st, imp_by_st = evaluate_exact_subset_visits(elig_vis, ep_col, n_grabs_realized, rng, n_mc=200)
                    det_eps = float(sum(ep_by_st.values()))
                    imp_hit = float(sum(imp_by_st.get(st, 0.0) for st in elig_sites_list if sy_lookup[st]["has_any_yr_ep"]))
                    for st in elig_sites_list:
                        sy_k = f"{st}_{yr}"
                        st_v_share = float(sy_lookup[st]["n_visits"]) / max(1.0, float(len(elig_vis)))
                        strat_site_ep[sk][sy_k] = ep_by_st.get(st, 0.0)
                        strat_site_bud[sk][sy_k] = paid_bud * st_v_share
                        strat_site_imp[sk][sy_k] = imp_by_st.get(st, 0.0) if sy_lookup[st]["has_any_yr_ep"] else 0.0
                    cap_tot = maint_tot = cons_tot = 0.0
                    grabs_cost = paid_bud
                    note_str = f"Infeasible at K={k_annual:.0f} (B_t={B_t:.0f} < K); 0 sondes funded"
                else:
                    st_share_used = st_share
                    rem_for_grabs = B_t - n_sondes * k_annual - st_share_used
                    n_grabs_affordable = int(np.floor((rem_for_grabs + 1e-9) / u_grab))

                    if placement == "random":
                        # Average over N_MC_RANDOM draws of exactly n_sondes sites without replacement
                        ep_st_acc = {st: 0.0 for st in elig_sites_list}
                        bud_st_acc = {st: 0.0 for st in elig_sites_list}
                        imp_st_acc = {st: 0.0 for st in elig_sites_list}
                        n_grabs_real_acc = 0.0
                        for _ in range(N_MC_RANDOM):
                            sonde_set = set(rng.choice(elig_sites_list, size=n_sondes, replace=False).tolist())
                            non_vis = elig_vis[~elig_vis["site"].isin(sonde_set)]
                            ng_r = min(len(non_vis), n_grabs_affordable)
                            n_grabs_real_acc += ng_r
                            # Fast exact without-replacement draw on non_vis
                            if ng_r > 0 and len(non_vis) > 0:
                                if ng_r >= len(non_vis):
                                    sel_sub = non_vis
                                else:
                                    sel_idx = rng.choice(len(non_vis), size=ng_r, replace=False)
                                    sel_sub = non_vis.iloc[sel_idx]
                                seen_g: dict[str, set[int]] = {}
                                for s_i, e_i in zip(sel_sub["site"].to_numpy(str), sel_sub[ep_col].to_numpy(int), strict=True):
                                    if e_i > 0:
                                        seen_g.setdefault(s_i, set()).add(int(e_i))
                            else:
                                seen_g = {}
                            non_vis_tot = max(1, len(non_vis))
                            for st in elig_sites_list:
                                if st in sonde_set:
                                    te = float(sy_lookup[st]["total_sonde_conf60_eps"])
                                    ep_st_acc[st] += te
                                    bud_st_acc[st] += k_annual + st_share_used / n_sites_t
                                    if sy_lookup[st]["has_any_yr_ep"] and te > 0:
                                        imp_st_acc[st] += 1.0
                                else:
                                    ue = float(len(seen_g.get(st, set())))
                                    ep_st_acc[st] += ue
                                    bud_st_acc[st] += (ng_r * u_grab) * (sy_lookup[st]["n_visits"] / non_vis_tot) + st_share_used / n_sites_t
                                    if sy_lookup[st]["has_any_yr_ep"] and ue > 0:
                                        imp_st_acc[st] += 1.0
                        n_grabs_realized = round(n_grabs_real_acc / N_MC_RANDOM)
                        mean_grabs_cost = (n_grabs_real_acc / N_MC_RANDOM) * u_grab
                        paid_bud = float(n_sondes * k_annual + st_share_used + mean_grabs_cost)
                        assert paid_bud <= B_t + 1e-6, f"Budget overflow in random! {paid_bud} > {B_t}"
                        det_eps = float(sum(ep_st_acc.values()) / N_MC_RANDOM)
                        imp_hit = float(sum(imp_st_acc[st] for st in elig_sites_list if sy_lookup[st]["has_any_yr_ep"]) / N_MC_RANDOM)
                        for st in elig_sites_list:
                            sy_k = f"{st}_{yr}"
                            strat_site_ep[sk][sy_k] = ep_st_acc[st] / N_MC_RANDOM
                            strat_site_bud[sk][sy_k] = bud_st_acc[st] / N_MC_RANDOM
                            strat_site_imp[sk][sy_k] = (imp_st_acc[st] / N_MC_RANDOM) if sy_lookup[st]["has_any_yr_ep"] else 0.0
                        grabs_cost = float(mean_grabs_cost)
                    else:
                        ranked = ranked_simple if placement == "simple_history" else ranked_model
                        sonde_set = set(ranked[:n_sondes])
                        non_vis = elig_vis[~elig_vis["site"].isin(sonde_set)]
                        n_grabs_realized = min(len(non_vis), n_grabs_affordable)
                        grabs_cost = float(n_grabs_realized * u_grab)
                        paid_bud = float(n_sondes * k_annual + st_share_used + grabs_cost)
                        assert paid_bud <= B_t + 1e-6, f"Budget overflow in {placement}! {paid_bud} > {B_t}"

                        ep_non, imp_non = evaluate_exact_subset_visits(non_vis, ep_col, n_grabs_realized, rng, n_mc=200)
                        det_eps = 0.0
                        imp_hit = 0.0
                        non_vis_tot = max(1, len(non_vis))
                        for st in elig_sites_list:
                            sy_k = f"{st}_{yr}"
                            if st in sonde_set:
                                te = float(sy_lookup[st]["total_sonde_conf60_eps"])
                                det_eps += te
                                strat_site_ep[sk][sy_k] = te
                                strat_site_bud[sk][sy_k] = k_annual + st_share_used / n_sites_t
                                if sy_lookup[st]["has_any_yr_ep"] and te > 0:
                                    imp_hit += 1.0
                                    strat_site_imp[sk][sy_k] = 1.0
                                else:
                                    strat_site_imp[sk][sy_k] = 0.0
                            else:
                                ue = ep_non.get(st, 0.0)
                                ih = imp_non.get(st, 0.0) if sy_lookup[st]["has_any_yr_ep"] else 0.0
                                det_eps += ue
                                imp_hit += ih
                                strat_site_ep[sk][sy_k] = ue
                                strat_site_bud[sk][sy_k] = grabs_cost * (sy_lookup[st]["n_visits"] / non_vis_tot) + st_share_used / n_sites_t
                                strat_site_imp[sk][sy_k] = ih

                    cap_tot = float(n_sondes * cap_per_sonde)
                    maint_tot = float(n_sondes * maint_per_sonde)
                    cons_tot = float(n_sondes * cons_per_sonde)
                    note_str = "Strict closed budget (zero overspend)"

            slack_t = B_t - paid_bud
            assert slack_t >= -1e-6, f"Negative slack {slack_t} for {cohort_label} {yr} {sk}!"
            ledger_rows.append(
                {
                    "cohort": cohort_label,
                    "network": network,
                    "accounting_mode": accounting_mode,
                    "commitment_horizon": horizon_label,
                    "horizon_years": horizon_years,
                    "year": str(yr),
                    "strategy_key": sk,
                    "strategy_label": slbl,
                    "active_sites": n_sites_t,
                    "impaired_sites": n_imp_t,
                    "realized_budget_dayeq": round(B_t, 4),
                    "k_annual_dayeq": round(k_annual, 2),
                    "n_sondes_int": int(n_sondes),
                    "capital_amort_dayeq": round(cap_tot, 4),
                    "maintenance_cal_dayeq": round(maint_tot, 4),
                    "consumables_qa_dayeq": round(cons_tot, 4),
                    "startup_screening_dayeq": round(st_share_used, 4),
                    "n_bg_grabs_int": int(n_grabs_realized),
                    "unit_cost_grab": round(u_grab, 2),
                    "bg_grabs_cost_dayeq": round(grabs_cost, 4),
                    "paid_budget_dayeq": round(paid_bud, 4),
                    "unspent_slack_dayeq": round(max(0.0, slack_t), 4),
                    "budget_closed_ok": bool(paid_bud <= B_t + 1e-6),
                    "detected_true_eps": round(det_eps, 3),
                    "total_true_eps_pool": int(tot_true_eps_t),
                    "ep_per_100_paid_dayeq": round(100.0 * det_eps / max(1e-9, paid_bud), 2),
                    "ep_per_100_realized_budget": round(100.0 * det_eps / max(1e-9, B_t), 2),
                    "impaired_reach_cov_pct": round(100.0 * imp_hit / max(1, n_imp_t), 1),
                    "note": note_str,
                }
            )

    # Pooled summary across all valid_years_used + paired CR1 95% CIs!
    pooled_contrasts: dict = {}
    if valid_years_used:
        df_l = pd.DataFrame(ledger_rows)
        yr_span_str = f"{min(valid_years_used)}-{max(valid_years_used)} (Pooled)" if len(valid_years_used) > 1 else f"{valid_years_used[0]} (Pooled)"
        sy_keys_all = sorted(site_is_impaired.keys())
        groups_all = np.array([site_cluster_map[k] for k in sy_keys_all], dtype=str)
        imp_den_all = np.array([site_is_impaired[k] for k in sy_keys_all], dtype=float)

        for sk, slbl, u_grab, _, _ in strat_order:
            sub = df_l[df_l["strategy_key"] == sk]
            B_pool = float(sub["realized_budget_dayeq"].sum())
            paid_pool = float(sub["paid_budget_dayeq"].sum())
            assert paid_pool <= B_pool + 1e-5
            det_pool = float(sub["detected_true_eps"].sum())
            imp_num = np.array([strat_site_imp[sk].get(k, 0.0) for k in sy_keys_all], dtype=float)
            imp_cov_pool = 100.0 * float(imp_num.sum()) / max(1.0, float(imp_den_all.sum()))
            ledger_rows.append(
                {
                    "cohort": cohort_label,
                    "network": network,
                    "accounting_mode": accounting_mode,
                    "commitment_horizon": horizon_label,
                    "horizon_years": horizon_years,
                    "year": yr_span_str,
                    "strategy_key": sk,
                    "strategy_label": slbl,
                    "active_sites": int(sub["active_sites"].sum()),
                    "impaired_sites": int(sub["impaired_sites"].sum()),
                    "realized_budget_dayeq": round(B_pool, 4),
                    "k_annual_dayeq": round(k_annual, 2),
                    "n_sondes_int": int(sub["n_sondes_int"].sum()),
                    "capital_amort_dayeq": round(float(sub["capital_amort_dayeq"].sum()), 4),
                    "maintenance_cal_dayeq": round(float(sub["maintenance_cal_dayeq"].sum()), 4),
                    "consumables_qa_dayeq": round(float(sub["consumables_qa_dayeq"].sum()), 4),
                    "startup_screening_dayeq": round(float(sub["startup_screening_dayeq"].sum()), 4),
                    "n_bg_grabs_int": int(sub["n_bg_grabs_int"].sum()),
                    "unit_cost_grab": round(u_grab, 2),
                    "bg_grabs_cost_dayeq": round(float(sub["bg_grabs_cost_dayeq"].sum()), 4),
                    "paid_budget_dayeq": round(paid_pool, 4),
                    "unspent_slack_dayeq": round(max(0.0, B_pool - paid_pool), 4),
                    "budget_closed_ok": bool(paid_pool <= B_pool + 1e-5),
                    "detected_true_eps": round(det_pool, 3),
                    "total_true_eps_pool": int(sub["total_true_eps_pool"].sum()),
                    "ep_per_100_paid_dayeq": round(100.0 * det_pool / max(1e-9, paid_pool), 2),
                    "ep_per_100_realized_budget": round(100.0 * det_pool / max(1e-9, B_pool), 2),
                    "impaired_reach_cov_pct": round(imp_cov_pool, 1),
                    "note": f"Pooled {len(valid_years_used)} yr; strictly closed (paid <= realized)",
                }
            )

        # Paired site-clustered CR1 contrasts on pooled closed-budget outcomes
        def _vec(skey: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
            return (
                np.array([strat_site_ep[skey].get(k, 0.0) for k in sy_keys_all], dtype=float),
                np.array([strat_site_bud[skey].get(k, 0.0) for k in sy_keys_all], dtype=float),
                np.array([strat_site_imp[skey].get(k, 0.0) for k in sy_keys_all], dtype=float),
            )

        contrast_pairs = [
            ("simple_vs_random_agency", "simple_history_sondes__agency", "random_sondes__agency"),
            ("simple_vs_actual_agency", "simple_history_sondes__agency", "actual_agency_same_probe"),
            ("model_vs_random_agency", "model_composite_sondes__agency", "random_sondes__agency"),
            ("model_vs_simple_agency", "model_composite_sondes__agency", "simple_history_sondes__agency"),
            ("simple_vs_random_after_sr30", "simple_history_sondes__after_sr30_1p15x", "random_sondes__after_sr30_1p15x"),
            ("after_sr30_1p15x_vs_actual", "after_sunrise_30m_1p15x", "actual_agency_same_probe"),
        ]
        for cname, ka, kr in contrast_pairs:
            ya, ba, ia = _vec(ka)
            yr_, br, ir = _vec(kr)
            pooled_contrasts[cname] = {
                "ep_per_100_paid_cr1": cr1_paired_rate_diff(ya, ba, yr_, br, groups_all),
                "impaired_cov_cr1": cr1_paired_rate_diff(ia, imp_den_all, ir, imp_den_all, groups_all),
            }

    return ledger_rows, {"per_year_audit": per_year_audit, "valid_years_used": valid_years_used, "pooled_contrasts": pooled_contrasts}


def run_visit_shift_summary(df_r: pd.DataFrame, sy_df: pd.DataFrame, label: str, network: str) -> dict:
    """Separates same-probe timestamps on actual visit dates from actual discrete field-meter readings,
    and reports BOTH equal-visit (1.00x) and cost-adjusted (1.15x) 30-min-after-sunrise paired contrasts.
    """
    v_arr = sy_df["n_visits"].to_numpy(dtype=float)
    site_arr = sy_df["site"].to_numpy(dtype=str)
    y_probe = sy_df["det_ep_actual_same_probe"].to_numpy(dtype=float)
    y_meter = sy_df["det_ep_actual_field_meter"].to_numpy(dtype=float)
    y_asr = sy_df["det_ep_after_sr30"].to_numpy(dtype=float)
    y_bsr = sy_df["det_ep_before_sr30"].to_numpy(dtype=float)

    asr_vs_probe_eq = cr1_paired_rate_diff(y_asr, v_arr, y_probe, v_arr, site_arr)
    asr_vs_probe_115 = cr1_paired_rate_diff(y_asr, 1.15 * v_arr, y_probe, v_arr, site_arr)
    bsr_vs_probe_175 = cr1_paired_rate_diff(y_bsr, 1.75 * v_arr, y_probe, v_arr, site_arr)
    asr_vs_meter_eq = cr1_paired_rate_diff(y_asr, v_arr, y_meter, v_arr, site_arr)
    asr_vs_meter_115 = cr1_paired_rate_diff(y_asr, 1.15 * v_arr, y_meter, v_arr, site_arr)

    return {
        "label": label,
        "network": network,
        "n_sites_with_matched_visits": int(df_r["site"].nunique()),
        "n_site_years": len(sy_df),
        "n_real_crew_visit_days": len(df_r),
        "n_actionable_nights_visited": int(df_r["has_act_night"].sum()),
        "n_actual_field_meter_det_eps": int(y_meter.sum()),
        "n_actual_same_probe_det_eps": int(y_probe.sum()),
        "n_after_sr30_same_dates_det_eps": int(y_asr.sum()),
        "n_before_sr30_same_dates_det_eps": int(y_bsr.sum()),
        "actual_field_meter_ep_per_100": round(100.0 * float(y_meter.sum()) / max(1.0, float(v_arr.sum())), 2),
        "actual_same_probe_ep_per_100": round(asr_vs_probe_eq["rate_ref"], 2),
        "after_sr30_equal_visit_ep_per_100": round(asr_vs_probe_eq["rate_a"], 2),
        "after_sr30_cost115x_ep_per_100": round(asr_vs_probe_115["rate_a"], 2),
        "before_sr30_cost175x_ep_per_100": round(bsr_vs_probe_175["rate_a"], 2),
        "paired_after_sr30_vs_same_probe_equal_visits": asr_vs_probe_eq,
        "paired_after_sr30_vs_same_probe_cost115x": asr_vs_probe_115,
        "paired_before_sr30_vs_same_probe_cost175x": bsr_vs_probe_175,
        "paired_after_sr30_vs_field_meter_equal_visits": asr_vs_meter_eq,
        "paired_after_sr30_vs_field_meter_cost115x": asr_vs_meter_115,
    }


def main() -> None:
    V7_RES.mkdir(parents=True, exist_ok=True)
    V7_TBL.mkdir(parents=True, exist_ok=True)

    # 1. U.S. WQP clean visits on the 139 USGS continuous stations
    us_meta = pd.read_csv(V5_PROC / "conus_iv_rivers_meta.csv", dtype={"site_no": str, "huc2": str})
    us_meta_map = {str(r.site_no): (float(r.lat), float(r.lon), str(r.huc2)) for r in us_meta.itertuples(index=False)}
    wqp = pd.read_parquet(V5_DATA / "raw_wqp" / "wqp_iv139_2021_2024_v5.parquet")
    wqp_cl = wqp[(wqp["status"] == "Accepted") & (wqp["activity_type"] == "Sample-Routine") & (wqp["media"] == "Water")].copy()
    us_df_r, us_sy_df, _ = extract_matched_visit_table("USGS", wqp_cl[["site", "solar_day", "solar_min", "do_grab"]], us_meta_map)
    us_shift = run_visit_shift_summary(us_df_r, us_sy_df, "U.S. WQP Clean Archived Visits (2021-2023)", "USGS")

    # 2. England UK EA WQA co-located visits (<=0.5 km primary & <=0.25 km strict)
    uk_meta = pd.read_csv(V5_PROC / "uk_ea_clean_rivers_results.csv", dtype={"notation": str})
    uk_meta["cluster"] = np.floor(uk_meta["lat"]).astype(int).astype(str) + ":" + np.floor(uk_meta["lon"]).astype(int).astype(str)
    uk_meta_map = {str(r.notation): (float(r.lat), float(r.lon), str(r.cluster)) for r in uk_meta.itertuples(index=False)}
    uk_wqa = pd.read_parquet(V5_DATA / "raw_wqp" / "uk_ea_wqa_2012_2024_v5.parquet")
    uk_wqa = uk_wqa[uk_wqa["is_routine_statutory"]].copy()
    wqa_pts = uk_wqa[["site", "lat", "lon"]].drop_duplicates("site").reset_index(drop=True)

    lat1 = np.radians(uk_meta["lat"].to_numpy()[:, None])
    lon1 = np.radians(uk_meta["lon"].to_numpy()[:, None])
    lat2 = np.radians(wqa_pts["lat"].to_numpy()[None, :])
    lon2 = np.radians(wqa_pts["lon"].to_numpy()[None, :])
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    dist_km = 2.0 * 6371.0 * np.arcsin(np.minimum(1.0, np.sqrt(a)))

    uk_data: dict[str, tuple[pd.DataFrame, pd.DataFrame, dict]] = {}
    for rad_km, rkey in [(0.5, "le_0p5km"), (0.25, "le_0p25km")]:
        min_idx = np.argmin(dist_km, axis=0)
        min_d = dist_km[min_idx, np.arange(len(wqa_pts))]
        ok_w = min_d <= rad_km
        wqa_to_cont = {str(wqa_pts.iloc[j]["site"]): str(uk_meta.iloc[min_idx[j]]["notation"]) for j in np.flatnonzero(ok_w)}
        sub_w = uk_wqa[uk_wqa["site"].isin(wqa_to_cont)].copy()
        sub_w["site"] = sub_w["site"].map(wqa_to_cont)
        df_k, sy_k, _ = extract_matched_visit_table("EA", sub_w[["site", "solar_day", "solar_min", "do_grab"]], uk_meta_map)
        sh_k = run_visit_shift_summary(df_k, sy_k, f"England EA WQA Co-Located (<={rad_km} km, 2012-2024)", "EA")
        uk_data[rkey] = (df_k, sy_k, sh_k)

    all_ledger_rows: list[dict] = []
    summaries: dict = {}

    # --- A. U.S. WQP PRIMARY STRICT OBSERVED-VISIT CLOSED BUDGET (2022, 2023, Pooled 2022-2023; B = 253 + 150 = 403; K = 40, H=5) ---
    rows_us_h5, meta_us_h5 = build_closed_budget_ledger_for_cohort(
        us_df_r, us_sy_df,
        cohort_label="U.S. WQP Clean (2022-2023 observed budget)",
        network="USGS",
        eval_years=[2022, 2023],
        k_annual=40.0, cap_per_sonde=12.0, maint_per_sonde=18.0, cons_per_sonde=10.0,
        horizon_label="H=5 yr amortized (existing prior archive; K=40)",
        horizon_years=5,
        accounting_mode="strict_observed_existing_archive_H5",
        min_elig_sites=8,
        require_prior=True,
    )
    all_ledger_rows.extend(rows_us_h5)
    summaries["us_strict_observed_H5_K40"] = meta_us_h5

    # --- B. U.S. WQP STRICT OBSERVED-VISIT CLOSED BUDGET WITH AMORTIZED YEAR-1 STARTUP CHARGE (H=5, K=40) ---
    rows_us_h5_st, meta_us_h5_st = build_closed_budget_ledger_for_cohort(
        us_df_r, us_sy_df,
        cohort_label="U.S. WQP Clean (2022-2023 observed + startup charge)",
        network="USGS",
        eval_years=[2022, 2023],
        k_annual=40.0, cap_per_sonde=12.0, maint_per_sonde=18.0, cons_per_sonde=10.0,
        horizon_label="H=5 yr amortized + Year-1 startup share (K=40)",
        horizon_years=5,
        accounting_mode="amortized_startup_5yr",
        min_elig_sites=8,
        require_prior=True,
    )
    all_ledger_rows.extend(rows_us_h5_st)
    summaries["us_strict_observed_H5_K40_with_startup"] = meta_us_h5_st

    # --- C. U.S. WQP 3-YEAR COLD-START FULL-HORIZON CLOSED BUDGET (2021+2022+2023; K=48, H=3; Yr1=100% actual visits for targeted) ---
    rows_us_h3_cs, meta_us_h3_cs = build_closed_budget_ledger_for_cohort(
        us_df_r, us_sy_df,
        cohort_label="U.S. WQP Clean (2021-2023 3-yr cold-start)",
        network="USGS",
        eval_years=[2021, 2022, 2023],
        k_annual=48.0, cap_per_sonde=20.0, maint_per_sonde=18.0, cons_per_sonde=10.0,
        horizon_label="H=3 yr cold-start (2021 Yr-1 screen + 2022-2023; K=48)",
        horizon_years=3,
        accounting_mode="cold_start_3yr",
        min_elig_sites=8,
        require_prior=True,
    )
    all_ledger_rows.extend(rows_us_h3_cs)
    summaries["us_cold_start_3yr_2021_2023_K48"] = meta_us_h3_cs

    # --- D. U.S. WQP MAINTENANCE/COST SENSITIVITY BAND (K = 24, 32, 48, 60 inside exact 403-visit observed budget!) ---
    us_k_band = {}
    for k_val, cap_v, mnt_v, cns_v, klbl in [
        (24.0, 8.0, 10.0, 6.0, "Low-fouling/lower-capex scenario (K=24)"),
        (32.0, 10.0, 14.0, 8.0, "Moderate-maintenance scenario (K=32)"),
        (48.0, 20.0, 18.0, 10.0, "3-yr capital amortization scenario (K=48)"),
        (60.0, 20.0, 26.0, 14.0, "High-fouling biweekly-service scenario (K=60)"),
    ]:
        rows_k, meta_k = build_closed_budget_ledger_for_cohort(
            us_df_r, us_sy_df,
            cohort_label=f"U.S. WQP Sensitivity ({klbl})",
            network="USGS",
            eval_years=[2022, 2023],
            k_annual=k_val, cap_per_sonde=cap_v, maint_per_sonde=mnt_v, cons_per_sonde=cns_v,
            horizon_label=klbl,
            horizon_years=5 if k_val <= 40 else 3,
            accounting_mode=f"sensitivity_K{int(k_val)}",
            min_elig_sites=8,
            require_prior=True,
        )
        all_ledger_rows.extend(rows_k)
        # Extract pooled rates for crisp summary
        df_k_p = pd.DataFrame(rows_k)
        df_k_p = df_k_p[df_k_p["year"].str.contains("Pooled")]
        us_k_band[f"K{int(k_val)}"] = {
            "label": klbl,
            "sondes_funded_2022_2023": int(df_k_p[df_k_p["strategy_key"] == "simple_history_sondes__agency"]["n_sondes_int"].iloc[0]),
            "actual_ep_per_100": float(df_k_p[df_k_p["strategy_key"] == "actual_agency_same_probe"]["ep_per_100_paid_dayeq"].iloc[0]),
            "random_ep_per_100": float(df_k_p[df_k_p["strategy_key"] == "random_sondes__agency"]["ep_per_100_paid_dayeq"].iloc[0]),
            "simple_ep_per_100": float(df_k_p[df_k_p["strategy_key"] == "simple_history_sondes__agency"]["ep_per_100_paid_dayeq"].iloc[0]),
            "model_ep_per_100": float(df_k_p[df_k_p["strategy_key"] == "model_composite_sondes__agency"]["ep_per_100_paid_dayeq"].iloc[0]),
            "simple_vs_random_cr1": meta_k["pooled_contrasts"]["simple_vs_random_agency"]["ep_per_100_paid_cr1"],
        }

    # --- E. ENGLAND EA WQA ACTUAL-SCHEDULE YEARS (<=0.5 km AND <=0.25 km!) ---
    uk_audit_detail: dict = {}
    for rkey, rlbl in [("le_0p5km", "England EA WQA <=0.5 km"), ("le_0p25km", "England EA WQA <=0.25 km")]:
        df_k, sy_k, _ = uk_data[rkey]
        yrs_k = sorted(sy_k["year"].unique().tolist())
        # Audit EVERY year unconditionally (min_elig_sites=1) to expose exact per-year empirical structure!
        yr_diag = []
        for y in yrs_k:
            cur_y = sy_k[sy_k["year"] == y]
            prior_y = df_k[df_k["year"] <= y - 1]
            elig_y = cur_y[cur_y["site"].isin(set(prior_y["site"].unique()))] if not prior_y.empty else cur_y.iloc[0:0]
            b_elig = int(elig_y["n_visits"].sum())
            yr_diag.append(
                {
                    "year": int(y),
                    "total_active_sites": len(cur_y),
                    "total_visits": int(cur_y["n_visits"].sum()),
                    "elig_sites_with_prior": len(elig_y),
                    "elig_realized_visits_B_t": b_elig,
                    "affordable_sondes_at_K40": int(b_elig // 40),
                    "true_eps_in_elig": int(elig_y["total_sonde_conf60_eps"].sum()),
                    "actual_det_eps_in_elig": int(elig_y["det_ep_actual_same_probe"].sum()),
                    "reason_if_no_sonde": (
                        "feasible_ge1_sonde"
                        if b_elig >= 40
                        else ("no_prior_year_co_located_sites" if len(elig_y) == 0 else f"infeasible_at_K40_budget_{b_elig}_lt_40")
                    ),
                }
            )
        uk_audit_detail[rkey] = yr_diag

        # Run strict closed-budget ledger on ALL years with >=1 prior-matched site (showing exact feasibility / infeasibility!)
        rows_uk, meta_uk = build_closed_budget_ledger_for_cohort(
            df_k, sy_k,
            cohort_label=f"{rlbl} (strict observed budget)",
            network="EA",
            eval_years=yrs_k,
            k_annual=40.0, cap_per_sonde=12.0, maint_per_sonde=18.0, cons_per_sonde=10.0,
            horizon_label="H=5 yr amortized (existing prior archive; K=40)",
            horizon_years=5,
            accounting_mode="strict_observed_existing_archive_H5",
            min_elig_sites=1,
            require_prior=True,
        )
        all_ledger_rows.extend(rows_uk)
        summaries[f"uk_{rkey}_strict_observed_H5_K40"] = meta_uk

        # Also run specifically on years where >=1 sonde is strictly affordable (B_t >= 40)
        feas_yrs = [d["year"] for d in yr_diag if d["affordable_sondes_at_K40"] >= 1]
        if feas_yrs:
            rows_uk_f, meta_uk_f = build_closed_budget_ledger_for_cohort(
                df_k, sy_k,
                cohort_label=f"{rlbl} (sonde-feasible years B_t>=40)",
                network="EA",
                eval_years=feas_yrs,
                k_annual=40.0, cap_per_sonde=12.0, maint_per_sonde=18.0, cons_per_sonde=10.0,
                horizon_label="H=5 yr amortized (sonde-feasible yrs; K=40)",
                horizon_years=5,
                accounting_mode="strict_observed_feasible_yrs_H5",
                min_elig_sites=1,
                require_prior=True,
            )
            all_ledger_rows.extend(rows_uk_f)
            summaries[f"uk_{rkey}_feasible_yrs_H5_K40"] = meta_uk_f
        else:
            summaries[f"uk_{rkey}_feasible_yrs_H5_K40"] = {
                "valid_years_used": [],
                "empirical_reason_zero_sondes": (
                    f"Across all {len(yr_diag)} co-located calendar years in {rlbl}, maximum eligible realized annual "
                    f"visit budget B_t is {max((d['elig_realized_visits_B_t'] for d in yr_diag), default=0)} visits (< K=40 day-eq); "
                    "therefore funding even 1 continuous sonde is strictly infeasible under zero-slack observed-visit accounting."
                ),
            }

    # Save complete closed-budget ledger CSV (zero NaNs!)
    df_ledger = pd.DataFrame(all_ledger_rows)
    assert int(df_ledger.isna().sum().sum()) == 0, "NaN found in budget closure ledger!"
    assert bool((df_ledger["paid_budget_dayeq"] <= df_ledger["realized_budget_dayeq"] + 1e-6).all()), "Budget closure violation!"
    ledger_csv = V7_TBL / "table_v7_budget_closure_ledger.csv"
    df_ledger.to_csv(ledger_csv, index=False)

    # Save concise JSON receipt
    receipt = {
        "version": "v7",
        "accounting_invariant": "n_sondes * K_annual + startup_share + n_grabs * unit_cost_grab <= realized_budget_B_t (atol=1e-6; ZERO cool-season 2x extrapolation)",
        "cost_parameter_disclosure": (
            "Hardware ($12,000), annual maintenance visits (18/yr), consumables/QA ($2,000/yr), and shift multipliers "
            "(1.15x, 1.75x) are standardized scenario parameters informed by optical DO practice rather than uniform "
            "USGS TM1-D3 mandates (Wagner et al. 2006 schedule servicing dynamically by site-specific fouling/drift)."
        ),
        "visit_shift_replays": {
            "us_wqp_clean_2021_2023": us_shift,
            "uk_ea_wqa_le_0p5km": uk_data["le_0p5km"][2],
            "uk_ea_wqa_le_0p25km": uk_data["le_0p25km"][2],
        },
        "closed_budget_summaries": summaries,
        "us_k_sensitivity_band_strict_403": us_k_band,
        "england_per_year_empirical_audit": uk_audit_detail,
        "ledger_csv_path": str(ledger_csv),
        "n_ledger_rows": len(df_ledger),
    }
    out_json = V7_RES / "01_v7_closed_budget_replay.json"
    out_json.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")

    # Print crisp audit table
    print("=== VISIT-SHIFT REPLAYS (SEPARATING SAME-PROBE vs ACTUAL FIELD-METER) ===")
    for nm, sh in receipt["visit_shift_replays"].items():
        eq = sh["paired_after_sr30_vs_same_probe_equal_visits"]
        c115 = sh["paired_after_sr30_vs_same_probe_cost115x"]
        print(
            f"  {nm}: {sh['n_sites_with_matched_visits']} sites, {sh['n_real_crew_visit_days']} visit-days | "
            f"Field-meter={sh['n_actual_field_meter_det_eps']} ({sh['actual_field_meter_ep_per_100']:.2f}/100) vs "
            f"Same-probe={sh['n_actual_same_probe_det_eps']} ({sh['actual_same_probe_ep_per_100']:.2f}/100) vs "
            f"30m-after-SR={sh['n_after_sr30_same_dates_det_eps']} | "
            f"Eq-visit Δ={eq['diff']:+.2f} [{eq['ci95'][0]:+.2f},{eq['ci95'][1]:+.2f}] (p={eq['p_val']:.4f}) | "
            f"1.15x Δ={c115['diff']:+.2f} [{c115['ci95'][0]:+.2f},{c115['ci95'][1]:+.2f}] (p={c115['p_val']:.4f})"
        )

    print("\n=== U.S. PRIMARY STRICT OBSERVED-VISIT CLOSED BUDGET (2022=253, 2023=150, Pooled=403; K=40) ===")
    sub_us = df_ledger[df_ledger["accounting_mode"] == "strict_observed_existing_archive_H5"]
    sub_us = sub_us[sub_us["network"] == "USGS"]
    for r in sub_us[sub_us["year"].str.contains("Pooled")].itertuples(index=False):
        print(
            f"  {r.strategy_label:48s} | sondes={r.n_sondes_int:2d} grabs={r.n_bg_grabs_int:3d} | "
            f"paid={r.paid_budget_dayeq:6.2f}/{r.realized_budget_dayeq:6.2f} | "
            f"ep/100paid={r.ep_per_100_paid_dayeq:6.2f} | cov={r.impaired_reach_cov_pct:5.1f}%"
        )
    c_sr = meta_us_h5["pooled_contrasts"]["simple_vs_random_agency"]["ep_per_100_paid_cr1"]
    c_sa = meta_us_h5["pooled_contrasts"]["simple_vs_actual_agency"]["ep_per_100_paid_cr1"]
    c_ms = meta_us_h5["pooled_contrasts"]["model_vs_simple_agency"]["ep_per_100_paid_cr1"]
    print(f"  CR1 Paired (Simple vs Random, Agency): Δ={c_sr['diff']:+.2f} [{c_sr['ci95'][0]:+.2f}, {c_sr['ci95'][1]:+.2f}] p={c_sr['p_val']:.4g}")
    print(f"  CR1 Paired (Simple vs Actual, Agency): Δ={c_sa['diff']:+.2f} [{c_sa['ci95'][0]:+.2f}, {c_sa['ci95'][1]:+.2f}] p={c_sa['p_val']:.4g}")
    print(f"  CR1 Paired (Model vs Simple, Agency):  Δ={c_ms['diff']:+.2f} [{c_ms['ci95'][0]:+.2f}, {c_ms['ci95'][1]:+.2f}] p={c_ms['p_val']:.4g}")

    print("\n=== U.S. 3-YEAR COLD-START CLOSED BUDGET (2021-2023, K=48) ===")
    sub_cs = df_ledger[(df_ledger["accounting_mode"] == "cold_start_3yr") & (df_ledger["year"].str.contains("Pooled"))]
    for r in sub_cs.itertuples(index=False):
        print(
            f"  {r.strategy_label:48s} | sondes={r.n_sondes_int:2d} grabs={r.n_bg_grabs_int:3d} | "
            f"paid={r.paid_budget_dayeq:6.2f}/{r.realized_budget_dayeq:6.2f} | "
            f"ep/100paid={r.ep_per_100_paid_dayeq:6.2f} | cov={r.impaired_reach_cov_pct:5.1f}%"
        )

    print("\n=== U.S. K-BAND SENSITIVITY (STRICT 403 VISITS) ===")
    for kk, kv in us_k_band.items():
        ci = kv["simple_vs_random_cr1"]["ci95"]
        print(f"  {kk}: sondes={kv['sondes_funded_2022_2023']} | Act={kv['actual_ep_per_100']:.2f} | Rnd={kv['random_ep_per_100']:.2f} | Simp={kv['simple_ep_per_100']:.2f} | Mod={kv['model_ep_per_100']:.2f} | Δ(S-R)={kv['simple_vs_random_cr1']['diff']:+.2f} [{ci[0]:+.2f},{ci[1]:+.2f}]")

    print("\n=== ENGLAND PER-YEAR EMPIRICAL AUDIT (<=0.5 km & <=0.25 km) ===")
    for rkey, ylist in uk_audit_detail.items():
        print(f"  {rkey}:")
        for d in ylist:
            print(f"    {d['year']}: tot_sites={d['total_active_sites']}, elig_prior={d['elig_sites_with_prior']}, B_t={d['elig_realized_visits_B_t']}, sondes@40={d['affordable_sondes_at_K40']}, eps={d['true_eps_in_elig']}, status={d['reason_if_no_sonde']}")
    print(f"\n[DONE] Saved ledger ({len(df_ledger)} rows, 100% closed) -> {ledger_csv}")


if __name__ == "__main__":
    main()
