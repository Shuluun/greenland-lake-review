"""Aggregate the reconstruction. No drainage labels, fits, or review scores."""

import argparse
from pathlib import Path

import pandas as pd
from decisions import run_decisions
from scenes import products

HERE = Path(__file__).resolve().parent
# Nominal area per count inferred from max_surface_area / peak pixel_counts
# across the 279 nonempty catalogue records. This is an area proxy only.
KM2_PER_COUNT = 0.00001652829025


def metrics(x, y):
    err = x - y
    return dict(
        n=len(err),
        mean_x=x.mean(),
        mean_y=y.mean(),
        bias=err.mean(),
        mae=err.abs().mean(),
        median_abs=err.abs().median(),
        p95_abs=err.abs().quantile(0.95),
        max_abs=err.abs().max(),
    )


def both(g, col):
    yield "pooled", g
    yield from g.groupby(col)


def save(rows, path):
    pd.DataFrame(rows).to_csv(path, index=False, float_format="%.9f")


def calibrate(df, out):
    rows = []
    for split, s in df.groupby("group"):
        for day, g in both(s, "day"):
            m = g.dropna(subset=["fraction", "archive"])
            for sample, b in [("all", m), ("wet", m[m.archive > 0.05])]:
                for grid in ["fraction", "native"]:
                    rows.append(
                        dict(
                            group=split,
                            day=day,
                            sample=sample,
                            grid=grid,
                            lakes=b.key.nunique(),
                            **metrics(b[grid], b.archive),
                        )
                    )
    save(rows, out / "calibration.csv")


def by_date(df, out):
    rows = []
    for (year, group), s in df.groupby(["year", "group"]):
        for day, g in both(s, "day"):
            clear = g.status.eq("clear")
            b = g.loc[clear]
            row = dict(
                year=year,
                group=group,
                day=day,
                footprints=g.key.nunique(),
                possible=len(g),
                clear=sum(clear),
                cloud=sum(g.status == "cloud"),
                incomplete=sum(g.status == "incomplete"),
                wet=sum(b.fraction > 0.05),
            )
            if year == 2019:
                archived = g.archive.notna()
                row.update(
                    archived=archived.sum(),
                    matched=(archived & clear).sum(),
                    archived_only=(archived & ~clear).sum(),
                    local_only=(~archived & clear).sum(),
                )
            rows.append(row)
    save(rows, out / "availability.csv")


def offsets(df, out):
    rows = []
    for group, s in [
        ("fixed_2019", df[df.group != "catalogue"]),
        ("catalogue_2022", df[df.group == "catalogue"]),
    ]:
        for day, g in both(s, "day"):
            assert (g.uncorrected <= g.fraction + 1e-12).all()
            rows.append(
                dict(
                    support=group,
                    day=day,
                    lakes=g.key.nunique(),
                    missed_005=sum((g.fraction > 0.05) & (g.uncorrected <= 0.05)),
                    over_005=sum(g.fraction > 0.05),
                    **metrics(g.fraction, g.uncorrected),
                )
            )
    save(rows, out / "offset.csv")


def catalogue(g, out):
    rows = []
    for (listed, positive), b in g.groupby(["listed", g["count"] > 0]):
        for day, q in both(b, "day"):
            rows.append(
                dict(
                    listed=int(listed),
                    positive=int(positive),
                    day=day,
                    lakes=q.key.nunique(),
                    above_005=sum(q.fraction > 0.05),
                    wet_below_0165=sum((q.fraction > 0.05) & (q.utm_water_km2 < 0.165)),
                    wet_lakes=q.loc[q.fraction > 0.05, "key"].nunique(),
                    median_fraction=q.fraction.median(),
                    **metrics(q.utm_water_km2, q["count"] * KM2_PER_COUNT),
                )
            )
    save(rows, out / "catalogue.csv")


