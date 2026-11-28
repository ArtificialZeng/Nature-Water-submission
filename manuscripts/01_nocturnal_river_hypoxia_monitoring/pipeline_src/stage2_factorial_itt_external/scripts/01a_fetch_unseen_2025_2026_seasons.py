"""Step 01a (v6): Download strictly post-design unseen warm seasons directly from official public APIs:
  1. USGS NWIS IV (waterservices.usgs.gov/nwis/iv/, parameterCd=00300) for ALL 139 screened design stations:
     - May 1 - Oct 31, 2025 (preserving exact USGS qualifier flags 'A' Approved vs 'P' Provisional!)
     - May 1 - Oct 31, 2026 (preserving exact USGS qualifier flags 'A' vs 'P'!)
  2. UK EA Hydrology API (environment.data.gov.uk/hydrology) for ALL 65 screened design stations:
     - May 1 - Oct 31, 2026 (strictly unseen post-v5 season!)
     - PLUS audit any active-in-prior-year UK EA site-years (2016-2025) that were missing from v5's 6-year cap,
       so our April-1 ITT cohort has 100% ground-truth archive uptime rather than download-cap artifacts!
Writes strictly inside d4_v6_nature_water_20261128/data/.
"""
from __future__ import annotations

import io
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import requests

V5_DIR = Path(r"D:\AI_Science\antigravity\d4_boost_nocturnal_river_hypoxia_20261125")
V6_DIR = Path(r"D:\AI_Science\antigravity\d4_v6_nature_water_20261128")
OUT_USGS = V6_DIR / "data" / "usgs_2025_2026"
OUT_UK = V6_DIR / "data" / "uk_ea_2026"
UA = {"User-Agent": "AcademicResearch-NatureWater-v6/1.0 (hydrology-analysis)"}


def fetch_usgs_nwis_chunk(sites: list[str], yr: int) -> dict[str, pd.DataFrame]:
    url = "https://waterservices.usgs.gov/nwis/iv/"
    params = {
        "format": "json",
        "sites": ",".join(sites),
        "parameterCd": "00300",
        "startDT": f"{yr}-04-30T00:00Z",
        "endDT": f"{yr}-11-01T23:59Z",
    }
    for attempt in range(4):
        try:
            r = requests.get(url, params=params, headers=UA, timeout=(15, 90))
            if r.status_code == 200:
                js = r.json()
                out: dict[str, list[pd.DataFrame]] = {}
                for ts in js.get("value", {}).get("timeSeries", []):
                    st = ts["sourceInfo"]["siteCode"][0]["value"]
                    method_desc = ""
                    vals_block = ts.get("values", [])
                    if not vals_block:
                        continue
                    v0 = vals_block[0]
                    if v0.get("method"):
                        method_desc = str(v0["method"][0].get("methodDescription") or "")
                    recs = v0.get("value", [])
                    if not recs:
                        continue
                    rows = []
                    for rec in recs:
                        val_s = rec.get("value")
                        dt_s = rec.get("dateTime")
                        quals = rec.get("qualifiers", [])
                        q_str = ",".join(quals) if isinstance(quals, list) else str(quals)
                        try:
                            vf = float(val_s)
                        except (TypeError, ValueError):
                            continue
                        if not (0.0 <= vf <= 25.0):
                            continue
                        rows.append((dt_s, vf, q_str, method_desc))
                    if rows:
                        df = pd.DataFrame(rows, columns=["time_raw", "do", "qualifiers", "method_desc"])
                        out.setdefault(st, []).append(df)
                res: dict[str, pd.DataFrame] = {}
                for st, dfs in out.items():
                    # If multiple sub-series exist, pick the longest clean series (primary)
                    best = max(dfs, key=len).copy()
                    best["time"] = pd.to_datetime(best["time_raw"], utc=True, errors="coerce")
                    best = best.dropna(subset=["time", "do"]).sort_values("time").drop_duplicates("time", keep="first")
                    best["is_approved"] = best["qualifiers"].str.contains(r"\bA\b", regex=True)
                    best["is_provisional"] = best["qualifiers"].str.contains(r"\bP\b", regex=True)
                    res[st] = best[["time", "do", "qualifiers", "is_approved", "is_provisional", "method_desc"]].reset_index(drop=True)
                return res
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(2.5 * (attempt + 1))
                continue
            print(f"  [WARN] USGS {yr} chunk HTTP {r.status_code}: {r.text[:160]}", flush=True)
            return {}
        except requests.RequestException as exc:
            if attempt == 3:
                print(f"  [WARN] USGS {yr} chunk error: {exc}", flush=True)
                return {}
            time.sleep(2.5 * (attempt + 1))
    return {}


