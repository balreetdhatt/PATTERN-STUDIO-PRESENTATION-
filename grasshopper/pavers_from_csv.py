# -*- coding: utf-8 -*-
"""Build a paver field from the placement list the web tool exported. One GhPython component.

Pattern Studio's Pavers bundle contains <name>-pavers.csv, one row per paver:

    paver,type,colour,cut,x_mm,y_mm,area_mm2,height_mm,outline,name,...,letter,joint_mm

`outline` is the paver's polygon as semicolon-separated "x y" pairs in mm (the plan, y up), `type` its type number,
`colour` its hex colour, `height_mm` its type's height and `name` its type's name when one was given (storage, fixed glass...). Nothing is re-solved: the browser chose every type,
Rhino builds the field. The same rows are the setting-out drawing and, summed by type, the order (-schedule.csv).
Since 4 Dec 2026 (pass 315) the file also carries `letter`, the type's letter on the paving plan P-01 (A, B, C .. by top size and
tone; `type` numbers the tones only), and `joint_mm`, the joint width. `outline` is the stone's cell (the centre lines of its joints),
so with Joint not wired the reader takes the joint from the file and offsets each outline inward by half of it: the stones come
out their true size. Files without these columns read as before.

INPUTS
    Csv    [str]   path to the -pavers.csv file, OR the file's contents as one string
    Joint  [float] joint width, mm: each outline is offset inward by half of it   default: joint_mm of the file, else 0
    Plane  [Plane] where the field's origin sits; default world XY (a paving on the ground)
    Upright [bool] stand the field up as a facade when no Plane is wired: x along world X, the tool's y up world Z,
                  heights toward -Y (out of the Front view), as Nested modules (Berlin Free University) are laid   default False
    Bake   [bool]  also add the stones to the Rhino document, each on a layer named by its type (PAVERS::A, PAVERS::B .. when
                   the file has the letter column, else PAVERS::TYPE_1 ..)   default False
    Go     [bool]

OUTPUTS
    Pavers   one closed solid per paver (Brep), extruded to its type's height
    Outlines the paver polygons (curves), for a setting-out drawing
    Types    type number per paver (by tone)
    Letters  P-01's letter per paver ('' when the file has none)
    Layers   the layer name per paver (as Bake uses them)
    Names    type name per paver ('' when none was given)
    Colours  colour per paver (System.Drawing.Color), for a Custom Preview
    Count    number of pavers
    Info     what was read, the joint used and where it came from, and any rows skipped

Never yet run in Rhino (30 Oct 2026); written to the conventions of ombrae_from_csv.py, which has run under Rhino 8 Python 3.
The joint and letter columns and Bake (4 Dec 2026) have not been run in Rhino either; their parsing is tested outside it.
"""
from __future__ import division
import os
import Rhino.Geometry as rg

try:
    import System.Drawing as sd
except Exception:  # outside Rhino
    sd = None


def d(v, fallback):
    return fallback if v is None else v


Csv   = globals().get('Csv')
JOINT_WIRED = globals().get('Joint') is not None
Joint = float(d(globals().get('Joint'), 0.0))
Bake = bool(d(globals().get('Bake'), False))
Plane = globals().get('Plane')
Upright = bool(d(globals().get('Upright'), False))
Go    = bool(d(globals().get('Go'), True))


def read_rows(src):
    if not src:
        return [], 'nothing wired to Csv'
    text = src
    if '\n' not in src and os.path.exists(src):
        f = open(src, 'r'); text = f.read(); f.close()
    lines = [ln.strip() for ln in text.replace('\r', '').split('\n') if ln.strip()]
    if not lines:
        return [], 'the file is empty'
    head = [h.strip().lower() for h in lines[0].split(',')]
    need = ['type', 'height_mm', 'outline']
    if not all(h in head for h in need):
        return [], ('the header is "%s"; this wants a Pattern Studio paver placement list with type, height_mm and outline' % lines[0][:70])
    ix = dict((h, head.index(h)) for h in head)
    rows, bad = [], 0
    for ln in lines[1:]:
        c = ln.split(',')
        if len(c) < len(head):
            bad += 1; continue
        try:
            pts = []
            for pair in c[ix['outline']].split(';'):
                xy = pair.strip().split(' ')
                if len(xy) >= 2:
                    pts.append((float(xy[0]), float(xy[1])))
            if len(pts) < 3:
                bad += 1; continue
            jt = None
            if 'joint_mm' in ix and c[ix['joint_mm']].strip():
                jt = float(c[ix['joint_mm']])
            rows.append({'type': int(float(c[ix['type']])), 'height': float(c[ix['height_mm']]),
                         'colour': c[ix['colour']].strip() if 'colour' in ix else '#888888',
                         'name': c[ix['name']].strip() if 'name' in ix else '', 'pts': pts,
                         'letter': c[ix['letter']].strip() if 'letter' in ix else '', 'joint': jt})
        except ValueError:
            bad += 1
    note = ('%d rows could not be read and were skipped' % bad) if bad else ''
    return rows, note


