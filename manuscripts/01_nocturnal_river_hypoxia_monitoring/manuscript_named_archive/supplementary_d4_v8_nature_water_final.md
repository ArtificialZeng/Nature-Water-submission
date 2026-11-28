# Supplementary Information: Equal-budget monitoring protocols for nocturnal river hypoxia across U.S. and English networks

**Zijian Zeng**  
Institute of Computer Science and Digital Innovation, UCSI University, Kuala Lumpur, 56000, MALAYSIA  
zijianzeng@foxmail.com; 1002266693@ucsiuniversity.edu.my

---

## Contents (Strictly Unique Sequential Tables S1–S12 & Figures S1–S4)

- **Supplementary Note 1:** Station Coverage Attrition and Metadata-Audited WQP Co-Location (**Tables S1–S3**)
- **Supplementary Note 2:** Complete 22-Pair Dual-Sonde Exclusion Funnel, Point-Classification vs. Night-Level LORO False Alarms (**Tables S4–S5**)
- **Supplementary Note 3:** Auditable Zero-Overspend Closed-Budget Annual Cost Ledger & Operational Allocation Rules (**Table S6**)
- **Supplementary Note 4:** Three-Population Duration Bounds and Confirmation-Delay Trade-Offs (**Table S7**)
- **Supplementary Note 5:** Year-by-Year Observation-Window Cutoff Schedule and April-1 ITT Reconciliation (**Table S8**)
- **Supplementary Note 6:** Complete 4 × 2 Factorial Contrasts, Nested ≥60-day Complete-Case, and Reconciled Unified Sonde-Cost Sensitivity Band (**Table S9**)
- **Supplementary Note 7:** Standardized Multi-Year Lifecycle Scenarios (`H = 3` and `H = 5` Years) with Explicit Per-Arm Denominators (**Table S10**)
- **Supplementary Note 8:** Retrospective 2025–2026 Seasons and 90 Non-Overlapping USGS Reaches (**Table S11**)
- **Supplementary Note 9:** Archived Continental Daily-Extremes Thermal Decoupling Context (**Table S12**, **Figures S1–S4**)
- **Supplementary Note 10:** Self-Contained Reviewer Reproducibility Package (`reviewer_reproducibility_package/`)

---

## Supplementary Note 1. Station Coverage Attrition and Metadata-Audited WQP Co-Location

Full station-level UTC coverage across the screened design sample (139 U.S. USGS and 65 English EA river stations) is archived in `tables/table_s1_v8_station_coverage_attrition.csv` (summarized in Table S1). Table S2 stratifies retention by native sampling interval and calendar month, and Table S3 reports co-located daytime WQP discrete field-meter vs. continuous sonde agreement (noting 0 pre-dawn pairs inside 4–6 mg L$^{-1}$).

**Table S1. Network-level summary of station-level UTC warm-season coverage (`tables/table_s1_v8_station_coverage_attrition.csv`).**

| Network | Stations | Candidate nights | Matched nights | Median entry % | Min entry % | Max entry % |
| --- | --- | --- | --- | --- | --- | --- |
| EA | 65 | 33612 | 27635 | 95.7 | 32.4 | 99.5 |
| USGS | 139 | 93538 | 87785 | 96.8 | 50.3 | 99.7 |

**Table S2. Warm-season site-night coverage and attrition by network, native sampling interval, and month (`tables/table_s2_v8_coverage_by_cadence_month.csv`).**

| Network | Stratum type | Stratum | Sites | Candidate | Matched | Entry % | Gap fail | Target fail |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| United States (USGS) | Overall | All warm-season | 139 | 93538 | 87785 | 93.85 | 4523 | 1230 |
| United States (USGS) | Cadence | 5 min | 4 | 2918 | 2416 | 82.8 | 483 | 19 |
| United States (USGS) | Cadence | 15 min | 115 | 76923 | 72781 | 94.62 | 3164 | 978 |
| United States (USGS) | Cadence | 30 min | 12 | 8286 | 7500 | 90.51 | 648 | 138 |
| United States (USGS) | Cadence | 60 min | 8 | 5411 | 5088 | 94.03 | 228 | 95 |
| United States (USGS) | Month | May | 139 | 15510 | 14658 | 94.51 | 661 | 191 |
| United States (USGS) | Month | June | 139 | 15311 | 14323 | 93.55 | 781 | 207 |
| United States (USGS) | Month | July | 139 | 15721 | 14787 | 94.06 | 755 | 179 |
| United States (USGS) | Month | August | 139 | 15812 | 14836 | 93.83 | 717 | 259 |
| United States (USGS) | Month | September | 139 | 15414 | 14473 | 93.9 | 750 | 191 |
| United States (USGS) | Month | October | 139 | 15770 | 14708 | 93.27 | 859 | 203 |
| England (EA) | Overall | All warm-season | 65 | 33612 | 27635 | 82.22 | 5824 | 153 |
| England (EA) | Cadence | 15 min | 7 | 3870 | 3058 | 79.02 | 780 | 32 |
| England (EA) | Cadence | 30 min | 28 | 13902 | 9318 | 67.03 | 4537 | 47 |
| England (EA) | Cadence | 60 min | 30 | 15840 | 15259 | 96.33 | 507 | 74 |
| England (EA) | Month | May | 65 | 5466 | 4426 | 80.97 | 1015 | 25 |
| England (EA) | Month | June | 65 | 5403 | 4490 | 83.1 | 891 | 22 |
| England (EA) | Month | July | 65 | 5726 | 4771 | 83.32 | 936 | 19 |
| England (EA) | Month | August | 65 | 5754 | 4783 | 83.12 | 942 | 29 |
| England (EA) | Month | September | 65 | 5585 | 4561 | 81.67 | 1001 | 23 |
| England (EA) | Month | October | 65 | 5678 | 4604 | 81.08 | 1039 | 35 |

**Table S3. Metadata-audited WQP co-located discrete field-meter vs. continuous sonde DO agreement (|Δt| ≤ 30 min; daytime only, 0 pre-dawn 4–6 mg L$^{-1}$ pairs; `tables/table_s3_v8_wqp_metadata_audit.csv`).**

| WQP co-located subset | Pairs | Sites | Pearson r | Bias (mg L⁻¹) | MedAE | P90 err | ≤0.20% | <5 Agr% | κ |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Raw IV WQP cache (unfiltered v4 parity) | 1287 | 76 | 0.961 | -0.027 | 0.2 | 0.7 | 66.3 | 98.9 | 0.815 |
| Clean Accepted + Routine + Water (all) | 851 | 59 | 0.967 | -0.011 | 0.1 | 0.6 | 69.3 | 99.1 | 0.857 |
| Clean: same-minute pairs (dt = 0 min) | 482 | 57 | 0.977 | -0.019 | 0.1 | 0.4 | 75.5 | 99.6 | 0.887 |
| Clean: non-zero offset (0 < dt <= 30 min) | 369 | 51 | 0.959 | 0 | 0.2 | 0.7 | 61.2 | 98.4 | 0.841 |
| Clean: strictly non-identical (abs diff > 0) | 626 | 59 | 0.957 | -0.015 | 0.2 | 0.7 | 58.3 | 98.7 | 0.827 |
| Clean: cross-sectional methods only | 718 | 57 | 0.963 | -0.023 | 0.2 | 0.6 | 66.7 | 99 | 0.795 |
| Clean: cross-sectional & non-identical | 568 | 57 | 0.953 | -0.029 | 0.2 | 0.7 | 57.9 | 98.8 | 0.768 |
| Clean: threshold neighborhood (4-6 mg L⁻¹) | 91 | 29 | 0.693 | -0.073 | 0.2 | 0.8 | 61.5 | 91.2 | 0.78 |
| Clean: persistent >=2 h event days | 49 | 17 | 0.921 | -0.143 | 0.2 | 1.02 | 63.3 | 85.7 | 0.717 |

---

## Supplementary Note 2. Complete Dual-Sonde Exclusion Funnel and Point-Classification vs. LORO False Alarms

To prevent outcome-dependent selection bias, Table S4 documents ALL 22 public dual-sonde candidates (6 USGS dual-00300 stations and 16 UK EA pairs $\le 0.5\text{ km}$), their exact hydraulic position from agency metadata, pre-specified physical inclusion criteria (determined strictly BEFORE inspecting DO values), and outcome-dependent agreement filter status ($r \ge 0.70$, $|\text{bias}| \le 0.80\text{ mg L}^{-1}$, MAE $\le 0.80\text{ mg L}^{-1}$). Table S5 keeps two false-alarm definitions strictly distinct: (1) **simultaneous point-classification false alarms** in the top panel ($P(S_1 < 5 \mid S_2 \ge 5)$ and $P(S_2 < 5 \mid S_1 \ge 5)$ across matched timestamp pairs), and (2) **bidirectional cross-instrument LORO nocturnal-label false alarms** in the bottom panel ($P(\text{Probe } S_1\text{ at 30 min before sunrise} < 5 \mid \min_{\text{night}} S_2 \ge 5)$ and symmetrically $S_2 \to S_1$ across full nights).

**Table S4. Complete 22-pair per-probe / per-reach dual-sonde exclusion funnel (`tables/table_s4_v8_dual_sonde_exclusion_funnel.csv`).**

| Network | Pair / Site ID | Hydraulic position | Pre-dawn n | PD 4–6 n | r | Bias | MAE | Pre-spec phys. | Outcome filter |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| U.S. (USGS Dual-00300) | 01389005 | Same-depth horizontal cross-section (river intakes/banks) | 1082 | 581 | 0.775 | -0.706 | 0.78 | True | True |
| U.S. (USGS Dual-00300) | 02304517 | Vertical TOP vs BOTTOM (depth-stratified column) | 4358 | 2529 | 0.658 | 0.952 | 1.053 | False | False |
| U.S. (USGS Dual-00300) | 01576003 | Same-depth horizontal cross-section (river intakes/banks) | 4251 | 0 | 0.846 | -0.048 | 0.499 | True | True |
| U.S. (USGS Dual-00300) | 0208114150 | Vertical TOP vs BOTTOM (depth-stratified column) | 4279 | 2065 | 0.641 | 0.646 | 0.667 | False | False |
| U.S. (USGS Dual-00300) | 302309081333001 | Vertical TOP vs BOTTOM (tidal estuary bridge) | 261 | 177 | 0.977 | 0.095 | 0.106 | False | False |
| U.S. (USGS Dual-00300) | 11336600 | Vertical upper vs lower-4ft-from-bed (tidal canal) | 2943 | 0 | 0.502 | 0.439 | 0.459 | False | False |
| England (UK EA Dual <=0.5 km) | E06152A_vs_E16019A | Upstream vs Downstream of consented effluent discharge | 10721 | 0 | 0.694 | 0.336 | 0.457 | False | False |
| England (UK EA Dual <=0.5 km) | E14107A_vs_E01318A | Spring source vs drainage dyke (different waterbodies) | 599 | 208 | 0.492 | -1.232 | 2.184 | False | False |
| England (UK EA Dual <=0.5 km) | E10008A_vs_E13121A | Same-river Upstream vs Downstream (dist=0.483 km) | 724 | 0 | 0.741 | 0.343 | 0.438 | True | True |
| England (UK EA Dual <=0.5 km) | E04270A_vs_E16096A | Same-river Upstream vs Downstream (dist=0.312 km) | 584 | 55 | 0.657 | -2.465 | 2.734 | True | False |
| England (UK EA Dual <=0.5 km) | E02767A_vs_E08388A | Two distinct named tributaries/brooks (<=0.15 km) | 675 | 0 | 0.887 | -0.01 | 0.285 | False | True |
| England (UK EA Dual <=0.5 km) | E08380A_vs_E03590A | Same-river Upstream vs Downstream (dist=0.304 km) | 300 | 37 | 0.671 | -0.181 | 1.354 | True | False |
| England (UK EA Dual <=0.5 km) | E01798B_vs_E01798A | Vertical DEPTH vs SURFACE (0.0 km) | 873 | 270 | 0.406 | -1.801 | 1.874 | False | False |
| England (UK EA Dual <=0.5 km) | E06208A_vs_E04258A | Upstream/Downstream of Boathouse Sluice / Martin Mere | 735 | 225 | 0.744 | 0.151 | 2.083 | False | False |
| England (UK EA Dual <=0.5 km) | E03717A_vs_E03584A | Two distinct named tributaries/brooks (<=0.15 km) | 92 | 0 | 0.906 | 0.576 | 0.576 | False | True |
| England (UK EA Dual <=0.5 km) | E02797A_vs_E03662A | Same-river Upstream vs Downstream (dist=0.011 km) | 75 | 0 | 0.673 | 1.208 | 1.209 | True | False |
| England (UK EA Dual <=0.5 km) | E03227A_vs_E12130A | Welney Counterdrain vs Welney Delph (distinct fen channels) | 733 | 160 | 0.282 | 4.132 | 5.25 | False | False |
| England (UK EA Dual <=0.5 km) | E08431A_vs_E02658A | Same-brook US vs DS manhole (0.0 km) | 462 | 0 | 0.966 | -0.113 | 0.151 | True | True |
| England (UK EA Dual <=0.5 km) | E04765A_vs_E01835A | Same-river Upstream vs Downstream (dist=0.283 km) | 286 | 153 | 0.596 | -1.303 | 1.626 | True | False |
| England (UK EA Dual <=0.5 km) | E05244A_vs_E04329A | Upstream vs Downstream of Walleys Quarry landfill | 488 | 1 | 0.788 | 0.048 | 0.304 | False | False |
| England (UK EA Dual <=0.5 km) | E01355A_vs_E07248A | Same-river US vs DS Great Alne Mill (0.159 km) | 118 | 0 | 0.955 | -0.04 | 0.302 | True | True |
| England (UK EA Dual <=0.5 km) | E04066A_vs_E15010A | Welney Counterdrain vs Welney Delph (distinct fen channels) | 735 | 183 | 0.532 | -3.579 | 4.2 | False | False |