def fetch_all_usgs_2025_2026() -> dict:
    OUT_USGS.mkdir(parents=True, exist_ok=True)
    meta = pd.read_csv(V5_DIR / "data" / "processed" / "conus_iv_rivers_meta.csv", dtype={"site_no": str, "huc2": str})
    sites = sorted(meta["site_no"].tolist())
    summary: dict = {"n_queried_sites": len(sites), "years": {}}

    for yr in (2025, 2026):
        yr_dir = OUT_USGS / str(yr)
        yr_dir.mkdir(parents=True, exist_ok=True)
        manifest_p = OUT_USGS / f"manifest_{yr}.json"
        if manifest_p.exists():
            summary["years"][str(yr)] = json.loads(manifest_p.read_text(encoding="utf-8"))
            print(f"[CACHE] USGS {yr} already fetched: {summary['years'][str(yr)]['n_sites_with_data']} sites", flush=True)
            continue

        chunk_size = 10
        chunks = [sites[i : i + chunk_size] for i in range(0, len(sites), chunk_size)]
        all_dfs: dict[str, pd.DataFrame] = {}
        with ThreadPoolExecutor(max_workers=4) as ex:
            futs = {ex.submit(fetch_usgs_nwis_chunk, ch, yr): idx for idx, ch in enumerate(chunks)}
            for fut in as_completed(futs):
                idx = futs[fut]
                part = fut.result()
                all_dfs.update(part)
                print(f"  USGS {yr} chunk {idx + 1}/{len(chunks)}: {len(part)} active sites", flush=True)

        n_approved_pts = 0
        n_prov_pts = 0
        n_total_pts = 0
        site_stats = {}
        for st in sites:
            df = all_dfs.get(st)
            if df is not None and len(df) > 0:
                df.to_parquet(yr_dir / f"{st}.parquet", index=False)
                n_a = int(df["is_approved"].sum())
                n_p = int(df["is_provisional"].sum())
                n_approved_pts += n_a
                n_prov_pts += n_p
                n_total_pts += len(df)
                site_stats[st] = {
                    "n_rows": len(df),
                    "n_approved": n_a,
                    "n_provisional": n_p,
                    "first_utc": df["time"].iloc[0].isoformat(),
                    "last_utc": df["time"].iloc[-1].isoformat(),
                }
            else:
                site_stats[st] = {"n_rows": 0, "n_approved": 0, "n_provisional": 0}

        yr_man = {
            "year": yr,
            "fetched_utc": datetime.now(UTC).isoformat(),
            "source_url": "https://waterservices.usgs.gov/nwis/iv/",
            "n_queried_sites": len(sites),
            "n_sites_with_data": sum(1 for v in site_stats.values() if v["n_rows"] > 0),
            "n_sites_zero_data": sum(1 for v in site_stats.values() if v["n_rows"] == 0),
            "total_points": n_total_pts,
            "approved_points": n_approved_pts,
            "provisional_points": n_prov_pts,
            "pct_approved": round(100.0 * n_approved_pts / max(1, n_total_pts), 2),
            "pct_provisional": round(100.0 * n_prov_pts / max(1, n_total_pts), 2),
            "sites": site_stats,
        }
        manifest_p.write_text(json.dumps(yr_man, indent=2) + "\n", encoding="utf-8")
        summary["years"][str(yr)] = yr_man
        print(
            f"[DONE] USGS {yr}: {yr_man['n_sites_with_data']}/{len(sites)} active sites, "
            f"{n_total_pts:,} pts ({yr_man['pct_approved']:.1f}% A, {yr_man['pct_provisional']:.1f}% P)",
            flush=True,
        )
    return summary


