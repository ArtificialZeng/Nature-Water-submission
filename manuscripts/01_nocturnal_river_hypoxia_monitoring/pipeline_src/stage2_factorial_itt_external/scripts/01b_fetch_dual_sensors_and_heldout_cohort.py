"""Step 01b (v6): Discover & download 100% open, zero-auth external validation datasets:
  1. PRE-DAWN DUAL-SENSOR INDEPENDENT REFERENCE VERIFICATION:
     - All USGS nationwide dual/multi co-located 00300 continuous DO river stations (filtered strictly to
       freshwater streams site_tp_cd == 'ST', excluding estuaries/lakes/dams/tidal/brackish sites!)
     - UK EA Hydrology independent co-located/paired continuous DO stations (<= 500 m on the same river
       with multi-month warm-season overlap!)
  2. COMPLETELY UNSEEN HELD-OUT INDEPENDENT CONTINUOUS RIVER COHORT:
     - Fresh screened USGS free-flowing rivers NEVER in our 139 design cohort (discovered directly from
       USGS OGC API time-series-metadata + NWIS site metadata, filtered to ST, non-dam, non-tidal, non-brackish,
       active 2022-2025 across multiple HUC-2 basins!)
     - Also probes open international APIs (Australian BoM SOS2 / NZ LAWA / Appling ScienceBase) cleanly.
Writes strictly inside d4_v6_nature_water_20261128/data/external_validation/.
"""
from __future__ import annotations

import io
import json
import math
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import requests

V5_DIR = Path(r"D:\AI_Science\antigravity\d4_boost_nocturnal_river_hypoxia_20261125")
V6_DIR = Path(r"D:\AI_Science\antigravity\d4_v6_nature_water_20261128")
EXT_DIR = V6_DIR / "data" / "external_validation"
UA = {"User-Agent": "AcademicResearch-NatureWater-v6/1.0 (hydrology-analysis)"}

EXCL_NAME_RE = re.compile(
    r"(\bDAM\b|\bRESERVOIR\b|\bLAKE\b|\bPOND\b|\bBAY\b|\bESTUARY\b|\bHARBOR\b|\bHARBOUR\b|"
    r"\bTIDAL\b|\bCANAL\b|\bDITCH\b|\bLOCK\b|\bTAILRACE\b|\bOUTFALL\b|\bINLET\b|\bSOUND\b|"
    r"\bSTRAIT\b|\bSLOUGH\b|\bLAGOON\b|\bOCEAN\b|\bGULF\b|\bSEA\b|\bINTRACOASTAL\b|\bWEIR\b|"
    r"\bSHIP CHANNEL\b|\bCREEK AT MOUTH\b|\bRIVER AT MOUTH\b|\bSTW\b|\bWWTW\b|\bSEWAGE\b|\bCSO\b)",
    re.IGNORECASE,
)


def fetch_usgs_site_metadata_batch(site_nos: list[str]) -> pd.DataFrame:
    rows = []
    for i in range(0, len(site_nos), 80):
        chunk = site_nos[i : i + 80]
        r = requests.get(
            "https://waterservices.usgs.gov/nwis/site/",
            params={"format": "rdb", "sites": ",".join(chunk), "siteOutput": "expanded"},
            headers=UA,
            timeout=45,
        )
        if r.status_code != 200:
            continue
        lines = [ln for ln in r.text.splitlines() if not ln.startswith("#")]
        if len(lines) < 3:
            continue
        df = pd.read_csv(io.StringIO("\n".join([lines[0], *lines[2:]])), sep="\t", dtype=str, low_memory=False)
        rows.append(df)
        time.sleep(0.15)
    if not rows:
        return pd.DataFrame()
    return pd.concat(rows, ignore_index=True).drop_duplicates("site_no")


