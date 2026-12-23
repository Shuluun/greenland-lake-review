"""Optional, checksum-verified downloads for the proxy and upstream audits."""

import argparse
import hashlib
import subprocess
import tempfile
from pathlib import Path

from clouds import donors
from external import inputs

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("folder", type=Path)
extras = p.add_mutually_exclusive_group()
extras.add_argument(
    "--mat-only",
    action="store_true",
    help="Only get the three catalogue files for the scene audit",
)
extras.add_argument(
    "--clouds",
    action="store_true",
    help="Also fetch the three 2018/2019 Stanford donor images (~313 MB)",
)
args = p.parse_args()
args.folder.mkdir(parents=True, exist_ok=True)
url = "https://raw.githubusercontent.com/goodnesglaciers/"
sources = {
    "stevens2022.mat": url
    + "mechanistic_drainage_catalogue_2022/v1.0.0/catalogues/environs_lakes_2022B_250505_archive.mat",
    "imageID_2022_250523.mat": url
    + "lakes_cluster/main/homogeneous_poisson/imageID_2022_250523.mat",
    "all_JD_nums_2022.mat": url
    + "lakes_cluster/main/homogeneous_poisson/all_JD_nums_2022.mat",
}


def fetch(name, url, hashname, checksum):
    target = args.folder / name

    def verify(path):
        assert hashlib.new(hashname, path.read_bytes()).hexdigest() == checksum, (
            f"Source version changed: {name}"
        )

    if target.exists():
        verify(target)
        return
    with tempfile.TemporaryDirectory(dir=args.folder) as td:
        path = Path(td) / name
        subprocess.run(
            [
                "curl",
                "-fsSL",
                "--max-filesize",
                "150000000",
                "--max-time",
                "180",
                url,
                "-o",
                str(path),
            ],
            check=True,
        )
        verify(path)
        path.replace(target)
    print("Verified", name)


if not __debug__:
    p.error("Assertions must be enabled.")
for key, u in sources.items():
    fetch(key, u, "sha256", inputs[key][0])
if not args.mat_only:
    for name, num, checksum in [
        ("basins_hybrid_500m.gpkg", 115711, "bbe44ba14d20e61ebb8c9d71e36c283a"),
        ("basins_hybrid_100m.tif", 115705, "c82ee929435fc81687e51e5fed5d321b"),
    ]:
        fetch(
            name,
            f"https://dataverse.geus.dk/api/access/datafile/{num}",
            "md5",
            checksum,
        )
if args.clouds:
    for lake, digest in donors.items():
        name = lake + ".nc"
        fetch(
            name,
            "https://stacks.stanford.edu/file/druid:sf350xp4038/data/"
            + lake[:6]
            + "/"
            + name,
            "sha1",
            digest,
        )
