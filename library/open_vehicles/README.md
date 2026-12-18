# Open vehicle library (catalog)

1,692 vehicle and vehicle-part models from Objaverse 1.0 (Sketchfab mirror), filtered to **CC-BY-4.0 only** (modify + commercial use allowed, attribution required). Excluded: 71 CC-BY-NC-SA, 39 CC-BY-NC, 30 CC-BY-SA.

| Status | Count | Meaning |
|---|---|---|
| candidate | 1,248 | No manufacturer name found in title/tags; usable as base-vehicle or parts candidates after cleanup |
| needs-review | 444 | Title/tags name a brand or model (see `brand_flag`); keep out of the game unless badges/shape are made generic or a license is obtained |

1,140 models are at or under 100k faces. Full set ≈ 27 GB; candidates ≈ 19.3 GB. Each GLB must still pass cleanup (scale, separated wheels/body/glass, mounting points) before use; the catalog is not game approval.

Attribution: every shipped asset derived from these models must credit the author per `ATTRIBUTION.csv`.

Load: `python load_vehicles.py --out <storage> --status candidate`
