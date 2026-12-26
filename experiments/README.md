# Can a clearer view of the lake bed change the decision?

[Home](../README.md) · [Prototype](visibility.py) · [Fictional panel](example.csv) · [Tests](../tests/test_visibility.py)

**Status — synthetic dry run.** There are no measured image-policy effects here. The earlier experiment restored scalar water readings. This one asks how much the first clear image after a drainage changes a reviewer's confidence in the mechanism. A short-lived fracture scarp motivates the question. The [published image model](https://doi.org/10.5194/essd-18-9159-2026) already uses pixel validity. The comparison of image choices is the question to investigate.

## Try the six fictional cases

Run from the repository root with Python 3.12 and no additional packages.

```bash
python experiments/visibility.py experiments/example.csv --min-clear 0.80 --horizon 3 --seed 17
python -m unittest discover -s tests -p 'test_visibility.py'
```

| Case | What the schedule sees | Result |
|---|---|---|
| A | Drop from day 160 to 166. Images at 162 and 164 tie around the midpoint. | First clear 168, midpoint 162, seeded random 168 |
| B | Day 172 is usable. Day 179 falls outside the window ending on 178. | No clear view on or after the right endpoint |
| C | The right endpoint is the sole qualifying image. | All choose 180. Keep this tie. |
| D | Nondecreasing water | No drop |
| E | No qualifying image inside the window | No clear image |
| F | Only one water reading | Too few readings |

## Data contract

Use a CSV with exactly these four columns. Prepare the input independently of the outcomes.

| Field | Meaning |
|---|---|
| `case` | Unique lake-season and mask identifier, with a stable string ID per case |
| `day` | Integer day of year, 1–366, at most one record per case and day |
| `water` | **Retained** water-cover fraction in [0, 1]. Leave missing or withheld readings blank. Zero is measured. |
| `clear_fraction` | Fraction of a fixed footprint with usable pixels, known from independent quality metadata before review. Blank means no quality estimate or no image. |

A retained water reading can coexist with an uninspected image. Supply only images available for a first visual inspection. The reader rejects extra columns, duplicate days, nonfinite values and invalid ranges. It cannot detect hidden values accidentally left in the water column or leakage through outlines or quality scores.

## Three choices with the same cost

1. Sort retained readings. Find the largest positive drop between consecutive readings, breaking ties toward the earliest interval. Denote the dates by L and R. R is the observed low endpoint. The physical event time is unknown.
2. Form a common set of images on days **L < day ≤ R + horizon** meeting the minimum clear fraction. In this example the horizon is three days and the threshold is 0.80. Both are illustrative.
3. Select the earliest qualifying day on or after R, the day nearest (L + R) / 2 with earlier ties first, and a uniform random day from the same set. A local random stream keyed by seed and case makes choices independent of row order and other lakes.
4. Charge one image for each policy on every matched case. When no post-drop image qualifies, all three abstain and the row records why. Keep a separate count of cases with usable earlier images. In the example 2 of 6 cases are matched and only one supports different choices.

The window, comparator and unit of cost differ from the historical scalar experiment. Restricting to matched cases can favour clear conditions. A future analysis must report coverage and performance on the full target population, including abstentions. The selector does not detect a scarp, train a classifier or assign HF labels.

## What would justify a real test?

- **Coverage first.** Use development dates and fixed outlines available before review. Verify quality-mask provenance, tile coverage, acquisition times and whether selecting the image itself requires paid inspection. If it does, account for that cost. Track exclusions by basin and reason.
- **Independent assessment.** Freeze the screen before retrieval. Group neighbouring observations by basin. Hide reference labels and other policies' decisions from readers. Avoid a reader seeing multiple versions of the same case. Record each reader's mechanism probabilities before and after the image.
- **Equal effort.** Keep the same candidate lakes, images per matched case, total review slots and time allowance. Report eligible-case coverage, the change in mechanism probabilities, agreement between readers and uncertainty across basins. Compare the first-clear rule with both controls. Do not score against expert HF labels as if they proved a visible scarp: labelers saw the whole season, and the protocol allows an HF label without one.
- **Stop or continue.** Fix a minimum sample size and useful effect before access to new outcomes. If reference definitions, coverage or group counts fail those criteria, report feasibility only. Do not tune on the withheld year. The [earlier external test plan](../docs/history/validation.md) concerns scalar retrieval and remains separate.
