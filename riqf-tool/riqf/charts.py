"""Interactive chart builders (Plotly), shared by pages/2_Results.py and
pages/3_Graphs.py.

Renders entirely client-side via plotly.js - no compiled rendering backend, so
these charts have no dependency on a native DLL (unlike matplotlib's Agg
backend, which this project moved away from after it was blocked by a Windows
Application Control policy in the deployment environment).

Color choices follow the project's validated design system (riqf/theme.py):
single-series magnitude bars use ONE hue (the x-axis labels already carry
category identity - coloring each bar differently would spend the identity
channel redundantly); risk category uses the fixed status palette since it is
a genuine state, not an arbitrary series; the multi-segment breakdown chart
uses three *contiguous* categorical slots so adjacent-pair CVD separation
holds. See docs/architecture.md for the full rationale.

Every function reads riqf.theme.get_chrome()/get_categorical() at call time
(not a module-level constant) so charts always match the viewer's current
light/dark mode - call these functions fresh on each page render, don't cache
a figure across a theme toggle.
"""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from riqf.theme import (
    STATUS,
    STATUS_ORDER,
    apply_axis_defaults,
    get_categorical,
    get_chrome,
    plotly_layout,
)


def _value_labels(values, fmt="${:,.0f}") -> list[str]:
    return [fmt.format(v) for v in values]


def industry_comparison_chart(scored_df: pd.DataFrame) -> go.Figure:
    """Bar chart: average ImpactScore by industry. Single hue (blue) - industry
    identity is already carried by the x-axis labels."""
    chrome, categorical = get_chrome(), get_categorical()
    grouped = scored_df.groupby("industry")["impact_score"].mean().sort_values(ascending=False)

    fig = go.Figure(
        go.Bar(
            x=grouped.index,
            y=grouped.values,
            marker=dict(color=categorical["blue"], line=dict(width=0)),
            text=_value_labels(grouped.values),
            textposition="outside",
            textfont=dict(size=11, color=chrome["text_secondary"]),
            hovertemplate="<b>%{x}</b><br>Avg. ImpactScore: $%{y:,.0f}<extra></extra>",
        )
    )
    fig.update_layout(**plotly_layout("Average RIQF ImpactScore by Industry"))
    apply_axis_defaults(fig, yaxis_title="ImpactScore (USD)", xaxis_title=None)
    fig.update_yaxes(tickprefix="$", tickformat="~s")
    fig.update_layout(margin=dict(l=60, r=30, t=60, b=90))
    return fig


def downtime_comparison_chart(scored_df: pd.DataFrame) -> go.Figure:
    """Bar chart: downtime hours per case study. Single hue (aqua); direct
    value labels are the low-contrast mitigation for this slot on a light
    surface (see theme.LOW_CONTRAST_SLOTS)."""
    chrome, categorical = get_chrome(), get_categorical()
    ordered = scored_df.sort_values("downtime_hours", ascending=False)

    fig = go.Figure(
        go.Bar(
            x=ordered["organization"],
            y=ordered["downtime_hours"],
            marker=dict(color=categorical["aqua"], line=dict(width=1, color=chrome["chart_surface"])),
            text=[f"{v:,.0f}h" for v in ordered["downtime_hours"]],
            textposition="outside",
            textfont=dict(size=11, color=chrome["text_secondary"]),
            hovertemplate="<b>%{x}</b><br>Downtime: %{y:,.0f} hours<extra></extra>",
        )
    )
    fig.update_layout(**plotly_layout("Downtime Comparison Across Case Studies"))
    apply_axis_defaults(fig, yaxis_title="Downtime (hours)", xaxis_title=None)
    fig.update_layout(margin=dict(l=60, r=30, t=60, b=90))
    return fig


