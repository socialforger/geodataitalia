# Data schema for point files (layers/**)

One feature (GeoJSON Point) or one row (CSV with lat/lng) per place.

| Field | Who writes it | Notes |
|---|---|---|
| `name` | you | required |
| `category` | you | one per place |
| `subcategory` | you | optional |
| `tags` | you | roles and labels, comma separated in CSV, array in GeoJSON |
| `address`, `website` | you | optional |
| `region`, `province`, `province_code`, `municipality` | **the GitHub Action** | written by `scripts/add_territory.py` only where empty; do not type them |

`counts.json` (written by the Action) holds the number of places per file, region, province and municipality.

Sub-municipal areas are written by the same Action, from the area files in `comuni/<comune>/<kind>/`: `municipio`, `quartiere`, `zona_urbanistica` (or the folder name for other kinds). An existing value is never overwritten (e.g. a `municipio` already typed as "I" stays as it is).
