"""Step 08 (v6): Build complete SHA256SUMS.json manifest for the isolated v6 workspace AND
verify that v5 (d4_boost_nocturnal_river_hypoxia_20261125/manuscript_d4_nature_water.pdf) is 100% untouched.
"""
from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

V5_PDF = Path(r"D:\AI_Science\antigravity\d4_boost_nocturnal_river_hypoxia_20261125\manuscript_d4_nature_water.pdf")
EXPECTED_V5_PREFIX = "fa232d98697dd010"
V6_DIR = Path(r"D:\AI_Science\antigravity\d4_v6_nature_water_20261128")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    v5_sha = sha256_file(V5_PDF)
    if not v5_sha.startswith(EXPECTED_V5_PREFIX):
        raise RuntimeError(f"CRITICAL: v5 PDF SHA-256 mismatch! Got {v5_sha}, expected prefix {EXPECTED_V5_PREFIX}")

    files_map: dict[str, dict] = {}
    include_globs = [
        "manuscript_d4_v6_nature_water.md",
        "manuscript_d4_v6_nature_water.pdf",
        "supplementary_d4_v6_nature_water.md",
        "supplementary_d4_v6_nature_water.pdf",
        "COVER_LETTER_D4_NATURE_WATER.md",
        "COVER_LETTER_D4_NATURE_WATER.pdf",
        "REFEREE_RESPONSE_v6.md",
        "scripts/*.py",
        "results/*.json",
        "tables/*.csv",
        "figures/*.png",
        "figures/*.pdf",
        "tests/*.py",
        "data/verified_references_v6.json",
        "data/usgs_2025_2026/manifest_*.json",
        "data/uk_ea_2026/manifest_*.json",
        "data/external_validation/external_fetch_summary.json",
        "data/external_validation/usgs_dual_sensors/usgs_dual_manifest.csv",
        "data/external_validation/uk_ea_dual_sensors/uk_ea_dual_manifest.csv",
        "data/external_validation/usgs_heldout_rivers/heldout_clean_rivers_meta.csv",
    ]
    seen: set[Path] = set()
    for pat in include_globs:
        for fp in sorted(V6_DIR.glob(pat)):
            if fp.is_file() and fp not in seen:
                seen.add(fp)
                rel = fp.relative_to(V6_DIR).as_posix()
                files_map[rel] = {"bytes": fp.stat().st_size, "sha256": sha256_file(fp)}

    manifest = {
        "generated_utc": datetime.now(UTC).isoformat(),
        "workspace": str(V6_DIR),
        "v5_untouched_check": {
            "path": str(V5_PDF),
            "sha256": v5_sha,
            "matches_expected_prefix": True,
        },
        "n_files_hashed": len(files_map),
        "files": files_map,
    }
    out_p = V6_DIR / "SHA256SUMS.json"
    out_p.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"[DONE] Wrote SHA256SUMS.json ({len(files_map)} files hashed; v5 PDF verified untouched: {v5_sha[:16]}...)", flush=True)


if __name__ == "__main__":
    main()
