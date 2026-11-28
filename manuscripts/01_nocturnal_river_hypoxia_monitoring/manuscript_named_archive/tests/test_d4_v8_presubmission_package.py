"""Automated pre-submission verification suite for D4 v8 (Nature Water, Analysis).

Verifies:
1. Strict 4-version immutability: v5, v6, v7, AND v8 (all 4 v8 PDFs + v8 SHA256SUMS.json) 100% untouched!
2. Reporting Summary draft relabeling: ZERO legacy official-filename occurrences in all final pre-submission
   Markdown/PDF files and all ZIP filenames/documentation/data/results/scientific scripts; explicit 'draft'
   wording present in Main, SI, Cover Letter, and REPORTING_SUMMARY_DRAFT_D4_v8_final.pdf.
3. Genuine official 7-page Nature Portfolio Reporting Summary reference form downloaded, readable, exact 7 pages.
4. Uploadable ZIP unpacks cleanly to a single root folder with zero hidden/OS junk, 100% SHA256SUMS_REVIEWER.json
   integrity, exact file-list match to Cover Letter & SUBMISSION_PACKAGE_MANIFEST.md, and bit-for-bit identity of all
   26 non-README scientific/provenance files with frozen v8.
5. Exact scientific & formatting integrity: Main PDF 13 pages, <= 4,000 body words, 100-150 unreferenced Abstract,
   7 main display items (4 Figs + 3 Tables <= 8), 0 raw LaTeX/banned leaks, and 100% SHA256SUMS.json verification.
"""
from __future__ import annotations

import hashlib
import json
import re
import tempfile
import zipfile
from pathlib import Path

import pymupdf
from pypdf import PdfReader

V5_DIR = Path(r"D:\AI_Science\antigravity\d4_boost_nocturnal_river_hypoxia_20261125")
V6_DIR = Path(r"D:\AI_Science\antigravity\d4_v6_nature_water_20261128")
V7_DIR = Path(r"D:\AI_Science\antigravity\d4_v7_nature_water_20261128")
V8_DIR = Path(r"D:\AI_Science\antigravity\d4_v8_nature_water_20261128")
PKG_ROOT = Path(r"D:\AI_Science\antigravity\d4_v8_presubmission_package_20261128")

ZIP_ROOT_NAME = "D4_v8_NatureWater_Reviewer_Reproducibility_Package"
ZIP_PATH = PKG_ROOT / f"{ZIP_ROOT_NAME}.zip"
OFFICIAL_FORM_PATH = PKG_ROOT / "official_reference_forms" / "nr-reporting-summary-flat.pdf"

LEGACY_OFFICIAL_PREFIX = "REPORTING_SUMMARY_" + "OFFICIAL"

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
        V8_DIR / f"{LEGACY_OFFICIAL_PREFIX}_D4_v8.pdf",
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

BANNED_PDF_PATTERNS = [
    r"\\[A-Za-z]+",
    r"\$\$",
    r"\*\*",
    r"\|---",
    r"&amp;",
    r"<sup>",
    LEGACY_OFFICIAL_PREFIX,
    r"\b9\s+sondes\b",
    r"\b9-sonde\b",
    r"\bcomplete\s+census\b",
    r"\bmg/L\b",
]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_four_prior_versions_strictly_untouched() -> None:
    """Assert v5, v6, v7, AND all frozen v8 artifacts (4 PDFs + SHA256SUMS.json + every v8 file) are 100% untouched."""
    for label, (path, expected_sha) in PINNED_PRIOR_SHAS.items():
        assert path.exists(), f"Missing frozen prior artifact {label}: {path}"
        assert _sha256(path) == expected_sha, f"IMMUTABILITY FAILURE for {label}: {path}"

    # Verify all 52 files listed inside v8/SHA256SUMS.json also remain 100% untouched
    v8_manifest = json.loads((V8_DIR / "SHA256SUMS.json").read_text(encoding="utf-8"))
    assert v8_manifest["n_files_hashed"] == 52
    for rel, info in v8_manifest["files"].items():
        fp = V8_DIR / rel
        assert fp.exists(), f"Missing v8 file: {rel}"
        assert _sha256(fp) == info["sha256"], f"v8 file modified: {rel}"


