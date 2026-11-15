"""Prepare crash records without modifying raw files.

Install scripts/requirements-crashes.txt, then run from any directory.
Uses the saved official boundary and EPSG:4326 exported point geometry.
"""

from pathlib import Path
import hashlib
import json
import re

import numpy as np
import pandas as pd
from pyproj import Transformer
from shapely import covers, distance, points, transform

from audit_crash_coordinates import load_boundary


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data/processed/detroit_crashes_2022_2024.csv"
TEXT = {
    "objectid", "crash_id", "primary_road", "intersecting_road",
    "surface_type", "community_code", "geom", "geog",
}
COORDINATES = {"longitude", "latitude", "x", "y"}
BOOLEAN = set("""property_damage_only secondary_crash traffic_control red_light_run
hit_and_run alcohol drugs unbelted_person work_zone speeding_driver distracted_driver
driveway pedestrian elderly_driver young_driver commercial_vehicle emergency_vehicles
train school_bus motorcycle bicycle deer""".split())
INTEGER = set("""day month year hour weekday crash_type_code highway_classification_code
jurisdiction_code lane_departure_type_code road_condition weather_condition
lighting_condition speed_limit lanes units occupants most_severe_injury fatal_injuries
suspected_serious_injuries suspected_minor_injuries possible_injuries""".split())
EXPECTED = TEXT | COORDINATES | BOOLEAN | INTEGER | {"crash_date"}
INJURIES = ["fatal_injuries", "suspected_serious_injuries",
            "suspected_minor_injuries", "possible_injuries"]


def load_year(year):
    path = ROOT / "data/raw" / f"Crashes_{year}.csv"
    # Preserve identifiers, literal UNKNOWN, and category codes on initial read.
    frame = pd.read_csv(path, dtype="string", keep_default_na=False,
                        encoding="utf-8-sig")
    columns = [re.sub(r"[^a-z0-9]+", "_", c.lower()).strip("_")
               for c in frame.columns]
    if len(columns) != len(set(columns)):
        raise ValueError(f"{path.name}: standardized column names collide")
    frame.columns = columns
    if set(columns) != EXPECTED:
        raise ValueError(f"{path.name}: schema changed; missing={EXPECTED-set(columns)}, "
                         f"unexpected={set(columns)-EXPECTED}")
    for column in columns:
        frame[column] = frame[column].str.strip().replace("", pd.NA)
    for column in INTEGER | COORDINATES:
        # Fail explicitly on malformed numeric values instead of silently losing them.
        frame[column] = pd.to_numeric(frame[column], errors="raise").astype(
            "Int64" if column in INTEGER else "Float64")
    for column in BOOLEAN:
        values = frame[column].dropna()
        if not values.isin(["true", "false"]).all():
            raise ValueError(f"{path.name}: invalid boolean in {column}")
        frame[column] = frame[column].map({"true": True, "false": False}).astype("boolean")
    frame["crash_date"] = pd.to_datetime(frame["crash_date"], format="%Y-%m-%d",
                                         errors="raise")
    if frame["crash_date"].isna().any():
        raise ValueError(f"{path.name}: missing dates require review before filtering")
    frame["source_file"] = path.name
    print(f"Loaded {path.name}: {len(frame):,} rows, {len(columns)} source columns")
    return frame


