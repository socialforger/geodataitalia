#!/usr/bin/env python3
"""Writes manifest.json listing every GeoJSON and CSV under layers/ (path, kind, bytes, sha256, features, geometry, license, meta).

layers/ has one folder for every theme: ambientali, amministrativi, economici, politici, sociali, urbanistici. The theme is the
"kind" of the file and, when the file has no group of its own, its group. A GeoJSON file can carry a "meta" object (name, group,
color, source, url, license). A CSV needs latitude and longitude columns; its meta comes from a metadata.json in the same folder
(or from the file name and the folder name). "geometry" is "area" for polygons and "points" for everything else."""
import csv, hashlib, json, datetime, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
THEMES = {
    "ambientali": "Ambientali",
    "amministrativi": "Confini amministrativi",
    "economici": "Economici",
    "politici": "Politici",
    "sociali": "Sociali",
    "urbanistici": "Urbanistici",
}
KEYS = ("name", "group", "color", "source", "url", "item")


def geometry_of(features):
    for f in features:
        t = (f.get("geometry") or {}).get("type", "")
        if t:
            return "area" if t in ("Polygon", "MultiPolygon") else "points"
    return "points"


files = {}
base = ROOT / "layers"
for p in sorted(list(base.rglob("*.geojson")) + list(base.rglob("*.csv"))):
    rel = p.relative_to(ROOT).as_posix()
    theme = p.relative_to(base).parts[0]
    raw = p.read_bytes()
    if p.suffix == ".geojson":
        data = json.loads(raw)
        meta = dict(data.get("meta") or {})
        side = p.parent / "metadata.json"  # an "item" in the metadata.json of the folder is the kind of area ("Quartiere"), shown before the name in the map popup
        if side.exists() and "item" not in meta:
            item = json.loads(side.read_text(encoding="utf-8")).get("item")
            if item:
                meta["item"] = item
        if "item" not in meta:  # regions, provinces and municipalities: the kind comes from the folder (regioni/abruzzo/abruzzo.geojson)
            kind = {"regioni": "Regione", "province": "Provincia", "comuni": "Comune"}.get(p.parent.parent.name)
            if kind and p.stem == p.parent.name:
                meta["item"] = kind
            elif p.stem in ("regioni", "province", "comuni"):  # a file with all the areas of the level
                meta["item"] = {"regioni": "Regione", "province": "Provincia", "comuni": "Comune"}[p.stem]
        features = data.get("features", [])
        n, geom = len(features), geometry_of(features)
    else:
        side = p.parent / "metadata.json"
        meta = json.loads(side.read_text(encoding="utf-8")) if side.exists() else {}
        meta.setdefault("name", p.stem.replace("-", " ").capitalize())
        text = raw.decode("utf-8-sig", errors="replace")
        n, geom = max(0, sum(1 for _ in csv.reader(text.splitlines())) - 1), "points"
    meta.setdefault("group", THEMES.get(theme, theme.capitalize()))
    files[rel] = {"kind": theme, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                  "features": n, "geometry": geom, "license": meta.get("license", "unknown"),
                  "meta": {k: meta[k] for k in KEYS if k in meta}}

version = sys.argv[1] if len(sys.argv) > 1 else datetime.date.today().isoformat()
(ROOT / "manifest.json").write_text(json.dumps({"version": version, "files": files}, indent=1, ensure_ascii=False), encoding="utf-8")
print(version, len(files), "files")
