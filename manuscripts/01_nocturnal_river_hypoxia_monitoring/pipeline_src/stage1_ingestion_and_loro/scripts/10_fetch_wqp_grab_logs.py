"""Step 10: Fetch official timestamped discrete DO grab-sample logs with full metadata from:
  1) U.S. Water Quality Portal (WQP, dataProfile=resultPhysChem) for 139 IV stations (2021-2024)
     and 397 CONUS stations (2015-2024), preserving Activity ID, method, equipment, fraction,
     depth, status, media, and comment fields for rigorous independent-reference auditing.
  2) UK Environment Agency Water Quality Archive API v1.3.1 (determinand=9924, River/Running
     Surface Water 2AZZ, May-Oct 2012-2024) for England's own empirical field sampling clock
     (never borrowing the U.S. clock for England).
"""
from __future__ import annotations

import json
import math
import time
from datetime import UTC, datetime
from hashlib import sha256
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
RAW_WQP = ROOT / "data" / "raw_wqp"
WQP_URL = "https://www.waterqualitydata.us/data/Result/search"
EA_WQA_URL = "https://environment.data.gov.uk/water-quality/data/observation"

# Official USGS/WQP US timezone offsets (hours relative to UTC)
TZ_OFFSETS_HR: dict[str, float] = {
    "UTC": 0.0,
    "GMT": 0.0,
    "EST": -5.0,
    "EDT": -4.0,
    "CST": -6.0,
    "CDT": -5.0,
    "MST": -7.0,
    "MDT": -6.0,
    "PST": -8.0,
    "PDT": -7.0,
    "AKST": -9.0,
    "AKDT": -8.0,
}


