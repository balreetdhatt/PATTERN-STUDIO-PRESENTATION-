# -*- coding: utf-8 -*-
"""Build the site a Pattern Studio bundle stands on: the lot, its building, the neighbours, the ground, the wall line and the paving
origin, from 5-data/site.json. One GhPython component (Rhino 7 IronPython 2.7 or Rhino 8 CPython 3).

Pattern Studio's Brick courses and Pavers bundles made on a site (since 4 Dec 2026, pass 315) carry 5-data/site.json in site metres
(x east, y north, the same origin and axes as place.txt and site-places.csv). This reader builds it in MILLIMETRES, the unit of the
other readers, so in one Rhino file in millimetres:
    WallPlane   -> Plane of bricks_from_csv.py: the skin lands on the building face with its air space (50 mm in the demo) between
    PavingPlane -> Plane of pavers_from_csv.py: the stones land on the ground surface where the tool drew them
Nothing is re-solved here: the tool chose every number, Rhino draws it.

INPUTS
    Path    [str]   the bundle folder, its 5-data folder, or the path of site.json (or the file's contents as one string)
    Margin  [float] ground beyond the lot on every side when the site has no levels, mm   default 20000
    Go      [bool]

OUTPUTS
    Building    the lot's own building, one closed extruded solid (Brep) at its height
    Neighbours  every other footprint the tool holds round the site, as lighter massing (closed solids at their heights)
    Lot         the property (lot) line(s), closed curves at the ground
    Ground      the ground the pavers sit on: a surface through the site's spot levels when it has any, else a plane at 0.00 over
                the lot and the margin
    WallLine    the wall line (the face of the building), end a to end b; x = 0 of the bricks CSV is end a
    WallPlane   origin at end a moved out by the air space, X toward b, Y up, its normal the way the face points
    PavingPlane the origin of the paving's CSV and DXF, world XY
    Trees       a circle per tree at its opening size (diameter), on the ground
    Heights     the height of each solid, mm (Building first, then the Neighbours)
    Notes       what the file says about where each thing comes from (measured, assumed, as drawn) and anything skipped

Written 4 Dec 2026 (pass 315). Never yet run in Rhino; its reading and lists are tested outside Rhino with a stub (qa/_work/sbx315).
"""
from __future__ import division
import json
import math
import os

try:
    import Rhino.Geometry as rg
except Exception:  # outside Rhino: the pure-Python parts still run
    rg = None


def d(v, fallback):
    return fallback if v is None else v


Path = globals().get('Path')
Margin = float(d(globals().get('Margin'), 20000.0))
Go = bool(d(globals().get('Go'), True))
K = 1000.0  # site metres to model millimetres


def read_site(src):
    """the site.json as a dict, from a folder, a file or the text itself; (None, why) when it cannot be read"""
    if not src:
        return None, 'nothing wired to Path'
    src = str(src).strip()
    text = None
    if src.startswith('{'):
        text = src
    else:
        cands = [src, os.path.join(src, 'site.json'), os.path.join(src, '5-data', 'site.json')]
        for c in cands:
            if os.path.isfile(c):
                f = open(c, 'rb')
                raw = f.read()
                f.close()
                try:
                    text = raw.decode('utf-8')
                except Exception:
                    text = raw.decode('latin-1')
                break
    if text is None:
        return None, 'no site.json at %s (it is in the bundle\'s 5-data folder)' % src
    try:
        return json.loads(text), ''
    except ValueError as e:
        return None, 'site.json could not be read: %s' % e


def ring_mm(pts):
    """[[x, y], ...] in site metres to [(x, y), ...] in mm, the closing point dropped when repeated"""
    out = [(float(p[0]) * K, float(p[1]) * K) for p in pts or []]
    if len(out) > 2 and abs(out[0][0] - out[-1][0]) < 1e-6 and abs(out[0][1] - out[-1][1]) < 1e-6:
        out = out[:-1]
    return out


