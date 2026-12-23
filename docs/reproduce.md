# Reproduce the Greenland lake study

[Overview](../README.md) · [Methods and all eight estimates](study.md) · [中文入门](zh.md)

Commands below start at the repository root. Use Python 3.12 with assertions enabled. The analysis was tested on Linux. The first two steps need no account, download or installed scientific package once the repository is local.

## 1. Audit the saved evidence

```bash
git clone https://github.com/Shuluun/greenland-lake-review.git
cd greenland-lake-review
python3.12 check.py
```

The checks verify hashes for the bundled main and extension inputs, recalculate the eight summaries from 4,000 paired rows, audit the extension tables, check the offline viewer, run the synthetic tests and reconcile 28 pairs of masked dates against pooled 2022 counts. A pass establishes internal consistency. Independent verification of the original deposits is [a separate step](../data/README.md#audit).

## 2. Inspect the decisions

Open [explorer.html](explorer.html) in a local browser with JavaScript enabled. Download the raw file if reading on GitHub. It has no external scripts or data requests. The histogram shows **midpoint HF hits minus random HF hits**, in counts per list. Individual panels rescale to their tallest bar. Use the printed counts when comparing settings.

```bash
python3.12 experiments/visibility.py experiments/example.csv --min-clear 0.80 --horizon 3 --seed 17
```

This runs the separate [synthetic image exercise](../experiments/README.md). Two of six fictional cases allow all three policies to choose an image.

## 3. Refit the main models

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
diff -u results/summary.csv build/main/summary.csv
```

The default output is now `build/main/` so the other studies can run in any order. The earlier default was `build/`. The runner verifies input digests, fits the models in a temporary directory, checks dates and distances and compares every summary row with the reference. A successful final comparison prints no differences. For a second run use `python run.py --output build/replicate-02`. The runner refuses nonempty destinations.

**Do the costs match?** In [observed_pool.csv](../results/observed_pool.csv), `cost` counts restored scalar readings and `k` counts shortlisted lakes. In [restore.csv](../results/restore.csv), the corresponding fields are `restored` and `k`. For either file, compare `mid - any` for HF hits and `kept_mid - kept_any` for list overlap. Group by year and design, keeping the two files separate. The same mask numbers recur across designs. For selected dates and rankings see `build/main/restore_draws.npz` and the [array notes](study.md#inspect-the-evidence).

## 4. Choose a deeper check

| Task | Command or instructions | Inputs and cost |
|---|---|---|
| Verify basin arithmetic | `python extension/verify.py` | Bundled tables, included in step 1 |
| Refit the basin and CNN comparisons | [Extension instructions](../extension/README.md#reproduce) | PyTorch CPU. Optional GEUS, catalogue and cloud products are separate downloads. |
| Check radiometry and decision logic | `python -m pip install -r harmonization/requirements.txt` then `python harmonization/verify.py` | Uses bundled aggregate tables and synthetic inputs |
| Reprocess the 12 scenes | [Full measurement instructions](../harmonization/README.md#reproduce-from-the-repository-root) | About 3 GB of network traffic, plus working space. Requires curl and JPEG2000 support. |

## If something stops

- **Input hash mismatch.** Keep the original checksums. Check the source version, local edits and line endings. Use a clean checkout to diagnose drift.
- **Output exists.** Choose a fresh path. Reuse verified scene files separately from the extraction and summary directories.
- **A model run differs.** Save the environment, input hashes and diff. Exact CNN fits may depend on the platform. Keep reference tables fixed when testing a new design.
- **Viewer out of date.** Edit [the template](../tools/explorer.template.html) or [the builder](../tools/explorer.py) and run `python tools/explorer.py`, then `python check.py`. The viewer is generated from the three main CSV files.