def financial_loss_chart(scored_df: pd.DataFrame) -> go.Figure:
    """Bar chart: reported total financial loss per case study, where
    available. Single hue (violet)."""
    chrome, categorical = get_chrome(), get_categorical()
    data = scored_df.dropna(subset=["financial_loss_total_usd"]).sort_values(
        "financial_loss_total_usd", ascending=False
    )
    values_millions = data["financial_loss_total_usd"] / 1_000_000

    fig = go.Figure(
        go.Bar(
            x=data["organization"],
            y=values_millions,
            marker=dict(color=categorical["violet"], line=dict(width=0)),
            text=[f"${v:,.0f}M" for v in values_millions],
            textposition="outside",
            textfont=dict(size=11, color=chrome["text_secondary"]),
            hovertemplate="<b>%{x}</b><br>Financial loss: $%{y:,.0f}M<extra></extra>",
        )
    )
    fig.update_layout(**plotly_layout("Reported Total Financial Loss by Case Study"))
    apply_axis_defaults(fig, yaxis_title="Financial loss (USD millions)", xaxis_title=None)
    fig.update_layout(margin=dict(l=60, r=30, t=60, b=90))
    return fig


def recovery_cost_comparison_chart(scored_df: pd.DataFrame) -> go.Figure:
    """Bar chart: recovery cost (RC term of the formula) per case study. Single
    hue (orange) - organization identity is already carried by the x-axis labels."""
    chrome, categorical = get_chrome(), get_categorical()
    ordered = scored_df.sort_values("recovery_cost_usd", ascending=False)
    values_millions = ordered["recovery_cost_usd"] / 1_000_000

    fig = go.Figure(
        go.Bar(
            x=ordered["organization"],
            y=values_millions,
            marker=dict(color=categorical["orange"], line=dict(width=0)),
            text=[f"${v:,.1f}M" for v in values_millions],
            textposition="outside",
            textfont=dict(size=11, color=chrome["text_secondary"]),
            hovertemplate="<b>%{x}</b><br>Recovery cost: $%{y:,.1f}M<extra></extra>",
        )
    )
    fig.update_layout(**plotly_layout("Recovery Cost by Case Study"))
    apply_axis_defaults(fig, yaxis_title="Recovery cost (USD millions)", xaxis_title=None)
    fig.update_layout(margin=dict(l=60, r=30, t=60, b=90))
    return fig


def maturity_comparison_chart(scored_df: pd.DataFrame) -> go.Figure:
    """Bar chart: NIST CSF maturity tier (1-4) per case study, where estimated.
    Single hue (yellow); rows with a null maturity tier are dropped rather than
    plotted as 0, which would misleadingly read as 'below Partial'."""
    chrome, categorical = get_chrome(), get_categorical()
    data = scored_df.dropna(subset=["cybersecurity_maturity_nist"]).sort_values(
        "cybersecurity_maturity_nist", ascending=False
    )

    fig = go.Figure(
        go.Bar(
            x=data["organization"],
            y=data["cybersecurity_maturity_nist"],
            marker=dict(color=categorical["yellow"], line=dict(width=1, color=chrome["chart_surface"])),
            text=[f"Tier {v:.0f}" for v in data["cybersecurity_maturity_nist"]],
            textposition="outside",
            textfont=dict(size=11, color=chrome["text_secondary"]),
            hovertemplate="<b>%{x}</b><br>NIST CSF maturity tier: %{y}<extra></extra>",
        )
    )
    fig.update_layout(**plotly_layout("Cybersecurity Maturity (NIST CSF Tier) by Case Study"))
    apply_axis_defaults(fig, yaxis_title="NIST CSF maturity tier (1=Partial, 4=Adaptive)", xaxis_title=None)
    fig.update_yaxes(range=[0, 4.6], dtick=1)
    fig.update_layout(margin=dict(l=60, r=30, t=60, b=90))
    return fig


