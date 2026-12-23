"""Measure inter-polygon proximity in EPSG:3413 without using event labels."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyproj
import shapely as s
from scipy.spatial.distance import cdist
from shapely.geometry import shape

polys = json.loads(Path("polygons.json").read_text())
labels = pd.read_csv("scores.csv", index_col=0).sort_index()
project = pyproj.Transformer.from_crs(4326, 3413, always_xy=True)
raw = np.array([shape(polys[k]) for k in labels.index])
geo = s.transform(raw, project.transform, interleaved=False)
bad = ~s.is_valid(geo)
geo[bad] = s.make_valid(geo[bad])
print("repaired", sum(bad), "nonempty polygons", len(geo))
assert s.is_valid(geo).all() and not s.is_empty(geo).any()
cent = s.get_coordinates(s.centroid(geo))
t = np.flatnonzero(labels.split.eq("train"))
v = np.flatnonzero(labels.split.isin(["test", "other"]))
C = cdist(cent[v], cent[t])
# Exact polygon distances within 5 km. Farther pairs stored as infinite for thresholding only.
r, c = s.STRtree(geo[t]).query(geo[v], predicate="dwithin", distance=5000.01)
E = np.full(C.shape, np.inf)
E[r, c] = s.distance(geo[v][r], geo[t][c])
dist = pd.DataFrame(
    {
        "x": cent[v, 0],
        "y": cent[v, 1],
        "nearest_centroid_m": C.min(axis=1),
        "nearest_polygon_m_within_5000": np.where(E.min(1) <= 5000, E.min(1), np.nan),
    },
    index=labels.index[v],
)
dist.to_csv("distances.csv")
np.savez_compressed(
    "pairs.npz",
    train=labels.index[t].to_numpy("U"),
    target=labels.index[v].to_numpy("U"),
    poly=E,
    cent=C,
)
for split in ["test", "other"]:
    ix = labels.split.to_numpy()[v] == split
    print(
        split,
        "overlap",
        sum(E[ix].min(axis=1) == 0),
        "centroid1km",
        sum(C[ix].min(axis=1) < 1000),
        "edge1km",
        sum(E[ix].min(axis=1) < 1000),
        "train remaining at 1/5km",
        [(E[ix].min(axis=0) >= f).sum() for f in (1000, 5000)],
    )
