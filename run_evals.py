#!/usr/bin/env python3
"""Golden evals — byte-stable output, PASS/FAIL counts, exit 1 on any FAIL.

Golden cases are hand-computed. Dataset checks use the seeded generator,
including an exact-add-up check of the decomposition on every record.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from consumption_variance import AccountMonth, decompose, decompose_many, generate_records, segment_bias, usage_per_seat

RESULTS: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append((name, ok, detail))


def close(a: float, b: float, tol: float = 1e-9) -> bool:
    return abs(a - b) <= tol


def main() -> int:
    # --- Golden case 1: expansion + rate rise (hand-computed) ---
    g1 = decompose(AccountMonth("G1", "2026-01", "SMB", 100, 120, 50.0, 55.0, ("seat_expansion",)))
    check("golden_expansion_total", close(g1.total_variance, 1600.0), f"{g1.total_variance:.2f}")
    check("golden_expansion_seat", close(g1.seat_effect, 1000.0), f"{g1.seat_effect:.2f}")
    check("golden_expansion_rate", close(g1.rate_effect, 500.0), f"{g1.rate_effect:.2f}")
    check("golden_expansion_interaction", close(g1.interaction_effect, 100.0), f"{g1.interaction_effect:.2f}")
    check("golden_expansion_sub", close(g1.expansion_effect, 1000.0) and close(g1.churn_effect, 0.0), "")

    # --- Golden case 2: full churn (hand-computed) ---
    g2_rec = AccountMonth("G2", "2026-01", "SMB", 50, 0, 40.0, 40.0, ("churn",))
    g2 = decompose(g2_rec)
    check("golden_churn_total", close(g2.total_variance, -2000.0), f"{g2.total_variance:.2f}")
    check("golden_churn_seat_is_churn_effect", close(g2.churn_effect, -2000.0) and close(g2.seat_effect, -2000.0), "")
    check("golden_churn_rate_and_interaction_zero", close(g2.rate_effect, 0.0) and close(g2.interaction_effect, 0.0), "")
    check("golden_churn_usage_per_seat_none", usage_per_seat(g2_rec) is None, "")

    # --- Golden case 3: unexplained rate drop ---
    g3 = decompose(AccountMonth("G3", "2026-01", "SMB", 80, 80, 30.0, 25.0, ()))
    check("golden_unexplained_rate_drop", g3.unexplained and close(g3.rate_effect, -400.0) and close(g3.total_variance, -400.0), "")
    g3b = decompose(AccountMonth("G3B", "2026-01", "SMB", 80, 80, 30.0, 25.0, ("rate_discount",)))
    check("golden_explained_rate_drop_not_flagged", not g3b.unexplained, "")

    # --- Dataset checks (seed 42, deterministic) ---
    records = generate_records(seed=42)
    results = decompose_many(records)
    check("dataset_size_24", len(records) == 24, f"{len(records)}")
    check("dataset_exact_add_up_every_record", all(r.check_identity() for r in results), "")
    check("dataset_seat_partition_every_record", all(r.check_seat_partition() for r in results), "")
    total = sum(r.total_variance for r in results)
    parts = sum(r.seat_effect for r in results) + sum(r.rate_effect for r in results) + sum(r.interaction_effect for r in results)
    check("dataset_exact_add_up_aggregate", close(parts, total), f"{parts:.2f} vs {total:.2f}")
    unexplained = [r for r in results if r.unexplained]
    # Scenarios rate_drop_unexplained + seat_loss_unexplained: 3 each in 24 records.
    check("dataset_unexplained_count_6", len(unexplained) == 6, f"{len(unexplained)}")
    churned = [r for r in results if r.is_full_churn]
    check("dataset_churn_count_3", len(churned) == 3, f"{len(churned)}")
    check("dataset_regeneration_identical", generate_records(seed=42) == records, "")
    bias = segment_bias(records)
    check("bias_table_3_segments", len(bias) == 3 and [b.segment for b in bias] == ["Enterprise", "Mid-Market", "SMB"], "")
    check("bias_table_sums_to_total", close(sum(b.variance_total for b in bias), total), "")

    passed = sum(1 for _, ok, _ in RESULTS if ok)
    failed = len(RESULTS) - passed
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f" ({detail})" if detail else ""))
    print(f"EVALS: {passed} passed, {failed} failed, {len(RESULTS)} total")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
