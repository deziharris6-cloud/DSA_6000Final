# Reports

Supporting checks belong here; cleaned datasets belong in `data/processed/`.

| File | Created by | Purpose |
|---|---|---|
| crash_coordinate_audit.json | scripts/audit_crash_coordinates.py | Coordinate comparison summary |
| crash_coordinate_disagreements.csv | scripts/audit_crash_coordinates.py | Measurements for the 122 coordinate disagreements |
| weather_quality_summary.json | scripts/clean_weather.py | Weather coverage, missingness, and quality checks |
| traffic_quality_summary.json | scripts/clean_traffic.py | Traffic input metadata and quality checks |
| traffic_flagged_records.csv | scripts/clean_traffic.py | Traffic records flagged for review |

Scripts create this folder if needed. They retain their existing cleaning rules.
See `docs/processed_data.md` and the preparation documents for instructions and
limitations. Reports contain supporting information and should not be joined as
additional observations.
