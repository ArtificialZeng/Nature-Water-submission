"""Pre-submission file packaging for D4 v8 (Nature Water, Analysis).

STRICT GUARDRAILS:
- Read-only access to v5, v6, v7, and v8 (NEVER modifies any prior version).
- Zero new scientific iteration, zero numerical/figure/table changes.
- Local-only packaging inside D:\\AI_Science\\antigravity\\d4_v8_presubmission_package_20261128.
"""
from __future__ import annotations

import base64
import hashlib
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import pymupdf
from pypdf import PdfReader

V5_DIR = Path(r"D:\AI_Science\antigravity\d4_boost_nocturnal_river_hypoxia_20261125")
V6_DIR = Path(r"D:\AI_Science\antigravity\d4_v6_nature_water_20261128")
V7_DIR = Path(r"D:\AI_Science\antigravity\d4_v7_nature_water_20261128")
V8_DIR = Path(r"D:\AI_Science\antigravity\d4_v8_nature_water_20261128")
PKG_ROOT = Path(r"D:\AI_Science\antigravity\d4_v8_presubmission_package_20261128")
EDGE_EXE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")

PINNED_PRIOR_SHAS: dict[str, tuple[Path, str]] = {
    "v5_manuscript_pdf": (
        V5_DIR / "manuscript_d4_boost.pdf",
        "fa232d98697dd01054a985aca99cd2c76f8834500f48ebdc72ac092c388fe7fe",
    ),
    "v6_manuscript_pdf": (
        V6_DIR / "manuscript_d4_v6_nature_water.pdf",
        "c40aebf1f375108132d155e1ff8dd74ecc40afcd17b29ce3bc05fbcd9a27e372",
    ),
    "v7_manuscript_pdf": (
        V7_DIR / "manuscript_d4_v7_nature_water.pdf",
        "8e7f2609a79b8c00a855d2b94d41f24e31914cb30634f71bc6b1a657f35b66b5",
    ),
    "v8_manuscript_pdf": (
        V8_DIR / "manuscript_d4_v8_nature_water.pdf",
        "2ea80801435e1227418359abf982b55f0ba0931371cf136186191883d71f6a04",
    ),
    "v8_supplementary_pdf": (
        V8_DIR / "supplementary_d4_v8_nature_water.pdf",
        "82a67477687ca0a4c6653c7f6f47f9163237fa01928327fba207214606c3bd95",
    ),
    "v8_reporting_summary_pdf": (
        V8_DIR / "REPORTING_SUMMARY_OFFICIAL_D4_v8.pdf",
        "2399496e9ed17ccd48ad2ac72c6bb57c4dae9a42317892eace2a7ca296fa02f8",
    ),
    "v8_cover_letter_pdf": (
        V8_DIR / "COVER_LETTER_D4_v8_NATURE_WATER.pdf",
        "16b8af6be4938a4568dcb4d80d115734f81308a1915dc62a80d16fea8f446a22",
    ),
    "v8_sha256sums_json": (
        V8_DIR / "SHA256SUMS.json",
        "ede9280f41ec1c260c7bdcee6000643a487d09effa46bc3fcc2f8775a266e3e2",
    ),
}

OFFICIAL_FORM_URL = "https://www.nature.com/documents/nr-reporting-summary-flat.pdf"
OFFICIAL_FORM_REL = "official_reference_forms/nr-reporting-summary-flat.pdf"
ZIP_ROOT_NAME = "D4_v8_NatureWater_Reviewer_Reproducibility_Package"
ZIP_FILENAME = f"{ZIP_ROOT_NAME}.zip"
ZIP_DT = (2026, 11, 28, 0, 0, 0)

SOLE_AUTHOR_VERBATIM = (
    "Zijian Zeng, Institute of Computer Science and Digital Innovation, "
    "UCSI University, Kuala Lumpur, 56000, MALAYSIA; "
    "zijianzeng@foxmail.com; 1002266693@ucsiuniversity.edu.my"
)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_prior_versions_untouched() -> dict[str, dict[str, object]]:
    """Verify v5, v6, v7, and v8 exact pinned SHA-256 hashes (strictly read-only)."""
    checks: dict[str, dict[str, object]] = {}
    for key, (path, expected) in PINNED_PRIOR_SHAS.items():
        if not path.exists():
            raise FileNotFoundError(f"Pinned prior artifact missing: {path}")
        actual = sha256_file(path)
        if actual != expected:
            raise RuntimeError(f"IMMUTABILITY VIOLATION for {key} ({path}): {actual} != {expected}")
        checks[key] = {
            "path": str(path),
            "bytes": path.stat().st_size,
            "sha256": actual,
            "matches_exact_pinned_sha": True,
        }
    return checks


def verify_official_reference_form() -> dict[str, object]:
    """Verify the downloaded official 7-page Nature Portfolio Reporting Summary PDF."""
    form_path = PKG_ROOT / OFFICIAL_FORM_REL
    if not form_path.exists():
        raise FileNotFoundError(f"Official reference form missing: {form_path}")
    reader = PdfReader(str(form_path))
    doc = pymupdf.open(str(form_path))
    fitz_pages = len(doc)
    doc.close()
    pypdf_pages = len(reader.pages)
    first_page_txt = reader.pages[0].extract_text() or ""
    if pypdf_pages != 7 or fitz_pages != 7:
        raise RuntimeError(f"Expected 7 pages in official form, got pypdf={pypdf_pages}, pymupdf={fitz_pages}")
    if "Reporting Summary" not in first_page_txt or "Nature Portfolio" not in first_page_txt:
        raise RuntimeError("Official reference form failed text readability check!")
    return {
        "path": str(form_path),
        "rel_path": OFFICIAL_FORM_REL,
        "source_url": OFFICIAL_FORM_URL,
        "pages": pypdf_pages,
        "bytes": form_path.stat().st_size,
        "sha256": sha256_file(form_path),
    }


