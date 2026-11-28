"""Step 02 (v6): Complete 4x2 Factorial Decomposition (Site Selection x Background Clock),
Strictly Ex-Ante April-1 Intent-to-Treat (ITT) Candidate Pool (retaining <60d and 0-day dark stations!),
and Unified Multi-Year Lifecycle Budget (H = 3 and H = 5 years, including Year-1 screening cost,
USGS TM1-D3 capital + biweekly/monthly servicing + calibration/drift losses).

Reads v5 raw/processed archives STRICTLY READ-ONLY; writes all outputs inside d4_v6_nature_water_20261128/.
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

V6_DIR = Path(r"D:\AI_Science\antigravity\d4_v6_nature_water_20261128")
V6_RES = V6_DIR / "results"
V6_TBL = V6_DIR / "tables"

EPOCH = pd.Timestamp("1970-01-01", tz="UTC")
N_MC = 500
N_RANK_DRAWS = 50
RNG_SEED = 20261128

DAYTIME_VISIT_USD = 200.0
CONFIRM_DELAYS_MIN = (30, 60, 120)
CENTRAL_CONFIRM_MIN = 60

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

# Explicit USGS TM1-D3 (Wagner et al. 2006) lifecycle cost decomposition in daytime-visit-equivalents ($200/eq)
LIFECYCLE_COST_MODEL = {
    "daytime_visit_usd": DAYTIME_VISIT_USD,
    "hardware_capital_usd": 12000.0,          # optical DO sonde + logger + cellular telemetry + housing
    "servicing_visits_per_yr": 18.0,          # biweekly-to-monthly calibration/fouling checks (USGS TM1-D3)
    "consumables_telemetry_qa_usd_yr": 2000.0, # optical cap + standards + telemetry + QA = 10 day-eq/yr
    "grab_travel_share": 0.40,
    "grab_labor_share": 0.60,
    "screening_warm_visits_yr1": 12.0,
    "horizons": {
        "H3": {
            "years": 3,
            "capital_dayeq_yr": 20.0,
            "servicing_dayeq_yr": 18.0,
            "consumables_qa_dayeq_yr": 10.0,
            "k_sonde_dayeq_yr": 48.0,
            "amortized_screening_dayeq_yr": 4.0,
        },
        "H5": {
            "years": 5,
            "capital_dayeq_yr": 12.0,
            "servicing_dayeq_yr": 18.0,
            "consumables_qa_dayeq_yr": 10.0,
            "k_sonde_dayeq_yr": 40.0,
            "amortized_screening_dayeq_yr": 2.4,
        },
    },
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


def assign_true_contiguous_episode_ids(
    solar_min: np.ndarray,
    values: np.ndarray,
    threshold: float = 5.0,
    max_gap_min: float = 22.5,
) -> np.ndarray:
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
    us_raw = pd.read_parquet(V5_DATA / "raw_wqp" / "wqp_conus397_2015_2024_v5.parquet")
    us_clean = us_raw[(us_raw["status"] == "Accepted") & (us_raw["activity_type"] == "Sample-Routine") & (us_raw["media"] == "Water")]
    us_vis = us_clean.groupby(["site", "time_utc"], as_index=False).agg(solar_hr=("solar_hr", "first"), year=("year", "first"))

    uk_raw = pd.read_parquet(V5_DATA / "raw_wqp" / "uk_ea_wqa_2012_2024_v5.parquet")
    uk_rout = uk_raw[uk_raw["is_routine_statutory"]]
    uk_vis = uk_rout.groupby(["site", "time_utc"], as_index=False).agg(solar_hr=("solar_hr", "first"), year=("year", "first"))

    clocks: dict = {
        "USGS": {"full_archive": compute_clock_weights_from_df(us_vis), "by_eval_year": {}},
        "EA": {"full_archive": compute_clock_weights_from_df(uk_vis), "by_eval_year": {}},
    }
    for yr in range(2022, 2027):
        sub = us_vis[us_vis["year"] <= yr - 1]
        clocks["USGS"]["by_eval_year"][str(yr)] = {
            "freeze_cutoff": f"{yr - 1}-10-31",
            "train_years": [int(sub["year"].min()), int(sub["year"].max())],
            **compute_clock_weights_from_df(sub),
        }
    for yr in range(2013, 2027):
        sub = uk_vis[uk_vis["year"] <= yr - 1]
        if len(sub) > 0:
            clocks["EA"]["by_eval_year"][str(yr)] = {
                "freeze_cutoff": f"{yr - 1}-10-31",
                "train_years": [int(sub["year"].min()), int(sub["year"].max())],
                **compute_clock_weights_from_df(sub),
            }
    return clocks


def read_station_utc_v5(network: str, site: str) -> tuple[pd.DatetimeIndex, np.ndarray]:
    if network == "USGS":
        raw = pd.read_parquet(V5_DATA / "raw_usgs_stac" / f"{site}.parquet")
        ts = pd.DatetimeIndex(pd.to_datetime(raw["time"], utc=True))
    else:
        raw = pd.read_parquet(V5_DATA / "raw_uk_ea" / f"uk_{site}.parquet", columns=["do"])
        ts = pd.DatetimeIndex(pd.to_datetime(raw.index, utc=True))
    vals = raw["do"].to_numpy(dtype=float)
    valid = np.isfinite(vals)
    return ts[valid], vals[valid]


def make_empty_dark_sy(network: str, site: str, cluster: str, yr: int, lat: float, lon: float, step: int) -> dict:
    """Create a 0-active-day completely dark real-calendar site-year record for April-1 ITT retention!"""
    slots_all = ("predawn", "sr_p30", "morning07", "morning08", "overpass", "midday12", "afternoon", "latepm16", "evening20")
    n_cal = 184
    return {
        "network": network,
        "site": site,
        "cluster": cluster,
        "year": yr,
        "lat": lat,
        "lon": lon,
        "native_step_min": step,
        "n_cal_days": n_cal,
        "n_active_days": 0,
        "empirical_uptime_pct": 0.0,
        "n_night_obs_days": 0,
        "n_act_nights": 0,
        "n_true_act_eps": 0,
        "n_short_lt2h_eps": 0,
        "n_adj_night_clusters": 0,
        "has_any_act": False,
        "ep_meta": {},
        "short_ep_meta": {},
        "ncl_ids": np.zeros(n_cal, dtype=int),
        "day_has_act_night": np.zeros(n_cal, dtype=bool),
        "slot_val": {c: np.full(n_cal, np.nan, dtype=float) for c in slots_all},
        "slot_tsol": {c: np.full(n_cal, np.nan, dtype=float) for c in slots_all},
        "slot_act_ep": {c: np.zeros(n_cal, dtype=int) for c in slots_all},
        "slot_ncl_id": {c: np.zeros(n_cal, dtype=int) for c in slots_all},
        "slot_loro_fa": {c: np.zeros(n_cal, dtype=bool) for c in slots_all},
    }


def build_complete_site_year_records(network: str, thr: float = 5.0) -> tuple[dict[tuple[str, int], dict], dict[str, dict], dict]:
    """Build FULL 184-day real warm-season calendars for EVERY station-year WITH ZERO EX-POST UPTIME FILTERING!
    Preserves >=60d, partial (1-59d), AND constructs explicit 0-day completely dark records for April-1 ITT!
    Also tracks short (<2 h) transient episodes per site-year so strategy-specific <2 h false alarm rates are exact.
    """
    uk_closed_map: dict[str, str] = {}
    if network == "USGS":
        meta = pd.read_csv(V5_PROC / "conus_iv_rivers_meta.csv", dtype={"site_no": str, "huc2": str}).rename(
            columns={"site_no": "site", "huc2": "cluster"}
        )
        panel_years = list(range(2021, 2025))
    else:
        meta = pd.read_csv(V5_PROC / "uk_ea_clean_rivers_results.csv", usecols=["notation", "lat", "lon"], dtype={"notation": str}).rename(
            columns={"notation": "site"}
        )
        meta["cluster"] = np.floor(meta["lat"]).astype(int).astype(str) + ":" + np.floor(meta["lon"]).astype(int).astype(str)
        uk_js = json.loads((V5_DATA / "raw_uk_ea" / "uk_ea_do_stations.json").read_text(encoding="utf-8"))
        for it in uk_js.get("items", []):
            dc = it.get("dateClosed")
            if dc:
                uk_closed_map[str(it.get("notation", ""))] = str(dc)[:10]
        panel_years = list(range(2012, 2026))

    df_eps_all = pd.read_parquet(V5_PROC / "v5_true_contiguous_episodes.parquet")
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
            "lead_end_120m_hr": float(r.lead_end_120m_hr) if pd.notna(r.lead_nadir_120m_hr) else np.nan,
            "pre_nadir_120m": bool(r.pre_nadir_120m),
        }

    sy_map: dict[tuple[str, int], dict] = {}
    site_info: dict[str, dict] = {}
    slots_all = ("predawn", "sr_p30", "morning07", "morning08", "overpass", "midday12", "afternoon", "latepm16", "evening20")

    for row in meta.itertuples(index=False):
        site = str(row.site)
        cluster = str(row.cluster)
        lat, lon = float(row.lat), float(row.lon)
        ts, values = read_station_utc_v5(network, site)
        solar = (ts - EPOCH).total_seconds().to_numpy() / 60.0 + 4.0 * lon
        diffs = np.diff(solar)
        small = np.rint(diffs[(diffs >= 1) & (diffs <= 65)]).astype(int)
        if len(small) < 100:
            continue
        step = int(np.bincount(small).argmax())
        max_gap = 1.5 * step
        tol = 0.55 * step
        pt_ep = assign_true_contiguous_episode_ids(solar, values, threshold=thr, max_gap_min=max_gap)

        solar_days = np.floor(solar / 1440.0).astype(int)
        dates_all = pd.to_datetime(np.unique(solar_days), unit="D", origin="unix")
        warm_years_obs = sorted({int(d.year) for d in dates_all if 5 <= d.month <= 10})
        first_obs_yr = min(warm_years_obs) if warm_years_obs else 9999
        site_info[site] = {
            "site": site,
            "cluster": cluster,
            "lat": lat,
            "lon": lon,
            "step": step,
            "first_obs_yr": first_obs_yr,
            "date_closed": uk_closed_map.get(site, ""),
            "warm_years_obs": warm_years_obs,
        }

        for yr in panel_years:
            if yr < first_obs_yr:
                continue
            cal_dates = pd.date_range(f"{yr}-05-01", f"{yr}-10-31", freq="D")
            cal_days = ((cal_dates - pd.Timestamp("1970-01-01")).days).to_numpy(dtype=int)
            n_cal = len(cal_days)
            yr_lo_min = cal_days[0] * 1440.0 - 720.0
            yr_hi_min = (cal_days[-1] + 1) * 1440.0 + 720.0
            i0, i1 = np.searchsorted(solar, [yr_lo_min, yr_hi_min])
            if i1 <= i0:
                sy_map[(site, yr)] = make_empty_dark_sy(network, site, cluster, yr, lat, lon, step)
                continue

            sol_y = solar[i0:i1]
            val_y = values[i0:i1]
            ep_y = pt_ep[i0:i1]
            days_present = set(np.floor(sol_y / 1440.0).astype(int))
            n_active_days = sum(1 for d in cal_days if d in days_present)
            if n_active_days == 0:
                sy_map[(site, yr)] = make_empty_dark_sy(network, site, cluster, yr, lat, lon, step)
                continue

            slot_val = {c: np.full(n_cal, np.nan, dtype=float) for c in slots_all}
            slot_tsol = {c: np.full(n_cal, np.nan, dtype=float) for c in slots_all}
            slot_act_ep = {c: np.zeros(n_cal, dtype=int) for c in slots_all}
            slot_loro_fa = {c: np.zeros(n_cal, dtype=bool) for c in slots_all}
            day_has_act_night = np.zeros(n_cal, dtype=bool)
            day_night_obs = np.zeros(n_cal, dtype=bool)

            yr_act_ep_ids: set[int] = set()
            yr_short_ep_ids: set[int] = set()
            for eid in np.unique(ep_y[ep_y > 0]):
                meta_e = ep_lookup.get((site, int(eid)))
                if (
                    meta_e is not None
                    and meta_e["end_solar_min"] >= cal_days[0] * 1440.0
                    and meta_e["start_solar_min"] < (cal_days[-1] + 1) * 1440.0
                ):
                    if meta_e["actionable_2h"]:
                        yr_act_ep_ids.add(int(eid))
                    else:
                        yr_short_ep_ids.add(int(eid))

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
                            if has_n:
                                n_low_idx = np.flatnonzero(val_y[b_n:e_n] < thr) + b_n
                                other_low = n_low_idx[n_low_idx != ci]
                                if len(other_low) == 0:
                                    slot_loro_fa[col][di] = True
                            else:
                                slot_loro_fa[col][di] = True

            ncl_ids = assign_adjacent_night_cluster_ids(cal_days, day_has_act_night)
            ep_meta_sy = {eid: ep_lookup[(site, eid)] for eid in sorted(yr_act_ep_ids)}
            short_meta_sy = {eid: ep_lookup[(site, eid)] for eid in sorted(yr_short_ep_ids)}
            slot_ncl_id = {c: np.where(slot_act_ep[c] > 0, np.where(ncl_ids > 0, ncl_ids, 0), 0) for c in slots_all}

            sy_map[(site, yr)] = {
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
                "n_short_lt2h_eps": len(yr_short_ep_ids),
                "n_adj_night_clusters": int(ncl_ids.max()),
                "has_any_act": len(yr_act_ep_ids) > 0,
                "ep_meta": ep_meta_sy,
                "short_ep_meta": short_meta_sy,
                "ncl_ids": ncl_ids,
                "day_has_act_night": day_has_act_night,
                "slot_val": slot_val,
                "slot_tsol": slot_tsol,
                "slot_act_ep": slot_act_ep,
                "slot_ncl_id": slot_ncl_id,
                "slot_loro_fa": slot_loro_fa,
            }

    return sy_map, site_info, ep_lookup


def cr1_ratio_paired_diff(
    y_a: np.ndarray,
    b_a: np.ndarray,
    y_ref: np.ndarray,
    b_ref: np.ndarray,
    groups: np.ndarray,
) -> dict:
    """Cameron & Miller (2015) CR1 linearized cluster-robust inference for paired differences
    in budget-normalized rates R = 100 * sum(y) / sum(b). Also handles indicator shares when b = 1(impaired).
    """
    uniq_g = np.unique(groups)
    G = len(uniq_g)
    r_a = 100.0 * float(np.sum(y_a)) / max(1e-9, float(np.sum(b_a)))
    r_ref = 100.0 * float(np.sum(y_ref)) / max(1e-9, float(np.sum(b_ref)))
    diff = r_a - r_ref
    if G < 2:
        return {"rate_a": r_a, "rate_a_ci95": [r_a, r_a], "rate_ref": r_ref, "diff": diff, "se": 0.0, "ci95": [diff, diff], "p_val": 1.0, "n_clusters": G}

    b_a_bar = float(np.sum(b_a)) / G
    b_r_bar = float(np.sum(b_ref)) / G
    u_diff = np.zeros(G, dtype=float)
    u_a = np.zeros(G, dtype=float)
    for idx, g in enumerate(uniq_g):
        m = groups == g
        ya_g, ba_g = float(np.sum(y_a[m])), float(np.sum(b_a[m]))
        yr_g, br_g = float(np.sum(y_ref[m])), float(np.sum(b_ref[m]))
        ua = (100.0 / max(1e-9, b_a_bar)) * (ya_g - (r_a / 100.0) * ba_g)
        ur = (100.0 / max(1e-9, b_r_bar)) * (yr_g - (r_ref / 100.0) * br_g)
        u_a[idx] = ua
        u_diff[idx] = ua - ur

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
    if network == "USGS":
        meta = pd.read_csv(V5_PROC / "conus_iv_rivers_meta.csv", dtype={"site_no": str, "huc2": str}).rename(
            columns={"site_no": "site", "huc2": "cluster"}
        )
        cov = meta[["site", "cluster", "lat", "lon", "alt_va", "drain_area_va"]].drop_duplicates("site").set_index("site")
        cov["log_da"] = np.log1p(cov["drain_area_va"].clip(lower=0).fillna(cov["drain_area_va"].median()))
        cov["alt_f"] = cov["alt_va"].fillna(cov["alt_va"].median())
        return cov[["cluster", "lat", "lon", "alt_f", "log_da"]]
    meta = pd.read_csv(V5_PROC / "uk_ea_clean_rivers_results.csv", dtype={"notation": str}).rename(columns={"notation": "site"})
    cov = meta[["site", "lat", "lon"]].drop_duplicates("site").set_index("site")
    cov["cluster"] = np.floor(cov["lat"]).astype(int).astype(str) + ":" + np.floor(cov["lon"]).astype(int).astype(str)
    cov["lat2"] = cov["lat"] ** 2
    cov["lon2"] = cov["lon"] ** 2
    cov["lat_lon"] = cov["lat"] * cov["lon"]
    return cov[["cluster", "lat", "lon", "lat2", "lon2", "lat_lon"]]


def weighted_quantiles(vals: np.ndarray, weights: np.ndarray) -> dict:
    ok = np.isfinite(vals) & np.isfinite(weights) & (weights > 0)
    if not ok.any():
        return {"n_weighted_events": 0.0, "median": None, "q25": None, "q75": None, "pct_pos": None}
    v = vals[ok]
    w = weights[ok]
    order = np.argsort(v)
    v = v[order]
    w = w[order]
    cs_norm = np.cumsum(w) / np.sum(w)
    return {
        "n_weighted_events": float(w.sum()),
        "q25": float(np.interp(0.25, cs_norm, v)),
        "median": float(np.interp(0.50, cs_norm, v)),
        "q75": float(np.interp(0.75, cs_norm, v)),
        "pct_pos": float(100.0 * np.sum(w[v > 1e-6]) / np.sum(w)),
    }


def build_annual_rankings_v6(
    all_obs_sy: list[dict],
    eval_sy: list[dict],
    network: str,
    country_clocks: dict,
    rng: np.random.Generator,
    n_finite_draws: int = N_RANK_DRAWS,
    finite_warm_visits: int = 12,
) -> tuple[dict, list[dict]]:
    """Build strictly leak-free <= Year t-1 (April-1 decision date) rankings for ALL placement rules:
      1. random_sonde (50 paired random draws per year)
      2. simple_history_freq_mindo: PURE operational spreadsheet sort on the EXACT SAME 12 prior-year
         scheduled agency visits: rank by (fraction of visits < 5 mg/L, -min_observed_DO). Zero regression/ML!
      3. simple_history_mindo_only: PURE operational sort by -min_observed_DO on the exact same 12 visits.
      4. composite_finite_visit: v5 composite score (-P10 - 0.5*mean + 5*frac(<6.0)) on the EXACT SAME 12 visits!
      5. loor_prior_static_geo: strictly static geographic LOO-region ridge trained on <= t-1.
      6. dense_prior_daytime: all <= t-1 afternoon observations (prior-year dense upper benchmark).
      7. oracle_hindsight: Year-t true episodes (non-deployable hindsight upper bound).
    NOTE: simple_history and composite_finite_visit share the EXACT SAME 50 finite-visit draws per year
    so their paired difference isolates purely the scoring rule with minimal Monte Carlo noise!
    """
    cov_df = load_static_geo_covariates(network)
    feat_cols = [c for c in cov_df.columns if c != "cluster"]
    eval_years = sorted({s["year"] for s in eval_sy})
    annual_rankings: dict[int, dict] = {}
    freeze_rows: list[dict] = []

    for yr in eval_years:
        eval_sites_yr = sorted({s["site"] for s in eval_sy if s["year"] == yr})
        prior_sy = [s for s in all_obs_sy if s["year"] <= yr - 1 and s["n_active_days"] >= 1]
        prior_years_avail = sorted({s["year"] for s in prior_sy})
        clk_yr = country_clocks[network]["by_eval_year"][str(yr)]
        clk_w = clk_yr["bin_weights"]
        clk_cols = list(clk_w.keys())
        clk_probs = np.array([clk_w[c] for c in clk_cols], dtype=float)
        clk_probs /= clk_probs.sum()

        # Dense prior-year daytime (<= yr-1 afternoon)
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

        # Shared 50 finite-visit prior histories (12 warm visits on frozen agency clock in most recent prior active year)
        prior_by_site: dict[str, list[dict]] = {}
        for s in prior_sy:
            prior_by_site.setdefault(s["site"], []).append(s)

        random_draws: list[list[str]] = []
        simple_freq_draws: list[list[str]] = []
        simple_mindo_draws: list[list[str]] = []
        composite_draws: list[list[str]] = []

        for _ in range(n_finite_draws):
            perm = rng.permutation(eval_sites_yr).tolist()
            random_draws.append(perm)

            sf_key: dict[str, tuple[float, float, str]] = {}
            sm_key: dict[str, tuple[float, str]] = {}
            comp_scores: dict[str, float] = {}

            for st in eval_sites_yr:
                p_list = prior_by_site.get(st, [])
                sampled_vals = []
                if p_list:
                    latest_p = max(p_list, key=lambda x: x["year"])
                    n_c = latest_p["n_cal_days"]
                    edges = np.linspace(0, n_c, finite_warm_visits + 1)
                    lo = np.floor(edges[:-1]).astype(int)
                    hi = np.maximum(lo + 1, np.floor(edges[1:]).astype(int))
                    days_pick = np.clip(lo + np.floor(rng.random(finite_warm_visits) * np.maximum(1, hi - lo)).astype(int), 0, n_c - 1)
                    slots_pick = rng.choice(len(clk_cols), size=finite_warm_visits, p=clk_probs)
                    for d_i, s_i in zip(days_pick, slots_pick, strict=True):
                        val = latest_p["slot_val"][clk_cols[s_i]][d_i]
                        if np.isfinite(val):
                            sampled_vals.append(float(val))
                if len(sampled_vals) >= 1:
                    arr = np.array(sampled_vals, dtype=float)
                    frac_lt5 = float(np.mean(arr < 5.0))
                    min_do = float(np.min(arr))
                    sf_key[st] = (-frac_lt5, min_do, st)
                    sm_key[st] = (min_do, st)
                    if len(sampled_vals) >= 2:
                        comp_scores[st] = float(-np.percentile(arr, 10) - 0.5 * np.mean(arr) + 5.0 * np.mean(arr < 6.0))
                    else:
                        comp_scores[st] = -min_do
                else:
                    sf_key[st] = (1.0, 999.0, st)
                    sm_key[st] = (999.0, st)
                    comp_scores[st] = -999.0

            simple_freq_draws.append(sorted(eval_sites_yr, key=lambda st: sf_key[st]))
            simple_mindo_draws.append(sorted(eval_sites_yr, key=lambda st: sm_key[st]))
            composite_draws.append(sorted(eval_sites_yr, key=lambda st: (-comp_scores[st], st)))

        # Strictly static geographic LOO-region model (<= yr-1)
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

        # Oracle hindsight upper bound
        yr_ep_map = {s["site"]: s["n_true_act_eps"] for s in eval_sy if s["year"] == yr}
        oracle_ranked = sorted(eval_sites_yr, key=lambda st: (-yr_ep_map.get(st, 0), st))

        annual_rankings[yr] = {
            "eval_sites": eval_sites_yr,
            "random_sonde_draws": random_draws,
            "simple_history_freq_mindo_draws": simple_freq_draws,
            "simple_history_mindo_only_draws": simple_mindo_draws,
            "composite_finite_visit_draws": composite_draws,
            "loor_prior_static_geo": geo_ranked,
            "dense_prior_daytime": dense_ranked,
            "oracle_hindsight": oracle_ranked,
        }
        sy_yr = [s for s in eval_sy if s["year"] == yr]
        freeze_rows.append(
            {
                "network": network,
                "eval_year": yr,
                "decision_date": f"{yr}-04-01",
                "clock_freeze_cutoff": clk_yr["freeze_cutoff"],
                "clock_train_years": clk_yr["train_years"],
                "clock_n_visits": clk_yr["n_visits"],
                "risk_train_years": [min(prior_years_avail), max(prior_years_avail)] if prior_years_avail else [],
                "n_enrolled_apr1_itt": len(sy_yr),
                "n_ge60_days": sum(1 for s in sy_yr if s["n_active_days"] >= 60),
                "n_partial_1_59_days": sum(1 for s in sy_yr if 1 <= s["n_active_days"] < 60),
                "n_zero_day_dark": sum(1 for s in sy_yr if s["n_active_days"] == 0),
                "geo_static_features": feat_cols,
            }
        )

    return annual_rankings, freeze_rows


def evaluate_cohort(
    all_obs_sy: list[dict],
    eval_sy: list[dict],
    cohort_label: str,
    network: str,
    country_clocks: dict,
    rng: np.random.Generator,
) -> dict:
    """Evaluate the full 4x2 factorial design + grab baselines + unified H=3 & H=5 lifecycle budgets
    on the specified evaluation cohort (April-1 ITT primary OR >=60d complete-case sensitivity).
    """
    eval_sy = sorted(eval_sy, key=lambda s: (s["year"], s["site"]))
    n_sy = len(eval_sy)
    eval_years = sorted({s["year"] for s in eval_sy})
    clusters_sy = np.array([s["cluster"] for s in eval_sy], dtype=str)
    basin_year_sy = np.array([f"{s['cluster']}_{s['year']}" for s in eval_sy], dtype=str)
    imp_indicator_sy = np.array([1.0 if s["has_any_act"] else 0.0 for s in eval_sy], dtype=float)

    n_ge60 = sum(1 for s in eval_sy if s["n_active_days"] >= 60)
    n_partial = sum(1 for s in eval_sy if 1 <= s["n_active_days"] < 60)
    n_dark = sum(1 for s in eval_sy if s["n_active_days"] == 0)
    n_impaired_sy = int(imp_indicator_sy.sum())
    total_true_eps = sum(s["n_true_act_eps"] for s in eval_sy)
    total_short_eps = sum(s["n_short_lt2h_eps"] for s in eval_sy)
    total_ncl = sum(s["n_adj_night_clusters"] for s in eval_sy)
    mean_uptime_pct = float(np.mean([s["empirical_uptime_pct"] for s in eval_sy]))

    annual_rankings, freeze_table = build_annual_rankings_v6(
        all_obs_sy, eval_sy, network, country_clocks, rng, n_finite_draws=N_RANK_DRAWS, finite_warm_visits=12
    )

    # Pre-draw shared random calendar schedules per (site_year, mode) so paired comparisons across placement rules
    # AND across background clocks use IDENTICAL calendar day draws (common random numbers)!
    def simulate_protocol(
        v_ann_budget: float,
        bg_mode: str,
        unit_cost_grab: float,
        k_sonde: float = 0.0,
        sonde_strategy: str | None = None,
        sonde_frac: float = 0.0,
        extra_drift_loss_frac: float = 0.0,
        extra_amortized_budget_per_sy: float = 0.0,
        seed_offset: int = 0,
    ) -> dict:
        local_rng = np.random.default_rng(RNG_SEED + seed_offset)
        sy_exp_eps = np.zeros(n_sy, dtype=float)
        sy_exp_ncl = np.zeros(n_sy, dtype=float)
        sy_exp_bud = np.zeros(n_sy, dtype=float)
        sy_exp_imp_flag = np.zeros(n_sy, dtype=float)
        sy_exp_visits = np.zeros(n_sy, dtype=float)
        sy_exp_outage_visits = np.zeros(n_sy, dtype=float)
        sy_exp_grab_fa = np.zeros(n_sy, dtype=float)
        sy_exp_sonde_short_fa60 = np.zeros(n_sy, dtype=float)
        sy_exp_sonde_short_tot = np.zeros(n_sy, dtype=float)
        sy_exp_sonde_dark_sy = np.zeros(n_sy, dtype=float)
        sy_exp_sonde_partial_sy = np.zeros(n_sy, dtype=float)
        sy_exp_sonde_sites = np.zeros(n_sy, dtype=float)

        lead_nadir_by_d: dict[int, list[float]] = {d: [] for d in CONFIRM_DELAYS_MIN}
        lead_end_by_d: dict[int, list[float]] = {d: [] for d in CONFIRM_DELAYS_MIN}
        lead_w_by_d: dict[int, list[float]] = {d: [] for d in CONFIRM_DELAYS_MIN}

        sonde_sets_by_yr_rep: dict[int, list[set[str]]] = {}
        eff_v_non_by_yr: dict[int, float] = {}

        for yr in eval_years:
            sites_y = annual_rankings[yr]["eval_sites"]
            n_st = len(sites_y)
            if sonde_strategy is None or sonde_frac <= 0.0:
                sonde_sets_by_yr_rep[yr] = [set()]
                eff_v_non_by_yr[yr] = v_ann_budget / unit_cost_grab
                continue
            n_top = max(1, round(sonde_frac * n_st))
            af = n_top / n_st
            rem = v_ann_budget - af * k_sonde
            if rem < -1e-6:
                return {"feasible": False, "required_min_budget_dayeq": float(af * k_sonde)}
            eff_v_non_by_yr[yr] = max(0.0, rem / max(1e-9, (1.0 - af) * unit_cost_grab))
            draw_key = f"{sonde_strategy}_draws"
            if draw_key in annual_rankings[yr]:
                sonde_sets_by_yr_rep[yr] = [set(annual_rankings[yr][draw_key][r][:n_top]) for r in range(N_RANK_DRAWS)]
            else:
                sonde_sets_by_yr_rep[yr] = [set(annual_rankings[yr][sonde_strategy][:n_top])]

        surv_mult = 1.0 - extra_drift_loss_frac

        for sy_idx, sy in enumerate(eval_sy):
            yr = sy["year"]
            st = sy["site"]
            rep_sets = sonde_sets_by_yr_rep[yr]
            p_sonde = sum(1 for rs in rep_sets if st in rs) / len(rep_sets)
            p_grab = 1.0 - p_sonde

            # Add any amortized upfront screening cost to the unified per-site-year budget denominator
            sy_exp_bud[sy_idx] += extra_amortized_budget_per_sy

            # 1. Sonde-tier (ALWAYS pays full K_sonde even if site goes 0-day dark or partial!)
            if p_sonde > 0.0:
                sy_exp_sonde_sites[sy_idx] = p_sonde
                if sy["n_active_days"] == 0:
                    sy_exp_sonde_dark_sy[sy_idx] = p_sonde
                elif sy["n_active_days"] < 60:
                    sy_exp_sonde_partial_sy[sy_idx] = p_sonde

                ep_m = sy["ep_meta"]
                short_m = sy["short_ep_meta"]
                n_conf_c = sum(1 for em in ep_m.values() if em[f"confirm_{CENTRAL_CONFIRM_MIN}m_ok"])
                n_short_fa60 = sum(1 for sm in short_m.values() if sm["confirm_60m_ok"])
                sy_exp_eps[sy_idx] += p_sonde * surv_mult * n_conf_c
                sy_exp_ncl[sy_idx] += p_sonde * surv_mult * (sy["n_adj_night_clusters"] if n_conf_c > 0 else 0)
                sy_exp_imp_flag[sy_idx] += p_sonde * (1.0 - (1.0 - surv_mult) ** n_conf_c if n_conf_c > 0 else 0.0)
                sy_exp_bud[sy_idx] += p_sonde * k_sonde
                sy_exp_sonde_short_fa60[sy_idx] += p_sonde * surv_mult * n_short_fa60
                sy_exp_sonde_short_tot[sy_idx] += p_sonde * len(short_m)

                for em in ep_m.values():
                    if em["is_episodic_lt24h"]:
                        for dm in CONFIRM_DELAYS_MIN:
                            if em[f"confirm_{dm}m_ok"]:
                                lead_nadir_by_d[dm].append(em[f"lead_nadir_{dm}m_hr"])
                                lead_end_by_d[dm].append(em[f"lead_end_{dm}m_hr"])
                                lead_w_by_d[dm].append(p_sonde * surv_mult)

            # 2. Grab-tier (ALWAYS pays full grab budget even on 0-day dark stations & outage days!)
            if p_grab > 0.0:
                v_ann_g = eff_v_non_by_yr[yr]
                sy_exp_bud[sy_idx] += p_grab * v_ann_g * unit_cost_grab
                v_warm_g = 0.5 * v_ann_g
                v_floor = int(np.floor(v_warm_g))
                v_rem = float(v_warm_g - v_floor)
                k_draws = v_floor + (local_rng.random(N_MC) < v_rem).astype(int)
                k_max = min(sy["n_cal_days"], int(k_draws.max()))
                if k_max == 0:
                    continue

                n_cal = sy["n_cal_days"]
                bin_edges = np.linspace(0, n_cal, k_max + 1)
                lo_e = np.floor(bin_edges[:-1]).astype(int)
                hi_e = np.maximum(lo_e + 1, np.floor(bin_edges[1:]).astype(int))
                widths = np.maximum(1, hi_e - lo_e)
                day_mat = np.clip(lo_e[None, :] + np.floor(local_rng.random((N_MC, k_max)) * widths[None, :]).astype(int), 0, n_cal - 1)
                active_mask = np.arange(k_max)[None, :] < k_draws[:, None]

                if bg_mode == "afternoon_1430":
                    slots_used = [("afternoon", np.ones((N_MC, k_max), dtype=bool))]
                elif bg_mode == "predawn_sr_m30":
                    slots_used = [("predawn", np.ones((N_MC, k_max), dtype=bool))]
                elif bg_mode == "first_light_sr_p30":
                    slots_used = [("sr_p30", np.ones((N_MC, k_max), dtype=bool))]
                elif bg_mode == "rotating_daytime_safe":
                    cyc = np.arange(k_max)[None, :] % 3
                    slots_used = [("morning07", cyc == 0), ("overpass", cyc == 1), ("afternoon", cyc == 2)]
                elif bg_mode == "empirical_country_clock":
                    w_dict = country_clocks[network]["by_eval_year"][str(yr)]["bin_weights"]
                    cols_c = list(w_dict.keys())
                    probs_c = np.array([w_dict[c] for c in cols_c], dtype=float)
                    probs_c /= probs_c.sum()
                    pick = local_rng.choice(len(cols_c), size=(N_MC, k_max), p=probs_c)
                    slots_used = [(c, pick == ci) for ci, c in enumerate(cols_c)]
                else:
                    raise ValueError(f"Unknown bg_mode: {bg_mode}")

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

                det_any = ep_hit_mat > 0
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
                sy_exp_ncl[sy_idx] += p_grab * float(n_uniq_ncl.mean())
                sy_exp_visits[sy_idx] += p_grab * float(k_draws.mean())
                sy_exp_outage_visits[sy_idx] += p_grab * float((active_mask & (~obs_mat)).sum() / N_MC)
                sy_exp_grab_fa[sy_idx] += p_grab * float(fa_mat.sum() / N_MC)
                if sy["has_any_act"]:
                    sy_exp_imp_flag[sy_idx] += p_grab * float((det_any.sum(axis=1) > 0).mean())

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
        tot_bud = float(sy_exp_bud.sum())
        tot_vis = float(sy_exp_visits.sum())
        tot_out = float(sy_exp_outage_visits.sum())
        tot_grab_fa = float(sy_exp_grab_fa.sum())
        tot_short_fa60 = float(sy_exp_sonde_short_fa60.sum())
        tot_short_sonde = float(sy_exp_sonde_short_tot.sum())
        imp_pct = float(100.0 * sy_exp_imp_flag.sum() / max(1, n_impaired_sy))
        miss_rate_pct = float(100.0 * (1.0 - tot_eps / max(1, total_true_eps)))
        sonde_short_fa60_pct = float(100.0 * tot_short_fa60 / max(1e-9, tot_short_sonde)) if tot_short_sonde > 0 else 0.0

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
                "weighted_episodic_detections": ln_s["n_weighted_events"],
            }

        return {
            "feasible": True,
            "total_budget_dayeq": tot_bud,
            "mean_true_episodes_detected": tot_eps,
            "true_episodes_per_100_dayeq": float(100.0 * tot_eps / max(1e-9, tot_bud)),
            "episode_miss_rate_pct": miss_rate_pct,
            "cost_usd_per_true_episode": float(DAYTIME_VISIT_USD * tot_bud / tot_eps) if tot_eps > 0 else None,
            "adj_night_clusters_per_100_dayeq": float(100.0 * tot_ncl / max(1e-9, tot_bud)),
            "impaired_reach_coverage_pct": imp_pct,
            "sonde_short_lt2h_fa60_pct": sonde_short_fa60_pct,
            "sonde_short_lt2h_fa120_pct": 0.0,
            "grab_loro_ref_neg_alarm_pct": float(100.0 * tot_grab_fa / max(1e-9, tot_vis)) if tot_vis > 0 else 0.0,
            "outage_visit_fraction_pct": float(100.0 * tot_out / max(1e-9, tot_vis)) if tot_vis > 0 else 0.0,
            "sonde_site_years_dark_pct": float(100.0 * sy_exp_sonde_dark_sy.sum() / max(1e-9, sy_exp_sonde_sites.sum())) if sy_exp_sonde_sites.sum() > 0 else 0.0,
            "sonde_site_years_partial_pct": float(100.0 * sy_exp_sonde_partial_sy.sum() / max(1e-9, sy_exp_sonde_sites.sum())) if sy_exp_sonde_sites.sum() > 0 else 0.0,
            "strategy_specific_lead": lead_by_confirm,
            "_sy_eps": sy_exp_eps,
            "_sy_ncl": sy_exp_ncl,
            "_sy_bud": sy_exp_bud,
            "_sy_imp": sy_exp_imp_flag,
        }

    # --- A. Run full 4x2 Factorial + Grab Baselines + Companion Placement Rules at Central Budget (24 day-eq, K=40, m_night=1.75x) ---
    w_pd_avg = float(np.mean([country_clocks[network]["by_eval_year"][str(y)]["bin_weights"].get("predawn", 0.0) for y in eval_years]))
    u_clk = w_pd_avg * 1.75 + (1.0 - w_pd_avg)

    runs: dict[str, dict] = {}
    # Grab-only protocols
    runs["grab_afternoon_1430"] = simulate_protocol(24.0, "afternoon_1430", 1.0, seed_offset=1)
    runs["grab_agency_clock"] = simulate_protocol(24.0, "empirical_country_clock", u_clk, seed_offset=2)
    runs["grab_rotating_daytime"] = simulate_protocol(24.0, "rotating_daytime_safe", 1.0, seed_offset=3)
    runs["grab_first_light"] = simulate_protocol(24.0, "first_light_sr_p30", 1.15, seed_offset=2)  # paired seed with agency clock!
    runs["grab_predawn_1p75"] = simulate_protocol(24.0, "predawn_sr_m30", 1.75, seed_offset=2)

    # Full Factorial: Placement Rules x Background Clocks (holding budget = 24, K_sonde = 40, sonde_frac = 0.20)
    placement_rules = [
        "random_sonde",
        "loor_prior_static_geo",
        "simple_history_freq_mindo",
        "simple_history_mindo_only",
        "composite_finite_visit",
        "dense_prior_daytime",
        "oracle_hindsight",
    ]
    bg_clocks = [
        ("agency_clock", "empirical_country_clock", u_clk),
        ("first_light", "first_light_sr_p30", 1.15),
    ]
    for p_rule in placement_rules:
        for c_tag, c_mode, c_uc in bg_clocks:
            key = f"hyb20_{p_rule}__{c_tag}"
            # Same seed_offset=10 across ALL placement rules & clocks so paired differences use common calendar draws!
            runs[key] = simulate_protocol(24.0, c_mode, c_uc, k_sonde=40.0, sonde_strategy=p_rule, sonde_frac=0.20, seed_offset=10)

    # --- B. Exact Paired Contrasts (Basin x Year CR1 AND Basin CR1) ---
    def paired_bundle(key_a: str, key_ref: str) -> dict:
        a, r = runs[key_a], runs[key_ref]
        return {
            "primary_ep_basin_year_cr1": cr1_ratio_paired_diff(a["_sy_eps"], a["_sy_bud"], r["_sy_eps"], r["_sy_bud"], basin_year_sy),
            "primary_ep_basin_cr1": cr1_ratio_paired_diff(a["_sy_eps"], a["_sy_bud"], r["_sy_eps"], r["_sy_bud"], clusters_sy),
            "adj_ncl_basin_year_cr1": cr1_ratio_paired_diff(a["_sy_ncl"], a["_sy_bud"], r["_sy_ncl"], r["_sy_bud"], basin_year_sy),
            "impaired_cov_basin_year_cr1": cr1_ratio_paired_diff(a["_sy_imp"], imp_indicator_sy, r["_sy_imp"], imp_indicator_sy, basin_year_sy),
            "impaired_cov_basin_cr1": cr1_ratio_paired_diff(a["_sy_imp"], imp_indicator_sy, r["_sy_imp"], imp_indicator_sy, clusters_sy),
        }

    # Factor A contrasts (holding Background Clock FIXED at Agency Clock AND separately FIXED at First-Light!)
    factor_a_contrasts: dict = {"fixed_agency_clock": {}, "fixed_first_light": {}}
    for c_tag, dict_k in [("agency_clock", "fixed_agency_clock"), ("first_light", "fixed_first_light")]:
        pairs_a = [
            ("simple_history_vs_random", f"hyb20_simple_history_freq_mindo__{c_tag}", f"hyb20_random_sonde__{c_tag}"),
            ("simple_mindo_vs_random", f"hyb20_simple_history_mindo_only__{c_tag}", f"hyb20_random_sonde__{c_tag}"),
            ("composite_vs_random", f"hyb20_composite_finite_visit__{c_tag}", f"hyb20_random_sonde__{c_tag}"),
            ("composite_vs_simple_history", f"hyb20_composite_finite_visit__{c_tag}", f"hyb20_simple_history_freq_mindo__{c_tag}"),
            ("composite_vs_simple_mindo", f"hyb20_composite_finite_visit__{c_tag}", f"hyb20_simple_history_mindo_only__{c_tag}"),
            ("static_geo_vs_random", f"hyb20_loor_prior_static_geo__{c_tag}", f"hyb20_random_sonde__{c_tag}"),
            ("dense_prior_vs_random", f"hyb20_dense_prior_daytime__{c_tag}", f"hyb20_random_sonde__{c_tag}"),
            ("oracle_vs_composite", f"hyb20_oracle_hindsight__{c_tag}", f"hyb20_composite_finite_visit__{c_tag}"),
        ]
        for cname, ka, kr in pairs_a:
            factor_a_contrasts[dict_k][cname] = paired_bundle(ka, kr)

    # Factor B contrasts (Background Clock Effect: First-Light minus Agency Clock holding Sonde Sites FIXED!)
    factor_b_contrasts: dict = {
        "within_grab_only": paired_bundle("grab_first_light", "grab_agency_clock"),
        "within_random_20pct": paired_bundle("hyb20_random_sonde__first_light", "hyb20_random_sonde__agency_clock"),
        "within_static_geo_20pct": paired_bundle("hyb20_loor_prior_static_geo__first_light", "hyb20_loor_prior_static_geo__agency_clock"),
        "within_simple_history_20pct": paired_bundle("hyb20_simple_history_freq_mindo__first_light", "hyb20_simple_history_freq_mindo__agency_clock"),
        "within_composite_20pct": paired_bundle("hyb20_composite_finite_visit__first_light", "hyb20_composite_finite_visit__agency_clock"),
        "within_dense_prior_20pct": paired_bundle("hyb20_dense_prior_daytime__first_light", "hyb20_dense_prior_daytime__agency_clock"),
        "within_oracle_20pct": paired_bundle("hyb20_oracle_hindsight__first_light", "hyb20_oracle_hindsight__agency_clock"),
    }

    # Vs Agency Grab Clock baselines (for Table 3 completeness)
    vs_grab_clock: dict = {}
    for rk in runs:
        vs_grab_clock[rk] = paired_bundle(rk, "grab_agency_clock")

    # --- C. Unified Multi-Year Lifecycle Budget (H = 3 and H = 5 years, Cold-Start + Amortized Screening + Drift Stress) ---
    lifecycle_results: dict = {}
    for h_key, h_cfg in LIFECYCLE_COST_MODEL["horizons"].items():
        H = h_cfg["years"]
        k_h = h_cfg["k_sonde_dayeq_yr"]
        am_scr = h_cfg["amortized_screening_dayeq_yr"]

        # Simulate steady-state strategies at K_sonde(H) (48 for H=3, 40 for H=5)
        grab_clk_h = runs["grab_agency_clock"]
        grab_fl_h = runs["grab_first_light"]
        rnd_clk_h = simulate_protocol(24.0, "empirical_country_clock", u_clk, k_sonde=k_h, sonde_strategy="random_sonde", sonde_frac=0.20, seed_offset=10)
        rnd_fl_h = simulate_protocol(24.0, "first_light_sr_p30", 1.15, k_sonde=k_h, sonde_strategy="random_sonde", sonde_frac=0.20, seed_offset=10)
        simp_clk_h = simulate_protocol(24.0, "empirical_country_clock", u_clk, k_sonde=k_h, sonde_strategy="simple_history_freq_mindo", sonde_frac=0.20, seed_offset=10)
        simp_fl_h = simulate_protocol(24.0, "first_light_sr_p30", 1.15, k_sonde=k_h, sonde_strategy="simple_history_freq_mindo", sonde_frac=0.20, seed_offset=10)
        comp_clk_h = simulate_protocol(24.0, "empirical_country_clock", u_clk, k_sonde=k_h, sonde_strategy="composite_finite_visit", sonde_frac=0.20, seed_offset=10)
        comp_fl_h = simulate_protocol(24.0, "first_light_sr_p30", 1.15, k_sonde=k_h, sonde_strategy="composite_finite_visit", sonde_frac=0.20, seed_offset=10)

        # Drift/biofouling stress test (+10% additional telemetry loss on top of archive outages!)
        simp_fl_drift10 = simulate_protocol(24.0, "first_light_sr_p30", 1.15, k_sonde=k_h, sonde_strategy="simple_history_freq_mindo", sonde_frac=0.20, extra_drift_loss_frac=0.10, seed_offset=10)
        comp_fl_drift10 = simulate_protocol(24.0, "first_light_sr_p30", 1.15, k_sonde=k_h, sonde_strategy="composite_finite_visit", sonde_frac=0.20, extra_drift_loss_frac=0.10, seed_offset=10)

        # View 1: Cold-start H-year program on FIXED 24 day-eq/site/yr budget (total 24*H day-eq/site):
        # - Grabs & Random 20% run all H years (no screening year needed!).
        # - Targeted (Simple History / Composite) spends Year 1 doing 100% agency grabs (24 day-eq/site)
        #   and Years 2..H running 20% targeted sondes + 80% background grabs!
        def cold_start_blend(yr1_run: dict, steady_run: dict, needs_yr1_screen: bool, horizon_yr: int = H) -> dict:
            if not needs_yr1_screen:
                y_eps = horizon_yr * steady_run["_sy_eps"]
                y_ncl = horizon_yr * steady_run["_sy_ncl"]
                y_bud = horizon_yr * steady_run["_sy_bud"]
                y_imp = steady_run["_sy_imp"]
            else:
                y_eps = yr1_run["_sy_eps"] + (horizon_yr - 1) * steady_run["_sy_eps"]
                y_ncl = yr1_run["_sy_ncl"] + (horizon_yr - 1) * steady_run["_sy_ncl"]
                y_bud = yr1_run["_sy_bud"] + (horizon_yr - 1) * steady_run["_sy_bud"]
                y_imp = (yr1_run["_sy_imp"] + (horizon_yr - 1) * steady_run["_sy_imp"]) / horizon_yr
            tot_e = float(y_eps.sum())
            tot_b = float(y_bud.sum())
            return {
                "true_ep_per_100_eq": float(100.0 * tot_e / max(1e-9, tot_b)),
                "adj_ncl_per_100_eq": float(100.0 * float(y_ncl.sum()) / max(1e-9, tot_b)),
                "cost_usd_per_true_ep": float(DAYTIME_VISIT_USD * tot_b / tot_e) if tot_e > 0 else None,
                "mean_annual_impaired_cov_pct": float(100.0 * float(y_imp.sum()) / max(1, n_impaired_sy)),
                "episode_miss_rate_pct": float(100.0 * (1.0 - tot_e / max(1, horizon_yr * total_true_eps))),
                "_y_eps": y_eps,
                "_y_bud": y_bud,
            }

        cs_map = {
            "grab_agency_clock": cold_start_blend(grab_clk_h, grab_clk_h, False),
            "grab_first_light": cold_start_blend(grab_fl_h, grab_fl_h, False),
            "random_20pct_agency_clock": cold_start_blend(rnd_clk_h, rnd_clk_h, False),
            "random_20pct_first_light": cold_start_blend(rnd_fl_h, rnd_fl_h, False),
            "simple_history_20pct_agency_clock": cold_start_blend(grab_clk_h, simp_clk_h, True),
            "simple_history_20pct_first_light": cold_start_blend(grab_clk_h, simp_fl_h, True),
            "composite_20pct_agency_clock": cold_start_blend(grab_clk_h, comp_clk_h, True),
            "composite_20pct_first_light": cold_start_blend(grab_clk_h, comp_fl_h, True),
            "simple_history_20pct_first_light_drift10pct": cold_start_blend(grab_clk_h, simp_fl_drift10, True),
            "composite_20pct_first_light_drift10pct": cold_start_blend(grab_clk_h, comp_fl_drift10, True),
        }
        cs_contrasts = {
            "simple_history_vs_random_clock_fixed_by_cr1": cr1_ratio_paired_diff(
                cs_map["simple_history_20pct_agency_clock"]["_y_eps"], cs_map["simple_history_20pct_agency_clock"]["_y_bud"],
                cs_map["random_20pct_agency_clock"]["_y_eps"], cs_map["random_20pct_agency_clock"]["_y_bud"], basin_year_sy
            ),
            "simple_history_vs_random_clock_fixed_basin_cr1": cr1_ratio_paired_diff(
                cs_map["simple_history_20pct_agency_clock"]["_y_eps"], cs_map["simple_history_20pct_agency_clock"]["_y_bud"],
                cs_map["random_20pct_agency_clock"]["_y_eps"], cs_map["random_20pct_agency_clock"]["_y_bud"], clusters_sy
            ),
            "composite_vs_random_clock_fixed_by_cr1": cr1_ratio_paired_diff(
                cs_map["composite_20pct_agency_clock"]["_y_eps"], cs_map["composite_20pct_agency_clock"]["_y_bud"],
                cs_map["random_20pct_agency_clock"]["_y_eps"], cs_map["random_20pct_agency_clock"]["_y_bud"], basin_year_sy
            ),
            "composite_vs_simple_history_clock_fixed_by_cr1": cr1_ratio_paired_diff(
                cs_map["composite_20pct_agency_clock"]["_y_eps"], cs_map["composite_20pct_agency_clock"]["_y_bud"],
                cs_map["simple_history_20pct_agency_clock"]["_y_eps"], cs_map["simple_history_20pct_agency_clock"]["_y_bud"], basin_year_sy
            ),
        }
        for v in cs_map.values():
            v.pop("_y_eps", None)
            v.pop("_y_bud", None)

        # View 2: Amortized incremental 12-visit screening overhead (+12/H day-eq/site/yr added directly into denominator)
        am_simp_clk = simulate_protocol(24.0, "empirical_country_clock", u_clk, k_sonde=k_h, sonde_strategy="simple_history_freq_mindo", sonde_frac=0.20, extra_amortized_budget_per_sy=am_scr, seed_offset=10)
        am_simp_fl = simulate_protocol(24.0, "first_light_sr_p30", 1.15, k_sonde=k_h, sonde_strategy="simple_history_freq_mindo", sonde_frac=0.20, extra_amortized_budget_per_sy=am_scr, seed_offset=10)
        am_comp_clk = simulate_protocol(24.0, "empirical_country_clock", u_clk, k_sonde=k_h, sonde_strategy="composite_finite_visit", sonde_frac=0.20, extra_amortized_budget_per_sy=am_scr, seed_offset=10)
        am_comp_fl = simulate_protocol(24.0, "first_light_sr_p30", 1.15, k_sonde=k_h, sonde_strategy="composite_finite_visit", sonde_frac=0.20, extra_amortized_budget_per_sy=am_scr, seed_offset=10)

        am_contrasts = {
            "simple_history_vs_random_clock_fixed_by_cr1": cr1_ratio_paired_diff(
                am_simp_clk["_sy_eps"], am_simp_clk["_sy_bud"], rnd_clk_h["_sy_eps"], rnd_clk_h["_sy_bud"], basin_year_sy
            ),
            "composite_vs_random_clock_fixed_by_cr1": cr1_ratio_paired_diff(
                am_comp_clk["_sy_eps"], am_comp_clk["_sy_bud"], rnd_clk_h["_sy_eps"], rnd_clk_h["_sy_bud"], basin_year_sy
            ),
            "composite_vs_simple_history_clock_fixed_by_cr1": cr1_ratio_paired_diff(
                am_comp_clk["_sy_eps"], am_comp_clk["_sy_bud"], am_simp_clk["_sy_eps"], am_simp_clk["_sy_bud"], basin_year_sy
            ),
        }

        def _strip(d: dict) -> dict:
            return {k: v for k, v in d.items() if not k.startswith("_")}

        lifecycle_results[h_key] = {
            "horizon_years": H,
            "k_sonde_dayeq_yr": k_h,
            "amortized_screening_dayeq_yr": am_scr,
            "cold_start_equal_budget_yr1_plus_steady": cs_map,
            "cold_start_contrasts": cs_contrasts,
            "amortized_incremental_screening": {
                "random_20pct_agency_clock": _strip(rnd_clk_h),
                "random_20pct_first_light": _strip(rnd_fl_h),
                "simple_history_20pct_agency_clock": _strip(am_simp_clk),
                "simple_history_20pct_first_light": _strip(am_simp_fl),
                "composite_20pct_agency_clock": _strip(am_comp_clk),
                "composite_20pct_first_light": _strip(am_comp_fl),
            },
            "amortized_contrasts": am_contrasts,
        }

    # Strip temporary arrays from runs before returning
    clean_runs = {rk: {k: v for k, v in rv.items() if not k.startswith("_")} for rk, rv in runs.items()}

    return {
        "cohort_label": cohort_label,
        "network": network,
        "n_eval_site_years": n_sy,
        "n_ge60_active_days": n_ge60,
        "n_partial_1_59_days": n_partial,
        "n_zero_day_dark": n_dark,
        "n_basins": len(np.unique(clusters_sy)),
        "n_basin_years": len(np.unique(basin_year_sy)),
        "mean_empirical_uptime_pct": mean_uptime_pct,
        "n_impaired_site_years": n_impaired_sy,
        "total_true_actionable_episodes": int(total_true_eps),
        "total_short_lt2h_episodes": int(total_short_eps),
        "total_adj_night_clusters": int(total_ncl),
        "data_freeze_table": freeze_table,
        "protocols": clean_runs,
        "factor_a_site_selection_contrasts": factor_a_contrasts,
        "factor_b_background_clock_contrasts": factor_b_contrasts,
        "vs_official_grab_clock_contrasts": vs_grab_clock,
        "unified_lifecycle_budgets": lifecycle_results,
    }


def main() -> None:
    V6_RES.mkdir(parents=True, exist_ok=True)
    V6_TBL.mkdir(parents=True, exist_ok=True)
    country_clocks = build_frozen_country_clocks()
    rng = np.random.default_rng(RNG_SEED)

    receipt: dict = {
        "version": "v6",
        "primary_outcome": "true contiguous cross-midnight actionable episodes (>=2 h continuous <5 mg/L) detected per 100 standardized daytime-visit-equivalents",
        "secondary_endpoints": [
            "impaired reach coverage (% of impaired site-years flagged >=1x)",
            "adjacent-night management clusters per 100 budget-equivalents",
            "episode miss rate (%) and sonde <2 h transient false-alarm rate (%)",
            "strategy-specific pre-nadir lead time (h) at 60-min and 120-min confirmation",
        ],
        "lifecycle_cost_model": LIFECYCLE_COST_MODEL,
        "data_version_freeze_audit": {
            "freeze_rule": "Observation-date freeze strictly <= 31 October of Year t-1 (decision date = 1 April of Year t).",
            "limitation_note": (
                "Public USGS STAC, WQP, and UK EA archives record observation timestamps and final approval status "
                "('A' Approved vs 'P' Provisional), but do not expose historical agency release/approval timestamps; "
                "accordingly, 2021-2024 U.S. and 2012-2025 English panels reflect observation-date freezes on approved values, "
                "while live 2026 USGS provisional ('P') records explicitly test unapproved operational telemetry."
            ),
        },
        "networks": {},
    }

    for net in ("USGS", "EA"):
        print(f"\nBuilding complete zero-exclusion site-year calendars for {net}...", flush=True)
        sy_map, site_info, _ = build_complete_site_year_records(net, thr=5.0)
        all_obs_sy = list(sy_map.values())
        min_eval_yr = 2022 if net == "USGS" else 2016
        max_eval_yr = 2024 if net == "USGS" else 2025

        # 1. STRICTLY EX-ANTE APRIL-1 ITT COHORT (PRIMARY):
        #    Station operated in Year t-1 (n_active_days >= 1 in t-1) AND was NOT permanently closed before April 1 of Year t!
        #    Retains EVERY <60-day partial AND 0-day completely dark station in Year t!
        itt_open_apr1_sy = []
        itt_all_prev_yr_sy = []
        cc_ge60_sy = []
        for (st, yr), rec in sorted(sy_map.items(), key=lambda kv: (kv[0][1], kv[0][0])):
            if not (min_eval_yr <= yr <= max_eval_yr):
                continue
            prev_rec = sy_map.get((st, yr - 1))
            active_prev = prev_rec is not None and prev_rec["n_active_days"] >= 1
            if not active_prev:
                # For complete-case sensitivity, match v5 rule: yr > first_obs_yr and n_active_days >= 60
                if yr > site_info[st]["first_obs_yr"] and rec["n_active_days"] >= 60:
                    cc_ge60_sy.append(rec)
                continue
            itt_all_prev_yr_sy.append(rec)
            dc = site_info[st]["date_closed"]
            open_on_apr1 = (dc == "") or (dc >= f"{yr}-04-01")
            if open_on_apr1:
                itt_open_apr1_sy.append(rec)
            if rec["n_active_days"] >= 60:
                cc_ge60_sy.append(rec)

        print(
            f"  {net} April-1 ITT (open on Apr 1): {len(itt_open_apr1_sy)} SY "
            f"(>=60d={sum(s['n_active_days']>=60 for s in itt_open_apr1_sy)}, "
            f"partial={sum(1<=s['n_active_days']<60 for s in itt_open_apr1_sy)}, "
            f"0d-dark={sum(s['n_active_days']==0 for s in itt_open_apr1_sy)})",
            flush=True,
        )
        print(
            f"  {net} Strict ITT (all prev-yr active, ignoring pre-Apr1 closure): {len(itt_all_prev_yr_sy)} SY "
            f"(0d-dark={sum(s['n_active_days']==0 for s in itt_all_prev_yr_sy)})",
            flush=True,
        )
        print(f"  {net} Complete-case (>=60d v5 sensitivity): {len(cc_ge60_sy)} SY", flush=True)

        res_itt = evaluate_cohort(all_obs_sy, itt_open_apr1_sy, "April-1 ITT (Primary)", net, country_clocks, rng)
        res_strict_itt = evaluate_cohort(all_obs_sy, itt_all_prev_yr_sy, "All-Prev-Yr ITT (Sensitivity)", net, country_clocks, rng)
        res_cc = evaluate_cohort(all_obs_sy, cc_ge60_sy, "Complete-Case >=60d (Sensitivity)", net, country_clocks, rng)

        receipt["networks"][net] = {
            "primary_april1_itt": res_itt,
            "sensitivity_all_prev_yr_itt": res_strict_itt,
            "sensitivity_complete_case_ge60d": res_cc,
        }

        # Print crisp summary of 4x2 factorial + lifecycle budget for primary April-1 ITT!
        print(f"\n=== {net} PRIMARY APRIL-1 ITT ({res_itt['n_eval_site_years']} SY; {res_itt['n_partial_1_59_days']} partial, {res_itt['n_zero_day_dark']} 0-day dark) ===")
        p = res_itt["protocols"]
        for k in (
            "grab_agency_clock", "grab_first_light", "grab_predawn_1p75",
            "hyb20_random_sonde__agency_clock", "hyb20_random_sonde__first_light",
            "hyb20_simple_history_freq_mindo__agency_clock", "hyb20_simple_history_freq_mindo__first_light",
            "hyb20_composite_finite_visit__agency_clock", "hyb20_composite_finite_visit__first_light",
            "hyb20_dense_prior_daytime__agency_clock", "hyb20_oracle_hindsight__agency_clock",
        ):
            r = p[k]
            ld60 = r["strategy_specific_lead"]["60"]["median_lead_nadir_hr"]
            ld120 = r["strategy_specific_lead"]["120"]["median_lead_nadir_hr"]
            print(
                f"  {k:46s}: {r['true_episodes_per_100_dayeq']:5.2f} ep/100eq | cov={r['impaired_reach_coverage_pct']:5.1f}% | "
                f"miss={r['episode_miss_rate_pct']:5.1f}% | lead60/120={ld60:+.2f}/{ld120:+.2f}h"
            )
        print("  --- FACTOR A (Pure Sonde Targeting, Holding Agency Clock FIXED) ---")
        for cname, cval in res_itt["factor_a_site_selection_contrasts"]["fixed_agency_clock"].items():
            by = cval["primary_ep_basin_year_cr1"]
            ba = cval["primary_ep_basin_cr1"]
            print(f"    {cname:30s}: Δ={by['diff']:+6.2f} | BY CI [{by['ci95'][0]:+6.2f}, {by['ci95'][1]:+6.2f}] | Basin CI [{ba['ci95'][0]:+6.2f}, {ba['ci95'][1]:+6.2f}]")
        print("  --- FACTOR B (Pure Background Clock: First-Light minus Agency Clock, Holding Sites FIXED) ---")
        for cname, cval in res_itt["factor_b_background_clock_contrasts"].items():
            by = cval["primary_ep_basin_year_cr1"]
            ba = cval["primary_ep_basin_cr1"]
            cv = cval["impaired_cov_basin_year_cr1"]
            print(f"    {cname:30s}: Δep={by['diff']:+5.2f} BY[{by['ci95'][0]:+5.2f},{by['ci95'][1]:+5.2f}] Basin[{ba['ci95'][0]:+5.2f},{ba['ci95'][1]:+5.2f}] | Δcov={cv['diff']:+5.2f}pp [{cv['ci95'][0]:+5.2f},{cv['ci95'][1]:+5.2f}]")
        print("  --- UNIFIED LIFECYCLE BUDGET (Cold-Start H=3 & H=5) ---")
        for hk in ("H3", "H5"):
            lc = res_itt["unified_lifecycle_budgets"][hk]
            cs = lc["cold_start_equal_budget_yr1_plus_steady"]
            c_sr = lc["cold_start_contrasts"]["simple_history_vs_random_clock_fixed_by_cr1"]
            c_cs = lc["cold_start_contrasts"]["composite_vs_simple_history_clock_fixed_by_cr1"]
            print(
                f"    {hk} (K={lc['k_sonde_dayeq_yr']:.0f}): GrabClk={cs['grab_agency_clock']['true_ep_per_100_eq']:.2f} | "
                f"Rnd20={cs['random_20pct_agency_clock']['true_ep_per_100_eq']:.2f} | "
                f"SimpHist20={cs['simple_history_20pct_agency_clock']['true_ep_per_100_eq']:.2f} (vsRnd {c_sr['diff']:+.2f} [{c_sr['ci95'][0]:+.2f},{c_sr['ci95'][1]:+.2f}]) | "
                f"Comp20={cs['composite_20pct_agency_clock']['true_ep_per_100_eq']:.2f} (vsSimp {c_cs['diff']:+.2f} [{c_cs['ci95'][0]:+.2f},{c_cs['ci95'][1]:+.2f}])"
            )

    out_p = V6_RES / "02_factorial_itt_lifecycle.json"
    out_p.write_text(json.dumps(receipt, indent=2, allow_nan=True) + "\n", encoding="utf-8")
    print(f"\n[DONE] Saved v6 4x2 factorial + April-1 ITT + lifecycle budget receipt -> {out_p}", flush=True)


if __name__ == "__main__":
    main()
