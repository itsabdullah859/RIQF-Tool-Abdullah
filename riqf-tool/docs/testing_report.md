# Testing Report — RIQF Assessment & Visualization Tool

Mirrors Requirements.docx Step 19 ("Testing": Input Validation, Calculations,
Dashboard, Navigation, Reports, Graphs). Source material for the dissertation's
testing appendix (Step 30).

## 1. Automated tests (pytest)

Run with:

```
cd riqf-tool
venv\Scripts\activate      # Windows
python -m pytest -v
```

| File | Covers |
|---|---|
| `tests/test_calculator.py` | RIQF formula correctness against a hand-computed JBS case; component breakdown sums to total; zero-downtime/zero-leakage edge cases; unknown/null-alpha industry falls back to global default; manual alpha/beta overrides respected; sqrt-damped leakage scaling matches manual calc and stays well below naive linear scaling for a mega-breach. |
| `tests/test_classifier.py` | Quartile threshold computation and boundary classification; classification is monotonic with score; normalized-score clipping to [0,100]; monotonicity; invalid reference range raises. |
| `tests/test_data_processor.py` | Rejects blank organization, negative downtime/cost/records, invalid categorical values, out-of-range NIST tier; accepts `None` maturity; handles NaN fields from a dataset row; dataframe cleaning deduplicates/sorts. |
| `tests/test_data_loader.py` | Required columns present; ≥7 case studies loaded; `source_citation_key` never blank; no duplicate `incident_id`; JBS Foods present; malformed CSVs (missing columns / missing citation key) raise `DatasetValidationError`; citation-key resolution works. |
| `tests/test_regression_scores.py` | **Published-results regression pins**: all seven ImpactScores from §11's table recomputed live from incidents.csv + weights.yaml and compared to the dissertation/presentation values; quartile thresholds (Q1/Median/Q3) and per-incident quartile labels pinned; H1/H2 coefficients and R² pinned (β₁=-52.42d/R²=0.378 n=7; β₁=-$477.125M/R²=0.316 n=6); anti-double-counting guard asserting no industry α equals its own incident's financial_loss/downtime implied rate and that Manufacturing/Healthcare/Automotive-IT Services alphas remain null fallbacks. |

**Result as of last run (2026-08-24):** 132/132 passed. (Historical snapshots:
41/41 on 2026-07-21, 58/58 on 2026-08-06, 115/115 on 2026-08-22 — the suite has
grown with each feature pass; see §10, §11 and §12.)

## 2. `scripts/build_dataset.py` (dataset integrity check)

Run with `python scripts/build_dataset.py`. Confirms: schema present, every row
produces a valid `IncidentInput`, every `source_citation_key` resolves against
`data/sources.csv`, and prints a Verified/Estimated row-count summary.

**Result as of last run (2026-08-22):** All checks passed — 7 case studies, 28
sources, 1 Verified row, 6 Estimated rows.

## 3. Headless end-to-end checks (Streamlit `AppTest`)

The Assessment → Results → Graphs → About flow was driven programmatically (no
browser) using Streamlit's `AppTest` harness, within a full `app.py` multipage
session so page navigation and chart rendering both resolve correctly:

- **Case-study path** (JBS Foods): `impact_score = $545,240,000`, risk `High`
  — matches `tests/test_calculator.py`'s independently hand-computed value
  exactly.
- **Case-study path** (Change Healthcare, the largest/most extreme case):
  `impact_score = $2,965,135,214.63`, risk `Critical` — matches an independent
  manual recalculation.
- **Custom incident path** (Manufacturing, 100h downtime, $2M recovery cost,
  5,000 records leaked, High sensitivity): `impact_score = $16,896,809.90`,
  risk `Medium` — hand-verified against the α/leakage/RC formula term by term.
- **Graphs page** (fresh session, all 5 chart tabs + H1/H2 panel): no
  exceptions.