def build_figure_blocks() -> dict[str, tuple[str, str]]:
    """Build exact v8 figure captions strictly read-only from v5/v6/v8 JSON/CSV receipts."""
    r11 = json.loads((V5_DIR / "results" / "11_loro_and_sensitivity.json").read_text(encoding="utf-8"))
    r02_v6 = json.loads((V6_DIR / "results" / "02_factorial_itt_lifecycle.json").read_text(encoding="utf-8"))
    r04_v6 = json.loads((V6_DIR / "results" / "04_external_validation_suite.json").read_text(encoding="utf-8"))
    r01_v8 = json.loads((V8_DIR / "results" / "01_v8_closed_budget_audit.json").read_text(encoding="utf-8"))
    r02_v8 = json.loads((V8_DIR / "results" / "02_v8_reconciled_itt_and_kband.json").read_text(encoding="utf-8"))
    df_ledger = pd.read_csv(V8_DIR / "tables" / "table_v8_full_annual_cost_ledger.csv")

    wqp = r11["real_wqp_grab_audit"]
    us_clk = wqp["conus397_2015_2024_clock_clean"]
    uk_clk = wqp["uk_ea_wqa_clock"]["routine_statutory_2012_2024"]
    cl_all = wqp["colocated_audit"]["clean_accepted_routine_water_all"]
    nb = wqp["colocated_audit"]["threshold_neighborhood_4_to_6_mgL_clean"]

    dual_aud = r02_v8["v7_preserved_dual_sonde_complete_audit"]
    du_46 = dual_aud["usgs_dual"]["tiers"]["physical_prespec"]["predawn_2h_4_to_6"]
    dk_46 = dual_aud["uk_ea_dual"]["tiers"]["physical_prespec"]["predawn_2h_4_to_6"]
    us_sh = r01_v8["v7_preserved_visit_shift_replays"]["us_wqp_clean_2021_2023"]
    uk_sh = r01_v8["v7_preserved_visit_shift_replays"]["uk_ea_wqa_le_0p5km"]
    sub_us = df_ledger[
        (df_ledger["network"] == "USGS")
        & (df_ledger["accounting_mode"] == "strict_observed_existing_archive_H5")
        & (df_ledger["year"].str.contains("Pooled"))
    ].set_index("strategy_key")

    us5 = r11["loro_primary"]["USGS"]["thresholds"]["5"]
    uk5 = r11["loro_primary"]["EA"]["thresholds"]["5"]
    cd_us = us5["censoring_and_duration"]
    cd_uk = uk5["censoring_and_duration"]
    ded_us = r11["true_contiguous_episodes_and_delays"]["USGS"]["deduplicated_cross_day_by_threshold"]["5"]
    ded_uk = r11["true_contiguous_episodes_and_delays"]["EA"]["deduplicated_cross_day_by_threshold"]["5"]
    del_us = r11["true_contiguous_episodes_and_delays"]["USGS"]["telemetry_confirmation_delay_audit_lt5"]["by_delay_min"]
    del_uk = r11["true_contiguous_episodes_and_delays"]["EA"]["telemetry_confirmation_delay_audit_lt5"]["by_delay_min"]

    us_itt = r02_v6["networks"]["USGS"]["primary_april1_itt"]
    uk_itt = r02_v6["networks"]["EA"]["primary_april1_itt"]
    us_fa_sr = us_itt["factor_a_site_selection_contrasts"]["fixed_agency_clock"]["simple_history_vs_random"]["primary_ep_basin_year_cr1"]
    uk_fa_sr = uk_itt["factor_a_site_selection_contrasts"]["fixed_agency_clock"]["simple_history_vs_random"]["primary_ep_basin_year_cr1"]
    us_fb_s = us_itt["factor_b_background_clock_contrasts"]["within_simple_history_20pct"]
    uk_fb_s = uk_itt["factor_b_background_clock_contrasts"]["within_simple_history_20pct"]
    us25 = r04_v6["unseen_post_design_seasons"]["usgs_2025_approved_unseen"]
    ho = r04_v6["unseen_heldout_river_network"]

    return {
        "fig1_nw_v8_clocks_dual_sonde_and_closed_replay.png": (
            "Figure 1. Country-specific agency clocks, dual-sonde pre-dawn audit, and zero-overspend closed-budget archived visit-date replay.",
            (
                f"<b>a</b>, Local mean solar hour distributions of {us_clk['n_visits']:,} clean (Accepted, Routine, Water) U.S. WQP warm-season visits across {us_clk['n_sites']} rivers "
                f"(bars; median {us_clk['solar_median_hr']:.2f} h solar) and {uk_clk['n_visits']:,} official routine/statutory English EA WQA visits across {uk_clk['n_sites']:,} rivers "
                f"(step line; median {uk_clk['solar_median_hr']:.2f} h solar; {uk_clk['pct_predawn_2h']:.2f}% pre-dawn). "
                f"<b>b</b>, Daytime WQP co-location (<i>n</i> = {cl_all['n_pairs']} clean pairs, <i>r</i> = {cl_all['pearson_r']:.3f}; 4&ndash;6 mg L<sup>&minus;1</sup> {nb['binary_lt5_agreement_pct']:.1f}% agree, 0 pre-dawn pairs) "
                f"alongside physically pre-specified dual-sonde records showing Passaic (the sole U.S. horizontal reach entering 4&ndash;6 mg L<sup>&minus;1</sup>: <i>n</i> = {du_46['n_pairs']}, "
                f"{du_46['lt5_agree_pct']:.1f}% agree, &kappa; = {du_46['lt5_kappa']:.3f}, bias {du_46['bias_s1_minus_s2_mgL']:+.3f} mg L<sup>&minus;1</sup>) and 7 pre-specified same-river English pairs "
                f"(<i>n</i> = {dk_46['n_pairs']} pre-dawn 4&ndash;6 mg L<sup>&minus;1</sup> pairs across 3 reaches, {dk_46['lt5_agree_pct']:.1f}% agree, &kappa; = {dk_46['lt5_kappa']:.2f}; outcome-filtered UK 5 pairs &kappa; = 0.00). "
                f"<b>c</b>, Exact archived crew visit-date replay across {us_sh['n_real_crew_visit_days']} matched warm-season U.S. WQP ({us_sh['n_sites_with_matched_visits']} rivers) and "
                f"{uk_sh['n_real_crew_visit_days']} English EA WQA ({uk_sh['n_sites_with_matched_visits']} rivers) visit-days separating discrete field-meter readings ({us_sh['actual_field_meter_ep_per_100']:.2f}) "
                f"from same-probe counterfactual replays ({us_sh['actual_same_probe_ep_per_100']:.2f}), 30 min after sunrise (1.00&times; {us_sh['after_sr30_equal_visit_ep_per_100']:.2f}, 1.15&times; {us_sh['after_sr30_cost115x_ep_per_100']:.2f}), "
                f"and 30 min before sunrise (1.75&times; {us_sh['before_sr30_cost175x_ep_per_100']:.2f}); inset shows zero-overspend closed-budget U.S. 2022&ndash;2023 reallocation "
                f"(403/403 matched warm-season visits = 9 sonde-years [6 in 2022 + 3 in 2023] + 43 non-sonde grabs: {sub_us.loc['simple_history_sondes__agency', 'ep_per_100_paid_dayeq']:.1f} Simple / "
                f"{sub_us.loc['model_composite_sondes__agency', 'ep_per_100_paid_dayeq']:.1f} Model vs {sub_us.loc['random_sondes__agency', 'ep_per_100_paid_dayeq']:.1f} Random vs "
                f"{sub_us.loc['actual_agency_same_probe', 'ep_per_100_paid_dayeq']:.2f} Actual ep/100 paid day-eq; wide CR1 CI spans zero)."
            ),
        ),
        "fig2_nw_v8_loro_unseen_and_cross_instrument.png": (
            "Figure 2. Primary, cross-instrument dual-sonde, post-design 2025&ndash;2026, and non-overlapping USGS reach LORO validation.",
            (
                f"<b>a</b>, Primary LORO &lt;5 mg L<sup>&minus;1</sup> recall across four schedules in the screened design sample (U.S. <i>n</i> = {us5['loro_n_ref_pos']:,}; England <i>n</i> = {uk5['loro_n_ref_pos']:,}), "
                f"USGS 2025 Approved archive replay (<i>n</i> = {us25['loro']['n_loro_pos_nights']:,}), and {ho['n_unseen_sites']} non-overlapping reaches from the same USGS archive "
                f"(<i>n</i> = {ho['loro_all_2022_2025']['n_loro_pos_nights']:,}), with CR1 95% CIs. "
                "<b>b</b>, LORO recall curve relative to geometric sunrise showing peak out-of-sample recall at 0 min (sunrise) and a near-peak daylight plateau at 30 min after sunrise. "
                "<b>c</b>, Paired 30 min before sunrise minus 14:30 recall gains across anti-circularity, persistence, probe-noise, cadence downsampling, burst fault injection "
                "(open markers denote sparse English native &le;15-min specifications whose CIs span zero), two-way cross-instrument dual-sonde LORO (Passaic 1-reach &amp; UK 7 pre-specified same-river pairs), "
                "2025/2026 retrospective archive replays, and the 90 non-overlapping USGS reaches."
            ),
        ),
        "fig3_nw_v8_duration_censoring_and_delays.png": (
            "Figure 3. Three-population duration censoring, deduplicated cross-day Kaplan&ndash;Meier bounds, and confirmation-delay trade-offs.",
            (
                f"<b>a</b>, Boundary censoring composition of Population A single-night &lt;5 mg L<sup>&minus;1</sup> runs (only {cd_us['both_closed_pct']:.1f}% U.S. and {cd_uk['both_closed_pct']:.1f}% England close inside darkness). "
                f"<b>b</b>, Survival curves separating Population A naive closed runs (dotted; 1.0&ndash;2.0 h), Population B nocturnal-onset KM right-censored at sunrise (dashed), and Population C deduplicated cross-day episodes "
                f"(solid; {ded_us['n_dedup_episodes_common_nights']:,} U.S. KM median {ded_us['km_dedup_cross_day']['median_hr']:.2f} h; {ded_uk['n_dedup_episodes_common_nights']:,} England median {ded_uk['km_dedup_cross_day']['median_hr']:.2f} h) with shaded gap-bound ribbons. "
                f"<b>c</b>, Strategy-specific episodic (2&ndash;24 h) median lead time to nadir (circle) and recovery (diamond) across 30/60/120-min confirmation delays, "
                f"disclosing both +3.75/+2.00 h (60-min) and +3.00/+1.00 h (120-min) pre-nadir warning alongside &lt;2 h transient false-alarm rates ({del_us['30']['short_lt2h_false_alarm_rate_pct']:.0f}%&rarr;{del_us['60']['short_lt2h_false_alarm_rate_pct']:.0f}%&rarr;0% U.S.; "
                f"{del_uk['30']['short_lt2h_false_alarm_rate_pct']:.0f}%&rarr;{del_uk['60']['short_lt2h_false_alarm_rate_pct']:.0f}%&rarr;0% England)."
            ),
        ),
        "fig4_nw_v8_factorial_itt_lifecycle_and_validation.png": (
            "Figure 4. Decomposed 4 &times; 2 factorial on retrospective April-1 ITT cohorts, standardized lifecycle scenarios, and archive-replay validation.",
            (
                f"<b>a</b>, Complete 4 &times; 2 factorial decomposition (Site Selection &times; Background Clock) on retrospective April-1 ITT cohorts retaining partial (1&ndash;59 d) and 0-day dark stations "
                f"({us_itt['n_eval_site_years']} U.S. SY = 398 + 1 + 7; {uk_itt['n_eval_site_years']} England SY = 124 + 3 + 6). "
                f"Holding background clock fixed, simple operational sorting beats the transparent random 20% benchmark by {us_fa_sr['diff']:+.1f} (U.S., Basin CI &gt; 0) and {uk_fa_sr['diff']:+.1f} (England, conservative Basin CI [&minus;0.02, +36.26] spans zero) ep/100 day-eq, "
                f"whereas shifting background grabs to 30 min after sunrise adds only {us_fb_s['primary_ep_basin_year_cr1']['diff']:+.2f} (U.S.) and {uk_fb_s['primary_ep_basin_year_cr1']['diff']:+.2f} (England) ep/100 day-eq. "
                f"<b>b</b>, Secondary endpoints: episode miss rate vs. impaired reach coverage, showing that under the fixed-20%-sonde scenario 30 min after sunrise background grabs expand reach discovery "
                f"({us_fb_s['impaired_cov_basin_year_cr1']['diff']:+.1f} pp U.S. [Basin +4.4, +10.8], {uk_fb_s['impaired_cov_basin_year_cr1']['diff']:+.1f} pp England [Basin&times;Yr +1.2, +8.1; conservative coarse Basin &minus;1.7, +10.9 spanning zero]). "
                "<b>c</b>, Standardized cold-start multi-year lifecycle scenarios (<i>H</i> = 3 yr [72 day-eq/site, <i>K</i> = 48]; <i>H</i> = 5 yr [120 day-eq/site, <i>K</i> = 40]) "
                "and retrospective replays on USGS 2025 (Approved), USGS 2026 (Provisional), England 2026 (<i>n</i> = 25; CI [&minus;3.95, +60.45] spans zero), and 90 non-overlapping USGS reaches."
            ),
        ),
        "fig1_conus_map_and_thermal_decoupling.png": (
            "Figure S1. Archived continental daily-extremes thermal decoupling across 397 screened U.S. stations (2005&ndash;2025).",
            "Spatial distribution of within-station daily <i>d</i>(DO<sub>min</sub> &minus; DO<sub>max</sub>)/<i>dT</i> (Year &times; Month FE + log(<i>Q</i>) + log(<i>Q</i>)<sup>2</sup>) and specification robustness including USACE NID dam-free subsamples.",
        ),
        "fig3_compound_heatwave_drought.png": (
            "Figure S2. Archived asymmetric daily-extremes collapse under compound heatwave &times; low-flow drought regimes (<i>N</i> = 319 stations).",
            "Comparison of daily DO<sub>min</sub>, DO<sub>mean</sub>, DO<sub>max</sub>, and solubility-adjusted deficits across Hot-Only, Dry-Only, and Compound Hot &times; Dry regimes with HUC-2 clustered 95% CIs.",
        ),
        "fig4_biophysical_mechanism.png": (
            "Figure S3. Archived split-half diurnal amplitude, specific conductance, turbidity, and latitude stratification.",
            "Out-of-sample split-half prediction of late-period daily decoupling from early-period baseline diurnal DO swing (<i>N</i> = 271 stations) and water-chemistry/climate strata.",
        ),
        "fig5_secular_cwa_and_uk_replication.png": (
            "Figure S4. Archived 20-year secular trend audit (2005&ndash;2025, <i>N</i> = 194 stations) and UK daily-extremes 24-hour excess slope comparison.",
            "Clean Water Act baseline confounding stratified by warming rate (panel A) and 24-hour excess temperature sensitivity across 65 screened English stations (panel B).",
        ),
    }


