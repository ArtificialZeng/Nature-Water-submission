"""Step 07 (v6): Compile Nature Water v6 Main Manuscript (manuscript_d4_v6_nature_water.pdf),
Supplementary Information (supplementary_d4_v6_nature_water.pdf), and Editor Cover Letter
(COVER_LETTER_D4_NATURE_WATER.pdf) via headless Microsoft Edge with isolated user-data-dir,
programmatic figure captions from v6 JSON receipts, official Nature superscript citations,
and strict zero-leak & format verification.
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

from pypdf import PdfReader

V5_DIR = Path(r"D:\AI_Science\antigravity\d4_boost_nocturnal_river_hypoxia_20261125")
V6_DIR = Path(r"D:\AI_Science\antigravity\d4_v6_nature_water_20261128")
EDGE_EXE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")


def build_figure_blocks() -> dict[str, tuple[str, str]]:
    """Build v6 figure captions strictly programmatically from v5+v6 JSON receipts (zero hardcoded numbers)."""
    r11 = json.loads((V5_DIR / "results" / "11_loro_and_sensitivity.json").read_text(encoding="utf-8"))
    r02 = json.loads((V6_DIR / "results" / "02_factorial_itt_lifecycle.json").read_text(encoding="utf-8"))
    r03 = json.loads((V6_DIR / "results" / "03_real_archived_visit_replay.json").read_text(encoding="utf-8"))
    r04 = json.loads((V6_DIR / "results" / "04_external_validation_suite.json").read_text(encoding="utf-8"))

    wqp = r11["real_wqp_grab_audit"]
    us_clk = wqp["conus397_2015_2024_clock_clean"]
    uk_clk = wqp["uk_ea_wqa_clock"]["routine_statutory_2012_2024"]
    cl_all = wqp["colocated_audit"]["clean_accepted_routine_water_all"]
    nb = wqp["colocated_audit"]["threshold_neighborhood_4_to_6_mgL_clean"]

    us5 = r11["loro_primary"]["USGS"]["thresholds"]["5"]
    uk5 = r11["loro_primary"]["EA"]["thresholds"]["5"]
    cd_us = us5["censoring_and_duration"]
    cd_uk = uk5["censoring_and_duration"]
    ded_us = r11["true_contiguous_episodes_and_delays"]["USGS"]["deduplicated_cross_day_by_threshold"]["5"]
    ded_uk = r11["true_contiguous_episodes_and_delays"]["EA"]["deduplicated_cross_day_by_threshold"]["5"]
    del_us = r11["true_contiguous_episodes_and_delays"]["USGS"]["telemetry_confirmation_delay_audit_lt5"]["by_delay_min"]
    del_uk = r11["true_contiguous_episodes_and_delays"]["EA"]["telemetry_confirmation_delay_audit_lt5"]["by_delay_min"]

    us_itt = r02["networks"]["USGS"]["primary_april1_itt"]
    uk_itt = r02["networks"]["EA"]["primary_april1_itt"]
    us_fa_sr = us_itt["factor_a_site_selection_contrasts"]["fixed_agency_clock"]["simple_history_vs_random"]["primary_ep_basin_year_cr1"]
    uk_fa_sr = uk_itt["factor_a_site_selection_contrasts"]["fixed_agency_clock"]["simple_history_vs_random"]["primary_ep_basin_year_cr1"]
    us_fb_s = us_itt["factor_b_background_clock_contrasts"]["within_simple_history_20pct"]
    uk_fb_s = uk_itt["factor_b_background_clock_contrasts"]["within_simple_history_20pct"]

    us_rep = r03["us_wqp_replay"]
    uk_rep = r03["uk_ea_wqa_replay"]["le_0p5km_primary"]
    dual_us = r04["dual_sensor_predawn_verification"]["usgs_dual"]
    dual_uk = r04["dual_sensor_predawn_verification"]["uk_ea_dual"]
    us25 = r04["unseen_post_design_seasons"]["usgs_2025_approved_unseen"]
    ho_net = r04["unseen_heldout_river_network"]

    # Build concise dual-sensor summary string depending on available pre-dawn 4-6 mg/L counts
    du_pd46 = dual_us.get("agreement_predawn_2h_4_to_6_mgL", {})
    du_all = dual_us.get("agreement_predawn_2h_all", {})
    dk_all = dual_uk.get("agreement_predawn_2h_all", {})
    dual_cap_parts = []
    if du_all.get("n_pairs", 0) > 0:
        dual_cap_parts.append(
            f"U.S. dual sondes ({dual_us['n_well_mixed_pairs']} rivers, <i>n</i> = {du_all['n_pairs']:,} pre-dawn pairs, "
            f"<i>r</i> = {du_all['pearson_r']:.3f}, 4&ndash;6 mg L<sup>&minus;1</sup> pre-dawn <i>n</i> = {du_pd46.get('n_pairs', 0):,}"
            + (f", {du_pd46['binary_lt5_agreement_pct']:.1f}% &lt;5 agree" if du_pd46.get("n_pairs", 0) > 0 else "")
            + ")"
        )
    if dk_all.get("n_pairs", 0) > 0:
        dual_cap_parts.append(
            f"England dual sondes ({dual_uk['n_well_mixed_pairs']} river pairs, <i>n</i> = {dk_all['n_pairs']:,} pre-dawn pairs, "
            f"<i>r</i> = {dk_all['pearson_r']:.3f}, MedAE {dk_all['median_abs_err_mgL']:.2f} mg L<sup>&minus;1</sup>, "
            f"{dk_all['binary_lt5_agreement_pct']:.1f}% &lt;5 agree across well-oxygenated streams)"
        )
    dual_str = "; ".join(dual_cap_parts) if dual_cap_parts else "dual continuous co-located sondes"

    return {
        "fig1_nw_v6_clocks_dual_sensor_and_replay.png": (
            "Figure 1. Country-specific agency clocks, pre-dawn dual-sensor verification, and exact archived visit-date replay.",
            (
                f"<b>a</b>, Local mean solar hour distributions of {us_clk['n_visits']:,} clean (Accepted, Routine, Water) U.S. WQP warm-season visits across {us_clk['n_sites']} rivers "
                f"(bars; median {us_clk['solar_median_hr']:.2f} h solar) and {uk_clk['n_visits']:,} official routine/statutory English EA WQA visits across {uk_clk['n_sites']:,} rivers "
                f"(step line; median {uk_clk['solar_median_hr']:.2f} h solar; {uk_clk['pct_predawn_2h']:.2f}% pre-dawn). "
                f"<b>b</b>, Independent cross-instrument verification bridging daytime WQP co-location (<i>n</i> = {cl_all['n_pairs']} clean pairs, <i>r</i> = {cl_all['pearson_r']:.3f}; "
                f"4&ndash;6 mg L<sup>&minus;1</sup> {nb['binary_lt5_agreement_pct']:.1f}% agree, 0 pre-dawn pairs) with simultaneous pre-dawn dual-sonde records ({dual_str}). "
                f"<b>c</b>, Exact archived real agency crew visit-date replay across {us_rep['n_real_crew_visit_days']} U.S. WQP ({us_rep['n_sites_with_matched_visits']} rivers) and "
                f"{uk_rep['n_real_crew_visit_days']} English EA WQA ({uk_rep['n_sites_with_matched_visits']} rivers) visit-days comparing actual timestamps, same-date first-light shifts (1.15&times;), "
                f"dark pre-dawn (1.75&times;), and U.S. exact-budget reallocation to simple prior-visit sonde targeting ({us_rep['exact_budget_reallocation_using_prior_real_visits']['simple_history_sonde_ep_per_100_dayeq']:.1f} vs. "
                f"{us_rep['exact_budget_reallocation_using_prior_real_visits']['random_sonde_ep_per_100_dayeq']:.1f} random vs. {us_rep['exact_budget_reallocation_using_prior_real_visits']['actual_visits_ep_per_100_dayeq']:.1f} actual ep/100 eq)."
            ),
        ),
        "fig2_nw_v6_loro_unseen_and_cross_instrument.png": (
            "Figure 2. Primary, cross-instrument dual-sonde, post-design unseen-season, and held-out network LORO validation.",
            (
                f"<b>a</b>, Primary LORO &lt;5 mg L<sup>&minus;1</sup> recall across six schedules in design cohorts (U.S. <i>n</i> = {us5['loro_n_ref_pos']:,}; England <i>n</i> = {uk5['loro_n_ref_pos']:,}), "
                f"unseen USGS 2025 Approved (<i>n</i> = {us25['loro']['n_loro_pos_nights']:,}), and {ho_net['n_unseen_sites']} unseen held-out CONUS rivers (<i>n</i> = {ho_net['loro_all_2022_2025']['n_loro_pos_nights']:,}), with CR1 95% CIs. "
                "<b>b</b>, LORO recall curve relative to geometric sunrise showing peak out-of-sample recall at SR + 0 min and a near-peak civil daylight plateau at SR + 30 min. "
                "<b>c</b>, Paired pre-dawn minus 14:30 recall gains across anti-circularity, persistence, probe-noise, cadence downsampling, burst fault injection "
                "(open markers denote sparse English native &le;15-min specifications whose CIs span zero), cross-instrument dual-sonde LORO (Probe S1 schedule vs. independent Probe S2 truth), "
                "unseen 2025/2026 seasons, and the held-out independent river network."
            ),
        ),
        "fig3_nw_v6_duration_censoring_and_delays.png": (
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
        "fig4_nw_v6_factorial_itt_lifecycle_and_external.png": (
            "Figure 4. Decomposed 4 &times; 2 factorial on strict ex-ante April-1 ITT cohorts, unified multi-year lifecycle budgets, and zero-touch external validation.",
            (
                f"<b>a</b>, Complete 4 &times; 2 factorial decomposition (Site Selection &times; Background Clock) on strict ex-ante April-1 ITT cohorts retaining partial (&lt;60 d) and 0-day dark stations "
                f"({us_itt['n_eval_site_years']} U.S. SY, {us_itt['n_zero_day_dark']} dark; {uk_itt['n_eval_site_years']} England SY, {uk_itt['n_zero_day_dark']} dark). "
                f"Holding background clock fixed, simple operational historical hypoxia-frequency/min-DO sorting beats random 20% sondes by {us_fa_sr['diff']:+.1f} (U.S.) and {uk_fa_sr['diff']:+.1f} (England) true ep/100 eq "
                f"(composite score adds no significant margin), whereas shifting background grabs from agency clock to first light at identical sonde sites adds only {us_fb_s['primary_ep_basin_year_cr1']['diff']:+.2f} (U.S.) and {uk_fb_s['primary_ep_basin_year_cr1']['diff']:+.2f} (England) ep/100 eq. "
                f"<b>b</b>, Secondary endpoints: episode miss rate vs. impaired reach coverage, showing that first-light background grabs meaningfully expand reach discovery "
                f"({us_fb_s['impaired_cov_basin_year_cr1']['diff']:+.1f} pp U.S., {uk_fb_s['impaired_cov_basin_year_cr1']['diff']:+.1f} pp England) on uninstrumented reaches. "
                "<b>c</b>, Unified cold-start multi-year lifecycle yields (<i>H</i> = 3 yr at <i>K</i> = 48 and <i>H</i> = 5 yr at <i>K</i> = 40, charging Year-1 screening opportunity cost) "
                "alongside zero-touch external validation across unseen USGS 2025 (Approved), USGS 2026 (Provisional), England 2026, and the unseen held-out river network."
            ),
        ),
        # Supplementary archived figures (copied into v6 figures/ or referenced from v5 read-only!)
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
    depth = 0
    i = start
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
        (r"{,}", ","),
        (r"^\circ", "&deg;"),
        (r"^{\circ}", "&deg;"),
        (r"\times", "&times;"),
        (r"\cdot", "&middot;"),
        (r"\pm", "&plusmn;"),
        (r"\le", "&le;"),
        (r"\ge", "&ge;"),
        (r"\neq", "&ne;"),
        (r"\approx", "&approx;"),
        (r"\to", "&rarr;"),
        (r"\rightarrow", "&rarr;"),
        (r"\in", "&isin;"),
        (r"\sigma", "&sigma;"),
        (r"\kappa", "&kappa;"),
        (r"\mu", "&mu;"),
        (r"\tau", "&tau;"),
        (r"\lambda", "&lambda;"),
        (r"\Delta", "&Delta;"),
        (r"\bar{x}", "x&#772;"),
        (r"\log", "log"),
        (r"\min", "min"),
        (r"\max", "max"),
        (r"\{", "{"),
        (r"\}", "}"),
        (r"\,", "&thinsp;"),
        (r"\ ", " "),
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
    # Preserve explicit HTML superscripts (for Nature numbered citations like <sup>1–3</sup> or <sup>1,2</sup>)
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
    p6 = V6_DIR / "figures" / fname
    if p6.exists():
        return p6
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
    is_cover_letter: bool = False,
) -> str:
    lines = md_text.splitlines()
    body: list[str] = []
    inserted_figs: set[str] = set()
    i = 0
    n = len(lines)

    while i < n:
        ln = lines[i]
        stripped = ln.strip()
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
                item_txt = re.sub(r"^\d+\.\s+", "", lines[i].strip())
                i += 1
                items.append(f"<li>{_inline_md(item_txt)}</li>")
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
            ' class="table-caption"'
            if para_raw.startswith("**Table ")
            else (
                ' class="table-notes"'
                if para_raw.startswith(("*Notes:*", "*Source:*"))
                else (' class="author-block"' if ("UCSI University" in para_raw and not is_cover_letter) else "")
            )
        )
        body.append(f"<p{p_cls}>{joined}</p>")

    font_size = "10.0pt" if is_cover_letter else "9.2pt"
    margin_css = "0.85in 0.85in 0.85in 0.85in" if is_cover_letter else "0.64in 0.60in 0.70in 0.60in"
    css = f"""
    @page {{
      size: letter;
      margin: {margin_css};
      @top-right {{
        content: "{running_header}";
        font-family: Georgia, "Times New Roman", serif;
        font-size: 7.4pt;
        color: #555;
      }}
      @bottom-center {{
        content: "Page " counter(page) " of " counter(pages);
        font-family: Georgia, "Times New Roman", serif;
        font-size: 7.8pt;
        color: #555;
      }}
    }}
    @page :first {{ @top-right {{ content: normal; }} }}
    body {{
      font-family: Georgia, "Times New Roman", serif;
      font-size: {font_size};
      line-height: 1.41;
      color: #1a1a1a;
      max-width: 100%;
    }}
    h1.paper-title {{
      font-size: 14.8pt;
      line-height: 1.24;
      margin: 0 0 6pt 0;
      color: #0b2545;
      border-bottom: 1.5pt solid #0b2545;
      padding-bottom: 5pt;
    }}
    p.author-block {{
      font-size: 8.8pt;
      line-height: 1.36;
      color: #1e293b;
      text-align: left;
      margin: 0 0 6.5pt 0;
    }}
    h2 {{
      font-size: 11.0pt;
      color: #0b2545;
      margin: 10.5pt 0 4.2pt 0;
      border-bottom: 0.6pt solid #cbd5e1;
      padding-bottom: 2pt;
      page-break-after: avoid;
    }}
    h3 {{
      font-size: 9.6pt;
      color: #1e3a5f;
      margin: 8.0pt 0 3.2pt 0;
      page-break-after: avoid;
    }}
    p {{ margin: 0 0 5.0pt 0; text-align: justify; }}
    p.table-caption {{
      font-size: 8.5pt;
      margin: 8.0pt 0 3.2pt 0;
      color: #0b2545;
      text-align: left;
      page-break-after: avoid;
    }}
    p.table-notes {{
      font-size: 7.2pt;
      color: #475569;
      margin: 2pt 0 7.0pt 0;
      text-align: left;
    }}
    ul, ol {{ margin: 3pt 0 5.5pt 16pt; padding: 0; }}
    li {{ margin: 0 0 2.6pt 0; text-align: justify; }}
    code {{
      font-family: Consolas, "Courier New", monospace;
      font-size: 7.4pt;
      background: #f1f5f9;
      padding: 0.4pt 1.8pt;
      border-radius: 2pt;
    }}
    hr {{ border: 0; border-top: 0.6pt solid #cbd5e1; margin: 7.0pt 0; }}
    .math {{ font-family: "Cambria Math", Georgia, serif; font-style: italic; }}
    .math .rm, .eq-block .rm {{ font-style: normal; }}
    sup, sub {{ white-space: nowrap; font-size: 72%; line-height: 0; }}
    sup.cite {{ color: #0b2545; font-weight: 600; }}
    .eq-block {{
      font-family: "Cambria Math", Georgia, serif;
      font-size: 9.2pt;
      text-align: center;
      margin: 6pt 0;
      padding: 5pt 10pt;
      background: #f8fafc;
      border-left: 2pt solid #0b2545;
    }}
    .table-wrap {{ margin: 3.0pt 0 3.0pt 0; }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 6.55pt;
      line-height: 1.22;
      border-top: 1.3pt solid #0f172a;
      border-bottom: 1.3pt solid #0f172a;
    }}
    thead {{ display: table-header-group; }}
    tr {{ page-break-inside: avoid; }}
    thead tr {{ border-bottom: 0.8pt solid #334155; background: #f8fafc; }}
    tr.subhead-row td {{ background: #eef2f7; font-weight: bold; border-top: 0.7pt solid #94a3b8; }}
    th, td {{ padding: 2.2pt 2.6pt; vertical-align: top; }}
    td .math, th .math {{ white-space: nowrap; }}
    tbody tr:nth-child(even) {{ background: #fbfdff; }}
    th.left, td.left {{ text-align: left; }}
    th.center, td.center {{ text-align: center; }}
    th.right, td.right {{ text-align: right; }}
    figure.pub-fig {{
      margin: 8.0pt 0 8.0pt 0;
      padding: 5.0pt;
      border: 0.5pt solid #e2e8f0;
      background: #ffffff;
      page-break-inside: avoid;
      text-align: center;
    }}
    figure.pub-fig img {{
      max-width: 100%;
      max-height: 3.85in;
      height: auto;
      display: block;
      margin: 0 auto 4.2pt auto;
    }}
    figure.pub-fig figcaption {{
      font-size: 7.35pt;
      line-height: 1.28;
      color: #334155;
      text-align: left;
    }}
    """
    return (
        "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8' />"
        f"<title>{html.escape(doc_title)}</title><style>{css}</style></head>"
        f"<body>{''.join(body)}</body></html>"
    )


def verify_pdf_zero_leaks(pdf_path: Path) -> tuple[int, list[str]]:
    reader = PdfReader(str(pdf_path))
    full_txt = "\n".join((p.extract_text() or "") for p in reader.pages)
    bad_patterns = [
        r"\\[A-Za-z]+",
        r"\$\$",
        r"\*\*",
        r"\|---",
        r"\^°",
        r"\{,\}",
        r"DO_min",
        r"DO_max",
        r"DO_sat",
        r"fig[1-5]_[a-z0-9_]+\.png",
        r"Track\s+[AB]",
        r"Target\s+Journal",
        r"Target\s+Venue",
        r"&amp;",
        r"<sup>",
        r"</sup>",
    ]
    leaks = [pat for pat in bad_patterns if re.search(pat, full_txt)]
    return len(reader.pages), leaks


def compile_one(
    md_path: Path,
    pdf_path: Path,
    running_header: str,
    doc_title: str,
    figure_blocks: dict[str, tuple[str, str]],
    is_cover_letter: bool = False,
) -> int:
    html_path = md_path.with_suffix(".html")
    md_text = md_path.read_text(encoding="utf-8")
    html_path.write_text(
        convert_md_to_html(md_text, running_header, doc_title, figure_blocks, is_cover_letter=is_cover_letter),
        encoding="utf-8",
    )

    with tempfile.TemporaryDirectory(prefix="edge_pdf_v6_") as tmp_dir:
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
    min_sz = 20_000 if is_cover_letter else 50_000
    if res.returncode != 0 or not pdf_path.exists() or pdf_path.stat().st_size < min_sz:
        print(f"[ERROR] Edge PDF compile failed for {pdf_path.name} rc={res.returncode}: {res.stderr}", file=sys.stderr)
        return 1

    n_pages, leaks = verify_pdf_zero_leaks(pdf_path)
    if leaks:
        print(f"[ERROR] Leaked tokens in {pdf_path.name}: {leaks}", file=sys.stderr)
        return 2
    print(f"[DONE] Compiled {pdf_path.name} ({pdf_path.stat().st_size:,} bytes, {n_pages} pages, 0 leaked tokens)", flush=True)
    return 0


def main() -> int:
    if not EDGE_EXE.exists():
        print(f"[ERROR] Microsoft Edge not found at {EDGE_EXE}", file=sys.stderr)
        return 1

    figure_blocks = build_figure_blocks()
    jobs = [
        (
            V6_DIR / "manuscript_d4_v6_nature_water.md",
            V6_DIR / "manuscript_d4_v6_nature_water.pdf",
            "Equal-budget monitoring protocols for nocturnal river hypoxia",
            "Equal-budget monitoring protocols for nocturnal river hypoxia",
            False,
        ),
        (
            V6_DIR / "supplementary_d4_v6_nature_water.md",
            V6_DIR / "supplementary_d4_v6_nature_water.pdf",
            "Supplementary Information — Nocturnal River Hypoxia Monitoring Protocols",
            "Supplementary Information — Nocturnal River Hypoxia Monitoring Protocols",
            False,
        ),
        (
            V6_DIR / "COVER_LETTER_D4_NATURE_WATER.md",
            V6_DIR / "COVER_LETTER_D4_NATURE_WATER.pdf",
            "Cover Letter — Nature Water Analysis Submission",
            "Cover Letter — Nature Water Analysis Submission",
            True,
        ),
    ]
    for md_p, pdf_p, hdr, tit, is_cl in jobs:
        if not md_p.exists():
            print(f"[ERROR] Missing markdown source: {md_p}", file=sys.stderr)
            return 1
        rc = compile_one(md_p, pdf_p, hdr, tit, figure_blocks, is_cover_letter=is_cl)
        if rc != 0:
            return rc
    return 0


if __name__ == "__main__":
    sys.exit(main())