def segmentation_comparison_chart(scored_df: pd.DataFrame) -> go.Figure:
    """Bar chart: mean ImpactScore grouped by network segmentation status
    (No -> Partial -> Yes -> Unknown, a deliberate logical order rather than
    alphabetical or by-value, so the reader can see the No->Yes trend directly).
    Single hue (violet) - segmentation status here is the categorical axis
    itself, not a state needing the STATUS palette."""
    chrome, categorical = get_chrome(), get_categorical()
    order = ["No", "Partial", "Yes", "Unknown"]
    grouped = scored_df.groupby("network_segmentation")["impact_score"].mean()
    ordered_labels = [label for label in order if label in grouped.index]
    values_millions = [grouped[label] / 1_000_000 for label in ordered_labels]

    fig = go.Figure(
        go.Bar(
            x=ordered_labels,
            y=values_millions,
            marker=dict(color=categorical["violet"], line=dict(width=0)),
            text=[f"${v:,.0f}M" for v in values_millions],
            textposition="outside",
            textfont=dict(size=11, color=chrome["text_secondary"]),
            hovertemplate="<b>%{x}</b><br>Avg. ImpactScore: $%{y:,.0f}M<extra></extra>",
        )
    )
    fig.update_layout(**plotly_layout("Average ImpactScore by Network Segmentation Status"))
    apply_axis_defaults(fig, yaxis_title="Avg. ImpactScore (USD millions)", xaxis_title="Network segmentation")
    fig.update_layout(margin=dict(l=60, r=30, t=60, b=60))
    return fig


def risk_category_distribution_chart(scored_df: pd.DataFrame, category_col: str = "risk_category") -> go.Figure:
    """Donut chart: count of case studies per risk category, using the fixed
    status palette (risk category is a genuine state, not an arbitrary series)."""
    chrome = get_chrome()
    counts = scored_df[category_col].value_counts()
    ordered_labels = [label for label in STATUS_ORDER if label in counts.index]
    ordered_values = [counts[label] for label in ordered_labels]
    colors = [STATUS[label] for label in ordered_labels]

    fig = go.Figure(
        go.Pie(
            labels=ordered_labels,
            values=ordered_values,
            hole=0.55,
            marker=dict(colors=colors, line=dict(color=chrome["chart_surface"], width=2)),
            textinfo="label+percent",
            textfont=dict(size=12, color="#ffffff"),
            hovertemplate="<b>%{label}</b><br>%{value} case studies (%{percent})<extra></extra>",
            sort=False,
        )
    )
    fig.update_layout(**plotly_layout("Risk Category Distribution", show_legend=True))
    return fig


def impact_score_ranking_chart(scored_df: pd.DataFrame, category_col: str = "risk_category") -> go.Figure:
    """Horizontal bar chart: case studies ranked by ImpactScore, colored by
    risk category (status encoding - meaningful here since risk category is a
    derived classification, not directly readable from bar length alone)."""
    chrome = get_chrome()
    ordered = scored_df.sort_values("impact_score")
    values_millions = ordered["impact_score"] / 1_000_000

    fig = go.Figure()
    for label in STATUS_ORDER:
        mask = ordered[category_col] == label
        if not mask.any():
            continue
        fig.add_trace(
            go.Bar(
                y=ordered.loc[mask, "organization"],
                x=values_millions[mask],
                orientation="h",
                name=label,
                marker=dict(color=STATUS[label], line=dict(width=0)),
                text=[f"${v:,.0f}M" for v in values_millions[mask]],
                textposition="outside",
                textfont=dict(size=11, color=chrome["text_secondary"]),
                hovertemplate=f"<b>%{{y}}</b><br>ImpactScore: $%{{x:,.0f}}M<br>Risk: {label}<extra></extra>",
            )
        )
    fig.update_layout(**plotly_layout("Case Studies Ranked by RIQF ImpactScore", show_legend=True))
    apply_axis_defaults(fig, xaxis_title="ImpactScore (USD millions)", yaxis_title=None)
    # Headroom on the x-axis so the longest "outside" value label (the top bar,
    # closest to max) has room to render inside the plot area instead of being
    # clipped at the right edge.
    max_value = values_millions.max() if len(values_millions) else 0
    fig.update_xaxes(range=[0, max_value * 1.18])
    fig.update_layout(height=max(320, 60 * len(ordered)), margin=dict(l=140, r=70, t=60, b=50))
    return fig


