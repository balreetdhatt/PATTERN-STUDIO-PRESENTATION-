"""Validate every card in catalogue/cards against catalogue/schema.json and the
cross-references a schema cannot express (mappings name real fields and
parameters; printed_values name real parameters; defaults sit inside min/max).

    python catalogue/validate.py            # all cards
    python catalogue/validate.py cards/x.json

Exit 0 when every card passes, 1 otherwise. Writes catalogue/validate-report.md.
"""
import json, sys, os, glob, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA = os.path.join(HERE, 'schema.json')
CARDS = os.path.join(HERE, 'cards')

try:
    import jsonschema
except ImportError:
    jsonschema = None


def check(card, path):
    errs = []
    if jsonschema:
        v = jsonschema.Draft202012Validator(json.load(open(SCHEMA, encoding='utf-8')))
        for e in sorted(v.iter_errors(card), key=lambda e: list(e.path)):
            errs.append('schema: ' + '/'.join(str(p) for p in e.path) + ': ' + e.message)
    else:
        for k in ['id', 'version', 'name', 'taxonomy', 'host', 'unit', 'parameters', 'fields', 'mappings', 'fabrication', 'process', 'matrix', 'provenance']:
            if k not in card:
                errs.append('missing ' + k)
    base = os.path.splitext(os.path.basename(path))[0]
    if card.get('id') != base:
        errs.append('id %r does not match file name %r' % (card.get('id'), base))
    pkeys = {p['key'] for p in card.get('parameters', [])}
    fkeys = {f['key'] for f in card.get('fields', [])}
    for m in card.get('mappings', []):
        if m.get('field') not in fkeys:
            errs.append('mapping names unknown field %r' % m.get('field'))
        if m.get('parameter') not in pkeys:
            errs.append('mapping names unknown parameter %r' % m.get('parameter'))
    for p in card.get('parameters', []):
        d = p.get('default')
        if isinstance(d, (int, float)) and not isinstance(d, bool):
            if 'min' in p and d < p.get('min'):
                errs.append('parameter %s default %s below min %s' % (p['key'], d, p.get('min')))
            if 'max' in p and d > p.get('max'):
                errs.append('parameter %s default %s above max %s' % (p['key'], d, p.get('max')))
        if p.get('type') == 'enum' and not p.get('options'):
            errs.append('enum parameter %s has no options' % p['key'])
    for k in card.get('provenance', {}).get('printed_values', []):
        if k not in pkeys:
            errs.append('printed_values names unknown parameter %r' % k)
    for v in card.get('matrix', []):
        for k in v.get('changes', {}):
            if k not in pkeys:
                errs.append('matrix %r changes unknown parameter %r' % (v['name'], k))
    for f in card.get('provenance', {}).get('read_from', []):
        if not os.path.exists(os.path.join(HERE, 'sources', f)):
            errs.append('read_from file missing: sources/%s' % f)
    return errs


def main(argv):
    paths = argv or sorted(glob.glob(os.path.join(CARDS, '*.json')))
    rows, bad = [], 0
    for p in paths:
        try:
            card = json.load(open(p, encoding='utf-8'))
        except Exception as e:
            rows.append((os.path.basename(p), ['not JSON: %s' % e])); bad += 1; continue
        errs = check(card, p)
        if errs:
            bad += 1
        rows.append((os.path.basename(p), errs))
    lines = ['# Card validation', '', datetime.datetime.now().strftime('%Y-%m-%d %H:%M'),
             'jsonschema: ' + ('yes' if jsonschema else 'NOT INSTALLED, structural check only'), '',
             '| card | result |', '|---|---|']
    for name, errs in rows:
        lines.append('| %s | %s |' % (name, 'ok' if not errs else '<br>'.join(errs)))
    lines.append('')
    lines.append('%d cards, %d failed' % (len(rows), bad))
    open(os.path.join(HERE, 'validate-report.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    for name, errs in rows:
        print(name, 'ok' if not errs else '')
        for e in errs:
            print('   -', e)
    print('%d cards, %d failed' % (len(rows), bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