def test_official_nature_portfolio_reference_form_7_pages() -> None:
    """Assert downloaded official Nature Portfolio Reporting Summary PDF exists, is readable, and has exact 7 pages."""
    assert OFFICIAL_FORM_PATH.exists(), f"Missing official reference form: {OFFICIAL_FORM_PATH}"
    assert OFFICIAL_FORM_PATH.stat().st_size > 100_000
    reader = PdfReader(str(OFFICIAL_FORM_PATH))
    assert len(reader.pages) == 7, f"Expected 7 pages in official form, got {len(reader.pages)}"
    doc = pymupdf.open(str(OFFICIAL_FORM_PATH))
    assert len(doc) == 7
    doc.close()
    txt = "\n".join((p.extract_text() or "") for p in reader.pages)
    assert "Nature Portfolio" in txt and "Reporting Summary" in txt and "Statistics" in txt


def test_draft_relabeling_zero_legacy_official_and_sync() -> None:
    """Assert ZERO legacy official-filename occurrences across all final Markdowns/PDFs and 'draft' present in all 4 docs."""
    final_mds = [
        PKG_ROOT / "manuscript_d4_v8_nature_water_final.md",
        PKG_ROOT / "supplementary_d4_v8_nature_water_final.md",
        PKG_ROOT / "COVER_LETTER_D4_v8_NATURE_WATER_FINAL.md",
        PKG_ROOT / "REPORTING_SUMMARY_DRAFT_D4_v8_final.md",
        PKG_ROOT / "PRESUBMISSION_PACKAGE_NOTES_D4_v8.md",
        PKG_ROOT / "SUBMISSION_PACKAGE_MANIFEST.md",
    ]
    for fp in final_mds:
        assert fp.exists(), f"Missing final Markdown: {fp.name}"
        txt = fp.read_text(encoding="utf-8")
        assert LEGACY_OFFICIAL_PREFIX not in txt, f"Found legacy official filename in {fp.name}!"
        assert "REPORTING_SUMMARY_DRAFT_D4_v8_final.pdf" in txt, f"Missing draft PDF reference in {fp.name}"

    # Verify explicit 'draft' and official publisher fillable form notice in Main, SI, Cover Letter, and Draft RS PDF
    for pdf_name in (
        "manuscript_d4_v8_nature_water_final.pdf",
        "supplementary_d4_v8_nature_water_final.pdf",
        "COVER_LETTER_D4_v8_NATURE_WATER_FINAL.pdf",
        "REPORTING_SUMMARY_DRAFT_D4_v8_final.pdf",
    ):
        pdf_p = PKG_ROOT / pdf_name
        assert pdf_p.exists() and pdf_p.stat().st_size > 20_000
        reader = PdfReader(str(pdf_p))
        txt = "\n".join((p.extract_text() or "") for p in reader.pages)
        assert "draft" in txt.lower(), f"Missing 'draft' wording in {pdf_name}"
        assert "nr-reporting-summary-flat.pdf" in txt, f"Missing official form reference in {pdf_name}"
        assert "REPORTING_SUMMARY_DRAFT_D4_v8_final.pdf" in txt or pdf_name == "REPORTING_SUMMARY_DRAFT_D4_v8_final.pdf"
        for pat in BANNED_PDF_PATTERNS:
            assert not re.search(pat, txt, re.IGNORECASE), f"Leaked/banned token {pat!r} in {pdf_name}"

    rs_pdf_txt = "\n".join(
        (p.extract_text() or "") for p in PdfReader(str(PKG_ROOT / "REPORTING_SUMMARY_DRAFT_D4_v8_final.pdf")).pages
    )
    assert "Reporting Summary Draft" in rs_pdf_txt
    assert "Not the Publisher Fillable Form" in rs_pdf_txt or "NOT THE PUBLISHER FILLABLE FORM" in rs_pdf_txt
    assert "Zijian Zeng" in rs_pdf_txt and "UCSI University" in rs_pdf_txt

    cl_pdf_txt = "\n".join(
        (p.extract_text() or "") for p in PdfReader(str(PKG_ROOT / "COVER_LETTER_D4_v8_NATURE_WATER_FINAL.pdf")).pages
    )
    for req_phrase in (
        "Editorial System Attachment",
        "Traditional Subscription Publishing",
        "$0",
        "12,850",
        "NOT elected",
        "https://www.nature.com/natwater/content",
        "https://www.nature.com/natwater/submission-guidelines/initial-formatting",
        "https://www.nature.com/natwater/submission-guidelines/publishing-options",
        "D4_v8_NatureWater_Reviewer_Reproducibility_Package.zip",
        "https://www.waterqualitydata.us/",
        "https://environment.data.gov.uk/hydrology/id/stations",
    ):
        assert req_phrase in cl_pdf_txt, f"Cover Letter PDF missing required text: {req_phrase!r}"


