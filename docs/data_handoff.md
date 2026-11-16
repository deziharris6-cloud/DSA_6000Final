# Data handoff — DSA 6000

**Role:** Data Coordination / Quality  
**Study:** Detroit crashes, weather, and traffic volume, 2022–2024.

The three prepared datasets are separate; no integrated analysis dataset has been
created. Use `data/processed/` for analysis, `reports/` for quality checks, and
`data/reference/` for verification snapshots. Preserve originals in `data/raw/`.

## Datasets and coverage

All filenames below are in `data/processed/`.

| Dataset | Source documented in this repository | Coverage / row meaning | Records |
|---|---|---|---:|
| `detroit_crashes_2022_2024.csv` | Raw `Crashes_2022.csv`, `Crashes_2023.csv`, `Crashes_2024.csv`; checked against City of Detroit traffic-crash layers | 2022-01-01–2024-12-31; one crash | 70,731 |
| `detroit_weather_2022_2024.csv` | Raw weather CSV; verified against NOAA NCEI daily summaries, station USW00094847 (Detroit Metro Airport) | 2022-01-01–2024-12-31; one station-day | 1,096 |
| `detroit_traffic_volume_2022_2024.csv` | Six raw `traffic_YEAR_part1/part2.json` ArcGIS exports; field metadata identify MDOT segment IDs | Dataset years 2022–2024 from filenames; one annual segment record, not a dated daily count | 4,324 |

| Dataset | 2022 | 2023 | 2024 |
|---|---:|---:|---:|
| Crashes | 23,495 | 23,676 | 23,560 |
| Weather | 365 | 365 | 366 |
| Traffic | 1,458 | 1,439 | 1,427 |

Important columns:

- **Crashes:** `crash_id`, `crash_date`, `hour`, `primary_road`, `intersecting_road`,
  `study_longitude`, `study_latitude`, `most_severe_injury`, `fatal_injuries`,
  injury counts, `road_condition`, and quality flags.
- **Weather:** `date`, `station`, `prcp`, `snow`, `snwd`, `tavg`, `tmax`, `tmin`,
  trace flags, unit labels, and quality flags. Precipitation/snow are in inches;
  temperatures are Fahrenheit. No measurement conversion was applied.
- **Traffic:** `year`, `segment_year_key`, `route_location_id`, `route_id`,
  `location_id`, milepoints, `street_name`, endpoint descriptions, `num_aadt`,
  `num_caadt`, commercial components, `num_lanes`, `posted_speed`, and quality flags.

## Cleaning and validation completed

Schemas and compatible types were standardized; source fields and provenance were
preserved. Missing measurements were not replaced with zero. Raw-file hashes were
verified unchanged. Reproducible scripts are in `scripts/`.

- **Crashes:** Dates are in range; no missing dates, duplicate crash IDs, or invalid
  coordinates. All points pass the saved official Detroit boundary using verified
  EPSG:4326 `x`/`y`. The 122 disagreements with lower-precision longitude/latitude
  fields were investigated, retained, and flagged; use the study coordinates.
- **Weather:** Complete daily calendar, no duplicate dates, and five populated
  measurement series matching NOAA. Trace flags were recovered from matching NOAA
  attributes. Fourteen unusual observations were flagged and retained.
- **Traffic:** Each year's parts are complementary; no duplicate segment-year
  keys. AADT is complete and positive. Three commercial-component inconsistencies
  and 31 tiny negative milepoints were flagged and retained. No spatial filtering
  or missing-value imputation was performed.

## Limitations to carry into analysis

- **Weather:** All 1,096 `tavg` values are missing; the other five requested variables
  are complete. Do not silently substitute `(tmax + tmin) / 2`. The airport is
  outside Detroit and represents regional conditions, not each crash location.
  Trace precipitation/snow can appear numerically as zero; consult trace flags.
- **Crashes:** There are 199 missing hours, two negative lane values, and 566
  injury/occupant discrepancies. Road-surface information has substantial missingness.
  Category-code meanings must follow source definitions. Polygon membership does
  not establish ground-location accuracy or historical legal boundary consistency.
- **Traffic:** All exported road geometries are absent. Detroit membership, original
  query completeness, and geographic road matching remain unverified. Each commercial
  field has 783 missing values. The 2023 CAADT description mentions 2019, leaving its
  measurement year unresolved. Segment IDs change across years; `location_id` alone
  is not unique. Speed units are unspecified; projected `shape_length` is not verified
  ground mileage.

## Recommended use and remaining integration work

1. Load identifiers as strings and parse dates explicitly. Use `crash_id` for
   crashes and `segment_year_key` for traffic within a dataset year; do not join
   these datasets on their export-local ObjectIds.
2. Join crash `crash_date` to weather `date` as many crashes to one weather day.
   Validate the join and row count to prevent duplication. For daily crash-count
   analysis, aggregate onto the full study calendar so zero-crash days are retained.
3. Obtain authoritative traffic-segment geometry and original export/query provenance.
   Confirm export completeness and Detroit coverage. Use crash study coordinates
   in EPSG:4326; transform both layers to a common suitable projected CRS before
   distance-based matching. Define a matching tolerance and rules for intersections,
   parallel roads, ramps, unmatched points, and roads crossing the city boundary.
   Street names alone do not provide a verified match.
4. Resolve commercial-volume year/zero semantics and establish a cross-year segment
   mapping before comparing traffic trends. Review flagged records and document
   any exclusions or sensitivity analyses.
5. Choose and document the analysis unit before integration. AADT is annual exposure,
   not observed daily traffic; repeating it by date does not create daily variation.
   Do not sum segment AADT as unique citywide vehicles or treat repeated weather
   values across crashes as independent daily observations. Review missingness,
   temporal dependence, and exposure assumptions when selecting statistical models.

These are recommended next steps, not completed integrations or modeling results.
See [crash preparation](crash_preparation.md), [weather preparation](weather_preparation.md),
[traffic preparation](traffic_preparation.md), and the [report index](../reports/README.md)
for methods, source details, and supporting checks.
