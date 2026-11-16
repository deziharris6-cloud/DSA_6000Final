"""Prepare annual traffic segment records without merging or geographic exclusions.

Run with the project's .venv Python. Requires pandas and numpy. Year denotes
the source filename's dataset vintage, not an invented traffic observation date.
"""
from pathlib import Path
import hashlib
import json
from collections import Counter

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data/processed/detroit_traffic_volume_2022_2024.csv"
REPORTS = ROOT / "reports"
TEXT = {"route_location_id", "route_id", "location_id", "facility_type", "program",
        "street_name", "from_description", "to_description", "nfc_name"}
COUNTS = {"num_aadt", "num_caadt", "num_single_unit_caadt", "num_combined_unit_caadt"}
NUMERIC = COUNTS | {"num_lanes", "posted_speed", "beginning_milepoint",
                    "ending_milepoint", "shape_length", "object_id"}
RENAME = {"ObjectId": "object_id", "Shape__Length": "shape_length"}
EXPECTED = TEXT | NUMERIC


def canonical(feature):
    return json.dumps(feature, sort_keys=True, separators=(",", ":"), allow_nan=False)


def load_part(year, part):
    path = ROOT / f"data/raw/traffic_{year}_part{part}.json"
    raw_bytes = path.read_bytes()
    data = json.loads(raw_bytes)
    if not isinstance(data, dict) or not isinstance(data.get("features"), list):
        raise ValueError(f"{path.name}: expected an ArcGIS feature response")
    if data.get("geometryType") != "esriGeometryPolyline":
        raise ValueError(f"{path.name}: unexpected declared geometry type")
    crs = data.get("spatialReference", {})
    if crs.get("latestWkid", crs.get("wkid")) not in {3857, 102100}:
        raise ValueError(f"{path.name}: CRS changed; review metadata")
    fields = data.get("fields", [])
    declared = [RENAME.get(field["name"], field["name"]) for field in fields]
    if len(declared) != len(set(declared)) or set(declared) != EXPECTED:
        raise ValueError(f"{path.name}: declared schema changed")
    types = {field["name"]: field["type"] for field in fields}
    actual_types = {field["name"]: Counter() for field in fields}
    rows = []
    signatures = []
    for position, feature in enumerate(data["features"], 1):
        if set(feature) - {"attributes", "geometry"}:
            raise ValueError(f"{path.name}: unexpected feature components")
        attributes = feature.get("attributes")
        if not isinstance(attributes, dict) or set(attributes) != set(types):
            raise ValueError(f"{path.name}, feature {position}: attribute schema mismatch")
        for key, value in attributes.items():
            actual_types[key][type(value).__name__] += 1
        row = {RENAME.get(key, key): value for key, value in attributes.items()}
        geometry = feature.get("geometry")
        row.update(year=year, source_file=path.name,
                   source_sha256=hashlib.sha256(raw_bytes).hexdigest(),
                   source_feature_number=position, source_geometry_crs="EPSG:3857",
                   geometry_present=geometry is not None,
                   geometry_json=canonical(geometry) if geometry is not None else pd.NA)
        rows.append(row)
        signatures.append(canonical(feature))
    if not rows:
        raise ValueError(f"{path.name}: empty response requires review")
    frame = pd.DataFrame(rows)
    for column in TEXT:
        # Preserve IDs as strings, including any supplied leading zeros.
        frame[column] = frame[column].astype("string").str.strip().replace("", pd.NA)
    for column in NUMERIC:
        values = pd.to_numeric(frame[column], errors="raise")
        if column in {"beginning_milepoint", "ending_milepoint", "shape_length"}:
            frame[column] = values.astype("Float64")
        else:
            present = values.dropna()
            # Preserve fractional values if they appear; flag instead of truncating.
            integer_compatible = np.isfinite(present).all() and present.mod(1).eq(0).all()
            frame[column] = values.astype("Int64" if integer_compatible else "Float64")
    meta = {
        "file": path.name, "year": year, "part": part, "rows": len(frame),
        "sha256": hashlib.sha256(raw_bytes).hexdigest(), "declared_field_types": types,
        "observed_json_value_types": {key: dict(counts) for key, counts in actual_types.items()},
        "object_id_min": int(frame.object_id.min()), "object_id_max": int(frame.object_id.max()),
        "exceeded_transfer_limit": data.get("exceededTransferLimit"),
        "geometry_type": data.get("geometryType"), "spatial_reference": crs,
        "geometry_properties": data.get("geometryProperties"),
        "geometry_present_rows": int(frame.geometry_present.sum()),
        "field_descriptions": {field["name"]: field.get("description") for field in fields},
    }
    return frame, signatures, meta


