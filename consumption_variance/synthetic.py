"""Seeded, deterministic synthetic SaaS data. No real accounts, ever.

24 accounts, one month (2026-01). The scenario for each account cycles
by index so every effect is exercised, including silent (unexplained)
changes with no logged event. Magnitudes come from random.Random(seed),
so the same seed always produces byte-identical records.
"""
from __future__ import annotations

import random

from .decompose import AccountMonth

SEGMENTS = ("SMB", "Mid-Market", "Enterprise")
_BASE_SEATS = {"SMB": 12, "Mid-Market": 45, "Enterprise": 160}
_BASE_RATE = {"SMB": 49.0, "Mid-Market": 39.0, "Enterprise": 29.0}
# scenario cycle: expansion, contraction, churn, explained rate drop,
#                 unexplained rate drop, mixed expansion + rate rise,
#                 unexplained seat loss, flat
_SCENARIOS = (
    "expansion", "contraction", "churn", "rate_drop_explained",
    "rate_drop_unexplained", "mixed", "seat_loss_unexplained", "flat",
)


def generate_records(seed: int = 42, n_accounts: int = 24, month: str = "2026-01") -> list[AccountMonth]:
    rng = random.Random(seed)
    records: list[AccountMonth] = []
    for i in range(n_accounts):
        segment = SEGMENTS[i % len(SEGMENTS)]
        forecast_seats = float(_BASE_SEATS[segment] + rng.randint(-3, 3) * (1 if segment == "SMB" else 5))
        forecast_rate = _BASE_RATE[segment]
        scenario = _SCENARIOS[i % len(_SCENARIOS)]

        actual_seats = forecast_seats
        actual_rate = forecast_rate
        events: tuple[str, ...] = ()

        if scenario == "expansion":
            actual_seats = forecast_seats + rng.randint(2, 8)
            events = ("seat_expansion",)
        elif scenario == "contraction":
            actual_seats = max(1.0, forecast_seats - rng.randint(2, 8))
            events = ("seat_contraction",)
        elif scenario == "churn":
            actual_seats = 0.0
            # Rate held at forecast so churn lands entirely in the seat
            # (churn) effect; usage per seat is undefined at zero seats.
            actual_rate = forecast_rate
            events = ("churn",)
        elif scenario == "rate_drop_explained":
            actual_rate = forecast_rate - rng.choice((3.0, 5.0))
            events = ("rate_discount",)
        elif scenario == "rate_drop_unexplained":
            actual_rate = forecast_rate - rng.choice((3.0, 5.0))
            events = ()  # silent rate drop — must be flagged unexplained
        elif scenario == "mixed":
            actual_seats = forecast_seats + rng.randint(2, 6)
            actual_rate = forecast_rate + rng.choice((2.0, 4.0))
            events = ("seat_expansion", "rate_increase")
        elif scenario == "seat_loss_unexplained":
            actual_seats = max(1.0, forecast_seats - rng.randint(2, 6))
            events = ()  # silent seat loss — must be flagged unexplained
        elif scenario == "flat":
            events = ()

        records.append(AccountMonth(
            account_id=f"ACCT-{i + 1:03d}",
            month=month,
            segment=segment,
            forecast_seats=float(forecast_seats),
            actual_seats=float(actual_seats),
            forecast_rate=float(forecast_rate),
            actual_rate=float(actual_rate),
            events=events,
        ))
    return records
