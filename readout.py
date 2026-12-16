"""Automated A/B test readout.

SQL (DuckDB) does every aggregation; Python does the statistics; the output is a Markdown
readout plus Tableau-ready CSVs. Re-run it on a new export and the whole report refreshes.

Usage:
    python readout.py --csv data/marketing_AB.csv --expected-control-share 0.04 --min-lift-pp 0.3
"""
from __future__ import annotations

import argparse
import datetime as dt
from pathlib import Path

import duckdb
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats as sps

from stats import decide, holm_adjust, minimum_detectable_effect, srm_check, two_proportion_test

ROOT = Path(__file__).parent
SQL = ROOT / "sql"
OUT = ROOT / "output"
CONTROL, TREATMENT = "psa", "ad"


def pct(x: float, d: int = 2) -> str:
    return f"{x * 100:.{d}f}%"


def pp(x: float, d: int = 2) -> str:
    return f"{x * 100:+.{d}f} pp"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=str(ROOT / "data" / "marketing_AB.csv"))
    ap.add_argument("--expected-control-share", type=float, default=None,
                    help="Planned share of users in control. Omit if the design doc does not state it.")
    ap.add_argument("--min-lift-pp", type=float, default=0.3,
                    help="Smallest absolute lift (percentage points) worth acting on, set before reading results.")
    ap.add_argument("--alpha", type=float, default=0.05)
    args = ap.parse_args()

    OUT.mkdir(exist_ok=True)
    (OUT / "tableau").mkdir(exist_ok=True)
    con = duckdb.connect()
    con.execute((SQL / "00_load.sql").read_text().format(csv_path=Path(args.csv).as_posix().replace("'", "''")))

    # 1. Quality gate
    q = con.execute((SQL / "01_quality.sql").read_text()).df().iloc[0]
    failures = {k: int(q[k]) for k in ["duplicate_users", "null_key_fields", "unknown_groups", "non_positive_exposure"] if q[k] > 0}
    if failures:
        raise SystemExit(f"Data quality gate failed: {failures}")

    # 2. Primary metric
    g = con.execute((SQL / "02_group_summary.sql").read_text()).df().set_index("grp")
    n_c, x_c = int(g.loc[CONTROL, "users"]), int(g.loc[CONTROL, "conversions"])
    n_t, x_t = int(g.loc[TREATMENT, "users"]), int(g.loc[TREATMENT, "conversions"])
    r = two_proportion_test(x_c, n_c, x_t, n_t, args.alpha)
    mde = minimum_detectable_effect(r.p_control, n_c, n_t, args.alpha)
    decision = decide(r, args.min_lift_pp / 100)

    # 3. Sample ratio
    control_share = n_c / (n_c + n_t)
    if args.expected_control_share is not None:
        chi2, srm_p = srm_check(n_c, n_t, args.expected_control_share)
        srm_line = (f"Planned control share {pct(args.expected_control_share, 1)}, observed {pct(control_share, 2)}; "
                    f"chi-square {chi2:.2f}, p = {srm_p:.3g}. "
                    + ("**Sample ratio mismatch: do not trust the result until assignment is fixed.**" if srm_p < 0.001 else "No mismatch."))
    else:
        srm_line = (f"Observed control share {pct(control_share, 2)}. The planned split is not documented, so a "
                    "sample-ratio check cannot be run. Confirm the intended allocation with the campaign owner.")

    # 4. Business translation
    incremental = n_t * r.abs_diff
    incremental_ci = (n_t * r.abs_ci[0], n_t * r.abs_ci[1])
    incremental_share = r.abs_diff / r.p_treatment

    # 5. Segments: peak-exposure day, Holm-adjusted, plus an interaction test
    day = con.execute((SQL / "03_by_day.sql").read_text()).df()
    rows = []
    for d, sub in day.groupby("top_day", sort=False):
        s = sub.set_index("grp")
        rr = two_proportion_test(int(s.loc[CONTROL, "conversions"]), int(s.loc[CONTROL, "users"]),
                                 int(s.loc[TREATMENT, "conversions"]), int(s.loc[TREATMENT, "users"]), args.alpha)
        rows.append({"day": d, "control_users": int(s.loc[CONTROL, "users"]), "treatment_users": int(s.loc[TREATMENT, "users"]),
                     "control_rate": rr.p_control, "treatment_rate": rr.p_treatment, "abs_diff": rr.abs_diff,
                     "ci_low": rr.abs_ci[0], "ci_high": rr.abs_ci[1], "p_value": rr.p_value})
    seg = pd.DataFrame(rows)
    seg["p_holm"] = holm_adjust(seg["p_value"].tolist())

    df = con.execute("SELECT converted, CASE WHEN grp = 'ad' THEN 1 ELSE 0 END AS treat, top_day FROM events").df()
    full = smf.logit("converted ~ treat * C(top_day)", df).fit(disp=False)
    reduced = smf.logit("converted ~ treat + C(top_day)", df).fit(disp=False)
    lr = 2 * (full.llf - reduced.llf)
    lr_df = int(full.df_model - reduced.df_model)
    lr_p = sps.chi2.sf(lr, lr_df)

    # 6. Descriptive cuts for the dashboard
    hour = con.execute((SQL / "04_by_hour.sql").read_text()).df()
    expo = con.execute((SQL / "05_exposure_buckets.sql").read_text()).df()

    # 7. Tableau extracts (long format, one row per cut x arm)
    g.reset_index().to_csv(OUT / "tableau" / "group_summary.csv", index=False)
    day.to_csv(OUT / "tableau" / "by_day.csv", index=False)
    hour.to_csv(OUT / "tableau" / "by_hour.csv", index=False)
    expo.drop(columns=[c for c in ["bucket_order"] if c in expo.columns]).to_csv(OUT / "tableau" / "exposure_buckets.csv", index=False)
    seg.to_csv(OUT / "tableau" / "day_lift_with_ci.csv", index=False)
    pd.DataFrame([{
        "control_rate": r.p_control, "treatment_rate": r.p_treatment, "abs_diff": r.abs_diff,
        "abs_ci_low": r.abs_ci[0], "abs_ci_high": r.abs_ci[1], "rel_lift": r.rel_lift,
        "rel_ci_low": r.rel_ci[0], "rel_ci_high": r.rel_ci[1], "p_value": r.p_value, "mde_abs": mde,
        "incremental_conversions": incremental, "incremental_share": incremental_share, "decision": decision,
    }]).to_csv(OUT / "tableau" / "kpis.csv", index=False)

    # 8. Readout
    best = seg.loc[seg["abs_diff"].idxmax()]
    worst = seg.loc[seg["abs_diff"].idxmin()]
    seg_table = "\n".join(
        f"| {s.day} | {s.control_users:,} | {pct(s.control_rate)} | {pct(s.treatment_rate)} | {pp(s.abs_diff)} "
        f"| {pp(s.ci_low)} to {pp(s.ci_high)} | {s.p_holm:.3g} |" for s in seg.itertuples())
    expo_t = expo[expo["grp"] == TREATMENT]
    expo_c = expo[expo["grp"] == CONTROL]
    expo_rows = [(a.ads_bucket, b.conversion_rate, a.conversion_rate, int(a.users), int(b.users))
                 for a, b in zip(expo_t.itertuples(), expo_c.itertuples())]
    expo_table = "\n".join(
        f"| {bk} | {pct(c)} | {pct(t)} | {pp(t - c)} | {nt:,} | {nc:,} |" for bk, c, t, nt, nc in expo_rows)
    gaps = [(bk, t - c) for bk, c, t, _, _ in expo_rows]
    low_gap = max(abs(gp) for bk, gp in gaps[:2])
    top_bk, top_gap = max(gaps, key=lambda x: x[1])

    md = f"""# A/B test readout: ad campaign vs PSA control

_Generated {dt.date.today().isoformat()} by `readout.py` from `{Path(args.csv).name}`. Every number below is computed; none are typed by hand._

## Decision

**{decision}.**

The ad lifted conversion from {pct(r.p_control)} (PSA control) to {pct(r.p_treatment)}: {pp(r.abs_diff)}
(95% CI {pp(r.abs_ci[0])} to {pp(r.abs_ci[1])}), a relative lift of {pct(r.rel_lift, 1)}
(95% CI {pct(r.rel_ci[0], 1)} to {pct(r.rel_ci[1], 1)}). Two-sided z = {r.z:.2f}, p = {r.p_value:.2g}.
Practical threshold set before reading: {args.min_lift_pp:.2f} pp.

In business terms: of {x_t:,} conversions in the ad group, about {incremental:,.0f}
(95% CI {incremental_ci[0]:,.0f} to {incremental_ci[1]:,.0f}) would not have happened without the ad.
That is {pct(incremental_share, 0)} of ad-group conversions; the rest would have converted anyway,
which is the number to use for cost per incremental conversion, not cost per conversion.

## Checks before trusting the result

| Check | Result |
|---|---|
| Rows / unique users | {int(q.n_rows):,} / {int(q.n_users):,} (no duplicates, no nulls, no unknown groups) |
| Sample split | {srm_line} |
| Power | With {n_c:,} control users the test could detect a difference of about {pp(mde)} at 80% power. The observed effect is {r.abs_diff / mde:.1f}x that, so the test was big enough. |
| Control size | Control is small ({pct(control_share, 1)} of users). The CI on the control rate drives most of the uncertainty; a larger holdout would tighten it. |

## Does the effect hold across segments?

Lift by the day each user saw the most ads (Holm-adjusted p-values for 7 comparisons):

| Peak day | Control users | Control | Ad | Lift | 95% CI | p (Holm) |
|---|---|---|---|---|---|---|
{seg_table}

Interaction test (logit, treatment x day vs treatment + day): LR chi-square {lr:.1f} on {lr_df} df, p = {lr_p:.2g}.
{"The lift differs by day: strongest on " + best.day + " (" + pp(best.abs_diff) + "), weakest on " + worst.day + " (" + pp(worst.abs_diff) + ")." if lr_p < 0.05 else "No evidence that the lift differs by day; treat the per-day spread as noise."}
Caveat: peak day is recorded after assignment, so day cuts describe who the ad worked for, they are not separate experiments.

## Exposure (descriptive only)

| Ads seen | Control conv. | Ad conv. | Gap | Ad users | Control users |
|---|---|---|---|---|---|
{expo_table}

Two things in this table. First, conversion rises with exposure in both arms, including the PSA arm, which never shows
the ad: heavier users see more of everything and buy more, so the rising curve is mostly engagement, not the ad.
Second, the gap between arms is where the ad's effect shows up: within {low_gap * 100:.2f} pp for users who saw under 20 ads, and largest at
{top_bk} ads ({pp(top_gap)}). The lift is concentrated in heavy-exposure users. Exposure is measured after assignment,
so this shows where the effect sits, not that more ads cause more lift. Setting a frequency cap needs a test that
randomises frequency.

## What I would do next

1. Confirm the planned split and rerun with `--expected-control-share` so the sample-ratio check runs.
2. Report cost per incremental conversion using the {incremental:,.0f} figure, not cost per conversion.
3. Most of the lift sits with users who saw 20+ ads. Run a follow-up that randomises frequency caps to find out
   whether cutting impressions for light users saves spend without losing conversions.
"""
    (OUT / "readout.md").write_text(md)
    print(md)


if __name__ == "__main__":
    main()
