# Project Handoff: AI-Based Renewable Energy Awareness Platform

**Course:** AI252TA, Machine Learning Operations (Semester V, Tutorials 2026-27), Dept. of AI and ML, RV College of Engineering
**Team:** group of 4 (Team No. and member names still to be filled in)
**Handoff written:** 9 Oct 2026
**Current stage:** Preparing for the Phase 1 review (Development and Reproducibility), starting with dataset approval

This document records everything decided and discussed so far, what is verified versus assumed, and what to do next. Items marked **[UNVERIFIED]** come from memory or inference and must be checked before they go into any submission.

---

## 1. Assignment requirements

### 1.1 Course rules (from the circular)
- Groups of 4 pick a topic, select appropriate MLOps tools, and demonstrate the **complete MLOps lifecycle**: data exploration and feature engineering, experimentation and evaluation, versioning and reproducibility, QA/testing, model risk and security, model registry, containerization, CI/CD, deployment, monitoring/logging, drift detection, feedback/retraining, governance.
- Hybrid tool use is allowed.

### 1.2 Phases

| Phase | Scope |
|---|---|
| **1: Development and Reproducibility** | Dataset acquisition/approval, data exploration, feature engineering, baseline models, Git repo, DVC dataset versioning, MLflow experiment tracking, initial model evaluation |
| **2: Productionization and Deployment** | PyTest model testing, model-risk/quality checks, MLflow model registry, FastAPI inference service, Docker, GitHub Actions CI/CD, deployment |
| **3: Monitoring, Feedback and Governance** | Evidently drift monitoring, Python logging, Prometheus/Grafana or Power BI, simulated production data, drift/degradation experiment, retraining trigger, model comparison, model card, final report and demo |

### 1.3 Expected outcomes
Versioned dataset in DVC; experiment history and registered model; automated tests; Dockerized inference API; GitHub Actions workflow; deployed prediction service; monitoring dashboard; deliberately introduced drift scenario; drift detection and retraining evidence; model card and limitations report.

### 1.4 Evaluation rubric (50 marks, reduced to 20 for internal evaluation)

| Criterion | CO | Marks |
|---|---|---|
| Identification of problem and ML model | CO1 | 5 |
| Design, development and evaluation of ML model | CO2 | 10 |
| Selection and usage of appropriate MLOps tools | CO3 | 15 |
| Presentation and reporting | CO4 | 10 |
| Testing, evaluation and validation | CO5 | 10 |

### 1.5 Class-board submission format (photographed in class)
Team No, Team Members, Project Title, Objectives, **Risk Identification (4 risks)**, Risk Matrix and Score, Risk Mitigation, Risk Matrix and Score (after MLOps).

### 1.6 Reference material
A senior team's deck (Team 11, sentiment analysis) was shared. It uses DVC pipelines (preprocess, featurize, train, stage, promote), MLflow with champion/challenger registry aliases, Docker, Render/AWS SageMaker, Evidently, Prometheus/Grafana, GitHub Actions. Senior's advice worth following: pin all package versions, keep a clean commit history, maintain `.gitignore`/`.dockerignore`, never push files over 100 MB, write your own README/journey notes, use pydantic/pathlib/loguru, run things offline where possible, and **focus on learning the tools rather than chasing model metrics**.

---

## 2. Project concept (current agreed version)

### 2.1 What the platform does
A web platform that gives households a realistic, region-specific picture of what solar or wind could do for them, instead of generic awareness content. The user supplies location, bill and roof or land area. The platform estimates generation, savings, payback and carbon offset, recommends the most suitable source, and shows awareness tips and next steps.

### 2.2 Awareness journey
Learn (explainers) → Personalize (estimator) → Decide (recommender with reasons) → Act (next steps, subsidies).

### 2.3 Models

| Model | Question | Input | Output |
|---|---|---|---|
| **M1: Generation estimator** (regression) | How much do solar/wind produce under given weather? | Weather (irradiance, temperature, wind, cloud) and calendar features | Generation as **capacity factor** |
| **M2: Feasibility recommender** (classification) | Which source suits this user? | M1 output, roof area, bill, location | Ranked options with reasons |

