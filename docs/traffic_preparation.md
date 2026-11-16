# Traffic volume preparation

## Run and outputs

```sh
python -m pip install -r scripts/requirements-traffic.txt
python scripts/clean_traffic.py
```

Use `.venv/bin/python` in this repository's existing environment. Paths resolve
from the script location, so it can also be invoked by full path from another
directory. Processing is offline. Raw files are never written.

Outputs:

- `data/processed/detroit_traffic_volume_2022_2024.csv`: all prepared segment-year records.
- `reports/traffic_quality_summary.json`: file hashes, full field metadata,
  declared and observed types, missingness, pair overlaps, ranges, flags, and limitations.
- `reports/traffic_flagged_records.csv`: records needing basic consistency review.

No crash or weather file is read or merged. No spatial exclusions, averaging,
missing-value imputation, or reassignment of years is performed.

## Structure and fields

All six inputs are ArcGIS JSON query-response objects containing `features` arrays.
Each feature has an `attributes` object with the same 19 field names. Top-level
metadata specify a polyline layer, EPSG:3857 (legacy code 102100), field definitions,
ObjectId, and projected shape-length units. **None of the 4,324 features contains
geometry.** CRS declarations do not supply actual coordinates or road shapes.

| Source fields | Contents / output treatment |
|---|---|
| route_location_id | Full route-location identifier, retained as string |
| route_id | Route identifier; numeric in 2022/2023, string in 2024; standardized to string |
| location_id | MDOT segment/location identifier; retained as string, not assumed unique |
| beginning_milepoint, ending_milepoint | Source route milepoints; nullable numeric, no conversion |
| facility_type, program | Roadway/facility type and traffic program; strings |
| num_aadt | Annual average daily traffic; nullable numeric, vehicles/day |
| num_caadt | Commercial AADT; nullable numeric, commercial vehicles/day |
| num_single_unit_caadt, num_combined_unit_caadt | Commercial components; nullable numeric |
| street_name, from_description, to_description | Street and segment endpoint descriptions; strings |
| num_lanes | Lane count; nullable numeric |
| nfc_name | National Functional Classification description; string |
| posted_speed | Posted speed value; numeric after parsing 2024 strings |
| ObjectId | Export/layer-local identifier, renamed object_id |
| Shape__Length | Projected line length, renamed shape_length |

Field names and attributes otherwise remain intact. Surrounding whitespace is
trimmed and blank strings become missing values. All source attributes are kept.
2024 declares traffic counts and lanes as doubles rather than earlier integer
types, and posted_speed as a string rather than an integer. All present count,
lane, and speed values are currently integral; they use nullable Int64. If future
files contain fractional values, these are preserved as nullable Float64 rather
than truncated. Fractional counts/lanes are flagged. Geometry JSON would be
preserved if supplied, but no geometry is synthesized from street names.

CSV does not retain pandas types: consumers should explicitly load route_id,
route_location_id, location_id, and segment_year_key as strings.

Added provenance fields include year, source_file, source_sha256,
source_feature_number (one-based position within the original file),
source_geometry_crs, geometry_present, and geometry_json. Additional fields
describe temporal resolution, year basis, geographic verification status,
commercial-year uncertainty, segment-year identity, and quality flags.

## Complementary parts and record identity

| Dataset year | Part 1 | Part 2 | Combined | ObjectId range |
|---|---:|---:|---:|---|
| 2022 | 1000 | 458 | 1458 | 1–1458 |
| 2023 | 1000 | 439 | 1439 | 1–1439 |
| 2024 | 1000 | 427 | 1427 | 1–1427 |
| Total | 3000 | 1324 | 4324 | Local to each year |

Each first part contains ObjectIds 1–1000. Each second part begins at 1001.
No year's parts share an ObjectId, route_location_id, or identical feature.
ObjectId sequences have no gaps within the combined exports. Both parts have
matching field names and types within each year.

Location IDs alone overlap between parts: 37 in 2022, 33 in 2023, and 39 in 2024.
They can occur in multiple route-location records with different routes or
milepoint spans; such repetition is not proof of duplication and is retained.
Routes likewise contain multiple segments. Full route_location_id is unique
within each supplied year. `segment_year_key` combines year and that identifier.
There are zero duplicate segment-year keys and zero duplicate ObjectIds within a
year. ObjectIds repeat across years, which is expected for separate annual layers.

Only byte-equivalent JSON feature content after canonical JSON serialization
(including all attributes and any geometry) within the same year would be
deduplicated. Array/object formatting and key order do not establish differences.
Conflicting segment-year or ObjectId records are retained and flagged rather
than arbitrarily selecting a traffic value. This run removes zero duplicates.

**Export completeness is not independently established.** Every first part has
`exceededTransferLimit=true`; the second parts omit that property. These files
are complementary pagination results, but contiguous ObjectIds and a shorter
last page do not prove that every record from the original query/service was
exported. No original query URL, filter, service feature count, or download
manifest is supplied. The script does not treat an omitted transfer-limit flag
as an authoritative completeness guarantee.

