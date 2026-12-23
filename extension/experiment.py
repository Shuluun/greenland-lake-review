"""Assess record retrieval with basin-held-out scoring and paired spatial resampling."""

import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from resampling import selected
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from torch import nn

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "src"))
from models import data, extract, labels, masks, other, te, tr, water, y

torch.set_num_threads(1)
torch.use_deterministic_algorithms(True)
days = np.arange(153)
basins = pd.read_csv(here / "inputs" / "basins.csv", index_col=0).loc[data.index]
assert basins.index.is_unique and basins[["basin", "hybrid100"]].min().min() > 0
train = tr[basins.n_basins.to_numpy()[tr] == 1]
size = basins.iloc[train].groupby("basin").size()
weights = [0] * 5
fold = {}
for basin in sorted(basins.basin.unique(), key=lambda g: (-size.get(g, 0), g)):
    j = int(np.argmin(weights))
    fold[basin] = j
    weights[j] += size.get(basin, 0)
print("2019 usable training counts assigned to folds", weights, flush=True)


def transform(z, relative):
    if not relative:
        return z
    peak = np.nan_to_num(z).max(axis=1, keepdims=True)
    return z / np.where(peak > 0, peak, 1)


def features(z):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return extract(z, days)


def tensor(z):
    ok = np.isfinite(z)
    return torch.tensor(
        np.stack([np.nan_to_num(z), ok, np.broadcast_to(days / 152, z.shape)], axis=1),
        dtype=torch.float32,
    )


def build(relative=False):
    models = {}
    for j in range(5):
        idx = train[basins.iloc[train].basin.map(fold).to_numpy() != j]
        buf = basins.basin.iloc[idx]
        assert set(buf).isdisjoint({b for b, f in fold.items() if f == j})
        wt = transform(water[idx], relative)
        a = make_pipeline(
            SimpleImputer(strategy="median"),
            StandardScaler(),
            LogisticRegression(C=1, max_iter=2000),
        )
        a.fit(features(wt)[:, :10], labels[idx])
        assert len(a.classes_) == 5 and a.classes_[1] == "HF"
        if relative:
            models[j] = (a, None)
            continue
        torch.manual_seed(1701 + j)
        net = nn.Sequential(
            nn.Conv1d(3, 12, 7, padding=3),
            nn.ReLU(),
            nn.MaxPool1d(3),
            nn.Conv1d(12, 16, 5, padding=2),
            nn.ReLU(),
            nn.AdaptiveAvgPool1d(6),
            nn.Flatten(),
            nn.Linear(96, 24),
            nn.ReLU(),
            nn.Linear(24, 5),
        )
        optimizer = torch.optim.AdamW(net.parameters(), lr=0.003, weight_decay=0.001)
        X = tensor(wt)
        target = torch.tensor(
            np.searchsorted(a.classes_, labels[idx]), dtype=torch.long
        )
        for epoch in range(35):
            for chunk in torch.randperm(len(idx)).split(64):
                optimizer.zero_grad()
                loss = nn.functional.cross_entropy(net(X[chunk]), target[chunk])
                loss.backward()
                optimizer.step()
        models[j] = (a, net.eval())
        print("trained", j, len(idx), flush=True)
    return models


@torch.no_grad()
def score(models, series, groups, relative):
    width = 1 if models[0][1] is None else 2
    s = np.zeros((width, len(groups)))
    pool = np.zeros(len(groups), bool)
    z = transform(series, relative)
    f = features(z)[:, :10]
    for j, (a, net) in models.items():
        ix = np.flatnonzero(groups == j)
        if not len(ix):
            continue
        pr = a.predict_proba(f[ix])
        s[0, ix] = pr[:, 1]
        pool[ix] = pr.argmax(1) != 1
        if net is not None:
            s[1, ix] = net(tensor(z[ix])).softmax(1)[:, 1].numpy()
    assert np.isfinite(s).all() and np.all(s > 0)
    return s, pool


def design(year, method):
    if method == "archive82":
        seed = 22122026 if year == 2019 else 22122018
        for i, m in enumerate(masks(seed, 500)):
            yield "archive82", i, "", np.setdiff1d(days, m)
        return
    rng = np.random.default_rng(year + 11713)
    for i, start in enumerate(np.rint(np.linspace(0, 132, 24)).astype(int)):
        yield "block21", i, "", np.arange(start, start + 21)
        yield "scattered21", i, "", rng.choice(days, 21, replace=False)
    if year == 2022:
        return
    donors = pd.read_csv(here / "inputs" / "clouds.csv")
    for source, d in donors.groupby("source"):
        masked = d.loc[d.state == "heavy", "day"].to_numpy()
        assert (
            len(masked) > 0
            and not d.loc[d.state == "heavy", "fraction_available"].any()
        )
        for rep in range(12):
            yield "cloud_transfer", rep, source, masked
            yield (
                "equal_days_random",
                rep,
                source,
                rng.choice(days, len(masked), replace=False),
            )