### 2.4 Scope decisions

| Item | Decision |
|---|---|
| Solar PV and wind | Core, with ML predictions |
| Hydropower | **Awareness content only**, no model. Reasons: depends on reservoir management and catchment rainfall, not same-day weather; households can't install it; data not checked |
| Solar water heating, biogas | Dropped from core (thin public data; synthetic data not acceptable). Can appear as awareness tips |
| Myth detector (text classifier) | Dropped (needs a labeled claims dataset that is hard to source) |
| Pilot state | **Karnataka**, then extend to 3 to 4 states with different climates (e.g. Rajasthan, Gujarat, Tamil Nadu) |
| Front end | Small Streamlit app calling a FastAPI service |
| 2D/3D rendering | Wanted if feasible. Plan for Phase 2 or 3, not Phase 1. Cheap options: Plotly/Folium 2D India map of predicted generation, pydeck/Plotly 3D irradiance view |

### 2.5 "Impressive but easy" upgrades agreed
Prediction ranges (quantile or residual-based), SHAP explainability, baseline-vs-ML comparison in MLflow, champion-challenger retraining, what-if sliders in the UI, data-validation gate, impact framing (carbon offset in tree-equivalents).

### 2.6 Title
Recommended: **SolarWind Advisor: A Drift-Aware, Explainable AI Platform for Renewable Energy Awareness**. Alternatives: GreenPath AI; EnergyLens; RenewAware; or the formal "AI-Based Renewable Energy Awareness Platform with Automated Drift Detection and Retraining". Final choice not yet confirmed by the team.

### 2.7 Household conversion (how state-level data becomes household estimates)
1. Daily capacity factor (CF) = state generation (kWh) / (installed capacity kW x 24 h). Solar CF is typically around 0.15 to 0.25; a value above about 0.3 signals a units or capacity error.
2. M1 predicts CF from weather.
3. Household kWh/day = system kW x 24 x CF x derate.
4. Savings = kWh x state tariff; payback = system cost / yearly savings. Tariff and cost must come from published sources (state regulator orders, MNRE benchmarks), not invented.

Adjustments and caveats: state numbers are dominated by large parks (tracking, optimized tilt), include curtailment and outages, and ignore rooftop shading and orientation. Show a range, not a point value. **Wind is weak for households** (state turbines are large and tall); present household wind as indicative only, or restrict the household estimator to solar. A rule of thumb of about 4 kWh/day per kW of rooftop solar in much of India is a sanity check **[UNVERIFIED, confirm against MNRE or a state agency]**.

---

## 3. Risk analysis (deliverable text, final version)

### 3.1 Scoring method
Risk Score = Likelihood (L) x Impact (I), each 1 to 5. Levels: 1 to 4 Low, 5 to 9 Medium, 10 to 14 High, 15 to 25 Critical.

| Rating | Likelihood | Impact |
|---|---|---|
| 1 | Rare | Negligible |
| 2 | Unlikely | Minor |
| 3 | Possible | Moderate |
| 4 | Likely | Major |
| 5 | Almost certain | Severe |

### 3.2 Risks, scores before MLOps

| ID | Risk | L | I | Score | Level |
|---|---|---|---|---|---|
| R1 | Seasonal and tariff drift degrades estimates silently | 4 | 5 | 20 | Critical |
| R2 | Irreproducible data and experiments (overwritten or unlogged data) | 4 | 4 | 16 | Critical |
| R3 | Misleading estimates (overstated savings, out-of-region predictions) | 3 | 5 | 15 | Critical |
| R4 | Deployment and serving failure (manual deploys, environment mismatch, weather-API downtime) | 4 | 3 | 12 | High |

Average 15.75.

### 3.3 Mitigation

