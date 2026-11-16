"""Clean single-station daily weather offline using saved NOAA unit evidence.

Requires pandas and numpy (available in the project's .venv). Raw files are
read-only. Stop for review if stations, metadata, units, or conflicting dates
cannot be resolved; never silently aggregate stations or impute weather values.
"""
from pathlib import Path
import hashlib
import json

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/detroit_weather_2022_2024.csv"
OUTPUT = ROOT / "data/processed/detroit_weather_2022_2024.csv"
REPORTS = ROOT / "reports"
REFERENCE = ROOT / "data/reference/weather_noaa_standard_units.json"
VARIABLES = ["prcp", "snow", "snwd", "tavg", "tmax", "tmin"]
METADATA = ["station", "name", "latitude", "longitude", "elevation"]
WEATHER_TYPES = ["wt01", "wt02", "wt03", "wt04", "wt05", "wt06", "wt08", "wt09"]
CALENDAR = pd.date_range("2022-01-01", "2024-12-31", name="date")


def verify_reference(frame):
    """Prove unit assignment from matching station/date values, not magnitudes."""
    records = json.loads(REFERENCE.read_text())
    if not isinstance(records, list) or not records:
        raise ValueError("Missing/invalid NOAA reference snapshot")
    reference = pd.DataFrame(records).rename(columns=str.lower)
    reference["date"] = pd.to_datetime(reference.date, format="%Y-%m-%d", errors="raise")
    if reference.duplicated(["station", "date"]).any():
        raise ValueError("NOAA reference has duplicate station/date records")
    reference = reference.set_index(["station", "date"])
    source = frame.set_index(["station", "date"])
    if not source.index.isin(reference.index).all():
        raise ValueError("NOAA snapshot cannot verify every source station/date")
    reference = reference.reindex(source.index)
    for variable in VARIABLES:
        expected = (pd.to_numeric(reference[variable], errors="raise")
                    if variable in reference else pd.Series(np.nan, index=source.index))
        actual = source[variable]
        match = actual.eq(expected).fillna(False) | (actual.isna() & expected.isna())
        if not match.all():
            raise ValueError(f"{variable}: source differs from NOAA standard-unit snapshot; "
                             "review units/revisions before replacing output")
    # Supplemental attributes are distinguished from the raw-file columns.
    for variable in VARIABLES:
        key = f"{variable}_attributes"
        values = reference[key].astype("string") if key in reference else pd.Series(
            pd.NA, index=source.index, dtype="string")
        frame[f"{variable}_noaa_attributes"] = values.to_numpy()
        if variable in {"prcp", "snow", "snwd"}:
            frame[f"{variable}_trace"] = values.str.split(",").str[0].eq("T").to_numpy()
    print("Units verified: populated measurements and missing TAVG agree with NOAA standard-unit snapshot.")
    return frame


