# Weather preparation

## Run and output

From the repository root:

```sh
python -m pip install -r scripts/requirements-weather.txt
python scripts/clean_weather.py
```

With the existing project environment, use `.venv/bin/python` in place of `python`.
The script resolves paths relative to its own location, so it also works when
invoked by full path from another directory. It runs offline using the saved NOAA
reference response. It replaces only the processed weather CSV and its QA summary.

- Input: `data/raw/detroit_weather_2022_2024.csv`
- Output: `data/processed/detroit_weather_2022_2024.csv`
- QA: `reports/weather_quality_summary.json`

One row represents one station-day. Output `date` uses YYYY-MM-DD and can later
join to crash `crash_date`; no merge has been performed. Neither crash data nor
traffic-volume data is loaded by this script. All raw files are read-only.

## Inspection

The input has 1,096 rows and 20 columns:

| Source fields | Observed contents / pandas inferred type |
|---|---|
| STATION, NAME | Station identifier and name; text |
| LATITUDE, LONGITUDE, ELEVATION | Station metadata; float64 |
| DATE | YYYY-MM-DD text; parsed as datetime for cleaning |
| PRCP, SNOW, SNWD | Populated decimal measurements; float64 |
| TAVG | Entirely blank; pandas initially infers float64 |
| TMAX, TMIN | Populated integer temperatures; int64 |
| WT01, WT02, WT03, WT04, WT05, WT06, WT08, WT09 | Blank or whitespace-padded 1; float64 on inference |

CSV itself has no stored data types. The cleaner first loads all fields as strings
to preserve literal content, strips surrounding whitespace, and maps empty strings
to missing values. Output names are lowercase, measurements use nullable numeric
types, weather-type codes use nullable integers, and identifiers remain text.

There is exactly one station: **USW00094847, DETROIT METRO AIRPORT, MI US**.
Coordinates are latitude 42.23113, longitude -83.33121; source elevation is 191.9.
Metadata are constant and complete. No station aggregation or selection is needed.
The airport is outside Detroit city limits and is used as a regional weather proxy,
not as evidence of weather at each crash location. No geographic filter is applied
to weather stations. Local snowfall, rain, road conditions, and urban temperatures
may differ from airport measurements.

## Unit verification and NOAA evidence

The CSV does not contain unit labels. Assigning units by numeric magnitude alone
would be unsafe. We queried NOAA NCEI's daily-summaries API with this station,
2022-01-01 through 2024-12-31, variables PRCP,SNOW,SNWD,TAVG,TMAX,TMIN,
`units=standard`, `includeAttributes=true`, and `format=json`.

The saved response in `data/reference/weather_noaa_standard_units.json` contains
the same 1,096 station/date combinations. Every value of each of the five populated
variables matches the raw CSV; NOAA also supplies no TAVG values for these dates.
A second request with `units=metric` for January 1–5, 2022, is saved as
`weather_noaa_metric_sample.json`. For example, January 1 standard-unit values
PRCP=0.14, SNOW=1.5, TMAX=43 correspond to metric values 3.6 mm, 38 mm, 6.1 C.
Converted displays have rounding and should not be treated as exact inverses.
The downloaded responses are verification evidence, not replacement measurements.

| Output variable | Meaning | Retained unit | Missing values |
|---|---|---|---:|
| prcp | Daily precipitation, including liquid water equivalent | inches | 0 |
| snow | Daily snowfall | inches | 0 |
| snwd | Reported snow depth | inches | 0 |
| tavg | Reported average temperature | Fahrenheit convention; no values present | 1096 |
| tmax | Daily maximum temperature | Fahrenheit | 0 |
| tmin | Daily minimum temperature | Fahrenheit | 0 |

**No measurement conversions are applied.** Output also includes
`precipitation_snow_units=inches` and `temperature_units=degrees_Fahrenheit`.
Station coordinates are geographic degrees. Elevation is preserved as supplied;
the GHCN station metadata convention is metres, not weather-standard-unit feet.
Elevation was not independently reconciled against a station-history archive.

Source documentation:

