"""Probe 100% open, zero-auth public sources for:
1. USGS OGC API / NWIS nationwide dual co-located 00300 river DO sensors + held-out unseen USGS river stations.
2. UK EA Hydrology API pairs of independent continuous DO stations within <=1 km on the same river.
3. Independent third country/network open continuous DO APIs:
   - Flanders VMM KiWIS API (download.waterinfo.be)
   - Netherlands Rijkswaterstaat WaterWebservices DDL (waterwebservices.rijkswaterstaat.nl)
   - Germany Pegelonline / Baden-Wuerttemberg / Bavaria / France Hub'Eau
   - Public EDI Data Portal (pasta.lternet.edu) open dual-sensor or stream DO datasets (no auth!)
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import requests

UA = {"User-Agent": "AcademicResearch-NatureWater-v6/1.0 (hydrology-analysis)"}
V5_DIR = Path(r"D:\AI_Science\antigravity\d4_boost_nocturnal_river_hypoxia_20261125")


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2.0 * 6371.0 * math.asin(min(1.0, math.sqrt(a)))


def probe_usgs_dual_and_heldout() -> None:
    print("=== 1. USGS OGC API: Dual 00300 & Nationwide Continuous DO ===")
    # Query USGS Water Data OGC API for time-series-metadata with parameter_code=00300 & computation_identifier=Instantaneous
    url = "https://api.waterdata.usgs.gov/ogcapi/v0/collections/time-series-metadata/items"
    params = {"parameter_code": "00300", "computation_identifier": "Instantaneous", "limit": 5000, "f": "json"}
    try:
        r = requests.get(url, params=params, headers=UA, timeout=30)
        print("OGC time-series-metadata HTTP:", r.status_code)
        if r.status_code == 200:
            feats = r.json().get("features", [])
            print("Total 00300 Instantaneous time series:", len(feats))
            by_loc: dict[str, list[dict]] = {}
            for ft in feats:
                p = ft.get("properties", {})
                loc = p.get("monitoring_location_id", "")
                end = str(p.get("end") or "")
                begin = str(p.get("begin") or "")
                if end >= "2023-05-01" and begin <= "2024-05-01":
                    by_loc.setdefault(loc, []).append(
                        {
                            "id": ft.get("id"),
                            "subloc": p.get("sublocation_identifier"),
                            "begin": begin[:10],
                            "end": end[:10],
                            "statistic": p.get("statistic_id"),
                            "unit": p.get("unit_of_measure"),
                        }
                    )
            dual = {k: v for k, v in by_loc.items() if len(v) >= 2}
            print(f"Active 2023-2024+ unique locations: {len(by_loc)} | DUAL/MULTI 00300 locations: {len(dual)}")
            for k, v in list(dual.items())[:15]:
                print("  DUAL:", k, v)
        else:
            print("  Body:", r.text[:300])
    except (requests.RequestException, ValueError, KeyError) as e:
        print("  OGC error:", e)


def probe_uk_ea_close_pairs() -> None:
    print("\n=== 2. UK EA Hydrology: Close (<1.5 km) Independent Continuous DO Station Pairs ===")
    js = json.loads((V5_DIR / "data" / "raw_uk_ea" / "uk_ea_do_stations.json").read_text(encoding="utf-8"))
    pts = []
    for it in js.get("items", []):
        lat, lon = it.get("lat"), it.get("long")
        if lat is None or lon is None:
            continue
        do_ids = [str(m.get("@id", "")).split("/")[-1] for m in it.get("measures", []) if str(m.get("@id", "")).endswith("-do-i-subdaily-mgL")]
        if not do_ids:
            continue
        pts.append(
            {
                "notation": str(it.get("notation", "")),
                "label": str(it.get("label", "")),
                "lat": float(lat),
                "lon": float(lon),
                "opened": str(it.get("dateOpened") or "")[:10],
                "closed": str(it.get("dateClosed") or "2026-12-31")[:10],
                "do_ids": do_ids,
            }
        )
    multi_same = [p for p in pts if len(p["do_ids"]) >= 2]
    print(f"Total UK DO stations: {len(pts)} | Same-station >=2 DO measures: {len(multi_same)}")
    pairs = []
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            d = haversine_km(pts[i]["lat"], pts[i]["lon"], pts[j]["lat"], pts[j]["lon"])
            if d <= 1.0:
                ov_start = max(pts[i]["opened"], pts[j]["opened"])
                ov_end = min(pts[i]["closed"], pts[j]["closed"])
                if ov_start < ov_end:
                    pairs.append((round(d, 3), pts[i]["notation"], pts[i]["label"], pts[j]["notation"], pts[j]["label"], ov_start, ov_end))
    pairs.sort()
    print(f"UK EA station pairs <= 1.0 km with overlapping operation: {len(pairs)}")
    for p in pairs[:15]:
        print(" ", p)


def probe_flanders_waterinfo() -> None:
    print("\n=== 3. Flanders VMM waterinfo.be KiWIS Open API ===")
    url = "https://download.waterinfo.be/tsmdownload/KiWIS/KiWIS"
    for ds in (1, 2, 4):
        params = {
            "service": "kisters",
            "type": "queryServices",
            "request": "getTimeseriesList",
            "datasource": str(ds),
            "format": "json",
            "stationparameter_name": "*O2*",
            "returnfields": "station_no,station_name,station_latitude,station_longitude,ts_id,ts_name,stationparameter_name,parametertype_name,coverage",
        }
        try:
            r = requests.get(url, params=params, headers=UA, timeout=20)
            print(f"  KiWIS ds={ds} (*O2*): HTTP {r.status_code}, len={len(r.text)}, head={r.text[:260]}")
        except (requests.RequestException, ValueError, KeyError) as e:
            print(f"  KiWIS ds={ds} err:", e)
    # Also try parametertype_name=*zuurstof* or getParameterList
    try:
        r = requests.get(
            url,
            params={
                "service": "kisters",
                "type": "queryServices",
                "request": "getParameterList",
                "datasource": "1",
                "format": "json",
            },
            headers=UA,
            timeout=20,
        )
        print("  KiWIS ds=1 params:", r.status_code, r.text[:400])
    except (requests.RequestException, ValueError, KeyError) as e:
        print("  KiWIS params err:", e)


def probe_rws_netherlands() -> None:
    print("\n=== 4. Netherlands Rijkswaterstaat WaterWebservices DDL ===")
    url = "https://waterwebservices.rijkswaterstaat.nl/METADATASERVICES_DBO/OphalenCatalogus"
    payload = {"CatalogusFilter": {"Compartimenten": True, "Grootheden": True, "Parameters": True}}
    try:
        r = requests.post(url, json=payload, headers=UA, timeout=30)
        print("  RWS Catalogus HTTP:", r.status_code, "len:", len(r.text))
        if r.status_code == 200:
            js = r.json()
            locs = js.get("LocatieLijst", [])
            aq = js.get("AquoMetadataLijst", [])
            o2_meta = [m for m in aq if "O2" in json.dumps(m) or "zuurstof" in json.dumps(m).lower()]
            print(f"  RWS locations={len(locs)}, AquoMetadata={len(aq)}, O2_meta={len(o2_meta)}")
            for m in o2_meta[:5]:
                print("   ", m.get("Grootheid"), m.get("Parameter"), m.get("Eenheid"), m.get("Compartiment"))
    except (requests.RequestException, ValueError, KeyError) as e:
        print("  RWS err:", e)


def probe_edi_open_stream_do() -> None:
    print("\n=== 5. Environmental Data Initiative (EDI) Open Stream DO Datasets ===")
    # Search EDI PASTA public Solr API (100% open, zero auth!)
    url = "https://pasta.lternet.edu/package/search/eml"
    params = {
        "q": '"dissolved oxygen" AND (stream OR river) AND (continuous OR sensor OR sonde OR 15-min OR high-frequency)',
        "fl": "packageid,title,begindate,enddate,scope",
        "rows": 20,
        "defType": "edismax",
    }
    try:
        r = requests.get(url, params=params, headers=UA, timeout=20)
        print("  EDI Solr HTTP:", r.status_code, "len:", len(r.text))
        if r.status_code == 200:
            import xml.etree.ElementTree as ET

            root = ET.fromstring(r.text)
            for doc in root.findall(".//document")[:12]:
                pid = doc.findtext("packageid", "")
                tit = doc.findtext("title", "")[:90]
                b = doc.findtext("begindate", "")
                e = doc.findtext("enddate", "")
                print(f"   {pid} ({b}..{e}): {tit}")
    except (requests.RequestException, ValueError, KeyError) as e:
        print("  EDI err:", e)


if __name__ == "__main__":
    probe_usgs_dual_and_heldout()
    probe_uk_ea_close_pairs()
    probe_flanders_waterinfo()
    probe_rws_netherlands()
    probe_edi_open_stream_do()
