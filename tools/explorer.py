"""Build an offline viewer from the paired counts. Run after changing the reference results."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "docs" / "explorer.html"


def read(name):
    with (ROOT / "results" / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def render():
    trials = {"full": read("restore.csv"), "observed": read("observed_pool.csv")}
    data = {}
    for row in read("summary.csv"):
        year, model, pool = row["year"], row["model"], row["pool"]
        rows = [r for r in trials[pool] if r["year"] == year and r["design"] == model]
        counts = Counter(int(r["mid"]) - int(r["any"]) for r in rows)
        n = sum(counts.values())
        if n != int(row["trials"]) or sum(
            k * v for k, v in counts.items()
        ) / n != float(row["hit_delta"]):
            raise ValueError("Run python run.py --check to inspect inconsistent inputs")
        data[f"{year}-{pool}-{model}"] = {
            **{
                k: float(v)
                for k, v in row.items()
                if k not in {"year", "model", "pool"}
            },
            "hist": sorted(counts.items()),
        }
    payload = json.dumps(data, separators=(",", ":"), allow_nan=False)
    return (
        (ROOT / "tools" / "explorer.template.html")
        .read_text(encoding="utf-8")
        .replace("__DATA__", payload)
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="Exit if the published page is stale."
    )
    if parser.parse_args().check:
        if HTML.read_text(encoding="utf-8") != render():
            raise SystemExit("Stale explorer. Run python tools/explorer.py")
        print("Explorer matches reference counts.")
    else:
        HTML.write_text(render(), encoding="utf-8")