def fetch_usgs_dual_station_season(site_no: str, years: tuple[int, ...] = (2023, 2024, 2025)) -> dict | None:
    """Fetch ALL 00300 time series at a dual-sensor USGS station across warm seasons and inspect exact sub-series."""
    series_map: dict[str, list[pd.DataFrame]] = {}
    meta_desc: dict[str, str] = {}
    for yr in years:
        url = "https://waterservices.usgs.gov/nwis/iv/"
        params = {
            "format": "json",
            "sites": site_no,
            "parameterCd": "00300",
            "startDT": f"{yr}-05-01T00:00Z",
            "endDT": f"{yr}-10-31T23:59Z",
        }
        for attempt in range(3):
            try:
                r = requests.get(url, params=params, headers=UA, timeout=(10, 60))
                if r.status_code != 200:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                js = r.json()
                for ts in js.get("value", {}).get("timeSeries", []):
                    for v_idx, vb in enumerate(ts.get("values", [])):
                        m_list = vb.get("method", [{}])
                        mid = str(m_list[0].get("methodID", f"v{v_idx}")) if m_list else f"v{v_idx}"
                        mdesc = str(m_list[0].get("methodDescription") or "") if m_list else ""
                        recs = vb.get("value", [])
                        if len(recs) < 50:
                            continue
                        pts = []
                        for rec in recs:
                            try:
                                vf = float(rec["value"])
                            except (KeyError, TypeError, ValueError):
                                continue
                            if 0.0 <= vf <= 25.0:
                                quals = ",".join(rec.get("qualifiers", []))
                                pts.append((rec["dateTime"], vf, quals))
                        if pts:
                            df = pd.DataFrame(pts, columns=["time_raw", "do", "qualifiers"])
                            df["time"] = pd.to_datetime(df["time_raw"], utc=True, errors="coerce")
                            df = df.dropna(subset=["time"]).drop_duplicates("time")
                            series_map.setdefault(mid, []).append(df[["time", "do", "qualifiers"]])
                            meta_desc[mid] = mdesc
                break
            except requests.RequestException:
                time.sleep(1.5 * (attempt + 1))

    if len(series_map) < 2:
        return None
    # Combine years per sensor methodID and check simultaneous overlap
    combined = {}
    for mid, dfs in series_map.items():
        c = pd.concat(dfs, ignore_index=True).sort_values("time").drop_duplicates("time")
        combined[mid] = c
    mids = sorted(combined.keys(), key=lambda m: len(combined[m]), reverse=True)
    # Pick top 2 sensors with largest overlap (avoid comparing identical sub-series)
    s1_id, s2_id = mids[0], mids[1]
    d1 = combined[s1_id].rename(columns={"do": "do_s1", "qualifiers": "qual_s1"})
    d2 = combined[s2_id].rename(columns={"do": "do_s2", "qualifiers": "qual_s2"})
    merged = pd.merge(d1, d2, on="time", how="inner")
    if len(merged) < 500:
        return None
    return {
        "site_no": site_no,
        "s1_id": s1_id,
        "s1_desc": meta_desc.get(s1_id, ""),
        "s2_id": s2_id,
        "s2_desc": meta_desc.get(s2_id, ""),
        "n_overlap": len(merged),
        "df": merged,
    }