- **About page** (fresh session, all 5 assumption expanders + sources table):
  no exceptions.

## 4. Live browser checks (Playwright + Chromium)

In addition to AppTest, the running dashboard (`streamlit run app.py`) was
driven with a real headless browser for full end-to-end confidence, including
actual DOM clicks (not simulated widget state) and visual screenshots at every
step. Screenshots are in `docs/screenshots/`.

- Clicked through Home → Assessment → **Run Assessment** → Results in a real
  browser session; confirmed the score, risk badge, and breakdown chart render
  correctly and match the AppTest/pytest figures.
- Clicked through all 5 Graphs tabs (Industry, Downtime, Financial Loss, Risk
  Distribution, Ranking) and confirmed each Plotly chart renders with correct
  data, colors, legends, and value labels.
- Confirmed the custom-incident form (all fields, both radio modes) renders
  and submits correctly.

## 5. Bugs found and fixed during this testing pass

Testing surfaced five real defects, all fixed and re-verified (not just
cosmetic — each affected correctness or blocked a core feature):

1. **matplotlib chart rendering was blocked entirely** — `ImportError: DLL
   load failed... An Application Control policy has blocked this file` on
   every chart. Root-caused to a Windows security policy blocking
   matplotlib's compiled `_backend_agg` DLL (reproduced in a bare Python
   script and a fresh venv outside the project — not a code bug). **Fix:**
   replaced matplotlib with Plotly (`riqf/charts.py` rewritten) — Plotly
   renders client-side via `plotly.js` with no compiled backend to import, so
   this class of failure cannot recur. See `docs/architecture.md` § "Why
   Plotly, not matplotlib".
2. **Card containers rendered as empty boxes floating above unstyled
   content** — `st.markdown('<div class="riqf-card">')` opened in one call and
   `"</div>"` closed in a later call never actually wraps the widgets
   rendered in between, because Streamlit renders each `st.markdown()` call as
   its own isolated DOM block. **Fix:** replaced every such pattern with
   `st.container(border=True)`, Streamlit's real wrapping primitive, across
   `app.py` and all four pages.
3. **Double-counting in the RIQF formula for 3 of 6 industries** — α
   (production loss ratio) for Manufacturing, Healthcare, and
   Automotive-IT Services had been derived by dividing a case study's own
   total incident cost by its own downtime. Applying that α back to the same
   incident reproduced almost its entire real-world cost via the `TTR × α`
   term alone, with `RC` (often the same underlying figure) added on top —
   silently ~doubling several ImpactScores (e.g. Norsk Hydro: $150M shown vs.
   $75M actually reported) and badly distorting others via cross-contamination
   (HSE Ireland inherited Change Healthcare's α, producing a TTR term 53x its
   own real reported cost). Found by inspecting the live "Industry Comparison"
   chart, which showed an implausible $5.17bn Healthcare average. **Fix:**
   removed the three circular derivations from `config/weights.yaml` (now
   documented as `REMOVED_double_counting` with the full calculation shown),
   falls back to a global default sourced from MGM's directly-reported (not
   implied) revenue-loss rate. See `config/weights.yaml` and the About page.
4. **A stray "undefined" rendered inside the Results page breakdown chart** —
   an empty Plotly title dict serializes with `title.text` as JS `undefined`,
   which Streamlit's Plotly theming layer stringified and displayed literally.
   **Fix:** `riqf/theme.py`'s `plotly_layout()` now always passes a real
   (possibly empty) string for `title.text`.
5. **Dollar amounts in on-screen text were mangled by Streamlit's LaTeX
   parser** — `st.markdown`/`st.write`/`st.caption` treat a pair of bare `$`
   as inline-math delimiters; several config-derived derivation notes and the
   generated summary report contain multiple `$` amounts, which caused entire
   sentences to render as a garbled italic equation with stripped spacing
   (e.g. "8,760hours"). **Fix:** added `riqf/theme.py::md_safe()` (escapes
   `$` → `\$`) and applied it at every on-screen display point (About page
   assumption text, Assessment page captions, Graphs page H1/H2 summaries,
   Results page report preview). The downloadable report file deliberately
   uses the *unescaped* text, since a plain-text/markdown viewer should see a
   clean `$`, not a backslash.
