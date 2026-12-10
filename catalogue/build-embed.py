"""Embed the catalogue cards in pattern-studio.html.

The tool is a single file with no fetch (file:// has none), so the cards travel inside it as
`const CATALOGUE=[...]` between the markers /*CATALOGUE-BEGIN*/ and /*CATALOGUE-END*/. Run this
after any card or recipe changes:

    python catalogue/build-embed.py            # rewrite the block in pattern-studio.html
    python catalogue/build-embed.py --check    # exit 1 if the embedded block is stale

Each card is compacted (no process prose beyond the first line of each step, numbers as
numbers) and joined with its recipe from recipes.json.
"""
import json, os, sys, glob, re

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(os.path.dirname(HERE), 'pattern-studio.html')
BEGIN, END = '/*CATALOGUE-BEGIN*/', '/*CATALOGUE-END*/'
LB, LE = '/*LOGIC-BEGIN*/', '/*LOGIC-END*/'   # the logic library (catalogue/logic.json, from build-logic.py)
GB, GE = '/*GH-BEGIN*/', '/*GH-END*/'   # the GhPython readers in grasshopper/, carried in the bundle



def compact(card, recipe):
    p = card.get('project', {})
    return {
        'id': card['id'], 'name': card['name'], 'summary': card.get('summary', ''),
        'taxonomy': card['taxonomy'],
        'project': {k: p[k] for k in ('title', 'designers', 'built', 'place', 'status') if k in p},
        'host': {'surface': card['host']['surface'], 'panelisation': card['host']['panelisation'], 'extent': card['host'].get('extent', {})},
        'unit': {'kind': card['unit']['kind'], 'generator': card['unit']['generator'], 'dims': card['unit'].get('dims', {}), 'material': card['unit'].get('material', '')},
        'parameters': [{k: q[k] for k in ('key', 'label', 'type', 'unit', 'default', 'min', 'max', 'options', 'note') if k in q} for q in card['parameters']],
        'fields': [{'key': f['key'], 'kind': f['kind'], 'note': f.get('note', '')} for f in card['fields']],
        'mappings': [{k: m[k] for k in ('field', 'parameter', 'domain', 'remap', 'note') if k in m} for m in card['mappings']],
        'fabrication': {'method': card['fabrication']['method'],
                        'constraints': [{k: c[k] for k in ('rule', 'value', 'unit', 'why', 'enforced') if k in c} for c in card['fabrication']['constraints']],
                        'outputs': card['fabrication']['outputs']},
        'process': card['process'],
        'matrix': [{'name': v['name'], 'changes': v['changes'], 'effect': v.get('effect', '')} for v in card['matrix']],
        'status': card.get('pattern_studio', {}).get('status', 'planned'),
        'mode': card.get('pattern_studio', {}).get('mode', 'none'),
        'existing': card.get('pattern_studio', {}).get('existing', []),
        'missing': card.get('pattern_studio', {}).get('missing', []),
        'provenance': {'source': card['provenance']['source'], 'confidence': card['provenance']['confidence'],
                       'printed': len(card['provenance'].get('printed_values', [])), 'inferred': card['provenance'].get('inferred', [])},
        'recipe': recipe,
    }


def build():
    recipes = json.load(open(os.path.join(HERE, 'recipes.json'), encoding='utf-8'))
    cards = []
    for p in sorted(glob.glob(os.path.join(HERE, 'cards', '*.json'))):
        c = json.load(open(p, encoding='utf-8'))
        cards.append(compact(c, recipes.get(c['id'], {'note': 'No recipe yet: the tool cannot load this one.'})))
    order = ['pattern-studio-native', 'stacked-aggregates', 'cellular-clusters', 'woven-meshes', 'unknown-flux-chapter', 'not-in-flux']
    cards.sort(key=lambda c: (order.index(c['taxonomy']) if c['taxonomy'] in order else 99, c['name']))
    js = json.dumps(cards, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    return BEGIN + 'const CATALOGUE=' + js + ';' + END


def build_gh():
    d = {}
    gh = os.path.join(os.path.dirname(HERE), 'grasshopper')
    # the five readers and, since pass 28, the six generators (the same files the .ghx definitions wrap)
    for p in sorted(glob.glob(os.path.join(gh, '*_from_csv.py'))) + sorted(glob.glob(os.path.join(gh, '*_on_surface.py'))) + [os.path.join(gh, 'vault_between_walls.py')]:
        d[os.path.basename(p)] = open(p, encoding='utf-8').read().replace('\r\n', '\n')
    # pass 315: the site reader travels with the brick and paving bundles (GH_FOR brick and paver)
    if os.path.exists(os.path.join(gh, 'site_from_bundle.py')):
        d['site_from_bundle.py'] = open(os.path.join(gh, 'site_from_bundle.py'), encoding='utf-8').read().replace('\r\n', '\n')
    return GB + 'const GH_SCRIPTS=' + json.dumps(d, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + ';' + GE


def build_logic():
    d = json.load(open(os.path.join(HERE, 'logic.json'), encoding='utf-8'))
    return LB + 'const LOGIC=' + json.dumps(d, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + ';' + LE


def main(argv):
    block = build()
    src = open(TOOL, encoding='utf-8').read()
    m = re.search(re.escape(BEGIN) + r'.*?' + re.escape(END), src, re.S)
    if not m:
        print('markers not found in pattern-studio.html; add them first'); return 2
    g = re.search(re.escape(GB) + r'.*?' + re.escape(GE), src, re.S)
    gblock = build_gh() if g else ''
    l = re.search(re.escape(LB) + r'.*?' + re.escape(LE), src, re.S)
    lblock = build_logic() if l else ''
    if '--check' in argv:
        ok = m.group(0) == block and (not g or g.group(0) == gblock) and (not l or l.group(0) == lblock)
        print('embedded catalogue is', 'current' if ok else 'STALE: run catalogue/build-embed.py')
        return 0 if ok else 1
    out = src[:m.start()] + block + src[m.end():]
    if g:
        g = re.search(re.escape(GB) + r'.*?' + re.escape(GE), out, re.S)
        out = out[:g.start()] + gblock + out[g.end():]
    if l:
        l = re.search(re.escape(LB) + r'.*?' + re.escape(LE), out, re.S)
        out = out[:l.start()] + lblock + out[l.end():]
        print('logic library: %d KB, %d principles' % (len(lblock) // 1000, lblock.count('"credit":')))
    open(TOOL, 'w', encoding='utf-8').write(out)
    print('embedded %d cards, %d bytes%s' % (block.count('"id":'), len(block), (', %d grasshopper readers, %d generators' % (gblock.count('_from_csv.py"'), gblock.count('_on_surface.py"') + gblock.count('vault_between_walls.py"'))) if g else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
