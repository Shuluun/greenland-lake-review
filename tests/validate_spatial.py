"""Independently check projected separations, sample membership, counts and hit rosters."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyproj
import shapely as s
from shapely.geometry import shape

poly = json.loads(Path("polygons.json").read_text())
to = pyproj.Transformer.from_crs(4326, 3413, always_xy=True).transform
p = {k: s.transform(shape(g), to, interleaved=False) for k, g in poly.items()}
m = pd.read_csv("train_mask.csv")
data = pd.read_csv("scores.csv", index_col=0)
sp = pd.read_csv("spatial.csv")
rr = pd.read_csv("rosters.csv.gz")
for year, tag in [(2019, "test"), (2018, "other")]:
    ts = data.index[data.split == tag]
    tr = data.index[data.split == "train"]
    assert set(ts).isdisjoint(tr)
    test = np.array([p[i] for i in ts])
    train = np.array([p[i] for i in tr])
    # All geometry pairs brute force, not the original index.
    d = s.distance(test[:, None], train[None, :])
    c = s.distance(s.centroid(test)[:, None], s.centroid(train)[None, :])
    ii, jj = np.where(d == 0)
    over = s.area(s.intersection(test[ii], train[jj]))
    print(
        year,
        len(ts),
        "touch or intersect",
        len(set(ii)),
        "positive area overlap",
        len(set(ii[over > 0])),
        "centroid <1km",
        (c.min(1) < 1000).sum(),
        "edge <1km",
        (d.min(1) < 1000).sum(),
    )
    for km in [1, 5]:
        t = m[(m.split == year) & (m.design == "buffer" + str(km))]
        keep = t[t.retained == 1].lake_id
        assert set(keep) == set(tr[d.min(0) >= 1000 * km])
        print(year, km, "minimum retained distance m", d[:, tr.isin(keep)].min())
    for name, metric in [("center1", c), ("outline1", d)]:
        assert set(ts[metric.min(1) >= 1000]) == set(
            rr[(rr.split == year) & (rr.design == name)].lake_id
        )
for row in sp.itertuples():
    a = rr[(rr.split == row.split) & (rr.design == row.design) & (rr.pool == row.pool)]
    assert a.groupby("lake_id").eligible.nunique().max() == 1
    for meth in "ABD":
        d = a[a.method == meth].set_index("lake_id")
        assert len(d) == row.n and d.index.is_unique
        e = d[d.eligible == 1]
        assert len(e) == row.eligible and data.loc[e.index].hf.sum() == row.misses
        top = e.sort_values("score", ascending=False).head(row.k)
        assert set(top.index) == set(d[d.selected == 1].index)
        assert data.loc[top.index, "hf"].sum() == getattr(row, meth)
print("All 42 spatial lists verified.")
