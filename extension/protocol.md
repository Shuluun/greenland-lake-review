# Follow-up design

These are exploratory checks after the initial results, inspection of the 2022 source structure and inspection of three donor cloud calendars. The 2023 outcomes remain unused.

- Group labelled 2018 and 2019 lakes using the GEUS hybrid 500 m basin containing their projected centroid. Form five whole-basin folds greedily balancing the 2019 training counts. For each prediction, exclude that fold from the 600 training lakes. Remove training outlines intersecting more than one catchment. Cross-fold scores are pooled for ranking. No labels from 2018 or the 2019 evaluation split enter training. Keep the original 10% review budget.
- Use logistic regression A to screen from retained dates before making any retrievals. Compare logistic and temporal CNN reranking within the same pool. Train one deterministic two-convolution network per fold with a fixed epoch count. Inputs are water, visibility, and calendar phase. Keep the original three date rules and include no retrieval.
- Mask 21 consecutive calendar days at 24 evenly spaced starts, compare with 24 scattered 21-day masks. Separately transfer only the high-cloud dates from each of three real donor series. Do not count unavailable imagery as cloudy. Use repeated random dates as a policy comparator. All policies pay for the same eligible lake-record pairs in a replay. No claim of recovering pixels through actual clouds.
- Resample entire basins with replacement in 500 paired draws and rerank with the review count derived from each draw. Inspect 100 m basin assignment as a resampling sensitivity. Report conditional intervals over groups of evaluation lakes, holding trained models, donor calendars and retrieval seeds fixed. Report additional HF hits and full-list matches per 100 reviews. Keep comparisons within year.
- Audit the 2022 FASTER catalogue separately. Use only time-aligned counts, scaled by the largest currently visible count, with the same normalization in model training. Assign type 1 as HF, 2, 3 and 5 as other. Exclude ambiguous type 4 and missing labels. Compare (i) author's image list and (ii) its union with positive count dates, retaining zeros on listed dates as non-detections. Include positive-only observations as a stress test. This changes the measurement process and is a proxy analysis. No expert timing, interpolated estimates or 2023 test information can enter ranking.

### Protocol deviation on the 2022 feasibility test

A first run stopped when the 2022 candidate pool could not fill the planned 27 slots. Keep every replay, cap the actual count at the available pool size, and score per 100 *planned* slots to show unused capacity. Apply the same cap when resampling and to the unmasked reference. Always report the number filled. Do not change screening thresholds or replace failed trials. This deviation only affects the proxy. The 2018 and 2019 analyses still require every slot to be filled.

### Post hoc bridge to the original experiment

The cloud and outage experiments use different calendar masks from the initial study. After examining those outputs, add an LR-only rerun under the initial 500 masks per year, including the identical random-date draws, to compare basin-held-out scores with the original model at the original observation density. Never use this as an untouched test.