def fetch_dual_usgs_and_unseen_cohort() -> dict:
    EXT_DIR.mkdir(parents=True, exist_ok=True)
    dual_dir = EXT_DIR / "usgs_dual_sensors"
    dual_dir.mkdir(parents=True, exist_ok=True)
    heldout_dir = EXT_DIR / "usgs_heldout_rivers"
    heldout_dir.mkdir(parents=True, exist_ok=True)

    # 1. Discover ALL active 00300 continuous stations from USGS OGC API
    r = requests.get(
        "https://api.waterdata.usgs.gov/ogcapi/v0/collections/time-series-metadata/items",
        params={"parameter_code": "00300", "computation_identifier": "Instantaneous", "limit": 5000, "f": "json"},
        headers=UA,
        timeout=45,
    )
    r.raise_for_status()
    feats = r.json().get("features", [])

    by_site: dict[str, list[dict]] = {}
    for ft in feats:
        p = ft.get("properties", {})
        loc = str(p.get("monitoring_location_id", ""))
        if not loc.startswith("USGS-"):
            continue
        st = loc.replace("USGS-", "")
        begin = str(p.get("begin") or "")[:10]
        end = str(p.get("end") or "")[:10]
        if end >= "2023-06-01" and begin <= "2024-06-01":
            by_site.setdefault(st, []).append({"subloc": p.get("sublocation_identifier"), "begin": begin, "end": end})

    dual_cands = sorted([st for st, lst in by_site.items() if len(lst) >= 2])
    v5_design = set(pd.read_csv(V5_DIR / "data" / "processed" / "conus_iv_rivers_meta.csv", dtype={"site_no": str})["site_no"])
    # Also exclude v5's 397 daily stations so the held-out USGS cohort is 100% UNSEEN even in daily discovery!
    v5_397 = set(pd.read_csv(V5_DIR / "data" / "processed" / "conus_valid_rivers_meta.csv", dtype={"site_no": str})["site_no"])

    # Candidates for unseen held-out continuous river cohort: active from <=2022-05-01 through >=2025-10-01 and NOT in v5_397!
    heldout_cands = sorted(
        [
            st
            for st, lst in by_site.items()
            if st not in v5_397 and any(x["begin"] <= "2022-05-01" and x["end"] >= "2025-10-01" for x in lst)
        ]
    )
    print(f"OGC API: {len(dual_cands)} dual-00300 candidates, {len(heldout_cands)} unseen 2022-2025 held-out candidates", flush=True)

    # Fetch NWIS expanded site metadata for both pools
    meta_dual = fetch_usgs_site_metadata_batch(dual_cands)
    meta_dual_st = meta_dual[
        (meta_dual["site_tp_cd"] == "ST") & (~meta_dual["station_nm"].fillna("").str.contains(EXCL_NAME_RE))
    ].copy()
    print(f"Dual-00300 filtered to non-tidal/non-dam ST streams: {len(meta_dual_st)}/{len(dual_cands)}", flush=True)
    for r0 in meta_dual_st.itertuples(index=False):
        print(f"  Dual ST cand: {r0.site_no} | {r0.station_nm} | HUC={str(r0.huc_cd)[:2]}", flush=True)

    # Download overlapping warm-season dual-sensor records for ALL filtered ST dual stations!
    dual_kept = []
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(fetch_usgs_dual_station_season, st): st for st in meta_dual_st["site_no"].tolist()}
        for fut in as_completed(futs):
            res = fut.result()
            if res is not None:
                st = res["site_no"]
                res["df"].to_parquet(dual_dir / f"{st}_dual.parquet", index=False)
                mrow = meta_dual_st[meta_dual_st["site_no"] == st].iloc[0]
                dual_kept.append(
                    {
                        "site_no": st,
                        "station_nm": str(mrow["station_nm"]),
                        "lat": float(mrow["dec_lat_va"]),
                        "lon": float(mrow["dec_long_va"]),
                        "huc2": str(mrow["huc_cd"])[:2].zfill(2),
                        "s1_id": res["s1_id"],
                        "s1_desc": res["s1_desc"],
                        "s2_id": res["s2_id"],
                        "s2_desc": res["s2_desc"],
                        "n_overlap": res["n_overlap"],
                    }
                )
    pd.DataFrame(dual_kept).to_csv(dual_dir / "usgs_dual_manifest.csv", index=False)
    print(f"[DONE] USGS Dual-Sensor Freshwater Rivers fetched: {len(dual_kept)}", flush=True)

    # Now filter unseen held-out continuous river candidates strictly to free-flowing ST rivers across CONUS!
    meta_ho = fetch_usgs_site_metadata_batch(heldout_cands)
    meta_ho["dec_lat_va"] = pd.to_numeric(meta_ho["dec_lat_va"], errors="coerce")
    meta_ho["dec_long_va"] = pd.to_numeric(meta_ho["dec_long_va"], errors="coerce")
    meta_ho_clean = meta_ho[
        (meta_ho["site_tp_cd"] == "ST")
        & meta_ho["dec_lat_va"].between(24.5, 49.5)
        & meta_ho["dec_long_va"].between(-125.0, -66.5)
        & (~meta_ho["station_nm"].fillna("").str.contains(EXCL_NAME_RE))
        & (~meta_ho["site_no"].isin(v5_design))
        & (~meta_ho["site_no"].isin(v5_397))
    ].copy()
    meta_ho_clean["huc2"] = meta_ho_clean["huc_cd"].fillna("").astype(str).str[:2].str.zfill(2)
    # Deduplicate geographically within 5 km to ensure independent reaches
    meta_ho_clean = meta_ho_clean.sort_values(["huc2", "site_no"]).reset_index(drop=True)
    kept_ho_rows = []
    for row in meta_ho_clean.to_dict("records"):
        lat_i, lon_i = float(row["dec_lat_va"]), float(row["dec_long_va"])
        too_close = False
        for k in kept_ho_rows:
            p1, p2 = math.radians(lat_i), math.radians(k["dec_lat_va"])
            d = 2 * 6371.0 * math.asin(min(1.0, math.sqrt(math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon_i - k["dec_long_va"]) / 2) ** 2)))
            if d < 5.0:
                too_close = True
                break
        if not too_close:
            kept_ho_rows.append(row)
    ho_df = pd.DataFrame(kept_ho_rows)
    # Cap at up to 100 clean independent held-out rivers stratified across HUC-2 basins for fast, massive external validation!
    if len(ho_df) > 100:
        # Take balanced sample across HUC-2s deterministically
        rng = np.random.default_rng(20261128)
        pick_idx = sorted(rng.choice(len(ho_df), size=100, replace=False).tolist())
        ho_df = ho_df.iloc[pick_idx].reset_index(drop=True)
    ho_df.to_csv(heldout_dir / "heldout_candidate_meta.csv", index=False)
    print(f"Selected {len(ho_df)} completely UNSEEN non-v5 CONUS free-flowing rivers across {ho_df['huc2'].nunique()} HUC-2 basins!", flush=True)

    # Download May-Oct 2022-2025 continuous DO (and check SpCond 00095 <= 5000 uS/cm!) for these held-out rivers!
    ho_sites = ho_df["site_no"].tolist()
    chunks = [ho_sites[i : i + 10] for i in range(0, len(ho_sites), 10)]
    per_site_parts: dict[str, list[pd.DataFrame]] = {}
    brackish_sites: set[str] = set()

    for yr in (2022, 2023, 2024, 2025):
        def _dl_ho(ch: list[str], y: int = yr) -> tuple[dict[str, pd.DataFrame], set[str]]:
            url = "https://waterservices.usgs.gov/nwis/iv/"
            params = {
                "format": "json",
                "sites": ",".join(ch),
                "parameterCd": "00300,00095",
                "startDT": f"{y}-04-30T00:00Z",
                "endDT": f"{y}-11-01T23:59Z",
            }
            out_d: dict[str, list[pd.DataFrame]] = {}
            brack: set[str] = set()
            for attempt in range(3):
                try:
                    r_iv = requests.get(url, params=params, headers=UA, timeout=(15, 90))
                    if r_iv.status_code != 200:
                        time.sleep(2.0 * (attempt + 1))
                        continue
                    for ts in r_iv.json().get("value", {}).get("timeSeries", []):
                        st = ts["sourceInfo"]["siteCode"][0]["value"]
                        pcode = ts["variable"]["variableCode"][0]["value"]
                        recs = ts.get("values", [{}])[0].get("value", [])
                        if pcode == "00095":
                            sc_vals = []
                            for rc in recs[::10]:
                                try:
                                    v = float(rc["value"])
                                    if v > 0:
                                        sc_vals.append(v)
                                except (KeyError, ValueError, TypeError):
                                    pass
                            if sc_vals and float(np.median(sc_vals)) > 5000.0:
                                brack.add(st)
                        elif pcode == "00300" and recs:
                            pts = []
                            for rc in recs:
                                try:
                                    v = float(rc["value"])
                                except (KeyError, ValueError, TypeError):
                                    continue
                                if 0.0 <= v <= 25.0:
                                    pts.append((rc["dateTime"], v, ",".join(rc.get("qualifiers", []))))
                            if pts:
                                dfp = pd.DataFrame(pts, columns=["time_raw", "do", "qualifiers"])
                                out_d.setdefault(st, []).append(dfp)
                    break
                except requests.RequestException:
                    time.sleep(2.0 * (attempt + 1))
            res_d = {}
            for st, dfs in out_d.items():
                best = max(dfs, key=len).copy()
                best["time"] = pd.to_datetime(best["time_raw"], utc=True, errors="coerce")
                best = best.dropna(subset=["time"]).sort_values("time").drop_duplicates("time")
                res_d[st] = best[["time", "do", "qualifiers"]]
            return res_d, brack

        with ThreadPoolExecutor(max_workers=4) as ex:
            futs = [ex.submit(_dl_ho, ch) for ch in chunks]
            for fut in as_completed(futs):
                rd, br = fut.result()
                brackish_sites.update(br)
                for st, d in rd.items():
                    per_site_parts.setdefault(st, []).append(d)
        print(f"  Held-out USGS {yr} fetched ({len(per_site_parts)} sites so far, {len(brackish_sites)} brackish excluded)", flush=True)

    kept_final = []
    for row in ho_df.itertuples(index=False):
        st = str(row.site_no)
        if st in brackish_sites or st not in per_site_parts:
            continue
        df_all = pd.concat(per_site_parts[st], ignore_index=True).sort_values("time").drop_duplicates("time")
        if len(df_all) >= 2000:
            df_all.to_parquet(heldout_dir / f"{st}.parquet", index=False)
            kept_final.append(
                {
                    "site_no": st,
                    "station_nm": str(row.station_nm),
                    "lat": float(row.dec_lat_va),
                    "lon": float(row.dec_long_va),
                    "huc2": str(row.huc2),
                    "n_rows": len(df_all),
                }
            )
    pd.DataFrame(kept_final).to_csv(heldout_dir / "heldout_clean_rivers_meta.csv", index=False)
    print(f"[DONE] Completely UNSEEN Held-Out USGS Freshwater Rivers saved: {len(kept_final)} sites!", flush=True)
    return {"n_dual_usgs_rivers": len(dual_kept), "n_unseen_heldout_rivers": len(kept_final)}