| ID | Mitigation | Tools |
|---|---|---|
| R1 | Compare weather and tariff distributions to a training baseline; covariate-shift simulation (train Jan to Sep, test on shifted-season data); drift breach triggers retraining; challenger promoted only if it beats the champion | Evidently, MLflow |
| R2 | Version every data snapshot with DVC linked to Git commits; each MLflow run logs data version, params, metrics; schema checks before training | Git, DVC, MLflow |
| R3 | Tests for physical limits (no negative output, within capacity), per-region error thresholds, recommender sanity cases; prediction ranges and SHAP; gated registry promotion; model card with regional bounds | PyTest, MLflow Registry, SHAP, model card |
| R4 | Containerized API, pydantic input validation, cached last-valid weather fallback, CI/CD on every push, latency/error alerts | FastAPI, Docker, GitHub Actions, Prometheus/Grafana |

### 3.4 Scores after MLOps

| ID | L | I | Score | Level |
|---|---|---|---|---|
| R1 | 2 | 4 | 8 | Medium |
| R2 | 1 | 4 | 4 | Low |
| R3 | 2 | 4 | 8 | Medium |
| R4 | 2 | 3 | 6 | Medium |

Average 6.5, a reduction of about 59% (15.75 to 6.5). Critical risks go from 3 to 0. Rationale: MLOps mainly reduces likelihood (automation, versioning, monitoring) and reduces impact only where early detection or documented limits cap the damage. Residual risk remains.

### 3.5 Objectives (2 generic + 3 project-specific)
**Generic**
1. Implement the complete MLOps lifecycle from data versioning and experiment tracking through testing, containerized CI/CD deployment, monitoring, drift detection and retraining, using Git, DVC, MLflow, PyTest, Docker, GitHub Actions and Evidently.
2. Ensure reproducibility, reliability and governance through versioned artifacts, automated quality gates, a model registry and a model card.

**Project-specific**
3. Develop an ML estimator that predicts solar and wind generation for a household's location and setup with prediction ranges, and demonstrate its value over a physics-formula baseline.
4. Build a feasibility recommender that ranks the best renewable source per user, and present results with SHAP-based explanations and awareness tips through a Streamlit interface.
5. Simulate a seasonal covariate-shift and tariff-change scenario, detect it with Evidently, and retrain using a champion-challenger comparison so a new model is promoted only if it outperforms the current one.

---

## 4. Data decisions

### 4.1 Dataset roles

| Role | Dataset | Status |
|---|---|---|
| **Target** (what the model predicts) | CEA Daily Renewable Generation Report, state-wise solar and wind | Primary. Real, measured, official |
| **Features** | NASA POWER daily weather | Primary. Satellite/model-derived (state this in the model card) |
| **Fallback** | Grid-India hourly all-India demand, solar and wind (Mendeley Data, DOI 10.17632/y58jknpgs8) | Backup if CEA data proves unusable |
| **Cross-validation** | Grid-India daily PSP reports (regional solar/wind totals) | Planned sanity check |
| **Needed but not yet sourced** | State-wise installed capacity over time (CEA/MNRE); state tariffs (state regulator, e.g. KERC) | Open |

Generic Kaggle datasets and synthetic data were explicitly ruled out.

### 4.2 CEA daily renewable generation
- **Portal:** gen-re.cea.gov.in, "Daily Renewable Generation Report". One report per day, each with a PDF and an Excel download. Screenshot showed reports up to 04-10-2026.
- **Coverage on the portal:** only **2024 to 2026** (reported by the team). Longer history is an open problem (section 7).
- **PDF link pattern (confirmed from two real links):**
  `https://gen-re.cea.gov.in/public/uploads/dailyReport/pdf/Report-YYYY-MM-DD.pdf`
- **Excel link pattern:** not yet captured. Copy the link from an Excel download icon. Excel is easier to parse than PDF.
- **India Data Portal copy** (compiled from CEA): fields `id, date, state_name, state_code, wind energy, solar energy, total renewable energy`; daily, state-level; Open Data Commons Attribution License; last updated about April 2025 (retrieval 2 May 2025). The page I found was a development instance (`ckandev`), so use the main site's version if available. A companion "State Control" resource covers only state-controlled stations. A park-level ISGS solar dataset also exists with daily actual generation and capacity; whether Pavagada is covered is unknown.
- **Not yet confirmed:** units (probably MU, million units), actual date range of the portal copy, whether the layout changed between years, number of missing days.

