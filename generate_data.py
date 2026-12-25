#!/usr/bin/env python3
"""Generate the seeded synthetic dataset as CSV. Deterministic for seed 42."""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from consumption_variance import generate_records

OUT = Path(__file__).parent / "data" / "sample.csv"
FIELDS = ["account_id", "month", "segment", "forecast_seats", "actual_seats",
          "forecast_rate", "actual_rate", "events"]


def main() -> int:
    records = generate_records(seed=42)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in records:
            w.writerow({
                "account_id": r.account_id, "month": r.month, "segment": r.segment,
                "forecast_seats": f"{r.forecast_seats:.0f}", "actual_seats": f"{r.actual_seats:.0f}",
                "forecast_rate": f"{r.forecast_rate:.2f}", "actual_rate": f"{r.actual_rate:.2f}",
                "events": ";".join(r.events),
            })
    print(f"wrote {len(records)} records to {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