**Table S5. Unfiltered, pre-specified physical, and outcome-filtered cross-instrument dual-sonde agreement, simultaneous point-classification false alarms, and two-way night-level LORO (`tables/table_s5_v8_dual_sonde_unfiltered_vs_filtered.csv`).**

| Network | Filtering tier | Window | Pairs | Reaches | Cluster unit | r | Bias | MAE | <5 Agr% | κ | Pt FA S1|S2≥5% | Pt FA S2|S1≥5% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| U.S. (USGS Dual-00300) | Tier 1: Unfiltered (ALL candidate pairs) | All warm-season simultaneous | 205716 | 6 | reach | 0.875 | 0.423 | 0.686 | 91.9 | 0.739 | 1.6 | 8.22 |
| U.S. (USGS Dual-00300) | Tier 1: Unfiltered (ALL candidate pairs) | Pre-dawn (2 h before sunrise) | 17174 | 6 | reach | 0.89 | 0.376 | 0.585 | 93.1 | 0.794 | 1.89 | 6.78 |
| U.S. (USGS Dual-00300) | Tier 1: Unfiltered (ALL candidate pairs) | Pre-dawn 2 h inside 4-6 mg L⁻¹ | 5352 | 4 | reach | 0.363 | 0.469 | 0.676 | 83.4 | 0.644 | 6.82 | 18.44 |
| U.S. (USGS Dual-00300) | Tier 2: Pre-specified physical/hydraulic metadata only | All warm-season simultaneous | 63832 | 2 | reach | 0.874 | -0.181 | 0.556 | 97.4 | 0.636 | 2.47 | 0.19 |
| U.S. (USGS Dual-00300) | Tier 2: Pre-specified physical/hydraulic metadata only | Pre-dawn (2 h before sunrise) | 5333 | 2 | reach | 0.893 | -0.032 | 0.496 | 96.3 | 0.597 | 3.51 | 0.28 |
| U.S. (USGS Dual-00300) | Tier 2: Pre-specified physical/hydraulic metadata only | Pre-dawn 2 h inside 4-6 mg L⁻¹ | 581 | 1 | calendar_day_single_reach | 0.445 | -0.603 | 0.684 | 71.9 | 0.408 | 32.89 | 4.4 |
| U.S. (USGS Dual-00300) | Tier 3: Outcome-filtered sensitivity (r>=0.70,/bias/<=0.80,MAE<=0.80) | All warm-season simultaneous | 63832 | 2 | reach | 0.874 | -0.181 | 0.556 | 97.4 | 0.636 | 2.47 | 0.19 |
| U.S. (USGS Dual-00300) | Tier 3: Outcome-filtered sensitivity (r>=0.70,/bias/<=0.80,MAE<=0.80) | Pre-dawn (2 h before sunrise) | 5333 | 2 | reach | 0.893 | -0.032 | 0.496 | 96.3 | 0.597 | 3.51 | 0.28 |
| U.S. (USGS Dual-00300) | Tier 3: Outcome-filtered sensitivity (r>=0.70,/bias/<=0.80,MAE<=0.80) | Pre-dawn 2 h inside 4-6 mg L⁻¹ | 581 | 1 | calendar_day_single_reach | 0.445 | -0.603 | 0.684 | 71.9 | 0.408 | 32.89 | 4.4 |
| England (UK EA Dual <=0.5 km) | Tier 1: Unfiltered (ALL candidate pairs) | All warm-season simultaneous | 218310 | 16 | reach | 0.641 | 0.014 | 1.083 | 90.6 | 0.592 | 7.18 | 3.56 |
| England (UK EA Dual <=0.5 km) | Tier 1: Unfiltered (ALL candidate pairs) | Pre-dawn (2 h before sunrise) | 18200 | 16 | reach | 0.688 | 0.031 | 1.025 | 90.4 | 0.645 | 7.05 | 4.29 |
| England (UK EA Dual <=0.5 km) | Tier 1: Unfiltered (ALL candidate pairs) | Pre-dawn 2 h inside 4-6 mg L⁻¹ | 1292 | 9 | reach | 0.125 | -0.647 | 1.726 | 62.8 | 0.255 | 37.59 | 33.49 |
| England (UK EA Dual <=0.5 km) | Tier 2: Pre-specified physical/hydraulic metadata only | All warm-season simultaneous | 30728 | 7 | reach | 0.788 | -0.62 | 1.164 | 89.3 | 0.724 | 11.34 | 2.85 |
| England (UK EA Dual <=0.5 km) | Tier 2: Pre-specified physical/hydraulic metadata only | Pre-dawn (2 h before sunrise) | 2549 | 7 | reach | 0.806 | -0.529 | 1.057 | 91.1 | 0.802 | 10.13 | 3.09 |
| England (UK EA Dual <=0.5 km) | Tier 2: Pre-specified physical/hydraulic metadata only | Pre-dawn 2 h inside 4-6 mg L⁻¹ | 245 | 3 | reach | 0.116 | -0.99 | 1.74 | 64.9 | 0.29 | 41.07 | 37.74 |
| England (UK EA Dual <=0.5 km) | Tier 3: Outcome-filtered sensitivity (r>=0.70,/bias/<=0.80,MAE<=0.80) | All warm-season simultaneous | 25082 | 5 | reach | 0.792 | 0.114 | 0.323 | 99.9 | 0 | 0 | 0.15 |
| England (UK EA Dual <=0.5 km) | Tier 3: Outcome-filtered sensitivity (r>=0.70,/bias/<=0.80,MAE<=0.80) | Pre-dawn (2 h before sunrise) | 2071 | 5 | reach | 0.766 | 0.114 | 0.332 | 99.9 | 0 | 0 | 0.14 |

*Two-way cross-instrument night-level LORO (Probe S1 single pre-dawn reading vs. independent Probe S2 entire nocturnal minimum, and symmetrically S2→S1; night-level LORO FA differs by definition from simultaneous point-classification FA above):*

| Network & Tier | Reaches | Direction | Nights (<5 truth) | 14:30 recall | +30m SR recall | −30m SR recall | Gain −30m vs 14:30 [95% CI] | Night-level LORO −30m FA |
|---|---:|---|---:|---:|---:|---:|---|---:|
| U.S. USGS (Tier 1: Unfiltered) | 6 | S1→S2 (reach) | 2594 (674) | 48.4% | 68.2% | 66.9% | +18.55 [+13.41, +23.68] | 4.58% |
| U.S. USGS (Tier 1: Unfiltered) | 6 | S2→S1 (reach) | 2594 (676) | 65.1% | 76.2% | 75.9% | +10.80 [+5.68, +15.92] | 2.97% |
| U.S. USGS (Tier 2: Pre-spec physical) | 2 | S1→S2 (calendar day single reach) | 1044 (96) | 62.5% | 87.5% | 86.5% | +23.96 [+14.46, +33.45] | 8.86% |
| U.S. USGS (Tier 2: Pre-spec physical) | 2 | S2→S1 (calendar day single reach) | 1044 (177) | 30.5% | 44.1% | 45.8% | +15.25 [+9.94, +20.57] | 0.81% |
| U.S. USGS (Tier 3: Outcome-filtered) | 2 | S1→S2 (calendar day single reach) | 1044 (96) | 62.5% | 87.5% | 86.5% | +23.96 [+14.46, +33.45] | 8.86% |
| U.S. USGS (Tier 3: Outcome-filtered) | 2 | S2→S1 (calendar day single reach) | 1044 (177) | 30.5% | 44.1% | 45.8% | +15.25 [+9.94, +20.57] | 0.81% |
| England EA (Tier 1: Unfiltered) | 16 | S1→S2 (reach) | 3364 (900) | 50.0% | 78.7% | 78.4% | +28.44 [+7.53, +49.36] | 10.71% |
| England EA (Tier 1: Unfiltered) | 16 | S2→S1 (reach) | 3364 (1034) | 35.5% | 66.2% | 66.0% | +30.46 [+12.00, +48.92] | 5.71% |
| England EA (Tier 2: Pre-spec physical) | 7 | S1→S2 (reach) | 1153 (405) | 53.1% | 90.4% | 91.4% | +38.27 [+3.51, +73.04] | 10.96% |
| England EA (Tier 2: Pre-spec physical) | 7 | S2→S1 (reach) | 1153 (476) | 37.4% | 78.4% | 78.8% | +41.39 [+14.04, +68.74] | 1.18% |
| England EA (Tier 3: Outcome-filtered) | 5 | S1→S2 (calendar day single reach) | 741 (0) | 0.0% | 0.0% | 0.0% | n/a (0 hypoxic) | 0.00% |
| England EA (Tier 3: Outcome-filtered) | 5 | S2→S1 (calendar day single reach) | 741 (0) | 0.0% | 0.0% | 0.0% | n/a (0 hypoxic) | 0.00% |

---

## Supplementary Note 3. Auditable Zero-Overspend Closed-Budget Annual Cost Ledger & Operational Allocation Rules