def main():
    original_hash = hashlib.sha256(RAW.read_bytes()).hexdigest()
    frame = pd.read_csv(RAW, dtype="string", keep_default_na=False, encoding="utf-8-sig")
    input_rows = len(frame)
    print(f"Loaded {RAW.relative_to(ROOT)}: {input_rows:,} rows")
    print("Source columns:", ", ".join(frame.columns))
    frame.columns = frame.columns.str.strip().str.lower()
    if frame.columns.duplicated().any():
        raise ValueError("Column normalization produced duplicate names")
    expected = set(METADATA + ["date"] + VARIABLES + WEATHER_TYPES)
    if set(frame.columns) != expected:
        raise ValueError(f"Schema changed: missing={expected-set(frame)}, extra={set(frame)-expected}")
    for column in frame:
        frame[column] = frame[column].str.strip().replace("", pd.NA)
    print("Stations:", frame[METADATA].drop_duplicates().to_dict("records"))
    if frame.station.isna().any() or frame.station.nunique() != 1:
        raise ValueError("Multiple or missing stations: select an aggregation policy before proceeding")
    if frame[METADATA].drop_duplicates().shape[0] != 1 or frame[METADATA].isna().any().any():
        raise ValueError("Station metadata changes/missing values require review")
    frame["date"] = pd.to_datetime(frame.date, format="%Y-%m-%d", errors="raise")
    if frame.date.isna().any():
        raise ValueError("Missing dates require review; no output has been replaced")
    in_period = frame.date.between(CALENDAR.min(), CALENDAR.max())
    outside_rows = int((~in_period).sum())
    frame = frame.loc[in_period].copy()
    exact_duplicates = int(frame.duplicated().sum())
    frame = frame.drop_duplicates().copy()
    if frame.date.duplicated().any():
        raise ValueError("Conflicting duplicate dates require review; no averaging is applied")
    for column in VARIABLES + ["latitude", "longitude", "elevation"]:
        frame[column] = pd.to_numeric(frame[column], errors="raise").astype("Float64")
    for column in WEATHER_TYPES:
        frame[column] = pd.to_numeric(frame[column], errors="raise").astype("Int64")
        if not frame[column].dropna().eq(1).all():
            raise ValueError(f"Unexpected {column} weather-type code; review source")
    frame = verify_reference(frame)
    frame["source_record_present"] = True
    missing_dates = CALENDAR.difference(frame.date)
    # A calendar gap becomes an explicit missing-measurement row, never zero weather.
    metadata = frame.iloc[0][METADATA]
    frame = frame.set_index("date").reindex(CALENDAR).reset_index()
    for column in METADATA:
        frame[column] = frame[column].fillna(metadata[column])
    frame["source_record_present"] = frame.source_record_present.fillna(False).astype(bool)
    for variable in ["prcp", "snow", "snwd"]:
        frame[f"{variable}_trace"] = frame[f"{variable}_trace"].astype("boolean")
    frame["year"] = frame.date.dt.year
    frame["source_file"] = RAW.name
    frame["source_sha256"] = original_hash
    frame["noaa_reference_sha256"] = hashlib.sha256(REFERENCE.read_bytes()).hexdigest()
    frame["precipitation_snow_units"] = "inches"
    frame["temperature_units"] = "degrees_Fahrenheit"
    frame["invalid_measurement"] = False
    for column in VARIABLES:
        value = frame[column]
        frame["invalid_measurement"] |= value.notna() & ~np.isfinite(value)
        if column in {"prcp", "snow", "snwd"}:
            frame["invalid_measurement"] |= value.lt(0).fillna(False)
    frame["temperature_order_issue"] = frame.tmax.lt(frame.tmin).fillna(False)
    frame["tavg_outside_daily_range"] = (
        frame.tavg.lt(frame.tmin) | frame.tavg.gt(frame.tmax)).fillna(False)
    # Descriptive screening thresholds, not error criteria. Keep all flagged values.
    frame["unusual_observation"] = (
        frame.prcp.ge(2) | frame.snow.ge(6) | frame.snwd.ge(12)
        | frame.tmax.ge(95) | frame.tmin.le(0)).fillna(False)
    summary = {
        "input_rows": input_rows, "outside_period_removed": outside_rows,
        "exact_duplicates_removed": exact_duplicates, "output_rows": len(frame),
        "station": str(metadata.station), "date_min": str(frame.date.min().date()),
        "date_max": str(frame.date.max().date()),
        "observations_by_year": {str(k): int(v) for k, v in frame.groupby("year").size().items()},
        "missing_measurements": {c: int(frame[c].isna().sum()) for c in VARIABLES},
        "missing_source_calendar_dates": missing_dates.strftime("%Y-%m-%d").tolist(),
        "duplicate_dates": int(frame.date.duplicated().sum()),
        "quality_flags": {c: int(frame[c].sum()) for c in ["invalid_measurement",
            "temperature_order_issue", "tavg_outside_daily_range", "unusual_observation"]},
        "trace_counts": {c: int(frame[f"{c}_trace"].sum()) for c in ["prcp", "snow", "snwd"]},
        "source_sha256": original_hash,
    }
    assert frame.date.is_unique and frame.date.between(CALENDAR.min(), CALENDAR.max()).all()
    assert hashlib.sha256(RAW.read_bytes()).hexdigest() == original_hash
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    frame.to_csv(OUTPUT, index=False, date_format="%Y-%m-%d")
    (REPORTS / "weather_quality_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    print(f"Saved {OUTPUT.relative_to(ROOT)}; raw file unchanged; no crash merge performed.")


if __name__ == "__main__":
    main()
