# Can we measure water cover the same way in two melt seasons?

[Main study](../README.md) · [中文摘要](../docs/zh.md) · [Design](design.md) · [Scene manifest](products.csv) · [Results](results/)

**A clear-day reconstruction worked. Substituting a catalogue zero for zero water cover did not.** We processed twelve Sentinel-2 L1C acquisitions over one tile in central west Greenland. The same blue/red rule closely reproduced the archived 2019 fractions. It also mapped water over more than 5% of the outline on 283 of 682 listed 2022 observations with zero catalogue counts. This is a disagreement between measurement definitions. Neither measure supplies field truth.

![Water cover with and without metadata corrections, and the share above 5% by catalogue count](results/measurement.svg)

## What changed and why it matters

**2019 replication.** The local and archive availability flags agreed on all 896 footprint-days in these four selected scenes. There were 658 shared observations in the training group and 230 in validation. Among the 158 validation observations from 46 outlines where archived cover exceeded 5%, the mean absolute difference was **0.011 percentage points** and mean signed difference was −0.00090 points. On the native UTM grid, mean absolute difference rose to 0.085 points. The geographic grid met the [internal tolerances](design.md). Both methods see the same source imagery. Agreement says little about cloudy days or true water depth.

**2022 coverage and radiometry.** Of 1,336 possible catalogue footprint-days, 891 were usable, 427 incomplete and 18 cloud-rejected. Applying the metadata correction raised mean cover from 24.52% to 26.20% on the same 891 observations, a paired change of 1.67 percentage points before rounding. Omitting it pushed 44 of 490 observations above the 5% mark down to or below that mark. A second calculation on 224 fixed 2019 outlines in 2022 gave a mean increase of 1.62 points over 1,327 usable observations.

**Changing the outline.** On 343 jointly clear observations out of 456 possible across 57 matched locations, the two outlines led to a mean absolute difference of 5.05 percentage points. The median absolute difference was 1.86 points and the 95th percentile was 21.26 points. This changes both the denominator and which water pixels are included. The median overlap was only 0.62. A 2019 outline cannot automatically replace a 2022 outline.

**Why zero is ambiguous.** Of the 891 usable observations, 880 were listed in the companion image records. All 198 listed positive counts coincided with mapped cover above 5%. Among the 682 listed zeros, 283 (41.5%) crossed the same threshold, spanning 127 locations. Of those 283, 219 had less than 0.165 km² of mapped water and 64 had at least that much. These are mapped pixel totals inside an outline. They need not form a single connected lake. Size screening alone cannot be inferred from these numbers. The other 11 usable observations were unlisted and include two positive counts.

**Coverage sensitivity.** After observing the coverage loss, we restricted analysis to the 76 catalogue footprints clear on all eight dates. Now 209 of 475 listed zeros (44.0%) exceeded 5% cover. Omitting one date at a time gave 40.2–49.6% for that fixed panel. The corresponding range over all available records was 38.2–52.0%. These are sensitivity ranges, not confidence intervals.

## Did the discrepancy change the review decision?

This follow-up was added **after** the zero-count disagreement was visible. On an identical set of clear and listed observations per location, hide every possible pair of the eight dates. For each series independently, find the largest positive drop between consecutive retained observations. If a hidden reading lies strictly inside that interval, retrieve the one nearest its midpoint. Resolve ties toward the earlier date. Falls are rounded to twelve decimal places for tie handling. Hidden values do not enter selection. Positive rescaling of a series preserves the order of its drops.

The first series always uses corrected fractions in 2022 outlines. The [comparison table](results/decisions.csv) separates a change in whether a retrieval is possible from a change in the chosen date.

| Second series, all eight dates available | Locations × 28 masks | Neither selects | First only | Second only | Both, same date | Both, different dates |
|---|---:|---:|---:|---:|---:|---:|
| Catalogue counts including zeros | 76 × 28 | 1,246 | 274 | 11 | 593 | 4 |
| Fractions without the metadata shift | 76 × 28 | 1,254 | 29 | 3 | 840 | 2 |
| Corrected fractions in matched 2019 outlines | 33 × 28 | 528 | 15 | 3 | 377 | 1 |

For the count comparison, **285 of 2,128** location-mask combinations changed whether a date could be retrieved. Once both series yielded a choice, only **4 of 597** disagreed on the date. A total of 55 of the 76 locations changed at least once. Allowing at least three common observations gave 301 changes in retrieval availability out of 4,340 combinations and four different dates among 609 joint selections. These repeated masks are dependent. This finding concerns the opportunity to inspect a date. A selected date might still be uninformative.

**Decision for the next study.** Use reconstructed fractions on fixed prespecified outlines as the primary input, with count-based results kept separate. Record missing coverage explicitly. Compare the number of recoverable observations as well as the chosen dates. Extend coverage across the season, assess alternative cloud conditions and validate an outline definition available before prediction. No HF labels, learned screen, rankings or 2023 outcomes entered this measurement check. The [earlier failed proxy](../extension/README.md) remains a separate result. No transfer performance is established.

## How the comparison works

The [internal design](design.md) specifies the thresholds and primary comparisons. The [scene manifest](products.csv) fixes 12 product IDs and 60 SHA-256 checksums. July 3, 8, 21 and August 2, 2019 had high observation availability in the training split. The eight 2022 dates coincide with catalogue acquisitions. Four July dates favour low scene cloud. The other four minimize scene cloud over single-product candidates from orbits 025, 068 and 111 in day-of-year windows 161–170, 171–181, 213–222 and 227–243. This sample favours clear dates and misses substantial parts of the season. Orbit 111 leaves many footprints incomplete.

