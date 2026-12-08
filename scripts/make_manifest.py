#!/usr/bin/env python3
"""Writes manifest.json listing every GeoJSON under boundaries/ and layers/ (path, bytes, sha256, features, license, meta)."""
import hashlib, json, datetime, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
files = {}
for top in ("boundaries", "layers"):
    for p in sorted((ROOT / top).rglob("*.geojson")):
        rel = p.relative_to(ROOT).as_posix()
        raw = p.read_bytes()
        data = json.loads(raw)
        meta = data.get("meta") or {}
        files[rel] = {"kind": top, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                      "features": len(data.get("features", [])), "license": meta.get("license", "unknown"),
                      "meta": {k: meta[k] for k in ("name", "group", "color", "source", "url") if k in meta}}
version = sys.argv[1] if len(sys.argv) > 1 else datetime.date.today().isoformat()
(ROOT / "manifest.json").write_text(json.dumps({"version": version, "files": files}, indent=1, ensure_ascii=False), encoding="utf-8")
print(version, len(files), "files")
