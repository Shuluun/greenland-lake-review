"""Offline table checks, synthetic radiometry tests and optional scene replay comparison."""

import argparse
import tempfile
from itertools import combinations
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
import pandas as pd
from decisions import choose
from extract import extract, water
from scenes import products

from summarize import run

HERE = Path(__file__).resolve().parent


def synthetic():
    d = np.array([1, 3, 5, 7, 9])
    hidden = np.array([False, True, True, False, False])
    # Days 3 and 5 tie around day 4. Hidden values cannot affect selection.
    for values in ([8, 2, 7, 3, 1], [8, 20, -5, 3, 1]):
        assert choose(d, np.array(values), hidden) == 3
    assert choose(d, np.array([8, np.nan, 7, 3, 1]), hidden) == 5
    assert choose(d, np.array([8, 7, 6, 7, 1]), hidden) == -1
    assert choose(d, np.array([1, 4, 3, 7, 9]), hidden) == -1
    b = np.array([5900, 5901, 2000, 1000], dtype="uint16")
    r = np.array([4100, 4100, 1000, 1000], dtype="uint16")
    assert water(b, r, 0).tolist() == [False, True, True, False]
    assert water(b + 1000, r + 1000, -1000).tolist() == water(b, r, 0).tolist()
    assert not water(b + 1000, r + 1000, 0)[1]
    # Check cloud, incomplete and water cases at one central sample.
    loc = (np.array([60]), np.array([60]))
    tile = {"angular": loc, "native": loc}
    stack = [
        np.full((n, n), val, dtype="uint16")
        for n, val in [(120, 6000), (120, 4200), (20, 1050), (60, 1400)]
    ]
    m = extract(stack, -1000, tile)
    assert m["status"] == "clear" and m["fraction"] == 1 and m["uncorrected"] == 0
    stack[0].fill(4200)
    stack[2].fill(1101)
    assert extract(stack, -1000, tile)["status"] == "cloud"
    stack[2].fill(1100)
    assert extract(stack, -1000, tile)["status"] == "clear"
    stack[0][60, 60] = 0
    assert extract(stack, -1000, tile)["status"] == "incomplete"


def check_counts(observations, dest):
    """Independent list-based check of the fraction vs count retrieval decisions."""
    frames = [
        pd.read_csv(observations / (s["date"] + ".csv"))
        for s in products()
        if s["date"].startswith("2022")
    ]
    x = pd.concat(frames)
    x = x[(x.group == "catalogue") & x.listed.eq(1) & x.status.eq("clear")]
    days = sorted(x.doy.unique())

    def pick(tab, field, mask):
        seen = [(d, v) for d, v in tab[field].items() if d not in mask]
        falls = [(v - w, a, b) for (a, v), (b, w) in zip(seen, seen[1:]) if v > w]
        if not falls:
            return None
        _, a, b = max(falls, key=lambda z: z[0])
        options = [t for t in mask if t in tab.index and a < t < b]
        return min(options, key=lambda d: abs(2 * d - a - b), default=None)

    counts = pd.read_csv(dest / "decisions.csv")
    for required, name in [(3, "at_least_three"), (8, "all_eight")]:
        ref = counts[(counts.comparator == "counts") & (counts.panel == name)]
        locations = set()
        for mask in combinations(days, 2):
            row = ref[(ref.hide_a == str(mask[0])) & (ref.hide_b == str(mask[1]))].iloc[
                0
            ]
            metrics = dict(neither=0, first_only=0, second_only=0, same=0, different=0)
            for k, g in x.groupby("key"):
                if len(g) < required:
                    continue
                tab = g.sort_values("doy").set_index("doy")
                a, b = pick(tab, "fraction", mask), pick(tab, "count", mask)
                if a != b:
                    locations.add(k)
                if a is None:
                    state = "neither" if b is None else "second_only"
                elif b is None:
                    state = "first_only"
                else:
                    state = "same" if a == b else "different"
                metrics[state] += 1
            assert all(row[key] == value for key, value in metrics.items())
        assert (
            len(locations)
            == ref.loc[ref.hide_a == "pooled", "locations_changed"].iloc[0]
        )


