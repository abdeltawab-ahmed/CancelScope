# CancelScope Hotel Booking Insight Report

Prepared by Abdeltawwab Ahmed.

A reproducible exploratory analysis of the public Hotel Booking Demand dataset. It profiles missingness and duplicate-row sensitivity, compares observed cancellation rates with denominators, quantifies uncertainty, runs pre-registered tests, and checks one 2017 holdout hypothesis. The fictional Revenue Manager and company are training context only; the data are observational and the report makes no causal claims.

## Project contents

- `analysis_plan.md` — business decision, metric, questions, hypotheses, alpha levels, and data check written before charts.
- `check_data.py` — shape, dtypes, missingness, duplicate sensitivity, arrival coverage, and overall/per-hotel rates.
- `evidence.py` — one-command analysis, charts, tests, bootstrap/permutation, AI verification, and report build.
- `report_writer.py` — writes the six-section report, AI log, and suggestion verdicts from computed results.
- `EDA_REPORT.md` — manager-facing findings and caveats.
- `figures/` — 10 saved PNG figures; `exploratory_cancel_rate_by_lead_time.html` is the interactive Plotly chart.
- `reports/` — machine-readable summaries and cancellation-rate tables.
- `data/hotels.csv` — public source file from TidyTuesday.

## Setup and reproduce

From this project directory:

```powershell
# Windows PowerShell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python check_data.py
python evidence.py
```

```bash
# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 check_data.py
python3 evidence.py
```

The single command `python evidence.py` regenerates all tables, tests, figures, HTML, logs, and `EDA_REPORT.md`. Seed 42 is fixed for all random procedures. `check_data.py` can also be run alone before analysis.

## Data source and citation

The file is `hotels.csv` from TidyTuesday, 2020-02-11: https://github.com/rfordatascience/tidytuesday/tree/main/data/2020/2020-02-11. TidyTuesday identifies the source as the open Hotel Booking Demand dataset.

Citation: Nuno Antonio, Ana de Almeida, and Luis Nunes (2019), “Hotel booking demand datasets,” *Data in Brief*, 22, 41–49. https://doi.org/10.1016/j.dib.2018.11.126. The source page and paper are also cited in `EDA_REPORT.md`.

The source contains 119,390 bookings for two hotels in Portugal, with arrivals from July 2015 through August 2017. The source contains no booking identifier. The analysis therefore keeps all rows as the primary scope and reports the exact-row-deduplicated rate as sensitivity analysis; neither interpretation can be confirmed without a booking ID.

## Data and analysis decisions

- `children` is missing in 4 rows and is left missing; `country` is missing in 488 rows and is grouped as `Unknown`; `agent` is missing in 16,340 rows and `company` in 112,593, so these identifier-like fields are not explanatory variables.
- `meal=Undefined` is the documented no-meal category, not a null.
- Exact duplicate rows are retained for the headline rate because no booking ID proves they are repeated bookings. Both row counts and rates are reported.
- `reservation_status` records the outcome as text and `reservation_status_date` records when the outcome was set. Both are excluded to prevent outcome leakage.
- Groups under 100 rows are flagged and not interpreted. Lead time and ADR outliers are retained because the file gives no validity rule making extreme values errors.
- Tests and holdout hypotheses, directions, and alpha levels are written in `analysis_plan.md` before chart generation. All unconfirmed findings are labeled `EXPLORATORY`; `VALIDATED` appears only if the pre-registered 2017 holdout result meets its rule.

## Data use

The public source includes historical booking attributes and cancellation outcomes; this project does not expose booking identifiers or guest names. Do not use these historical correlations as a current hotel policy recommendation without new, appropriately designed data.
