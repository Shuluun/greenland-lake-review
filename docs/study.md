# Study design and paired results

[Overview](../README.md) · [Reproduction guide](reproduce.md) · [Upcoming image comparison](../experiments/README.md)

[中文摘要](../docs/zh.md) · [Paired results](../results/summary.csv) · [Data and citations](../data/README.md) · [External validation plan](../docs/validation.md)

**If an analyst can recover one missing observation per eligible lake, which date should they choose?** This exploratory study compares dates near the largest observed fall in water coverage with random available dates. It measures two outcomes separately. Does a review list look more like the original list? Does the reviewer actually find more missed expert hydrofracture (HF) labels?

The midpoint rule increased agreement with the full-archive review list in all eight comparisons. The gain in HF labels was much less stable. When screening used only retained measurements and training excluded nearby lakes, the mean difference was **0.000 in 2019 and +0.002 in 2018**. The results give little reason to prefer the midpoint rule in this setting. They leave uncertainty about other seasons and regions.

![Eight comparisons of changes in HF labels recovered and overlap with the original list](../results/retrieval.svg)

## Basin-held-out follow-up

[Read the follow-up and reproduce it](../extension/README.md) · [Interval figure](../extension/results/basins.svg) · [2022 transfer diagnostic](../extension/results/proxy_intact.csv)

When every prediction excluded its mapped basin group from training, the original thinning schedule still gave more matches to the full list. The estimated change in missed HF labels per 100 reviews was +0.21 in 2019 and +0.50 in 2018. Both basin-resampling intervals span zero. A temporal CNN, 21-day outages and three measured cloud calendars further tested the finding. An independent 2022 proxy failed the data compatibility check. The 2023 holdout remains unused.

## What changes when the water measurement changes?

[Reconstruction and decision audit](../harmonization/README.md) · [Figure](../harmonization/results/measurement.svg) · [All 28 date pairs](../harmonization/results/decisions.csv)

We reconstructed water cover from 12 Sentinel-2 L1C scenes. The 2019 wet validation observations agreed with archived fractions to a mean absolute difference of 0.011 percentage points. In 2022, 283 of 682 listed zero counts coincided with reconstructed water cover above 5%.

On 76 locations observed on all eight 2022 dates, switching from counts to reconstructed fractions changed whether a reviewer could retrieve a date in **285 of 2,128** paired replays. Where both series produced a choice, the selected date changed in **4 of 597**. The same lakes recur across masks. This exploratory check isolates the retrieval step. We have yet to test the full classifier on a compatible external season.

## Read the original result

Each entry is the mean number of additional lakes per review list, **midpoint minus random date**. The 2019 test has 20 reviews per replay. The 2018 transfer check has 67. Compare policies within a row.

| Year | Candidate screen | Training | Extra HF labels | Extra matches to full list |
|---|---|---|---:|---:|
| 2019 | Before date removal | Original | +0.668 | +1.026 |
| 2018 | Before date removal | Original | −0.358 | +1.298 |
| 2019 | Before date removal | 1 km exclusion | +0.402 | +0.826 |
| 2018 | Before date removal | 1 km exclusion | −0.646 | +1.476 |
| 2019 | Retained dates only | Original | +0.084 | +0.296 |
| 2018 | Retained dates only | Original | +0.152 | +0.870 |
| 2019 | Retained dates only | 1 km exclusion | 0.000 | +0.184 |
| 2018 | Retained dates only | 1 km exclusion | +0.002 | +0.424 |

**Why the screen matters.** The first four rows hold the original candidate list fixed to isolate reranking. They implicitly use data that a reviewer would lack after observations were lost. The last four rebuild eligibility from retained measurements once, before retrieval. This later, exploratory check changes the set of possible misses. It can even change the sign of the comparison in 2018. Neither arm observes hidden water values before choosing a date.

**What an average can hide.** In the final row, midpoint wins 223 times, ties 70 times and loses 207 times. Across 500 paired replays, the total difference is one HF hit. These are repeated perturbations of the same 679 lakes. There is no evidence here of statistical equivalence.

## Reproduce offline