Table S6 summarizes the complete 450-row annual cost ledger (`tables/table_v8_full_annual_cost_ledger.csv`, copied verbatim into `reviewer_reproducibility_package/tables/table_v8_full_annual_cost_ledger.csv`). Every row obeys strict **zero overspend** ($n_{\text{sonde-yr},t} K_{\text{annual}} + \text{startup}_t + n_{\text{grabs},t} u_{\text{grab}} \le B_t$, verified to $10^{-6}$, zero unobserved cool-season extrapolation). We explicitly distinguish **zero overspend** (satisfied on 450/450 rows) from **exact zero remainder** (`Rem. = 0.00` day-eq on `1.00×` integer-visit arms without fractional startup charges, such as `2022`: `6 × 40 + 13 × 1.00 = 253.00/253.00`, `2023`: `3 × 40 + 30 × 1.00 = 150.00/150.00`, Pooled: `9 sonde-years × 40 + 43 × 1.00 = 403.00/403.00`) versus small non-negative **sub-visit integer remainders** (`Rem. = 0.10–1.35` day-eq, strictly `<1` visit cost, on `1.15×` shifted-grab or fractional startup-amortized arms).

**Auditable operational allocation rules (explicitly documented across all 450 ledger rows):**
1. **Scope of `403` and standardized cost parameters:** `403` represents strictly the matched warm-season (May–October) co-located WQP visit records across prior-matched U.S. stations in 2022–2023 (`253` in 2022 + `150` in 2023), out of `747` total matched warm-season visit-days across `59` rivers in 2021–2023. Hardware depreciation (`Cap`), servicing (`Maint`), consumables (`Cons`), and wage-shift multipliers (`1.00×`, `1.15×`, `1.75×`) are standardized scenario parameters anchored to `$200 USD` per daytime-visit-equivalent.
2. **Prior-year WQP candidate eligibility (`N_with_prior` vs. `N_no_prior`) & deterministic tie-breaking:** In 2022, `52` co-located stations had matched warm-season visits (`N_with_prior = 48` [253 visits] enrolled; `N_no_prior = 4` [`08057410`, `14162200`, `393259107194801`, `453004122510301`; 31 visits] excluded under primary `require_prior=True`). In 2023, `37` co-located stations had matched visits (`N_with_prior = 35` [150 visits] enrolled; `N_no_prior = 2` [`04231600`, `06887000`; 12 visits] excluded). Simple History sorts ascending by `(-frac_prior_lt5, min_prior_do, station_id)` and Model Composite sorts descending by `(-P10 - 0.5*mean + 5*frac_lt6, station_id)` (or `-min_do` with 1 prior visit); any zero-prior candidate receives deterministic sentinel rank `(+1.0, +999.0, station_id)` / `-999.0`, strictly below all prior-record stations.
3. **Allocation of the `43` remaining background grabs (`13` in 2022 + `30` in 2023):** After assigning continuous sondes to the top-ranked (or randomly drawn) stations (`6` sonde-years in 2022 + `3` sonde-years in 2023 = `9` sonde-years pooled; note `4 × 40 = 160 > 150` would violate zero overspend in 2023), all remaining background grabs (`43` at `1.00×`; `37` at `1.15×`) are allocated **exclusively to non-sonde stations** (`0` background grabs to sonde-equipped stations), drawn uniformly without replacement from observed non-sonde archived visit-days (200 MC draws for targeted arms; 400 joint draws for random benchmark).
4. **Annual origin and exact arithmetic of the historical `92.80` startup charge (`U.S. +Startup H=5`):** Targeted strategies pay `startup_t = (observed matched Year t-1 visits across Year-t eligible stations) / 5`: in `2022`, `274` matched 2021 visits across the 48 eligible sites yield `274 / 5 = 54.80` day-eq (funding `4` sonde-years [160] + `54.80` startup + `38` non-sonde grabs [38] = `252.80/253.00`, remainder `0.20`); in `2023`, `190` matched 2022 visits across 34 of the 35 eligible sites yield `190 / 5 = 38.00` day-eq (funding `2` sonde-years [80] + `38.00` startup + `32` non-sonde grabs [32] = `150.00/150.00`, remainder `0.00`); pooled `2022–2023` = `54.80 + 38.00 = 92.80` day-eq (`6` sonde-years + `92.80` + `70` grabs = `402.80/403.00`, remainder `0.20`).
5. **England EA WQA $\le 0.25\text{ km}$ empirical infeasibility:** Across all 10 co-located calendar years in England EA WQA <=0.25 km, maximum eligible realized annual visit budget B_t is 33 visits (< K=40 day-eq); therefore funding even 1 sonde-year is strictly infeasible under zero-overspend observed-visit accounting.

**Table S6. Zero-overspend closed-budget annual cost ledger on observed matched warm-season crew visit budgets (excerpt of `tables/table_v8_full_annual_cost_ledger.csv`; all 450 rows satisfy `Paid <= B_t`).**

