"""Segment forecast bias — ONE small table, nothing more.

Bias for a segment = sum(actual - forecast) / sum(forecast), expressed as
a fraction. Positive means the segment consumed above forecast (forecast
was low); negative means it consumed below forecast (forecast was high).
"""
from __future__ import annotations

from dataclasses import dataclass

from .decompose import AccountMonth


@dataclass(frozen=True)
class BiasRow:
    segment: str
    accounts: int
    forecast_total: float
    actual_total: float
    variance_total: float
    bias_fraction: float  # variance_total / forecast_total, 0.0 if forecast is 0


def segment_bias(records: list[AccountMonth]) -> list[BiasRow]:
    """Return one row per segment, sorted by segment name (deterministic)."""
    by_segment: dict[str, list[AccountMonth]] = {}
    for r in records:
        by_segment.setdefault(r.segment, []).append(r)
    rows: list[BiasRow] = []
    for segment in sorted(by_segment):
        group = by_segment[segment]
        forecast = sum(r.forecast_consumption for r in group)
        actual = sum(r.actual_consumption for r in group)
        variance = actual - forecast
        rows.append(BiasRow(
            segment=segment,
            accounts=len(group),
            forecast_total=forecast,
            actual_total=actual,
            variance_total=variance,
            bias_fraction=(variance / forecast) if forecast != 0 else 0.0,
        ))
    return rows
