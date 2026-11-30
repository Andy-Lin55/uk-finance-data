"""Extended UK consumer-credit table with both reporting conventions.

Why this file exists
--------------------
`processed/banking_aggregates.csv` (unchanged) pulls `LPMVZRI` / `LPMVZRK`,
which are the *including student loans* consumer-credit series. Those depend on
the Student Loans Company annual update and therefore run 6–12 months behind,
leaving the last few months blank.

The mainstream monthly basis used in bank research is *excluding student
loans*, which is fully current. This module fetches both conventions side by
side into a **new, separate file** so downstream consumers can switch basis
without changing the existing baseline output.

Series (verified against the live BoE IADB endpoint):
    LPMBI2O  consumer credit total, excluding student loans  (GBP m, SA)
    LPMVZRJ  consumer credit - credit cards                  (GBP m, SA)
    LPMB4TS  consumer credit - other, excluding student loans (GBP m, SA)
    LPMVZRI  consumer credit total, including student loans  (GBP m, SA)
    LPMVZRK  consumer credit - other, including student loans (GBP m, SA)

`LPMVZRJ` (credit cards) is published on both bases; it is emitted once.

Usage:
    python scripts/fetch_bankstats_extended.py [--start 01/Jan/2020] [--out PATH]
"""

from __future__ import annotations

import argparse
import math
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from boe_iadb import fetch_series  # noqa: E402

# BoE code -> extended column name
EXTENDED_SERIES = {
    "LPMBI2O": "cc_total_excl_student_gbp_m",
    "LPMVZRJ": "cc_credit_card_gbp_m",
    "LPMB4TS": "cc_other_excl_student_gbp_m",
    "LPMVZRI": "cc_total_incl_student_gbp_m",
    "LPMVZRK": "cc_other_incl_student_gbp_m",
}

COLUMN_ORDER = [
    "date",
    "cc_total_excl_student_gbp_m",
    "cc_credit_card_gbp_m",
    "cc_other_excl_student_gbp_m",
    "cc_total_incl_student_gbp_m",
    "cc_other_incl_student_gbp_m",
]


def fetch_extended(start="01/Jan/2020", end=None):
    df = fetch_series(list(EXTENDED_SERIES.keys()), start=start, end=end)
    df = df.rename(columns=EXTENDED_SERIES)
    for col in COLUMN_ORDER:
        if col not in df.columns:
            df[col] = None
    return df[COLUMN_ORDER]


def check_basis_consistency(df) -> list[str]:
    """Sanity check: excl-student cards + other should equal the excl total.

    Returns a list of ISO dates where the identity breaks by more than 1 GBP m.
    Rounding in the published series means exact equality is not guaranteed.
    """
    problems = []
    for _, row in df.iterrows():
        total = row["cc_total_excl_student_gbp_m"]
        cards = row["cc_credit_card_gbp_m"]
        other = row["cc_other_excl_student_gbp_m"]
        if any(v is None or pd.isna(v) for v in (total, cards, other)):
            continue
        try:
            nums = [float(cards), float(other), float(total)]
            if not all(math.isfinite(x) for x in nums):
                continue
            if abs(nums[0] + nums[1] - nums[2]) > 1.0:
                problems.append(str(row["date"]))
        except (TypeError, ValueError):
            continue
    return problems


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Fetch UK consumer credit on both bases.")
    parser.add_argument("--start", default="01/Jan/2020")
    parser.add_argument("--end", default=None)
    parser.add_argument(
        "--out",
        default=os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "processed",
            "banking_aggregates_extended.csv",
        ),
    )
    args = parser.parse_args(argv)

    df = fetch_extended(start=args.start, end=args.end)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    df.to_csv(args.out, index=False)

    problems = check_basis_consistency(df)
    print(f"wrote {args.out}: rows={len(df)}")
    print(df.tail(3).to_string(index=False))
    if problems:
        print(f"basis mismatch on {len(problems)} dates: {problems[:5]}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
