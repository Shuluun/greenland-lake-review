"""Post hoc attribution conditional on recorded lists, no model refit."""

import numpy as np
import pandas as pd

z = np.load("restore_draws.npz")
data = pd.read_csv("scores.csv", index_col=0)
d = pd.read_csv("restore.csv")
pl = []
s = []
for year in [2019, 2018]:
    ids = z[f"{year}_ids"]
    y = data.loc[ids]
    for name in ["original", "buffer1"]:
        t = d[(d.year == year) & (d.design == name)]
        ranks = z[f"{year}_{name}_ranks"]
        a = np.bincount(ranks[:, 1].ravel(), minlength=len(ids)) / 500
        b = np.bincount(ranks[:, 2].ravel(), minlength=len(ids)) / 500
        delta = a - b
        totals = delta * y.hf.values
        diff = totals.sum()
        assert abs(diff - (t.mid - t["any"]).mean()) < 1e-9
        orig = np.isin(np.arange(len(ids)), z[f"{year}_{name}_full"])
        assert np.isclose(delta[orig].sum(), (t.kept_mid - t.kept_any).mean())
        pl.append(
            pd.DataFrame(
                {
                    "year": year,
                    "model": name,
                    "lake": ids,
                    "hf": y.hf,
                    "weight": y.p_HF,
                    "frequency_mid": a,
                    "frequency_any": b,
                    "contribution": totals,
                    "original": orig,
                }
            )
        )
        row = {
            "year": year,
            "model": name,
            "hits": diff,
            "strict": delta @ y.strict,
            "soft": delta @ y.p_HF,
            "overlap": delta[orig].sum(),
            "most_gained": totals.max(),
            "most_lost": totals.min(),
            "exclude_one_min": diff - totals.max(),
            "exclude_one_max": diff - totals.min(),
            "change_original_positive": totals[orig].sum(),
            "change_outside_positive": totals[~orig].sum(),
        }
        s.append(row)
pd.concat(pl).to_csv("lake_contributions.csv", index=False)
r = pd.DataFrame(s).round(6)
r.to_csv("sensitivity.csv", index=False)
print(r.to_string(index=False))
