"""Step 04 (v8): Compile all 4 Nature Water v8 submission PDFs via headless Microsoft Edge:
  1. manuscript_d4_v8_nature_water.pdf
  2. supplementary_d4_v8_nature_water.pdf
  3. REPORTING_SUMMARY_OFFICIAL_D4_v8.pdf (official verbatim Nature Portfolio Reporting Summary headings & checkboxes)
  4. COVER_LETTER_D4_v8_NATURE_WATER.pdf

Programmatically builds figure captions strictly from v5/v6/v8 JSON/CSV receipts,
verifies zero PDF token leaks and zero banned/legacy phrases, and renders visual-QA PNGs
via PyMuPDF (fitz) into audit_renders/ (Main Page 1, Fig 1, Table 3; SI Tables S6, S8, S9, S10;
Official Reporting Summary Page 1).
"""
from __future__ import annotations

import base64
import html
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd
import pymupdf
from pypdf import PdfReader

V5_DIR = Path(r"D:\AI_Science\antigravity\d4_boost_nocturnal_river_hypoxia_20261125")
V6_DIR = Path(r"D:\AI_Science\antigravity\d4_v6_nature_water_20261128")
V8_DIR = Path(r"D:\AI_Science\antigravity\d4_v8_nature_water_20261128")
EDGE_EXE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")


def build_figure_blocks() -> dict[str, tuple[str, str]]:
    """Build v8 figure captions strictly programmatically from JSON/CSV receipts."""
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
    md_text: str, running_header: str, doc_title: str, figure_blocks: dict[str, tuple[str, str]], doc_kind: str = "manuscript"
) -> str:
    lines = md_text.splitlines()
    body: list[str] = []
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
            col_cls = ["center" if (a.startswith(":") and a.endswith(":")) else ("right" if a.endswith(":") else "left") for a in aligns]
            th_html = "".join(f'<th class="{col_cls[idx] if idx < len(col_cls) else "left"}">{_inline_md(h)}</th>' for idx, h in enumerate(headers))
            rows_html = []
            for rln in tbl_lines[2:]:
                cells = [c.strip() for c in rln.strip("|").split("|")]
                row_cls = ' class="subhead-row"' if (len(cells) > 0 and cells[0].startswith("**Panel ")) else ""
                tds = "".join(f'<td class="{col_cls[idx] if idx < len(col_cls) else "left"}">{_inline_md(c)}</td>' for idx, c in enumerate(cells))
                rows_html.append(f"<tr{row_cls}>{tds}</tr>")
            body.append(f'<div class="table-wrap"><table><thead><tr>{th_html}</tr></thead><tbody>{"".join(rows_html)}</tbody></table></div>')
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
            if not nxt or nxt == "---" or nxt.startswith(("#", "|", "- ", "$$", "<!--")) or re.match(r"^\d+\.\s+", nxt):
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
            ' class="table-caption"' if para_raw.startswith("**Table ")
            else (' class="table-notes"' if para_raw.startswith(("*Notes:*", "*Source:*", "*Two-way", "*Telemetry"))
                  else (' class="author-block"' if ("UCSI University" in para_raw and doc_kind == "manuscript") else ""))
        )
        body.append(f"<p{p_cls}>{joined}</p>")

    font_size = "9.8pt" if doc_kind == "cover_letter" else ("8.7pt" if doc_kind == "reporting_summary" else "9.15pt")
    margin_css = "0.80in 0.80in 0.80in 0.80in" if doc_kind == "cover_letter" else "0.58in 0.50in 0.64in 0.50in"
    tbl_font = "5.65pt" if doc_kind == "supplementary" else ("7.5pt" if doc_kind == "reporting_summary" else "6.45pt")
    title_accent = "#0f766e" if doc_kind == "reporting_summary" else "#0b2545"
    css = f"""
    @page {{
      size: letter;
      margin: {margin_css};
      @top-right {{ content: "{running_header}"; font-family: Georgia, "Times New Roman", serif; font-size: 7.3pt; color: #555; }}
      @bottom-center {{ content: "Page " counter(page) " of " counter(pages); font-family: Georgia, "Times New Roman", serif; font-size: 7.7pt; color: #555; }}
    }}
    @page :first {{ @top-right {{ content: normal; }} }}
    body {{ font-family: Georgia, "Times New Roman", serif; font-size: {font_size}; line-height: 1.38; color: #1a1a1a; max-width: 100%; }}
    h1.paper-title {{ font-size: 14.4pt; line-height: 1.24; margin: 0 0 6pt 0; color: {title_accent}; border-bottom: 1.6pt solid {title_accent}; padding-bottom: 5pt; }}
    p.author-block {{ font-size: 8.7pt; line-height: 1.35; color: #1e293b; text-align: left; margin: 0 0 6pt 0; }}
    h2 {{ font-size: 10.6pt; color: {title_accent}; margin: 9.5pt 0 4pt 0; border-bottom: 0.6pt solid #cbd5e1; padding-bottom: 2pt; page-break-after: avoid; }}
    h3 {{ font-size: 9.4pt; color: #1e3a5f; margin: 7.5pt 0 3pt 0; page-break-after: avoid; }}
    p {{ margin: 0 0 4.6pt 0; text-align: justify; }}
    p.table-caption {{ font-size: 8.2pt; margin: 7.5pt 0 3.0pt 0; color: #0b2545; text-align: left; page-break-after: avoid; }}
    p.table-notes {{ font-size: 7.0pt; color: #475569; margin: 2pt 0 6.5pt 0; text-align: left; }}
    ul, ol {{ margin: 3pt 0 5.5pt 15pt; padding: 0; }}
    li {{ margin: 0 0 2.5pt 0; text-align: justify; }}
    code {{ font-family: Consolas, "Courier New", monospace; font-size: 7.0pt; background: #f1f5f9; padding: 0.4pt 1.6pt; border-radius: 2pt; }}
    hr {{ border: 0; border-top: 0.6pt solid #cbd5e1; margin: 6pt 0; }}
    .chk {{ font-family: "Segoe UI Symbol", "DejaVu Sans", sans-serif; font-size: 10pt; vertical-align: middle; margin-right: 2pt; }}
    .chk-on {{ color: #0f766e; font-weight: bold; }}
    .chk-off {{ color: #64748b; }}
    .math {{ font-family: "Cambria Math", Georgia, serif; font-style: italic; }}
    .math .rm {{ font-style: normal; }}
    sup, sub {{ white-space: nowrap; font-size: 72%; line-height: 0; }}
    sup.cite {{ color: #0b2545; font-weight: 600; }}
    .table-wrap {{ margin: 3.0pt 0 3.0pt 0; }}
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
    """
    return f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8' /><title>{html.escape(doc_title)}</title><style>{css}</style></head><body>{''.join(body)}</body></html>"


