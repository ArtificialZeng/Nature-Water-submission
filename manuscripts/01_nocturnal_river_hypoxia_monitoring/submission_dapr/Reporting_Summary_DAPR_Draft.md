# Reporting Summary Draft — Double-Anonymized Peer Review (DAPR)

> **DOUBLE-ANONYMIZED PEER REVIEW DRAFT NOTICE:** Prepared strictly in accordance with Nature Portfolio Double-Anonymized Peer Review guidelines (all author names and affiliations replaced with `DAPR`). This author-prepared draft accompanies initial submission for editorial and referee convenience; the official publisher-issued 7-page fillable Reporting Summary PDF (`nr-reporting-summary-flat.pdf`) will be completed and submitted upon invitation to peer review.

**Corresponding author(s):** DAPR  
**Last updated by author(s):** 2026-11-28  
**Manuscript Title:** *Equal-budget monitoring protocols for nocturnal river hypoxia across U.S. and English networks* (*Nature Water*, `Analysis`)  
**Peer-Review Mode:** Double-Anonymized Peer Review (`DAPR`)

---

## Reporting Summary Draft (Mirrored Nature Portfolio Checklist Structure)

Nature Portfolio wishes to improve the reproducibility of the work that we publish. This form provides structure for consistency and transparency in reporting. For further information on Nature Portfolio policies, see our Editorial Policies and the Editorial Policy Checklist.

---

## Statistics

*For all statistical analyses, confirm that the following items are present in the figure legend, table legend, main text, or Methods section.*

