# ab-test-readout

A repeatable readout for a two-arm marketing test. SQL (DuckDB) does the aggregation, Python does the statistics, and one command writes the decision memo plus the CSVs behind the Tableau dashboard. Point it at a new export and the whole readout refreshes, with no numbers typed by hand.

Built on the public Kaggle "Marketing A/B Testing" dataset: 588,101 users, ad campaign (treatment) vs public service announcement (control).

**Readout:** [output/readout.md](output/readout.md) · **Dashboard:** Tableau Public link goes here

## Result

| | Control (PSA) | Ad |
|---|---|---|
| Users | 23,524 | 564,577 |
| Conversion | 1.79% | 2.55% |

- Lift: +0.77 pp (95% CI +0.60 to +0.94 pp), relative +43.1% (95% CI +30.0% to +57.5%), p < 0.001.
- About 4,343 of the 14,423 ad-group conversions are incremental. That is 30%; the other 70% would have converted anyway. Cost per incremental conversion is the number that should drive spend.
- The lift is not even. It differs by peak-exposure day (interaction test p = 0.013) and sits almost entirely with users who saw 20+ ads. Under 20 ads, the two arms convert within 0.07 pp of each other.

## What the readout checks before it reports a number

1. **Data quality gate**: duplicate users, nulls, unknown groups. The script stops if any fail.
2. **Sample ratio**: chi-square against the planned split. The planned split for this dataset is not published, so the readout says so instead of guessing. Pass `--expected-control-share` when you know it.
3. **Power**: the minimum detectable effect for this sample (+0.25 pp at 80% power), compared with the observed effect.
4. **Decision rule set in advance**: ship only if the whole CI is above zero and the effect clears a practical threshold (`--min-lift-pp`, default 0.30 pp).
5. **Segments without p-hacking**: per-day lifts use Holm-adjusted p-values, and a logistic-regression interaction test answers "does the lift really differ by day?" before any segment gets quoted.
6. **Post-treatment variables flagged**: ads seen and peak day are recorded after assignment, so those cuts are described as where the effect sits, not as causes.

## Run it

```bash
pip install -r requirements.txt
# download marketing_AB.csv from Kaggle into data/
python readout.py --min-lift-pp 0.3
python -m pytest -q tests
```

Outputs:

- `output/readout.md`: the decision memo
- `output/tableau/*.csv`: long-format extracts for the dashboard (KPIs, lift by day with CIs, exposure buckets, hour)

## Layout

```
sql/        00_load → 05_exposure_buckets, one query per question
stats.py    z-test, CIs (difference and relative lift), SRM, MDE, Holm, decision rule
readout.py  runs the SQL, the stats, and writes the memo and extracts
tests/      checks the stats against statsmodels and known cases
```