def bbox(rings):
    xs = [p[0] for r in rings for p in r]
    ys = [p[1] for r in rings for p in r]
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def plan(D):
    """everything to build, as plain lists in mm: the pure-Python half of the reader"""
    P = {'notes': [], 'building': None, 'neighbours': [], 'lots': [], 'ground': None, 'wall': None, 'paving': [], 'trees': []}
    lot = D.get('lot') or {}
    P['lots'] = [ring_mm(r) for r in lot.get('outlines') or [] if len(r) > 2]
    P['notes'].append('Lot: %d outline(s), %s.' % (len(P['lots']), lot.get('source', 'source not given')))
    b = D.get('building')
    if b and b.get('footprint'):
        P['building'] = {'pts': ring_mm(b['footprint']), 'h': float(b.get('height_m') or 0) * K}
        P['notes'].append('Building on the lot: %d corners, %.1f m high (%s).' % (len(P['building']['pts']), float(b.get('height_m') or 0), b.get('height', 'height source not given')))
    else:
        P['notes'].append('No building on the lot in the file.')
    src = {}
    for n in D.get('neighbours') or []:
        if not n.get('footprint') or len(n['footprint']) < 3:
            continue
        P['neighbours'].append({'pts': ring_mm(n['footprint']), 'h': float(n.get('height_m') or 0) * K})
        k = n.get('height', '?')
        src[k] = src.get(k, 0) + 1
    P['notes'].append('Neighbours: %d footprints; heights: %s.' % (len(P['neighbours']), '; '.join('%d %s' % (v, k) for k, v in sorted(src.items()))))
    g = D.get('ground') or {}
    if g.get('kind') == 'spots' and g.get('spots'):
        P['ground'] = {'kind': 'spots', 'pts': [(float(s[0]) * K, float(s[1]) * K, float(s[2]) * K) for s in g['spots']]}
    else:
        rings = P['lots'] or ([P['building']['pts']] if P['building'] else [])
        bb = bbox(rings) or (-Margin, -Margin, Margin, Margin)
        lvl = float(g.get('level_m') or 0) * K
        P['ground'] = {'kind': 'flat', 'z': lvl, 'box': (bb[0] - Margin, bb[1] - Margin, bb[2] + Margin, bb[3] + Margin)}
    P['notes'].append('Ground: %s.' % g.get('note', 'not given'))
    w = D.get('wall')
    if w:
        a, bb2 = ring_mm([w['a']])[0], ring_mm([w['b']])[0]
        n = (float(w['face_normal'][0]), float(w['face_normal'][1]))
        air = float(w.get('air_space_mm') or 0)
        P['wall'] = {'a': a, 'b': bb2, 'n': n, 'air': air, 'origin': (a[0] + n[0] * air, a[1] + n[1] * air),
                     'x': ((bb2[0] - a[0]) / max(1e-9, math.hypot(bb2[0] - a[0], bb2[1] - a[1])), (bb2[1] - a[1]) / max(1e-9, math.hypot(bb2[0] - a[0], bb2[1] - a[1])))}
        P['notes'].append('Wall: %.2f m from a to b, faces %s, air space %.0f mm; x = 0 of the bricks CSV at a.' % (float(w.get('length_m') or 0), w.get('faces', '?'), air))
    for p in D.get('paving') or []:
        o = ring_mm([p['origin']])[0]
        P['paving'].append({'name': p.get('name', ''), 'origin': o})
        P['notes'].append('Paving "%s": its CSV origin at %.2f, %.2f m, x east, y north.' % (p.get('name', ''), o[0] / K, o[1] / K))
    for t in D.get('trees') or []:
        P['trees'].append({'label': t.get('label', ''), 'x': float(t['x']) * K, 'y': float(t['y']) * K, 'd': float(t.get('opening_mm') or 1000)})
    if P['trees']:
        P['notes'].append('Trees: %d, each a circle at its opening size.' % len(P['trees']))
    return P


