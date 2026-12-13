#!/usr/bin/env python3
"""Writes region, province and municipality into every point of the data files, so that no map has to compute them.

For each point file under layers/ (GeoJSON Point/MultiPoint features, or CSV with lat/lng columns) the script finds the
municipality that contains the point and fills these properties, ONLY where they are empty:
  region, province (name), province_code (e.g. RM), municipality
The municipality borders are read from the layers/**/comuni/comuni.geojson files (one per province). Boundary files
(areas) and files in layers/territories or layers/amministrativi are never modified. Points outside every municipality
(sea, border) get the nearest municipality within about 3 km.
Sub-municipal areas are added too: every area file in layers/**/comuni/<comune>/<kind>/ (municipi, quartieri, zone-urbanistiche, ...)
becomes a field (municipio, quartiere, zona_urbanistica, or the folder name) holding the name of the area that contains the point;
the point is left empty for kinds that do not cover it. Points outside every area get nothing, and they are not reported.
Points outside every municipality the others are listed in scripts/territory_failed.txt.
Also writes counts.json: number of places per file, region, province and municipality, for the pages that show totals.
Usage: python3 scripts/add_territory.py        (needs: pip install shapely)
"""
import csv, io, json, os, sys
from shapely.geometry import shape, Point
from shapely.strtree import STRtree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAYERS = os.path.join(ROOT, 'layers')
FAILED = os.path.join(ROOT, 'scripts', 'territory_failed.txt')
COUNTS = os.path.join(ROOT, 'counts.json')
FIELDS = ['region', 'province', 'province_code', 'municipality']
TAXA = {'municipi': 'municipio', 'quartieri': 'quartiere', 'zone-urbanistiche': 'zona_urbanistica'}  # other folders: own name
NAMES = ('denominazione', 'nome', 'name', 'denom', 'label')
SKIP = ('/territories/', '/amministrativi/')
NEAR = 0.03  # degrees, about 3 km


def rel(p):
    return os.path.relpath(p, ROOT).replace(os.sep, '/')


def load_municipalities():
    geoms, info = [], []
    for d, _, files in os.walk(LAYERS):
        if os.path.basename(d) == 'comuni' and 'comuni.geojson' in files:
            data = json.load(open(os.path.join(d, 'comuni.geojson'), encoding='utf-8'))
            for f in data.get('features', []):
                p = f.get('properties') or {}
                if f.get('geometry'):
                    geoms.append(shape(f['geometry']))
                    info.append({'region': p.get('reg_name', ''), 'province': p.get('prov_name', ''),
                                 'province_code': p.get('prov_acr', ''), 'municipality': p.get('name', '')})
    return geoms, info, STRtree(geoms)


def load_taxa():
    """kind field -> (geometries, names, tree) for the areas under comuni/<comune>/<kind>/."""
    found = {}
    for d, _, files in os.walk(LAYERS):
        parts = rel(d).split('/')
        if 'comuni' not in parts or len(parts) - parts.index('comuni') != 3:
            continue  # only comuni/<comune>/<kind>
        kind = parts[-1]
        field = TAXA.get(kind, kind.replace('-', '_'))
        for f in files:
            if not f.lower().endswith('.geojson'):
                continue
            for ft in json.load(open(os.path.join(d, f), encoding='utf-8')).get('features', []):
                g = ft.get('geometry') or {}
                if g.get('type') not in ('Polygon', 'MultiPolygon'):
                    continue
                p = ft.get('properties') or {}
                name = next((str(p[k]) for k in NAMES if p.get(k) not in (None, '')), '')
                if name:
                    found.setdefault(field, ([], []))
                    found[field][0].append(shape(g))
                    found[field][1].append(name)
    return {k: (g, n, STRtree(g)) for k, (g, n) in found.items()}

def locate(lng, lat, geoms, info, tree):
    pt = Point(lng, lat)
    for i in tree.query(pt, predicate='intersects'):
        if geoms[i].intersects(pt):
            return info[i]
    near = tree.query(pt.buffer(NEAR))
    best = min(near, key=lambda i: geoms[i].distance(pt), default=None)
    return info[best] if best is not None and geoms[best].distance(pt) <= NEAR else None


def areas(lng, lat, taxa):
    pt, out = Point(lng, lat), {}
    for field, (geoms, names, tree) in taxa.items():
        for i in tree.query(pt, predicate='intersects'):
            if geoms[i].intersects(pt):
                out[field] = names[i]
                break
    return out


def fill_all(props, hit):
    changed = False
    for k in hit:
        if not str(props.get(k) or '').strip() and hit[k]:
            props[k] = hit[k]
            changed = True
    return changed


