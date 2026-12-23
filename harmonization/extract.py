"""Reconstruct clear-scene S2 fractions. Run from the repository root."""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from xml.etree import ElementTree as ET

import h5py
import numpy as np
import pandas as pd
import rasterio
import shapely
from pyproj import Transformer
from rasterio.features import geometry_mask
from rasterio.transform import Affine
from scipy import ndimage

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "extension"))
from external import source  # noqa: E402
from scenes import products, retrieve  # noqa: E402

project = Transformer.from_crs(4326, 32622, always_xy=True).transform
margin = shapely.box(500160, 7590420, 609600, 7699860)
X, Y = 499980, 7700040


def footprints(raw):
    """Keep both outline years distinct. Identifiers are never inferred from row order across data sets."""
    past = json.loads((ROOT / "data/polygons.json").read_text())
    entries = []
    for group in ["train", "val"]:
        path = ROOT / f"data/splits/essd_CW_2019only/{group}_ids.json"
        for name in json.loads(path.read_text()):
            entries.append((name, group, shapely.geometry.shape(past[name])))
    bounds = source(raw, "stevens2022.mat")["boundaries"]
    for n, b in enumerate(bounds, 1):
        if np.size(b["lon"]) > 2:
            entries.append(
                (
                    str(n),
                    "catalogue",
                    shapely.Polygon(np.column_stack((b["lon"], b["lat"]))),
                )
            )
    for key, group, outline in entries:
        geo = outline if outline.is_valid else outline.buffer(0)
        metric = shapely.transform(geo, project, interleaved=False)
        if not geo.is_empty and metric.within(margin):
            assert metric.area > 0 and metric.is_valid
            yield dict(
                key=key,
                group=group,
                repaired=not outline.is_valid,
                geo=geo,
                metric=metric,
                area_km2=metric.area / 1e6,
                repair_change=abs(geo.area - outline.area) / geo.area,
            )


def centres(poly, geographic):
    s = 10 / (np.pi * 6378137 / 180) if geographic else 10
    # The native grid has a 10 m aligned UTM origin. Anchor angular cells at (0, 0).
    x0, y0, x1, y1 = np.array(poly.bounds) / s
    left, top = np.floor(x0), np.ceil(y1)
    shape = (int(top - np.floor(y0)), int(np.ceil(x1) - left))
    a, b = np.nonzero(
        geometry_mask(
            [poly], shape, Affine(s, 0, left * s, 0, -s, top * s), invert=True
        )
    )
    x, y = (b + left + 0.5) * s, (top - a - 0.5) * s
    if geographic:
        x, y = project(x, y)
    assert len(x) and len(y)
    return np.floor((Y - y) / 10).astype("int32"), np.floor((x - X) / 10).astype(
        "int32"
    )


def neighbours(p):
    """Reciprocal best area matches, using the two available sets of geometries."""
    old = [g for g in p if g["group"] != "catalogue"]
    new = [g for g in p if g["group"] == "catalogue"]
    overlap = np.zeros((len(old), len(new)))
    idx = shapely.STRtree([q["metric"] for q in new])
    for i, g in enumerate(old):
        for j in idx.query(g["metric"]):
            a, b = g["metric"], new[j]["metric"]
            inter = a.intersection(b).area
            overlap[i, j] = inter / (a.area + b.area - inter)
    rows = []
    for i, j in enumerate(overlap.argmax(1)):
        if overlap[i, j] >= 0.50 and overlap[:, j].argmax() == i:
            rows.append([old[i]["key"], new[j]["key"], overlap[i, j]])
    return pd.DataFrame(rows, columns=["old", "new", "iou"])


def disk(r):
    a, b = np.ogrid[-r : r + 1, -r : r + 1]
    return a * a + b * b <= r * r


def valid(dn):
    return (dn > 0) & (dn < 65535)


def level(dn, offset):
    return np.maximum(0, dn.astype("int32") + offset)


def water(blue, red, offset):
    b, r = level(blue, offset), level(red, offset)
    # Integer comparison handles zero denominators and excludes exact 0.18.
    return 100 * (b - r) > 18 * (b + r)