def solid(pts, z0, h):
    """a closed extruded solid over a footprint, from z0 up h"""
    if len(pts) < 3 or h <= 0:
        return None
    pl = [rg.Point3d(x, y, z0) for x, y in pts]
    pl.append(pl[0])
    crv = rg.Polyline(pl).ToNurbsCurve()
    srf = rg.Surface.CreateExtrusion(crv, rg.Vector3d(0, 0, h))
    return srf.ToBrep().CapPlanarHoles(0.01) if srf else None


def ground_surface(G):
    if G['kind'] == 'flat':
        x0, y0, x1, y1 = G['box']
        return rg.PlaneSurface(rg.Plane(rg.Point3d(0, 0, G['z']), rg.Vector3d.ZAxis), rg.Interval(x0, x1), rg.Interval(y0, y1)).ToBrep()
    pts = [rg.Point(rg.Point3d(x, y, z)) for x, y, z in G['pts']]
    try:
        n = max(2, int(math.sqrt(len(pts))))
        b = rg.Brep.CreatePatch(pts, n, n, 0.01)
        if b:
            return b
    except Exception:
        pass
    zs = [p[2] for p in G['pts']]
    xs = [p[0] for p in G['pts']]
    ys = [p[1] for p in G['pts']]
    z = sum(zs) / len(zs)
    return rg.PlaneSurface(rg.Plane(rg.Point3d(0, 0, z), rg.Vector3d.ZAxis), rg.Interval(min(xs), max(xs)), rg.Interval(min(ys), max(ys))).ToBrep()


Building, Neighbours, Lot, Ground, WallLine, WallPlane, PavingPlane, Trees, Heights = None, [], [], None, None, None, None, [], []
Notes = ''

if Go:
    D, why = read_site(Path)
    if D is None:
        Notes = why
    else:
        P = plan(D)
        notes = list(P['notes'])
        if rg is None:
            notes.append('Rhino is not loaded: nothing built.')
        else:
            z0 = P['ground']['z'] if P['ground']['kind'] == 'flat' else 0.0
            if P['building']:
                Building = solid(P['building']['pts'], z0, P['building']['h'])
                Heights.append(P['building']['h'])
            skipped = 0
            for n in P['neighbours']:
                s = solid(n['pts'], z0, n['h'])
                if s is None:
                    skipped += 1
                    continue
                Neighbours.append(s)
                Heights.append(n['h'])
            if skipped:
                notes.append('%d neighbours had no height and were left out.' % skipped)
            for r in P['lots']:
                pl = [rg.Point3d(x, y, z0) for x, y in r]
                pl.append(pl[0])
                Lot.append(rg.Polyline(pl).ToNurbsCurve())
            Ground = ground_surface(P['ground'])
            w = P['wall']
            if w:
                WallLine = rg.LineCurve(rg.Point3d(w['a'][0], w['a'][1], z0), rg.Point3d(w['b'][0], w['b'][1], z0))
                WallPlane = rg.Plane(rg.Point3d(w['origin'][0], w['origin'][1], z0), rg.Vector3d(w['x'][0], w['x'][1], 0), rg.Vector3d.ZAxis)
                if WallPlane.ZAxis * rg.Vector3d(w['n'][0], w['n'][1], 0) < 0:
                    notes.append('Warning: the wall plane\'s normal does not point the way the face does; check the file.')
            if P['paving']:
                o = P['paving'][0]['origin']
                PavingPlane = rg.Plane(rg.Point3d(o[0], o[1], z0), rg.Vector3d.XAxis, rg.Vector3d.YAxis)
            for t in P['trees']:
                Trees.append(rg.Circle(rg.Plane(rg.Point3d(t['x'], t['y'], z0), rg.Vector3d.ZAxis), t['d'] / 2.0).ToNurbsCurve())
        Notes = '\n'.join(notes)
