import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from consumption_variance import AccountMonth, decompose, decompose_many, generate_records, segment_bias, usage_per_seat
from consumption_variance.flags import is_unexplained


class TestDecompositionIdentity(unittest.TestCase):
    def test_hand_computed_expansion(self):
        d = decompose(AccountMonth("A", "2026-01", "SMB", 100, 120, 50.0, 55.0, ("seat_expansion",)))
        self.assertEqual(d.seat_effect, 1000.0)
        self.assertEqual(d.rate_effect, 500.0)
        self.assertEqual(d.interaction_effect, 100.0)
        self.assertEqual(d.total_variance, 1600.0)
        self.assertTrue(d.check_identity())

    def test_identity_on_all_synthetic_records(self):
        for d in decompose_many(generate_records(seed=42)):
            self.assertTrue(d.check_identity(), d.account_id)
            self.assertTrue(d.check_seat_partition(), d.account_id)

    def test_seat_sub_effects_partition(self):
        # contraction
        d = decompose(AccountMonth("A", "2026-01", "SMB", 80, 60, 30.0, 30.0, ("seat_contraction",)))
        self.assertEqual(d.contraction_effect, -600.0)
        self.assertEqual(d.churn_effect, 0.0)
        self.assertEqual(d.expansion_effect, 0.0)
        # flat
        d = decompose(AccountMonth("A", "2026-01", "SMB", 80, 80, 30.0, 30.0, ()))
        self.assertEqual(d.seat_effect, 0.0)
        self.assertEqual(d.churn_effect + d.contraction_effect + d.expansion_effect, 0.0)

    def test_no_double_counting_interaction_separate(self):
        # Both seats and rate move: interaction must be its own term, not
        # folded into seat or rate.
        d = decompose(AccountMonth("A", "2026-01", "SMB", 10, 12, 10.0, 12.0, ("x",)))
        self.assertEqual((d.seat_effect, d.rate_effect, d.interaction_effect), (20.0, 20.0, 4.0))
        self.assertEqual(d.total_variance, 44.0)


class TestChurn(unittest.TestCase):
    def test_full_churn(self):
        rec = AccountMonth("A", "2026-01", "SMB", 50, 0, 40.0, 40.0, ("churn",))
        d = decompose(rec)
        self.assertTrue(d.is_full_churn)
        self.assertEqual(d.churn_effect, -2000.0)
        self.assertEqual(d.total_variance, -2000.0)

    def test_usage_per_seat_undefined_at_zero_seats(self):
        rec = AccountMonth("A", "2026-01", "SMB", 50, 0, 40.0, 40.0, ("churn",))
        self.assertIsNone(usage_per_seat(rec))
        live = AccountMonth("A", "2026-01", "SMB", 50, 25, 40.0, 40.0, ("x",))
        self.assertEqual(usage_per_seat(live), 40.0)


class TestUnexplained(unittest.TestCase):
    def test_rate_drop_no_event_flagged(self):
        rec = AccountMonth("A", "2026-01", "SMB", 80, 80, 30.0, 25.0, ())
        self.assertTrue(is_unexplained(rec))

    def test_rate_drop_with_event_not_flagged(self):
        rec = AccountMonth("A", "2026-01", "SMB", 80, 80, 30.0, 25.0, ("rate_discount",))
        self.assertFalse(is_unexplained(rec))

    def test_zero_variance_never_flagged(self):
        rec = AccountMonth("A", "2026-01", "SMB", 80, 80, 30.0, 30.0, ())
        self.assertFalse(is_unexplained(rec))

    def test_synthetic_unexplained_count(self):
        results = decompose_many(generate_records(seed=42))
        self.assertEqual(sum(1 for d in results if d.unexplained), 6)


class TestBiasTable(unittest.TestCase):
    def test_one_row_per_segment_sorted(self):
        rows = segment_bias(generate_records(seed=42))
        self.assertEqual([r.segment for r in rows], ["Enterprise", "Mid-Market", "SMB"])

    def test_bias_sums_to_total_variance(self):
        records = generate_records(seed=42)
        rows = segment_bias(records)
        total = sum(d.total_variance for d in decompose_many(records))
        self.assertAlmostEqual(sum(r.variance_total for r in rows), total, places=9)

    def test_bias_sign(self):
        records = [AccountMonth("A", "2026-01", "SMB", 10, 20, 10.0, 10.0, ("x",))]
        (row,) = segment_bias(records)
        self.assertAlmostEqual(row.bias_fraction, 1.0)


class TestDeterminism(unittest.TestCase):
    def test_same_seed_same_records(self):
        self.assertEqual(generate_records(seed=42), generate_records(seed=42))
        self.assertNotEqual(generate_records(seed=42), generate_records(seed=7))


if __name__ == "__main__":
    unittest.main()
