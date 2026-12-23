"""Extract three donor calendars without reading human drainage labels."""

import argparse
import hashlib
from pathlib import Path

import h5py
import numpy as np
import pandas as pd

donors = {
    "CW2018_1129": "ab68bb3aea318d6f77c4bc3ef7869b411bd9419d",
    "CW2019_2233": "a156ec12a3263205307e9e657ca87685e072083a",
    "CW2019_1641": "a7f42badb2258c199c9b39bd562fc51e096303ef",
}


def extract(raw):
    rows = []
    for lake, digest in donors.items():
        f = raw / (lake + ".nc")
        assert hashlib.sha1(f.read_bytes()).hexdigest() == digest
        with h5py.File(f) as ds:
            inside = ds["lake_boundary"][:] == 1
            assert inside.any() and ds["time"].shape == (153,)
            day1 = np.datetime64(lake[2:6] + "-05-01", "D")
            assert np.all(
                np.datetime64("1970-01-01") + ds["time"][:].astype("timedelta64[D]")
                == day1 + np.arange(153)
            )
            rr, cc = np.where(inside)
            yy = slice(rr.min(), rr.max() + 1)
            xx = slice(cc.min(), cc.max() + 1)
            local = inside[yy, xx]
            flags = ds["cloud_mask"][:, yy, xx][:, local]
            for j in range(153):
                if j % 51 == 0:
                    images = ds["reflectance"][j : j + 51, :, yy, xx][:, :, local]
                a = images[j % 51]
                c = flags[j]
                ok = (
                    np.all(np.isfinite(a), axis=0)
                    & np.any(a > 0, axis=0)
                    & np.isin(c, [0, 1])
                )
                n = ok.sum()
                q = ok.mean()
                fcloud = (c[ok] == 1).mean() if n else np.nan
                kind = (
                    "no_image"
                    if n == 0
                    else "partial"
                    if q < 0.9
                    else "heavy"
                    if fcloud >= 0.8
                    else "other"
                )
                rows.append(
                    [
                        lake,
                        j,
                        str(day1 + j),
                        inside.sum(),
                        n,
                        (c[ok] == 1).sum(),
                        kind,
                        int(np.isfinite(ds["p_water"][j])),
                    ]
                )
    df = pd.DataFrame(
        rows,
        columns=[
            "source",
            "day",
            "date",
            "footprint",
            "valid",
            "cloudy",
            "state",
            "fraction_available",
        ],
    )
    print(df.groupby(["source", "state"]).fraction_available.agg(["size", "sum"]))
    return df


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("raw", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    extract(args.raw).to_csv(args.output, index=False)
