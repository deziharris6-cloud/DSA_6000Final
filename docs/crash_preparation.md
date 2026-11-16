# Crash preparation

Run from the repository root with Python 3:

```sh
python -m pip install -r scripts/requirements-crashes.txt
python scripts/audit_crash_coordinates.py
python scripts/clean_crashes.py
```

The script also works from other directories when invoked by its full path.
The audit requires the saved reference snapshots in data/reference; normal runs
are offline and use those same snapshots rather than a changing live service.
The script reads only the three `data/raw/Crashes_YEAR.csv` files. Rerunning it
replaces `data/processed/detroit_crashes_2022_2024.csv`; it never writes raw files.

## Inspection findings

The files have identical 56-column schemas. There are 23,495 records in 2022,
23,676 in 2023, and 23,560 in 2024: 70,731 total. All dates are valid and cover
every study date, including February 29, 2024. This does not establish completeness
of reporting. No repeated crash IDs or exact duplicate records were found.
ObjectId restarts each year and is not a global crash identifier.

Blank counts by year (2022 / 2023 / 2024):

| Source column | 2022 | 2023 | 2024 |
|---|---:|---:|---:|
| Hour | 39 | 56 | 104 |
| Highway Classification Code | 2 | 2 | 2 |
| Community Code | 23495 | 23676 | 23560 |
| Jurisdiction Code | 3996 | 3764 | 3566 |
| Surface Type | 19220 | 7767 | 3566 |
| Speed Limit | 1674 | 1639 | 1589 |

## What the script does

It checks the inspected schema separately for each file, converts column names to
snake case, and combines the records. Unexpected schemas or malformed numeric,
date, or boolean values stop the run for review rather than silently losing data.
IDs remain strings; numeric counts and codes use nullable integers, coordinates
use nullable floats, and true/false attributes use nullable booleans. CSV does not
retain pandas type metadata, so consumers should explicitly load crash_id as a
string and parse crash_date as a date.

All 56 source attributes are retained, together with source_file and quality flags.
Dates are restricted to 2022-01-01 through 2024-12-31 inclusive. Missing dates stop
the run rather than being silently excluded. No missing values are imputed.
Deduplication requires a nonmissing crash ID and matching source attributes,
excluding export-local ObjectId. Conflicting repeated IDs are retained and flagged.
Matching dates or locations alone never establish duplicates. For an identical
record in multiple exports, the first input occurrence supplies source_file.

## Limitations and interpretation

- **Geographic membership now uses official geometry.** The cleaner tests exported
  x/y in EPSG:4326 against the saved official Detroit municipal polygon, including
  polygon edges and respecting holes. All 70,731 points pass; zero are removed.
  study_longitude/study_latitude are the preferred coordinates for analysis.
  Source Longitude/Latitude remain unchanged for traceability. Membership does
  not establish the ground accuracy of the reported crash location.
- Crash Date provides the date; Hour supplies only hour-level precision, with
  199 blanks. No minutes, seconds, exact timestamp, or timezone are invented.
- Two 2024 lane values are negative (crash IDs 3266706 and 3350497).
  They remain unchanged and are flagged invalid_lanes.
- Injury totals exceed Occupants in 566 records. These are flagged, not corrected:
  the source definitions, including treatment of nonmotorists, require review.
- Eight Intersecting Road values are literal UNKNOWN. They remain text and are
  flagged separately from blank values.
- Category codes, including 97 and 98, are preserved without invented labels.
  Most Severe Injury agrees internally with the injury-count categories, but
  official definitions are needed before interpreting or labeling the codes.
- Longitude/Latitude differ slightly from x/y (under 0.000009 degrees).
  The geom and geog JSON points agree with x/y within numerical precision.
  All coordinate representations are retained. The coordinate audit below
  establishes EPSG:4326 and explicitly selects x/y for study coordinates.
- Surface Type completeness changes substantially across years. Account for this
  before comparing road-surface effects. Road names are strings, including 375.
- No weather or traffic-volume files are loaded or changed.

The script prints input counts, missing values, duplicate counts, removals, quality
flags, and the final output count. It does not aggregate records, translate codes,
or remove rows because of non-geographic quality flags.


## Coordinate discrepancy investigation — November 15, 2026

Official sources:

- Crash service: https://services2.arcgis.com/qvkbeam7Wirps6zC/arcgis/rest/services/Traffic_Crashes/FeatureServer
  Layers 11, 12, and 13 correspond to 2022, 2023, and 2024.
