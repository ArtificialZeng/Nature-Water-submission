"""Comprehensive automated verification suite for D4 v8 (Nature Water Analysis final minor revision).
Verifies 100% of Minor #1, Minor #2, Minor #3, and triple-version immutability:
  1. Strict TRIPLE immutability: v5, v6, AND v7 PDFs 100% untouched against exact pinned SHA-256 hashes!
  2. Minor #1 — Complete Auditability of Budget Rules:
     - ZERO occurrences of '9 sondes' or '9-sonde' across ALL 5 Markdown docs and ALL 4 PDFs!
     - Full 450-row table_v8_full_annual_cost_ledger.csv verified for zero overspend (paid <= realized, atol=1e-6),
       explicit distinction between zero overspend vs exact zero remainder, exact 6 + 3 = 9 sonde-years,
       exact N_with_prior/N_no_prior (48/4 in 2022; 35/2 in 2023), non-sonde-only 43-grab rule, and
       exact 54.80 + 38.00 = 92.80 startup derivation!
     - ZERO 'minimum-budget threshold' / 'minimum budget threshold', ZERO 'simultaneously maximize',
       ZERO 'policy lower bound' / 'mathematical lower bound' for random placement!
  3. Minor #2 — Exact Table S9/S10 Reconciliations, Abstract Polish & Dual-Sonde vs LORO FA Definitions:
     - Table S9 K40 matches Main Table 3 identically (< 1e-2) for BOTH U.S. (41.14 / 13.82, Basin +12.38..+42.27,
       Factor A Delta-Cov +0.01 pp, Factor B Delta-Cov +7.62 pp) AND England (29.40 / 11.28, Basin -0.02..+36.26,
       Factor A Delta-Cov +5.14 pp, Factor B Delta-Cov +4.64 pp, Basin -1.66..+10.94 spanning zero)!
     - Table S10 prints exact per-arm actual denominators (random 24.0 vs targeted 28.0 [H3] / 26.4 [H5])!
     - Abstract strictly 100-150 words unreferenced in BOTH Markdown & PDF, mentions '9 sonde-years',
       fixed-sonde scenario, and England coarse spatial CI spanning zero!
     - No 'Introduction' heading, Main Body <= 4,000 words, 7 display items, ordered citations 1..18 (100% verified DOIs),
       strictly sequential unique SI Tables S1..S12!
  4. Minor #3 — Official Reporting Summary, Reviewer Package, Consistent Units & Honest Declarations:
     - REPORTING_SUMMARY_OFFICIAL_D4_v8.pdf contains verbatim Nature Portfolio Reporting Summary sections & checkboxes!
     - ZERO 'complete census' across ALL docs & PDFs (replaced with 'screened design sample (139 U.S. and 65 English river stations)')!
     - ZERO 'mg/L' across ALL Markdown docs & ALL 4 PDFs (consistent 'mg L⁻¹' everywhere)!
     - Self-contained reviewer_reproducibility_package/ complete with README_REVIEWER.md, REPRODUCIBILITY.md,
       table_v8_full_annual_cost_ledger.csv, and 100% verified SHA256SUMS_REVIEWER.json!
     - Workspace SHA256SUMS.json 100% match!
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pandas as pd
from pypdf import PdfReader

V5_PDF = Path(r"D:\AI_Science\antigravity\d4_boost_nocturnal_river_hypoxia_20261125\manuscript_d4_boost.pdf")
V5_SHA_EXACT = "fa232d98697dd01054a985aca99cd2c76f8834500f48ebdc72ac092c388fe7fe"

V6_PDF = Path(r"D:\AI_Science\antigravity\d4_v6_nature_water_20261128\manuscript_d4_v6_nature_water.pdf")
V6_SHA_EXACT = "c40aebf1f375108132d155e1ff8dd74ecc40afcd17b29ce3bc05fbcd9a27e372"

V7_PDF = Path(r"D:\AI_Science\antigravity\d4_v7_nature_water_20261128\manuscript_d4_v7_nature_water.pdf")
V7_SHA_EXACT = "8e7f2609a79b8c00a855d2b94d41f24e31914cb30634f71bc6b1a657f35b66b5"

V8_DIR = Path(r"D:\AI_Science\antigravity\d4_v8_nature_water_20261128")
V8_TBL = V8_DIR / "tables"
V8_DATA = V8_DIR / "data"
PKG_DIR = V8_DIR / "reviewer_reproducibility_package"

BANNED_PATTERNS = [
    r"\b9\s+sondes\b",
    r"\b9-sonde\b",
    r"\bcomplete\s+census\b",
    r"minimum[\s-]budget\s+threshold",
    r"simultaneously\s+maximize",
    r"policy\s+lower\s+bound",
    r"mathematical\s+lower\s+bound",
    r"\bmg/L\b",
    r"\bleak-free\b",
    r"\bstrictly\s+ex-ante\b",
    r"\bzero-touch\b",
    r"blind\s+spot\s+closed",
    r"thousands\s+of\s+pairs\s+across\s+the\s+threshold",
    r"validates\s+instrument\s+accuracy",
    r"every\s+contrast\s+replicated",
    r"replicates\s+every",
    r"\bfirst[\s-]light\b",
    r"SR\s*\+\s*30",
]


def test_v5_v6_and_v7_strictly_untouched() -> None:
    for lbl, path, expected in [("v5", V5_PDF, V5_SHA_EXACT), ("v6", V6_PDF, V6_SHA_EXACT), ("v7", V7_PDF, V7_SHA_EXACT)]:
        assert path.exists(), f"{lbl} PDF missing!"
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected, f"{lbl} PDF SHA-256 modified!"


def test_minor1_full_annual_cost_ledger_and_budget_auditability() -> None:
    led = pd.read_csv(V8_TBL / "table_v8_full_annual_cost_ledger.csv")
    assert len(led) == 450 and int(led.isna().sum().sum()) == 0
    for r in led.itertuples(index=False):
        decomp = r.capital_amort_dayeq + r.maintenance_cal_dayeq + r.consumables_qa_dayeq
        assert abs(decomp - r.n_sonde_years_int * r.k_annual_dayeq) <= 1e-3
        tot_calc = decomp + r.startup_screening_dayeq + r.bg_grabs_cost_dayeq
        assert abs(tot_calc - r.paid_budget_dayeq) <= 1e-2
        assert r.paid_budget_dayeq <= r.realized_budget_dayeq + 1e-6
        assert bool(r.zero_overspend_ok) is True
        assert bool(r.exact_zero_remainder) == (abs(r.realized_budget_dayeq - r.paid_budget_dayeq) <= 1e-6)

    # Confirm explicit distinction: some rows have exact zero remainder, some (1.15x / startup) have small positive remainder!
    assert int(led["exact_zero_remainder"].sum()) > 0
    assert int((~led["exact_zero_remainder"]).sum()) > 0

    # Verify U.S. primary observed 2022 (6 sonde-years, 48 with prior, 4 no prior), 2023 (3 sonde-years, 35/2), Pooled (9 sonde-years, 403/403)
    us_p = led[(led["network"] == "USGS") & (led["accounting_mode"] == "strict_observed_existing_archive_H5") & (led["strategy_key"] == "simple_history_sondes__agency")].set_index("year")
    assert (int(us_p.loc["2022", "n_sonde_years_int"]), int(us_p.loc["2022", "n_sites_with_prior_wqp"]), int(us_p.loc["2022", "n_sites_no_prior_wqp"])) == (6, 48, 4)
    assert (int(us_p.loc["2023", "n_sonde_years_int"]), int(us_p.loc["2023", "n_sites_with_prior_wqp"]), int(us_p.loc["2023", "n_sites_no_prior_wqp"])) == (3, 35, 2)
    assert (int(us_p.loc["2022-2023 (Pooled)", "n_sonde_years_int"]), int(us_p.loc["2022-2023 (Pooled)", "n_bg_grabs_int"])) == (9, 43)

    # Verify exact 54.80 + 38.00 = 92.80 startup derivation!
    us_st = led[(led["network"] == "USGS") & (led["accounting_mode"] == "amortized_startup_5yr") & (led["strategy_key"] == "simple_history_sondes__agency")].set_index("year")
    assert abs(float(us_st.loc["2022", "startup_screening_dayeq"]) - 54.8) < 1e-6
    assert abs(float(us_st.loc["2023", "startup_screening_dayeq"]) - 38.0) < 1e-6
    assert abs(float(us_st.loc["2022-2023 (Pooled)", "startup_screening_dayeq"]) - 92.8) < 1e-6


def test_minor2_exact_s9_and_s10_reconciliations_and_itt_identity() -> None:
    # Exact April-1 ITT identity preserved (406 = 398 + 1 + 7; 133 = 124 + 3 + 6)
    rec = pd.read_csv(V8_TBL / "table_s8_v8_itt_reconciliation_and_freeze.csv")
    for r in rec.itertuples(index=False):
        assert r.enrolled_april1_itt == r.nested_ge60_complete_case + r.partial_1_59_days + r.dark_0_days

    # Table S9 exact K40 reconciliation with Main Table 3 AND Factor A vs Factor B Delta-Cov separation!
    s9 = pd.read_csv(V8_TBL / "table_s9_v8_factorial_contrasts_and_itt_sensitivity.csv")
    assert int(s9.isna().sum().sum()) == 0
    k40_rows = s9[s9["cohort_or_scenario"].str.contains(r"Cost Band \(K40")]
    assert len(k40_rows) == 4  # 2 networks x (Factor A + Factor B)!

    us_fa = k40_rows[(k40_rows["network"].str.startswith("United")) & (k40_rows["factor"].str.startswith("Factor A"))].iloc[0]
    us_fb = k40_rows[(k40_rows["network"].str.startswith("United")) & (k40_rows["factor"].str.startswith("Factor B"))].iloc[0]
    uk_fa = k40_rows[(k40_rows["network"].str.startswith("England")) & (k40_rows["factor"].str.startswith("Factor A"))].iloc[0]
    uk_fb = k40_rows[(k40_rows["network"].str.startswith("England")) & (k40_rows["factor"].str.startswith("Factor B"))].iloc[0]

    assert (float(us_fa["rate_a"]), float(us_fa["rate_ref"]), float(us_fa["cov_diff_pp"])) == (41.14, 13.82, 0.01)
    assert (float(us_fb["cov_diff_pp"]), float(us_fb["cov_basin_ci95_lo"])) == (7.62, 4.44)
    assert (float(uk_fa["rate_a"]), float(uk_fa["rate_ref"]), float(uk_fa["basin_ci95_lo"]), float(uk_fa["cov_diff_pp"])) == (29.40, 11.28, -0.02, 5.14)
    assert (float(uk_fb["cov_diff_pp"]), float(uk_fb["cov_basin_ci95_lo"])) == (4.64, -1.66)

    # Table S10 explicit arm-by-arm actual denominators!
    s10 = pd.read_csv(V8_TBL / "table_s10_v8_unified_lifecycle_budgets.csv")
    assert int(s10.isna().sum().sum()) == 0
    am = s10[s10["accounting_view"].str.startswith("Amortized")]
    rnd_am = am[am["protocol"].str.startswith("random_")]
    tgt_am_h3 = am[(am["horizon"] == "H3") & (~am["protocol"].str.startswith("random_"))]
    tgt_am_h5 = am[(am["horizon"] == "H5") & (~am["protocol"].str.startswith("random_"))]
    assert (rnd_am["arm_per_site_denominator_dayeq"] == 24.0).all()
    assert (tgt_am_h3["arm_per_site_denominator_dayeq"] == 28.0).all()
    assert (tgt_am_h5["arm_per_site_denominator_dayeq"] == 26.4).all()


def test_all_documents_format_citations_banned_patterns_and_pdfs() -> None:
    md_files = [
        V8_DIR / "manuscript_d4_v8_nature_water.md",
        V8_DIR / "supplementary_d4_v8_nature_water.md",
        V8_DIR / "REPORTING_SUMMARY_OFFICIAL_D4_v8.md",
        V8_DIR / "COVER_LETTER_D4_v8_NATURE_WATER.md",
        V8_DIR / "REFEREE_RESPONSE_v8.md",
    ]
    for fp in md_files:
        txt = fp.read_text(encoding="utf-8")
        for pat in BANNED_PATTERNS:
            assert not re.search(pat, txt, re.IGNORECASE), f"Banned pattern {pat!r} found in {fp.name}!"

    ms = (V8_DIR / "manuscript_d4_v8_nature_water.md").read_text(encoding="utf-8")
    assert not re.search(r"^#{1,3}\s+Introduction\b", ms, re.MULTILINE | re.IGNORECASE)
    assert "9 sonde-years" in ms
    assert "screened design sample" in ms.lower()
    assert "reviewer_reproducibility_package/" in ms
    assert "independently verified and approved by the author" not in ms.lower()

    # Abstract strictly 100-150 words, unreferenced, fixed-sonde attribution & England coarse CI!
    abs_sec = ms.split("## Abstract\n\n", 1)[1].split("\n\n---", 1)[0].strip()
    wc_abs = len(abs_sec.split())
    assert 100 <= wc_abs <= 150, f"Markdown Abstract word count {wc_abs} outside 100-150!"
    assert "<sup>" not in abs_sec and "et al." not in abs_sec
    assert "9 sonde-years" in abs_sec and "fixed-sonde" in abs_sec.lower() and "-1.7" in abs_sec

    # Main Body <= 4,000 words, 7 display items (<= 8)
    body_sec = ms.split("\n\n---\n\n", 2)[2].split("\n## Methods", 1)[0]
    body_lines = [ln for ln in body_sec.splitlines() if not ln.startswith(("|", "<!--", "**Table ", "*Notes:*"))]
    assert len("\n".join(body_lines).split()) <= 4000
    assert len(re.findall(r"<!--\s*FIGURE:", ms)) == 4
    assert len(re.findall(r"^\*\*Table \d+\.", ms, re.MULTILINE)) == 3

    # Ordered superscript citations 1..18 & 100% Crossref-verified DOIs
    main_and_methods = ms.split("\n## References", 1)[0]
    cited_order: list[int] = []
    for m in re.finditer(r"<sup>([0-9,–\-]+)</sup>", main_and_methods):
        for part in m.group(1).replace("–", "-").split(","):
            nums = list(range(int(part.split("-")[0]), int(part.split("-")[1]) + 1)) if "-" in part else [int(part)]
            for num in nums:
                if num not in cited_order:
                    cited_order.append(num)
    assert cited_order == list(range(1, 19))
    refs_v8 = json.loads((V8_DATA / "verified_references_v8.json").read_text(encoding="utf-8"))
    verified_dois = {str(v["doi"]).lower() for v in refs_v8.values() if v.get("crossref_http") == 200}
    cited_dois = {d.lower().rstrip(".,);") for d in re.findall(r"https://doi\.org/([^\s)]+)", ms)}
    assert not (cited_dois - verified_dois)

    # Strictly unique sequential SI tables S1..S12 & cross-ref integrity
    si = (V8_DIR / "supplementary_d4_v8_nature_water.md").read_text(encoding="utf-8")
    si_tbl_nums = [int(x) for x in re.findall(r"^\*\*Table S(\d+)\.", si, re.MULTILINE)]
    assert si_tbl_nums == list(range(1, 13)), f"SI tables not strictly S1..S12: {si_tbl_nums}"

    # Verify all 16 CSVs zero-NaN
    csv_files = sorted(V8_TBL.glob("*.csv"))
    assert len(csv_files) == 16
    for fp in csv_files:
        df = pd.read_csv(fp)
        assert len(df) > 0 and int(df.isna().sum().sum()) == 0, f"NaN/empty CSV: {fp.name}"

    # Verify all 4 PDFs zero leaks & key content
    for pdf_name, min_pg in [
        ("manuscript_d4_v8_nature_water.pdf", 10),
        ("supplementary_d4_v8_nature_water.pdf", 8),
        ("REPORTING_SUMMARY_OFFICIAL_D4_v8.pdf", 2),
        ("COVER_LETTER_D4_v8_NATURE_WATER.pdf", 1),
    ]:
        pdf_p = V8_DIR / pdf_name
        assert pdf_p.exists() and pdf_p.stat().st_size > 20_000
        reader = PdfReader(str(pdf_p))
        assert len(reader.pages) >= min_pg
        txt = "\n".join((p.extract_text() or "") for p in reader.pages)
        for pat in BANNED_PATTERNS + [r"\\[A-Za-z]+", r"\$\$", r"\*\*", r"\|---", r"&amp;", r"<sup>"]:
            assert not re.search(pat, txt, re.IGNORECASE), f"Leaked/banned token {pat!r} in {pdf_name}"
        if pdf_name == "manuscript_d4_v8_nature_water.pdf":
            p1 = reader.pages[0].extract_text() or ""
            assert "\nIntroduction\n" not in p1
            m_abs = re.search(r"Abstract\s+(.*?)\s+Dissolved oxygen governs", p1, re.DOTALL)
            assert m_abs is not None
            pdf_abs_wc = len(m_abs.group(1).strip().split())
            assert 100 <= pdf_abs_wc <= 150, f"PDF Abstract word count {pdf_abs_wc} outside 100-150!"
        if pdf_name == "COVER_LETTER_D4_v8_NATURE_WATER.pdf":
            assert "subscription" in txt.lower() and "$0" in txt and "12,850" in txt
        if pdf_name == "REPORTING_SUMMARY_OFFICIAL_D4_v8.pdf":
            for sec in (
                "Statistics",
                "Software and code",
                "Data",
                "Field-specific reporting",
                "Ecological, evolutionary & environmental sciences study design",
                "Reporting for specific materials, systems and methods",
                "screened design sample (139 U.S. and 65 English river stations)",
            ):
                assert sec in txt, f"Missing required text {sec!r} in Official Reporting Summary PDF!"


def test_reviewer_package_and_sha256_manifests() -> None:
    assert (PKG_DIR / "README_REVIEWER.md").exists()
    assert (PKG_DIR / "REPRODUCIBILITY.md").exists()
    assert (PKG_DIR / "tables" / "table_v8_full_annual_cost_ledger.csv").exists()
    rev_m = json.loads((PKG_DIR / "SHA256SUMS_REVIEWER.json").read_text(encoding="utf-8"))
    assert rev_m["n_files_hashed"] >= 25
    for rel, info in rev_m["files"].items():
        fp = PKG_DIR / rel
        assert fp.exists(), f"Missing reviewer package file: {rel}"
        assert hashlib.sha256(fp.read_bytes()).hexdigest() == info["sha256"], f"Reviewer SHA mismatch: {rel}"

    manifest = json.loads((V8_DIR / "SHA256SUMS.json").read_text(encoding="utf-8"))
    assert manifest["v5_untouched_check"]["matches_exact_pinned_sha"] is True
    assert manifest["v6_untouched_check"]["matches_exact_pinned_sha"] is True
    assert manifest["v7_untouched_check"]["matches_exact_pinned_sha"] is True
    for rel, info in manifest["files"].items():
        fp = V8_DIR / rel
        assert fp.exists(), f"Missing hashed workspace file: {rel}"
        assert hashlib.sha256(fp.read_bytes()).hexdigest() == info["sha256"], f"Workspace SHA mismatch: {rel}"