| n/a | Confirmed | Statistical Reporting Criterion (Nature Portfolio Verbatim Checklist) |
|:---:|:---:|---|
| `[ ]` | `[x]` | **The exact sample size ($n$) for each experimental group/condition, given as a discrete number and unit of measurement:** Explicitly reported across Main Text, Tables 1–3, and Supplementary Tables S1–S12: screened design sample of 139 U.S. USGS continuous stations (87,785 common-support warm-season nights; 406 April-1 ITT site-years = 398 nested $\ge 60\text{ d}$ + 1 partial + 7 dark; 7,669 clean WQP visits across 178 rivers; 747 matched warm-season co-located visit-days across 59 rivers; 403 matched warm-season 2022–2023 visits across 83 prior-matched site-years) and 65 English EA stations (27,635 common-support nights; 133 April-1 ITT site-years = 124 nested $\ge 60\text{ d}$ + 3 partial + 6 dark; 238,848 official EA WQA visits across 11,326 sites; 229 co-located visit-days $\le 0.5\text{ km}$ across 21 stations); plus 90 non-overlapping USGS reaches (51,118 nights, 248 ITT SY), post-design seasons (USGS 2025 Approved: 122 LORO / 133 ITT; USGS 2026 Provisional: 114 LORO / 122 ITT; England 2026: 24 LORO / 25 ITT), and all 22 dual-sonde candidate pairs (6 USGS, 16 UK EA). |
| `[ ]` | `[x]` | **A statement on whether measurements were taken from distinct samples or whether the same sample was measured repeatedly:** Continuous DO telemetry (5–60 min) and agency grab logs are longitudinal repeated measurements within stations and hydrological basins; all primary uncertainty intervals use cluster-robust inference at basin, basin-year, or reach levels rather than treating repeated readings or nights as independent. |
| `[ ]` | `[x]` | **The statistical test(s) used AND whether they are one- or two-sided:** All paired recall-gain and rate-difference contrasts use two-sided Cameron–Miller CR1 linearized cluster-robust $t$-tests with $t(G - 1)$ critical values ($G$ independent clusters: 17 or 16 HUC-2 basins / 51 or 48 basin-years in U.S.; 19 or 15 coarse 1°-grid spatial clusters / 83 basin-years in England; 59 or 51 sites in WQP visit replays; reaches when $G \ge 2$ and calendar days flagged single-reach at Passaic). Episode durations use Kaplan–Meier survival estimators with 400-replicate site-clustered bootstrap 95% CIs and missingness bounds. |
| `[ ]` | `[x]` | **A description of all covariates tested:** Static geographic LOO-region baseline covariates (U.S.: latitude, longitude, elevation, log drainage area; England: latitude, longitude, quadratic/interaction terms) and archived thermal-decoupling covariates (Year × Month fixed effects, $\log Q$, $(\log Q)^2$, USACE NID dam proximity) are fully specified in Methods and Supplementary Table S12. |
| `[ ]` | `[x]` | **A description of any assumptions or corrections, such as tests of normality and adjustment for multiple comparisons:** One single primary operational endpoint was pre-specified (`true contiguous cross-midnight actionable episodes >=2 h <5 mg L⁻¹ detected per 100 standardized paid day-eq`), with secondary endpoints evaluated on the identical denominator. Non-parametric Kaplan–Meier estimators and cluster-robust linearized SEs avoid normality assumptions; every conservative spatial 95% CI spanning zero is explicitly flagged (`†`) in Abstract, Results, Table 3, and Discussion. |
| `[ ]` | `[x]` | **A full description of the statistical parameters including central tendency (e.g. means) or other basic estimates (e.g. regression coefficient) AND variation (e.g. standard deviation) or associated estimates of uncertainty (e.g. confidence intervals):** Point estimates, cluster-robust 95% CIs (both Basin × Year and conservative spatial Basin / 1°-grid), cluster counts $G$, exact two-sided $P$ values, Cohen's $\kappa$, bias, MedAE, MAE, and strictly separated simultaneous point-pair vs. night-level cross-probe LORO false-alarm rates are reported across Main Tables 1–3, Supplementary Tables S1–S12, and JSON receipts. |
| `[ ]` | `[x]` | **For null hypothesis testing, the test statistic (e.g. $F$, $t$, $r$) with confidence intervals, effect sizes, degrees of freedom and $P$ value noted:** Exact effect sizes, 95% CIs, cluster counts $G$ ($\text{df} = G - 1$), Pearson $r$, Cohen's $\kappa$, and exact two-sided $P$ values are reported in text, tables, and JSON receipts. |
| `[x]` | `[ ]` | **For Bayesian analysis, information on the choice of priors and Markov chain Monte Carlo settings:** Not applicable — no Bayesian MCMC models were fitted. |
| `[x]` | `[ ]` | **For hierarchical and complex designs, identification of the appropriate level for tests and full reporting of outcomes:** Cluster-robust inference levels (reach, site, Basin × Year, and conservative HUC-2 / 1°-grid Basin) are explicitly specified for every estimate; no parametric mixed-effects models were fitted. |
| `[ ]` | `[x]` | **Estimates of effect sizes (e.g. Cohen's $d$, Pearson's $r$), indicating how they were calculated:** Recall gains (percentage points), episode-rate differences (ep/100 paid day-eq), reach-coverage gains (percentage points), Pearson $r$, bias (mg L$^{-1}$), MedAE/MAE (mg L$^{-1}$), and Cohen's $\kappa$ are defined in Methods and reported throughout. |

---

## Software and code

*Policy information about availability of computer code*

- **Data collection:** Public REST/OGC/STAC/Hydrology APIs (USGS Water Data STAC, USGS NWIS IV/OGC, U.S. WQP, UK EA Hydrology, UK EA WQA v1.3.1) queried via custom Python 3.12 ingestion scripts documented in Methods and verified by SHA-256 manifests.
- **Data analysis:** Python `3.12.16` in an isolated virtual environment (`uv`) with `numpy==2.5.5`, `pandas==3.1.1`, `pyarrow==26.0.1`, `scipy==1.18.1`, `matplotlib==3.11.2`, `pypdf==7.2.0`, `pymupdf==2.2`, `pytest==9.2.0`, and `ruff==0.17.6`. All custom analysis, ledger reconciliation, figure/table generation, compilation, and automated verification scripts (`scripts/verify_reproducibility_archive.py`, `tests/test_archive_verification.py`) are bundled in `Reproducibility_Archive_Nocturnal_River_Hypoxia_DAPR.zip` (`Reproducibility_Archive_Nocturnal_River_Hypoxia_DAPR/`) for peer review (`ruff check`: 0 errors; `pytest`: 100% pass) and scheduled for permanent Zenodo DOI deposition upon acceptance.

---

## Data

*Policy information about availability of data*