| Budget view | Year | Strategy | Sites | B_t | Sonde-yr | Cap | Maint | Cons | Start | Grabs | Paid | Rem. | Ep/100 | Cov% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| U.S. Obs. H=5 (K=40) | 2022 | Actual Agency Visits (same-probe replay) | 48 | 253 | 0 | 0 | 0 | 0 | 0 | 253 | 253 | 0 | 1.58 | 17.4 |
| U.S. Obs. H=5 (K=40) | 2022 | Actual Field-Meter Readings (discrete grab) | 48 | 253 | 0 | 0 | 0 | 0 | 0 | 253 | 253 | 0 | 1.58 | 17.4 |
| U.S. Obs. H=5 (K=40) | 2022 | 30 min after sunrise (1.00x equal-visit) | 48 | 253 | 0 | 0 | 0 | 0 | 0 | 253 | 253 | 0 | 4.35 | 39.1 |
| U.S. Obs. H=5 (K=40) | 2022 | 30 min after sunrise (1.15x cost-adjusted) | 48 | 253 | 0 | 0 | 0 | 0 | 0 | 220 | 253 | 0 | 3.81 | 35 |
| U.S. Obs. H=5 (K=40) | 2022 | Random Sondes + Agency Visits | 48 | 253 | 6 | 72 | 108 | 60 | 0 | 13 | 253 | 0 | 25.75 | 13.5 |
| U.S. Obs. H=5 (K=40) | 2022 | Simple History Sondes + Agency Visits | 48 | 253 | 6 | 72 | 108 | 60 | 0 | 13 | 253 | 0 | 117.86 | 22.6 |
| U.S. Obs. H=5 (K=40) | 2022 | Simple History Sondes + 30 min after sunrise (1.15x) | 48 | 253 | 6 | 72 | 108 | 60 | 0 | 11 | 252.65 | 0.35 | 118.05 | 22.8 |
| U.S. Obs. H=5 (K=40) | 2022 | Model Sondes (Composite) + Agency Visits | 48 | 253 | 6 | 72 | 108 | 60 | 0 | 13 | 253 | 0 | 126.59 | 18.5 |
| U.S. Obs. H=5 (K=40) | 2023 | Actual Agency Visits (same-probe replay) | 35 | 150 | 0 | 0 | 0 | 0 | 0 | 150 | 150 | 0 | 4 | 20 |
| U.S. Obs. H=5 (K=40) | 2023 | Actual Field-Meter Readings (discrete grab) | 35 | 150 | 0 | 0 | 0 | 0 | 0 | 150 | 150 | 0 | 2 | 10 |
| U.S. Obs. H=5 (K=40) | 2023 | 30 min after sunrise (1.00x equal-visit) | 35 | 150 | 0 | 0 | 0 | 0 | 0 | 150 | 150 | 0 | 6 | 25 |
| U.S. Obs. H=5 (K=40) | 2023 | 30 min after sunrise (1.15x cost-adjusted) | 35 | 150 | 0 | 0 | 0 | 0 | 0 | 130 | 149.5 | 0.5 | 5.2 | 22.9 |
| U.S. Obs. H=5 (K=40) | 2023 | Random Sondes + Agency Visits | 35 | 150 | 3 | 36 | 54 | 30 | 0 | 30 | 150 | 0 | 32.17 | 14.2 |
| U.S. Obs. H=5 (K=40) | 2023 | Simple History Sondes + Agency Visits | 35 | 150 | 3 | 36 | 54 | 30 | 0 | 30 | 150 | 0 | 125.57 | 16 |
| U.S. Obs. H=5 (K=40) | 2023 | Simple History Sondes + 30 min after sunrise (1.15x) | 35 | 150 | 3 | 36 | 54 | 30 | 0 | 26 | 149.9 | 0.1 | 125.6 | 15.3 |
| U.S. Obs. H=5 (K=40) | 2023 | Model Sondes (Composite) + Agency Visits | 35 | 150 | 3 | 36 | 54 | 30 | 0 | 30 | 150 | 0 | 181.78 | 18.3 |
| U.S. Obs. H=5 (K=40) | 2022-2023 (Pooled) | Actual Agency Visits (same-probe replay) | 83 | 403 | 0 | 0 | 0 | 0 | 0 | 403 | 403 | 0 | 2.48 | 18.6 |
| U.S. Obs. H=5 (K=40) | 2022-2023 (Pooled) | Actual Field-Meter Readings (discrete grab) | 83 | 403 | 0 | 0 | 0 | 0 | 0 | 403 | 403 | 0 | 1.74 | 14 |
| U.S. Obs. H=5 (K=40) | 2022-2023 (Pooled) | 30 min after sunrise (1.00x equal-visit) | 83 | 403 | 0 | 0 | 0 | 0 | 0 | 403 | 403 | 0 | 4.96 | 32.6 |
| U.S. Obs. H=5 (K=40) | 2022-2023 (Pooled) | 30 min after sunrise (1.15x cost-adjusted) | 83 | 403 | 0 | 0 | 0 | 0 | 0 | 350 | 402.5 | 0.5 | 4.33 | 29.3 |
| U.S. Obs. H=5 (K=40) | 2022-2023 (Pooled) | Random Sondes + Agency Visits | 83 | 403 | 9 | 108 | 162 | 90 | 0 | 43 | 403 | 0 | 28.14 | 13.8 |
| U.S. Obs. H=5 (K=40) | 2022-2023 (Pooled) | Simple History Sondes + Agency Visits | 83 | 403 | 9 | 108 | 162 | 90 | 0 | 43 | 403 | 0 | 120.73 | 19.5 |
| U.S. Obs. H=5 (K=40) | 2022-2023 (Pooled) | Simple History Sondes + 30 min after sunrise (1.15x) | 83 | 403 | 9 | 108 | 162 | 90 | 0 | 37 | 402.55 | 0.45 | 120.86 | 19.3 |
| U.S. Obs. H=5 (K=40) | 2022-2023 (Pooled) | Model Sondes (Composite) + Agency Visits | 83 | 403 | 9 | 108 | 162 | 90 | 0 | 43 | 403 | 0 | 147.13 | 18.4 |
| U.S. +Startup H=5 (K=40) | 2022 | Random Sondes + Agency Visits | 48 | 253 | 6 | 72 | 108 | 60 | 0 | 13 | 253 | 0 | 25.75 | 13.5 |
| U.S. +Startup H=5 (K=40) | 2022 | Simple History Sondes + Agency Visits | 48 | 253 | 4 | 48 | 72 | 40 | 54.8 | 38 | 252.8 | 0.2 | 111.42 | 15.9 |
| U.S. +Startup H=5 (K=40) | 2022 | Simple History Sondes + 30 min after sunrise (1.15x) | 48 | 253 | 4 | 48 | 72 | 40 | 54.8 | 33 | 252.75 | 0.25 | 111.61 | 17.7 |
| U.S. +Startup H=5 (K=40) | 2022 | Model Sondes (Composite) + Agency Visits | 48 | 253 | 4 | 48 | 72 | 40 | 54.8 | 38 | 252.8 | 0.2 | 108.63 | 15.7 |
| U.S. +Startup H=5 (K=40) | 2023 | Random Sondes + Agency Visits | 35 | 150 | 3 | 36 | 54 | 30 | 0 | 30 | 150 | 0 | 31.69 | 14.7 |
| U.S. +Startup H=5 (K=40) | 2023 | Simple History Sondes + Agency Visits | 35 | 150 | 2 | 24 | 36 | 20 | 38 | 32 | 150 | 0 | 124.18 | 10.8 |
| U.S. +Startup H=5 (K=40) | 2023 | Simple History Sondes + 30 min after sunrise (1.15x) | 35 | 150 | 2 | 24 | 36 | 20 | 38 | 27 | 149.05 | 0.95 | 125.03 | 10.8 |
| U.S. +Startup H=5 (K=40) | 2023 | Model Sondes (Composite) + Agency Visits | 35 | 150 | 2 | 24 | 36 | 20 | 38 | 32 | 150 | 0 | 136.87 | 15.8 |
| U.S. +Startup H=5 (K=40) | 2022-2023 (Pooled) | Random Sondes + Agency Visits | 83 | 403 | 9 | 108 | 162 | 90 | 0 | 43 | 403 | 0 | 27.97 | 14 |
| U.S. +Startup H=5 (K=40) | 2022-2023 (Pooled) | Simple History Sondes + Agency Visits | 83 | 403 | 6 | 72 | 108 | 60 | 92.8 | 70 | 402.8 | 0.2 | 116.17 | 13.5 |
| U.S. +Startup H=5 (K=40) | 2022-2023 (Pooled) | Simple History Sondes + 30 min after sunrise (1.15x) | 83 | 403 | 6 | 72 | 108 | 60 | 92.8 | 60 | 401.8 | 1.2 | 116.59 | 14.5 |
| U.S. +Startup H=5 (K=40) | 2022-2023 (Pooled) | Model Sondes (Composite) + Agency Visits | 83 | 403 | 6 | 72 | 108 | 60 | 92.8 | 70 | 402.8 | 0.2 | 119.14 | 15.7 |
| U.S. Cold 3yr H=3 (K=48) | 2021 | Actual Agency Visits (same-probe replay) | 53 | 301 | 0 | 0 | 0 | 0 | 0 | 301 | 301 | 0 | 3.32 | 20.7 |
| U.S. Cold 3yr H=3 (K=48) | 2021 | Random Sondes + Agency Visits | 53 | 301 | 6 | 120 | 108 | 60 | 0 | 13 | 301 | 0 | 24.08 | 13 |
| U.S. Cold 3yr H=3 (K=48) | 2021 | Simple History Sondes + Agency Visits | 53 | 301 | 0 | 0 | 0 | 0 | 0 | 301 | 301 | 0 | 3.32 | 20.7 |
| U.S. Cold 3yr H=3 (K=48) | 2021 | Model Sondes (Composite) + Agency Visits | 53 | 301 | 0 | 0 | 0 | 0 | 0 | 301 | 301 | 0 | 3.32 | 20.7 |
| U.S. Cold 3yr H=3 (K=48) | 2022 | Actual Agency Visits (same-probe replay) | 48 | 253 | 0 | 0 | 0 | 0 | 0 | 253 | 253 | 0 | 1.58 | 17.4 |
| U.S. Cold 3yr H=3 (K=48) | 2022 | Random Sondes + Agency Visits | 48 | 253 | 5 | 100 | 90 | 50 | 0 | 13 | 253 | 0 | 20.75 | 11.3 |
| U.S. Cold 3yr H=3 (K=48) | 2022 | Simple History Sondes + Agency Visits | 48 | 253 | 5 | 100 | 90 | 50 | 0 | 13 | 253 | 0 | 115.91 | 18.4 |
| U.S. Cold 3yr H=3 (K=48) | 2022 | Model Sondes (Composite) + Agency Visits | 48 | 253 | 5 | 100 | 90 | 50 | 0 | 13 | 253 | 0 | 126.55 | 18.1 |
| U.S. Cold 3yr H=3 (K=48) | 2023 | Actual Agency Visits (same-probe replay) | 35 | 150 | 0 | 0 | 0 | 0 | 0 | 150 | 150 | 0 | 4 | 20 |
| U.S. Cold 3yr H=3 (K=48) | 2023 | Random Sondes + Agency Visits | 35 | 150 | 3 | 60 | 54 | 30 | 0 | 6 | 150 | 0 | 33.55 | 9.7 |
| U.S. Cold 3yr H=3 (K=48) | 2023 | Simple History Sondes + Agency Visits | 35 | 150 | 3 | 60 | 54 | 30 | 0 | 6 | 150 | 0 | 124.84 | 11.2 |
| U.S. Cold 3yr H=3 (K=48) | 2023 | Model Sondes (Composite) + Agency Visits | 35 | 150 | 3 | 60 | 54 | 30 | 0 | 6 | 150 | 0 | 181.39 | 15.4 |
| U.S. Cold 3yr H=3 (K=48) | 2021-2023 (Pooled) | Actual Agency Visits (same-probe replay) | 136 | 704 | 0 | 0 | 0 | 0 | 0 | 704 | 704 | 0 | 2.84 | 19.4 |
| U.S. Cold 3yr H=3 (K=48) | 2021-2023 (Pooled) | Random Sondes + Agency Visits | 136 | 704 | 14 | 280 | 252 | 140 | 0 | 32 | 704 | 0 | 24.9 | 11.6 |
| U.S. Cold 3yr H=3 (K=48) | 2021-2023 (Pooled) | Simple History Sondes + Agency Visits | 136 | 704 | 8 | 160 | 144 | 80 | 0 | 320 | 704 | 0 | 69.67 | 17.3 |
| U.S. Cold 3yr H=3 (K=48) | 2021-2023 (Pooled) | Model Sondes (Composite) + Agency Visits | 136 | 704 | 8 | 160 | 144 | 80 | 0 | 320 | 704 | 0 | 85.55 | 18.4 |
| UK <=0.5km Feas. (K=40) | 2023 | Actual Agency Visits (same-probe replay) | 5 | 44 | 0 | 0 | 0 | 0 | 0 | 44 | 44 | 0 | 0 | 0 |
| UK <=0.5km Feas. (K=40) | 2023 | 30 min after sunrise (1.15x cost-adjusted) | 5 | 44 | 0 | 0 | 0 | 0 | 0 | 38 | 43.7 | 0.3 | 0 | 0 |
| UK <=0.5km Feas. (K=40) | 2023 | Random Sondes + Agency Visits | 5 | 44 | 1 | 12 | 18 | 10 | 0 | 4 | 44 | 0 | 0 | 0 |
| UK <=0.5km Feas. (K=40) | 2023 | Simple History Sondes + Agency Visits | 5 | 44 | 1 | 12 | 18 | 10 | 0 | 4 | 44 | 0 | 0 | 0 |
| UK <=0.5km Feas. (K=40) | 2023 | Model Sondes (Composite) + Agency Visits | 5 | 44 | 1 | 12 | 18 | 10 | 0 | 4 | 44 | 0 | 0 | 0 |
| UK <=0.5km Feas. (K=40) | 2024 | Actual Agency Visits (same-probe replay) | 9 | 48 | 0 | 0 | 0 | 0 | 0 | 48 | 48 | 0 | 2.08 | 33.3 |
| UK <=0.5km Feas. (K=40) | 2024 | 30 min after sunrise (1.15x cost-adjusted) | 9 | 48 | 0 | 0 | 0 | 0 | 0 | 41 | 47.15 | 0.85 | 0 | 0 |
| UK <=0.5km Feas. (K=40) | 2024 | Random Sondes + Agency Visits | 9 | 48 | 1 | 12 | 18 | 10 | 0 | 8 | 48 | 0 | 4.88 | 17 |
| UK <=0.5km Feas. (K=40) | 2024 | Simple History Sondes + Agency Visits | 9 | 48 | 1 | 12 | 18 | 10 | 0 | 8 | 48 | 0 | 2.46 | 39.3 |
| UK <=0.5km Feas. (K=40) | 2024 | Model Sondes (Composite) + Agency Visits | 9 | 48 | 1 | 12 | 18 | 10 | 0 | 8 | 48 | 0 | 2.4 | 38.3 |
| UK <=0.5km Feas. (K=40) | 2023-2024 (Pooled) | Actual Agency Visits (same-probe replay) | 14 | 92 | 0 | 0 | 0 | 0 | 0 | 92 | 92 | 0 | 1.09 | 33.3 |
| UK <=0.5km Feas. (K=40) | 2023-2024 (Pooled) | 30 min after sunrise (1.15x cost-adjusted) | 14 | 92 | 0 | 0 | 0 | 0 | 0 | 79 | 90.85 | 1.15 | 0 | 0 |
| UK <=0.5km Feas. (K=40) | 2023-2024 (Pooled) | Random Sondes + Agency Visits | 14 | 92 | 2 | 24 | 36 | 20 | 0 | 12 | 92 | 0 | 2.54 | 17 |
| UK <=0.5km Feas. (K=40) | 2023-2024 (Pooled) | Simple History Sondes + Agency Visits | 14 | 92 | 2 | 24 | 36 | 20 | 0 | 12 | 92 | 0 | 1.28 | 39.3 |
| UK <=0.5km Feas. (K=40) | 2023-2024 (Pooled) | Model Sondes (Composite) + Agency Visits | 14 | 92 | 2 | 24 | 36 | 20 | 0 | 12 | 92 | 0 | 1.25 | 38.3 |

*Notes:* Every row strictly satisfies `Paid <= B_t` (zero overspend, verified in `pytest` with `atol = 1e-6`); `Rem.` = `B_t - Paid` distinguishes exact zero remainder (`0.00`) from sub-visit integer remainders (`0.10–1.35` day-eq). On U.S. WQP 2021–2023 matched visit-shift replay (747 crew visit-days, 59 sites), discrete field-meter readings detected 22 episodes (2.95/100) vs. 28 on same-probe timestamps (3.75/100) vs. 45 at 30 min after sunrise (equal-visit 6.02/100, Δ = +2.28 [+0.35, +4.20], p = 0.021; 1.15× cost-adjusted 5.24/100, Δ = +1.49 [-0.13, +3.11], p = 0.072). Full 450-row annual ledger archived in `tables/table_v8_full_annual_cost_ledger.csv` and `reviewer_reproducibility_package/tables/table_v8_full_annual_cost_ledger.csv`.

---

## Supplementary Note 4. Three-Population Duration Bounds and Telemetry Confirmation Delays

Table S7 reports all three duration populations—Population A (single-night longest run), Population B (nocturnal-onset KM right-censored at sunrise), and Population C (globally unique unbroken cross-midnight episodes with 400-rep site-clustered bootstrap 95% CIs and gap bounds)—followed by the 30/60/120-min telemetry confirmation-delay trade-off.

**Table S7. Three-population boundary censoring, deduplicated cross-day Kaplan–Meier duration bounds, and confirmation-delay trade-offs (`tables/table_s7_v8_censoring_km_duration.csv`).**

| Network | Thr. (mg L⁻¹) | Pop. A nights | Closed % | Pop. B RMST-12h | Pop. C eps | KM med (h) | CI lo | CI hi | Gap lo | Gap hi |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| United States (USGS) | 5 | 8499 | 14.7 | 8.83 | 6726 | 10.75 | 8.75 | 13.5 | 10 | 10.75 |
| United States (USGS) | 4 | 4439 | 15.7 | 9.06 | 3648 | 11.25 | 7.74 | 12.5 | 11 | 11.5 |
| United States (USGS) | 3 | 2465 | 18.1 | 9 | 2164 | 8.75 | 6.99 | 11.01 | 8.5 | 9 |
| United States (USGS) | 2 | 810 | 31.5 | 5.81 | 701 | 6.25 | 4 | 10.5 | 6 | 6.5 |
| England (EA) | 5 | 2472 | 15.3 | 7.91 | 1803 | 9 | 7 | 10.5 | 8 | 9.75 |
| England (EA) | 4 | 1465 | 16 | 7.53 | 1037 | 9 | 7 | 12 | 8.5 | 10 |
| England (EA) | 3 | 912 | 15.7 | 7.67 | 648 | 9 | 6.5 | 12 | 8 | 10 |
| England (EA) | 2 | 572 | 15 | 7.97 | 432 | 10 | 6.5 | 11 | 9 | 10 |

