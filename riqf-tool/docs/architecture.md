# Architecture — RIQF Assessment & Visualization Tool

Source material for dissertation Chapter 4 ("Artefact Design & Development").

## System overview

```
                 ┌─────────────────────────────────────────────┐
                 │         Streamlit dashboard                    │
                 │  app.py (router: config, sidebar, navigation)  │
                 │  pages/0_Home.py                                │
                 │  pages/1_Assessment.py  →  pages/2_Results.py   │
                 │  pages/3_Graphs.py       pages/4_About.py        │
                 └───────────────┬─────────────────────────────┘
                                 │ imports only, no logic
                                 ▼
                 ┌─────────────────────────────────────────────┐
                 │        riqf/  (framework-agnostic package)     │
                 │                                                 │
                 │  config.py       — loads config/*.yaml           │
                 │  data_loader.py  — reads/validates incidents.csv │
                 │  data_processor.py — input validation/cleaning   │
                 │  calculator.py   — RIQF formula + breakdown       │
                 │  classifier.py   — risk banding (quartile/norm.)  │
                 │  charts.py       — Plotly figure builders          │
                 │  theme.py        — validated color palette, CSS    │
                 │  report.py       — summary report generation      │
                 │  analysis.py     — sklearn correlation/regression │
                 └───────────────┬─────────────────────────────┘
                                 │ reads
                                 ▼
                 ┌─────────────────────────────────────────────┐
                 │  config/weights.yaml, config/risk_thresholds.yaml │
                 │  data/processed/incidents.csv, data/sources.csv    │
                 └─────────────────────────────────────────────┘
```

## Design rationale

**`riqf/` has zero Streamlit imports.** Every module under `riqf/` is a plain,
importable Python package that can be exercised from `pytest` or a bare Python
script without launching the dashboard. This was a deliberate choice so that:

1. The calculation/classification logic is independently unit-testable
   (`tests/test_calculator.py`, `tests/test_classifier.py`).
2. `scripts/run_stats_analysis.py` can produce dissertation-ready statistical
   output (H1/H2 tables) without needing the UI running.
3. `pages/*.py` stay thin — they only call into `riqf/` and render results, which
   keeps the Streamlit-specific code small and easy to review/screenshot.

## Data flow (Requirements.docx Step 17)

```
Accept Inputs → Process Data → Calculate RIQF Score → Determine Risk Category
→ Display Results → Generate Charts → Generate Summary Report
```

Concretely:

1. **Accept Inputs** — `pages/1_Assessment.py` collects a case-study selection
   (`riqf.data_loader.get_incident`), custom form input, or an uploaded
   CSV/Excel file (`riqf.data_loader.load_uploaded_dataset`).
2. **Process Data** — `riqf.data_processor.validate_incident_input` /
   `incident_input_from_row` validate and normalize into an `IncidentInput`.
3. **Calculate RIQF Score** — `riqf.calculator.calculate_riqf` applies the
   formula using α/β resolved from `config/weights.yaml` (with optional
   per-assessment overrides).
4. **Determine Risk Category** — `riqf.classifier.classify` applies either the
   quartile or normalized method (`config/risk_thresholds.yaml`).
5. **Display Results** — `pages/2_Results.py` renders score, category, and
   breakdown from `st.session_state`.
6. **Generate Charts** — `riqf.charts` builds Plotly figures, shown on
   Results (breakdown) and Graphs (comparisons) pages.
7. **Generate Summary Report** — `riqf.report.generate_summary_report` produces
   a downloadable markdown report.

## Why Plotly, not matplotlib

The artefact originally used matplotlib (`fig.savefig`-style `st.pyplot`
figures). During testing on the development machine, matplotlib's compiled
`Agg` rendering backend (`_backend_agg`, a native DLL) failed to load with
`ImportError: DLL load failed... An Application Control policy has blocked
this file.` This was confirmed to be a Windows security-policy issue (likely
Smart App Control), not a code bug — it reproduced identically in a bare
Python script with no Streamlit involved, and in a completely fresh venv
outside the project folder.

Rather than requiring every future user/examiner to have that policy
reconfigured, `riqf/charts.py` was rewritten against **Plotly**
(`plotly.graph_objects`). Plotly figures are pure-Python JSON specs rendered
client-side by `plotly.js` in the browser — there is no compiled rendering
backend to import at all, so this class of failure cannot recur regardless of
the host machine's security policy. As a side benefit, Plotly charts are
natively interactive (hover tooltips, zoom) with no extra code.

