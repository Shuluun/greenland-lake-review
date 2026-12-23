"""Process the independent 2022 FASTER proxy without using expert timing as features."""

import argparse
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd
import pyproj
from scipy.io import loadmat

inputs = {
    "stevens2022.mat": (
        "5859e3ddaa99afbdbb8e1e009c4460a3b6a0a926e942df462b802a63f3172daf",
        "environs_lakes",
    ),
    "imageID_2022_250523.mat": (
        "02b407a990e851397617b5fc73a5ef5e280e5c38cc2df67b103154aef9d9cd96",
        "imageID_2022",
    ),
    "all_JD_nums_2022.mat": (
        "ced84414f8915ad2be8f9524b9ec38e440dc7d8d78812374aa0df0ebdb0c50d2",
        "all_JD_nums",
    ),
}


def source(path, file):
    digest, key = inputs[file]
    assert hashlib.sha256((path / file).read_bytes()).hexdigest() == digest
    return loadmat(path / file, simplify_cells=True)[key]


def position(raw, output):
    src = source(raw, "stevens2022.mat")
    x, y = pyproj.Transformer.from_crs(4326, 3413, always_xy=True).transform(
        src["lon"], src["lat"]
    )
    pd.DataFrame({"lake_id": np.arange(1, 343), "x": x, "y": y}).dropna().to_csv(
        output, index=False
    )


def proxy(raw, groups, dest):
    src = source(raw, "stevens2022.mat")
    p = src["pixel_counts"]
    dates = source(raw, "all_JD_nums_2022.mat").astype(int)
    images = source(raw, "imageID_2022_250523.mat")["lake"]
    assert p.shape == (342, 45) and len(images) == 342 and np.all(np.diff(dates) > 0)
    seen = np.zeros_like(p, dtype=bool)
    for i, item in enumerate(images):
        q = np.atleast_1d(item["plot_IDs"]).astype(int)
        assert len(q) == item["num_plot_IDs"] and np.all((q >= 1) & (q <= 45))
        seen[i, q - 1] = True
    positive = p > 0
    label = src["drainage_type_num"]
    finite = np.isfinite(label)
    keep = np.isin(label, [1, 2, 3, 5])
    # A peak date check on the data layout only. Interpolated series are never used for predictors.
    peak = p.argmax(1)
    interpolated = src["pixel_interp"][np.arange(len(p)), dates[peak] - 1]
    assert np.allclose(interpolated[finite], p.max(1)[finite])
    g = pd.read_csv(groups, index_col="lake_id").loc[np.flatnonzero(keep) + 1]
    assert (
        len(g) == 276
        and g.index.is_unique
        and (g.basin > 0).all()
        and (g.hybrid100 > 0).all()
    )
    hf = (label[keep] == 1).astype(int)
    select = (dates >= 121) & (dates <= 273)
    audit = []
    for name, visible in [
        ("listed", seen),
        ("union", seen | positive),
        ("positive_only", positive),
    ]:
        series = np.full((len(g), 153), np.nan)
        series[:, dates[select] - 121] = np.where(visible, p, np.nan)[keep][:, select]
        n = np.isfinite(series).sum(1)
        audit.append(
            [
                name,
                len(p),
                finite.sum(),
                keep.sum(),
                hf.sum(),
                len(dates),
                select.sum(),
                positive.sum(),
                (positive & ~seen).sum(),
                np.sum((p > 0) & (p < 10000)),
                (n < 2).sum(),
                np.median(n),
                g.basin.nunique(),
            ]
        )
        yield name, series, g, hf
    pd.DataFrame(
        audit,
        columns=[
            "mode",
            "locations",
            "labelled",
            "included",
            "hf",
            "dates",
            "season_dates",
            "all_positive",
            "outside_list",
            "positives_below_10000",
            "fewer_than_two",
            "median_records",
            "basins",
        ],
    ).to_csv(dest / "proxy_audit.csv", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("raw", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    position(args.raw, args.output)