def shrink(crv, plane, dist):
    """offset a closed planar curve inward by dist; returns the original if the offset fails"""
    if dist <= 0:
        return crv
    best, best_a = crv, None
    for sgn in (1, -1):
        try:
            res = crv.Offset(plane, sgn * dist, 0.01, rg.CurveOffsetCornerStyle.Sharp)
        except Exception:
            res = None
        if res and len(res) == 1 and res[0].IsClosed:
            amp = rg.AreaMassProperties.Compute(res[0])
            a = amp.Area if amp else None
            if a is not None and (best_a is None or a < best_a):
                best, best_a = res[0], a
    return best


def file_joint(rows):
    """the commonest joint_mm of the rows, or None when the file has no joint column"""
    js = [round(r['joint'], 2) for r in rows if r.get('joint') is not None]
    if not js:
        return None
    return max(set(js), key=js.count)


def layer_name(r):
    return 'PAVERS::' + (r['letter'] if r.get('letter') else 'TYPE_%d' % r['type'])


def bake(breps, rows):
    """add each stone to the active Rhino document on its type's layer; returns how many were added"""
    import Rhino
    import scriptcontext as sc
    old = sc.doc
    sc.doc = Rhino.RhinoDoc.ActiveDoc
    n = 0
    try:
        doc = sc.doc
        idx = {}
        parent = doc.Layers.FindByFullPath('PAVERS', -1)
        if parent < 0:
            lp = Rhino.DocObjects.Layer()
            lp.Name = 'PAVERS'
            parent = doc.Layers.Add(lp)
        for b, r in zip(breps, rows):
            nm = layer_name(r)
            if nm not in idx:
                i = doc.Layers.FindByFullPath(nm, -1)
                if i < 0:
                    ly = Rhino.DocObjects.Layer()
                    ly.Name = nm.split('::')[-1]
                    ly.ParentLayerId = doc.Layers[parent].Id
                    if sd is not None:
                        try:
                            ly.Color = sd.ColorTranslator.FromHtml(r['colour'])
                        except Exception:
                            pass
                    i = doc.Layers.Add(ly)
                idx[nm] = i
            at = Rhino.DocObjects.ObjectAttributes()
            at.LayerIndex = idx[nm]
            g = doc.Objects.AddBrep(b, at)
            if str(g) != '00000000-0000-0000-0000-000000000000':
                n += 1
        doc.Views.Redraw()
    finally:
        sc.doc = old
    return n


Pavers, Outlines, Types, Names, Colours, Letters, Layers = [], [], [], [], [], [], []
Count, Info = 0, ''

if Go:
    rows, note = read_rows(Csv)
    if not rows:
        Info = note or 'no rows'
    else:
        if Plane is not None:
            base = Plane
        elif Upright:
            base = rg.Plane(rg.Point3d.Origin, rg.Vector3d.XAxis, rg.Vector3d.ZAxis)  # normal -Y: depths come toward the Front view
        else:
            base = rg.Plane.WorldXY
        fj = file_joint(rows)
        if not JOINT_WIRED and fj is not None:
            Joint = fj
            jsay = 'joint %g mm from the file' % fj
        else:
            jsay = 'joint %g mm %s' % (Joint, 'as wired' if JOINT_WIRED else '(none in the file; default)')
        hs = set()
        built = []
        for r in rows:
            pts = [base.PointAt(x, y, 0) for x, y in r['pts']]
            pts.append(pts[0])
            crv = rg.Polyline(pts).ToNurbsCurve()
            crv = shrink(crv, base, Joint / 2.0)
            Outlines.append(crv)
            srf = rg.Surface.CreateExtrusion(crv, base.ZAxis * r['height'])
            brep = srf.ToBrep().CapPlanarHoles(0.01) if srf else None
            if brep:
                Pavers.append(brep)
                built.append(r)
            Types.append(r['type'])
            Letters.append(r.get('letter') or '')
            Layers.append(layer_name(r))
            Names.append(r['name'])
            hs.add(r['height'])
            if sd is not None:
                try:
                    Colours.append(sd.ColorTranslator.FromHtml(r['colour']))
                except Exception:
                    Colours.append(sd.Color.Gray)
        Count = len(Outlines)
        lets = sorted(set(l for l in Letters if l))
        Info = '%d pavers of %d types%s, heights %s mm, %s%s' % (Count, len(set(Types)), (' (P-01 letters %s)' % ','.join(lets)) if lets else '',
                                                              '/'.join(str(int(h)) for h in sorted(hs)), jsay, ('; ' + note) if note else '')
        if Bake and Pavers:
            try:
                Info += '; %d baked on layers %s' % (bake(Pavers, built), ', '.join(sorted(set(layer_name(r) for r in built))))
            except Exception as e:
                Info += '; baking failed: %s' % e