def test_manuscript_scientific_and_layout_integrity() -> None:
    """Assert Main Manuscript keeps 13 pages, <=4,000 body words, 100-150 unreferenced Abstract, 7 display items, zero scientific drift."""
    ms_v8 = (V8_DIR / "manuscript_d4_v8_nature_water.md").read_text(encoding="utf-8")
    ms_final = (PKG_ROOT / "manuscript_d4_v8_nature_water_final.md").read_text(encoding="utf-8")

    # Everything from Title through end of Methods MUST be 100% character-for-character identical to v8!
    assert ms_final.split("\n## Data availability", 1)[0] == ms_v8.split("\n## Data availability", 1)[0]
    # All References MUST be 100% character-for-character identical to v8!
    assert ms_final.split("\n## References", 1)[1] == ms_v8.split("\n## References", 1)[1]

    abs_sec = ms_final.split("## Abstract\n\n", 1)[1].split("\n\n---", 1)[0].strip()
    assert 100 <= len(abs_sec.split()) <= 150
    assert "<sup>" not in abs_sec and "et al." not in abs_sec

    body_sec = ms_final.split("\n\n---\n\n", 2)[2].split("\n## Methods", 1)[0]
    body_lines = [ln for ln in body_sec.splitlines() if not ln.startswith(("|", "<!--", "**Table ", "*Notes:*"))]
    assert len("\n".join(body_lines).split()) <= 4000
    assert len(re.findall(r"<!--\s*FIGURE:", ms_final)) == 4
    assert len(re.findall(r"^\*\*Table \d+\.", ms_final, re.MULTILINE)) == 3

    ms_pdf = PdfReader(str(PKG_ROOT / "manuscript_d4_v8_nature_water_final.pdf"))
    assert len(ms_pdf.pages) == 13, f"Expected 13 pages in Main PDF, got {len(ms_pdf.pages)}"
    p1 = ms_pdf.pages[0].extract_text() or ""
    m_abs = re.search(r"Abstract\s+(.*?)\s+Dissolved oxygen governs", p1, re.DOTALL)
    assert m_abs is not None
    assert 100 <= len(m_abs.group(1).strip().split()) <= 150


