"""Check arithmetic and compare reruns to the versioned reference summary."""

import csv
from pathlib import Path


def load(p):
    with p.open(newline="") as f:
        a = list(csv.DictReader(f))
    assert len(a) == 8
    return {(r["pool"], r["year"], r["model"]): r for r in a}


a = load(Path("summary.csv"))
ref = load(Path(__file__).resolve().parents[1] / "results" / "summary.csv")
assert len(a) == 8 and a.keys() == ref.keys()
for k, r in a.items():
    assert int(r["wins"]) + int(r["losses"]) + int(r["ties"]) == int(r["trials"]) == 500
    assert (
        abs(float(r["hit_delta"]) - float(r["midpoint"]) + float(r["random"])) < 0.0011
    )
    assert r == ref[k], (k, r, ref[k])
print("All eight paired summaries verified.")

# Recompute the reported means and paired signs using only trial-level counts.
for pool, file in [("full", "restore.csv"), ("observed", "observed_pool.csv")]:
    with open(file, newline="") as f:
        trials = list(csv.DictReader(f))
    assert len(trials) == 2000
    for (kind, year, model), summary in a.items():
        if pool != kind:
            continue
        rows = [r for r in trials if r["year"] == year and r["design"] == model]
        assert sorted(int(r["mask"]) for r in rows) == list(range(500))
        assert all(r["k"] == summary["k"] for r in rows)
        for name, field in [
            ("retrievals", "restored" if pool == "full" else "cost"),
            ("mean_pool", "pool"),
            ("unrestored", "none"),
            ("random", "any"),
            ("midpoint", "mid"),
            ("inside", "inside"),
        ]:
            assert float(summary[name]) == sum(int(r[field]) for r in rows) / 500
        diff = [int(r["mid"]) - int(r["any"]) for r in rows]
        assert sum(diff) / 500 == float(summary["hit_delta"])
        assert sum(
            int(r["kept_mid"]) - int(r["kept_any"]) for r in rows
        ) / 500 == float(summary["list_delta"])
        for name, sign in [("wins", 1), ("losses", -1), ("ties", 0)]:
            assert sum((d > 0) - (d < 0) == sign for d in diff) == int(summary[name])
print(
    "Verified trial-level counts in 4,000 rows across both pools and training designs."
)
