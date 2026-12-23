# Data provenance

The offline inputs are extracts from two public datasets under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Please cite both deposits and the benchmark paper. The original authors have not reviewed this analysis.

* **Labels and split** — Joshua H. Rines, Ching-Yao Lai, Ellianna Abrahams, Michael G. Shahin, Niall B. Coffey, Eojin Lee and Laura A. Stevens. [Central West Greenland Supraglacial Lake Drainage Classification Dataset (2018–2019)](https://doi.org/10.25740/sf350xp4038), Stanford Digital Repository, deposit version 4. [Companion paper](https://doi.org/10.5194/essd-18-9159-2026). The original citation file is preserved as [RINES.cff](RINES.cff). Its internal version field still says 3.0. The concept DOI resolves to the latest release. [LICENSE](LICENSE) is the supplied attribution notice.
* **Water fractions and geometry** — Devon Dunmire, Aneesh Subramanian, Emam Hossain, Md Osman Gani, Alison Banwell, Hammad Younas and Brendan Myers. [Greenland Ice Sheet wide supraglacial lake evolution and dynamics](https://doi.org/10.5281/zenodo.14587026). Zenodo, file OUTPUT.zip, source MD5 7e2fc18fc71dd9ae00a917b26ee5152e. Sentinel-2 derived measurements.

## What changed

- The two label tables retain lake ID, canonical class and the five class weights. Notes and flag columns are omitted. The official 2019 split JSON files are unmodified.
- The files named 2018.nc and 2019.nc are compact HDF5 files. Only ids, time and S2_water from OUTPUT/netcdfs/all_lakes_YEAR.nc are included, limited to the 1,679 labelled lake-seasons. Read with h5py. The analysis uses May 1 through September 30, without interpolation.
- polygons.json contains only geometry in longitude and latitude order from OUTPUT/labels/labels_YEAR_volumes.geojson, keyed by matching new_id. The spatial tests transform these outlines to EPSG:3413. No upstream timing interpretations enter the predictor.
- The paired trials, scores, figure and tables in this study are new computations. The source data terms apply to these extracts. They do not set a software license for the analysis code.

## Audit

From the project root, `python run.py --check` verifies the local input digests and recalculates summary statistics from the trial files. For an optional direct comparison against both original deposits, after installing requirements, run

```bash
python tests/verify_sources.py /path/to/OUTPUT.zip /path/to/stanford-release
```

The second path must contain the original labels/ and splits/ directories. This test reads the upstream files, including two full NetCDF files in a temporary directory. Neither upstream download is needed for the main reproduction.
