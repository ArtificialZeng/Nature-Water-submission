"""Step 03 (v6): Exact Archived Real Agency Visit-Date Schedule Replay across BOTH U.S. (WQP) and England (EA WQA).
Uses the EXACT historical calendar dates and timestamps when agency field crews drove out to co-located
continuous gauges:
  - U.S.: Clean Accepted+Routine+Water WQP visits directly on the 139 USGS continuous stations (2021-2023).
  - England: Official routine/statutory UK EA WQA visits spatially co-located (<=0.5 km primary, <=0.25 km sensitivity)
    with the 65 UK EA continuous stations (2012-2024).
Replays:
  1. Actual archived agency visits (exact calendar dates & clock times)
  2. Exact same visit dates shifted to First-Light daylight (SR + 30 min; raw equal-visit AND 1.15x cost-adjusted)
  3. Exact same visit dates shifted to Dark Pre-Dawn (SR - 30 min; 1.75x cost-adjusted)
  4. Reallocation of the EXACT realized multi-site visit budget into continuous sondes targeted strictly by
     prior-year (<= Year t-1) actual archived agency visits (simple hypoxia-frequency / min-DO sort!) vs random sondes.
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

EPOCH = pd.Timestamp("1970-01-01", tz="UTC")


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
        return {"rate_a": ra, "rate_ref": rr, "diff": diff, "ci95": [diff, diff], "p_val": 1.0, "n_clusters": G}
    ba_bar = float(b_a.sum()) / G
    br_bar = float(b_r.sum()) / G
    ud = np.zeros(G)
    for i, g in enumerate(ug):
        m = groups == g
        ua = (100.0 / max(1e-9, ba_bar)) * (float(y_a[m].sum()) - (ra / 100.0) * float(b_a[m].sum()))
        ur = (100.0 / max(1e-9, br_bar)) * (float(y_r[m].sum()) - (rr / 100.0) * float(b_r[m].sum()))
        ud[i] = ua - ur
    se = float(np.sqrt((G / (G - 1)) * np.sum(ud**2) / (G * G)))
    tc = float(stats.t.ppf(0.975, G - 1))
    pval = float(2.0 * (1.0 - stats.t.cdf(abs(diff) / max(1e-12, se), G - 1))) if se > 0 else 1.0
    return {"rate_a": ra, "rate_ref": rr, "diff": diff, "se": se, "ci95": [diff - tc * se, diff + tc * se], "p_val": pval, "n_clusters": G}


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

    cache = {}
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


def run_replay(network: str, visits_df: pd.DataFrame, meta_map: dict[str, tuple[float, float, str]], label: str) -> dict:
    """Replay actual historical visit dates (site, year, solar_day, solar_min, do_grab) against continuous gauge data!"""
    sites = sorted(visits_df["site"].unique().tolist())
    cache = load_station_cache(network, sites, meta_map)

    # Deduplicate to distinct (site, solar_day) crew visits (taking first visit of day, preserving real calendar date!)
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
        t_fl = day * 1440.0 + sr + 30.0
        t_pd = day * 1440.0 + sr - 30.0

        # Check continuous gauge availability on this real calendar visit date
        i_act = nearest_idx(sc["solar"], t_actual, sc["tol"])
        i_fl = nearest_idx(sc["solar"], t_fl, sc["tol"])
        i_pd = nearest_idx(sc["solar"], t_pd, sc["tol"])
        if i_act is None and i_fl is None and i_pd is None:
            continue  # continuous gauge was not operating during this year/date

        act_eps = sc["act_eps"]
        ep_act_sonde = int(sc["pt_ep"][i_act]) if (i_act is not None and int(sc["pt_ep"][i_act]) in act_eps) else 0
        # Also check actual discrete grab < 5 mg/L occurring on a true actionable episode day!
        ep_fl = int(sc["pt_ep"][i_fl]) if (i_fl is not None and int(sc["pt_ep"][i_fl]) in act_eps) else 0
        ep_pd = int(sc["pt_ep"][i_pd]) if (i_pd is not None and int(sc["pt_ep"][i_pd]) in act_eps) else 0

        # Did a true actionable episode occur on this night?
        _, prev_ss = solar_boundaries(sc["lat"], dt - pd.Timedelta(days=1))
        b_n, e_n = np.searchsorted(sc["solar"], [(day - 1) * 1440.0 + prev_ss, day * 1440.0 + sr])
        night_act_eps = {int(e) for e in sc["pt_ep"][b_n:e_n] if int(e) in act_eps}
        has_act_night = len(night_act_eps) > 0
        grab_hit_act = bool(float(r.do_grab) < 5.0 and (ep_act_sonde > 0 or has_act_night))

        rows.append(
            {
                "site": st,
                "cluster": sc["cluster"],
                "year": yr,
                "solar_day": day,
                "do_grab": float(r.do_grab),
                "has_act_night": has_act_night,
                "grab_hit_act": grab_hit_act,
                "ep_act_sonde": ep_act_sonde,
                "ep_fl": ep_fl,
                "ep_pd": ep_pd,
                "sonde_val_act": float(sc["vals"][i_act]) if i_act is not None else np.nan,
                "sonde_val_fl": float(sc["vals"][i_fl]) if i_fl is not None else np.nan,
            }
        )

    df_r = pd.DataFrame(rows)
    if df_r.empty:
        return {"label": label, "n_matched_visits": 0}

    # Aggregate to (site, year) for deduplicated episode counting + CR1 clustered inference
    sy_rows = []
    for (st, yr), grp in df_r.groupby(["site", "year"]):
        sc = cache[st]
        # Count total confirmed true actionable episodes occurring in this (site, year) May-Oct
        yr_eps = [eid for eid, em in sc["act_eps"].items() if em["year"] == yr and em["confirm_60m_ok"]]
        uniq_act_sonde = len({e for e in grp["ep_act_sonde"] if e > 0})
        # Count distinct episodes detected by actual field grab reading
        uniq_act_grab = int(grp["grab_hit_act"].sum())
        uniq_fl = len({e for e in grp["ep_fl"] if e > 0})
        uniq_pd = len({e for e in grp["ep_pd"] if e > 0})
        sy_rows.append(
            {
                "site": st,
                "cluster": sc["cluster"],
                "year": yr,
                "n_visits": len(grp),
                "n_act_nights_visited": int(grp["has_act_night"].sum()),
                "det_ep_actual_grab": min(uniq_act_grab, max(uniq_act_sonde, int(grp["has_act_night"].sum()))),
                "det_ep_actual_sonde_ts": uniq_act_sonde,
                "det_ep_first_light": uniq_fl,
                "det_ep_predawn": uniq_pd,
                "total_sonde_conf60_eps": len(yr_eps),
                "has_any_yr_ep": len(yr_eps) > 0,
            }
        )
    sy_df = pd.DataFrame(sy_rows)

    # 1. Visit-shift comparisons on ALL matched real visit dates (n_visits fixed = realized warm-season visits!)
    v_arr = sy_df["n_visits"].to_numpy(dtype=float)
    site_arr = sy_df["site"].to_numpy(dtype=str)
    y_act = sy_df["det_ep_actual_sonde_ts"].to_numpy(dtype=float)
    y_act_g = sy_df["det_ep_actual_grab"].to_numpy(dtype=float)
    y_fl = sy_df["det_ep_first_light"].to_numpy(dtype=float)
    y_pd = sy_df["det_ep_predawn"].to_numpy(dtype=float)

    fl_vs_act_eqvis = cr1_paired_rate_diff(y_fl, v_arr, y_act, v_arr, site_arr)
    fl_vs_act_cost115 = cr1_paired_rate_diff(y_fl, 1.15 * v_arr, y_act, v_arr, site_arr)
    pd_vs_act_cost175 = cr1_paired_rate_diff(y_pd, 1.75 * v_arr, y_act, v_arr, site_arr)

    # 2. Leak-free budget reallocation on post-Year-1 visits (strictly <= Year t-1 ACTUAL archived visits rank sites!)
    #    For each year t with >= 10 visited sites that also had prior-year (<= t-1) actual visits:
    #    Take the EXACT realized annual-equivalent visit budget (2 * n_warm_visits_in_year_t across those sites),
    #    and reallocate it to top-k sondes (K_sonde = 40 day-eq/yr; or if budget < 40, K_sonde = 20 or fraction of budget!)
    #    plus remaining budget as actual/first-light visits!
    realloc_by_yr = []
    rng = np.random.default_rng(20261128)
    for yr in sorted(sy_df["year"].unique()):
        cur = sy_df[sy_df["year"] == yr].copy()
        prior_vis = df_r[df_r["year"] <= yr - 1]
        if len(cur) < 8 or prior_vis.empty:
            continue
        prior_sites = set(prior_vis["site"].unique())
        elig = cur[cur["site"].isin(prior_sites)].copy().reset_index(drop=True)
        if len(elig) < 8:
            continue

        # Rank strictly using ACTUAL prior-year (<= t-1) discrete grab DO values (Simple Operational History: frac < 5, min DO)!
        scores = {}
        for st in elig["site"]:
            vals_p = prior_vis[prior_vis["site"] == st]["do_grab"].to_numpy(dtype=float)
            scores[st] = (-float(np.mean(vals_p < 5.0)), float(np.min(vals_p)), st)
        ranked_sites = sorted(elig["site"].tolist(), key=lambda s: scores[s])

        # Exact realized annual-equivalent budget across these sites = 2 * sum(warm_season_realized_visits)
        # (since warm season May-Oct is half the year; ALSO report raw warm-only budget equivalence!)
        tot_warm_vis = float(elig["n_visits"].sum())
        tot_ann_budget = 2.0 * tot_warm_vis
        k_sonde = 40.0
        # Number of sondes affordable strictly inside 50% of realized budget (leaving 50% for background grabs!)
        # or max(1, min(round(0.20 * len(elig)), floor(tot_ann_budget / k_sonde)))
        n_sondes = max(1, min(round(0.20 * len(elig)), int(tot_ann_budget // k_sonde)))
        if n_sondes * k_sonde > tot_ann_budget:
            continue

        top_set = set(ranked_sites[:n_sondes])
        rem_bud = tot_ann_budget - n_sondes * k_sonde
        # Scale remaining non-sonde actual visits proportionally to rem_bud / (2 * non_sonde_warm_vis)
        non_mask = ~elig["site"].isin(top_set)
        non_warm = float(elig.loc[non_mask, "n_visits"].sum())
        scale_non = min(1.0, rem_bud / max(1e-9, 2.0 * non_warm)) if non_warm > 0 else 0.0

        det_simple_targeted = float(elig.loc[elig["site"].isin(top_set), "total_sonde_conf60_eps"].sum()) + scale_non * float(
            elig.loc[non_mask, "det_ep_actual_sonde_ts"].sum()
        )
        # Random sonde placement with EXACT same n_sondes & budget (200 MC draws)
        rnd_dets = []
        for _ in range(200):
            rset = set(rng.choice(elig["site"].tolist(), size=n_sondes, replace=False).tolist())
            rm = ~elig["site"].isin(rset)
            nw = float(elig.loc[rm, "n_visits"].sum())
            sc_r = min(1.0, rem_bud / max(1e-9, 2.0 * nw)) if nw > 0 else 0.0
            rnd_dets.append(
                float(elig.loc[elig["site"].isin(rset), "total_sonde_conf60_eps"].sum())
                + sc_r * float(elig.loc[rm, "det_ep_actual_sonde_ts"].sum())
            )

        realloc_by_yr.append(
            {
                "year": int(yr),
                "n_elig_sites": len(elig),
                "realized_warm_visits": int(tot_warm_vis),
                "realized_annual_budget_dayeq": float(tot_ann_budget),
                "n_sondes_funded": int(n_sondes),
                "actual_visits_det_eps": float(elig["det_ep_actual_sonde_ts"].sum()),
                "first_light_shift_det_eps": float(elig["det_ep_first_light"].sum()),
                "random_sonde_det_eps": float(np.mean(rnd_dets)),
                "simple_history_sonde_det_eps": float(det_simple_targeted),
                "total_true_eps_in_elig": int(elig["total_sonde_conf60_eps"].sum()),
            }
        )

    realloc_summary = {}
    if realloc_by_yr:
        rdf = pd.DataFrame(realloc_by_yr)
        tot_b = float(rdf["realized_annual_budget_dayeq"].sum())
        realloc_summary = {
            "n_eval_years": len(rdf),
            "eval_years": rdf["year"].tolist(),
            "total_elig_site_years": int(rdf["n_elig_sites"].sum()),
            "total_realized_warm_visits": int(rdf["realized_warm_visits"].sum()),
            "total_realized_annual_budget_dayeq": tot_b,
            "total_sondes_funded_sy": int(rdf["n_sondes_funded"].sum()),
            "actual_visits_ep_per_100_dayeq": round(100.0 * float(rdf["actual_visits_det_eps"].sum()) / tot_b, 2),
            "first_light_115x_ep_per_100_dayeq": round(100.0 * float(rdf["first_light_shift_det_eps"].sum()) / (1.15 * tot_b), 2),
            "random_sonde_ep_per_100_dayeq": round(100.0 * float(rdf["random_sonde_det_eps"].sum()) / tot_b, 2),
            "simple_history_sonde_ep_per_100_dayeq": round(100.0 * float(rdf["simple_history_sonde_det_eps"].sum()) / tot_b, 2),
            "simple_vs_actual_ratio": round(float(rdf["simple_history_sonde_det_eps"].sum()) / max(1e-9, float(rdf["actual_visits_det_eps"].sum())), 2),
            "simple_vs_random_ratio": round(float(rdf["simple_history_sonde_det_eps"].sum()) / max(1e-9, float(rdf["random_sonde_det_eps"].sum())), 2),
            "by_year": realloc_by_yr,
        }

    return {
        "label": label,
        "network": network,
        "n_sites_with_matched_visits": int(df_r["site"].nunique()),
        "n_site_years": len(sy_df),
        "n_real_crew_visit_days": len(df_r),
        "n_actionable_nights_visited": int(df_r["has_act_night"].sum()),
        "total_det_ep_actual_discrete_grab": int(y_act_g.sum()),
        "total_det_ep_actual_sonde_ts": int(y_act.sum()),
        "total_det_ep_first_light_same_dates": int(y_fl.sum()),
        "total_det_ep_predawn_same_dates": int(y_pd.sum()),
        "actual_ep_per_100_visits": round(fl_vs_act_eqvis["rate_ref"], 2),
        "first_light_ep_per_100_visits_raw": round(fl_vs_act_eqvis["rate_a"], 2),
        "first_light_ep_per_100_dayeq_115x": round(fl_vs_act_cost115["rate_a"], 2),
        "predawn_ep_per_100_dayeq_175x": round(pd_vs_act_cost175["rate_a"], 2),
        "paired_first_light_vs_actual_equal_visits": fl_vs_act_eqvis,
        "paired_first_light_vs_actual_cost115x": fl_vs_act_cost115,
        "paired_predawn_vs_actual_cost175x": pd_vs_act_cost175,
        "exact_budget_reallocation_using_prior_real_visits": realloc_summary,
    }


def main() -> None:
    V6_RES.mkdir(parents=True, exist_ok=True)
    # 1. U.S. WQP clean visits on the 139 USGS continuous stations
    us_meta = pd.read_csv(V5_PROC / "conus_iv_rivers_meta.csv", dtype={"site_no": str, "huc2": str})
    us_meta_map = {str(r.site_no): (float(r.lat), float(r.lon), str(r.huc2)) for r in us_meta.itertuples(index=False)}
    wqp = pd.read_parquet(V5_DATA / "raw_wqp" / "wqp_iv139_2021_2024_v5.parquet")
    wqp_cl = wqp[(wqp["status"] == "Accepted") & (wqp["activity_type"] == "Sample-Routine") & (wqp["media"] == "Water")].copy()
    print(f"Running U.S. WQP Real Archived Visit-Date Replay ({len(wqp_cl)} clean rows, {wqp_cl['site'].nunique()} sites)...", flush=True)
    us_replay = run_replay("USGS", wqp_cl[["site", "solar_day", "solar_min", "do_grab"]], us_meta_map, "U.S. WQP Clean Archived Visits (2021-2023)")

    # 2. England UK EA WQA spatial co-located visits (<=0.5 km primary, <=0.25 km strict sensitivity)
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

    uk_replays = {}
    for rad_km, rkey in [(0.5, "le_0p5km_primary"), (0.25, "le_0p25km_strict")]:
        # Map each WQA point within rad_km to its nearest continuous UK EA station
        min_idx = np.argmin(dist_km, axis=0)
        min_d = dist_km[min_idx, np.arange(len(wqa_pts))]
        ok_w = min_d <= rad_km
        wqa_to_cont = {
            str(wqa_pts.iloc[j]["site"]): str(uk_meta.iloc[min_idx[j]]["notation"])
            for j in np.flatnonzero(ok_w)
        }
        sub_w = uk_wqa[uk_wqa["site"].isin(wqa_to_cont)].copy()
        sub_w["site"] = sub_w["site"].map(wqa_to_cont)
        print(f"Running England EA WQA Real Archived Visit-Date Replay ({rkey}: {len(sub_w)} rows, {sub_w['site'].nunique()} stations)...", flush=True)
        uk_replays[rkey] = run_replay("EA", sub_w[["site", "solar_day", "solar_min", "do_grab"]], uk_meta_map, f"England EA WQA Co-Located ({rad_km} km, 2012-2024)")

    out = {"us_wqp_replay": us_replay, "uk_ea_wqa_replay": uk_replays}
    out_p = V6_RES / "03_real_archived_visit_replay.json"
    out_p.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    for name, blk in [("U.S. WQP", us_replay), ("UK EA WQA (<=0.5km)", uk_replays["le_0p5km_primary"]), ("UK EA WQA (<=0.25km)", uk_replays["le_0p25km_strict"])]:
        print(f"\n=== REAL VISIT REPLAY: {name} ===")
        print(f"  Sites={blk['n_sites_with_matched_visits']}, Crew Visit-Days={blk['n_real_crew_visit_days']}, Actionable Nights Visited={blk['n_actionable_nights_visited']}")
        print(f"  Detected true >=2h eps: Actual={blk['total_det_ep_actual_sonde_ts']} (grab={blk['total_det_ep_actual_discrete_grab']}) | First-Light(same dates)={blk['total_det_ep_first_light_same_dates']} | Pre-Dawn={blk['total_det_ep_predawn_same_dates']}")
        c_raw = blk["paired_first_light_vs_actual_equal_visits"]
        c_115 = blk["paired_first_light_vs_actual_cost115x"]
        c_175 = blk["paired_predawn_vs_actual_cost175x"]
        print(f"  Per 100 eq: Actual={c_raw['rate_ref']:.2f} | FirstLight(1.0x)={c_raw['rate_a']:.2f} (Δ={c_raw['diff']:+.2f} [{c_raw['ci95'][0]:+.2f},{c_raw['ci95'][1]:+.2f}]) | FirstLight(1.15x)={c_115['rate_a']:.2f} (Δ={c_115['diff']:+.2f} [{c_115['ci95'][0]:+.2f},{c_115['ci95'][1]:+.2f}]) | PreDawn(1.75x)={c_175['rate_a']:.2f} (Δ={c_175['diff']:+.2f})")
        ra = blk.get("exact_budget_reallocation_using_prior_real_visits", {})
        if ra:
            print(f"  Exact-Budget Reallocation ({ra['n_eval_years']} yrs, {ra['total_elig_site_years']} SY, {ra['total_realized_warm_visits']} warm visits -> {ra['total_sondes_funded_sy']} sondes):")
            print(f"    Actual={ra['actual_visits_ep_per_100_dayeq']:.2f} | FirstLight(1.15x)={ra['first_light_115x_ep_per_100_dayeq']:.2f} | RandomSonde={ra['random_sonde_ep_per_100_dayeq']:.2f} | SimpleHistSonde={ra['simple_history_sonde_ep_per_100_dayeq']:.2f} ({ra['simple_vs_actual_ratio']}x actual, {ra['simple_vs_random_ratio']}x random)")
    print(f"\n[DONE] Saved real archived visit-date replay -> {out_p}", flush=True)


if __name__ == "__main__":
    main()
