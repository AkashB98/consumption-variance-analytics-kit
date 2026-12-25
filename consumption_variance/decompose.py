"""Variance decomposition with an exact identity — no double counting.

Definitions (per account / month):
  forecast_consumption = forecast_seats * forecast_rate
  actual_consumption   = actual_seats   * actual_rate
  total_variance       = actual_consumption - forecast_consumption

Decomposition (exactly these three terms, nothing else):
  seat_effect        = (actual_seats - forecast_seats) * forecast_rate
  rate_effect        = forecast_seats * (actual_rate - forecast_rate)
  interaction_effect = (actual_seats - forecast_seats) * (actual_rate - forecast_rate)

Proof of exact add-up:
  seat + rate + interaction
    = dS*Rf + Sf*dR + dS*dR
    = (Sf + dS)*(Rf + dR) - Sf*Rf
    = actual - forecast = total_variance.  QED — by algebra, for every record.

Seat effect sub-effects (a partition of seat_effect, they sum to it):
  churn       — actual_seats == 0 and forecast_seats > 0
  contraction — 0 < actual_seats < forecast_seats
  expansion   — actual_seats > forecast_seats
  (flat seats contribute 0 and belong to none of the three)

Full churn is handled separately: usage per seat is undefined at zero
seats, so usage_per_seat() returns None there instead of dividing by zero
or inventing a 0 that looks like real usage.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AccountMonth:
    account_id: str
    month: str  # "YYYY-MM"
    segment: str  # e.g. "SMB", "Mid-Market", "Enterprise"
    forecast_seats: float
    actual_seats: float
    forecast_rate: float  # consumption revenue per seat per month
    actual_rate: float
    events: tuple[str, ...] = ()  # logged events, e.g. ("seat_expansion",)

    @property
    def forecast_consumption(self) -> float:
        return self.forecast_seats * self.forecast_rate

    @property
    def actual_consumption(self) -> float:
        return self.actual_seats * self.actual_rate


@dataclass(frozen=True)
class Decomposition:
    account_id: str
    month: str
    segment: str
    total_variance: float
    seat_effect: float
    rate_effect: float
    interaction_effect: float
    churn_effect: float
    contraction_effect: float
    expansion_effect: float
    is_full_churn: bool
    unexplained: bool

    def check_identity(self, tol: float = 1e-9) -> bool:
        parts = self.seat_effect + self.rate_effect + self.interaction_effect
        return abs(parts - self.total_variance) <= tol

    def check_seat_partition(self, tol: float = 1e-9) -> bool:
        parts = self.churn_effect + self.contraction_effect + self.expansion_effect
        # Flat-seat records have seat_effect == 0 and all sub-effects == 0.
        return abs(parts - self.seat_effect) <= tol


def usage_per_seat(record: AccountMonth, *, actual: bool = True) -> float | None:
    """Consumption per seat, or None when seats are zero (undefined).

    Full churn (actual_seats == 0) is the main case: there is no usage
    per seat to report, so callers must handle None explicitly.
    """
    seats = record.actual_seats if actual else record.forecast_seats
    if seats == 0:
        return None
    consumption = record.actual_consumption if actual else record.forecast_consumption
    return consumption / seats


def _is_unexplained(record: AccountMonth, total_variance: float) -> bool:
    # Local import-free implementation to avoid a circular import with flags.py;
    # flags.is_unexplained delegates here so there is one definition.
    return abs(total_variance) > 1e-9 and len(record.events) == 0


def decompose(record: AccountMonth) -> Decomposition:
    d_seats = record.actual_seats - record.forecast_seats
    d_rate = record.actual_rate - record.forecast_rate

    seat_effect = d_seats * record.forecast_rate
    rate_effect = record.forecast_seats * d_rate
    interaction_effect = d_seats * d_rate
    total_variance = record.actual_consumption - record.forecast_consumption

    is_churn = record.actual_seats == 0 and record.forecast_seats > 0
    is_contraction = 0 < record.actual_seats < record.forecast_seats
    is_expansion = record.actual_seats > record.forecast_seats

    return Decomposition(
        account_id=record.account_id,
        month=record.month,
        segment=record.segment,
        total_variance=total_variance,
        seat_effect=seat_effect,
        rate_effect=rate_effect,
        interaction_effect=interaction_effect,
        churn_effect=seat_effect if is_churn else 0.0,
        contraction_effect=seat_effect if is_contraction else 0.0,
        expansion_effect=seat_effect if is_expansion else 0.0,
        is_full_churn=is_churn,
        unexplained=_is_unexplained(record, total_variance),
    )


def decompose_many(records: list[AccountMonth]) -> list[Decomposition]:
    return [decompose(r) for r in records]
