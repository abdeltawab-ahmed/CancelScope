# CancelScope Hotel Booking Insight Report

## Summary

Across 119,390 source rows, 44,224 were canceled: 37.04% (95% CI 36.77%–37.32%). The City-versus-Resort difference was 13.96 percentage points (95% CI 13.41 to 14.52). The pre-registered 2017 holdout is labeled EXPLORATORY; all findings remain observational.

## 1. Business Question

The fictional Revenue Manager said, ‘Cancellations are hurting us. Fix it!’ The decision is which booking patterns deserve verification before considering a reconfirmation call, a deposit request, or a policy change. The metric is bookings with is_canceled=1 divided by all bookings in the named scope. This report describes associations and does not estimate the effect of an intervention.

## 2. Data

The TidyTuesday source contains 119,390 rows and 32 source columns, with arrival dates from July 2015 to August 2017. The source has 44,224 canceled bookings out of 119,390 (37.0416%); Wilson 95% CI 36.77%–37.32%. See check_data.py for the complete schema, missingness, date range, and hotel counts. Source: https://github.com/rfordatascience/tidytuesday/tree/main/data/2020/2020-02-11. Original study: Antonio, de Almeida, and Nunes (2019), https://doi.org/10.1016/j.dib.2018.11.126.

**Duplicate decision.** There are 31,994 exact-equal rows, but the published data has no booking ID, so an exact match cannot be verified as a duplicate booking. The primary calculation keeps all source rows: 37.04% (n=119,390). Dropping exact-equal rows as a sensitivity check gives 27.49% (n=87,396). The 9.55% gap materially affects the headline; neither version can be uniquely certified from this file, so both remain visible.

**Missingness and leakage.** children has 4 missing values and stays missing; country has 488 and is labeled Unknown only in grouped summaries; agent has 16,340 missing and company 112,593, so identifier-like fields are excluded. meal=Undefined is the dataset’s explicit no-meal category, not a null. reservation_status is the outcome expressed as a status; reservation_status_date is assigned when that status is set. Both leak the outcome and are excluded from explanatory comparisons.

## 3. Findings

### EXPLORATORY — City Hotel has a higher observed cancellation rate
City Hotel: 33,102/79,330 = 41.73%; 95% Wilson CI 41.38%–42.07%. Resort Hotel: 11,122/40,060 = 27.76%; CI 27.33%–28.20%. City minus Resort is 13.96 percentage points (Newcombe-Wilson 95% CI 13.41 to 14.52); two-sided pooled z=47.18, p=<1e-300. The uncorrected 2×2 chi-square gives χ²=2225.52, p=<1e-300, and χ²=z² within tolerance. Figure: figures/fig1_cancel_rate_by_hotel.png; script: evidence.py. Caveat: the duplicate sensitivity shifts the rate substantially; this historical association is not causal.

### EXPLORATORY — Conditional probabilities answer different questions
P(cancel | City Hotel) is 41.73%=33,102/79,330; P(City Hotel | canceled) is 74.85%=33,102/44,224. The first denominator is all City bookings, while the second is canceled bookings only, so the probabilities are not interchangeable. Figure: figures/fig1_cancel_rate_by_hotel.png; script: evidence.py. Caveat: both are descriptions of this source sample, not future forecasts.

### EXPLORATORY — Deposit-type differences persist within hotel strata
Overall, no-deposit bookings have rate 28.38% (n=104,641) and non-refundable bookings 99.36% (n=14,587). Deposit composition differs between City and Resort (their shares of all rows are 66.4% and 33.6%); hotel is a plausible confounder to check. Figure figures/fig6_deposit_by_hotel.png shows each deposit rate inside each hotel; script evidence.py. Caveat: the observed contrast is not a deposit-policy effect because deposits were not randomly assigned.