*Telemetry confirmation-delay trade-off on deduplicated episodic (2–24 h) <5 mg L$^{-1}$ episodes:*

| Network | Confirm delay | Pop. C 2–24h median lead (% pre-nadir) | With +60m response lag | Short <2 h FA rate | Actionable ≥2 h miss |
|---|---|---|---:|---:|---:|
| U.S. (USGS) | 30 min | +4.50 h (93.4% pre) | +3.50 h (83.5%) | 48.3% | 0.00% |
| U.S. (USGS) | 60 min | +4.00 h (88.9% pre) | +3.00 h (78.7%) | 25.1% | 0.00% |
| U.S. (USGS) | 120 min | +3.00 h (80.1% pre) | +2.00 h (68.4%) | 0.0% | 1.56% |
| England (EA) | 30 min | +3.25 h (90.0% pre) | +2.25 h (77.7%) | 42.7% | 0.00% |
| England (EA) | 60 min | +3.00 h (87.0% pre) | +2.00 h (74.2%) | 17.8% | 0.00% |
| England (EA) | 120 min | +2.00 h (76.8% pre) | +1.00 h (63.6%) | 0.0% | 2.88% |

---

## Supplementary Note 5. Observation-Window Cutoffs and Exact April-1 ITT Reconciliation

Table S8 resolves the exact year-by-year April-1 ITT enrollment funnel (`enrolled_april1 == nested_ge60d + partial_1_59d + dark_0d`), confirming U.S. `406 = 398 + 1 + 7` (1 multi-year-gap re-entry excluded) and England `133 = 124 + 3 + 6` (3 gap re-entries excluded). Exact non-$\ge 60\text{ d}$ April-1 ITT site-years: **U.S. (8 SY):** 05599490 (2022: 0d), 07099400 (2022: 20d), 01196500 (2023: 0d), 05114000 (2024: 0d), 05117500 (2024: 0d), 05124000 (2024: 0d), 06893620 (2024: 0d), 14158100 (2024: 0d); **England (9 SY):** E08123A (2017: 0d), E11090A (2018: 0d), SHLFD2 (2019: 42d), E01219A (2020: 0d), E02360A (2020: 0d), E11078A (2020: 44d), M06018A (2020: 0d), E13121A (2021: 34d), E01219A (2023: 0d).

**Clarification of Monte Carlo dimensions (virtual 12-visit historical screening vs. evaluation schedule draws):** Each site's virtual prior-year operational grab history comprises **12 warm-season visits** stratified across 12 equal May–October intervals on the frozen country clock; **50 independent Monte Carlo ranking draws** per evaluation year average over Year-1 visit sampling variability (shared across Simple History and Composite Score, and unified across the $K = 24\text{–}60$ sensitivity band in Table S9), while **500 Year-$t$ schedule draws** (400 in external cohorts) evaluate Year-$t$ grab-tier detections.

**Table S8. Year-by-year historical observation-window cutoffs and exact April-1 ITT vs. nested ≥60-day complete-case reconciliation (`tables/table_s8_v8_itt_reconciliation_and_freeze.csv`).**

| Network | Year | Decision | Frozen clock (≤t−1) | April-1 ITT | Nested ≥60d | Partial 1–59d | Dark 0d | Closed <Apr1 | Gap re-entry |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| United States (USGS) | 2022 | 2022-04-01 | 2015-2021 (n=6,487) | 132 | 130 | 1 | 1 | 0 | 0 |
| United States (USGS) | 2023 | 2023-04-01 | 2015-2022 (n=7,229) | 137 | 136 | 0 | 1 | 0 | 0 |
| United States (USGS) | 2024 | 2024-04-01 | 2015-2023 (n=7,669) | 137 | 132 | 0 | 5 | 0 | 1 |
| United States (USGS) | Total | 1 April annually | Frozen <= 31 Oct (t-1) | 406 | 398 | 1 | 7 | 0 | 1 |
| England (EA) | 2016 | 2016-04-01 | 2012-2015 (n=96,970) | 6 | 6 | 0 | 0 | 2 | 0 |
| England (EA) | 2017 | 2017-04-01 | 2012-2016 (n=115,979) | 5 | 4 | 0 | 1 | 2 | 0 |
| England (EA) | 2018 | 2018-04-01 | 2012-2017 (n=127,202) | 5 | 4 | 0 | 1 | 1 | 0 |
| England (EA) | 2019 | 2019-04-01 | 2012-2018 (n=138,348) | 7 | 6 | 1 | 0 | 1 | 0 |
| England (EA) | 2020 | 2020-04-01 | 2012-2019 (n=160,839) | 7 | 3 | 1 | 3 | 4 | 0 |
| England (EA) | 2021 | 2021-04-01 | 2012-2020 (n=161,639) | 14 | 13 | 1 | 0 | 1 | 3 |
| England (EA) | 2022 | 2022-04-01 | 2012-2021 (n=179,892) | 13 | 13 | 0 | 0 | 7 | 0 |
| England (EA) | 2023 | 2023-04-01 | 2012-2022 (n=194,319) | 19 | 18 | 0 | 1 | 2 | 0 |
| England (EA) | 2024 | 2024-04-01 | 2012-2023 (n=213,976) | 23 | 23 | 0 | 0 | 3 | 0 |
| England (EA) | 2025 | 2025-04-01 | 2012-2024 (n=238,848) | 34 | 34 | 0 | 0 | 3 | 0 |
| England (EA) | Total | 1 April annually | Frozen <= 31 Oct (t-1) | 133 | 124 | 3 | 6 | 26 | 3 |

---

## Supplementary Note 6. Complete 4 × 2 Factorial Contrasts, Nested ≥60-Day Complete-Case, and Reconciled Unified Sonde-Cost Sensitivity Band

Table S9 reconciles two minor-revision audit items cleanly while keeping all core primary numbers 100% unchanged:
1. **Unambiguous separation of targeting `ΔCov` (Factor A) vs. background-clock `ΔCov` (Factor B) across all $K = 24\text{–}60$ cost bands:** Every $K$ level prints **two explicitly labeled rows**—`Factor A (Agency clock fixed): simple_history_vs_random` (targeting `ΔCov = +0.01 pp` U.S. / `+5.14 pp` England at `K40`) and `Factor B (30m after SR - Agency clk, fixed Simple Hist.): within_simple_history_20pct` (clock `ΔCov = +7.62 pp` U.S. [Basin `+4.44, +10.80`] and `+4.64 pp` England [BY `+1.16, +8.12`; conservative Basin `-1.66, +10.94` spanning zero]).
2. **Exact England `K40` reconciliation with Main Table 3:** The $K = 24\text{–}60$ sensitivity band is unified onto the exact central primary sequential RNG ranking stream (`K40 [Central Primary]` reproduces Main Table 3 identically to `< 1e-6`: U.S. `41.14 vs 13.82`, Basin CI `[+12.38, +42.27]`; England `29.40 vs 11.28`, Basin CI `[-0.02, +36.26]`). In `v7`, running an independent fresh-seed 50-draw MC ranking sample for England yielded `29.83 vs 11.14` (Basin CI `[+0.91, +36.48]`), underscoring slight MC ranking sensitivity right at the zero boundary of England's 19-cluster coarse spatial CI; unifying on the central primary specification eliminates table discrepancies while retaining conservative spatial inference.

**Table S9. Complete Factor A and Factor B paired contrasts across April-1 ITT (primary), true nested ≥60-day complete-case (398 / 124), and unified K = 24–60 cost scenarios (`tables/table_s9_v8_factorial_contrasts_and_itt_sensitivity.csv`).**

