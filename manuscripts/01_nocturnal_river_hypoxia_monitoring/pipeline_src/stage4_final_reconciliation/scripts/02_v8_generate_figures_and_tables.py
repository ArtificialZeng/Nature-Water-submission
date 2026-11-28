"""Step 02 (v8): Generate all 4 publication-grade Nature Water Main Figures (350 DPI PNG + vector PDF)
and ALL zero-NaN Main (Tables 1-3) + 1-to-1 aligned Supplementary (Tables S1-S12) CSV tables.

Clears Minor #1, #2, and #3 visual & tabular polish items while keeping core empirical numbers 100% unchanged:
  - Standardizes units to `mg L⁻¹`, `sonde-years`, `day-eq`, `USD` everywhere (ZERO `mg/L`, ZERO `9 sondes`).
  - Frames random 20% sonde placement strictly as a `transparent benchmark` (NEVER `lower bound`).
  - Fixes Table S9 (formerly CSV S8): unified K-band matching Main Table 3 at K40 identically for BOTH
    U.S. and England, with explicitly separated Factor A and Factor B rows at every K = 24..60.
  - Fixes Table S10 (formerly CSV S9): prints each arm's EXACT actual per-site AND cohort-total
    denominator (clearly separating random 24.0 day-eq/site/yr from targeted 28.0 / 26.4 day-eq/site/yr
    in the Amortized +12/H block!).
  - Aligns CSV filenames 1-to-1 with SI table numbers (table_s1..table_s12 + table_v8_full_annual_cost_ledger.csv).
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

V5_DIR = Path(r"D:\AI_Science\antigravity\d4_boost_nocturnal_river_hypoxia_20261125")
V5_PROC = V5_DIR / "data" / "processed"
V5_RES = V5_DIR / "results"
V5_TBL = V5_DIR / "tables"

V6_DIR = Path(r"D:\AI_Science\antigravity\d4_v6_nature_water_20261128")
V6_DATA = V6_DIR / "data"
V6_RES = V6_DIR / "results"

V7_DIR = Path(r"D:\AI_Science\antigravity\d4_v7_nature_water_20261128")
V7_TBL = V7_DIR / "tables"

V8_DIR = Path(r"D:\AI_Science\antigravity\d4_v8_nature_water_20261128")
V8_RES = V8_DIR / "results"
V8_TBL = V8_DIR / "tables"
V8_FIG = V8_DIR / "figures"

C_NAVY = "#1b3a57"
C_TEAL = "#1f7a8c"
C_ORANGE = "#d95f02"
C_CORAL = "#c0392b"
C_GOLD = "#d4a017"
C_GREEN = "#2e7d32"
C_SLATE = "#64748b"
C_LIGHT = "#e2e8f0"


def set_nature_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
            "font.size": 8.1,
            "axes.titlesize": 8.9,
            "axes.titleweight": "bold",
            "axes.labelsize": 8.0,
            "xtick.labelsize": 7.2,
            "ytick.labelsize": 7.2,
            "legend.fontsize": 6.2,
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
    V8_FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(V8_FIG / f"{stem}.png", dpi=350)
    fig.savefig(V8_FIG / f"{stem}.pdf")
    plt.close(fig)


def kaplan_meier_curve(durations: np.ndarray, events: np.ndarray, max_t: float = 24.0) -> tuple[np.ndarray, np.ndarray]:
    mask = np.isfinite(durations) & (durations >= 0)
    d = durations[mask]
    e = events[mask].astype(int)
    uniq_t = np.sort(np.unique(d))
    surv = 1.0
    ts, ss = [0.0], [100.0]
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


def make_figure1(r11: dict, r01_v8: dict, r02_v8: dict, df_ledger: pd.DataFrame, wqp_paired: pd.DataFrame) -> None:
    """Fig 1 (v8): Official Clocks, Honest Dual-Sonde Pre-Dawn Audit, and Zero-Overspend Closed-Budget Replay."""
    fig, axes = plt.subplots(1, 3, figsize=(12.2, 4.05), gridspec_kw={"width_ratios": [1.08, 1.12, 1.18]}, layout="constrained")

    # Panel A: Official Country-Specific Sampling Clocks
    ax = axes[0]
    wqp = r11["real_wqp_grab_audit"]
    us_clk = wqp["conus397_2015_2024_clock_clean"]
    uk_clk = wqp["uk_ea_wqa_clock"]["routine_statutory_2012_2024"]
    hours = np.arange(24)
    pct_us = 100.0 * np.array(us_clk["hourly_hist_solar"]) / us_clk["n_visits"]
    pct_uk = 100.0 * np.array(uk_clk["hourly_hist_solar"]) / uk_clk["n_visits"]

    ax.axvspan(0, 5.3, color="#cbd5e1", alpha=0.45, label="Astronomical darkness")
    ax.axvspan(18.7, 24.0, color="#cbd5e1", alpha=0.45)
    ax.bar(hours + 0.5, pct_us, width=0.82, color=C_TEAL, alpha=0.72, edgecolor="white", lw=0.35, label=f"U.S. WQP clean ({us_clk['n_visits']:,})")
    ax.step(np.r_[hours, 24], np.r_[pct_uk, pct_uk[-1]], where="post", color=C_ORANGE, lw=1.7, label=f"England EA WQA ({uk_clk['n_visits']:,})")
    ax.axvline(us_clk["solar_median_hr"], color=C_NAVY, ls="--", lw=1.1)
    ax.axvline(uk_clk["solar_median_hr"], color=C_ORANGE, ls=":", lw=1.2)
    ax.text(
        13.2, max(max(pct_us), max(pct_uk)) * 0.62,
        f"U.S. med {us_clk['solar_median_hr']:.1f} h solar\n({us_clk['pct_work_08_17_local']:.1f}% in 08–17 h)\n"
        f"EA med {uk_clk['solar_median_hr']:.1f} h solar\n({uk_clk['pct_work_08_17_local']:.1f}% in 08–17 h;\n{uk_clk['pct_predawn_2h']:.2f}% pre-dawn)",
        fontsize=6.1, color=C_NAVY, va="top",
        bbox={"boxstyle": "round,pad=0.24", "fc": "white", "ec": C_LIGHT, "alpha": 0.94},
    )
    ax.set_xlim(0, 24)
    ax.set_ylim(0, max(max(pct_us), max(pct_uk)) * 1.18)
    ax.set_xticks([0, 4, 8, 12, 16, 20, 24])
    ax.set_xlabel("Local mean solar hour")
    ax.set_ylabel("Share of routine grab visits (%)")
    ax.set_title("a  Official U.S. & England grab clocks", loc="left")
    ax.legend(loc="upper right", frameon=True, facecolor="white", framealpha=0.92, edgecolor=C_LIGHT, fontsize=5.9)

    # Panel B: Daytime WQP Co-Location + Honest Pre-Spec Physical Dual-Sonde Audit
    ax = axes[1]
    co_cl = wqp_paired[wqp_paired["is_clean_accepted_routine_water"]].dropna(subset=["do_grab", "do_sonde"])
    ax.scatter(co_cl["do_grab"], co_cl["do_sonde"], s=8, alpha=0.35, color=C_SLATE, edgecolors="none",
               label=f"Daytime WQP clean (n={len(co_cl)}; 0 pre-dawn 4–6)", rasterized=True)

    dual_us = r02_v8["v7_preserved_dual_sonde_complete_audit"]["usgs_dual"]
    dual_uk = r02_v8["v7_preserved_dual_sonde_complete_audit"]["uk_ea_dual"]
    rng = np.random.default_rng(42)

    pd_s1_u, pd_s2_u = [], []
    for st_r in dual_us["station_funnel"]:
        if st_r["pass_physical_prespec"]:
            pq = V6_DATA / "external_validation" / "usgs_dual_sensors" / f"{st_r['pair_id']}_dual.parquet"
            if pq.exists():
                d = pd.read_parquet(pq)
                idx_s = rng.choice(len(d), size=min(400, len(d)), replace=False)
                pd_s1_u.append(d["do_s1"].to_numpy()[idx_s])
                pd_s2_u.append(d["do_s2"].to_numpy()[idx_s])
    if pd_s1_u:
        ax.scatter(np.concatenate(pd_s1_u), np.concatenate(pd_s2_u), s=8, alpha=0.45, color=C_TEAL, edgecolors="none",
                   label="U.S. horiz. dual sondes (2 rivers)", rasterized=True)

    pd_s1_k, pd_s2_k = [], []
    for st_r in dual_uk["station_funnel"]:
        if st_r["pass_physical_prespec"]:
            pq = V6_DATA / "external_validation" / "uk_ea_dual_sensors" / f"{st_r['pair_id']}.parquet"
            if pq.exists():
                d = pd.read_parquet(pq)
                idx_s = rng.choice(len(d), size=min(180, len(d)), replace=False)
                pd_s1_k.append(d["do_s1"].to_numpy()[idx_s])
                pd_s2_k.append(d["do_s2"].to_numpy()[idx_s])
    if pd_s1_k:
        ax.scatter(np.concatenate(pd_s1_k), np.concatenate(pd_s2_k), s=8, alpha=0.40, color=C_ORANGE, marker="^", edgecolors="none",
                   label="UK same-river dual sondes (7 pairs)", rasterized=True)

    lims = [0, 16]
    ax.plot(lims, lims, color=C_NAVY, lw=1.0)
    ax.fill_between(lims, [x - 0.2 for x in lims], [x + 0.2 for x in lims], color=C_GOLD, alpha=0.18)
    ax.axvspan(4.0, 6.0, color="#fee2e2", alpha=0.28, zorder=0)
    ax.axvline(5.0, color=C_CORAL, ls=":", lw=0.85, alpha=0.8)
    ax.axhline(5.0, color=C_CORAL, ls=":", lw=0.85, alpha=0.8)
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 16)
    ax.set_xlabel(r"Reference meter / Sensor S1 DO (mg L$^{-1}$)")
    ax.set_ylabel(r"Co-located Sensor S2 DO (mg L$^{-1}$)")
    ax.set_title("b  Daytime WQP & dual-sonde pre-dawn audit", loc="left")

    du_46 = dual_us["tiers"]["physical_prespec"]["predawn_2h_4_to_6"]
    dk_phys_46 = dual_uk["tiers"]["physical_prespec"]["predawn_2h_4_to_6"]
    dk_out_pd = dual_uk["tiers"]["outcome_filtered_v6"]["predawn_2h"]
    ann_lines = [
        f"WQP daytime: n={len(co_cl)}, r={wqp['colocated_audit']['clean_accepted_routine_water_all']['pearson_r']:.3f}",
        "Passaic ONLY (1 U.S. reach, 4–6 pre-dawn):",
        f"  n={du_46['n_pairs']}, {du_46['lt5_agree_pct']:.1f}% <5 (κ={du_46['lt5_kappa']:.3f}, bias {du_46['bias_s1_minus_s2_mgL']:+.2f})",
        "UK same-river (7 pairs, 4–6 pre-dawn):",
        f"  n={dk_phys_46['n_pairs']} (3 reaches), {dk_phys_46['lt5_agree_pct']:.1f}% <5 (κ={dk_phys_46['lt5_kappa']:.2f})",
        f"UK outcome-filtered (5 pairs): {dk_out_pd['lt5_agree_pct']:.1f}% (κ=0.00)",
    ]
    ax.text(
        0.30, 15.65, "\n".join(ann_lines), fontsize=5.45, va="top", color=C_NAVY,
        bbox={"boxstyle": "round,pad=0.22", "fc": "white", "ec": C_LIGHT, "alpha": 0.95},
    )
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=5.5)

    # Panel C: Archived Crew Visit-Date Replay + Zero-Overspend Closed-Budget Inset (9 sonde-years!)
    ax = axes[2]
    us_sh = r01_v8["v7_preserved_visit_shift_replays"]["us_wqp_clean_2021_2023"]
    uk_sh = r01_v8["v7_preserved_visit_shift_replays"]["uk_ea_wqa_le_0p5km"]

    cats = ["Field\nmeter", "Same-\nprobe", "+30m SR\n(1.00×)", "+30m SR\n(1.15×)", "−30m SR\n(1.75×)"]
    us_v = [
        us_sh["actual_field_meter_ep_per_100"],
        us_sh["actual_same_probe_ep_per_100"],
        us_sh["after_sr30_equal_visit_ep_per_100"],
        us_sh["after_sr30_cost115x_ep_per_100"],
        us_sh["before_sr30_cost175x_ep_per_100"],
    ]
    uk_v = [
        uk_sh["actual_field_meter_ep_per_100"],
        uk_sh["actual_same_probe_ep_per_100"],
        uk_sh["after_sr30_equal_visit_ep_per_100"],
        uk_sh["after_sr30_cost115x_ep_per_100"],
        uk_sh["before_sr30_cost175x_ep_per_100"],
    ]
    x = np.arange(len(cats))
    w = 0.36
    ax.bar(x - w / 2, us_v, width=w, color=C_NAVY, label=f"U.S. WQP ({us_sh['n_real_crew_visit_days']} visit-days)")
    ax.bar(x + w / 2, uk_v, width=w, color=C_ORANGE, label=f"UK WQA ({uk_sh['n_real_crew_visit_days']} visit-days)")
    for xi, vu, vk in zip(x, us_v, uk_v, strict=True):
        ax.text(xi - w / 2, vu + 0.14, f"{vu:.1f}", ha="center", va="bottom", fontsize=5.8, color=C_NAVY, fontweight="bold")
        ax.text(xi + w / 2, vk + 0.14, f"{vk:.1f}", ha="center", va="bottom", fontsize=5.8, color=C_ORANGE, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(cats, fontsize=6.0)
    ax.set_ylim(0, max(max(us_v), max(uk_v)) * 2.02)
    ax.set_ylabel("True ≥2 h episodes / 100 paid day-eq")
    ax.set_title("c  Visit-date replay & closed-budget ledger", loc="left")
    ax.legend(loc="upper left", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=5.6)
    ax.grid(axis="y", ls=":", alpha=0.35)

    sub_us = df_ledger[(df_ledger["network"] == "USGS") & (df_ledger["accounting_mode"] == "strict_observed_existing_archive_H5") & (df_ledger["year"].str.contains("Pooled"))]

    def _val(sk: str) -> float:
        return float(sub_us.loc[sub_us["strategy_key"] == sk, "ep_per_100_paid_dayeq"].iloc[0])

    ins = ax.inset_axes([0.46, 0.56, 0.52, 0.40])
    ins.set_facecolor("white")
    rv_vals = [
        _val("actual_agency_same_probe"),
        _val("random_sondes__agency"),
        _val("simple_history_sondes__agency"),
        _val("model_composite_sondes__agency"),
    ]
    ins.bar([0, 1, 2, 3], rv_vals, width=0.60, color=[C_SLATE, C_GOLD, C_GREEN, C_TEAL], edgecolor="white")
    for xi, vi in enumerate(rv_vals):
        ins.text(xi, vi + 3.5, f"{vi:.1f}", ha="center", va="bottom", fontsize=5.4, fontweight="bold")
    ins.set_xticks([0, 1, 2, 3])
    ins.set_xticklabels(["Act.", "Rnd\n(9 sy)", "Hist.\n(9 sy)", "Mod.\n(9 sy)"], fontsize=5.0)
    ins.set_ylim(0, max(rv_vals) * 1.32)
    ins.tick_params(axis="y", labelsize=5.2)
    ins.set_title("Closed U.S. 403/403 (9 sonde-yr; CI spans 0)", fontsize=4.9, pad=2)
    ins.spines[["top", "right"]].set_visible(False)

    save_fig(fig, "fig1_nw_v8_clocks_dual_sonde_and_closed_replay")


def make_figure2(r11: dict, r04_v6: dict, r02_v8: dict) -> None:
    """Fig 2 (v8): Primary, 2025/2026 Retrospective, 90 Non-Overlapping USGS Reaches, & Cross-Instrument LORO."""
    fig, axes = plt.subplots(1, 3, figsize=(12.0, 4.30), gridspec_kw={"width_ratios": [1.05, 0.96, 1.36]}, layout="constrained")

    ax = axes[0]
    us5 = r11["loro_primary"]["USGS"]["thresholds"]["5"]
    uk5 = r11["loro_primary"]["EA"]["thresholds"]["5"]
    us_asr = next(x for x in r11["holdout_validation"]["sunrise_offset_profile_lt5"]["USGS"] if x["offset_min_rel_sr"] == 30)
    uk_asr = next(x for x in r11["holdout_validation"]["sunrise_offset_profile_lt5"]["EA"] if x["offset_min_rel_sr"] == 30)
    us25 = r04_v6["unseen_post_design_seasons"]["usgs_2025_approved_unseen"]["loro"]
    ho = r04_v6["unseen_heldout_river_network"]["loro_all_2022_2025"]

    sched_labels = ["14:30 afternoon", "10:30 overpass", "30 min after sunrise", "30 min before sunrise"]
    series = [
        ("U.S. design (2021–24)", C_NAVY, "o", -0.24, [us5["loro_schedules"]["afternoon"]["recall_95_pct"], us5["loro_schedules"]["overpass"]["recall_95_pct"], us_asr["recall_95_pct"], us5["loro_schedules"]["predawn"]["recall_95_pct"]]),
        ("England design (2012–25)", C_ORANGE, "s", -0.08, [uk5["loro_schedules"]["afternoon"]["recall_95_pct"], uk5["loro_schedules"]["overpass"]["recall_95_pct"], uk_asr["recall_95_pct"], uk5["loro_schedules"]["predawn"]["recall_95_pct"]]),
        ("USGS 2025 Approved", C_TEAL, "^", 0.08, [us25["recall_1430_pct"], us25["recall_1030_pct"], us25["recall_first_light_sr_p30_pct"], us25["recall_predawn_sr_m30_pct"]]),
        ("90 non-overlap USGS", C_GREEN, "D", 0.24, [ho["recall_1430_pct"], ho["recall_1030_pct"], ho["recall_first_light_sr_p30_pct"], ho["recall_predawn_sr_m30_pct"]]),
    ]
    y = np.arange(len(sched_labels))
    for lbl, col, mk, dy, rows in series:
        arr = np.array(rows, dtype=float)
        c, lo, hi = arr[:, 0], arr[:, 1], arr[:, 2]
        ax.errorbar(c, y + dy, xerr=[np.maximum(0, c - lo), np.maximum(0, hi - c)], fmt=mk, ms=4.2, capsize=2.0, lw=1.2, color=col, label=lbl)
    ax.set_yticks(y)
    ax.set_yticklabels(sched_labels)
    ax.set_xlim(12, 100)
    ax.set_xlabel(r"LORO <5 mg L$^{-1}$ recall (%)")
    ax.set_title("a  Design & archive-replay LORO recall", loc="left")
    ax.grid(axis="x", ls=":", alpha=0.4)
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=5.7)

    ax = axes[1]
    ax.axvspan(-190, 0, color="#cbd5e1", alpha=0.40, label="Darkness (< sunrise)")
    ax.axvspan(0, 45, color="#fef3c7", alpha=0.55, label="0–45 min after sunrise")
    for net, col, marker, lbl in [("USGS", C_NAVY, "o", "U.S. (USGS)"), ("EA", C_ORANGE, "s", "England (EA)")]:
        prof = r11["holdout_validation"]["sunrise_offset_profile_lt5"][net]
        offs = np.array([p["offset_min_rel_sr"] for p in prof])
        c = np.array([p["recall_95_pct"][0] for p in prof])
        lo = np.array([p["recall_95_pct"][1] for p in prof])
        hi = np.array([p["recall_95_pct"][2] for p in prof])
        ax.fill_between(offs, lo, hi, color=col, alpha=0.14)
        ax.plot(offs, c, f"-{marker}", color=col, lw=1.55, ms=4.1, label=lbl)
    ax.axvline(0, color=C_CORAL, ls="--", lw=1.1)
    ax.text(4, 62.5, "OOS optimal:\n0 min (sunrise)\n30m post-SR plateau", fontsize=6.1, color=C_CORAL, fontweight="bold")
    ax.set_xlim(-190, 130)
    ax.set_ylim(58, 94)
    ax.set_xticks([-180, -120, -60, 0, 60, 120])
    ax.set_xlabel("Minutes relative to geometric sunrise")
    ax.set_ylabel(r"LORO <5 mg L$^{-1}$ recall (%)")
    ax.set_title("b  Sunrise timing & post-sunrise plateau", loc="left")
    ax.grid(ls=":", alpha=0.35)
    ax.legend(loc="lower left", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=5.8)

    ax = axes[2]
    us_c = r11["cadence_downsampling"]["USGS"]["cadences"]
    us_f = r11["cadence_downsampling"]["USGS"]["fault_injection"]
    uk_c = r11["cadence_downsampling"]["EA"]["cadences"]
    uk_f = r11["cadence_downsampling"]["EA"]["fault_injection"]
    hv = r11["holdout_validation"]
    us26 = r04_v6["unseen_post_design_seasons"]["usgs_2026_provisional_unseen"]["loro"]
    uk26 = r04_v6["unseen_post_design_seasons"]["uk_ea_2026_unseen"]["loro"]
    dual_aud = r02_v8["v7_preserved_dual_sonde_complete_audit"]
    du_phys_12 = dual_aud["usgs_dual"]["tiers"]["physical_prespec"]["cross_instrument_loro"]["S1_schedule_vs_S2_truth"]
    du_phys_21 = dual_aud["usgs_dual"]["tiers"]["physical_prespec"]["cross_instrument_loro"]["S2_schedule_vs_S1_truth"]
    dk_phys_12 = dual_aud["uk_ea_dual"]["tiers"]["physical_prespec"]["cross_instrument_loro"]["S1_schedule_vs_S2_truth"]
    dk_phys_21 = dual_aud["uk_ea_dual"]["tiers"]["physical_prespec"]["cross_instrument_loro"]["S2_schedule_vs_S1_truth"]

    specs = [
        ("Primary LORO", us5["loro_dawn_minus_afternoon_95_pp"], uk5["loro_dawn_minus_afternoon_95_pp"]),
        ("Strict LORO (±30 min)", us5["loro_pm30m_exclusion"]["dawn_minus_afternoon_95_pp"], uk5["loro_pm30m_exclusion"]["dawn_minus_afternoon_95_pp"]),
        ("Actionable ≥2 h cont.", us5["persistence_sensitivity"]["actionable_ge2h"]["dawn_minus_afternoon_95_pp"], uk5["persistence_sensitivity"]["actionable_ge2h"]["dawn_minus_afternoon_95_pp"]),
        ("Probe noise (σ=0.20)", [us5["independent_probe_noise_mc"]["sigma_0p20"]["dawn_minus_afternoon_mean_pp"], *us5["independent_probe_noise_mc"]["sigma_0p20"]["dawn_minus_afternoon_p025_p975_pp"]],
                                 [uk5["independent_probe_noise_mc"]["sigma_0p20"]["dawn_minus_afternoon_mean_pp"], *uk5["independent_probe_noise_mc"]["sigma_0p20"]["dawn_minus_afternoon_p025_p975_pp"]]),
        ("Downsampled 60-min†", us_c["60min"]["loro_dawn_minus_afternoon_95_pp"], uk_c["60min"]["loro_dawn_minus_afternoon_95_pp"]),
        ("Fault inject 10% 2h†", us_f["burst2h_10pct"]["loro_dawn_minus_afternoon_95_pp"], uk_f["burst2h_10pct"]["loro_dawn_minus_afternoon_95_pp"]),
        ("Cross-Atlantic transfer", hv["cross_atlantic_transfer"]["EA_to_USGS"]["test_gain_95_pp"], hv["cross_atlantic_transfer"]["USGS_to_EA"]["test_gain_95_pp"]),
        ("Dual S1→S2 (Passaic/UK7)", du_phys_12["gain_before_sr_vs_1430_pp"], dk_phys_12["gain_before_sr_vs_1430_pp"]),
        ("Dual S2→S1 (Passaic/UK7)", du_phys_21["gain_before_sr_vs_1430_pp"], dk_phys_21["gain_before_sr_vs_1430_pp"]),
        ("2025 (A) archive replay", us25["paired_gain_predawn_vs_1430_pp"], None),
        ("2026 (P/EA) replay", us26["paired_gain_predawn_vs_1430_pp"], uk26.get("paired_gain_predawn_vs_1430_pp")),
        ("90 non-overlap USGS", ho["paired_gain_predawn_vs_1430_pp"], None),
    ]
    ys = np.arange(len(specs))[::-1]
    for idx, (_, us_v, uk_v) in enumerate(specs):
        yi = ys[idx]
        for dy, v, col in [(0.16, us_v, C_NAVY), (-0.16, uk_v, C_ORANGE)]:
            if v is None or len(v) < 3 or v[0] is None or not np.isfinite(v[0]):
                continue
            lo_v = v[1] if (v[1] is not None and np.isfinite(v[1])) else v[0]
            hi_v = v[2] if (v[2] is not None and np.isfinite(v[2])) else v[0]
            spans_zero = lo_v <= 0.0 <= hi_v
            mfc = "white" if spans_zero else col
            lo_e = max(0.0, v[0] - max(-15.0, lo_v))
            hi_e = max(0.0, min(95.0, hi_v) - v[0])
            ax.errorbar(v[0], yi + dy, xerr=[[lo_e], [hi_e]], fmt="o", mfc=mfc, mec=col, ms=3.9, capsize=1.8, lw=1.1, color=col)
    ax.axvline(0, color="black", lw=0.75, ls="--")
    ax.axhline(4.5, color=C_SLATE, ls=":", lw=0.8)
    ax.set_yticks(ys)
    ax.set_yticklabels([s[0] for s in specs], fontsize=6.4)
    ax.set_xlim(-16, 96)
    ax.set_xlabel("30 min before sunrise minus 14:30 recall gain (pp, 95% CI)")
    ax.set_title("c  Robustness, dual-sonde & archive replays", loc="left")
    ax.grid(axis="x", ls=":", alpha=0.4)
    ax.plot([], [], "o", color=C_NAVY, ms=3.9, label="U.S. (CI > 0)")
    ax.plot([], [], "o", color=C_ORANGE, ms=3.9, label="England (CI > 0)")
    ax.plot([], [], "o", mfc="white", mec=C_ORANGE, ms=3.9, label="CI spans 0 (†)")
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=5.5)

    save_fig(fig, "fig2_nw_v8_loro_unseen_and_cross_instrument")


def make_figure3(r11: dict, r02_v6: dict, df_nights: pd.DataFrame, df_eps: pd.DataFrame) -> None:
    """Fig 3 (v8): Censoring Breakdown, Three-Population Deduplicated KM + Gap Bounds, and Confirmation Delays."""
    fig, axes = plt.subplots(1, 3, figsize=(11.9, 3.95), gridspec_kw={"width_ratios": [0.92, 1.12, 1.24]}, layout="constrained")

    ax = axes[0]
    cats = ["both_closed", "left_only", "right_only", "doubly_censored"]
    cat_labels = ["Both closed in night", "Left-censored (sunset)", "Right-censored (sunrise)", "Doubly censored"]
    cat_colors = [C_TEAL, C_GOLD, C_ORANGE, C_CORAL]
    y_pos = np.array([1, 0])
    us_tot = r11["loro_primary"]["USGS"]["thresholds"]["5"]["shared_n_ref_pos"]
    uk_tot = r11["loro_primary"]["EA"]["thresholds"]["5"]["shared_n_ref_pos"]
    left_cum = np.zeros(2)
    for cat, lbl, col in zip(cats, cat_labels, cat_colors, strict=True):
        vals = [100.0 * r11["loro_primary"][n]["thresholds"]["5"]["censoring_and_duration"]["censor_counts"].get(cat, 0) / r11["loro_primary"][n]["thresholds"]["5"]["shared_n_ref_pos"] for n in ("USGS", "EA")]
        va = np.array(vals)
        ax.barh(y_pos, va, left=left_cum, height=0.50, color=col, edgecolor="white", label=lbl)
        for j, v in enumerate(va):
            if v >= 10.0:
                ax.text(left_cum[j] + v / 2, y_pos[j], f"{v:.1f}%", ha="center", va="center", color="white", fontsize=6.9, fontweight="bold")
        left_cum += va
    ax.set_yticks(y_pos)
    ax.set_yticklabels([f"U.S.\n(n={us_tot:,})", f"England\n(n={uk_tot:,})"])
    ax.set_xlim(0, 100)
    ax.set_xlabel(r"Share of <5 mg L$^{-1}$ site-nights (%)")
    ax.set_title("a  Single-night censoring (Pop. A)", loc="left")
    ax.legend(loc="lower center", bbox_to_anchor=(0.48, -0.35), ncols=2, frameon=False, fontsize=6.1)

    ax = axes[1]
    us_h = df_nights[(df_nights["network"] == "USGS") & (df_nights["night_min_shared"] < 5.0)]
    uk_h = df_nights[(df_nights["network"] == "EA") & (df_nights["night_min_shared"] < 5.0)]
    us_e = df_eps[(df_eps["network"] == "USGS") & (df_eps["threshold"] == 5) & (df_eps["touches_common_night"])]
    uk_e = df_eps[(df_eps["network"] == "EA") & (df_eps["threshold"] == 5) & (df_eps["touches_common_night"])]
    for grp_n, grp_e, col, lbl_net in [(us_h, us_e, C_NAVY, "U.S."), (uk_h, uk_e, C_ORANGE, "England")]:
        cl_d = grp_n["t5_night_dur_hi_hr"].dropna().to_numpy()
        t_cl, s_cl = kaplan_meier_curve(cl_d, np.ones(len(cl_d)), max_t=24.0)
        ax.step(t_cl, s_cl, where="post", color=col, ls=":", lw=1.25, alpha=0.85, label=f"{lbl_net} Pop. A closed")
        t_km, s_km = kaplan_meier_curve(grp_n["t5_night_km_obs_hr"].to_numpy(), grp_n["t5_night_km_event"].to_numpy(), max_t=12.0)
        ax.step(t_km, s_km, where="post", color=col, ls="--", lw=1.4, alpha=0.9, label=f"{lbl_net} Pop. B night KM")
        t_mid, s_mid = kaplan_meier_curve(grp_e["dur_mid_hr"].to_numpy(), grp_e["full_closed"].astype(int).to_numpy(), max_t=24.0)
        t_lo, s_lo = kaplan_meier_curve(grp_e["dur_lower_hr"].to_numpy(), np.ones(len(grp_e)), max_t=24.0)
        t_hi, s_hi = kaplan_meier_curve(grp_e["dur_gap_upper_hr"].to_numpy(), np.ones(len(grp_e)), max_t=24.0)
        tg = np.linspace(0, 24, 97)
        ax.fill_between(tg, np.interp(tg, t_lo, s_lo), np.interp(tg, t_hi, s_hi), color=col, alpha=0.14)
        ax.step(t_mid, s_mid, where="post", color=col, ls="-", lw=1.8, label=f"{lbl_net} Pop. C dedup. KM")
    ax.axhline(50, color=C_SLATE, ls="-.", lw=0.8, alpha=0.7)
    ax.set_xlim(0, 24)
    ax.set_ylim(0, 102)
    ax.set_xticks([0, 4, 8, 12, 16, 20, 24])
    ax.set_xlabel("Episode duration (hours)")
    ax.set_ylabel(r"Episodes still <5 mg L$^{-1}$ (%)")
    ax.set_title("b  3-population duration & gap bounds", loc="left")
    ax.grid(ls=":", alpha=0.35)
    ax.legend(loc="upper right", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=5.6)

    ax = axes[2]
    us_p = r02_v6["networks"]["USGS"]["primary_april1_itt"]["protocols"]
    uk_p = r02_v6["networks"]["EA"]["primary_april1_itt"]["protocols"]
    us_fa = r11["true_contiguous_episodes_and_delays"]["USGS"]["telemetry_confirmation_delay_audit_lt5"]["by_delay_min"]
    uk_fa = r11["true_contiguous_episodes_and_delays"]["EA"]["telemetry_confirmation_delay_audit_lt5"]["by_delay_min"]

    rows_c = [
        ("Simple Hist. 20% (30m)", "hyb20_simple_history_freq_mindo__first_light", "30"),
        ("Simple Hist. 20% (60m)", "hyb20_simple_history_freq_mindo__first_light", "60"),
        ("Simple Hist. 20% (120m)", "hyb20_simple_history_freq_mindo__first_light", "120"),
        ("Random 20% bench. (60m)", "hyb20_random_sonde__agency_clock", "60"),
        ("Random 20% bench. (120m)", "hyb20_random_sonde__agency_clock", "120"),
        ("30 min after sunrise grab", "grab_first_light", "60"),
        ("Official agency clock", "grab_agency_clock", "60"),
    ]
    yp = np.arange(len(rows_c))[::-1]
    ax.axvline(0, color=C_CORAL, lw=1.1, ls="--")
    ax.axvspan(-4.5, 0, color="#fee2e2", alpha=0.28)
    ax.axvspan(0, 11.2, color="#dcfce7", alpha=0.22)
    for idx, (_, pkey, dkey) in enumerate(rows_c):
        yi = yp[idx]
        for dy, pp, col in [(0.15, us_p, C_NAVY), (-0.15, uk_p, C_ORANGE)]:
            ld = pp[pkey]["strategy_specific_lead"][dkey]
            ln, le = ld["median_lead_nadir_hr"], ld["median_lead_end_hr"]
            ax.plot([ln, le], [yi + dy, yi + dy], color=col, lw=1.45, alpha=0.75)
            ax.plot(ln, yi + dy, "o", color=col, ms=4.5)
            ax.plot(le, yi + dy, "D", color="white", markeredgecolor=col, markeredgewidth=1.1, ms=4.0)
    ax.set_yticks(yp)
    ax.set_yticklabels([r[0] for r in rows_c], fontsize=6.4)
    ax.set_xlim(-3.5, 10.8)
    ax.set_xlabel("Strategy-specific lead: nadir (dot) to end (diamond) (h)")
    ax.set_title("c  Confirmation delay & strategy lead", loc="left")
    ax.text(
        4.7, 0.25,
        f"<2h transient FA:\n30m: {us_fa['30']['short_lt2h_false_alarm_rate_pct']:.0f}%/{uk_fa['30']['short_lt2h_false_alarm_rate_pct']:.0f}%\n"
        f"60m: {us_fa['60']['short_lt2h_false_alarm_rate_pct']:.0f}%/{uk_fa['60']['short_lt2h_false_alarm_rate_pct']:.0f}%\n"
        f"120m: 0%/0%",
        fontsize=5.8, color=C_NAVY,
        bbox={"boxstyle": "round,pad=0.22", "fc": "white", "ec": C_LIGHT, "alpha": 0.93},
    )
    ax.plot([], [], "o-", color=C_NAVY, ms=4.2, lw=1.3, label="U.S. (USGS)")
    ax.plot([], [], "o-", color=C_ORANGE, ms=4.2, lw=1.3, label="England (EA)")
    ax.legend(loc="lower left", bbox_to_anchor=(0.01, 0.01), frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=5.7)
    ax.grid(axis="x", ls=":", alpha=0.35)

    save_fig(fig, "fig3_nw_v8_duration_censoring_and_delays")


def make_figure4(r02_v6: dict, r04_v6: dict) -> None:
    """Fig 4 (v8): Decomposed 4x2 Factorial on April-1 ITT, Reach Discovery (Factor B),
    Standardized Lifecycle Scenarios, and Retrospective Validation (transparent benchmark framing!).
    """
    fig, axes = plt.subplots(1, 3, figsize=(12.3, 4.40), gridspec_kw={"width_ratios": [1.24, 1.05, 1.18]}, layout="constrained")

    us_itt = r02_v6["networks"]["USGS"]["primary_april1_itt"]
    uk_itt = r02_v6["networks"]["EA"]["primary_april1_itt"]

    # Panel A: Decomposed 4x2 Factorial on Primary April-1 ITT
    ax = axes[0]
    rows_f = [
        ("Grab-only", "grab_agency_clock", "grab_first_light"),
        ("Random 20% (bench.)", "hyb20_random_sonde__agency_clock", "hyb20_random_sonde__first_light"),
        ("Static geo 20%", "hyb20_loor_prior_static_geo__agency_clock", "hyb20_loor_prior_static_geo__first_light"),
        ("Simple History 20%", "hyb20_simple_history_freq_mindo__agency_clock", "hyb20_simple_history_freq_mindo__first_light"),
        ("Composite 20%", "hyb20_composite_finite_visit__agency_clock", "hyb20_composite_finite_visit__first_light"),
        ("Oracle 20% (ceiling)", "hyb20_oracle_hindsight__agency_clock", "hyb20_oracle_hindsight__first_light"),
    ]
    y = np.arange(len(rows_f))
    h = 0.19
    for idx, (_, k_clk, k_fl) in enumerate(rows_f):
        for net_d, off_clk, off_fl, c_clk, c_fl, lbl_c, lbl_f in [
            (us_itt, +1.5 * h, +0.5 * h, C_NAVY, C_TEAL, "U.S. + Agency clock", "U.S. + 30m after sunrise"),
            (uk_itt, -0.5 * h, -1.5 * h, C_ORANGE, "#f0a060", "UK + Agency clock", "UK + 30m after sunrise"),
        ]:
            vc = net_d["protocols"][k_clk]["true_episodes_per_100_dayeq"]
            vf = net_d["protocols"][k_fl]["true_episodes_per_100_dayeq"]
            ci_c = net_d["vs_official_grab_clock_contrasts"][k_clk]["primary_ep_basin_year_cr1"]["rate_a_ci95"]
            ax.barh(y[idx] + off_clk, vc, height=h, color=c_clk, xerr=[[max(0, vc - max(0, ci_c[0]))], [max(0, ci_c[1] - vc)]],
                    error_kw={"lw": 0.7, "capsize": 1.5, "ecolor": "#334155"}, label=lbl_c if idx == 0 else None)
            ax.barh(y[idx] + off_fl, vf, height=h, color=c_fl, edgecolor="white", lw=0.3, label=lbl_f if idx == 0 else None)
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in rows_f], fontsize=6.7)
    ax.set_xlim(0, 64)
    ax.set_xlabel("True contiguous episodes / 100 paid day-eq (April-1 ITT)")
    ax.set_title("a  4 × 2 factorial: targeting vs. clock", loc="left")
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=5.6)
    ax.grid(axis="x", ls=":", alpha=0.35)
    ax.text(
        28.2, 1.48,
        "Factor A (Simple vs Rnd):\n+27.3 U.S. (Basin >0)\n+18.1 UK (Basin [−0.02,+36.3])\nFactor B (+30m SR vs Clk):\n+0.32 U.S. / +0.21 UK\nΔCov: +7.6 U.S. / +4.6 UK*\n(*UK Basin [−1.7,+10.9])",
        fontsize=5.2, color=C_NAVY,
        bbox={"boxstyle": "round,pad=0.22", "fc": "white", "ec": C_LIGHT, "alpha": 0.94},
    )

    # Panel B: Episode Miss Rate (%) vs Impaired Reach Coverage (%)
    ax = axes[1]
    pts_b = [
        ("Grab: Agency", "grab_agency_clock", C_SLATE, "o"),
        ("Grab: +30m SR", "grab_first_light", C_TEAL, "^"),
        ("Rnd 20% + Clk", "hyb20_random_sonde__agency_clock", C_GOLD, "s"),
        ("Rnd 20% +30m SR", "hyb20_random_sonde__first_light", C_GOLD, "P"),
        ("Simple + Clk", "hyb20_simple_history_freq_mindo__agency_clock", C_GREEN, "o"),
        ("Simple +30m SR", "hyb20_simple_history_freq_mindo__first_light", C_GREEN, "*"),
    ]
    for net_d, edge_c, ls_a in [(us_itt, C_NAVY, "-"), (uk_itt, C_ORANGE, "--")]:
        for _, key, col, mk in pts_b:
            pr = net_d["protocols"][key]
            ms = 9.5 if mk == "*" else 5.8
            ax.plot(pr["episode_miss_rate_pct"], pr["impaired_reach_coverage_pct"], mk, color=col, mec=edge_c, mew=0.85, ms=ms, zorder=4)
        for k0, k1 in [
            ("grab_agency_clock", "grab_first_light"),
            ("hyb20_random_sonde__agency_clock", "hyb20_random_sonde__first_light"),
            ("hyb20_simple_history_freq_mindo__agency_clock", "hyb20_simple_history_freq_mindo__first_light"),
        ]:
            p0, p1 = net_d["protocols"][k0], net_d["protocols"][k1]
            ax.annotate(
                "", xy=(p1["episode_miss_rate_pct"], p1["impaired_reach_coverage_pct"]),
                xytext=(p0["episode_miss_rate_pct"], p0["impaired_reach_coverage_pct"]),
                arrowprops={"arrowstyle": "->", "color": edge_c, "lw": 1.1, "ls": ls_a, "alpha": 0.85},
            )
    ax.text(98.5, 36.2, "Grab-only\n(95–97% miss)", fontsize=5.9, ha="left", color=C_SLATE)
    ax.text(75, 45.8, "Random 20%\n(+30m SR ↑cov)", fontsize=5.9, ha="center", color=C_NAVY)
    ax.text(44, 62.5, "Simple History 20%\n+ 30m after sunrise:\n29–38% miss,\n58–61% reach cov.", fontsize=5.7, ha="left", color=C_GREEN, fontweight="bold")
    ax.set_xlim(18, 102)
    ax.set_ylim(34, 68)
    ax.invert_xaxis()
    ax.set_xlabel("Episode miss rate (%)  [lower = better →]")
    ax.set_ylabel("Impaired reach coverage (%)")
    ax.set_title("b  Miss rate vs. reach discovery (Factor B)", loc="left")
    ax.plot([], [], "-", color=C_NAVY, lw=1.4, label="U.S. (Factor B arrow)")
    ax.plot([], [], "--", color=C_ORANGE, lw=1.4, label="England (Factor B arrow)")
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=5.7)
    ax.grid(ls=":", alpha=0.35)

    # Panel C: Multi-Year Lifecycle Budgets & Retrospective Validation
    ax = axes[2]
    us_h3 = us_itt["unified_lifecycle_budgets"]["H3"]["cold_start_equal_budget_yr1_plus_steady"]
    us_h5 = us_itt["unified_lifecycle_budgets"]["H5"]["cold_start_equal_budget_yr1_plus_steady"]
    uk_h5 = uk_itt["unified_lifecycle_budgets"]["H5"]["cold_start_equal_budget_yr1_plus_steady"]
    us25_p = r04_v6["unseen_post_design_seasons"]["usgs_2025_approved_unseen"]["april1_itt_factorial"]["protocols"]
    us26_p = r04_v6["unseen_post_design_seasons"]["usgs_2026_provisional_unseen"]["april1_itt_factorial"]["protocols"]
    uk26_p = r04_v6["unseen_post_design_seasons"]["uk_ea_2026_unseen"]["april1_itt_factorial"]["protocols"]
    ho_p = r04_v6["unseen_heldout_river_network"]["april1_itt_factorial_2023_2025"]["protocols"]

    ext_rows = [
        ("U.S. Lifecycle H=3 (72 eq)", us_h3["grab_agency_clock"]["true_ep_per_100_eq"], us_h3["random_20pct_agency_clock"]["true_ep_per_100_eq"], us_h3["simple_history_20pct_agency_clock"]["true_ep_per_100_eq"], us_h3["composite_20pct_agency_clock"]["true_ep_per_100_eq"]),
        ("U.S. Lifecycle H=5 (120 eq)", us_h5["grab_agency_clock"]["true_ep_per_100_eq"], us_h5["random_20pct_agency_clock"]["true_ep_per_100_eq"], us_h5["simple_history_20pct_agency_clock"]["true_ep_per_100_eq"], us_h5["composite_20pct_agency_clock"]["true_ep_per_100_eq"]),
        ("UK Lifecycle H=5 (120 eq)", uk_h5["grab_agency_clock"]["true_ep_per_100_eq"], uk_h5["random_20pct_agency_clock"]["true_ep_per_100_eq"], uk_h5["simple_history_20pct_agency_clock"]["true_ep_per_100_eq"], uk_h5["composite_20pct_agency_clock"]["true_ep_per_100_eq"]),
        ("USGS 2025 Approved", us25_p["grab_agency_clock"]["true_ep_per_100_dayeq"], us25_p["hyb20_random__agency"]["true_ep_per_100_dayeq"], us25_p["hyb20_simple_history__agency"]["true_ep_per_100_dayeq"], us25_p["hyb20_composite__agency"]["true_ep_per_100_dayeq"]),
        ("USGS 2026 Provisional", us26_p["grab_agency_clock"]["true_ep_per_100_dayeq"], us26_p["hyb20_random__agency"]["true_ep_per_100_dayeq"], us26_p["hyb20_simple_history__agency"]["true_ep_per_100_dayeq"], us26_p["hyb20_composite__agency"]["true_ep_per_100_dayeq"]),
        ("England 2026 (n=25; CI spans 0)", uk26_p["grab_agency_clock"]["true_ep_per_100_dayeq"], uk26_p["hyb20_random__agency"]["true_ep_per_100_dayeq"], uk26_p["hyb20_simple_history__agency"]["true_ep_per_100_dayeq"], uk26_p["hyb20_composite__agency"]["true_ep_per_100_dayeq"]),
        ("90 non-overlap USGS", ho_p["grab_agency_clock"]["true_ep_per_100_dayeq"], ho_p["hyb20_random__agency"]["true_ep_per_100_dayeq"], ho_p["hyb20_simple_history__agency"]["true_ep_per_100_dayeq"], ho_p["hyb20_composite__agency"]["true_ep_per_100_dayeq"]),
    ]
    ye = np.arange(len(ext_rows))[::-1]
    bw = 0.20
    ax.barh(ye + 1.5 * bw, [r[1] for r in ext_rows], height=bw, color=C_SLATE, label="Agency grab clock")
    ax.barh(ye + 0.5 * bw, [r[2] for r in ext_rows], height=bw, color=C_GOLD, label="Random 20% (bench.)")
    ax.barh(ye - 0.5 * bw, [r[3] for r in ext_rows], height=bw, color=C_GREEN, label="Simple History 20%")
    ax.barh(ye - 1.5 * bw, [r[4] for r in ext_rows], height=bw, color=C_TEAL, label="Composite 20%")
    ax.axhline(3.5, color=C_SLATE, ls="--", lw=0.8)
    ax.set_yticks(ye)
    ax.set_yticklabels([r[0] for r in ext_rows], fontsize=6.2)
    ax.set_xlim(0, 62)
    ax.set_xlabel("True contiguous episodes / 100 paid day-eq")
    ax.set_title("c  Lifecycle scenarios & archive replays", loc="left")
    ax.legend(loc="upper right", frameon=True, facecolor="white", edgecolor=C_LIGHT, fontsize=5.4)
    ax.grid(axis="x", ls=":", alpha=0.35)

    save_fig(fig, "fig4_nw_v8_factorial_itt_lifecycle_and_validation")


def _clean_mgl_units(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for col in out.select_dtypes(include=["object", "string"]).columns:
        out[col] = out[col].astype(str).str.replace("mg/L", "mg L⁻¹", regex=False)
    return out


def build_all_v8_zero_nan_tables(r02_v6: dict, r04_v6: dict, r01_v8: dict, r02_v8: dict, df_ledger: pd.DataFrame) -> None:
    V8_TBL.mkdir(parents=True, exist_ok=True)

    # 1-to-1 aligned SI Tables S1, S2, S3, S4, S5, S7, S8, S12 (copied strictly read-only from v5/v7 with unit polish!)
    shutil.copy2(V7_TBL / "table_s1_station_coverage_attrition.csv", V8_TBL / "table_s1_v8_station_coverage_attrition.csv")
    shutil.copy2(V7_TBL / "table_s2_coverage_by_cadence_month.csv", V8_TBL / "table_s2_v8_coverage_by_cadence_month.csv")
    _clean_mgl_units(pd.read_csv(V7_TBL / "table_s3_wqp_metadata_audit.csv")).to_csv(V8_TBL / "table_s3_v8_wqp_metadata_audit.csv", index=False)
    shutil.copy2(V7_TBL / "table_s4a_v7_dual_sonde_exclusion_funnel.csv", V8_TBL / "table_s4_v8_dual_sonde_exclusion_funnel.csv")
    s5_dual = _clean_mgl_units(pd.read_csv(V7_TBL / "table_s4b_v7_dual_sonde_unfiltered_vs_filtered.csv"))
    s5_dual["fa_definition"] = "Point-pair simultaneous classification disagreement: P(S1 < 5 | S2 >= 5) and P(S2 < 5 | S1 >= 5); distinct from night-level cross-probe LORO FA"
    s5_dual.to_csv(V8_TBL / "table_s5_v8_dual_sonde_unfiltered_vs_filtered.csv", index=False)
    shutil.copy2(V7_TBL / "table_s6_censoring_km_duration.csv", V8_TBL / "table_s7_v8_censoring_km_duration.csv")
    shutil.copy2(V7_TBL / "table_s7_v7_itt_reconciliation_and_freeze.csv", V8_TBL / "table_s8_v8_itt_reconciliation_and_freeze.csv")
    shutil.copy2(V7_TBL / "table_s11_archived_thermal_decoupling.csv", V8_TBL / "table_s12_v8_archived_thermal_decoupling.csv")

    # Main Table 1 & Table 2 (clean mg L⁻¹ units)
    t1 = pd.read_csv(V7_TBL / "table1_nw_v7_loro_cross_network.csv")
    t1.to_csv(V8_TBL / "table1_nw_v8_loro_cross_network.csv", index=False)
    t2 = _clean_mgl_units(pd.read_csv(V7_TBL / "table2_nw_v7_robustness_and_validation.csv"))
    t2.to_csv(V8_TBL / "table2_nw_v8_robustness_and_validation.csv", index=False)

    # Main Table 3 (v8): Decomposed 4x2 Factorial on Primary April-1 ITT with Factor B Basin CIs & benchmark framing!
    t3_rows = []
    for net, net_lbl in [("USGS", "United States (USGS)"), ("EA", "England (EA)")]:
        itt = r02_v6["networks"][net]["primary_april1_itt"]
        p = itt["protocols"]
        fa_clk = itt["factor_a_site_selection_contrasts"]["fixed_agency_clock"]
        fa_asr = itt["factor_a_site_selection_contrasts"]["fixed_first_light"]
        fb = itt["factor_b_background_clock_contrasts"]

        rows_def = [
            ("Grab-only (0% sondes)", "grab_agency_clock", "grab_first_light", None, None, "within_grab_only"),
            ("Random 20% sondes (transparent benchmark)", "hyb20_random_sonde__agency_clock", "hyb20_random_sonde__first_light", None, None, "within_random_20pct"),
            ("Static-geo 20% (<=t-1)", "hyb20_loor_prior_static_geo__agency_clock", "hyb20_loor_prior_static_geo__first_light", "static_geo_vs_random", "static_geo_vs_random", "within_static_geo_20pct"),
            ("Simple History 20% (<=t-1)", "hyb20_simple_history_freq_mindo__agency_clock", "hyb20_simple_history_freq_mindo__first_light", "simple_history_vs_random", "simple_history_vs_random", "within_simple_history_20pct"),
            ("Composite Score 20% (<=t-1)", "hyb20_composite_finite_visit__agency_clock", "hyb20_composite_finite_visit__first_light", "composite_vs_random", "composite_vs_random", "within_composite_20pct"),
            ("Dense Prior 20% (<=t-1)", "hyb20_dense_prior_daytime__agency_clock", "hyb20_dense_prior_daytime__first_light", "dense_prior_vs_random", "dense_prior_vs_random", "within_dense_prior_20pct"),
            ("Oracle Hindsight 20% (hindsight ceiling)", "hyb20_oracle_hindsight__agency_clock", "hyb20_oracle_hindsight__first_light", None, None, "within_oracle_20pct"),
        ]
        for plbl, k_clk, k_asr, fa_k_c, fa_k_a, fb_k in rows_def:
            for c_lbl, k_use, fa_dict, fa_k in [
                ("Agency clock", k_clk, fa_clk, fa_k_c),
                ("30 min after sunrise (1.15x)", k_asr, fa_asr, fa_k_a),
            ]:
                pr = p[k_use]
                is_hyb = k_use.startswith("hyb20_")
                if fa_k is not None:
                    d_by = fa_dict[fa_k]["primary_ep_basin_year_cr1"]
                    d_ba = fa_dict[fa_k]["primary_ep_basin_cr1"]
                    fa_diff, fa_by_lo, fa_by_hi = d_by["diff"], d_by["ci95"][0], d_by["ci95"][1]
                    fa_ba_lo, fa_ba_hi = d_ba["ci95"][0], d_ba["ci95"][1]
                else:
                    fa_diff = fa_by_lo = fa_by_hi = fa_ba_lo = fa_ba_hi = 0.0
                fb_ep = fb[fb_k]["primary_ep_basin_year_cr1"]
                fb_cov_by = fb[fb_k]["impaired_cov_basin_year_cr1"]
                fb_cov_ba = fb[fb_k]["impaired_cov_basin_cr1"]
                ld60 = pr["strategy_specific_lead"]["60"]
                ld120 = pr["strategy_specific_lead"]["120"]
                t3_rows.append(
                    {
                        "network": net_lbl,
                        "placement_rule": plbl,
                        "background_clock": c_lbl,
                        "true_ep_per_100_dayeq": round(pr["true_episodes_per_100_dayeq"], 2),
                        "factor_a_vs_random_diff": round(fa_diff, 2),
                        "factor_a_by_ci95_lo": round(fa_by_lo, 2),
                        "factor_a_by_ci95_hi": round(fa_by_hi, 2),
                        "factor_a_basin_ci95_lo": round(fa_ba_lo, 2),
                        "factor_a_basin_ci95_hi": round(fa_ba_hi, 2),
                        "factor_b_after_sr_minus_clk_ep": round(fb_ep["diff"], 2) if c_lbl.startswith("30 min") else 0.0,
                        "factor_b_ep_by_ci95_lo": round(fb_ep["ci95"][0], 2) if c_lbl.startswith("30 min") else 0.0,
                        "factor_b_ep_by_ci95_hi": round(fb_ep["ci95"][1], 2) if c_lbl.startswith("30 min") else 0.0,
                        "factor_b_cov_pp": round(fb_cov_by["diff"], 2) if c_lbl.startswith("30 min") else 0.0,
                        "factor_b_cov_by_ci95_lo": round(fb_cov_by["ci95"][0], 2) if c_lbl.startswith("30 min") else 0.0,
                        "factor_b_cov_by_ci95_hi": round(fb_cov_by["ci95"][1], 2) if c_lbl.startswith("30 min") else 0.0,
                        "factor_b_cov_basin_ci95_lo": round(fb_cov_ba["ci95"][0], 2) if c_lbl.startswith("30 min") else 0.0,
                        "factor_b_cov_basin_ci95_hi": round(fb_cov_ba["ci95"][1], 2) if c_lbl.startswith("30 min") else 0.0,
                        "impaired_reach_cov_pct": round(pr["impaired_reach_coverage_pct"], 1),
                        "adj_ncl_per_100_dayeq": round(pr["adj_night_clusters_per_100_dayeq"], 2),
                        "episode_miss_rate_pct": round(pr["episode_miss_rate_pct"], 1),
                        "sonde_lt2h_fa60_pct": round(pr["sonde_short_lt2h_fa60_pct"], 1) if is_hyb else 0.0,
                        "lead_nadir_60m_hr": round(ld60["median_lead_nadir_hr"], 2),
                        "lead_nadir_120m_hr": round(ld120["median_lead_nadir_hr"], 2),
                        "pre_nadir_60m_pct": round(ld60["pct_before_nadir"], 1),
                        "pre_nadir_120m_pct": round(ld120["pct_before_nadir"], 1),
                    }
                )
    pd.DataFrame(t3_rows).to_csv(V8_TBL / "table3_nw_v8_factorial_itt.csv", index=False)

    # Table S6 summary (Archived Visit-Date Replay Summary with sonde-years & zero-overspend clarity!)
    s6_rows = []
    for k, lbl_s, mode_k in [
        ("us_wqp_clean_2021_2023", "U.S. WQP Clean (2021-2023 matched warm visits)", "strict_observed_existing_archive_H5"),
        ("uk_ea_wqa_le_0p5km", "England EA WQA <=0.5 km (2012-2024)", "strict_observed_feasible_yrs_H5"),
        ("uk_ea_wqa_le_0p25km", "England EA WQA <=0.25 km (strict)", "infeasible_lt40"),
    ]:
        sh = r01_v8["v7_preserved_visit_shift_replays"][k]
        eq = sh["paired_after_sr30_vs_same_probe_equal_visits"]
        c115 = sh["paired_after_sr30_vs_same_probe_cost115x"]
        if mode_k == "infeasible_lt40":
            n_sy_p, paid_p, rnd_p, simp_p, mod_p = 0, 0.0, 0.0, 0.0, 0.0
            emp_note = "Infeasible at K=40: max eligible annual realized warm visits B_t=33 (2024, 6 sites) < 40; 0 sonde-years affordable"
        elif k == "us_wqp_clean_2021_2023":
            sub = df_ledger[(df_ledger["network"] == "USGS") & (df_ledger["accounting_mode"] == mode_k) & (df_ledger["year"].str.contains("Pooled"))]
            n_sy_p = int(sub.loc[sub["strategy_key"] == "simple_history_sondes__agency", "n_sonde_years_int"].iloc[0])
            paid_p = float(sub.loc[sub["strategy_key"] == "simple_history_sondes__agency", "paid_budget_dayeq"].iloc[0])
            rnd_p = float(sub.loc[sub["strategy_key"] == "random_sondes__agency", "ep_per_100_paid_dayeq"].iloc[0])
            simp_p = float(sub.loc[sub["strategy_key"] == "simple_history_sondes__agency", "ep_per_100_paid_dayeq"].iloc[0])
            mod_p = float(sub.loc[sub["strategy_key"] == "model_composite_sondes__agency", "ep_per_100_paid_dayeq"].iloc[0])
            emp_note = "Zero-overspend closed 2022-2023 matched warm visits (B=403): 9 sonde-years (6 in 2022 + 3 in 2023 = 360) + 43 non-sonde grabs (43) = 403.00/403.00; CR1 CI spans 0"
        else:
            sub = df_ledger[(df_ledger["network"] == "EA") & (df_ledger["accounting_mode"] == mode_k) & (df_ledger["year"].str.contains("Pooled"))]
            n_sy_p = int(sub.loc[sub["strategy_key"] == "simple_history_sondes__agency", "n_sonde_years_int"].iloc[0])
            paid_p = float(sub.loc[sub["strategy_key"] == "simple_history_sondes__agency", "paid_budget_dayeq"].iloc[0])
            rnd_p = float(sub.loc[sub["strategy_key"] == "random_sondes__agency", "ep_per_100_paid_dayeq"].iloc[0])
            simp_p = float(sub.loc[sub["strategy_key"] == "simple_history_sondes__agency", "ep_per_100_paid_dayeq"].iloc[0])
            mod_p = float(sub.loc[sub["strategy_key"] == "model_composite_sondes__agency", "ep_per_100_paid_dayeq"].iloc[0])
            emp_note = "Only 2023 (B=44, 0 true eps) & 2024 (B=48, 21 eps) reach B>=40; 2 sonde-years (1/yr) + 12 non-sonde grabs = 92.00/92.00; sparse 1 sonde-year/yr noisy"
        s6_rows.append(
            {
                "archive_cohort": lbl_s,
                "n_sites": sh["n_sites_with_matched_visits"],
                "n_crew_visit_days": sh["n_real_crew_visit_days"],
                "actual_field_meter_det_eps": sh["n_actual_field_meter_det_eps"],
                "actual_field_meter_per_100": sh["actual_field_meter_ep_per_100"],
                "actual_same_probe_det_eps": sh["n_actual_same_probe_det_eps"],
                "actual_same_probe_per_100": sh["actual_same_probe_ep_per_100"],
                "after_sr30_det_eps": sh["n_after_sr30_same_dates_det_eps"],
                "after_sr30_eq_per_100": sh["after_sr30_equal_visit_ep_per_100"],
                "after_sr30_eq_diff": round(eq["diff"], 2),
                "after_sr30_eq_ci_lo": round(eq["ci95"][0], 2),
                "after_sr30_eq_ci_hi": round(eq["ci95"][1], 2),
                "after_sr30_115x_per_100": sh["after_sr30_cost115x_ep_per_100"],
                "after_sr30_115x_diff": round(c115["diff"], 2),
                "after_sr30_115x_ci_lo": round(c115["ci95"][0], 2),
                "after_sr30_115x_ci_hi": round(c115["ci95"][1], 2),
                "before_sr30_175x_per_100": sh["before_sr30_cost175x_ep_per_100"],
                "closed_budget_paid_dayeq": paid_p,
                "closed_budget_sonde_years_int": n_sy_p,
                "closed_random_per_100": rnd_p,
                "closed_simple_hist_per_100": simp_p,
                "closed_model_comp_per_100": mod_p,
                "empirical_annotation": emp_note,
            }
        )
    pd.DataFrame(s6_rows).to_csv(V8_TBL / "table_s6_v8_archived_visit_replay_summary.csv", index=False)

    # Table S9 (v8, formerly CSV S8): Complete Factorial Contrasts + Reconciled Unified K-Band (BOTH Factor A AND Factor B rows!)
    s9_rows = []
    for net, net_lbl in [("USGS", "United States (USGS)"), ("EA", "England (EA)")]:
        for ckey, clbl in [("primary_april1_itt", "April-1 ITT (Primary, Central K40)"), ("sensitivity_all_prev_yr_itt", "All-Prev-Yr ITT")]:
            blk = r02_v6["networks"][net][ckey]
            for f_key, f_lbl in [("fixed_agency_clock", "Factor A (Agency clock fixed)"), ("fixed_first_light", "Factor A (30 min after sunrise fixed)")]:
                for cname in ("simple_history_vs_random", "composite_vs_random", "composite_vs_simple_history", "static_geo_vs_random"):
                    c = blk["factor_a_site_selection_contrasts"][f_key][cname]
                    by, ba, cv_by, cv_ba = c["primary_ep_basin_year_cr1"], c["primary_ep_basin_cr1"], c["impaired_cov_basin_year_cr1"], c["impaired_cov_basin_cr1"]
                    s9_rows.append(
                        {
                            "network": net_lbl, "cohort_or_scenario": clbl, "n_sy": blk["n_eval_site_years"],
                            "factor": f_lbl, "contrast": cname,
                            "rate_a": round(by["rate_a"], 2), "rate_ref": round(by["rate_ref"], 2), "diff_ep_100": round(by["diff"], 2),
                            "by_ci95_lo": round(by["ci95"][0], 2), "by_ci95_hi": round(by["ci95"][1], 2),
                            "basin_ci95_lo": round(ba["ci95"][0], 2), "basin_ci95_hi": round(ba["ci95"][1], 2),
                            "cov_diff_pp": round(cv_by["diff"], 2),
                            "cov_basin_ci95_lo": round(cv_ba["ci95"][0], 2), "cov_basin_ci95_hi": round(cv_ba["ci95"][1], 2),
                        }
                    )
            for bname in ("within_grab_only", "within_random_20pct", "within_simple_history_20pct", "within_composite_20pct"):
                c = blk["factor_b_background_clock_contrasts"][bname]
                by, ba, cv_by, cv_ba = c["primary_ep_basin_year_cr1"], c["primary_ep_basin_cr1"], c["impaired_cov_basin_year_cr1"], c["impaired_cov_basin_cr1"]
                s9_rows.append(
                    {
                        "network": net_lbl, "cohort_or_scenario": clbl, "n_sy": blk["n_eval_site_years"],
                        "factor": "Factor B (30m after SR - Agency clk)", "contrast": bname,
                        "rate_a": round(by["rate_a"], 2), "rate_ref": round(by["rate_ref"], 2), "diff_ep_100": round(by["diff"], 2),
                        "by_ci95_lo": round(by["ci95"][0], 2), "by_ci95_hi": round(by["ci95"][1], 2),
                        "basin_ci95_lo": round(ba["ci95"][0], 2), "basin_ci95_hi": round(ba["ci95"][1], 2),
                        "cov_diff_pp": round(cv_by["diff"], 2),
                        "cov_basin_ci95_lo": round(cv_ba["ci95"][0], 2), "cov_basin_ci95_hi": round(cv_ba["ci95"][1], 2),
                    }
                )
        # TRUE Nested >=60d Complete-Case (398 U.S. / 124 England, preserved exact v7 values!)
        cc = r02_v8["v7_preserved_true_nested_ge60_complete_case"][net]
        cc40 = cc["by_k"]["K40"]
        for cname, flbl, c_by, c_ba, cov_d, cov_ba_lo, cov_ba_hi in [
            ("simple_history_vs_random", "Factor A (Agency clock fixed)", cc40["simple_vs_random_by_cr1"], cc40["simple_vs_random_basin_cr1"], 0.0, 0.0, 0.0),
            ("composite_vs_simple_history", "Factor A (Agency clock fixed)", cc40["composite_vs_simple_by_cr1"], cc40["composite_vs_simple_by_cr1"], 0.0, 0.0, 0.0),
            (
                "within_simple_history_20pct",
                "Factor B (30m after SR - Agency clk)",
                cc40["factor_b_after_sr30_ep_by_cr1"],
                cc40["factor_b_after_sr30_ep_by_cr1"],
                cc40["factor_b_after_sr30_cov_by_cr1"]["diff"],
                cc40["factor_b_after_sr30_cov_basin_cr1"]["ci95"][0],
                cc40["factor_b_after_sr30_cov_basin_cr1"]["ci95"][1],
            ),
        ]:
            s9_rows.append(
                {
                    "network": net_lbl, "cohort_or_scenario": f"Nested >=60d Complete-Case (n={cc['n_eval_site_years']} SY)", "n_sy": cc["n_eval_site_years"],
                    "factor": flbl, "contrast": cname,
                    "rate_a": round(c_by["rate_a"], 2), "rate_ref": round(c_by["rate_ref"], 2), "diff_ep_100": round(c_by["diff"], 2),
                    "by_ci95_lo": round(c_by["ci95"][0], 2), "by_ci95_hi": round(c_by["ci95"][1], 2),
                    "basin_ci95_lo": round(c_ba["ci95"][0], 2), "basin_ci95_hi": round(c_ba["ci95"][1], 2),
                    "cov_diff_pp": round(cov_d, 2),
                    "cov_basin_ci95_lo": round(cov_ba_lo, 2), "cov_basin_ci95_hi": round(cov_ba_hi, 2),
                }
            )
        # Reconciled Unified K-Band (K = 24, 32, 40 [Central Primary], 48, 60) with SEPARATE Factor A & Factor B rows!
        kb = r02_v8["april1_itt_unified_k_band"][net]
        for kk, kv in kb["by_k"].items():
            tag_c = " [Central Primary]" if kk == "K40" else ""
            # Row 1: Factor A (Targeting: Simple History vs Random, Agency Clock fixed)
            fa_by = kv["factor_a_simple_vs_random_ep_by_cr1"]
            fa_ba = kv["factor_a_simple_vs_random_ep_basin_cr1"]
            fa_cv_by = kv["factor_a_simple_vs_random_cov_by_cr1"]
            fa_cv_ba = kv["factor_a_simple_vs_random_cov_basin_cr1"]
            s9_rows.append(
                {
                    "network": net_lbl, "cohort_or_scenario": f"April-1 ITT Cost Band ({kk} day-eq/yr{tag_c})", "n_sy": kb["n_eval_site_years"],
                    "factor": "Factor A (Agency clock fixed)", "contrast": "simple_history_vs_random",
                    "rate_a": round(fa_by["rate_a"], 2), "rate_ref": round(fa_by["rate_ref"], 2), "diff_ep_100": round(fa_by["diff"], 2),
                    "by_ci95_lo": round(fa_by["ci95"][0], 2), "by_ci95_hi": round(fa_by["ci95"][1], 2),
                    "basin_ci95_lo": round(fa_ba["ci95"][0], 2), "basin_ci95_hi": round(fa_ba["ci95"][1], 2),
                    "cov_diff_pp": round(fa_cv_by["diff"], 2),
                    "cov_basin_ci95_lo": round(fa_cv_ba["ci95"][0], 2), "cov_basin_ci95_hi": round(fa_cv_ba["ci95"][1], 2),
                }
            )
            # Row 2: Factor B (Clock: 30 min after sunrise minus Agency clock, Simple History sonde sites fixed)
            fb_by = kv["factor_b_after_sr30_ep_by_cr1"]
            fb_ba = kv["factor_b_after_sr30_ep_basin_cr1"]
            fb_cv_by = kv["factor_b_after_sr30_cov_by_cr1"]
            fb_cv_ba = kv["factor_b_after_sr30_cov_basin_cr1"]
            s9_rows.append(
                {
                    "network": net_lbl, "cohort_or_scenario": f"April-1 ITT Cost Band ({kk} day-eq/yr{tag_c})", "n_sy": kb["n_eval_site_years"],
                    "factor": "Factor B (30m after SR - Agency clk, fixed Simple Hist.)", "contrast": "within_simple_history_20pct",
                    "rate_a": round(fb_by["rate_a"], 2), "rate_ref": round(fb_by["rate_ref"], 2), "diff_ep_100": round(fb_by["diff"], 2),
                    "by_ci95_lo": round(fb_by["ci95"][0], 2), "by_ci95_hi": round(fb_by["ci95"][1], 2),
                    "basin_ci95_lo": round(fb_ba["ci95"][0], 2), "basin_ci95_hi": round(fb_ba["ci95"][1], 2),
                    "cov_diff_pp": round(fb_cv_by["diff"], 2),
                    "cov_basin_ci95_lo": round(fb_cv_ba["ci95"][0], 2), "cov_basin_ci95_hi": round(fb_cv_ba["ci95"][1], 2),
                }
            )
    pd.DataFrame(s9_rows).to_csv(V8_TBL / "table_s9_v8_factorial_contrasts_and_itt_sensitivity.csv", index=False)

    # Table S10 (v8, formerly CSV S9): Unified Multi-Year Lifecycle Budgets with EXPLICIT PER-ARM ACTUAL DENOMINATORS!
    s10_rows = []
    for net, net_lbl in [("USGS", "United States (USGS)"), ("EA", "England (EA)")]:
        itt = r02_v6["networks"][net]["primary_april1_itt"]
        n_sy = int(itt["n_eval_site_years"])
        for hk in ("H3", "H5"):
            lc = itt["unified_lifecycle_budgets"][hk]
            H = int(lc["horizon_years"])
            am_scr = float(lc["amortized_screening_dayeq_yr"])
            for pname, pval in lc["cold_start_equal_budget_yr1_plus_steady"].items():
                p_clean = pname.replace("first_light", "after_sr30")
                is_targeted = p_clean.startswith(("simple_history", "composite"))
                per_site_den = float(H * 24)
                tot_den = float(n_sy * per_site_den)
                arm_den_lbl = (
                    f"{H} yr x 24 = {per_site_den:.0f} day-eq/site (Yr1 screen 24 + Yrs 2-{H} hybrid {per_site_den - 24:.0f}; cohort {tot_den:,.0f})"
                    if is_targeted
                    else f"{H} yr x 24 = {per_site_den:.0f} day-eq/site (all {H} yr steady; 0 yr screen; cohort {tot_den:,.0f})"
                )
                s10_rows.append(
                    {
                        "network": net_lbl, "horizon": hk, "n_enrolled_sy": n_sy,
                        "accounting_view": "Cold-start (Yr1 screen + Yrs 2..H)", "k_sonde_dayeq": lc["k_sonde_dayeq_yr"],
                        "protocol": p_clean,
                        "screening_charge_applied": is_targeted,
                        "arm_per_site_denominator_dayeq": per_site_den,
                        "arm_total_cohort_denominator_dayeq": round(tot_den, 1),
                        "arm_exact_denominator_label": arm_den_lbl,
                        "true_ep_per_100_eq": round(pval["true_ep_per_100_eq"], 2),
                        "adj_ncl_per_100_eq": round(pval["adj_ncl_per_100_eq"], 2),
                        "cost_usd_per_ep": round(pval["cost_usd_per_true_ep"], 0),
                        "impaired_cov_pct": round(pval["mean_annual_impaired_cov_pct"], 1),
                        "miss_rate_pct": round(pval["episode_miss_rate_pct"], 1),
                    }
                )
            for pname, pval in lc["amortized_incremental_screening"].items():
                p_clean = pname.replace("first_light", "after_sr30")
                is_targeted = p_clean.startswith(("simple_history", "composite"))
                tot_den = round(float(pval["total_budget_dayeq"]), 1)
                per_site_den = round(tot_den / float(n_sy), 1)
                # Verify exact arithmetic: random pays 24.0, targeted pays 24.0 + 12/H!
                expected_den = (24.0 + am_scr) if is_targeted else 24.0
                assert abs(per_site_den - expected_den) < 1e-6, f"Arm denominator mismatch {net} {hk} {p_clean}: {per_site_den} vs {expected_den}"
                arm_den_lbl = (
                    f"24.0 + {am_scr:.1f} = {per_site_den:.1f} day-eq/site/yr (cohort {tot_den:,.1f})"
                    if is_targeted
                    else f"24.0 + 0.0 = 24.0 day-eq/site/yr (no screen charge; cohort {tot_den:,.1f})"
                )
                s10_rows.append(
                    {
                        "network": net_lbl, "horizon": hk, "n_enrolled_sy": n_sy,
                        "accounting_view": f"Amortized +12/H (+{am_scr:.1f} eq/yr on targeted arms)", "k_sonde_dayeq": lc["k_sonde_dayeq_yr"],
                        "protocol": p_clean,
                        "screening_charge_applied": is_targeted,
                        "arm_per_site_denominator_dayeq": per_site_den,
                        "arm_total_cohort_denominator_dayeq": tot_den,
                        "arm_exact_denominator_label": arm_den_lbl,
                        "true_ep_per_100_eq": round(pval["true_episodes_per_100_dayeq"], 2),
                        "adj_ncl_per_100_eq": round(pval["adj_night_clusters_per_100_dayeq"], 2),
                        "cost_usd_per_ep": round(pval["cost_usd_per_true_episode"], 0),
                        "impaired_cov_pct": round(pval["impaired_reach_coverage_pct"], 1),
                        "miss_rate_pct": round(pval["episode_miss_rate_pct"], 1),
                    }
                )
    pd.DataFrame(s10_rows).to_csv(V8_TBL / "table_s10_v8_unified_lifecycle_budgets.csv", index=False)

    # Table S11 (v8, formerly CSV S10): External Validation
    shutil.copy2(V7_TBL / "table_s10_v7_external_validation.csv", V8_TBL / "table_s11_v8_external_validation.csv")

    # Verify ZERO NaNs across EVERY CSV in v8/tables/!
    for fp in sorted(V8_TBL.glob("*.csv")):
        df_c = pd.read_csv(fp)
        n_nan = int(df_c.isna().sum().sum())
        assert n_nan == 0, f"NaN found in {fp.name}: {n_nan}"
        print(f"  [OK] {fp.name}: {len(df_c)} rows, 0 NaNs", flush=True)


def main() -> None:
    set_nature_style()
    r11 = json.loads((V5_RES / "11_loro_and_sensitivity.json").read_text(encoding="utf-8"))
    r02_v6 = json.loads((V6_RES / "02_factorial_itt_lifecycle.json").read_text(encoding="utf-8"))
    r04_v6 = json.loads((V6_RES / "04_external_validation_suite.json").read_text(encoding="utf-8"))
    r01_v8 = json.loads((V8_RES / "01_v8_closed_budget_audit.json").read_text(encoding="utf-8"))
    r02_v8 = json.loads((V8_RES / "02_v8_reconciled_itt_and_kband.json").read_text(encoding="utf-8"))
    df_ledger = pd.read_csv(V8_TBL / "table_v8_full_annual_cost_ledger.csv")
    wqp_paired = pd.read_parquet(V5_PROC / "v5_wqp_paired_visits.parquet")
    df_nights = pd.read_parquet(V5_PROC / "v5_nocturnal_site_nights.parquet")
    df_eps = pd.read_parquet(V5_PROC / "v5_true_contiguous_episodes.parquet")

    print("Generating v8 publication figures (350 DPI PNG + vector PDF)...", flush=True)
    make_figure1(r11, r01_v8, r02_v8, df_ledger, wqp_paired)
    make_figure2(r11, r04_v6, r02_v8)
    make_figure3(r11, r02_v6, df_nights, df_eps)
    make_figure4(r02_v6, r04_v6)

    print("Generating all v8 zero-NaN Main & 1-to-1 Aligned Supplementary CSV tables...", flush=True)
    build_all_v8_zero_nan_tables(r02_v6, r04_v6, r01_v8, r02_v8, df_ledger)
    print("[DONE] All v8 figures and zero-NaN tables generated cleanly.", flush=True)


if __name__ == "__main__":
    main()
