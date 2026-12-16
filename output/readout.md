# A/B test readout: ad campaign vs PSA control

_Generated 2026-12-16 by `readout.py` from `marketing_AB.csv`. Every number below is computed; none are typed by hand._

## Decision

**SHIP: effect is positive and clears the practical threshold.**

The ad lifted conversion from 1.79% (PSA control) to 2.55%: +0.77 pp
(95% CI +0.60 pp to +0.94 pp), a relative lift of 43.1%
(95% CI 30.0% to 57.5%). Two-sided z = 7.37, p = 1.7e-13.
Practical threshold set before reading: 0.30 pp.

In business terms: of 14,423 conversions in the ad group, about 4,343
(95% CI 3,360 to 5,326) would not have happened without the ad.
That is 30% of ad-group conversions; the rest would have converted anyway,
which is the number to use for cost per incremental conversion, not cost per conversion.

## Checks before trusting the result

| Check | Result |
|---|---|
| Rows / unique users | 588,101 / 588,101 (no duplicates, no nulls, no unknown groups) |
| Sample split | Observed control share 4.00%. The planned split is not documented, so a sample-ratio check cannot be run. Confirm the intended allocation with the campaign owner. |
| Power | With 23,524 control users the test could detect a difference of about +0.25 pp at 80% power. The observed effect is 3.1x that, so the test was big enough. |
| Control size | Control is small (4.0% of users). The CI on the control rate drives most of the uncertainty; a larger holdout would tighten it. |

## Does the effect hold across segments?

Lift by the day each user saw the most ads (Holm-adjusted p-values for 7 comparisons):

| Peak day | Control users | Control | Ad | Lift | 95% CI | p (Holm) |
|---|---|---|---|---|---|---|
| Monday | 3,502 | 2.26% | 3.32% | +1.07 pp | +0.56 pp to +1.57 pp | 0.00254 |
| Tuesday | 2,907 | 1.44% | 3.04% | +1.60 pp | +1.15 pp to +2.05 pp | 4.64e-06 |
| Wednesday | 3,490 | 1.58% | 2.54% | +0.96 pp | +0.53 pp to +1.39 pp | 0.00226 |
| Thursday | 3,905 | 2.02% | 2.16% | +0.14 pp | -0.31 pp to +0.59 pp | 0.555 |
| Friday | 3,803 | 1.63% | 2.25% | +0.62 pp | +0.20 pp to +1.03 pp | 0.0347 |
| Saturday | 2,858 | 1.40% | 2.13% | +0.73 pp | +0.29 pp to +1.17 pp | 0.0299 |
| Sunday | 3,059 | 2.06% | 2.46% | +0.40 pp | -0.11 pp to +0.92 pp | 0.314 |

Interaction test (logit, treatment x day vs treatment + day): LR chi-square 16.2 on 6 df, p = 0.013.
The lift differs by day: strongest on Tuesday (+1.60 pp), weakest on Thursday (+0.14 pp).
Caveat: peak day is recorded after assignment, so day cuts describe who the ad worked for, they are not separate experiments.

## Exposure (descriptive only)

| Ads seen | Control conv. | Ad conv. | Gap | Ad users | Control users |
|---|---|---|---|---|---|
| 01-09 | 0.38% | 0.31% | -0.07 pp | 238,066 | 10,844 |
| 10-19 | 0.80% | 0.81% | +0.01 pp | 126,032 | 4,260 |
| 20-49 | 2.14% | 2.74% | +0.60 pp | 132,331 | 5,474 |
| 50-99 | 5.53% | 11.35% | +5.82 pp | 45,709 | 1,916 |
| 100+ | 11.84% | 17.19% | +5.34 pp | 22,439 | 1,030 |

Two things in this table. First, conversion rises with exposure in both arms, including the PSA arm, which never shows
the ad: heavier users see more of everything and buy more, so the rising curve is mostly engagement, not the ad.
Second, the gap between arms is where the ad's effect shows up: within 0.07 pp for users who saw under 20 ads, and largest at
50-99 ads (+5.82 pp). The lift is concentrated in heavy-exposure users. Exposure is measured after assignment,
so this shows where the effect sits, not that more ads cause more lift. Setting a frequency cap needs a test that
randomises frequency.

## What I would do next

1. Confirm the planned split and rerun with `--expected-control-share` so the sample-ratio check runs.
2. Report cost per incremental conversion using the 4,343 figure, not cost per conversion.
3. Most of the lift sits with users who saw 20+ ads. Run a follow-up that randomises frequency caps to find out
   whether cutting impressions for light users saves spend without losing conversions.