## Quality results

All num_aadt values are present, positive integers; observed ranges are
54–147,840 (2022), 50–178,210 (2023), and 33–178,388 (2024). No traffic count
is negative, nonfinite, or fractional. Commercial total never exceeds AADT.
High-volume segments are retained; no unsupported upper cutoff is imposed.

| Missing field | 2022 | 2023 | 2024 | Total |
|---|---:|---:|---:|---:|
| num_aadt | 0 | 0 | 0 | 0 |
| Each commercial count field | 2 | 392 | 389 | 783 |
| street_name | 13 | 13 | 19 | 45 |
| num_lanes | 15 | 15 | 21 | 51 |
| posted_speed | 37 | 36 | 40 | 113 |
| nfc_name | 10 | 10 | 16 | 36 |
| facility_type | 0 | 2 | 0 | 2 |
| from_description | 0 | 0 | 6 | 6 |
| to_description | 0 | 0 | 6 | 6 |

Other source attributes are complete. Missing commercial measurements are not
assumed to be zero. Reported commercial zeros are also retained: num_caadt has
380 zeros in 2022, 1 in 2023, and 6 in 2024. The large difference in commercial
missingness/zeros requires source clarification before interpreting annual trends.
The script does not infer that 2022 zero means unreported or that 2023 null means zero.

Three records have commercial components that do not sum to commercial total:

| Year | route_location_id | CAADT | Single-unit | Combined-unit |
|---|---|---:|---:|---:|
| 2022 | 4710277-82-1621-0.4645097-0.8107908 | 31 | 4 | 0 |
| 2022 | 4710277-82-0103-0.2873522-0.4645097 | 31 | 6 | 0 |
| 2024 | 4710277-82-0994-0-0.2295764 | 2 | 52 | 0 |

They remain unchanged with commercial_components_mismatch=True. Thirty-one 2023
records have beginning_milepoint=-0.00000003; these very small negative values
may reflect upstream numerical processing but the cause is unverified. They are
preserved and flagged negative_milepoint, not rounded to zero. No ending milepoint
is less than or equal to its beginning. The flagged-record CSV has 34 rows.

Present lanes range from 1 to 8, speeds from 10 to 65, and projected lengths are
positive. No invalid lane, speed, shape-length, or nonfinite milepoint values were
found. These are basic consistency checks, not independent validation against
traffic counters, roadway inventories, or survey measurements.

## Study limitations and decisions to resolve before modeling

- **Annual exposure, not daily traffic:** AADT is an annual average daily traffic
  estimate for a segment, not a measurement for a specific crash/weather date.
  No daily dates are generated. Repeating AADT by calendar day would not add
  observed daily variation or establish a weather effect on daily traffic.
- **Dataset year versus measurement year:** year comes from each supplied filename.
  The files have no per-record year or collection date. In the 2023 field metadata,
  AADT says 2023 but CAADT says 2019. This may be stale documentation, but that
  explanation is not verified. All 2023 rows explicitly carry
  commercial_reference_year_status=unverified_2023_metadata_mentions_2019;
  other years are not_independently_verified. Values are not reassigned to 2019
  and no measurement date or count campaign is invented.
- **Geographic verification:** No exported coordinates or polylines exist.
  geographic_status is unverified_no_exported_geometry on every row. The output's
  requested Detroit filename is not a geographic membership guarantee. Obtain
  the actual segment geometries and original service/query provenance before
  spatially joining to crash locations or filtering against the city polygon.
  A decision will then be needed for roads crossing or following the boundary.
- **Changing segment definitions:** Shared route_location_id counts are 600 for
  2022/2023, 608 for 2023/2024, and 1,283 for 2022/2024. This does not imply that
  all unmatched records are different physical roads. Milepoint precision,
  segmentation, identifiers, and annual inventory changes may contribute.
  No common-segment panel or cross-year mapping has been assumed.
- **Units and directionality:** Field descriptions identify AADT and CAADT as
  average daily volumes; 2023 metadata describe lanes as both-direction totals.
  One-way roads, two-way roads, and ramps remain distinguished by facility_type.
  Posted speed units are not explicitly supplied, so values are preserved without
  adding an unverified mph label or converting them. Shape__Length is reported
  in metres in EPSG:3857: projected metres are distorted relative to ground
  distance. It should not be used directly as validated road mileage or a VMT
  denominator. No length or milepoint conversions are performed.
- **Coverage and totals:** Included segments are not necessarily the entire city
  street network. Do not sum segment AADT as a citywide count of unique vehicles;
  the same vehicles can traverse multiple segments. Commercial subsets should
  not be added to AADT as additional traffic.

Raw SHA-256 hashes are recorded individually in traffic_quality_summary.json and
on output rows. The script checks the input hashes again before writing output.
Independent QA verifies that all 4,324 supplied feature records and attribute
values survive preparation, the segment-year keys are unique, and all six raw
hashes remain unchanged.