### 4.3 NASA POWER
- Public REST API, no authentication, daily and hourly, hourly data from 2001. Solar values are inferred from satellite observations through radiative-transfer models. Latency is about 2 to 3 days for meteorological parameters and 5 to 7 days for solar parameters.
- **Observed file format** (sample downloaded at 14.25, 77.28, 2022 to 2024):
  - Header block (rows 1 to 12) between `-BEGIN HEADER-` and `-END HEADER-`, then columns `YEAR, MO, DY, ALLSKY_SFC_SW_DWN, T2M, WS10M, WS50M`.
  - Missing values coded **-999**. Dates in LST (local solar time).
  - Units: irradiance kWh/m2/day (CERES SYN1deg, 1-degree grid), temperature in C and winds in m/s (MERRA-2, 0.5 x 0.625 degree grid, about 50 to 60 km).
  - 3 years = 1,096 rows (2024 is a leap year).
- **Grid-cell warning:** points a few tens of km apart can fall in the same cell and return identical values. Choose sites in different districts.
- **Candidate extra parameters** [UNVERIFIED names, check the POWER parameter list]: clear-sky irradiance (for a clearness index), cloud amount, precipitation, humidity.
- **Wind shear feature:** alpha = ln(WS50M / WS10M) / ln(5), for extrapolating to hub height.
- Loader (splits on the header marker, replaces -999, builds a date column):

```python
import pandas as pd, io
raw = open("nasa_point.csv").read()
body = raw.split("-END HEADER-")[1]
df = pd.read_csv(io.StringIO(body))
df = df.replace(-999, pd.NA)
df["date"] = pd.to_datetime(
    df.rename(columns={"YEAR": "year", "MO": "month", "DY": "day"})[["year", "month", "day"]]
)
```

### 4.4 Site selection and download links
Sites go in `sites.csv` (`state, source_type, site_name, lat, lon, weight`). The download script loops over it, so adding a state means adding rows. State weather = capacity-weighted average of the points (equal weights if capacity shares are unknown, stated as a simplification). Choose 2 to 3 well-separated clusters per source type.

Points collected so far (all need confirmation on a map):

| Point | Coordinates | Notes |
|---|---|---|
| First test point | 14.25, 77.28 | Pavagada area (solar) |
| Solar site 1 | 14.0145, 77.3647 | Presumed Pavagada. About 28 km from the first point, likely the same NASA grid cell |
| Third point | 14.2470, 77.4170 | Still Pavagada area (about 15 to 26 km from the others). **Not a wind site**; probably duplicates the earlier files |
| Wind site 1 | 14.2396, 76.4521 | Matches the Chitradurga wind belt; about 100 km west, so a different grid cell |

Still needed: a second wind cluster (Gadag or similar) and a second solar cluster far from Pavagada (Raichur, Koppal, Kalaburagi).

NASA URL template (change coordinates and dates; use the same date range for every site):
```
https://power.larc.nasa.gov/api/temporal/daily/point?start=20200101&end=20260930&latitude=LAT&longitude=LON&community=re&parameters=ALLSKY_SFC_SW_DWN,T2M,WS10M,WS50M&format=csv
```
Suggested range: 2020-01-01 to 2026-09-30 for every site (about 19,700 rows for 8 sites, a few MB). Train on the dates that overlap CEA data; keep weather-only rows after that as production-like data for the Phase 3 drift experiment. A 2024 to 2026 range gives 1,004 rows per site (366 + 365 + 273).

### 4.5 Grid-India data
- **Daily PSP report** (PDF, archived by financial year and month): Section A gives regional and all-India solar, wind and hydro generation in MU for NR, WR, SR, ER, NER. Section C (states) covers demand and energy met only, **no state-level solar or wind**. Sample for 06-Oct-2026: Southern Region solar 166.76 MU, wind 39 MU; all-India solar 713 MU, wind 179 MU; regional values sum to the totals (usable as an automatic check).
- Gotchas: "Date of Reporting" is the report date but the data is for the **previous day**; wind in ER/NER is shown as "-" not 0; figures are gross; solar from regional centres for ISTS-connected plants and state centres for embedded solar, with limited visibility of embedded solar (likely undercounting small plants). Layout may differ across years.
- **Mendeley hourly dataset:** v1 covers Sept 2021 to Dec 2023. v2 is titled Sept 2021 to **June 2025** (published 15 Sep 2025) but the page text still describes the older range, so verify the actual end date from the files. Provided by NERLDC, Grid-India, compiled by IIT Guwahati researchers. Licence not confirmed (**[UNVERIFIED]**, read the licence field on the page). National only.
- Reliability: authoritative at national level, undercounts embedded solar, researcher-processed copy. Validation checks: midday peak and near-zero night solar, plausible seasonal pattern, missing hours and spikes, spot-check three days against the PSP report, confirm units and IST.

