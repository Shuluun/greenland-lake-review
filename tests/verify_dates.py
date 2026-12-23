"""Audit archived indices with an independent non-model implementation."""

import h5py
import numpy as np
import pandas as pd

df = pd.read_csv("scores.csv", index_col=0)
thin = pd.read_csv("thinning.csv")
a = np.load("masks_and_selections.npz")
s = a["selected"]
full = a["full"]
mask = a["test_masks"]
lens = df.loc[a["lakes"]]
assert (
    len(mask) == 500 and np.all(np.diff(mask, axis=1) > 0) and mask.shape == (500, 82)
)
assert s.shape == (500, 3, 20) and np.all(lens.pred_A.values[s] != "HF")
assert np.all(np.diff(np.sort(s, axis=-1), axis=-1) > 0)
hits = lens.hf.values[s].sum(-1)
for j, tag in enumerate("ABD"):
    assert np.array_equal(hits[:, j], thin["hits_" + tag])
    assert np.array_equal(np.isin(s[:, j], full[j]).sum(1), thin["kept_" + tag])
assert np.array_equal(hits[:, 1] - hits[:, 0], thin.delta)
print("All 500 paired date masks and 1500 shortlists agree.")
r = np.load("restore_draws.npz")
tab = pd.read_csv("restore.csv")
observed = pd.read_csv("observed_pool.csv")
for y in (2019, 2018):
    ids = r[f"{y}_ids"]
    d = df.loc[ids]
    times = r[f"{y}_dates"]
    rest = r[f"{y}_restore"]
    assert len(times) == 500 and np.all(np.diff(times, axis=1) > 0)
    if y == 2019:
        assert np.array_equal(times, mask)
    with h5py.File(str(y) + ".nc") as h:
        ix = pd.Index(h["ids"][:].view("S11").ravel().astype(str)).get_indexer(ids)
        assert min(ix) >= 0
        series = h["S2_water"][:, 120:273][ix].astype(float)
    for design in ("original", "buffer1"):
        b = tab[(tab.year == y) & (tab.design == design)]
        pool = r[f"{y}_{design}_pool"]
        roster = r[f"{y}_{design}_ranks"]
        original = r[f"{y}_{design}_full"]
        assert np.all(pool[roster]) and np.all(
            np.diff(np.sort(roster, axis=-1), axis=-1) > 0
        )
        for j, n in enumerate(["none", "mid", "any", "inside"]):
            assert np.array_equal(d.hf.values[roster[:, j]].sum(1), b[n])
            assert np.array_equal(
                np.isin(roster[:, j], original).sum(1), b["kept_" + n]
            )
            assert np.array_equal((rest[:, j % 3, pool] >= 0).sum(1), b.restored)
        rebuilt = observed[(observed.year == y) & (observed.design == design)]
        slots = r[f"{y}_{design}_observed_pool"]
        lists = r[f"{y}_{design}_observed_ranks"]
        assert np.array_equal(rebuilt["mask"], np.arange(500))
        assert np.array_equal(slots.sum(1), rebuilt.pool)
        assert np.array_equal(slots @ d.hf.to_numpy(int), rebuilt.misses)
        assert np.all(np.diff(np.sort(lists, axis=-1), axis=-1) > 0)
        assert np.all(slots[np.arange(500)[:, None, None], lists])
        for j, n in enumerate(["none", "mid", "any", "inside"]):
            assert np.array_equal(d.hf.values[lists[:, j]].sum(1), rebuilt[n])
            assert np.array_equal(
                np.isin(lists[:, j], original).sum(1), rebuilt["kept_" + n]
            )
        for dates_paid in rest.transpose(1, 0, 2):
            assert np.array_equal(((dates_paid >= 0) & slots).sum(1), rebuilt.cost)
        if y == 2019 and design == "original":
            assert np.array_equal(roster[:, 0], s[:, 0])
    for m, draw in enumerate(rest):
        valid = np.isfinite(series)
        visible = np.zeros(153, bool)
        visible[times[m]] = True
        assert np.array_equal(draw[0] >= 0, draw[1] >= 0) and np.array_equal(
            draw[0] >= 0, draw[2] >= 0
        )
        eligible = np.where(draw[0] >= 0)[0]
        assert np.all(valid[eligible, draw[:, eligible]]) and not np.any(
            visible[draw[:, eligible]]
        )
        # Independent raw-series audit on every lake for 25 equally spaced replicates per season.
        if m % 20:
            continue
        for i, z in enumerate(series):
            known = np.where(visible & valid[i])[0]
            loss = -np.diff(z[known])
            if len(loss) < 1 or max(loss) <= 0:
                assert draw[0, i] < 0
                continue
            k = np.argmax(loss)
            left, right = known[k : k + 2]
            avail = np.flatnonzero(valid[i] & ~visible)
            inside = avail[(avail > left) & (avail < right)]
            if not len(inside):
                assert draw[0, i] < 0
            else:
                assert draw[2, i] in inside and draw[0, i] == min(
                    inside, key=lambda x: abs(2 * x - left - right)
                )
    print(
        y,
        "all archive selections and costs verified, timing rule cross-checked for",
        25 * len(ids),
        "series",
    )