def main():
    frame = pd.concat([load_year(year) for year in (2022, 2023, 2024)], ignore_index=True)
    print("\nMissing values before filtering:")
    missing = frame.isna().sum()
    print(missing[missing.gt(0)].to_string())
    print(f"Exact source-row duplicates: {frame.drop(columns='source_file').duplicated().sum():,}")
    print(f"Rows with repeated nonmissing crash IDs: "
          f"{(frame.crash_id.notna() & frame.crash_id.duplicated(keep=False)).sum():,}")

    in_period = frame.crash_date.between("2022-01-01", "2024-12-31")
    print(f"Outside study period removed: {(~in_period).sum():,}")
    frame = frame.loc[in_period].copy()
    # ObjectId is local to an export. A repeated ID alone never confirms duplication.
    attributes = [c for c in frame.columns if c not in {"objectid", "source_file"}]
    confirmed = frame.crash_id.notna() & frame.duplicated(subset=attributes)
    print(f"Confirmed duplicate crash records removed: {confirmed.sum():,}")
    frame = frame.loc[~confirmed].copy()
    frame["repeated_crash_id"] = frame.crash_id.notna() & frame.crash_id.duplicated(keep=False)
    frame["invalid_lanes"] = frame.lanes.lt(0)
    frame["invalid_hour"] = frame.hour.notna() & ~frame.hour.between(0, 23)
    frame["invalid_coordinates"] = (
        frame.longitude.isna() | frame.latitude.isna()
        | ~frame.longitude.between(-180, 180) | ~frame.latitude.between(-90, 90))
    frame["injuries_exceed_occupants"] = frame[INJURIES].sum(axis=1, min_count=4).gt(frame.occupants)
    frame["unknown_intersecting_road"] = frame.intersecting_road.eq("UNKNOWN")
    frame["date_parts_mismatch"] = (
        frame.day.ne(frame.crash_date.dt.day)
        | frame.month.ne(frame.crash_date.dt.month)
        | frame.year.ne(frame.crash_date.dt.year))
    boundary = load_boundary()
    xy = frame[["x", "y"]].to_numpy(dtype=float, na_value=np.nan)
    valid_xy = (np.isfinite(xy).all(axis=1) & (np.abs(xy[:, 0]) <= 180)
                & (np.abs(xy[:, 1]) <= 90))
    if not valid_xy.all():
        raise ValueError("Missing/invalid x/y require review; output has not been replaced")
    # Geometry agreement guards against future changes to exported coordinate meaning.
    for column in ["geom", "geog"]:
        geometries = [json.loads(value) for value in frame[column]]
        if not all(g["type"] == "Point" for g in geometries):
            raise ValueError(f"Non-point {column}; review before geographic filtering")
        values = np.array([g["coordinates"] for g in geometries])
        if not np.allclose(values, xy, atol=1e-8, rtol=0):
            raise ValueError(f"{column} disagrees with x/y; output has not been replaced")
    locations = points(xy)
    inside = covers(boundary, locations)  # Includes exact boundary points; no buffer.
    ll = frame[["longitude", "latitude"]].to_numpy(dtype=float, na_value=np.nan)
    frame["coordinate_membership_disagreement"] = inside != covers(boundary, points(ll))
    frame["study_longitude"] = frame.x
    frame["study_latitude"] = frame.y
    frame["study_coordinate_crs"] = "EPSG:4326"
    frame["study_coordinate_source"] = "exported_geometry_x_y"
    projector = Transformer.from_crs(4326, 32617, always_xy=True)
    metric_boundary = transform(boundary, projector.transform, interleaved=False)
    metric_points = transform(locations, projector.transform, interleaved=False)
    frame["boundary_distance_m"] = distance(metric_points, metric_boundary.boundary)
    frame["within_one_metre_of_boundary"] = frame.boundary_distance_m.le(1)
    frame["detroit_boundary_status"] = "inside_or_on_official_boundary"
    frame["detroit_boundary_sha256"] = hashlib.sha256(
        (ROOT / "data/reference/detroit_boundary.geojson").read_bytes()).hexdigest()
    print(f"\nOfficial boundary filter using x/y: {inside.sum():,} retained, {(~inside).sum():,} outside")
    print(f"Coordinate membership disagreements retained for audit: "
          f"{frame.coordinate_membership_disagreement.sum():,}")
    frame = frame.loc[inside].copy()
    print("Quality flags (records retained):")
    for column in ["repeated_crash_id", "invalid_lanes", "invalid_hour",
                   "invalid_coordinates", "injuries_exceed_occupants",
                   "unknown_intersecting_road", "date_parts_mismatch"]:
        print(f"  {column}: {frame[column].sum():,}")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(OUTPUT, index=False, date_format="%Y-%m-%d")
    print(f"\nSaved {len(frame):,} rows to {OUTPUT.relative_to(ROOT)}")
    print("Raw inputs were read only. Missing values and category codes were preserved.")


if __name__ == "__main__":
    main()