### 4.6 Scripts drafted (all **untested** against live sites)
- **CEA downloader:** loops over dates, requests the PDF pattern above, sleeps 1 s between requests, skips files already present, records failures. Test on one week first (e.g. 28 Sep to 4 Oct 2026). If requests are blocked, add a browser `User-Agent` header or increase the sleep.
- **PDF parser sketch** using `pdfplumber` to extract the Wind Gen and Solar Gen rows for NR, WR, SR, ER, NER, TOTAL.
- **CEA report parsing:** not written. Layout of the daily CEA report has not been inspected yet; send a screenshot or open two files from different years first.
- **Household conversion helper:** `household_kwh_per_day(system_kw, cf, derate=1.0) = system_kw * 24 * cf * derate`.

Where to run: on a personal laptop (not Colab, since some Indian government sites block foreign traffic): install Python and VS Code, create a project folder, save the script, `pip install requests`, run it.

---

## 5. Phase 1 technical plan

### 5.1 Order of work
1. Fix one Python version for all four laptops and one environment tool.
2. Create the GitHub repo with `.gitignore`, `.dockerignore`, folder structure (`data/`, `src/`, `notebooks/`, `tests/`) and README.
3. Write download scripts (CEA, NASA) and commit them.
4. `dvc init`; track `data/raw` and `data/processed`; set a shared remote (Google Drive or DagsHub). Never push data to Git.
5. Explore and clean in a notebook: missing days, units, outliers, capacity growth.
6. Build a DVC pipeline: preprocess, featurize, train.
7. Run baselines then ML models, each logged as an MLflow run (SQLite backend, not the default file store).
8. Evaluate and write a comparison table for the presentation.

### 5.2 Modeling plan
- **Split:** time-based (e.g. train 2024 to 2025, test 2026), never random.
- **Baselines:** persistence (yesterday), day-of-year average, linear irradiance model. Then Ridge, Random Forest, Gradient Boosting.
- **Features:** lags, rolling means, cyclical month and day of year, irradiance x temperature, wind shear, clearness index, capacity trend.
- **Metrics:** MAE, RMSE, R2, and MAE as a share of mean generation.
- **MLflow logs:** data version, features, params, metrics, predicted-vs-actual plots.
- **Why ML over a formula:** the target is real aggregated output affected by clouds, outages and curtailment; the formula is the baseline ML must beat.
- With only about 2.7 years of state data, **pool several states** (add state as a feature) to get roughly 8,000 to 10,000 rows, rather than relying on more years.

### 5.3 Tools and compatibility
- Python 3.12 (the senior team used 3.12.3). DVC supports Python 3.9 to 3.14. MLflow was at 3.15.2 as of Aug 2026. Pin exact versions from `pip freeze` on a working machine; check Evidently's version-specific API and copy examples only from the matching docs.
- Compatibility checks: same pinned `requirements.txt` on all four machines, run `pip check`, run a smoke-test script (import all tools, `dvc init`, log a dummy MLflow run, start a FastAPI hello endpoint, build a tiny Docker image), confirm OS/RAM/disk, enable WSL2 for Docker Desktop on Windows, run the same smoke test in GitHub Actions on Ubuntu.

---

## 6. Documents produced