- [NCEI API documentation](https://www.ncei.noaa.gov/support/access-data-service-api-user-documentation)
  describes the standard/metric units parameter and optional attributes.
- [GHCN daily output documentation](https://www.ncei.noaa.gov/pub/data/cdo/documentation/GHCND_documentation.pdf)
  defines exported measurements and flags, including inches/Fahrenheit selections.
- [GHCN daily readme](https://www.ncei.noaa.gov/pub/data/ghcn/daily/readme.txt)
  describes native archive units and quality/measurement flags. Native `.dly`
  integer scaling is **not** applied to this already converted CSV.

`data/reference/weather_sources.json` records request URLs, retrieval date, raw
hash, and snapshot hashes. Output rows also carry raw and reference SHA-256 hashes.
Because NOAA may revise records, reruns use the saved snapshot. A source/reference
value mismatch stops the run for review rather than guessing units or replacing
measurements with newer values.

## Cleaning rules and limitations

1. Validate the inspected schema and station metadata. Print all station details
   and stop before output if more than one station appears; do not aggregate.
2. Parse dates strictly; a missing or malformed date stops the run. Restrict the
   period inclusively to 2022-01-01 through 2024-12-31. No current rows are excluded.
3. Remove only exact repeated records. Conflicting rows for one date stop the run;
   no date averaging is performed. No duplicates were present in this file.
4. Preserve every supplied weather measurement, station field, and weather-type
   column. Non-numeric tokens stop the run rather than silently becoming missing.
5. Verify station/date measurements against the standard-unit snapshot before
   assigning unit labels. No missing values are replaced with zero or interpolated.
6. Keep TAVG missing. `(TMAX + TMIN) / 2` is not substituted for a reported average.
   A future derived temperature would require a separate name and methodology.
7. Produce a sorted full study calendar. A missing source day would receive an
   explicit row with missing measurements and `source_record_present=False`.
   Only constant known station metadata would be carried to that row. No calendar
   days are currently missing or inserted. No values are extrapolated from adjacent days.
8. Retain questionable values with screening flags. Negative precipitation/snow
   quantities and nonfinite measurements trigger `invalid_measurement`; TMAX<TMIN
   triggers `temperature_order_issue`; reported TAVG outside the daily min/max
   triggers `tavg_outside_daily_range`. None occur. These are basic consistency
   screens, not a complete meteorological validation or a guarantee of accuracy.

### Trace values and optional weather codes

The raw CSV omits NOAA measurement/quality attributes. A displayed 0.00 or 0.0
does not always mean no precipitation or snow. Because every source measurement
matches the saved NOAA response, the cleaner supplements rows with explicitly
named `*_noaa_attributes` columns and `prcp_trace`, `snow_trace`, `snwd_trace` flags.
The first comma-separated attribute component T indicates trace; the second is
the NOAA quality flag, followed by source and optional observation time. NOAA
quality flags for the populated measurements in this snapshot are blank.

There are **199 precipitation traces, 107 snowfall traces, and 56 snow-depth
traces**. Their numeric values remain unchanged at the exported precision. A
model defining wet days should explicitly decide how to handle traces rather
than relying on `prcp > 0`. No unmeasured positive amount is invented. Blank TAVG
attributes mean unavailable information, not an assertion of passed quality checks.

WT01/02/03/04/05/06/08/09 correspond respectively to fog, heavy fog, thunder,
ice pellets/sleet, hail, glaze/rime, smoke/haze, and blowing/drifting snow under
NOAA's definitions. Original codes are retained as 1 or missing. A blank is not
automatically recoded as a verified false observation.

### Unusual observations

The descriptive `unusual_observation` flag marks PRCP >= 2 inches, SNOW >= 6 inches,
SNWD >= 12 inches, TMAX >= 95 F, or TMIN <= 0 F. These are transparent screening
thresholds, not error cutoffs or statistically estimated outliers. Fourteen dates
meet at least one threshold and are retained. Observed ranges are PRCP 0–3.50 in,
SNOW 0–6.5 in, SNWD 0–7.9 in, TMAX 9–96 F, and TMIN -5–77 F.
The largest precipitation observation is 3.50 in on 2023-08-24; the largest snowfall
is 6.5 in on 2023-01-25. These values match NOAA and are not automatically errors.

## QA results

| Year | Observations |
|---|---:|
| 2022 | 365 |
| 2023 | 365 |
| 2024 | 366 |
| Total | 1096 |

Dates span 2022-01-01 through 2024-12-31, including leap day. Duplicate dates: 0.
Missing calendar dates: 0. Exact duplicate rows: 0. Missing station metadata: 0.
Missing values are reported in the variable table above; optional weather-type
fields retain their original blanks. TAVG is unavailable for the full study.

Daily station labels are retained as reported; no timezone shift is applied.
NOAA PRCP attributes indicate observation time 2400. Observation intervals can
differ by element and should not be assumed to describe the precise hours of a
crash. Daily relationships do not establish weather at the crash moment or causality.

Raw CSV SHA-256 verified unchanged:
`21340bd95e906b99c2c7115d0885359c838793083e71dbb6aa25907f6374d412`.