def fill(props, hit):
    changed = False
    for k in FIELDS:
        if not str(props.get(k) or '').strip() and hit.get(k):
            props[k] = hit[k]
            changed = True
    return changed


def count(counts, key, hit):
    c = counts.setdefault(key, {'total': 0, 'region': {}, 'province': {}, 'municipality': {}})
    c['total'] += 1
    for lvl, val in (('region', hit['region']), ('province', hit['province']),
                     ('municipality', hit['province_code'] + ' ' + hit['municipality'])):
        if val.strip():
            c[lvl][val] = c[lvl].get(val, 0) + 1


def do_geojson(path, ctx, counts, failed):
    data = json.load(open(path, encoding='utf-8'))
    feats = data.get('features', [])
    points = [f for f in feats if (f.get('geometry') or {}).get('type') in ('Point', 'MultiPoint')]
    if not points:
        return False
    changed = False
    for n, f in enumerate(feats, 1):
        g = f.get('geometry') or {}
        if g.get('type') not in ('Point', 'MultiPoint'):
            continue
        c = g['coordinates'] if g['type'] == 'Point' else g['coordinates'][0]
        hit = locate(c[0], c[1], *ctx[:3])
        props = f.setdefault('properties', {})
        if not hit:
            failed.append('%s feature %d: %s' % (rel(path), n, props.get('name', '')))
            continue
        hit = dict(hit, **areas(c[0], c[1], ctx[3]))
        changed |= fill_all(props, hit)
        count(counts, rel(path), {k: str(props.get(k) or hit.get(k, '')) for k in FIELDS})
    if changed:
        json.dump(data, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    return changed


def do_csv(path, ctx, counts, failed):
    raw = open(path, 'rb').read().decode('utf-8-sig')
    delim = max(',;\t', key=lambda d: raw.split('\n', 1)[0].count(d))
    rows = list(csv.reader(io.StringIO(raw), delimiter=delim))
    if not rows:
        return False
    head = [h.strip() for h in rows[0]]
    low = [h.lower() for h in head]
    def idx(names):
        return next((low.index(x) for x in names if x in low), None)
    la, ln = idx(('lat', 'latitude', 'latitudine')), idx(('lng', 'lon', 'long', 'longitude', 'longitudine'))
    if la is None or ln is None:
        return False
    extra = sorted(ctx[3])
    for k in FIELDS + extra:
        if k not in head:
            head.append(k)
    pos = {k: head.index(k) for k in FIELDS + extra}
    changed = len(head) != len(rows[0])
    for n, row in enumerate(rows[1:], start=2):
        row += [''] * (len(head) - len(row))
        try:
            lat, lng = float(row[la].replace(',', '.')), float(row[ln].replace(',', '.'))
        except ValueError:
            continue
        hit = locate(lng, lat, *ctx[:3])
        if not hit:
            failed.append('%s line %d' % (rel(path), n))
            continue
        hit = dict(hit, **areas(lng, lat, ctx[3]))
        for k in hit:
            if not row[pos[k]].strip() and hit[k]:
                row[pos[k]] = hit[k]
                changed = True
        count(counts, rel(path), {k: row[pos[k]] or hit.get(k, '') for k in FIELDS})
    rows[0] = head
    if changed:
        out = io.StringIO()
        csv.writer(out, delimiter=delim, lineterminator='\n').writerows(rows)
        open(path, 'w', encoding='utf-8', newline='').write(out.getvalue())
    return changed


def main():
    geoms, info, tree = load_municipalities()
    if not geoms:
        sys.exit('no layers/**/comuni/comuni.geojson found')
    taxa = load_taxa()
    print('areas:', {k: len(v[1]) for k, v in taxa.items()})
    ctx = (geoms, info, tree, taxa)
    counts, failed, changed = {}, [], 0
    for d, _, files in os.walk(LAYERS):
        if any(s in rel(d) + '/' for s in SKIP):
            continue
        for f in sorted(files):
            p = os.path.join(d, f)
            low = f.lower()
            if low.endswith('.geojson'):
                ok = do_geojson(p, ctx, counts, failed)
            elif low.endswith('.csv'):
                ok = do_csv(p, ctx, counts, failed)
            else:
                continue
            changed += bool(ok)
            print(('updated ' if ok else 'ok      ') + rel(p))
    json.dump(counts, open(COUNTS, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, sort_keys=True)
    if failed:
        open(FAILED, 'w').write('\n'.join(failed) + '\n')
    elif os.path.exists(FAILED):
        os.remove(FAILED)
    print('files changed:', changed, '| points without municipality:', len(failed))


if __name__ == '__main__':
    main()
