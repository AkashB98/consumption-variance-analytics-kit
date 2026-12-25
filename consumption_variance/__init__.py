"""Consumption variance analytics — synthetic data only, stdlib only."""
from .decompose import AccountMonth, Decomposition, decompose, decompose_many, usage_per_seat
from .synthetic import generate_records
from .bias import segment_bias, BiasRow
from .flags import is_unexplained

__all__ = [
    "AccountMonth", "Decomposition", "decompose", "decompose_many", "usage_per_seat",
    "generate_records", "segment_bias", "BiasRow", "is_unexplained",
]
__version__ = "0.1.0"