6. **Ranking chart's top value label was clipped at the chart edge** — the
   longest "outside" bar-value label for the largest case study extended past
   the plot's x-axis range. **Fix:** `impact_score_ranking_chart()` now pads
   the x-axis range with ~18% headroom.

## 6. Manual dashboard checklist

| Test ID | Page | Steps | Expected | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T01 | Home | Load app | Hero, formula card, metrics, nav cards render | Confirmed (AppTest + live screenshot) | Pass |
| T02 | Assessment | Select "JBS Foods" case study, Run Assessment | Redirects to Results with correct ImpactScore | Confirmed (real browser click-through) | Pass |
| T03 | Assessment | Custom incident, leave organization blank, submit | Inline validation error shown, no crash | Covered by `test_blank_organization_rejected` | Pass |
| T04 | Assessment | Custom incident, downtime = -5, submit | Inline validation error shown | Covered by `test_negative_downtime_rejected` | Pass |
| T05 | Assessment | Custom incident, all valid fields, submit | Redirects to Results | Confirmed via AppTest, hand-verified math | Pass |
| T06 | Assessment | Toggle Advanced alpha/beta override, re-run | Results reflect overridden values | Covered by `test_alpha_and_beta_overrides_are_respected` | Pass |
| T07 | Results | View after T02 | ImpactScore, risk badge, breakdown chart, report all render | Confirmed (live screenshot, no chart errors) | Pass |
| T08 | Results | Download report button | Non-empty `.md` file downloads, clean (unescaped) `$` | Code-reviewed; button wired to `report_to_bytes()` | Pass |
| T09 | Results | Visit directly (no prior Assessment run) | Warning shown, link back to Assessment, no crash | Code path unchanged from original AppTest pass | Pass |
| T10 | Graphs | Load page | All 5 chart tabs render correctly | Confirmed (live screenshots, all 5 tabs) | Pass |
| T11 | Graphs | Underlying data table | 7 rows shown, `risk_category` populated | Confirmed (live screenshot) | Pass |
| T12 | Graphs | H1/H2 panel | Summary text + coefficients shown, small-N warning visible | Confirmed via `run_stats_analysis.py` + live screenshot | Pass |
| T13 | About | Load page | Formula, 5 assumption expanders, sources table render cleanly (no LaTeX mangling) | Confirmed (live screenshot) | Pass |
| T14 | Navigation | Sidebar | All 5 pages reachable | Confirmed (live screenshots show sidebar on every page) | Pass |
| T15 | Navigation | `st.page_link`/`st.switch_page` | Correctly navigate to target page | Confirmed (AppTest + live click-through) | Pass |

~~**Known cosmetic nit:** the sidebar labelled the Home page "app".~~ **Resolved**
— the app was migrated from classic `pages/` auto-discovery to explicit
`st.navigation`/`st.Page` routing specifically to fix this and to enable the
sectioned, icon-labelled sidebar described in §7 below.

## 7. Sidebar redesign, theme system, and dark/light mode

A second pass covered the sidebar, overall color scheme, and a user-facing
light/dark toggle (see `docs/architecture.md` § "Visual design system" for the
full design rationale). Testing this surfaced its own defects, all fixed:

1. **`st.navigation` migration** — `app.py` became a router (single
   `set_page_config`, sidebar branding, sectioned `st.Page` navigation, theme
   toggle, footer); Home's content moved to `pages/0_Home.py`. Verified via
   `AppTest` across all 5 pages (fresh sessions) plus real Playwright
   click-through navigation — no exceptions, sidebar correctly shows
   `Home/Assessment/Results/Graphs/About` grouped under
   `Overview/Assess/Explore/Reference`.
