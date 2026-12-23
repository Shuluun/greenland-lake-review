"""Use GDAL with GEUS ensemble hybrid products. All projected coordinates are EPSG:3413."""

import argparse
import csv
import json
from pathlib import Path

from osgeo import gdal, ogr, osr

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("folder", type=Path)
p.add_argument(
    "points", type=Path, help="Projected 2022 coordinates produced by external.py"
)
p.add_argument("output", type=Path)
p.add_argument(
    "--audit",
    action="store_true",
    help="Also match all 1,679 original outlines against the bundled basin assignments.",
)
a = p.parse_args()
gdal.UseExceptions()
ogr.UseExceptions()
root = Path(__file__).resolve().parent
ds = ogr.Open(str(a.folder / "basins_hybrid_500m.gpkg"))
layer = ds.GetLayer(0)
r = gdal.Open(str(a.folder / "basins_hybrid_100m.tif"))
crs = layer.GetSpatialRef()
assert crs.IsSame(r.GetSpatialRef()) and crs.GetAuthorityCode(None) == "3413"
inverse = gdal.InvGeoTransform(r.GetGeoTransform())


def match(point, outline=None):
    x, y = point.GetX(), point.GetY()
    layer.SetSpatialFilter(outline if outline is not None else point)
    ids = []
    covered = []
    for f in layer:
        geom = f.GetGeometryRef()
        if geom.Intersects(point):
            ids.append(f["basin_id"])
        if (
            outline is not None
            and geom.Intersects(outline)
            and geom.Intersection(outline).GetArea() / outline.GetArea() > 1e-8
        ):
            covered.append(f["basin_id"])
    assert len(ids) == 1
    i, j = gdal.ApplyGeoTransform(inverse, x, y)
    assert 0 <= i < r.RasterXSize and 0 <= j < r.RasterYSize
    fine = int(r.ReadAsArray(int(i), int(j), 1, 1)[0, 0])
    assert fine > 0
    return ids[0], fine, len(covered)


if a.audit:
    geo = osr.SpatialReference()
    geo.ImportFromEPSG(4326)
    geo.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    convert = osr.CoordinateTransformation(geo, crs)
    polygons = json.loads((root.parent / "data/polygons.json").read_text())
    with (root / "inputs/basins.csv").open() as f:
        table = list(csv.DictReader(f))
    assert len(table) == len(polygons) == 1679
    for row in table:
        g = ogr.CreateGeometryFromJson(json.dumps(polygons[row["lake_id"]]))
        g.Transform(convert)
        if not g.IsValid():
            g = g.MakeValid()
        assert match(g.Centroid(), g) == tuple(
            int(row[k]) for k in ["basin", "hybrid100", "n_basins"]
        )
    print("All basin memberships verified.")
with a.points.open() as src, a.output.open("x", newline="") as dst:
    writer = csv.writer(dst)
    writer.writerow(["lake_id", "basin", "hybrid100"])
    for row in csv.DictReader(src):
        pt = ogr.Geometry(ogr.wkbPoint)
        pt.AddPoint_2D(float(row["x"]), float(row["y"]))
        writer.writerow([row["lake_id"], *match(pt)[:2]])