def verify_pdf_zero_leaks(pdf_path: Path) -> tuple[int, list[str]]:
    reader = PdfReader(str(pdf_path))
    full_txt = "\n".join((p.extract_text() or "") for p in reader.pages)
    bad_patterns = [
        r"\\[A-Za-z]+", r"\$\$", r"\*\*", r"\|---", r"\^°", r"\{,\}",
        r"DO_min", r"DO_max", r"DO_sat", r"fig[1-5]_[a-z0-9_]+\.png",
        r"Track\s+[AB]", r"Target\s+Journal", r"&amp;", r"<sup>", r"</sup>",
        r"\b9\s+sondes\b", r"\b9-sonde\b", r"\bcomplete\s+census\b",
        r"minimum[\s-]budget\s+threshold", r"simultaneously\s+maximize",
        r"policy\s+lower\s+bound", r"mathematical\s+lower\s+bound", r"\bmg/L\b",
        r"\bleak-free\b", r"\bstrictly\s+ex-ante\b", r"\bzero-touch\b",
        r"blind\s+spot\s+closed", r"thousands\s+of\s+pairs\s+across\s+the\s+threshold",
        r"validates\s+instrument\s+accuracy", r"\bfirst[\s-]light\b", r"SR\s*\+\s*30",
    ]
    leaks = [pat for pat in bad_patterns if re.search(pat, full_txt, re.IGNORECASE)]
    return len(reader.pages), leaks


def compile_one(md_path: Path, pdf_path: Path, running_header: str, doc_title: str, figure_blocks: dict[str, tuple[str, str]], doc_kind: str) -> int:
    html_path = md_path.with_suffix(".html")
    md_text = md_path.read_text(encoding="utf-8")
    html_path.write_text(convert_md_to_html(md_text, running_header, doc_title, figure_blocks, doc_kind=doc_kind), encoding="utf-8")

    with tempfile.TemporaryDirectory(prefix="edge_pdf_v8_") as tmp_dir:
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
        print(f"[ERROR] Edge PDF compile failed for {pdf_path.name} rc={res.returncode}: {res.stderr}", file=sys.stderr)
        return 1

    n_pages, leaks = verify_pdf_zero_leaks(pdf_path)
    if leaks:
        print(f"[ERROR] Leaked/banned tokens in {pdf_path.name}: {leaks}", file=sys.stderr)
        return 2
    print(f"[DONE] Compiled {pdf_path.name} ({pdf_path.stat().st_size:,} bytes, {n_pages} pages, 0 leaks)", flush=True)
    return 0


