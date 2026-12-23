"""Select candidate images for a matched-cost dry run. No labels or saved results required."""

import argparse
import csv
import itertools
import random
import sys
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path

FIELDS = ["case", "day", "water", "clear_fraction"]
OUTPUT = [
    "case",
    "status",
    "left",
    "right",
    "eligible_images",
    "first_clear",
    "midpoint",
    "random",
]


def fraction(text):
    if not text.strip():
        return None
    x = Decimal(text)
    if not x.is_finite() or not 0 <= x <= 1:
        raise ValueError("expected a fraction between zero and one")
    return x


def read_cases(stream):
    rows = csv.DictReader(stream)
    if rows.fieldnames != FIELDS:
        raise ValueError(f"expected exactly {','.join(FIELDS)}")
    cases = defaultdict(dict)
    for row in rows:
        try:
            if None in row or None in row.values():
                raise ValueError("wrong column count")
            key = row["case"].strip()
            day = int(row["day"])
            if not key or not 1 <= day <= 366 or day in cases[key]:
                raise ValueError("empty ID, invalid day or duplicate case-day")
            cases[key][day] = (fraction(row["water"]), fraction(row["clear_fraction"]))
        except (ValueError, InvalidOperation) as exc:
            raise ValueError(f"line {rows.line_num}: {exc}") from exc
    if not cases:
        raise ValueError("empty panel")
    return cases


def select(case, records, min_clear=Decimal("0.80"), horizon=3, seed=17):
    """Return all three choices, or none if a matched comparison is impossible."""
    if not min_clear.is_finite() or not 0 < min_clear <= 1 or horizon < 0:
        raise ValueError("require 0 < min-clear <= 1 and horizon >= 0")
    out = {"case": case, "eligible_images": 0}
    observed = sorted(d for d, (water, _) in records.items() if water is not None)
    if len(observed) < 2:
        return dict(out, status="too_few_readings")
    pairs = itertools.pairwise(observed)
    left, right = max(pairs, key=lambda p: records[p[0]][0] - records[p[1]][0])
    if records[left][0] <= records[right][0]:
        return dict(out, status="no_drop")
    candidates = sorted(
        d
        for d, (_, quality) in records.items()
        if left < d <= right + horizon and quality is not None and quality >= min_clear
    )
    out.update(left=left, right=right, eligible_images=len(candidates))
    if not candidates:
        return dict(out, status="no_clear_image")
    after = [d for d in candidates if d >= right]
    if not after:
        return dict(out, status="no_clear_at_or_after_right")
    return dict(
        out,
        status="matched",
        first_clear=after[0],
        midpoint=min(candidates, key=lambda d: abs(2 * d - left - right)),
        random=random.Random(f"{seed}:{case}").choice(candidates),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", type=Path)
    parser.add_argument("--min-clear", default="0.80")
    parser.add_argument(
        "--horizon", type=int, default=3, help="days from right endpoint, inclusive"
    )
    parser.add_argument("--seed", type=int, default=17)
    args = parser.parse_args()
    try:
        with args.panel.open(encoding="utf-8-sig", newline="") as stream:
            cases = read_cases(stream)
        rows = [
            select(key, cases[key], Decimal(args.min_clear), args.horizon, args.seed)
            for key in sorted(cases)
        ]
    except (OSError, ValueError, InvalidOperation) as exc:
        parser.error(str(exc))
    writer = csv.DictWriter(sys.stdout, fieldnames=OUTPUT, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


if __name__ == "__main__":
    main()
