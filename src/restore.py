"""Compare matched retrieval rules under both original and observed candidate pools."""

import numpy as np
import pandas as pd

from models import (
    choose,
    data,
    extract,
    masks,
    other,
    predict,
    te,
    tr,
    trained,
    water,
    x,
    y,
)

all_days = np.arange(153)
pairs = np.load("pairs.npz")
r = []
art = {}
operational = []
for year, ix, seed in [(2019, te, 22122026), (2018, other, 22122018)]:
    t = pd.Index(pairs["target"]).get_indexer(data.index[ix])
    col = pd.Index(pairs["train"]).get_indexer(data.index[tr])
    keep = pairs["poly"][t][:, col].min(0) >= 1000
    fitmodels = {"original": trained(tr, "AB"), "buffer1": trained(tr[keep], "AB")}
    res = {}
    k = len(ix) // 10
    series = water[ix]
    labels_hf = y[ix]
    obs = np.isfinite(series)
    for mode, models in fitmodels.items():
        prob, mask = predict(models, x[ix])
        full = choose(prob, mask, k)[0]
        res[mode] = (mask, full)
        art[f"{year}_{mode}_pool"] = mask
        art[f"{year}_{mode}_full"] = full
    art[f"{year}_ids"] = data.index[ix].to_numpy("U")
    rng = np.random.default_rng(seed + 137)
    dates = masks(seed, 500)
    saved = []
    selected = {name: [] for name in res}
    observed_masks = {name: [] for name in res}
    observed_lists = {name: [] for name in res}
    for i, m in enumerate(dates):
        visible = np.isin(all_days, m)
        hidden = obs & ~visible[None, :]
        blank = np.where(visible, series, np.nan)
        f = extract(series, m)
        end = f[:, 7, None]
        start = end - np.rint(np.expm1(f[:, 10, None]))
        within = hidden & (all_days > start) & (all_days < end)
        active = within.any(axis=1)
        mid = np.where(within, np.abs(all_days * 2 - start - end), np.inf).argmin(1)
        anydate = np.where(hidden, rng.random(hidden.shape), np.inf).argmin(1)
        inside = np.where(within, rng.random(within.shape), np.inf).argmin(1)
        selected_dates = np.stack([mid, anydate, inside])
        selected_dates[:, ~active] = -1
        saved.append(selected_dates)
        variants = [f]
        for choose_date in selected_dates:
            z = blank.copy()
            z[active, choose_date[active]] = series[active, choose_date[active]]
            assert np.all(np.isfinite(z).sum(1) == np.isfinite(blank).sum(1) + active)
            variants.append(extract(z, all_days))
        for mode, models in fitmodels.items():
            mask, full = res[mode]
            # Calculations outside the mask vectorize the hypothetical queries. Count only eligible lakes inside each respective pool.
            p = (
                models["A"]
                .predict_proba(np.vstack(variants)[:, :10])[:, 1]
                .reshape(4, len(ix))
            )
            roster = choose(p, mask, k)
            selected[mode].append(roster)
            now, working = predict(models, f)
            hit = labels_hf[roster].sum(1)
            assert np.allclose(p[0], now[0])
            row = dict(
                year=year,
                design=mode,
                mask=i,
                pool=sum(mask),
                k=k,
                restored=int((active & mask).sum()),
                multiple=int(((within.sum(1) > 1) & mask).sum()),
                n_dynamic=working.sum(),
                misses_dynamic=labels_hf[working].sum(),
                **dict(
                    zip(
                        ["A_dynamic", "B_dynamic"],
                        labels_hf[choose(now, working, k)].sum(1),
                    )
                ),
            )
            for j, key in enumerate(["none", "mid", "any", "inside"]):
                row[key] = hit[j]
                row["kept_" + key] = len(np.intersect1d(full, roster[j]))
            r.append(row)
            # Stronger check. Build the candidate set from the dates actually retained.
            # The full list is only used to score overlap, never to rank or to screen.
            current = choose(p, working, k)
            assert working[current].all()
            observed_masks[mode].append(working)
            observed_lists[mode].append(current)
            result = {
                "year": year,
                "design": mode,
                "mask": i,
                "k": k,
                "pool": int(working.sum()),
                "misses": labels_hf[working].sum(),
                "cost": int((active & working).sum()),
            }
            for j, key in enumerate(["none", "mid", "any", "inside"]):
                result[key] = int(labels_hf[current[j]].sum())
                result["kept_" + key] = len(np.intersect1d(full, current[j]))
            assert result["none"] == row["A_dynamic"]
            operational.append(result)
    art[f"{year}_dates"] = dates
    art[f"{year}_restore"] = np.stack(saved).astype(np.int16)
    for mode in res:
        art[f"{year}_{mode}_observed_pool"] = np.stack(observed_masks[mode])
        art[f"{year}_{mode}_observed_ranks"] = np.stack(observed_lists[mode]).astype(
            np.int16
        )
        art[f"{year}_{mode}_ranks"] = np.stack(selected[mode]).astype(np.int16)
    print(year, "done", flush=True)
pd.DataFrame(operational).to_csv("observed_pool.csv", index=False)
d = pd.DataFrame(r)
d.to_csv("restore.csv", index=False)
np.savez_compressed("restore_draws.npz", **art)
assert np.array_equal(
    d[(d.year == 2019) & (d.design == "original")]["none"],
    pd.read_csv("thinning.csv").hits_A,
)
for pair, g in d.groupby(["year", "design"]):
    print(pair, g.mean(numeric_only=True).round(3).to_dict())
    for key in ["none", "any", "inside"]:
        v = g.mid - g[key]
        print("mid minus", key, round(v.mean(), 4), sum(v > 0), sum(v == 0), sum(v < 0))
