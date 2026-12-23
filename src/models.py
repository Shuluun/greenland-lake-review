"""Build common features, fit training-only scalers and define deterministic ranks."""

import json
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

F = [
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
]


def extract(matrix, mask):
    v = matrix[:, mask]
    ok = np.isfinite(v)
    count = ok.sum(1)
    # Compute ordered indices of all finite observations, preserving the original calendar.
    days = np.broadcast_to(mask[None, :], v.shape)
    idx = np.where(ok, days, -1)
    previous = np.maximum.accumulate(idx, axis=1)
    previous = np.column_stack([np.full(len(v), -1), previous[:, :-1]])
    row = np.arange(len(v))
    drop = np.where(
        ok & (previous >= 0), np.take_along_axis(matrix, previous, axis=1) - v, -np.inf
    )
    at = drop.argmax(1)
    maximum = drop[row, at]
    positive = maximum > 0
    start = previous[row, at]
    end = mask[at]
    first = v[row, ok.argmax(axis=1)]
    last = v[row, v.shape[1] - 1 - ok[:, ::-1].argmax(1)]
    peak = np.nanmax(v, axis=1)
    out = np.column_stack(
        [
            peak,
            last,
            first,
            np.nanmean(v, axis=1),
            np.nanstd(v, axis=1),
            np.maximum(maximum, 0),
            np.where(positive, matrix[row, start], np.nan),
            np.where(positive, end, np.nan),
            peak - last,
            count / 153,
            np.where(positive, np.log1p(end - start), np.nan),
        ]
    )
    out[count < 2, :] = np.nan
    return out


def dates(year):
    with h5py.File(str(year) + ".nc") as f:
        names = f["ids"][:].view("S11").ravel().astype(str)
        z = f["S2_water"][:, 120:273].astype(float)
        return pd.DataFrame(z, index=names)


data = pd.read_csv("scores.csv", index_col=0).sort_index()
water = pd.concat([dates(2018), dates(2019)]).loc[data.index].values
assert water.shape == (1679, 153)
x = extract(water, np.arange(153))
assert np.allclose(x, data[F].values, atol=1e-9, rtol=1e-9)
tr = data.index.get_indexer(
    json.loads(Path("splits/essd_CW_2019only/train_ids.json").read_text())
)
te = np.where(data.split == "test")[0]
other = np.where(data.split == "other")[0]
assert len(tr) == 600 and set(tr) == set(np.where(data.split == "train")[0])
y = data.hf.values.astype(int)
labels = data.label.values


def masks(seed, n):
    rng = np.random.default_rng(seed)
    return np.stack([np.sort(rng.choice(153, 82, replace=False)) for _ in range(n)])


augmasks = masks(23122026, 12)
aug = np.stack([x[tr, :10]] + [extract(water[tr], m)[:, :10] for m in augmasks])


def fit(which, ids):
    p = make_pipeline(
        SimpleImputer(strategy="median"),
        StandardScaler(),
        LogisticRegression(C=1, max_iter=2000),
    )
    if which == "D":
        z = aug[:, pd.Index(tr).get_indexer(ids)].reshape(-1, 10)
        assert set(ids) <= set(tr)
        p.fit(
            z,
            np.tile(labels[ids], len(aug)),
            logisticregression__sample_weight=np.full(len(z), 1 / len(aug)),
        )
    else:
        p.fit(x[ids, : (11 if which == "B" else 10)], labels[ids])
    assert p.classes_[1] == "HF" and p[-1].n_iter_[0] < 2000
    return p


def predict(mod, z):
    prob = []
    eligible = None
    for name, p in mod.items():
        v = p.predict_proba(z[:, : p.n_features_in_])
        prob.append(v[:, 1])
        if name == "A":
            eligible = v.argmax(axis=1) != 1
    return np.array(prob), eligible


def trained(ids, types="ABD"):
    return {s: fit(s, ids) for s in types}


def choose(prob, pool, k):
    assert pool.sum() >= k
    return np.argsort(np.where(pool[None, :], -prob, np.inf), kind="stable", axis=1)[
        :, :k
    ]


def restored():
    model = trained(tr)
    score, pool = predict(model, x)
    assert np.allclose(score[:2], data[["A", "B"]].values.T, atol=1e-8)
    assert (pool == (data.pred_A.values != "HF")).all()
    return model, score, pool