### 6.1 Dataset approval request (content finalized, needs fields filled)
Sections: purpose; project in brief; datasets at a glance (A: CEA generation, B: NASA POWER, C: Grid-India hourly fallback); detailed descriptions of A, B, C; how the datasets work together (join on date and state via site coordinates); variables (target, weather, calendar, engineered); quality and limitations; governance, ethics and citation; reproducibility plan; Phase 1 evaluation plan; request and faculty sign-off block.

**Updates still to make to the approval doc**
- Dataset A source line: "CEA Daily Renewable Generation Report, CEA RE Generation Portal (gen-re.cea.gov.in), one report per day". Keep the India Data Portal copy as a convenience mirror.
- Coverage: 2024 to 2026 for CEA; NASA range matching what is downloaded; weather beyond the CEA period held for monitoring and drift experiments.
- Dataset C: use the Mendeley v2 range, subject to checking the real end date and licence.
- Add Grid-India PSP reports as a validation source.
- Add the pooling plan (several states) and note that installed capacity data will be added.
- Fill all bracketed fields (date range, units, row counts, file sizes) from real downloads. **Do not submit these fields until read from the files.**

### 6.2 Other deliverable text already written
Risk identification, scoring, mitigation and post-MLOps tables (section 3), objectives (section 3.5), title options (section 2.6), and a mentor Q&A cheat-sheet (section 8).

---

## 7. Open issues and risks to the plan

| # | Issue | Why it matters | Suggested action |
|---|---|---|---|
| 1 | **CEA history is only 2024 to 2026** | About 2.7 years of state data is thin for training plus a time-based test | Pool states; use Mendeley v2 (national, 2021 to 2025) for pipeline development; optionally send a formal request to CEA for older data (can take weeks) |
| 2 | **CEA report layout not inspected** | Parser cannot be written without it | Open one PDF and one Excel from different years; capture the Excel link pattern |
| 3 | **Installed capacity data not sourced** | Needed for capacity factor | Find state-wise installed capacity over time from CEA or MNRE; confirm update frequency |
| 4 | **Tariff data not sourced** | R1/R2 and the savings calculation mention tariffs | Add a small versioned state tariff table from regulator orders, or drop tariffs from the risks |
| 5 | **Household vs state granularity** | Objective 3 says "household" but target is state-level | Reword Objective 3 around capacity factor (see below); state the limitation in the model card |
| 6 | **NASA latency** | Weather is not real-time | Serve typical-year or recent-average weather; update the R4 fallback to "cached climatology" |
| 7 | **Unverified claims** | See list below | Check before submitting |
| 8 | **Time pressure** | Limited time before the review | Priority order in section 9 |

**Suggested rewording of Objective 3:** "Develop an ML model that predicts state-level solar and wind generation (as capacity factor) from weather features, and converts it into household estimates with prediction ranges, benchmarked against a physics-formula baseline."

**Unverified items (do not state as fact):** CEA file units, date range and missing days; Mendeley licence and true end date; exact NASA parameter names beyond the four used; Pavagada, Chitradurga and Gadag coordinates (check on a map); Chitradurga/Gadag longitudes recalled from memory; the 4 kWh/day/kW rule of thumb; whether the ISGS park dataset covers Pavagada; whether Grid-India reports expose state-level solar and wind anywhere other than the regional table; how often Grid-India figures are revised.

---

## 8. Mentor Q&A preparation

**30-second pitch:** "Our platform predicts how much solar and wind energy a region produces so we can give households a realistic estimate. We use two kinds of data. The first is real generation figures from the Central Electricity Authority, per state per day, which is what the model learns to predict. The second is weather from NASA POWER: sunlight, temperature, wind. The model learns which weather leads to how much generation. Both are free official sources, not synthetic or generic Kaggle data. We have a backup hourly dataset from Grid-India if the CEA data has gaps."

**Glossary:** target (what we predict); features (inputs); baseline (simple method ML must beat); time-based split (train on earlier dates, test on later); MAE/RMSE (average error, lower is better); capacity factor (generation / installed capacity); drift (the world changes and the model gets worse).

