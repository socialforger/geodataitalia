#!/usr/bin/env python3
"""Build lazy-loading territory indexes (index.json) for the drill-down navigator.

Usage: python3 make_territori.py <repo_root>
Reads layers/amministrativi/italia/regioni/** and writes index.json files:
  regioni/index.json                         -> regions
  regioni/<reg>/province/index.json          -> provinces of the region
  .../province/<sigla>/comuni/index.json     -> comuni of the province
  .../comuni/<comune>/index.json             -> sub-areas groups (municipi, quartieri, ...)
Each index may carry "layer" {file,bbox,features}: the whole list as one layer.
Each node: {name, code, level, bbox, geometry:{file,key,value}, children?}
`file`/`children` are paths relative to the repo root (use with the raw base URL).
"""
import json, os, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
BASE = os.path.join(ROOT, "layers", "amministrativi", "italia", "regioni")

# sub-area layers inside a comune folder: folder -> (name key, code key, label)
SUBAREAS = {
    "municipi": ("name", "municipio", "Municipi"),
    "quartieri": ("denominazione", "codice", "Quartieri"),
    "zone-urbanistiche": ("nome", "cod", "Zone urbanistiche"),
}
# layers whose items are bucketed by municipio (property holding the number)
GROUP_BY = {"quartieri": "municipio_num_arabo", "zone-urbanistiche": "municipio"}
ROMAN = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV", "XV"]

def bucketize(file, level, name_k, code_k, group_k):
    """Group the items of a layer by municipio -> list of bucket nodes with nested nodes."""
    nodes = nodes_from(file, level, name_k, code_k)
    num = {}
    for ft in load(file)["features"]:
        num[ft["properties"].get(code_k)] = ft["properties"].get(group_k)
    buckets = {}
    for n in nodes:
        buckets.setdefault(num.get(n["code"]), []).append(n)
    out = []
    for k in sorted(buckets, key=lambda x: (x is None, x)):
        items = buckets[k]
        bb = [min(i["bbox"][0] for i in items), min(i["bbox"][1] for i in items),
              max(i["bbox"][2] for i in items), max(i["bbox"][3] for i in items)]
        label = "Municipio Roma " + ROMAN[k] if isinstance(k, int) and 0 < k < len(ROMAN) else "Altro"
        out.append({"name": label, "code": k, "level": "municipio", "bbox": bb, "nodes": items})
    return out

def rel(p): return os.path.relpath(p, ROOT).replace(os.sep, "/")

def bbox(geom):
    xs, ys = [], []
    def walk(c):
        if c and isinstance(c[0], (int, float)): xs.append(c[0]); ys.append(c[1])
        else:
            for i in c: walk(i)
    walk(geom["coordinates"])
    return [round(min(xs), 5), round(min(ys), 5), round(max(xs), 5), round(max(ys), 5)]

def layer_of(file):
    d = load(file); b = [bbox(f["geometry"]) for f in d["features"]]
    return {"file": rel(file), "bbox": [min(x[0] for x in b), min(x[1] for x in b), max(x[2] for x in b), max(x[3] for x in b)],
            "features": len(b)}

def load(p):
    with open(p, encoding="utf-8") as f: return json.load(f)

def write(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    print("wrote", rel(path), len(obj.get("nodes", obj.get("groups", []))))

def nodes_from(file, level, name_k, code_k, key=None, sort=True):
    out = []
    for ft in load(file)["features"]:
        p = ft["properties"]; code = p.get(code_k)
        out.append({"name": str(p.get(name_k, code)), "code": code, "level": level,
                    "bbox": bbox(ft["geometry"]),
                    "geometry": {"file": rel(file), "key": key or code_k, "value": code}})
    if sort: out.sort(key=lambda n: n["name"].lower())
    elif out and isinstance(out[0]["code"], int): out.sort(key=lambda n: n["code"])
    return out

def main():
    # regions
    reg_nodes = []
    for reg in sorted(os.listdir(BASE)):
        rdir = os.path.join(BASE, reg)
        rfile = os.path.join(rdir, reg + ".geojson")
        if not os.path.isfile(rfile): continue
        n = nodes_from(rfile, "regione", "reg_name", "reg_istat_code")[0]
        pdir = os.path.join(rdir, "province")
        n["children"] = rel(os.path.join(pdir, "index.json"))
        reg_nodes.append(n)
        # provinces
        prov_nodes = []
        pfile = os.path.join(pdir, "province.geojson")
        for pn in nodes_from(pfile, "provincia", "prov_name", "prov_acr"):
            sigla = pn["code"].lower()
            sdir = os.path.join(pdir, sigla)
            cfile = os.path.join(sdir, "comuni", "comuni.geojson")
            if os.path.isfile(cfile):
                pn["children"] = rel(os.path.join(sdir, "comuni", "index.json"))
                # comuni
                com_nodes = nodes_from(cfile, "comune", "name", "com_catasto_code")
                for cn in com_nodes:
                    cdir = os.path.join(sdir, "comuni", cn["name"].lower().replace(" ", "-").replace("'", ""))
                    # sub-area folder named after the comune slug (e.g. roma)
                    if os.path.isdir(cdir):
                        groups = []
                        for sub, (nk, ck, label) in SUBAREAS.items():
                            sf = os.path.join(cdir, sub, sub + ".geojson")
                            if os.path.isfile(sf):
                                groups.append({"label": label, "level": sub, "layer": layer_of(sf),
                                    "nodes": (bucketize(sf, sub, nk, ck, GROUP_BY[sub]) if sub in GROUP_BY
                                              else nodes_from(sf, sub, nk, ck, sort=(sub != "municipi")))})
                        if groups:
                            write(os.path.join(cdir, "index.json"), {"groups": groups})
                            cn["children"] = rel(os.path.join(cdir, "index.json"))
                            own = os.path.join(cdir, os.path.basename(cdir) + ".geojson")
                            if os.path.isfile(own):
                                cn["geometry"] = {"file": rel(own), "key": "com_catasto_code", "value": cn["code"]}
                write(os.path.join(sdir, "comuni", "index.json"), {"layer": layer_of(cfile), "nodes": com_nodes})
            prov_nodes.append(pn)
        write(os.path.join(pdir, "index.json"), {"layer": layer_of(pfile), "nodes": prov_nodes})
    write(os.path.join(BASE, "index.json"), {"nodes": reg_nodes})

main()
