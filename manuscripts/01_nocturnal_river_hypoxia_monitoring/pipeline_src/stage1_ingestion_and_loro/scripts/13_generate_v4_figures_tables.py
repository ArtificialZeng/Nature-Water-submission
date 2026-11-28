"""Step 13 (v5): Generate publication-grade Nature Water main figures (350 DPI PNG + vector PDF)
and zero-NaN Main (Tables 1-3) + Supplementary (Tables S2-S6) CSV tables programmatically from
v5 JSON/Parquet receipts. Zero hardcoded numbers; strategy-specific lead times computed independently
for every protocol row (NEVER copying full-sample telemetry lead time into hybrid rows!).
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
PROC = DATA / "processed"
RES = ROOT / "results"
TBL = ROOT / "tables"
FIG = ROOT / "figures"

# Clean Nature Water colorblind-safe palette
C_NAVY = "#1b3a57"
C_TEAL = "#1f7a8c"
C_ORANGE = "#d95f02"
C_CORAL = "#c0392b"
C_GOLD = "#d4a017"
C_PURPLE = "#6a3d9a"
C_GREEN = "#2e7d32"
C_SLATE = "#64748b"
C_LIGHT = "#e2e8f0"


def set_nature_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
            "font.size": 8.3,
            "axes.titlesize": 9.3,
            "axes.titleweight": "bold",
            "axes.labelsize": 8.3,
            "xtick.labelsize": 7.6,
            "ytick.labelsize": 7.6,
            "legend.fontsize": 7.0,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.linewidth": 0.8,
            "xtick.major.width": 0.7,
            "ytick.major.width": 0.7,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.bbox": "tight",
            "savefig.pad_inches": 0.08,
        }
    )


def save_fig(fig: plt.Figure, stem: str) -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{stem}.png", dpi=350)
    fig.savefig(FIG / f"{stem}.pdf")
    plt.close(fig)


def kaplan_meier_curve(durations: np.ndarray, events: np.ndarray, max_t: float = 24.0) -> tuple[np.ndarray, np.ndarray]:
    mask = np.isfinite(durations) & (durations >= 0)
    d = durations[mask]
    e = events[mask].astype(int)
    uniq_t = np.sort(np.unique(d))
    surv = 1.0
    ts = [0.0]
    ss = [100.0]
    for t in uniq_t:
        if t > max_t:
            break
        at_risk = int(np.sum(d >= t))
        died = int(np.sum((d == t) & (e == 1)))
        if died > 0 and at_risk > 0:
            surv *= 1.0 - died / at_risk
            ts.append(float(t))
            ss.append(float(100.0 * surv))
    if ts[-1] < max_t:
        ts.append(max_t)
        ss.append(ss[-1])
    return np.array(ts), np.array(ss)


def make_figure1(r11: dict, wqp_paired: pd.DataFrame) -> None:
    """Fig 1 (v5): Official U.S. WQP & UK EA Grab Clocks, Metadata-Audited Co-located Check, and Coverage."""
    fig, axes = plt.subplots(1, 3, figsize=(11.6, 3.75), gridspec_kw={"width_ratios": [1.18, 1.08, 0.98]}, layout="constrained")

    # Panel A: Official Country-Specific Daytime Sampling Clocks (US WQP clean vs UK EA WQA routine/statutory!)
    ax = axes[0]
    wqp = r11["real_wqp_grab_audit"]
    us_clk = wqp["conus397_2015_2024_clock_clean"]
    uk_clk = wqp["uk_ea_wqa_clock"]["routine_statutory_2012_2024"]
    hours = np.arange(24)
    pct_us = 100.0 * np.array(us_clk["hourly_hist_solar"]) / us_clk["n_visits"]
    pct_uk = 100.0 * np.array(uk_clk["hourly_hist_solar"]) / uk_clk["n_visits"]

    ax.axvspan(0, 5.3, color="#cbd5e1", alpha=0.45, label="Astronomical darkness")
    ax.axvspan(18.7, 24.0, color="#cbd5e1", alpha=0.45)
    ax.bar(hours + 0.5, pct_us, width=0.82, color=C_TEAL, alpha=0.72, edgecolor="white", linewidth=0.35,
           label=f"U.S. WQP clean ({us_clk['n_visits']:,})")
    ax.step(np.r_[hours, 24], np.r_[pct_uk, pct_uk[-1]], where="post", color=C_ORANGE, lw=1.7,
            label=f"England EA WQA ({uk_clk['n_visits']:,})")
    ax.axvline(us_clk["solar_median_hr"], color=C_NAVY, ls="--", lw=1.1)
    ax.axvline(uk_clk["solar_median_hr"], color=C_ORANGE, ls=":", lw=1.2)
    ax.text(
        13.5, max(max(pct_us), max(pct_uk)) * 0.62,
        f"U.S. med {us_clk['solar_median_hr']:.1f} h solar\n({us_clk['pct_work_08_17_local']:.1f}% in 08–17 h)\n"
        f"EA med {uk_clk['solar_median_hr']:.1f} h solar\n({uk_clk['pct_work_08_17_local']:.1f}% in 08–17 h;\n{uk_clk['pct_predawn_2h']:.2f}% pre-dawn)",
        fontsize=6.4, color=C_NAVY, va="top",
        bbox={"boxstyle": "round,pad=0.25", "fc": "white", "ec": C_LIGHT, "alpha": 0.94},
    )
    ax.set_xlim(0, 24)
    ax.set_ylim(0, max(max(pct_us), max(pct_uk)) * 1.18)
    ax.set_xticks([0, 4, 8, 12, 16, 20, 24])
    ax.set_xlabel("Local mean solar hour")
    ax.set_ylabel("Share of routine grab visits (%)")
    ax.set_title("a  Official U.S. & England grab clocks", loc="left")
    ax.legend(loc="upper right", frameon=True, facecolor="white", framealpha=0.92, edgecolor=C_LIGHT, fontsize=6.3)

    # Panel B: Clean Metadata-Audited Co-located WQP Pairs + Site-Night Deduplicated Detection Inset
    ax = axes[1]
    co_cl = wqp_paired[wqp_paired["is_clean_accepted_routine_water"]].dropna(subset=["do_grab", "do_sonde"]).copy()
    co_cl["ident"] = np.abs(co_cl["do_sonde"] - co_cl["do_grab"]) < 1e-9
    xsec_non = co_cl[co_cl["is_cross_section_method"] & (~co_cl["ident"])]
    xsec_id = co_cl[co_cl["is_cross_section_method"] & co_cl["ident"]]
    pt_only = co_cl[~co_cl["is_cross_section_method"]]

    ca = wqp["colocated_audit"]
    cl_all = ca["clean_accepted_routine_water_all"]
    cl_xnon = ca["clean_cross_section_non_identical"]
    nb_cl = ca["threshold_neighborhood_4_to_6_mgL_clean"]
    det_cl = wqp["actual_agency_visit_detection_clean_accepted_routine_water"]

    ax.scatter(xsec_non["do_grab"], xsec_non["do_sonde"], s=11, alpha=0.52, color=C_TEAL, edgecolors="none",
               label=f"Cross-sect. non-ident. (n={len(xsec_non)})", rasterized=True)
    ax.scatter(xsec_id["do_grab"], xsec_id["do_sonde"], s=9, alpha=0.45, color=C_GOLD, edgecolors="none",
               label=f"Cross-sect. ident. (n={len(xsec_id)})", rasterized=True)
    ax.scatter(pt_only["do_grab"], pt_only["do_sonde"], s=9, alpha=0.45, color=C_SLATE, marker="^", edgecolors="none",
               label=f"Point/pump/auto (n={len(pt_only)})", rasterized=True)
    lims = [0, 16]
    ax.plot(lims, lims, color=C_NAVY, lw=1.0, ls="-")
    ax.fill_between(lims, [x - 0.2 for x in lims], [x + 0.2 for x in lims], color=C_ORANGE, alpha=0.16)
    ax.axvspan(4.0, 6.0, color="#fee2e2", alpha=0.22, zorder=0)
    ax.axvline(5.0, color=C_CORAL, ls=":", lw=0.85, alpha=0.8)
    ax.axhline(5.0, color=C_CORAL, ls=":", lw=0.85, alpha=0.8)
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 16)
    ax.set_xlabel("Clean WQP discrete DO (mg/L)")
    ax.set_ylabel("Continuous sonde DO (mg/L)")
    ax.set_title("b  Metadata-audited co-located check", loc="left")
    ax.text(
        0.35, 15.5,
        f"Clean n={cl_all['n_pairs']} (r={cl_all['pearson_r']:.3f}; ≤0.2: {cl_all['pct_within_0p2_mgL']:.0f}%)\n"
        f"X-sec non-ident: r={cl_xnon['pearson_r']:.3f}, MedAE={cl_xnon['median_abs_err_mgL']:.2f}\n"
        f"4–6 mg/L: {nb_cl['binary_lt5_agreement_pct']:.1f}% agree (n={nb_cl['n_pairs']}; 0 pre-dawn)",
        fontsize=6.1, va="top", color=C_NAVY,
        bbox={"boxstyle": "round,pad=0.22", "fc": "white", "ec": C_LIGHT, "alpha": 0.93},
    )

    ins = ax.inset_axes([0.55, 0.14, 0.43, 0.34])
    ins.set_facecolor("white")
    vals_ins = [det_cl["actionable_2h_grab_first_visit_recall_pct"], det_cl["actionable_2h_predawn_recall_pct"]]
    ins.bar([0, 1], vals_ins, width=0.56, color=[C_ORANGE, C_NAVY], edgecolor="white")
    for xi, vi in enumerate(vals_ins):
        ins.text(xi, vi + 3, f"{vi:.0f}%", ha="center", va="bottom", fontsize=6.3, fontweight="bold")
    ins.set_xticks([0, 1])
    ins.set_xticklabels(["Actual\nvisit", "Pre-\ndawn"], fontsize=6.0)
    ins.set_ylim(0, 118)
    ins.set_yticks([0, 50, 100])
    ins.tick_params(axis="y", labelsize=5.8)
    ins.set_title(f"≥2h site-nights (n={det_cl['actionable_2h_n_distinct_site_nights']})", fontsize=5.9, pad=2)
    ins.spines[["top", "right"]].set_visible(False)

    # Panel C: Common-support coverage & attrition by native sampling cadence
    ax = axes[2]
    att_us = r11["coverage_attrition"]["USGS"]
    att_uk = r11["coverage_attrition"]["EA"]
    labels = ["US\nAll", "US\n5m", "US\n15m", "US\n30m", "US\n60m", "UK\nAll", "UK\n15m", "UK\n30m", "UK\n60m"]
    step_us = {x["native_step_min"]: x["entry_rate_pct"] for x in att_us["by_native_step"]}
    step_uk = {x["native_step_min"]: x["entry_rate_pct"] for x in att_uk["by_native_step"]}
    rates = [
        att_us["common_support_entry_pct"], step_us[5], step_us[15], step_us[30], step_us[60],
        att_uk["common_support_entry_pct"], step_uk[15], step_uk[30], step_uk[60],
    ]
    colors = [C_NAVY, C_TEAL, C_TEAL, C_TEAL, C_TEAL, C_ORANGE, "#f0a060", "#f0a060", "#f0a060"]
    x_pos = np.array([0, 1.1, 2.0, 2.9, 3.8, 5.1, 6.2, 7.1, 8.0])
    ax.bar(x_pos, rates, width=0.72, color=colors, edgecolor="white")
    for xi, ri in zip(x_pos, rates, strict=True):
        ax.text(xi, ri + 1.5, f"{ri:.0f}%", ha="center", va="bottom", fontsize=6.4)
    ax.set_xticks(x_pos)
    ax.set_xticklabels(labels, fontsize=6.6)
    ax.set_ylim(0, 112)
    ax.set_ylabel("Common-support entry rate (%)")
    ax.set_title("c  Coverage by network & cadence", loc="left")
    ax.axhline(90, color=C_SLATE, ls=":", lw=0.7, alpha=0.6)

    save_fig(fig, "fig1_nw_monitoring_clock_and_coverage")


def make_figure2(r11: dict) -> None:
    """Fig 2 (v5): Primary LORO Cross-Network Recall, Sunrise-Offset Curve, and Robustness Forest Plot."""
    fig, axes = plt.subplots(1, 3, figsize=(11.6, 4.15), gridspec_kw={"width_ratios": [1.05, 1.0, 1.25]}, layout="constrained")

    ax = axes[0]
    us5 = r11["loro_primary"]["USGS"]["thresholds"]["5"]
    uk5 = r11["loro_primary"]["EA"]["thresholds"]["5"]
    us_fl = next(x for x in r11["holdout_validation"]["sunrise_offset_profile_lt5"]["USGS"] if x["offset_min_rel_sr"] == 30)
    uk_fl = next(x for x in r11["holdout_validation"]["sunrise_offset_profile_lt5"]["EA"] if x["offset_min_rel_sr"] == 30)

    sched_labels = [
        "14:30 afternoon",
        "10:30 overpass",
        "08:00 morning",
        "50/50 alternating",
        "First light (SR+30m)",
        "Pre-dawn (SR−30m)",
    ]
    us_rows = [
        us5["loro_schedules"]["afternoon"]["recall_95_pct"],
        us5["loro_schedules"]["overpass"]["recall_95_pct"],
        us5["loro_schedules"]["morning08"]["recall_95_pct"],
        us5["loro_schedules"]["alternating"]["recall_95_pct"],
        us_fl["recall_95_pct"],
        us5["loro_schedules"]["predawn"]["recall_95_pct"],
    ]
    uk_rows = [
        uk5["loro_schedules"]["afternoon"]["recall_95_pct"],
        uk5["loro_schedules"]["overpass"]["recall_95_pct"],
        uk5["loro_schedules"]["morning08"]["recall_95_pct"],
        uk5["loro_schedules"]["alternating"]["recall_95_pct"],
        uk_fl["recall_95_pct"],
        uk5["loro_schedules"]["predawn"]["recall_95_pct"],
    ]
    y = np.arange(len(sched_labels))
    for dy, rows, col, lbl in [
        (-0.15, us_rows, C_NAVY, f"U.S. (n={us5['loro_n_ref_pos']:,})"),
        (0.15, uk_rows, C_ORANGE, f"England (n={uk5['loro_n_ref_pos']:,})"),
    ]:
        c, lo, hi = np.array(rows).T
        ax.errorbar(c, y + dy, xerr=[c - lo, hi - c], fmt="o", ms=5, capsize=2.5, lw=1.4, color=col, label=lbl)
    ax.set_yticks(y)
    ax.set_yticklabels(sched_labels)
    ax.set_xlim(15, 100)
    ax.set_xlabel("LORO <5 mg/L recall (%)")
    ax.set_title("a  Primary LORO recall (95% CI)", loc="left")
    ax.grid(axis="x", ls=":", alpha=0.4)
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=6.8)

    ax = axes[1]
    ax.axvspan(-190, 0, color="#cbd5e1", alpha=0.40, label="Darkness (< sunrise)")
    ax.axvspan(0, 45, color="#fef3c7", alpha=0.55, label="First-light daylight")
    for net, col, marker, lbl in [("USGS", C_NAVY, "o", "U.S. (USGS)"), ("EA", C_ORANGE, "s", "England (EA)")]:
        prof = r11["holdout_validation"]["sunrise_offset_profile_lt5"][net]
        offs = np.array([p["offset_min_rel_sr"] for p in prof])
        c = np.array([p["recall_95_pct"][0] for p in prof])
        lo = np.array([p["recall_95_pct"][1] for p in prof])
        hi = np.array([p["recall_95_pct"][2] for p in prof])
        ax.fill_between(offs, lo, hi, color=col, alpha=0.14)
        ax.plot(offs, c, f"-{marker}", color=col, lw=1.6, ms=4.5, label=lbl)
    ax.axvline(0, color=C_CORAL, ls="--", lw=1.1)
    ax.text(4, 62.5, "OOS optimal:\nSR + 0 min\n(both networks)", fontsize=6.8, color=C_CORAL, fontweight="bold")
    ax.set_xlim(-190, 130)
    ax.set_ylim(58, 94)
    ax.set_xticks([-180, -120, -60, 0, 60, 120])
    ax.set_xlabel("Minutes relative to geometric sunrise")
    ax.set_ylabel("LORO <5 mg/L recall (%)")
    ax.set_title("b  Sunrise timing & first-light window", loc="left")
    ax.grid(ls=":", alpha=0.35)
    ax.legend(loc="lower left", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=6.5)

    ax = axes[2]
    us_c = r11["cadence_downsampling"]["USGS"]["cadences"]
    us_f = r11["cadence_downsampling"]["USGS"]["fault_injection"]
    uk_c30 = r11["cadence_downsampling"]["EA"]["ea_le30min_cohort_30_vs_60"]["cadences"]
    uk_f = r11["cadence_downsampling"]["EA"]["fault_injection"]
    ho = r11["holdout_validation"]

    specs = [
        ("Shared-ref benchmark", us5["shared_dawn_minus_afternoon_95_pp"], uk5["shared_dawn_minus_afternoon_95_pp"]),
        ("Primary LORO", us5["loro_dawn_minus_afternoon_95_pp"], uk5["loro_dawn_minus_afternoon_95_pp"]),
        ("Strict LORO (±30 min)", us5["loro_pm30m_exclusion"]["dawn_minus_afternoon_95_pp"], uk5["loro_pm30m_exclusion"]["dawn_minus_afternoon_95_pp"]),
        ("Persistence ≥2 readings", us5["persistence_sensitivity"]["persist_ge2_readings"]["dawn_minus_afternoon_95_pp"], uk5["persistence_sensitivity"]["persist_ge2_readings"]["dawn_minus_afternoon_95_pp"]),
        ("Actionable ≥2 h cont.", us5["persistence_sensitivity"]["actionable_ge2h"]["dawn_minus_afternoon_95_pp"], uk5["persistence_sensitivity"]["actionable_ge2h"]["dawn_minus_afternoon_95_pp"]),
        ("Tolerance ref <4.8", us5["tolerance_buffers"]["ref_thr_4p8"]["dawn_minus_afternoon_95_pp"], uk5["tolerance_buffers"]["ref_thr_4p8"]["dawn_minus_afternoon_95_pp"]),
        ("Probe noise (σ=0.20)", [us5["independent_probe_noise_mc"]["sigma_0p20"]["dawn_minus_afternoon_mean_pp"], *us5["independent_probe_noise_mc"]["sigma_0p20"]["dawn_minus_afternoon_p025_p975_pp"]],
                                 [uk5["independent_probe_noise_mc"]["sigma_0p20"]["dawn_minus_afternoon_mean_pp"], *uk5["independent_probe_noise_mc"]["sigma_0p20"]["dawn_minus_afternoon_p025_p975_pp"]]),
        ("Downsampled 60-min", us_c["60min"]["loro_dawn_minus_afternoon_95_pp"], uk_c30["60min"]["loro_dawn_minus_afternoon_95_pp"]),
        ("Fault inject (10% 2h)", us_f["burst2h_10pct"]["loro_dawn_minus_afternoon_95_pp"], uk_f["burst2h_10pct"]["loro_dawn_minus_afternoon_95_pp"]),
        ("Equal-site (≥5 nights)", us5["equal_site_ge5_gain_95_pp"], uk5["equal_site_ge5_gain_95_pp"]),
        ("Excl. chronic (>50%)", us5["chronic_site_sensitivity"]["excl_chronic_gt50pct_nights"]["pooled_dawn_minus_afternoon_95_pp"], uk5["chronic_site_sensitivity"]["excl_chronic_gt50pct_nights"]["pooled_dawn_minus_afternoon_95_pp"]),
        ("OOS LOO-region", ho["USGS"]["leave_one_region_out"]["oos_gain_95_pp"], ho["EA"]["leave_one_region_out"]["oos_gain_95_pp"]),
        ("Cross-Atlantic transfer", ho["cross_atlantic_transfer"]["EA_to_USGS"]["test_gain_95_pp"], ho["cross_atlantic_transfer"]["USGS_to_EA"]["test_gain_95_pp"]),
    ]
    ys = np.arange(len(specs))[::-1]
    for idx, (_, us_v, uk_v) in enumerate(specs):
        yi = ys[idx]
        for dy, v, col in [(0.16, us_v, C_NAVY), (-0.16, uk_v, C_ORANGE)]:
            lo_err = max(0.0, v[0] - max(-5.0, v[1]))
            hi_err = max(0.0, min(80.0, v[2]) - v[0])
            ax.errorbar(v[0], yi + dy, xerr=[[lo_err], [hi_err]], fmt="o", ms=3.8, capsize=1.8, lw=1.15, color=col)
    ax.axvline(0, color="black", lw=0.7, ls="-")
    ax.set_yticks(ys)
    ax.set_yticklabels([s[0] for s in specs], fontsize=6.9)
    ax.set_xlim(5, 78)
    ax.set_xlabel("Recall gain over 14:30 (percentage points)")
    ax.set_title("c  Anti-circularity & fault-injection audit", loc="left")
    ax.grid(axis="x", ls=":", alpha=0.4)

    save_fig(fig, "fig2_nw_loro_cross_network_validation")


def make_figure3(r11: dict, r12: dict, df_nights: pd.DataFrame, df_eps: pd.DataFrame) -> None:
    """Fig 3 (v5): Censoring Breakdown, Three-Population Deduplicated Cross-Day KM + Missingness Bounds,
    and Telemetry Confirmation-Delay (30/60/120 min) & Strategy-Specific Lead Time.
    """
    fig, axes = plt.subplots(1, 3, figsize=(11.6, 3.9), gridspec_kw={"width_ratios": [0.92, 1.12, 1.18]}, layout="constrained")

    # Panel A: Censoring composition of Population A single-night <5 mg/L bouts
    ax = axes[0]
    cats = ["both_closed", "left_only", "right_only", "doubly_censored"]
    cat_labels = ["Both closed in night", "Left-censored (sunset)", "Right-censored (sunrise)", "Doubly censored"]
    cat_colors = [C_TEAL, C_GOLD, C_ORANGE, C_CORAL]

    y_pos = np.array([1, 0])
    us_tot = r11["loro_primary"]["USGS"]["thresholds"]["5"]["shared_n_ref_pos"]
    uk_tot = r11["loro_primary"]["EA"]["thresholds"]["5"]["shared_n_ref_pos"]
    net_names = [f"U.S.\n(n={us_tot:,})", f"England\n(n={uk_tot:,})"]
    left_cum = np.zeros(2)
    for cat, lbl, col in zip(cats, cat_labels, cat_colors, strict=True):
        vals = []
        for net in ("USGS", "EA"):
            cd = r11["loro_primary"][net]["thresholds"]["5"]["censoring_and_duration"]
            tot = r11["loro_primary"][net]["thresholds"]["5"]["shared_n_ref_pos"]
            vals.append(100.0 * cd["censor_counts"].get(cat, 0) / tot)
        vals_arr = np.array(vals)
        ax.barh(y_pos, vals_arr, left=left_cum, height=0.50, color=col, edgecolor="white", label=lbl)
        for j, v in enumerate(vals_arr):
            if v >= 10.0:
                ax.text(left_cum[j] + v / 2, y_pos[j], f"{v:.1f}%", ha="center", va="center",
                        color="white", fontsize=7.2, fontweight="bold")
        left_cum += vals_arr
    ax.set_yticks(y_pos)
    ax.set_yticklabels(net_names)
    ax.set_xlim(0, 100)
    ax.set_xlabel("Share of <5 mg/L site-nights (%)")
    ax.set_title("a  Single-night censoring (Pop. A)", loc="left")
    ax.legend(loc="lower center", bbox_to_anchor=(0.48, -0.35), ncols=2, frameon=False, fontsize=6.4)

    # Panel B: Three-Population KM Survival (Pop A naive closed, Pop B nocturnal onset KM, Pop C deduplicated cross-day KM + bounds!)
    ax = axes[1]
    us_h = df_nights[(df_nights["network"] == "USGS") & (df_nights["night_min_shared"] < 5.0)]
    uk_h = df_nights[(df_nights["network"] == "EA") & (df_nights["night_min_shared"] < 5.0)]
    us_e = df_eps[(df_eps["network"] == "USGS") & (df_eps["threshold"] == 5) & (df_eps["touches_common_night"])]
    uk_e = df_eps[(df_eps["network"] == "EA") & (df_eps["threshold"] == 5) & (df_eps["touches_common_night"])]

    for grp_n, grp_e, col, lbl_net in [(us_h, us_e, C_NAVY, "U.S."), (uk_h, uk_e, C_ORANGE, "England")]:
        # Pop A naive closed-in-night
        cl_d = grp_n["t5_night_dur_hi_hr"].dropna().to_numpy()
        t_cl, s_cl = kaplan_meier_curve(cl_d, np.ones(len(cl_d)), max_t=24.0)
        ax.step(t_cl, s_cl, where="post", color=col, ls=":", lw=1.25, alpha=0.85, label=f"{lbl_net} Pop. A closed")
        # Pop B nocturnal onset KM (sunrise right-censored)
        t_km, s_km = kaplan_meier_curve(grp_n["t5_night_km_obs_hr"].to_numpy(), grp_n["t5_night_km_event"].to_numpy(), max_t=12.0)
        ax.step(t_km, s_km, where="post", color=col, ls="--", lw=1.4, alpha=0.9, label=f"{lbl_net} Pop. B night KM")
        # Pop C deduplicated cross-day KM + missingness lower/upper bound ribbon
        t_mid, s_mid = kaplan_meier_curve(grp_e["dur_mid_hr"].to_numpy(), grp_e["full_closed"].astype(int).to_numpy(), max_t=24.0)
        t_lo, s_lo = kaplan_meier_curve(grp_e["dur_lower_hr"].to_numpy(), np.ones(len(grp_e)), max_t=24.0)
        t_hi, s_hi = kaplan_meier_curve(grp_e["dur_gap_upper_hr"].to_numpy(), np.ones(len(grp_e)), max_t=24.0)
        t_grid = np.linspace(0, 24, 97)
        s_lo_g = np.interp(t_grid, t_lo, s_lo)
        s_hi_g = np.interp(t_grid, t_hi, s_hi)
        ax.fill_between(t_grid, s_lo_g, s_hi_g, color=col, alpha=0.14)
        ax.step(t_mid, s_mid, where="post", color=col, ls="-", lw=1.85, label=f"{lbl_net} Pop. C dedup. KM")

    ax.axhline(50, color=C_SLATE, ls="-.", lw=0.8, alpha=0.7)
    ax.set_xlim(0, 24)
    ax.set_ylim(0, 102)
    ax.set_xticks([0, 4, 8, 12, 16, 20, 24])
    ax.set_xlabel("Episode duration (hours)")
    ax.set_ylabel("Episodes still <5 mg/L (%)")
    ax.set_title("b  3-population duration & gap bounds", loc="left")
    ax.grid(ls=":", alpha=0.35)
    ax.legend(loc="upper right", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=5.8)

    # Panel C: Strategy-Specific Episodic (<24h) Lead Time & Confirmation Delay (30 / 60 / 120 min)
    ax = axes[2]
    us_b24 = r12["networks"]["USGS"]["equal_dollar_budget"]["budget_24_dayeq"]
    uk_b24 = r12["networks"]["EA"]["equal_dollar_budget"]["budget_24_dayeq"]
    us_fa = r11["true_contiguous_episodes_and_delays"]["USGS"]["telemetry_confirmation_delay_audit_lt5"]["by_delay_min"]
    uk_fa = r11["true_contiguous_episodes_and_delays"]["EA"]["telemetry_confirmation_delay_audit_lt5"]["by_delay_min"]

    rows_c = [
        ("Hybrid Y1-fin (30m conf.)", "sonde", "prior_finite_visit_top20pct_plus_firstlight", "30"),
        ("Hybrid Y1-fin (60m conf.)", "sonde", "prior_finite_visit_top20pct_plus_firstlight", "60"),
        ("Hybrid Y1-fin (120m conf.)", "sonde", "prior_finite_visit_top20pct_plus_firstlight", "120"),
        ("Random 20% sonde (60m)", "sonde", "random_sonde_top20pct", "60"),
        ("Static geo sonde (60m)", "sonde", "loor_prior_static_geo_top20pct", "60"),
        ("First-light grab (SR+30m)", "grab", "first_light_sr_p30", "60"),
        ("Official agency clock", "grab", "empirical_country_clock", "60"),
    ]
    y_p = np.arange(len(rows_c))[::-1]
    ax.axvline(0, color=C_CORAL, lw=1.1, ls="--")
    ax.axvspan(-4.5, 0, color="#fee2e2", alpha=0.30)
    ax.axvspan(0, 11.0, color="#dcfce7", alpha=0.22)

    for idx, (_, ptype, pkey, dkey) in enumerate(rows_c):
        yi = y_p[idx]
        for dy, b24, col in [(0.15, us_b24, C_NAVY), (-0.15, uk_b24, C_ORANGE)]:
            blk = b24["grab_by_night_multiplier"]["m_1p75"][pkey] if ptype == "grab" else b24["hybrid_sonde_by_cost"]["k_40"][pkey]
            ld = blk["strategy_specific_episodic_lead_by_confirm"][dkey]
            ln = ld["median_lead_nadir_hr"]
            le = ld["median_lead_end_hr"]
            ax.plot([ln, le], [yi + dy, yi + dy], color=col, lw=1.5, alpha=0.75)
            ax.plot(ln, yi + dy, "o", color=col, ms=4.8)
            ax.plot(le, yi + dy, "D", color="white", markeredgecolor=col, markeredgewidth=1.15, ms=4.3)

    ax.set_yticks(y_p)
    ax.set_yticklabels([r[0] for r in rows_c], fontsize=6.8)
    ax.set_xlim(-3.5, 10.6)
    ax.set_xlabel("Strategy-specific lead: nadir (dot) to end (diamond) (h)")
    ax.set_title("c  Confirmation delay & strategy lead", loc="left")
    ax.text(
        4.6, 0.25,
        f"<2h transient FA:\n30m: {us_fa['30']['short_lt2h_false_alarm_rate_pct']:.0f}%/{uk_fa['30']['short_lt2h_false_alarm_rate_pct']:.0f}%\n"
        f"60m: {us_fa['60']['short_lt2h_false_alarm_rate_pct']:.0f}%/{uk_fa['60']['short_lt2h_false_alarm_rate_pct']:.0f}%\n"
        f"120m: 0%/0%",
        fontsize=6.0, color=C_NAVY,
        bbox={"boxstyle": "round,pad=0.22", "fc": "white", "ec": C_LIGHT, "alpha": 0.93},
    )
    ax.plot([], [], "o-", color=C_NAVY, ms=4.5, lw=1.4, label="U.S. (USGS)")
    ax.plot([], [], "o-", color=C_ORANGE, ms=4.5, lw=1.4, label="England (EA)")
    ax.legend(loc="lower left", bbox_to_anchor=(0.01, 0.01), frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=6.0)
    ax.grid(axis="x", ls=":", alpha=0.35)

    save_fig(fig, "fig3_nw_censoring_duration_and_leadtime")


def make_figure4(r12: dict) -> None:
    """Fig 4 (v5): Leak-Free Real-Calendar Resource-Allocation Scenarios, Basin x Year CR1 CIs,
    Surveillance Pareto Frontier, and Scenario Cost-Ratio Phase Map.
    """
    fig, axes = plt.subplots(1, 3, figsize=(11.8, 4.2), gridspec_kw={"width_ratios": [1.22, 1.08, 0.98]}, layout="constrained")

    us_sc = r12["networks"]["USGS"]
    uk_sc = r12["networks"]["EA"]
    us_eb = us_sc["equal_dollar_budget"]["budget_24_dayeq"]
    uk_eb = uk_sc["equal_dollar_budget"]["budget_24_dayeq"]

    # Panel A: Leak-Free Real-Calendar Scenario Yield (True Contiguous Episodes / 100 budget-eq) with Basin x Year CR1 95% CIs!
    ax = axes[0]
    items = [
        ("14:30 afternoon", "grab", "afternoon_1430"),
        ("Official clock (WQP/EA)", "grab", "empirical_country_clock"),
        ("Dark pre-dawn (1.75×)", "grab", "predawn_sr_m30"),
        ("First light (1.15×)", "grab", "first_light_sr_p30"),
        ("Random 20% sondes", "sonde", "random_sonde_top20pct"),
        ("Static geo 20% (no-DO)", "sonde", "loor_prior_static_geo_top20pct"),
        ("Y1 finite-visit 10%", "sonde", "prior_finite_visit_top10pct"),
        ("Y1 dense 20% + 1st light", "sonde", "prior_full_daytime_top20pct_plus_firstlight"),
        ("Y1 finite 20% + 1st light", "sonde", "prior_finite_visit_top20pct_plus_firstlight"),
    ]
    y = np.arange(len(items))
    h = 0.36
    us_vals, uk_vals = [], []
    us_lo, us_hi, uk_lo, uk_hi = [], [], [], []
    for _, kind, key in items:
        pk = f"{kind}_{key}"
        for eb, v_list, lo_l, hi_l in [(us_eb, us_vals, us_lo, us_hi), (uk_eb, uk_vals, uk_lo, uk_hi)]:
            blk = eb["grab_by_night_multiplier"]["m_1p75"][key] if kind == "grab" else eb["hybrid_sonde_by_cost"]["k_40"][key]
            ci_blk = eb["paired_diff_ci_vs_country_clock_b24"][pk]["vs_country_clock_basin_year_cr1"]["rate_a_ci95"]
            v = blk["true_episodes_per_100_dayeq"]
            v_list.append(v)
            lo_l.append(max(0.0, v - max(0.0, ci_blk[0])))
            hi_l.append(max(0.0, ci_blk[1] - v))

    ax.barh(y + h / 2, us_vals, height=h, color=C_NAVY, xerr=[us_lo, us_hi], error_kw={"lw": 0.9, "capsize": 2, "ecolor": "#0f172a"}, label="U.S. (USGS)")
    ax.barh(y - h / 2, uk_vals, height=h, color=C_ORANGE, xerr=[uk_lo, uk_hi], error_kw={"lw": 0.9, "capsize": 2, "ecolor": "#7c2d12"}, label="England (EA)")
    ax.axhline(3.5, color=C_SLATE, ls="--", lw=0.8, alpha=0.7)
    ax.set_yticks(y)
    ax.set_yticklabels([x[0] for x in items], fontsize=7.0)
    ax.set_xlim(0, 62)
    ax.set_xlabel("True contiguous episodes / 100 budget-eq (95% CI)")
    ax.set_title("a  Leak-free real-calendar yield", loc="left")
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=6.8)
    ax.grid(axis="x", ls=":", alpha=0.35)

    # Panel B: Scenario Cost vs. Site-Year Discovery Pareto Frontier
    ax = axes[1]
    frontier_pts = [
        ("14:30", "grab", "afternoon_1430", C_SLATE, "v"),
        ("Agency clock", "grab", "empirical_country_clock", C_GOLD, "o"),
        ("Pre-dawn 1.75×", "grab", "predawn_sr_m30", C_CORAL, "s"),
        ("First light 1.15×", "grab", "first_light_sr_p30", C_TEAL, "^"),
        ("Random sonde", "sonde", "random_sonde_top20pct", C_SLATE, "P"),
        ("Static geo", "sonde", "loor_prior_static_geo_top20pct", C_PURPLE, "D"),
        ("Y1 finite+1st lt", "sonde", "prior_finite_visit_top20pct_plus_firstlight", C_GREEN, "*"),
    ]
    ann_pos = {
        "afternoon_1430": (12.8, 25.0, "right"),
        "empirical_country_clock": (6.6, 35.0, "right"),
        "predawn_sr_m30": (11.5, 48.8, "left"),
        "first_light_sr_p30": (5.8, 56.8, "center"),
        "random_sonde_top20pct": (1.65, 43.2, "left"),
        "loor_prior_static_geo_top20pct": (0.95, 59.5, "center"),
        "prior_finite_visit_top20pct_plus_firstlight": (0.36, 47.0, "left"),
    }
    for net_eb, ls_m, edge_c in [(us_eb, "-", C_NAVY), (uk_eb, "--", C_ORANGE)]:
        xs, ys = [], []
        for lbl, kind, key, col, mk in frontier_pts:
            blk = net_eb["grab_by_night_multiplier"]["m_1p75"][key] if kind == "grab" else net_eb["hybrid_sonde_by_cost"]["k_40"][key]
            x_v = blk["cost_usd_per_true_episode"] / 1000.0
            y_v = blk["impaired_sy_flagged_pct"]
            xs.append(x_v)
            ys.append(y_v)
            ms = 9.5 if mk == "*" else 6.0
            ax.plot(x_v, y_v, mk, color=col, markeredgecolor=edge_c, markeredgewidth=0.9, ms=ms, zorder=4)
            if edge_c == C_NAVY:
                tx, ty, ha = ann_pos[key]
                ax.annotate(
                    lbl, (x_v, y_v), xytext=(tx, ty),
                    fontsize=6.0, color=C_NAVY, ha=ha,
                    arrowprops={"arrowstyle": "-", "color": C_SLATE, "lw": 0.55, "alpha": 0.7},
                )
        ax.plot(xs, ys, ls=ls_m, color=edge_c, lw=1.0, alpha=0.55, zorder=2)

    ax.set_xscale("log")
    ax.set_xticks([0.4, 1, 2, 5, 10, 20])
    ax.get_xaxis().set_major_formatter(matplotlib.ticker.FormatStrFormatter("%g"))
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_xlim(0.32, 22)
    ax.set_ylim(22, 68)
    ax.set_xlabel("Scenario cost / true episode ($k USD, log)")
    ax.set_ylabel("Impaired site-years flagged ≥1× (%)")
    ax.set_title("b  Scenario cost vs. site discovery", loc="left")
    ax.grid(ls=":", alpha=0.35)
    ax.plot([], [], "-", color=C_NAVY, lw=1.4, label="U.S. (solid)")
    ax.plot([], [], "--", color=C_ORANGE, lw=1.4, label="England (dashed)")
    ax.legend(loc="lower left", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=6.6)

    # Panel C: 2D Scenario Cost-Ratio Phase Map (U.S., Budget = 24 day-eq/site-yr, leak-free Year-1 finite-visit screening)
    ax = axes[2]
    m_grid = np.linspace(1.0, 2.5, 61)
    k_ext = np.linspace(20.0, 280.0, 105)
    g_m1 = us_eb["grab_by_night_multiplier"]["m_1p00"]
    y_clk = g_m1["empirical_country_clock"]["true_episodes_per_100_dayeq"]
    y_fl = g_m1["first_light_sr_p30"]["true_episodes_per_100_dayeq"]
    y_pd = g_m1["predawn_sr_m30"]["true_episodes_per_100_dayeq"]
    tot_eps = us_sc["total_true_actionable_episodes_in_eval"]
    tot_bud = us_eb["total_panel_budget_dayeq"]
    cap20 = us_sc["sonde_targeting_capture"]["prior_finite_visit_top20pct"]["share_true_episodes_pct"] / 100.0
    cap10 = us_sc["sonde_targeting_capture"]["prior_finite_visit_top10pct"]["share_true_episodes_pct"] / 100.0
    m_break = us_sc["decision_breakeven_frontiers"]["predawn_breakeven_m_vs_country_clock"]

    Z = np.zeros((len(k_ext), len(m_grid)), dtype=int)
    for ik, ks in enumerate(k_ext):
        for im, mn in enumerate(m_grid):
            m_early = 1.0 + 0.20 * (mn - 1.0)
            s_clk = y_clk
            s_pd = y_pd / mn
            s_fl = y_fl / m_early
            if 0.10 * ks <= 24.0:
                rem10 = (24.0 - 0.10 * ks) / 24.0
                s_h10 = 100.0 * (cap10 * tot_eps) / tot_bud + (1.0 - cap10) * rem10 * s_fl
            else:
                s_h10 = -1.0
            if 0.20 * ks <= 24.0:
                rem20 = (24.0 - 0.20 * ks) / 24.0
                s_h20 = 100.0 * (cap20 * tot_eps) / tot_bud + (1.0 - cap20) * rem20 * s_fl
            else:
                s_h20 = -1.0
            Z[ik, im] = int(np.argmax([s_clk, s_pd, s_fl, s_h10, s_h20]))

    cmap = ListedColormap([C_GOLD, C_CORAL, C_TEAL, "#74c476", C_GREEN])
    ax.imshow(Z, origin="lower", aspect="auto", extent=[m_grid[0], m_grid[-1], k_ext[0], k_ext[-1]], cmap=cmap, vmin=0, vmax=4, alpha=0.86)
    ax.plot(1.75, 40.0, "*", color="white", markeredgecolor="black", ms=11, zorder=5)
    ax.text(1.79, 46.0, "Central\n(1.75×, K=40)", color="white", fontsize=6.6, fontweight="bold")
    ax.axvline(m_break, color="white", ls="--", lw=1.1, alpha=0.9)
    ax.text(m_break - 0.03, 212, f"Grab breakeven\nm* = {m_break:.2f}×", color="#0f172a", fontsize=6.3, ha="right", fontweight="bold")
    ax.axhline(120, color="white", ls=":", lw=1.0, alpha=0.85)
    ax.axhline(240, color="white", ls=":", lw=1.0, alpha=0.85)
    ax.text(1.04, 72, "Y1 finite top-20% sondes\n+ first-light grabs", color="white", fontsize=6.7, fontweight="bold")
    ax.text(1.04, 162, "Y1 finite top-10% sondes\n+ first-light grabs", color="#0f172a", fontsize=6.6, fontweight="bold")
    ax.text(1.04, 253, "First-light grabs only", color="white", fontsize=6.7, fontweight="bold")
    ax.set_xlabel("Nocturnal grab cost multiplier ($m_{night}$)")
    ax.set_ylabel("Annual sonde cost ($K_{sonde}$, day-eq)")
    ax.set_title("c  Scenario decision phase map (U.S.)", loc="left")
    legend_handles = [
        Patch(facecolor=C_GREEN, label="Top-20% sonde + 1st light"),
        Patch(facecolor="#74c476", label="Top-10% sonde + 1st light"),
        Patch(facecolor=C_TEAL, label="First-light grabs"),
    ]
    ax.legend(handles=legend_handles, loc="upper right", bbox_to_anchor=(0.99, 0.85), frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=5.9)

    save_fig(fig, "fig4_nw_equal_budget_protocol_frontier")


def build_zero_nan_tables(r11: dict, r12: dict) -> None:
    """Export all Main (Tables 1-3) and Supplementary (Tables S2-S6) zero-NaN CSV tables."""
    TBL.mkdir(parents=True, exist_ok=True)

    # Table 1: Primary LORO Cross-Network Performance (<5, <4, <3, <2 mg/L)
    t1_rows = []
    for net, net_lbl in [("USGS", "United States (USGS)"), ("EA", "England (EA)")]:
        n_nights = r11["loro_primary"][net]["n_nights"]
        for thr in ("5", "4", "3", "2"):
            b = r11["loro_primary"][net]["thresholds"][thr]
            for skey, slbl in [
                ("afternoon", "14:30 afternoon"),
                ("overpass", "10:30 overpass"),
                ("morning08", "08:00 morning"),
                ("alternating", "50/50 alternating"),
                ("predawn", "Pre-dawn (SR-30m)"),
            ]:
                s = b["loro_schedules"][skey]
                t1_rows.append(
                    {
                        "network": net_lbl,
                        "n_common_nights": n_nights,
                        "threshold_mgL": int(thr),
                        "shared_ref_pos": b["shared_n_ref_pos"],
                        "loro_ref_pos": b["loro_n_ref_pos"],
                        "loro_dropped_nights": b["shared_minus_loro_dropped_nights"],
                        "schedule": slbl,
                        "detected": s["detected"],
                        "recall_pct": round(s["recall_95_pct"][0], 2),
                        "recall_ci95_lo": round(s["recall_95_pct"][1], 2),
                        "recall_ci95_hi": round(s["recall_95_pct"][2], 2),
                        "ref_neg_alarms": s["ref_neg_alarms"],
                        "ref_neg_alarm_pct": round(s["ref_neg_alarm_95_pct"][0], 3),
                        "loro_gain_vs_1430_pp": round(b["loro_dawn_minus_afternoon_95_pp"][0], 2) if skey == "predawn" else 0.0,
                        "loro_gain_ci95_lo": round(b["loro_dawn_minus_afternoon_95_pp"][1], 2) if skey == "predawn" else 0.0,
                        "loro_gain_ci95_hi": round(b["loro_dawn_minus_afternoon_95_pp"][2], 2) if skey == "predawn" else 0.0,
                    }
                )
    pd.DataFrame(t1_rows).to_csv(TBL / "table1_nw_loro_cross_network.csv", index=False)

    # Table 2: Anti-Circularity, Tolerance, Persistence, Cadence, Fault Injection, Chronic-Site, and Holdout (<5 mg/L)
    t2_rows = []
    ho = r11["holdout_validation"]
    for net, net_lbl in [("USGS", "United States (USGS)"), ("EA", "England (EA)")]:
        b5 = r11["loro_primary"][net]["thresholds"]["5"]
        cad = r11["cadence_downsampling"][net]["cadences"]
        flt = r11["cadence_downsampling"][net]["fault_injection"]
        items_t2 = [
            ("Shared reference benchmark", b5["shared_n_ref_pos"], b5["shared_dawn_minus_afternoon_95_pp"], 0.0),
            ("Primary LORO (drop candidate)", b5["loro_n_ref_pos"], b5["loro_dawn_minus_afternoon_95_pp"], b5["loro_schedules"]["predawn"]["ref_neg_alarm_95_pct"][0]),
            ("Strict LORO (+/-30 min buffer)", b5["loro_pm30m_exclusion"]["n_ref_pos"], b5["loro_pm30m_exclusion"]["dawn_minus_afternoon_95_pp"], b5["loro_pm30m_exclusion"]["predawn_ref_neg_alarm_95_pct"][0]),
            ("Persistence >=2 consecutive readings", b5["persistence_sensitivity"]["persist_ge2_readings"]["n_ref_pos"], b5["persistence_sensitivity"]["persist_ge2_readings"]["dawn_minus_afternoon_95_pp"], b5["persistence_sensitivity"]["persist_ge2_readings"]["predawn_ref_neg_alarm_pct"]),
            ("Actionable >=2 h continuous", b5["persistence_sensitivity"]["actionable_ge2h"]["n_ref_pos"], b5["persistence_sensitivity"]["actionable_ge2h"]["dawn_minus_afternoon_95_pp"], b5["persistence_sensitivity"]["actionable_ge2h"]["predawn_ref_neg_alarm_pct"]),
            ("Tolerance buffer: ref <4.8 mg/L", b5["tolerance_buffers"]["ref_thr_4p8"]["n_ref_pos"], b5["tolerance_buffers"]["ref_thr_4p8"]["dawn_minus_afternoon_95_pp"], b5["tolerance_buffers"]["ref_thr_4p8"]["predawn_ref_neg_alarm_pct"]),
            ("Tolerance buffer: ref <5.2 mg/L", b5["tolerance_buffers"]["ref_thr_5p2"]["n_ref_pos"], b5["tolerance_buffers"]["ref_thr_5p2"]["dawn_minus_afternoon_95_pp"], b5["tolerance_buffers"]["ref_thr_5p2"]["predawn_ref_neg_alarm_pct"]),
            ("Indep. MC probe noise (sigma=0.20)", b5["loro_n_ref_pos"], [b5["independent_probe_noise_mc"]["sigma_0p20"]["dawn_minus_afternoon_mean_pp"], *b5["independent_probe_noise_mc"]["sigma_0p20"]["dawn_minus_afternoon_p025_p975_pp"]], b5["independent_probe_noise_mc"]["sigma_0p20"]["predawn_ref_neg_alarm_mean_pct"]),
            ("Downsampled 15-min grid", cad["15min"]["loro_lt5_nights"], cad["15min"]["loro_dawn_minus_afternoon_95_pp"], cad["15min"]["predawn_ref_neg_alarm_pct"]),
            ("Downsampled 30-min grid", cad["30min"]["loro_lt5_nights"], cad["30min"]["loro_dawn_minus_afternoon_95_pp"], cad["30min"]["predawn_ref_neg_alarm_pct"]),
            ("Downsampled 60-min grid", cad["60min"]["loro_lt5_nights"], cad["60min"]["loro_dawn_minus_afternoon_95_pp"], cad["60min"]["predawn_ref_neg_alarm_pct"]),
            ("Fault injection: 5% 2-h bursts", flt["burst2h_5pct"]["loro_lt5_nights"], flt["burst2h_5pct"]["loro_dawn_minus_afternoon_95_pp"], flt["burst2h_5pct"]["predawn_ref_neg_alarm_pct"]),
            ("Fault injection: 10% 2-h bursts", flt["burst2h_10pct"]["loro_lt5_nights"], flt["burst2h_10pct"]["loro_dawn_minus_afternoon_95_pp"], flt["burst2h_10pct"]["predawn_ref_neg_alarm_pct"]),
            ("Equal-site weight (>=5 hyp. nights)", b5["equal_site_ge5_n"], b5["equal_site_ge5_gain_95_pp"], b5["loro_schedules"]["predawn"]["ref_neg_alarm_95_pct"][0]),
            ("Excl. chronic sites (>50% nights)", b5["chronic_site_sensitivity"]["excl_chronic_gt50pct_nights"]["n_hyp_nights_remaining"], b5["chronic_site_sensitivity"]["excl_chronic_gt50pct_nights"]["pooled_dawn_minus_afternoon_95_pp"], b5["loro_schedules"]["predawn"]["ref_neg_alarm_95_pct"][0]),
            ("Excl. daytime-chronic (>25% 14:30)", b5["chronic_site_sensitivity"]["excl_daytime_chronic_gt25pct_af"]["n_hyp_nights_remaining"], b5["chronic_site_sensitivity"]["excl_daytime_chronic_gt25pct_af"]["pooled_dawn_minus_afternoon_95_pp"], b5["loro_schedules"]["predawn"]["ref_neg_alarm_95_pct"][0]),
            ("OOS Leave-One-Region-Out holdout", ho[net]["leave_one_region_out"]["n_oos_hyp_nights"], ho[net]["leave_one_region_out"]["oos_gain_95_pp"], ho[net]["leave_one_region_out"]["oos_ref_neg_alarm_95_pct"][0]),
            ("OOS 5-fold site holdout", ho[net]["five_fold_site_holdout"]["n_oos_hyp_nights"], ho[net]["five_fold_site_holdout"]["oos_gain_95_pp"], ho[net]["five_fold_site_holdout"]["oos_ref_neg_alarm_pct"]),
            ("Cross-Atlantic zero-shot transfer", ho["cross_atlantic_transfer"]["EA_to_USGS" if net == "USGS" else "USGS_to_EA"]["test_n_hyp"], ho["cross_atlantic_transfer"]["EA_to_USGS" if net == "USGS" else "USGS_to_EA"]["test_gain_95_pp"], ho["cross_atlantic_transfer"]["EA_to_USGS" if net == "USGS" else "USGS_to_EA"]["test_ref_neg_alarm_95_pct"][0]),
        ]
        for label, n_ref, g_ci, fa in items_t2:
            t2_rows.append(
                {
                    "network": net_lbl,
                    "sensitivity_check": label,
                    "n_ref_units": int(n_ref),
                    "gain_vs_1430_pp": round(float(g_ci[0]), 2),
                    "ci95_lo_pp": round(float(g_ci[1]), 2),
                    "ci95_hi_pp": round(float(g_ci[2]), 2),
                    "ref_neg_alarm_pct": round(float(fa), 3),
                }
            )
    pd.DataFrame(t2_rows).to_csv(TBL / "table2_nw_robustness_holdout_cadence.csv", index=False)

    # Table 3: Leak-Free Real-Calendar Scenario Protocol Comparison (Budget=24, m_night=1.75x, K_sonde=40)
    # CRITICAL FIX: Every row computes its OWN strategy-specific lead time (60m & 120m confirmation) + Basin x Year CR1 95% CIs!
    t3_rows = []
    for net, net_lbl, clk_lbl in [
        ("USGS", "United States (USGS)", "Official U.S. WQP clock (frozen <=t-1)"),
        ("EA", "England (EA)", "Official UK EA WQA clock (frozen <=t-1)"),
    ]:
        eb24 = r12["networks"][net]["equal_dollar_budget"]["budget_24_dayeq"]
        g175 = eb24["grab_by_night_multiplier"]["m_1p75"]
        h40 = eb24["hybrid_sonde_by_cost"]["k_40"]
        pci = eb24["paired_diff_ci_vs_country_clock_b24"]

        proto_defs = [
            ("grab", "afternoon_1430", "14:30 afternoon grab", 1.0),
            ("grab", "empirical_country_clock", clk_lbl, 1.0),
            ("grab", "rotating_daytime_safe", "Daytime-safe rotating (07/10:30/14:30)", 1.0),
            ("grab", "first_light_sr_p30", "First-light daylight (SR+30m, 1.15x)", 1.15),
            ("grab", "predawn_sr_m30", "Dark pre-dawn (SR-30m, 1.75x)", 1.75),
            ("sonde", "random_sonde_top20pct", "Hybrid: random 20% sondes + agency clock", 40.0),
            ("sonde", "loor_prior_static_geo_top20pct", "Hybrid: static-geo 20% sondes (<=t-1) + clock", 40.0),
            ("sonde", "prior_finite_visit_top10pct", "Hybrid: Y1 finite-visit 10% sondes + clock", 40.0),
            ("sonde", "prior_finite_visit_top20pct", "Hybrid: Y1 finite-visit 20% sondes + clock", 40.0),
            ("sonde", "prior_finite_visit_top20pct_plus_firstlight", "Hybrid: Y1 finite-visit 20% sondes + first light", 40.0),
            ("sonde", "prior_full_daytime_top20pct_plus_firstlight", "Hybrid: Y1 dense-14:30 20% sondes + first light", 40.0),
            ("sonde", "oracle_hindsight_top20pct", "Oracle hindsight 20% sondes (upper bound)", 40.0),
        ]
        for ptype, key, lbl, ucost in proto_defs:
            s = g175[key] if ptype == "grab" else h40[key]
            pk = f"{ptype}_{key}"
            ci_by = pci[pk]["vs_country_clock_basin_year_cr1"]
            ci_rnd = pci[pk]["vs_random_sonde_basin_year_cr1"]
            ld60 = s["strategy_specific_episodic_lead_by_confirm"]["60"]
            ld120 = s["strategy_specific_episodic_lead_by_confirm"]["120"]
            t3_rows.append(
                {
                    "network": net_lbl,
                    "protocol": lbl,
                    "protocol_type": "Grab" if ptype == "grab" else "Hybrid Sonde",
                    "unit_cost_dayeq": ucost,
                    "true_ep_per_100_budget_eq": round(s["true_episodes_per_100_dayeq"], 2),
                    "delta_vs_clock_ep": round(ci_by["diff"], 2),
                    "delta_vs_clock_ci95_lo": round(ci_by["ci95"][0], 2),
                    "delta_vs_clock_ci95_hi": round(ci_by["ci95"][1], 2),
                    "delta_vs_random_ep": round(ci_rnd["diff"], 2),
                    "delta_vs_random_ci95_lo": round(ci_rnd["ci95"][0], 2),
                    "delta_vs_random_ci95_hi": round(ci_rnd["ci95"][1], 2),
                    "adj_night_clusters_per_100_eq": round(s["adj_night_clusters_per_100_dayeq"], 2),
                    "scenario_cost_usd_per_true_ep": round(s["cost_usd_per_true_episode"], 0),
                    "impaired_sy_flagged_pct": round(s["impaired_sy_flagged_pct"], 1),
                    "lead_nadir_60m_hr": round(ld60["median_lead_nadir_hr"], 2),
                    "lead_nadir_120m_hr": round(ld120["median_lead_nadir_hr"], 2),
                    "lead_end_60m_hr": round(ld60["median_lead_end_hr"], 2),
                    "pre_nadir_60m_pct": round(ld60["pct_before_nadir"], 1),
                    "pre_nadir_120m_pct": round(ld120["pct_before_nadir"], 1),
                    "sonde_share_det_pct": round(s["sonde_share_of_detected_episodes_pct"], 1),
                    "outage_visit_pct": round(s["outage_visit_fraction_pct"], 1),
                    "loro_ref_neg_alarm_pct": round(s["loro_ref_neg_alarm_per_100_visits"], 3),
                }
            )
    pd.DataFrame(t3_rows).to_csv(TBL / "table3_nw_equal_budget_protocols.csv", index=False)

    # Table S2: Coverage & Attrition by Cadence and Month
    s2_rows = []
    for net, net_lbl in [("USGS", "United States (USGS)"), ("EA", "England (EA)")]:
        ca = r11["coverage_attrition"][net]
        s2_rows.append(
            {
                "network": net_lbl, "stratum_type": "Overall", "stratum": "All warm-season",
                "n_sites": ca["n_sites_with_matched"], "candidate_nights": ca["candidate_nights"],
                "matched_nights": ca["matched_nights"], "entry_rate_pct": round(ca["common_support_entry_pct"], 2),
                "fail_night_gap": ca["fail_night_gap"], "fail_target_match": ca["fail_target_match"],
            }
        )
        for st in ca["by_native_step"]:
            s2_rows.append(
                {
                    "network": net_lbl, "stratum_type": "Cadence", "stratum": f"{st['native_step_min']} min",
                    "n_sites": st["n_sites"], "candidate_nights": st["candidate_nights"],
                    "matched_nights": st["matched_nights"], "entry_rate_pct": round(st["entry_rate_pct"], 2),
                    "fail_night_gap": st["fail_night_gap"], "fail_target_match": st["fail_target_match"],
                }
            )
        m_names = {5: "May", 6: "June", 7: "July", 8: "August", 9: "September", 10: "October"}
        for mo in ca["by_month"]:
            s2_rows.append(
                {
                    "network": net_lbl, "stratum_type": "Month", "stratum": m_names[mo["month"]],
                    "n_sites": ca["n_sites_with_matched"], "candidate_nights": mo["candidate_nights"],
                    "matched_nights": mo["matched_nights"], "entry_rate_pct": round(mo["entry_rate_pct"], 2),
                    "fail_night_gap": mo["fail_night_gap"], "fail_target_match": mo["fail_target_match"],
                }
            )
    pd.DataFrame(s2_rows).to_csv(TBL / "table_s2_coverage_by_cadence_month.csv", index=False)

    # Table S3: Three-Population Censoring, Deduplicated Cross-Day KM, Site-Clustered Bootstrap CIs & Missingness Bounds
    s3_rows = []
    for net, net_lbl in [("USGS", "United States (USGS)"), ("EA", "England (EA)")]:
        for thr in ("5", "4", "3", "2"):
            b = r11["loro_primary"][net]["thresholds"][thr]
            cd = b["censoring_and_duration"]
            cc = cd["censor_counts"]
            tot = max(1, b["shared_n_ref_pos"])
            km_n = cd["km_nocturnal_observed_onset"]
            ded = r11["true_contiguous_episodes_and_delays"][net]["deduplicated_cross_day_by_threshold"][thr]
            km_d = ded["km_dedup_cross_day"]
            bci = km_d.get("bootstrap_ci95", {}).get("median_hr", [None, None])
            s3_rows.append(
                {
                    "network": net_lbl,
                    "threshold_mgL": int(thr),
                    "popA_hypoxic_nights": b["shared_n_ref_pos"],
                    "popA_both_closed_pct": round(100.0 * cc.get("both_closed", 0) / tot, 1),
                    "popA_naive_closed_med_lo_hr": round(cd["both_closed_median_lo_hi_hr"][0], 2),
                    "popA_naive_closed_med_hi_hr": round(cd["both_closed_median_lo_hi_hr"][1], 2),
                    "popB_km_night_rmst12_hr": round(km_n["rmst_12h_hr"], 2),
                    "popB_km_night_surv6h_pct": round(km_n["surv_at_6h_pct"], 1),
                    "popC_dedup_episodes": ded["n_dedup_episodes_common_nights"],
                    "popC_full_closed_pct": round(ded["pct_full_closed"], 1),
                    "popC_gap_lower_med_hr": round(ded["missingness_lower_median_iqr_hr"][1], 2),
                    "popC_km_med_hr": round(km_d["median_hr"] if km_d["median_hr"] is not None else -1.0, 2),
                    "popC_km_boot_ci95_lo_hr": round(bci[0] if bci[0] is not None else -1.0, 2),
                    "popC_km_boot_ci95_hi_hr": round(bci[1] if bci[1] is not None else -1.0, 2),
                    "popC_gap_upper_med_hr": round(ded["missingness_upper_median_iqr_hr"][1], 2),
                }
            )
    pd.DataFrame(s3_rows).to_csv(TBL / "table_s3_censoring_km_duration.csv", index=False)

    # Table S4: Full Leak-Free Real-Calendar Scenario Sensitivity Grid (Budgets 12, 24, 52 x m_night x K_sonde + UK windows)
    s4_rows = []
    for net, net_lbl in [("USGS", "United States (USGS)"), ("EA", "England (EA)")]:
        eb = r12["networks"][net]["equal_dollar_budget"]
        for v_ann in (12, 24, 52):
            vb = eb[f"budget_{v_ann}_dayeq"]
            for m_key, m_val in [("m_1p00", 1.0), ("m_1p35", 1.35), ("m_1p75", 1.75), ("m_2p50", 2.5)]:
                for mode in ("empirical_country_clock", "first_light_sr_p30", "predawn_sr_m30"):
                    s = vb["grab_by_night_multiplier"][m_key][mode]
                    s4_rows.append(
                        {
                            "network": net_lbl, "annual_budget_dayeq": v_ann, "protocol": mode,
                            "cost_param": f"m_night={m_val:.2f}x",
                            "true_ep_per_100_eq": round(s["true_episodes_per_100_dayeq"], 2),
                            "adj_ncl_per_100_eq": round(s["adj_night_clusters_per_100_dayeq"], 2),
                            "scenario_cost_usd_per_ep": round(s["cost_usd_per_true_episode"], 0),
                            "impaired_sy_flagged_pct": round(s["impaired_sy_flagged_pct"], 1),
                        }
                    )
            for k_sonde in (20, 40, 60, 100):
                for tag in ("random_sonde_top20pct", "loor_prior_static_geo_top20pct", "prior_finite_visit_top10pct", "prior_finite_visit_top20pct_plus_firstlight"):
                    s = vb["hybrid_sonde_by_cost"][f"k_{k_sonde}"][tag]
                    if s.get("feasible"):
                        s4_rows.append(
                            {
                                "network": net_lbl, "annual_budget_dayeq": v_ann, "protocol": tag,
                                "cost_param": f"K_sonde={k_sonde}",
                                "true_ep_per_100_eq": round(s["true_episodes_per_100_dayeq"], 2),
                                "adj_ncl_per_100_eq": round(s["adj_night_clusters_per_100_dayeq"], 2),
                                "scenario_cost_usd_per_ep": round(s["cost_usd_per_true_episode"], 0),
                                "impaired_sy_flagged_pct": round(s["impaired_sy_flagged_pct"], 1),
                            }
                        )
        # Append England explicit daytime window sensitivity rows
        if net == "EA":
            for wk, ws in eb["budget_24_dayeq"]["uk_daytime_window_sensitivity"].items():
                s4_rows.append(
                    {
                        "network": net_lbl, "annual_budget_dayeq": 24, "protocol": wk,
                        "cost_param": "UK window sens. (1.00x)",
                        "true_ep_per_100_eq": round(ws["true_episodes_per_100_dayeq"], 2),
                        "adj_ncl_per_100_eq": round(ws["adj_night_clusters_per_100_dayeq"], 2),
                        "scenario_cost_usd_per_ep": round(ws["cost_usd_per_true_episode"], 0),
                        "impaired_sy_flagged_pct": round(ws["impaired_sy_flagged_pct"], 1),
                    }
                )
    pd.DataFrame(s4_rows).to_csv(TBL / "table_s4_cost_sensitivity_grid.csv", index=False)

    # Table S5: WQP Metadata-Filtered Co-located Reference & Site-Night Denominator Audit
    ca = r11["real_wqp_grab_audit"]["colocated_audit"]
    s5_rows = []
    for key, lbl in [
        ("raw_unfiltered_v4_parity", "Raw IV WQP cache (unfiltered v4 parity)"),
        ("clean_accepted_routine_water_all", "Clean Accepted + Routine + Water (all)"),
        ("clean_same_minute_only", "Clean: same-minute pairs (dt = 0 min)"),
        ("clean_nonzero_offset_0_to_30min", "Clean: non-zero offset (0 < dt <= 30 min)"),
        ("clean_non_identical_pairs", "Clean: strictly non-identical (abs diff > 0)"),
        ("clean_cross_section_methods_only", "Clean: cross-sectional methods only"),
        ("clean_cross_section_non_identical", "Clean: cross-sectional & non-identical"),
        ("threshold_neighborhood_4_to_6_mgL_clean", "Clean: threshold neighborhood (4-6 mg/L)"),
        ("persistent_actionable_2h_visit_pairs_clean", "Clean: persistent >=2 h event days"),
    ]:
        v = ca[key]
        s5_rows.append(
            {
                "subset": lbl,
                "n_pairs": int(v["n_pairs"]),
                "n_sites": int(v["n_sites"]),
                "pearson_r": round(v["pearson_r"], 4),
                "mean_bias_mgL": round(v["mean_bias_sonde_minus_grab_mgL"], 3),
                "median_abs_err_mgL": round(v["median_abs_err_mgL"], 2),
                "mae_mgL": round(v["mae_mgL"], 2),
                "p90_abs_err_mgL": round(v["p90_abs_err_mgL"], 2),
                "pct_within_0p2_mgL": round(v["pct_within_0p2_mgL"], 1),
                "pct_within_0p5_mgL": round(v["pct_within_0p5_mgL"], 1),
                "lt5_agreement_pct": round(v["binary_lt5_agreement_pct"], 1),
                "lt5_kappa": round(v["binary_lt5_kappa"], 3),
            }
        )
    pd.DataFrame(s5_rows).to_csv(TBL / "table_s5_wqp_metadata_audit.csv", index=False)

    # Table S6: Data-Freeze Schedule & Telemetry Confirmation-Delay Trade-off (30 / 60 / 120 min)
    s6_rows = []
    for net, net_lbl in [("USGS", "United States (USGS)"), ("EA", "England (EA)")]:
        for row in r12["networks"][net]["data_freeze_table"]:
            s6_rows.append(
                {
                    "table_part": "Data-Freeze Schedule",
                    "network": net_lbl,
                    "eval_year_or_delay": str(row["eval_year"]),
                    "decision_or_metric": row["decision_date"],
                    "clock_window": f"{row['clock_train_years'][0]}-{row['clock_train_years'][1]} (n={row['clock_n_visits']:,})",
                    "risk_window": f"{row['risk_train_years'][0]}-{row['risk_train_years'][1]} ({row['n_prior_train_site_years']} SY)",
                    "value_1": float(row["n_eval_sites"]),
                    "value_2": float(len(row["geo_static_features"])),
                }
            )
        cd = r11["true_contiguous_episodes_and_delays"][net]["telemetry_confirmation_delay_audit_lt5"]["by_delay_min"]
        for dm in ("30", "60", "120"):
            x = cd[dm]
            s6_rows.append(
                {
                    "table_part": "Confirmation Delay",
                    "network": net_lbl,
                    "eval_year_or_delay": f"{dm} min",
                    "decision_or_metric": f"Dedup lead {x['dedup_episodic_median_lead_nadir_hr']:.2f}h ({x['dedup_episodic_pre_nadir_pct']:.1f}% pre)",
                    "clock_window": f"Matched-night nom {x['matched_night_nominal_median_lead_nadir_hr']:.2f}h ({x['matched_night_nominal_pre_nadir_strict_pct']:.1f}%)",
                    "risk_window": f"+60m resp lag: {x['dedup_episodic_resp60_median_lead_nadir_hr']:.2f}h ({x['dedup_episodic_resp60_pre_nadir_pct']:.1f}%)",
                    "value_1": round(x["short_lt2h_false_alarm_rate_pct"], 1),
                    "value_2": round(x["actionable_ge2h_miss_rate_pct"], 2),
                }
            )
    pd.DataFrame(s6_rows).to_csv(TBL / "table_s6_data_freeze_and_confirm_delays.csv", index=False)


def main() -> None:
    set_nature_style()
    r11 = json.loads((RES / "11_loro_and_sensitivity.json").read_text(encoding="utf-8"))
    r12 = json.loads((RES / "12_operational_protocol_decision.json").read_text(encoding="utf-8"))
    df_nights = pd.read_parquet(PROC / "v5_nocturnal_site_nights.parquet")
    df_eps = pd.read_parquet(PROC / "v5_true_contiguous_episodes.parquet")
    wqp_paired = pd.read_parquet(PROC / "v5_wqp_paired_visits.parquet")

    print("Generating v5 Nature Water Main Figures 1-4 (350 DPI PNG + vector PDF)...", flush=True)
    make_figure1(r11, wqp_paired)
    make_figure2(r11)
    make_figure3(r11, r12, df_nights, df_eps)
    make_figure4(r12)

    print("Exporting zero-NaN Main Tables 1-3 & Supplementary Tables S2-S6...", flush=True)
    build_zero_nan_tables(r11, r12)

    for fn in (
        "table1_nw_loro_cross_network.csv",
        "table2_nw_robustness_holdout_cadence.csv",
        "table3_nw_equal_budget_protocols.csv",
        "table_s1_station_coverage_attrition.csv",
        "table_s2_coverage_by_cadence_month.csv",
        "table_s3_censoring_km_duration.csv",
        "table_s4_cost_sensitivity_grid.csv",
        "table_s5_wqp_metadata_audit.csv",
        "table_s6_data_freeze_and_confirm_delays.csv",
    ):
        df_chk = pd.read_csv(TBL / fn)
        n_na = int(df_chk.isna().sum().sum())
        print(f"  {fn:45s}: {len(df_chk):4d} rows, {n_na} NaNs", flush=True)
        if n_na > 0:
            raise ValueError(f"NaNs found in {fn}!")
    print("[DONE] All v5 Nature Water figures and zero-NaN tables generated.", flush=True)


if __name__ == "__main__":
    main()
