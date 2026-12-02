# CancelScope: analysis plan (written before charts)

## Business problem
The fictional Revenue Manager says: “Cancellations are hurting us. Fix it!” The analysis owner is the junior analyst; the decision owner is the Revenue Manager.

## Decision to support
Identify booking groups with different observed cancellation rates so the hotel team can decide what to verify with future booking data before considering a reconfirmation call, deposit request, or policy change. This observational dataset cannot establish that any action would reduce cancellations.

## Metrics
- **Cancellation rate:** number of rows with `is_canceled == 1` divided by all booking rows in the stated scope. Every reported rate includes numerator and denominator `n`.
- **Median lead time:** median `lead_time` in days, shown separately for canceled and non-canceled bookings.
- **Cancellation-rate difference:** first named group rate minus second named group rate, in percentage points, with a 95% confidence interval.

## Questions
1. Across the complete dataset, how do cancellation rate and booking count differ between City Hotel and Resort Hotel?
2. How do rate and `n` vary across pre-defined lead-time bands (`pd.cut`) and deposit types?
3. How do rate and `n` vary by market segment and customer type, and which groups have fewer than 100 rows?
4. How does cancellation rate vary by arrival month, shown in calendar order and with `n`?
5. Does the deposit-type pattern remain within hotel strata, or does it shrink/disappear when comparing like hotels?
6. For hotel type, what are both `P(cancel | hotel)` and `P(hotel | cancel)`, and how do their denominators differ?

## Exploratory hypotheses (not conclusions)
- **H1 / Q2, pre-registered holdout:** Among January–August bookings, non-refundable deposits have a lower cancellation rate than no-deposit bookings. Explore on 2015–2016; test once on January–August 2017, one-sided alpha 0.05. Label VALIDATED only if the pre-stated direction is supported on holdout; otherwise keep EXPLORATORY. This test is observational and does not estimate a policy effect.
- **H2 / Q1:** City Hotel has a higher cancellation rate than Resort Hotel in the full dataset; two-sided alpha 0.05.
- **H3 / Q2:** Cancellation rate is higher in longer lead-time bands than in the shortest band; exploratory, with small groups flagged.

## Planned tests, written before analysis
- **Test A (Q1):** H0: City and Resort cancellation proportions are equal. H1: they differ. Two-sided alpha=0.05. Use pooled two-proportion z test; cross-check the same 2x2 table with chi-square, `correction=False`; report percentage-point difference and 95% CI. Verify one p-value by permutation with 5,000 shuffles, seed 42.
- **Test B (Q3):** H0: market segment and cancellation outcome are independent. H1: they are associated. Chi-square test of independence at alpha=0.05 on counts; inspect expected cell counts. Report Cramer's V and a bootstrap CI for the percentage-point spread between segment rates.
- **Holdout (H1):** H0: non-refundable rate is at least the no-deposit rate. H1: non-refundable rate is lower. One-sided alpha=0.05. Compare Jan–Aug 2017 only after the plan is fixed. Also compare with Jan–Aug 2016 to reduce month-mix differences.

## Data check
- Planned source: `data/hotels.csv`, TidyTuesday 2020-02-11, derived from the Hotel Booking Demand dataset.
- Planned checks: schema, dtypes, missing/placeholder values, exact duplicate count, date coverage, overall and per-hotel cancellation rates with `n`, rate sensitivity with/without exact duplicate rows, and sample-size limits.
- No booking identifier exists in the published schema, so exact duplicate rows cannot be confirmed as duplicate bookings. Primary analysis will retain all rows and report exact-deduplication sensitivity separately.
- Exclude `reservation_status` because it records the outcome itself; exclude `reservation_status_date` because it is assigned after the outcome. Neither is an explanatory variable.
- Questions the data cannot answer: cancellation cost, guest reasons, causal effect of a deposit/call/policy, or current-season performance. The file has no cost, reason, intervention, or post-2017 bookings.
- The 2017 holdout only covers January–August; comparisons use the same months and remain sensitive to year-to-year changes.

### Data check results (from `check_data.py`, before charts)
- The source has 119,390 rows and 32 columns; arrivals run July 2015 through August 2017.
- `children` has 4 missing values, `country` 488, `agent` 16,340 and `company` 112,593. `Undefined` in `meal` is a documented no-meal category, not a missing token. The country missing category will be labeled Unknown for grouped summaries; missing children will stay missing; agent/company will not be used.
- There are 31,994 exact-equal rows. Without a booking ID they cannot be verified as duplicate bookings, so the full file remains the primary scope and exact-row removal is sensitivity analysis.
- With all rows, 44,224/119,390 bookings were canceled (37.0416%). Exact-row dedup sensitivity is 24,025/87,396 (27.4898%); the difference is large enough to keep the duplicate caveat prominent.
- City Hotel: 33,102/79,330 (41.7270%); Resort Hotel: 11,122/40,060 (27.7634%).
- `reservation_status` and `reservation_status_date` are explicitly excluded as outcome leakage. No booking identifier exists.

