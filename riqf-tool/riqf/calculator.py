"""RIQF Calculation Module.

Implements: ImpactScore = (TTR x alpha) + (L x beta) + RC

Where:
  TTR   = downtime_hours
  alpha = Production Loss Ratio (USD/hour), from config/weights.yaml
  L     = leakage component, derived from records_leaked + data_sensitivity_level
  beta  = Exfiltration Weight (USD/record), from config/weights.yaml
  RC    = recovery_cost_usd

Framework-agnostic: no Streamlit imports, so this is directly pytest-able and
reusable from scripts/run_stats_analysis.py.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

import pandas as pd

from riqf.config import WeightsConfig
from riqf.data_processor import IncidentInput


@dataclass
class RIQFResult:
    organization: str
    industry: Optional[str]
    alpha_used: float
    beta_used: float
    leakage_method: str
    ttr_component: float
    leakage_component: float
    recovery_cost: float
    impact_score: float
    # Informational passthrough only - never read by any arithmetic above. See
    # IncidentInput in riqf/data_processor.py and the purity test in
    # tests/test_calculator.py.
    incident_year: Optional[int] = None
    financial_loss_usd: Optional[float] = None
    incident_severity: Optional[str] = None
    additional_notes: Optional[str] = None

    @property
    def ttr_pct(self) -> float:
        return _safe_pct(self.ttr_component, self.impact_score)

    @property
    def leakage_pct(self) -> float:
        return _safe_pct(self.leakage_component, self.impact_score)

    @property
    def recovery_cost_pct(self) -> float:
        return _safe_pct(self.recovery_cost, self.impact_score)


def _safe_pct(part: float, whole: float) -> float:
    if whole == 0:
        return 0.0
    return round((part / whole) * 100, 2)


def compute_leakage_component(
    records_leaked: int,
    data_sensitivity_level: str,
    beta: float,
    weights: WeightsConfig,
) -> float:
    """Compute the L x beta term using the leakage-scaling method configured in
    config/weights.yaml (default: sensitivity_weighted)."""
    method = weights.leakage_method

    if records_leaked <= 0:
        return 0.0

    if method == "raw_count":
        return records_leaked * beta

    if method == "log_scale":
        return math.log10(records_leaked + 1) * beta

    if method == "sensitivity_weighted":
        # sqrt-damped record count, not raw linear count: a mega-breach (e.g. 190M
        # records) applied linearly against beta would produce a leakage component
        # in the tens of billions - an order of magnitude above the entire
        # incident's reported total cost (see config/weights.yaml). sqrt damping
        # reflects that marginal harm per additional record falls off at scale
        # (consistent with IBM's own Cost of a Data Breach findings that mega
        # breaches have a materially lower cost-per-record than smaller ones),
        # while the sensitivity multiplier still lets qualitative data
        # sensitivity move the figure up/down.
        multiplier = weights.get_sensitivity_multiplier(data_sensitivity_level)
        return math.sqrt(records_leaked) * beta * multiplier

    raise ValueError(f"Unknown leakage_scaling method in weights.yaml: {method!r}")


def calculate_riqf(
    incident: IncidentInput,
    weights: WeightsConfig,
    alpha_override: Optional[float] = None,
    beta_override: Optional[float] = None,
) -> RIQFResult:
    """Compute the RIQF ImpactScore and component breakdown for a single incident."""
    alpha = weights.get_alpha(incident.industry, override=alpha_override)
    beta = weights.get_beta(override=beta_override)

    ttr_component = incident.downtime_hours * alpha
    leakage_component = compute_leakage_component(
        incident.records_leaked, incident.data_sensitivity_level, beta, weights
    )
    recovery_cost = incident.recovery_cost_usd
    impact_score = ttr_component + leakage_component + recovery_cost

    return RIQFResult(
        organization=incident.organization,
        industry=incident.industry,
        alpha_used=alpha,
        beta_used=beta,
        leakage_method=weights.leakage_method,
        ttr_component=ttr_component,
        leakage_component=leakage_component,
        recovery_cost=recovery_cost,
        impact_score=impact_score,
        incident_year=incident.incident_year,
        financial_loss_usd=incident.financial_loss_usd,
        incident_severity=incident.incident_severity,
        additional_notes=incident.additional_notes,
    )


def batch_calculate(df: pd.DataFrame, weights: WeightsConfig) -> pd.DataFrame:
    """Vectorized-ish scoring across every row of the incidents dataset. Returns a
    copy of df with ttr_component, leakage_component, recovery_cost, impact_score
    columns appended, for use by the Graphs page and stats analysis."""
    from riqf.data_processor import incident_input_from_row

    records = []
    for _, row in df.iterrows():
        incident = incident_input_from_row(row)
        result = calculate_riqf(incident, weights)
        records.append(
            {
                "incident_id": row["incident_id"],
                "ttr_component": result.ttr_component,
                "leakage_component": result.leakage_component,
                "recovery_cost_component": result.recovery_cost,
                "impact_score": result.impact_score,
                "alpha_used": result.alpha_used,
                "beta_used": result.beta_used,
            }
        )

    scores_df = pd.DataFrame(records)
    return df.merge(scores_df, on="incident_id", how="left")
