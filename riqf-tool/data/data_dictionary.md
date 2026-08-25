# Data Dictionary — `data/processed/incidents.csv`

Master case-study dataset for the RIQF Assessment & Visualization Tool. One row per
publicly documented ransomware incident. All figures are compiled from public sources
listed in `data/sources.csv` — none are fabricated. Where a precise figure was not
publicly available, the row is marked `data_confidence = Estimated` and the `notes`
column explains how the value was derived or approximated.

## Columns

| Column | Type | Description |
|---|---|---|
| `incident_id` | int | Primary key, sequential. |
| `organization` | string | Organization name at time of incident. |
| `industry` | categorical | One of: `Food & Agriculture`, `Energy`, `Hospitality-Gaming`, `Manufacturing`, `Healthcare`, `Automotive-IT Services`. Used to key `config/weights.yaml` industry-specific α. |
| `year` | int | Year the incident occurred. |
| `country_region` | string | Primary affected region(s). |
| `ransomware_family` | string, nullable | Named ransomware strain/group, where attributed. |
| `downtime_hours` | float | **TTR input to the RIQF formula.** Hours of operational shutdown/critical-system unavailability. Where an exact figure wasn't published, derived from reported day counts (see `notes`) and flagged `Estimated`. |
| `recovery_time_days` | float | Full IT/systems recovery duration — broader than `downtime_hours` (e.g. includes gradual restoration after operations resume). Used as the regression target for H1 (maturity vs. recovery time). |
| `recovery_cost_usd` | float | **RC input to the RIQF formula.** Direct expenses: ransom + IT recovery + legal, where reported. |
| `ransom_paid_usd` | float | Subset of `recovery_cost_usd` specifically paid as ransom (0 if refused/not paid). |
| `financial_loss_total_usd` | float, nullable | Broader reported business/revenue loss, where available. Used to cross-check/derive α (production loss ratio) in `config/weights.yaml`. Blank where no robust public total was found — **never guessed**. |
| `records_leaked` | int, nullable | Raw count of records exfiltrated/exposed, where an official figure exists. Blank (not 0) where a leak occurred but no official count was published — see `notes`. 0 means no leak occurred. |
| `data_sensitivity_level` | categorical | `None` / `Low` / `Medium` / `High` / `Critical`. Qualitative modifier feeding the leakage-scaling calculation (see `config/weights.yaml`). |
| `backup_status` | categorical | `No` / `Partial` / `Full` / `Unknown`. |
| `network_segmentation` | categorical | `No` / `Partial` / `Yes` / `Unknown`. |
| `cybersecurity_maturity_nist` | int 1-4, nullable | Approximate NIST CSF tier (1 = Partial, 2 = Risk Informed, 3 = Repeatable, 4 = Adaptive). **None of these organizations published an official NIST CSF self-assessment** — every value here is the research team's own estimate from qualitative reporting (patch hygiene, MFA presence, segmentation, incident response maturity described in press coverage). Treat as illustrative, not authoritative; re-derive/justify explicitly in the dissertation Methodology chapter. |
| `data_confidence` | categorical | `Verified` (key figures directly reported by a primary/authoritative source) or `Estimated` (derived, approximated, or based on conflicting sources — see `notes` for method). |
| `source_citation_key` | string, never blank | Pipe-separated (`\|`) list of keys into `data/sources.csv`. |
| `last_verified_date` | date | When the sources were last checked (this research pass: 2026-07-21). |
| `notes` | string | Free text: estimation method, source disagreements, caveats. **Read this before citing any figure in the dissertation.** |

## How to add a new incident row

1. Add a row to `incident_id`+1 with all columns populated (use blank, not a guess, for
   unknown numeric fields).
2. Add every source you used to `data/sources.csv` with a unique `citation_key`, in
   Harvard format.
3. Set `data_confidence` honestly — `Verified` only if the key figures (downtime,
   recovery cost) come directly from a primary/authoritative source, not a third-party
   estimate.
4. Explain in `notes` how any `Estimated` figure was derived.
5. Re-run `scripts/build_dataset.py` to validate the file (schema check, no blank
   `source_citation_key`, numeric columns non-negative) before using it in the app.

## Known limitations (state these in the dissertation Discussion/Limitations section)

- **N=7.** Any correlation/regression run against this dataset (H1/H2) is descriptive/
  illustrative, not inferentially robust. See `docs/testing_report.md` and the About
  page in the app for the same caveat surfaced to the user.
- **NIST maturity tiers are researcher-estimated**, not self-reported or independently
  audited, for every row. This is the single biggest defensibility gap — be ready to
  explain the estimation rationale in the viva (Requirements.docx Step 33).
- **Financial figures mix different accounting scopes** (direct cost vs. broader
  business/ecosystem loss vs. one-time expenses) — comparing `financial_loss_total_usd`
  across rows understates or overstates depending on what each source actually measured.
  See per-row `notes`.
- **HSE Ireland's recovery cost is the least precise figure in the dataset** — sources
  range from $48M (spent-to-date checkpoint) to a director-general warning of >$600M.
  Verify against the Irish Comptroller & Auditor General report
  (`IrishAuditReport2022` in `data/sources.csv`) before using in the final submission.
