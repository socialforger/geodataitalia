#!/usr/bin/env python3
"""Geocode every CSV under layers/ that has an 'Indirizzo' column and no
coordinates, and write a GeoJSON next to it (same name, .geojson).

Uses OpenStreetMap Nominatim (1 request/second, as per its usage policy).
Results are cached in scripts/geocode_cache.json so each address is looked
up only once. Rows that cannot be geocoded are listed in <name>.missing.txt.

Usage: python3 scripts/geocode_csv.py [repo_root]
"""
import csv, json, re, sys, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
CACHE_FILE = ROOT / "scripts" / "geocode_cache.json"
UA = "geodataitalia-geocoder/1.0 (https://github.com/socialforger/geodataitalia)"
URL = "https://nominatim.openstreetmap.org/search?"
VIEWBOX = "12.2,42.05,12.9,41.65"  # Rome area (lon/lat), results are bounded to it

cache = json.loads(CACHE_FILE.read_text("utf-8")) if CACHE_FILE.exists() else {}
last = [0.0]


def clean(addr):
    a = re.sub(r"\(.*?\)", "", addr)                     # remove "(prima in ...)"
    a = re.sub(r"\b(v\.le|v\.)\s*", lambda m: "viale " if m.group(1) == "v.le" else "via ", a, flags=re.I)
    a = re.sub(r"\bp\.?zza\b|\bp\.za\b", "piazza", a, flags=re.I)
    a = re.sub(r"\bS\.\s*", "San ", a)
    a = a.split("/")[0] if re.search(r"\d+\s*/\s*\d+", a) else a  # 12/18 -> 12
    return re.sub(r"\s+", " ", a).strip(" ,")


def query(q):
    if q in cache:
        return cache[q]
    wait = 1.1 - (time.time() - last[0])
    if wait > 0:
        time.sleep(wait)
    params = {"q": q, "format": "jsonv2", "limit": 1, "countrycodes": "it",
              "viewbox": VIEWBOX, "bounded": 1}
    req = urllib.request.Request(URL + urllib.parse.urlencode(params), headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.load(r)
    except Exception as e:
        print("  request failed:", q, e)
        return None  # not cached: retry next run
    last[0] = time.time()
    res = [float(data[0]["lon"]), float(data[0]["lat"])] if data else []
    cache[q] = res
    return res


def locate(addr, comune):
    a = clean(addr)
    if not a:
        return None, ""
    place = comune or "Roma"
    tries = [f"{a}, {place}, Italia"]
    nocivic = re.sub(r"\s+\d+\s*[a-zA-Z]?$", "", a)
    if nocivic != a:
        tries.append(f"{nocivic}, {place}, Italia")      # fall back to the street
    for i, q in enumerate(tries):
        r = query(q)
        if r:
            return r, "address" if i == 0 else "street"
    return None, ""


def process(csv_path):
    with open(csv_path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows or "Indirizzo" not in rows[0] or "Latitudine" in rows[0]:
        return
    feats, missing = [], []
    for r in rows:
        pt, prec = locate(r["Indirizzo"], r.get("Comune", ""))
        if not pt:
            missing.append(f'{r.get("ID","")} {r.get("Nome Occupazione") or r.get("Nome","")} | {r["Indirizzo"]}')
            continue
        props = {k: v for k, v in r.items() if v}
        props["precisione"] = prec
        feats.append({"type": "Feature", "properties": props,
                      "geometry": {"type": "Point", "coordinates": pt}})
    out = csv_path.with_suffix(".geojson")
    out.write_text(json.dumps({"type": "FeatureCollection", "features": feats},
                              ensure_ascii=False, indent=1), "utf-8")
    miss = csv_path.with_suffix(".missing.txt")
    if missing:
        miss.write_text("\n".join(missing) + "\n", "utf-8")
    elif miss.exists():
        miss.unlink()
    print(f"{csv_path.relative_to(ROOT)}: {len(feats)} geocoded, {len(missing)} missing")


for p in sorted((ROOT / "layers").rglob("*.csv")):
    process(p)
CACHE_FILE.parent.mkdir(exist_ok=True)
CACHE_FILE.write_text(json.dumps(cache, ensure_ascii=False, indent=0), "utf-8")