- **All manuscripts must include a data availability statement:** `[x]` Confirmed (see Main Manuscript **Data availability**). All primary and validation data are open-access public government hydrological and water-quality records requiring no restricted-access agreements:
  - USGS Water Data STAC continuous DO: `https://api.waterdata.usgs.gov/stac-files/continuous/`
  - USGS NWIS Instantaneous Values & OGC API: `https://waterservices.usgs.gov/nwis/iv/`, `https://api.waterdata.usgs.gov/ogcapi/v0/`
  - U.S. Water Quality Portal (`resultPhysChem`): `https://www.waterqualitydata.us/`
  - UK Environment Agency Hydrology API: `https://environment.data.gov.uk/hydrology/id/stations`
  - UK EA Water Quality Archive API v1.3.1: `https://environment.data.gov.uk/water-quality/`
- **Companion reviewer archive:** All 16 zero-NaN CSV tables (including `table_full_annual_cost_ledger.csv`), JSON audit receipts, and SHA-256 manifests are packaged in `Reproducibility_Archive_Nocturnal_River_Hypoxia_DAPR.zip` (`Reproducibility_Archive_Nocturnal_River_Hypoxia_DAPR/`) for editorial and referee access upon submission.

---

## Research involving human participants, their data, or biological material

*Policy information about studies with human participants or human data:* `[x]` **n/a** — This study analyzes strictly public environmental river water-quality telemetry and statutory agency grab archives; no human participants, human data, or biological materials were involved.

---

## Field-specific reporting

*Please select the one below that is the best fit for your research. If you are not sure, read the appropriate sections before making your selection.*

- `[ ]` Life sciences
- `[ ]` Behavioural & social sciences
- `[x]` **Ecological, evolutionary & environmental sciences**

---

## Ecological, evolutionary & environmental sciences study design

*All studies must disclose on these points even when the disclosure is negative.*

- **Study description:** Retrospective observational and archival replay analysis comparing equal-budget dissolved-oxygen monitoring protocols across public continuous river telemetry and statutory agency discrete grab monitoring archives in the contiguous United States and England, structured around a decomposed 4 × 2 factorial design (Site Selection × Background Clock), April-1 ITT enrollment, standardized multi-year lifecycle scenarios ($H = 3$ and $5$ yr), unfiltered/physical dual-sonde cross-instrument audits, and a zero-overspend closed-budget annual cost ledger on exact archived crew visit dates.
- **Research sample:** A **screened design sample (139 U.S. and 65 English river stations)** of public free-flowing freshwater continuous DO gauges passing pre-specified hydrological screening (non-tidal, non-dam/tailrace, non-reservoir/lake/canal, specific conductance $\le 5,000\text{ }\mu\text{S cm}^{-1}$, 2-km deduplication in England), paired with 7,669 clean U.S. WQP visits (178 rivers) and 238,848 official English EA WQA visits (11,326 sites), supplemented by 90 non-overlapping free-flowing reaches from the same USGS archive, post-design 2025–2026 telemetry seasons, and all 22 discoverable co-located dual-sonde candidate pairs (6 USGS, 16 UK EA).
- **Sampling strategy:** No arbitrary statistical power cap was imposed; every public free-flowing freshwater continuous DO station meeting pre-specified hydrological and continuity screening rules during the archival retrieval window was retained in the screened design sample (139 U.S. and 65 English river stations). Where smaller cluster counts in England or sparse 9 sonde-year U.S. WQP replays yield wide cluster-robust 95% CIs spanning zero, uncertainty is disclosed prominently rather than claiming universal statistical significance.
- **Data collection:** Secondary retrieval of statutory public agency continuous telemetry and routine discrete water-quality logs via official public APIs; no new field instruments were deployed.
- **Timing and spatial scale:** Warm-season (1 May–31 October) records spanning 2021–2026 across 17 U.S. HUC-2 basins (16 HUC-2 in the 90 non-overlapping reaches) and 2012–2026 across 19 1° latitude–longitude grid clusters in England, standardized to UTC, local mean solar time, and Spencer–Iqbal astronomical sunrise/sunset harmonics.
- **Data exclusions:**
  1. *Pre-specified hydrological screening:* Dams, tailraces, reservoirs, lakes, canals, tidal reaches, and brackish stations (>5,000 $\mu\text{S cm}^{-1}$) were excluded prior to analysis.
  2. *April-1 ITT vs. nested $\ge 60\text{ d}$ complete-case reconciliation:* Primary ITT retains ALL stations active in Year $t-1$ and open on 1 April of Year $t$ (U.S. `406 = 398 >=60d + 1 partial + 7 dark`, excluding 1 multi-year-gap re-entry; England `133 = 124 >=60d + 3 partial + 6 dark`, excluding 3 gap re-entries; Supplementary Table S8).
  3. *Dual-sonde exclusion funnel (explicit pre-specified vs. outcome-dependent disclosure):* All 22 pairs are tabulated in Supplementary Table S4; metrics are reported across Tier 1 (Unfiltered: 6 USGS, 16 UK EA), Tier 2 (Pre-specified hydraulic metadata only: 2 USGS, 7 UK EA), and Tier 3 (Outcome-filtered sensitivity, explicitly flagged outcome-dependent; Supplementary Table S5).
  4. *Archived visit-date closed-budget pool:* Primary 2022–2023 U.S. WQP closed-budget replay requires $\ge 1$ prior-year matched WQP record (`2022`: 48 with prior enrolled, 4 without prior excluded; `2023`: 35 with prior enrolled, 2 without prior excluded; Methods & Supplementary Table S6).