## Multipage navigation

`app.py` is a thin **router**, not a page: it owns the single
`st.set_page_config()` call, renders the sidebar branding header, wires up
`st.navigation()` with explicit `st.Page(path, title=, icon=)` entries grouped
into sections (`Overview` / `Assess` / `Explore` / `Reference`), renders the
theme toggle and footer, then calls `.run()` on whichever page was selected.

This replaced the classic `pages/` auto-discovery convention (files ordered by
`N_Name.py` filename prefix, sidebar label derived straight from the filename)
specifically because that convention can't express page titles independent of
filenames, per-page icons, or section grouping — it produced a flat,
unlabelled list (and literally showed "app" as a nav entry, since that's
`app.py`'s filename) that wasn't fit for a properly designed sidebar. Actual
page content still lives in `pages/*.py` unchanged; only the wiring moved into
`app.py`. Home's content was extracted into its own `pages/0_Home.py` so the
router file contains no page content of its own.

Navigation between Assessment → Results uses `st.session_state` to pass the
computed result plus `st.switch_page()`, which is the idiomatic Streamlit
pattern for this kind of input-then-results flow, and is unaffected by the
router change (page file paths didn't change, only how they're registered).

## Visual design system

`riqf/theme.py` centralizes every color, typography, and spacing decision so
the app reads as one designed system rather than default-Streamlit
plus ad hoc CSS:

- **Palette** — the same validated categorical (8 fixed-order hues) and status
  (Low/Medium/High/Critical) palette used for charts (see `riqf/charts.py`'s
  module docstring) is reused for UI chrome — risk badges, sidebar nav
  highlighting, callouts. Light and dark steps come from the same palette
  instance, not two unrelated color sets.
- **Layout primitives** — a hero banner (`.riqf-hero`) for each page's header,
  card containers (`st.container(border=True)`, styled via
  `[data-testid="stVerticalBlockBorderWrapper"]`), a consistent section-header
  pattern (icon + `<h2>`), and status badges, so no page ends on an
  undecorated blank area.
- **Typography** — a single system-sans stack, a fixed heading scale (h1
  2.1rem/700, h2 1.4rem/650, h3 1.12rem/600), tabular numerals on metric
  values, uppercase-tracked micro-labels for metric captions and table
  headers.

### Light/dark mode

Streamlit has no public runtime API to swap its own native theme from Python
— the `[theme]` block in `.streamlit/config.toml` is a single static
configuration. The in-app toggle (sidebar, `theme.theme_toggle()`) instead:

1. Stores the chosen mode in `st.session_state["riqf_theme_mode"]`.
2. `inject_css()` regenerates the **entire** stylesheet from scratch on every
   script run (cheap - Streamlit reruns the whole script on any interaction
   anyway), pulling colors from `CHROME_LIGHT`/`CHROME_DARK` and
   `CATEGORICAL_LIGHT`/`CATEGORICAL_DARK`.
3. Plotly figures read the same `get_chrome()`/`get_categorical()` functions
   at build time (`riqf/charts.py`), so charts switch mode too, not just the
   surrounding chrome.

Getting *native* Streamlit widgets (not just this app's own cards/badges) to
follow the toggle required more than redefining Streamlit's own
`--background-color`/`--secondary-background-color`/`--text-color` CSS custom
properties — that was tried first and verified (via a headless-browser
computed-style check) to **not** reach several components (text inputs,
number inputs, selectboxes): those render unaffected regardless of the
variable override. Each was instead targeted directly by its stable
`data-testid` (`stTextInputRootElement`, `stNumberInputContainer`,
`stSelectbox [class*="ComboBox"]`, `stExpander`, plain `code` spans), the same
reliable pattern already used for the sidebar/cards/metrics, confirmed against
the live rendered DOM rather than assumed.

**Known limitation:** `st.dataframe` is canvas-rendered (glide-data-grid) and
does not respond to CSS at all — it would have stayed light-styled even in
dark mode. Every table in this app is small (≤27 rows), so all of them use
`st.table` (plain HTML, fully themeable) instead; the only cost is losing
`st.dataframe`'s built-in column sort/resize, which none of these read-only
preview tables relied on.

## Custom fields are informational, not scored

The Assessment page's custom-incident form and file-upload path both accept four
extra fields beyond the original schema: **incident year, estimated financial
loss, incident severity, additional notes**. These exist purely for the report
and on-screen display (`riqf/report.py`'s Organization Information / Input
Summary sections) — `riqf.calculator.calculate_riqf()` and
`riqf.classifier.classify()` never read them. `IncidentInput` and `RIQFResult`
both carry them as plain passthrough fields (defaulted, appended after the
scoring-relevant fields), and `tests/test_calculator.py::
test_informational_fields_do_not_affect_impact_score` asserts varying them
leaves `ttr_component`/`leakage_component`/`recovery_cost`/`impact_score`
unchanged. This was a deliberate scope decision: the formula and its weights
are already validated (see the double-counting fix below) and this project's
`Requirements.docx` doesn't ask for these fields to affect the score, so
extending the calculation to incorporate them would mean re-deriving and
re-justifying weights without a research basis to do so.

## File upload path

`riqf.data_loader.load_uploaded_dataset()` backs the Assessment page's "Upload
incident file (CSV/Excel)" mode. It is deliberately more lenient than
`load_incidents()` (which enforces the full curated `incidents.csv` schema):
only `organization`, `downtime_hours`, and `recovery_cost_usd` are required,
and column headers are matched against `UPLOAD_COLUMN_ALIASES` after
normalization (lowercased, non-alphanumerics collapsed to `_`), so a column
named e.g. "Downtime (Hours)" or "Backup Readiness" resolves onto the same
canonical name `incident_input_from_row()` already expects. Required numeric
columns are coerced with `pd.to_numeric(errors="coerce")` and any row left with
a blank organization or a non-numeric downtime/recovery-cost cell raises
`UploadValidationError` rather than silently producing a `NaN` ImpactScore.
`data/sample_upload_template.csv` is a ready-made example matching this schema.

## PDF export

`riqf.report.generate_pdf_report()` uses **fpdf2** (pure Python, core Helvetica
font, no compiled rasterizer) rather than rasterizing the Plotly figures — that
would require `kaleido`, a compiled dependency, and matplotlib's compiled `Agg`
backend was already blocked once on this machine by a Windows Application
Control policy (see "Why Plotly, not matplotlib" below). The PDF's component
breakdown "chart" is hand-drawn with fpdf2's own `rect()` vector primitives
(`riqf.report._draw_breakdown_bar()`), using the same blue/green/magenta
categorical slots as `riqf.charts.impact_score_breakdown_chart()` — never an
embedded image. Core PDF fonts only cover Latin-1, so `riqf.report._pdf_safe()`
normalizes the small set of typographic characters used elsewhere in this app's
Markdown/UI text (em dashes, curly quotes, →, ×) before encoding.

`riqf.report.PDF_AVAILABLE` is `False` if `fpdf2` fails to import; the Results
page checks this flag and shows an explanatory caption instead of the PDF
download button, and `tests/test_report.py`'s PDF test is skipped in that case
— so a repeat of the matplotlib-style native-dependency failure degrades
gracefully to Markdown-only export instead of crashing the page.

## Configuration-driven, not hardcoded

Two YAML files carry every academically load-bearing number so they are visible,
editable, and citable in one place rather than buried in code:

- `config/weights.yaml` — α (production loss ratio) and β (exfiltration weight),
  each with a `derivation_method`, `derivation_note`, and `source_citation_key`.
- `config/risk_thresholds.yaml` — risk-band cut points and method (quartile vs.
  normalized), with derivation notes explaining the choice.

See `riqf/config.py` for the loader/validation code, and the About page
(`pages/4_About.py`) for how these are surfaced to the user.

## Technology stack

| Layer | Technology |
|---|---|
| UI / dashboard | Streamlit (`st.navigation`/`st.Page` multipage routing) |
| Data handling | pandas, NumPy |
| Charting | Plotly (`plotly.graph_objects`) |
| Statistics | scikit-learn (LinearRegression, StandardScaler) |
| Config | PyYAML |
| PDF export | fpdf2 (pure Python, core fonts, no compiled rasterizer) |
| Testing | pytest, Streamlit `AppTest`, Playwright (manual QA) |