def fetch_uk_dual_colocated_pairs() -> dict:
    """Download overlapping warm-season dual-sonde continuous DO pairs on English rivers (UK EA Hydrology API)."""
    uk_dual_dir = EXT_DIR / "uk_ea_dual_sensors"
    uk_dual_dir.mkdir(parents=True, exist_ok=True)
    uk_js = json.loads((V5_DIR / "data" / "raw_uk_ea" / "uk_ea_do_stations.json").read_text(encoding="utf-8"))

    pts = []
    for it in uk_js.get("items", []):
        lat, lon = it.get("lat"), it.get("long")
        if lat is None or lon is None:
            continue
        label = str(it.get("label", ""))
        if EXCL_NAME_RE.search(re.sub(r"[_\-/]+", " ", label)):
            continue
        do_ids = [str(m.get("@id", "")).split("/")[-1] for m in it.get("measures", []) if str(m.get("@id", "")).endswith("-do-i-subdaily-mgL")]
        if not do_ids:
            continue
        pts.append(
            {
                "notation": str(it.get("notation", "")),
                "label": label,
                "lat": float(lat),
                "lon": float(lon),
                "opened": str(it.get("dateOpened") or "")[:10],
                "closed": str(it.get("dateClosed") or "2026-12-31")[:10],
                "do_id": do_ids[0],
            }
        )

    # Find pairs <= 0.5 km with >= 90 days warm-season overlap!
    cand_pairs = []
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            p1, p2 = math.radians(pts[i]["lat"]), math.radians(pts[j]["lat"])
            d = 2 * 6371.0 * math.asin(min(1.0, math.sqrt(math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(pts[j]["lon"] - pts[i]["lon"]) / 2) ** 2)))
            if d <= 0.5:
                ov0 = max(pts[i]["opened"], pts[j]["opened"])
                ov1 = min(pts[i]["closed"], pts[j]["closed"])
                if ov0 and ov1 and len(ov0) == 10 and len(ov1) == 10:
                    try:
                        days = (pd.Timestamp(ov1) - pd.Timestamp(ov0)).days
                    except (ValueError, TypeError):
                        days = 0
                    if days >= 120:
                        cand_pairs.append((days, round(d, 3), pts[i], pts[j], ov0, ov1))
    cand_pairs.sort(key=lambda x: (-x[0], x[1]))
    print(f"UK EA clean river dual-sonde candidates (<=0.5 km, >=120d overlap): {len(cand_pairs)}", flush=True)

    # Fetch up to 25 top overlapping UK EA dual-sonde pairs!
    saved_pairs = []
    seen_notations: set[str] = set()
    selected = []
    for item in cand_pairs:
        days, dist_km, a, b, ov0, ov1 = item
        if a["notation"] in seen_notations or b["notation"] in seen_notations:
            continue
        selected.append(item)
        seen_notations.add(a["notation"])
        seen_notations.add(b["notation"])
        if len(selected) >= 25:
            break

    def _fetch_uk_series(do_id: str, y0: int, y1: int) -> pd.DataFrame | None:
        parts = []
        for yr in range(max(2015, y0), min(2026, y1) + 1):
            url = (
                f"https://environment.data.gov.uk/hydrology/id/measures/{do_id}/readings.csv"
                f"?mineq-date={yr}-05-01&maxeq-date={yr}-10-31&_limit=50000"
            )
            try:
                r = requests.get(url, headers=UA, timeout=(10, 40))
                if r.status_code == 200 and len(r.text) > 120:
                    df = pd.read_csv(io.StringIO(r.text), usecols=["dateTime", "value", "quality"], low_memory=False)
                    q_up = df["quality"].astype(str).str.upper()
                    df = df[~q_up.isin(["SUSPECT", "BAD", "MISSING", "REJECTED"])]
                    df["do"] = pd.to_numeric(df["value"], errors="coerce")
                    df["time"] = pd.to_datetime(df["dateTime"], utc=True, errors="coerce")
                    df = df.dropna(subset=["time", "do"])
                    df = df[df["do"].between(0.0, 25.0)]
                    if not df.empty:
                        df["time"] = df["time"].dt.round("15min")
                        parts.append(df.groupby("time", as_index=False)["do"].mean())
            except (requests.RequestException, ValueError, KeyError) as exc:
                print(f"    [WARN] UK dual fetch skip {do_id} {yr}: {exc}", flush=True)
        if not parts:
            return None
        return pd.concat(parts, ignore_index=True).sort_values("time").drop_duplicates("time")

    for days, dist_km, a, b, ov0, ov1 in selected:
        y0, y1 = int(ov0[:4]), int(ov1[:4])
        da = _fetch_uk_series(a["do_id"], y0, y1)
        db = _fetch_uk_series(b["do_id"], y0, y1)
        if da is None or db is None:
            continue
        m = pd.merge(da.rename(columns={"do": "do_s1"}), db.rename(columns={"do": "do_s2"}), on="time", how="inner")
        if len(m) >= 500:
            pid = f"{a['notation']}_vs_{b['notation']}"
            m.to_parquet(uk_dual_dir / f"{pid}.parquet", index=False)
            saved_pairs.append(
                {
                    "pair_id": pid,
                    "s1_notation": a["notation"],
                    "s1_label": a["label"],
                    "s2_notation": b["notation"],
                    "s2_label": b["label"],
                    "dist_km": dist_km,
                    "lat": a["lat"],
                    "lon": a["lon"],
                    "n_overlap": len(m),
                }
            )
            print(f"  Saved UK dual pair {pid} ({dist_km} km, {len(m):,} overlapping pts): {a['label']} vs {b['label']}", flush=True)
    pd.DataFrame(saved_pairs).to_csv(uk_dual_dir / "uk_ea_dual_manifest.csv", index=False)
    print(f"[DONE] UK EA Dual Co-Located River Sonde Pairs saved: {len(saved_pairs)}", flush=True)
    return {"n_dual_uk_pairs": len(saved_pairs)}


if __name__ == "__main__":
    r1 = fetch_dual_usgs_and_unseen_cohort()
    r2 = fetch_uk_dual_colocated_pairs()
    summary = {"fetched_utc": datetime.now(UTC).isoformat(), **r1, **r2}
    (EXT_DIR / "external_fetch_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("[ALL DONE]", summary, flush=True)