### EXPLORATORY — Market segment rates differ in this sample
The count-based chi-square calculation gives χ²=8497.22, df=7, p=<1e-300; minimum expected count=0.74. Cramér’s V=0.267. The max–min segment-rate spread is 48.01 percentage points (bootstrap 95% CI 45.68–50.60). Figure figures/fig8_cancel_rate_by_market_segment.png includes n; script evidence.py. Caveat: at least one expected count is below 1 and the usual chi-square approximation is unreliable for rare segments; treat this p-value as descriptive only. Segment mix may also reflect hotel and booking timing, so this is not causal.

### EXPLORATORY — Rates vary across lead-time bands and arrival months
Lead-band rates run from 9.6% (n=19,746) to 67.7% (n=3,148); groups below 100 are flagged and not interpreted. Median lead time is 69.0 days (IQR 18.0–160.0); 3,005 rows lie outside 1.5×IQR fences. Those observations are retained: the file provides no validity rule that would make long lead times errors. Figures figures/fig2_cancel_rate_by_lead_band.png, figures/fig3_lead_time_distribution.png, and figures/fig5_arrival_month_rates.png; script evidence.py. Caveat: histogram shape changes with bin width; 30 and 60 bins were both inspected.

### EXPLORATORY — Median lead time differs by cancellation outcome
Canceled bookings: median 113.0 days (n=44,224; percentile-bootstrap 95% CI 112.0–115.0). Non-canceled: 45.0 days (n=75,166; CI 45.0–46.0). Each interval uses 2,000 resamples with seed 42. Figure figures/fig3_lead_time_distribution.png; script evidence.py. Caveat: bootstrap resampling does not resolve the exact-duplicate ambiguity.

### EXPLORATORY — Permutation check and SciPy test agree on the hotel decision
The 5,000-shuffle permutation test had 0 statistics at least as extreme as observed; plus-one p=0.00020, seed 42. SciPy’s pooled z-test p=<1e-300. With finite Monte Carlo resolution 1/5,001, the permutation estimate cannot numerically match an extremely small asymptotic tail probability; both reject equal hotel rates at α=.05. Figure figures/fig1_cancel_rate_by_hotel.png; script evidence.py. Caveat: permutation precision is limited by the requested shuffle count.

### EXPLORATORY — Pre-registered deposit hypothesis on the 2017 holdout
The plan written before charting stated that Jan–Aug non-refundable bookings would have a lower cancellation rate than no-deposit bookings. In Jan–Aug 2017: non-refundable 4,118/4,126=99.81%; no deposit 11,601/36,534=31.75%. Difference is 68.05 percentage points (95% CI 67.54 to 68.54); one-sided p=1, α=.05. Jan–Aug 2016 comparison: 98.31% (n=4,368) versus 26.19% (n=32,317). Figure figures/fig7_cancel_rate_by_deposit_type.png; script evidence.py. Caveat: the 2017 holdout ends in August and does not remove year-to-year confounding.

## 4. Limitations

This is observational history from two Portuguese hotels, not a randomized experiment or current-season data. It cannot identify guest reasons, cancellation cost, or the effect of a call, deposit, or policy. There is no booking ID; the 31,994 exact matches and large rate sensitivity are central limitations. The 2017 holdout covers only January–August. With this sample size, statistical significance alone does not establish operational value. The fictional company and manager are training context only.

## 5. Next Steps

- Verify exact-row matches against a source export containing booking IDs before selecting one headline rate.
- Collect cancellation costs, guest-stated reasons, contact/deposit assignment, and booking-date data; then pre-register an intervention comparison.
- Re-test the holdout pattern on later years and the same arrival months.
- Gather more observations before interpreting any group with fewer than 100 bookings.

## 6. How to Reproduce

From this directory, install packages with python -m pip install -r requirements.txt, then run python evidence.py. That one command reruns check_data.py and regenerates the numeric summaries, tests, PNG figures, Plotly HTML, AI verification log, findings log, and this report. Random procedures use seed 42. README.md records the source, citation, missing-value decisions, and environment commands.