| Likely question | Answer |
|---|---|
| Why these datasets? | Official, real, free. CEA is measured generation; NASA is a standard research source for weather. |
| Is it real data? | Generation is measured. NASA values are satellite-derived estimates, which the model card states. |
| Why ML and not a formula? | The formula gives ideal output; real output depends on clouds, outages, curtailment. The formula is our baseline. |
| How are the datasets joined? | By date, and by state through the coordinates of generation sites. |
| Why state-level, not household? | Measured data exists per state; we scale via capacity factor and state the limitation. |
| How do you evaluate? | Time-based split against simple baselines using MAE and RMSE. |
| What about gaps? | Check missing days during exploration, fill or drop, and document; hourly data is the fallback. |
| How is it versioned? | Git for code, DVC for data, MLflow for experiments. |
| Why not hydro? | Output depends on reservoir management and catchment rainfall, and households can't install it. Covered as awareness content, no predictions. |
| What is the CEA data's date range? | Know this number cold. Read it from the file: min and max of the `date` column, plus Karnataka's separately. |

If unsure, say "I'll confirm that from the file and update the document" and never guess a number. Split topics across teammates (weather data, generation data, tooling).

---

## 9. Recommended next steps (priority order)

1. **Before the approval meeting** (minimum viable): download one solar and one wind NASA file; download 3 to 4 CEA daily reports by hand (PDF or Excel); capture the Excel link pattern; screenshot the portal and licence pages; fill the bracketed fields in the approval doc; read the pitch and Q&A aloud.
2. Test the CEA downloader on one week, then run the full 2024 to 2026 range (about 1,000 files; 20 to 30 minutes of machine time).
3. Inspect the CEA report layout and write the parser; build the daily Karnataka table; compute missing days and units.
4. Download the Mendeley v2 file; run the validation checks; cross-check three days against Grid-India PSP.
5. Pick the remaining NASA sites (second wind cluster, second solar cluster far from Pavagada), build `sites.csv`, and loop-download for all sites over one common date range.
6. Source state installed capacity (and tariffs if kept).
7. Set up the repo, shared environment, DVC remote and smoke test.
8. Build the first baselines and log them in MLflow.

---

## 10. Conversation log (condensed)

| Step | Outcome |
|---|---|
| Risk analysis requested | 9 generic risks drafted, then cut to the 4 the class format requires |
| "Be project specific" | Risks and objectives rewritten around the platform |
| Platform clarified | Concept redefined as multi-source estimator, then narrowed to solar and wind with a recommender and a Streamlit front end |
| "Sound impressive, stay easy" | Added prediction ranges, SHAP, champion-challenger, what-if sliders |
| Full submission rebuilt | Objectives (2 generic + 3 specific), 4 risks, before/after scores, mitigation |
| Phase 1 dataset question | Chose CEA (target) + NASA POWER (features), Mendeley hourly as fallback, Karnataka pilot |
| Approval doc written | Full content drafted; download instructions given |
| CEA portal under maintenance, then found at gen-re.cea.gov.in | PDF link pattern confirmed; downloader script drafted |
| NASA file inspected | Format, units and grid resolution documented; loader written |
| Site coordinates supplied | Pavagada-area and Chitradurga points processed; duplicate-grid-cell risk flagged |
| Hydro question | Decided: awareness content only |
| CEA history limited to 2024 to 2026 | Options: Mendeley v2, Grid-India PSP, state pooling, formal CEA request |
| Grid-India reliability and PSP report reviewed | Regional (not state) solar/wind; one-day date offset; useful as a cross-check |
| Household conversion explained | Capacity-factor method with caveats; wind limited for households |

---

## 11. Source references (for the report)
- NASA POWER (power.larc.nasa.gov): daily and hourly meteorology and solar data, public API.
- Central Electricity Authority, Government of India: Daily Renewable Generation Reports (gen-re.cea.gov.in), also compiled on the India Data Portal under the Open Data Commons Attribution License.
- Grid-India (Grid Controller of India Ltd.), NLDC: Daily PSP Reports (report.grid-india.in).
- Mukherjee, Kalita, Kumar: Electricity Demand, Solar and Wind Generation Data of India at 1-hour interval, Mendeley Data, DOI 10.17632/y58jknpgs8 (data provided by NERLDC, Grid-India).

Record download dates and exact URLs in the repository README and the model card.
