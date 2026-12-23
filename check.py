"""Audit the repository with Python 3.12 and no third-party dependencies or downloads."""

import csv
import subprocess
import sys
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def check_decisions():
    table = ROOT / "harmonization" / "results" / "decisions.csv"
    with table.open(encoding="utf-8", newline="") as f:
        rows = [
            r
            for r in csv.DictReader(f)
            if r["comparator"] == "counts" and r["panel"] == "all_eight"
        ]
    (pooled,) = [r for r in rows if r["hide_a"] == "pooled"]
    pairs = [r for r in rows if r["hide_a"] != "pooled"]
    days = sorted({r[k] for r in pairs for k in ("hide_a", "hide_b")})
    fields = ["neither", "first_only", "second_only", "same", "different"]
    assert len(days) == 8 and len(pairs) == 28
    assert {(r["hide_a"], r["hide_b"]) for r in pairs} == set(combinations(days, 2))
    for r in pairs:
        assert (
            sum(int(r[k]) for k in fields)
            == int(r["lake_masks"])
            == int(r["locations"])
            == 76
        )
    for field in [*fields, "lake_masks"]:
        assert int(pooled[field]) == sum(int(r[field]) for r in pairs)
    assert [int(pooled[k]) for k in fields] == [1246, 274, 11, 593, 4]
    print(
        "Verified 28 masks and 2,128 paired 2022 retrieval decisions from aggregate counts."
    )


def main():
    if not __debug__:
        raise SystemExit("Checks require assertions. Remove -O or PYTHONOPTIMIZE.")
    for args in [
        ("run.py", "--check"),
        ("extension/verify.py",),
        ("tools/explorer.py", "--check"),
        ("-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"),
    ]:
        subprocess.run([sys.executable, "-B", *args], cwd=ROOT, check=True)
    check_decisions()


if __name__ == "__main__":
    main()
