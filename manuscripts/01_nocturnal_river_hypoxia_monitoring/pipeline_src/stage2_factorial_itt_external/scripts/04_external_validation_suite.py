"""Step 04 (v6): Substantive New Public Incremental External Validation Suite for Nature Water:
  1. STRICTLY POST-DESIGN UNSEEN VALIDATION SEASONS:
     - USGS 2025 (95.5% Approved 'A') and USGS 2026 (Provisional 'P') across ALL 139 design stations,
       freezing <=2024 (for 2025) and <=2025 (for 2026) clocks & rankings strictly prior to April 1!
     - UK EA 2026 across ALL 65 design stations, freezing <=2025 clocks & rankings strictly prior to April 1!
  2. REAL PRE-DAWN DUAL-SENSOR INDEPENDENT REFERENCE VERIFICATION (Closing WQP's 0 pre-dawn gap!):
     - USGS nationwide dual co-located continuous DO freshwater river stations (S1 vs S2)
     - UK EA co-located independent continuous river sonde pairs (<=0.5 km, S1 vs S2)
     -> Computes daytime vs PRE-DAWN agreement, PRE-DAWN 4-6 mg/L threshold-neighborhood agreement & kappa,
        AND CROSS-INSTRUMENT LORO (Probe S1 schedule evaluated strictly against INDEPENDENT Probe S2 truth!).
  3. COMPLETELY UNSEEN HELD-OUT INDEPENDENT CONTINUOUS RIVER COHORT (Never touched in v5 design or 397-site discovery!):
     - Zero-touch external validation of LORO dawn/first-light recall gains AND April-1 ITT 4x2 factorial
       (Random vs Simple History vs Composite x Agency Clock vs First-Light) across 2022-2025!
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
V6_DATA = V6_DIR / "data"
V6_RES = V6_DIR / "results"
V6_TBL = V6_DIR / "tables"

EPOCH = pd.Timestamp("1970-01-01", tz="UTC")
RNG_SEED = 20261128
N_MC = 400
N_RANK_DRAWS = 50
DAYTIME_VISIT_USD = 200.0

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


def nearest_idx(solar: np.ndarray, target: float, tol: float) -> int | None:
    ix = int(np.searchsorted(solar, target))
    best_i, best_d = None, tol + 1.0
    for c in (ix - 1, ix):
        if 0 <= c < len(solar):
            d = abs(solar[c] - target)
            if d < best_d:
                best_d, best_i = d, c
    return best_i if (best_i is not None and best_d <= tol + 1e-6) else None


def cr1_ratio_ci(num: np.ndarray, den: np.ndarray, groups: np.ndarray) -> tuple[float, float, float]:
    ug = np.unique(groups)
    G = len(ug)
    tot_d = float(den.sum())
    rate = 100.0 * float(num.sum()) / max(1e-9, tot_d)
    if G < 2 or tot_d <= 0:
        return rate, rate, rate
    d_bar = tot_d / G
    u = np.array([(100.0 / d_bar) * (float(num[groups == g].sum()) - (rate / 100.0) * float(den[groups == g].sum())) for g in ug])
    se = float(np.sqrt((G / (G - 1)) * np.sum(u**2) / (G * G)))
    tc = float(stats.t.ppf(0.975, G - 1))
    return rate, rate - tc * se, rate + tc * se


def cr1_ratio_paired_diff(y_a: np.ndarray, b_a: np.ndarray, y_r: np.ndarray, b_r: np.ndarray, groups: np.ndarray) -> dict:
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


def cohen_kappa_binary(a: np.ndarray, b: np.ndarray) -> tuple[float, float]:
    n = len(a)
    if n == 0:
        return np.nan, np.nan
    agree = float(np.mean(a == b))
    pa = float(np.mean(a))
    pb = float(np.mean(b))
    pe = pa * pb + (1.0 - pa) * (1.0 - pb)
    kappa = (agree - pe) / (1.0 - pe) if (1.0 - pe) > 1e-9 else 1.0
    return 100.0 * agree, float(kappa)


def extract_episodes_and_sy(
    ts: pd.DatetimeIndex,
    values: np.ndarray,
    site: str,
    cluster: str,
    lat: float,
    lon: float,
    yr: int,
    thr: float = 5.0,
) -> tuple[dict, list[dict]]:
    """Build one 184-day real warm-season calendar site-year record AND common-support LORO night records
    directly from UTC timestamps and DO values!
    """
    slots_all = ("predawn", "sr_p30", "morning07", "morning08", "overpass", "midday12", "afternoon", "latepm16", "evening20")
    cal_dates = pd.date_range(f"{yr}-05-01", f"{yr}-10-31", freq="D")
    cal_days = ((cal_dates - pd.Timestamp("1970-01-01")).days).to_numpy(dtype=int)
    n_cal = len(cal_days)

    empty_sy = {
        "site": site,
        "cluster": cluster,
        "year": yr,
        "lat": lat,
        "lon": lon,
        "n_cal_days": n_cal,
        "n_active_days": 0,
        "empirical_uptime_pct": 0.0,
        "n_true_act_eps": 0,
        "has_any_act": False,
        "ep_meta": {},
        "slot_val": {c: np.full(n_cal, np.nan, dtype=float) for c in slots_all},
        "slot_act_ep": {c: np.zeros(n_cal, dtype=int) for c in slots_all},
    }
    if len(ts) < 20:
        return empty_sy, []

    solar = (ts - EPOCH).total_seconds().to_numpy() / 60.0 + 4.0 * lon
    yr_lo = cal_days[0] * 1440.0 - 720.0
    yr_hi = (cal_days[-1] + 1) * 1440.0 + 720.0
    i0, i1 = np.searchsorted(solar, [yr_lo, yr_hi])
    if i1 - i0 < 20:
        return empty_sy, []

    sol_y = solar[i0:i1]
    val_y = values[i0:i1]
    diffs = np.diff(sol_y)
    small = np.rint(diffs[(diffs >= 1) & (diffs <= 65)]).astype(int)
    if len(small) < 20:
        return empty_sy, []
    step = int(np.bincount(small).argmax())
    max_gap = 1.5 * step
    tol = 0.55 * step

    # Assign true contiguous cross-midnight episode IDs
    low = val_y < thr
    ep_y = np.zeros(len(val_y), dtype=int)
    ep_meta: dict[int, dict] = {}
    if low.any():
        edges = np.flatnonzero(np.diff(np.r_[False, low, False]))
        cur = 0
        for s_raw, e_raw in zip(edges[::2], edges[1::2], strict=True):
            if e_raw - s_raw > 1:
                breaks = np.flatnonzero(np.diff(sol_y[s_raw:e_raw]) > max_gap + 1e-6)
                sub_s = np.r_[s_raw, s_raw + breaks + 1]
                sub_e = np.r_[s_raw + breaks + 1, e_raw]
            else:
                sub_s, sub_e = np.array([s_raw]), np.array([e_raw])
            for gs, ge in zip(sub_s, sub_e, strict=True):
                gs_i, ge_i = int(gs), int(ge - 1)
                cur += 1
                ep_y[gs_i : ge_i + 1] = cur
                t_start = float(sol_y[gs_i])
                t_last = float(sol_y[ge_i])
                hit_l = bool(gs_i == 0 or (sol_y[gs_i] - sol_y[gs_i - 1] > max_gap + 1e-6))
                hit_r = bool(ge_i == len(val_y) - 1 or (sol_y[ge_i + 1] - sol_y[ge_i] > max_gap + 1e-6))
                est_min = (t_last - t_start) + (0.5 * step if not hit_l else 0.0) + (0.5 * step if not hit_r else 0.0)
                n_obs = ge_i - gs_i + 1
                act_2h = bool(n_obs >= 2 and est_min >= 120.0 - 1e-6)
                if act_2h and t_last >= cal_days[0] * 1440.0 and t_start < (cal_days[-1] + 1) * 1440.0:
                    # Check 60-min & 120-min confirmation
                    ep_t = sol_y[gs_i : ge_i + 1]
                    ep_v = val_y[gs_i : ge_i + 1]
                    t_nad = float(ep_t[int(np.argmin(ep_v))])
                    c60 = next((float(t) for t in ep_t if t - t_start >= 60.0 - 1e-6), np.nan)
                    c120 = next((float(t) for t in ep_t if t - t_start >= 120.0 - 1e-6), np.nan)
                    ep_meta[cur] = {
                        "dur_mid_hr": float(est_min / 60.0),
                        "is_episodic_lt24h": bool(est_min < 24.0 * 60.0),
                        "confirm_60m_ok": bool(np.isfinite(c60)),
                        "lead_nadir_60m_hr": float((t_nad - c60) / 60.0) if np.isfinite(c60) else np.nan,
                        "confirm_120m_ok": bool(np.isfinite(c120)),
                        "lead_nadir_120m_hr": float((t_nad - c120) / 60.0) if np.isfinite(c120) else np.nan,
                    }

    days_present = set(np.floor(sol_y / 1440.0).astype(int))
    n_active_days = sum(1 for d in cal_days if d in days_present)

    slot_val = {c: np.full(n_cal, np.nan, dtype=float) for c in slots_all}
    slot_act_ep = {c: np.zeros(n_cal, dtype=int) for c in slots_all}
    loro_nights = []

    for di, (day, dt) in enumerate(zip(cal_days, cal_dates, strict=True)):
        rise, _ = solar_boundaries(lat, dt)
        _, prev_ss = solar_boundaries(lat, dt - pd.Timedelta(days=1))
        n_start = (day - 1) * 1440.0 + prev_ss
        n_end = day * 1440.0 + rise

        for col in slots_all:
            if col == "predawn":
                t_tar = n_end - 30.0
            elif col == "sr_p30":
                t_tar = n_end + 30.0
            elif col == "evening20":
                t_tar = (day - 1) * 1440.0 + FIXED_SLOT_SOLAR_MIN[col]
            else:
                t_tar = day * 1440.0 + FIXED_SLOT_SOLAR_MIN[col]
            ci = nearest_idx(sol_y, t_tar, tol)
            if ci is not None:
                v = float(val_y[ci])
                slot_val[col][di] = v
                if v < thr and int(ep_y[ci]) in ep_meta:
                    slot_act_ep[col][di] = int(ep_y[ci])

        # Check complete night + common-support for LORO evaluation
        b_n, e_n = np.searchsorted(sol_y, [n_start, n_end])
        if e_n - b_n >= 4:
            nt = sol_y[b_n:e_n]
            nv = val_y[b_n:e_n]
            ok_gaps = (nt[0] - n_start <= max_gap + 1e-6) and (n_end - nt[-1] <= max_gap + 1e-6) and (np.diff(nt).max() <= max_gap + 1e-6)
            v_pd = slot_val["predawn"][di]
            v_af = slot_val["afternoon"][di]
            v_ov = slot_val["overpass"][di]
            v_fl = slot_val["sr_p30"][di]
            if ok_gaps and np.isfinite(v_pd) and np.isfinite(v_af) and np.isfinite(v_ov):
                ci_pd = nearest_idx(sol_y, n_end - 30.0, tol)
                # Leave-one-reading-out night minimum (dropping candidate pre-dawn index!)
                if ci_pd is not None and b_n <= ci_pd < e_n:
                    nv_loro = np.delete(nv, ci_pd - b_n)
                else:
                    nv_loro = nv
                loro_pos = bool(len(nv_loro) > 0 and float(nv_loro.min()) < thr)
                loro_nights.append(
                    {
                        "site": site,
                        "cluster": cluster,
                        "year": yr,
                        "loro_pos": loro_pos,
                        "hit_pd": bool(v_pd < thr),
                        "hit_fl": bool(np.isfinite(v_fl) and v_fl < thr),
                        "hit_ov": bool(v_ov < thr),
                        "hit_af": bool(v_af < thr),
                    }
                )

    sy = {
        "site": site,
        "cluster": cluster,
        "year": yr,
        "lat": lat,
        "lon": lon,
        "n_cal_days": n_cal,
        "n_active_days": n_active_days,
        "empirical_uptime_pct": float(100.0 * n_active_days / n_cal),
        "n_true_act_eps": len(ep_meta),
        "has_any_act": len(ep_meta) > 0,
        "ep_meta": ep_meta,
        "slot_val": slot_val,
        "slot_act_ep": slot_act_ep,
    }
    return sy, loro_nights


def summarize_loro_nights(nights: list[dict]) -> dict:
    if not nights:
        return {"n_common_nights": 0}
    df = pd.DataFrame(nights)
    cl = df["cluster"].to_numpy(dtype=str)
    pos = df["loro_pos"].to_numpy(dtype=float)
    neg = 1.0 - pos
    h_pd = df["hit_pd"].to_numpy(dtype=float)
    h_fl = df["hit_fl"].to_numpy(dtype=float)
    h_ov = df["hit_ov"].to_numpy(dtype=float)
    h_af = df["hit_af"].to_numpy(dtype=float)

    rec_pd = cr1_ratio_ci(h_pd * pos, pos, cl)
    rec_fl = cr1_ratio_ci(h_fl * pos, pos, cl)
    rec_ov = cr1_ratio_ci(h_ov * pos, pos, cl)
    rec_af = cr1_ratio_ci(h_af * pos, pos, cl)
    fa_pd = cr1_ratio_ci(h_pd * neg, neg, cl)
    fa_fl = cr1_ratio_ci(h_fl * neg, neg, cl)
    gain_pd_af = cr1_ratio_paired_diff(h_pd * pos, pos, h_af * pos, pos, cl)
    gain_fl_af = cr1_ratio_paired_diff(h_fl * pos, pos, h_af * pos, pos, cl)

    return {
        "n_sites": int(df["site"].nunique()),
        "n_clusters": int(df["cluster"].nunique()),
        "n_common_nights": len(df),
        "n_loro_pos_nights": int(pos.sum()),
        "recall_1430_pct": [round(x, 2) for x in rec_af],
        "recall_1030_pct": [round(x, 2) for x in rec_ov],
        "recall_first_light_sr_p30_pct": [round(x, 2) for x in rec_fl],
        "recall_predawn_sr_m30_pct": [round(x, 2) for x in rec_pd],
        "ref_neg_alarm_predawn_pct": round(fa_pd[0], 3),
        "ref_neg_alarm_first_light_pct": round(fa_fl[0], 3),
        "paired_gain_predawn_vs_1430_pp": [round(gain_pd_af["diff"], 2), round(gain_pd_af["ci95"][0], 2), round(gain_pd_af["ci95"][1], 2)],
        "paired_gain_first_light_vs_1430_pp": [round(gain_fl_af["diff"], 2), round(gain_fl_af["ci95"][0], 2), round(gain_fl_af["ci95"][1], 2)],
    }


def evaluate_external_factorial(
    prior_sy_list: list[dict],
    eval_sy_list: list[dict],
    clk_weights: dict[str, float],
    label: str,
) -> dict:
    """Zero-touch prospective April-1 ITT 4x2 factorial evaluation on unseen season(s) or unseen river cohort!"""
    rng = np.random.default_rng(RNG_SEED)
    eval_sy = sorted(eval_sy_list, key=lambda s: (s["year"], s["site"]))
    n_sy = len(eval_sy)
    eval_years = sorted({s["year"] for s in eval_sy})
    clusters_sy = np.array([s["cluster"] for s in eval_sy], dtype=str)
    by_sy = np.array([f"{s['cluster']}_{s['year']}" for s in eval_sy], dtype=str)
    imp_ind = np.array([1.0 if s["has_any_act"] else 0.0 for s in eval_sy], dtype=float)
    n_imp = int(imp_ind.sum())
    tot_eps = sum(s["n_true_act_eps"] for s in eval_sy)

    clk_cols = list(clk_weights.keys())
    clk_probs = np.array([clk_weights[c] for c in clk_cols], dtype=float)
    clk_probs /= clk_probs.sum()
    u_clk = clk_weights.get("predawn", 0.0) * 1.75 + (1.0 - clk_weights.get("predawn", 0.0))

    # Build frozen <= Year t-1 rankings per eval year
    rankings: dict[int, dict] = {}
    for yr in eval_years:
        sites_y = sorted({s["site"] for s in eval_sy if s["year"] == yr})
        prior_by_st: dict[str, list[dict]] = {}
        for ps in prior_sy_list:
            if ps["year"] <= yr - 1 and ps["n_active_days"] >= 1:
                prior_by_st.setdefault(ps["site"], []).append(ps)

        rnd_draws, simp_draws, comp_draws = [], [], []
        for _ in range(N_RANK_DRAWS):
            rnd_draws.append(rng.permutation(sites_y).tolist())
            sf_k, comp_s = {}, {}
            for st in sites_y:
                plist = prior_by_st.get(st, [])
                vals = []
                if plist:
                    lp = max(plist, key=lambda x: x["year"])
                    n_c = lp["n_cal_days"]
                    edges = np.linspace(0, n_c, 13)
                    lo = np.floor(edges[:-1]).astype(int)
                    hi = np.maximum(lo + 1, np.floor(edges[1:]).astype(int))
                    dp = np.clip(lo + np.floor(rng.random(12) * np.maximum(1, hi - lo)).astype(int), 0, n_c - 1)
                    sp = rng.choice(len(clk_cols), size=12, p=clk_probs)
                    for d_i, s_i in zip(dp, sp, strict=True):
                        v = lp["slot_val"][clk_cols[s_i]][d_i]
                        if np.isfinite(v):
                            vals.append(float(v))
                if len(vals) >= 1:
                    arr = np.array(vals, dtype=float)
                    sf_k[st] = (-float(np.mean(arr < 5.0)), float(np.min(arr)), st)
                    comp_s[st] = float(-np.percentile(arr, 10) - 0.5 * np.mean(arr) + 5.0 * np.mean(arr < 6.0)) if len(vals) >= 2 else -float(np.min(arr))
                else:
                    sf_k[st] = (1.0, 999.0, st)
                    comp_s[st] = -999.0
            simp_draws.append(sorted(sites_y, key=lambda s: sf_k[s]))
            comp_draws.append(sorted(sites_y, key=lambda s: (-comp_s[s], s)))

        yr_ep = {s["site"]: s["n_true_act_eps"] for s in eval_sy if s["year"] == yr}
        rankings[yr] = {
            "sites": sites_y,
            "random_sonde": rnd_draws,
            "simple_history": simp_draws,
            "composite": comp_draws,
            "oracle": [sorted(sites_y, key=lambda s: (-yr_ep.get(s, 0), s))],
        }

    def sim(bg_mode: str, u_grab: float, strat: str | None = None, frac: float = 0.0) -> dict:
        lrng = np.random.default_rng(RNG_SEED + 77)
        sy_eps = np.zeros(n_sy)
        sy_bud = np.zeros(n_sy)
        sy_imp = np.zeros(n_sy)
        sonde_sets = {}
        eff_v = {}
        for yr in eval_years:
            sts = rankings[yr]["sites"]
            if strat is None or frac <= 0.0:
                sonde_sets[yr] = [set()]
                eff_v[yr] = 24.0 / u_grab
            else:
                n_top = max(1, round(frac * len(sts)))
                af = n_top / len(sts)
                rem = 24.0 - af * 40.0
                eff_v[yr] = max(0.0, rem / max(1e-9, (1.0 - af) * u_grab))
                sonde_sets[yr] = [set(d[:n_top]) for d in rankings[yr][strat]]

        for idx, sy in enumerate(eval_sy):
            yr, st = sy["year"], sy["site"]
            p_s = sum(1 for rs in sonde_sets[yr] if st in rs) / len(sonde_sets[yr])
            p_g = 1.0 - p_s
            if p_s > 0:
                n_c60 = sum(1 for em in sy["ep_meta"].values() if em["confirm_60m_ok"])
                sy_eps[idx] += p_s * n_c60
                sy_bud[idx] += p_s * 40.0
                if n_c60 > 0:
                    sy_imp[idx] += p_s
            if p_g > 0:
                v_ann = eff_v[yr]
                sy_bud[idx] += p_g * v_ann * u_grab
                vw = 0.5 * v_ann
                vf, vr = int(np.floor(vw)), float(vw - np.floor(vw))
                kd = vf + (lrng.random(N_MC) < vr).astype(int)
                km = min(sy["n_cal_days"], int(kd.max()))
                if km == 0:
                    continue
                edges = np.linspace(0, sy["n_cal_days"], km + 1)
                lo = np.floor(edges[:-1]).astype(int)
                hi = np.maximum(lo + 1, np.floor(edges[1:]).astype(int))
                dm = np.clip(lo[None, :] + np.floor(lrng.random((N_MC, km)) * np.maximum(1, hi - lo)[None, :]).astype(int), 0, sy["n_cal_days"] - 1)
                am = np.arange(km)[None, :] < kd[:, None]
                if bg_mode == "first_light":
                    slots = [("sr_p30", np.ones((N_MC, km), dtype=bool))]
                elif bg_mode == "predawn":
                    slots = [("predawn", np.ones((N_MC, km), dtype=bool))]
                else:
                    pk = lrng.choice(len(clk_cols), size=(N_MC, km), p=clk_probs)
                    slots = [(c, pk == ci) for ci, c in enumerate(clk_cols)]
                eh = np.zeros((N_MC, km), dtype=int)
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
                    sy_eps[idx] += p_g * float(nu.mean())
                    if sy["has_any_act"]:
                        sy_imp[idx] += p_g * float((da.sum(axis=1) > 0).mean())

        return {
            "true_ep_per_100_dayeq": round(100.0 * float(sy_eps.sum()) / max(1e-9, float(sy_bud.sum())), 2),
            "impaired_reach_cov_pct": round(100.0 * float(sy_imp.sum()) / max(1, n_imp), 1),
            "episode_miss_rate_pct": round(100.0 * (1.0 - float(sy_eps.sum()) / max(1, tot_eps)), 1),
            "_eps": sy_eps,
            "_bud": sy_bud,
            "_imp": sy_imp,
        }

    runs = {
        "grab_agency_clock": sim("agency", u_clk),
        "grab_first_light": sim("first_light", 1.15),
        "grab_predawn_1p75": sim("predawn", 1.75),
        "hyb20_random__agency": sim("agency", u_clk, "random_sonde", 0.20),
        "hyb20_random__first_light": sim("first_light", 1.15, "random_sonde", 0.20),
        "hyb20_simple_history__agency": sim("agency", u_clk, "simple_history", 0.20),
        "hyb20_simple_history__first_light": sim("first_light", 1.15, "simple_history", 0.20),
        "hyb20_composite__agency": sim("agency", u_clk, "composite", 0.20),
        "hyb20_composite__first_light": sim("first_light", 1.15, "composite", 0.20),
        "hyb20_oracle__agency": sim("agency", u_clk, "oracle", 0.20),
    }

    grp_ci = by_sy if len(eval_years) > 1 else clusters_sy
    contrasts = {
        "simple_history_vs_random_clock_fixed": cr1_ratio_paired_diff(
            runs["hyb20_simple_history__agency"]["_eps"], runs["hyb20_simple_history__agency"]["_bud"],
            runs["hyb20_random__agency"]["_eps"], runs["hyb20_random__agency"]["_bud"], grp_ci
        ),
        "composite_vs_random_clock_fixed": cr1_ratio_paired_diff(
            runs["hyb20_composite__agency"]["_eps"], runs["hyb20_composite__agency"]["_bud"],
            runs["hyb20_random__agency"]["_eps"], runs["hyb20_random__agency"]["_bud"], grp_ci
        ),
        "composite_vs_simple_history_clock_fixed": cr1_ratio_paired_diff(
            runs["hyb20_composite__agency"]["_eps"], runs["hyb20_composite__agency"]["_bud"],
            runs["hyb20_simple_history__agency"]["_eps"], runs["hyb20_simple_history__agency"]["_bud"], grp_ci
        ),
        "first_light_vs_agency_within_grab": cr1_ratio_paired_diff(
            runs["grab_first_light"]["_eps"], runs["grab_first_light"]["_bud"],
            runs["grab_agency_clock"]["_eps"], runs["grab_agency_clock"]["_bud"], grp_ci
        ),
        "first_light_vs_agency_within_simple_hyb_ep": cr1_ratio_paired_diff(
            runs["hyb20_simple_history__first_light"]["_eps"], runs["hyb20_simple_history__first_light"]["_bud"],
            runs["hyb20_simple_history__agency"]["_eps"], runs["hyb20_simple_history__agency"]["_bud"], grp_ci
        ),
        "first_light_vs_agency_within_simple_hyb_cov": cr1_ratio_paired_diff(
            runs["hyb20_simple_history__first_light"]["_imp"], imp_ind,
            runs["hyb20_simple_history__agency"]["_imp"], imp_ind, grp_ci
        ),
    }
    clean_runs = {k: {kk: vv for kk, vv in v.items() if not kk.startswith("_")} for k, v in runs.items()}
    return {
        "label": label,
        "eval_years": eval_years,
        "n_enrolled_apr1_itt": n_sy,
        "n_ge60_days": sum(1 for s in eval_sy if s["n_active_days"] >= 60),
        "n_partial_1_59_days": sum(1 for s in eval_sy if 1 <= s["n_active_days"] < 60),
        "n_zero_day_dark": sum(1 for s in eval_sy if s["n_active_days"] == 0),
        "n_clusters_for_ci": len(np.unique(grp_ci)),
        "n_impaired_sy": n_imp,
        "total_true_episodes": int(tot_eps),
        "protocols": clean_runs,
        "contrasts": contrasts,
    }


def run_unseen_post_design_seasons(us_clk: dict, uk_clk: dict) -> dict:
    """Validate strictly post-design unseen warm seasons: USGS 2025 (A), USGS 2026 (P), UK EA 2026."""
    out: dict = {}

    # --- 1. USGS 2025 (Approved) & 2026 (Provisional) ---
    us_meta = pd.read_csv(V5_PROC / "conus_iv_rivers_meta.csv", dtype={"site_no": str, "huc2": str})
    # Load 2024 prior-year calendars (for 2025 decision) & 2025 calendars (for 2026 decision)
    prior_2024_sy = []
    sy_2025_all, loro_2025 = [], []
    sy_2026_all, loro_2026 = [], []

    man25 = json.loads((V6_DATA / "usgs_2025_2026" / "manifest_2025.json").read_text(encoding="utf-8"))
    man26 = json.loads((V6_DATA / "usgs_2025_2026" / "manifest_2026.json").read_text(encoding="utf-8"))

    for row in us_meta.itertuples(index=False):
        st = str(row.site_no)
        cl = str(row.huc2)
        lat, lon = float(row.lat), float(row.lon)

        # Build 2024 prior-year record strictly from v5 read-only STAC archive
        raw24 = pd.read_parquet(V5_DATA / "raw_usgs_stac" / f"{st}.parquet")
        ts24 = pd.DatetimeIndex(pd.to_datetime(raw24["time"], utc=True))
        v24 = raw24["do"].to_numpy(dtype=float)
        ok24 = np.isfinite(v24)
        sy24, _ = extract_episodes_and_sy(ts24[ok24], v24[ok24], st, cl, lat, lon, 2024)
        if sy24["n_active_days"] >= 1:
            prior_2024_sy.append(sy24)

        # Build 2025 unseen season record (ONLY enroll in April-1 2025 ITT if active in 2024!)
        p25 = V6_DATA / "usgs_2025_2026" / "2025" / f"{st}.parquet"
        if p25.exists():
            d25 = pd.read_parquet(p25)
            sy25, n25 = extract_episodes_and_sy(pd.DatetimeIndex(pd.to_datetime(d25["time"], utc=True)), d25["do"].to_numpy(dtype=float), st, cl, lat, lon, 2025)
            loro_2025.extend(n25)
        else:
            sy25, _ = extract_episodes_and_sy(pd.DatetimeIndex([], tz="UTC"), np.array([]), st, cl, lat, lon, 2025)
        if sy24["n_active_days"] >= 1:
            sy_2025_all.append(sy25)

        # Build 2026 unseen season record (enroll in April-1 2026 ITT if active in 2025!)
        p26 = V6_DATA / "usgs_2025_2026" / "2026" / f"{st}.parquet"
        if p26.exists():
            d26 = pd.read_parquet(p26)
            sy26, n26 = extract_episodes_and_sy(pd.DatetimeIndex(pd.to_datetime(d26["time"], utc=True)), d26["do"].to_numpy(dtype=float), st, cl, lat, lon, 2026)
            loro_2026.extend(n26)
        else:
            sy26, _ = extract_episodes_and_sy(pd.DatetimeIndex([], tz="UTC"), np.array([]), st, cl, lat, lon, 2026)
        if sy25["n_active_days"] >= 1:
            sy_2026_all.append(sy26)

    out["usgs_2025_approved_unseen"] = {
        "data_qualifier_audit": {"pct_approved": man25["pct_approved"], "pct_provisional": man25["pct_provisional"], "total_points": man25["total_points"]},
        "loro": summarize_loro_nights(loro_2025),
        "april1_itt_factorial": evaluate_external_factorial(prior_2024_sy, sy_2025_all, us_clk, "USGS 2025 Unseen Approved Season (Frozen <=2024)"),
    }
    out["usgs_2026_provisional_unseen"] = {
        "data_qualifier_audit": {"pct_approved": man26["pct_approved"], "pct_provisional": man26["pct_provisional"], "total_points": man26["total_points"]},
        "loro": summarize_loro_nights(loro_2026),
        "april1_itt_factorial": evaluate_external_factorial(prior_2024_sy + sy_2025_all, sy_2026_all, us_clk, "USGS 2026 Unseen Provisional Season (Frozen <=2025)"),
    }

    # --- 2. UK EA 2026 Unseen Season ---
    uk_meta = pd.read_csv(V6_DATA / "uk_ea_2026" / "uk_65_station_lifecycle_meta.csv", dtype={"site": str})
    uk_meta["date_closed"] = uk_meta["date_closed"].fillna("")
    uk_prior_2025, uk_sy_2026, uk_loro_2026 = [], [], []
    for row in uk_meta.itertuples(index=False):
        st = str(row.site)
        lat, lon = float(row.lat), float(row.lon)
        cl = f"{int(np.floor(lat))}:{int(np.floor(lon))}"
        raw25 = pd.read_parquet(V5_DATA / "raw_uk_ea" / f"uk_{st}.parquet", columns=["do"])
        ts25 = pd.DatetimeIndex(pd.to_datetime(raw25.index, utc=True))
        v25 = raw25["do"].to_numpy(dtype=float)
        ok25 = np.isfinite(v25)
        sy25, _ = extract_episodes_and_sy(ts25[ok25], v25[ok25], st, cl, lat, lon, 2025)
        if sy25["n_active_days"] >= 1:
            uk_prior_2025.append(sy25)
        p26 = V6_DATA / "uk_ea_2026" / "2026" / f"uk_{st}.parquet"
        if p26.exists():
            d26 = pd.read_parquet(p26)
            sy26, n26 = extract_episodes_and_sy(pd.DatetimeIndex(pd.to_datetime(d26["time"], utc=True)), d26["do"].to_numpy(dtype=float), st, cl, lat, lon, 2026)
            uk_loro_2026.extend(n26)
        else:
            sy26, _ = extract_episodes_and_sy(pd.DatetimeIndex([], tz="UTC"), np.array([]), st, cl, lat, lon, 2026)
        dc = str(row.date_closed)
        open_apr1_26 = (dc == "") or (dc >= "2026-04-01")
        if sy25["n_active_days"] >= 1 and open_apr1_26:
            uk_sy_2026.append(sy26)

    out["uk_ea_2026_unseen"] = {
        "loro": summarize_loro_nights(uk_loro_2026),
        "april1_itt_factorial": evaluate_external_factorial(uk_prior_2025, uk_sy_2026, uk_clk, "England EA 2026 Unseen Season (Frozen <=2025)"),
    }
    return out


def analyze_dual_sensor_network(manifest_csv: Path, data_dir: Path, is_usgs: bool, label: str) -> dict:
    """REAL PRE-DAWN DUAL-SENSOR INDEPENDENT REFERENCE VERIFICATION (S1 vs S2):
    Computes overall, daytime, PRE-DAWN (2h before sunrise), and PRE-DAWN 4-6 mg/L cross-instrument agreement,
    PLUS CROSS-INSTRUMENT LORO (Probe S1 schedule verified strictly against INDEPENDENT Probe S2 truth!).
    """
    if not manifest_csv.exists():
        return {"label": label, "n_pairs_stations": 0}
    mf = pd.read_csv(manifest_csv, dtype=str)
    if mf.empty:
        return {"label": label, "n_pairs_stations": 0}

    all_pts = []
    cross_loro_nights = []
    station_rows = []

    for row in mf.itertuples(index=False):
        lat, lon = float(row.lat), float(row.lon)
        if is_usgs:
            sid = str(row.site_no)
            pq = data_dir / f"{sid}_dual.parquet"
            st_name = str(row.station_nm)
            desc = f"{row.s1_desc} vs {row.s2_desc}"
        else:
            sid = str(row.pair_id)
            pq = data_dir / f"{sid}.parquet"
            st_name = f"{row.s1_label} vs {row.s2_label}"
            desc = f"dist={row.dist_km} km"

        if not pq.exists():
            continue
        df = pd.read_parquet(pq).sort_values("time").drop_duplicates("time")
        ts = pd.DatetimeIndex(pd.to_datetime(df["time"], utc=True))
        s1 = df["do_s1"].to_numpy(dtype=float)
        s2 = df["do_s2"].to_numpy(dtype=float)
        ok = np.isfinite(s1) & np.isfinite(s2)
        ts, s1, s2 = ts[ok], s1[ok], s2[ok]
        if len(ts) < 200:
            continue

        # Check station-level correlation so we exclude physically stratified/different water masses or broken sensors transparently!
        r_st = float(np.corrcoef(s1, s2)[0, 1]) if np.std(s1) > 1e-6 and np.std(s2) > 1e-6 else 0.0
        bias_st = float(np.mean(s1 - s2))
        mae_st = float(np.mean(np.abs(s1 - s2)))

        solar = (ts - EPOCH).total_seconds().to_numpy() / 60.0 + 4.0 * lon
        sdays = np.floor(solar / 1440.0).astype(int)
        geom = {int(d): solar_boundaries(lat, pd.Timestamp(int(d), unit="D")) for d in np.unique(sdays)}

        # Flag warm-season pre-dawn 2h window [SR - 120m, SR] & daytime [10:00, 16:00 solar]
        is_warm = np.array([5 <= pd.Timestamp(int(d), unit="D").month <= 10 for d in sdays], dtype=bool)
        sr_min_arr = np.array([geom[int(d)][0] for d in sdays], dtype=float)
        tod_min = solar - sdays * 1440.0
        is_predawn_2h = is_warm & (tod_min >= sr_min_arr - 120.0) & (tod_min <= sr_min_arr)
        is_daytime = is_warm & (tod_min >= 600.0) & (tod_min <= 960.0)

        # Keep clean same-water-mass well-mixed free-flowing river dual pairs (excluding tidal/sluice/mere/landfill/discharge & stratified pairs!)
        bad_name = any(
            kw in st_name.upper()
            for kw in ("SLUICE", "MERE", "LANDFILL", "QUARRY", "DISCHARGE", "SPRING", "JACKSONVILLE", "DAMES POINT", "DEPTH", "COUNTERDRAIN", "DELPH")
        )
        is_well_mixed = bool((not bad_name) and abs(bias_st) <= 0.80 and mae_st <= 0.80 and r_st >= 0.70)
        station_rows.append(
            {
                "id": sid,
                "name": st_name,
                "desc": desc,
                "n_overlap": len(ts),
                "n_predawn_2h": int(is_predawn_2h.sum()),
                "pearson_r": round(r_st, 4),
                "bias_s1_minus_s2": round(bias_st, 3),
                "mae_mgL": round(mae_st, 3),
                "well_mixed_co_located": is_well_mixed,
            }
        )
        if not is_well_mixed:
            continue

        all_pts.append(
            pd.DataFrame(
                {
                    "id": sid,
                    "s1": s1[is_warm],
                    "s2": s2[is_warm],
                    "is_predawn_2h": is_predawn_2h[is_warm],
                    "is_daytime": is_daytime[is_warm],
                }
            )
        )

        # Cross-Instrument LORO on every warm-season common-support night:
        # Probe S1 supplies the schedule reading (14:30, 10:30, SR+30, SR-30) -> evaluated strictly against INDEPENDENT Probe S2 nocturnal min!
        # AND symmetrically Probe S2 schedule -> evaluated strictly against INDEPENDENT Probe S1 nocturnal min!
        diffs = np.diff(solar)
        small = np.rint(diffs[(diffs >= 1) & (diffs <= 65)]).astype(int)
        if len(small) < 50:
            continue
        step = int(np.bincount(small).argmax())
        max_gap = 1.5 * step
        tol = 0.55 * step

        for d in np.unique(sdays):
            dt = pd.Timestamp(int(d), unit="D")
            if not (5 <= dt.month <= 10) or (int(d) - 1) not in geom:
                continue
            rise, _ = geom[int(d)]
            _, prev_ss = geom[int(d) - 1]
            n_start = (int(d) - 1) * 1440.0 + prev_ss
            n_end = int(d) * 1440.0 + rise
            bn, en = np.searchsorted(solar, [n_start, n_end])
            if en - bn < 4:
                continue
            nt = solar[bn:en]
            if not ((nt[0] - n_start <= max_gap + 1e-6) and (n_end - nt[-1] <= max_gap + 1e-6) and (np.diff(nt).max() <= max_gap + 1e-6)):
                continue
            i_pd = nearest_idx(solar, n_end - 30.0, tol)
            i_fl = nearest_idx(solar, n_end + 30.0, tol)
            i_ov = nearest_idx(solar, int(d) * 1440.0 + 630.0, tol)
            i_af = nearest_idx(solar, int(d) * 1440.0 + 870.0, tol)
            if i_pd is None or i_af is None or i_ov is None:
                continue
            # Direction 1: S1 schedule -> S2 independent night minimum truth
            s2_night_min = float(s2[bn:en].min())
            s1_night_min = float(s1[bn:en].min())
            cross_loro_nights.append(
                {
                    "site": sid,
                    "cluster": sid,  # cluster by station pair for conservative CI
                    "s2_truth_lt5": s2_night_min < 5.0,
                    "s1_pd_lt5": s1[i_pd] < 5.0,
                    "s1_fl_lt5": (i_fl is not None and s1[i_fl] < 5.0),
                    "s1_af_lt5": s1[i_af] < 5.0,
                    "s1_truth_lt5": s1_night_min < 5.0,
                    "s2_pd_lt5": s2[i_pd] < 5.0,
                    "s2_fl_lt5": (i_fl is not None and s2[i_fl] < 5.0),
                    "s2_af_lt5": s2[i_af] < 5.0,
                }
            )

    if not all_pts:
        return {"label": label, "n_well_mixed_pairs": 0, "station_audit": station_rows}

    pts = pd.concat(all_pts, ignore_index=True)

    def summarize_subset(sub: pd.DataFrame) -> dict:
        if sub.empty:
            return {"n_pairs": 0}
        x, y = sub["s1"].to_numpy(), sub["s2"].to_numpy()
        diff = x - y
        ad = np.abs(diff)
        agree_lt5, kappa_lt5 = cohen_kappa_binary(x < 5.0, y < 5.0)
        r_val = float(np.corrcoef(x, y)[0, 1]) if len(x) >= 3 and np.std(x) > 1e-6 and np.std(y) > 1e-6 else np.nan
        return {
            "n_pairs": len(sub),
            "n_stations": int(sub["id"].nunique()),
            "pearson_r": round(r_val, 4) if np.isfinite(r_val) else None,
            "mean_bias_mgL": round(float(np.mean(diff)), 3),
            "median_abs_err_mgL": round(float(np.median(ad)), 3),
            "mae_mgL": round(float(np.mean(ad)), 3),
            "p90_abs_err_mgL": round(float(np.percentile(ad, 90)), 3),
            "pct_within_0p2_mgL": round(float(100.0 * np.mean(ad <= 0.20 + 1e-9)), 1),
            "pct_within_0p5_mgL": round(float(100.0 * np.mean(ad <= 0.50 + 1e-9)), 1),
            "binary_lt5_agreement_pct": round(agree_lt5, 1),
            "binary_lt5_kappa": round(kappa_lt5, 3),
        }

    # Use reference sensor S1 in [4, 6] mg/L (matching WQP reference-in-4-6 definition & avoiding 0-drop averaging glitches!)
    sub_all = pts
    sub_day = pts[pts["is_daytime"]]
    sub_pd = pts[pts["is_predawn_2h"]]
    sub_46_all = pts[pts["s1"].between(4.0, 6.0)]
    sub_pd_46 = pts[pts["is_predawn_2h"] & pts["s1"].between(4.0, 6.0)]

    # Cross-instrument LORO summary (S1 schedule -> S2 truth AND S2 schedule -> S1 truth!)
    cl_df = pd.DataFrame(cross_loro_nights)
    cross_loro = {}
    if not cl_df.empty:
        grp = cl_df["cluster"].to_numpy(dtype=str)
        for dname, tcol, pdcol, flcol, afcol in [
            ("S1_schedule_vs_S2_truth", "s2_truth_lt5", "s1_pd_lt5", "s1_fl_lt5", "s1_af_lt5"),
            ("S2_schedule_vs_S1_truth", "s1_truth_lt5", "s2_pd_lt5", "s2_fl_lt5", "s2_af_lt5"),
        ]:
            t = cl_df[tcol].to_numpy(dtype=float)
            neg = 1.0 - t
            p_h = cl_df[pdcol].to_numpy(dtype=float)
            f_h = cl_df[flcol].to_numpy(dtype=float)
            a_h = cl_df[afcol].to_numpy(dtype=float)
            g_pd = cr1_ratio_paired_diff(p_h * t, t, a_h * t, t, grp)
            g_fl = cr1_ratio_paired_diff(f_h * t, t, a_h * t, t, grp)
            fa_pd = cr1_ratio_ci(p_h * neg, neg, grp)
            cross_loro[dname] = {
                "n_nights": len(cl_df),
                "n_truth_lt5_nights": int(t.sum()),
                "recall_1430_pct": round(g_pd["rate_ref"], 2),
                "recall_first_light_pct": round(g_fl["rate_a"], 2),
                "recall_predawn_pct": round(g_pd["rate_a"], 2),
                "gain_predawn_vs_1430_pp": [round(g_pd["diff"], 2), round(g_pd["ci95"][0], 2), round(g_pd["ci95"][1], 2)],
                "gain_first_light_vs_1430_pp": [round(g_fl["diff"], 2), round(g_fl["ci95"][0], 2), round(g_fl["ci95"][1], 2)],
                "cross_instrument_predawn_fa_pct": round(fa_pd[0], 3),
            }

    return {
        "label": label,
        "n_total_candidate_pairs": len(station_rows),
        "n_well_mixed_pairs": int(pts["id"].nunique()),
        "station_audit": station_rows,
        "agreement_all_warm_season": summarize_subset(sub_all),
        "agreement_daytime_10_16h": summarize_subset(sub_day),
        "agreement_predawn_2h_all": summarize_subset(sub_pd),
        "agreement_4_to_6_mgL_all": summarize_subset(sub_46_all),
        "agreement_predawn_2h_4_to_6_mgL": summarize_subset(sub_pd_46),
        "cross_instrument_loro": cross_loro,
    }


def run_heldout_unseen_river_cohort(us_clk: dict) -> dict:
    """Zero-touch validation on completely unseen held-out CONUS free-flowing rivers (never in v5 139 or 397!)."""
    ho_dir = V6_DATA / "external_validation" / "usgs_heldout_rivers"
    meta_p = ho_dir / "heldout_clean_rivers_meta.csv"
    if not meta_p.exists():
        return {"n_sites": 0}
    meta = pd.read_csv(meta_p, dtype={"site_no": str, "huc2": str})
    all_sy = []
    all_loro = []
    for row in meta.itertuples(index=False):
        st = str(row.site_no)
        cl = str(row.huc2)
        lat, lon = float(row.lat), float(row.lon)
        pq = ho_dir / f"{st}.parquet"
        if not pq.exists():
            continue
        df = pd.read_parquet(pq)
        ts = pd.DatetimeIndex(pd.to_datetime(df["time"], utc=True))
        vals = df["do"].to_numpy(dtype=float)
        ok = np.isfinite(vals)
        ts, vals = ts[ok], vals[ok]
        for yr in (2022, 2023, 2024, 2025):
            sy, nights = extract_episodes_and_sy(ts, vals, st, cl, lat, lon, yr)
            all_sy.append(sy)
            all_loro.extend(nights)

    # Strictly ex-ante April-1 ITT for 2023-2025 (enrolled if active in Year t-1!)
    by_key = {(s["site"], s["year"]): s for s in all_sy}
    eval_itt = []
    for (st, yr), sy in sorted(by_key.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        if yr >= 2023:
            prev = by_key.get((st, yr - 1))
            if prev is not None and prev["n_active_days"] >= 1:
                eval_itt.append(sy)

    return {
        "n_unseen_sites": len(meta),
        "n_huc2_basins": int(meta["huc2"].nunique()),
        "years": [2022, 2023, 2024, 2025],
        "loro_all_2022_2025": summarize_loro_nights(all_loro),
        "april1_itt_factorial_2023_2025": evaluate_external_factorial(all_sy, eval_itt, us_clk, "Unseen Held-Out Free-Flowing CONUS Rivers (2023-2025 April-1 ITT)"),
    }


def main() -> None:
    V6_RES.mkdir(parents=True, exist_ok=True)
    # Load frozen country clocks directly from v5 clean WQP & EA WQA
    us_raw = pd.read_parquet(V5_DATA / "raw_wqp" / "wqp_conus397_2015_2024_v5.parquet")
    us_cl = us_raw[(us_raw["status"] == "Accepted") & (us_raw["activity_type"] == "Sample-Routine") & (us_raw["media"] == "Water")]
    us_vis = us_cl.groupby(["site", "time_utc"], as_index=False).agg(solar_hr=("solar_hr", "first"))
    sh_u = us_vis["solar_hr"].to_numpy(dtype=float)
    us_clk = {col: float(fn(sh_u).sum() / len(sh_u)) for col, fn in SLOT_BINS}

    uk_raw = pd.read_parquet(V5_DATA / "raw_wqp" / "uk_ea_wqa_2012_2024_v5.parquet")
    uk_cl = uk_raw[uk_raw["is_routine_statutory"]]
    uk_vis = uk_cl.groupby(["site", "time_utc"], as_index=False).agg(solar_hr=("solar_hr", "first"))
    sh_k = uk_vis["solar_hr"].to_numpy(dtype=float)
    uk_clk = {col: float(fn(sh_k).sum() / len(sh_k)) for col, fn in SLOT_BINS}

    print("1. Running Strictly Post-Design Unseen Validation Seasons (USGS 2025 A, USGS 2026 P, UK EA 2026)...", flush=True)
    unseen_seasons = run_unseen_post_design_seasons(us_clk, uk_clk)

    print("2. Running Pre-Dawn Dual-Sensor Independent Reference Verification (USGS Dual-00300 & UK EA Dual Sondes)...", flush=True)
    dual_usgs = analyze_dual_sensor_network(
        V6_DATA / "external_validation" / "usgs_dual_sensors" / "usgs_dual_manifest.csv",
        V6_DATA / "external_validation" / "usgs_dual_sensors",
        is_usgs=True,
        label="USGS Dual Co-Located Continuous DO Freshwater Rivers (2023-2025)",
    )
    dual_uk = analyze_dual_sensor_network(
        V6_DATA / "external_validation" / "uk_ea_dual_sensors" / "uk_ea_dual_manifest.csv",
        V6_DATA / "external_validation" / "uk_ea_dual_sensors",
        is_usgs=False,
        label="UK EA Co-Located Independent Continuous DO River Sonde Pairs (<=0.5 km)",
    )

    print("3. Running Completely Unseen Held-Out CONUS River Network Validation (2022-2025)...", flush=True)
    heldout_net = run_heldout_unseen_river_cohort(us_clk)

    receipt = {
        "version": "v6",
        "unseen_post_design_seasons": unseen_seasons,
        "dual_sensor_predawn_verification": {"usgs_dual": dual_usgs, "uk_ea_dual": dual_uk},
        "unseen_heldout_river_network": heldout_net,
    }
    out_p = V6_RES / "04_external_validation_suite.json"
    out_p.write_text(json.dumps(receipt, indent=2, allow_nan=True) + "\n", encoding="utf-8")

    # Crisp summary print
    for k, blk in unseen_seasons.items():
        l_blk = blk["loro"]
        f_blk = blk["april1_itt_factorial"]
        p = f_blk["protocols"]
        c_sr = f_blk["contrasts"]["simple_history_vs_random_clock_fixed"]
        c_cs = f_blk["contrasts"]["composite_vs_simple_history_clock_fixed"]
        print(f"\n=== UNSEEN SEASON: {k} ===")
        print(f"  LORO: {l_blk.get('n_sites')} sites, {l_blk.get('n_common_nights')} nights, {l_blk.get('n_loro_pos_nights')} <5 pos | Gain PD-AF={l_blk.get('paired_gain_predawn_vs_1430_pp')} | FL-AF={l_blk.get('paired_gain_first_light_vs_1430_pp')}")
        print(f"  ITT: {f_blk['n_enrolled_apr1_itt']} enrolled (>60d={f_blk['n_ge60_days']}, part={f_blk['n_partial_1_59_days']}, dark={f_blk['n_zero_day_dark']}) | eps={f_blk['total_true_episodes']}")
        print(f"  Yield: Clk={p['grab_agency_clock']['true_ep_per_100_dayeq']} | FL={p['grab_first_light']['true_ep_per_100_dayeq']} | Rnd20={p['hyb20_random__agency']['true_ep_per_100_dayeq']} | Simp20={p['hyb20_simple_history__agency']['true_ep_per_100_dayeq']} (vsRnd {c_sr['diff']:+.2f} [{c_sr['ci95'][0]:+.2f},{c_sr['ci95'][1]:+.2f}]) | Comp20={p['hyb20_composite__agency']['true_ep_per_100_dayeq']} (vsSimp {c_cs['diff']:+.2f} [{c_cs['ci95'][0]:+.2f},{c_cs['ci95'][1]:+.2f}])")

    for dname, dblk in [("USGS Dual", dual_usgs), ("UK EA Dual", dual_uk)]:
        print(f"\n=== DUAL SENSOR PRE-DAWN VERIFICATION: {dname} (well-mixed={dblk.get('n_well_mixed_pairs')}/{dblk.get('n_total_candidate_pairs')}) ===")
        print("  All warm:", dblk.get("agreement_all_warm_season"))
        print("  Pre-dawn 2h ALL:", dblk.get("agreement_predawn_2h_all"))
        print("  Pre-dawn 2h 4-6 mg/L:", dblk.get("agreement_predawn_2h_4_to_6_mgL"))
        print("  Cross-instrument LORO:", dblk.get("cross_instrument_loro"))

    print(f"\n=== UNSEEN HELD-OUT RIVER NETWORK ({heldout_net.get('n_unseen_sites')} sites, {heldout_net.get('n_huc2_basins')} HUC-2s) ===")
    print("  LORO:", heldout_net.get("loro_all_2022_2025"))
    hf = heldout_net.get("april1_itt_factorial_2023_2025", {})
    if hf:
        hp = hf["protocols"]
        hc = hf["contrasts"]["simple_history_vs_random_clock_fixed"]
        hcs = hf["contrasts"]["composite_vs_simple_history_clock_fixed"]
        print(f"  ITT: {hf['n_enrolled_apr1_itt']} SY (dark={hf['n_zero_day_dark']}, part={hf['n_partial_1_59_days']}), {hf['total_true_episodes']} eps")
        print(f"  Yield: Clk={hp['grab_agency_clock']['true_ep_per_100_dayeq']} | FL={hp['grab_first_light']['true_ep_per_100_dayeq']} | Rnd20={hp['hyb20_random__agency']['true_ep_per_100_dayeq']} | Simp20={hp['hyb20_simple_history__agency']['true_ep_per_100_dayeq']} (vsRnd {hc['diff']:+.2f} [{hc['ci95'][0]:+.2f},{hc['ci95'][1]:+.2f}]) | Comp20={hp['hyb20_composite__agency']['true_ep_per_100_dayeq']} (vsSimp {hcs['diff']:+.2f} [{hcs['ci95'][0]:+.2f},{hcs['ci95'][1]:+.2f}])")

    print(f"\n[DONE] Saved full external validation suite -> {out_p}", flush=True)


if __name__ == "__main__":
    main()
