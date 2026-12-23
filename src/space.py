"""Evaluate site restrictions, training exclusion and random deletion controls."""

import numpy as np
import pandas as pd

from models import choose, data, labels, other, predict, restored, te, tr, trained, x, y

orig, score, pool = restored()
pairs = np.load("pairs.npz")
order = pd.Index(pairs["train"]).get_indexer(data.index[tr])
assert (order >= 0).all()
out = []
runs = []
rosters = []
excl = []


def summarize(split, name, view, ix, ps, e, ntrain, trial=-1, focus=True):
    k = len(ix) // 10
    ranked = choose(ps, e, k)
    hit = y[ix][ranked].sum(1)
    row = {
        "split": split,
        "design": name,
        "pool": view,
        "trial": trial,
        "n": len(ix),
        "train": ntrain,
        "eligible": int(e.sum()),
        "misses": int(y[ix][e].sum()),
        "k": k,
        "random": k * y[ix][e].mean(),
    }
    for j, m in enumerate("ABD"[: len(ps)]):
        row[m] = int(hit[j])
        row["strict_" + m] = int(data.strict.values[ix][ranked[j]].sum())
        row["soft_" + m] = data.p_HF.values[ix][ranked[j]].sum()
        if j:
            row["swaps_" + m] = len(np.setdiff1d(ranked[j], ranked[0]))
            row["gain_" + m] = int(y[ix][np.setdiff1d(ranked[j], ranked[0])].sum())
            row["loss_" + m] = int(y[ix][np.setdiff1d(ranked[0], ranked[j])].sum())
        if focus:
            mask = np.zeros(len(ix), dtype=bool)
            mask[ranked[j]] = True
            rosters.append(
                pd.DataFrame(
                    {
                        "split": split,
                        "design": name,
                        "pool": view,
                        "method": m,
                        "lake_id": data.index[ix],
                        "eligible": e.astype(int),
                        "hf": y[ix],
                        "score": ps[j],
                        "selected": mask.astype(int),
                    }
                )
            )
    if focus:
        out.append(row)
    else:
        runs.append(row)


rng = np.random.default_rng(31122026)
for split, ix in [("2019", te), ("2018", other)]:
    t = pd.Index(pairs["target"]).get_indexer(data.index[ix])
    assert (t >= 0).all()
    pc = pairs["cent"][t][:, order]
    pp = pairs["poly"][t][:, order]
    summarize(split, "original", "original", ix, score[:, ix], pool[ix], 600)
    for name, metric in [("center1", pc), ("outline1", pp)]:
        sub = ix[metric.min(1) >= 1000]
        summarize(split, name, "restricted", sub, score[:, sub], pool[sub], 600)
    for limit in (1000, 5000):
        keep = pp.min(0) >= limit
        training = tr[keep]
        name = f"buffer{limit // 1000}"
        print(
            split,
            limit,
            len(training),
            pd.Series(labels[training]).value_counts().to_dict(),
            flush=True,
        )
        excl.append(
            pd.DataFrame(
                {
                    "split": split,
                    "design": name,
                    "lake_id": data.index[tr],
                    "retained": keep.astype(int),
                }
            )
        )
        if len(training) < 100 or len(set(labels[training])) < 5:
            raise ValueError("implement block fallback")
        assert np.min(pp[:, keep]) >= limit
        ps, e = predict(trained(training), x[ix])
        for v, mask in [("refit", e), ("fixed", pool[ix])]:
            summarize(split, name, v, ix, ps, mask, len(training))
        for i in range(50):
            ctrl = tr[np.sort(rng.choice(len(tr), len(training), replace=False))]
            assert len(set(labels[ctrl])) == 5
            cp, ce = predict(trained(ctrl, "AB"), x[ix])
            for v, mask in [("refit", ce), ("fixed", pool[ix])]:
                summarize(split, name, v, ix, cp, mask, len(training), i, False)
pd.concat(excl).to_csv("train_mask.csv", index=False)
pd.concat(rosters).to_csv(
    "rosters.csv.gz", index=False, compression={"method": "gzip", "mtime": 0}
)
r = pd.DataFrame(out)
r.to_csv("spatial.csv", index=False)
print(
    r[
        [
            "split",
            "design",
            "pool",
            "n",
            "train",
            "eligible",
            "misses",
            "k",
            "random",
            "A",
            "B",
            "D",
            "gain_B",
            "loss_B",
        ]
    ].to_string(index=False)
)
a = pd.DataFrame(runs)
a.to_csv("controls.csv", index=False)
a["delta"] = a.B - a.A
print(
    a.groupby(["split", "design", "pool"]).agg(
        {"A": "mean", "B": "mean", "delta": ["mean", "min", "max"], "misses": "mean"}
    )
)
