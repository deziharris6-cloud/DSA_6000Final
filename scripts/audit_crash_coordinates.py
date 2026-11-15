"""Reproduce coordinate comparisons using saved official reference snapshots.

Requires pandas, numpy, shapely, and pyproj. Writes audit artifacts only;
never modifies raw files or the cleaned crash dataset.
"""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from pyproj import Geod, Transformer
from shapely import covers, distance, points, transform
from shapely.geometry import shape
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "data/reference"


def load_boundary():
    data = json.loads((REFERENCE / "detroit_boundary.geojson").read_text())
    if data.get("exceededTransferLimit"):
        raise ValueError("Incomplete boundary download")
    if data.get("crs", {}).get("properties", {}).get("name") != "EPSG:4326":
        raise ValueError("Boundary snapshot must explicitly declare EPSG:4326")
    boundary = unary_union([shape(f["geometry"]) for f in data["features"]])
    if boundary.is_empty or not boundary.is_valid or boundary.geom_type not in {"Polygon", "MultiPolygon"}:
        raise ValueError("Invalid boundary geometry; review rather than silently repair")
    return boundary


def stats(values):
    return {"min": float(np.min(values)), "median": float(np.median(values)),
            "max": float(np.max(values))}


def main():
    frame = pd.concat([pd.read_csv(ROOT / f"data/raw/Crashes_{year}.csv",
                                   dtype={"Crash ID": "string"})
                       for year in (2022, 2023, 2024)], ignore_index=True)
    boundary = load_boundary()
    xy = frame[["x", "y"]].to_numpy()
    ll = frame[["Longitude", "Latitude"]].to_numpy()
    geom = np.array([json.loads(v)["coordinates"] for v in frame.geom])
    geog = np.array([json.loads(v)["coordinates"] for v in frame.geog])
    xy_inside = covers(boundary, points(xy))
    ll_inside = covers(boundary, points(ll))
    disagreement = xy_inside & ~ll_inside
    # UTM zone 17N supplies local metric distances, not Web Mercator distances.
    project = Transformer.from_crs(4326, 32617, always_xy=True)
    metric_boundary = transform(boundary, project.transform, interleaved=False).boundary
    metric_xy = points(*project.transform(xy[:, 0], xy[:, 1]))
    metric_ll = points(*project.transform(ll[:, 0], ll[:, 1]))
    xy_distance = distance(metric_xy, metric_boundary)
    ll_distance = distance(metric_ll, metric_boundary)
    _, _, separation = Geod(ellps="WGS84").inv(xy[:, 0], xy[:, 1], ll[:, 0], ll[:, 1])
    # Model service single precision followed by the CSV's five-decimal formatting.
    predicted = np.round(xy.astype(np.float32).astype(float), 5)
    precision_match = np.all(np.isclose(predicted, ll, atol=1e-10, rtol=0), axis=1)
    sample_checks = {}
    for year in (2022, 2023, 2024):
        metadata = json.loads((REFERENCE / f"crashes_{year}_layer.json").read_text())
        assert metadata["spatialReference"]["wkid"] == 4326
        fields = {f["name"]: f for f in metadata["fields"]}
        assert all(fields[c]["type"] == "esriFieldTypeSingle" for c in ["longitude", "latitude"])
        sample = json.loads((REFERENCE / f"crashes_{year}_geometry_check.json").read_text())
        assert sample["spatialReference"]["wkid"] == 4326
        local = frame[frame.Year.eq(year)].set_index("Crash ID")
        matched = 0
        for feature in sample["features"]:
            row = local.loc[str(feature["attributes"]["crash_id"])]
            geometry = feature["geometry"]
            if not np.allclose([row.x, row.y], [geometry["x"], geometry["y"]], atol=1e-10, rtol=0):
                raise ValueError("Official service geometry differs from exported x/y")
            matched += 1
        sample_checks[str(year)] = matched
    detail = frame.loc[disagreement, ["Crash ID", "Year", "Primary Road", "Intersecting Road",
                                     "Longitude", "Latitude", "x", "y"]].copy()
    detail["delta_longitude_degrees"] = (ll - xy)[disagreement, 0]
    detail["delta_latitude_degrees"] = (ll - xy)[disagreement, 1]
    detail["coordinate_separation_m"] = separation[disagreement]
    detail["xy_inside_boundary_distance_m"] = xy_distance[disagreement]
    detail["lonlat_outside_boundary_distance_m"] = ll_distance[disagreement]
    detail["float32_then_five_decimals_match"] = precision_match[disagreement]
    summary = {
        "records": len(frame), "xy_inside": int(xy_inside.sum()),
        "lonlat_inside": int(ll_inside.sum()), "disagreements": int(disagreement.sum()),
        "reverse_disagreements": int((ll_inside & ~xy_inside).sum()),
        "disagreements_by_year": {str(k): int(v) for k, v in detail.Year.value_counts().sort_index().items()},
        "disagreement_separation_m": stats(separation[disagreement]),
        "disagreement_xy_boundary_distance_m": stats(xy_distance[disagreement]),
        "disagreement_lonlat_boundary_distance_m": stats(ll_distance[disagreement]),
        "disagreement_delta_longitude_degrees": stats((ll-xy)[disagreement, 0]),
        "disagreement_delta_latitude_degrees": stats((ll-xy)[disagreement, 1]),
        "all_records_separation_m": stats(separation),
        "precision_model_matching_pairs": int(precision_match.sum()),
        "precision_model_matching_disagreements": int(precision_match[disagreement].sum()),
        "max_abs_geom_xy_degrees": float(np.max(np.abs(geom-xy))),
        "max_abs_geog_xy_degrees": float(np.max(np.abs(geog-xy))),
        "official_geometry_sample_matches": sample_checks,
        "minimum_xy_boundary_distance_m": float(xy_distance.min()),
        "boundary_sha256": hashlib.sha256((REFERENCE / "detroit_boundary.geojson").read_bytes()).hexdigest(),
        "distance_crs": "EPSG:32617; separation uses WGS84 geodesic",
    }
    target = ROOT / "data/processed"
    target.mkdir(parents=True, exist_ok=True)
    detail.to_csv(target / "crash_coordinate_disagreements.csv", index=False)
    (target / "crash_coordinate_audit.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