def test_reviewer_zip_unpack_integrity_and_manifest_sync() -> None:
    """Assert ZIP unpacks cleanly to single root folder, matches SHA256SUMS_REVIEWER.json 100%, and syncs with Cover Letter & Manifest."""
    assert ZIP_PATH.exists() and ZIP_PATH.stat().st_size > 100_000
    cl_txt = (PKG_ROOT / "COVER_LETTER_D4_v8_NATURE_WATER_FINAL.pdf")
    cl_pdf_text = "\n".join((p.extract_text() or "") for p in PdfReader(str(cl_txt)).pages)
    manifest_md = (PKG_ROOT / "SUBMISSION_PACKAGE_MANIFEST.md").read_text(encoding="utf-8")

    with tempfile.TemporaryDirectory(prefix="pytest_zip_audit_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        with zipfile.ZipFile(ZIP_PATH, mode="r") as zf:
            names = zf.namelist()
            zf.extractall(tmp_path)

        assert sorted(p.name for p in tmp_path.iterdir()) == [ZIP_ROOT_NAME]
        root = tmp_path / ZIP_ROOT_NAME
        unpacked_rels = sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())
        assert len(unpacked_rels) == 28

        # Zero hidden/OS/temp junk and zero legacy official filenames in ZIP member names
        for name in names:
            base = Path(name).name
            assert not base.startswith(".") and base not in ("Thumbs.db", "desktop.ini")
            assert "__MACOSX" not in name and "__pycache__" not in name
            assert LEGACY_OFFICIAL_PREFIX not in name

        # 100% SHA256SUMS_REVIEWER.json match
        rev_m = json.loads((root / "SHA256SUMS_REVIEWER.json").read_text(encoding="utf-8"))
        assert rev_m["n_files_hashed"] == 27
        for rel, info in rev_m["files"].items():
            fp = root / rel
            assert fp.exists() and _sha256(fp) == info["sha256"]

        # Exact match of every ZIP member in Cover Letter PDF and SUBMISSION_PACKAGE_MANIFEST.md
        for rel in unpacked_rels:
            assert rel in cl_pdf_text or Path(rel).name in cl_pdf_text, f"ZIP file {rel} missing from Cover Letter PDF!"
            assert f"{ZIP_ROOT_NAME}/{rel}" in manifest_md, f"ZIP file {rel} missing from SUBMISSION_PACKAGE_MANIFEST.md!"

        # Zero legacy official string in README_REVIEWER.md, REPRODUCIBILITY.md, SHA256SUMS_REVIEWER.json, all CSVs/JSONs, & scientific scripts 01-02
        for rel in unpacked_rels:
            if rel in (
                "scripts/03_v8_generate_all_documents.py",
                "scripts/04_v8_compile_pdfs_and_renders.py",
                "scripts/05_v8_build_reviewer_package_and_manifest.py",
                "tests/test_d4_v8_pipeline.py",
            ):
                # Preserved bit-for-bit identical to frozen v8 provenance
                assert _sha256(root / rel) == _sha256(V8_DIR / "reviewer_reproducibility_package" / rel)
                continue
            txt = (root / rel).read_text(encoding="utf-8")
            assert LEGACY_OFFICIAL_PREFIX not in txt, f"Legacy official token in ZIP member {rel}!"
            if rel not in ("README_REVIEWER.md", "SHA256SUMS_REVIEWER.json"):
                assert _sha256(root / rel) == _sha256(V8_DIR / "reviewer_reproducibility_package" / rel)

        readme_txt = (root / "README_REVIEWER.md").read_text(encoding="utf-8")
        assert "Reporting Summary draft" in readme_txt and "REPORTING_SUMMARY_DRAFT_D4_v8_final.pdf" in readme_txt


def test_package_sha256sums_manifest_100pct_match() -> None:
    """Assert SHA256SUMS.json matches 100% of package files and records all 4 prior immutability checks."""
    manifest_path = PKG_ROOT / "SHA256SUMS.json"
    assert manifest_path.exists()
    m = json.loads(manifest_path.read_text(encoding="utf-8"))
    for key in PINNED_PRIOR_SHAS:
        assert m["prior_versions_immutability_checks"][key]["matches_exact_pinned_sha"] is True
    assert m["official_reference_form_check"]["pages"] == 7
    assert m["n_files_hashed"] >= 18
    for rel, info in m["files"].items():
        fp = PKG_ROOT / rel
        assert fp.exists(), f"Missing hashed package file: {rel}"
        assert _sha256(fp) == info["sha256"], f"SHA-256 mismatch for {rel}"
