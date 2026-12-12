#!/usr/bin/env python3
"""Build manifest.json for geodataitalia.

Usage: python3 make_manifest.py <repo_root>
Scans layers/**/*.geojson (skips index.json) and writes <repo_root>/manifest.json.
Output: {version, files:{<path>:{kind, bytes, sha256, features, license, meta, role, theme, geo, bbox}}} (same shape as before).
  kind     unchanged (top-level folder). New fields are additive:
  role     "boundary" (layers/territories) or "data" (any other theme)
  theme    theme folder under layers/themes/ ("territori" for layers/territories)
  geo      territory the file belongs to, from its path:
           {"regione": "lazio", "provincia": "rm", "comune": "roma"}  ({} = national)
  Metadata comes from the GeoJSON "meta" member, completed by a sibling metadata.json.
"""
import hashlib, json, os, sys

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
LAYERS = os.path.join(ROOT, "layers")

def bbox(geom):
    xs, ys = [], []
    def walk(c):
        if c and isinstance(c[0], (int, float)): xs.append(c[0]); ys.append(c[1])
        else:
            for i in c: walk(i)
    walk(geom["coordinates"])
    return xs, ys

def geo_from(parts):
    """parts = path segments after layers/<theme>/italia/"""
    g = {}
    i = 0
    while i < len(parts) - 1:
        k, v = parts[i], parts[i + 1] if i + 1 < len(parts) else None
        if k == "regioni" and v: g["regione"] = v; i += 2
        elif k == "province" and v and not v.endswith(".geojson"): g["provincia"] = v; i += 2
        elif k == "comuni" and v and not v.endswith(".geojson"): g["comune"] = v; i += 2
        else: i += 1
    return g

items = []
for dp, dn, fn in os.walk(LAYERS):
    dn.sort()
    for f in sorted(fn):
        if not f.endswith(".geojson"): continue
        p = os.path.join(dp, f)
        rel = os.path.relpath(p, ROOT).replace(os.sep, "/")
        parts = rel.split("/")                     # layers, theme, italia, ...
        territory = parts[1] == "territories"       # layers/territories/italia/... or layers/themes/<theme>/italia/...
        theme = "territori" if territory else parts[2]
        geo_parts = parts[parts.index("italia") + 1:] if "italia" in parts else []   # geography = the folders after italia/
        raw = open(p, "rb").read()
        d = json.loads(raw)
        xs, ys = [], []
        for ft in d.get("features", []):
            if ft.get("geometry"):
                a, b = bbox(ft["geometry"]); xs += a; ys += b
        meta = dict(d.get("meta") or {})
        mj = os.path.join(dp, "metadata.json")
        if os.path.isfile(mj):
            for k, v in json.load(open(mj, encoding="utf-8")).items():
                meta.setdefault(k, v)
        items.append((rel, {
            "kind": parts[0],                      # unchanged: top-level folder (layers)
            "role": "boundary" if territory else "data",
            "theme": theme, "geo": geo_from(geo_parts),
            "bbox": [round(min(xs), 5), round(min(ys), 5), round(max(xs), 5), round(max(ys), 5)] if xs else None,
            "features": len(d.get("features", [])), "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "license": meta.get("license", "unknown"),
            "meta": {k: meta[k] for k in ("name", "group", "color", "source", "url", "description", "category", "type") if k in meta}}))
import datetime
out = {"version": sys.argv[2] if len(sys.argv) > 2 else datetime.date.today().isoformat(), "files": dict(items)}
with open(os.path.join(ROOT, "manifest.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
print(len(items), "files")