def extract(stack, off, foot):
    blue, red, cirrus, swir = stack
    r, c = foot["angular"]
    u, v = foot["native"]
    # Eight extra 20 m pixels exceed the combined radii of both filters.
    i0, i1 = min(r.min(), u.min()) // 2 - 8, max(r.max(), u.max()) // 2 + 9
    j0, j1 = min(c.min(), v.min()) // 2 - 8, max(c.max(), v.max()) // 2 + 9
    assert i0 >= 0 and j0 >= 0 and i1 <= 5490 and j1 <= 5490
    i, j = np.ogrid[i0:i1, j0:j1]
    b, d = blue[2 * i + 1, 2 * j + 1], red[2 * i + 1, 2 * j + 1]
    s, t = swir[i, j], cirrus[i // 3, j // 3]
    if not (valid(s) & valid(t) & valid(b) & valid(d)).all():
        return dict(status="incomplete")
    if not all(
        (valid(blue[x, y]) & valid(red[x, y])).all() for x, y in [(r, c), (u, v)]
    ):
        return dict(status="incomplete")
    cl = ((level(s, off) > 1000) | (level(t, off) > 100)) & ~water(b, d, off)
    if cl.any():
        cl = ndimage.binary_dilation(ndimage.binary_erosion(cl, disk(2)), disk(5))
        if any(cl[x // 2 - i0, y // 2 - j0].any() for x, y in [(r, c), (u, v)]):
            return dict(status="cloud")
    mapped = water(blue[u, v], red[u, v], off)
    return dict(
        status="clear",
        fraction=water(blue[r, c], red[r, c], off).mean(),
        uncorrected=water(blue[r, c], red[r, c], 0).mean(),
        native=mapped.mean(),
        utm_water_km2=mapped.sum() * 0.0001,
    )


def bands(folder, item):
    day = item["date"]
    xml = ET.parse(folder / (day + ".xml"))
    offsets = {int(x.text) for x in xml.findall(".//RADIO_ADD_OFFSET")} or {0}
    assert (
        offsets == {int(item["offset"])}
        and int(xml.findtext(".//QUANTIFICATION_VALUE")) == 10000
    )
    assert float(xml.findtext(".//Cloud_Coverage_Assessment")) <= 90
    for code, size in [("B02", 10), ("B04", 10), ("B10", 60), ("B11", 20)]:
        with rasterio.open(folder / f"{day}_{code}.jp2") as f:
            assert f.crs.to_epsg() == 32622 and f.transform == Affine(
                size, 0, X, 0, -size, Y
            )
            assert f.shape == (109800 // size,) * 2 and f.dtypes == ("uint16",)
            yield f.read(1)


def main(raw, scene_dir, out):
    out.mkdir(parents=True, exist_ok=False)
    feet = list(footprints(raw))
    pairs = neighbours(feet)
    pairs.to_csv(out / "pairs.csv", index=False)
    print("Outlines", len(feet), "reciprocal matches", len(pairs), flush=True)
    for g in feet:
        g["angular"] = centres(g["geo"], True)
        g["native"] = centres(g["metric"], False)
    with h5py.File(ROOT / "data/2019.nc") as f:
        assert np.array_equal(f["time"][:], np.arange(365))
        archive = dict(
            zip(f["ids"][:].view("S11").ravel().astype(str), f["S2_water"][:])
        )
    counts = source(raw, "stevens2022.mat")["pixel_counts"]
    dates = source(raw, "all_JD_nums_2022.mat").astype(int)
    lists = source(raw, "imageID_2022_250523.mat")["lake"]
    assert counts.shape == (342, 45) and len(np.unique(dates)) == 45
    for item in products():
        day = item["date"]
        year = int(day[:4])
        n = datetime.strptime(day, "%Y%m%d").timetuple().tm_yday
        retrieve(scene_dir, item)
        rows = []
        stack = list(bands(scene_dir, item))
        for g in feet:
            key = g["key"]
            current = g["group"] == "catalogue"
            if year == 2019 and current:
                continue
            row = {
                k: g[k]
                for k in ["key", "group", "area_km2", "repaired", "repair_change"]
            }
            row.update(day=day, year=year, doy=n)
            row.update(extract(stack, int(item["offset"]), g))
            if year == 2019:
                row.update(archive=archive[key][n - 1])
            if current:
                k = int(key) - 1
                (j,) = np.flatnonzero(dates == n)
                row.update(
                    count=counts[k, j],
                    listed=int(j + 1 in np.atleast_1d(lists[k]["plot_IDs"])),
                )
            rows.append(row)
        del stack
        df = pd.DataFrame(rows)
        print(day, df.status.value_counts().to_dict(), flush=True)
        df.to_csv(out / (day + ".csv"), index=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for f in ["raw", "scenes", "output"]:
        p.add_argument(f, type=Path)
    a = p.parse_args()
    with rasterio.Env(
        GDAL_NUM_THREADS="2", OPJ_NUM_THREADS="2", GDAL_CACHEMAX=256 * 1024**2
    ):
        main(a.raw, a.scenes, a.output)
