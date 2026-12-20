# Reproduce the daily temperature CSVs

Run from the repository root on Linux with Python 3.11–3.13, curl and libdeflate (Debian/Ubuntu package `libdeflate0`). Use a virtual environment.

```bash
python -m pip install -r Scripts/requirements.txt
python Scripts/batch.py --scenario ssp245 --model CESM2 --year 2016 --output reproduced
```

The example downloads one global NetCDF from NASA's public S3 archive, checks the byte count, extracts the CSV and removes the temporary download. To process an existing global file directly, keep its original filename and run the following command. This overwrites the matching output after validation.

```bash
python Scripts/extract.py tas_day_ACCESS-CM2_historical_r1i1p1f1_gn_2004_v2.0.nc --output reproduced
```

## Batch options

Choose `historical`, `ssp126`, `ssp245`, `ssp585` or `all` with `--scenario`. Omit the model or year to include all matches. The batch runner skips existing CSVs in the destination, which defaults to [Results](../Results/). Use a fresh directory to regenerate files. Rerun after an interruption to finish missing files.

```bash
python Scripts/batch.py --scenario all --workers 9 --output reproduced
```

A full run downloads about 653 GB cumulatively. Each concurrent worker needs roughly 250 MB of temporary disk space. The scripts write local files only. GitHub publishing and email notifications are separate.

## Inputs and checks

- [sources.txt](sources.txt) lists the 2,690 original S3 object keys and byte counts for NASA NEX-GDDP-CMIP6 v2.0. Each output keeps the source name with a CSV extension.
- [grid_points.csv](grid_points.csv) contains the 98 unique grid centers used in the extraction, sorted by latitude and longitude without a header. These are the nearest centers for the [Yelp locations](../Data/yelp_business_filtered.csv), including the Tampa point with missing data.
- The worker checks calendar dates and coordinates, decompresses daily chunks, compares three days against h5py and checks every CSV temperature against the extracted float32 value. It preserves kelvin, native leap days and blank missing values. Use the original global files with the archive's chunk layout.
