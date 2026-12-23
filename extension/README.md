# Testing a review rule across drainage basins

[Overview](../README.md) · [Design and deviations](protocol.md) · [Original calendar comparison](results/bridge_intervals.csv) · [New masks](results/intervals.csv) · [2022 transfer diagnostic](results/proxy_intact.csv)

A closer match to the original review list can be a poor guide to how many missed hydrofracture (HF) labels the reviewer will find. We compared one midpoint retrieval per eligible lake with one random retrieval from that same lake. We used the same initial screen and review budget in both arms. The label is an expert interpretation of drainage mechanism.

![Basin resampling intervals for review list overlap and missed HF labels](results/basins.svg)

## What held up under geographic separation?

We replayed the original 500 calendar masks in each year and the same random retrieval draws. Each test lake received scores from a model trained outside its assigned basin group. Screening used the retained observations only. Effects are **midpoint minus random per 100 planned reviews**. Brackets show the 2.5th and 97.5th percentiles from resampling whole evaluation basins.

| Season | Evaluation lakes | Mapped basins | Extra full-list matches | Extra missed HF labels |
|---|---:|---:|---:|---:|
| 2019 | 200 | 16 | +2.63 [0.68, 4.08] | +0.21 [−2.71, 3.75] |
| 2018 | 679 | 18 | +1.89 [0.55, 3.11] | +0.50 [−0.64, 2.92] |

Both overlap intervals lie above zero. Both label intervals span zero. Dropping one basin at a time also reverses the sign of the HF difference in some draws. These results leave both gain and harm plausible. List overlap is an unreliable basis for preferring this policy. The two outcomes are correlated, and the two intervals alone do not test the difference between outcomes.

The actual review counts were 20 and 67. Under the midpoint and random rules, the mean HF counts were 5.784 and 5.742 in 2019, and 13.554 and 13.216 in 2018. Each policy retrieved about 101 and 359 lake-date records per replay respectively. These are separate costs. The [bridge tables](results/bridge_summary.csv) were added after examining the newer masks.

## What changes under gaps and clouds?

- **Continuous outages.** We removed 21 consecutive days at 24 evenly spaced starts. In 2019 and 2018 respectively, the change per 100 reviews was +0.42 and +0.25 for logistic regression (LR), and 0.00 and +0.06 for a temporal convolutional neural network (CNN). We also tested 24 scattered 21-day masks.
- **Measured cloud calendars.** We selected the smallest 2018 lake file and the two smallest files from the 2019 training split by archive size. This convenience sample is geographically and seasonally limited. We required at least 90% valid lake coverage across six bands and at least 80% cloud or shadow flags among valid pixels. The three lake-seasons contributed 29, 11 and 12 heavy-cloud days. None of those 52 lake-days had a usable archived water fraction in the source series. Invalid imagery was counted separately. [Daily counts](inputs/clouds.csv)
- **Transfer simulation.** We imposed those date patterns on available records, then simulated recovery. Real cloud-obscured water remains unknown. We used 12 random retrieval draws per donor and an equal-number-of-days random masking control. The three templates are the only distinct measured patterns. Cloud transfer yielded −0.28 and +0.83 for LR, and −1.53 and +0.46 for CNN. The direction varies across years. All four HF intervals span zero. [Trials](results/trials.csv) · [Means](results/summary.csv)
- **Model check.** Both rankers use the retained-date LR non-HF screen before retrieval. On intact records, CNN found 7 vs 6 for LR in 2019, then 7 vs 10 in 2018. CNN is a second ranking baseline. No model wins consistently here. [Intact counts](results/intact.csv)

## Why the 2022 transfer failed

