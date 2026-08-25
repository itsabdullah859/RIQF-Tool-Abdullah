# User Guide — RIQF Assessment & Visualization Tool

## Installation

```
cd riqf-tool
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
```

## Running the dashboard

```
streamlit run app.py
```

Opens at `http://localhost:8501` by default.

## Walkthrough

### Sidebar
Present on every page: a branded header (logo + tagline), navigation grouped
into **Overview / Assess / Explore / Reference** sections, a **☀️ Light / 🌙
Dark** toggle, and a footer with the academic context. The toggle switches
the entire app's color scheme instantly (including chart colors) and persists
as you navigate between pages within the same session.

### Home
Introduces the RIQF formula, shows dataset-wide summary metrics, and links into
Assessment and Graphs.

### Assessment
Three modes:
- **Select a case study** — pick one of the 7 researched incidents (JBS Foods,
  Colonial Pipeline, MGM Resorts, Norsk Hydro, Change Healthcare, CDK Global, HSE
  Ireland). Its stored data is shown read-only before running.
- **Enter a custom incident** — a what-if scenario: downtime, recovery cost,
  records leaked, data sensitivity, backup status, network segmentation, NIST
  CSF maturity tier, plus optional context (incident year, estimated financial
  loss, incident severity, additional notes). The optional fields are captured
  for the report only — they are never read by the RIQF calculation or risk
  classification, so they can't change the ImpactScore.
- **Upload incident file (CSV/Excel)** — upload your own `.csv`/`.xlsx`/`.xls`
  file of one or more incidents. Column names are matched leniently (e.g.
  "Downtime (Hours)", "Recovery Cost", "Backup Readiness" are all recognized —
  see `riqf/data_loader.py`'s `UPLOAD_COLUMN_ALIASES`). Only organization,
  downtime, and recovery cost are required; everything else is optional. A
  ready-made example is downloadable from the page, and also lives at
  `data/sample_upload_template.csv`. If the file has more than one row, pick
  which one to assess before running.

An **Advanced** section lets you override the α (production loss ratio) and β
(exfiltration weight) values, and choose the risk classification method
(normalized or quartile). Every default is sourced — see the tooltip/caption
under each override.

Click **Run Assessment** to compute and jump to Results.

### Results
Shows the ImpactScore, risk category badge, a component breakdown chart (TTR ×
alpha vs. leakage vs. recovery cost), and a downloadable summary report in both
**Markdown** and **PDF** format. The report includes Organization Information,
a full Input Summary, the calculated score and risk category, auto-derived Key
Findings, a Risk Interpretation narrative, rule-based Recommended Improvements,
the formula/component breakdown, weights used, and the Assessment Date. (The
PDF button is hidden with an explanatory caption if `fpdf2` isn't installed in
the current environment — see `docs/architecture.md` §"PDF export".)

### Graphs
Dataset-wide comparisons across all 7 case studies, across nine tabs: industry
comparison (bar), downtime comparison (bar), financial loss (bar), recovery
cost comparison (bar), cybersecurity maturity comparison (bar), network
segmentation comparison (bar, average ImpactScore by segmentation status),
risk category distribution (pie/donut), an ImpactScore ranking (horizontal
bar), and an ImpactScore trend by year (line). Also includes the H1/H2
statistical analysis panel (correlation matrix, regression summaries,
group-mean comparisons) with an explicit small-sample-size caveat.

### About
Full methodology: the formula, every stated assumption (α/β derivation, leakage
scaling, risk thresholds, sample-size limitation, NIST tier estimation), and the
complete source/citation list.

## Dataset and sources

- `data/processed/incidents.csv` — the master dataset. See
  `data/data_dictionary.md` for column definitions and how to add a new incident.
- `data/sources.csv` — full Harvard-format references for every citation key used
  in the dataset.

## Editing the configuration

- `config/weights.yaml` — α (by industry) and β defaults, with derivation notes
  and citations. Edit `value_usd_per_hour` under `by_industry` to refine an
  industry's alpha, or `default_usd_per_record` for beta.
- `config/risk_thresholds.yaml` — normalized-method reference range and band
  cut points. Quartile-method thresholds are computed live from the dataset and
  are not stored here.

Re-run `python scripts/build_dataset.py` after editing `data/processed/incidents.csv`
or `data/sources.csv` to validate the changes before using them in the dashboard.

- `riqf/theme.py` — the design system: the validated color palette (light and
  dark steps), typography/spacing CSS, and the sidebar branding text. Change
  `CATEGORICAL_LIGHT`/`CATEGORICAL_DARK`/`CHROME_LIGHT`/`CHROME_DARK` to
  re-theme the whole app (charts included) from one place.

## Running the statistics CLI

```
python scripts/run_stats_analysis.py
```

Prints the correlation matrix and H1/H2 regression summaries directly usable in
dissertation Chapter 5 (Results).

## Testing

```
python -m pytest -v
```

See `docs/testing_report.md` for the full test coverage summary and the manual
dashboard test checklist.

## Known limitations

- Small sample size (n=7 case studies) — statistical analysis is descriptive/
  illustrative, not inferentially robust.
- α/β weights and NIST maturity tiers are derived/estimated from public
  reporting, not from primary organizational data or official self-assessments.
- Risk classification thresholds are a stated, citable methodological choice —
  not an external standard.
- Every table in the app uses `st.table` rather than `st.dataframe`, so there's
  no built-in column sort/resize — a deliberate trade-off so tables render
  correctly in both light and dark mode (`st.dataframe` is canvas-rendered and
  does not respond to theming at all).

See the About page and `data/data_dictionary.md` for full detail.

## Academic context

MSc Applied Research Project, Dublin Business School. Dissertation: *Measurable
Causes, Operational Impact & Cybersecurity Lessons of the JBS Foods Ransomware
Attack (2021)*. This tool is the artefact component (40% of the module grade).