def flag_quality(frame):
    for column in COUNTS:
        frame[f"{column}_invalid"] = (
            frame[column].notna() & (~np.isfinite(frame[column]) | frame[column].lt(0))
        ).fillna(False)
        frame[f"{column}_fractional"] = frame[column].mod(1).ne(0).fillna(False)
    frame["commercial_exceeds_total"] = frame.num_caadt.gt(frame.num_aadt).fillna(False)
    components = ["num_single_unit_caadt", "num_combined_unit_caadt", "num_caadt"]
    known = frame[components].notna().all(axis=1)
    frame["commercial_components_mismatch"] = (known & (
        frame.num_single_unit_caadt + frame.num_combined_unit_caadt).ne(frame.num_caadt)).fillna(False)
    for column in ["num_lanes", "posted_speed", "shape_length"]:
        frame[f"{column}_invalid"] = (frame[column].notna() & (
            ~np.isfinite(frame[column]) | frame[column].le(0))).fillna(False)
    frame["num_lanes_fractional"] = frame.num_lanes.mod(1).ne(0).fillna(False)
    frame["negative_milepoint"] = (
        frame.beginning_milepoint.lt(0) | frame.ending_milepoint.lt(0)).fillna(False)
    frame["nonfinite_milepoint"] = (
        (frame.beginning_milepoint.notna() & ~np.isfinite(frame.beginning_milepoint))
        | (frame.ending_milepoint.notna() & ~np.isfinite(frame.ending_milepoint))).fillna(False)
    frame["reversed_or_zero_milepoint_span"] = frame.ending_milepoint.le(
        frame.beginning_milepoint).fillna(False)
    frame["missing_segment_identifier"] = frame.route_location_id.isna()
    frame["duplicate_segment_year"] = frame.route_location_id.notna() & frame.duplicated(
        ["year", "route_location_id"], keep=False)
    frame["duplicate_object_id_year"] = frame.object_id.notna() & frame.duplicated(
        ["year", "object_id"], keep=False)
    return frame