**Spectral rule.** Follow the [Dunmire implementation](https://doi.org/10.5281/zenodo.14587026), in particular `python_function_files/S2_fns.py`. On valid L1C values apply the per-product metadata offset, truncate negatives to zero and use a scale factor of 10,000. The offset is zero for these 2019 scenes and −1,000 for the 2022 baseline 04.00 scenes. It applies to these original products. Already harmonized data must not be shifted a second time. Classify a water pixel when (blue − red) / (blue + red) exceeds 0.18, with zero denominators counted as non-water. The uncorrected diagnostic omits the offset only for this ratio. It uses the same screened observations.

**Cloud and completeness checks.** Use B11 above 0.10 or B10 above 0.01 and exclude water pixels from this cloud mask. Approximate Earth Engine's morphology by a radius-two erosion followed by a radius-five dilation on a 20 m grid, sampling the lower-right 10 m centre within each 20 m cell. Reject clouds intersecting either sampled footprint. Require usable values, excluding DN 0 and 65,535, on both grids and on the coarser buffered cloud window. This conservative completeness filter also rejects some lakes near missing pixels. Keep a 180 m tile-edge margin.

**Denominator.** Count water and total cell centres inside each outline on a nominal 10 m EPSG:4326 angular grid of step 10 / 111319.49 degrees, sampling nearest native pixels. At this latitude these cells are narrower east to west. Count native 10 m centres separately in EPSG:32622 and multiply native water count by 0.0001 for projected km². The local grid, morphology, no-data rule, use of a single acquisition and omission of the cloud-probability catalogue join differ from the archive pipeline. The published daily fraction can combine multiple scenes. The 2019 validation observations measure agreement with that archive on overlapping days.

**Data alignment.** For 2019 index the daily record by day of year minus one. For 2022 match the actual day to the 45 catalogue dates and convert the companion image indices from one-based to zero-based. Do not equate absence from a list with no image. Use an inferred area of 0.00001652829025 km² per count for the catalogue comparison, the ratio between the catalogue's maximum area and peak count for all 279 nonempty records. The 0.165 km² comparison is a descriptive scale check added after inspecting the first scenes. It is not imposed as a daily detection threshold.

**Outlines.** Each comparison uses a fixed polygon for all observations in that series. The 2019 set includes 166 training and 58 validation footprints. The 2022 set includes 167 of 279 nonempty catalogue outlines inside this tile margin, without selecting on mechanism. Repair invalid rings with a zero-width buffer before projection. Match across these restricted sets by reciprocal maximum projected intersection over union, retaining overlaps of at least 0.50. A reciprocal match identifies the same geographic neighbourhood. Ice motion, changing shorelines, and segmentation can all alter the result. The 2022 outlines use season information and are retrospective diagnostics. Do not use them as prediction-time features.

## Reproduce from the repository root

Use Python 3.12, GDAL with JP2OpenJPEG support (present in the tested rasterio Linux wheel) and an environment with assertions enabled. No GPU or account is needed. The quick check runs without downloading imagery.

```bash
python -m pip install -r harmonization/requirements.txt
python harmonization/verify.py
```

For a full replay allow about 3 GB of network traffic and additional free space for intermediate files. Install `curl` first. The `--mat-only` option fetches the three catalogue files and skips the GEUS basin files. The extractor requires a fresh output directory and reuses verified source files. Only aggregated tables are published.

```bash
python extension/fetch.py build/raw --mat-only
python harmonization/extract.py build/raw build/scenes build/observations
python harmonization/summarize.py build/observations build/measurement
python harmonization/figure.py build/measurement
python harmonization/verify.py --observations build/observations
```

The last command recomputes the summaries in a temporary directory and compares them with the published tables. [Availability](results/availability.csv) counts every footprint-day including rejected cases. [Geometry](results/geometry.csv) reports the number of repaired rings and maximum relative change in planar area before projection. Every pooled row weights observations equally. The same locations recur.

| Table | First quantity (x) | Second quantity (y) |
|---|---|---|
| [Calibration](results/calibration.csv) | Reconstructed fraction on the stated grid | Archived daily fraction |
| [Offset](results/offset.csv) | Offset applied | Offset omitted, same cloud filter |
| [Boundaries](results/boundaries.csv) | 2019 outline on 2022 image | 2022 outline on that same image |
| [Catalogue](results/catalogue.csv) | Native mapped area in km² | Catalogue count times inferred area per count |

Signed difference is x minus y. MAE is mean absolute difference. Fractions run from zero to one. Multiply fraction differences by 100 for percentage points. In the offset and catalogue tables, 005 denotes a fraction strictly above 0.05. The [sensitivity table](results/sensitivity.csv) compares all clear observations with a panel of footprints clear on all eight dates. Each date omission keeps that panel fixed.

## Attribution

Contains modified Copernicus Sentinel data (2019, 2022), retrieved from the [public Sentinel-2 archive](https://cloud.google.com/storage/docs/public-datasets/sentinel-2). See the [harmonized L1C description](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S2_HARMONIZED), [Dunmire and Rines data credits](../data/README.md), [Stevens et al. 2022 catalogue](https://doi.org/10.5281/zenodo.19387942) and [companion date mapping](https://github.com/goodnesglaciers/lakes_cluster/tree/main/homogeneous_poisson). The new calculations are exploratory and have no endorsement from the providers.