def support(df, pairs, out):
    rows = []
    for day, g in both(df, "day"):
        old = g[g.group != "catalogue"].rename(columns={"key": "old"})
        new = g[g.group == "catalogue"].rename(columns={"key": "new"})
        b = pairs.merge(old, on="old", validate="1:m").merge(
            new, on=["new", "day"], suffixes=("_old", "_new"), validate="m:1"
        )
        for attr in ["fraction", "utm_water_km2"]:
            rows.append(
                dict(
                    day=day,
                    quantity=attr,
                    pairs=b.old.nunique(),
                    median_iou=b.drop_duplicates("old").iou.median(),
                    possible=len(pairs) * g.day.nunique(),
                    **metrics(b[attr + "_old"], b[attr + "_new"]),
                )
            )
    save(rows, out / "boundaries.csv")


def sensitivity(df, pairs, out):
    """Post hoc checks motivated by incomplete coverage on orbit 111."""
    current = df[df.group == "catalogue"]
    m = current.groupby("key").size()
    exhaustive = set(m[m == 8].index)
    fixed = set(
        df[(df.group != "catalogue")].groupby("key").size().loc[lambda x: x == 8].index
    )
    best = pairs[pairs.new.isin(exhaustive) & pairs.old.isin(fixed)]
    rows = []
    for kind, subset in [
        ("available", current),
        ("balanced", current[current.key.isin(exhaustive)]),
    ]:
        for omit in ["none", *sorted(current.day.unique())]:
            b = subset if omit == "none" else subset[subset.day != omit]
            z = b[(b["count"] == 0) & (b.listed == 1)]
            old = df[df.group != "catalogue"]
            if kind == "balanced":
                old = old[old.key.isin(fixed)]
            match = best if kind == "balanced" else pairs
            joined = match.merge(old.rename(columns={"key": "old"}), on="old").merge(
                b.rename(columns={"key": "new"}),
                on=["new", "day"],
                suffixes=("_old", "_new"),
            )
            rows.append(
                dict(
                    panel=kind,
                    omitted_day=omit,
                    n=len(b),
                    lakes=b.key.nunique(),
                    listed_zeros=len(z),
                    above_005=sum(z.fraction > 0.05),
                    above_005_share=(z.fraction > 0.05).mean(),
                    mean_offset_difference=(b.fraction - b.uncorrected).mean(),
                    paired_locations=joined.old.nunique(),
                    paired_n=len(joined),
                    boundary_mae=(joined.fraction_old - joined.fraction_new)
                    .abs()
                    .mean(),
                )
            )
    save(rows, out / "sensitivity.csv")


def run(observations, out):
    out.mkdir(parents=True, exist_ok=True)
    df = pd.concat(
        [
            pd.read_csv(observations / (a["date"] + ".csv"), dtype={"key": str})
            for a in products()
        ],
        ignore_index=True,
    )
    assert not df.duplicated(["day", "key"]).any()
    assert set(df.status) <= {"cloud", "clear", "incomplete"}
    assert (df.status.eq("clear") == df.fraction.notna()).all()
    assert df.fraction.dropna().between(0, 1).all()
    assert df.loc[df.year == 2019, "uncorrected"].equals(
        df.loc[df.year == 2019, "fraction"]
    )
    assert df[df.group == "catalogue"]["count"].ge(0).all()
    assert df[df.group != "catalogue"].groupby("key").day.nunique().eq(12).all()
    assert df[df.group == "catalogue"].groupby("key").day.nunique().eq(8).all()
    pairs = pd.read_csv(observations / "pairs.csv", dtype={"old": str, "new": str})
    assert (
        pairs.old.is_unique and pairs.new.is_unique and pairs.iou.between(0.5, 1).all()
    )
    geometry = []
    for group, g in df.drop_duplicates("key").groupby("group"):
        geometry.append(
            dict(
                group=group,
                n=len(g),
                repaired=sum(g.repaired),
                max_relative_area_change=g.repair_change.max(),
                median_km2=g.area_km2.median(),
            )
        )
    save(geometry, out / "geometry.csv")
    by_date(df, out)
    calibrate(df[df.year == 2019], out)
    b = df[(df.year == 2022) & (df.status == "clear")]
    offsets(b, out)
    catalogue(b[b.group == "catalogue"], out)
    support(b, pairs, out)
    sensitivity(b, pairs, out)
    run_decisions(b, pairs, out)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("observations", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    run(a.observations, a.output)