def tables(folder):
    def read(name):
        return pd.read_csv(folder / (name + ".csv"))

    def pooled(name):
        df = read(name)
        return df[df.day == "pooled"]

    manifest = products()
    assert len(set(s["date"] for s in manifest)) == len(manifest) == 12
    for s in manifest:
        assert s["date"] == s["safe"].split("_")[2][:8]
        assert int(s["offset"]) == (-1000 if s["date"].startswith("2022") else 0)
    av = pooled("availability")
    assert (av.possible == av.clear + av.cloud + av.incomplete).all()
    p = pooled("calibration")
    test = p[(p.group == "val") & (p["sample"] == "wet") & (p.grid == "fraction")].iloc[
        0
    ]
    print(
        f"2019 wet validation pairs {test.n}, MAE {test.mae:.8f}, signed {test.bias:+.8f}"
    )
    assert test.n >= 30 and test.mae <= 0.03 and abs(test.bias) <= 0.02
    for k in ["train", "val"]:
        q = av[(av.year == 2019) & (av.group == k)].iloc[0]
        assert q.matched + q.archived_only == q.archived
        assert q.matched + q.local_only == q.clear
        assert (p[(p.group == k) & (p["sample"] == "all")].n == q.matched).all()
    a = av[av.year == 2022]
    c = a[a.group == "catalogue"].clear.sum()
    assert pooled("catalogue").n.sum() == c
    totals = pooled("offset").set_index("support").n
    assert totals.catalogue_2022 == c and totals.fixed_2019 == a.clear.sum() - c
    for name, keys in [
        ("catalogue", ["listed", "positive"]),
        ("boundaries", ["quantity"]),
        ("offset", ["support"]),
    ]:
        frame = read(name)
        table = frame[frame.day == "pooled"].set_index(keys)
        for key, g in frame[frame.day != "pooled"].groupby(
            keys if len(keys) > 1 else keys[0]
        ):
            row = table.loc[key]
            assert g.n.sum() == row.n
            for field in ["mean_x", "mean_y", "bias", "mae"]:
                assert abs((g[field] * g.n).sum() / row.n - row[field]) < 2e-9
    choices = read("decisions")
    cols = ["neither", "first_only", "second_only", "same", "different"]
    assert (choices[cols].sum(axis=1) == choices.lake_masks).all()
    for _, grp in choices.groupby(["comparator", "panel"]):
        pooled_row = grp[grp.hide_a == "pooled"].iloc[0]
        singles = grp[grp.hide_a != "pooled"]
        assert len(singles) == 28 and pooled_row.lake_masks == pooled_row.locations * 28
        assert (singles[cols].sum() == pooled_row[cols]).all()
    panel = read("sensitivity")
    all_dates = panel[panel.omitted_day == "none"].set_index("panel")
    assert all_dates.loc["available", "n"] == c
    balanced = panel[panel.panel == "balanced"]
    assert balanced.lakes.nunique() == 1 and balanced.paired_locations.nunique() == 1
    assert (
        balanced.n
        == balanced.lakes * (7 + (balanced.omitted_day == "none").astype(int))
    ).all()
    assert (
        balanced.paired_n
        == balanced.paired_locations
        * (7 + (balanced.omitted_day == "none").astype(int))
    ).all()
    assert (panel.above_005 <= panel.listed_zeros).all()
    assert (panel.mean_offset_difference >= 0).all()
    b = pooled("boundaries")
    assert b.n.nunique() == 1 and (b.n <= b.possible).all()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--observations", type=Path)
    args = p.parse_args()
    if not __debug__:
        p.error("Run without -O.")
    synthetic()
    dest = HERE / "results"
    tables(dest)
    ET.parse(dest / "measurement.svg")
    if args.observations:
        check_counts(args.observations, dest)
        with tempfile.TemporaryDirectory() as tmp:
            run(args.observations, Path(tmp))
            for ref in sorted(dest.glob("*.csv")):
                pd.testing.assert_frame_equal(
                    pd.read_csv(ref),
                    pd.read_csv(Path(tmp) / ref.name),
                    check_exact=False,
                    rtol=0,
                    atol=1e-8,
                )
    print("Checks passed.")
