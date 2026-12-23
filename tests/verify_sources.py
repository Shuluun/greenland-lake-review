"""Optional upstream check with the two original public deposits available locally."""

import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import h5py
import numpy as np
import pandas as pd

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("archive", type=Path, help="Dunmire et al. OUTPUT.zip")
p.add_argument(
    "stanford",
    type=Path,
    help="Directory containing the original labels/ and splits/ folders",
)
args = p.parse_args()
if not __debug__:
    p.error("Assertions must be enabled.")
base = Path(__file__).resolve().parents[1] / "data"
assert (
    hashlib.md5(args.archive.read_bytes()).hexdigest()
    == "7e2fc18fc71dd9ae00a917b26ee5152e"
)
for file in (base / "splits").rglob("*.json"):
    assert (args.stanford / file.relative_to(base)).read_bytes() == file.read_bytes()
outlines = json.loads((base / "polygons.json").read_text())
found = set()
with TemporaryDirectory() as tmp, ZipFile(args.archive) as z:
    for year in (2018, 2019):
        name = f"labels/labels_CW_{year}.csv"
        labels = pd.read_csv(base / name)
        original = pd.read_csv(args.stanford / name)
        pd.testing.assert_frame_equal(labels, original[labels.columns])
        expected = set(labels.lake_id)
        geo = json.loads(z.read(f"OUTPUT/labels/labels_{year}_volumes.geojson"))
        assert geo["crs"]["properties"]["name"].endswith("CRS84")
        for feature in geo["features"]:
            key = feature["properties"]["new_id"]
            if key in expected:
                assert key not in found and feature["geometry"] == outlines[key]
                found.add(key)
        assert expected <= found
        raw = z.extract(f"OUTPUT/netcdfs/all_lakes_{year}.nc", tmp)
        with h5py.File(raw) as full, h5py.File(base / f"{year}.nc") as subset:
            ids = subset["ids"][:].view("S11").ravel().astype(str)
            assert len(ids) == len(expected) and set(ids) == expected
            rows = pd.Index(full["ids"][:].view("S11").ravel().astype(str)).get_indexer(
                ids
            )
            assert min(rows) >= 0
            np.testing.assert_array_equal(full["time"][:], subset["time"][:])
            np.testing.assert_array_equal(
                full["S2_water"][:][rows], subset["S2_water"][:]
            )
assert set(outlines) == found
print(
    "Original split files, label columns, dates, fractions and polygons match for",
    len(found),
    "lake-seasons.",
)
