"""Read the fixed scene manifest and check original Sentinel-2 L1C bytes."""

import csv
import hashlib
import tempfile
import urllib.request
from pathlib import Path
from xml.etree import ElementTree as ET

BASE = "https://storage.googleapis.com/gcp-public-data-sentinel-2/tiles/22/W/EB/"


def products():
    with Path(__file__).with_name("products.csv").open() as f:
        return list(csv.DictReader(f))


def fetch(url, dest, digest):
    def check(f):
        with f.open("rb") as data:
            if hashlib.file_digest(data, "sha256").hexdigest() != digest:
                raise ValueError("Checksum mismatch for " + dest.name)

    if dest.exists():
        check(dest)
        return
    with tempfile.TemporaryDirectory(dir=dest.parent) as td:
        tmp = Path(td) / dest.name
        with urllib.request.urlopen(url, timeout=150) as res, tmp.open("wb") as out:
            for block in iter(lambda: res.read(2**20), b""):
                out.write(block)
        check(tmp)
        tmp.replace(dest)


def retrieve(folder, item):
    folder.mkdir(exist_ok=True, parents=True)
    day = item["date"]
    root = BASE + item["safe"] + "/"
    meta = folder / (day + ".xml")
    fetch(root + "MTD_MSIL1C.xml", meta, item["xml_sha256"])
    files = ET.parse(meta).findall(".//IMAGE_FILE")
    for band in ["B02", "B04", "B10", "B11"]:
        (ref,) = [v.text for v in files if v.text.endswith("_" + band)]
        fetch(root + ref + ".jp2", folder / f"{day}_{band}.jp2", item[band + "_sha256"])
