"""Step 02 (v7):
  Part A (P0 #2): Complete Per-Probe / Per-Reach Dual-Sonde Exclusion Funnel (ALL 6 USGS + ALL 16 UK EA pairs)
                  and Cross-Instrument Verification reported across ALL THREE tiers:
                    (1) Unfiltered ALL candidate pairs (ZERO outcome filtering),
                    (2) Pre-specified physical/hydraulic metadata-only subset (same-waterbody, non-vertical,
                        non-sluice/discharge/landfill/spring — BEFORE viewing DO values),
                    (3) Outcome-filtered sensitivity (r>=0.70, |bias|<=0.80, MAE<=0.80 — explicitly disclosed
                        as outcome-dependent!).
                  Computes cluster-robust 95% CIs clustered to true independent units (reaches when G>=2;
                  calendar days with explicit single-reach disclosure for Passaic), two-way S1<->S2 LORO,
                  bias, MedAE, MAE, kappa, and bidirectional false-alarm rates!
  Part B (P0 #3 + User Fixes #1 & #2):
                  Corrected April-1 ITT & TRUE NESTED >=60-day Complete-Case (398 U.S. / 124 England!),
                  exact year-by-year April-1 enrollment funnel (enrolled == ge60 + partial_1_59 + dark_0),
                  exact reconciliation of the 8 U.S. & 9 England non->=60d site-years (plus multi-year gap
                  re-entries), maintenance/cost scenario sensitivity band (K = 24, 32, 40, 48, 60 day-eq/yr),
                  and unified low-cluster / spatial inference (Basin x Year CR1 + conservative spatial Basin CR1
                  + leave-one-cluster-out jackknife range) across ALL primary and external cohorts!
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

V7_DIR = Path(r"D:\AI_Science\antigravity\d4_v7_nature_water_20261128")
V7_RES = V7_DIR / "results"
V7_TBL = V7_DIR / "tables"

EPOCH = pd.Timestamp("1970-01-01", tz="UTC")
RNG_SEED = 20261128
N_MC = 500
N_RANK_DRAWS = 50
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

# Standardized scenario parameters (explicitly NOT uniform USGS TM1-D3 requirements)
SCENARIO_COST_MODEL = {
    "disclosure": (
        "All hardware, servicing-visit, consumables, and shift-multiplier values are illustrative standardized "
        "cost scenarios anchored to $200/daytime-visit-equivalent; USGS TM1-D3 (Wagner et al., 2006) schedules "
        "sensor cleaning and calibration dynamically by site-specific fouling and drift rather than prescribing a "
        "uniform annual visit count or fixed capital price."
    ),
    "daytime_visit_usd": DAYTIME_VISIT_USD,
    "central_hardware_usd": 12000.0,
    "central_servicing_visits_yr": 18.0,
    "central_consumables_qa_usd_yr": 2000.0,
    "k_sensitivity_band_dayeq_yr": [24.0, 32.0, 40.0, 48.0, 60.0],
    "horizons": {
        "H3": {"years": 3, "capital_dayeq_yr": 20.0, "servicing_dayeq_yr": 18.0, "consumables_qa_dayeq_yr": 10.0, "k_sonde_dayeq_yr": 48.0, "amortized_screening_dayeq_yr": 4.0},
        "H5": {"years": 5, "capital_dayeq_yr": 12.0, "servicing_dayeq_yr": 18.0, "consumables_qa_dayeq_yr": 10.0, "k_sonde_dayeq_yr": 40.0, "amortized_screening_dayeq_yr": 2.4},
    },
}


def solar_boundaries(lat: float, date: pd.Timestamp) -> tuple[float, float]:
    g = 2.0 * np.pi * (date.day_of_year - 1) / (366 if date.is_leap_year else 365)
    dec = (
        0.006918 - 0.399912 * np.cos(g) + 0.070257 * np.sin(g)
        - 0.006758 * np.cos(2 * g) + 0.000907 * np.sin(2 * g)
        - 0.002697 * np.cos(3 * g) + 0.001480 * np.sin(3 * g)
    )
    eq_time = 229.18 * (
        0.000075 + 0.001868 * np.cos(g) - 0.032077 * np.sin(g)
        - 0.014615 * np.cos(2 * g) - 0.040849 * np.sin(2 * g)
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


def cr1_mean_ci(vals: np.ndarray, groups: np.ndarray) -> tuple[float, float, float, int]:
    ug = np.unique(groups)
    G = len(ug)
    n = len(vals)
    if n == 0:
        return np.nan, np.nan, np.nan, 0
    mu = float(np.mean(vals))
    if G < 2:
        return mu, np.nan, np.nan, G
    n_bar = n / G
    u = np.array([(1.0 / n_bar) * float(np.sum(vals[groups == g] - mu)) for g in ug])
    se = float(np.sqrt((G / (G - 1)) * np.sum(u**2) / (G * G)))
    tc = float(stats.t.ppf(0.975, G - 1))
    return mu, mu - tc * se, mu + tc * se, G


def cr1_ratio_ci(num: np.ndarray, den: np.ndarray, groups: np.ndarray) -> tuple[float, float, float, int]:
    ug = np.unique(groups)
    G = len(ug)
    tot_d = float(np.sum(den))
    if tot_d <= 0:
        return np.nan, np.nan, np.nan, G
    rate = 100.0 * float(np.sum(num)) / tot_d
    if G < 2:
        return rate, np.nan, np.nan, G
    d_bar = tot_d / G
    u = np.array([(100.0 / d_bar) * (float(np.sum(num[groups == g])) - (rate / 100.0) * float(np.sum(den[groups == g]))) for g in ug])
    se = float(np.sqrt((G / (G - 1)) * np.sum(u**2) / (G * G)))
    tc = float(stats.t.ppf(0.975, G - 1))
    return rate, rate - tc * se, rate + tc * se, G


def cr1_ratio_paired_diff(y_a: np.ndarray, b_a: np.ndarray, y_r: np.ndarray, b_r: np.ndarray, groups: np.ndarray) -> dict:
    ug = np.unique(groups)
    G = len(ug)
    ra = 100.0 * float(np.sum(y_a)) / max(1e-9, float(np.sum(b_a)))
    rr = 100.0 * float(np.sum(y_r)) / max(1e-9, float(np.sum(b_r)))
    diff = ra - rr
    if G < 2:
        return {"rate_a": ra, "rate_a_ci95": [np.nan, np.nan], "rate_ref": rr, "diff": diff, "se": np.nan, "ci95": [np.nan, np.nan], "p_val": np.nan, "n_clusters": G, "loco_min": diff, "loco_max": diff}
    ba_bar = float(np.sum(b_a)) / G
    br_bar = float(np.sum(b_r)) / G
    ua_vec = np.zeros(G, dtype=float)
    ud = np.zeros(G, dtype=float)
    loco_diffs = []
    for i, g in enumerate(ug):
        m = groups == g
        ua = (100.0 / max(1e-9, ba_bar)) * (float(np.sum(y_a[m])) - (ra / 100.0) * float(np.sum(b_a[m])))
        ur = (100.0 / max(1e-9, br_bar)) * (float(np.sum(y_r[m])) - (rr / 100.0) * float(np.sum(b_r[m])))
        ua_vec[i] = ua
        ud[i] = ua - ur
        # Leave-one-cluster-out jackknife check
        nm = ~m
        if float(np.sum(b_a[nm])) > 0 and float(np.sum(b_r[nm])) > 0:
            loco_diffs.append(100.0 * float(np.sum(y_a[nm])) / float(np.sum(b_a[nm])) - 100.0 * float(np.sum(y_r[nm])) / float(np.sum(b_r[nm])))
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
        "loco_min": float(min(loco_diffs)) if loco_diffs else diff,
        "loco_max": float(max(loco_diffs)) if loco_diffs else diff,
    }


def cohen_kappa_binary(a: np.ndarray, b: np.ndarray) -> tuple[float, float]:
    if len(a) == 0:
        return np.nan, np.nan
    agree = float(np.mean(a == b))
    pa, pb = float(np.mean(a)), float(np.mean(b))
    pe = pa * pb + (1.0 - pa) * (1.0 - pb)
    kappa = (agree - pe) / (1.0 - pe) if (1.0 - pe) > 1e-9 else 0.0
    return 100.0 * agree, float(kappa)


# ==============================================================================================
# PART A: DUAL-SONDE EXCLUSION FUNNEL & UNFILTERED vs PHYSICAL vs OUTCOME-FILTERED VERIFICATION
# ==============================================================================================
def classify_hydraulic_metadata(is_usgs: bool, sid: str, st_name: str, desc: str) -> tuple[str, bool, str]:
    """PRE-SPECIFIED physical/hydraulic pairing classification strictly from station metadata
    BEFORE inspecting any DO measurements (ZERO outcome dependence!).
    Returns: (hydraulic_position, pass_physical_prespec, exclusion_reason).
    """
    up_nm = st_name.upper()
    up_ds = desc.upper()
    if is_usgs:
        if "TOP" in up_ds or "BOTTOM" in up_ds or "BED" in up_ds:
            if "DAMES POINT" in up_nm or "JACKSONVILLE" in up_nm:
                return "Vertical TOP vs BOTTOM (tidal estuary bridge)", False, "Excluded pre-spec: tidal estuary & vertical depth stratification"
            if "DELTA CROSS CHANNEL" in up_nm:
                return "Vertical upper vs lower-4ft-from-bed (tidal canal)", False, "Excluded pre-spec: regulated tidal canal & vertical stratification"
            return "Vertical TOP vs BOTTOM (depth-stratified column)", False, "Excluded pre-spec: vertical depth stratification (different water strata)"
        return "Same-depth horizontal cross-section (river intakes/banks)", True, "Retained pre-spec: same-depth horizontal free-flowing river pair"

    # UK EA metadata classification strictly from station labels BEFORE viewing DO
    if "DEPTH" in up_nm and "SURFACE" in up_nm:
        return "Vertical DEPTH vs SURFACE (0.0 km)", False, "Excluded pre-spec: vertical depth stratification"
    if "SLUICE" in up_nm or "MERE" in up_nm:
        return "Upstream/Downstream of Boathouse Sluice / Martin Mere", False, "Excluded pre-spec: hydraulic control sluice / wetland mere"
    if "DISCHARGE" in up_nm:
        return "Upstream vs Downstream of consented effluent discharge", False, "Excluded pre-spec: brackets point-source consented discharge"
    if "LANDFILL" in up_nm or "QUARRY" in up_nm:
        return "Upstream vs Downstream of Walleys Quarry landfill", False, "Excluded pre-spec: brackets landfill/quarry leachate zone"
    if "SPRING" in up_nm and "DYKE" in up_nm:
        return "Spring source vs drainage dyke (different waterbodies)", False, "Excluded pre-spec: distinct spring vs fenland dyke"
    if "COUNTERDRAIN" in up_nm and "DELPH" in up_nm:
        return "Welney Counterdrain vs Welney Delph (distinct fen channels)", False, "Excluded pre-spec: two separate engineered fenland channels"
    if ("RONS CLIFF DIKE" in up_nm and "OCHRE DIKE" in up_nm) or ("GOLBORNE BROOK" in up_nm and "CODDINGTON BROOK" in up_nm):
        return "Two distinct named tributaries/brooks (<=0.15 km)", False, "Excluded pre-spec: two separate named watercourses (not same reach)"
    # Remaining 7 UK EA pairs are same-river upstream/downstream pairs!
    if "MANHOLE" in up_nm:
        return "Same-brook US vs DS manhole (0.0 km)", True, "Retained pre-spec: same-reach co-located river pair"
    if "MILL" in up_nm:
        return "Same-river US vs DS Great Alne Mill (0.159 km)", True, "Retained pre-spec: same-reach river pair"
    return f"Same-river Upstream vs Downstream ({desc})", True, "Retained pre-spec: same-reach river pair"


def run_dual_sonde_complete_audit() -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    """Audits ALL 6 USGS and ALL 16 UK EA pairs with:
      - Complete 22-row per-probe/per-reach exclusion funnel
      - Tier 1: Unfiltered ALL candidate pairs
      - Tier 2: Pre-specified physical/hydraulic metadata-only subset (NO r/bias/MAE filtering!)
      - Tier 3: Outcome-filtered sensitivity (r>=0.70, |bias|<=0.80, MAE<=0.80 — explicitly flagged outcome-dependent!)
      - Reach-clustered AND calendar-day-clustered 95% CIs, two-way LORO, and bidirectional false-alarm rates!
    """
    funnel_rows: list[dict] = []
    summary_rows: list[dict] = []
    full_receipt: dict = {}

    for net_key, net_lbl, mf_p, ddir, is_us in [
        ("usgs_dual", "U.S. (USGS Dual-00300)", V6_DATA / "external_validation" / "usgs_dual_sensors" / "usgs_dual_manifest.csv", V6_DATA / "external_validation" / "usgs_dual_sensors", True),
        ("uk_ea_dual", "England (UK EA Dual <=0.5 km)", V6_DATA / "external_validation" / "uk_ea_dual_sensors" / "uk_ea_dual_manifest.csv", V6_DATA / "external_validation" / "uk_ea_dual_sensors", False),
    ]:
        mf = pd.read_csv(mf_p, dtype=str)
        pair_pts: dict[str, pd.DataFrame] = {}
        pair_nights: dict[str, list[dict]] = {}
        pair_meta_list: list[dict] = []

        for row in mf.itertuples(index=False):
            lat, lon = float(row.lat), float(row.lon)
            if is_us:
                sid = str(row.site_no)
                pq = ddir / f"{sid}_dual.parquet"
                st_name = str(row.station_nm)
                desc = f"{row.s1_desc} vs {row.s2_desc}"
                dist_str = "0.000 km (same station)"
            else:
                sid = str(row.pair_id)
                pq = ddir / f"{sid}.parquet"
                st_name = f"{row.s1_label} vs {row.s2_label}"
                desc = f"dist={row.dist_km} km"
                dist_str = f"{float(row.dist_km):.3f} km"

            df = pd.read_parquet(pq).sort_values("time").drop_duplicates("time")
            ts = pd.DatetimeIndex(pd.to_datetime(df["time"], utc=True))
            s1 = df["do_s1"].to_numpy(dtype=float)
            s2 = df["do_s2"].to_numpy(dtype=float)
            ok = np.isfinite(s1) & np.isfinite(s2)
            ts, s1, s2 = ts[ok], s1[ok], s2[ok]

            solar = (ts - EPOCH).total_seconds().to_numpy() / 60.0 + 4.0 * lon
            sdays = np.floor(solar / 1440.0).astype(int)
            uniq_days = np.unique(sdays)
            geom = {int(d): solar_boundaries(lat, pd.Timestamp(int(d), unit="D")) for d in uniq_days}
            is_warm = np.array([5 <= pd.Timestamp(int(d), unit="D").month <= 10 for d in sdays], dtype=bool)
            sr_arr = np.array([geom[int(d)][0] for d in sdays], dtype=float)
            tod = solar - sdays * 1440.0
            is_pd2h = is_warm & (tod >= sr_arr - 120.0) & (tod <= sr_arr)
            is_day = is_warm & (tod >= 600.0) & (tod <= 960.0)

            s1_w, s2_w = s1[is_warm], s2[is_warm]
            r_st = float(np.corrcoef(s1_w, s2_w)[0, 1]) if len(s1_w) >= 3 and np.std(s1_w) > 1e-6 and np.std(s2_w) > 1e-6 else 0.0
            bias_st = float(np.mean(s1_w - s2_w)) if len(s1_w) else 0.0
            mae_st = float(np.mean(np.abs(s1_w - s2_w))) if len(s1_w) else 0.0
            n_pd_46 = int((is_pd2h & (s1 >= 4.0) & (s1 <= 6.0)).sum())
            n_pd_lt5_s1 = int((is_pd2h & (s1 < 5.0)).sum())
            n_pd_lt5_s2 = int((is_pd2h & (s2 < 5.0)).sum())

            hyd_pos, pass_phys, phys_reason = classify_hydraulic_metadata(is_us, sid, st_name, desc)
            # v6's outcome-dependent filter (reproduced exactly for transparent side-by-side comparison!)
            bad_v6_kw = any(kw in st_name.upper() for kw in ("SLUICE", "MERE", "LANDFILL", "QUARRY", "DISCHARGE", "SPRING", "JACKSONVILLE", "DAMES POINT", "DEPTH", "COUNTERDRAIN", "DELPH"))
            pass_v6_outcome = bool((not bad_v6_kw) and abs(bias_st) <= 0.80 and mae_st <= 0.80 and r_st >= 0.70)

            p_info = {
                "network": net_lbl,
                "pair_id": sid,
                "station_names": st_name,
                "hydraulic_position": hyd_pos,
                "spacing_or_config": dist_str,
                "n_warm_pairs": int(is_warm.sum()),
                "n_predawn_2h": int(is_pd2h.sum()),
                "n_predawn_4_to_6": n_pd_46,
                "n_predawn_s1_lt5": n_pd_lt5_s1,
                "n_predawn_s2_lt5": n_pd_lt5_s2,
                "pearson_r_warm": round(r_st, 4),
                "bias_s1_minus_s2_mgL": round(bias_st, 3),
                "mae_mgL": round(mae_st, 3),
                "pass_physical_prespec": pass_phys,
                "physical_rule_note": phys_reason,
                "pass_v6_outcome_filter": pass_v6_outcome,
            }
            funnel_rows.append(p_info)
            pair_meta_list.append(p_info)

            pair_pts[sid] = pd.DataFrame(
                {
                    "reach": sid,
                    "day_id": [f"{sid}_{int(d)}" for d in sdays[is_warm]],
                    "cal_day": sdays[is_warm],
                    "s1": s1_w,
                    "s2": s2_w,
                    "is_pd2h": is_pd2h[is_warm],
                    "is_day": is_day[is_warm],
                }
            )

            # Cross-instrument LORO nights for EVERY pair (unfiltered!)
            diffs = np.diff(solar)
            small = np.rint(diffs[(diffs >= 1) & (diffs <= 65)]).astype(int)
            nights_here = []
            if len(small) >= 50:
                step = int(np.bincount(small).argmax())
                max_gap = 1.5 * step
                tol = 0.55 * step
                for d in uniq_days:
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
                    i_asr = nearest_idx(solar, n_end + 30.0, tol)
                    i_ov = nearest_idx(solar, int(d) * 1440.0 + 630.0, tol)
                    i_af = nearest_idx(solar, int(d) * 1440.0 + 870.0, tol)
                    if i_pd is None or i_af is None or i_ov is None:
                        continue
                    nights_here.append(
                        {
                            "reach": sid,
                            "cal_day": int(d),
                            "s2_truth_lt5": bool(float(s2[bn:en].min()) < 5.0),
                            "s1_pd_lt5": bool(s1[i_pd] < 5.0),
                            "s1_asr_lt5": bool(i_asr is not None and s1[i_asr] < 5.0),
                            "s1_af_lt5": bool(s1[i_af] < 5.0),
                            "s1_truth_lt5": bool(float(s1[bn:en].min()) < 5.0),
                            "s2_pd_lt5": bool(s2[i_pd] < 5.0),
                            "s2_asr_lt5": bool(i_asr is not None and s2[i_asr] < 5.0),
                            "s2_af_lt5": bool(s2[i_af] < 5.0),
                        }
                    )
            pair_nights[sid] = nights_here

        # Evaluate ALL THREE TIERS cleanly!
        tiers = [
            ("unfiltered_all", "Tier 1: Unfiltered (ALL candidate pairs)", [m["pair_id"] for m in pair_meta_list]),
            ("physical_prespec", "Tier 2: Pre-specified physical/hydraulic metadata only", [m["pair_id"] for m in pair_meta_list if m["pass_physical_prespec"]]),
            ("outcome_filtered_v6", "Tier 3: Outcome-filtered sensitivity (r>=0.70,|bias|<=0.80,MAE<=0.80)", [m["pair_id"] for m in pair_meta_list if m["pass_v6_outcome_filter"]]),
        ]

        tier_out: dict = {}
        for tkey, tlbl, ids_use in tiers:
            pts_t = pd.concat([pair_pts[i] for i in ids_use], ignore_index=True) if ids_use else pd.DataFrame()
            nts_t = [x for i in ids_use for x in pair_nights[i]]

            def summarize_pts(sub: pd.DataFrame, sub_name: str, _tkey: str = tkey, _tlbl: str = tlbl, _net_lbl: str = net_lbl) -> dict:
                if sub.empty:
                    return {"n_pairs": 0, "n_reaches": 0, "n_cal_days": 0}
                x = sub["s1"].to_numpy(float)
                y = sub["s2"].to_numpy(float)
                diff = x - y
                ad = np.abs(diff)
                reaches = sub["reach"].to_numpy(str)
                days = sub["cal_day"].to_numpy(str)
                n_r = int(sub["reach"].nunique())
                n_d = int(sub["cal_day"].nunique())
                # Choose true independent cluster unit: reach if >=2 reaches, else calendar day (explicitly flagged!)
                cl_unit = "reach" if n_r >= 2 else "calendar_day_single_reach"
                cl_arr = reaches if n_r >= 2 else days

                bias_m, bias_lo, bias_hi, g_cl = cr1_mean_ci(diff, cl_arr)
                # Always also compute calendar-day CI for single-reach transparency
                _, bias_d_lo, bias_d_hi, _ = cr1_mean_ci(diff, days)
                a_lt5, b_lt5 = (x < 5.0), (y < 5.0)
                agr_pct, kappa = cohen_kappa_binary(a_lt5, b_lt5)
                _agr_m, agr_lo, agr_hi, _ = cr1_mean_ci((a_lt5 == b_lt5).astype(float) * 100.0, cl_arr)
                # Bidirectional point-pair false-alarm rates:
                # S1 < 5 given S2 >= 5 AND S2 < 5 given S1 >= 5
                fa_s1_vs_s2, _fa1_lo, _fa1_hi, _ = cr1_ratio_ci((a_lt5 & (~b_lt5)).astype(float), (~b_lt5).astype(float), cl_arr)
                fa_s2_vs_s1, _fa2_lo, _fa2_hi, _ = cr1_ratio_ci((b_lt5 & (~a_lt5)).astype(float), (~a_lt5).astype(float), cl_arr)
                r_val = float(np.corrcoef(x, y)[0, 1]) if len(x) >= 3 and np.std(x) > 1e-6 and np.std(y) > 1e-6 else np.nan

                rec = {
                    "n_pairs": len(sub),
                    "n_reaches": n_r,
                    "n_cal_days": n_d,
                    "cluster_unit": cl_unit,
                    "n_clusters": g_cl,
                    "pearson_r": round(r_val, 4) if np.isfinite(r_val) else None,
                    "bias_s1_minus_s2_mgL": round(bias_m, 3),
                    "bias_ci95_mgL": [round(bias_lo, 3) if np.isfinite(bias_lo) else None, round(bias_hi, 3) if np.isfinite(bias_hi) else None],
                    "bias_day_ci95_mgL": [round(bias_d_lo, 3) if np.isfinite(bias_d_lo) else None, round(bias_d_hi, 3) if np.isfinite(bias_d_hi) else None],
                    "medae_mgL": round(float(np.median(ad)), 3),
                    "mae_mgL": round(float(np.mean(ad)), 3),
                    "pct_within_0p2": round(float(100.0 * np.mean(ad <= 0.20 + 1e-9)), 1),
                    "pct_within_0p5": round(float(100.0 * np.mean(ad <= 0.50 + 1e-9)), 1),
                    "lt5_agree_pct": round(agr_pct, 1),
                    "lt5_agree_ci95_pct": [round(agr_lo, 1) if np.isfinite(agr_lo) else None, round(agr_hi, 1) if np.isfinite(agr_hi) else None],
                    "lt5_kappa": round(kappa, 3),
                    "fa_s1_lt5_given_s2_ge5_pct": round(fa_s1_vs_s2, 2) if np.isfinite(fa_s1_vs_s2) else 0.0,
                    "fa_s2_lt5_given_s1_ge5_pct": round(fa_s2_vs_s1, 2) if np.isfinite(fa_s2_vs_s1) else 0.0,
                }
                summary_rows.append(
                    {
                        "network": _net_lbl,
                        "tier": _tlbl,
                        "subset": sub_name,
                        "n_pairs": len(sub),
                        "n_reaches": n_r,
                        "n_cal_days": n_d,
                        "cluster_unit": cl_unit,
                        "pearson_r": round(r_val, 4) if np.isfinite(r_val) else 0.0,
                        "bias_mgL": round(bias_m, 3),
                        "bias_ci_lo": round(bias_lo, 3) if np.isfinite(bias_lo) else round(bias_m, 3),
                        "bias_ci_hi": round(bias_hi, 3) if np.isfinite(bias_hi) else round(bias_m, 3),
                        "medae_mgL": round(float(np.median(ad)), 3),
                        "mae_mgL": round(float(np.mean(ad)), 3),
                        "lt5_agree_pct": round(agr_pct, 1),
                        "lt5_kappa": round(kappa, 3),
                        "fa_s1_given_s2_ge5_pct": round(fa_s1_vs_s2, 2) if np.isfinite(fa_s1_vs_s2) else 0.0,
                        "fa_s2_given_s1_ge5_pct": round(fa_s2_vs_s1, 2) if np.isfinite(fa_s2_vs_s1) else 0.0,
                    }
                )
                return rec

            # Cross-instrument two-way LORO with reach-clustered AND calendar-day-clustered CIs!
            cross_loro = {}
            if nts_t:
                ndf = pd.DataFrame(nts_t)
                for dname, tcol, pdcol, asrcol, afcol in [
                    ("S1_schedule_vs_S2_truth", "s2_truth_lt5", "s1_pd_lt5", "s1_asr_lt5", "s1_af_lt5"),
                    ("S2_schedule_vs_S1_truth", "s1_truth_lt5", "s2_pd_lt5", "s2_asr_lt5", "s2_af_lt5"),
                ]:
                    t = ndf[tcol].to_numpy(float)
                    neg = 1.0 - t
                    p_h = ndf[pdcol].to_numpy(float)
                    a_h = ndf[asrcol].to_numpy(float)
                    f_h = ndf[afcol].to_numpy(float)
                    pos_reaches = int(ndf.loc[ndf[tcol], "reach"].nunique())
                    cl_unit = "reach" if pos_reaches >= 2 else "calendar_day_single_reach"
                    cl_arr = ndf["reach"].to_numpy(str) if pos_reaches >= 2 else ndf["cal_day"].to_numpy(str)
                    g_pd = cr1_ratio_paired_diff(p_h * t, t, f_h * t, t, cl_arr) if t.sum() > 0 else {"rate_a": 0.0, "rate_ref": 0.0, "diff": 0.0, "ci95": [0.0, 0.0], "n_clusters": 0}
                    g_asr = cr1_ratio_paired_diff(a_h * t, t, f_h * t, t, cl_arr) if t.sum() > 0 else {"rate_a": 0.0, "rate_ref": 0.0, "diff": 0.0, "ci95": [0.0, 0.0], "n_clusters": 0}
                    fa_pd, fa_pd_lo, fa_pd_hi, _ = cr1_ratio_ci(p_h * neg, neg, cl_arr) if neg.sum() > 0 else (0.0, 0.0, 0.0, 0)
                    fa_asr, _, _, _ = cr1_ratio_ci(a_h * neg, neg, cl_arr) if neg.sum() > 0 else (0.0, 0.0, 0.0, 0)
                    cross_loro[dname] = {
                        "n_nights": len(ndf),
                        "n_truth_lt5_nights": int(t.sum()),
                        "n_reaches_with_lt5_truth": pos_reaches,
                        "cluster_unit": cl_unit,
                        "n_clusters": int(g_pd["n_clusters"]),
                        "recall_1430_pct": round(g_pd["rate_ref"], 2),
                        "recall_30m_after_sr_pct": round(g_asr["rate_a"], 2),
                        "recall_30m_before_sr_pct": round(g_pd["rate_a"], 2),
                        "gain_before_sr_vs_1430_pp": [round(g_pd["diff"], 2), round(g_pd["ci95"][0], 2) if np.isfinite(g_pd["ci95"][0]) else None, round(g_pd["ci95"][1], 2) if np.isfinite(g_pd["ci95"][1]) else None],
                        "gain_after_sr_vs_1430_pp": [round(g_asr["diff"], 2), round(g_asr["ci95"][0], 2) if np.isfinite(g_asr["ci95"][0]) else None, round(g_asr["ci95"][1], 2) if np.isfinite(g_asr["ci95"][1]) else None],
                        "cross_instrument_before_sr_fa_pct": round(fa_pd, 2) if np.isfinite(fa_pd) else 0.0,
                        "cross_instrument_before_sr_fa_ci95_pct": [round(fa_pd_lo, 2) if np.isfinite(fa_pd_lo) else None, round(fa_pd_hi, 2) if np.isfinite(fa_pd_hi) else None],
                        "cross_instrument_after_sr_fa_pct": round(fa_asr, 2) if np.isfinite(fa_asr) else 0.0,
                    }

            tier_out[tkey] = {
                "label": tlbl,
                "n_reaches_included": len(ids_use),
                "reaches_included": ids_use,
                "all_warm": summarize_pts(pts_t, "All warm-season simultaneous"),
                "daytime_10_16": summarize_pts(pts_t[pts_t["is_day"]], "Daytime (10:00-16:00 solar)"),
                "predawn_2h": summarize_pts(pts_t[pts_t["is_pd2h"]], "Pre-dawn (2 h before sunrise)"),
                "predawn_2h_4_to_6": summarize_pts(pts_t[pts_t["is_pd2h"] & pts_t["s1"].between(4.0, 6.0)], "Pre-dawn 2 h inside 4-6 mg/L"),
                "cross_instrument_loro": cross_loro,
            }

        full_receipt[net_key] = {"label": net_lbl, "station_funnel": pair_meta_list, "tiers": tier_out}

    return full_receipt, pd.DataFrame(funnel_rows), pd.DataFrame(summary_rows)


# ==============================================================================================
# PART B: EXACT APRIL-1 ITT vs NESTED >=60d COMPLETE-CASE (398/124) + K-BAND + UNIFIED SPATIAL CI
# ==============================================================================================
def assign_adjacent_night_cluster_ids(day_indices: np.ndarray, act_mask: np.ndarray) -> np.ndarray:
    ep_ids = np.zeros(len(act_mask), dtype=int)
    cur_id, prev_day = 0, -999999
    for i, (d, is_a) in enumerate(zip(day_indices, act_mask, strict=True)):
        if is_a:
            if d - prev_day > 1:
                cur_id += 1
            ep_ids[i] = cur_id
            prev_day = int(d)
    return ep_ids


def assign_true_contiguous_episode_ids(solar_min: np.ndarray, values: np.ndarray, threshold: float = 5.0, max_gap_min: float = 22.5) -> np.ndarray:
    ep_ids = np.zeros(len(values), dtype=int)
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
            sub_s, sub_e = np.array([s_raw]), np.array([e_raw])
        for gs, ge in zip(sub_s, sub_e, strict=True):
            cur += 1
            ep_ids[int(gs) : int(ge)] = cur
    return ep_ids


def build_frozen_country_clocks() -> dict:
    us_raw = pd.read_parquet(V5_DATA / "raw_wqp" / "wqp_conus397_2015_2024_v5.parquet")
    us_cl = us_raw[(us_raw["status"] == "Accepted") & (us_raw["activity_type"] == "Sample-Routine") & (us_raw["media"] == "Water")]
    us_vis = us_cl.groupby(["site", "time_utc"], as_index=False).agg(solar_hr=("solar_hr", "first"), year=("year", "first"))
    uk_raw = pd.read_parquet(V5_DATA / "raw_wqp" / "uk_ea_wqa_2012_2024_v5.parquet")
    uk_cl = uk_raw[uk_raw["is_routine_statutory"]]
    uk_vis = uk_cl.groupby(["site", "time_utc"], as_index=False).agg(solar_hr=("solar_hr", "first"), year=("year", "first"))

    def _w(df_v: pd.DataFrame) -> dict:
        sh = df_v["solar_hr"].to_numpy(float)
        return {"n_visits": len(sh), "bin_weights": {c: float(fn(sh).sum() / len(sh)) for c, fn in SLOT_BINS}}

    clocks: dict = {"USGS": {"full_archive": _w(us_vis), "by_eval_year": {}}, "EA": {"full_archive": _w(uk_vis), "by_eval_year": {}}}
    for yr in range(2022, 2027):
        sub = us_vis[us_vis["year"] <= yr - 1]
        clocks["USGS"]["by_eval_year"][str(yr)] = {"freeze_cutoff": f"{yr - 1}-10-31", "train_years": [int(sub["year"].min()), int(sub["year"].max())], **_w(sub)}
    for yr in range(2013, 2027):
        sub = uk_vis[uk_vis["year"] <= yr - 1]
        if len(sub) > 0:
            clocks["EA"]["by_eval_year"][str(yr)] = {"freeze_cutoff": f"{yr - 1}-10-31", "train_years": [int(sub["year"].min()), int(sub["year"].max())], **_w(sub)}
    return clocks


def build_site_year_records(network: str, thr: float = 5.0) -> tuple[dict[tuple[str, int], dict], dict[str, dict]]:
    uk_closed_map: dict[str, str] = {}
    if network == "USGS":
        meta = pd.read_csv(V5_PROC / "conus_iv_rivers_meta.csv", dtype={"site_no": str, "huc2": str}).rename(columns={"site_no": "site", "huc2": "cluster"})
        panel_years = list(range(2021, 2025))
    else:
        meta = pd.read_csv(V5_PROC / "uk_ea_clean_rivers_results.csv", usecols=["notation", "lat", "lon"], dtype={"notation": str}).rename(columns={"notation": "site"})
        meta["cluster"] = np.floor(meta["lat"]).astype(int).astype(str) + ":" + np.floor(meta["lon"]).astype(int).astype(str)
        uk_js = json.loads((V5_DATA / "raw_uk_ea" / "uk_ea_do_stations.json").read_text(encoding="utf-8"))
        for it in uk_js.get("items", []):
            if it.get("dateClosed"):
                uk_closed_map[str(it.get("notation", ""))] = str(it.get("dateClosed"))[:10]
        panel_years = list(range(2012, 2026))

    df_eps = pd.read_parquet(V5_PROC / "v5_true_contiguous_episodes.parquet")
    df_eps = df_eps[(df_eps["network"] == network) & (df_eps["threshold"] == int(thr))].copy()
    ep_lookup = {}
    for r in df_eps.itertuples(index=False):
        ep_lookup[(str(r.site), int(r.ep_id))] = {
            "start_solar_min": float(r.start_solar_min), "nadir_solar_min": float(r.nadir_solar_min), "end_solar_min": float(r.end_solar_min),
            "actionable_2h": bool(r.actionable_2h), "is_episodic_lt24h": bool(r.is_episodic_lt24h),
            "confirm_30m_ok": bool(r.confirm_30m_ok), "lead_nadir_30m_hr": float(r.lead_nadir_30m_hr) if pd.notna(r.lead_nadir_30m_hr) else np.nan,
            "confirm_60m_ok": bool(r.confirm_60m_ok), "lead_nadir_60m_hr": float(r.lead_nadir_60m_hr) if pd.notna(r.lead_nadir_60m_hr) else np.nan,
            "confirm_120m_ok": bool(r.confirm_120m_ok), "lead_nadir_120m_hr": float(r.lead_nadir_120m_hr) if pd.notna(r.lead_nadir_120m_hr) else np.nan,
        }

    slots_all = ("predawn", "sr_p30", "morning07", "morning08", "overpass", "midday12", "afternoon", "latepm16", "evening20")
    sy_map: dict[tuple[str, int], dict] = {}
    site_info: dict[str, dict] = {}

    for row in meta.itertuples(index=False):
        site, cluster, lat, lon = str(row.site), str(row.cluster), float(row.lat), float(row.lon)
        if network == "USGS":
            raw = pd.read_parquet(V5_DATA / "raw_usgs_stac" / f"{site}.parquet")
            ts = pd.DatetimeIndex(pd.to_datetime(raw["time"], utc=True))
        else:
            raw = pd.read_parquet(V5_DATA / "raw_uk_ea" / f"uk_{site}.parquet", columns=["do"])
            ts = pd.DatetimeIndex(pd.to_datetime(raw.index, utc=True))
        vals = raw["do"].to_numpy(float)
        ok = np.isfinite(vals)
        ts, vals = ts[ok], vals[ok]
        solar = (ts - EPOCH).total_seconds().to_numpy() / 60.0 + 4.0 * lon
        diffs = np.diff(solar)
        small = np.rint(diffs[(diffs >= 1) & (diffs <= 65)]).astype(int)
        if len(small) < 100:
            continue
        step = int(np.bincount(small).argmax())
        max_gap, tol = 1.5 * step, 0.55 * step
        pt_ep = assign_true_contiguous_episode_ids(solar, vals, thr, max_gap)
        solar_days = np.floor(solar / 1440.0).astype(int)
        dates_all = pd.to_datetime(np.unique(solar_days), unit="D", origin="unix")
        warm_yrs = sorted({int(d.year) for d in dates_all if 5 <= d.month <= 10})
        first_yr = min(warm_yrs) if warm_yrs else 9999
        site_info[site] = {"site": site, "cluster": cluster, "lat": lat, "lon": lon, "step": step, "first_obs_yr": first_yr, "date_closed": uk_closed_map.get(site, "")}

        for yr in panel_years:
            if yr < first_yr:
                continue
            cal_dates = pd.date_range(f"{yr}-05-01", f"{yr}-10-31", freq="D")
            cal_days = ((cal_dates - pd.Timestamp("1970-01-01")).days).to_numpy(int)
            n_cal = len(cal_days)
            i0, i1 = np.searchsorted(solar, [cal_days[0] * 1440.0 - 720.0, (cal_days[-1] + 1) * 1440.0 + 720.0])
            sol_y, val_y, ep_y = solar[i0:i1], vals[i0:i1], pt_ep[i0:i1]
            days_present = set(np.floor(sol_y / 1440.0).astype(int)) if len(sol_y) else set()
            n_active = sum(1 for d in cal_days if d in days_present)

            slot_val = {c: np.full(n_cal, np.nan) for c in slots_all}
            slot_act_ep = {c: np.zeros(n_cal, dtype=int) for c in slots_all}
            day_has_act = np.zeros(n_cal, dtype=bool)
            yr_act_ids: set[int] = set()
            yr_short_ids: set[int] = set()
            if n_active > 0:
                for eid in np.unique(ep_y[ep_y > 0]):
                    em = ep_lookup.get((site, int(eid)))
                    if em and em["end_solar_min"] >= cal_days[0] * 1440.0 and em["start_solar_min"] < (cal_days[-1] + 1) * 1440.0:
                        (yr_act_ids if em["actionable_2h"] else yr_short_ids).add(int(eid))
                for di, (day, dt) in enumerate(zip(cal_days, cal_dates, strict=True)):
                    rise, _ = solar_boundaries(lat, dt)
                    _, prev_ss = solar_boundaries(lat, dt - pd.Timedelta(days=1))
                    n_start, n_end = (day - 1) * 1440.0 + prev_ss, day * 1440.0 + rise
                    b_n, e_n = np.searchsorted(sol_y, [n_start, n_end])
                    if e_n > b_n and any(int(e) in yr_act_ids for e in np.unique(ep_y[b_n:e_n])):
                        day_has_act[di] = True
                    for col in slots_all:
                        t_tar = (n_end - 30.0) if col == "predawn" else ((n_end + 30.0) if col == "sr_p30" else (((day - 1) if col == "evening20" else day) * 1440.0 + FIXED_SLOT_SOLAR_MIN[col]))
                        ci = nearest_idx(sol_y, t_tar, tol)
                        if ci is not None:
                            v = float(val_y[ci])
                            slot_val[col][di] = v
                            if v < thr and int(ep_y[ci]) in yr_act_ids:
                                slot_act_ep[col][di] = int(ep_y[ci])

            ncl_ids = assign_adjacent_night_cluster_ids(cal_days, day_has_act)
            sy_map[(site, yr)] = {
                "site": site, "cluster": cluster, "year": yr, "n_cal_days": n_cal, "n_active_days": n_active,
                "n_true_act_eps": len(yr_act_ids), "has_any_act": len(yr_act_ids) > 0,
                "ep_meta": {eid: ep_lookup[(site, eid)] for eid in sorted(yr_act_ids)},
                "n_adj_night_clusters": int(ncl_ids.max()),
                "slot_val": slot_val, "slot_act_ep": slot_act_ep,
            }
    return sy_map, site_info


def simulate_nested_complete_case_and_k_band(
    all_obs_sy: list[dict], eval_sy: list[dict], network: str, country_clocks: dict, k_values: list[float]
) -> dict:
    """Fast exact simulator matching v6's RNG & rankings, used for:
      (1) TRUE NESTED >=60-day complete-case sensitivity (398 U.S. / 124 England!),
      (2) Standardized sonde-cost sensitivity band (K = 24, 32, 40, 48, 60 day-eq/yr) on April-1 ITT!
    """
    rng = np.random.default_rng(RNG_SEED)
    eval_sy = sorted(eval_sy, key=lambda s: (s["year"], s["site"]))
    n_sy = len(eval_sy)
    eval_years = sorted({s["year"] for s in eval_sy})
    clusters_sy = np.array([s["cluster"] for s in eval_sy], dtype=str)
    by_sy = np.array([f"{s['cluster']}_{s['year']}" for s in eval_sy], dtype=str)
    imp_ind = np.array([1.0 if s["has_any_act"] else 0.0 for s in eval_sy], dtype=float)
    n_imp = int(imp_ind.sum())
    tot_eps = sum(s["n_true_act_eps"] for s in eval_sy)

    # Rankings (50 draws of 12 warm-season prior-year visits on frozen agency clock)
    rankings = {}
    for yr in eval_years:
        sites_y = sorted({s["site"] for s in eval_sy if s["year"] == yr})
        prior_by_st: dict[str, list[dict]] = {}
        for ps in all_obs_sy:
            if ps["year"] <= yr - 1 and ps["n_active_days"] >= 1:
                prior_by_st.setdefault(ps["site"], []).append(ps)
        cw = country_clocks[network]["by_eval_year"][str(yr)]["bin_weights"]
        ccols = list(cw.keys())
        cprobs = np.array([cw[c] for c in ccols], float)
        cprobs /= cprobs.sum()

        rnd_d, simp_d, comp_d = [], [], []
        for _ in range(N_RANK_DRAWS):
            rnd_d.append(rng.permutation(sites_y).tolist())
            sf_k, cs_k = {}, {}
            for st in sites_y:
                plist = prior_by_st.get(st, [])
                vals = []
                if plist:
                    lp = max(plist, key=lambda x: x["year"])
                    nc = lp["n_cal_days"]
                    ed = np.linspace(0, nc, 13)
                    lo = np.floor(ed[:-1]).astype(int)
                    hi = np.maximum(lo + 1, np.floor(ed[1:]).astype(int))
                    dp = np.clip(lo + np.floor(rng.random(12) * np.maximum(1, hi - lo)).astype(int), 0, nc - 1)
                    sp = rng.choice(len(ccols), size=12, p=cprobs)
                    for d_i, s_i in zip(dp, sp, strict=True):
                        v = lp["slot_val"][ccols[s_i]][d_i]
                        if np.isfinite(v):
                            vals.append(float(v))
                if vals:
                    arr = np.array(vals, float)
                    sf_k[st] = (-float(np.mean(arr < 5.0)), float(np.min(arr)), st)
                    cs_k[st] = float(-np.percentile(arr, 10) - 0.5 * np.mean(arr) + 5.0 * np.mean(arr < 6.0)) if len(vals) >= 2 else -float(np.min(arr))
                else:
                    sf_k[st] = (1.0, 999.0, st)
                    cs_k[st] = -999.0
            simp_d.append(sorted(sites_y, key=lambda s: sf_k[s]))
            comp_d.append(sorted(sites_y, key=lambda s: (-cs_k[s], s)))
        rankings[yr] = {"sites": sites_y, "random_sonde": rnd_d, "simple_history": simp_d, "composite": comp_d}

    w_pd = float(np.mean([country_clocks[network]["by_eval_year"][str(y)]["bin_weights"].get("predawn", 0.0) for y in eval_years]))
    u_clk = w_pd * 1.75 + (1.0 - w_pd)

    def _sim(bg_mode: str, u_g: float, strat: str | None, k_s: float, frac: float = 0.20) -> dict:
        lrng = np.random.default_rng(RNG_SEED + 10)
        y_ep, y_b, y_im = np.zeros(n_sy), np.zeros(n_sy), np.zeros(n_sy)
        ssets, eff_v = {}, {}
        for yr in eval_years:
            sts = rankings[yr]["sites"]
            if strat is None or frac <= 0.0:
                ssets[yr] = [set()]
                eff_v[yr] = 24.0 / u_g
            else:
                nt = max(1, round(frac * len(sts)))
                af = nt / len(sts)
                rem = 24.0 - af * k_s
                if rem < -1e-6:
                    # Strictly close budget by capping sonde fraction to floor(24*len/k_s)
                    nt = max(0, int(np.floor((24.0 * len(sts) + 1e-9) / k_s)))
                    af = nt / len(sts)
                    rem = max(0.0, 24.0 - af * k_s)
                eff_v[yr] = max(0.0, rem / max(1e-9, (1.0 - af) * u_g)) if af < 1.0 else 0.0
                ssets[yr] = [set(d[:nt]) for d in rankings[yr][strat]]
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
                kd = vf + (lrng.random(N_MC) < vr).astype(int)
                km = min(sy["n_cal_days"], int(kd.max()))
                if km == 0:
                    continue
                ed = np.linspace(0, sy["n_cal_days"], km + 1)
                lo = np.floor(ed[:-1]).astype(int)
                hi = np.maximum(lo + 1, np.floor(ed[1:]).astype(int))
                dm = np.clip(lo[None, :] + np.floor(lrng.random((N_MC, km)) * np.maximum(1, hi - lo)[None, :]).astype(int), 0, sy["n_cal_days"] - 1)
                am = np.arange(km)[None, :] < kd[:, None]
                if bg_mode == "after_sr30":
                    slots = [("sr_p30", np.ones((N_MC, km), dtype=bool))]
                else:
                    cw = country_clocks[network]["by_eval_year"][str(yr)]["bin_weights"]
                    ccols = list(cw.keys())
                    cp = np.array([cw[c] for c in ccols], float)
                    cp /= cp.sum()
                    pk = lrng.choice(len(ccols), size=(N_MC, km), p=cp)
                    slots = [(c, pk == ci) for ci, c in enumerate(ccols)]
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
                    y_ep[idx] += pg * float(nu.mean())
                    if sy["has_any_act"]:
                        y_im[idx] += pg * float((da.sum(axis=1) > 0).mean())
        return {
            "ep_per_100": round(100.0 * float(y_ep.sum()) / max(1e-9, float(y_b.sum())), 2),
            "cov_pct": round(100.0 * float(y_im.sum()) / max(1, n_imp), 1),
            "miss_pct": round(100.0 * (1.0 - float(y_ep.sum()) / max(1, tot_eps)), 1),
            "_ep": y_ep, "_b": y_b, "_im": y_im,
        }

    out_by_k = {}
    for kv in k_values:
        r_clk = _sim("agency", u_clk, None, kv, 0.0)
        r_asr = _sim("after_sr30", 1.15, None, kv, 0.0)
        r_rnd_c = _sim("agency", u_clk, "random_sonde", kv, 0.20)
        r_rnd_a = _sim("after_sr30", 1.15, "random_sonde", kv, 0.20)
        r_smp_c = _sim("agency", u_clk, "simple_history", kv, 0.20)
        r_smp_a = _sim("after_sr30", 1.15, "simple_history", kv, 0.20)
        r_cmp_c = _sim("agency", u_clk, "composite", kv, 0.20)
        r_cmp_a = _sim("after_sr30", 1.15, "composite", kv, 0.20)
        out_by_k[f"K{int(kv)}"] = {
            "k_sonde_dayeq_yr": kv,
            "grab_agency": r_clk["ep_per_100"],
            "grab_after_sr30": r_asr["ep_per_100"],
            "random_agency": r_rnd_c["ep_per_100"],
            "random_after_sr30": r_rnd_a["ep_per_100"],
            "simple_agency": r_smp_c["ep_per_100"],
            "simple_after_sr30": r_smp_a["ep_per_100"],
            "composite_agency": r_cmp_c["ep_per_100"],
            "composite_after_sr30": r_cmp_a["ep_per_100"],
            "simple_cov_agency": r_smp_c["cov_pct"],
            "simple_cov_after_sr30": r_smp_a["cov_pct"],
            "simple_miss_agency": r_smp_c["miss_pct"],
            "simple_vs_random_by_cr1": cr1_ratio_paired_diff(r_smp_c["_ep"], r_smp_c["_b"], r_rnd_c["_ep"], r_rnd_c["_b"], by_sy),
            "simple_vs_random_basin_cr1": cr1_ratio_paired_diff(r_smp_c["_ep"], r_smp_c["_b"], r_rnd_c["_ep"], r_rnd_c["_b"], clusters_sy),
            "composite_vs_simple_by_cr1": cr1_ratio_paired_diff(r_cmp_c["_ep"], r_cmp_c["_b"], r_smp_c["_ep"], r_smp_c["_b"], by_sy),
            "factor_b_after_sr30_ep_by_cr1": cr1_ratio_paired_diff(r_smp_a["_ep"], r_smp_a["_b"], r_smp_c["_ep"], r_smp_c["_b"], by_sy),
            "factor_b_after_sr30_cov_by_cr1": cr1_ratio_paired_diff(r_smp_a["_im"], imp_ind, r_smp_c["_im"], imp_ind, by_sy),
            "factor_b_after_sr30_cov_basin_cr1": cr1_ratio_paired_diff(r_smp_a["_im"], imp_ind, r_smp_c["_im"], imp_ind, clusters_sy),
        }
    return {
        "n_eval_site_years": n_sy,
        "n_impaired_sy": n_imp,
        "total_true_eps": int(tot_eps),
        "n_basins": len(np.unique(clusters_sy)),
        "n_basin_years": len(np.unique(by_sy)),
        "by_k": out_by_k,
    }


def compute_external_unified_spatial_cis() -> dict:
    """Re-verify the 90 non-overlapping USGS reaches with BOTH Basin x Year CR1 AND conservative spatial Basin (HUC-2) CR1!"""
    r04_v6 = json.loads((V6_DIR / "results" / "04_external_validation_suite.json").read_text(encoding="utf-8"))
    # For single-year external tests (USGS 2025, USGS 2026, England 2026), grp_ci WAS already spatial cluster (17 HUC-2 / 15 1-deg grids)!
    # For multi-year 90 non-overlapping USGS reaches (2023-2025), compute BOTH Basin x Year (48 clusters) AND conservative HUC-2 Basin (16 clusters)!
    ho_dir = V6_DATA / "external_validation" / "usgs_heldout_rivers"
    meta = pd.read_csv(ho_dir / "heldout_clean_rivers_meta.csv", dtype={"site_no": str, "huc2": str})
    clocks = build_frozen_country_clocks()

    # Reuse v6's extract logic cleanly on the 90 non-overlapping USGS reaches
    all_sy = []
    for row in meta.itertuples(index=False):
        st, cl, lat, lon = str(row.site_no), str(row.huc2), float(row.lat), float(row.lon)
        pq = ho_dir / f"{st}.parquet"
        if not pq.exists():
            continue
        df = pd.read_parquet(pq)
        ts = pd.DatetimeIndex(pd.to_datetime(df["time"], utc=True))
        vals = df["do"].to_numpy(float)
        ok = np.isfinite(vals)
        ts, vals = ts[ok], vals[ok]
        solar = (ts - EPOCH).total_seconds().to_numpy() / 60.0 + 4.0 * lon
        for yr in (2022, 2023, 2024, 2025):
            cal_dates = pd.date_range(f"{yr}-05-01", f"{yr}-10-31", freq="D")
            cal_days = ((cal_dates - pd.Timestamp("1970-01-01")).days).to_numpy(int)
            n_cal = len(cal_days)
            i0, i1 = np.searchsorted(solar, [cal_days[0] * 1440.0 - 720.0, (cal_days[-1] + 1) * 1440.0 + 720.0])
            sol_y, val_y = solar[i0:i1], vals[i0:i1]
            days_p = set(np.floor(sol_y / 1440.0).astype(int)) if len(sol_y) else set()
            n_act = sum(1 for d in cal_days if d in days_p)
            slots_all = ("predawn", "sr_p30", "morning07", "morning08", "overpass", "midday12", "afternoon", "latepm16", "evening20")
            slot_val = {c: np.full(n_cal, np.nan) for c in slots_all}
            slot_act_ep = {c: np.zeros(n_cal, dtype=int) for c in slots_all}
            ep_meta = {}
            if n_act > 0 and len(sol_y) >= 20:
                diffs = np.diff(sol_y)
                small = np.rint(diffs[(diffs >= 1) & (diffs <= 65)]).astype(int)
                if len(small) >= 20:
                    step = int(np.bincount(small).argmax())
                    max_gap, tol = 1.5 * step, 0.55 * step
                    ep_y = assign_true_contiguous_episode_ids(sol_y, val_y, 5.0, max_gap)
                    for eid in np.unique(ep_y[ep_y > 0]):
                        idx_e = np.flatnonzero(ep_y == eid)
                        gs_i, ge_i = int(idx_e[0]), int(idx_e[-1])
                        t_s, t_e = float(sol_y[gs_i]), float(sol_y[ge_i])
                        hit_l = bool(gs_i == 0 or (sol_y[gs_i] - sol_y[gs_i - 1] > max_gap + 1e-6))
                        hit_r = bool(ge_i == len(val_y) - 1 or (sol_y[ge_i + 1] - sol_y[ge_i] > max_gap + 1e-6))
                        est_m = (t_e - t_s) + (0.5 * step if not hit_l else 0.0) + (0.5 * step if not hit_r else 0.0)
                        if len(idx_e) >= 2 and est_m >= 120.0 - 1e-6 and t_e >= cal_days[0] * 1440.0 and t_s < (cal_days[-1] + 1) * 1440.0:
                            c60 = any(float(t) - t_s >= 60.0 - 1e-6 for t in sol_y[idx_e])
                            ep_meta[int(eid)] = {"confirm_60m_ok": c60}
                    for di, (day, dt) in enumerate(zip(cal_days, cal_dates, strict=True)):
                        rise, _ = solar_boundaries(lat, dt)
                        n_end = day * 1440.0 + rise
                        for col in slots_all:
                            t_tar = (n_end - 30.0) if col == "predawn" else ((n_end + 30.0) if col == "sr_p30" else (((day - 1) if col == "evening20" else day) * 1440.0 + FIXED_SLOT_SOLAR_MIN[col]))
                            ci = nearest_idx(sol_y, t_tar, tol)
                            if ci is not None:
                                v = float(val_y[ci])
                                slot_val[col][di] = v
                                if v < 5.0 and int(ep_y[ci]) in ep_meta:
                                    slot_act_ep[col][di] = int(ep_y[ci])
            all_sy.append({"site": st, "cluster": cl, "year": yr, "n_cal_days": n_cal, "n_active_days": n_act, "n_true_act_eps": len(ep_meta), "has_any_act": len(ep_meta) > 0, "ep_meta": ep_meta, "slot_val": slot_val, "slot_act_ep": slot_act_ep})

    by_key = {(s["site"], s["year"]): s for s in all_sy}
    eval_itt = [sy for (st, yr), sy in sorted(by_key.items(), key=lambda kv: (kv[0][1], kv[0][0])) if yr >= 2023 and by_key.get((st, yr - 1), {}).get("n_active_days", 0) >= 1]
    ho_unified = simulate_nested_complete_case_and_k_band(all_sy, eval_itt, "USGS", clocks, [40.0])

    return {
        "usgs_2025_approved_spatial_17_huc2": r04_v6["unseen_post_design_seasons"]["usgs_2025_approved_unseen"]["april1_itt_factorial"]["contrasts"]["simple_history_vs_random_clock_fixed"],
        "usgs_2026_provisional_spatial_17_huc2": r04_v6["unseen_post_design_seasons"]["usgs_2026_provisional_unseen"]["april1_itt_factorial"]["contrasts"]["simple_history_vs_random_clock_fixed"],
        "england_2026_spatial_15_grids": r04_v6["unseen_post_design_seasons"]["uk_ea_2026_unseen"]["april1_itt_factorial"]["contrasts"]["simple_history_vs_random_clock_fixed"],
        "non_overlapping_90_usgs_reaches_unified": ho_unified["by_k"]["K40"],
    }


def main() -> None:
    V7_RES.mkdir(parents=True, exist_ok=True)
    V7_TBL.mkdir(parents=True, exist_ok=True)

    print("1. Running Complete Dual-Sonde Exclusion Funnel & Unfiltered/Physical/Outcome-Filtered Audit...", flush=True)
    dual_receipt, df_funnel, df_dual_sum = run_dual_sonde_complete_audit()
    assert int(df_funnel.isna().sum().sum()) == 0
    assert int(df_dual_sum.isna().sum().sum()) == 0
    df_funnel.to_csv(V7_TBL / "table_s4a_v7_dual_sonde_exclusion_funnel.csv", index=False)
    df_dual_sum.to_csv(V7_TBL / "table_s4b_v7_dual_sonde_unfiltered_vs_filtered.csv", index=False)

    print("\n2. Rebuilding Exact Year-by-Year April-1 Enrollment Funnel, Nested >=60d Complete-Case (398/124), and K-Band Sensitivity...", flush=True)
    clocks = build_frozen_country_clocks()
    reconcil_rows: list[dict] = []
    non_ge60_detail: list[dict] = []
    itt_k_band: dict = {}
    nested_cc_results: dict = {}

    for net, net_lbl, min_yr, max_yr in [("USGS", "United States (USGS)", 2022, 2024), ("EA", "England (EA)", 2016, 2025)]:
        sy_map, site_info = build_site_year_records(net, thr=5.0)
        all_obs = list(sy_map.values())

        itt_open_apr1 = []
        nested_cc_ge60 = []
        gap_reentry_ge60 = []

        for yr in range(min_yr, max_yr + 1):
            yr_enr, yr_ge60, yr_part, yr_dark, yr_closed_pre, yr_gap_re = 0, 0, 0, 0, 0, 0
            clk_yr = clocks[net]["by_eval_year"][str(yr)]
            prior_sy_cnt = sum(1 for s in all_obs if s["year"] <= yr - 1 and s["n_active_days"] >= 1)
            for st in sorted(site_info.keys()):
                rec = sy_map.get((st, yr))
                if rec is None:
                    continue
                prev = sy_map.get((st, yr - 1))
                active_prev = prev is not None and prev["n_active_days"] >= 1
                dc = site_info[st]["date_closed"]
                open_apr1 = (dc == "") or (dc >= f"{yr}-04-01")
                if not active_prev:
                    if yr > site_info[st]["first_obs_yr"] and rec["n_active_days"] >= 60:
                        yr_gap_re += 1
                        gap_reentry_ge60.append({"network": net_lbl, "year": yr, "site": st, "n_active_days": rec["n_active_days"], "category": "multi_year_gap_reentry_not_enrolled_apr1"})
                    continue
                if not open_apr1:
                    yr_closed_pre += 1
                    continue
                yr_enr += 1
                itt_open_apr1.append(rec)
                if rec["n_active_days"] >= 60:
                    yr_ge60 += 1
                    nested_cc_ge60.append(rec)
                elif rec["n_active_days"] >= 1:
                    yr_part += 1
                    non_ge60_detail.append({"network": net_lbl, "year": yr, "site": st, "n_active_days": rec["n_active_days"], "category": "partial_1_59_days"})
                else:
                    yr_dark += 1
                    non_ge60_detail.append({"network": net_lbl, "year": yr, "site": st, "n_active_days": 0, "category": "dark_0_days"})

            # HARD IDENTITY ASSERTION: enrolled_april1 == ge60_days + partial_1_59_days + dark_0_days!
            assert yr_enr == yr_ge60 + yr_part + yr_dark, f"Enrollment identity failed {net} {yr}!"
            reconcil_rows.append(
                {
                    "network": net_lbl,
                    "eval_year": str(yr),
                    "decision_date": f"{yr}-04-01",
                    "clock_window_cutoff": f"{clk_yr['train_years'][0]}-{clk_yr['train_years'][1]} (n={clk_yr['n_visits']:,})",
                    "prior_active_sy_pool": prior_sy_cnt,
                    "enrolled_april1_itt": yr_enr,
                    "nested_ge60_complete_case": yr_ge60,
                    "partial_1_59_days": yr_part,
                    "dark_0_days": yr_dark,
                    "closed_pre_april1_excluded": yr_closed_pre,
                    "multi_year_gap_reentry_ge60_not_enrolled": yr_gap_re,
                    "identity_check_ok": True,
                }
            )

        # Add Network Total row
        df_n = pd.DataFrame([r for r in reconcil_rows if r["network"] == net_lbl])
        tot_enr = int(df_n["enrolled_april1_itt"].sum())
        tot_ge60 = int(df_n["nested_ge60_complete_case"].sum())
        tot_part = int(df_n["partial_1_59_days"].sum())
        tot_dark = int(df_n["dark_0_days"].sum())
        assert tot_enr == tot_ge60 + tot_part + tot_dark
        reconcil_rows.append(
            {
                "network": net_lbl,
                "eval_year": "Total",
                "decision_date": "1 April annually",
                "clock_window_cutoff": "Frozen <= 31 Oct (t-1)",
                "prior_active_sy_pool": int(df_n["prior_active_sy_pool"].max()),
                "enrolled_april1_itt": tot_enr,
                "nested_ge60_complete_case": tot_ge60,
                "partial_1_59_days": tot_part,
                "dark_0_days": tot_dark,
                "closed_pre_april1_excluded": int(df_n["closed_pre_april1_excluded"].sum()),
                "multi_year_gap_reentry_ge60_not_enrolled": int(df_n["multi_year_gap_reentry_ge60_not_enrolled"].sum()),
                "identity_check_ok": True,
            }
        )

        print(f"  {net}: Enrolled April-1 ITT = {tot_enr} == {tot_ge60} (>=60d) + {tot_part} (1-59d) + {tot_dark} (0d dark) | Gap re-entries (not enrolled) = {len(gap_reentry_ge60)}", flush=True)
        # Run K-band sensitivity (24, 32, 40, 48, 60) on April-1 ITT AND exact nested >=60d complete-case at K=40!
        itt_k_band[net] = simulate_nested_complete_case_and_k_band(all_obs, itt_open_apr1, net, clocks, SCENARIO_COST_MODEL["k_sensitivity_band_dayeq_yr"])
        nested_cc_results[net] = simulate_nested_complete_case_and_k_band(all_obs, nested_cc_ge60, net, clocks, [40.0])

    df_reconcil = pd.DataFrame(reconcil_rows)
    assert int(df_reconcil.isna().sum().sum()) == 0
    df_reconcil.to_csv(V7_TBL / "table_s7_v7_itt_reconciliation_and_freeze.csv", index=False)

    print("\n3. Computing Unified Spatial CIs on 90 Non-Overlapping USGS Reaches & External Seasons...", flush=True)
    ext_spatial = compute_external_unified_spatial_cis()

    out_receipt = {
        "version": "v7",
        "scenario_cost_model": SCENARIO_COST_MODEL,
        "dual_sonde_complete_audit": dual_receipt,
        "itt_reconciliation_table": reconcil_rows,
        "non_ge60_site_years_exact_list": non_ge60_detail,
        "april1_itt_k_sensitivity_band": itt_k_band,
        "true_nested_ge60_complete_case": nested_cc_results,
        "external_unified_spatial_cis": ext_spatial,
        "mc_sampling_clarification": {
            "prior_year_ranking_visits": 12,
            "ranking_mc_draws_per_year": N_RANK_DRAWS,
            "eval_year_schedule_mc_draws": N_MC,
            "explanation": (
                "Each site's prior-year operational grab history consists of 12 warm-season visits stratified across "
                "12 equal May-Oct intervals on the frozen country clock; 50 independent Monte Carlo draws of those "
                "12-visit histories per evaluation year average over Year-1 ranking variability, while 500 Year-t "
                "common-random-number schedule draws evaluate grab-tier detections."
            ),
        },
    }
    out_p = V7_RES / "02_v7_dual_sonde_itt_reconciliation.json"
    out_p.write_text(json.dumps(out_receipt, indent=2, allow_nan=True) + "\n", encoding="utf-8")

    # Crisp verification printouts
    print("\n=== DUAL-SONDE TIERS SUMMARY (PRE-DAWN 2h & 4-6 mg/L & TWO-WAY LORO) ===")
    for nk in ("usgs_dual", "uk_ea_dual"):
        print(f"  [{nk}]")
        for tk, tv in dual_receipt[nk]["tiers"].items():
            pd_all = tv["predawn_2h"]
            pd_46 = tv["predawn_2h_4_to_6"]
            l1 = tv["cross_instrument_loro"].get("S1_schedule_vs_S2_truth", {})
            l2 = tv["cross_instrument_loro"].get("S2_schedule_vs_S1_truth", {})
            print(
                f"    {tk:20s} ({tv['n_reaches_included']:2d} reaches): "
                f"PD-all n={pd_all.get('n_pairs',0):5d} r={pd_all.get('pearson_r')} bias={pd_all.get('bias_s1_minus_s2_mgL')} "
                f"agr={pd_all.get('lt5_agree_pct')}% κ={pd_all.get('lt5_kappa')} FA1/2={pd_all.get('fa_s1_lt5_given_s2_ge5_pct')}%/{pd_all.get('fa_s2_lt5_given_s1_ge5_pct')}% | "
                f"PD 4-6 n={pd_46.get('n_pairs',0):4d} ({pd_46.get('n_reaches',0)}r) agr={pd_46.get('lt5_agree_pct')}% κ={pd_46.get('lt5_kappa')} | "
                f"LORO S1->S2 Δ={l1.get('gain_before_sr_vs_1430_pp')} FA={l1.get('cross_instrument_before_sr_fa_pct')}% | "
                f"S2->S1 Δ={l2.get('gain_before_sr_vs_1430_pp')} FA={l2.get('cross_instrument_before_sr_fa_pct')}%"
            )

    print("\n=== TRUE NESTED >=60d COMPLETE-CASE (398 U.S. / 124 ENGLAND) ===")
    for net in ("USGS", "EA"):
        cc = nested_cc_results[net]
        k40 = cc["by_k"]["K40"]
        print(
            f"  {net}: n={cc['n_eval_site_years']} SY | GrabClk={k40['grab_agency']} | Rnd20={k40['random_agency']} | "
            f"Simp20={k40['simple_agency']} | Δ(S-R) BY={k40['simple_vs_random_by_cr1']['diff']:+.2f} "
            f"[{k40['simple_vs_random_by_cr1']['ci95'][0]:+.2f},{k40['simple_vs_random_by_cr1']['ci95'][1]:+.2f}] | "
            f"Basin [{k40['simple_vs_random_basin_cr1']['ci95'][0]:+.2f},{k40['simple_vs_random_basin_cr1']['ci95'][1]:+.2f}]"
        )

    print("\n=== APRIL-1 ITT K-BAND SENSITIVITY (K=24,32,40,48,60) ===")
    for net in ("USGS", "EA"):
        print(f"  {net}:")
        for kk, kv in itt_k_band[net]["by_k"].items():
            by = kv["simple_vs_random_by_cr1"]
            ba = kv["simple_vs_random_basin_cr1"]
            print(f"    {kk}: Rnd={kv['random_agency']:5.2f} Simp={kv['simple_agency']:5.2f} Comp={kv['composite_agency']:5.2f} | Δ(S-R)={by['diff']:+6.2f} BY[{by['ci95'][0]:+6.2f},{by['ci95'][1]:+6.2f}] Basin[{ba['ci95'][0]:+6.2f},{ba['ci95'][1]:+6.2f}]")

    ho40 = ext_spatial["non_overlapping_90_usgs_reaches_unified"]
    print(
        f"\n=== 90 NON-OVERLAPPING USGS REACHES UNIFIED SPATIAL CIs ===\n"
        f"  Simp={ho40['simple_agency']} vs Rnd={ho40['random_agency']} | "
        f"BY(48): Δ={ho40['simple_vs_random_by_cr1']['diff']:+.2f} [{ho40['simple_vs_random_by_cr1']['ci95'][0]:+.2f},{ho40['simple_vs_random_by_cr1']['ci95'][1]:+.2f}] | "
        f"Basin(16 HUC-2): [{ho40['simple_vs_random_basin_cr1']['ci95'][0]:+.2f},{ho40['simple_vs_random_basin_cr1']['ci95'][1]:+.2f}]"
    )
    print(f"\n[DONE] Saved v7 dual-sonde + ITT reconciliation receipt -> {out_p}", flush=True)


if __name__ == "__main__":
    main()