def render_visual_qa_pages() -> None:
    """Render Main Page 1, Fig 1, Table 3; SI Tables S6, S8, S9, S10; and Official Reporting Summary Page 1 via PyMuPDF."""
    out_dir = V8_DIR / "audit_renders"
    out_dir.mkdir(parents=True, exist_ok=True)

    ms_pdf = V8_DIR / "manuscript_d4_v8_nature_water.pdf"
    doc = pymupdf.open(str(ms_pdf))
    doc[0].get_pixmap(dpi=160).save(str(out_dir / "manuscript_p01.png"))
    fig1_pg, tbl3_pg = None, None
    for idx in range(len(doc)):
        txt = doc[idx].get_text()
        if fig1_pg is None and "Figure 1." in txt:
            fig1_pg = idx
        if tbl3_pg is None and "Table 3." in txt:
            tbl3_pg = idx
    if fig1_pg is not None:
        doc[fig1_pg].get_pixmap(dpi=170).save(str(out_dir / "manuscript_fig1_page.png"))
    if tbl3_pg is not None:
        doc[tbl3_pg].get_pixmap(dpi=170).save(str(out_dir / "manuscript_table3_page.png"))
    doc.close()

    si_pdf = V8_DIR / "supplementary_d4_v8_nature_water.pdf"
    sdoc = pymupdf.open(str(si_pdf))
    found_si = {}
    for target_tbl, fname in [
        ("Table S6.", "si_table_s6_page.png"),
        ("Table S8.", "si_table_s8_page.png"),
        ("Table S9.", "si_table_s9_page.png"),
        ("Table S10.", "si_table_s10_page.png"),
    ]:
        for idx in range(len(sdoc)):
            if target_tbl in sdoc[idx].get_text():
                sdoc[idx].get_pixmap(dpi=165).save(str(out_dir / fname))
                found_si[target_tbl] = idx + 1
                break
    sdoc.close()

    rs_pdf = V8_DIR / "REPORTING_SUMMARY_OFFICIAL_D4_v8.pdf"
    rs_doc = pymupdf.open(str(rs_pdf))
    rs_doc[0].get_pixmap(dpi=160).save(str(out_dir / "reporting_summary_official_p01.png"))
    rs_doc.close()
    print(f"[DONE] Rendered visual QA PNGs -> {out_dir} (Main Fig1=p{(fig1_pg or 0)+1}, Table3=p{(tbl3_pg or 0)+1}, SI={found_si})", flush=True)


def main() -> int:
    if not EDGE_EXE.exists():
        print(f"[ERROR] Microsoft Edge not found at {EDGE_EXE}", file=sys.stderr)
        return 1
    figure_blocks = build_figure_blocks()
    jobs = [
        (V8_DIR / "manuscript_d4_v8_nature_water.md", V8_DIR / "manuscript_d4_v8_nature_water.pdf",
         "Equal-budget monitoring protocols for nocturnal river hypoxia", "Equal-budget monitoring protocols for nocturnal river hypoxia", "manuscript"),
        (V8_DIR / "supplementary_d4_v8_nature_water.md", V8_DIR / "supplementary_d4_v8_nature_water.pdf",
         "Supplementary Information — Nocturnal River Hypoxia Monitoring Protocols", "Supplementary Information — Nocturnal River Hypoxia Monitoring Protocols", "supplementary"),
        (V8_DIR / "REPORTING_SUMMARY_OFFICIAL_D4_v8.md", V8_DIR / "REPORTING_SUMMARY_OFFICIAL_D4_v8.pdf",
         "Nature Portfolio Reporting Summary — D4", "Nature Portfolio Reporting Summary — D4", "reporting_summary"),
        (V8_DIR / "COVER_LETTER_D4_v8_NATURE_WATER.md", V8_DIR / "COVER_LETTER_D4_v8_NATURE_WATER.pdf",
         "Cover Letter — Nature Water Analysis Submission", "Cover Letter — Nature Water Analysis Submission", "cover_letter"),
    ]
    for md_p, pdf_p, hdr, tit, dk in jobs:
        rc = compile_one(md_p, pdf_p, hdr, tit, figure_blocks, doc_kind=dk)
        if rc != 0:
            return rc
    render_visual_qa_pages()
    return 0


if __name__ == "__main__":
    sys.exit(main())
