"""Comprehensive automated verification suite for D4 v6 (Nature Water Analysis revision).
Verifies:
  1. Strict v5 isolation (v5 PDF SHA-256 fa232d98697dd010... 100% untouched!).
  2. Official Nature Water Analysis format:
     - ZERO 'Introduction' section heading!
     - Unreferenced Abstract strictly 100-150 words (BOTH Markdown & PDF-extracted text!)
     - Main Body <= 4,000 words, <= 8 display items (4 Figures + 3 Tables = 7)
     - Official Nature superscript numbered citations strictly ordered by first appearance (1..N)
     - Complete Nature Portfolio declarations (Data availability, Code availability, Author contributions [CRediT],
       Competing interests, Funding, Use of AI-assisted tools, Reporting Summary)
     - Verbatim sole author block
     - Separate SI PDF + Cover Letter PDF specifying traditional Subscription ($0 APC) route
  3. Zero premature/overconfident claims:
     - ZERO 'only' pre-nadir overclaim!
     - Abstract qualifies pre-nadir warning under 60-min confirmation AND discloses +1.0 h England under 120-min!
     - Table 2 flags England sparse-intensity CIs spanning zero!
  4. Complete 4x2 Factorial Decomposition, Strictly Ex-Ante April-1 ITT Cohort (retaining <60d & 0d dark sites!),
     and Unified Multi-Year Lifecycle Budgets (H=3 & H=5 yr).
  5. Substantive New Public Incremental Evidence:
     - Unseen 2025 (Approved) & 2026 (Provisional) USGS seasons + UK EA 2026 unseen season
     - Real pre-dawn dual-sensor independent verification (USGS & UK EA)
     - Completely unseen held-out CONUS river network
     - Exact archived real agency visit-date replay
  6. Zero-NaN CSV tables, 100% live Crossref-verified DOIs, zero PDF leaks, and 100% SHA256SUMS.json match.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pandas as pd
from pypdf import PdfReader

V5_PDF = Path(r"D:\AI_Science\antigravity\d4_boost_nocturnal_river_hypoxia_20261125\manuscript_d4_nature_water.pdf")
EXPECTED_V5_PREFIX = "fa232d98697dd010"

V6_DIR = Path(r"D:\AI_Science\antigravity\d4_v6_nature_water_20261128")
V6_RES = V6_DIR / "results"
V6_TBL = V6_DIR / "tables"
V6_FIG = V6_DIR / "figures"
V6_DATA = V6_DIR / "data"


def test_v5_workspace_pdf_strictly_untouched() -> None:
    assert V5_PDF.exists(), "v5 manuscript PDF missing!"
    sha = hashlib.sha256(V5_PDF.read_bytes()).hexdigest()
    assert sha.startswith(EXPECTED_V5_PREFIX), f"v5 PDF SHA-256 changed! Got {sha}"


def test_4x2_factorial_april1_itt_and_unified_lifecycle_budgets() -> None:
    r02 = json.loads((V6_RES / "02_factorial_itt_lifecycle.json").read_text(encoding="utf-8"))
    for net in ("USGS", "EA"):
        itt = r02["networks"][net]["primary_april1_itt"]
        cc = r02["networks"][net]["sensitivity_complete_case_ge60d"]

        # April-1 ITT MUST retain both partial (<60d) AND completely dark (0d) enrolled site-years!
        assert itt["n_partial_1_59_days"] >= 1
        assert itt["n_zero_day_dark"] >= 1
        assert itt["n_eval_site_years"] > cc["n_eval_site_years"]

        # Complete 4x2 factorial contrasts present with BOTH Basin x Year AND Basin CR1 CIs
        fa_clk = itt["factor_a_site_selection_contrasts"]["fixed_agency_clock"]
        fa_fl = itt["factor_a_site_selection_contrasts"]["fixed_first_light"]
        for fa in (fa_clk, fa_fl):
            for req in ("simple_history_vs_random", "composite_vs_random", "composite_vs_simple_history"):
                assert req in fa
                assert "primary_ep_basin_year_cr1" in fa[req]
                assert "primary_ep_basin_cr1" in fa[req]
            # Simple operational history beats Random 20% with Basin x Year CI > 0
            assert fa["simple_history_vs_random"]["primary_ep_basin_year_cr1"]["ci95"][0] > 0.0

        fb = itt["factor_b_background_clock_contrasts"]
        for req_b in ("within_grab_only", "within_random_20pct", "within_simple_history_20pct", "within_composite_20pct"):
            assert req_b in fb
            assert "primary_ep_basin_year_cr1" in fb[req_b]
            assert "primary_ep_basin_cr1" in fb[req_b]
            assert "impaired_cov_basin_year_cr1" in fb[req_b]
            # Factor B First-Light meaningfully lifts impaired reach coverage across hybrid strategies
            assert fb[req_b]["impaired_cov_basin_year_cr1"]["diff"] > 0.0

        # Unified multi-year lifecycle budgets (H=3 & H=5 yr): Simple History beats Random even with cold-start Year-1 screening!
        for hk in ("H3", "H5"):
            lc = itt["unified_lifecycle_budgets"][hk]
            c_sr = lc["cold_start_contrasts"]["simple_history_vs_random_clock_fixed_by_cr1"]
            assert c_sr["ci95"][0] > 0.0


def test_new_public_external_validation_and_real_visit_replay() -> None:
    r03 = json.loads((V6_RES / "03_real_archived_visit_replay.json").read_text(encoding="utf-8"))
    r04 = json.loads((V6_RES / "04_external_validation_suite.json").read_text(encoding="utf-8"))

    # Real archived visit replay on BOTH U.S. WQP and UK EA WQA
    assert r03["us_wqp_replay"]["n_real_crew_visit_days"] >= 500
    assert r03["us_wqp_replay"]["first_light_ep_per_100_visits_raw"] > r03["us_wqp_replay"]["actual_ep_per_100_visits"]
    assert r03["us_wqp_replay"]["exact_budget_reallocation_using_prior_real_visits"]["simple_vs_random_ratio"] > 1.5
    assert r03["uk_ea_wqa_replay"]["le_0p5km_primary"]["n_real_crew_visit_days"] >= 100

    # Strictly post-design unseen seasons: USGS 2025 (A), USGS 2026 (P), UK EA 2026
    us25 = r04["unseen_post_design_seasons"]["usgs_2025_approved_unseen"]
    us26 = r04["unseen_post_design_seasons"]["usgs_2026_provisional_unseen"]
    uk26 = r04["unseen_post_design_seasons"]["uk_ea_2026_unseen"]
    assert us25["data_qualifier_audit"]["pct_approved"] > 90.0
    assert us26["data_qualifier_audit"]["pct_provisional"] > 50.0
    assert us25["loro"]["paired_gain_predawn_vs_1430_pp"][0] > 30.0
    assert us26["loro"]["paired_gain_predawn_vs_1430_pp"][0] > 30.0
    assert us25["april1_itt_factorial"]["contrasts"]["simple_history_vs_random_clock_fixed"]["ci95"][0] > 0.0
    assert uk26["april1_itt_factorial"]["n_enrolled_apr1_itt"] >= 15

    # Pre-dawn dual-sensor independent verification (closing WQP's 0 pre-dawn gap!)
    du = r04["dual_sensor_predawn_verification"]["usgs_dual"]
    dk = r04["dual_sensor_predawn_verification"]["uk_ea_dual"]
    tot_pd_46 = du.get("agreement_predawn_2h_4_to_6_mgL", {}).get("n_pairs", 0) + dk.get("agreement_predawn_2h_4_to_6_mgL", {}).get("n_pairs", 0)
    assert tot_pd_46 > 100, f"Expected real pre-dawn 4-6 mg/L dual-sensor pairs, got {tot_pd_46}"

    # Unseen held-out independent CONUS river network
    ho = r04["unseen_heldout_river_network"]
    assert ho["n_unseen_sites"] >= 50
    assert ho["loro_all_2022_2025"]["paired_gain_predawn_vs_1430_pp"][0] > 30.0
    assert ho["april1_itt_factorial_2023_2025"]["contrasts"]["simple_history_vs_random_clock_fixed"]["ci95"][0] > 0.0


def test_nature_water_analysis_formatting_rules_citations_and_no_overclaims() -> None:
    md_path = V6_DIR / "manuscript_d4_v6_nature_water.md"
    md = md_path.read_text(encoding="utf-8")

    # 1. NO 'Introduction' section heading! (Nature Water Analysis requirement!)
    assert not re.search(r"^#{1,3}\s+Introduction\b", md, re.MULTILINE | re.IGNORECASE), "Forbidden 'Introduction' heading present!"

    # 2. NO 'only' pre-nadir overclaim!
    assert not re.search(r"\bonly\b[^.\n]{0,80}pre-nadir", md, re.IGNORECASE), "Premature 'only ... pre-nadir' overclaim detected!"
    assert "only equal-budget pathway" not in md.lower()

    # 3. Unreferenced Abstract strictly 100-150 words AND discloses 60-min confirmation + England 120-min (+1.0 h)!
    abs_sec = md.split("## Abstract\n\n", 1)[1].split("\n\n---", 1)[0].strip()
    wc_abs = len(abs_sec.split())
    assert 100 <= wc_abs <= 150, f"Markdown Abstract word count {wc_abs} outside 100-150!"
    assert "et al." not in abs_sec and "<sup>" not in abs_sec and "doi.org" not in abs_sec
    assert "60-min" in abs_sec and "120-min" in abs_sec and "1.0 h" in abs_sec

    # 4. Main Body <= 4,000 words (unheaded Intro + Results + Discussion, excluding Abstract/Methods/Tables)
    body_sec = md.split("\n\n---\n\n", 2)[2].split("\n## Methods", 1)[0]
    body_lines = [ln for ln in body_sec.splitlines() if not ln.startswith(("|", "<!--", "**Table ", "*Notes:*"))]
    wc_body = len("\n".join(body_lines).split())
    assert wc_body <= 4000, f"Main body word count {wc_body} exceeds 4,000!"

    # 5. <= 8 Main display items (4 Figures + 3 Tables = 7)
    n_figs = len(re.findall(r"<!--\s*FIGURE:", md))
    n_tbls = len(re.findall(r"^\*\*Table \d+\.", md, re.MULTILINE))
    assert n_figs == 4 and n_tbls == 3 and (n_figs + n_tbls) <= 8

    # 6. Official Nature superscript numbered citations strictly ordered by first appearance (1..N)
    main_and_methods = md.split("\n## References", 1)[0]
    cited_order: list[int] = []
    for m in re.finditer(r"<sup>([0-9,–\-]+)</sup>", main_and_methods):
        tok = m.group(1).replace("–", "-")
        for part in tok.split(","):
            if "-" in part:
                a, b = [int(x) for x in part.split("-")]
                nums = list(range(a, b + 1))
            else:
                nums = [int(part)]
            for num in nums:
                if num not in cited_order:
                    cited_order.append(num)
    assert len(cited_order) >= 16, f"Too few superscript citations found: {cited_order}"
    assert cited_order == list(range(1, len(cited_order) + 1)), f"Citations not strictly ordered by first appearance! Got {cited_order}"

    # 7. Verbatim sole author block & complete Nature Portfolio declarations
    assert "Zijian Zeng" in md
    assert "Institute of Computer Science and Digital Innovation, UCSI University, Kuala Lumpur, 56000, MALAYSIA" in md
    assert "zijianzeng@foxmail.com; 1002266693@ucsiuniversity.edu.my" in md
    for decl in ("Data availability", "Code availability", "Author contributions", "Competing interests", "Funding", "Use of AI-assisted tools", "Reporting Summary"):
        assert decl in md, f"Missing mandatory Nature Portfolio declaration: {decl}"

    # 8. 100% live Crossref-verified DOIs (incl. Blaszczak 2023 & Elfferich 2024)
    refs_v6 = json.loads((V6_DATA / "verified_references_v6.json").read_text(encoding="utf-8"))
    verified_dois = {str(v["doi"]).lower() for v in refs_v6.values() if v.get("crossref_http") == 200}
    cited_dois = {d.lower().rstrip(".,);") for d in re.findall(r"https://doi\.org/([^\s)]+)", md)}
    assert len(cited_dois) >= 17
    assert not (cited_dois - verified_dois), f"Unverified DOIs cited: {cited_dois - verified_dois}"
    for req_doi in ("10.1002/lol2.10297", "10.1016/j.scitotenv.2024.176626", "10.3133/tm1d3", "10.3133/tm9a6.2"):
        assert req_doi in cited_dois

    # 9. Table 2 flags England sparse-intensity CIs spanning zero
    assert "†" in md and "span zero" in md.lower()


def test_zero_nan_tables_pdfs_cover_letter_and_sha256_manifest() -> None:
    csv_files = sorted(V6_TBL.glob("*.csv"))
    assert len(csv_files) >= 12
    for fp in csv_files:
        df = pd.read_csv(fp)
        assert len(df) > 0 and int(df.isna().sum().sum()) == 0, f"NaN or empty table: {fp.name}"

    for stem in (
        "fig1_nw_v6_clocks_dual_sensor_and_replay",
        "fig2_nw_v6_loro_unseen_and_cross_instrument",
        "fig3_nw_v6_duration_censoring_and_delays",
        "fig4_nw_v6_factorial_itt_lifecycle_and_external",
    ):
        assert (V6_FIG / f"{stem}.png").stat().st_size > 60_000
        assert (V6_FIG / f"{stem}.pdf").stat().st_size > 15_000

    for pdf_name, min_pages in [
        ("manuscript_d4_v6_nature_water.pdf", 10),
        ("supplementary_d4_v6_nature_water.pdf", 6),
        ("COVER_LETTER_D4_NATURE_WATER.pdf", 1),
    ]:
        pdf_p = V6_DIR / pdf_name
        assert pdf_p.exists() and pdf_p.stat().st_size > 20_000
        reader = PdfReader(str(pdf_p))
        assert len(reader.pages) >= min_pages
        txt = "\n".join((p.extract_text() or "") for p in reader.pages)
        for pat in (r"\\[A-Za-z]+", r"\$\$", r"\*\*", r"\|---", r"&amp;", r"<sup>", r"Track\s+[AB]"):
            assert not re.search(pat, txt), f"Leaked token {pat} in {pdf_name}"
        if pdf_name == "manuscript_d4_v6_nature_water.pdf":
            p1 = reader.pages[0].extract_text() or ""
            assert "\nIntroduction\n" not in p1
            m_abs = re.search(r"Abstract\s+(.*?)\s+Dissolved oxygen governs", p1, re.DOTALL)
            assert m_abs is not None, "Could not locate Abstract -> unheaded Intro boundary on PDF Page 1!"
            pdf_abs_wc = len(m_abs.group(1).strip().split())
            assert 100 <= pdf_abs_wc <= 150, f"PDF Abstract word count {pdf_abs_wc} outside 100-150!"
        if pdf_name == "COVER_LETTER_D4_NATURE_WATER.pdf":
            assert "subscription" in txt.lower() and "$0" in txt and "12,850" in txt

    manifest = json.loads((V6_DIR / "SHA256SUMS.json").read_text(encoding="utf-8"))
    assert manifest["v5_untouched_check"]["matches_expected_prefix"] is True
    assert manifest["v5_untouched_check"]["sha256"].startswith(EXPECTED_V5_PREFIX)
    for rel, info in manifest["files"].items():
        fp = V6_DIR / rel
        assert fp.exists(), f"Missing hashed file: {rel}"
        assert hashlib.sha256(fp.read_bytes()).hexdigest() == info["sha256"], f"SHA-256 mismatch: {rel}"
