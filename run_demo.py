#!/usr/bin/env python3
"""Demo: decompose synthetic forecast-vs-actual consumption variance."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from consumption_variance import generate_records, decompose_many, segment_bias


def money(x: float) -> str:
    return f"${x:,.2f}"


def main() -> int:
    records = generate_records(seed=42)
    results = decompose_many(records)

    total = sum(r.total_variance for r in results)
    seat = sum(r.seat_effect for r in results)
    rate = sum(r.rate_effect for r in results)
    interaction = sum(r.interaction_effect for r in results)
    churn = sum(r.churn_effect for r in results)
    contraction = sum(r.contraction_effect for r in results)
    expansion = sum(r.expansion_effect for r in results)
    unexplained = [r for r in results if r.unexplained]

    print("Consumption Variance Analytics — demo (synthetic data, seed 42)")
    print(f"Accounts: {len(records)}  Month: {records[0].month}")
    print()
    print(f"Total variance:       {money(total)}")
    print(f"  Seat effect:        {money(seat)}")
    print(f"    churn:            {money(churn)}")
    print(f"    contraction:      {money(contraction)}")
    print(f"    expansion:        {money(expansion)}")
    print(f"  Rate effect:        {money(rate)}")
    print(f"  Interaction effect: {money(interaction)}")
    print(f"  Check (seat+rate+interaction - total): {money(seat + rate + interaction - total)}")
    print()
    print(f"Unexplained accounts flagged: {len(unexplained)}")
    for r in unexplained:
        print(f"  {r.account_id} ({r.segment}): variance {money(r.total_variance)}, no logged event")
    print()
    print("Segment forecast bias (the one bias table):")
    print(f"  {'Segment':<12} {'Accounts':>8} {'Forecast':>12} {'Actual':>12} {'Bias':>8}")
    for row in segment_bias(records):
        print(f"  {row.segment:<12} {row.accounts:>8} {money(row.forecast_total):>12} "
              f"{money(row.actual_total):>12} {row.bias_fraction:>+7.1%}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
