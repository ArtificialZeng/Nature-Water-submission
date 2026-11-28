"""Step 12 (v5): Strictly leak-free, real-calendar, equal-budget operational monitoring protocol
scenario analysis across U.S. (USGS) and English (EA) multi-year UTC sensor panels.

Key Round-2 methodological upgrades over v4:
  1. FULL REAL 184-DAY WARM-SEASON CALENDAR (May 1 - Oct 31): Visits are scheduled across the
     entire real calendar INCLUDING missing/outage days (which still consume travel/labor budget!),
     and continuous sondes reflect empirical archive uptime + telemetry confirmation delays
     (30 / 60 / 120 min) rather than 100% ideal detection.
  2. COUNTRY-SPECIFIC FROZEN OFFICIAL CLOCKS (ZERO CROSS-ATLANTIC BORROWING):
     - U.S. uses strictly prior-year (<= Year t-1) clean WQP Accepted+Routine+Water visits.
     - England uses strictly prior-year (<= Year t-1) official UK Environment Agency Water Quality
       Archive routine/statutory river DO visits (238,848 visits), plus explicit England-specific
       daytime working-hours sensitivity grids (09:00-16:00 uniform, 09:00-12:00, 12:00-16:00).
  3. STRICTLY LEAK-FREE ANNUAL EXPANDING-WINDOW RISK RANKING (Decision Date = 1 April of Year t,
     all training data strictly frozen <= 31 October of Year t-1):
     - Random sonde placement at identical budget (isolating targeting skill from sensor hardware).
     - Deployable Year-1/prior-year FINITE-VISIT daytime screening (12 warm-season visits/yr on
       the frozen country clock, propagating finite-visit ranking noise across MC draws!).
     - Dense prior-year daytime screening benchmark (all <= t-1 afternoon observations).
     - Strictly leak-free Leave-One-Region-Out static physiographic model trained ONLY on other
       regions AND strictly prior years (<= t-1), using ONLY time-invariant geographic covariates
       (REMOVED England multi-year mean_temp AND U.S. observed median_spcond!).
     - Retrospective oracle hindsight upper bound (clearly labeled non-deployable).
     - Complete explicit Data-Freeze Table exported in JSON and Supplementary Table S5.
  4. TRUE CONTIGUOUS CROSS-MIDNIGHT EPISODES + STRATEGY-SPECIFIC LEAD TIMES:
     - Counts BOTH true contiguous cross-midnight actionable episodes (never merging separated
       consecutive nights!) AND adjacent-night management clusters transparently.
     - Computes episodic (2-24 h) lead times INDEPENDENTLY on each strategy's own detected episodes
       (weighted blend of its targeted sonde-tier telemetry detections at 30/60/120 min confirmation
       and its non-sonde background grab detections — NEVER copying full-sample telemetry lead time!).
  5. BASIN x YEAR AND WATERSHED-CLUSTERED PAIRED-DIFFERENCE 95% CIs (Cameron & Miller 2015 CR1
     linearized ratio-estimator SE with t(G-1) critical values) rather than narrow schedule-resampling
     CIs, explicitly framed as scenario-based resource-allocation models with travel, maintenance,
     revisit, and outage-cost accounting.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
PROC = DATA / "processed"
RES = ROOT / "results"
TBL = ROOT / "tables"

EPOCH = pd.Timestamp("1970-01-01", tz="UTC")
N_MC = 500
RNG_SEED = 20261128

DAYTIME_VISIT_USD_BENCHMARK = 200.0
NIGHT_COST_MULTIPLIERS = (1.0, 1.35, 1.75, 2.5)
SONDE_ANNUAL_VISIT_EQS = (20, 30, 40, 60, 80, 100)
ANNUAL_VISIT_BUDGETS = (12, 24, 52)
CONFIRM_DELAYS_MIN = (30, 60, 120)
CENTRAL_CONFIRM_MIN = 60  # Conservative 60-min confirmation default (30/60/120 all reported!)

SLOT_BINS = [
    ("predawn", lambda sh: sh < 6.0),
    ("morning07", lambda sh: (sh >= 6.0) & (sh < 7.5)),
    ("morning08", lambda sh: (sh >= 7.5) & (sh < 9.25)),
    ("overpass", lambda sh: (sh >= 9.25) & (sh < 11.25)),
    ("midday12", lambda sh: (sh >= 11.25) & (sh < 13.25)),
    ("afternoon", lambda sh: (sh >= 13.25) & (sh < 15.25)),
    ("latepm16", lambda sh: (sh >= 15.25) & (sh < 18.0)),
    ("evening20", lambda sh: sh >= 18.0),
]

FIXED_SLOT_SOLAR_MIN = {
    "morning07": 420.0,
    "morning08": 480.0,
    "overpass": 630.0,
    "midday12": 720.0,
    "afternoon": 870.0,
    "latepm16": 960.0,
    "evening20": 1200.0,
}

# England-specific transparent daytime working-hours sensitivity grids (solar hours; UK BST = UTC+1, lon~-1.5 -> solar ~ civil - 1.1 h)
UK_DAYTIME_WINDOW_GRIDS: dict[str, dict[str, float]] = {
    # Uniform 09:00-16:00 UK BST civil (= ~07:55-14:55 solar): spans morning08, overpass, midday12, afternoon
    "uk_window_09_16_uniform": {"morning08": 0.20, "overpass": 0.30, "midday12": 0.30, "afternoon": 0.20},
    # Morning-biased 09:00-12:00 UK BST (= ~07:55-10:55 solar)
    "uk_window_09_12_morning": {"morning08": 0.45, "overpass": 0.55},
    # Afternoon-biased 12:00-16:00 UK BST (= ~10:55-14:55 solar)
    "uk_window_12_16_afternoon": {"midday12": 0.45, "afternoon": 0.45, "latepm16": 0.10},
}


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


def assign_adjacent_night_cluster_ids(day_indices: np.ndarray, act_mask: np.ndarray) -> np.ndarray:
    """Group consecutive actionable site-nights (day gap <= 1) into adjacent-night management clusters.
    NOTE: Distinct from true contiguous cross-midnight episode IDs, because consecutive nights often
    separate during intervening daytime re-oxygenation.
    """
    ep_ids = np.zeros(len(act_mask), dtype=int)
    cur_id = 0
    prev_day = -999999
    for i, (d, is_a) in enumerate(zip(day_indices, act_mask, strict=True)):
        if is_a:
            if d - prev_day > 1:
                cur_id += 1
            ep_ids[i] = cur_id
            prev_day = int(d)
    return ep_ids


# Preserve alias for unit-test compatibility
assign_distinct_episode_ids = assign_adjacent_night_cluster_ids


def assign_true_contiguous_episode_ids(
    solar_min: np.ndarray,
    values: np.ndarray,
    threshold: float = 5.0,
    max_gap_min: float = 22.5,
) -> np.ndarray:
    """Assign integer true contiguous cross-midnight episode IDs (1..M) across a continuous series,
    breaking whenever values >= threshold OR inter-sample gap > max_gap_min.
    Two consecutive nights separated by daytime recovery DO >= threshold receive DISTINCT IDs;
    one unbroken bout spanning midnight receives ONE single ID.
    """
    n = len(values)
    ep_ids = np.zeros(n, dtype=int)
    low = np.asarray(values, dtype=float) < threshold
    if not low.any():
        return ep_ids
    solar = np.asarray(solar_min, dtype=float)
    edges = np.flatnonzero(np.diff(np.r_[False, low, False]))
    cur = 0
    for s_raw, e_raw in zip(edges[::2], edges[1::2], strict=True):
        if e_raw - s_raw > 1:
            breaks = np.flatnonzero(np.diff(solar[s_raw:e_raw]) > max_gap_min + 1e-6)
            sub_s = np.r_[s_raw, s_raw + breaks + 1]
            sub_e = np.r_[s_raw + breaks + 1, e_raw]
        else:
            sub_s = np.array([s_raw])
            sub_e = np.array([e_raw])
        for gs, ge in zip(sub_s, sub_e, strict=True):
            cur += 1
            ep_ids[int(gs) : int(ge)] = cur
    return ep_ids


def nearest_index_within(solar: np.ndarray, target: float, tol: float) -> int | None:
    ix = int(np.searchsorted(solar, target))
    best_i = None
    best_d = tol + 1.0
    for cand in (ix - 1, ix):
        if 0 <= cand < len(solar):
            d = abs(solar[cand] - target)
            if d < best_d:
                best_d = d
                best_i = cand
    if best_i is not None and best_d <= tol + 1e-6:
        return best_i
    return None


def compute_clock_weights_from_df(df_visits: pd.DataFrame) -> dict:
    sh = df_visits["solar_hr"].to_numpy(dtype=float)
    if len(sh) == 0:
        return {"n_visits": 0, "bin_weights": {c: 1.0 / len(SLOT_BINS) for c, _ in SLOT_BINS}}
    weights = {col: float(fn(sh).sum() / len(sh)) for col, fn in SLOT_BINS}
    return {"n_visits": len(sh), "bin_weights": weights, "sum_weights": float(sum(weights.values()))}


def build_frozen_country_clocks() -> dict:
    """Load strictly clean official U.S. WQP and official UK EA WQA discrete grab logs and
    pre-compute strictly prior-year (<= Year t-1) frozen sampling clocks for every evaluation year t.
    """
    us_raw = pd.read_parquet(DATA / "raw_wqp" / "wqp_conus397_2015_2024_v5.parquet")
    us_clean = us_raw[(us_raw["status"] == "Accepted") & (us_raw["activity_type"] == "Sample-Routine") & (us_raw["media"] == "Water")]
    us_vis = us_clean.groupby(["site", "time_utc"], as_index=False).agg(solar_hr=("solar_hr", "first"), year=("year", "first"))

    uk_raw = pd.read_parquet(DATA / "raw_wqp" / "uk_ea_wqa_2012_2024_v5.parquet")
    uk_rout = uk_raw[uk_raw["is_routine_statutory"]]
    uk_vis = uk_rout.groupby(["site", "time_utc"], as_index=False).agg(solar_hr=("solar_hr", "first"), year=("year", "first"))

    clocks: dict = {"USGS": {"full_archive": compute_clock_weights_from_df(us_vis), "by_eval_year": {}},
                    "EA": {"full_archive": compute_clock_weights_from_df(uk_vis), "by_eval_year": {}}}

    for yr in range(2022, 2025):
        sub = us_vis[us_vis["year"] <= yr - 1]
        clocks["USGS"]["by_eval_year"][str(yr)] = {
            "freeze_cutoff": f"{yr - 1}-10-31",
            "train_years": [int(sub["year"].min()), int(sub["year"].max())],
            **compute_clock_weights_from_df(sub),
        }
    for yr in range(2013, 2026):
        sub = uk_vis[uk_vis["year"] <= yr - 1]
        if len(sub) > 0:
            clocks["EA"]["by_eval_year"][str(yr)] = {
                "freeze_cutoff": f"{yr - 1}-10-31",
                "train_years": [int(sub["year"].min()), int(sub["year"].max())],
                **compute_clock_weights_from_df(sub),
            }
    return clocks


def read_station_utc(network: str, site: str) -> tuple[pd.DatetimeIndex, np.ndarray]:
    if network == "USGS":
        raw = pd.read_parquet(DATA / "raw_usgs_stac" / f"{site}.parquet")
        ts = pd.DatetimeIndex(pd.to_datetime(raw["time"], utc=True))
    else:
        raw = pd.read_parquet(DATA / "raw_uk_ea" / f"uk_{site}.parquet", columns=["do"])
        ts = pd.DatetimeIndex(pd.to_datetime(raw.index, utc=True))
    vals = raw["do"].to_numpy(dtype=float)
    valid = np.isfinite(vals)
    return ts[valid], vals[valid]


def build_real_calendar_site_years(network: str, thr: float = 5.0) -> tuple[list[dict], pd.DataFrame, dict]:
    """Build FULL 184-day real warm-season calendars (May 1 - Oct 31) directly from raw UTC archives
    for every active station-year, tracking:
      - Missing/outage days (which still consume grab visit budget!)
      - Valid slot readings on each real calendar day (NO fallback to afternoon!)
      - Exact true contiguous cross-midnight actionable >=2h episode IDs + confirmation delays (30/60/120m)
      - Adjacent-night cluster IDs (for side-by-side comparison)
      - Empirical continuous sonde uptime per site-year
    Also extracts strictly prior-year daytime observation arrays for leak-free finite-visit screening!
    """
    if network == "USGS":
        meta = pd.read_csv(PROC / "conus_iv_rivers_meta.csv", dtype={"site_no": str, "huc2": str}).rename(
            columns={"site_no": "site", "huc2": "cluster"}
        )
    else:
        meta = pd.read_csv(PROC / "uk_ea_clean_rivers_results.csv", usecols=["notation", "lat", "lon"], dtype={"notation": str}).rename(
            columns={"notation": "site"}
        )
        meta["cluster"] = np.floor(meta["lat"]).astype(int).astype(str) + ":" + np.floor(meta["lon"]).astype(int).astype(str)

    # Load pre-computed true episodes from Step 11 for exact parity
    df_eps_all = pd.read_parquet(PROC / "v5_true_contiguous_episodes.parquet")
    df_eps_net = df_eps_all[(df_eps_all["network"] == network) & (df_eps_all["threshold"] == int(thr))].copy()
    ep_lookup: dict[tuple[str, int], dict] = {}
    for r in df_eps_net.itertuples(index=False):
        ep_lookup[(str(r.site), int(r.ep_id))] = {
            "ep_id": int(r.ep_id),
            "start_solar_min": float(r.start_solar_min),
            "nadir_solar_min": float(r.nadir_solar_min),
            "end_solar_min": float(r.end_solar_min),
            "dur_mid_hr": float(r.dur_mid_hr),
            "actionable_2h": bool(r.actionable_2h),
            "is_episodic_lt24h": bool(r.is_episodic_lt24h),
            "confirm_30m_ok": bool(r.confirm_30m_ok),
            "lead_nadir_30m_hr": float(r.lead_nadir_30m_hr) if pd.notna(r.lead_nadir_30m_hr) else np.nan,
            "lead_end_30m_hr": float(r.lead_end_30m_hr) if pd.notna(r.lead_end_30m_hr) else np.nan,
            "pre_nadir_30m": bool(r.pre_nadir_30m),
            "confirm_60m_ok": bool(r.confirm_60m_ok),
            "lead_nadir_60m_hr": float(r.lead_nadir_60m_hr) if pd.notna(r.lead_nadir_60m_hr) else np.nan,
            "lead_end_60m_hr": float(r.lead_end_60m_hr) if pd.notna(r.lead_end_60m_hr) else np.nan,
            "pre_nadir_60m": bool(r.pre_nadir_60m),
            "confirm_120m_ok": bool(r.confirm_120m_ok),
            "lead_nadir_120m_hr": float(r.lead_nadir_120m_hr) if pd.notna(r.lead_nadir_120m_hr) else np.nan,
            "lead_end_120m_hr": float(r.lead_end_120m_hr) if pd.notna(r.lead_end_120m_hr) else np.nan,
            "pre_nadir_120m": bool(r.pre_nadir_120m),
        }

    all_sy: list[dict] = []
    slots_all = ("predawn", "sr_p30", "morning07", "morning08", "overpass", "midday12", "afternoon", "latepm16", "evening20")

    for row in meta.itertuples(index=False):
        site = str(row.site)
        cluster = str(row.cluster)
        lat, lon = float(row.lat), float(row.lon)
        ts, values = read_station_utc(network, site)
        solar = (ts - EPOCH).total_seconds().to_numpy() / 60.0 + 4.0 * lon
        diffs = np.diff(solar)
        small = np.rint(diffs[(diffs >= 1) & (diffs <= 65)]).astype(int)
        if len(small) < 100:
            continue
        step = int(np.bincount(small).argmax())
        max_gap = 1.5 * step
        tol = 0.55 * step

        # Assign exact true contiguous episode IDs across the complete continuous series
        pt_ep = assign_true_contiguous_episode_ids(solar, values, threshold=thr, max_gap_min=max_gap)

        # Find all years with warm-season observations
        solar_days = np.floor(solar / 1440.0).astype(int)
        dates_all = pd.to_datetime(np.unique(solar_days), unit="D", origin="unix")
        warm_years = sorted({int(d.year) for d in dates_all if 5 <= d.month <= 10})

        for yr in warm_years:
            cal_dates = pd.date_range(f"{yr}-05-01", f"{yr}-10-31", freq="D")
            cal_days = ((cal_dates - pd.Timestamp("1970-01-01")).days).to_numpy(dtype=int)
            n_cal = len(cal_days)  # exactly 184 days

            # Quick check: how many calendar days have >=1 reading?
            yr_lo_min = cal_days[0] * 1440.0 - 720.0
            yr_hi_min = (cal_days[-1] + 1) * 1440.0 + 720.0
            i0, i1 = np.searchsorted(solar, [yr_lo_min, yr_hi_min])
            if i1 - i0 < 20:
                continue
            sol_y = solar[i0:i1]
            val_y = values[i0:i1]
            ep_y = pt_ep[i0:i1]

            days_present = set(np.floor(sol_y / 1440.0).astype(int))
            n_active_days = sum(1 for d in cal_days if d in days_present)
            if n_active_days < 30:
                continue

            # Pre-compute slot readings across ALL 184 real calendar days (NaN where missing/outage!)
            slot_val = {c: np.full(n_cal, np.nan, dtype=float) for c in slots_all}
            slot_tsol = {c: np.full(n_cal, np.nan, dtype=float) for c in slots_all}
            slot_act_ep = {c: np.zeros(n_cal, dtype=int) for c in slots_all}
            slot_loro_fa = {c: np.zeros(n_cal, dtype=bool) for c in slots_all}
            day_has_act_night = np.zeros(n_cal, dtype=bool)
            day_night_obs = np.zeros(n_cal, dtype=bool)

            # Active actionable true episode IDs occurring during May 1 - Oct 31 in this station-year
            yr_act_ep_ids: set[int] = set()
            for eid in np.unique(ep_y[ep_y > 0]):
                meta_e = ep_lookup.get((site, int(eid)))
                if (
                    meta_e is not None
                    and meta_e["actionable_2h"]
                    and meta_e["end_solar_min"] >= cal_days[0] * 1440.0
                    and meta_e["start_solar_min"] < (cal_days[-1] + 1) * 1440.0
                ):
                    yr_act_ep_ids.add(int(eid))

            for di, (day, dt) in enumerate(zip(cal_days, cal_dates, strict=True)):
                rise, _ = solar_boundaries(lat, dt)
                _, prev_ss = solar_boundaries(lat, dt - pd.Timedelta(days=1))
                n_start = (day - 1) * 1440.0 + prev_ss
                n_end = day * 1440.0 + rise
                b_n, e_n = np.searchsorted(sol_y, [n_start, n_end])
                has_n = e_n > b_n
                day_night_obs[di] = has_n
                if has_n:
                    n_eps = ep_y[b_n:e_n]
                    for eid in np.unique(n_eps[n_eps > 0]):
                        if int(eid) in yr_act_ep_ids:
                            day_has_act_night[di] = True
                            break

                # Evaluate each slot strictly on real calendar day `day`
                for col in slots_all:
                    if col == "predawn":
                        t_tar = n_end - 30.0
                    elif col == "sr_p30":
                        t_tar = n_end + 30.0
                    elif col == "evening20":
                        t_tar = (day - 1) * 1440.0 + FIXED_SLOT_SOLAR_MIN[col]
                    else:
                        t_tar = day * 1440.0 + FIXED_SLOT_SOLAR_MIN[col]
                    ci = nearest_index_within(sol_y, t_tar, tol)
                    if ci is None:
                        continue
                    v = float(val_y[ci])
                    slot_val[col][di] = v
                    slot_tsol[col][di] = float(sol_y[ci])
                    if v < thr:
                        eid = int(ep_y[ci])
                        if eid in yr_act_ep_ids:
                            slot_act_ep[col][di] = eid
                        else:
                            # Check LORO reference-negative: no other low reading in the astronomical night
                            if has_n:
                                n_low_idx = np.flatnonzero(val_y[b_n:e_n] < thr) + b_n
                                other_low = n_low_idx[n_low_idx != ci]
                                if len(other_low) == 0:
                                    slot_loro_fa[col][di] = True
                            else:
                                slot_loro_fa[col][di] = True

            # Adjacent-night management cluster IDs across the 184-day real calendar
            ncl_ids = assign_adjacent_night_cluster_ids(cal_days, day_has_act_night)
            ep_meta_sy = {eid: ep_lookup[(site, eid)] for eid in sorted(yr_act_ep_ids)}

            # Map slot detections to adjacent-night cluster IDs too
            slot_ncl_id = {c: np.where(slot_act_ep[c] > 0, np.where(ncl_ids > 0, ncl_ids, 0), 0) for c in slots_all}

            all_sy.append(
                {
                    "network": network,
                    "site": site,
                    "cluster": cluster,
                    "year": yr,
                    "lat": lat,
                    "lon": lon,
                    "native_step_min": step,
                    "n_cal_days": n_cal,
                    "n_active_days": n_active_days,
                    "empirical_uptime_pct": float(100.0 * n_active_days / n_cal),
                    "n_night_obs_days": int(day_night_obs.sum()),
                    "n_act_nights": int(day_has_act_night.sum()),
                    "n_true_act_eps": len(yr_act_ep_ids),
                    "n_adj_night_clusters": int(ncl_ids.max()),
                    "has_any_act": len(yr_act_ep_ids) > 0,
                    "ep_meta": ep_meta_sy,
                    "ncl_ids": ncl_ids,
                    "day_has_act_night": day_has_act_night,
                    "slot_val": slot_val,
                    "slot_tsol": slot_tsol,
                    "slot_act_ep": slot_act_ep,
                    "slot_ncl_id": slot_ncl_id,
                    "slot_loro_fa": slot_loro_fa,
                }
            )

    sy_summary = pd.DataFrame(
        [
            {
                "site": s["site"],
                "cluster": s["cluster"],
                "year": s["year"],
                "n_active_days": s["n_active_days"],
                "uptime_pct": s["empirical_uptime_pct"],
                "n_true_act_eps": s["n_true_act_eps"],
                "n_adj_night_clusters": s["n_adj_night_clusters"],
                "n_act_nights": s["n_act_nights"],
            }
            for s in all_sy
        ]
    )
    return all_sy, sy_summary, ep_lookup


def cr1_ratio_paired_diff(
    y_a: np.ndarray,
    b_a: np.ndarray,
    y_ref: np.ndarray,
    b_ref: np.ndarray,
    groups: np.ndarray,
) -> dict:
    """Cameron & Miller (2015) CR1 linearized cluster-robust inference for paired differences
    in budget-normalized detection rates: R_p = 100 * sum(y_p) / sum(b_p), delta = R_a - R_ref.
    Uses finite-sample t(G-1) critical values across clusters (Basin x Year or Basin).
    """
    uniq_g = np.unique(groups)
    G = len(uniq_g)
    r_a = 100.0 * float(np.sum(y_a)) / max(1e-9, float(np.sum(b_a)))
    r_ref = 100.0 * float(np.sum(y_ref)) / max(1e-9, float(np.sum(b_ref)))
    diff = r_a - r_ref
    if G < 2:
        return {"rate_a": r_a, "rate_ref": r_ref, "diff": diff, "se": np.nan, "ci95": [np.nan, np.nan], "p_val": np.nan, "n_clusters": G}

    # Aggregate totals per cluster
    b_a_bar = float(np.sum(b_a)) / G
    b_r_bar = float(np.sum(b_ref)) / G
    u_diff = np.zeros(G, dtype=float)
    u_a = np.zeros(G, dtype=float)
    for idx, g in enumerate(uniq_g):
        m = groups == g
        ya_g, ba_g = float(np.sum(y_a[m])), float(np.sum(b_a[m]))
        yr_g, br_g = float(np.sum(y_ref[m])), float(np.sum(b_ref[m]))
        ua = (100.0 / b_a_bar) * (ya_g - (r_a / 100.0) * ba_g)
        ur = (100.0 / b_r_bar) * (yr_g - (r_ref / 100.0) * br_g)
        u_a[idx] = ua
        u_diff[idx] = ua - ur

    # Finite-sample CR1 variance of cluster-mean influence score
    se_a = float(np.sqrt((G / (G - 1)) * np.sum(u_a**2) / (G * G)))
    se_d = float(np.sqrt((G / (G - 1)) * np.sum(u_diff**2) / (G * G)))
    t_crit = float(stats.t.ppf(0.975, G - 1))
    p_val = float(2.0 * (1.0 - stats.t.cdf(abs(diff) / max(1e-12, se_d), G - 1))) if se_d > 0 else 1.0
    return {
        "rate_a": r_a,
        "rate_a_ci95": [r_a - t_crit * se_a, r_a + t_crit * se_a],
        "rate_ref": r_ref,
        "diff": diff,
        "se": se_d,
        "ci95": [diff - t_crit * se_d, diff + t_crit * se_d],
        "p_val": p_val,
        "n_clusters": G,
    }


def load_static_geo_covariates(network: str) -> pd.DataFrame:
    """Load ONLY strictly time-invariant static geographic/physiographic covariates.
    ZERO water-quality or multi-year observed climate variables (REMOVED England mean_temp and US median_spcond!).
    """
    if network == "USGS":
        meta = pd.read_csv(PROC / "conus_iv_rivers_meta.csv", dtype={"site_no": str, "huc2": str}).rename(
            columns={"site_no": "site", "huc2": "cluster"}
        )
        cov = meta[["site", "cluster", "lat", "lon", "alt_va", "drain_area_va"]].drop_duplicates("site").set_index("site")
        cov["log_da"] = np.log1p(cov["drain_area_va"].clip(lower=0).fillna(cov["drain_area_va"].median()))
        cov["alt_f"] = cov["alt_va"].fillna(cov["alt_va"].median())
        return cov[["cluster", "lat", "lon", "alt_f", "log_da"]]
    meta = pd.read_csv(PROC / "uk_ea_clean_rivers_results.csv", dtype={"notation": str}).rename(columns={"notation": "site"})
    cov = meta[["site", "lat", "lon"]].drop_duplicates("site").set_index("site")
    cov["cluster"] = np.floor(cov["lat"]).astype(int).astype(str) + ":" + np.floor(cov["lon"]).astype(int).astype(str)
    # Include pure static geographic polynomial terms (lat, lon, lat^2, lon^2, lat*lon) — 100% time-invariant!
    cov["lat2"] = cov["lat"] ** 2
    cov["lon2"] = cov["lon"] ** 2
    cov["lat_lon"] = cov["lat"] * cov["lon"]
    return cov[["cluster", "lat", "lon", "lat2", "lon2", "lat_lon"]]


def build_annual_leakfree_rankings(
    all_sy: list[dict],
    eval_sy: list[dict],
    network: str,
    country_clocks: dict,
    rng: np.random.Generator,
    n_finite_draws: int = 50,
    finite_warm_visits: int = 12,
) -> tuple[dict, list[dict]]:
    """For EVERY evaluation year t independently, build STRICTLY LEAK-FREE site rankings
    using ONLY data strictly <= Year t-1 (Decision Date = April 1 of Year t).
    Returns:
      annual_rankings[yr][strategy_name] -> dict or list of ranked site lists (list for finite-visit MC draws!)
      data_freeze_table -> explicit audit rows documenting every decision date & training freeze window
    """
    cov_df = load_static_geo_covariates(network)
    feat_cols = [c for c in cov_df.columns if c != "cluster"]
    by_yr_all: dict[int, list[dict]] = {}
    for s in all_sy:
        by_yr_all.setdefault(s["year"], []).append(s)

    eval_years = sorted({s["year"] for s in eval_sy})
    annual_rankings: dict[int, dict] = {}
    freeze_rows: list[dict] = []

    for yr in eval_years:
        eval_sites_yr = sorted({s["site"] for s in eval_sy if s["year"] == yr})
        prior_sy = [s for s in all_sy if s["year"] <= yr - 1]
        prior_years_avail = sorted({s["year"] for s in prior_sy})
        clk_yr = country_clocks[network]["by_eval_year"][str(yr)]
        clk_w = clk_yr["bin_weights"]
        clk_cols = list(clk_w.keys())
        clk_probs = np.array([clk_w[c] for c in clk_cols], dtype=float)
        clk_probs /= clk_probs.sum()

        # 1. Dense prior-year daytime screening (strictly <= yr-1 afternoon observations)
        prior_af_vals: dict[str, list[np.ndarray]] = {}
        for s in prior_sy:
            v = s["slot_val"]["afternoon"]
            v = v[np.isfinite(v)]
            if len(v):
                prior_af_vals.setdefault(s["site"], []).append(v)
        dense_scores = {}
        for st in eval_sites_yr:
            if st in prior_af_vals:
                arr = np.concatenate(prior_af_vals[st])
                dense_scores[st] = float(-np.percentile(arr, 10) - 0.5 * np.mean(arr) + 5.0 * np.mean(arr < 6.0))
            else:
                dense_scores[st] = -999.0
        dense_ranked = sorted(eval_sites_yr, key=lambda st: (-dense_scores[st], st))

        # 2. Deployable FINITE-VISIT prior-year daytime screening (12 warm-season visits/yr on frozen country clock!)
        # Generate n_finite_draws independent finite-visit prior histories to propagate finite-visit ranking noise!
        prior_by_site: dict[str, list[dict]] = {}
        for s in prior_sy:
            prior_by_site.setdefault(s["site"], []).append(s)
        finite_ranked_draws: list[list[str]] = []
        for _ in range(n_finite_draws):
            f_scores = {}
            for st in eval_sites_yr:
                p_list = prior_by_site.get(st, [])
                sampled_vals = []
                # Use strictly the most recent prior warm season (Year-1 finite-visit screening = 12 warm visits = 24/yr!)
                if p_list:
                    latest_p = max(p_list, key=lambda x: x["year"])
                    n_c = latest_p["n_cal_days"]
                    edges = np.linspace(0, n_c, finite_warm_visits + 1)
                    lo = np.floor(edges[:-1]).astype(int)
                    hi = np.maximum(lo + 1, np.floor(edges[1:]).astype(int))
                    days_pick = lo + np.floor(rng.random(finite_warm_visits) * np.maximum(1, hi - lo)).astype(int)
                    days_pick = np.clip(days_pick, 0, n_c - 1)
                    slots_pick = rng.choice(len(clk_cols), size=finite_warm_visits, p=clk_probs)
                    for d_i, s_i in zip(days_pick, slots_pick, strict=True):
                        val = latest_p["slot_val"][clk_cols[s_i]][d_i]
                        if np.isfinite(val):
                            sampled_vals.append(float(val))
                if len(sampled_vals) >= 2:
                    arr = np.array(sampled_vals, dtype=float)
                    f_scores[st] = float(-np.percentile(arr, 10) - 0.5 * np.mean(arr) + 5.0 * np.mean(arr < 6.0))
                else:
                    f_scores[st] = -999.0
            finite_ranked_draws.append(sorted(eval_sites_yr, key=lambda st: (-f_scores[st], st)))

        # 3. Strictly leak-free Leave-One-Region-Out static geographic model (trained ONLY on other regions AND years <= yr-1!)
        # Target y_train = site-level prior-year (<= yr-1) actionable episode rate per warm season
        prior_ep_rate = (
            pd.DataFrame([{"site": s["site"], "cluster": s["cluster"], "rate": s["n_true_act_eps"]} for s in prior_sy])
            .groupby(["site", "cluster"], as_index=False)["rate"]
            .mean()
        )
        geo_scores = {}
        for st in eval_sites_yr:
            if st not in cov_df.index:
                geo_scores[st] = 0.0
                continue
            cl_st = str(cov_df.loc[st, "cluster"])
            tr_df = prior_ep_rate[prior_ep_rate["cluster"] != cl_st]
            tr_sites = [s for s in tr_df["site"] if s in cov_df.index]
            if len(tr_sites) < 5:
                geo_scores[st] = 0.0
                continue
            y_tr = tr_df.set_index("site").loc[tr_sites, "rate"].to_numpy(dtype=float)
            X_tr_raw = cov_df.loc[tr_sites, feat_cols].to_numpy(dtype=float)
            X_te_raw = cov_df.loc[[st], feat_cols].to_numpy(dtype=float)
            mu = X_tr_raw.mean(axis=0)
            sd = X_tr_raw.std(axis=0)
            sd[sd < 1e-8] = 1.0
            X_tr = np.column_stack([np.ones(len(tr_sites)), (X_tr_raw - mu) / sd])
            X_te = np.column_stack([np.ones(1), (X_te_raw - mu) / sd])
            reg = np.eye(X_tr.shape[1]) * 10.0
            reg[0, 0] = 0.0
            beta = np.linalg.solve(X_tr.T @ X_tr + reg, X_tr.T @ y_tr)
            geo_scores[st] = float((X_te @ beta)[0])
        geo_ranked = sorted(eval_sites_yr, key=lambda st: (-geo_scores[st], st))

        # 4. Retrospective hindsight oracle (non-deployable upper bound for year `yr`)
        yr_ep_map = {s["site"]: s["n_true_act_eps"] for s in eval_sy if s["year"] == yr}
        oracle_ranked = sorted(eval_sites_yr, key=lambda st: (-yr_ep_map.get(st, 0), st))

        annual_rankings[yr] = {
            "eval_sites": eval_sites_yr,
            "prior_finite_visit_draws": finite_ranked_draws,
            "prior_full_daytime": dense_ranked,
            "loor_prior_static_geo": geo_ranked,
            "oracle_hindsight": oracle_ranked,
        }
        freeze_rows.append(
            {
                "network": network,
                "eval_year": yr,
                "decision_date": f"{yr}-04-01",
                "clock_freeze_cutoff": clk_yr["freeze_cutoff"],
                "clock_train_years": clk_yr["train_years"],
                "clock_n_visits": clk_yr["n_visits"],
                "risk_train_years": [min(prior_years_avail), max(prior_years_avail)] if prior_years_avail else [],
                "n_prior_train_site_years": len(prior_sy),
                "n_eval_sites": len(eval_sites_yr),
                "geo_static_features": feat_cols,
            }
        )

    return annual_rankings, freeze_rows


def weighted_quantiles(vals: np.ndarray, weights: np.ndarray) -> dict:
    ok = np.isfinite(vals) & np.isfinite(weights) & (weights > 0)
    if not ok.any():
        return {"n_weighted_events": 0.0, "median": None, "q25": None, "q75": None, "pct_pos": None}
    v = vals[ok]
    w = weights[ok]
    order = np.argsort(v)
    v = v[order]
    w = w[order]
    cs = np.cumsum(w)
    cs_norm = cs / cs[-1]
    return {
        "n_weighted_events": float(w.sum()),
        "q25": float(np.interp(0.25, cs_norm, v)),
        "median": float(np.interp(0.50, cs_norm, v)),
        "q75": float(np.interp(0.75, cs_norm, v)),
        "pct_pos": float(100.0 * np.sum(w[v > 1e-6]) / np.sum(w)),
    }


def evaluate_real_calendar_scenarios(
    all_sy: list[dict],
    network: str,
    country_clocks: dict,
    rng: np.random.Generator,
) -> dict:
    """Evaluate all grab-only, random-sonde, and risk-targeted hybrid protocols on the FULL 184-day
    real warm-season calendar (including outage days!), computing:
      - True contiguous cross-midnight episodes detected per 100 budget units
      - Adjacent-night management clusters detected per 100 budget units
      - Impaired site-years flagged >=1x
      - Strategy-specific episodic (2-24 h) lead times independently for EVERY strategy at 30/60/120 min
        confirmation delays (NEVER copying full-sample telemetry lead time!)
      - Basin x Year AND Watershed/Basin-clustered paired-difference 95% CIs (Cameron & Miller 2015)
    """
    # Identify each site's first active warm season; evaluate strictly post-Year-1 active seasons (>=60 active days)
    first_yr_by_site: dict[str, int] = {}
    for s in all_sy:
        st = s["site"]
        if st not in first_yr_by_site or s["year"] < first_yr_by_site[st]:
            first_yr_by_site[st] = s["year"]

    # For EA, require year >= 2016 so multiple prior-year basins exist strictly <= yr-1 for LOO-geo
    min_eval_yr = 2022 if network == "USGS" else 2016
    eval_sy = [
        s for s in all_sy
        if s["year"] > first_yr_by_site[s["site"]] and s["year"] >= min_eval_yr and s["n_active_days"] >= 60
    ]
    eval_sy.sort(key=lambda s: (s["year"], s["site"]))

    n_sy = len(eval_sy)
    eval_sites = sorted({s["site"] for s in eval_sy})
    eval_years = sorted({s["year"] for s in eval_sy})
    clusters_sy = np.array([s["cluster"] for s in eval_sy], dtype=str)
    basin_year_sy = np.array([f"{s['cluster']}_{s['year']}" for s in eval_sy], dtype=str)
    mean_uptime_pct = float(np.mean([s["empirical_uptime_pct"] for s in eval_sy]))
    n_impaired_sy = sum(1 for s in eval_sy if s["has_any_act"])
    total_true_eps = sum(s["n_true_act_eps"] for s in eval_sy)
    total_ncl = sum(s["n_adj_night_clusters"] for s in eval_sy)
    total_act_nights = sum(s["n_act_nights"] for s in eval_sy)

    # Build strictly leak-free annual rankings + data-freeze audit table
    annual_rankings, freeze_table = build_annual_leakfree_rankings(
        all_sy, eval_sy, network, country_clocks, rng, n_finite_draws=50, finite_warm_visits=12
    )

    # Targeting capture audit (strictly out-of-sample across eval years)
    targeting_audit: dict = {}
    for rname in ("random_sonde", "prior_finite_visit", "prior_full_daytime", "loor_prior_static_geo", "oracle_hindsight"):
        for frac in (0.10, 0.20):
            cap_eps_draws = []
            cap_ncl_draws = []
            cap_imp_draws = []
            n_reps_t = 50 if rname in ("random_sonde", "prior_finite_visit") else 1
            for rep in range(n_reps_t):
                ce, cn, ci = 0, 0, 0
                for yr in eval_years:
                    sites_y = annual_rankings[yr]["eval_sites"]
                    n_top = max(1, round(frac * len(sites_y)))
                    if rname == "random_sonde":
                        top_set = set(rng.choice(sites_y, size=n_top, replace=False).tolist())
                    elif rname == "prior_finite_visit":
                        top_set = set(annual_rankings[yr]["prior_finite_visit_draws"][rep][:n_top])
                    else:
                        top_set = set(annual_rankings[yr][rname][:n_top])
                    for s in eval_sy:
                        if s["year"] == yr and s["site"] in top_set:
                            ce += s["n_true_act_eps"]
                            cn += s["n_adj_night_clusters"]
                            ci += 1 if s["has_any_act"] else 0
                cap_eps_draws.append(100.0 * ce / max(1, total_true_eps))
                cap_ncl_draws.append(100.0 * cn / max(1, total_ncl))
                cap_imp_draws.append(100.0 * ci / max(1, n_impaired_sy))
            targeting_audit[f"{rname}_top{int(frac*100)}pct"] = {
                "share_true_episodes_pct": float(np.mean(cap_eps_draws)),
                "share_adj_night_clusters_pct": float(np.mean(cap_ncl_draws)),
                "share_impaired_sy_pct": float(np.mean(cap_imp_draws)),
            }

    # Pre-draw stratified real-calendar visit schedules for speed and exact paired comparisons across protocols!
    def simulate_protocol(
        v_ann_budget: float,
        mode: str,
        unit_cost_grab: float,
        k_sonde: float = 0.0,
        sonde_strategy: str | None = None,
        sonde_frac: float = 0.0,
        custom_clock_weights: dict[str, float] | None = None,
        include_revisit_cost: bool = False,
    ) -> dict:
        """Simulate a single protocol across all active evaluation site-years on the full 184-day
        real calendar, computing per-(site,year) expected outcomes for Basin x Year & Basin CR1 CIs
        AND exact strategy-specific episodic (2-24 h) lead times at 30 / 60 / 120 min confirmation!
        """
        sy_exp_eps = np.zeros(n_sy, dtype=float)
        sy_exp_ncl = np.zeros(n_sy, dtype=float)
        sy_exp_nights = np.zeros(n_sy, dtype=float)
        sy_exp_budget = np.zeros(n_sy, dtype=float)
        sy_exp_imp_flag = np.zeros(n_sy, dtype=float)
        sy_exp_visits = np.zeros(n_sy, dtype=float)
        sy_exp_outage_visits = np.zeros(n_sy, dtype=float)
        sy_exp_fa = np.zeros(n_sy, dtype=float)
        sy_exp_sonde_eps = np.zeros(n_sy, dtype=float)
        sy_exp_grab_eps = np.zeros(n_sy, dtype=float)

        # Accumulate strategy-specific episodic <24h lead times (per confirmation delay 30/60/120 min!)
        lead_nadir_by_d: dict[int, list[float]] = {d: [] for d in CONFIRM_DELAYS_MIN}
        lead_end_by_d: dict[int, list[float]] = {d: [] for d in CONFIRM_DELAYS_MIN}
        lead_w_by_d: dict[int, list[float]] = {d: [] for d in CONFIRM_DELAYS_MIN}

        # Pre-compute sonde assignment probability / indicator per MC replicate & site-year
        # For deterministic rankings (prior_full_daytime, loor_prior_static_geo, oracle_hindsight): fixed per year.
        # For finite-visit screening & random_sonde: varies across MC draws (propagating full ranking uncertainty)!
        n_draws_r = 50
        sonde_sets_by_yr_rep: dict[int, list[set[str]]] = {}
        eff_v_non_by_yr: dict[int, float] = {}
        actual_sonde_fracs = []
        for yr in eval_years:
            sites_y = annual_rankings[yr]["eval_sites"]
            n_st = len(sites_y)
            if sonde_strategy is None or sonde_frac <= 0.0:
                sonde_sets_by_yr_rep[yr] = [set()]
                eff_v_non_by_yr[yr] = v_ann_budget / unit_cost_grab
                continue
            n_top = max(1, round(sonde_frac * n_st))
            af = n_top / n_st
            actual_sonde_fracs.append(af)
            rem = v_ann_budget - af * k_sonde
            if rem < -1e-6:
                return {"feasible": False, "required_min_budget_dayeq": float(af * k_sonde)}
            eff_v_non_by_yr[yr] = max(0.0, rem / max(1e-9, (1.0 - af) * unit_cost_grab))
            if sonde_strategy == "random_sonde":
                sonde_sets_by_yr_rep[yr] = [set(rng.choice(sites_y, size=n_top, replace=False).tolist()) for _ in range(n_draws_r)]
            elif sonde_strategy == "prior_finite_visit":
                sonde_sets_by_yr_rep[yr] = [set(annual_rankings[yr]["prior_finite_visit_draws"][r][:n_top]) for r in range(n_draws_r)]
            else:
                sonde_sets_by_yr_rep[yr] = [set(annual_rankings[yr][sonde_strategy][:n_top])]

        for sy_idx, sy in enumerate(eval_sy):
            yr = sy["year"]
            st = sy["site"]
            rep_sets = sonde_sets_by_yr_rep[yr]
            n_r = len(rep_sets)
            p_sonde = sum(1 for rs in rep_sets if st in rs) / n_r
            p_grab = 1.0 - p_sonde

            # 1) Sonde-tier contribution (with realistic empirical uptime & confirmation delay!)
            if p_sonde > 0.0:
                ep_m = sy["ep_meta"]
                # Count confirmed true episodes at central confirmation delay (60 min) AND record 30/60/120 lead times!
                n_conf_central = sum(1 for em in ep_m.values() if em[f"confirm_{CENTRAL_CONFIRM_MIN}m_ok"])
                sy_exp_eps[sy_idx] += p_sonde * n_conf_central
                sy_exp_sonde_eps[sy_idx] += p_sonde * n_conf_central
                # Adjacent-night clusters with >=1 confirmed episode
                sy_exp_ncl[sy_idx] += p_sonde * (sy["n_adj_night_clusters"] if n_conf_central > 0 else 0)
                sy_exp_nights[sy_idx] += p_sonde * (sy["n_act_nights"] if n_conf_central > 0 else 0)
                sy_exp_imp_flag[sy_idx] += p_sonde * (1.0 if n_conf_central > 0 else 0.0)
                sy_exp_budget[sy_idx] += p_sonde * k_sonde

                for em in ep_m.values():
                    if em["is_episodic_lt24h"]:
                        for dm in CONFIRM_DELAYS_MIN:
                            if em[f"confirm_{dm}m_ok"]:
                                lead_nadir_by_d[dm].append(em[f"lead_nadir_{dm}m_hr"])
                                lead_end_by_d[dm].append(em[f"lead_end_{dm}m_hr"])
                                lead_w_by_d[dm].append(p_sonde)

            # 2) Grab-tier contribution (on FULL 184-day real warm-season calendar including outage days!)
            if p_grab > 0.0:
                v_ann_g = eff_v_non_by_yr[yr]
                v_warm_g = 0.5 * v_ann_g  # half of annual visits occur in May-Oct warm season
                v_floor = int(np.floor(v_warm_g))
                v_rem = float(v_warm_g - v_floor)

                k_draws = v_floor + (rng.random(N_MC) < v_rem).astype(int)
                k_max = min(sy["n_cal_days"], int(k_draws.max()))

                # Always allocate full annual grab budget (both warm & cool seasons, including outage days!)
                sy_exp_budget[sy_idx] += p_grab * v_ann_g * unit_cost_grab
                if k_max == 0:
                    continue

                n_cal = sy["n_cal_days"]
                bin_edges = np.linspace(0, n_cal, k_max + 1)
                lo_e = np.floor(bin_edges[:-1]).astype(int)
                hi_e = np.maximum(lo_e + 1, np.floor(bin_edges[1:]).astype(int))
                widths = np.maximum(1, hi_e - lo_e)
                day_mat = lo_e[None, :] + np.floor(rng.random((N_MC, k_max)) * widths[None, :]).astype(int)
                day_mat = np.clip(day_mat, 0, n_cal - 1)
                active_mask = np.arange(k_max)[None, :] < k_draws[:, None]

                # Select slot for each visit (using strictly frozen country clock when empirical_country_clock!)
                if mode == "afternoon_1430":
                    slots_used = [("afternoon", np.ones((N_MC, k_max), dtype=bool))]
                elif mode == "predawn_sr_m30":
                    slots_used = [("predawn", np.ones((N_MC, k_max), dtype=bool))]
                elif mode == "first_light_sr_p30":
                    slots_used = [("sr_p30", np.ones((N_MC, k_max), dtype=bool))]
                elif mode == "rotating_daytime_safe":
                    cyc = np.arange(k_max)[None, :] % 3
                    slots_used = [("morning07", cyc == 0), ("overpass", cyc == 1), ("afternoon", cyc == 2)]
                elif mode == "rotating_dawn_included":
                    cyc = np.arange(k_max)[None, :] % 3
                    slots_used = [("predawn", cyc == 0), ("overpass", cyc == 1), ("afternoon", cyc == 2)]
                elif mode == "alternating_50_50":
                    cyc = np.arange(k_max)[None, :] % 2
                    slots_used = [("predawn", cyc == 0), ("afternoon", cyc == 1)]
                elif mode in ("empirical_country_clock", "custom_clock"):
                    w_dict = custom_clock_weights if custom_clock_weights is not None else country_clocks[network]["by_eval_year"][str(yr)]["bin_weights"]
                    cols_c = list(w_dict.keys())
                    probs_c = np.array([w_dict[c] for c in cols_c], dtype=float)
                    probs_c /= probs_c.sum()
                    pick = rng.choice(len(cols_c), size=(N_MC, k_max), p=probs_c)
                    slots_used = [(c, pick == ci) for ci, c in enumerate(cols_c)]
                else:
                    raise ValueError(f"Unknown mode: {mode}")

                ep_hit_mat = np.zeros((N_MC, k_max), dtype=int)
                ncl_hit_mat = np.zeros((N_MC, k_max), dtype=int)
                fa_mat = np.zeros((N_MC, k_max), dtype=bool)
                obs_mat = np.zeros((N_MC, k_max), dtype=bool)
                tsol_hit_mat = np.full((N_MC, k_max), np.nan, dtype=float)

                for cname, smask in slots_used:
                    m_use = smask & active_mask
                    if not m_use.any():
                        continue
                    d_sel = day_mat[m_use]
                    ep_hit_mat[m_use] = sy["slot_act_ep"][cname][d_sel]
                    ncl_hit_mat[m_use] = sy["slot_ncl_id"][cname][d_sel]
                    fa_mat[m_use] = sy["slot_loro_fa"][cname][d_sel]
                    obs_mat[m_use] = np.isfinite(sy["slot_val"][cname][d_sel])
                    tsol_hit_mat[m_use] = sy["slot_tsol"][cname][d_sel]

                # Count distinct TRUE CONTIGUOUS episodes detected per MC replicate (zero double-counting!)
                det_any = ep_hit_mat > 0
                n_det_nights = det_any.sum(axis=1)
                if det_any.any():
                    s_ep = np.sort(ep_hit_mat, axis=1)
                    n_uniq_ep = (s_ep[:, 0] > 0).astype(int)
                    if k_max > 1:
                        n_uniq_ep = n_uniq_ep + np.sum((s_ep[:, 1:] > 0) & (s_ep[:, 1:] != s_ep[:, :-1]), axis=1)
                    s_ncl = np.sort(ncl_hit_mat, axis=1)
                    n_uniq_ncl = (s_ncl[:, 0] > 0).astype(int)
                    if k_max > 1:
                        n_uniq_ncl = n_uniq_ncl + np.sum((s_ncl[:, 1:] > 0) & (s_ncl[:, 1:] != s_ncl[:, :-1]), axis=1)
                else:
                    n_uniq_ep = np.zeros(N_MC, dtype=int)
                    n_uniq_ncl = np.zeros(N_MC, dtype=int)

                sy_exp_eps[sy_idx] += p_grab * float(n_uniq_ep.mean())
                sy_exp_grab_eps[sy_idx] += p_grab * float(n_uniq_ep.mean())
                sy_exp_ncl[sy_idx] += p_grab * float(n_uniq_ncl.mean())
                sy_exp_nights[sy_idx] += p_grab * float(n_det_nights.mean())
                sy_exp_visits[sy_idx] += p_grab * float(k_draws.mean())
                sy_exp_outage_visits[sy_idx] += p_grab * float((active_mask & (~obs_mat)).sum() / N_MC)
                sy_exp_fa[sy_idx] += p_grab * float(fa_mat.sum() / N_MC)
                if include_revisit_cost:
                    # Each positive grab detection or FA triggers +1.0 daytime revisit cost
                    sy_exp_budget[sy_idx] += p_grab * float((det_any.sum() + fa_mat.sum()) / N_MC)
                if sy["has_any_act"]:
                    sy_exp_imp_flag[sy_idx] += p_grab * float((n_det_nights > 0).mean())

                # Accumulate strategy-specific grab-tier episodic (<24h) lead times!
                if det_any.any():
                    hit_eids = ep_hit_mat[det_any]
                    hit_ts = tsol_hit_mat[det_any]
                    w_each = p_grab / float(N_MC)
                    ep_m = sy["ep_meta"]
                    for eid_val, ts_val in zip(hit_eids, hit_ts, strict=True):
                        em = ep_m.get(int(eid_val))
                        if em is not None and em["is_episodic_lt24h"] and np.isfinite(ts_val):
                            ln_h = (em["nadir_solar_min"] - float(ts_val)) / 60.0
                            le_h = (em["end_solar_min"] - float(ts_val)) / 60.0
                            for dm in CONFIRM_DELAYS_MIN:
                                lead_nadir_by_d[dm].append(ln_h)
                                lead_end_by_d[dm].append(le_h)
                                lead_w_by_d[dm].append(w_each)

        tot_eps = float(sy_exp_eps.sum())
        tot_ncl = float(sy_exp_ncl.sum())
        tot_nights = float(sy_exp_nights.sum())
        tot_bud = float(sy_exp_budget.sum())
        tot_vis = float(sy_exp_visits.sum())
        tot_out = float(sy_exp_outage_visits.sum())
        tot_fa = float(sy_exp_fa.sum())
        imp_pct = float(100.0 * sy_exp_imp_flag.sum() / max(1, n_impaired_sy))
        sonde_share_det = float(100.0 * sy_exp_sonde_eps.sum() / max(1e-9, tot_eps))

        lead_by_confirm = {}
        for dm in CONFIRM_DELAYS_MIN:
            ln_s = weighted_quantiles(np.array(lead_nadir_by_d[dm], dtype=float), np.array(lead_w_by_d[dm], dtype=float))
            le_s = weighted_quantiles(np.array(lead_end_by_d[dm], dtype=float), np.array(lead_w_by_d[dm], dtype=float))
            lead_by_confirm[str(dm)] = {
                "confirm_delay_min": dm,
                "median_lead_nadir_hr": ln_s["median"],
                "iqr_lead_nadir_hr": [ln_s["q25"], ln_s["q75"]],
                "pct_before_nadir": ln_s["pct_pos"],
                "median_lead_end_hr": le_s["median"],
                "iqr_lead_end_hr": [le_s["q25"], le_s["q75"]],
                "weighted_episodic_detections": ln_s["n_weighted_events"],
            }

        return {
            "feasible": True,
            "total_budget_dayeq": tot_bud,
            "mean_true_episodes_detected": tot_eps,
            "true_episodes_per_100_dayeq": float(100.0 * tot_eps / max(1e-9, tot_bud)),
            "cost_usd_per_true_episode": float(DAYTIME_VISIT_USD_BENCHMARK * tot_bud / tot_eps) if tot_eps > 0 else None,
            "mean_adj_night_clusters_detected": tot_ncl,
            "adj_night_clusters_per_100_dayeq": float(100.0 * tot_ncl / max(1e-9, tot_bud)),
            "cost_usd_per_adj_night_cluster": float(DAYTIME_VISIT_USD_BENCHMARK * tot_bud / tot_ncl) if tot_ncl > 0 else None,
            "mean_actionable_nights_detected": tot_nights,
            "actionable_nights_per_100_dayeq": float(100.0 * tot_nights / max(1e-9, tot_bud)),
            "impaired_sy_flagged_pct": imp_pct,
            "sonde_share_of_detected_episodes_pct": sonde_share_det,
            "mean_grab_visits_total": tot_vis,
            "outage_visit_fraction_pct": float(100.0 * tot_out / max(1e-9, tot_vis)) if tot_vis > 0 else 0.0,
            "loro_ref_neg_alarm_per_100_visits": float(100.0 * tot_fa / max(1e-9, tot_vis)) if tot_vis > 0 else 0.0,
            "non_sonde_annual_visits_per_site": float(np.mean(list(eff_v_non_by_yr.values()))),
            "strategy_specific_episodic_lead_by_confirm": lead_by_confirm,
            # Store per-site-year arrays temporarily for paired Basin x Year & Basin CR1 CIs (popped before JSON!)
            "_sy_eps": sy_exp_eps,
            "_sy_ncl": sy_exp_ncl,
            "_sy_bud": sy_exp_budget,
        }

    # Run equal-budget scenarios across budgets 12, 24, 52 day-eq/site-yr
    equal_budget_results: dict = {}
    for v_ann in ANNUAL_VISIT_BUDGETS:
        v_key = f"budget_{v_ann}_dayeq"
        eb_block: dict = {
            "annual_budget_dayeq_per_site": v_ann,
            "annual_budget_usd_per_site": v_ann * DAYTIME_VISIT_USD_BENCHMARK,
            "total_panel_budget_dayeq": float(v_ann * n_sy),
            "grab_by_night_multiplier": {},
            "hybrid_sonde_by_cost": {},
            "uk_daytime_window_sensitivity": {},
            "paired_diff_ci_vs_country_clock_b24": {},
        }

        # Reference country clock at m_night=1.75x (needed for paired-difference CIs!)
        ref_runs: dict[str, dict] = {}
        for m_night in NIGHT_COST_MULTIPLIERS:
            m_key = f"m_{m_night:.2f}".replace(".", "p")
            m_early = 1.0 + 0.20 * (m_night - 1.0)
            w_pd_avg = float(np.mean([country_clocks[network]["by_eval_year"][str(y)]["bin_weights"].get("predawn", 0.0) for y in eval_years]))
            m_rec = {}
            for mode, ucost in [
                ("afternoon_1430", 1.0),
                ("empirical_country_clock", w_pd_avg * m_night + (1.0 - w_pd_avg)),
                ("rotating_daytime_safe", 1.0),
                ("rotating_dawn_included", (1.0 / 3.0) * m_night + (2.0 / 3.0)),
                ("alternating_50_50", 0.5 * m_night + 0.5),
                ("first_light_sr_p30", m_early),
                ("predawn_sr_m30", m_night),
            ]:
                sim = simulate_protocol(v_ann, mode, ucost)
                if m_key == "m_1p75":
                    ref_runs[f"grab_{mode}"] = sim
                m_rec[mode] = sim
            # Also revisit-cost sensitivity on empirical clock & first light at central m=1.75
            if m_key == "m_1p75":
                m_rec["first_light_sr_p30_with_revisit_cost"] = simulate_protocol(v_ann, "first_light_sr_p30", m_early, include_revisit_cost=True)
            eb_block["grab_by_night_multiplier"][m_key] = m_rec

        # England-specific daytime window sensitivity grid (explicit 09:00-16:00 sensitivity alongside official EA WQA clock!)
        if network == "EA" and v_ann == 24:
            for gname, gw in UK_DAYTIME_WINDOW_GRIDS.items():
                eb_block["uk_daytime_window_sensitivity"][gname] = simulate_protocol(
                    v_ann, "custom_clock", 1.0, custom_clock_weights=gw
                )

        # Hybrid sonde protocols (including RANDOM SONDE PLACEMENT, FINITE-VISIT SCREENING, DENSE PRIOR, LEAK-FREE STATIC GEO, ORACLE!)
        for k_sonde in SONDE_ANNUAL_VISIT_EQS:
            k_key = f"k_{k_sonde}"
            k_rec = {}
            specs_h = [
                ("random_sonde", 0.20, "empirical_country_clock", 1.0, "random_sonde_top20pct"),
                ("random_sonde", 0.20, "first_light_sr_p30", 1.15, "random_sonde_top20pct_plus_firstlight"),
                ("prior_finite_visit", 0.10, "empirical_country_clock", 1.0, "prior_finite_visit_top10pct"),
                ("prior_finite_visit", 0.20, "empirical_country_clock", 1.0, "prior_finite_visit_top20pct"),
                ("prior_finite_visit", 0.20, "first_light_sr_p30", 1.15, "prior_finite_visit_top20pct_plus_firstlight"),
                ("prior_full_daytime", 0.10, "empirical_country_clock", 1.0, "prior_full_daytime_top10pct"),
                ("prior_full_daytime", 0.20, "empirical_country_clock", 1.0, "prior_full_daytime_top20pct"),
                ("prior_full_daytime", 0.20, "first_light_sr_p30", 1.15, "prior_full_daytime_top20pct_plus_firstlight"),
                ("loor_prior_static_geo", 0.20, "empirical_country_clock", 1.0, "loor_prior_static_geo_top20pct"),
                ("loor_prior_static_geo", 0.20, "first_light_sr_p30", 1.15, "loor_prior_static_geo_top20pct_plus_firstlight"),
                ("oracle_hindsight", 0.20, "empirical_country_clock", 1.0, "oracle_hindsight_top20pct"),
            ]
            for s_strat, frac, bg_mode, bg_uc, tag in specs_h:
                sim = simulate_protocol(v_ann, bg_mode, bg_uc, k_sonde=k_sonde, sonde_strategy=s_strat, sonde_frac=frac)
                if k_sonde == 40 and sim.get("feasible"):
                    ref_runs[f"sonde_{tag}"] = sim
                k_rec[tag] = sim
            eb_block["hybrid_sonde_by_cost"][k_key] = k_rec

        # Compute Basin x Year AND Watershed/Basin CR1 paired-difference 95% CIs at central costs (m=1.75x, K=40)
        base_clk = ref_runs["grab_empirical_country_clock"]
        rand_sonde = ref_runs.get("sonde_random_sonde_top20pct")
        fl_grab = ref_runs["grab_first_light_sr_p30"]
        paired_ci_out: dict = {}
        for pname, prun in ref_runs.items():
            if not prun.get("feasible"):
                continue
            entry = {
                "vs_country_clock_basin_year_cr1": cr1_ratio_paired_diff(
                    prun["_sy_eps"], prun["_sy_bud"], base_clk["_sy_eps"], base_clk["_sy_bud"], basin_year_sy
                ),
                "vs_country_clock_basin_cr1": cr1_ratio_paired_diff(
                    prun["_sy_eps"], prun["_sy_bud"], base_clk["_sy_eps"], base_clk["_sy_bud"], clusters_sy
                ),
                "vs_country_clock_adj_ncl_basin_year_cr1": cr1_ratio_paired_diff(
                    prun["_sy_ncl"], prun["_sy_bud"], base_clk["_sy_ncl"], base_clk["_sy_bud"], basin_year_sy
                ),
                "vs_first_light_basin_year_cr1": cr1_ratio_paired_diff(
                    prun["_sy_eps"], prun["_sy_bud"], fl_grab["_sy_eps"], fl_grab["_sy_bud"], basin_year_sy
                ),
            }
            if rand_sonde is not None:
                entry["vs_random_sonde_basin_year_cr1"] = cr1_ratio_paired_diff(
                    prun["_sy_eps"], prun["_sy_bud"], rand_sonde["_sy_eps"], rand_sonde["_sy_bud"], basin_year_sy
                )
                entry["vs_random_sonde_basin_cr1"] = cr1_ratio_paired_diff(
                    prun["_sy_eps"], prun["_sy_bud"], rand_sonde["_sy_eps"], rand_sonde["_sy_bud"], clusters_sy
                )
            paired_ci_out[pname] = entry
        eb_block["paired_diff_ci_vs_country_clock_b24"] = paired_ci_out

        # Strip temporary numpy arrays before JSON serialization
        for m_rec in eb_block["grab_by_night_multiplier"].values():
            for s_obj in m_rec.values():
                for k_tmp in ("_sy_eps", "_sy_ncl", "_sy_bud"):
                    s_obj.pop(k_tmp, None)
        for k_rec in eb_block["hybrid_sonde_by_cost"].values():
            for s_obj in k_rec.values():
                for k_tmp in ("_sy_eps", "_sy_ncl", "_sy_bud"):
                    s_obj.pop(k_tmp, None)
        for s_obj in eb_block["uk_daytime_window_sensitivity"].values():
            for k_tmp in ("_sy_eps", "_sy_ncl", "_sy_bud"):
                s_obj.pop(k_tmp, None)

        equal_budget_results[v_key] = eb_block

    # Analytical grab breakeven multipliers on real calendar at m_night=1.0 (equal-visit detection yield ratio)
    g_m1 = equal_budget_results["budget_24_dayeq"]["grab_by_night_multiplier"]["m_1p00"]
    r_af = g_m1["afternoon_1430"]["true_episodes_per_100_dayeq"]
    r_clk = g_m1["empirical_country_clock"]["true_episodes_per_100_dayeq"]
    r_fl = g_m1["first_light_sr_p30"]["true_episodes_per_100_dayeq"]
    r_pd = g_m1["predawn_sr_m30"]["true_episodes_per_100_dayeq"]
    p_n_clk = float(np.mean([country_clocks[network]["by_eval_year"][str(y)]["bin_weights"].get("predawn", 0.0) for y in eval_years]))

    def bm(r_hi: float, r_lo: float, p_n: float) -> float | None:
        denom = r_lo - r_hi * p_n
        return float(r_hi * (1.0 - p_n) / denom) if denom > 1e-9 else None

    frontiers = {
        "predawn_breakeven_m_vs_afternoon": bm(r_pd, r_af, 0.0),
        "predawn_breakeven_m_vs_country_clock": bm(r_pd, r_clk, p_n_clk),
        "first_light_breakeven_m_vs_country_clock": bm(r_fl, r_clk, p_n_clk),
        "first_light_breakeven_m_vs_afternoon": bm(r_fl, r_af, 0.0),
    }

    return {
        "scenario_framing_note": (
            "Scenario-based resource-allocation model evaluated on the full 184-day real warm-season calendar "
            "(including sensor-outage days, travel/labor cost decomposition, and conservative telemetry confirmation delays). "
            "Unit costs represent standardized scenario assumptions ($200/daytime-visit benchmark); agency-specific labor "
            "contracts, mobilization rules, and prospective field deployment require future utility validation."
        ),
        "n_eval_sites": len(eval_sites),
        "n_eval_site_years": n_sy,
        "eval_years": eval_years,
        "n_basins": len(np.unique(clusters_sy)),
        "n_basin_years": len(np.unique(basin_year_sy)),
        "mean_empirical_sonde_uptime_pct": mean_uptime_pct,
        "n_impaired_site_years": int(n_impaired_sy),
        "total_true_actionable_episodes_in_eval": int(total_true_eps),
        "total_adj_night_clusters_in_eval": int(total_ncl),
        "total_actionable_nights_in_eval": int(total_act_nights),
        "data_freeze_table": freeze_table,
        "sonde_targeting_capture": targeting_audit,
        "decision_breakeven_frontiers": frontiers,
        "equal_dollar_budget": equal_budget_results,
    }


def main() -> None:
    country_clocks = build_frozen_country_clocks()
    rng = np.random.default_rng(RNG_SEED)

    receipt: dict = {
        "version": "v5",
        "central_confirm_delay_min": CENTRAL_CONFIRM_MIN,
        "confirm_delays_evaluated_min": list(CONFIRM_DELAYS_MIN),
        "cost_model_assumptions": {
            "framing": "Scenario-based resource-allocation model (not prospective field deployment)",
            "daytime_visit_usd_benchmark": DAYTIME_VISIT_USD_BENCHMARK,
            "travel_share_of_daytime_visit": 0.40,
            "labor_share_of_daytime_visit": 0.60,
            "night_cost_multipliers": list(NIGHT_COST_MULTIPLIERS),
            "sonde_annual_visit_equivalents": list(SONDE_ANNUAL_VISIT_EQS),
            "annual_visit_budgets": list(ANNUAL_VISIT_BUDGETS),
            "n_monte_carlo_calendars": N_MC,
            "full_warm_season_calendar_days": 184,
            "finite_visit_screening_warm_visits_per_yr": 12,
        },
        "country_specific_frozen_clocks": country_clocks,
        "uk_daytime_window_grids": UK_DAYTIME_WINDOW_GRIDS,
        "networks": {},
    }

    for net in ("USGS", "EA"):
        print(f"Building full 184-day real warm-season calendars for {net}...", flush=True)
        all_sy, sy_df, _ = build_real_calendar_site_years(net, thr=5.0)
        print(f"  Built {len(all_sy)} active warm-season site-years ({sy_df['uptime_pct'].mean():.1f}% mean archive uptime)", flush=True)

        print(f"Running leak-free real-calendar scenario simulations for {net}...", flush=True)
        scen = evaluate_real_calendar_scenarios(all_sy, net, country_clocks, rng)
        receipt["networks"][net] = scen

        b24 = scen["equal_dollar_budget"]["budget_24_dayeq"]
        g175 = b24["grab_by_night_multiplier"]["m_1p75"]
        h40 = b24["hybrid_sonde_by_cost"]["k_40"]
        pci = b24["paired_diff_ci_vs_country_clock_b24"]
        print(
            f"\n=== {net} v5 LEAK-FREE REAL-CALENDAR SUMMARY ({scen['n_eval_site_years']} SY, {scen['n_basin_years']} basin-yrs, "
            f"{scen['total_true_actionable_episodes_in_eval']:,} true contiguous eps, {scen['total_adj_night_clusters_in_eval']:,} adj-night clusters, "
            f"uptime={scen['mean_empirical_sonde_uptime_pct']:.1f}%) ===",
            flush=True,
        )
        print("  Grab breakeven frontiers:", scen["decision_breakeven_frontiers"])
        for mode in ("afternoon_1430", "empirical_country_clock", "rotating_daytime_safe", "first_light_sr_p30", "predawn_sr_m30"):
            s = g175[mode]
            ld = s["strategy_specific_episodic_lead_by_confirm"]["60"]
            ci = pci[f"grab_{mode}"]["vs_country_clock_basin_year_cr1"]
            print(
                f"  Grab {mode:24s}: {s['true_episodes_per_100_dayeq']:5.2f} true-ep/100eq (Δ={ci['diff']:+5.2f} [{ci['ci95'][0]:+5.2f},{ci['ci95'][1]:+5.2f}]) | "
                f"adj-ncl={s['adj_night_clusters_per_100_dayeq']:5.2f} | impSY={s['impaired_sy_flagged_pct']:5.1f}% | "
                f"lead60={ld['median_lead_nadir_hr']:+5.2f}/{ld['median_lead_end_hr']:+5.2f}h | outVis={s['outage_visit_fraction_pct']:4.1f}%",
                flush=True,
            )
        for tag in (
            "random_sonde_top20pct",
            "random_sonde_top20pct_plus_firstlight",
            "prior_finite_visit_top20pct",
            "prior_finite_visit_top20pct_plus_firstlight",
            "prior_full_daytime_top20pct_plus_firstlight",
            "loor_prior_static_geo_top20pct",
            "loor_prior_static_geo_top20pct_plus_firstlight",
            "oracle_hindsight_top20pct",
        ):
            s = h40[tag]
            if not s.get("feasible"):
                continue
            ld60 = s["strategy_specific_episodic_lead_by_confirm"]["60"]
            ld120 = s["strategy_specific_episodic_lead_by_confirm"]["120"]
            ci_clk = pci[f"sonde_{tag}"]["vs_country_clock_basin_year_cr1"]
            ci_rnd = pci[f"sonde_{tag}"]["vs_random_sonde_basin_year_cr1"]
            print(
                f"  Sonde {tag:46s}: {s['true_episodes_per_100_dayeq']:5.2f} ep/100eq (vsClk {ci_clk['diff']:+5.2f} [{ci_clk['ci95'][0]:+5.2f},{ci_clk['ci95'][1]:+5.2f}]; "
                f"vsRnd {ci_rnd['diff']:+5.2f} [{ci_rnd['ci95'][0]:+5.2f},{ci_rnd['ci95'][1]:+5.2f}]) | impSY={s['impaired_sy_flagged_pct']:5.1f}% | "
                f"lead60={ld60['median_lead_nadir_hr']:+4.2f}h ({ld60['pct_before_nadir']:4.1f}% pre), lead120={ld120['median_lead_nadir_hr']:+4.2f}h ({ld120['pct_before_nadir']:4.1f}% pre) | sondeShare={s['sonde_share_of_detected_episodes_pct']:4.1f}%",
                flush=True,
            )

    out_p = RES / "12_operational_protocol_decision.json"
    out_p.write_text(json.dumps(receipt, indent=2, allow_nan=True) + "\n", encoding="utf-8")
    print(f"\n[DONE] Saved v5 leak-free real-calendar operational receipt -> {out_p}", flush=True)


if __name__ == "__main__":
    main()
