"""Offline tests for the extended consumer-credit table (no network calls)."""

from __future__ import annotations

import os
import sys
import unittest

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))

import fetch_bankstats_extended as ext  # noqa: E402


class ColumnLayoutTests(unittest.TestCase):
    def test_column_order_is_stable(self):
        self.assertEqual(ext.COLUMN_ORDER[0], "date")
        self.assertIn("cc_total_excl_student_gbp_m", ext.COLUMN_ORDER)
        self.assertIn("cc_total_incl_student_gbp_m", ext.COLUMN_ORDER)

    def test_series_mapping_covers_both_bases(self):
        self.assertEqual(ext.EXTENDED_SERIES["LPMBI2O"], "cc_total_excl_student_gbp_m")
        self.assertEqual(ext.EXTENDED_SERIES["LPMVZRI"], "cc_total_incl_student_gbp_m")
        # credit cards are published on both bases -> emitted once
        self.assertEqual(list(ext.EXTENDED_SERIES.values()).count("cc_credit_card_gbp_m"), 1)


class BasisConsistencyTests(unittest.TestCase):
    def test_identity_holds(self):
        df = pd.DataFrame(
            {
                "date": ["2026-09-30"],
                "cc_total_excl_student_gbp_m": [261086],
                "cc_credit_card_gbp_m": [83614],
                "cc_other_excl_student_gbp_m": [177472],
            }
        )
        self.assertEqual(ext.check_basis_consistency(df), [])

    def test_identity_break_is_reported(self):
        df = pd.DataFrame(
            {
                "date": ["2026-09-30"],
                "cc_total_excl_student_gbp_m": [261086],
                "cc_credit_card_gbp_m": [83614],
                "cc_other_excl_student_gbp_m": [100000],
            }
        )
        self.assertEqual(ext.check_basis_consistency(df), ["2026-09-30"])

    def test_missing_values_are_skipped(self):
        df = pd.DataFrame(
            {
                "date": ["2026-10-31", "2026-11-30"],
                "cc_total_excl_student_gbp_m": [262587, 262587],
                "cc_credit_card_gbp_m": [84112, 84112],
                "cc_other_excl_student_gbp_m": [None, float("nan")],
            }
        )
        self.assertEqual(ext.check_basis_consistency(df), [])


if __name__ == "__main__":
    unittest.main()