| Network | Cohort / Scenario | SY | Factor | Contrast | Rate A | Ref | Δ ep/100 | BY lo | BY hi | Basin lo | Basin hi | ΔCov pp | CovB lo | CovB hi |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| United States (USGS) | April-1 ITT (Primary, Central K40) | 406 | Factor A (Agency clock fixed) | simple_history_vs_random | 41.14 | 13.82 | 27.32 | 18.82 | 35.83 | 12.38 | 42.27 | 0.01 | -4.49 | 4.5 |
| United States (USGS) | April-1 ITT (Primary, Central K40) | 406 | Factor A (Agency clock fixed) | composite_vs_random | 41.62 | 13.82 | 27.8 | 19.22 | 36.38 | 12.69 | 42.91 | -0.5 | -5.75 | 4.75 |
| United States (USGS) | April-1 ITT (Primary, Central K40) | 406 | Factor A (Agency clock fixed) | composite_vs_simple_history | 41.62 | 41.14 | 0.48 | -0.81 | 1.77 | -1.49 | 2.45 | -0.51 | -1.94 | 0.92 |
| United States (USGS) | April-1 ITT (Primary, Central K40) | 406 | Factor A (Agency clock fixed) | static_geo_vs_random | 15.55 | 13.82 | 1.74 | -3.87 | 7.35 | -5.9 | 9.37 | -0.29 | -6.69 | 6.11 |
| United States (USGS) | April-1 ITT (Primary, Central K40) | 406 | Factor A (30 min after sunrise fixed) | simple_history_vs_random | 41.46 | 14.31 | 27.15 | 18.74 | 35.55 | 12.38 | 41.92 | -0.91 | -4.69 | 2.87 |
| United States (USGS) | April-1 ITT (Primary, Central K40) | 406 | Factor A (30 min after sunrise fixed) | composite_vs_random | 41.94 | 14.31 | 27.62 | 19.14 | 36.1 | 12.69 | 42.55 | -1.6 | -5.76 | 2.55 |
| United States (USGS) | April-1 ITT (Primary, Central K40) | 406 | Factor A (30 min after sunrise fixed) | composite_vs_simple_history | 41.94 | 41.46 | 0.47 | -0.79 | 1.74 | -1.46 | 2.41 | -0.69 | -1.52 | 0.14 |
| United States (USGS) | April-1 ITT (Primary, Central K40) | 406 | Factor A (30 min after sunrise fixed) | static_geo_vs_random | 15.99 | 14.31 | 1.68 | -3.85 | 7.21 | -5.81 | 9.17 | -2.09 | -6.22 | 2.04 |
| United States (USGS) | April-1 ITT (Primary, Central K40) | 406 | Factor B (30m after SR - Agency clk) | within_grab_only | 3.08 | 2.31 | 0.77 | 0.45 | 1.09 | 0.25 | 1.29 | 10.81 | 7.01 | 14.6 |
| United States (USGS) | April-1 ITT (Primary, Central K40) | 406 | Factor B (30m after SR - Agency clk) | within_random_20pct | 14.31 | 13.82 | 0.5 | 0.28 | 0.71 | 0.15 | 0.84 | 8.55 | 5.44 | 11.65 |
| United States (USGS) | April-1 ITT (Primary, Central K40) | 406 | Factor B (30m after SR - Agency clk) | within_simple_history_20pct | 41.46 | 41.14 | 0.32 | 0.18 | 0.46 | 0.13 | 0.51 | 7.62 | 4.44 | 10.8 |
| United States (USGS) | April-1 ITT (Primary, Central K40) | 406 | Factor B (30m after SR - Agency clk) | within_composite_20pct | 41.94 | 41.62 | 0.32 | 0.17 | 0.46 | 0.13 | 0.51 | 7.44 | 3.94 | 10.95 |
| United States (USGS) | Nested >=60d Complete-Case (n=398 SY) | 398 | Factor A (Agency clock fixed) | simple_history_vs_random | 42.61 | 13.16 | 29.45 | 20.18 | 38.72 | 13.26 | 45.63 | 0 | 0 | 0 |
| United States (USGS) | Nested >=60d Complete-Case (n=398 SY) | 398 | Factor A (Agency clock fixed) | composite_vs_simple_history | 43.28 | 42.61 | 0.67 | -0.65 | 1.99 | -0.65 | 1.99 | 0 | 0 | 0 |
| United States (USGS) | Nested >=60d Complete-Case (n=398 SY) | 398 | Factor B (30m after SR - Agency clk) | within_simple_history_20pct | 42.93 | 42.61 | 0.31 | 0.17 | 0.46 | 0.17 | 0.46 | 7.58 | 4.37 | 10.8 |
| United States (USGS) | April-1 ITT Cost Band (K24 day-eq/yr) | 406 | Factor A (Agency clock fixed) | simple_history_vs_random | 41.21 | 14.09 | 27.12 | 17.67 | 36.56 | 10.39 | 43.84 | -0.29 | -4.55 | 3.98 |
| United States (USGS) | April-1 ITT Cost Band (K24 day-eq/yr) | 406 | Factor B (30m after SR - Agency clk, fixed Simple Hist.) | within_simple_history_20pct | 41.6 | 41.21 | 0.39 | 0.21 | 0.57 | 0.15 | 0.64 | 7.92 | 4.64 | 11.2 |
| United States (USGS) | April-1 ITT Cost Band (K32 day-eq/yr) | 406 | Factor A (Agency clock fixed) | simple_history_vs_random | 41.18 | 13.95 | 27.22 | 18.26 | 36.18 | 11.42 | 43.03 | -0.11 | -4.43 | 4.22 |
| United States (USGS) | April-1 ITT Cost Band (K32 day-eq/yr) | 406 | Factor B (30m after SR - Agency clk, fixed Simple Hist.) | within_simple_history_20pct | 41.53 | 41.18 | 0.35 | 0.19 | 0.51 | 0.13 | 0.57 | 7.54 | 4.4 | 10.68 |
| United States (USGS) | April-1 ITT Cost Band (K40 day-eq/yr [Central Primary]) | 406 | Factor A (Agency clock fixed) | simple_history_vs_random | 41.14 | 13.82 | 27.32 | 18.82 | 35.83 | 12.38 | 42.27 | 0.01 | -4.49 | 4.5 |
| United States (USGS) | April-1 ITT Cost Band (K40 day-eq/yr [Central Primary]) | 406 | Factor B (30m after SR - Agency clk, fixed Simple Hist.) | within_simple_history_20pct | 41.46 | 41.14 | 0.32 | 0.18 | 0.46 | 0.13 | 0.51 | 7.62 | 4.44 | 10.8 |
| United States (USGS) | April-1 ITT Cost Band (K48 day-eq/yr) | 406 | Factor A (Agency clock fixed) | simple_history_vs_random | 41.11 | 13.67 | 27.44 | 19.34 | 35.53 | 13.28 | 41.6 | 0.38 | -4.23 | 5 |
| United States (USGS) | April-1 ITT Cost Band (K48 day-eq/yr) | 406 | Factor B (30m after SR - Agency clk, fixed Simple Hist.) | within_simple_history_20pct | 41.39 | 41.11 | 0.29 | 0.16 | 0.41 | 0.12 | 0.46 | 7.41 | 4.31 | 10.51 |
| United States (USGS) | April-1 ITT Cost Band (K60 day-eq/yr) | 406 | Factor A (Agency clock fixed) | simple_history_vs_random | 41.06 | 13.45 | 27.62 | 20.03 | 35.2 | 14.47 | 40.76 | 0.98 | -3.79 | 5.75 |
| United States (USGS) | April-1 ITT Cost Band (K60 day-eq/yr) | 406 | Factor B (30m after SR - Agency clk, fixed Simple Hist.) | within_simple_history_20pct | 41.31 | 41.06 | 0.24 | 0.14 | 0.35 | 0.11 | 0.38 | 6.85 | 3.9 | 9.79 |
| England (EA) | April-1 ITT (Primary, Central K40) | 133 | Factor A (Agency clock fixed) | simple_history_vs_random | 29.4 | 11.28 | 18.12 | 6.72 | 29.52 | -0.02 | 36.26 | 5.14 | -2.9 | 13.17 |
| England (EA) | April-1 ITT (Primary, Central K40) | 133 | Factor A (Agency clock fixed) | composite_vs_random | 31.12 | 11.28 | 19.84 | 7.99 | 31.7 | -0.21 | 39.9 | 5.55 | -1.97 | 13.08 |
| England (EA) | April-1 ITT (Primary, Central K40) | 133 | Factor A (Agency clock fixed) | composite_vs_simple_history | 31.12 | 29.4 | 1.73 | -0.94 | 4.39 | -1.23 | 4.69 | 0.42 | -3.46 | 4.29 |
| England (EA) | April-1 ITT (Primary, Central K40) | 133 | Factor A (Agency clock fixed) | static_geo_vs_random | 17.01 | 11.28 | 5.73 | -3.32 | 14.79 | -2.84 | 14.31 | 3.75 | -12.18 | 19.68 |
| England (EA) | April-1 ITT (Primary, Central K40) | 133 | Factor A (30 min after sunrise fixed) | simple_history_vs_random | 29.61 | 11.51 | 18.1 | 6.71 | 29.48 | -0.05 | 36.25 | 4.94 | -3.59 | 13.47 |
| England (EA) | April-1 ITT (Primary, Central K40) | 133 | Factor A (30 min after sunrise fixed) | composite_vs_random | 31.32 | 11.51 | 19.81 | 7.96 | 31.66 | -0.3 | 39.92 | 4.26 | -4.26 | 12.79 |
| England (EA) | April-1 ITT (Primary, Central K40) | 133 | Factor A (30 min after sunrise fixed) | composite_vs_simple_history | 31.32 | 29.61 | 1.71 | -0.98 | 4.4 | -1.24 | 4.67 | -0.67 | -3.88 | 2.53 |
| England (EA) | April-1 ITT (Primary, Central K40) | 133 | Factor A (30 min after sunrise fixed) | static_geo_vs_random | 17.29 | 11.51 | 5.77 | -3.24 | 14.79 | -2.69 | 14.23 | 4.26 | -9.93 | 18.46 |
| England (EA) | April-1 ITT (Primary, Central K40) | 133 | Factor B (30m after SR - Agency clk) | within_grab_only | 1.97 | 1.61 | 0.36 | 0.03 | 0.7 | -0.15 | 0.87 | 5.77 | -4.01 | 15.54 |
| England (EA) | April-1 ITT (Primary, Central K40) | 133 | Factor B (30m after SR - Agency clk) | within_random_20pct | 11.51 | 11.28 | 0.24 | 0.03 | 0.44 | -0.07 | 0.54 | 4.84 | -2.15 | 11.83 |
| England (EA) | April-1 ITT (Primary, Central K40) | 133 | Factor B (30m after SR - Agency clk) | within_simple_history_20pct | 29.61 | 29.4 | 0.21 | 0.02 | 0.41 | -0.06 | 0.49 | 4.64 | -1.66 | 10.94 |
| England (EA) | April-1 ITT (Primary, Central K40) | 133 | Factor B (30m after SR - Agency clk) | within_composite_20pct | 31.32 | 31.12 | 0.2 | 0.02 | 0.39 | 0 | 0.41 | 3.55 | -1.18 | 8.27 |
| England (EA) | Nested >=60d Complete-Case (n=124 SY) | 124 | Factor A (Agency clock fixed) | simple_history_vs_random | 33.2 | 12.22 | 20.98 | 9.01 | 32.95 | 0.93 | 41.03 | 0 | 0 | 0 |
| England (EA) | Nested >=60d Complete-Case (n=124 SY) | 124 | Factor A (Agency clock fixed) | composite_vs_simple_history | 34.71 | 33.2 | 1.52 | -1.07 | 4.1 | -1.07 | 4.1 | 0 | 0 | 0 |
| England (EA) | Nested >=60d Complete-Case (n=124 SY) | 124 | Factor B (30m after SR - Agency clk) | within_simple_history_20pct | 33.4 | 33.2 | 0.2 | 0.01 | 0.4 | 0.01 | 0.4 | 3.8 | -2.37 | 9.98 |
| England (EA) | April-1 ITT Cost Band (K24 day-eq/yr) | 133 | Factor A (Agency clock fixed) | simple_history_vs_random | 29.47 | 11.48 | 17.99 | 5.73 | 30.25 | -1.39 | 37.37 | 5.01 | -3.58 | 13.6 |
| England (EA) | April-1 ITT Cost Band (K24 day-eq/yr) | 133 | Factor B (30m after SR - Agency clk, fixed Simple Hist.) | within_simple_history_20pct | 29.73 | 29.47 | 0.26 | 0.02 | 0.5 | -0.09 | 0.61 | 4.15 | -2.25 | 10.54 |
| England (EA) | April-1 ITT Cost Band (K32 day-eq/yr) | 133 | Factor A (Agency clock fixed) | simple_history_vs_random | 29.44 | 11.39 | 18.05 | 6.23 | 29.87 | -0.69 | 36.8 | 4.74 | -3.08 | 12.56 |
| England (EA) | April-1 ITT Cost Band (K32 day-eq/yr) | 133 | Factor B (30m after SR - Agency clk, fixed Simple Hist.) | within_simple_history_20pct | 29.67 | 29.44 | 0.23 | 0.01 | 0.44 | -0.08 | 0.53 | 4.52 | -1.4 | 10.43 |
| England (EA) | April-1 ITT Cost Band (K40 day-eq/yr [Central Primary]) | 133 | Factor A (Agency clock fixed) | simple_history_vs_random | 29.4 | 11.28 | 18.12 | 6.72 | 29.52 | -0.02 | 36.26 | 5.14 | -2.9 | 13.17 |
| England (EA) | April-1 ITT Cost Band (K40 day-eq/yr [Central Primary]) | 133 | Factor B (30m after SR - Agency clk, fixed Simple Hist.) | within_simple_history_20pct | 29.61 | 29.4 | 0.21 | 0.02 | 0.41 | -0.06 | 0.49 | 4.64 | -1.66 | 10.94 |
| England (EA) | April-1 ITT Cost Band (K48 day-eq/yr) | 133 | Factor A (Agency clock fixed) | simple_history_vs_random | 29.37 | 11.18 | 18.19 | 7.18 | 29.2 | 0.62 | 35.76 | 5.5 | -2.79 | 13.78 |
| England (EA) | April-1 ITT Cost Band (K48 day-eq/yr) | 133 | Factor B (30m after SR - Agency clk, fixed Simple Hist.) | within_simple_history_20pct | 29.55 | 29.37 | 0.18 | 0.01 | 0.36 | -0.07 | 0.44 | 3.74 | -2.38 | 9.86 |
| England (EA) | April-1 ITT Cost Band (K60 day-eq/yr) | 133 | Factor A (Agency clock fixed) | simple_history_vs_random | 29.29 | 11.02 | 18.28 | 7.81 | 28.75 | 1.5 | 35.05 | 6.13 | -2.18 | 14.45 |
| England (EA) | April-1 ITT Cost Band (K60 day-eq/yr) | 133 | Factor B (30m after SR - Agency clk, fixed Simple Hist.) | within_simple_history_20pct | 29.46 | 29.29 | 0.17 | 0.01 | 0.32 | -0.04 | 0.37 | 4.44 | -0.86 | 9.75 |

