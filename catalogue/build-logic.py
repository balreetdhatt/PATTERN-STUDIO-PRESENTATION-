# -*- coding: utf-8 -*-
"""The logic library: the 45 cards generalised into the categories a user designs with.

    python catalogue/build-logic.py            writes catalogue/logic.json and prints what it holds
    python catalogue/build-logic.py --check    exits 1 if logic.json is stale

A card describes one building. The library forgets the building and keeps the rules: which hosts carry which
panelisations, which units go on which panelisation, which fields drive which parameters over which domains, what each
fabrication method constrains, and how a design changes when one thing changes (the matrix). Every entry carries the
ids of the cards it was learned from, so the tool can credit the source without ever loading the building.

The library is a query over the cards, not a hand-written list: a new card extends it with no new code.
"""
import collections, glob, io, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'logic.json')


def load_cards():
    cards = []
    for p in sorted(glob.glob(os.path.join(HERE, 'cards', '*.json'))):
        with io.open(p, encoding='utf-8') as f:
            cards.append(json.load(f))
    return cards


def group(items, key):
    """items -> {key: [items]} keeping order of first appearance"""
    out = collections.OrderedDict()
    for it in items:
        out.setdefault(key(it), []).append(it)
    return out


def learned(ids):
    return sorted(set(i for i in ids if i))