def retrieve(series, hidden_dates, rng):
    hidden = np.isfinite(series) & np.isin(days, hidden_dates)
    shown = np.where(hidden, np.nan, series)
    f = features(shown)
    right = f[:, 7, None]
    left = right - np.rint(np.expm1(f[:, 10, None]))
    gap = hidden & (days > left) & (days < right)
    active = gap.any(1)
    mid = np.where(gap, np.abs(2 * days - left - right), np.inf).argmin(1)
    rand = np.where(hidden, rng.random(hidden.shape), np.inf).argmin(1)
    inside = np.where(gap, rng.random(hidden.shape), np.inf).argmin(1)
    assert (
        hidden[active, rand[active]].all()
        and gap[active, mid[active]].all()
        and gap[active, inside[active]].all()
    )
    return shown, active, [mid, rand, inside], gap.sum(1), hidden.sum(1)


def order(s, mask):
    return np.argsort(np.where(mask, -s, np.inf), kind="stable")


def run(year, series, group, hf, models, method="water"):
    relative = year == 2022
    group = group.reset_index(drop=True)
    folds = group.basin.map(fold).to_numpy()
    assert np.isfinite(folds).all()
    full, pool0 = score(models, series, folds, relative)
    n = len(hf)
    k = n // 10
    if not relative:
        assert pool0.sum() >= k
    names = ["LR"] if len(full) == 1 else ["LR", "CNN"]
    orig = [order(s, pool0) for s in full]
    for j in range(len(names)):
        base.append(
            [
                year,
                method,
                n,
                k,
                group.basin.nunique(),
                hf.sum(),
                pool0.sum(),
                hf[pool0].sum(),
                names[j],
                hf[orig[j][: min(k, pool0.sum())]].sum(),
            ]
        )
    rng = np.random.default_rng(63010 + year)
    cache = {}
    if method == "archive82":
        rng = np.random.default_rng((22122026 if year == 2019 else 22122018) + 137)
    for typ, it, donor, masked in design(year, method):
        shown, active, picked, count, hidden_n = retrieve(series, masked, rng)
        pre, pool = score(models, shown, folds, relative)
        active &= pool
        use = np.flatnonzero(active)
        scores = [pre]
        if not relative:
            assert pool.sum() >= k
        filled = min(int(pool.sum()), k)
        for idx in picked:
            z = shown[use].copy()
            z[np.arange(len(use)), idx[use]] = series[use, idx[use]]
            assert np.all(np.isfinite(z).sum(1) == np.isfinite(shown[use]).sum(1) + 1)
            s = pre.copy()
            if len(use):
                s[:, use] = score(models, z, folds[use], relative)[0]
            scores.append(s)
        for j, name in enumerate(names):
            ranks = np.stack([order(s[j], pool) for s in scores])
            assert pool[ranks[:, :filled]].all()
            hits = hf[ranks[:, :filled]].sum(1)
            overlaps = np.isin(ranks[:, :filled], orig[j][: min(k, pool0.sum())]).sum(1)
            cache.setdefault((typ, j), []).append((ranks, pool.copy()))
            rows.append(
                [
                    year,
                    method,
                    typ,
                    donor,
                    it,
                    name,
                    n,
                    k,
                    filled,
                    len(masked),
                    int(pool.sum()),
                    int(hf[pool].sum()),
                    int(active.sum()),
                    int(((count > 1) & active).sum()),
                    int(((hidden_n > 1) & active).sum()),
                    *hits,
                    *overlaps,
                ]
            )
    for field in ["basin", "hybrid100"]:
        block = group[field].to_numpy()
        unique, inv = np.unique(block, return_inverse=True)
        ng = len(unique)
        rng = np.random.default_rng(year + 888)
        # Each evaluation basin is sampled as a unit. Duplicated lakes carry multiplicity at rank cutoffs.
        w = rng.multinomial(ng, np.ones(ng) / ng, size=500)[:, inv].astype(np.int16)
        loo = (block[None, :] != unique[:, None]).astype(np.int16)
        w = np.vstack([np.ones((1, n), np.int16), w, loo])
        budget = w.sum(1) // 10
        assert budget.min() > 0
        for (kind, j), trials in cache.items():
            fulltake = selected(w, np.minimum(budget, w[:, pool0].sum(1)), orig[j])
            delta = np.zeros((len(w), 2))
            for ranks, pool in trials:
                filled = np.minimum(budget, w[:, pool].sum(1))
                if not relative:
                    assert np.array_equal(filled, budget)
                targeted = selected(w, filled, ranks[1])
                random = selected(w, filled, ranks[2])
                delta[:, 0] += ((targeted - random) * hf).sum(1)
                delta[:, 1] += (
                    np.minimum(targeted, fulltake) - np.minimum(random, fulltake)
                ).sum(1)
            v = 100 * delta / len(trials) / budget[:, None]
            for column, measure in enumerate(["hf", "overlap"]):
                a = v[:, column]
                lo, hi = np.quantile(a[1:501], [0.025, 0.975])
                uncertainty.append(
                    [
                        year,
                        method,
                        kind,
                        names[j],
                        field,
                        ng,
                        measure,
                        a[0],
                        lo,
                        hi,
                        a[501:].min(),
                        a[501:].max(),
                    ]
                )
    print("scored", year, method, flush=True)