def impact_score_trend_chart(scored_df: pd.DataFrame) -> go.Figure:
    """Line chart: RIQF ImpactScore by incident year, chronologically ordered.
    Single hue (blue) with markers - one series, so no legend/categorical
    color needed; point order along the x-axis (year) is what makes this a
    genuine trend rather than a categorical comparison (that's what the bar
    charts above are for)."""
    chrome, categorical = get_chrome(), get_categorical()
    ordered = scored_df.sort_values("year")
    values_millions = ordered["impact_score"] / 1_000_000

    fig = go.Figure(
        go.Scatter(
            x=ordered["year"],
            y=values_millions,
            mode="lines+markers+text",
            line=dict(color=categorical["blue"], width=2.5),
            marker=dict(color=categorical["blue"], size=9, line=dict(width=2, color=chrome["chart_surface"])),
            text=ordered["organization"],
            textposition="top center",
            textfont=dict(size=11, color=chrome["text_secondary"]),
            hovertemplate="<b>%{text}</b><br>Year: %{x}<br>ImpactScore: $%{y:,.0f}M<extra></extra>",
        )
    )
    fig.update_layout(**plotly_layout("RIQF ImpactScore Trend by Year"))
    apply_axis_defaults(fig, yaxis_title="ImpactScore (USD millions)", xaxis_title="Year")
    fig.update_xaxes(dtick=1, tickformat="d")
    fig.update_layout(margin=dict(l=60, r=30, t=60, b=50))
    return fig


def impact_score_breakdown_chart(ttr_component: float, leakage_component: float, recovery_cost: float) -> go.Figure:
    """Horizontal stacked bar for a single incident's Results page: TTR vs.
    leakage vs. recovery-cost contribution to the total ImpactScore. Three
    genuinely distinct components of one total -> contiguous categorical
    slots 1-2-3 (blue/green/magenta), not skipped around, to preserve the
    validated adjacent-pair CVD separation."""
    categorical = get_categorical()
    total = ttr_component + leakage_component + recovery_cost
    segments = [
        ("TTR x alpha (downtime)", ttr_component, categorical["blue"]),
        ("L x beta (leakage)", leakage_component, categorical["green"]),
        ("Recovery Cost", recovery_cost, categorical["magenta"]),
    ]

    fig = go.Figure()
    for name, value, color in segments:
        pct = (value / total * 100) if total else 0
        # A segment under ~8% of the total is too narrow for its label to fit
        # horizontally - Plotly falls back to rotating it vertically, which is
        # hard to read. Skip the inline label there; the exact $/% is already
        # shown in the metric cards below the chart and in the hover tooltip.
        show_inline_label = value > 0 and pct >= 8
        fig.add_trace(
            go.Bar(
                y=["ImpactScore"],
                x=[value],
                name=name,
                orientation="h",
                marker=dict(color=color, line=dict(width=0)),
                text=f"${value:,.0f} ({pct:.0f}%)" if show_inline_label else "",
                textposition="inside",
                insidetextanchor="middle",
                textfont=dict(size=12, color="#ffffff"),
                hovertemplate=f"<b>{name}</b><br>$%{{x:,.0f}} ({pct:.1f}%)<extra></extra>",
            )
        )
    fig.update_layout(**plotly_layout(show_legend=True))
    fig.update_layout(barmode="stack", height=200, margin=dict(l=20, r=20, t=20, b=40))
    apply_axis_defaults(fig)
    fig.update_xaxes(tickprefix="$", tickformat="~s", title=None)
    fig.update_yaxes(visible=False)
    return fig
