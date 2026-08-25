"""CLI: validate/refresh data/processed/incidents.csv.

Run this after editing incidents.csv or sources.csv (e.g. after adding a new case
study) to catch schema problems before they reach the dashboard. Also prints a
summary useful for sanity-checking the dataset (Requirements.docx Steps 7-9).

Usage:
    python scripts/build_dataset.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from riqf.data_loader import load_incidents, load_sources, resolve_citations  # noqa: E402
from riqf.data_processor import clean_dataframe, incident_input_from_row  # noqa: E402


def main() -> int:
    print("Validating data/processed/incidents.csv ...")
    try:
        df = load_incidents()
    except Exception as exc:  # noqa: BLE001
        print(f"FAILED: {exc}")
        return 1

    cleaned = clean_dataframe(df)
    if len(cleaned) != len(df):
        print(f"WARNING: {len(df) - len(cleaned)} duplicate incident_id row(s) found.")

    print(f"OK — {len(df)} case studies loaded, all required columns present.\n")

    print("Validating each row can build a valid IncidentInput (used by the calculator) ...")
    bad_rows = []
    for _, row in df.iterrows():
        try:
            incident_input_from_row(row)
        except Exception as exc:  # noqa: BLE001
            bad_rows.append((row["organization"], str(exc)))
    if bad_rows:
        print("FAILED for the following rows:")
        for org, err in bad_rows:
            print(f"  - {org}: {err}")
        return 1
    print("OK — every row produces a valid input.\n")

    print("Validating data/sources.csv and citation keys ...")
    sources_df = load_sources()
    missing_keys = []
    for _, row in df.iterrows():
        resolved = resolve_citations(row["source_citation_key"], sources_df)
        for r in resolved:
            if r["reference"] is None:
                missing_keys.append((row["organization"], r["citation_key"]))
    if missing_keys:
        print("FAILED — citation keys referenced in incidents.csv but missing from sources.csv:")
        for org, key in missing_keys:
            print(f"  - {org} references unknown key '{key}'")
        return 1
    print(f"OK — all citation keys resolve ({len(sources_df)} sources total).\n")

    print("Dataset summary:")
    print(f"  Case studies: {len(df)}")
    print(f"  Industries:   {sorted(df['industry'].unique().tolist())}")
    print(f"  Years:        {sorted(df['year'].unique().tolist())}")
    print(f"  Verified rows:  {(df['data_confidence'] == 'Verified').sum()}")
    print(f"  Estimated rows: {(df['data_confidence'] == 'Estimated').sum()}")

    print("\nAll checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