---

## Supplementary Note 7. Standardized Multi-Year Lifecycle Scenarios (`H = 3` and `H = 5` Years) with Explicit Per-Arm Denominators

Table S10 evaluates standardized multi-year lifecycle scenarios (`H = 3` yr at $K = 48$ and `H = 5` yr at $K = 40$) and prints **each arm's exact actual denominator** (both per-site and cohort-total `day-eq`). Crucially, in the `Amortized +12/H` block, non-targeted random benchmark arms (`random_20pct_*`) require zero prior-year screening and pay **`24.0 day-eq/site/yr`** (`9,744.0` U.S. / `3,192.0` England total), whereas targeted arms (`simple_history_*`, `composite_*`) explicitly add `+12/H` into their paid denominator—**`28.0 day-eq/site/yr`** at `H = 3` (`11,368.0` U.S. / `3,724.0` England) and **`26.4 day-eq/site/yr`** at `H = 5` (`10,718.4` U.S. / `3,511.2` England). In the `Cold-start` block, every arm shares the identical multi-year denominator (`72 day-eq/site` at `H = 3` [`29,232` U.S. / `9,576` England]; `120 day-eq/site` at `H = 5` [`48,720` U.S. / `15,960` England]), with targeted arms devoting Year 1 (`24 day-eq/site`) strictly to agency grab screening.

**Table S10. Standardized multi-year lifecycle yields, explicit arm-by-arm actual denominators, unit costs (USD), reach coverage, and miss rates (`tables/table_s10_v8_unified_lifecycle_budgets.csv`).**

| Network | H | View | K | Protocol | Exact Arm Denominator | Ep/100 | USD/Ep | Cov% | Miss% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| United States (USGS) | H3 | Cold-start (Yr1 screen + Yrs 2..H) | 48 | grab_agency_clock | 72 eq/site (29,232 tot; 0 scr) | 2.31 | 8663 | 40.7 | 96 |
| United States (USGS) | H3 | Cold-start (Yr1 screen + Yrs 2..H) | 48 | grab_after_sr30 | 72 eq/site (29,232 tot; 0 scr) | 3.08 | 6500 | 51.5 | 94.7 |
| United States (USGS) | H3 | Cold-start (Yr1 screen + Yrs 2..H) | 48 | random_20pct_agency_clock | 72 eq/site (29,232 tot; 0 scr) | 13.67 | 1463 | 49.6 | 76.6 |
| United States (USGS) | H3 | Cold-start (Yr1 screen + Yrs 2..H) | 48 | random_20pct_after_sr30 | 72 eq/site (29,232 tot; 0 scr) | 14.11 | 1417 | 58.1 | 75.8 |
| United States (USGS) | H3 | Cold-start (Yr1 screen + Yrs 2..H) | 48 | simple_history_20pct_agency_clock | 72 eq/site (29,232 tot; Yr1 scr) | 28.17 | 710 | 46.9 | 51.7 |
| United States (USGS) | H3 | Cold-start (Yr1 screen + Yrs 2..H) | 48 | simple_history_20pct_after_sr30 | 72 eq/site (29,232 tot; Yr1 scr) | 28.37 | 705 | 51.8 | 51.3 |
| United States (USGS) | H3 | Cold-start (Yr1 screen + Yrs 2..H) | 48 | composite_20pct_agency_clock | 72 eq/site (29,232 tot; Yr1 scr) | 28.5 | 702 | 46.6 | 51.1 |
| United States (USGS) | H3 | Cold-start (Yr1 screen + Yrs 2..H) | 48 | composite_20pct_after_sr30 | 72 eq/site (29,232 tot; Yr1 scr) | 28.68 | 697 | 51.3 | 50.8 |
| United States (USGS) | H3 | Cold-start (Yr1 screen + Yrs 2..H) | 48 | simple_history_20pct_after_sr30_drift10pct | 72 eq/site (29,232 tot; Yr1 scr) | 25.65 | 780 | 51.7 | 56 |
| United States (USGS) | H3 | Cold-start (Yr1 screen + Yrs 2..H) | 48 | composite_20pct_after_sr30_drift10pct | 72 eq/site (29,232 tot; Yr1 scr) | 25.93 | 771 | 51.2 | 55.5 |
| United States (USGS) | H3 | Amortized +12/H (+4.0 eq/yr on targeted arms) | 48 | random_20pct_agency_clock | 24.0 eq/site/yr (9,744.0 tot; 0 scr) | 13.67 | 1463 | 49.6 | 76.6 |
| United States (USGS) | H3 | Amortized +12/H (+4.0 eq/yr on targeted arms) | 48 | random_20pct_after_sr30 | 24.0 eq/site/yr (9,744.0 tot; 0 scr) | 14.11 | 1417 | 58.1 | 75.8 |
| United States (USGS) | H3 | Amortized +12/H (+4.0 eq/yr on targeted arms) | 48 | simple_history_20pct_agency_clock | 28.0 eq/site/yr (11,368.0 tot; +12/H) | 35.23 | 568 | 50 | 29.5 |
| United States (USGS) | H3 | Amortized +12/H (+4.0 eq/yr on targeted arms) | 48 | simple_history_20pct_after_sr30 | 28.0 eq/site/yr (11,368.0 tot; +12/H) | 35.48 | 564 | 57.4 | 29 |
| United States (USGS) | H3 | Amortized +12/H (+4.0 eq/yr on targeted arms) | 48 | composite_20pct_agency_clock | 28.0 eq/site/yr (11,368.0 tot; +12/H) | 35.65 | 561 | 49.5 | 28.7 |
| United States (USGS) | H3 | Amortized +12/H (+4.0 eq/yr on targeted arms) | 48 | composite_20pct_after_sr30 | 28.0 eq/site/yr (11,368.0 tot; +12/H) | 35.89 | 557 | 56.7 | 28.2 |
| United States (USGS) | H5 | Cold-start (Yr1 screen + Yrs 2..H) | 40 | grab_agency_clock | 120 eq/site (48,720 tot; 0 scr) | 2.31 | 8663 | 40.7 | 96 |
| United States (USGS) | H5 | Cold-start (Yr1 screen + Yrs 2..H) | 40 | grab_after_sr30 | 120 eq/site (48,720 tot; 0 scr) | 3.08 | 6500 | 51.5 | 94.7 |
| United States (USGS) | H5 | Cold-start (Yr1 screen + Yrs 2..H) | 40 | random_20pct_agency_clock | 120 eq/site (48,720 tot; 0 scr) | 13.82 | 1448 | 50.8 | 76.3 |
| United States (USGS) | H5 | Cold-start (Yr1 screen + Yrs 2..H) | 40 | random_20pct_after_sr30 | 120 eq/site (48,720 tot; 0 scr) | 14.31 | 1397 | 59.3 | 75.5 |
| United States (USGS) | H5 | Cold-start (Yr1 screen + Yrs 2..H) | 40 | simple_history_20pct_agency_clock | 120 eq/site (48,720 tot; Yr1 scr) | 33.37 | 599 | 48.8 | 42.8 |
| United States (USGS) | H5 | Cold-start (Yr1 screen + Yrs 2..H) | 40 | simple_history_20pct_after_sr30 | 120 eq/site (48,720 tot; Yr1 scr) | 33.63 | 595 | 54.9 | 42.3 |
| United States (USGS) | H5 | Cold-start (Yr1 screen + Yrs 2..H) | 40 | composite_20pct_agency_clock | 120 eq/site (48,720 tot; Yr1 scr) | 33.76 | 592 | 48.4 | 42.1 |
| United States (USGS) | H5 | Cold-start (Yr1 screen + Yrs 2..H) | 40 | composite_20pct_after_sr30 | 120 eq/site (48,720 tot; Yr1 scr) | 34.01 | 588 | 54.3 | 41.7 |
| United States (USGS) | H5 | Cold-start (Yr1 screen + Yrs 2..H) | 40 | simple_history_20pct_after_sr30_drift10pct | 120 eq/site (48,720 tot; Yr1 scr) | 30.37 | 659 | 54.7 | 47.9 |
| United States (USGS) | H5 | Cold-start (Yr1 screen + Yrs 2..H) | 40 | composite_20pct_after_sr30_drift10pct | 120 eq/site (48,720 tot; Yr1 scr) | 30.71 | 651 | 54.2 | 47.3 |
| United States (USGS) | H5 | Amortized +12/H (+2.4 eq/yr on targeted arms) | 40 | random_20pct_agency_clock | 24.0 eq/site/yr (9,744.0 tot; 0 scr) | 13.82 | 1448 | 50.8 | 76.3 |
| United States (USGS) | H5 | Amortized +12/H (+2.4 eq/yr on targeted arms) | 40 | random_20pct_after_sr30 | 24.0 eq/site/yr (9,744.0 tot; 0 scr) | 14.31 | 1397 | 59.3 | 75.5 |
| United States (USGS) | H5 | Amortized +12/H (+2.4 eq/yr on targeted arms) | 40 | simple_history_20pct_agency_clock | 26.4 eq/site/yr (10,718.4 tot; +12/H) | 37.4 | 535 | 50.8 | 29.4 |
| United States (USGS) | H5 | Amortized +12/H (+2.4 eq/yr on targeted arms) | 40 | simple_history_20pct_after_sr30 | 26.4 eq/site/yr (10,718.4 tot; +12/H) | 37.69 | 531 | 58.4 | 28.9 |
| United States (USGS) | H5 | Amortized +12/H (+2.4 eq/yr on targeted arms) | 40 | composite_20pct_agency_clock | 26.4 eq/site/yr (10,718.4 tot; +12/H) | 37.84 | 529 | 50.3 | 28.6 |
| United States (USGS) | H5 | Amortized +12/H (+2.4 eq/yr on targeted arms) | 40 | composite_20pct_after_sr30 | 26.4 eq/site/yr (10,718.4 tot; +12/H) | 38.12 | 525 | 57.7 | 28.1 |
| England (EA) | H3 | Cold-start (Yr1 screen + Yrs 2..H) | 48 | grab_agency_clock | 72 eq/site (9,576 tot; 0 scr) | 1.61 | 12423 | 40.3 | 96.6 |
| England (EA) | H3 | Cold-start (Yr1 screen + Yrs 2..H) | 48 | grab_after_sr30 | 72 eq/site (9,576 tot; 0 scr) | 1.97 | 10141 | 46 | 95.8 |
| England (EA) | H3 | Cold-start (Yr1 screen + Yrs 2..H) | 48 | random_20pct_agency_clock | 72 eq/site (9,576 tot; 0 scr) | 11.18 | 1790 | 49.9 | 76.4 |
| England (EA) | H3 | Cold-start (Yr1 screen + Yrs 2..H) | 48 | random_20pct_after_sr30 | 72 eq/site (9,576 tot; 0 scr) | 11.37 | 1759 | 53.4 | 76 |
| England (EA) | H3 | Cold-start (Yr1 screen + Yrs 2..H) | 48 | simple_history_20pct_agency_clock | 72 eq/site (9,576 tot; Yr1 scr) | 20.11 | 994 | 50.3 | 57.6 |
| England (EA) | H3 | Cold-start (Yr1 screen + Yrs 2..H) | 48 | simple_history_20pct_after_sr30 | 72 eq/site (9,576 tot; Yr1 scr) | 20.24 | 988 | 52.8 | 57.3 |
| England (EA) | H3 | Cold-start (Yr1 screen + Yrs 2..H) | 48 | composite_20pct_agency_clock | 72 eq/site (9,576 tot; Yr1 scr) | 21.27 | 940 | 50.6 | 55.1 |
| England (EA) | H3 | Cold-start (Yr1 screen + Yrs 2..H) | 48 | composite_20pct_after_sr30 | 72 eq/site (9,576 tot; Yr1 scr) | 21.39 | 935 | 52.5 | 54.9 |
| England (EA) | H3 | Cold-start (Yr1 screen + Yrs 2..H) | 48 | simple_history_20pct_after_sr30_drift10pct | 72 eq/site (9,576 tot; Yr1 scr) | 18.3 | 1093 | 52.5 | 61.4 |
| England (EA) | H3 | Cold-start (Yr1 screen + Yrs 2..H) | 48 | composite_20pct_after_sr30_drift10pct | 72 eq/site (9,576 tot; Yr1 scr) | 19.33 | 1034 | 52.2 | 59.2 |
| England (EA) | H3 | Amortized +12/H (+4.0 eq/yr on targeted arms) | 48 | random_20pct_agency_clock | 24.0 eq/site/yr (3,192.0 tot; 0 scr) | 11.18 | 1790 | 49.9 | 76.4 |
| England (EA) | H3 | Amortized +12/H (+4.0 eq/yr on targeted arms) | 48 | random_20pct_after_sr30 | 24.0 eq/site/yr (3,192.0 tot; 0 scr) | 11.37 | 1759 | 53.4 | 76 |
| England (EA) | H3 | Amortized +12/H (+4.0 eq/yr on targeted arms) | 48 | simple_history_20pct_agency_clock | 28.0 eq/site/yr (3,724.0 tot; +12/H) | 25.17 | 795 | 55.4 | 38 |
| England (EA) | H3 | Amortized +12/H (+4.0 eq/yr on targeted arms) | 48 | simple_history_20pct_after_sr30 | 28.0 eq/site/yr (3,724.0 tot; +12/H) | 25.33 | 790 | 59.1 | 37.7 |
| England (EA) | H3 | Amortized +12/H (+4.0 eq/yr on targeted arms) | 48 | composite_20pct_agency_clock | 28.0 eq/site/yr (3,724.0 tot; +12/H) | 26.65 | 750 | 55.8 | 34.4 |
| England (EA) | H3 | Amortized +12/H (+4.0 eq/yr on targeted arms) | 48 | composite_20pct_after_sr30 | 28.0 eq/site/yr (3,724.0 tot; +12/H) | 26.81 | 746 | 58.6 | 34 |
| England (EA) | H5 | Cold-start (Yr1 screen + Yrs 2..H) | 40 | grab_agency_clock | 120 eq/site (15,960 tot; 0 scr) | 1.61 | 12423 | 40.3 | 96.6 |
| England (EA) | H5 | Cold-start (Yr1 screen + Yrs 2..H) | 40 | grab_after_sr30 | 120 eq/site (15,960 tot; 0 scr) | 1.97 | 10141 | 46 | 95.8 |
| England (EA) | H5 | Cold-start (Yr1 screen + Yrs 2..H) | 40 | random_20pct_agency_clock | 120 eq/site (15,960 tot; 0 scr) | 11.28 | 1773 | 50.8 | 76.2 |
| England (EA) | H5 | Cold-start (Yr1 screen + Yrs 2..H) | 40 | random_20pct_after_sr30 | 120 eq/site (15,960 tot; 0 scr) | 11.51 | 1737 | 55.6 | 75.7 |
| England (EA) | H5 | Cold-start (Yr1 screen + Yrs 2..H) | 40 | simple_history_20pct_agency_clock | 120 eq/site (15,960 tot; Yr1 scr) | 23.84 | 839 | 52.8 | 49.7 |
| England (EA) | H5 | Cold-start (Yr1 screen + Yrs 2..H) | 40 | simple_history_20pct_after_sr30 | 120 eq/site (15,960 tot; Yr1 scr) | 24.01 | 833 | 56.5 | 49.3 |
| England (EA) | H5 | Cold-start (Yr1 screen + Yrs 2..H) | 40 | composite_20pct_agency_clock | 120 eq/site (15,960 tot; Yr1 scr) | 25.22 | 793 | 53.1 | 46.8 |
| England (EA) | H5 | Cold-start (Yr1 screen + Yrs 2..H) | 40 | composite_20pct_after_sr30 | 120 eq/site (15,960 tot; Yr1 scr) | 25.38 | 788 | 56 | 46.5 |
| England (EA) | H5 | Cold-start (Yr1 screen + Yrs 2..H) | 40 | simple_history_20pct_after_sr30_drift10pct | 120 eq/site (15,960 tot; Yr1 scr) | 21.69 | 922 | 56.2 | 54.2 |
| England (EA) | H5 | Cold-start (Yr1 screen + Yrs 2..H) | 40 | composite_20pct_after_sr30_drift10pct | 120 eq/site (15,960 tot; Yr1 scr) | 22.92 | 873 | 55.7 | 51.6 |
| England (EA) | H5 | Amortized +12/H (+2.4 eq/yr on targeted arms) | 40 | random_20pct_agency_clock | 24.0 eq/site/yr (3,192.0 tot; 0 scr) | 11.28 | 1773 | 50.8 | 76.2 |
| England (EA) | H5 | Amortized +12/H (+2.4 eq/yr on targeted arms) | 40 | random_20pct_after_sr30 | 24.0 eq/site/yr (3,192.0 tot; 0 scr) | 11.51 | 1737 | 55.6 | 75.7 |
| England (EA) | H5 | Amortized +12/H (+2.4 eq/yr on targeted arms) | 40 | simple_history_20pct_agency_clock | 26.4 eq/site/yr (3,511.2 tot; +12/H) | 26.72 | 748 | 55.9 | 38 |
| England (EA) | H5 | Amortized +12/H (+2.4 eq/yr on targeted arms) | 40 | simple_history_20pct_after_sr30 | 26.4 eq/site/yr (3,511.2 tot; +12/H) | 26.92 | 743 | 60.6 | 37.5 |
| England (EA) | H5 | Amortized +12/H (+2.4 eq/yr on targeted arms) | 40 | composite_20pct_agency_clock | 26.4 eq/site/yr (3,511.2 tot; +12/H) | 28.29 | 707 | 56.3 | 34.3 |
| England (EA) | H5 | Amortized +12/H (+2.4 eq/yr on targeted arms) | 40 | composite_20pct_after_sr30 | 26.4 eq/site/yr (3,511.2 tot; +12/H) | 28.48 | 702 | 59.9 | 33.9 |