2. **`st.segmented_control` emoji handling bug (test + app code)** — the
   toggle's options are `"☀️ Light"`/`"🌙 Dark"`; testing found (via a
   throwaway debug script) that `st.segmented_control` treats a leading emoji
   as a distinct icon and strips it from the value it hands back, so the
   theme_toggle's original `selected == options[1]` exact-match check never
   matched and dark mode silently never activated. **Fix:** match on
   `"dark" in selected.lower()` instead of exact equality — robust regardless
   of whether the emoji is stripped.
3. **Streamlit's own `--background-color`/`--secondary-background-color`/
   `--text-color` CSS custom properties do not reach every native widget** —
   verified with a headless-browser computed-style check: overriding these on
   `:root`/`.stApp` left text inputs, number inputs, and selectboxes
   completely unaffected by the dark-mode toggle (confirmed by inspecting
   actual computed `background-color`, not assumed). **Fix:** each was
   targeted directly by its stable `data-testid`
   (`stTextInputRootElement`, `stNumberInputContainer`,
   `stSelectbox [class*="ComboBox"]`, `stExpander` + `summary`, inline `code`
   spans) with explicit light/dark colors and `!important`.
4. **`st.dataframe` ignores all CSS (canvas-rendered)** — confirmed by toggling
   dark mode and checking: every `st.dataframe` table stayed white regardless
   of any CSS targeting attempted. Since Streamlit exposes no theme parameter
   for it, **every table in the app was switched to `st.table`** (plain HTML,
   fully themeable) — safe given all tables here are ≤27 rows with no
   interactive sort/filter dependency.
5. **`st.table` produced a table with a huge blank vertical gap** on the
   Assessment page's case-study preview — root-caused to the preview
   including all 20 raw columns, among them the long free-text `notes` field;
   an HTML table row's height is set by its tallest-wrapping cell, so the
   short-text columns rendered with mostly empty space above their content.
   **Fix:** curated a focused preview column subset (10 fields relevant to a
   quick "what am I about to score" glance) — a genuine pre-existing UX issue
   (showing all 20 columns was never a good preview), not just a dark-mode
   side effect.
6. **A stray "undefined" appeared in Plotly chart corners** — same root cause
   as the earlier `plotly_layout()` title fix (§5 item 4), reconfirmed here
   since chart theming was touched again for dark mode.
7. **`impact_score` and group-mean columns displayed raw unrounded floats**
   (e.g. `2965135214.6256`, an artefact of the sqrt-damped leakage
   calculation) in the Graphs page tables — cosmetic but unprofessional for a
   dissertation artefact. **Fix:** rounded to whole dollars for display only
   (full precision is retained wherever the value is actually used
   downstream, e.g. classification).

**Result:** all 5 pages verified exception-free in both light and dark mode
via `AppTest` (10 checks: 5 pages × light/dark, using fresh sessions to avoid
a known `AppTest`-harness-only artifact — see below) and via live Playwright
screenshots with real navigation clicks and a real dark-mode toggle click
(`docs/screenshots/light_*.png` / `dark_*.png`).

