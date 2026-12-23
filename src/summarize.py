"""Aggregate paired retrieval comparisons, leaving the two research questions separate."""

import pandas as pd

rows = []
for mode, path in [("full", "restore.csv"), ("observed", "observed_pool.csv")]:
    for (y, model), d in pd.read_csv(path).groupby(["year", "design"], sort=False):
        assert len(d) == d["mask"].nunique() == 500
        m = d.mean(numeric_only=True)
        delta = d.mid - d["any"]
        rows.append(
            {
                "pool": mode,
                "year": y,
                "model": model,
                "k": int(m.k),
                "trials": len(d),
                "retrievals": m.restored if mode == "full" else m.cost,
                "mean_pool": m.pool,
                "unrestored": m["none"],
                "random": m["any"],
                "midpoint": m.mid,
                "inside": m.inside,
                "hit_delta": delta.mean(),
                "list_delta": (d.kept_mid - d.kept_any).mean(),
                "wins": (delta > 0).sum(),
                "ties": (delta == 0).sum(),
                "losses": (delta < 0).sum(),
            }
        )
a = pd.DataFrame(rows)
a.to_csv("summary.csv", index=False, float_format="%.3f")
print(a.to_string(index=False))