- Boundary item: https://www.arcgis.com/home/item.html?id=86b221bb68ca4364afe81d156e54f95c
- Boundary layer: https://services2.arcgis.com/qvkbeam7Wirps6zC/arcgis/rest/services/City_of_Detroit_Boundary/FeatureServer/0

The data/reference directory preserves each crash layer's metadata, 2,000 queried
geometry samples per year, boundary metadata, and the boundary GeoJSON. The
boundary query used where=1=1, outFields=*, outSR=4326, f=geojson. Geometry samples
used where=1=1, outFields=crash_id,longitude,latitude,geom,geog, outSR=4326,
resultRecordCount=2000, f=json. These are verification samples, not complete
replacement crash downloads. The audit joins samples to local records by crash ID.
All 6,000 sample geometries match local x/y within 1e-10 degrees.

Each crash layer declares EPSG:4326 (WGS 84). Its actual point geometry agrees
with exported x/y. x/y are not separate attribute fields in the live layer.
Longitude/Latitude attributes are esriFieldTypeSingle (single-precision floating
point). They describe crash longitude/latitude but have lower precision than the
point geometry. geom/geog are JSON Point strings with no explicit field-level CRS
or transformation history. Their coordinate values agree with x/y across all
70,731 records within 1.1e-9 degrees. Their interpretation as WGS84 is supported
by this agreement and the service geometry, not merely their field names.
Jurisdiction Code describes the primary road's jurisdiction (state/county/city
road classes), not the municipality in which the crash occurred.

The official boundary is stored in EPSG:3857; requesting outSR=4326 transforms it
server-side. The saved GeoJSON explicitly declares EPSG:4326. The item credits the
Michigan Geographic Framework. The polygon's ver attribute is 14a and its EditDate
is May 16, 2023. These metadata do not establish an effective legal date or prove
there were no municipal changes during 2022–2024. We use this single published
snapshot for the whole study and make no claim of historical legal validation.
It includes municipal water area rather than being clipped to the shoreline.

For membership the audit uses Shapely covers(boundary, point), equivalent to
joining points with covered_by. Exact edge points are included; no buffer,
snapping, displacement, or tolerance is used to enlarge the city. Distances to
all exterior and interior polygon edges use EPSG:32617 (WGS84 / UTM zone 17N).
Point-to-point separation uses a WGS84 ellipsoidal geodesic. Metric distances are
approximate at the projection's local scale and are not location-accuracy estimates.

Results for the 122 disagreements (33 / 40 / 49 by year):

| Measurement, metres | Minimum | Median | Maximum |
|---|---:|---:|---:|
| Separation between coordinate representations | 0.1583 | 0.5206 | 0.7757 |
| x/y distance inside city boundary | 0.0009 | 0.0952 | 0.2935 |
| Longitude/Latitude distance outside city boundary | 0.0052 | 0.3319 | 0.6214 |

Longitude/Latitude minus x/y differences for these records range from
-0.000007603 to +0.000007497 degrees longitude and -0.000006179 to
-0.000000420 degrees latitude. All 122 pairs are reproduced by casting x/y to
float32 and then rounding to five decimal places. This is strong evidence of
precision loss plus CSV formatting, not a separate projected CRS. No reverse
membership disagreements occur. Across all records, coordinate separation is
at most 1.0265 metres; the model matches 70,717 of 70,731 pairs. The other 14
pairs do not change membership and are not silently corrected. The exact export
implementation and original ground positional accuracy are not documented.

The evidence supports x/y as the most faithful representation of the published
point geometry. Original lower-precision fields remain intact. The 122 records
are retained and flagged coordinate_membership_disagreement. The cleaner also
provides boundary_distance_m and within_one_metre_of_boundary for sensitivity
analysis; the one-metre indicator does not change the filter.

Per-record measurements are in reports/crash_coordinate_disagreements.csv;
aggregate measurements and boundary SHA-256 are in reports/crash_coordinate_audit.json.
The processed crash dataset records the boundary hash on every row. The audit
and cleaner both fail on an invalid boundary instead of silently repairing it;
the cleaner stops if x/y are invalid or disagree with geom/geog.

Final dataset: 70,731 records, all inside the saved official polygon using x/y.
All original raw files are preserved byte-for-byte. Existing missing values and
non-geographic quality flags remain unchanged. Do not interpret sub-metre edge
distances as surveyed certainty; a sensitivity analysis can exclude near-edge
records if later analyses depend strongly on municipal edge cases.
