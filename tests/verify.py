"""Independently count hits from stored rankings. Does not fit or change any model."""

import csv
import math


def read(s):
    with open(s, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


data = read("scores.csv")
assert len(data) == len({x["lake_id"] for x in data}) == 1679
assert sorted(
    len([x for x in data if x["split"] == s]) for s in ("train", "test", "val", "other")
) == [200, 200, 600, 679]
for r in read("replay.csv"):
    rows = [t for t in data if t["split"] == r["split"]]
    cand = [t for t in rows if t["pred_A"] != "HF"]

    def ids(a):
        return {x["lake_id"] for x in a}

    ref = {t["lake_id"] for t in cand if t["label"] == "HF"}
    n = len(rows) * int(r["pct"]) // 100

    def top(k, candidates=cand, count=n):
        return ids(
            sorted(
                candidates, key=lambda record: (-float(record[k]), record["lake_id"])
            )[:count]
        )

    picked = top(r["ranking"])
    base = top("A")
    assert picked == ids(
        t for t in cand if t["top" + r["pct"] + r["ranking"]] in ("1", "1.0")
    )
    assert [
        len(rows),
        len(cand),
        len(ref),
        n,
        len(ref & picked),
        len(picked - base),
        len(ref & (picked - base)),
        len(ref & (base - picked)),
    ] == [
        int(r[k])
        for k in ["n", "candidates", "misses", "b", "hits", "swaps", "gain", "loss"]
    ]
    assert abs(float(r["uniform"]) - n * len(ref) / len(cand)) < 1e-8
    assert (
        abs(
            float(r["soft"])
            - sum(float(t["p_HF"]) for t in cand if t["lake_id"] in picked)
        )
        < 1e-8
    )
    if r["split"] == "test" and r["pct"] == "10" and r["ranking"] == "B":
        assert (picked - base) & ref == {"CW2019_1932"} and (base - picked) & ref == {
            "CW2019_2349"
        }
        for name, rank, gap in [
            ("CW2019_1932", [21, 20], 2),
            ("CW2019_2349", [5, 26], 8),
        ]:
            assert [
                [t["lake_id"] for t in sorted(cand, key=lambda t: -float(t[k]))].index(
                    name
                )
                + 1
                for k in ("A", "B")
            ] == rank
            assert (
                round(
                    math.expm1(
                        float(next(t for t in cand if t["lake_id"] == name)["log_gap"])
                    )
                )
                == gap
            )
print("Verified 1,679 IDs, all 27 budget rows and the two example lakes.")
