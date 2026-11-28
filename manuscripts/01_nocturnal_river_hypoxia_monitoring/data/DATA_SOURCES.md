# Public Open-Access Data Sources

Raw continuous telemetry and agency grab caches (~367 MB of `.parquet` files) are omitted from Git version control to keep repository clones lightweight. Every raw dataset is openly accessible without registration or restricted-access agreements via the official public government APIs below and is fetched reproducibly by the Python ingestion scripts in `pipeline_src/stage1_ingestion_and_loro/` and `pipeline_src/stage2_factorial_itt_external/`:

1. **USGS Water Data STAC Continuous DO (`parameter_code == "00300"`):** `https://api.waterdata.usgs.gov/stac-files/continuous/`
2. **USGS NWIS Instantaneous Values & OGC API:** `https://waterservices.usgs.gov/nwis/iv/` · `https://api.waterdata.usgs.gov/ogcapi/v0/`
3. **U.S. Water Quality Portal (`resultPhysChem`):** `https://www.waterqualitydata.us/`
4. **UK Environment Agency Hydrology API:** `https://environment.data.gov.uk/hydrology/id/stations`
5. **UK EA Water Quality Archive API v1.3.1:** `https://environment.data.gov.uk/water-quality/`
6. **USACE National Inventory of Dams (NID, SI archival screening):** `https://nid.sec.usace.army.mil/`

All 16 processed zero-NaN analysis tables (including the complete 450-row closed-budget annual cost ledger) are committed directly in [`../tables/`](../tables/) and verified offline via [`../submission_dapr/Reproducibility_Archive_Nocturnal_River_Hypoxia_DAPR.zip`](../submission_dapr/Reproducibility_Archive_Nocturnal_River_Hypoxia_DAPR.zip).
