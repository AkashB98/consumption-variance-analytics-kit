"""Unexplained-variance flag.

An account/month is unexplained when it has a non-zero variance and NO
matching logged event at all — for example a rate drop with no recorded
cause, or a seat loss nobody logged. Explained variance (any logged event
present) is not flagged, and zero variance is never flagged.
"""
from __future__ import annotations

from .decompose import AccountMonth, decompose


def is_unexplained(record: AccountMonth) -> bool:
    result = decompose(record)
    return result.unexplained


def unexplained_records(records: list[AccountMonth]) -> list[AccountMonth]:
    return [r for r in records if is_unexplained(r)]