**Known `AppTest`-harness artifact (not a real app bug):** chaining
`switch_page` calls within a *single* `AppTest` Python session, after a page
with checkboxes (Assessment's Advanced overrides) has rendered, causes an
internal `KeyError` inside Streamlit's own `testing/v1/element_tree.py` when
serializing widget state for the *next* page — never inside this app's code.
Confirmed harness-only by testing the same navigation with a fresh `AppTest`
session per target page (works cleanly) and via a live browser (works
cleanly) — a real user's browser session does not re-serialize widget state
this way. Documented for anyone re-running these tests so they don't chase a
phantom bug.

## 8. Requirements.docx Step 13–20 alignment audit

A line-by-line check of the artefact requirements (Requirements.docx, Phase 6,
Steps 13–20) against the built tool:

| Step | Requirement | Status |
|---|---|---|
| 13 | Design: system workflow, UI, dashboard layout, input fields, output section | Met — `docs/architecture.md` §"Data flow", Assessment (inputs), Results (outputs) |
| 14 | Environment: Python, Pandas, NumPy, Matplotlib, Streamlit, Scikit-learn | Partially met — see deviation note below |
| 15 | Backend: data loading, data processing, RIQF calculation, risk classification modules | Met — `riqf/data_loader.py`, `data_processor.py`, `calculator.py`, `classifier.py` |
| 16 | Dashboard pages: Home, Assessment, Results, Graphs, About | Met — exactly these 5 pages |
| 17 | Accept→Process→Calculate→Classify→Display→Charts→Report flow | Met — `docs/architecture.md` §"Data flow" traces each arrow to its code |
| 18 | Bar, Pie, Line charts; industry/downtime/financial-loss/risk-category visualizations | **Gap found and fixed** — see below |
| 19 | Testing: input validation, calculations, dashboard, navigation, reports, graphs | Met — §1–7 above |
| 20 | Docs: architecture, workflow, tech stack, features, screenshots, testing, user guide | Met — `docs/architecture.md`, `docs/testing_report.md`, `docs/user_guide.md`, `docs/screenshots/` |

**Gap found (Step 18):** the chart set had bar charts (industry, downtime,
financial loss, ranking) and a pie/donut chart (risk category distribution),
but no **line chart** — the requirement explicitly lists Bar/Pie/Line as the
three chart types. **Fix:** added `impact_score_trend_chart()` to
`riqf/charts.py` (a line+marker chart plotting each case study's ImpactScore
against its incident year, chronologically ordered) and wired it in as a 6th
tab ("📉 Trend") on `pages/3_Graphs.py`. Verified via live Playwright
screenshot in both light and dark mode
(`docs/screenshots/light_graphs_trend.png`, `dark_graphs_trend.png`) — renders
correctly, no console errors, all 41 pytest tests still pass.

**Deviation (Step 14), pre-existing and already documented:** the requirement
list names Matplotlib specifically. This project uses **Plotly** instead — a
deliberate substitution, not an oversight, because Matplotlib's compiled `Agg`
rendering backend was blocked outright by a Windows Application Control policy
on the development machine (`ImportError: DLL load failed`, reproduced outside
Streamlit and in a fresh venv). Plotly renders charts client-side via
`plotly.js`, has no compiled backend to import, and satisfies every chart-type
requirement in Step 18 (bar, pie/donut, line) plus the other required
libraries (Pandas, NumPy, Streamlit, Scikit-learn) are all used as specified.
Full justification in `docs/architecture.md` §"Why Plotly, not matplotlib" —
flagged here so it can be stated as a considered engineering decision in the
dissertation rather than left implicit.

## 9. Known limitations to state in the dissertation

- **n=7 case studies** — H1/H2 regression output is descriptive/illustrative, not
  inferentially robust (see `riqf/analysis.py` docstring and the About page).
- **NIST CSF maturity tiers are researcher-estimated**, not self-reported.
- **α/β weights are derived from mixed-quality public sources**; several are
  flagged `Estimated` rather than `Verified` in `data/processed/incidents.csv`,
  and three industries (Manufacturing, Healthcare, Automotive-IT Services)
  fall back to a global default after their original per-industry α was
  removed for double-counting (see `data/data_dictionary.md` and
  `config/weights.yaml`).
- **Risk classification thresholds are a self-defined scale** (normalized method)
  or sensitive to small-N (quartile method) — see `config/risk_thresholds.yaml`.

## 10. Feature extension pass (2026-08-06)

A broader project brief (beyond `Requirements.docx`'s original scope) asked for
file upload, additional informational input fields, three more comparison
charts, and a richer report with PDF export. Implemented without touching the
already-validated RIQF formula, weights, or classification logic — see
`docs/architecture.md` §"Custom fields are informational, not scored".

**Result as of last run (2026-08-06): 58/58 pytest tests passed** (41 original +
17 new).

| File | New coverage |
|---|---|
| `tests/test_data_processor.py` | Incident year out of range (past/future) rejected; negative estimated financial loss rejected; invalid incident severity rejected; optional fields default to `None` when omitted; `incident_input_from_row` picks up year/financial-loss/notes from a full dataset row. |
| `tests/test_calculator.py` | **Purity test** (`test_informational_fields_do_not_affect_impact_score`): varying incident_year/financial_loss_usd/incident_severity/additional_notes leaves `ttr_component`/`leakage_component`/`recovery_cost`/`impact_score` unchanged, while confirming the same fields ARE carried through onto `RIQFResult` for reporting. |
| `tests/test_data_loader.py` | `load_uploaded_dataset()`: alias-column normalization (e.g. "Company Name" → `organization`, "Downtime (Hours)" → `downtime_hours`); rejects a missing required column, an unsupported extension, a blank required value, and an empty (header-only) file. |
| `tests/test_report.py` (new file) | `generate_summary_report()` contains all required section headings (Organization Information, Input Summary, Calculated RIQF Score, Risk Category, Key Findings, Risk Interpretation, Recommended Improvements, Assessment Date) and reflects actual input values; the backup/segmentation-driven recommendation rules fire correctly for a "No/No" incident; `generate_pdf_report()` returns bytes starting with `%PDF` (skipped automatically if `fpdf2` isn't installed, via `PDF_AVAILABLE`). |

**Bug found and fixed during this pass:** fpdf2's `multi_cell(w=0, ...)` leaves
the cursor at the **right** margin after the text ends (not the left), so any
subsequent `multi_cell` call on the same line had zero width remaining and
raised `FPDFException: Not enough horizontal space to render a single
character` — reproduced in isolation with a 3-line debug script outside
Streamlit before fixing. **Fix:** every `multi_cell` call in
`riqf/report.py::generate_pdf_report()` now goes through a local `_mc()`
wrapper that passes `new_x="LMARGIN", new_y="NEXT"` explicitly, confirmed by
re-running the isolated repro script and the full pytest suite (58/58 passed).

**Headless end-to-end checks (Streamlit `AppTest`), this pass:** no browser
automation tool (Playwright/tmux) was available in this Windows dev
environment, so this pass's interactive verification used the same `AppTest`
harness as §3 above — real widget interactions (`.set_value()`, `.click()`,
`.upload()` equivalent via `file_uploader.set_value()`) and full script
reruns, driven from a script outside the pytest suite, one fresh `AppTest`
session per page per the known harness artifact noted in §7.

| Test ID | Page | Steps | Expected | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T16 | Assessment | Switch to "Upload incident file", upload `data/sample_upload_template.csv` unmodified | Preview table renders, Run Assessment succeeds, no exception, `last_result` populated | Confirmed via `AppTest`: 1 preview table rendered, no exception, `last_result in session_state` → `True` | Pass |
| T17 | Assessment | Upload a CSV with aliased headers ("Company Name", "Downtime (Hours)", "Recovery Cost") | Columns normalize correctly; assessment runs | Confirmed via `test_load_uploaded_dataset_normalizes_alias_columns` (unit) — not re-driven through the UI this pass | Pass |
| T18 | Assessment | Upload a CSV missing `recovery_cost_usd` | Clear inline error, no crash | Confirmed via `test_load_uploaded_dataset_rejects_missing_required_column` (unit) | Pass |
| T19 | Assessment | Custom incident: fill Incident Year=2024 / Estimated Financial Loss=$7.5M / Incident Severity=High / Additional Notes, run assessment | ImpactScore identical to the same inputs without these fields; fields appear verbatim in the Results report | Confirmed via `AppTest`: incident stored with all 4 fields set correctly; Results page markdown contains "Verification Test Org" and "2024"; purity also enforced by `test_informational_fields_do_not_affect_impact_score` | Pass |
| T20 | Results | Load Results with a stored assessment; check both download buttons | Markdown and PDF download buttons both present; report body contains all 6 new/renamed sections | Confirmed via `AppTest`: both `"⬇️ Download report (Markdown)"` and `"⬇️ Download report (PDF)"` present (`PDF_AVAILABLE=True` in this environment); all of Organization Information/Input Summary/Key Findings/Risk Interpretation/Recommended Improvements/Assessment Date found in rendered markdown | Pass |
| T21 | Graphs | Load page in light mode, then with `riqf_theme_mode="dark"` | All 9 chart tabs render (Industry, Downtime, Financial Loss, Recovery Cost, Maturity, Segmentation, Risk Distribution, Ranking, Trend), no exception in either mode | Confirmed via `AppTest`: 9 tabs found with correct labels, no exception in light or dark mode | Pass |

**Not verified this pass (recommend before final submission):** a real
browser open of a downloaded PDF to visually confirm layout/pagination — the
automated checks confirm valid `%PDF`-header bytes and correct section text,
but not visual rendering. Run `streamlit run app.py` locally and click through
once a browser is available.

## 11. Final verification pass (2026-08-22)

A final end-to-end readiness audit of the complete project folder was run
before handover. Everything below was executed fresh in this pass:

| Check | Command | Result |
|---|---|---|
| Full pytest suite | `python -m pytest -q` | **115/115 passed** (12.4s) |
| Dataset integrity | `python scripts/build_dataset.py` | All checks passed — 7 case studies, all citation keys resolve (28 sources), 1 Verified / 6 Estimated rows |
| H1/H2 statistics CLI | `python scripts/run_stats_analysis.py` | Correlation matrix, H1 (maturity vs. recovery days, negative coefficient, R²=0.38, n=7), H2 primary (segmentation vs. ImpactScore, negative coefficient, R²=0.32, n=6) all produced; extended H2 correctly reports insufficient data (n=3) with the documented caveat |
| E2E UI smoke test | `python scripts/smoke_test_ui.py` | **17/17 PASS** — app boots; Assessment (case-study mode, JBS Foods) → Results journey runs without exception; ImpactScore + component metrics + Markdown/PDF download buttons render; empty-state Results safe; Graphs and About pages load clean |

**Housekeeping fixed during this pass:**

- `requirements.txt`'s Streamlit pin was stale (`>=1.38`) relative to the
  code's use of the newer `width="stretch"` chart API / segmented control /
  `st.navigation` routing — bumped to `streamlit>=1.49`.
- The Home page's "Sources" metric was hardcoded to `"28"`; it now computes
  live from `data/sources.csv` so it can never silently drift from the data.
- Removed development log files (`streamlit_*.log`) and regenerated
  `__pycache__`/`.pytest_cache` artifacts from the project root.

**Status: artefact verified ready for submission/demonstration.**

## 12. Independent audit & reconciliation pass (2026-08-24)

A full external audit re-verified the entire repository against the
dissertation's presentation specification (formula, seven published
ImpactScores, quartile results, H1/H2 statistics, terminology, and academic
caveats), with every figure recomputed independently from the live
dataset → config → calculation → classification pipeline rather than trusted
from the UI.

**Reconciliation result — software and presentation agree, no forced values:**

| Check | Published value | Recomputed live | Match |
|---|---|---|---|
| JBS Foods ImpactScore | ≈ $545.24M | $545,240,000.00 | ✓ |
| Colonial Pipeline | ≈ $25.77M | $25,769,600.00 | ✓ |
| MGM Resorts | ≈ $94M | $94,000,000.00 | ✓ |
| Norsk Hydro | ≈ $251.4M | $251,400,000.00 | ✓ |
| Change Healthcare | ≈ $2.965B | $2,965,135,214.63 | ✓ |
| CDK Global | ≈ $159.4M | $159,400,000.00 | ✓ |
| HSE Ireland | ≈ $1.192B | $1,192,000,000.00 | ✓ |
| Quartiles Q1/Median/Q3 | ≈ $126.7M / $251.4M / $868.6M | $126,700,000 / $251,400,000 / $868,620,000 | ✓ |
| Quartile labels (CH/HSE Critical; JBS/Hydro High; CDK Medium; MGM/Colonial Low) | as listed | identical | ✓ |
| H1 | β₁≈-52.4 days/tier, R²≈0.38, n=7 | -52.4167, 0.3782, 7 | ✓ |
| H2 | β₁≈-$477.1M/step, R²≈0.32, n=6 | -$477,125,200, 0.3165, 6 | ✓ |

Also re-verified with zero findings needed: component breakdowns sum exactly to
each ImpactScore; the double-counting removals in `config/weights.yaml`
(Manufacturing/Healthcare/Automotive-IT Services) are intact and documented;
the sqrt-damped leakage model is applied and explained; informational fields
(year/financial loss/severity/notes) never affect the score; all 28 citation
keys resolve; row-by-row dataset audit against the presentation's per-incident
facts found no discrepancies; dashboard and CLI statistical outputs come from
the same `riqf.analysis` pipeline; no Streamlit imports exist in the scoring/
analysis core (`riqf/calculator.py`, `classifier.py`, `analysis.py`,
`data_processor.py`, `data_loader.py`, `config.py`).

**Defects found and fixed in this pass:**

1. **Excel upload advertised but broken at runtime** — the Assessment page's
   file uploader accepts `.xlsx`/`.xls` and its caption says so, but neither
   `openpyxl` (required by pandas for `.xlsx`) nor `xlrd` (for legacy `.xls`)
   was installed or listed in `requirements.txt`; every Excel upload failed
   with `Import openpyxl failed`. **Fix:** added `openpyxl>=3.1` and
   `xlrd>=2.0` to `requirements.txt`, installed them, verified the full
   upload path via a new unit test
   (`test_load_uploaded_dataset_accepts_xlsx`, skipped gracefully if openpyxl
   is ever absent) plus a manual BytesIO round-trip through
   `load_uploaded_dataset()`.
2. **`scripts/smoke_test_ui.py` broke on newer Streamlit / other machines** —
   it passed a relative `"app.py"` to `AppTest.from_file()`, which older
   Streamlit resolved against the CWD but Streamlit ≥1.62 resolves against the
   calling script's own directory (`scripts/`), so the smoke test crashed with
   `FileNotFoundError: scripts/app.py not found` in any fresh environment.
   Found immediately by running the suite from a brand-new venv (Streamlit
   1.62 vs. the dev venv's 1.59). **Fix:** resolve an absolute
   `PROJECT_ROOT / "app.py"` path from `__file__`; verified passing under both
   Streamlit versions.

**Regression coverage added in this pass** (`tests/test_regression_scores.py`,
16 tests): pins the seven published scores, quartile thresholds/labels, H1/H2
coefficients/R²/n, component-sum invariant for every dataset row, and three
anti-double-counting guards (no industry α may equal its own incident's
financial-loss/downtime implied rate; the three removed industries must stay
null-fallback; Norsk Hydro must not return to the historical ~$150M doubled
value). These turn the §11 table from a one-time verification into a
permanent executable spec.

**Result this pass:** 132/132 pytest (17 E2E AppTest checks also pass),
dataset validation clean, smoke test 17/17 PASS.

**Clean-environment deployment verification (this pass):** a brand-new virtual
environment was created outside the repository, populated solely with
`pip install -r requirements.txt`, and the full pytest suite (132/132), the
E2E smoke test (17/17), and a real `streamlit run app.py` server boot
(HTTP 200) were all executed against it — no reliance on the dev venv,
absolute Windows paths, or files outside the repository.
