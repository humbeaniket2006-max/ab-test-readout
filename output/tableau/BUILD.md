# Tableau Public dashboard: build steps

Time: about 2 hours the first time. Tool: Tableau Public (free desktop app, or the web editor at public.tableau.com after signing in).

Title the dashboard: **Ad vs PSA: did the campaign earn its conversions?**

## 1. Connect the data

Connect to `kpis.csv`, then add `day_lift_with_ci.csv` and `exposure_buckets.csv` as separate data sources (not joins). Each sheet below uses one source.

## 2. Sheets

**Sheet 1: KPI tiles** (source: kpis.csv)
- Four text tiles in one row: Control rate, Ad rate, Lift (abs_diff, show as percentage points), Incremental conversions.
- Under the lift tile, a small line: "95% CI" with abs_ci_low to abs_ci_high.
- Format the rates as percentages with 2 decimals.

**Sheet 2: Lift by peak day, with confidence intervals** (source: day_lift_with_ci.csv)
- Rows: day. Sort Monday to Sunday (manual sort).
- Columns: abs_diff as a circle mark.
- Add ci_low and ci_high with a dual axis or reference band to draw a horizontal error bar for each day.
- Add a reference line at 0.
- Colour the dot by whether p_holm < 0.05 (calculated field: `[p_holm] < 0.05`).
- Title: "Lift holds on 5 of 7 days after Holm correction".

**Sheet 3: Where the lift sits** (source: exposure_buckets.csv)
- Columns: ads_bucket (manual sort: 01-09, 10-19, 20-49, 50-99, 100+).
- Rows: conversion_rate, line mark, colour by grp (ad vs psa).
- Title: "Both arms rise with exposure; the gap opens after 20 ads".

**Sheet 4 (optional): Hour heatmap** (source: by_hour.csv)
- Columns: top_hour. Rows: grp. Colour: conversion_rate.

## 3. Dashboard

- Size: Automatic or 1200 x 800.
- Top: Sheet 1 tiles. Middle left: Sheet 2. Middle right: Sheet 3. Bottom: one text box with the decision line from `readout.md` and a link to the GitHub repo.
- Keep colours to two: one for ad, one for PSA control. Grey for everything else.

## 4. Publish

File > Save to Tableau Public. Open the published page, copy the link, and paste it into the README where it says "Tableau Public link goes here".

## 5. Before you share it

- Check every tile against `output/readout.md`. The numbers must match exactly.
- Be ready to explain in an interview why the exposure chart is descriptive and not causal (exposure is measured after assignment).
