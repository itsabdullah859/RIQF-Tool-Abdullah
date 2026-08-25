# RIQF Assessment & Visualization Tool

A Python/Streamlit implementation of the **Ransomware Impact Quantification
Framework (RIQF)**:

```
ImpactScore = (TTR x alpha) + (L x beta) + RC
```

Artefact component (40%) of an MSc Applied Research Project at Dublin Business
School, researching the JBS Foods (2021) ransomware attack.

## Quick start

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Structure

- `app.py` + `pages/` — Streamlit dashboard (Home, Assessment, Results, Graphs, About)
- `riqf/` — framework-agnostic backend (config, data loading/processing, RIQF
  calculator, risk classifier, charts, reports, statistical analysis)

Assessment supports three input modes (a curated case study, a custom what-if
form, or an uploaded CSV/Excel file — see `data/sample_upload_template.csv`),
and Results offers both Markdown and PDF report downloads (via `fpdf2`).
- `config/` — `weights.yaml` (alpha/beta) and `risk_thresholds.yaml` (risk bands),
  each with sourced derivation notes
- `data/` — `processed/incidents.csv` (7 researched case studies), `sources.csv`
  (citations), `data_dictionary.md`
- `scripts/` — `build_dataset.py` (dataset validation), `run_stats_analysis.py`
  (H1/H2 CLI)
- `tests/` — pytest suite for the backend package
- `docs/` — architecture, user guide, testing report

See `docs/user_guide.md` for the full walkthrough and `docs/architecture.md` for
design rationale.

## Testing

```
python -m pytest -v
```

## Known limitations

Small sample size (n=7), researcher-estimated NIST maturity tiers, and derived
(not directly observed) alpha/beta weights — all stated explicitly on the app's
About page and in `data/data_dictionary.md`.
