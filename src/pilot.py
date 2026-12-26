"""Run locked exploratory scalar test. Source, exclusions and objectives in docs/history/pilotplan.md."""

import json
import sys
from pathlib import Path as P

import h5py
import numpy as np
import pandas as pd
import sklearn
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

print(
    sys.version, sklearn.__version__, np.__version__, pd.__version__, h5py.__version__
)
cl = ["ND", "HF", "MD", "LD", "CD"]
fold = P("splits/essd_CW_2019only")
splits = {
    s: json.loads((fold / (s + "_ids.json")).read_text())
    for s in ["train", "val", "test"]
}
partition = [lake for group in splits.values() for lake in group]
assert len(set(partition)) == 1000 == len(partition)


def extract(x):
    d = np.flatnonzero(np.isfinite(x))
    v = x[d]
    assert len(d) > 1 and v.min() >= 0 and v.max() <= 1
    drop = -np.diff(v)
    j = int(np.argmax(drop))
    pos = drop[j] > 0
    return [
        v.max(),
        v[-1],
        v[0],
        v.mean(),
        v.std(),
        max(0, drop[j]),
        v[j] if pos else np.nan,
        d[j + 1] if pos else np.nan,
        v.max() - v[-1],
        len(d) / 153,
        np.log1p(d[j + 1] - d[j]) if pos else np.nan,
        np.log1p(np.median(np.diff(d))),
    ]


feat = [
    "max",
    "last",
    "first",
    "mean",
    "sd",
    "decline",
    "before",
    "day",
    "retreat",
    "frequency",
    "log_gap",
    "log_med",
]
years = []
for year in (2019, 2018):
    lab = pd.read_csv(f"labels/labels_CW_{year}.csv", index_col="lake_id").sort_index()
    if year == 2018:
        splits["other"] = lab.index.tolist()
    with h5py.File(f"{year}.nc") as h:
        assert h["time"].attrs["units"].decode().startswith(
            f"days since {year}-01-01"
        ) and np.array_equal(h["time"][:], np.arange(365))
        ids = h["ids"][:].view("S11").ravel().astype(str)
        assert len(set(ids)) == len(ids) and set(lab.index) <= set(ids)
        arr = h["S2_water"][:, 120:273].astype(float)
        x = pd.DataFrame(
            {k: extract(row) for k, row in zip(ids, arr) if k in lab.index}, index=feat
        ).T
    print(year, len(x), x.isna().sum().to_dict())
    years.append(lab.join(x))
df = pd.concat(years).sort_index()
assert (
    len(df) == 1679
    and df.index.is_unique
    and set(df.index) == set(partition).union(splits["other"])
)
df["hf"] = df.label.eq("HF").astype(int)
df["strict"] = (
    df.hf.astype(bool) & (df.p_HF > df[["p_" + s for s in cl if s != "HF"]].max(axis=1))
).astype(int)
train = df.loc[splits["train"]]
for model, fs in [("A", feat[:10]), ("B", feat[:11]), ("C", feat[:10] + ["log_med"])]:
    pipe = make_pipeline(
        SimpleImputer(strategy="median"),
        StandardScaler(),
        LogisticRegression(C=1, max_iter=2000),
    )
    pipe.fit(train[fs], train.label)
    df["pred_" + model] = pipe.predict(df[fs])
    df[model] = pipe.predict_proba(df[fs])[:, list(pipe.classes_).index("HF")]
res = []
df["split"] = ""
for split, ids in splits.items():
    df.loc[ids, "split"] = split
    if split == "train":
        continue
    d = df.loc[ids].sort_index()
    e = d[d.pred_A != "HF"]
    print(
        split,
        len(d),
        d.hf.sum(),
        len(e),
        e.hf.sum(),
        "pred_A class counts",
        dict(d.pred_A.value_counts()),
    )
    for pct in [5, 10, 20]:
        b = len(d) * pct // 100
        for m in ["A", "B", "C"]:
            chosen = e.sort_values(m, ascending=False, kind="stable").iloc[:b]
            if m == "A":
                base = chosen
            added = chosen.loc[~chosen.index.isin(base.index)]
            lost = base.loc[~base.index.isin(chosen.index)]
            stats = {
                "split": split,
                "n": len(d),
                "n_hf": d.hf.sum(),
                "candidates": len(e),
                "misses": e.hf.sum(),
                "pct": pct,
                "b": b,
                "ranking": m,
                "uniform": b * e.hf.mean(),
                "hits": chosen.hf.sum(),
                "strict": chosen.strict.sum(),
                "soft": chosen.p_HF.sum(),
                "swaps": len(added),
                "gain": added.hf.sum(),
                "loss": lost.hf.sum(),
            }
            assert stats["hits"] == base.hf.sum() + stats["gain"] - stats["loss"]
            res.append(stats)
            df.loc[chosen.index, "top" + str(pct) + m] = 1
df.drop(columns=["notes", "flagged"], errors="ignore").to_csv(
    "scores.csv", float_format="%.12g"
)
pd.DataFrame(res).to_csv("replay.csv", index=False)
print(pd.DataFrame(res).to_string(index=False))
