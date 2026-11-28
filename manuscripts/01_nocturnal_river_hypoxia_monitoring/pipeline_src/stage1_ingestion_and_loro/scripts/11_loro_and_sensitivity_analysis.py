"""Step 11 (v5): Primary Leave-One-Reading-Out (LORO) nocturnal detection analysis, sensor-tolerance
and persistence sensitivity, out-of-sample site/region holdout validation, coverage/attrition
audit, native cadence downsampling (15/30/60-min) + fault injection nadir-drift quantification,
true contiguous cross-midnight episode tracking, three-population duration & deduplicated
Kaplan-Meier analysis with missingness bounds and site-clustered bootstrap CIs, telemetry
confirmation-delay (30/60/120 min) short-event FA/miss audit, and strict metadata-filtered WQP +
official UK Environment Agency WQA grab-clock audits.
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
THRESHOLDS = (5.0, 4.0, 3.0, 2.0)

# Relative-to-sunrise offsets (minutes) for out-of-sample optimal timing search
SR_OFFSETS_MIN = (-180, -120, -90, -60, -30, 0, 30, 60, 120)
# Fixed local mean solar hours (minutes from midnight)
FIXED_SOLAR_MIN = {
    "midnight": 0.0,
    "dawn05": 300.0,
    "morning07": 420.0,
    "morning08": 480.0,
    "overpass": 630.0,    # 10:30 LMST
    "midday12": 720.0,    # 12:00 LMST
    "afternoon": 870.0,   # 14:30 LMST
    "latepm16": 960.0,    # 16:00 LMST
    "evening20": 1200.0,  # 20:00 LMST
}

CONFIRM_DELAYS_MIN = (30, 60, 120)

# WQP collection methods strongly associated with single-point continuous-probe / autosampler / pump check readouts
SHARED_POINT_METHODS = {
    "Point sample",
    "Peristaltic pump",
    "Other",
    "USGS",
    "",
}
SHARED_POINT_EQUIP = {
    "Sampler, point, automatic",
    "Unknown",
    "",
}


def solar_boundaries(lat: float, date: pd.Timestamp) -> tuple[float, float]:
    """Geometric sun-center sunrise and sunset in minutes of local mean solar time (Iqbal 1983)."""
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


def read_candidates(network: str) -> pd.DataFrame:
    if network == "USGS":
        frame = pd.read_csv(PROC / "conus_iv_rivers_meta.csv", dtype={"site_no": str, "huc2": str})
        return frame.rename(columns={"site_no": "site", "huc2": "cluster"})
    frame = pd.read_csv(PROC / "uk_ea_clean_rivers_results.csv", usecols=["notation", "lat", "lon"], dtype={"notation": str})
    frame = frame.rename(columns={"notation": "site"})
    frame["cluster"] = np.floor(frame["lat"]).astype(int).astype(str) + ":" + np.floor(frame["lon"]).astype(int).astype(str)
    return frame


def read_station_utc(network: str, site: str) -> tuple[pd.DatetimeIndex, np.ndarray]:
    if network == "USGS":
        raw = pd.read_parquet(DATA / "raw_usgs_stac" / f"{site}.parquet")
        ts = pd.DatetimeIndex(pd.to_datetime(raw["time"], utc=True))
    else:
        raw = pd.read_parquet(DATA / "raw_uk_ea" / f"uk_{site}.parquet", columns=["do"])
        ts = pd.DatetimeIndex(pd.to_datetime(raw.index, utc=True))
    vals = raw["do"].to_numpy(dtype=float)
    valid = np.isfinite(vals)
    if not ts.is_monotonic_increasing or ts.has_duplicates:
        raise ValueError(f"Unsorted or duplicate timestamps: {network} {site}")
    return ts[valid], vals[valid]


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


def extract_station_true_episodes(
    network: str,
    site: str,
    cluster: str,
    solar: np.ndarray,
    values: np.ndarray,
    step: int,
    max_gap: float,
    thr: float,
    geometry: dict[int, tuple[float, float]],
) -> tuple[np.ndarray, list[dict]]:
    """Scan the full continuous UTC/solar series to partition EVERY unbroken contiguous < thr
    episode (breaking only at DO >= thr or data gaps > max_gap).
    Returns:
      point_ep_id: integer array (len(values)) with 1..M episode IDs on low points, 0 otherwise
      ep_records: list of dicts for all episodes touching May-Oct warm season
    """
    n = len(values)
    point_ep_id = np.zeros(n, dtype=int)
    low = values < thr
    if not low.any():
        return point_ep_id, []

    k = int(thr)
    # Find runs of low == True, then split any run on internal gap > max_gap
    edges = np.flatnonzero(np.diff(np.r_[False, low, False]))
    starts, ends = edges[::2], edges[1::2]

    ep_records: list[dict] = []
    ep_counter = 0

    for s_raw, e_raw in zip(starts, ends, strict=True):
        if e_raw - s_raw > 1:
            breaks = np.flatnonzero(np.diff(solar[s_raw:e_raw]) > max_gap + 1e-6)
            sub_starts = np.r_[s_raw, s_raw + breaks + 1]
            sub_ends = np.r_[s_raw + breaks + 1, e_raw]
        else:
            sub_starts = np.array([s_raw])
            sub_ends = np.array([e_raw])

        for g_s, g_e_excl in zip(sub_starts, sub_ends, strict=True):
            g_s = int(g_s)
            g_e = int(g_e_excl - 1)
            ep_counter += 1
            point_ep_id[g_s : g_e + 1] = ep_counter

            t_start = float(solar[g_s])
            t_last_low = float(solar[g_e])
            start_day = int(np.floor(t_start / 1440.0))
            end_day = int(np.floor(t_last_low / 1440.0))
            d_start = pd.Timestamp(start_day, unit="D")
            d_end = pd.Timestamp(end_day, unit="D")

            # Keep episodes overlapping warm season (May-Oct)
            if not (5 <= d_start.month <= 10 or 5 <= d_end.month <= 10):
                continue

            hit_left_gap = bool(g_s == 0 or (solar[g_s] - solar[g_s - 1] > max_gap + 1e-6))
            hit_right_gap = bool(g_e == n - 1 or (solar[g_e + 1] - solar[g_e] > max_gap + 1e-6))
            full_closed = bool(not hit_left_gap and not hit_right_gap)

            span_min = t_last_low - t_start
            dur_lower_hr = float(span_min / 60.0)
            est_min = span_min + (0.5 * step if not hit_left_gap else 0.0) + (0.5 * step if not hit_right_gap else 0.0)
            dur_mid_hr = float(est_min / 60.0)

            # Missingness upper bound: if boundary hits a gap within the SAME warm season (same year May-Oct),
            # assume hypoxia persisted across the entire gap to the adjacent valid observation!
            t_lo_bound = t_start
            if g_s > 0:
                prev_d = pd.Timestamp(int(np.floor(solar[g_s - 1] / 1440.0)), unit="D")
                if not hit_left_gap or (prev_d.year == d_start.year and 5 <= prev_d.month <= 10):
                    t_lo_bound = float(solar[g_s - 1])
            t_hi_bound = t_last_low
            if g_e + 1 < n:
                next_d = pd.Timestamp(int(np.floor(solar[g_e + 1] / 1440.0)), unit="D")
                if not hit_right_gap or (next_d.year == d_end.year and 5 <= next_d.month <= 10):
                    t_hi_bound = float(solar[g_e + 1])
            dur_gap_upper_hr = float(max(dur_mid_hr, (t_hi_bound - t_lo_bound) / 60.0))

            ep_vals = values[g_s : g_e + 1]
            ep_times = solar[g_s : g_e + 1]
            nadir_local = int(np.argmin(ep_vals))
            t_nadir = float(ep_times[nadir_local])
            t_end_rec = float(solar[g_e + 1]) if (not hit_right_gap and g_e + 1 < n) else t_last_low

            # Check if onset occurred inside astronomical darkness
            onset_in_night = False
            for cand_day in (start_day, start_day + 1):
                if cand_day in geometry and (cand_day - 1) in geometry:
                    n_s = (cand_day - 1) * 1440.0 + geometry[cand_day - 1][1]
                    n_e = cand_day * 1440.0 + geometry[cand_day][0]
                    if n_s <= t_start < n_e:
                        onset_in_night = True
                        break

            n_low_obs = int(g_e - g_s + 1)
            act_2h = bool(n_low_obs >= 2 and est_min >= 120.0 - 1e-6)
            act_4h = bool(n_low_obs >= 2 and est_min >= 240.0 - 1e-6)

            rec: dict = {
                "ep_uid": f"{network}_{site}_t{k}_{ep_counter}",
                "ep_id": ep_counter,
                "network": network,
                "site": site,
                "cluster": cluster,
                "threshold": k,
                "year": int(d_start.year),
                "month": int(d_start.month),
                "native_step_min": step,
                "start_day": start_day,
                "end_day": end_day,
                "start_solar_min": t_start,
                "nadir_solar_min": t_nadir,
                "end_solar_min": t_end_rec,
                "n_low_obs": n_low_obs,
                "min_do": float(ep_vals[nadir_local]),
                "hit_left_gap": hit_left_gap,
                "hit_right_gap": hit_right_gap,
                "full_closed": full_closed,
                "dur_lower_hr": dur_lower_hr,
                "dur_mid_hr": dur_mid_hr,
                "dur_gap_upper_hr": dur_gap_upper_hr,
                "onset_in_astro_night": onset_in_night,
                "actionable_2h": act_2h,
                "actionable_4h": act_4h,
                "is_episodic_lt24h": bool(act_2h and dur_mid_hr < 24.0),
                "touches_common_night": False,
                "n_common_nights_spanned": 0,
            }

            # Four telemetry timestamps & confirmation-delay checks directly on actual sensor grid (30/60/120 min)
            # t_first_low = t_start; t_first_telemetry = t_start + min(step, 15); t_confirm_D = first reading >= t_start + D
            # t_response_D = t_confirm_D + 60 min (1-h operational dispatch sensitivity)
            for d_min in CONFIRM_DELAYS_MIN:
                rel_t = ep_times - t_start
                hit_ix = np.flatnonzero(rel_t >= d_min - 1e-6)
                if len(hit_ix) > 0:
                    t_conf = float(ep_times[int(hit_ix[0])])
                    rec[f"confirm_{d_min}m_ok"] = True
                    rec[f"confirm_{d_min}m_solar_min"] = t_conf
                    rec[f"lead_nadir_{d_min}m_hr"] = float((t_nadir - t_conf) / 60.0)
                    rec[f"lead_end_{d_min}m_hr"] = float((t_end_rec - t_conf) / 60.0)
                    rec[f"pre_nadir_{d_min}m"] = bool(t_nadir > t_conf + 1e-6)
                    # Including 60-min operational response mobilization lag
                    rec[f"lead_nadir_resp60_{d_min}m_hr"] = float((t_nadir - (t_conf + 60.0)) / 60.0)
                    rec[f"pre_nadir_resp60_{d_min}m"] = bool(t_nadir > t_conf + 60.0 + 1e-6)
                else:
                    rec[f"confirm_{d_min}m_ok"] = False
                    rec[f"confirm_{d_min}m_solar_min"] = np.nan
                    rec[f"lead_nadir_{d_min}m_hr"] = np.nan
                    rec[f"lead_end_{d_min}m_hr"] = np.nan
                    rec[f"pre_nadir_{d_min}m"] = False
                    rec[f"lead_nadir_resp60_{d_min}m_hr"] = np.nan
                    rec[f"pre_nadir_resp60_{d_min}m"] = False

            ep_records.append(rec)

    return point_ep_id, ep_records


def analyze_night_episode(
    solar: np.ndarray,
    values: np.ndarray,
    begin: int,
    end: int,
    night_end: float,
    threshold: float,
    step: int,
    max_gap: float,
    predawn_idx: int,
    point_ep_id: np.ndarray | None = None,
    network: str = "",
    site: str = "",
) -> dict:
    """Analyze nocturnal run censoring inside darkness AND link to global contiguous episode ID."""
    n_times = solar[begin:end]
    n_vals = values[begin:end]
    low = n_vals < threshold
    k = int(threshold)
    res: dict = {
        "censor_status": "none",
        "night_dur_lo_hr": np.nan,
        "night_dur_hi_hr": np.nan,
        "night_km_obs_hr": np.nan,
        "night_km_event": 0,
        "onset_lo_hr_before_sr": np.nan,
        "onset_hi_hr_before_sr": np.nan,
        "full_dur_hr": np.nan,
        "full_closed": False,
        "ep_start_rel_sr_hr": np.nan,
        "ep_nadir_rel_sr_hr": np.nan,
        "ep_end_rel_sr_hr": np.nan,
        "true_ep_id": 0,
        "true_ep_uid": "",
        "loro_ref": False,
        "loro_pm30m_ref": False,
        "loro_persist2": False,
        "loro_persist30m": False,
        "actionable_2h": False,
        "actionable_4h": False,
    }

    local_pd = predawn_idx - begin
    other_mask = np.ones(len(n_vals), dtype=bool)
    if 0 <= local_pd < len(n_vals):
        other_mask[local_pd] = False
    other_vals = n_vals[other_mask]
    other_low = other_vals < threshold

    res["loro_ref"] = bool(other_low.any())
    far_mask = np.abs(n_times - solar[predawn_idx]) > 30.0 + 1e-6
    res["loro_pm30m_ref"] = bool((n_vals[far_mask] < threshold).any()) if far_mask.any() else False

    if res["loro_ref"]:
        edges_all = np.flatnonzero(np.diff(np.r_[False, low, False]))
        max_other_in_run = 0
        max_other_span_min = 0.0
        for s_i, e_i in zip(edges_all[::2], edges_all[1::2], strict=True):
            idx_range = np.arange(s_i, e_i)
            other_in_run = idx_range[idx_range != local_pd]
            max_other_in_run = max(max_other_in_run, len(other_in_run))
            if len(other_in_run) >= 2:
                span_m = float(n_times[other_in_run[-1]] - n_times[other_in_run[0]])
                max_other_span_min = max(max_other_span_min, span_m)
        res["loro_persist2"] = bool(max_other_in_run >= 2)
        res["loro_persist30m"] = bool(max_other_span_min >= 30.0 - 1e-6 or (step >= 30 and max_other_in_run >= 2))

    if not low.any():
        return res

    edges = np.flatnonzero(np.diff(np.r_[False, low, False]))
    starts, ends = edges[::2], edges[1::2]
    spans = n_times[ends - 1] - n_times[starts]
    longest = int(np.argmax(spans))
    s_l, e_l = int(starts[longest]), int(ends[longest])

    left_cens = s_l == 0
    right_cens = e_l == len(n_vals)
    if left_cens and right_cens:
        res["censor_status"] = "doubly_censored"
    elif left_cens:
        res["censor_status"] = "left_only"
    elif right_cens:
        res["censor_status"] = "right_only"
    else:
        res["censor_status"] = "both_closed"

    if not left_cens and not right_cens:
        res["night_dur_lo_hr"] = float(spans[longest] / 60.0)
        res["night_dur_hi_hr"] = float((n_times[e_l] - n_times[s_l - 1]) / 60.0)
        res["night_km_obs_hr"] = float((spans[longest] + step) / 60.0)
        res["night_km_event"] = 1
    elif not left_cens and right_cens:
        res["night_km_obs_hr"] = float((night_end - n_times[s_l] + 0.5 * step) / 60.0)
        res["night_km_event"] = 0

    first_low = int(starts[0])
    if first_low > 0:
        res["onset_lo_hr_before_sr"] = float((night_end - n_times[first_low]) / 60.0)
        res["onset_hi_hr_before_sr"] = float((night_end - n_times[first_low - 1]) / 60.0)

    g_s = begin + s_l
    g_e = begin + e_l - 1
    if point_ep_id is not None:
        ep_num = int(point_ep_id[g_s])
        res["true_ep_id"] = ep_num
        res["true_ep_uid"] = f"{network}_{site}_t{k}_{ep_num}" if ep_num > 0 else ""

    hit_left_gap = False
    while g_s > 0:
        if solar[g_s] - solar[g_s - 1] > max_gap + 1e-6:
            hit_left_gap = True
            break
        if values[g_s - 1] < threshold:
            g_s -= 1
        else:
            break
    if g_s == 0:
        hit_left_gap = True

    hit_right_gap = False
    while g_e + 1 < len(values):
        if solar[g_e + 1] - solar[g_e] > max_gap + 1e-6:
            hit_right_gap = True
            break
        if values[g_e + 1] < threshold:
            g_e += 1
        else:
            break
    if g_e == len(values) - 1:
        hit_right_gap = True

    full_span_min = float(solar[g_e] - solar[g_s])
    est_full_min = full_span_min + (0.5 * step if not hit_left_gap else 0.0) + (0.5 * step if not hit_right_gap else 0.0)
    res["full_dur_hr"] = float(est_full_min / 60.0)
    res["full_closed"] = bool(not hit_left_gap and not hit_right_gap)

    ep_vals = values[g_s : g_e + 1]
    ep_times = solar[g_s : g_e + 1]
    nadir_local = int(np.argmin(ep_vals))
    res["ep_start_rel_sr_hr"] = float((ep_times[0] - night_end) / 60.0)
    res["ep_nadir_rel_sr_hr"] = float((ep_times[nadir_local] - night_end) / 60.0)
    end_time_min = solar[g_e + 1] if (not hit_right_gap and g_e + 1 < len(solar)) else ep_times[-1]
    res["ep_end_rel_sr_hr"] = float((end_time_min - night_end) / 60.0)

    ep_other_cnt = int(np.sum(np.arange(g_s, g_e + 1) != predawn_idx))
    res["actionable_2h"] = bool(res["loro_ref"] and ep_other_cnt >= 2 and est_full_min >= 120.0 - 1e-6)
    res["actionable_4h"] = bool(res["loro_ref"] and ep_other_cnt >= 2 and est_full_min >= 240.0 - 1e-6)
    return res


def evaluate_station_full(
    network: str,
    site: str,
    cluster: str,
    lat: float,
    lon: float,
    solar_override: np.ndarray | None = None,
    values_override: np.ndarray | None = None,
    forced_step: int | None = None,
    detailed_episodes: bool = True,
    collect_true_episodes: bool = False,
) -> tuple[list[dict], dict, list[dict], list[dict]]:
    if solar_override is None or values_override is None:
        ts, values = read_station_utc(network, site)
        solar = (ts - EPOCH).total_seconds().to_numpy() / 60.0 + 4.0 * lon
    else:
        solar = solar_override
        values = values_override

    diffs = np.diff(solar)
    small = np.rint(diffs[(diffs >= 1) & (diffs <= 65)]).astype(int)
    audit = {
        "network": network,
        "site": site,
        "cluster": str(cluster),
        "raw_points": len(solar),
        "native_step_min": None,
        "candidate_nights": 0,
        "complete_nights": 0,
        "matched_nights": 0,
        "fail_night_gap": 0,
        "fail_target_match": 0,
        "fail_predawn_outside": 0,
        "excl_partial_obs_nights": 0,
        "excl_partial_lt5_nights": 0,
    }
    if forced_step is None:
        if len(small) < 100:
            return [], audit, [], []
        step = int(np.bincount(small).argmax())
    else:
        step = int(forced_step)
    audit["native_step_min"] = step
    max_gap = 1.5 * step

    unique_days = np.unique(np.floor(solar / 1440.0).astype(int))
    solar_dates = pd.to_datetime(unique_days, unit="D", origin="unix")
    phases = [solar_boundaries(lat, d) for d in solar_dates]
    geometry = dict(zip(unique_days, phases, strict=True))

    # Pre-extract true contiguous cross-midnight episodes across the full continuous series
    point_ep_maps: dict[int, np.ndarray] = {}
    ep_lookup_by_thr: dict[int, dict[int, dict]] = {}
    all_true_eps: list[dict] = []
    if detailed_episodes and collect_true_episodes:
        for thr in THRESHOLDS:
            k = int(thr)
            pt_ids, ep_recs = extract_station_true_episodes(
                network, site, str(cluster), solar, values, step, max_gap, thr, geometry
            )
            point_ep_maps[k] = pt_ids
            ep_lookup_by_thr[k] = {r["ep_id"]: r for r in ep_recs}
            all_true_eps.extend(ep_recs)

    output: list[dict] = []
    attrition_rows: list[dict] = []

    for day, date in zip(unique_days, solar_dates, strict=True):
        if not 5 <= date.month <= 10 or day - 1 not in geometry:
            continue
        rise = geometry[day][0]
        night_start = (day - 1) * 1440.0 + geometry[day - 1][1]
        night_end = day * 1440.0 + rise
        begin, end = np.searchsorted(solar, [night_start, night_end])
        audit["candidate_nights"] += 1

        night_complete = not (
            end - begin < 2
            or solar[begin] - night_start > max_gap
            or night_end - solar[end - 1] > max_gap
            or np.any(np.diff(solar[begin:end]) > max_gap + 1e-6)
        )
        if not night_complete:
            audit["fail_night_gap"] += 1
            partial_lt5 = bool(end > begin and np.any(values[begin:end] < 5.0))
            if end > begin:
                audit["excl_partial_obs_nights"] += 1
                if partial_lt5:
                    audit["excl_partial_lt5_nights"] += 1
            attrition_rows.append(
                {
                    "network": network,
                    "site": site,
                    "month": int(date.month),
                    "native_step_min": step,
                    "status": "fail_night_gap",
                    "has_partial_obs": bool(end > begin),
                    "partial_lt5": partial_lt5,
                }
            )
            continue

        audit["complete_nights"] += 1

        targets = day * 1440.0 + np.array([870.0, 630.0, rise - 30.0])
        ix = np.searchsorted(solar, targets).clip(1, len(solar) - 1)
        prev_d = np.abs(targets - solar[ix - 1])
        next_d = np.abs(solar[ix] - targets)
        if np.any(np.minimum(prev_d, next_d) > 0.55 * step + 1e-6):
            audit["fail_target_match"] += 1
            partial_lt5 = bool(np.any(values[begin:end] < 5.0))
            audit["excl_partial_obs_nights"] += 1
            if partial_lt5:
                audit["excl_partial_lt5_nights"] += 1
            attrition_rows.append(
                {
                    "network": network,
                    "site": site,
                    "month": int(date.month),
                    "native_step_min": step,
                    "status": "fail_target_match",
                    "has_partial_obs": True,
                    "partial_lt5": partial_lt5,
                }
            )
            continue

        closest = ix - (prev_d <= next_d)
        predawn_idx = int(closest[2])
        if not (night_start <= solar[predawn_idx] < night_end):
            audit["fail_predawn_outside"] += 1
            attrition_rows.append(
                {
                    "network": network,
                    "site": site,
                    "month": int(date.month),
                    "native_step_min": step,
                    "status": "fail_predawn_outside",
                    "has_partial_obs": True,
                    "partial_lt5": bool(np.any(values[begin:end] < 5.0)),
                }
            )
            continue

        audit["matched_nights"] += 1
        attrition_rows.append(
            {
                "network": network,
                "site": site,
                "month": int(date.month),
                "native_step_min": step,
                "status": "matched",
                "has_partial_obs": True,
                "partial_lt5": bool(np.any(values[begin:end] < 5.0)),
            }
        )

        afternoon, overpass, predawn = (float(v) for v in values[closest])
        night_vals = values[begin:end]
        night_times = solar[begin:end]
        nadir_idx_night = int(np.argmin(night_vals))
        nadir_night_rel_sr_min = float(night_times[nadir_idx_night] - night_end)

        local_pd = predawn_idx - begin
        other_vals = np.delete(night_vals, local_pd)
        night_min_loro = float(other_vals.min())
        far_mask = np.abs(night_times - solar[predawn_idx]) > 30.0 + 1e-6
        night_min_loro_pm30m = float(night_vals[far_mask].min()) if far_mask.any() else np.nan

        rec: dict = {
            "network": network,
            "site": site,
            "cluster": str(cluster),
            "date": date.date().isoformat(),
            "year": int(date.year),
            "month": int(date.month),
            "day_index": int(day),
            "native_step_min": step,
            "lat": float(lat),
            "lon": float(lon),
            "sunrise_min": float(rise),
            "night_len_hr": float((night_end - night_start) / 60.0),
            "night_n_obs": int(end - begin),
            "night_min_shared": float(night_vals.min()),
            "night_min_loro": night_min_loro,
            "night_min_loro_pm30m": night_min_loro_pm30m,
            "night_nadir_rel_sr_min": nadir_night_rel_sr_min,
            "afternoon": afternoon,
            "overpass": overpass,
            "predawn": predawn,
            "alternating": predawn if day % 2 == 0 else afternoon,
            "predawn_rel_sr_hr": float((solar[predawn_idx] - night_end) / 60.0),
            "overpass_rel_sr_hr": float((solar[int(closest[1])] - night_end) / 60.0),
            "afternoon_rel_sr_hr": float((solar[int(closest[0])] - night_end) / 60.0),
        }

        if detailed_episodes:
            tol_extra = 0.55 * step
            for off in SR_OFFSETS_MIN:
                t_off = night_end + off
                ci = nearest_index_within(solar, t_off, tol_extra)
                col_val = f"sr_{'m' if off < 0 else 'p'}{abs(off)}"
                rec[col_val] = float(values[ci]) if ci is not None else np.nan
                if ci is not None and begin <= ci < end:
                    o_v = np.delete(night_vals, ci - begin)
                    rec[f"loro_min_{col_val}"] = float(o_v.min()) if len(o_v) else np.nan
                else:
                    rec[f"loro_min_{col_val}"] = float(night_vals.min())

            for f_name, f_min in FIXED_SOLAR_MIN.items():
                if f_name in ("afternoon", "overpass"):
                    continue
                t_f = ((day - 1) if f_min >= 1080.0 else day) * 1440.0 + f_min
                ci = nearest_index_within(solar, t_f, tol_extra)
                rec[f_name] = float(values[ci]) if ci is not None else np.nan
                rec[f"{f_name}_rel_sr_hr"] = float((solar[ci] - night_end) / 60.0) if ci is not None else np.nan
                if ci is not None and begin <= ci < end:
                    o_v = np.delete(night_vals, ci - begin)
                    rec[f"loro_min_{f_name}"] = float(o_v.min()) if len(o_v) else np.nan
                else:
                    rec[f"loro_min_{f_name}"] = float(night_vals.min())

            for thr in THRESHOLDS:
                k = int(thr)
                ep = analyze_night_episode(
                    solar, values, begin, end, night_end, thr, step, max_gap, predawn_idx,
                    point_ep_id=point_ep_maps.get(k),
                    network=network,
                    site=site,
                )
                for ek, ev in ep.items():
                    rec[f"t{k}_{ek}"] = ev
                # Tag touched true episodes
                if collect_true_episodes and ep["true_ep_id"] > 0 and ep["true_ep_id"] in ep_lookup_by_thr.get(k, {}):
                    ep_lookup_by_thr[k][ep["true_ep_id"]]["touches_common_night"] = True
                    ep_lookup_by_thr[k][ep["true_ep_id"]]["n_common_nights_spanned"] += 1

        output.append(rec)

    return output, audit, attrition_rows, all_true_eps


def clustered_rate(values: np.ndarray | pd.Series, group: pd.Series) -> list[float]:
    arr = np.asarray(values, dtype=float)
    valid = np.isfinite(arr)
    arr = arr[valid]
    grp = group.iloc[np.flatnonzero(valid)]
    centre = float(np.mean(arr))
    cluster_totals = pd.Series(arr - centre).groupby(grp.to_numpy()).sum()
    g = len(cluster_totals)
    if g < 2:
        return [100.0 * centre, np.nan, np.nan]
    se = float(np.sqrt(g / (g - 1) * np.square(cluster_totals).sum()) / len(arr))
    radius = float(stats.t.ppf(0.975, g - 1) * se)
    return [100.0 * centre, 100.0 * (centre - radius), 100.0 * (centre + radius)]


def kaplan_meier_quantiles(durations: np.ndarray, events: np.ndarray, tau: float = 12.0) -> dict:
    """Exact Kaplan-Meier right-censored survival curve median, Q25, Q75, survival at 6/12/24 h, and RMST."""
    mask = np.isfinite(durations) & (durations >= 0)
    d = durations[mask]
    e = events[mask].astype(int)
    n_total = len(d)
    n_events = int(e.sum())
    n_censored = n_total - n_events
    if n_total == 0:
        return {
            "n_total": 0, "n_events": 0, "n_censored": 0, "censored_pct": 0.0,
            "median_hr": None, "q25_hr": None, "q75_hr": None,
            "surv_at_6h_pct": None, "surv_at_12h_pct": None, "surv_at_24h_pct": None, "rmst_12h_hr": None,
        }

    uniq_t = np.sort(np.unique(d))
    surv = 1.0
    times_s = [0.0]
    surv_s = [1.0]
    for t in uniq_t:
        at_risk = int(np.sum(d >= t))
        died = int(np.sum((d == t) & (e == 1)))
        if died > 0 and at_risk > 0:
            surv *= 1.0 - died / at_risk
            times_s.append(float(t))
            surv_s.append(float(surv))

    times_arr = np.array(times_s)
    surv_arr = np.array(surv_s)

    def quantile(p_surv: float) -> float | None:
        idx = np.flatnonzero(surv_arr <= p_surv)
        return float(times_arr[idx[0]]) if len(idx) else None

    def surv_at(t_h: float) -> float:
        return float(100.0 * surv_arr[np.searchsorted(times_arr, t_h, side="right") - 1])

    rmst = 0.0
    prev_t = 0.0
    prev_s = 1.0
    for t_cur, s_cur in zip(times_arr[1:], surv_arr[1:], strict=True):
        if t_cur >= tau:
            rmst += (tau - prev_t) * prev_s
            prev_t = tau
            break
        rmst += (t_cur - prev_t) * prev_s
        prev_t = t_cur
        prev_s = s_cur
    if prev_t < tau:
        rmst += (tau - prev_t) * prev_s

    return {
        "n_total": n_total,
        "n_events": n_events,
        "n_censored": n_censored,
        "censored_pct": 100.0 * n_censored / n_total,
        "q25_hr": quantile(0.75),
        "median_hr": quantile(0.50),
        "q75_hr": quantile(0.25),
        "surv_at_6h_pct": surv_at(6.0),
        "surv_at_12h_pct": surv_at(12.0),
        "surv_at_24h_pct": surv_at(24.0),
        "rmst_12h_hr": float(rmst),
    }


def site_clustered_bootstrap_km(
    df_ep: pd.DataFrame,
    dur_col: str,
    event_col: str,
    site_col: str = "site",
    n_boot: int = 400,
    seed: int = 20261128,
) -> dict:
    """Site-clustered bootstrap 95% CIs for KM median, Q25, Q75, and 6h/12h/24h survival."""
    sub = df_ep.dropna(subset=[dur_col]).copy()
    if sub.empty:
        return {}
    point = kaplan_meier_quantiles(sub[dur_col].to_numpy(dtype=float), sub[event_col].to_numpy(dtype=int))
    sites = sub[site_col].unique()
    n_sites = len(sites)
    if n_sites < 2:
        point["bootstrap_ci95"] = {}
        return point

    # Pre-split arrays by site for fast resampling
    site_d = [sub.loc[sub[site_col] == s, dur_col].to_numpy(dtype=float) for s in sites]
    site_e = [sub.loc[sub[site_col] == s, event_col].to_numpy(dtype=int) for s in sites]

    rng = np.random.default_rng(seed)
    metrics = ("q25_hr", "median_hr", "q75_hr", "surv_at_6h_pct", "surv_at_12h_pct", "surv_at_24h_pct", "rmst_12h_hr")
    draws: dict[str, list[float]] = {m: [] for m in metrics}
    for _ in range(n_boot):
        pick = rng.integers(0, n_sites, size=n_sites)
        d_b = np.concatenate([site_d[i] for i in pick])
        e_b = np.concatenate([site_e[i] for i in pick])
        km_b = kaplan_meier_quantiles(d_b, e_b)
        for m in metrics:
            v = km_b.get(m)
            if v is not None and np.isfinite(v):
                draws[m].append(float(v))

    ci95 = {}
    for m in metrics:
        arr = np.array(draws[m], dtype=float)
        if len(arr) >= 20:
            ci95[m] = [float(np.percentile(arr, 2.5)), float(np.percentile(arr, 97.5))]
        else:
            ci95[m] = [None, None]
    point["n_sites_clustered"] = int(n_sites)
    point["n_boot"] = int(n_boot)
    point["bootstrap_ci95"] = ci95
    return point


def summarize_true_episodes_and_confirmation(df_nights: pd.DataFrame, df_eps: pd.DataFrame) -> dict:
    """Summarize:
    1) Disconnected consecutive actionable nights vs genuinely continuous cross-day episodes.
    2) Three distinct duration populations (Pop A single-night, Pop B nocturnal onset KM, Pop C deduplicated cross-day KM
       with missingness lower/upper bounds and site-clustered bootstrap 95% CIs).
    3) Telemetry confirmation-delay audit (30 / 60 / 120 min) including short-event (<2h) false-alarm rates,
       actionable (>=2h) confirmation miss rates, and pre-nadir / pre-recovery lead times (both nominal delay on
       matched episodic nights AND exact sensor-grid confirmation on deduplicated episodes).
    """
    out: dict = {}
    for net in ("USGS", "EA"):
        gn = df_nights[df_nights["network"] == net]
        ge = df_eps[df_eps["network"] == net]

        # 1. Exact consecutive-night disconnection audit (<5 mg/L actionable >=2h)
        act_n = gn[gn["t5_actionable_2h"]].sort_values(["site", "day_index"])
        consec_pairs = 0
        separated_pairs = 0
        same_ep_pairs = 0
        for _, sg in act_n.groupby("site"):
            days = sg["day_index"].to_numpy(dtype=int)
            sr = sg["sunrise_min"].to_numpy(dtype=float)
            starts = days * 1440.0 + sr + sg["t5_ep_start_rel_sr_hr"].to_numpy(dtype=float) * 60.0
            ends = days * 1440.0 + sr + sg["t5_ep_end_rel_sr_hr"].to_numpy(dtype=float) * 60.0
            ep_ids = sg["t5_true_ep_id"].to_numpy(dtype=int)
            for i in range(1, len(days)):
                if days[i] - days[i - 1] == 1:
                    consec_pairs += 1
                    if starts[i] > ends[i - 1] + 1e-6:
                        separated_pairs += 1
                    if ep_ids[i] == ep_ids[i - 1] and ep_ids[i] > 0:
                        same_ep_pairs += 1

        # 2. Deduplicated cross-day episode duration & missingness bounds across all 4 thresholds
        dedup_by_thr: dict = {}
        for thr in THRESHOLDS:
            k = int(thr)
            # Population C: deduplicated true contiguous episodes touching >=1 common-support night
            e_t = ge[(ge["threshold"] == k) & (ge["touches_common_night"])].copy()
            e_all_warm = ge[ge["threshold"] == k].copy()
            km_dedup = site_clustered_bootstrap_km(e_t, "dur_mid_hr", "full_closed", n_boot=400, seed=20261128 + k)
            # Missingness lower/upper bounds (site-clustered bootstrap for medians)
            rng_b = np.random.default_rng(20261128 + 100 + k)
            sites_t = e_t["site"].unique()
            lo_meds, hi_meds = [], []
            if len(sites_t) >= 2:
                s_lo = [e_t.loc[e_t["site"] == s, "dur_lower_hr"].to_numpy(dtype=float) for s in sites_t]
                s_hi = [e_t.loc[e_t["site"] == s, "dur_gap_upper_hr"].to_numpy(dtype=float) for s in sites_t]
                for _ in range(400):
                    pk = rng_b.integers(0, len(sites_t), size=len(sites_t))
                    lo_meds.append(float(np.median(np.concatenate([s_lo[i] for i in pk]))))
                    hi_meds.append(float(np.median(np.concatenate([s_hi[i] for i in pk]))))
            dedup_by_thr[str(k)] = {
                "n_dedup_episodes_common_nights": len(e_t),
                "n_dedup_episodes_all_warm": len(e_all_warm),
                "n_dedup_actionable_2h_common": int(e_t["actionable_2h"].sum()),
                "n_dedup_episodic_2_24h_common": int(e_t["is_episodic_lt24h"].sum()),
                "n_dedup_chronic_ge24h_common": int((e_t["actionable_2h"] & (e_t["dur_mid_hr"] >= 24.0)).sum()),
                "pct_onset_in_astro_night": float(100.0 * e_t["onset_in_astro_night"].mean()) if len(e_t) else None,
                "pct_full_closed": float(100.0 * e_t["full_closed"].mean()) if len(e_t) else None,
                "n_gap_truncated": int((~e_t["full_closed"]).sum()),
                "missingness_lower_median_iqr_hr": [
                    float(e_t["dur_lower_hr"].quantile(0.25)),
                    float(e_t["dur_lower_hr"].median()),
                    float(e_t["dur_lower_hr"].quantile(0.75)),
                ] if len(e_t) else [None, None, None],
                "missingness_lower_median_boot_ci95_hr": [float(np.percentile(lo_meds, 2.5)), float(np.percentile(lo_meds, 97.5))] if lo_meds else [None, None],
                "midpoint_median_iqr_hr": [
                    float(e_t["dur_mid_hr"].quantile(0.25)),
                    float(e_t["dur_mid_hr"].median()),
                    float(e_t["dur_mid_hr"].quantile(0.75)),
                ] if len(e_t) else [None, None, None],
                "missingness_upper_median_iqr_hr": [
                    float(e_t["dur_gap_upper_hr"].quantile(0.25)),
                    float(e_t["dur_gap_upper_hr"].median()),
                    float(e_t["dur_gap_upper_hr"].quantile(0.75)),
                ] if len(e_t) else [None, None, None],
                "missingness_upper_median_boot_ci95_hr": [float(np.percentile(hi_meds, 2.5)), float(np.percentile(hi_meds, 97.5))] if hi_meds else [None, None],
                "km_dedup_cross_day": km_dedup,
            }

        # 3. Telemetry confirmation delay audit (30 / 60 / 120 min) at <5 mg/L
        e5_all = ge[(ge["threshold"] == 5) & (ge["touches_common_night"])].copy()
        e5_short = e5_all[~e5_all["actionable_2h"]]  # short <2h transient bouts
        e5_act = e5_all[e5_all["actionable_2h"]]     # actionable >=2h episodes
        e5_epi = e5_all[e5_all["is_episodic_lt24h"]]  # deduplicated episodic 2-24h episodes

        # Also exact nominal delay check on the matched 2-24h episodic site-nights (benchmark parity with Round-2 review!)
        gn_epi = gn[gn["t5_actionable_2h"] & np.isfinite(gn["t5_full_dur_hr"]) & (gn["t5_full_dur_hr"] < 24.0)]

        confirm_audit: dict = {
            "n_dedup_all_lt5_episodes": len(e5_all),
            "n_dedup_short_lt2h_bouts": len(e5_short),
            "n_dedup_actionable_ge2h": len(e5_act),
            "n_dedup_episodic_2_24h": len(e5_epi),
            "n_matched_episodic_2_24h_nights": len(gn_epi),
            "by_delay_min": {},
        }
        for d_min in CONFIRM_DELAYS_MIN:
            d_hr = d_min / 60.0
            # Matched-night nominal delay benchmark (strictly > 0 for pre-nadir)
            ln_nom = gn_epi["t5_ep_nadir_rel_sr_hr"] - (gn_epi["t5_ep_start_rel_sr_hr"] + d_hr)
            le_nom = gn_epi["t5_ep_end_rel_sr_hr"] - (gn_epi["t5_ep_start_rel_sr_hr"] + d_hr)
            ok_nom = np.isfinite(ln_nom) & np.isfinite(le_nom)

            # Exact sensor-grid confirmation on deduplicated episodes
            short_fa_n = int(e5_short[f"confirm_{d_min}m_ok"].sum()) if len(e5_short) else 0
            act_ok_n = int(e5_act[f"confirm_{d_min}m_ok"].sum()) if len(e5_act) else 0
            act_miss_n = len(e5_act) - act_ok_n
            epi_ok = e5_epi[e5_epi[f"confirm_{d_min}m_ok"]]
            ln_grid = epi_ok[f"lead_nadir_{d_min}m_hr"].dropna()
            le_grid = epi_ok[f"lead_end_{d_min}m_hr"].dropna()
            ln_resp60 = epi_ok[f"lead_nadir_resp60_{d_min}m_hr"].dropna()

            confirm_audit["by_delay_min"][str(d_min)] = {
                "delay_min": d_min,
                # Matched-night benchmark (reproduces 3.0h/2.0h & ~79.1%/75.9% at 120 min)
                "matched_night_nominal_median_lead_nadir_hr": float(np.median(ln_nom[ok_nom])),
                "matched_night_nominal_median_lead_end_hr": float(np.median(le_nom[ok_nom])),
                "matched_night_nominal_pre_nadir_strict_pct": float(100.0 * np.mean(ln_nom[ok_nom] > 1e-6)),
                # Deduplicated true-episode exact sensor-grid confirmation
                "short_lt2h_false_alarms_n": short_fa_n,
                "short_lt2h_false_alarm_rate_pct": float(100.0 * short_fa_n / max(1, len(e5_short))),
                "actionable_ge2h_confirmed_n": act_ok_n,
                "actionable_ge2h_missed_n": act_miss_n,
                "actionable_ge2h_miss_rate_pct": float(100.0 * act_miss_n / max(1, len(e5_act))),
                "dedup_episodic_confirmed_n": len(epi_ok),
                "dedup_episodic_median_lead_nadir_hr": float(ln_grid.median()) if len(ln_grid) else None,
                "dedup_episodic_iqr_lead_nadir_hr": [float(ln_grid.quantile(0.25)), float(ln_grid.quantile(0.75))] if len(ln_grid) else [None, None],
                "dedup_episodic_median_lead_end_hr": float(le_grid.median()) if len(le_grid) else None,
                "dedup_episodic_pre_nadir_pct": float(100.0 * epi_ok[f"pre_nadir_{d_min}m"].mean()) if len(epi_ok) else None,
                # Adding 60-min operational response/mobilization delay after confirmation
                "dedup_episodic_resp60_median_lead_nadir_hr": float(ln_resp60.median()) if len(ln_resp60) else None,
                "dedup_episodic_resp60_pre_nadir_pct": float(100.0 * epi_ok[f"pre_nadir_resp60_{d_min}m"].mean()) if len(epi_ok) else None,
            }

        out[net] = {
            "consecutive_actionable_night_audit": {
                "consecutive_night_pairs": consec_pairs,
                "temporally_separated_pairs": separated_pairs,
                "temporally_separated_pct": float(100.0 * separated_pairs / max(1, consec_pairs)),
                "genuinely_same_contiguous_episode_pairs": same_ep_pairs,
                "genuinely_continuous_pct": float(100.0 * same_ep_pairs / max(1, consec_pairs)),
            },
            "deduplicated_cross_day_by_threshold": dedup_by_thr,
            "telemetry_confirmation_delay_audit_lt5": confirm_audit,
        }
    return out


def summarize_loro_primary(df: pd.DataFrame) -> dict:
    """Compute primary LORO, shared-reference benchmark, +/-30m LORO, persistence, tolerance,
    probe-noise Monte Carlo, equal-site, chronic-site-exclusion, and nocturnal censoring summaries.
    """
    out: dict = {}
    rng = np.random.default_rng(20261128)

    for net, g in df.groupby("network"):
        net_rec: dict = {
            "n_sites": int(g["site"].nunique()),
            "n_nights": len(g),
            "n_clusters": int(g["cluster"].nunique()),
            "date_range": [str(g["date"].min()), str(g["date"].max())],
            "thresholds": {},
        }
        for thr in THRESHOLDS:
            k = int(thr)
            sh_pos = g["night_min_shared"] < thr
            sh_hyp = g.loc[sh_pos]
            sh_gain = clustered_rate(
                (sh_hyp["predawn"] < thr).astype(int) - (sh_hyp["afternoon"] < thr).astype(int),
                sh_hyp["cluster"],
            )

            loro_pos = g["night_min_loro"] < thr
            loro_hyp = g.loc[loro_pos]
            loro_non = g.loc[~loro_pos]

            schedules_map = {
                "afternoon": ("afternoon", False),
                "overpass": ("overpass", False),
                "morning08": ("morning08", False),
                "predawn": ("predawn", True),
                "early_dawn": ("sr_m60", True),
                "alternating": ("alternating", True),
            }
            sched_stats = {}
            for s_name, (col, _) in schedules_map.items():
                valid_hyp = loro_hyp.dropna(subset=[col])
                valid_non = loro_non.dropna(subset=[col])
                if s_name == "early_dawn":
                    l_pos_ed = g["loro_min_sr_m60"] < thr
                    valid_hyp = g.loc[l_pos_ed].dropna(subset=[col])
                    valid_non = g.loc[~l_pos_ed].dropna(subset=[col])
                det = (valid_hyp[col] < thr).astype(int)
                fa = (valid_non[col] < thr).astype(int)
                sched_stats[s_name] = {
                    "n_ref_pos": len(valid_hyp),
                    "n_ref_neg": len(valid_non),
                    "detected": int(det.sum()),
                    "ref_neg_alarms": int(fa.sum()),
                    "recall_95_pct": clustered_rate(det, valid_hyp["cluster"]),
                    "ref_neg_alarm_95_pct": clustered_rate(fa, valid_non["cluster"]),
                }

            loro_gain = clustered_rate(
                (loro_hyp["predawn"] < thr).astype(int) - (loro_hyp["afternoon"] < thr).astype(int),
                loro_hyp["cluster"],
            )
            loro_gain_overpass = clustered_rate(
                (loro_hyp["predawn"] < thr).astype(int) - (loro_hyp["overpass"] < thr).astype(int),
                loro_hyp["cluster"],
            )

            pm30_pos = g["night_min_loro_pm30m"] < thr
            pm30_hyp = g.loc[pm30_pos]
            pm30_non = g.loc[~pm30_pos & g["night_min_loro_pm30m"].notna()]
            pm30_gain = clustered_rate(
                (pm30_hyp["predawn"] < thr).astype(int) - (pm30_hyp["afternoon"] < thr).astype(int),
                pm30_hyp["cluster"],
            )
            pm30_pd_rec = clustered_rate((pm30_hyp["predawn"] < thr).astype(int), pm30_hyp["cluster"])
            pm30_pd_fa = clustered_rate((pm30_non["predawn"] < thr).astype(int), pm30_non["cluster"])

            persist_blocks = {}
            for p_key, col_flag in [
                ("persist_ge2_readings", f"t{k}_loro_persist2"),
                ("persist_ge30min", f"t{k}_loro_persist30m"),
                ("actionable_ge2h", f"t{k}_actionable_2h"),
                ("actionable_ge4h", f"t{k}_actionable_4h"),
            ]:
                p_pos = g[col_flag].astype(bool)
                p_hyp = g.loc[p_pos]
                p_non = g.loc[~p_pos]
                if len(p_hyp) > 0:
                    persist_blocks[p_key] = {
                        "n_ref_pos": len(p_hyp),
                        "predawn_recall_95_pct": clustered_rate((p_hyp["predawn"] < thr).astype(int), p_hyp["cluster"]),
                        "afternoon_recall_95_pct": clustered_rate((p_hyp["afternoon"] < thr).astype(int), p_hyp["cluster"]),
                        "overpass_recall_95_pct": clustered_rate((p_hyp["overpass"] < thr).astype(int), p_hyp["cluster"]),
                        "dawn_minus_afternoon_95_pp": clustered_rate(
                            (p_hyp["predawn"] < thr).astype(int) - (p_hyp["afternoon"] < thr).astype(int),
                            p_hyp["cluster"],
                        ),
                        "predawn_ref_neg_alarm_pct": float(100.0 * (p_non["predawn"] < thr).mean()),
                        "afternoon_ref_neg_alarm_pct": float(100.0 * (p_non["afternoon"] < thr).mean()),
                    }

            tol_blocks = {}
            for delta in (-0.2, -0.1, 0.1, 0.2):
                ref_thr = thr + delta
                t_pos = g["night_min_loro"] < ref_thr
                t_hyp = g.loc[t_pos]
                t_non = g.loc[~t_pos]
                tag = f"ref_thr_{ref_thr:.1f}".replace(".", "p")
                if len(t_hyp) > 0:
                    tol_blocks[tag] = {
                        "candidate_thr": thr,
                        "reference_thr": ref_thr,
                        "n_ref_pos": len(t_hyp),
                        "predawn_recall_95_pct": clustered_rate((t_hyp["predawn"] < thr).astype(int), t_hyp["cluster"]),
                        "afternoon_recall_95_pct": clustered_rate((t_hyp["afternoon"] < thr).astype(int), t_hyp["cluster"]),
                        "dawn_minus_afternoon_95_pp": clustered_rate(
                            (t_hyp["predawn"] < thr).astype(int) - (t_hyp["afternoon"] < thr).astype(int),
                            t_hyp["cluster"],
                        ),
                        "predawn_ref_neg_alarm_pct": float(100.0 * (t_non["predawn"] < thr).mean()),
                    }

            mc_noise = {}
            for sigma in (0.10, 0.20):
                b_reps = 200
                gains_b = np.empty(b_reps)
                pd_rec_b = np.empty(b_reps)
                af_rec_b = np.empty(b_reps)
                pd_fa_b = np.empty(b_reps)
                n_arr = len(g)
                ref_base = g["night_min_loro"].to_numpy()
                pd_base = g["predawn"].to_numpy()
                af_base = g["afternoon"].to_numpy()
                for b in range(b_reps):
                    ref_noisy = ref_base + rng.normal(0.0, sigma, n_arr)
                    pd_noisy = pd_base + rng.normal(0.0, sigma, n_arr)
                    af_noisy = af_base + rng.normal(0.0, sigma, n_arr)
                    pos_b = ref_noisy < thr
                    if pos_b.sum() > 0:
                        pd_r = float(np.mean(pd_noisy[pos_b] < thr))
                        af_r = float(np.mean(af_noisy[pos_b] < thr))
                        pd_rec_b[b] = 100.0 * pd_r
                        af_rec_b[b] = 100.0 * af_r
                        gains_b[b] = 100.0 * (pd_r - af_r)
                        pd_fa_b[b] = 100.0 * float(np.mean(pd_noisy[~pos_b] < thr))
                mc_noise[f"sigma_{sigma:.2f}".replace(".", "p")] = {
                    "sigma_mgL": sigma,
                    "n_reps": b_reps,
                    "predawn_recall_mean_pct": float(np.mean(pd_rec_b)),
                    "afternoon_recall_mean_pct": float(np.mean(af_rec_b)),
                    "dawn_minus_afternoon_mean_pp": float(np.mean(gains_b)),
                    "dawn_minus_afternoon_p025_p975_pp": [float(np.percentile(gains_b, 2.5)), float(np.percentile(gains_b, 97.5))],
                    "predawn_ref_neg_alarm_mean_pct": float(np.mean(pd_fa_b)),
                }

            site_rates = (
                g.assign(loro_pos=loro_pos.astype(int), af_pos=(g["afternoon"] < thr).astype(int))
                .groupby(["cluster", "site"], as_index=False)
                .agg(
                    n_nights=("loro_pos", "size"),
                    n_hyp=("loro_pos", "sum"),
                    hyp_frac=("loro_pos", "mean"),
                    af_frac=("af_pos", "mean"),
                )
            )
            by_site_gain = (
                loro_hyp.assign(
                    pd_det=(loro_hyp["predawn"] < thr).astype(int),
                    af_det=(loro_hyp["afternoon"] < thr).astype(int),
                    contrast=(loro_hyp["predawn"] < thr).astype(int) - (loro_hyp["afternoon"] < thr).astype(int),
                )
                .groupby(["cluster", "site"], as_index=False)
                .agg(n_hyp=("contrast", "size"), pd_rec=("pd_det", "mean"), af_rec=("af_det", "mean"), gain=("contrast", "mean"))
                .merge(site_rates[["site", "n_nights", "hyp_frac", "af_frac"]], on="site", how="left")
            )
            eq_all = by_site_gain
            eq_ge5 = by_site_gain[by_site_gain["n_hyp"] >= 5]

            chronic_sens = {}
            for label_c, keep_mask in [
                ("excl_chronic_gt50pct_nights", site_rates["hyp_frac"] <= 0.50),
                ("excl_chronic_gt30pct_nights", site_rates["hyp_frac"] <= 0.30),
                ("excl_chronic_gt20pct_nights", site_rates["hyp_frac"] <= 0.20),
                ("excl_daytime_chronic_gt25pct_af", site_rates["af_frac"] <= 0.25),
            ]:
                kept_sites = set(site_rates.loc[keep_mask, "site"])
                dropped_sites = int((~keep_mask).sum())
                sub_hyp = loro_hyp[loro_hyp["site"].isin(kept_sites)]
                sub_eq = eq_ge5[eq_ge5["site"].isin(kept_sites)]
                chronic_sens[label_c] = {
                    "n_sites_dropped": dropped_sites,
                    "n_hyp_nights_remaining": len(sub_hyp),
                    "pooled_dawn_minus_afternoon_95_pp": clustered_rate(
                        (sub_hyp["predawn"] < thr).astype(int) - (sub_hyp["afternoon"] < thr).astype(int),
                        sub_hyp["cluster"],
                    ) if len(sub_hyp) > 0 else [np.nan, np.nan, np.nan],
                    "equal_site_ge5_n": len(sub_eq),
                    "equal_site_ge5_gain_95_pp": clustered_rate(sub_eq["gain"], sub_eq["cluster"]) if len(sub_eq) > 1 else [np.nan, np.nan, np.nan],
                }

            censor_counts = sh_hyp[f"t{k}_censor_status"].value_counts().to_dict()
            censor_counts = {str(ck): int(cv) for ck, cv in censor_counts.items()}
            km_onset = site_clustered_bootstrap_km(
                sh_hyp, f"t{k}_night_km_obs_hr", f"t{k}_night_km_event", n_boot=400, seed=20261128 + 200 + k
            )
            full_closed = sh_hyp.loc[sh_hyp[f"t{k}_full_closed"].astype(bool), f"t{k}_full_dur_hr"].dropna()
            full_all = sh_hyp[f"t{k}_full_dur_hr"].dropna()
            km_full = kaplan_meier_quantiles(
                sh_hyp[f"t{k}_full_dur_hr"].to_numpy(dtype=float),
                sh_hyp[f"t{k}_full_closed"].astype(int).to_numpy(dtype=int),
            )

            closed_lo = sh_hyp[f"t{k}_night_dur_lo_hr"].dropna()
            closed_hi = sh_hyp[f"t{k}_night_dur_hi_hr"].dropna()
            onset_lo = sh_hyp[f"t{k}_onset_lo_hr_before_sr"].dropna()
            onset_hi = sh_hyp[f"t{k}_onset_hi_hr_before_sr"].dropna()

            net_rec["thresholds"][str(k)] = {
                "shared_n_ref_pos": int(sh_pos.sum()),
                "loro_n_ref_pos": int(loro_pos.sum()),
                "shared_minus_loro_dropped_nights": int(sh_pos.sum() - loro_pos.sum()),
                "shared_dawn_minus_afternoon_95_pp": sh_gain,
                "loro_dawn_minus_afternoon_95_pp": loro_gain,
                "loro_dawn_minus_overpass_95_pp": loro_gain_overpass,
                "loro_schedules": sched_stats,
                "loro_pm30m_exclusion": {
                    "n_ref_pos": int(pm30_pos.sum()),
                    "predawn_recall_95_pct": pm30_pd_rec,
                    "predawn_ref_neg_alarm_95_pct": pm30_pd_fa,
                    "dawn_minus_afternoon_95_pp": pm30_gain,
                },
                "persistence_sensitivity": persist_blocks,
                "tolerance_buffers": tol_blocks,
                "independent_probe_noise_mc": mc_noise,
                "equal_site_all_n": len(eq_all),
                "equal_site_all_gain_95_pp": clustered_rate(eq_all["gain"], eq_all["cluster"]) if len(eq_all) > 1 else [np.nan, np.nan, np.nan],
                "equal_site_ge5_n": len(eq_ge5),
                "equal_site_ge5_gain_95_pp": clustered_rate(eq_ge5["gain"], eq_ge5["cluster"]) if len(eq_ge5) > 1 else [np.nan, np.nan, np.nan],
                "chronic_site_sensitivity": chronic_sens,
                "censoring_and_duration": {
                    "censor_counts": censor_counts,
                    "both_closed_n": len(closed_lo),
                    "both_closed_pct": float(100.0 * len(closed_lo) / max(1, len(sh_hyp))),
                    "both_closed_median_lo_hi_hr": [float(closed_lo.median()), float(closed_hi.median())] if len(closed_lo) else [None, None],
                    "km_nocturnal_observed_onset": km_onset,
                    "full_continuous_series_km": km_full,
                    "full_continuous_closed_n": len(full_closed),
                    "full_continuous_closed_pct": float(100.0 * len(full_closed) / max(1, len(sh_hyp))),
                    "full_continuous_median_iqr_hr": [
                        float(full_all.quantile(0.25)),
                        float(full_all.median()),
                        float(full_all.quantile(0.75)),
                    ] if len(full_all) else [None, None, None],
                    "onset_valid_n": len(onset_lo),
                    "onset_median_lo_hi_hr_before_sr": [float(onset_lo.median()), float(onset_hi.median())] if len(onset_lo) else [None, None],
                },
            }
        out[net] = net_rec
    return out


def run_holdout_validation(df: pd.DataFrame) -> dict:
    """Out-of-sample site/region holdout validation + Cross-Atlantic transfer."""
    candidates = [f"sr_{'m' if off < 0 else 'p'}{abs(off)}" for off in SR_OFFSETS_MIN] + [
        "morning08", "overpass", "midday12", "afternoon", "latepm16", "evening20", "midnight"
    ]
    thr = 5.0
    results: dict = {}

    def select_best_offset(train_df: pd.DataFrame) -> tuple[str, float]:
        best_c = "sr_m30"
        best_score = -1.0
        for col in candidates:
            loro_col = f"loro_min_{col}" if f"loro_min_{col}" in train_df.columns else "night_min_loro"
            sub = train_df.dropna(subset=[col, loro_col])
            pos = sub[loro_col] < thr
            if pos.sum() < 10:
                continue
            recall = float((sub.loc[pos, col] < thr).mean())
            fa = float((sub.loc[~pos, col] < thr).mean())
            youden = recall - fa
            if youden > best_score:
                best_score = youden
                best_c = col
        return best_c, best_score

    for net in ("USGS", "EA"):
        g = df[df["network"] == net].copy()
        clusters = sorted(g["cluster"].unique())
        fold_rows = []
        oos_det_sel, oos_det_af, oos_cluster, oos_site, oos_fa_sel, oos_fa_cluster = [], [], [], [], [], []

        for cl in clusters:
            tr = g[g["cluster"] != cl]
            te = g[g["cluster"] == cl]
            chosen, tr_j = select_best_offset(tr)
            loro_col = f"loro_min_{chosen}" if f"loro_min_{chosen}" in te.columns else "night_min_loro"
            te_v = te.dropna(subset=[chosen, loro_col, "afternoon"])
            pos = te_v[loro_col] < thr
            te_hyp = te_v.loc[pos]
            te_non = te_v.loc[~pos]
            if len(te_hyp) > 0:
                d_s = (te_hyp[chosen] < thr).astype(int).to_numpy()
                d_a = (te_hyp["afternoon"] < thr).astype(int).to_numpy()
                oos_det_sel.append(d_s)
                oos_det_af.append(d_a)
                oos_cluster.append(te_hyp["cluster"].to_numpy())
                oos_site.append(te_hyp["site"].to_numpy())
                fold_rows.append(
                    {
                        "heldout_cluster": cl,
                        "selected_offset": chosen,
                        "train_youden_j": round(tr_j, 4),
                        "n_test_hyp_nights": len(te_hyp),
                        "test_recall_pct": float(100.0 * d_s.mean()),
                        "test_afternoon_recall_pct": float(100.0 * d_a.mean()),
                        "test_gain_pp": float(100.0 * (d_s.mean() - d_a.mean())),
                        "test_ref_neg_alarm_pct": float(100.0 * (te_non[chosen] < thr).mean()) if len(te_non) else 0.0,
                    }
                )
            if len(te_non) > 0:
                oos_fa_sel.append((te_non[chosen] < thr).astype(int).to_numpy())
                oos_fa_cluster.append(te_non["cluster"].to_numpy())

        all_sel = np.concatenate(oos_det_sel)
        all_af = np.concatenate(oos_det_af)
        all_cl = pd.Series(np.concatenate(oos_cluster))
        all_st = pd.Series(np.concatenate(oos_site))
        all_fa = np.concatenate(oos_fa_sel)
        all_fa_cl = pd.Series(np.concatenate(oos_fa_cluster))

        oos_df = pd.DataFrame({"cluster": all_cl, "site": all_st, "gain": all_sel - all_af})
        eq_oos = oos_df.groupby(["cluster", "site"], as_index=False)["gain"].agg(["mean", "size"]).query("size >= 5")

        sites = sorted(g["site"].unique())
        rng_s = np.random.default_rng(42)
        perm = rng_s.permutation(sites)
        site_folds = np.array_split(perm, 5)
        sf_sel, sf_af, sf_cl, sf_fa, sf_chosen = [], [], [], [], []
        for te_sites in site_folds:
            te_set = set(te_sites)
            tr = g[~g["site"].isin(te_set)]
            te = g[g["site"].isin(te_set)]
            chosen, _ = select_best_offset(tr)
            sf_chosen.append(chosen)
            loro_col = f"loro_min_{chosen}" if f"loro_min_{chosen}" in te.columns else "night_min_loro"
            te_v = te.dropna(subset=[chosen, loro_col, "afternoon"])
            pos = te_v[loro_col] < thr
            te_hyp = te_v.loc[pos]
            te_non = te_v.loc[~pos]
            if len(te_hyp) > 0:
                sf_sel.append((te_hyp[chosen] < thr).astype(int).to_numpy())
                sf_af.append((te_hyp["afternoon"] < thr).astype(int).to_numpy())
                sf_cl.append(te_hyp["cluster"].to_numpy())
            if len(te_non) > 0:
                sf_fa.append((te_non[chosen] < thr).astype(int).to_numpy())

        results[net] = {
            "leave_one_region_out": {
                "n_folds_total": len(clusters),
                "n_folds_with_hypoxia": len(fold_rows),
                "selected_offset_counts": pd.Series([r["selected_offset"] for r in fold_rows]).value_counts().to_dict(),
                "n_oos_hyp_nights": len(all_sel),
                "oos_recall_95_pct": clustered_rate(all_sel, all_cl),
                "oos_afternoon_recall_95_pct": clustered_rate(all_af, all_cl),
                "oos_gain_95_pp": clustered_rate(all_sel - all_af, all_cl),
                "oos_ref_neg_alarm_95_pct": clustered_rate(all_fa, all_fa_cl),
                "oos_equal_site_ge5_n": len(eq_oos),
                "oos_equal_site_ge5_gain_95_pp": clustered_rate(eq_oos["mean"], eq_oos["cluster"]),
                "folds": fold_rows,
            },
            "five_fold_site_holdout": {
                "selected_offsets": sf_chosen,
                "n_oos_hyp_nights": int(sum(len(x) for x in sf_sel)),
                "oos_recall_95_pct": clustered_rate(np.concatenate(sf_sel), pd.Series(np.concatenate(sf_cl))),
                "oos_gain_95_pp": clustered_rate(np.concatenate(sf_sel) - np.concatenate(sf_af), pd.Series(np.concatenate(sf_cl))),
                "oos_ref_neg_alarm_pct": float(100.0 * np.concatenate(sf_fa).mean()),
            },
        }

    xfer = {}
    for tr_net, te_net in (("USGS", "EA"), ("EA", "USGS")):
        tr = df[df["network"] == tr_net]
        te = df[df["network"] == te_net]
        chosen, tr_j = select_best_offset(tr)
        loro_col = f"loro_min_{chosen}" if f"loro_min_{chosen}" in te.columns else "night_min_loro"
        te_v = te.dropna(subset=[chosen, loro_col, "afternoon"])
        pos = te_v[loro_col] < thr
        te_hyp = te_v.loc[pos]
        te_non = te_v.loc[~pos]
        xfer[f"{tr_net}_to_{te_net}"] = {
            "selected_offset": chosen,
            "train_youden_j": round(tr_j, 4),
            "test_n_hyp": len(te_hyp),
            "test_recall_95_pct": clustered_rate((te_hyp[chosen] < thr).astype(int), te_hyp["cluster"]),
            "test_afternoon_recall_95_pct": clustered_rate((te_hyp["afternoon"] < thr).astype(int), te_hyp["cluster"]),
            "test_gain_95_pp": clustered_rate(
                (te_hyp[chosen] < thr).astype(int) - (te_hyp["afternoon"] < thr).astype(int),
                te_hyp["cluster"],
            ),
            "test_ref_neg_alarm_95_pct": clustered_rate((te_non[chosen] < thr).astype(int), te_non["cluster"]),
        }
    results["cross_atlantic_transfer"] = xfer

    offset_profile = {}
    for net in ("USGS", "EA"):
        g = df[df["network"] == net]
        rows = []
        for off in SR_OFFSETS_MIN:
            col = f"sr_{'m' if off < 0 else 'p'}{abs(off)}"
            loro_col = f"loro_min_{col}"
            sub = g.dropna(subset=[col, loro_col])
            pos = sub[loro_col] < thr
            hyp = sub.loc[pos]
            non = sub.loc[~pos]
            rows.append(
                {
                    "offset_min_rel_sr": int(off),
                    "col": col,
                    "n_ref_pos": len(hyp),
                    "recall_95_pct": clustered_rate((hyp[col] < thr).astype(int), hyp["cluster"]),
                    "ref_neg_alarm_95_pct": clustered_rate((non[col] < thr).astype(int), non["cluster"]),
                }
            )
        offset_profile[net] = rows
    results["sunrise_offset_profile_lt5"] = offset_profile
    return results


def run_cadence_downsampling(audits_df: pd.DataFrame) -> dict:
    """Downsample native <=15-min stations onto 15/30/60-min grids, quantify nadir-timing drift,
    and run synthetic sensor-outage fault injection (5% and 10% 2-h burst outages) to bound
    nadir-time drift and LORO gain stability.
    """
    out: dict = {}
    rng_f = np.random.default_rng(20261128)

    for net in ("USGS", "EA"):
        meta = read_candidates(net)
        hf_sites = set(audits_df.loc[(audits_df["network"] == net) & (audits_df["native_step_min"] <= 15), "site"])
        meta_hf = meta[meta["site"].isin(hf_sites)]
        net_out: dict = {"n_highfreq_sites_tested": len(meta_hf), "cadences": {}, "nadir_timing_drift": {}, "fault_injection": {}}

        loaded = []
        for row in meta_hf.itertuples(index=False):
            ts, vals = read_station_utc(net, row.site)
            loaded.append((row.site, str(row.cluster), float(row.lat), float(row.lon), ts, vals))

        df_by_cad: dict[int, pd.DataFrame] = {}
        for cad in (15, 30, 60):
            recs = []
            for site, cluster, lat, lon, ts, vals in loaded:
                keep = (ts.minute % cad == 0) & (ts.second == 0)
                if keep.sum() < 100:
                    continue
                ts_c, vals_c = ts[keep], vals[keep]
                solar_c = (ts_c - EPOCH).total_seconds().to_numpy() / 60.0 + 4.0 * lon
                st_recs, _, _, _ = evaluate_station_full(
                    net, site, cluster, lat, lon,
                    solar_override=solar_c, values_override=vals_c, forced_step=cad,
                    detailed_episodes=True, collect_true_episodes=False,
                )
                recs.extend(st_recs)
            df_c = pd.DataFrame(recs)
            df_by_cad[cad] = df_c
            pos = df_c["night_min_loro"] < 5.0
            hyp = df_c.loc[pos]
            non = df_c.loc[~pos]
            sh_hyp = df_c.loc[df_c["night_min_shared"] < 5.0]
            closed = sh_hyp["t5_night_dur_lo_hr"].dropna()
            closed_hi = sh_hyp["t5_night_dur_hi_hr"].dropna()
            km_n = kaplan_meier_quantiles(
                sh_hyp["t5_night_km_obs_hr"].to_numpy(dtype=float),
                sh_hyp["t5_night_km_event"].to_numpy(dtype=int),
            )
            net_out["cadences"][f"{cad}min"] = {
                "cadence_min": cad,
                "n_sites": int(df_c["site"].nunique()),
                "n_matched_nights": len(df_c),
                "shared_lt5_nights": len(sh_hyp),
                "loro_lt5_nights": len(hyp),
                "shared_minus_loro_dropped": int(len(sh_hyp) - len(hyp)),
                "predawn_recall_95_pct": clustered_rate((hyp["predawn"] < 5.0).astype(int), hyp["cluster"]),
                "afternoon_recall_95_pct": clustered_rate((hyp["afternoon"] < 5.0).astype(int), hyp["cluster"]),
                "loro_dawn_minus_afternoon_95_pp": clustered_rate(
                    (hyp["predawn"] < 5.0).astype(int) - (hyp["afternoon"] < 5.0).astype(int),
                    hyp["cluster"],
                ),
                "predawn_ref_neg_alarm_pct": float(100.0 * (non["predawn"] < 5.0).mean()),
                "both_closed_n": len(closed),
                "both_closed_median_lo_hi_hr": [float(closed.median()), float(closed_hi.median())] if len(closed) else [None, None],
                "km_nocturnal_median_hr": km_n["median_hr"],
            }
            print(
                f"  Downsample {net} {cad}min: {len(df_c):,} nights, LORO <5={len(hyp):,}, "
                f"gain={net_out['cadences'][f'{cad}min']['loro_dawn_minus_afternoon_95_pp'][0]:+.2f} pp, "
                f"ref-neg alarm={net_out['cadences'][f'{cad}min']['predawn_ref_neg_alarm_pct']:.3f}%",
                flush=True,
            )

        # Quantify nadir-timing drift (minutes) on matched <5 mg/L nights between 15-min and 30/60-min grids
        base15 = df_by_cad[15]
        b15_hyp = base15[base15["night_min_shared"] < 5.0][["site", "day_index", "night_nadir_rel_sr_min"]].rename(
            columns={"night_nadir_rel_sr_min": "nadir_15m"}
        )
        for cad in (30, 60):
            m_df = b15_hyp.merge(
                df_by_cad[cad][["site", "day_index", "night_nadir_rel_sr_min"]],
                on=["site", "day_index"],
                how="inner",
            )
            diff_m = m_df["night_nadir_rel_sr_min"] - m_df["nadir_15m"]
            abs_m = np.abs(diff_m)
            net_out["nadir_timing_drift"][f"15m_to_{cad}m"] = {
                "n_paired_hyp_nights": len(m_df),
                "signed_median_min": float(diff_m.median()) if len(m_df) else None,
                "abs_median_min": float(abs_m.median()) if len(m_df) else None,
                "abs_iqr_min": [float(abs_m.quantile(0.25)), float(abs_m.quantile(0.75))] if len(m_df) else [None, None],
                "abs_p90_min": float(abs_m.quantile(0.90)) if len(m_df) else None,
                "pct_drift_gt30min": float(100.0 * (abs_m > 30.0).mean()) if len(m_df) else None,
            }

        # Synthetic fault/outage injection on native 15-min grid (5% and 10% burst 2-h outages)
        for fault_pct in (5, 10):
            f_recs = []
            cand_tot = 0
            mat_tot = 0
            for site, cluster, lat, lon, ts, vals in loaded:
                keep = (ts.minute % 15 == 0) & (ts.second == 0)
                if keep.sum() < 100:
                    continue
                ts_c, vals_c = ts[keep], vals[keep]
                solar_c = (ts_c - EPOCH).total_seconds().to_numpy() / 60.0 + 4.0 * lon
                n_pts = len(vals_c)
                # Inject random 2-h (8-point) burst outages matching target missingness fraction
                drop_mask = np.zeros(n_pts, dtype=bool)
                n_bursts = max(1, round((fault_pct / 100.0) * n_pts / 8.0))
                b_starts = rng_f.integers(0, max(1, n_pts - 8), size=n_bursts)
                for bs in b_starts:
                    drop_mask[bs : bs + 8] = True
                ok_f = ~drop_mask
                if ok_f.sum() < 100:
                    continue
                st_recs, aud_f, _, _ = evaluate_station_full(
                    net, site, cluster, lat, lon,
                    solar_override=solar_c[ok_f], values_override=vals_c[ok_f], forced_step=15,
                    detailed_episodes=False, collect_true_episodes=False,
                )
                cand_tot += aud_f["candidate_nights"]
                mat_tot += aud_f["matched_nights"]
                f_recs.extend(st_recs)
            df_f = pd.DataFrame(f_recs)
            f_hyp = df_f[df_f["night_min_loro"] < 5.0]
            f_non = df_f[df_f["night_min_loro"] >= 5.0]
            # Compare nadir drift on surviving hypoxic nights vs clean 15-min baseline
            m_f = b15_hyp.merge(df_f[["site", "day_index", "night_nadir_rel_sr_min"]], on=["site", "day_index"], how="inner")
            abs_mf = np.abs(m_f["night_nadir_rel_sr_min"] - m_f["nadir_15m"])
            net_out["fault_injection"][f"burst2h_{fault_pct}pct"] = {
                "fault_rate_pct": fault_pct,
                "burst_len_hr": 2.0,
                "entry_rate_pct": float(100.0 * mat_tot / max(1, cand_tot)),
                "n_matched_nights": len(df_f),
                "loro_lt5_nights": len(f_hyp),
                "loro_dawn_minus_afternoon_95_pp": clustered_rate(
                    (f_hyp["predawn"] < 5.0).astype(int) - (f_hyp["afternoon"] < 5.0).astype(int),
                    f_hyp["cluster"],
                ) if len(f_hyp) else [np.nan, np.nan, np.nan],
                "predawn_ref_neg_alarm_pct": float(100.0 * (f_non["predawn"] < 5.0).mean()) if len(f_non) else np.nan,
                "surviving_nadir_abs_drift_p90_min": float(abs_mf.quantile(0.90)) if len(abs_mf) else None,
                "surviving_nadir_pct_exact_match": float(100.0 * (abs_mf < 1e-6).mean()) if len(abs_mf) else None,
            }

        if net == "EA":
            le30_sites = set(audits_df.loc[(audits_df["network"] == "EA") & (audits_df["native_step_min"] <= 30), "site"])
            meta_30 = meta[meta["site"].isin(le30_sites)]
            loaded_30 = []
            for row in meta_30.itertuples(index=False):
                ts, vals = read_station_utc(net, row.site)
                loaded_30.append((row.site, str(row.cluster), float(row.lat), float(row.lon), ts, vals))
            ea30_out: dict = {"n_sites_le30min": len(meta_30), "cadences": {}}
            for cad in (30, 60):
                recs = []
                for site, cluster, lat, lon, ts, vals in loaded_30:
                    keep = (ts.minute % cad == 0) & (ts.second == 0)
                    if keep.sum() < 100:
                        continue
                    ts_c, vals_c = ts[keep], vals[keep]
                    solar_c = (ts_c - EPOCH).total_seconds().to_numpy() / 60.0 + 4.0 * lon
                    st_recs, _, _, _ = evaluate_station_full(
                        net, site, cluster, lat, lon,
                        solar_override=solar_c, values_override=vals_c, forced_step=cad,
                        detailed_episodes=True, collect_true_episodes=False,
                    )
                    recs.extend(st_recs)
                df_c = pd.DataFrame(recs)
                pos = df_c["night_min_loro"] < 5.0
                hyp, non = df_c.loc[pos], df_c.loc[~pos]
                sh_hyp = df_c.loc[df_c["night_min_shared"] < 5.0]
                ea30_out["cadences"][f"{cad}min"] = {
                    "cadence_min": cad,
                    "n_sites": int(df_c["site"].nunique()),
                    "n_clusters": int(hyp["cluster"].nunique()),
                    "n_matched_nights": len(df_c),
                    "loro_lt5_nights": len(hyp),
                    "shared_minus_loro_dropped": int(len(sh_hyp) - len(hyp)),
                    "loro_dawn_minus_afternoon_95_pp": clustered_rate(
                        (hyp["predawn"] < 5.0).astype(int) - (hyp["afternoon"] < 5.0).astype(int), hyp["cluster"]
                    ),
                    "predawn_ref_neg_alarm_pct": float(100.0 * (non["predawn"] < 5.0).mean()),
                }
            net_out["ea_le30min_cohort_30_vs_60"] = ea30_out
        out[net] = net_out
    return out


def summarize_attrition(audits_df: pd.DataFrame, attr_df: pd.DataFrame) -> dict:
    summary: dict = {}
    for net in ("USGS", "EA"):
        a_net = audits_df[audits_df["network"] == net]
        r_net = attr_df[attr_df["network"] == net]
        cand = int(a_net["candidate_nights"].sum())
        comp = int(a_net["complete_nights"].sum())
        mat = int(a_net["matched_nights"].sum())
        by_step = []
        for step, grp in r_net.groupby("native_step_min"):
            n_tot = len(grp)
            n_m = int((grp["status"] == "matched").sum())
            by_step.append(
                {
                    "native_step_min": int(step),
                    "n_sites": int(grp["site"].nunique()),
                    "candidate_nights": n_tot,
                    "matched_nights": n_m,
                    "entry_rate_pct": float(100.0 * n_m / n_tot),
                    "fail_night_gap": int((grp["status"] == "fail_night_gap").sum()),
                    "fail_target_match": int((grp["status"] == "fail_target_match").sum()),
                    "fail_predawn_outside": int((grp["status"] == "fail_predawn_outside").sum()),
                }
            )
        by_month = []
        for m, grp in r_net.groupby("month"):
            n_tot = len(grp)
            n_m = int((grp["status"] == "matched").sum())
            by_month.append(
                {
                    "month": int(m),
                    "candidate_nights": n_tot,
                    "matched_nights": n_m,
                    "entry_rate_pct": float(100.0 * n_m / n_tot),
                    "fail_night_gap": int((grp["status"] == "fail_night_gap").sum()),
                    "fail_target_match": int((grp["status"] == "fail_target_match").sum()),
                }
            )
        incl_lt5_pct = float(100.0 * r_net.loc[r_net["status"] == "matched", "partial_lt5"].mean())
        excl_obs = r_net[(r_net["status"] != "matched") & (r_net["has_partial_obs"])]
        excl_lt5_pct = float(100.0 * excl_obs["partial_lt5"].mean()) if len(excl_obs) else np.nan
        summary[net] = {
            "n_sites_candidate": len(a_net),
            "n_sites_with_matched": int((a_net["matched_nights"] > 0).sum()),
            "candidate_nights": cand,
            "complete_nights": comp,
            "matched_nights": mat,
            "complete_rate_pct": float(100.0 * comp / cand),
            "common_support_entry_pct": float(100.0 * mat / cand),
            "fail_night_gap": int(a_net["fail_night_gap"].sum()),
            "fail_target_match": int(a_net["fail_target_match"].sum()),
            "fail_predawn_outside": int(a_net["fail_predawn_outside"].sum()),
            "included_lt5_rate_pct": incl_lt5_pct,
            "excluded_with_partial_obs_n": len(excl_obs),
            "excluded_partial_lt5_rate_pct": excl_lt5_pct,
            "by_native_step": by_step,
            "by_month": by_month,
        }
    return summary


def _pair_metrics_block(df_co: pd.DataFrame, grab_col: str = "do_grab", sonde_col: str = "do_sonde") -> dict:
    if df_co.empty:
        return {"n_pairs": 0}
    g = df_co[grab_col].to_numpy(dtype=float)
    s = df_co[sonde_col].to_numpy(dtype=float)
    diff = s - g
    ad = np.abs(diff)
    r_val = float(stats.pearsonr(g, s)[0]) if len(df_co) >= 3 and np.std(g) > 0 and np.std(s) > 0 else np.nan
    tp = int(np.sum((g < 5.0) & (s < 5.0)))
    fp = int(np.sum((g >= 5.0) & (s < 5.0)))
    fn = int(np.sum((g < 5.0) & (s >= 5.0)))
    tn = int(np.sum((g >= 5.0) & (s >= 5.0)))
    n = len(df_co)
    po = (tp + tn) / n
    pe = ((tp + fp) * (tp + fn) + (fn + tn) * (fp + tn)) / (n * n)
    kappa = float((po - pe) / (1.0 - pe)) if (1.0 - pe) > 1e-12 else np.nan
    return {
        "n_pairs": n,
        "n_sites": int(df_co["site"].nunique()),
        "median_dt_min": float(df_co["dt_min"].median()) if "dt_min" in df_co.columns else None,
        "pearson_r": r_val,
        "mean_bias_sonde_minus_grab_mgL": float(np.mean(diff)),
        "median_abs_err_mgL": float(np.median(ad)),
        "iqr_abs_err_mgL": [float(np.percentile(ad, 25)), float(np.percentile(ad, 75))],
        "p90_abs_err_mgL": float(np.percentile(ad, 90)),
        "mae_mgL": float(np.mean(ad)),
        "rmse_mgL": float(np.sqrt(np.mean(diff**2))),
        "pct_within_0p2_mgL": float(100.0 * np.mean(ad <= 0.20 + 1e-9)),
        "pct_within_0p5_mgL": float(100.0 * np.mean(ad <= 0.50 + 1e-9)),
        "binary_lt5_agreement_pct": float(100.0 * po),
        "binary_lt5_kappa": kappa,
        "binary_lt5_confusion": {"tp": tp, "fp": fp, "fn": fn, "tn": tn},
    }


def _site_night_detection_block(df_mn: pd.DataFrame) -> dict:
    """Compute BOTH visit-level counts AND deduplicated distinct site-solar-day / site-night denominators."""
    n_visits = len(df_mn)
    hyp_v = df_mn[df_mn["night_min_loro"] < 5.0]
    act_v = df_mn[df_mn["t5_actionable_2h"]]

    # Deduplicate to distinct (site, solar_day) using first chronological visit of the day (primary) AND any-visit sensitivity
    day_df = (
        df_mn.sort_values("time_utc")
        .groupby(["site", "solar_day"], as_index=False)
        .agg(
            n_visits_on_day=("do_grab", "size"),
            do_grab_first=("do_grab", "first"),
            do_grab_min=("do_grab", "min"),
            do_grab_med=("do_grab", "median"),
            night_min_loro=("night_min_loro", "first"),
            predawn_sonde=("predawn_sonde", "first"),
            t5_actionable_2h=("t5_actionable_2h", "first"),
        )
    )
    hyp_d = day_df[day_df["night_min_loro"] < 5.0]
    non_d = day_df[day_df["night_min_loro"] >= 5.0]
    act_d = day_df[day_df["t5_actionable_2h"]]

    return {
        "n_matched_visits": n_visits,
        "n_distinct_site_solar_days": len(day_df),
        "n_sites": int(day_df["site"].nunique()),
        # Visit-level counts (disclosed alongside site-night counts)
        "visit_level_lt5_positive_visits": len(hyp_v),
        "visit_level_actionable_2h_visits": len(act_v),
        # Primary deduplicated distinct site-night counts
        "lt5_n_distinct_site_nights": len(hyp_d),
        "lt5_grab_first_visit_detected": int((hyp_d["do_grab_first"] < 5.0).sum()),
        "lt5_grab_first_visit_recall_pct": float(100.0 * (hyp_d["do_grab_first"] < 5.0).mean()) if len(hyp_d) else None,
        "lt5_grab_first_visit_missed_pct": float(100.0 * (hyp_d["do_grab_first"] >= 5.0).mean()) if len(hyp_d) else None,
        "lt5_grab_any_visit_detected": int((hyp_d["do_grab_min"] < 5.0).sum()),
        "lt5_grab_any_visit_recall_pct": float(100.0 * (hyp_d["do_grab_min"] < 5.0).mean()) if len(hyp_d) else None,
        "lt5_predawn_sonde_detected": int((hyp_d["predawn_sonde"] < 5.0).sum()),
        "lt5_predawn_sonde_recall_pct": float(100.0 * (hyp_d["predawn_sonde"] < 5.0).mean()) if len(hyp_d) else None,
        "lt5_grab_ref_neg_alarms_days": int((non_d["do_grab_first"] < 5.0).sum()),
        "lt5_grab_ref_neg_alarm_pct": float(100.0 * (non_d["do_grab_first"] < 5.0).mean()) if len(non_d) else None,
        "actionable_2h_n_distinct_site_nights": len(act_d),
        "actionable_2h_grab_first_visit_detected": int((act_d["do_grab_first"] < 5.0).sum()),
        "actionable_2h_grab_first_visit_recall_pct": float(100.0 * (act_d["do_grab_first"] < 5.0).mean()) if len(act_d) else None,
        "actionable_2h_grab_first_visit_missed_pct": float(100.0 * (act_d["do_grab_first"] >= 5.0).mean()) if len(act_d) else None,
        "actionable_2h_grab_any_visit_detected": int((act_d["do_grab_min"] < 5.0).sum()),
        "actionable_2h_grab_any_visit_recall_pct": float(100.0 * (act_d["do_grab_min"] < 5.0).mean()) if len(act_d) else None,
        "actionable_2h_predawn_detected": int((act_d["predawn_sonde"] < 5.0).sum()),
        "actionable_2h_predawn_recall_pct": float(100.0 * (act_d["predawn_sonde"] < 5.0).mean()) if len(act_d) else None,
    }


def summarize_clock_df(raw: pd.DataFrame, has_huc2: bool = True) -> tuple[pd.DataFrame, dict]:
    agg_spec: dict = {
        "do_grab": ("do_grab", "median"),
        "local_clock_hr": ("local_clock_hr", "first"),
        "solar_hr": ("solar_hr", "first"),
        "solar_min": ("solar_min", "first"),
        "solar_day": ("solar_day", "first"),
        "lat": ("lat", "first"),
        "lon": ("lon", "first"),
        "month": ("month", "first"),
        "year": ("year", "first"),
    }
    if has_huc2 and "huc2" in raw.columns:
        agg_spec["huc2"] = ("huc2", "first")
    for extra in ("activity_id", "activity_type", "media", "status", "collection_method_name", "collection_equipment", "analytical_method_name", "sample_fraction", "depth_val", "activity_comment"):
        if extra in raw.columns:
            agg_spec[extra] = (extra, "first")

    visits = raw.groupby(["site", "time_utc"], as_index=False).agg(**agg_spec)
    dates = pd.to_datetime(visits["solar_day"], unit="D", origin="unix")
    sr_min = np.array([solar_boundaries(lat, d)[0] for lat, d in zip(visits["lat"], dates, strict=True)])
    ss_min = np.array([solar_boundaries(lat, d)[1] for lat, d in zip(visits["lat"], dates, strict=True)])
    tod_min = visits["solar_hr"].to_numpy() * 60.0
    visits["rel_sr_hr"] = (tod_min - sr_min) / 60.0
    in_daylight = (tod_min >= sr_min) & (tod_min <= ss_min)
    in_predawn_2h = (tod_min >= sr_min - 120.0) & (tod_min < sr_min)
    in_work_08_17 = visits["local_clock_hr"].between(8.0, 17.0)
    in_morning_08_12 = visits["local_clock_hr"].between(8.0, 12.0, inclusive="left")
    in_afternoon_12_17 = visits["local_clock_hr"].between(12.0, 17.0)
    hist_local = [int(np.sum((visits["local_clock_hr"] >= h) & (visits["local_clock_hr"] < h + 1))) for h in range(24)]
    hist_solar = [int(np.sum((visits["solar_hr"] >= h) & (visits["solar_hr"] < h + 1))) for h in range(24)]
    info = {
        "n_visits": len(visits),
        "n_sites": int(visits["site"].nunique()),
        "n_huc2": int(visits["huc2"].nunique()) if "huc2" in visits.columns else None,
        "years": [int(visits["year"].min()), int(visits["year"].max())] if len(visits) else [],
        "local_clock_median_hr": float(visits["local_clock_hr"].median()),
        "local_clock_iqr_hr": [float(visits["local_clock_hr"].quantile(0.25)), float(visits["local_clock_hr"].quantile(0.75))],
        "solar_median_hr": float(visits["solar_hr"].median()),
        "solar_iqr_hr": [float(visits["solar_hr"].quantile(0.25)), float(visits["solar_hr"].quantile(0.75))],
        "rel_sr_median_hr": float(visits["rel_sr_hr"].median()),
        "pct_daylight": float(100.0 * in_daylight.mean()),
        "pct_work_08_17_local": float(100.0 * in_work_08_17.mean()),
        "pct_morning_08_12_local": float(100.0 * in_morning_08_12.mean()),
        "pct_afternoon_12_17_local": float(100.0 * in_afternoon_12_17.mean()),
        "pct_predawn_2h": float(100.0 * in_predawn_2h.mean()),
        "n_predawn_2h": int(in_predawn_2h.sum()),
        "hourly_hist_local": hist_local,
        "hourly_hist_solar": hist_solar,
    }
    return visits, info


def audit_real_wqp_and_ea_grab_logs(df_nights: pd.DataFrame) -> dict:
    """Comprehensive Round-2 WQP independent-reference audit + official UK EA WQA clock audit."""
    wqp_iv_p = DATA / "raw_wqp" / "wqp_iv139_2021_2024_v5.parquet"
    wqp_all_p = DATA / "raw_wqp" / "wqp_conus397_2015_2024_v5.parquet"
    uk_ea_p = DATA / "raw_wqp" / "uk_ea_wqa_2012_2024_v5.parquet"

    if not wqp_iv_p.exists():
        return {"available": False}

    raw_iv = pd.read_parquet(wqp_iv_p)
    raw_all = pd.read_parquet(wqp_all_p) if wqp_all_p.exists() else pd.DataFrame()

    # Exact raw-cache metadata hygiene breakdown (before clean filtering)
    raw_iv_filter_audit = {
        "total_warm_rows": len(raw_iv),
        "by_status": {str(k): int(v) for k, v in raw_iv["status"].value_counts(dropna=False).items()},
        "by_activity_type": {str(k): int(v) for k, v in raw_iv["activity_type"].value_counts(dropna=False).items()},
        "by_media": {str(k): int(v) for k, v in raw_iv["media"].replace("", "<missing>").value_counts(dropna=False).items()},
        "n_sediment_rows_excluded": int((raw_iv["media"] == "Sediment").sum()),
        "n_preliminary_rows_excluded": int((raw_iv["status"] != "Accepted").sum()),
        "n_non_routine_or_qc_rows_excluded": int((raw_iv["activity_type"] != "Sample-Routine").sum()),
    }

    # Strict clean filter: Accepted + Sample-Routine + Water
    clean_iv_mask = (raw_iv["status"] == "Accepted") & (raw_iv["activity_type"] == "Sample-Routine") & (raw_iv["media"] == "Water")
    clean_iv = raw_iv.loc[clean_iv_mask].copy()
    raw_iv_filter_audit["n_clean_accepted_routine_water_rows"] = len(clean_iv)

    clean_all_mask = (raw_all["status"] == "Accepted") & (raw_all["activity_type"] == "Sample-Routine") & (raw_all["media"] == "Water")
    clean_all = raw_all.loc[clean_all_mask].copy()

    iv_visits_all, iv_clock_all = summarize_clock_df(raw_iv)
    _, iv_clock_clean = summarize_clock_df(clean_iv)
    _, conus_clock_all = summarize_clock_df(raw_all)
    _, conus_clock_clean = summarize_clock_df(clean_all)

    # Pair all IV visits (with clean flag attached!) against raw USGS STAC continuous UTC sonde readings
    us_nights = df_nights[df_nights["network"] == "USGS"].set_index(["site", "day_index"])
    clean_keys = set(zip(clean_iv["site"], clean_iv["time_utc"], strict=True))
    clean_med_map = clean_iv.groupby(["site", "time_utc"])["do_grab"].median().to_dict()

    paired_rows = []
    for site, s_grp in iv_visits_all.groupby("site"):
        pq_f = DATA / "raw_usgs_stac" / f"{site}.parquet"
        if not pq_f.exists():
            continue
        ts, vals = read_station_utc("USGS", str(site))
        sec_sonde = (ts - EPOCH).total_seconds().to_numpy()
        for v in s_grp.itertuples(index=False):
            t_v = (v.time_utc - EPOCH).total_seconds()
            ix = int(np.searchsorted(sec_sonde, t_v))
            best_i = None
            best_dt = 1801.0
            for c in (ix - 1, ix):
                if 0 <= c < len(sec_sonde):
                    dt = abs(sec_sonde[c] - t_v)
                    if dt < best_dt:
                        best_dt = dt
                        best_i = c
            sonde_do = float(vals[best_i]) if best_i is not None and best_dt <= 1800.0 else np.nan
            key = (str(site), int(v.solar_day))
            has_night = key in us_nights.index
            night_row = us_nights.loc[key] if has_night else None
            is_clean = (str(site), v.time_utc) in clean_keys
            do_val = float(clean_med_map[(str(site), v.time_utc)]) if is_clean else float(v.do_grab)
            cm = str(getattr(v, "collection_method_name", "") or "")
            eq = str(getattr(v, "collection_equipment", "") or "")
            is_cross_section_method = bool(is_clean and (cm not in SHARED_POINT_METHODS) and (eq not in SHARED_POINT_EQUIP))
            paired_rows.append(
                {
                    "site": str(site),
                    "huc2": str(v.huc2),
                    "time_utc": v.time_utc,
                    "solar_day": int(v.solar_day),
                    "year": int(v.year),
                    "local_clock_hr": float(v.local_clock_hr),
                    "solar_hr": float(v.solar_hr),
                    "rel_sr_hr": float(v.rel_sr_hr),
                    "is_clean_accepted_routine_water": is_clean,
                    "is_cross_section_method": is_cross_section_method,
                    "activity_id": str(getattr(v, "activity_id", "")),
                    "collection_method_name": cm,
                    "collection_equipment": eq,
                    "analytical_method_name": str(getattr(v, "analytical_method_name", "")),
                    "sample_fraction": str(getattr(v, "sample_fraction", "")),
                    "do_grab": do_val,
                    "do_sonde": sonde_do,
                    "dt_min": float(best_dt / 60.0) if best_i is not None and best_dt <= 1800.0 else np.nan,
                    "has_matched_night": has_night,
                    "night_min_loro": float(night_row["night_min_loro"]) if has_night else np.nan,
                    "predawn_sonde": float(night_row["predawn"]) if has_night else np.nan,
                    "t5_actionable_2h": bool(night_row["t5_actionable_2h"]) if has_night else False,
                }
            )
    pdf = pd.DataFrame(paired_rows)
    pdf.to_parquet(PROC / "v5_wqp_paired_visits.parquet", index=False)
    pdf.to_parquet(PROC / "v4_wqp_paired_visits.parquet", index=False)

    # 1) Unfiltered v4 archive parity (explicitly disclosing same-minute, identical-value & 0 predawn 4-6 pairs)
    co_all = pdf.dropna(subset=["do_grab", "do_sonde"]).copy()
    co_all["same_min"] = co_all["dt_min"] == 0.0
    co_all["ident_val"] = np.abs(co_all["do_sonde"] - co_all["do_grab"]) < 1e-9

    # 2) Strictly clean Accepted + Sample-Routine + Water pairings
    co_cl = co_all[co_all["is_clean_accepted_routine_water"]].copy()
    co_cl_same_min = co_cl[co_cl["same_min"]]
    co_cl_nonzero_dt = co_cl[~co_cl["same_min"]]
    co_cl_ident = co_cl[co_cl["ident_val"]]
    co_cl_nonident = co_cl[~co_cl["ident_val"]]
    co_cl_xsec = co_cl[co_cl["is_cross_section_method"]]
    co_cl_xsec_nonident = co_cl[co_cl["is_cross_section_method"] & (~co_cl["ident_val"])]

    # Threshold neighborhood (4-6 mg/L) and persistent (>=2h) event classification agreement
    nb_cl = co_cl[co_cl["do_grab"].between(4.0, 6.0) | co_cl["do_sonde"].between(4.0, 6.0)]
    nb_xsec = co_cl_xsec[co_cl_xsec["do_grab"].between(4.0, 6.0) | co_cl_xsec["do_sonde"].between(4.0, 6.0)]
    pers_cl = co_cl[co_cl["has_matched_night"] & co_cl["t5_actionable_2h"]]
    predawn_4_6_all = int(((co_all["rel_sr_hr"] >= -2.0) & (co_all["rel_sr_hr"] < 0.0) & (co_all["do_grab"].between(4.0, 6.0) | co_all["do_sonde"].between(4.0, 6.0))).sum())
    predawn_4_6_cl = int(((co_cl["rel_sr_hr"] >= -2.0) & (co_cl["rel_sr_hr"] < 0.0) & (co_cl["do_grab"].between(4.0, 6.0) | co_cl["do_sonde"].between(4.0, 6.0))).sum())

    # Per-method breakdown (clean pairs)
    by_method = []
    for cm, g_m in co_cl.groupby(co_cl["collection_method_name"].replace("", "<unspecified>")):
        if len(g_m) >= 5:
            bm = _pair_metrics_block(g_m)
            bm["collection_method"] = str(cm)
            bm["same_minute_n"] = int(g_m["same_min"].sum())
            bm["identical_value_n"] = int(g_m["ident_val"].sum())
            bm["identical_value_pct"] = float(100.0 * g_m["ident_val"].mean())
            bm["classified_cross_section"] = bool(cm not in SHARED_POINT_METHODS)
            by_method.append(bm)
    by_method.sort(key=lambda x: -x["n_pairs"])

    # Official UK Environment Agency Water Quality Archive clock audit (England-specific!)
    uk_clock_block: dict = {"available": False}
    if uk_ea_p.exists():
        uk_raw = pd.read_parquet(uk_ea_p)
        uk_rout = uk_raw[uk_raw["is_routine_statutory"]].copy()
        _, uk_all_info = summarize_clock_df(uk_raw, has_huc2=False)
        _, uk_rout_info = summarize_clock_df(uk_rout, has_huc2=False)
        uk_clock_block = {
            "available": True,
            "all_river_do_2012_2024": uk_all_info,
            "routine_statutory_2012_2024": uk_rout_info,
            "n_raw_rows": len(uk_raw),
            "n_routine_statutory_rows": len(uk_rout),
            "top_purposes": {str(k): int(v) for k, v in uk_raw["purpose"].value_counts().head(8).items()},
        }

    return {
        "available": True,
        "raw_iv_metadata_filter_audit": raw_iv_filter_audit,
        "iv139_2021_2024_clock_all": iv_clock_all,
        "iv139_2021_2024_clock_clean": iv_clock_clean,
        "conus397_2015_2024_clock_all": conus_clock_all,
        "conus397_2015_2024_clock_clean": conus_clock_clean,
        "uk_ea_wqa_clock": uk_clock_block,
        "colocated_audit": {
            "raw_unfiltered_v4_parity": {
                **_pair_metrics_block(co_all),
                "same_minute_n": int(co_all["same_min"].sum()),
                "identical_value_n": int(co_all["ident_val"].sum()),
                "same_minute_and_identical_n": int((co_all["same_min"] & co_all["ident_val"]).sum()),
                "predawn_2h_4_to_6_mgL_n": predawn_4_6_all,
            },
            "clean_accepted_routine_water_all": {
                **_pair_metrics_block(co_cl),
                "same_minute_n": int(co_cl["same_min"].sum()),
                "nonzero_dt_n": int((~co_cl["same_min"]).sum()),
                "identical_value_n": int(co_cl["ident_val"].sum()),
                "same_minute_and_identical_n": int((co_cl["same_min"] & co_cl["ident_val"]).sum()),
                "predawn_2h_4_to_6_mgL_n": predawn_4_6_cl,
            },
            "clean_same_minute_only": _pair_metrics_block(co_cl_same_min),
            "clean_nonzero_offset_0_to_30min": _pair_metrics_block(co_cl_nonzero_dt),
            "clean_identical_values_only": _pair_metrics_block(co_cl_ident),
            "clean_non_identical_pairs": _pair_metrics_block(co_cl_nonident),
            "clean_cross_section_methods_only": {
                **_pair_metrics_block(co_cl_xsec),
                "same_minute_n": int(co_cl_xsec["same_min"].sum()),
                "identical_value_n": int(co_cl_xsec["ident_val"].sum()),
            },
            "clean_cross_section_non_identical": _pair_metrics_block(co_cl_xsec_nonident),
            "threshold_neighborhood_4_to_6_mgL_clean": _pair_metrics_block(nb_cl),
            "threshold_neighborhood_4_to_6_mgL_xsec": _pair_metrics_block(nb_xsec),
            "persistent_actionable_2h_visit_pairs_clean": _pair_metrics_block(pers_cl),
            "by_collection_method_clean": by_method,
            "metadata_limitations_note": (
                "Public WQP resultPhysChem records include ActivityTypeCode, ResultStatusIdentifier, ActivityMediaName, "
                "SampleCollectionMethod, SampleCollectionEquipment, and ResultAnalyticalMethod, allowing exclusion of QC "
                "replicates, preliminary rows, non-water media (2 sediment rows), and single-point/autosampler/pump methods. "
                "However, WQP does not provide an explicit binary flag separating independent blind cross-section meters "
                "from USGS continuous-monitor calibration/fouling inspection visits, and 0 co-located pairs occur in the "
                "pre-dawn 2-h window within 4-6 mg/L. Moreover, Wagner et al. (2006) ±0.20 mg/L is a calibration/fouling check "
                f"criterion rather than a median-error benchmark ({_pair_metrics_block(co_cl)['pct_within_0p2_mgL']:.1f}% of clean "
                f"pairs and {_pair_metrics_block(co_cl_xsec_nonident)['pct_within_0p2_mgL']:.1f}% of non-identical cross-section pairs fall within ±0.20 mg/L)."
            ),
        },
        "actual_agency_visit_detection_raw_v4_parity": _site_night_detection_block(pdf[pdf["has_matched_night"]]),
        "actual_agency_visit_detection_clean_accepted_routine_water": _site_night_detection_block(
            pdf[pdf["has_matched_night"] & pdf["is_clean_accepted_routine_water"]]
        ),
    }


def main() -> None:
    RES.mkdir(parents=True, exist_ok=True)
    TBL.mkdir(parents=True, exist_ok=True)
    PROC.mkdir(parents=True, exist_ok=True)

    all_records: list[dict] = []
    all_audits: list[dict] = []
    all_attrition: list[dict] = []
    all_true_episodes: list[dict] = []

    for net in ("USGS", "EA"):
        meta = read_candidates(net)
        print(f"Evaluating {net} ({len(meta)} screened stations) on raw UTC timestamps with full true-episode tracking...", flush=True)
        for row in meta.itertuples(index=False):
            recs, aud, att, eps = evaluate_station_full(
                net, row.site, str(row.cluster), float(row.lat), float(row.lon),
                detailed_episodes=True, collect_true_episodes=True,
            )
            all_records.extend(recs)
            all_audits.append(aud)
            all_attrition.extend(att)
            all_true_episodes.extend(eps)
        print(
            f"  Completed {net}: {sum(a['matched_nights'] for a in all_audits if a['network'] == net):,} matched site-nights, "
            f"{sum(1 for e in all_true_episodes if e['network'] == net and e['threshold'] == 5):,} warm-season <5 mg/L true contiguous episodes",
            flush=True,
        )

    df_nights = pd.DataFrame(all_records)
    df_audits = pd.DataFrame(all_audits)
    df_attr = pd.DataFrame(all_attrition)
    df_eps = pd.DataFrame(all_true_episodes)

    df_nights.to_parquet(PROC / "v5_nocturnal_site_nights.parquet", index=False)
    df_nights.to_parquet(PROC / "v4_nocturnal_site_nights.parquet", index=False)
    df_eps.to_parquet(PROC / "v5_true_contiguous_episodes.parquet", index=False)
    df_audits.to_csv(TBL / "table_s1_station_coverage_attrition.csv", index=False)

    print("Summarizing primary LORO, tolerance, persistence, censoring & KM duration...", flush=True)
    loro_summary = summarize_loro_primary(df_nights)

    print("Summarizing true contiguous cross-midnight episodes, missingness bounds, bootstrap CIs & confirmation delays...", flush=True)
    true_ep_summary = summarize_true_episodes_and_confirmation(df_nights, df_eps)

    print("Running out-of-sample region/site holdout & cross-Atlantic transfer...", flush=True)
    holdout = run_holdout_validation(df_nights)

    print("Running 15/30/60-min cadence downsampling + nadir drift + fault injection...", flush=True)
    downsampling = run_cadence_downsampling(df_audits)

    print("Summarizing coverage & attrition...", flush=True)
    attrition = summarize_attrition(df_audits, df_attr)

    print("Auditing rich WQP discrete grab logs & official UK EA WQA grab clock...", flush=True)
    wqp_audit = audit_real_wqp_and_ea_grab_logs(df_nights)

    receipt = {
        "version": "v5",
        "loro_primary": loro_summary,
        "true_contiguous_episodes_and_delays": true_ep_summary,
        "holdout_validation": holdout,
        "cadence_downsampling": downsampling,
        "coverage_attrition": attrition,
        "real_wqp_grab_audit": wqp_audit,
    }
    out_path = RES / "11_loro_and_sensitivity.json"
    out_path.write_text(json.dumps(receipt, indent=2, allow_nan=True) + "\n", encoding="utf-8")

    # Immediate verification printout
    for net in ("USGS", "EA"):
        b5 = loro_summary[net]["thresholds"]["5"]
        te5 = true_ep_summary[net]
        d5 = te5["deduplicated_cross_day_by_threshold"]["5"]
        cn = te5["consecutive_actionable_night_audit"]
        cd = te5["telemetry_confirmation_delay_audit_lt5"]["by_delay_min"]
        print(
            f"\n[{net} <5 mg/L] LORO pos={b5['loro_n_ref_pos']:,} (dropped={b5['shared_minus_loro_dropped_nights']}) | "
            f"gain={b5['loro_dawn_minus_afternoon_95_pp'][0]:+.2f} pp | "
            f"Consec night pairs separated={cn['temporally_separated_pairs']:,}/{cn['consecutive_night_pairs']:,} ({cn['temporally_separated_pct']:.1f}%)",
            flush=True,
        )
        print(
            f"  Dedup true episodes (common nights): n={d5['n_dedup_episodes_common_nights']:,} | "
            f"KM med={d5['km_dedup_cross_day']['median_hr']} h (boot CI {d5['km_dedup_cross_day']['bootstrap_ci95'].get('median_hr')}) | "
            f"Lower/Mid/Upper med={d5['missingness_lower_median_iqr_hr'][1]:.2f} / {d5['midpoint_median_iqr_hr'][1]:.2f} / {d5['missingness_upper_median_iqr_hr'][1]:.2f} h",
            flush=True,
        )
        for dm in ("30", "60", "120"):
            r = cd[dm]
            print(
                f"  Confirm {dm:>3s}m: nom_nadir_lead={r['matched_night_nominal_median_lead_nadir_hr']:.2f}h ({r['matched_night_nominal_pre_nadir_strict_pct']:.1f}% pre-nadir) | "
                f"dedup_nadir_lead={r['dedup_episodic_median_lead_nadir_hr']:.2f}h ({r['dedup_episodic_pre_nadir_pct']:.1f}%) | "
                f"short<2h FA={r['short_lt2h_false_alarm_rate_pct']:.1f}% | act>=2h miss={r['actionable_ge2h_miss_rate_pct']:.2f}%",
                flush=True,
            )
    if wqp_audit.get("available"):
        ca = wqp_audit["colocated_audit"]
        print(
            f"\n[WQP Clean Audit] n={ca['clean_accepted_routine_water_all']['n_pairs']} (r={ca['clean_accepted_routine_water_all']['pearson_r']:.4f}) | "
            f"xsec={ca['clean_cross_section_methods_only']['n_pairs']} (r={ca['clean_cross_section_methods_only']['pearson_r']:.4f}) | "
            f"4-6mgL n={ca['threshold_neighborhood_4_to_6_mgL_clean']['n_pairs']} agree={ca['threshold_neighborhood_4_to_6_mgL_clean']['binary_lt5_agreement_pct']:.1f}% | "
            f"predawn 4-6={ca['clean_accepted_routine_water_all']['predawn_2h_4_to_6_mgL_n']}",
            flush=True,
        )
        raw_d = wqp_audit["actual_agency_visit_detection_raw_v4_parity"]
        cl_d = wqp_audit["actual_agency_visit_detection_clean_accepted_routine_water"]
        print(
            f"[Site-Night Denominators] Raw parity: {raw_d['n_matched_visits']} visits = {raw_d['n_distinct_site_solar_days']} site-days | "
            f"pos={raw_d['visit_level_lt5_positive_visits']} visits = {raw_d['lt5_n_distinct_site_nights']} nights | "
            f"act={raw_d['visit_level_actionable_2h_visits']} visits = {raw_d['actionable_2h_n_distinct_site_nights']} nights",
            flush=True,
        )
        print(
            f"[Site-Night Clean] {cl_d['n_matched_visits']} visits = {cl_d['n_distinct_site_solar_days']} site-days | "
            f"pos={cl_d['lt5_n_distinct_site_nights']} nights (det {cl_d['lt5_grab_first_visit_recall_pct']:.1f}%) | "
            f"act={cl_d['actionable_2h_n_distinct_site_nights']} nights (det {cl_d['actionable_2h_grab_first_visit_recall_pct']:.1f}%)",
            flush=True,
        )
        if wqp_audit["uk_ea_wqa_clock"].get("available"):
            ukc = wqp_audit["uk_ea_wqa_clock"]["routine_statutory_2012_2024"]
            print(
                f"[UK EA WQA Official Clock] {ukc['n_visits']:,} routine/statutory visits across {ukc['n_sites']:,} sites | "
                f"median local={ukc['local_clock_median_hr']:.2f}h, solar={ukc['solar_median_hr']:.2f}h | "
                f"08-17h={ukc['pct_work_08_17_local']:.1f}% | predawn2h={ukc['pct_predawn_2h']:.2f}%",
                flush=True,
            )


if __name__ == "__main__":
    main()
