"""Independent arithmetic checks of the saved trial tables. Python standard library only."""

import csv
import hashlib
import sys
from collections import defaultdict
from pathlib import Path

here = Path(__file__).resolve().parent
folder = Path(sys.argv[1]) if len(sys.argv) > 1 else here / "results"
if not __debug__:
    raise RuntimeError("Run with assertions enabled")


def load(p):
    with p.open(newline="") as f:
        return list(csv.DictReader(f))


for line in (here / "inputs" / "SHA256SUMS").read_text().splitlines():
    digest, name = line.split("  ", 1)
    assert hashlib.sha256((here / "inputs" / name).read_bytes()).hexdigest() == digest
basin = load(here / "inputs" / "basins.csv")
assert len({r["lake_id"] for r in basin}) == len(basin) == 1679
cloud = load(here / "inputs" / "clouds.csv")
assert len({(r["source"], r["day"]) for r in cloud}) == len(cloud) == 459
for r in cloud:
    valid = int(r["valid"])
    assert 0 <= int(r["cloudy"]) <= valid <= int(r["footprint"])
    high = valid >= 0.9 * int(r["footprint"]) and int(r["cloudy"]) >= 0.8 * valid
    assert high == (r["state"] == "heavy")
assert sum(r["state"] == "heavy" for r in cloud) == 52
assert sum(int(r["fraction_available"]) for r in cloud if r["state"] == "heavy") == 0


def key(r):
    return r["year"], r["source"], r["mask"], r["model"]


def same(a, b):
    assert abs(float(a) - float(b)) < 0.0000011, (a, b)


for prefix, n in [("", 480), ("bridge_", 1000), ("proxy_", 144)]:
    if (
        prefix == "proxy_"
        and folder != here / "results"
        and not (folder / "proxy_trials.csv").exists()
    ):
        continue
    source = load(folder / (prefix + "trials.csv"))
    assert len(source) == n
    pairs = defaultdict(set)
    group = defaultdict(list)
    for row in source:
        k = key(row)
        group[k].append(row)
        nplan = int(row["n"]) // 10
        actual = min(nplan, int(row["pool"]))
        assert nplan == int(row["reviews"]) and int(row["filled"]) == actual
        if not prefix.startswith("proxy"):
            assert nplan == actual
        assert int(row["records"]) <= int(row["pool"])
        for col in ["mid", "random", "inside", "none"]:
            assert 0 <= int(row[col]) <= min(int(row["misses"]), actual)
            assert 0 <= int(row["ref_" + col]) <= actual
        for name, pref in [("hf_change", ""), ("overlap_change", "ref_")]:
            same(
                row[name],
                100 * (int(row[pref + "mid"]) - int(row[pref + "random"])) / nplan,
            )
        pairs[(*k[:3], row["donor"], row["rep"])].add(
            tuple(
                row[c]
                for c in ["reviews", "filled", "days", "pool", "misses", "records"]
            )
        )
    assert all(len(s) == 1 for s in pairs.values())
    summary = load(folder / (prefix + "summary.csv"))
    assert len(summary) == len(group)
    for item in summary:
        part = group[key(item)]
        for col in [
            "reviews",
            "filled",
            "records",
            "season_choice",
            "misses",
            "none",
            "mid",
            "random",
            "inside",
            "hf_change",
            "overlap_change",
        ]:
            same(item[col], sum(float(t[col]) for t in part) / len(part))
    inter = load(folder / (prefix + "intervals.csv"))
    assert len(inter) == len(summary) * 4
    for row in inter:
        assert float(row["p025"]) <= float(row["p975"])
        assert float(row["drop_min"]) <= float(row["drop_max"])
        part = group[key(row)]
        same(
            row["effect"],
            sum(float(t[row["measure"] + "_change"]) for t in part) / len(part),
        )
    for row in load(folder / (prefix + "intact.csv")):
        assert int(row["n"]) == int(row["flagged"]) + int(row["candidates"])
        assert int(row["flagged"]) == int(row["correct_flags"]) + int(
            row["incorrect_flags"]
        )
        assert int(row["hf"]) == int(row["correct_flags"]) + int(row["misses"])
    print(
        "Audited",
        len(source),
        "trial rows,",
        len(inter),
        "interval rows in",
        prefix + "trials.csv",
    )
    if folder != here / "results":
        for name in ("summary", "intervals", "intact", "trials"):
            file = prefix + name + ".csv"
            assert (folder / file).read_bytes() == (
                here / "results" / file
            ).read_bytes(), file + " differs from reference"

if (folder / "proxy_audit.csv").is_file():
    audit = load(folder / "proxy_audit.csv")
    assert len(audit) == 3 and all(
        int(r["outside_list"]) == 62 and int(r["included"]) == 276 for r in audit
    )
    assert (folder / "proxy_audit.csv").read_bytes() == (
        here / "results/proxy_audit.csv"
    ).read_bytes()