---

## Supplementary Note 8. Retrospective 2025–2026 Seasons and 90 Non-Overlapping USGS Reaches

Table S11 summarizes all retrospective archive replays frozen on historical observation windows, reporting BOTH primary/Basin×Year CIs AND conservative spatial Basin (17/16 HUC-2 in U.S.; 15 1°-grid clusters in England) CIs—explicitly highlighting that England 2026's 25-site targeting CI spans zero ([-3.95, +60.45]).

**Table S11. Retrospective archive-replay validation across 2025–2026 warm seasons and 90 non-overlapping USGS reaches with unified spatial CR1 CIs (`tables/table_s11_v8_external_validation.csv`).**

| Validation Cohort | LORO sites | LORO Δpp | ITT SY | Dark | Spatial G | Rnd20 | Simp20 | Δ(S-R) | Prim lo | Prim hi | Basin lo | Basin hi | CI spans 0 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| USGS 2025 Approved (Retrospective Replay) | 122 | 48.08 | 133 | 12 | 17 | 14.4 | 44.77 | 30.37 | 13.26 | 47.49 | 13.26 | 47.49 | False |
| USGS 2026 Provisional (Retrospective Replay) | 114 | 48.13 | 122 | 8 | 17 | 17.41 | 41.41 | 24 | 6.46 | 41.54 | 6.46 | 41.54 | False |
| England EA 2026 (Retrospective Replay) | 24 | 51.83 | 25 | 1 | 15 | 14.07 | 42.32 | 28.25 | -3.95 | 60.45 | -3.95 | 60.45 | True |
| 90 Non-Overlapping USGS Reaches (2022-2025) | 90 | 37.98 | 248 | 7 | 16 | 13.43 | 36.78 | 23.35 | 14.91 | 31.79 | 9.2 | 37.48 | False |

---

## Supplementary Note 9. Archived Continental Daily-Extremes Thermal Decoupling Context (2005–2025)

Kept strictly separate from the Main Text monitoring-design analysis, Table S12 and Figures S1–S4 archive our continental daily-extremes analysis across 397 screened USGS stations (2005–2025; 1,446,764 station-days; 324 stations in discharge-controlled Spec 2 absorbing Year $\times$ Month FE + $\log Q$ + $(\log Q)^2$, audited against 62,226 USACE NID dams) and 65 English stations.

**Table S12. Archived continental daily-extremes thermal decoupling specifications (2005–2025; screened USGS network; `tables/table_s12_v8_archived_thermal_decoupling.csv`).**

| Specification | Outcome | Sites | Mean (mg L⁻¹ °C⁻¹) | HUC-2 SE | HUC-2 p |
| --- | --- | --- | --- | --- | --- |
| Spec 1 All Clean Rivers (YM FE) | Daily $DO_{\min}$ | 397 | -0.226 | 0.012 | 1.824e-12 |
| Spec 1 All Clean Rivers (YM FE) | Daily $DO_{\max}$ | 397 | -0.119 | 0.015 | 6.226e-07 |
| Spec 1 All Clean Rivers (YM FE) | $DO_{\min} - DO_{\max}$ | 397 | -0.107 | 0.011 | 3.002e-08 |
| Spec 1 All Clean Rivers (YM FE) | $DO_{\min} - DO_{\text{sat,alt}}$ | 397 | -0.04 | 0.00796 | 0.0001123 |
| Spec 1 All Clean Rivers (YM FE) | $DO_{\max} - DO_{\text{sat,alt}}$ | 397 | 0.067 | 0.011 | 2.266e-05 |

<!-- FIGURE:fig1_conus_map_and_thermal_decoupling.png -->
<!-- FIGURE:fig3_compound_heatwave_drought.png -->
<!-- FIGURE:fig4_biophysical_mechanism.png -->
<!-- FIGURE:fig5_secular_cwa_and_uk_replication.png -->

---

## Supplementary Note 10. Self-Contained Reviewer Reproducibility Package (`reviewer_reproducibility_package/`)

A self-contained companion folder (`reviewer_reproducibility_package/`) accompanies this submission for editorial and peer-review verification without requiring pre-acceptance public deposition:
1. `reviewer_reproducibility_package/README_REVIEWER.md` and `REPRODUCIBILITY.md`: complete directory map, environment versions, and exact verification commands.
2. `reviewer_reproducibility_package/tables/`: all 16 zero-NaN CSV tables aligned 1-to-1 with Main Tables 1–3 and Supplementary Tables S1–S12, including the complete 450-row annual cost ledger `table_v8_full_annual_cost_ledger.csv`.
3. `reviewer_reproducibility_package/results/`, `scripts/`, `tests/`, and `SHA256SUMS_REVIEWER.json`: auditable JSON receipts, end-to-end Python pipeline scripts, automated `pytest` verification suite, and SHA-256 cryptographic checksums.
4. **Pre-submission ZIP & Reporting Summary draft:** Packaged as `D4_v8_NatureWater_Reviewer_Reproducibility_Package.zip` (`D4_v8_NatureWater_Reviewer_Reproducibility_Package/`, 100% `SHA256SUMS_REVIEWER.json` verified). Accompanied by author-prepared **Reporting Summary draft** (`REPORTING_SUMMARY_DRAFT_D4_v8_final.pdf`, working draft only); official fillable 7-page `nr-reporting-summary-flat.pdf` (`official_reference_forms/nr-reporting-summary-flat.pdf`) completed upon peer review.