- **Reproducibility:** All historical protocol evaluations are strictly framed as retrospective replays frozen on historical observation windows ($\le 31\text{ October}$ of Year $t-1$). Public archives store observation dates and final states (`A`/`P`) rather than historical approval release timestamps; 2026 USGS provisional (`P`) telemetry directly audits unapproved data. Single-reach limits (Passaic for U.S. 4–6 mg L$^{-1}$ dual-sonde pairs) and England coarse-cluster uncertainty are disclosed prominently. Full deterministic scripts (`RNG_SEED = 20261128`), ledgers, and `pytest` checks are bundled in `Reproducibility_Archive_Nocturnal_River_Hypoxia_DAPR.zip` (`Reproducibility_Archive_Nocturnal_River_Hypoxia_DAPR/`).
- **Randomization:** Monte Carlo draws (50 ranking draws of virtual 12-visit histories; 500 Year-$t$ schedule draws; 200/400 without-replacement draws in closed-budget visit replays) use fixed pseudo-random seeds with common random numbers across paired protocols. Random 20% sonde placement serves strictly as a transparent uninformative benchmark (not a theoretical floor of all policies).
- **Blinding:** Not applicable — retrospective secondary analysis of public archival datasets with observation-window cutoffs and budget invariants enforced programmatically in code.
- **Did the study involve field work?** `[ ]` **Yes** / `[x]` **No** *(Field conditions, Location, Access & import/export, and Disturbance are not applicable; no new field sampling, specimen collection, or permits were required).*

---

## Reporting for specific materials, systems and methods

*We require information from authors about some types of materials, experimental systems and methods used in many studies. Here, indicate whether each material, system or method listed is relevant to your study.*

| Materials & experimental systems | n/a | Involved in the study | Methods | n/a | Involved in the study |
|---|:---:|:---:|---|:---:|:---:|
| Antibodies | `[x]` | `[ ]` | ChIP-seq | `[x]` | `[ ]` |
| Eukaryotic cell lines | `[x]` | `[ ]` | Flow cytometry | `[x]` | `[ ]` |
| Palaeontology and archaeology | `[x]` | `[ ]` | MRI-based neuroimaging | `[x]` | `[ ]` |
| Animals and other organisms | `[x]` | `[ ]` | | | |
| Clinical data | `[x]` | `[ ]` | | | |
| Dual use research of concern | `[x]` | `[ ]` | | | |
| Plants | `[x]` | `[ ]` | | | |

---

## AI-Assisted Tools & Verification Declaration

AI-assisted coding, statistical engineering, and editorial tools assisted with Python pipeline development, automated `pytest` / `ruff` verification, closed-budget accounting checks, and structured document drafting. Automated checks confirm arithmetic budget closure (`paid <= B_t`, `atol = 1e-6`), zero-NaN tables, unique SI numbering, exact Table S9/S10 reconciliation, and SHA-256 archive integrity; final manual inspection, verification of all scientific claims, and submission approval remain the responsibility of the authors.

