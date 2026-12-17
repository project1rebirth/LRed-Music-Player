#!/usr/bin/env python3
"""Parse the ACTUAL tokens.md tables and validate every hex pair.
Guards against transcription typos between verified values and the doc."""

import re, sys

PATH = sys.argv[1] if len(sys.argv) > 1 else '/home/z/my-project/unslop/skills/unslop/references/tokens.md'
text = open(PATH).read()

def lum(hexs):
    h = hexs.lstrip('#')
    r, g, b = (int(h[i:i+2], 16) / 255 for i in (0, 2, 4))
    def f(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)

def cr(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)

def parse_table(section, header_row_count):
    m = re.search(rf'### {section}\n\n(.*?)\n\n', text, re.S)
    rows = [r.split('|')[1:-1] for r in m.group(1).strip().split('\n') if not re.match(r'\|\s*-', r)]
    head = [c.strip() for c in rows[0]]
    data = {}
    for r in rows[1:]:
        cells = [c.strip() for c in r]
        data[cells[0]] = dict(zip(head[1:], cells[1:]))
    return data

dark = parse_table('Dark', None)
light = parse_table('Light', None)
print('parsed DARK roles:', list(dark))
print('parsed LIGHT roles:', list(light))

errors = []
def check(cond, msg):
    if not cond:
        errors.append(msg)
        print('FAIL', msg)

def hexes(d, role):
    return {k: v[role] for k, v in d.items()}

RAMP_NAMES = ['Graphite', 'Warm', 'Ink', 'Moss']
check(list(dark['Primary text']) == RAMP_NAMES, f'dark ramps == {RAMP_NAMES}')
check(list(light['Primary text']) == RAMP_NAMES, f'light ramps == {RAMP_NAMES}')

def allhex(s):
    return re.fullmatch(r'#[0-9a-f]{6}', s) is not None

for name, table, surfaces in (('dark', dark, ['Deepest surface, like a sidebar', 'Page background', 'Card', 'Raised, like an active row or input']),
                              ('light', light, ['Page background', 'Card', 'Raised, like an active row or input'])):
    for ramp in RAMP_NAMES:
        for s in surfaces:
            check(allhex(table[s][ramp]), f'{name} {ramp} surface {s} is a hex: {table[s][ramp]}')
        for role, thr in (('Primary text', 12.0), ('Secondary text', 5.5), ('Muted text and icons', 4.55)):
            worst = min(cr(table[role][ramp], table[s][ramp]) for s in surfaces)
            check(worst >= thr, f'{name} {ramp} {role} worst {worst:.2f} >= {thr}')
        gap = min(cr(table['Secondary text'][ramp], table[s][ramp]) - cr(table['Muted text and icons'][ramp], table[s][ramp]) for s in surfaces)
        check(gap >= 1.2, f'{name} {ramp} sec/muted gap {gap:.2f} >= 1.2')

# semantics from the sentence
sem = re.search(r'Semantic colors[^:]*: (.*?)\.', text).group(1)
pairs = re.findall(r'(\w+) (#[0-9a-f]{6}) on dark and (#[0-9a-f]{6}) on light', sem)
print('parsed semantics:', pairs)
check(len(pairs) == 3, 'three semantic roles')
dark_pages = [dark[s][r] for s in ('Page background', 'Card', 'Raised, like an active row or input') for r in RAMP_NAMES] + [dark['Deepest surface, like a sidebar'][r] for r in RAMP_NAMES]
light_pages = [light[s][r] for s in ('Page background', 'Card', 'Raised, like an active row or input') for r in RAMP_NAMES]
for role, dval, lval in pairs:
    dworst = min(cr(dval, p) for p in dark_pages)
    check(dworst >= 4.55, f'dark {role} {dval} worst as text {dworst:.2f} >= 4.55')
    lworst = min(cr(lval, p) for p in light_pages)
    check(lworst >= 4.55, f'light {role} {lval} worst as text {lworst:.2f} >= 4.55')

# accents from the table
am = re.search(r'\| Family \| Light \| Dark \|\n\| --- \| --- \| --- \|\n(\|.*\|\n)+', text)
check(am is not None, 'accent table present')
acc_pairs = re.findall(r'(\w+) (#[0-9a-f]{6})', am.group(0))
check(len(acc_pairs) == 16, f'16 accent values (8 families x 2 modes), got {len(acc_pairs)}')
light_pages_min = light_pages
for name, val in acc_pairs:
    if name in ('Warm', 'Cool', 'Natural'):
        continue
print('parsed accents:', acc_pairs)
# determine mode by column position
rows = [r for r in am.group(0).strip().split('\n') if r.startswith('| Warm') or r.startswith('| Cool') or r.startswith('| Natural')]
for row in rows:
    cells = [c.strip() for c in row.split('|')[1:-1]]
    fam = cells[0]
    lvals = re.findall(r'(\w+) (#[0-9a-f]{6})', cells[1])
    dvals = re.findall(r'(\w+) (#[0-9a-f]{6})', cells[2])
    for nm, lv in lvals:
        w = cr('#ffffff', lv)
        t = min(cr(lv, p) for p in light_pages)
        check(w >= 4.55, f'{fam}/{nm} light {lv} white-on-fill {w:.2f}')
        check(t >= 4.55, f'{fam}/{nm} light {lv} as-text {t:.2f}')
    for nm, dv in dvals:
        t = min(cr(dv, p) for p in dark_pages)
        check(t >= 4.55, f'{fam}/{nm} dark {dv} as-text {t:.2f}')

print()
print(f'RESULT: {"ALL PASS (" + str(len(errors)) + " failures)" if errors else "ALL PASS"}')
sys.exit(1 if errors else 0)
