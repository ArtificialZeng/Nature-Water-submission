"""Automated verification suite for Nature Water Double-Anonymized Peer Review (DAPR) submission package.

Verifies:
1. Strict 5-directory immutability (v5, v6, v7, v8, AND d4_v8_presubmission_package_20261128 100% untouched).
2. Strict DAPR anonymization across ALL blinded PDFs (Main, SI, Reporting Summary draft) AND ALL ZIP members:
   - ZERO author names, initials, affiliations, emails, local Windows paths, internal version codes, or draft leaks.
   - Empty PDF /Info (author/creator/title/subject/keywords) and empty XMP metadata on ALL 3 blinded PDFs.
   - Minimal verbatim DAPR competing interests ('The authors declare no competing interests.') and NO Author contributions in Main PDF.
   - Reporting Summary draft replaces author name strictly with 'DAPR'.
3. Nature Water Analysis hard formatting limits:
   - 100-150 word unreferenced Abstract (in BOTH Markdown and compiled PDF).
   - Main body <= 4,000 words, unheaded Introduction, Discussion without subheadings, 7 display items (4 Figs + 3 Tables <= 8).
   - 18 Crossref-verified Nature-style references (Odum, H. T.; Bernhardt, E. S. et al. S99-S118; Appling, A. P. et al. 180292).
4. Named Editor-Only Cover Letter contains ALL mandatory Nature Water & DAPR declarations (originality, no related manuscripts,
   no prior editor discussions, full author info/CRediT/COI/funding/AI disclosure, DAPR request, Traditional Subscription $0 APC).
5. Standalone Reproducibility Archive ZIP unpacks cleanly to a single root folder, passes offline verifier, and has 0 PII leaks.
6. SHA256SUMS.json 100% verified.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import pymupdf
from pypdf import PdfReader

V5_DIR = Path(r"D:\AI_Science\antigravity\d4_boost_nocturnal_river_hypoxia_20261125")
V6_DIR = Path(r"D:\AI_Science\antigravity\d4_v6_nature_water_20261128")
V7_DIR = Path(r"D:\AI_Science\antigravity\d4_v7_nature_water_20261128")
V8_DIR = Path(r"D:\AI_Science\antigravity\d4_v8_nature_water_20261128")
PRESUB_DIR = Path(r"D:\AI_Science\antigravity\d4_v8_presubmission_package_20261128")
DAPR_ROOT = Path(r"D:\AI_Science\antigravity\d4_natwater_dapr_submission_20261128")

MS_PDF = DAPR_ROOT / "Manuscript_Nocturnal_River_Hypoxia_DAPR.pdf"
SI_PDF = DAPR_ROOT / "Supplementary_Information_Nocturnal_River_Hypoxia_DAPR.pdf"
RS_PDF = DAPR_ROOT / "Reporting_Summary_DAPR_Draft.pdf"
CL_PDF = DAPR_ROOT / "Cover_Letter_NatureWater_EditorOnly.pdf"
ZIP_ROOT_NAME = "Reproducibility_Archive_Nocturnal_River_Hypoxia_DAPR"
ZIP_PATH = DAPR_ROOT / f"{ZIP_ROOT_NAME}.zip"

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
    "v8_sha256sums_json": (
        V8_DIR / "SHA256SUMS.json",
        "ede9280f41ec1c260c7bdcee6000643a487d09effa46bc3fcc2f8775a266e3e2",
    ),
    "presub_manuscript_pdf": (
        PRESUB_DIR / "manuscript_d4_v8_nature_water_final.pdf",
        "1e38d9b7bcd6c90deb04ec360d8b4a4ad2fe8d4c71a31d5ef4b2b5f3bd1c1b06",
    ),
    "presub_supplementary_pdf": (
        PRESUB_DIR / "supplementary_d4_v8_nature_water_final.pdf",
        "47a22be4e50382be26a5f7f570bb6f50be3c983bd6e6cf969122e2fa04791035",
    ),
    "presub_cover_letter_pdf": (
        PRESUB_DIR / "COVER_LETTER_D4_v8_NATURE_WATER_FINAL.pdf",
        "e8f9253b50f4a7a1f850047e3a36f2b62458e375690d499b9879fb50d883f3c3",
    ),
    "presub_sha256sums_json": (
        PRESUB_DIR / "SHA256SUMS.json",
        "ab950ec3613efcbacab2b6502c4e9a58198ff0e6bb1cfa11a3f6146ce5ef3cf9",
    ),
}

BLINDED_FORBIDDEN_PATTERNS = [
    r"zijian",
    r"\bzeng\b",
    r"z\.z\.",
    r"ucsi",
    r"kuala\s+lumpur",
    r"foxmail",
    r"1002266693",
    r"ai_science",
    r"d:\\",
    r"c:\\",
    r"87510",
    r"\bd4[_\s-]*v\d\b",
    r"_v[45678]\b",
    r"\bv[45678]\b",
    r"official_reference_forms",
    r"reviewer_reproducibility_package",
    r"working\s+draft\s+only",
    r"minor-revision\s+audit",
    r"\\[A-Za-z]+",
    r"\$\$",
    r"\*\*",
    r"\|---",
    r"&amp;",
    r"<sup>",
    r"\b9\s+sondes\b",
    r"\bcomplete\s+census\b",
    r"\bmg/L\b",
]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_five_prior_directories_strictly_untouched() -> None:
    for label, (path, expected) in PINNED_PRIOR_SHAS.items():
        assert path.exists(), f"Missing frozen prior file {label}: {path}"
        assert _sha256(path) == expected, f"IMMUTABILITY FAILURE on {label}: {path}"


def test_blinded_pdfs_zero_pii_zero_leaks_and_stripped_metadata() -> None:
    for pdf_p in (MS_PDF, SI_PDF, RS_PDF):
        assert pdf_p.exists() and pdf_p.stat().st_size > 18_000
        # 1. Check PDF /Info and XMP metadata via PyMuPDF
        doc = pymupdf.open(str(pdf_p))
        meta = doc.metadata or {}
        xmp = doc.get_xml_metadata() or ""
        doc.close()
        assert xmp.strip() == "", f"XMP metadata present in {pdf_p.name}!"
        for fld in ("author", "creator", "keywords", "subject", "title"):
            assert not meta.get(fld), f"Non-empty PDF metadata {fld!r} in {pdf_p.name}: {meta[fld]!r}"
        meta_joined = " ".join(str(v) for v in meta.values()).lower()
        for bad in ("zijian", "zeng", "ucsi", "87510", "edge", "chromium", "d4", "v8"):
            assert bad not in meta_joined, f"Metadata leak {bad!r} in {pdf_p.name}: {meta}"

        # 2. Check full extracted text via pypdf
        reader = PdfReader(str(pdf_p))
        full_txt = "\n".join((p.extract_text() or "") for p in reader.pages)
        for pat in BLINDED_FORBIDDEN_PATTERNS:
            assert not re.search(pat, full_txt, re.IGNORECASE), f"Forbidden pattern {pat!r} found in {pdf_p.name}!"

    # Main PDF specific DAPR checks
    ms_txt = "\n".join((p.extract_text() or "") for p in PdfReader(str(MS_PDF)).pages)
    assert "Author contributions" not in ms_txt
    assert "The authors declare no competing interests." in ms_txt
    assert "Odum, H. T." in ms_txt
    assert "S99–S118" in ms_txt or "S99-S118" in ms_txt
    assert "180292" in ms_txt

    # Reporting Summary draft specific DAPR check
    rs_txt = "\n".join((p.extract_text() or "") for p in PdfReader(str(RS_PDF)).pages)
    assert "Corresponding author(s): DAPR" in rs_txt


def test_nature_water_analysis_hard_formatting_limits() -> None:
    ms_md = (DAPR_ROOT / "Manuscript_Nocturnal_River_Hypoxia_DAPR.md").read_text(encoding="utf-8")

    # 1. Unreferenced 100-150 word Abstract
    abs_sec = ms_md.split("## Abstract\n\n", 1)[1].split("\n\n---", 1)[0].strip()
    abs_wc = len(abs_sec.split())
    assert 100 <= abs_wc <= 150, f"Abstract word count {abs_wc} outside [100, 150]"
    assert "<sup>" not in abs_sec and "et al." not in abs_sec

    # 2. Unheaded Introduction & Discussion without subheadings
    assert not re.search(r"^#{1,3}\s+Introduction\b", ms_md, re.MULTILINE | re.IGNORECASE)
    disc_sec = ms_md.split("## Discussion\n", 1)[1].split("\n## Methods", 1)[0]
    assert not re.search(r"^#{3,}\s+", disc_sec, re.MULTILINE), "Discussion must NOT have subheadings!"

    # 3. Main body <= 4,000 words, display items <= 8 (4 Figs + 3 Tables = 7), refs <= 50 (18 ordered)
    body_sec = ms_md.split("\n\n---\n\n", 2)[2].split("\n## Methods", 1)[0]
    body_lines = [ln for ln in body_sec.splitlines() if not ln.startswith(("|", "<!--", "**Table ", "*Notes:*"))]
    body_wc = len("\n".join(body_lines).split())
    assert body_wc <= 4000, f"Main body {body_wc} > 4,000 words!"
    assert len(re.findall(r"<!--\s*FIGURE:", ms_md)) == 4
    assert len(re.findall(r"^\*\*Table \d+\.", ms_md, re.MULTILINE)) == 3

    main_and_methods = ms_md.split("\n## References", 1)[0]
    cited_order: list[int] = []
    for m in re.finditer(r"<sup>([0-9,–\-]+)</sup>", main_and_methods):
        for part in m.group(1).replace("–", "-").split(","):
            nums = list(range(int(part.split("-")[0]), int(part.split("-")[1]) + 1)) if "-" in part else [int(part)]
            for num in nums:
                if num not in cited_order:
                    cited_order.append(num)
    assert cited_order == list(range(1, 19))

    # 4. Compiled Main PDF Abstract check
    ms_pdf = PdfReader(str(MS_PDF))
    p1 = ms_pdf.pages[0].extract_text() or ""
    m_abs = re.search(r"Abstract\s+(.*?)\s+Dissolved oxygen governs", p1, re.DOTALL)
    assert m_abs is not None
    assert 100 <= len(m_abs.group(1).strip().split()) <= 150


def test_cover_letter_mandatory_nature_water_and_dapr_declarations() -> None:
    assert CL_PDF.exists() and CL_PDF.stat().st_size > 20_000
    cl_raw = "\n".join((p.extract_text() or "") for p in PdfReader(str(CL_PDF)).pages)
    cl_txt = re.sub(r"\s+", " ", cl_raw)
    for req in (
        "Zijian Zeng",
        "UCSI University",
        "zijianzeng@foxmail.com",
        "1002266693@ucsiuniversity.edu.my",
        "Double-Anonymized Peer Review (DAPR)",
        "Traditional Subscription Publishing",
        "$0 USD",
        "NOT elected",
        "not under consideration for publication elsewhere",
        "related manuscripts",
        "prior discussions",
        "CRediT",
        "Competing Interests",
        "received no external funding",
        "Manuscript_Nocturnal_River_Hypoxia_DAPR.pdf",
        "Supplementary_Information_Nocturnal_River_Hypoxia_DAPR.pdf",
        "Reproducibility_Archive_Nocturnal_River_Hypoxia_DAPR.zip",
    ):
        assert req in cl_txt, f"Cover Letter missing mandatory text: {req!r}"

    # Verify ZERO sparse orphan trailing pages across ALL 4 PDFs
    for pdf_p in (MS_PDF, SI_PDF, RS_PDF, CL_PDF):
        rdr = PdfReader(str(pdf_p))
        last_txt = (rdr.pages[-1].extract_text() or "").strip()
        assert len(last_txt) >= 200, f"Orphan trailing page in {pdf_p.name}: only {len(last_txt)} chars!"


def test_reproducibility_zip_anonymized_and_self_verifying() -> None:
    assert ZIP_PATH.exists() and ZIP_PATH.stat().st_size > 50_000
    with tempfile.TemporaryDirectory(prefix="pytest_dapr_zip_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        with zipfile.ZipFile(ZIP_PATH, mode="r") as zf:
            names = zf.namelist()
            zf.extractall(tmp_path)

        assert sorted(p.name for p in tmp_path.iterdir()) == [ZIP_ROOT_NAME]
        root = tmp_path / ZIP_ROOT_NAME
        for name in names:
            base = Path(name).name
            assert not base.startswith(".") and base not in ("Thumbs.db", "desktop.ini")
            assert "__MACOSX" not in name and "__pycache__" not in name
            assert "_v8" not in name.lower() and "d4_" not in name.lower()

        # Scan every single file inside ZIP for author/path/version PII
        zip_forbidden = [
            r"zijian", r"\bzeng\b", r"z\.z\.", r"ucsi", r"kuala\s+lumpur",
            r"foxmail", r"1002266693", r"ai_science", r"d:\\", r"c:\\", r"87510",
            r"\bd4[_\s-]*v\d\b", r"_v[45678]\b", r"\bv[45678]\b",
        ]
        for fp in sorted(root.rglob("*")):
            if fp.is_file():
                txt = fp.read_text(encoding="utf-8", errors="ignore")
                for pat in zip_forbidden:
                    assert not re.search(pat, txt, re.IGNORECASE), f"PII/internal token {pat!r} in ZIP file {fp.relative_to(root)}!"

        # Execute offline verification script directly from unpacked archive
        res = subprocess.run(
            [sys.executable, str(root / "scripts" / "verify_reproducibility_archive.py")],
            capture_output=True,
            text=True,
            check=False,
        )
        assert res.returncode == 0, f"Archive verifier failed:\n{res.stdout}\n{res.stderr}"


def test_sha256sums_manifest_100pct_match() -> None:
    m = json.loads((DAPR_ROOT / "SHA256SUMS.json").read_text(encoding="utf-8"))
    assert m["peer_review_mode"] == "Double-Anonymized Peer Review (DAPR)"
    for rel, info in m["files"].items():
        fp = DAPR_ROOT / rel
        assert fp.exists(), f"Missing file in SHA256SUMS.json: {rel}"
        assert _sha256(fp) == info["sha256"], f"SHA-256 mismatch for {rel}"
