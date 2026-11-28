"""Step 06 (v7): Build cryptographic SHA256SUMS.json manifest for D4 v7,
explicitly verifying BOTH v5 AND v6 remain 100% untouched on disk!
"""
from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

V5_PDF = Path(r"D:\AI_Science\antigravity\d4_boost_nocturnal_river_hypoxia_20261125\manuscript_d4_boost.pdf")
V5_SHA_EXPECTED = "fa232d98697dd01054a985aca99cd2c76f8834500f48ebdc72ac092c388fe7fe"

V6_PDF = Path(r"D:\AI_Science\antigravity\d4_v6_nature_water_20261128\manuscript_d4_v6_nature_water.pdf")
V6_SHA_EXPECTED = "c40aebf1f375108132d155e1ff8dd74ecc40afcd17b29ce3bc05fbcd9a27e372"

V7_DIR = Path(r"D:\AI_Science\antigravity\d4_v7_nature_water_20261128")


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> None:
    v5_sha = sha256_file(V5_PDF)
    v6_sha = sha256_file(V6_PDF)
    assert v5_sha == V5_SHA_EXPECTED, f"CRITICAL: v5 PDF SHA mismatch! {v5_sha}"
    assert v6_sha == V6_SHA_EXPECTED, f"CRITICAL: v6 PDF SHA mismatch! {v6_sha}"

    files_to_hash: list[Path] = []
    for top in (
        "manuscript_d4_v7_nature_water.md",
        "manuscript_d4_v7_nature_water.pdf",
        "supplementary_d4_v7_nature_water.md",
        "supplementary_d4_v7_nature_water.pdf",
        "REPORTING_SUMMARY_D4_NATURE_WATER.md",
        "REPORTING_SUMMARY_D4_NATURE_WATER.pdf",
        "COVER_LETTER_D4_NATURE_WATER.md",
        "COVER_LETTER_D4_NATURE_WATER.pdf",
        "REFEREE_RESPONSE_v7.md",
    ):
        fp = V7_DIR / top
        if fp.exists():
            files_to_hash.append(fp)

    for sub, pat in [
        ("scripts", "*.py"),
        ("results", "*.json"),
        ("tables", "*.csv"),
        ("figures", "*.*"),
        ("data", "*.json"),
        ("tests", "*.py"),
        ("audit_renders", "*.png"),
    ]:
        d = V7_DIR / sub
        if d.exists():
            files_to_hash.extend(sorted(p for p in d.glob(pat) if p.is_file()))

    hashed = {}
    for fp in files_to_hash:
        rel = fp.relative_to(V7_DIR).as_posix()
        hashed[rel] = {"bytes": fp.stat().st_size, "sha256": sha256_file(fp)}

    manifest = {
        "generated_utc": datetime.now(UTC).isoformat(),
        "workspace": str(V7_DIR),
        "v5_untouched_check": {
            "path": str(V5_PDF),
            "sha256": v5_sha,
            "matches_exact_pinned_sha": v5_sha == V5_SHA_EXPECTED,
        },
        "v6_untouched_check": {
            "path": str(V6_PDF),
            "sha256": v6_sha,
            "matches_exact_pinned_sha": v6_sha == V6_SHA_EXPECTED,
        },
        "n_files_hashed": len(hashed),
        "files": hashed,
    }
    out_p = V7_DIR / "SHA256SUMS.json"
    out_p.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"[DONE] Hashed {len(hashed)} v7 files -> {out_p} (v5 & v6 100% untouched verified)", flush=True)


if __name__ == "__main__":
    main()
