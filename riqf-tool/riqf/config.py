"""Loads and validates config/weights.yaml and config/risk_thresholds.yaml into
typed, easy-to-use objects. No Streamlit dependency - importable from scripts,
tests, or dashboard pages alike."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"
DATA_DIR = PROJECT_ROOT / "data"

DEFAULT_WEIGHTS_PATH = CONFIG_DIR / "weights.yaml"
DEFAULT_RISK_THRESHOLDS_PATH = CONFIG_DIR / "risk_thresholds.yaml"
DEFAULT_INCIDENTS_PATH = DATA_DIR / "processed" / "incidents.csv"
DEFAULT_SOURCES_PATH = DATA_DIR / "sources.csv"


@dataclass
class AlphaEntry:
    """A single industry's production-loss-ratio (alpha) figure and its provenance."""

    value_usd_per_hour: Optional[float]
    derivation_method: str
    derivation_note: str
    source_citation_key: Optional[str]


@dataclass
class WeightsConfig:
    global_default_alpha_usd_per_hour: float
    global_default_derivation_note: str
    alpha_by_industry: dict[str, AlphaEntry]
    beta_default_usd_per_record: float
    beta_derivation_method: str
    beta_derivation_note: str
    beta_source_citation_key: str
    leakage_method: str
    leakage_sensitivity_multipliers: dict[str, float]
    leakage_justification_note: str

    def get_alpha(self, industry: Optional[str], override: Optional[float] = None) -> float:
        """Resolve alpha: explicit override > industry-specific value > global default."""
        if override is not None:
            return override
        entry = self.alpha_by_industry.get(industry) if industry else None
        if entry is not None and entry.value_usd_per_hour is not None:
            return entry.value_usd_per_hour
        return self.global_default_alpha_usd_per_hour

    def get_beta(self, override: Optional[float] = None) -> float:
        if override is not None:
            return override
        return self.beta_default_usd_per_record

    def get_sensitivity_multiplier(self, sensitivity_level: Optional[str]) -> float:
        if not sensitivity_level:
            return 0.0
        return self.leakage_sensitivity_multipliers.get(sensitivity_level, 0.0)


@dataclass
class RiskBand:
    label: str
    max_score: float


@dataclass
class RiskThresholdsConfig:
    default_method: str
    normalized_log_scale: bool
    normalized_range_min_usd: float
    normalized_range_max_usd: float
    normalized_bands: list[RiskBand] = field(default_factory=list)
    normalized_derivation_note: str = ""
    quartile_derivation_note: str = ""


def load_weights(path: Path = DEFAULT_WEIGHTS_PATH) -> WeightsConfig:
    """Load and validate config/weights.yaml."""
    with open(path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    alpha_raw = raw["alpha"]
    by_industry: dict[str, AlphaEntry] = {}
    for industry, entry in alpha_raw["by_industry"].items():
        by_industry[industry] = AlphaEntry(
            value_usd_per_hour=entry.get("value_usd_per_hour"),
            derivation_method=entry.get("derivation_method", ""),
            derivation_note=entry.get("derivation_note", ""),
            source_citation_key=entry.get("source_citation_key"),
        )

    beta_raw = raw["beta"]
    leakage_raw = raw["leakage_scaling"]

    config = WeightsConfig(
        global_default_alpha_usd_per_hour=float(alpha_raw["global_default_usd_per_hour"]),
        global_default_derivation_note=alpha_raw.get("global_default_derivation_note", ""),
        alpha_by_industry=by_industry,
        beta_default_usd_per_record=float(beta_raw["default_usd_per_record"]),
        beta_derivation_method=beta_raw.get("derivation_method", ""),
        beta_derivation_note=beta_raw.get("derivation_note", ""),
        beta_source_citation_key=beta_raw.get("source_citation_key", ""),
        leakage_method=leakage_raw["method"],
        leakage_sensitivity_multipliers={
            k: float(v) for k, v in leakage_raw["sensitivity_multipliers"].items()
        },
        leakage_justification_note=leakage_raw.get("justification_note", ""),
    )

    if config.global_default_alpha_usd_per_hour <= 0:
        raise ValueError("global_default_usd_per_hour must be positive")
    if config.beta_default_usd_per_record <= 0:
        raise ValueError("beta default_usd_per_record must be positive")

    return config


def load_risk_thresholds(path: Path = DEFAULT_RISK_THRESHOLDS_PATH) -> RiskThresholdsConfig:
    """Load and validate config/risk_thresholds.yaml."""
    with open(path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    normalized_raw = raw["normalized"]
    bands = [
        RiskBand(label=b["label"], max_score=float(b["max_score"]))
        for b in normalized_raw["bands"]
    ]
    bands.sort(key=lambda b: b.max_score)

    config = RiskThresholdsConfig(
        default_method=raw["default_method"],
        normalized_log_scale=bool(normalized_raw["log_scale"]),
        normalized_range_min_usd=float(normalized_raw["reference_range_usd"]["min"]),
        normalized_range_max_usd=float(normalized_raw["reference_range_usd"]["max"]),
        normalized_bands=bands,
        normalized_derivation_note=normalized_raw.get("derivation_note", ""),
        quartile_derivation_note=raw.get("quartile", {}).get("derivation_note", ""),
    )

    if config.default_method not in ("quartile", "normalized"):
        raise ValueError(f"Unknown default_method: {config.default_method}")
    if config.normalized_range_min_usd >= config.normalized_range_max_usd:
        raise ValueError("normalized reference_range_usd.min must be < .max")
    if not config.normalized_bands:
        raise ValueError("risk_thresholds.yaml normalized.bands must not be empty")

    return config