def build(cards):
    # ---- hosts: surface kinds, with the panelisations and units the cards put on them
    hosts = collections.OrderedDict()
    for c in cards:
        h = c['host']
        s = h.get('surface') or 'plane'
        e = hosts.setdefault(s, {'kind': s, 'panelisations': collections.Counter(), 'units': collections.Counter(), 'extents': [], 'from': []})
        e['panelisations'][h.get('panelisation') or 'none'] += 1
        e['units'][c['unit'].get('kind') or 'other'] += 1
        if h.get('extent'):
            e['extents'].append(h['extent'])
        e['from'].append(c['id'])
    for e in hosts.values():
        e['panelisations'] = [{'kind': k, 'count': n} for k, n in e['panelisations'].most_common()]
        e['units'] = [{'kind': k, 'count': n} for k, n in e['units'].most_common()]
        e['extents'] = e['extents'][:4]
        e['from'] = learned(e['from'])

    # ---- panelisations: how a host is divided, with the hosts and units seen with each
    pans = collections.OrderedDict()
    for c in cards:
        p = c['host'].get('panelisation') or 'none'
        e = pans.setdefault(p, {'kind': p, 'hosts': collections.Counter(), 'units': collections.Counter(), 'how': [], 'from': []})
        e['hosts'][c['host'].get('surface') or 'plane'] += 1
        e['units'][c['unit'].get('kind') or 'other'] += 1
        if c['host'].get('panels'):
            e['how'].append(c['host']['panels'])
        e['from'].append(c['id'])
    for e in pans.values():
        e['hosts'] = [{'kind': k, 'count': n} for k, n in e['hosts'].most_common()]
        e['units'] = [{'kind': k, 'count': n} for k, n in e['units'].most_common()]
        e['how'] = e['how'][:3]
        e['from'] = learned(e['from'])

    # ---- units: the module, its dimensions as seen, its materials, the generator that draws it, its parameters
    units = collections.OrderedDict()
    for c in cards:
        u = c['unit']
        k = u.get('kind') or 'other'
        e = units.setdefault(k, {'kind': k, 'dims': [], 'materials': [], 'generators': collections.Counter(), 'parameters': collections.OrderedDict(), 'from': []})
        if u.get('dims'):
            e['dims'].append({kk: v for kk, v in u['dims'].items() if kk != 'note'})
        if u.get('material'):
            e['materials'].append(u['material'])
        gen = (u.get('generator') or '').split('(')[0].strip()
        if gen:
            e['generators'][gen] += 1
        for prm in c.get('parameters', []):
            q = e['parameters'].setdefault(prm['key'], {'key': prm['key'], 'label': prm.get('label', prm['key']), 'type': prm.get('type'), 'unit': prm.get('unit'), 'defaults': [], 'min': None, 'max': None, 'from': []})
            if 'default' in prm:
                q['defaults'].append(prm['default'])
            if prm.get('min') is not None:
                q['min'] = prm['min'] if q['min'] is None else min(q['min'], prm['min'])
            if prm.get('max') is not None:
                q['max'] = prm['max'] if q['max'] is None else max(q['max'], prm['max'])
            q['from'].append(c['id'])
        e['from'].append(c['id'])
    for e in units.values():
        e['dims'] = e['dims'][:4]
        e['materials'] = e['materials'][:4]
        e['generators'] = [g for g, n in e['generators'].most_common()]
        for q in e['parameters'].values():
            q['from'] = learned(q['from'])
            nums = [d for d in q['defaults'] if isinstance(d, (int, float))]
            q['default'] = sorted(nums)[len(nums) // 2] if nums else (q['defaults'][0] if q['defaults'] else None)
            del q['defaults']
        e['parameters'] = list(e['parameters'].values())
        e['from'] = learned(e['from'])

    # ---- fields: what drives a design, with the parameters each field was seen driving
    fields = collections.OrderedDict()
    for c in cards:
        for f in c.get('fields', []):
            k = f.get('kind') or 'constant'
            e = fields.setdefault(k, {'kind': k, 'params': [], 'drives': collections.Counter(), 'notes': [], 'from': []})
            if f.get('params'):
                e['params'].append(f['params'])
            if f.get('note'):
                e['notes'].append(f['note'])
            for m in c.get('mappings', []):
                if m.get('field') == f.get('key'):
                    e['drives'][m.get('parameter')] += 1
            e['from'].append(c['id'])
    for e in fields.values():
        e['params'] = e['params'][:3]
        e['notes'] = e['notes'][:3]
        e['drives'] = [{'parameter': k, 'count': n} for k, n in e['drives'].most_common()]
        e['from'] = learned(e['from'])

    # ---- mappings: field kind -> parameter, with the domains and remaps seen, and what the card said it does
    maps = collections.OrderedDict()
    for c in cards:
        fk = {f['key']: f.get('kind') for f in c.get('fields', [])}
        for m in c.get('mappings', []):
            key = (fk.get(m.get('field'), m.get('field')), m.get('parameter'))
            e = maps.setdefault(key, {'field': key[0], 'parameter': key[1], 'domains': [], 'remaps': collections.Counter(), 'effects': [], 'unit': units.get(c['unit'].get('kind'), {}).get('kind'), 'from': []})
            if m.get('domain'):
                e['domains'].append(m['domain'])
            e['remaps'][m.get('remap') or 'linear'] += 1
            if m.get('note'):
                e['effects'].append(m['note'])
            e['from'].append(c['id'])
    mappings = []
    for e in maps.values():
        e['domains'] = e['domains'][:3]
        e['remaps'] = [r for r, n in e['remaps'].most_common()]
        e['effects'] = e['effects'][:3]
        e['from'] = learned(e['from'])
        mappings.append(e)

    # ---- fabrication: each method with the constraints the cards state (rule, key, value, why) and the outputs it wants
    fabs = collections.OrderedDict()
    for c in cards:
        fb = c.get('fabrication', {})
        k = fb.get('method') or 'none-yet'
        e = fabs.setdefault(k, {'method': k, 'constraints': [], 'outputs': collections.Counter(), 'units': collections.Counter(), 'from': []})
        for r in fb.get('constraints', []):
            e['constraints'].append({'rule': r.get('rule'), 'key': r.get('key'), 'value': r.get('value'), 'unit': r.get('unit'), 'why': r.get('why'), 'enforced': bool(r.get('enforced')), 'from': c['id']})
        for o in fb.get('outputs', []):
            e['outputs'][o] += 1
        e['units'][c['unit'].get('kind') or 'other'] += 1
        e['from'].append(c['id'])
    for e in fabs.values():
        e['outputs'] = [o for o, n in e['outputs'].most_common()]
        e['units'] = [u for u, n in e['units'].most_common()]
        e['from'] = learned(e['from'])

    # ---- variants: the generation matrix, generalised: which parameter changed and what the card said happens
    variants = []
    for c in cards:
        for row in c.get('matrix', []):
            ch = row.get('changes') or {}
            if not ch:
                continue
            variants.append({'changes': ch, 'effect': row.get('effect', ''), 'name': row.get('name', ''), 'unit': c['unit'].get('kind'), 'from': c['id']})

    # ---- compatibilities: pairs the cards show working together (host x panelisation, panelisation x unit, unit x field, unit x fabrication)
    pairs = collections.Counter()
    for c in cards:
        s = c['host'].get('surface') or 'plane'; p = c['host'].get('panelisation') or 'none'; u = c['unit'].get('kind') or 'other'
        pairs[('host', s, 'panelisation', p)] += 1
        pairs[('panelisation', p, 'unit', u)] += 1
        for f in c.get('fields', []):
            pairs[('unit', u, 'field', f.get('kind') or 'constant')] += 1
        pairs[('unit', u, 'fabrication', c.get('fabrication', {}).get('method') or 'none-yet')] += 1
    compat = [{'a': k[0], 'aKind': k[1], 'b': k[2], 'bKind': k[3], 'count': n} for k, n in sorted(pairs.items(), key=lambda kv: -kv[1])]

    # ---- categories: what the user picks from in Step 3. Each is a taxonomy value with the cards' rules under it
    cats = collections.OrderedDict()
    for c in cards:
        t = c.get('taxonomy')
        names = t if isinstance(t, list) else [t]
        for n in names:
            n = n or 'uncategorised'
            e = cats.setdefault(n, {'name': n, 'units': collections.Counter(), 'fields': collections.Counter(), 'hosts': collections.Counter(), 'fabrication': collections.Counter(), 'summaries': [], 'from': []})
            e['units'][c['unit'].get('kind') or 'other'] += 1
            for f in c.get('fields', []):
                e['fields'][f.get('kind') or 'constant'] += 1
            e['hosts'][c['host'].get('surface') or 'plane'] += 1
            e['fabrication'][c.get('fabrication', {}).get('method') or 'none-yet'] += 1
            if c.get('summary'):
                e['summaries'].append(c['summary'])
            e['from'].append(c['id'])
    for e in cats.values():
        for k in ('units', 'fields', 'hosts', 'fabrication'):
            e[k] = [x for x, n in e[k].most_common()]
        e['summaries'] = e['summaries'][:2]
        e['from'] = learned(e['from'])

    # ---- the logic itself: one principle per card, the building forgotten. What is kept is the chain a designer can reuse:
    #      a host divided a certain way, a unit placed on it, a field read into one or more of its parameters, held by
    #      fabrication limits; the process as steps; the matrix as what-happens-when. This is the synthesis the tool designs from.
    principles = []
    for c in cards:
        fk = {f['key']: f.get('kind') for f in c.get('fields', [])}
        chain = []
        for m in c.get('mappings', []):
            chain.append({'field': fk.get(m.get('field'), m.get('field')), 'parameter': m.get('parameter'), 'domain': m.get('domain'), 'remap': m.get('remap') or 'linear', 'what': m.get('note', '')})
        limits = [{'rule': r.get('rule'), 'key': r.get('key'), 'value': r.get('value'), 'unit': r.get('unit'), 'why': r.get('why')} for r in c.get('fabrication', {}).get('constraints', [])]
        whens = [{'change': row.get('changes'), 'then': row.get('effect', '')} for row in c.get('matrix', []) if row.get('changes')]
        t = c.get('taxonomy')
        principles.append(collections.OrderedDict([
            ('id', c['id']),
            ('category', t if isinstance(t, str) else (t[0] if t else 'uncategorised')),
            ('host', {'surface': c['host'].get('surface'), 'panelisation': c['host'].get('panelisation'), 'how': c['host'].get('panels', '')}),
            ('unit', {'kind': c['unit'].get('kind'), 'what': (c['unit'].get('generator') or '').split(':', 1)[-1].strip(), 'dims': {k: v for k, v in (c['unit'].get('dims') or {}).items() if k != 'note'}}),
            ('drives', chain),
            ('limits', limits),
            ('steps', c.get('process', [])),
            ('when', whens),
            ('status', (c.get('pattern_studio') or {}).get('status', '')),
            ('credit', c['name']),
        ]))

    # ---- rules: the chains and limits as single reusable sentences, grouped so Step 3 can list them under a category
    rules = []
    for pr in principles:
        for d in pr['drives']:
            rules.append({'kind': 'drive', 'category': pr['category'], 'unit': pr['unit']['kind'], 'field': d['field'], 'parameter': d['parameter'],
                          'text': '%s drives %s of the %s%s' % (d['field'], d['parameter'], pr['unit']['kind'], (': ' + d['what']) if d['what'] else ''), 'from': pr['id']})
        for l in pr['limits']:
            rules.append({'kind': 'limit', 'category': pr['category'], 'unit': pr['unit']['kind'], 'key': l.get('key'), 'value': l.get('value'), 'valueUnit': l.get('unit'),
                          'text': (l.get('rule') or '') + ((' (' + l['why'] + ')') if l.get('why') else ''), 'from': pr['id']})
        for w in pr['when']:
            rules.append({'kind': 'when', 'category': pr['category'], 'unit': pr['unit']['kind'], 'change': w['change'],
                          'text': 'change %s: %s' % (', '.join('%s to %s' % (k, v) for k, v in w['change'].items()), w['then']), 'from': pr['id']})

    credits = {c['id']: {'name': c['name'], 'source': c.get('provenance', {}).get('source', ''), 'confidence': c.get('provenance', {}).get('confidence', '')} for c in cards}
    return collections.OrderedDict([
        ('version', '1.0'), ('cards', len(cards)),
        ('hosts', list(hosts.values())), ('panelisations', list(pans.values())), ('units', list(units.values())),
        ('fields', list(fields.values())), ('mappings', mappings), ('fabrication', list(fabs.values())),
        ('variants', variants), ('compat', compat), ('categories', list(cats.values())), ('principles', principles), ('rules', rules), ('credits', credits)])


def main(argv):
    lib = build(load_cards())
    text = json.dumps(lib, ensure_ascii=False, indent=1)
    if '--check' in argv:
        old = io.open(OUT, encoding='utf-8').read() if os.path.exists(OUT) else ''
        print('logic.json is current' if old == text else 'logic.json is stale: run build-logic.py')
        return 0 if old == text else 1
    io.open(OUT, 'w', encoding='utf-8', newline='').write(text)
    print('logic.json: %d cards -> %d hosts, %d panelisations, %d units, %d fields, %d mappings, %d fabrication methods, %d variants, %d compatible pairs, %d categories; %d KB'
          % (lib['cards'], len(lib['hosts']), len(lib['panelisations']), len(lib['units']), len(lib['fields']), len(lib['mappings']), len(lib['fabrication']), len(lib['variants']), len(lib['compat']), len(lib['categories']), len(text) // 1000))
    print('%d principles, %d rules (%d drives, %d limits, %d whens)' % (len(lib['principles']), len(lib['rules']), sum(1 for r in lib['rules'] if r['kind']=='drive'), sum(1 for r in lib['rules'] if r['kind']=='limit'), sum(1 for r in lib['rules'] if r['kind']=='when')))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
