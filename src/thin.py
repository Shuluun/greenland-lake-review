"""Test date removal on 500 paired masks of the 2019 test season."""

import numpy as np
import pandas as pd

from models import (
    augmasks,
    choose,
    data,
    extract,
    masks,
    predict,
    restored,
    te,
    water,
    y,
)

model, score, pool = restored()
masks500 = masks(22122026, 500)
base = choose(score[:, te], pool[te], 20)
assert (y[te][base].sum(1)[:2] == [7, 7]).all()
print("intact hits", y[te][base].sum(1))
rows = []
rosters = []
for idx, m in enumerate(masks500):
    f = extract(water[te], m)
    ps, _ = predict(model, f)
    ranked = choose(ps, pool[te], 20)
    rosters.append(ranked)
    hits = y[te][ranked].sum(1)
    counts = np.isfinite(water[te][:, m]).sum(1)
    row = {
        "mask": idx,
        "median_obs": np.median(counts),
        "few": (counts < 2).sum(),
        "no_decline": np.isnan(f[:, 10]).sum(),
        "delta": hits[1] - hits[0],
        "change_D": hits[2] - hits[0],
        "overlap_AB": len(np.intersect1d(ranked[0], ranked[1])),
    }
    for j, meth in enumerate("ABD"):
        row["hits_" + meth] = hits[j]
        row["kept_" + meth] = len(np.intersect1d(base[j], ranked[j]))
    rows.append(row)
out = pd.DataFrame(rows)
out.to_csv("thinning.csv", index=False)
np.savez_compressed(
    "masks_and_selections.npz",
    train_masks=augmasks,
    test_masks=masks500,
    full=base,
    selected=np.stack(rosters),
    lakes=data.index[te].to_numpy("U"),
)
print(out.describe(percentiles=[0.05, 0.50, 0.95]).T.to_string())
print("B-A distribution", out.delta.value_counts().sort_index().to_dict())
print("D-A distribution", out.change_D.value_counts().sort_index().to_dict())