Run these commands from the repository root.

The extracts are included. With Python 3.12, the quick audit uses only the standard library.

```bash
python run.py --check
```

For the full analysis, create an environment and install the pinned scientific packages once. The following commands use a POSIX shell.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
```

The runner fits the models, regenerates the trials and figure, audits the selections, and compares every summary row against the version here. Output goes to `build/main/`. For another run, choose an empty path with `python run.py --output build/another`. Existing results are protected. Tested with Python 3.12.16 on Linux. No GPU, credentials or remote service is needed after setup.

## Design

1. **Screen.** Fit five-class L2 logistic regression on 600 lakes from the official 2019 split. Reserve 200 each for validation and testing. Check transfer to the 679 labelled lakes from 2018. Model A uses ten seasonal features from the water fraction and calendar. Lakes with a predicted class other than HF can enter review. Rank by HF score and break ties by ID. Labels enter evaluation only on the test sets.
2. **Remove dates.** For each season, generate 500 masks. Keep 82 of the 153 calendar dates from May through September, shared across lakes. Original missing values stay missing. An eligible candidate has a positive drop between consecutive visible observations with a valid hidden record strictly inside its largest such drop.
3. **Retrieve and review.** Recover exactly one reading per eligible candidate. Compare the nearest valid date to the interval midpoint, a uniform hidden date from the same lake across the season, and a uniform hidden date within the interval. Recompute scores and review the top 10% of the entire evaluation split, rounded down, from the screened candidates. Candidates without a retrieval remain rankable. The number of retrievals is matched within a comparison and differs from the review count. In the final two rows the means are 94.832 and 344.340 retrievals per replay.
4. **Check proximity.** Of 679 lakes in 2018, 364 share positive area with a 2019 training outline. Removing training polygons closer than 1 km to any evaluation outline leaves 564 training lakes for the 2019 test and 229 for 2018. Each exclusion refits the classifier. This changes sample size and composition. Separation alone cannot establish independent catchments.

## Inspect the evidence

| Path | What it contains |
|---|---|
| [results/observed_pool.csv](../results/observed_pool.csv) and [results/restore.csv](../results/restore.csv) | Trial counts under retained-date and full-archive screening. The 4,000 rows reuse masks across designs. |
| [results/replay.csv](../results/replay.csv) | Original 5%, 10% and 20% budget tests. With intact dates, adding the decline interval gives 7 vs 7 HF hits in 2019 and 7 vs 8 in 2018 at 10%. |
| [results/spatial.csv](../results/spatial.csv) | Original ranking, geographic restrictions and 1 km or 5 km training exclusions on intact dates. |
| [results/sensitivity.csv](../results/sensitivity.csv) | Full-screen-only label weights and contributions. Removing one contribution holds the rankings fixed. |
| [src/](../src/) and [tests/](../tests/) | Analysis scripts, independent checks of dates, spatial distances, rankings, trial counts and upstream data. |
| [docs/](../docs/) | Historical plans, their sequence and the proposed external test. The plans were internal and exploratory. |

The full run also writes the actual masks, selected dates and lists in `restore_draws.npz`, including the rebuilt pools. The archive indexes dates from 0 on May 1. Retrieval arrays follow midpoint, random season and random interval order. Rankings begin with the no-retrieval comparator. Mask each by the corresponding pool when counting costs.

## Scope and attribution

The input is a scalar Sentinel-2 water series from [Dunmire et al.](https://doi.org/10.5281/zenodo.14587026) linked to [Rines et al. expert labels](https://doi.org/10.25740/sf350xp4038). This classifier is separate from the [published image model](https://doi.org/10.5194/essd-18-9159-2026). Expert classifications can be uncertain. The full archive itself contains gaps. Availability of hidden records is assumed known, so this replay cannot predict satellite tasking performance or establish a physical drainage duration. Both years informed exploration. The follow-up reports a separate 2022 feasibility test. No compatible external year has yet been validated.

See [data credits, extract changes and CC BY 4.0 terms](../data/README.md). This repository records an exploratory computational analysis. It makes no claim of peer review or endorsement by the data providers.