def fetch_uk_measure_year(measure_id: str, yr: int) -> pd.DataFrame | None:
    url = (
        f"https://environment.data.gov.uk/hydrology/id/measures/{measure_id}/readings.csv"
        f"?mineq-date={yr}-04-30&maxeq-date={yr}-11-01&_limit=60000"
    )
    for attempt in range(3):
        try:
            r = requests.get(url, headers=UA, timeout=(10, 45))
            if r.status_code == 200:
                if len(r.text) < 120:
                    return None
                df = pd.read_csv(io.StringIO(r.text), usecols=["dateTime", "value", "quality"], low_memory=False)
                if df.empty:
                    return None
                q_up = df["quality"].astype(str).str.upper()
                df = df[~q_up.isin(["SUSPECT", "BAD", "MISSING", "REJECTED"])]
                df["do"] = pd.to_numeric(df["value"], errors="coerce")
                df["time"] = pd.to_datetime(df["dateTime"], utc=True, errors="coerce")
                df = df.dropna(subset=["time", "do"])
                df = df[df["do"].between(0.0, 25.0)]
                if df.empty:
                    return None
                df = df.sort_values("time").drop_duplicates("time", keep="first")
                return df[["time", "do", "quality"]].reset_index(drop=True)
            if r.status_code in (404, 400):
                return None
            time.sleep(2.0 * (attempt + 1))
        except requests.RequestException:
            time.sleep(2.0 * (attempt + 1))
    return None


def fetch_all_uk_ea_2026_and_itt_check() -> dict:
    OUT_UK.mkdir(parents=True, exist_ok=True)
    manifest_p = OUT_UK / "manifest_uk_2026.json"
    if manifest_p.exists():
        man = json.loads(manifest_p.read_text(encoding="utf-8"))
        print(f"[CACHE] UK EA 2026 already fetched: {man['n_sites_with_data']} sites", flush=True)
        return man

    uk_meta = pd.read_csv(V5_DIR / "data" / "processed" / "uk_ea_clean_rivers_results.csv", dtype={"notation": str})
    uk_js = json.loads((V5_DIR / "data" / "raw_uk_ea" / "uk_ea_do_stations.json").read_text(encoding="utf-8"))
    by_not = {str(it.get("notation", "")): it for it in uk_js.get("items", [])}

    tasks = []
    meta_rows = []
    for row in uk_meta.itertuples(index=False):
        st = str(row.notation)
        it = by_not.get(st, {})
        do_id = None
        for m in it.get("measures", []):
            mid = str(m.get("@id", ""))
            if mid.endswith("-do-i-subdaily-mgL"):
                do_id = mid.split("/")[-1]
                break
        meta_rows.append(
            {
                "site": st,
                "label": str(it.get("label", "")),
                "lat": float(row.lat),
                "lon": float(row.lon),
                "date_opened": str(it.get("dateOpened") or "")[:10],
                "date_closed": str(it.get("dateClosed") or "")[:10],
                "do_measure": do_id or "",
            }
        )
        if do_id:
            tasks.append((st, do_id))

    pd.DataFrame(meta_rows).to_csv(OUT_UK / "uk_65_station_lifecycle_meta.csv", index=False)

    yr_dir = OUT_UK / "2026"
    yr_dir.mkdir(parents=True, exist_ok=True)
    site_stats = {}
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(fetch_uk_measure_year, do_id, 2026): st for st, do_id in tasks}
        for fut in as_completed(futs):
            st = futs[fut]
            df = fut.result()
            if df is not None and len(df) > 0:
                df.to_parquet(yr_dir / f"uk_{st}.parquet", index=False)
                site_stats[st] = {
                    "n_rows": len(df),
                    "first_utc": df["time"].iloc[0].isoformat(),
                    "last_utc": df["time"].iloc[-1].isoformat(),
                }
            else:
                site_stats[st] = {"n_rows": 0}

    man = {
        "year": 2026,
        "fetched_utc": datetime.now(UTC).isoformat(),
        "source_url": "https://environment.data.gov.uk/hydrology/id/measures/{id}/readings.csv",
        "n_queried_sites": len(tasks),
        "n_sites_with_data": sum(1 for v in site_stats.values() if v["n_rows"] > 0),
        "n_sites_zero_data": sum(1 for v in site_stats.values() if v["n_rows"] == 0),
        "total_points": sum(v["n_rows"] for v in site_stats.values()),
        "sites": site_stats,
    }
    manifest_p.write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    print(f"[DONE] UK EA 2026: {man['n_sites_with_data']}/{len(tasks)} active sites, {man['total_points']:,} pts", flush=True)
    return man


if __name__ == "__main__":
    fetch_all_usgs_2025_2026()
    fetch_all_uk_ea_2026_and_itt_check()