def osgb36_to_wgs84(easting: np.ndarray, northing: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Convert OSGB36 British National Grid Easting/Northing (m) to WGS84 (lat, lon) in degrees.
    Exact Ordnance Survey Transverse Mercator inverse + 7-parameter Helmert datum shift (<5 m accuracy).
    """
    E = np.asarray(easting, dtype=float)
    N = np.asarray(northing, dtype=float)

    # Airy 1830 ellipsoid
    a = 6377563.396
    b = 6356256.909
    F0 = 0.9996012717
    lat0 = math.radians(49.0)
    lon0 = math.radians(-2.0)
    N0 = -100000.0
    E0 = 400000.0
    e2 = 1.0 - (b * b) / (a * a)
    n = (a - b) / (a + b)
    n2 = n * n
    n3 = n2 * n

    lat = lat0 + (N - N0) / (a * F0)
    for _ in range(6):
        dlat = lat - lat0
        slat = lat + lat0
        M = (
            b
            * F0
            * (
                (1.0 + n + 1.25 * n2 + 1.25 * n3) * dlat
                - (3.0 * n + 3.0 * n2 + 2.625 * n3) * np.sin(dlat) * np.cos(slat)
                + (1.875 * n2 + 1.875 * n3) * np.sin(2.0 * dlat) * np.cos(2.0 * slat)
                - (35.0 / 24.0) * n3 * np.sin(3.0 * dlat) * np.cos(3.0 * slat)
            )
        )
        lat = lat + (N - N0 - M) / (a * F0)

    sin_lat = np.sin(lat)
    cos_lat = np.cos(lat)
    tan_lat = np.tan(lat)
    nu = a * F0 / np.sqrt(1.0 - e2 * sin_lat**2)
    rho = a * F0 * (1.0 - e2) / ((1.0 - e2 * sin_lat**2) ** 1.5)
    eta2 = nu / rho - 1.0

    sec_lat = 1.0 / cos_lat
    VII = tan_lat / (2.0 * rho * nu)
    VIII = tan_lat / (24.0 * rho * nu**3) * (5.0 + 3.0 * tan_lat**2 + eta2 - 9.0 * (tan_lat**2) * eta2)
    IX = tan_lat / (720.0 * rho * nu**5) * (61.0 + 90.0 * tan_lat**2 + 45.0 * tan_lat**4)
    X = sec_lat / nu
    XI = sec_lat / (6.0 * nu**3) * (nu / rho + 2.0 * tan_lat**2)
    XII = sec_lat / (120.0 * nu**5) * (5.0 + 28.0 * tan_lat**2 + 24.0 * tan_lat**4)
    XIIA = sec_lat / (5040.0 * nu**7) * (61.0 + 662.0 * tan_lat**2 + 1320.0 * tan_lat**4 + 720.0 * tan_lat**6)

    dE = E - E0
    lat_osgb = lat - VII * dE**2 + VIII * dE**4 - IX * dE**6
    lon_osgb = lon0 + X * dE - XI * dE**3 + XII * dE**5 - XIIA * dE**7

    # Convert OSGB36 geodetic -> Cartesian
    nu1 = a / np.sqrt(1.0 - e2 * np.sin(lat_osgb) ** 2)
    x1 = nu1 * np.cos(lat_osgb) * np.cos(lon_osgb)
    y1 = nu1 * np.cos(lat_osgb) * np.sin(lon_osgb)
    z1 = (1.0 - e2) * nu1 * np.sin(lat_osgb)

    # Helmert transform OSGB36 -> WGS84
    tx, ty, tz = 446.448, -125.157, 542.060
    s = -20.4894e-6
    rx = math.radians(0.1502 / 3600.0)
    ry = math.radians(0.2470 / 3600.0)
    rz = math.radians(0.8421 / 3600.0)
    x2 = tx + (1.0 + s) * x1 - rz * y1 + ry * z1
    y2 = ty + rz * x1 + (1.0 + s) * y1 - rx * z1
    z2 = tz - ry * x1 + rx * y1 + (1.0 + s) * z1

    # WGS84 ellipsoid
    a2 = 6378137.0
    b2 = 6356752.3141
    e2_w = 1.0 - (b2 * b2) / (a2 * a2)
    p = np.hypot(x2, y2)
    lat_w = np.arctan2(z2, p * (1.0 - e2_w))
    for _ in range(5):
        nu_w = a2 / np.sqrt(1.0 - e2_w * np.sin(lat_w) ** 2)
        lat_w = np.arctan2(z2 + e2_w * nu_w * np.sin(lat_w), p)
    lon_w = np.arctan2(y2, x2)
    return np.rad2deg(lat_w), np.rad2deg(lon_w)


def uk_bst_offset_hours(local_dt: pd.Series) -> np.ndarray:
    """Return UK civil UTC offset (+1.0 h BST, 0.0 h GMT) for naive Europe/London timestamps.
    BST runs from 01:00 UTC on last Sunday of March to 01:00 UTC (02:00 BST) on last Sunday of October.
    """
    yrs = local_dt.dt.year.to_numpy()
    mons = local_dt.dt.month.to_numpy()
    days = local_dt.dt.day.to_numpy()
    hrs = local_dt.dt.hour.to_numpy()

    offsets = np.zeros(len(local_dt), dtype=float)
    # Months 4..9 are unconditionally BST (+1 h)
    offsets[(mons >= 4) & (mons <= 9)] = 1.0
    # Compute last Sunday of March and October for each unique year
    for yr in np.unique(yrs):
        # Last day of Oct (31st): weekday() Mon=0..Sun=6; days back to Sunday = (wd + 1) % 7
        oct31_wd = pd.Timestamp(int(yr), 10, 31).weekday()
        last_sun_oct = 31 - ((oct31_wd + 1) % 7)
        m_oct = (yrs == yr) & (mons == 10)
        offsets[m_oct & ((days < last_sun_oct) | ((days == last_sun_oct) & (hrs < 2)))] = 1.0
        mar31_wd = pd.Timestamp(int(yr), 3, 31).weekday()
        last_sun_mar = 31 - ((mar31_wd + 1) % 7)
        m_mar = (yrs == yr) & (mons == 3)
        offsets[m_mar & ((days > last_sun_mar) | ((days == last_sun_mar) & (hrs >= 1)))] = 1.0
    return offsets


def fetch_wqp_chunk(
    site_ids: list[str],
    start_mdy: str,
    end_mdy: str,
    data_profile: str = "resultPhysChem",
) -> pd.DataFrame:
    payload = {
        "siteid": site_ids,
        "pCode": ["00300"],
        "startDateLo": start_mdy,
        "startDateHi": end_mdy,
    }
    for attempt in range(4):
        try:
            r = requests.post(
                WQP_URL,
                params={"mimeType": "csv", "dataProfile": data_profile},
                json=payload,
                timeout=120,
            )
            if r.status_code == 200:
                if len(r.content) < 80:
                    return pd.DataFrame()
                return pd.read_csv(StringIO(r.text), low_memory=False)
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(2 ** (attempt + 1))
                continue
            r.raise_for_status()
        except requests.RequestException:
            if attempt == 3:
                raise
            time.sleep(2 ** (attempt + 1))
    return pd.DataFrame()


def _col_str(df: pd.DataFrame, col: str) -> pd.Series:
    if col not in df.columns:
        return pd.Series("", index=df.index, dtype=str)
    return df[col].fillna("").astype(str).str.strip()


def parse_wqp_timestamps(df: pd.DataFrame, meta: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame()
    out = pd.DataFrame()
    out["site"] = _col_str(df, "MonitoringLocationIdentifier").str.replace("^USGS-", "", regex=True)
    out["date_str"] = _col_str(df, "ActivityStartDate")
    out["time_str"] = _col_str(df, "ActivityStartTime/Time")
    out["tz_code"] = _col_str(df, "ActivityStartTime/TimeZoneCode").str.upper()
    out["activity_id"] = _col_str(df, "ActivityIdentifier")
    out["activity_type"] = _col_str(df, "ActivityTypeCode")
    out["media"] = _col_str(df, "ActivityMediaName")
    out["media_subdivision"] = _col_str(df, "ActivityMediaSubdivisionName")
    out["status"] = _col_str(df, "ResultStatusIdentifier")
    out["unit"] = _col_str(df, "ResultMeasure/MeasureUnitCode").str.lower()
    out["sample_fraction"] = _col_str(df, "ResultSampleFractionText")
    out["depth_val"] = pd.to_numeric(df.get("ActivityDepthHeightMeasure/MeasureValue", pd.Series(np.nan, index=df.index)), errors="coerce")
    out["depth_unit"] = _col_str(df, "ActivityDepthHeightMeasure/MeasureUnitCode")
    out["analytical_method_id"] = _col_str(df, "ResultAnalyticalMethod/MethodIdentifier")
    out["analytical_method_name"] = _col_str(df, "ResultAnalyticalMethod/MethodName")
    out["collection_method_id"] = _col_str(df, "SampleCollectionMethod/MethodIdentifier")
    out["collection_method_name"] = _col_str(df, "SampleCollectionMethod/MethodName")
    out["collection_equipment"] = _col_str(df, "SampleCollectionEquipmentName")
    out["hydrologic_condition"] = _col_str(df, "HydrologicCondition")
    out["hydrologic_event"] = _col_str(df, "HydrologicEvent")
    out["result_value_type"] = _col_str(df, "ResultValueTypeName")
    out["org_id"] = _col_str(df, "OrganizationIdentifier")
    out["project_id"] = _col_str(df, "ProjectIdentifier")
    out["activity_comment"] = _col_str(df, "ActivityCommentText")
    out["result_comment"] = _col_str(df, "ResultCommentText")
    out["do_grab"] = pd.to_numeric(df["ResultMeasureValue"], errors="coerce")

    # Keep valid freshwater mg/L measurements with valid HH:MM:SS timestamps and known timezones
    valid = (
        out["do_grab"].between(0.0, 25.0)
        & out["unit"].isin(["mg/l", "mg/l as o2"])
        & out["tz_code"].isin(TZ_OFFSETS_HR)
        & out["time_str"].str.match(r"^\d{2}:\d{2}(:\d{2})?$", na=False)
        & out["date_str"].str.match(r"^\d{4}-\d{2}-\d{2}$", na=False)
        & out["status"].isin(["Accepted", "Final", "Historical", "Validated", "Preliminary"])
    )
    out = out.loc[valid].copy()
    if out.empty:
        return out

    local_dt = pd.to_datetime(out["date_str"] + " " + out["time_str"], errors="coerce")
    offsets = out["tz_code"].map(TZ_OFFSETS_HR)
    utc_dt = (local_dt - pd.to_timedelta(offsets, unit="h")).dt.tz_localize("UTC")
    out["time_utc"] = utc_dt
    out["local_clock_hr"] = local_dt.dt.hour + local_dt.dt.minute / 60.0 + local_dt.dt.second / 3600.0
    out["month"] = local_dt.dt.month
    out["year"] = local_dt.dt.year

    # Attach site coordinates
    coords = meta[["site", "lat", "lon", "huc2"]].drop_duplicates("site")
    out = out.merge(coords, on="site", how="inner")

    # Exact local mean solar time (LMST) in hours [0, 24)
    epoch = pd.Timestamp("1970-01-01", tz="UTC")
    solar_min = (out["time_utc"] - epoch).dt.total_seconds() / 60.0 + 4.0 * out["lon"]
    out["solar_min"] = solar_min
    out["solar_day"] = np.floor(solar_min / 1440.0).astype(int)
    out["solar_hr"] = (solar_min % 1440.0) / 60.0

    out = out.sort_values(["site", "time_utc"]).reset_index(drop=True)
    return out


def fetch_cohort(
    name: str,
    meta_df: pd.DataFrame,
    start_mdy: str,
    end_mdy: str,
    chunk_size: int = 25,
    data_profile: str = "resultPhysChem",
) -> tuple[pd.DataFrame, dict]:
    cache_pq = RAW_WQP / f"wqp_{name}.parquet"
    cache_js = RAW_WQP / f"wqp_{name}_manifest.json"
    if cache_pq.exists() and cache_js.exists():
        return pd.read_parquet(cache_pq), json.loads(cache_js.read_text(encoding="utf-8"))

    sites = meta_df["site"].dropna().astype(str).unique().tolist()
    site_ids = [f"USGS-{s}" for s in sites]
    frames = []
    n_chunks = (len(site_ids) - 1) // chunk_size + 1
    for i in range(0, len(site_ids), chunk_size):
        chunk = site_ids[i : i + chunk_size]
        df_c = fetch_wqp_chunk(chunk, start_mdy, end_mdy, data_profile=data_profile)
        if not df_c.empty:
            frames.append(df_c)
        print(f"  [{name}] chunk {i // chunk_size + 1}/{n_chunks}: {len(df_c)} raw rows", flush=True)
        time.sleep(0.25)

    raw_all = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    parsed = parse_wqp_timestamps(raw_all, meta_df)
    warm = parsed[parsed["month"].between(5, 10)].copy()
    warm.to_parquet(cache_pq, index=False)

    clean = warm[(warm["status"] == "Accepted") & (warm["activity_type"] == "Sample-Routine") & (warm["media"] == "Water")]
    manifest = {
        "cohort": name,
        "data_profile": data_profile,
        "fetched_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_url": WQP_URL,
        "date_window": [start_mdy, end_mdy],
        "n_queried_sites": len(sites),
        "n_raw_rows": len(raw_all),
        "n_parsed_all_season": len(parsed),
        "n_warm_season_rows": len(warm),
        "n_clean_accepted_routine_water_rows": len(clean),
        "n_sites_with_warm_grabs": int(warm["site"].nunique()) if not warm.empty else 0,
        "sha256": sha256(cache_pq.read_bytes()).hexdigest(),
    }
    cache_js.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return warm, manifest


def fetch_uk_ea_wqa_clock(years: range = range(2012, 2025), max_per_year: int = 25000) -> tuple[pd.DataFrame, dict]:
    """Fetch official UK Environment Agency Water Quality Archive (v1.3.1) warm-season river DO
    discrete grab-sample logs (determinand=9924 Oxygen, Dissolved as O2 mg/L; material=2AZZ River)
    across England for 2012-2024 so every evaluation year uses strictly prior-year frozen UK data.
    """
    cache_pq = RAW_WQP / "uk_ea_wqa_2012_2024_v5.parquet"
    cache_js = RAW_WQP / "uk_ea_wqa_2012_2024_v5_manifest.json"
    if cache_pq.exists() and cache_js.exists():
        return pd.read_parquet(cache_pq), json.loads(cache_js.read_text(encoding="utf-8"))

    all_frames: list[pd.DataFrame] = []
    yr_counts: dict[str, int] = {}
    page_limit = 2500

    for yr in years:
        d_from = f"{yr}-05-01"
        d_to = f"{yr}-10-31"
        yr_frames: list[pd.DataFrame] = []
        skip = 0
        while skip < max_per_year:
            ok = False
            for attempt in range(4):
                try:
                    r = requests.post(
                        EA_WQA_URL,
                        params={
                            "determinand": "9924",
                            "sampleMaterialType": "2AZZ",
                            "dateFrom": d_from,
                            "dateTo": d_to,
                            "limit": page_limit,
                            "skip": skip,
                        },
                        headers={"Accept": "text/csv"},
                        timeout=60,
                    )
                    if r.status_code == 200:
                        ok = True
                        break
                    if r.status_code in (429, 500, 502, 503, 504):
                        time.sleep(2 ** (attempt + 1))
                        continue
                    r.raise_for_status()
                except requests.RequestException:
                    if attempt == 3:
                        raise
                    time.sleep(2 ** (attempt + 1))
            if not ok or len(r.content) < 80:
                break
            df_p = pd.read_csv(StringIO(r.text), low_memory=False)
            if df_p.empty:
                break
            yr_frames.append(df_p)
            if len(df_p) < page_limit:
                break
            skip += page_limit
            time.sleep(0.15)
        n_yr = sum(len(x) for x in yr_frames)
        yr_counts[str(yr)] = n_yr
        print(f"  [UK EA WQA] {yr} May-Oct: {n_yr:,} raw river DO observations", flush=True)
        if yr_frames:
            all_frames.append(pd.concat(yr_frames, ignore_index=True))

    raw = pd.concat(all_frames, ignore_index=True) if all_frames else pd.DataFrame()
    if raw.empty:
        return pd.DataFrame(), {"n_rows": 0}

    out = pd.DataFrame()
    out["site"] = _col_str(raw, "samplingPoint.notation")
    out["label"] = _col_str(raw, "samplingPoint.prefLabel")
    out["region"] = _col_str(raw, "samplingPoint.region")
    out["area"] = _col_str(raw, "samplingPoint.area")
    out["point_type"] = _col_str(raw, "samplingPoint.samplingPointType")
    out["purpose"] = _col_str(raw, "samplingPurpose")
    out["material"] = _col_str(raw, "sampleMaterialType")
    out["unit"] = _col_str(raw, "unit")
    out["easting"] = pd.to_numeric(raw.get("samplingPoint.easting"), errors="coerce")
    out["northing"] = pd.to_numeric(raw.get("samplingPoint.northing"), errors="coerce")
    out["do_grab"] = pd.to_numeric(raw.get("result"), errors="coerce")
    local_dt = pd.to_datetime(raw["phenomenonTime"], errors="coerce")
    out["phenomenon_time"] = _col_str(raw, "phenomenonTime")

    valid = (
        local_dt.notna()
        & out["do_grab"].between(0.0, 25.0)
        & out["easting"].between(80000, 660000)
        & out["northing"].between(10000, 660000)
        & (local_dt.dt.month.between(5, 10))
    )
    out = out.loc[valid].copy()
    local_dt = local_dt.loc[valid]

    lat, lon = osgb36_to_wgs84(out["easting"].to_numpy(), out["northing"].to_numpy())
    out["lat"] = lat
    out["lon"] = lon
    out["year"] = local_dt.dt.year.to_numpy(dtype=int)
    out["month"] = local_dt.dt.month.to_numpy(dtype=int)
    out["local_clock_hr"] = (
        local_dt.dt.hour + local_dt.dt.minute / 60.0 + local_dt.dt.second / 3600.0
    ).to_numpy(dtype=float)

    # Convert UK civil time (BST=UTC+1 / GMT=UTC+0) -> UTC -> exact Local Mean Solar Time (LMST)
    bst_off = uk_bst_offset_hours(local_dt)
    utc_dt = (local_dt - pd.to_timedelta(bst_off, unit="h")).dt.tz_localize("UTC")
    out["time_utc"] = utc_dt
    epoch = pd.Timestamp("1970-01-01", tz="UTC")
    solar_min = (out["time_utc"] - epoch).dt.total_seconds() / 60.0 + 4.0 * out["lon"]
    out["solar_min"] = solar_min
    out["solar_day"] = np.floor(solar_min / 1440.0).astype(int)
    out["solar_hr"] = (solar_min % 1440.0) / 60.0

    # Flag routine/statutory monitoring (exclude unplanned reactive pollution incidents & permit compliance audits)
    purp_u = out["purpose"].str.upper()
    out["is_routine_statutory"] = (
        ~purp_u.str.contains("UNPLANNED|POLLUTION|INCIDENT|COMPLIANCE|PERMIT|OPERATOR", regex=True)
    )
    out = out.sort_values(["site", "time_utc"]).reset_index(drop=True)
    out.to_parquet(cache_pq, index=False)

    manifest = {
        "cohort": "uk_ea_wqa_2012_2024_v5",
        "fetched_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_url": EA_WQA_URL,
        "determinand": "9924 (Oxygen, Dissolved as O2, mg/L)",
        "sample_material_type": "2AZZ (RIVER / RUNNING SURFACE WATER)",
        "years": [min(years), max(years)],
        "raw_rows_by_year": yr_counts,
        "n_valid_warm_rows": len(out),
        "n_routine_statutory_rows": int(out["is_routine_statutory"].sum()),
        "n_sites": int(out["site"].nunique()),
        "sha256": sha256(cache_pq.read_bytes()).hexdigest(),
    }
    cache_js.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return out, manifest


def main() -> None:
    RAW_WQP.mkdir(parents=True, exist_ok=True)

    iv_meta = pd.read_csv(PROC / "conus_iv_rivers_meta.csv", dtype={"site_no": str, "huc2": str}).rename(columns={"site_no": "site"})
    all_meta = pd.read_csv(PROC / "conus_valid_rivers_meta.csv", dtype={"site_no": str, "huc2": str}).rename(columns={"site_no": "site"})

    print("Fetching rich WQP resultPhysChem discrete DO logs for 139 IV stations (2021-2024)...", flush=True)
    iv_grabs, iv_man = fetch_cohort("iv139_2021_2024_v5", iv_meta, "05-01-2021", "10-31-2024")
    print("IV-139 v5 manifest:", json.dumps(iv_man), flush=True)

    print("Fetching rich WQP resultPhysChem discrete DO logs for 397 CONUS stations (2015-2024)...", flush=True)
    all_grabs, all_man = fetch_cohort("conus397_2015_2024_v5", all_meta, "05-01-2015", "10-31-2024")
    print("CONUS-397 v5 manifest:", json.dumps(all_man), flush=True)

    print("Fetching official UK Environment Agency Water Quality Archive warm-season river DO logs (2012-2024)...", flush=True)
    uk_grabs, uk_man = fetch_uk_ea_wqa_clock(range(2012, 2025))
    print("UK EA WQA v5 manifest:", json.dumps(uk_man), flush=True)

    for label, df in [
        ("US IV-139 (2021-2024, all)", iv_grabs),
        ("US CONUS-397 (2015-2024, clean)", all_grabs[(all_grabs["status"] == "Accepted") & (all_grabs["activity_type"] == "Sample-Routine") & (all_grabs["media"] == "Water")]),
        ("UK EA WQA (2012-2024, routine/statutory)", uk_grabs[uk_grabs["is_routine_statutory"]]),
    ]:
        if df.empty:
            continue
        visits = df.groupby(["site", "time_utc"], as_index=False).agg(
            do_grab=("do_grab", "median"),
            local_clock_hr=("local_clock_hr", "first"),
            solar_hr=("solar_hr", "first"),
        )
        print(
            f"{label}: {len(visits):,} visits across {visits['site'].nunique():,} sites | "
            f"median local={visits['local_clock_hr'].median():.2f} h (IQR {visits['local_clock_hr'].quantile(0.25):.2f}-{visits['local_clock_hr'].quantile(0.75):.2f}) | "
            f"median solar={visits['solar_hr'].median():.2f} h | "
            f"08-17h={100*visits['local_clock_hr'].between(8, 17).mean():.1f}% | "
            f"<07h={100*(visits['solar_hr'] < 7).mean():.2f}%",
            flush=True,
        )


if __name__ == "__main__":
    main()
