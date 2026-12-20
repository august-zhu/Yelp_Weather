# Yelp_Weather

Daily near-surface air temperatures from [NASA NEX-GDDP-CMIP6 v2.0](https://registry.opendata.aws/nex-gddp-cmip6/) cover [**98 grid points**](https://github.com/august-zhu/Yelp_Weather/blob/main/Scripts/grid_points.csv) associated with [144,763 Yelp businesses](Data/yelp_business_filtered.csv) across 10 U.S. metro areas. The temperature files could be obtained from [https://ds.nccs.nasa.gov/thredds/catalog/AMES/NEX/GDDP-CMIP6/catalog.html](https://ds.nccs.nasa.gov/thredds/catalog/AMES/NEX/GDDP-CMIP6/catalog.html) (or the NASA archive on AWS).

## 1. Extraction process

**1. Download the NetCDF file**

For example, for ACCESS-CM2, SSP126, 2015, I downloaded:

`tas_day_ACCESS-CM2_ssp126_r1i1p1f1_gn_2015_v2.0.nc`

Unlike your original manual download, I did not geographically subset the file before downloading it.

**2. Identify the 98 grid points**

I used the previously established 98 unique grid coordinates derived from the 144,763 Yelp businesses.

Because the models share the same 0.25° spatial grid, I reused these coordinates and verified their presence in each NetCDF file.

**3. Extract temperature data**

Using Python with h5py, NumPy, cftime, and libdeflate, I extracted the daily tas values at those 98 coordinates.
- Preserved temperatures in Kelvin.
- Preserved each model's native calendar.
- Converted longitude to the −180° to 180° convention.
- Preserved missing values as blank cells.
- Applied no spatial interpolation or temperature imputation.

**4. Save the CSV**

Each resulting CSV contains four columns:

| lat	| lon |	date | tas |
|---|---|---|---|
| 27.625 |	-82.875 |	YYYY-MM-DD |	Temperature (K) |

Each file contains either 35,770 or 35,868 records, depending on the calendar.

**5. Manage storage and upload**

I processed multiple files concurrently on the cloud server and deleted each temporary NetCDF file after processing to conserve disk space.

### CSV format

Each CSV keeps the source NetCDF filename with the extension changed from `.nc` to `.csv`. The example file [2004 ACCESS-CM2 file](Results/tas_day_ACCESS-CM2_historical_r1i1p1f1_gn_2004_v2.0.csv) illustrates the naming convention. When combining files, retain the model and ensemble member from each filename.

| Column | Meaning |
|---|---|
| `lat` | Grid center latitude in decimal degrees north |
| `lon` | Grid center longitude in decimal degrees east, negative west of Greenwich |
| `date` | Model calendar date in YYYY-MM-DD format |
| `tas` | Daily near-surface air temperature in kelvin (K), blank when missing |


## 2. Historical extraction, 2004–2014

[Results](Results/) contains **110 CSV files** covering 10 models and 11 years per model. Each row represents one grid point on one model date. The full set contains **3,936,464 rows**, including 40,168 rows with missing temperatures.

| Model | Ensemble member | Grid label | February 29 in leap years |
|---|---|---|---|
| ACCESS-CM2 | r1i1p1f1 | gn | Yes |
| CanESM5 | r1i1p1f1 | gn | No |
| CESM2 | r4i1p1f1 | gn | No |
| EC-Earth3 | r1i1p1f1 | gr | Yes |
| GFDL-ESM4 | r1i1p1f1 | gr1 | No |
| IPSL-CM6A-LR | r1i1p1f1 | gr | Yes |
| MIROC6 | r1i1p1f1 | gn | Yes |
| MPI-ESM1-2-HR | r1i1p1f1 | gn | Yes |
| MRI-ESM2-0 | r1i1p1f1 | gn | Yes |
| NorESM2-MM | r1i1p1f1 | gn | No |

### Processing decisions and validation

- **Spatial matching.** Each business was matched to the nearest grid center on the 0.25° grid. Businesses sharing a grid point share one daily series. All files use the same 98 coordinate pairs.
- **Missing temperatures.** Two Tampa-area businesses map to (28.375, −82.875). Every model has missing temperatures there throughout the period. All 40,168 blanks occur at this point. The extraction kept those rows without filling values or moving the businesses to a neighboring point.
- **Calendars.** Each file preserves the source dates. Four models use 365-day calendars. The other six include February 29 in 2004, 2008, and 2012. A 365-day file contains 35,770 rows and a 366-day file contains 35,868. Join models by date and coordinates to keep dates aligned after February.
- **Verification.** The extraction checks covered grid coordinates, daily dates, and missing values. All 110 CSVs on GitHub matched the local files at [commit 2a75f79](https://github.com/august-zhu/Yelp_Weather/commit/2a75f79).

## 3. Climate projections, 2015–2100

**2,580 CSVs**

The three scenarios use the same 10 models, ensemble members, 98 grid points and CSV format as the historical extraction. Each scenario covers 86 years per model. The source is NASA NEX-GDDP-CMIP6 v2.0. Each file preserves its source calendar and leaves missing temperatures blank.

### Processing log

Started 2026-12-20 04:52 UTC. Latest validated batch 2026-12-20 08:45 UTC.

| Scenario | CSVs | Rows | Blank tas | 366-day files |
|---|---:|---:|---:|---:|
| ssp126 | 860 | 30,774,548 | 314,026 | 126 |
| ssp245 | 860 | 30,774,548 | 314,026 | 126 |
| ssp585 | 860 | 30,774,548 | 314,026 | 126 |
| Total | 2,580 | 92,323,644 | 942,078 | 378 |

| Model | SSP126 files | SSP245 files | SSP585 files |
|---|---:|---:|---:|
| ACCESS-CM2 | 86 | 86 | 86 |
| CESM2 | 86 | 86 | 86 |
| CanESM5 | 86 | 86 | 86 |
| EC-Earth3 | 86 | 86 | 86 |
| GFDL-ESM4 | 86 | 86 | 86 |
| IPSL-CM6A-LR | 86 | 86 | 86 |
| MIROC6 | 86 | 86 | 86 |
| MPI-ESM1-2-HR | 86 | 86 | 86 |
| MRI-ESM2-0 | 86 | 86 | 86 |
| NorESM2-MM | 86 | 86 | 86 |

Each batch checks the NetCDF coordinates and dates, compares extracted temperatures with the CSV, and checks every grid point and date in the output. The [Results folder](Results/) holds both historical and projected series.
