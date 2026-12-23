"""Exploratory follow-up on which dates a reviewer would retrieve."""

from itertools import combinations

import numpy as np
import pandas as pd


def choose(days, values, hidden):
    """Return one midpoint day or -1 when the largest observed fall has no eligible date."""
    keep = np.isfinite(values)
    visible = np.flatnonzero(keep & ~hidden)
    if visible.size < 2:
        return -1
    falls = np.round(-np.diff(values[visible]), 12)
    largest = int(falls.argmax())
    if falls[largest] <= 0:
        return -1
    a, b = days[visible[largest : largest + 2]]
    inside = days[keep & hidden & (days > a) & (days < b)]
    if not len(inside):
        return -1
    return int(inside[np.abs(2 * inside - a - b).argmin()])


def decision_counts(days, left, right):
    rows = []
    changed = np.zeros(len(left), dtype=bool)
    for ix in combinations(range(len(days)), 2):
        hide = np.zeros(len(days), dtype=bool)
        hide[list(ix)] = True
        x = np.array([choose(days, z, hide) for z in left])
        y = np.array([choose(days, z, hide) for z in right])
        changed |= x != y
        rows.append(
            dict(
                locations_changed=sum(x != y),
                hide_a=int(days[ix[0]]),
                hide_b=int(days[ix[1]]),
                lake_masks=len(x),
                neither=sum((x < 0) & (y < 0)),
                first_only=sum((x >= 0) & (y < 0)),
                second_only=sum((y >= 0) & (x < 0)),
                same=sum((x >= 0) & (x == y)),
                different=sum((x >= 0) & (y >= 0) & (x != y)),
            )
        )
    df = pd.DataFrame(rows)
    keys = ["lake_masks", "neither", "first_only", "second_only", "same", "different"]
    assert (df.lake_masks == df[keys[1:]].sum(axis=1)).all()
    return [
        dict(
            hide_a="pooled",
            hide_b="pooled",
            locations_changed=sum(changed),
            **df[keys].sum().to_dict(),
        ),
        *rows,
    ]


def run_decisions(clear, pairs, out):
    dates = np.sort(clear.doy.unique())
    assert len(dates) == 8
    current = clear[(clear.group == "catalogue") & (clear.listed == 1)]

    def matrix(g, keys, col):
        return (
            g.pivot(index="key", columns="doy", values=col)
            .reindex(index=keys, columns=dates)
            .to_numpy()
        )

    # Every comparison holds image availability identical within a location.
    keys = sorted(current.key.unique())
    primary = matrix(current, keys, "fraction")
    count = matrix(current, keys, "count")
    raw = matrix(current, keys, "uncorrected")
    old = matrix(clear[clear.group != "catalogue"], pairs.old, "fraction")
    new = matrix(current, pairs.new, "fraction")
    shared = np.isfinite(old) & np.isfinite(new)
    contrasts = [
        ("counts", primary, count),
        ("uncorrected", primary, raw),
        ("old_outline", np.where(shared, new, np.nan), np.where(shared, old, np.nan)),
    ]
    rows = []
    for name, x, y in contrasts:
        assert np.array_equal(np.isfinite(x), np.isfinite(y))
        for panel, select in [
            ("at_least_three", np.isfinite(x).sum(axis=1) >= 3),
            ("all_eight", np.isfinite(x).all(axis=1)),
        ]:
            assert select.any()
            for row in decision_counts(dates, x[select], y[select]):
                rows.append(
                    dict(
                        comparator=name, panel=panel, locations=int(select.sum()), **row
                    )
                )
    pd.DataFrame(rows).to_csv(out / "decisions.csv", index=False)
