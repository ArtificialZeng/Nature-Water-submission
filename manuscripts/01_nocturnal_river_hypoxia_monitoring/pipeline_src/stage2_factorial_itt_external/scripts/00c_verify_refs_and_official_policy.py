"""Step 00c (v6): Live Crossref DOI verification for every cited reference (zero unverified DOIs!)
and live check of Nature Water official submission guidelines & hybrid subscription ($0 APC) / Gold OA APC policy.
"""
from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path

import requests

V5_DIR = Path(r"D:\AI_Science\antigravity\d4_boost_nocturnal_river_hypoxia_20261125")
V6_DIR = Path(r"D:\AI_Science\antigravity\d4_v6_nature_water_20261128")
UA = {"User-Agent": "AcademicResearch-NatureWater-v6/1.0 (mailto:zijianzeng@foxmail.com)"}

CITED_KEYS = [
    "Odum1956",
    "Bernhardt2018",
    "Battin2023",
    "BensonKrause1984",
    "Portner2010",
    "vanVliet2023",
    "Zhi2023",
    "Graham2025",
    "Zhou2026",
    "Appling2018",
    "Blaszczak2023",
    "Elfferich2024",
    "USGS2006Wagner",
    "USGS2020TM9A62",
    "Iqbal1983",
    "KaplanMeier1958",
    "CameronMiller2015",
]


def main() -> None:
    v5_refs = json.loads((V5_DIR / "data" / "processed" / "verified_references.json").read_text(encoding="utf-8"))
    verified = {}
    for k in CITED_KEYS:
        doi = v5_refs[k]["doi"]
        r = None
        for att in range(4):
            try:
                r = requests.get(f"https://api.crossref.org/works/{doi}", headers=UA, timeout=25)
                if r.status_code == 200:
                    break
            except requests.RequestException:
                import time

                time.sleep(1.5 * (att + 1))
        if r is None or r.status_code != 200:
            raise RuntimeError(f"Crossref verification failed for {k} ({doi})")
        msg = r.json()["message"]
        verified[k] = {
            **v5_refs[k],
            "crossref_http": 200,
            "crossref_checked_utc": datetime.now(UTC).isoformat(),
            "crossref_type": msg.get("type", ""),
        }
        print(f"  [OK] {k:20s} -> {doi} ({msg.get('type', '')})", flush=True)

    # Also verify Ontario URL HTTP 200
    r_ont = requests.get("https://www.ontario.ca/page/aquatic-ecosystem-assessments-rivers", headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
    print(f"  [OK] Ontario MNRF URL -> HTTP {r_ont.status_code}", flush=True)

    out_refs = V6_DIR / "data" / "verified_references_v6.json"
    out_refs.write_text(json.dumps(verified, indent=2) + "\n", encoding="utf-8")

    # Audit official Nature Water content & Springer Nature APC page
    policy = {"checked_utc": datetime.now(UTC).isoformat(), "urls": {}}
    for key, u in [
        ("natwater_content", "https://www.nature.com/natwater/content"),
        ("nature_portfolio_oa", "https://www.nature.com/nature-portfolio/open-access"),
        ("sn_hybrid_apc", "https://www.springernature.com/gp/open-science/journals-and-books/hybrid-journals"),
        ("nature_oa_fees", "https://www.nature.com/nature-portfolio/open-access/publish-open-access"),
    ]:
        try:
            rr = requests.get(u, headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
            txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", rr.text))
            m_fee = re.findall(r"(?:£|€|\$)\s*[0-9]{1,2},[0-9]{3}", txt)
            policy["urls"][key] = {"status": rr.status_code, "final_url": rr.url, "fee_mentions": sorted(set(m_fee))[:15]}
            print(f"  Policy {key:22s}: HTTP {rr.status_code} | fees={sorted(set(m_fee))[:10]}", flush=True)
        except requests.RequestException as exc:
            policy["urls"][key] = {"error": str(exc)}

    (V6_DIR / "results" / "00c_refs_and_policy_audit.json").write_text(json.dumps(policy, indent=2) + "\n", encoding="utf-8")
    print(f"[DONE] Verified {len(verified)} Crossref DOIs live -> {out_refs}", flush=True)


if __name__ == "__main__":
    main()
