"""Step 00 (v6): Read-only audit of v5 station-year uptime / WQP-WQA overlap and live probe of
NEON DP1.20288.001 stream sites + Nature Water official policy pages.
STRICTLY READ-ONLY on v5; writes outputs ONLY inside d4_v6_nature_water_20261128.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import requests

V5_DIR = Path(r"D:\AI_Science\antigravity\d4_boost_nocturnal_river_hypoxia_20261125")
V6_DIR = Path(r"D:\AI_Science\antigravity\d4_v6_nature_water_20261128")
V5_DATA = V5_DIR / "data"
V5_PROC = V5_DATA / "processed"
EPOCH = pd.Timestamp("1970-01-01", tz="UTC")
UA = {"User-Agent": "AcademicResearch-NatureWater-v6/1.0"}


def audit_station_year_matrix() -> dict:
    out: dict = {}
    for net in ("USGS", "EA"):
        if net == "USGS":
            meta = pd.read_csv(V5_PROC / "conus_iv_rivers_meta.csv", dtype={"site_no": str, "huc2": str})
            sites = meta["site_no"].tolist()
            lons = dict(zip(meta["site_no"], meta["lon"], strict=True))
            years_range = range(2021, 2025)
        else:
            meta = pd.read_csv(V5_PROC / "uk_ea_clean_rivers_results.csv", dtype={"notation": str})
            sites = meta["notation"].tolist()
            lons = dict(zip(meta["notation"], meta["lon"], strict=True))
            years_range = range(2012, 2026)

        rows = []
        for st in sites:
            if net == "USGS":
                raw = pd.read_parquet(V5_DATA / "raw_usgs_stac" / f"{st}.parquet")
                ts = pd.DatetimeIndex(pd.to_datetime(raw["time"], utc=True))
            else:
                raw = pd.read_parquet(V5_DATA / "raw_uk_ea" / f"uk_{st}.parquet", columns=["do"])
                ts = pd.DatetimeIndex(pd.to_datetime(raw.index, utc=True))
            vals = raw["do"].to_numpy(dtype=float)
            ok = np.isfinite(vals)
            ts = ts[ok]
            solar = (ts - EPOCH).total_seconds().to_numpy() / 60.0 + 4.0 * float(lons[st])
            sdays = np.unique(np.floor(solar / 1440.0).astype(int))
            dates = pd.to_datetime(sdays, unit="D", origin="unix")
            warm_dates = dates[(dates.month >= 5) & (dates.month <= 10)]
            yr_counts = pd.Series(warm_dates.year).value_counts().to_dict()
            first_yr = int(min(yr_counts)) if yr_counts else None
            last_yr = int(max(yr_counts)) if yr_counts else None
            for yr in years_range:
                if first_yr is not None and yr > first_yr:
                    rows.append(
                        {
                            "site": st,
                            "year": yr,
                            "first_yr": first_yr,
                            "last_yr": last_yr,
                            "active_days": int(yr_counts.get(yr, 0)),
                            "prev_yr_active_days": int(yr_counts.get(yr - 1, 0)),
                        }
                    )
        df = pd.DataFrame(rows)
        min_eval = 2022 if net == "USGS" else 2016
        df_e = df[df["year"] >= min_eval]
        # Candidate ITT definitions:
        # A: active in <= yr-1 (any site with first_yr < yr)
        # B: active in yr-1 specifically (prev_yr_active_days >= 1)
        out[net] = {
            "n_sites": len(sites),
            "ever_active_prior_post_min_eval": {
                "total_sy": len(df_e),
                "ge60_days": int((df_e["active_days"] >= 60).sum()),
                "partial_1_59_days": int(((df_e["active_days"] >= 1) & (df_e["active_days"] < 60)).sum()),
                "zero_days_dark": int((df_e["active_days"] == 0).sum()),
            },
            "active_in_prev_yr_post_min_eval": {
                "total_sy": int((df_e["prev_yr_active_days"] >= 1).sum()),
                "ge60_days": int(((df_e["prev_yr_active_days"] >= 1) & (df_e["active_days"] >= 60)).sum()),
                "partial_1_59_days": int(((df_e["prev_yr_active_days"] >= 1) & (df_e["active_days"] >= 1) & (df_e["active_days"] < 60)).sum()),
                "zero_days_dark": int(((df_e["prev_yr_active_days"] >= 1) & (df_e["active_days"] == 0)).sum()),
            },
        }
    return out


def audit_wqp_and_uk_wqa_colocation() -> dict:
    # 1. US WQP on 139 sites
    wqp_iv = pd.read_parquet(V5_DATA / "raw_wqp" / "wqp_iv139_2021_2024_v5.parquet")
    wqp_cl = wqp_iv[(wqp_iv["status"] == "Accepted") & (wqp_iv["activity_type"] == "Sample-Routine") & (wqp_iv["media"] == "Water")]
    us_vis = wqp_cl.groupby(["site", "solar_day"], as_index=False).agg(
        n_rows=("do_grab", "size"), year=("year", "first"), solar_hr=("solar_hr", "first")
    )

    # 2. UK EA WQA spatial matching to 65 UK EA continuous stations
    uk_meta = pd.read_csv(V5_PROC / "uk_ea_clean_rivers_results.csv", dtype={"notation": str})
    uk_wqa = pd.read_parquet(V5_DATA / "raw_wqp" / "uk_ea_wqa_2012_2024_v5.parquet")
    uk_wqa = uk_wqa[uk_wqa["is_routine_statutory"]].copy()
    wqa_pts = uk_wqa[["site", "label", "lat", "lon"]].drop_duplicates("site").reset_index(drop=True)

    # Vectorized haversine distance from each of 65 continuous stations to nearest WQA sampling points
    lat1 = np.radians(uk_meta["lat"].to_numpy()[:, None])
    lon1 = np.radians(uk_meta["lon"].to_numpy()[:, None])
    lat2 = np.radians(wqa_pts["lat"].to_numpy()[None, :])
    lon2 = np.radians(wqa_pts["lon"].to_numpy()[None, :])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = np.sin(dlat / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2) ** 2
    dist_km = 2.0 * 6371.0 * np.arcsin(np.minimum(1.0, np.sqrt(a)))

    uk_matches = {}
    for rad_km in (0.25, 0.5, 1.0, 2.0):
        idx_c, idx_w = np.where(dist_km <= rad_km)
        matched_c = len(set(idx_c.tolist()))
        matched_w_sites = set(wqa_pts.iloc[idx_w]["site"].tolist())
        n_visits_w = int(uk_wqa["site"].isin(matched_w_sites).sum())
        uk_matches[f"le_{rad_km}km"] = {
            "n_cont_stations_matched": matched_c,
            "n_wqa_points": len(matched_w_sites),
            "n_wqa_visits": n_visits_w,
        }

    return {
        "us_wqp_iv139_clean": {
            "n_rows": len(wqp_cl),
            "n_sites": int(wqp_cl["site"].nunique()),
            "n_site_solar_days": len(us_vis),
            "years": sorted(wqp_cl["year"].unique().tolist()),
            "by_year_site_days": us_vis.groupby("year").size().to_dict(),
        },
        "uk_ea_wqa_spatial_colocation": uk_matches,
    }


def probe_neon_dp1_20288() -> dict:
    r_prod = requests.get("https://data.neonscience.org/api/v0/products/DP1.20288.001", headers=UA, timeout=30)
    r_prod.raise_for_status()
    prod = r_prod.json()["data"]
    site_codes = prod["siteCodes"]

    r_sites = requests.get("https://data.neonscience.org/api/v0/sites", headers=UA, timeout=30)
    r_sites.raise_for_status()
    site_meta = {s["siteCode"]: s for s in r_sites.json()["data"]}

    streams = []
    other_types = {}
    for sc_entry in site_codes:
        sc = sc_entry["siteCode"]
        sm = site_meta.get(sc, {})
        stype = sm.get("siteType", "")
        # Check site name / type for aquatic subtype
        months = sc_entry["availableMonths"]
        warm_2021_2026 = [m for m in months if "2021-05" <= m <= "2026-10" and 5 <= int(m[5:7]) <= 10]
        rec = {
            "siteCode": sc,
            "siteName": sm.get("siteName", ""),
            "domainCode": sm.get("domainCode", ""),
            "stateCode": sm.get("stateCode", ""),
            "lat": sm.get("siteLatitude"),
            "lon": sm.get("siteLongitude"),
            "siteType": stype,
            "n_months_total": len(months),
            "n_warm_2021_2026": len(warm_2021_2026),
            "latest_month": months[-1] if months else None,
        }
        name_l = rec["siteName"].lower()
        if any(k in name_l for k in ("lake", "pond", "wetland")):
            other_types[sc] = rec["siteName"]
        else:
            streams.append(rec)

    # Probe one stream site's data file list to see exact filenames (101 vs 102 horizontal positions, 1-min vs 5-min!)
    sample_files = []
    if streams:
        sc0 = streams[0]["siteCode"]
        m_list = next(x["availableMonths"] for x in site_codes if x["siteCode"] == sc0)
        # Pick a July 2024 or July 2023 month
        m_pick = next((m for m in reversed(m_list) if m.endswith("-07")), m_list[-1])
        r_m = requests.get(f"https://data.neonscience.org/api/v0/data/DP1.20288.001/{sc0}/{m_pick}", headers=UA, timeout=30)
        if r_m.status_code == 200:
            files = r_m.json()["data"]["files"]
            sample_files = [
                {"name": f["name"], "size": int(f["size"]), "url": f["url"]}
                for f in files
                if "waq_instantaneous" in f["name"] and f["name"].endswith(".csv")
            ][:10]

    return {
        "n_total_neon_wq_sites": len(site_codes),
        "n_stream_river_sites": len(streams),
        "excluded_lake_pond_sites": other_types,
        "streams": streams,
        "sample_stream_files": sample_files,
    }


def probe_nature_water_policy() -> dict:
    res = {}
    for key, url in [
        ("about_content", "https://www.nature.com/natwater/about/content"),
        ("open_access", "https://www.nature.com/natwater/open-access"),
        ("for_authors", "https://www.nature.com/natwater/for-authors"),
    ]:
        try:
            r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
            txt = re.sub(r"<[^>]+>", " ", r.text)
            txt = re.sub(r"\s+", " ", txt)
            snippets = []
            for kw in ["Analysis", "Abstract", "Introduction", "open access", "APC", "9,390", "12,850", "10,850", "11,390", "12,290", "12,690", "subscription", "free"]:
                for m in re.finditer(re.escape(kw), txt, re.IGNORECASE):
                    lo = max(0, m.start() - 120)
                    hi = min(len(txt), m.end() + 240)
                    snippets.append(f"[{kw}] {txt[lo:hi]}")
                    if len(snippets) >= 18:
                        break
                if len(snippets) >= 18:
                    break
            res[key] = {"status": r.status_code, "url": r.url, "snippets": snippets[:12]}
        except requests.RequestException as exc:
            res[key] = {"error": str(exc)}
    return res


def main() -> None:
    report = {
        "station_year_matrix": audit_station_year_matrix(),
        "wqp_uk_wqa_colocation": audit_wqp_and_uk_wqa_colocation(),
        "neon_probe": probe_neon_dp1_20288(),
        "nature_water_policy": probe_nature_water_policy(),
    }
    out_p = V6_DIR / "results" / "00_probe_audit.json"
    out_p.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("=== STATION-YEAR ITT MATRIX ===")
    print(json.dumps(report["station_year_matrix"], indent=2))
    print("\n=== WQP & UK EA WQA CO-LOCATION ===")
    print(json.dumps(report["wqp_uk_wqa_colocation"], indent=2))
    print("\n=== NEON DP1.20288.001 STREAMS ===")
    print(f"Total WQ sites: {report['neon_probe']['n_total_neon_wq_sites']}, Streams/Rivers: {report['neon_probe']['n_stream_river_sites']}")
    print("Excluded lakes/ponds:", report["neon_probe"]["excluded_lake_pond_sites"])
    for s in report["neon_probe"]["streams"][:10]:
        print(f"  {s['siteCode']} ({s['domainCode']}/{s['stateCode']}): {s['siteName']} | warm21-26={s['n_warm_2021_2026']} | latest={s['latest_month']}")
    print("Sample waq_instantaneous CSV files:", [f["name"] for f in report["neon_probe"]["sample_stream_files"]])
    print("\n=== NATURE WATER POLICY PROBE ===")
    for k, v in report["nature_water_policy"].items():
        print(f"  {k}: status={v.get('status')} url={v.get('url')}")
        for sn in v.get("snippets", [])[:4]:
            print("   ", sn[:220])


if __name__ == "__main__":
    main()