def save(folder, prefix):
    columns = [
        "year",
        "source",
        "mask",
        "donor",
        "rep",
        "model",
        "n",
        "reviews",
        "filled",
        "days",
        "pool",
        "misses",
        "records",
        "interval_choice",
        "season_choice",
        "none",
        "mid",
        "random",
        "inside",
        "ref_none",
        "ref_mid",
        "ref_random",
        "ref_inside",
    ]
    a = pd.DataFrame(rows, columns=columns)
    b = pd.DataFrame(
        uncertainty,
        columns=[
            "year",
            "source",
            "mask",
            "model",
            "clustering",
            "groups",
            "measure",
            "effect",
            "p025",
            "p975",
            "drop_min",
            "drop_max",
        ],
    )
    out = pd.DataFrame(
        base,
        columns=[
            "year",
            "source",
            "n",
            "reviews",
            "basins",
            "hf",
            "candidates",
            "misses",
            "model",
            "hits",
        ],
    )
    out["flagged"] = out.n - out.candidates
    out["correct_flags"] = out.hf - out.misses
    out["incorrect_flags"] = out.flagged - out.correct_flags
    out["review_random_expected"] = (
        out.reviews.clip(upper=out.candidates) * out.misses / out.candidates
    )
    by = ["year", "source", "mask", "model"]
    a["hf_change"] = 100 * (a.mid - a.random) / a.reviews
    a["overlap_change"] = 100 * (a.ref_mid - a.ref_random) / a.reviews
    summary = (
        a.groupby(by, sort=False)[
            [
                "reviews",
                "filled",
                "records",
                "season_choice",
                "misses",
                "none",
                "mid",
                "random",
                "inside",
                "hf_change",
                "overlap_change",
            ]
        ]
        .mean()
        .reset_index()
    )
    for row in b.itertuples():
        pick = summary[
            (summary.year == row.year)
            & (summary.source == row.source)
            & (summary["mask"] == row.mask)
            & (summary.model == row.model)
        ]
        assert len(pick) == 1 and np.isclose(
            pick[row.measure + "_change"].iloc[0], row.effect
        )
    for tag, table in [
        ("trials", a),
        ("intervals", b),
        ("summary", summary),
        ("intact", out),
    ]:
        table.to_csv(folder / (prefix + tag + ".csv"), index=False, float_format="%.6f")
    print(summary.to_string(index=False), flush=True)


def run_proxy(dest, raw, gfile):
    global rows, uncertainty, base
    from external import proxy

    rows, uncertainty, base = [], [], []
    fits = build(True)
    for mode, z, b, hf in proxy(raw, gfile, dest):
        run(2022, z, b, hf, fits, mode)
    save(dest, "proxy_")


if __name__ == "__main__":
    dest = Path(sys.argv[1])
    rows, uncertainty, base = [], [], []
    fits = build()
    for year, ix in [(2019, te), (2018, other)]:
        run(year, water[ix], basins.iloc[ix], y[ix], fits)
    save(dest, "")
    rows, uncertainty, base = [], [], []
    bridge = {j: (lr, None) for j, (lr, _) in fits.items()}
    for year, ix in [(2019, te), (2018, other)]:
        run(year, water[ix], basins.iloc[ix], y[ix], bridge, "archive82")
    save(dest, "bridge_")
    if len(sys.argv) > 2:
        run_proxy(dest, Path(sys.argv[2]), Path(sys.argv[3]))
