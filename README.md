# Greenland lake review

Shulun Gao · Beijing Normal University

**Does restoring a missing observation help an analyst find more lakes that drained by hydrofracture?**

[Study design](docs/study.md) · [Run the analysis](docs/reproduce.md) · [Next experiment](experiments/README.md) · [Sources](data/README.md)

A reviewer can restore one archived water-cover reading per eligible lake. One rule chooses the date nearest the midpoint of the largest observed drop. The other picks a random missing reading from the same lake and season. Both then rank lakes for review. The question is whether the shortlist contains more lakes that experts classified as hydrofracture (HF) but the model missed.

**The midpoint rule reproduced the original shortlist more closely in all eight comparisons. Its advantage in finding missed HF labels nearly disappeared under stricter screening.** With candidates chosen from retained dates and nearby training lakes excluded, the mean gain per list was **0.000 in 2019** and **+0.002 in 2018**.

![Eight paired comparisons. In the final two rows, improved agreement with the original list coexists with almost no change in expert HF hits.](results/retrieval.svg)

[Inspect the table](results/summary.csv) · [Download the interactive comparison](docs/explorer.html) using **Download raw file**, then open it locally. Change year, screening and training distance to see all 500 paired outcomes per setting.

## What the averages hide

In 2018, each policy shortlisted 67 lakes after restoring an average of 344.34 readings. The midpoint rule found more HF labels in 223 replays, the same number in 70 and fewer in 207. Across all 500 replays it gained **one hit in total**. Repeated masks reuse the same lakes. A mean near zero leaves room for meaningful gains or losses elsewhere.

| Question | Evidence | Boundary |
|---|---|---|
| Does the screen matter? | [2018–19 replay](docs/study.md) on 879 evaluation lake-seasons, 200 from 2019 and 679 from 2018. The labelled dataset has 1,679. | Screening before date removal uses information unavailable afterwards. Both seasons informed development. |
| What if training excludes each test basin group? | [Basin checks](extension/README.md) found +0.21 and +0.50 HF hits per **100 reviews** in 2019 and 2018 | Both basin resampling intervals span zero. These units differ from the per-list figure above. |
| Can a new year use the same water measure? | [Sentinel-2 measurement audit](harmonization/README.md) on 12 scenes. Switching measures changed retrieval eligibility in 285 of 2,128 paired 2022 comparisons. | Only 4 of 597 joint selections changed date. This covers 76 locations on eight selected dates. The classifier was never evaluated in this check. |

## Start here

With Python 3.12, these commands use only the standard library and bundled files.

```bash
python check.py
python experiments/visibility.py experiments/example.csv
```

The first command checks saved evidence and runs unit tests. The second prints **fictional** examples of image selection. For the model fits, spatial checks and raw-scene steps, see the [reproduction guide](docs/reproduce.md).

## Open question

**How much does the first clear image after a drainage change a reviewer's confidence in the drainage mechanism?**

Expert HF labels cannot serve as proof of a visible fracture scarp. In [Rines et al.](https://doi.org/10.5194/essd-18-9159-2026), labelers saw the whole season, and the protocol allows an HF label without a scarp. The planned test instead asks reviewers, blind to the published label, for mechanism probabilities before and after they see the first clear image. A midpoint image and a random image serve as controls. The published label probabilities suggest where to start: 57 of the 679 lakes from 2018 have an HF probability strictly between 0 and 1.

The [image-selection prototype](experiments/README.md) picks the three images under a matched budget and has run on fictional data only. A real test still needs usable imagery, blinded reviewers and a frozen protocol. The 2023 holdout remains untouched.

## Research record

- [Reference result snapshot](https://github.com/Shuluun/greenland-lake-review/tree/b54b27ff6efbc9ec6667c70b0ed19c2254ca06a0) · [Historical plans](docs/history/)
- Water series from [Dunmire et al.](https://doi.org/10.5281/zenodo.14587026) and expert labels from [Rines et al.](https://doi.org/10.25740/sf350xp4038). The scalar replay uses a separate classifier from the [published image study](https://doi.org/10.5194/essd-18-9159-2026).
- [Extract credits and licensing](data/README.md) · [Basin and cloud inputs](extension/README.md) · [Sentinel-2 and catalogue credits](harmonization/README.md#attribution). Contains modified Copernicus Sentinel data (2019, 2022).

This exploratory analysis has no peer-review or provider endorsement. It evaluates decisions in an archive. It cannot establish the physical cause or exact timing of a drainage event.