def stage_and_zip_reviewer_package(official_form_info: dict[str, object]) -> dict[str, object]:
    """Copy v8 reviewer_reproducibility_package, update README_REVIEWER.md ONLY, regenerate SHA256SUMS_REVIEWER.json, and zip deterministically."""
    src_pkg = V8_DIR / "reviewer_reproducibility_package"
    staged_base = PKG_ROOT / "reviewer_reproducibility_package_staged"
    staged_dir = staged_base / ZIP_ROOT_NAME

    if staged_base.exists():
        shutil.rmtree(staged_base)
    staged_dir.mkdir(parents=True, exist_ok=True)

    # Copy every file except README_REVIEWER.md and SHA256SUMS_REVIEWER.json verbatim from v8
    copied_non_readme: list[str] = []
    for fp in sorted(src_pkg.rglob("*")):
        if not fp.is_file():
            continue
        rel = fp.relative_to(src_pkg).as_posix()
        if rel in ("README_REVIEWER.md", "SHA256SUMS_REVIEWER.json"):
            continue
        dest = staged_dir / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(fp, dest)
        copied_non_readme.append(rel)

    # Complete sorted file list inside the ZIP root (excluding SHA256SUMS_REVIEWER.json, plus SHA256SUMS_REVIEWER.json itself)
    all_content_rels = sorted([*copied_non_readme, "README_REVIEWER.md"])
    file_bullets = "\n".join(
        f"- `{ZIP_ROOT_NAME}/{rel}`" for rel in [*all_content_rels, "SHA256SUMS_REVIEWER.json"]
    )

    readme_synced = f"""# Reviewer Reproducibility Package — Equal-Budget Monitoring Protocols for Nocturnal River Hypoxia (`D4 v8`, *Nature Water* `Analysis`)

**Corresponding Author:** {SOLE_AUTHOR_VERBATIM}  
**Archive Root Directory:** `{ZIP_ROOT_NAME}/`  
**Uploadable Archive File:** `{ZIP_FILENAME}`  
**Companion Reporting Summary Status:** Accompanies the author-prepared **Reporting Summary draft** (`REPORTING_SUMMARY_DRAFT_D4_v8_final.pdf`, working draft only — not the publisher fillable form). Upon invitation to peer review, the corresponding author will complete and submit Springer Nature / *Nature Water*'s current official fillable 7-page Reporting Summary form (`nr-reporting-summary-flat.pdf`; `https://www.nature.com/documents/nr-reporting-summary-flat.pdf`, `https://www.nature.com/natwater/editorial-policies/reporting-standards`; official reference copy archived locally alongside the pre-submission package at `official_reference_forms/nr-reporting-summary-flat.pdf`, `{official_form_info['bytes']:,}` bytes, SHA-256 `{official_form_info['sha256']}`).

This self-contained companion archive accompanies our *Nature Water* (`Analysis`) initial submission for editorial and peer-review verification without requiring pre-acceptance public deposition (permanent open archival on Zenodo with a persistent DOI is scheduled upon acceptance). All scientific data tables, JSON audit receipts, and analysis code are bit-for-bit identical to the frozen `D4 v8` release.

## Primary Public Government Source-Data Access URLs (Open Access)

1. **USGS Water Data STAC Continuous DO (`parameter_code == "00300"`):** `https://api.waterdata.usgs.gov/stac-files/continuous/`
2. **USGS NWIS Instantaneous Values & OGC API:** `https://waterservices.usgs.gov/nwis/iv/` and `https://api.waterdata.usgs.gov/ogcapi/v0/`
3. **U.S. Water Quality Portal (`resultPhysChem`):** `https://www.waterqualitydata.us/`
4. **UK Environment Agency Hydrology API:** `https://environment.data.gov.uk/hydrology/id/stations`
5. **UK EA Water Quality Archive API v1.3.1:** `https://environment.data.gov.uk/water-quality/`

## *Nature Water* Editorial-System Attachment Guide

- **Main Manuscript (Article File):** `manuscript_d4_v8_nature_water_final.pdf`
- **Supplementary Information:** `supplementary_d4_v8_nature_water_final.pdf`
- **Cover Letter:** `COVER_LETTER_D4_v8_NATURE_WATER_FINAL.pdf`
- **Supporting / Related Draft:** `REPORTING_SUMMARY_DRAFT_D4_v8_final.pdf` (Author-prepared Reporting Summary draft — working draft only, not the publisher fillable form)
- **Supporting Reproducibility & Source-Data Archive:** `{ZIP_FILENAME}` (this archive)
- **Official Publisher Fillable Form (Upon Invitation to Peer Review):** `nr-reporting-summary-flat.pdf` (7 pages; official Nature Portfolio reference copy retained locally at `official_reference_forms/nr-reporting-summary-flat.pdf` and to be completed/submitted upon invitation to peer review)
- **Publishing Route:** Traditional Subscription Publishing (`\\$0 USD` mandatory APC) prioritized upon author review and approval; optional Gold Open Access is NOT elected.

## Directory Overview & Scientific Provenance

- `README_REVIEWER.md` — This reviewer guide (synchronized for pre-submission packaging).
- `REPRODUCIBILITY.md` — Software environment (`Python 3.12.16`, `RNG_SEED = 20261128`), public API endpoints, and standalone offline verification commands.
- `tables/` — All 16 zero-NaN source CSV tables mapped 1-to-1 to Main Tables 1–3 and Supplementary Tables S1–S12, plus the complete 450-row annual cost ledger (`table_v8_full_annual_cost_ledger.csv`: zero overspend `paid <= B_t` verified to `1e-6`, explicit `N_with_prior` / `N_no_prior`, `6 + 3 = 9 sonde-years`, `43` non-sonde grab allocation rule, and `54.80 + 38.00 = 92.80` startup derivation).
- `results/` — Structured JSON audit receipts (`01_v8_closed_budget_audit.json`, `02_v8_reconciled_itt_and_kband.json`).
- `data/` — Crossref-verified bibliography receipt (`verified_references_v8.json`).
- `scripts/` and `tests/` — Frozen `v8` scientific audit (`01`), figure/table (`02`), document-build (`03`–`05`), and verification (`test_d4_v8_pipeline.py`) provenance scripts preserved verbatim from the frozen `v8` analysis release (`scripts/03`–`05` and `test_d4_v8_pipeline.py` document the internal pre-packaging `v8` workspace build prior to relabeling the author-prepared Reporting Summary as a draft).
- `SHA256SUMS_REVIEWER.json` — Cryptographic SHA-256 manifest of all {len(all_content_rels)} content files inside `{ZIP_ROOT_NAME}/`.

## Complete File List ({len(all_content_rels) + 1} Files Total Inside `{ZIP_FILENAME}`)

{file_bullets}
"""
    (staged_dir / "README_REVIEWER.md").write_text(readme_synced, encoding="utf-8")

    # Regenerate SHA256SUMS_REVIEWER.json deterministically
    pkg_hashed: dict[str, dict[str, object]] = {}
    for rel in all_content_rels:
        fp = staged_dir / rel
        pkg_hashed[rel] = {"bytes": fp.stat().st_size, "sha256": sha256_file(fp)}

    rev_manifest = {
        "generated_utc": datetime.now(UTC).isoformat(),
        "package_version": "D4_v8_nature_water_presubmission",
        "root_folder": ZIP_ROOT_NAME,
        "n_files_hashed": len(pkg_hashed),
        "files": pkg_hashed,
    }
    (staged_dir / "SHA256SUMS_REVIEWER.json").write_text(
        json.dumps(rev_manifest, indent=2) + "\n", encoding="utf-8"
    )

    # Zip deterministically with fixed timestamps and sorted member paths
    zip_path = PKG_ROOT / ZIP_FILENAME
    all_zip_rels = sorted([*all_content_rels, "SHA256SUMS_REVIEWER.json"])
    with zipfile.ZipFile(zip_path, mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for rel in all_zip_rels:
            src_fp = staged_dir / rel
            zi = zipfile.ZipInfo(filename=f"{ZIP_ROOT_NAME}/{rel}", date_time=ZIP_DT)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o100644 << 16
            zf.writestr(zi, src_fp.read_bytes())

    # Programmatically test unpacking the ZIP to a clean temporary directory
    with tempfile.TemporaryDirectory(prefix="d4_v8_zip_verify_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        with zipfile.ZipFile(zip_path, mode="r") as zf:
            names = zf.namelist()
            zf.extractall(tmp_path)

        top_entries = sorted(p.name for p in tmp_path.iterdir())
        if top_entries != [ZIP_ROOT_NAME]:
            raise RuntimeError(f"ZIP did not unpack to single clean root folder: {top_entries}")

        unpacked_root = tmp_path / ZIP_ROOT_NAME
        unpacked_files = sorted(p.relative_to(unpacked_root).as_posix() for p in unpacked_root.rglob("*") if p.is_file())
        if unpacked_files != all_zip_rels:
            raise RuntimeError(f"Unpacked file list mismatch: {len(unpacked_files)} vs {len(all_zip_rels)}")

        for name in names:
            base = Path(name).name
            if base.startswith(".") or base in ("Thumbs.db", "desktop.ini") or "__MACOSX" in name or "__pycache__" in name:
                raise RuntimeError(f"Junk/hidden file in ZIP: {name}")

        unpacked_manifest = json.loads((unpacked_root / "SHA256SUMS_REVIEWER.json").read_text(encoding="utf-8"))
        if unpacked_manifest["n_files_hashed"] != len(all_content_rels):
            raise RuntimeError("SHA256SUMS_REVIEWER.json count mismatch after unpack!")
        for rel, info in unpacked_manifest["files"].items():
            actual_sha = sha256_file(unpacked_root / rel)
            if actual_sha != info["sha256"]:
                raise RuntimeError(f"Unpacked SHA mismatch for {rel}: {actual_sha} != {info['sha256']}")

    return {
        "zip_path": str(zip_path),
        "zip_filename": ZIP_FILENAME,
        "zip_root": ZIP_ROOT_NAME,
        "zip_bytes": zip_path.stat().st_size,
        "zip_sha256": sha256_file(zip_path),
        "n_total_files_in_zip": len(all_zip_rels),
        "n_hashed_content_files": len(all_content_rels),
        "all_zip_rels": all_zip_rels,
        "reviewer_manifest_sha256": sha256_file(staged_dir / "SHA256SUMS_REVIEWER.json"),
    }


def write_synced_markdown_documents(
    official_form_info: dict[str, object], zip_info: dict[str, object]
) -> None:
    """Create the four synced final pre-submission Markdown files strictly from v8 read-only sources."""
    # 1. REPORTING_SUMMARY_DRAFT_D4_v8_final.md
    rs_src = (V8_DIR / "REPORTING_SUMMARY_OFFICIAL_D4_v8.md").read_text(encoding="utf-8")
    rs_lines = rs_src.splitlines()
    # Replace title & Form Note (lines 1-9), preserve all checklist sections verbatim except syncing archive path
    idx_sep = rs_lines.index("---")
    rs_body = "\n".join(rs_lines[idx_sep + 1 :])
    rs_body = rs_body.replace(
        "## Reporting Summary",
        "## Reporting Summary Draft (Mirrored Nature Portfolio Checklist Structure)",
        1,
    )
    rs_body = rs_body.replace(
        "`reviewer_reproducibility_package/`",
        f"`{ZIP_FILENAME}` (`{ZIP_ROOT_NAME}/`)",
    )
    rs_draft_md = f"""# Reporting Summary Draft (Author-Prepared Working Draft — Not the Publisher Fillable Form)

> **PRE-SUBMISSION WORKING DRAFT NOTICE:** This document is an **author-prepared Reporting Summary draft** provided strictly as a working checklist for initial editorial review. It is **NOT** the publisher-issued fillable PDF form. If the manuscript advances to peer review, the corresponding author (`Zijian Zeng`) will complete and submit Springer Nature / *Nature Water*'s current official fillable 7-page Reporting Summary form (`https://www.nature.com/documents/nr-reporting-summary-flat.pdf`, `https://www.nature.com/natwater/editorial-policies/reporting-standards`; official 7-page reference copy archived locally at `{OFFICIAL_FORM_REL}`, `{official_form_info['bytes']:,}` bytes, SHA-256 `{official_form_info['sha256']}`).

**Corresponding author(s):** {SOLE_AUTHOR_VERBATIM}  
**Last updated by author(s):** 2026-11-28  
**Manuscript Title:** *Equal-budget monitoring protocols for nocturnal river hypoxia across U.S. and English networks* (*Nature Water*, `Analysis`)  
**Document Role:** Author-Prepared Reporting Summary Draft (`REPORTING_SUMMARY_DRAFT_D4_v8_final.pdf`; Supporting / Related Draft at Initial Submission; Official Publisher Fillable Form `nr-reporting-summary-flat.pdf` Completed Upon Invitation to Peer Review)

---
{rs_body}
"""
    (PKG_ROOT / "REPORTING_SUMMARY_DRAFT_D4_v8_final.md").write_text(rs_draft_md, encoding="utf-8")

    # 2. manuscript_d4_v8_nature_water_final.md (ZERO scientific/body/abstract/table/figure changes!)
    ms_src = (V8_DIR / "manuscript_d4_v8_nature_water.md").read_text(encoding="utf-8")
    old_rs_block = (
        "## Reporting Summary\n\n"
        "An official-template *Nature Portfolio Reporting Summary* reproducing all verbatim April 2023 "
        "Ecological, Evolutionary & Environmental Sciences headings, checklist prompts, and checkboxes "
        "accompanies this submission as `REPORTING_SUMMARY_OFFICIAL_D4_v8.pdf`."
    )
    new_rs_block = (
        "## Reporting Summary\n\n"
        "An author-prepared **Reporting Summary draft** accompanies this initial submission as "
        "`REPORTING_SUMMARY_DRAFT_D4_v8_final.pdf` (working draft only — not the publisher fillable form). "
        "Upon invitation to peer review, the corresponding author will complete and submit Springer Nature / "
        "*Nature Water*'s current official fillable 7-page Reporting Summary form "
        "(`nr-reporting-summary-flat.pdf`; `https://www.nature.com/documents/nr-reporting-summary-flat.pdf` and "
        "`https://www.nature.com/natwater/editorial-policies/reporting-standards`; official reference copy included locally)."
    )
    if old_rs_block not in ms_src:
        raise RuntimeError("Could not locate exact Reporting Summary block in v8 manuscript!")
    ms_final = ms_src.replace(old_rs_block, new_rs_block, 1)
    # Also note uploadable zip archive name cleanly in Data availability (after Methods; zero impact on body word count)
    old_da_tail = (
        "are bundled in the self-contained companion archive `reviewer_reproducibility_package/` "
        "uploaded for editorial and peer-review inspection upon submission"
    )
    new_da_tail = (
        f"are bundled in the self-contained companion archive `{ZIP_FILENAME}` "
        "(unpacking to `D4_v8_NatureWater_Reviewer_Reproducibility_Package/`, corresponding to `reviewer_reproducibility_package/`) "
        "uploaded for editorial and peer-review inspection upon submission"
    )
    if old_da_tail not in ms_final:
        raise RuntimeError("Could not locate Data availability anchor in v8 manuscript!")
    ms_final = ms_final.replace(old_da_tail, new_da_tail, 1)
    (PKG_ROOT / "manuscript_d4_v8_nature_water_final.md").write_text(ms_final, encoding="utf-8")

    # 3. supplementary_d4_v8_nature_water_final.md (ZERO scientific table/figure/note changes!)
    si_src = (V8_DIR / "supplementary_d4_v8_nature_water.md").read_text(encoding="utf-8")
    si_addition = (
        f"\n4. **Pre-submission ZIP & Reporting Summary draft:** Packaged as `{ZIP_FILENAME}` "
        f"(`{ZIP_ROOT_NAME}/`, 100% `SHA256SUMS_REVIEWER.json` verified). Accompanied by author-prepared "
        f"**Reporting Summary draft** (`REPORTING_SUMMARY_DRAFT_D4_v8_final.pdf`, working draft only); "
        f"official fillable 7-page `nr-reporting-summary-flat.pdf` (`{OFFICIAL_FORM_REL}`) completed upon peer review.\n"
    )
    si_final = si_src.rstrip() + si_addition
    (PKG_ROOT / "supplementary_d4_v8_nature_water_final.md").write_text(si_final, encoding="utf-8")

    # 4. COVER_LETTER_D4_v8_NATURE_WATER_FINAL.md
    zip_file_list_compact = (
        "`README_REVIEWER.md`, `REPRODUCIBILITY.md`, `SHA256SUMS_REVIEWER.json`, "
        "`data/verified_references_v8.json`, "
        "`results/01_v8_closed_budget_audit.json`, `results/02_v8_reconciled_itt_and_kband.json`, "
        "`scripts/01_v8_audit_budget_ledger_and_reconcile.py`, `scripts/02_v8_generate_figures_and_tables.py`, "
        "`scripts/03_v8_generate_all_documents.py`, `scripts/04_v8_compile_pdfs_and_renders.py`, "
        "`scripts/05_v8_build_reviewer_package_and_manifest.py`, "
        "`tables/table1_nw_v8_loro_cross_network.csv`, `tables/table2_nw_v8_robustness_and_validation.csv`, "
        "`tables/table3_nw_v8_factorial_itt.csv`, `tables/table_s1_v8_station_coverage_attrition.csv`, "
        "`tables/table_s2_v8_coverage_by_cadence_month.csv`, `tables/table_s3_v8_wqp_metadata_audit.csv`, "
        "`tables/table_s4_v8_dual_sonde_exclusion_funnel.csv`, `tables/table_s5_v8_dual_sonde_unfiltered_vs_filtered.csv`, "
        "`tables/table_s6_v8_archived_visit_replay_summary.csv`, `tables/table_s7_v8_censoring_km_duration.csv`, "
        "`tables/table_s8_v8_itt_reconciliation_and_freeze.csv`, `tables/table_s9_v8_factorial_contrasts_and_itt_sensitivity.csv`, "
        "`tables/table_s10_v8_unified_lifecycle_budgets.csv`, `tables/table_s11_v8_external_validation.csv`, "
        "`tables/table_s12_v8_archived_thermal_decoupling.csv`, `tables/table_v8_full_annual_cost_ledger.csv`, "
        "`tests/test_d4_v8_pipeline.py`"
    )

    cover_md = f"""# Cover Letter — Submission to *Nature Water* (Analysis)

**Date:** 28 November 2026  
**To:** The Editors, *Nature Water*  
**From:** {SOLE_AUTHOR_VERBATIM}  
**Manuscript Title:** *Equal-budget monitoring protocols for nocturnal river hypoxia across U.S. and English networks*  
**Article Type:** Analysis (`https://www.nature.com/natwater/content`; `https://www.nature.com/natwater/submission-guidelines/initial-formatting`)  
**Publishing Option Prioritized:** **Traditional Subscription Publishing (\\$0 USD mandatory APC)** *(prioritized contingent on final corresponding-author review and approval; `https://www.nature.com/natwater/submission-guidelines/publishing-options`). Optional Gold Open Access via Springer Nature Open Choice (list APC approx. \\$12,850 USD / €10,850 EUR / £9,390 GBP upon acceptance) is listed separately for transparency and is **NOT** elected.*

---

Dear Editors of *Nature Water*,

I am pleased to submit the original **Analysis** manuscript *"Equal-budget monitoring protocols for nocturnal river hypoxia across U.S. and English networks"* for consideration in *Nature Water*.

While global syntheses show that river hypoxia frequently initiates at night and multi-catchment UK audits (Elfferich et al., 2024) document how daytime measurement clocks bias river water-quality interpretation, water agencies lack non-circular, zero-overspend budget-closed evidence on *which* monitoring redesign maximizes verified hypoxia detection per standardized visit-equivalent—and how much gain arises from sonde placement rules versus shifting background grab sampling clocks. Across a **screened design sample (139 U.S. USGS and 65 English Environment Agency river stations)** paired with 246,517 official routine grab records—extended via retrospective replays frozen on historical observation windows across 2025–2026 seasons, 90 non-overlapping free-flowing USGS reaches, unfiltered and physically pre-specified dual-sonde audits across 22 candidate pairs, and a zero-overspend closed-budget annual cost ledger on exact archived agency crew visit dates—three findings make this Analysis well suited for *Nature Water*:

1. **Clean 4 × 2 Factorial Unbundling with Conservative Spatial Inference:** On retrospective April-1 intent-to-treat cohorts retaining partial (1–59 d) and completely dark (0 d) stations (exact reconciliation: 406 = 398 + 1 + 7 U.S.; 133 = 124 + 3 + 6 England), sorting virtual 12-visit prior-year routine daytime histories by simple hypoxia frequency and minimum DO captures 95%–99% of composite-model yields and drives >98% of episode gains over a transparent random-placement benchmark (41.1 vs 13.8 U.S.; 29.4 vs 11.3 England ep/100 paid day-eq), replicating with strictly positive spatial CIs across USGS 2025 Approved, USGS 2026 Provisional, and 90 non-overlapping USGS reaches while transparently disclosing that conservative coarse-cluster English spatial CIs span zero ([-0.02, +36.26] primary; [-3.95, +60.45] 2026).
2. **Auditable Zero-Overspend Resource Closure Exposes a Budget-Composition Trade-Off:** Closing the observed 2022–2023 U.S. WQP matched warm-season visit budget with strict zero overspend (`paid <= B_t`) and zero cool-season extrapolation (403 matched warm-season visits -> 9 sonde-years [6 in 2022 + 3 in 2023] + 43 non-sonde grabs = 403.00/403.00 at standardized $K = 40$ day-eq sonde-yr$^{-1}$) preserves large point-estimate episode gains (120.7 Simple History / 147.1 Model vs 28.1 Random vs 2.48 Actual ep/100 paid day-eq) across 3-year cold-start, startup-amortized (92.80 day-eq), and $K = 24\\text{{–}}60$ cost bands, while honestly showing wide CR1 intervals on 9 sonde-years and revealing that dedicating 89% of a sparse ~5-visit/site-yr warm-season budget to sondes restricts uninstrumented reach discovery unless background screening visits are protected.
3. **Distinct Operational Roles for 30 min after Sunrise Grabs & Honest Cross-Instrument Boundaries:** Sampling at 30 min after sunrise (unambiguous post-sunrise daylight) outperforms current agency clocks and 30 min before sunrise shifts in grab-only scenarios, and under the fixed-20%-sonde budget scenario lifts impaired reach coverage (+7.6 pp U.S. [Basin +4.4, +10.8]; +4.6 pp England [Basin×Yr +1.2, +8.1; coarse spatial Basin −1.7, +10.9 spanning zero]). Unfiltered and physically pre-specified dual-sonde audits strictly separate simultaneous point-classification false alarms from night-level cross-probe LORO false alarms, transparently separating Passaic's single-reach U.S. near-threshold support ($n = 581$, 71.9% agree, $\\kappa = 0.408$ at 4–6 mg L$^{{-1}}$) from English same-river heterogeneity and outcome-filtered majority-class agreement ($\\kappa = 0.000$).

The submission conforms to *Nature Water* `Analysis` formatting: unreferenced 149-word Abstract (100–150 words), unheaded Introduction, Main Body $\\le 4,000$ words, 7 main display items (4 Figures + 3 Tables $\\le 8$), Discussion without subheadings, ordered *Nature* superscript references (1–18, 100% Crossref verified), uniquely numbered Supplementary Tables S1–S12 aligned 1-to-1 with zero-NaN CSV files, an author-prepared **Reporting Summary draft** (`REPORTING_SUMMARY_DRAFT_D4_v8_final.pdf`), and a self-contained uploadable reproducibility ZIP archive (`{ZIP_FILENAME}`).

## Editorial System Attachment & Source-Data Manifest

| Submission Item / File | Editorial System Action & Timing | Role / Scope |
|---|---|---|
| `manuscript_d4_v8_nature_water_final.pdf` | **Upload at initial submission** | Main Manuscript (*Nature Water* `Analysis`, 13 pages, 4 Figs + 3 Tables) |
| `supplementary_d4_v8_nature_water_final.pdf` | **Upload at initial submission** | Supplementary Information (Notes 1–10, Tables S1–S12, Figs S1–S4) |
| `COVER_LETTER_D4_v8_NATURE_WATER_FINAL.pdf` | **Upload at initial submission** | Cover Letter, attachment manifest, & publishing-option declaration |
| `REPORTING_SUMMARY_DRAFT_D4_v8_final.pdf` | **Upload at initial submission** (Supporting / Related draft) | Author-prepared **Reporting Summary draft** (working draft only — not the publisher fillable form) |
| `{ZIP_FILENAME}` | **Upload at initial submission** (Supporting Reproducibility / Source-Data ZIP) | Self-contained 28-file reviewer archive (`{ZIP_ROOT_NAME}/`, SHA-256 verified; Zenodo DOI scheduled upon acceptance) |
| `nr-reporting-summary-flat.pdf` (7 pages; local reference `{OFFICIAL_FORM_REL}`) | **Complete & submit upon invitation to peer review** | Official Nature Portfolio fillable Reporting Summary form (`https://www.nature.com/documents/nr-reporting-summary-flat.pdf`; `https://www.nature.com/natwater/editorial-policies/reporting-standards`) |

**Primary Public Source-Data Access URLs (Open Access):** USGS Water Data STAC (`https://api.waterdata.usgs.gov/stac-files/continuous/`), USGS NWIS IV & OGC API (`https://waterservices.usgs.gov/nwis/iv/`, `https://api.waterdata.usgs.gov/ogcapi/v0/`), U.S. Water Quality Portal (`https://www.waterqualitydata.us/`), UK Environment Agency Hydrology API (`https://environment.data.gov.uk/hydrology/id/stations`), and UK EA Water Quality Archive API v1.3.1 (`https://environment.data.gov.uk/water-quality/`).

**Complete Reviewable File List Inside `{ZIP_FILENAME}` ({zip_info['n_total_files_in_zip']} files under `{ZIP_ROOT_NAME}/`):** {zip_file_list_compact}.

**Disclosure on AI-assisted tools:** AI-assisted coding, statistical engineering, and editorial tools assisted in preparing the analysis scripts, verification tests, and manuscript drafts. Automated tests verify numerical closure and internal consistency; final manual verification of all scientific claims and submission approval remain the sole responsibility of the corresponding author prior to formal submission.

Thank you for considering this manuscript for publication in *Nature Water* under the **Traditional Subscription Publishing route (\\$0 USD mandatory APC)** (optional Gold Open Access is not elected).

Sincerely,

**Zijian Zeng**  
Institute of Computer Science and Digital Innovation, UCSI University, Kuala Lumpur, 56000, MALAYSIA  
Email: zijianzeng@foxmail.com; 1002266693@ucsiuniversity.edu.my
"""
    (PKG_ROOT / "COVER_LETTER_D4_v8_NATURE_WATER_FINAL.md").write_text(cover_md, encoding="utf-8")


# --- HTML / PDF Compilation Engine (faithful to v8 04_v8_compile_pdfs_and_renders.py) ---


def _extract_braced(s: str, start: int) -> tuple[str, int]:
    depth, i = 0, start
    while i < len(s):
        if s[i] == "{":
            depth += 1
        elif s[i] == "}":
            depth -= 1
            if depth == 0:
                return s[start + 1 : i], i + 1
        i += 1
    return s[start + 1 :], len(s)


def _tex_to_html(expr: str) -> str:
    s = expr.strip()
    while r"\frac{" in s:
        idx = s.index(r"\frac{")
        num, nxt = _extract_braced(s, idx + len(r"\frac"))
        den, end = _extract_braced(s, nxt) if nxt < len(s) and s[nxt] == "{" else ("", nxt)
        s = s[:idx] + f"({num}) / ({den})" + s[end:]
    for macro, pre, post in [
        (r"\text{", '<span class="rm">', "</span>"),
        (r"\mathrm{", '<span class="rm">', "</span>"),
        (r"\mathcal{", '<span class="rm">', "</span>"),
        (r"\mathbf{", "<b>", "</b>"),
    ]:
        while macro in s:
            idx = s.index(macro)
            inner, end = _extract_braced(s, idx + len(macro) - 1)
            s = s[:idx] + f"{pre}{inner}{post}" + s[end:]
    replacements = [
        (r"{,}", ","), (r"^\circ", "&deg;"), (r"^{\circ}", "&deg;"),
        (r"\times", "&times;"), (r"\cdot", "&middot;"), (r"\pm", "&plusmn;"),
        (r"\le", "&le;"), (r"\ge", "&ge;"), (r"\neq", "&ne;"), (r"\approx", "&approx;"),
        (r"\to", "&rarr;"), (r"\rightarrow", "&rarr;"), (r"\in", "&isin;"),
        (r"\lfloor", "&lfloor;"), (r"\rfloor", "&rfloor;"), (r"\mid", "|"),
        (r"\sigma", "&sigma;"), (r"\kappa", "&kappa;"), (r"\mu", "&mu;"),
        (r"\tau", "&tau;"), (r"\lambda", "&lambda;"), (r"\Delta", "&Delta;"),
        (r"\bar{x}", "x&#772;"), (r"\log", "log"), (r"\min", "min"), (r"\max", "max"),
        (r"\{", "{"), (r"\}", "}"), (r"\,", "&thinsp;"), (r"\ ", " "),
    ]
    for old, new in replacements:
        s = s.replace(old, new)
    for sym, tag in [("_", "sub"), ("^", "sup")]:
        while f"{sym}{{" in s:
            idx = s.index(f"{sym}{{")
            inner, end = _extract_braced(s, idx + 1)
            s = s[:idx] + f"<{tag}>{inner}</{tag}>" + s[end:]
    s = re.sub(r"_([A-Za-z0-9+\-]+|&[a-z]+;)", r"<sub>\1</sub>", s)
    s = re.sub(r"\^([A-Za-z0-9+\-*]+)", r"<sup>\1</sup>", s)
    parts = re.split(r"(<[^>]+>)", s)
    for i in range(0, len(parts), 2):
        parts[i] = parts[i].replace("-", "&minus;")
    return "".join(parts)


def _inline_md(text: str) -> str:
    tokens: list[str] = []

    def stash(html_frag: str) -> str:
        idx = len(tokens)
        tokens.append(html_frag)
        return f"\x00TOK{idx}\x00"

    text = text.replace(r"\$", "\x00DOLLAR\x00")
    text = text.replace("`[x]`", stash('<span class="chk chk-on">&#9745;</span>'))
    text = text.replace("`[ ]`", stash('<span class="chk chk-off">&#9744;</span>'))
    text = re.sub(r"<sup>([^<]+)</sup>", lambda m: stash(f'<sup class="cite">{html.escape(m.group(1))}</sup>'), text)
    text = re.sub(r"`([^`]+)`", lambda m: stash(f"<code>{html.escape(m.group(1))}</code>"), text)
    text = re.sub(r"\$([^$\n]+)\$", lambda m: stash(f'<span class="math">{_tex_to_html(m.group(1))}</span>'), text)
    escaped = html.escape(text).replace("\x00DOLLAR\x00", "$")
    escaped = re.sub(r"\*\*\*([^*]+?)\*\*\*", r"<strong><em>\1</em></strong>", escaped)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"(?<!\*)\*([^*]+?)\*(?!\*)", r"<em>\1</em>", escaped)
    for i, frag in enumerate(tokens):
        escaped = escaped.replace(f"\x00TOK{i}\x00", frag)
    return escaped


def _resolve_fig_path(fname: str) -> Path | None:
    p8 = V8_DIR / "figures" / fname
    if p8.exists():
        return p8
    p5 = V5_DIR / "figures" / fname
    if p5.exists():
        return p5
    return None


def _embed_figure_html(fname: str, figure_blocks: dict[str, tuple[str, str]]) -> str:
    img_path = _resolve_fig_path(fname)
    if img_path is None:
        return ""
    b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
    title_html, caption_html = figure_blocks[fname]
    alt_txt = re.sub(r"<[^>]+>", "", title_html)
    return (
        f'<figure class="pub-fig">'
        f'<img src="data:image/png;base64,{b64}" alt="{html.escape(alt_txt)}" />'
        f"<figcaption><strong>{title_html}</strong> {caption_html}</figcaption>"
        f"</figure>"
    )


def convert_md_to_html(
    md_text: str,
    running_header: str,
    doc_title: str,
    figure_blocks: dict[str, tuple[str, str]],
    doc_kind: str = "manuscript",
) -> str:
    lines = md_text.splitlines()
    body: list[str] = []
    if doc_kind == "reporting_summary":
        body.append(
            '<div class="draft-banner">'
            "AUTHOR-PREPARED WORKING DRAFT &mdash; REPORTING SUMMARY DRAFT (NOT THE PUBLISHER FILLABLE FORM)"
            "</div>"
        )
    inserted_figs: set[str] = set()
    i, n = 0, len(lines)

    while i < n:
        stripped = lines[i].strip()
        if not stripped:
            i += 1
            continue
        m_fig = re.match(r"^<!--\s*FIGURE:([A-Za-z0-9_.\-]+)\s*-->$", stripped)
        if m_fig:
            fname = m_fig.group(1)
            if fname in figure_blocks and fname not in inserted_figs and _resolve_fig_path(fname) is not None:
                body.append(_embed_figure_html(fname, figure_blocks))
                inserted_figs.add(fname)
            i += 1
            continue
        if stripped == "---":
            body.append("<hr />")
            i += 1
            continue
        if stripped.startswith("> "):
            bq_lines = []
            while i < n and lines[i].strip().startswith("> "):
                bq_lines.append(_inline_md(lines[i].strip()[2:]))
                i += 1
            body.append(f'<div class="draft-notice">{" ".join(bq_lines)}</div>')
            continue
        if stripped.startswith("$$") and stripped.endswith("$$") and len(stripped) > 4:
            body.append(f'<div class="eq-block">{_tex_to_html(stripped[2:-2].strip())}</div>')
            i += 1
            continue
        m_h = re.match(r"^(#{1,3})\s+(.*)$", stripped)
        if m_h:
            lvl = len(m_h.group(1))
            cls = ' class="paper-title"' if lvl == 1 else ""
            body.append(f"<h{lvl}{cls}>{_inline_md(m_h.group(2))}</h{lvl}>")
            i += 1
            continue
        if stripped.startswith("|") and i + 1 < n and re.match(r"^\|\s*:?---", lines[i + 1].strip()):
            tbl_lines = [stripped]
            i += 1
            while i < n and lines[i].strip().startswith("|"):
                tbl_lines.append(lines[i].strip())
                i += 1
            headers = [c.strip() for c in tbl_lines[0].strip("|").split("|")]
            aligns = [c.strip() for c in tbl_lines[1].strip("|").split("|")]
            col_cls = [
                "center" if (a.startswith(":") and a.endswith(":")) else ("right" if a.endswith(":") else "left")
                for a in aligns
            ]
            th_html = "".join(
                f'<th class="{col_cls[idx] if idx < len(col_cls) else "left"}">{_inline_md(h)}</th>'
                for idx, h in enumerate(headers)
            )
            rows_html = []
            for rln in tbl_lines[2:]:
                cells = [c.strip() for c in rln.strip("|").split("|")]
                row_cls = ' class="subhead-row"' if (len(cells) > 0 and cells[0].startswith("**Panel ")) else ""
                tds = "".join(
                    f'<td class="{col_cls[idx] if idx < len(col_cls) else "left"}">{_inline_md(c)}</td>'
                    for idx, c in enumerate(cells)
                )
                rows_html.append(f"<tr{row_cls}>{tds}</tr>")
            body.append(
                f'<div class="table-wrap"><table><thead><tr>{th_html}</tr></thead>'
                f'<tbody>{"".join(rows_html)}</tbody></table></div>'
            )
            continue
        if stripped.startswith("- "):
            items = []
            while i < n and lines[i].strip().startswith("- "):
                items.append(f"<li>{_inline_md(lines[i].strip()[2:])}</li>")
                i += 1
            body.append(f"<ul>{''.join(items)}</ul>")
            continue
        m_ol = re.match(r"^(\d+)\.\s+", stripped)
        if m_ol:
            start_num = int(m_ol.group(1))
            items = []
            while i < n and re.match(r"^\d+\.\s+", lines[i].strip()):
                items.append(f"<li>{_inline_md(re.sub(r'^\d+\.\s+', '', lines[i].strip()))}</li>")
                i += 1
            start_attr = f' start="{start_num}"' if start_num != 1 else ""
            body.append(f"<ol{start_attr}>{''.join(items)}</ol>")
            continue
        para_lines = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if not nxt or nxt == "---" or nxt.startswith(("#", "|", "- ", "> ", "$$", "<!--")) or re.match(r"^\d+\.\s+", nxt):
                break
            para_lines.append(nxt)
            i += 1
        joined = ""
        for idx_p, pl in enumerate(para_lines):
            if idx_p > 0:
                joined += "<br />" if lines[i - len(para_lines) + idx_p - 1].endswith("  ") else " "
            joined += _inline_md(pl)
        para_raw = " ".join(para_lines)
        p_cls = (
            ' class="table-caption"'
            if para_raw.startswith("**Table ")
            else (
                ' class="table-notes"'
                if para_raw.startswith(("*Notes:*", "*Source:*", "*Two-way", "*Telemetry"))
                else (
                    ' class="author-block"'
                    if ("UCSI University" in para_raw and doc_kind == "manuscript")
                    else (
                        ' class="manifest-list"'
                        if doc_kind == "cover_letter"
                        and para_raw.startswith(
                            ("**Primary Public Source-Data", "**Complete Reviewable File List", "**Date:**")
                        )
                        else ""
                    )
                )
            )
        )
        body.append(f"<p{p_cls}>{joined}</p>")

    font_size = "9.0pt" if doc_kind == "cover_letter" else ("8.65pt" if doc_kind == "reporting_summary" else "9.15pt")
    line_ht = "1.34" if doc_kind == "cover_letter" else "1.38"
    margin_css = "0.58in 0.60in 0.60in 0.60in" if doc_kind == "cover_letter" else "0.58in 0.50in 0.64in 0.50in"
    tbl_font = (
        "5.65pt"
        if doc_kind == "supplementary"
        else ("7.45pt" if doc_kind == "reporting_summary" else ("7.2pt" if doc_kind == "cover_letter" else "6.45pt"))
    )
    title_accent = "#9a3412" if doc_kind == "reporting_summary" else "#0b2545"
    cover_extra_css = (
        """
    h2 { page-break-before: always; }
    p.manifest-list { text-align: left; font-size: 8.1pt; line-height: 1.35; }
    table td:nth-child(1), table th:nth-child(1) { width: 40%; }
    table td:nth-child(2), table th:nth-child(2) { width: 22%; }
    table td:nth-child(3), table th:nth-child(3) { width: 38%; }
    table td code { font-size: 6.1pt; word-break: normal; overflow-wrap: anywhere; }
    table th, table td { padding: 2.2pt 2.6pt; }
    table { line-height: 1.22; }
    """
        if doc_kind == "cover_letter"
        else ""
    )
    css = f"""
    @page {{
      size: letter;
      margin: {margin_css};
      @top-right {{ content: "{running_header}"; font-family: Georgia, "Times New Roman", serif; font-size: 7.3pt; color: #555; }}
      @bottom-center {{ content: "Page " counter(page) " of " counter(pages); font-family: Georgia, "Times New Roman", serif; font-size: 7.7pt; color: #555; }}
    }}
    @page :first {{ @top-right {{ content: normal; }} }}
    body {{ font-family: Georgia, "Times New Roman", serif; font-size: {font_size}; line-height: {line_ht}; color: #1a1a1a; max-width: 100%; }}
    .draft-banner {{ background: #fff7ed; color: #9a3412; border: 1.5pt solid #c2410c; font-family: "Segoe UI", Arial, sans-serif; font-size: 8.6pt; font-weight: 700; letter-spacing: 0.4pt; text-align: center; padding: 4.5pt 8pt; margin: 0 0 7pt 0; }}
    .draft-notice {{ background: #fefce8; border-left: 3pt solid #b45309; padding: 5.5pt 8pt; margin: 4pt 0 7pt 0; font-size: 8.1pt; line-height: 1.32; color: #451a03; text-align: left; }}
    h1.paper-title {{ font-size: {"13.2pt" if doc_kind == "reporting_summary" else ("13.4pt" if doc_kind == "cover_letter" else "14.4pt")}; line-height: 1.24; margin: 0 0 6pt 0; color: {title_accent}; border-bottom: 1.6pt solid {title_accent}; padding-bottom: 5pt; }}
    p.author-block {{ font-size: 8.7pt; line-height: 1.35; color: #1e293b; text-align: left; margin: 0 0 6pt 0; }}
    h2 {{ font-size: {"10.2pt" if doc_kind == "cover_letter" else "10.6pt"}; color: {title_accent}; margin: {"2pt" if doc_kind == "cover_letter" else "9.5pt"} 0 4.5pt 0; border-bottom: 0.6pt solid #cbd5e1; padding-bottom: 2pt; page-break-after: avoid; }}
    h3 {{ font-size: 9.4pt; color: #1e3a5f; margin: 7.5pt 0 3pt 0; page-break-after: avoid; }}
    p {{ margin: 0 0 {"4.5pt" if doc_kind == "cover_letter" else "4.6pt"} 0; text-align: justify; }}
    p.table-caption {{ font-size: 8.2pt; margin: 7.5pt 0 3.0pt 0; color: #0b2545; text-align: left; page-break-after: avoid; }}
    p.table-notes {{ font-size: 7.0pt; color: #475569; margin: 2pt 0 6.5pt 0; text-align: left; }}
    ul, ol {{ margin: 3pt 0 5pt 15pt; padding: 0; }}
    li {{ margin: 0 0 2.5pt 0; text-align: justify; }}
    code {{ font-family: Consolas, "Courier New", monospace; font-size: {"6.7pt" if doc_kind == "cover_letter" else "7.0pt"}; background: #f1f5f9; padding: 0.4pt 1.4pt; border-radius: 2pt; }}
    hr {{ border: 0; border-top: 0.6pt solid #cbd5e1; margin: 5.5pt 0; }}
    .chk {{ font-family: "Segoe UI Symbol", "DejaVu Sans", sans-serif; font-size: 10pt; vertical-align: middle; margin-right: 2pt; }}
    .chk-on {{ color: #0f766e; font-weight: bold; }}
    .chk-off {{ color: #64748b; }}
    .math {{ font-family: "Cambria Math", Georgia, serif; font-style: italic; }}
    .math .rm {{ font-style: normal; }}
    sup, sub {{ white-space: nowrap; font-size: 72%; line-height: 0; }}
    sup.cite {{ color: #0b2545; font-weight: 600; }}
    .table-wrap {{ margin: 3.0pt 0 5.0pt 0; }}
    table {{ width: 100%; border-collapse: collapse; font-size: {tbl_font}; line-height: 1.18; border-top: 1.3pt solid #0f172a; border-bottom: 1.3pt solid #0f172a; }}
    thead {{ display: table-header-group; }}
    tr {{ page-break-inside: avoid; }}
    thead tr {{ border-bottom: 0.8pt solid #334155; background: #f8fafc; }}
    tr.subhead-row td {{ background: #eef2f7; font-weight: bold; border-top: 0.7pt solid #94a3b8; }}
    th, td {{ padding: 1.8pt 2.0pt; vertical-align: top; }}
    td .math, th .math {{ white-space: nowrap; }}
    tbody tr:nth-child(even) {{ background: #fbfdff; }}
    th.left, td.left {{ text-align: left; }}
    th.center, td.center {{ text-align: center; }}
    th.right, td.right {{ text-align: right; }}
    figure.pub-fig {{ margin: 7.5pt 0 7.5pt 0; padding: 4.5pt; border: 0.5pt solid #e2e8f0; background: #ffffff; page-break-inside: avoid; text-align: center; }}
    figure.pub-fig img {{ max-width: 100%; max-height: 3.80in; height: auto; display: block; margin: 0 auto 4.0pt auto; }}
    figure.pub-fig figcaption {{ font-size: 7.2pt; line-height: 1.26; color: #334155; text-align: left; }}
    {cover_extra_css}
    """
    return (
        f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8' />"
        f"<title>{html.escape(doc_title)}</title><style>{css}</style></head>"
        f"<body>{''.join(body)}</body></html>"
    )


def verify_pdf_zero_leaks(pdf_path: Path) -> tuple[int, list[str]]:
    reader = PdfReader(str(pdf_path))
    full_txt = "\n".join((p.extract_text() or "") for p in reader.pages)
    bad_patterns = [
        r"\\[A-Za-z]+", r"\$\$", r"\*\*", r"\|---", r"\^°", r"\{,\}",
        r"DO_min", r"DO_max", r"DO_sat", r"fig[1-5]_[a-z0-9_]+\.png",
        r"Track\s+[AB]", r"Target\s+Journal", r"&amp;", r"<sup>", r"</sup>",
        r"REPORTING_SUMMARY_OFFICIAL",
        r"\b9\s+sondes\b", r"\b9-sonde\b", r"\bcomplete\s+census\b",
        r"minimum[\s-]budget\s+threshold", r"simultaneously\s+maximize",
        r"policy\s+lower\s+bound", r"mathematical\s+lower\s+bound", r"\bmg/L\b",
        r"\bleak-free\b", r"\bstrictly\s+ex-ante\b", r"\bzero-touch\b",
        r"blind\s+spot\s+closed", r"thousands\s+of\s+pairs\s+across\s+the\s+threshold",
        r"validates\s+instrument\s+accuracy", r"\bfirst[\s-]light\b", r"SR\s*\+\s*30",
    ]
    leaks = [pat for pat in bad_patterns if re.search(pat, full_txt, re.IGNORECASE)]
    return len(reader.pages), leaks


def compile_one_pdf(
    md_path: Path,
    pdf_path: Path,
    running_header: str,
    doc_title: str,
    figure_blocks: dict[str, tuple[str, str]],
    doc_kind: str,
) -> dict[str, object]:
    html_path = md_path.with_suffix(".html")
    md_text = md_path.read_text(encoding="utf-8")
    html_path.write_text(
        convert_md_to_html(md_text, running_header, doc_title, figure_blocks, doc_kind=doc_kind),
        encoding="utf-8",
    )
    with tempfile.TemporaryDirectory(prefix="edge_pdf_presub_") as tmp_dir:
        cmd = [
            str(EDGE_EXE),
            "--headless=new",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--user-data-dir={tmp_dir}",
            f"--print-to-pdf={pdf_path}",
            html_path.as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=90, check=False)
    html_path.unlink(missing_ok=True)
    min_sz = 20_000 if doc_kind in ("cover_letter", "reporting_summary") else 50_000
    if res.returncode != 0 or not pdf_path.exists() or pdf_path.stat().st_size < min_sz:
        raise RuntimeError(f"Edge PDF compile failed for {pdf_path.name} rc={res.returncode}: {res.stderr}")
    n_pages, leaks = verify_pdf_zero_leaks(pdf_path)
    if leaks:
        raise RuntimeError(f"Leaked/banned tokens in {pdf_path.name}: {leaks}")
    print(f"[DONE] Compiled {pdf_path.name} ({pdf_path.stat().st_size:,} bytes, {n_pages} pages, 0 leaks)", flush=True)
    return {
        "filename": pdf_path.name,
        "path": str(pdf_path),
        "pages": n_pages,
        "bytes": pdf_path.stat().st_size,
        "sha256": sha256_file(pdf_path),
    }


def render_audit_pngs() -> list[Path]:
    """Render visual-QA PNGs: Main P1, Reporting Summary Draft P1, Cover Letter P1-P2 (and all pages if >2)."""
    out_dir = PKG_ROOT / "audit_renders"
    out_dir.mkdir(parents=True, exist_ok=True)
    rendered: list[Path] = []

    ms_doc = pymupdf.open(str(PKG_ROOT / "manuscript_d4_v8_nature_water_final.pdf"))
    p_ms = out_dir / "manuscript_final_p01.png"
    ms_doc[0].get_pixmap(dpi=160).save(str(p_ms))
    rendered.append(p_ms)
    ms_doc.close()

    rs_doc = pymupdf.open(str(PKG_ROOT / "REPORTING_SUMMARY_DRAFT_D4_v8_final.pdf"))
    p_rs = out_dir / "reporting_summary_draft_p01.png"
    rs_doc[0].get_pixmap(dpi=160).save(str(p_rs))
    rendered.append(p_rs)
    rs_doc.close()

    cl_doc = pymupdf.open(str(PKG_ROOT / "COVER_LETTER_D4_v8_NATURE_WATER_FINAL.pdf"))
    for idx in range(len(cl_doc)):
        p_cl = out_dir / f"cover_letter_final_p0{idx + 1}.png"
        cl_doc[idx].get_pixmap(dpi=160).save(str(p_cl))
        rendered.append(p_cl)
    cl_doc.close()
    print(f"[DONE] Rendered {len(rendered)} visual QA PNGs -> {out_dir}", flush=True)
    return rendered


def write_notes_manifest_and_sha256(
    prior_checks: dict[str, dict[str, object]],
    official_form_info: dict[str, object],
    zip_info: dict[str, object],
    pdf_meta: dict[str, dict[str, object]],
) -> None:
    """Write PRESUBMISSION_PACKAGE_NOTES_D4_v8.md, SUBMISSION_PACKAGE_MANIFEST.md, and SHA256SUMS.json."""
    ms_txt = (PKG_ROOT / "manuscript_d4_v8_nature_water_final.md").read_text(encoding="utf-8")
    abs_sec = ms_txt.split("## Abstract\n\n", 1)[1].split("\n\n---", 1)[0].strip()
    abs_wc = len(abs_sec.split())
    body_sec = ms_txt.split("\n\n---\n\n", 2)[2].split("\n## Methods", 1)[0]
    body_lines = [ln for ln in body_sec.splitlines() if not ln.startswith(("|", "<!--", "**Table ", "*Notes:*"))]
    body_wc = len("\n".join(body_lines).split())

    notes_md = f"""# Pre-Submission Package Closeout Notes — `D4 v8` (*Nature Water*, `Analysis`)

**Review Status:** **D4 `v8` Scientific & Manuscript Review = PASSED** (*Nature Water*, `Analysis`)  
**Packaging Scope:** Local-only pre-submission file packaging inside `D:/AI_Science/antigravity/d4_v8_presubmission_package_20261128` — **ZERO** new scientific iteration, **ZERO** numerical/table/figure alterations, **ZERO** modifications to `v5`, `v6`, `v7`, or `v8`, and **ZERO** uploads, journal submissions, payments, or git pushes.  
**Sole Author (verbatim):** {SOLE_AUTHOR_VERBATIM}  
**Date:** 2026-11-28

---

## Pre-Submission Closeout Checklist (100% Completed)

1. **Author-Prepared Reporting Summary Relabeled Strictly as a `DRAFT`:**
   - Created `REPORTING_SUMMARY_DRAFT_D4_v8_final.md` and `REPORTING_SUMMARY_DRAFT_D4_v8_final.pdf` ({pdf_meta['reporting_summary']['pages']} pages, `{pdf_meta['reporting_summary']['bytes']:,}` bytes, SHA-256 `{pdf_meta['reporting_summary']['sha256']}`).
   - Prominently titled and bannered as **Reporting Summary Draft (Author-Prepared Working Draft — Not the Publisher Fillable Form)** with an explicit opening notice stating that the corresponding author will complete and submit Springer Nature / *Nature Water*'s current official fillable 7-page Reporting Summary form upon invitation to peer review.
   - Removed the legacy official label from all final pre-submission filenames and author-prepared draft references.
2. **Genuine Official 7-Page Nature Portfolio Reporting Summary Form Downloaded & Verified:**
   - Downloaded via standard HTTP 200 retrieval (`https://www.nature.com/documents/nr-reporting-summary-flat.pdf`) to `{OFFICIAL_FORM_REL}`.
   - Verified via both `pypdf` and `pymupdf`: readable, exactly **`7` pages**, `{official_form_info['bytes']:,}` bytes, SHA-256 `{official_form_info['sha256']}`.
3. **Surgical Textual Synchronization Across Main, SI, Cover Letter, and Reviewer README (Zero Scientific Changes):**
   - `manuscript_d4_v8_nature_water_final.pdf`: **{pdf_meta['manuscript']['pages']} pages**, `{body_wc}` Main Body words (`<= 4,000`), `{abs_wc}`-word unreferenced Abstract (`100–150`), `7` display items (`4` Figures + `3` Tables `<= 8`), `0` raw LaTeX leaks, identical scientific numbers/figures/tables to `v8`.
   - `supplementary_d4_v8_nature_water_final.pdf`: **{pdf_meta['supplementary']['pages']} pages**, Tables S1–S12 and Figures S1–S4 bit-for-bit faithful to `v8`, synchronized in Note 10 with the Reporting Summary draft and uploadable ZIP archive.
   - `COVER_LETTER_D4_v8_NATURE_WATER_FINAL.pdf`: **{pdf_meta['cover_letter']['pages']} pages**, includes full **Editorial System Attachment & Source-Data Manifest Table**, all public source-data access URLs, complete {zip_info['n_total_files_in_zip']}-file ZIP listing, and **Traditional Subscription Publishing (`\\$0 USD` mandatory APC)** priority (optional Gold Open Access listed separately and NOT elected).
4. **Deterministic Uploadable Journal Reproducibility Archive ZIP Packaged & Unpack-Tested:**
   - Staged in `reviewer_reproducibility_package_staged/{ZIP_ROOT_NAME}/` (preserving all 26 non-README scientific data, JSON, table, script, and test files bit-for-bit identical to `v8`; updating ONLY `README_REVIEWER.md` and regenerating `SHA256SUMS_REVIEWER.json`) and zipped deterministically to `{ZIP_FILENAME}` (`{zip_info['zip_bytes']:,}` bytes, SHA-256 `{zip_info['zip_sha256']}`).
   - Clean temporary unpack test passed: single root folder `{ZIP_ROOT_NAME}/`, zero hidden/OS/temp junk, 100% SHA-256 verification across all {zip_info['n_hashed_content_files']} hashed files.
5. **Four-Version Strict Immutability Verified (`v5`, `v6`, `v7`, AND `v8` 100% Untouched):**
   - `v5` (`manuscript_d4_boost.pdf`): `{prior_checks['v5_manuscript_pdf']['sha256']}` (exact match)
   - `v6` (`manuscript_d4_v6_nature_water.pdf`): `{prior_checks['v6_manuscript_pdf']['sha256']}` (exact match)
   - `v7` (`manuscript_d4_v7_nature_water.pdf`): `{prior_checks['v7_manuscript_pdf']['sha256']}` (exact match)
   - `v8` (`manuscript_d4_v8_nature_water.pdf`): `{prior_checks['v8_manuscript_pdf']['sha256']}` (exact match)
   - `v8` (`supplementary_d4_v8_nature_water.pdf`): `{prior_checks['v8_supplementary_pdf']['sha256']}` (exact match)
   - `v8` (frozen author-prepared Reporting Summary PDF): `{prior_checks['v8_reporting_summary_pdf']['sha256']}` (exact match)
   - `v8` (`COVER_LETTER_D4_v8_NATURE_WATER.pdf`): `{prior_checks['v8_cover_letter_pdf']['sha256']}` (exact match)
   - `v8` (`SHA256SUMS.json`): `{prior_checks['v8_sha256sums_json']['sha256']}` (exact match)
6. **Corresponding-Author Final Review Before Manual Submission:**
   - No files have been uploaded or submitted. Prior to manual upload via *Nature Water*'s editorial portal, the corresponding author (`Zijian Zeng`) retains sole final review and sign-off authority for all scientific claims, the Traditional Subscription (`\\$0 USD` APC) election, and completion of `nr-reporting-summary-flat.pdf` if invited to peer review.
"""
    (PKG_ROOT / "PRESUBMISSION_PACKAGE_NOTES_D4_v8.md").write_text(notes_md, encoding="utf-8")

    # Build SUBMISSION_PACKAGE_MANIFEST.md
    zip_files_table = "\n".join(
        f"| `{ZIP_ROOT_NAME}/{rel}` | `{(PKG_ROOT / 'reviewer_reproducibility_package_staged' / ZIP_ROOT_NAME / rel).stat().st_size:,}` | `{sha256_file(PKG_ROOT / 'reviewer_reproducibility_package_staged' / ZIP_ROOT_NAME / rel)}` |"
        for rel in zip_info["all_zip_rels"]
    )
    manifest_md = f"""# *Nature Water* (`Analysis`) Pre-Submission Package Manifest — `D4 v8`

**Package Directory:** `D:/AI_Science/antigravity/d4_v8_presubmission_package_20261128`  
**Scientific & Manuscript Status:** `D4 v8` Review **PASSED** (zero scientific/numerical/figure/table changes in packaging)  
**Sole Author (verbatim):** {SOLE_AUTHOR_VERBATIM}  
**Publishing Route Prioritized:** **Traditional Subscription Publishing (\\$0 USD mandatory APC)** *(contingent on author review and approval; optional Gold OA is NOT elected)*  
**Official *Nature Water* Policy Links:**
- Content & Analysis Scope: `https://www.nature.com/natwater/content`
- Initial Formatting Guidelines: `https://www.nature.com/natwater/submission-guidelines/initial-formatting`
- Publishing Options (Subscription vs. Gold OA): `https://www.nature.com/natwater/submission-guidelines/publishing-options`
- Reporting Standards Policy: `https://www.nature.com/natwater/editorial-policies/reporting-standards`
- Official Fillable Reporting Summary PDF: `https://www.nature.com/documents/nr-reporting-summary-flat.pdf`

---

## 1. Editorial System Upload & Local Reference Deliverables

| File (Relative to Package Root) | Editorial Action | Pages | Bytes | SHA-256 |
|---|---|---:|---:|---|
| `manuscript_d4_v8_nature_water_final.pdf` | **Upload at initial submission** (Main Manuscript) | {pdf_meta['manuscript']['pages']} | {pdf_meta['manuscript']['bytes']:,} | `{pdf_meta['manuscript']['sha256']}` |
| `supplementary_d4_v8_nature_water_final.pdf` | **Upload at initial submission** (Supplementary Information) | {pdf_meta['supplementary']['pages']} | {pdf_meta['supplementary']['bytes']:,} | `{pdf_meta['supplementary']['sha256']}` |
| `COVER_LETTER_D4_v8_NATURE_WATER_FINAL.pdf` | **Upload at initial submission** (Cover Letter) | {pdf_meta['cover_letter']['pages']} | {pdf_meta['cover_letter']['bytes']:,} | `{pdf_meta['cover_letter']['sha256']}` |
| `REPORTING_SUMMARY_DRAFT_D4_v8_final.pdf` | **Upload at initial submission** (Supporting / Related **Reporting Summary draft** — working draft only, not publisher fillable form) | {pdf_meta['reporting_summary']['pages']} | {pdf_meta['reporting_summary']['bytes']:,} | `{pdf_meta['reporting_summary']['sha256']}` |
| `{ZIP_FILENAME}` | **Upload at initial submission** (Supporting Reproducibility / Source-Data ZIP) | — | {zip_info['zip_bytes']:,} | `{zip_info['zip_sha256']}` |
| `{OFFICIAL_FORM_REL}` | **Local Reference — Complete & submit upon invitation to peer review** (Official 7-page Nature Portfolio fillable form) | {official_form_info['pages']} | {official_form_info['bytes']:,} | `{official_form_info['sha256']}` |
| `manuscript_d4_v8_nature_water_final.md` | Local editable Markdown source (Main) | — | {(PKG_ROOT / 'manuscript_d4_v8_nature_water_final.md').stat().st_size:,} | `{sha256_file(PKG_ROOT / 'manuscript_d4_v8_nature_water_final.md')}` |
| `supplementary_d4_v8_nature_water_final.md` | Local editable Markdown source (SI) | — | {(PKG_ROOT / 'supplementary_d4_v8_nature_water_final.md').stat().st_size:,} | `{sha256_file(PKG_ROOT / 'supplementary_d4_v8_nature_water_final.md')}` |
| `COVER_LETTER_D4_v8_NATURE_WATER_FINAL.md` | Local editable Markdown source (Cover Letter) | — | {(PKG_ROOT / 'COVER_LETTER_D4_v8_NATURE_WATER_FINAL.md').stat().st_size:,} | `{sha256_file(PKG_ROOT / 'COVER_LETTER_D4_v8_NATURE_WATER_FINAL.md')}` |
| `REPORTING_SUMMARY_DRAFT_D4_v8_final.md` | Local editable Markdown source (Reporting Summary draft) | — | {(PKG_ROOT / 'REPORTING_SUMMARY_DRAFT_D4_v8_final.md').stat().st_size:,} | `{sha256_file(PKG_ROOT / 'REPORTING_SUMMARY_DRAFT_D4_v8_final.md')}` |
| `PRESUBMISSION_PACKAGE_NOTES_D4_v8.md` | Final pre-submission closeout notes | — | {(PKG_ROOT / 'PRESUBMISSION_PACKAGE_NOTES_D4_v8.md').stat().st_size:,} | `{sha256_file(PKG_ROOT / 'PRESUBMISSION_PACKAGE_NOTES_D4_v8.md')}` |

---

## 2. Primary Public Government Source-Data Access URLs

1. **USGS Water Data STAC Continuous DO (`00300`):** `https://api.waterdata.usgs.gov/stac-files/continuous/`
2. **USGS NWIS Instantaneous Values & OGC API:** `https://waterservices.usgs.gov/nwis/iv/` and `https://api.waterdata.usgs.gov/ogcapi/v0/`
3. **U.S. Water Quality Portal (`resultPhysChem`):** `https://www.waterqualitydata.us/`
4. **UK Environment Agency Hydrology API:** `https://environment.data.gov.uk/hydrology/id/stations`
5. **UK EA Water Quality Archive API v1.3.1:** `https://environment.data.gov.uk/water-quality/`

---

## 3. Complete Unpacked Manifest of `{ZIP_FILENAME}` ({zip_info['n_total_files_in_zip']} Files)

| ZIP Member Path | Bytes | SHA-256 |
|---|---:|---|
{zip_files_table}

---

## 4. Strict Four-Version Immutability Proof (`v5`, `v6`, `v7`, AND `v8` Untouched)

| Frozen Version & Artifact | Bytes | Pinned & Verified SHA-256 | Untouched |
|---|---:|---|:---:|
| `v5` — `manuscript_d4_boost.pdf` | {prior_checks['v5_manuscript_pdf']['bytes']:,} | `{prior_checks['v5_manuscript_pdf']['sha256']}` | Verified |
| `v6` — `manuscript_d4_v6_nature_water.pdf` | {prior_checks['v6_manuscript_pdf']['bytes']:,} | `{prior_checks['v6_manuscript_pdf']['sha256']}` | Verified |
| `v7` — `manuscript_d4_v7_nature_water.pdf` | {prior_checks['v7_manuscript_pdf']['bytes']:,} | `{prior_checks['v7_manuscript_pdf']['sha256']}` | Verified |
| `v8` — `manuscript_d4_v8_nature_water.pdf` | {prior_checks['v8_manuscript_pdf']['bytes']:,} | `{prior_checks['v8_manuscript_pdf']['sha256']}` | Verified |
| `v8` — `supplementary_d4_v8_nature_water.pdf` | {prior_checks['v8_supplementary_pdf']['bytes']:,} | `{prior_checks['v8_supplementary_pdf']['sha256']}` | Verified |
| `v8` — frozen author-prepared Reporting Summary PDF | {prior_checks['v8_reporting_summary_pdf']['bytes']:,} | `{prior_checks['v8_reporting_summary_pdf']['sha256']}` | Verified |
| `v8` — `COVER_LETTER_D4_v8_NATURE_WATER.pdf` | {prior_checks['v8_cover_letter_pdf']['bytes']:,} | `{prior_checks['v8_cover_letter_pdf']['sha256']}` | Verified |
| `v8` — `SHA256SUMS.json` | {prior_checks['v8_sha256sums_json']['bytes']:,} | `{prior_checks['v8_sha256sums_json']['sha256']}` | Verified |
"""
    (PKG_ROOT / "SUBMISSION_PACKAGE_MANIFEST.md").write_text(manifest_md, encoding="utf-8")

    # Build SHA256SUMS.json for the entire pre-submission package
    files_to_hash: list[Path] = [
        PKG_ROOT / "manuscript_d4_v8_nature_water_final.md",
        PKG_ROOT / "manuscript_d4_v8_nature_water_final.pdf",
        PKG_ROOT / "supplementary_d4_v8_nature_water_final.md",
        PKG_ROOT / "supplementary_d4_v8_nature_water_final.pdf",
        PKG_ROOT / "COVER_LETTER_D4_v8_NATURE_WATER_FINAL.md",
        PKG_ROOT / "COVER_LETTER_D4_v8_NATURE_WATER_FINAL.pdf",
        PKG_ROOT / "REPORTING_SUMMARY_DRAFT_D4_v8_final.md",
        PKG_ROOT / "REPORTING_SUMMARY_DRAFT_D4_v8_final.pdf",
        PKG_ROOT / "PRESUBMISSION_PACKAGE_NOTES_D4_v8.md",
        PKG_ROOT / "SUBMISSION_PACKAGE_MANIFEST.md",
        PKG_ROOT / ZIP_FILENAME,
        PKG_ROOT / OFFICIAL_FORM_REL,
        PKG_ROOT / "reviewer_reproducibility_package_staged" / ZIP_ROOT_NAME / "SHA256SUMS_REVIEWER.json",
    ]
    for sub, pat in [("scripts", "*.py"), ("tests", "*.py"), ("audit_renders", "*.png")]:
        d = PKG_ROOT / sub
        if d.exists():
            files_to_hash.extend(sorted(p for p in d.glob(pat) if p.is_file()))

    hashed: dict[str, dict[str, object]] = {}
    for fp in sorted(files_to_hash, key=lambda p: p.relative_to(PKG_ROOT).as_posix()):
        rel = fp.relative_to(PKG_ROOT).as_posix()
        hashed[rel] = {"bytes": fp.stat().st_size, "sha256": sha256_file(fp)}

    # Re-verify prior versions one final time right before writing SHA256SUMS.json
    final_prior_checks = verify_prior_versions_untouched()
    manifest_json = {
        "generated_utc": datetime.now(UTC).isoformat(),
        "package_root": str(PKG_ROOT),
        "scientific_review_status": "D4_v8_PASSED_Nature_Water_Analysis",
        "prior_versions_immutability_checks": final_prior_checks,
        "official_reference_form_check": official_form_info,
        "reviewer_zip_summary": {
            "filename": zip_info["zip_filename"],
            "bytes": zip_info["zip_bytes"],
            "sha256": zip_info["zip_sha256"],
            "n_total_files_in_zip": zip_info["n_total_files_in_zip"],
            "n_hashed_content_files": zip_info["n_hashed_content_files"],
        },
        "n_files_hashed": len(hashed),
        "files": hashed,
    }
    (PKG_ROOT / "SHA256SUMS.json").write_text(json.dumps(manifest_json, indent=2) + "\n", encoding="utf-8")
    print(f"[DONE] Wrote manifest & SHA256SUMS.json ({len(hashed)} files hashed; v5/v6/v7/v8 100% untouched!)", flush=True)


def main() -> int:
    if not EDGE_EXE.exists():
        print(f"[ERROR] Microsoft Edge not found at {EDGE_EXE}", file=sys.stderr)
        return 1
    prior_checks = verify_prior_versions_untouched()
    official_form_info = verify_official_reference_form()
    zip_info = stage_and_zip_reviewer_package(official_form_info)
    write_synced_markdown_documents(official_form_info, zip_info)

    figure_blocks = build_figure_blocks()
    pdf_meta: dict[str, dict[str, object]] = {}
    jobs = [
        (
            "manuscript",
            PKG_ROOT / "manuscript_d4_v8_nature_water_final.md",
            PKG_ROOT / "manuscript_d4_v8_nature_water_final.pdf",
            "Equal-budget monitoring protocols for nocturnal river hypoxia",
            "Equal-budget monitoring protocols for nocturnal river hypoxia",
            "manuscript",
        ),
        (
            "supplementary",
            PKG_ROOT / "supplementary_d4_v8_nature_water_final.md",
            PKG_ROOT / "supplementary_d4_v8_nature_water_final.pdf",
            "Supplementary Information — Nocturnal River Hypoxia Monitoring Protocols",
            "Supplementary Information — Nocturnal River Hypoxia Monitoring Protocols",
            "supplementary",
        ),
        (
            "reporting_summary",
            PKG_ROOT / "REPORTING_SUMMARY_DRAFT_D4_v8_final.md",
            PKG_ROOT / "REPORTING_SUMMARY_DRAFT_D4_v8_final.pdf",
            "Reporting Summary Draft (Author-Prepared Working Draft) — D4 v8",
            "Reporting Summary Draft (Author-Prepared Working Draft) — D4 v8",
            "reporting_summary",
        ),
        (
            "cover_letter",
            PKG_ROOT / "COVER_LETTER_D4_v8_NATURE_WATER_FINAL.md",
            PKG_ROOT / "COVER_LETTER_D4_v8_NATURE_WATER_FINAL.pdf",
            "Cover Letter — Nature Water Analysis Submission",
            "Cover Letter — Nature Water Analysis Submission",
            "cover_letter",
        ),
    ]
    for key, md_p, pdf_p, hdr, tit, dk in jobs:
        pdf_meta[key] = compile_one_pdf(md_p, pdf_p, hdr, tit, figure_blocks, doc_kind=dk)

    render_audit_pngs()
    write_notes_manifest_and_sha256(prior_checks, official_form_info, zip_info, pdf_meta)
    return 0


if __name__ == "__main__":
    sys.exit(main())