The [2022 Stevens catalogue](https://doi.org/10.5281/zenodo.19387942) contains 342 locations. Of 279 with a mechanism label, 276 enter this diagnostic after excluding three ambiguous crevasse cases. There are 32 HF labels. The seven mapped groups include one with 173 of the 276 lakes.

The FASTER measurements are thresholded pixel counts. The original lake records are fractions within a fixed outline. We aligned 45 acquisition dates against peak observations and used the 43 dates inside May–September. Among 1,577 positive records, 62 fell outside the accompanying image lists. We kept three explicit treatments and rescaled each training and evaluation series by its visible peak. We never supplied expert event dates, interpolated values or mechanism labels to the scoring code.

| Interpretation of the counting series | Flagged HF | False HF flags | HF labels left for review | Hits in 27 reviews |
|---|---:|---:|---:|---:|
| Listed images with zeros retained as non-detections | 247 | 215 | 0 | 0 |
| Listed images plus all positive dates | 243 | 212 | 1 | 1 |
| Positive counts only | 0 | 0 | 32 | 1 |

The first policy appears to catch every HF label because it flags nearly every lake. The last leaves 42 lakes with fewer than two measurements, triggering median feature imputation. In three of the 144 masked trials there were fewer candidates than the planned 27 slots. We retained them and report both available and planned slots. The resulting comparison fails the measurement-compatibility check. It cannot establish transfer performance. See the [audit](results/proxy_audit.csv), [counts](results/proxy_intact.csv), [trials](results/proxy_trials.csv) and [intervals](results/proxy_intervals.csv).

**Follow-up.** The [L1C reconstruction](../harmonization/README.md) reproduced selected 2019 fractions and tested eight 2022 dates. Changing the water measurement frequently changed whether the largest decline contained a recoverable observation. A complete season, prespecified outlines and a locked review policy are still required. The 2023 records were not scored or used for tuning.

## How the spatial test works

Projected lake centroids were matched to [GEUS hybrid drainage basins, V2.0](https://doi.org/10.22008/FK2/LPYDJA), 500 m ensemble product. The previous split shares mapped catchments with the original training set for all 200 test lakes and 678 of 679 other-year lakes. Seven outlines cross more than one basin, including three training lakes which we removed. Among the remaining 597 training lakes, a greedy assignment balanced training counts across five folds. Each model excludes its evaluation fold. We pool within-year scores from the five models. Boundary uncertainty and cross-fold calibration remain limitations.

The logistic model uses ten seasonal summaries. The CNN takes daily water, a visibility channel and calendar phase through two learned 1D convolutions and a dense head. Each fold uses one fixed seed, 35 epochs and a five-class target. No hyperparameter search was performed. All pool membership is determined before recovery. Candidates with no valid retrieval remain rankable.

We draw 500 paired basin samples with replacement. A sampled basin contributes all its lakes with the same multiplicity. Each draw recomputes the budget and both policy lists as well as the full-archive comparator. Counts at rank cutoffs respect duplicates. We also omit each basin in turn. The 100 m sensitivity changes the resampling boundaries only. Models and masks remain fixed across draws. These intervals exclude training and mask uncertainty. They do not demonstrate independent drainage physics, generalization to all of Greenland or statistical equivalence.

## Reproduce

From the repository root, run the standard-library audit first. Then use Python 3.12 and a clean virtual environment. The analysis used PyTorch 2.8.0 CPU on Linux. After setup, the two original seasons run offline.

```bash
python extension/verify.py
python -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r extension/requirements.txt
python extension/resampling.py
python extension/runner.py --output build/basins
python extension/figure.py build/basins
```

The runner regenerates all primary and bridge rows and compares the tables byte for byte. Exact CNN scores can vary across machines. A mismatch is reported to the caller. The separate 2022 diagnostic needs three public MATLAB files and two GEUS products, approximately 23 MB. The assignment script requires a Python interpreter with GDAL bindings, tested with GDAL 3.10.3. Replace the system Python path if needed. Run in a fresh output directory.

```bash
python extension/fetch.py build/raw
python extension/external.py build/raw build/points.csv
/usr/bin/python3 extension/assign.py build/raw build/points.csv build/groups.csv --audit
python extension/runner.py --raw build/raw --geus build/groups.csv --output build/including-2022
```

To verify the donor calendars independently, allow about 313 MB more. The extraction reads reflectance, lake outline and SCL flags only, plus the availability of the original fraction.

```bash
python extension/fetch.py build/raw --clouds
python extension/clouds.py build/raw build/clouds.csv
cmp build/clouds.csv extension/inputs/clouds.csv
```

## Sources and output conventions

The [Rines and Dunmire credits and CC BY terms](../data/README.md) also apply to the donor summaries and outline-derived inputs. The [GEUS archive](https://doi.org/10.22008/FK2/LPYDJA) provides the hybrid 500 m polygons and 100 m raster under CC0. The new tables in inputs/ contain counts and assigned basin IDs. Source imagery and GEUS products are omitted.

The proxy uses the [Stevens et al. paper](https://doi.org/10.1038/s41467-026-73033-z), [2022 archive](https://github.com/goodnesglaciers/mechanistic_drainage_catalogue_2022/tree/v1.0.0) and [date mapping](https://github.com/goodnesglaciers/lakes_cluster/blob/main/homogeneous_poisson/paperfig3_homopo_vcrit_HF_260128.m). Only aggregate analyses are included. Input files are verified by checksum.

In trial tables, records is the number of eligible lake-date retrievals. Season_choice counts lakes with more than one hidden value. Interval_choice counts those with multiple choices inside the largest decline. None, mid, random and inside are label counts. Columns starting with ref_ count shared members of the full list. The change columns use 100 planned reviews as denominator. The intervals columns p025 and p975 give the conditional percentile limits. Drop_min and drop_max are extrema after omitting one mapped basin.