def main():
    frames, file_info, overlaps = [], [], []
    removed_exact = 0
    for year in (2022, 2023, 2024):
        first, first_signatures, first_meta = load_part(year, 1)
        second, second_signatures, second_meta = load_part(year, 2)
        overlap = {"year": year,
                   "exact_features_shared": len(set(first_signatures) & set(second_signatures))}
        for column in ["object_id", "route_location_id", "location_id"]:
            overlap[f"shared_{column}"] = len(set(first[column].dropna()) & set(second[column].dropna()))
        overlaps.append(overlap)
        # Exact source feature repeats within a dataset year are the only deletions.
        combined = pd.concat([first, second], ignore_index=True)
        repeated = pd.Series(first_signatures + second_signatures).duplicated()
        removed_exact += int(repeated.sum())
        frames.append(combined.loc[~repeated].copy())
        file_info.extend([first_meta, second_meta])
    frame = pd.concat(frames, ignore_index=True)
    frame = flag_quality(frame)
    frame["segment_year_key"] = frame.year.astype("string") + ":" + frame.route_location_id
    frame["year_basis"] = "source_filename_dataset_year"
    frame["temporal_resolution"] = "annual_segment_AADT"
    frame["commercial_reference_year_status"] = np.where(
        frame.year.eq(2023), "unverified_2023_metadata_mentions_2019", "not_independently_verified")
    frame["geographic_status"] = np.where(frame.geometry_present,
        "unverified_geometry_not_checked", "unverified_no_exported_geometry")
    frame = frame.sort_values(["year", "object_id", "source_file", "source_feature_number"],
                              kind="stable").reset_index(drop=True)
    flag_columns = [c for c in frame if pd.api.types.is_bool_dtype(frame[c]) and c != "geometry_present"]
    missing = lambda group: {c: int(group[c].isna().sum()) for c in sorted(EXPECTED)}
    by_year = {}
    for year, group in frame.groupby("year"):
        by_year[str(year)] = {
            "records": len(group), "unique_route_location_ids": int(group.route_location_id.nunique()),
            "unique_location_ids": int(group.location_id.nunique()),
            "rows_with_repeated_location_id": int(group.duplicated("location_id", keep=False).sum()),
            "missing_values": missing(group),
            "quality_flags": {c: int(group[c].sum()) for c in flag_columns},
            "zero_traffic_counts": {c: int(group[c].eq(0).sum()) for c in sorted(COUNTS)},
            "ranges": {c: {"min": float(group[c].min()), "max": float(group[c].max())}
                       for c in sorted(NUMERIC) if group[c].notna().any()},
        }
    issues = [
        "Annual segment estimates are not actual daily counts or citywide totals.",
        "Dataset years come from filenames; 2023 CAADT metadata mentions 2019.",
        "First parts report exceededTransferLimit=true; pagination is complementary but service completeness is unverified.",
        "No exported geometry: Detroit city membership and spatial matching cannot be verified.",
        "Route-location IDs change across years; no balanced segment panel is assumed.",
        "2022 zero commercial counts are preserved; zero-versus-unreported semantics are not independently verified.",
        "Shape length is in Web Mercator projected metres, not ground-corrected road length.",
        "Posted speed units are not specified in these JSONs; no conversion or unit assignment is made.",
    ]
    summary = {
        "input_rows": sum(info["rows"] for info in file_info), "output_rows": len(frame),
        "confirmed_exact_duplicates_removed": removed_exact,
        "geographic_filter_applied": False, "missing_values_imputed": False,
        "files": file_info, "within_year_part_overlap": overlaps,
        "by_year": by_year, "missing_values": missing(frame),
        "quality_flags": {c: int(frame[c].sum()) for c in flag_columns},
        "output_dtypes": {c: str(dtype) for c, dtype in frame.dtypes.items()},
        "cross_year_shared_route_location_ids": {
            f"{a}_{b}": len(set(frame.loc[frame.year.eq(a), "route_location_id"].dropna())
                             & set(frame.loc[frame.year.eq(b), "route_location_id"].dropna()))
            for a, b in [(2022, 2023), (2023, 2024), (2022, 2024)]},
        "limitations": issues,
    }
    for info in file_info:
        path = ROOT / "data/raw" / info["file"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != info["sha256"]:
            raise ValueError("Raw input changed during processing; no output written")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    frame.to_csv(OUTPUT, index=False)
    (REPORTS / "traffic_quality_summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    flagged = frame.loc[frame[flag_columns].any(axis=1)]
    flagged.to_csv(REPORTS / "traffic_flagged_records.csv", index=False)
    print(f"Saved {len(frame):,} annual segment records to {OUTPUT.relative_to(ROOT)}")
    print("Year counts:", {year: info["records"] for year, info in by_year.items()})
    print("Part overlaps:", json.dumps(overlaps))
    print("Confirmed exact duplicates removed:", removed_exact)
    print("Missing attributes:", {key: value for key, value in missing(frame).items() if value})
    print("Nonzero QA flags:", {c: int(frame[c].sum()) for c in flag_columns if frame[c].any()})
    print("Raw hashes checked unchanged. No geographic exclusions, imputation, or merges.")
    print("LIMITATIONS:", "\n".join(issues))


if __name__ == "__main__":
    main()
