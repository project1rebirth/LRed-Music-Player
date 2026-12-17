#!/usr/bin/env python3
"""Contrast audit for unslop theme tokens (WCAG 2.1 relative luminance).

Audits:
1. Existing neutral ramps (Graphite / Warm / Ink, dark + light):
   every text role on every surface it can sit on.
2. Existing semantic colors as text on every page background.
3. Candidate accent values (fills with white/black text, accent as text).
"""

def lum(hexs):
    h = hexs.lstrip('#')
    r, g, b = (int(h[i:i+2], 16) / 255 for i in (0, 2, 4))
    def f(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)

def cr(a, b):
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)

# ---- current ramps from tokens.md ----
DARK = {
    'Graphite': {
        'deepest': '#0f0f10', 'page': '#141415', 'card': '#19191b', 'raised': '#232325',
        'primary': '#ededed', 'secondary': '#a1a1a6', 'muted': '#85858b',
    },
    'Warm': {
        'deepest': '#12110f', 'page': '#161513', 'card': '#1c1a18', 'raised': '#262421',
        'primary': '#efe9de', 'secondary': '#aaa398', 'muted': '#8a847a',
    },
    'Ink': {
        'deepest': '#07080d', 'page': '#0b0d14', 'card': '#11141c', 'raised': '#1a1e28',
        'primary': '#eef0f5', 'secondary': '#a3a9b8', 'muted': '#7a8296',
    },
}
LIGHT = {
    'Graphite': {
        'page': '#fafafa', 'card': '#ffffff', 'raised': '#f4f4f5',
        'primary': '#171717', 'secondary': '#525252', 'muted': '#737373',
    },
    'Warm': {
        'page': '#f7f4ee', 'card': '#fdfbf7', 'raised': '#efe9df',
        'primary': '#1f1b16', 'secondary': '#5e554a', 'muted': '#7b7266',
    },
    'Ink': {
        'page': '#f5f7fa', 'card': '#ffffff', 'raised': '#eceff4',
        'primary': '#111827', 'secondary': '#4b5565', 'muted': '#6b7487',
    },
}
DARK_SURFACES = ['deepest', 'page', 'card', 'raised']
LIGHT_SURFACES = ['page', 'card', 'raised']
ROLES = ['primary', 'secondary', 'muted']

def audit(ramps, surfaces, label):
    print(f'== {label}: text on surfaces ==')
    fails = []
    for name, r in ramps.items():
        for role in ROLES:
            for s in surfaces:
                v = cr(r[role], r[s])
                # muted text lives on card/raised mostly; page for meta too
                flag = ''
                if v < 4.5:
                    flag = '  <-- FAIL <4.5'
                    fails.append((name, role, s, round(v, 2)))
                elif v < 5.0:
                    flag = '  (borderline)'
                print(f'{name:9s} {role:9s} on {s:7s} {r[role]} vs {r[s]} = {v:5.2f}{flag}')
    return fails

fails = audit(DARK, DARK_SURFACES, 'DARK current')
fails += audit(LIGHT, LIGHT_SURFACES, 'LIGHT current')

print()
print('== semantic colors as text on every page bg ==')
sem_dark = {'positive #4cc38a': '#4cc38a', 'negative #e5484d': '#e5484d'}
sem_light = {'positive #16a34a': '#16a34a', 'negative #dc2626': '#dc2626'}
dark_pages = [DARK[n]['page'] for n in DARK]
light_pages = [LIGHT[n]['page'] for n in LIGHT]
dark_cards = [DARK[n]['card'] for n in DARK]
light_cards = [LIGHT[n]['card'] for n in LIGHT]
for label, val in sem_dark.items():
    for bg in dark_pages + dark_cards:
        v = cr(val, bg)
        print(f'{label} on dark {bg} = {v:5.2f}' + ('  <-- FAIL' if v < 4.5 else ''))
for label, val in sem_light.items():
    for bg in light_pages + light_cards:
        v = cr(val, bg)
        print(f'{label} on light {bg} = {v:5.2f}' + ('  <-- FAIL' if v < 4.5 else ''))

print()
print('== candidate accents ==')
# role A: text on dark page (accent used as ink on dark) ; on light: white text on fill, accent as text on light page
accents = {
    # warm family
    'amber    L #b45309': ('#b45309', '#f0b429'),
    'coral    L #c03d2e': ('#c03d2e', '#f27059'),
    'ember    L #c2410c': ('#c2410c', '#f97316'),
    # cool family
    'cobalt   L #1d4ed8': ('#1d4ed8', '#8ab4f8'),
    'teal     L #0f766e': ('#0f766e', '#3fd8c2'),
    'sky      L #0369a1': ('#0369a1', '#7cc4f8'),
    # natural family
    'moss     L #3f6212': ('#3f6212', '#b5d454'),
    'sage     L #566d46': ('#566d46', '#a9c2a0'),
}
print(f'{"accent":22s} {"L:w-on-fill":>11s} {"L:as-text":>9s}   {"D:as-text":>9s}')
for name, (lv, dv) in accents.items():
    lw = cr('#ffffff', lv)  # white text on light accent fill
    lt = min(cr(lv, p) for p in light_pages)  # accent as text on worst light page
    dt = min(cr(dv, p) for p in dark_pages)   # accent as text on worst dark page
    marks = []
    if lw < 4.5: marks.append('L-white<4.5')
    if lt < 4.5: marks.append('L-text<4.5')
    if dt < 4.5: marks.append('D-text<4.5')
    print(f'{name:22s} {lw:11.2f} {lt:9.2f}   {dt:9.2f}  {" ".join(marks)}')

print()
print(f'TOTAL contrast failures in current ramps: {len(fails)}')
for f in fails:
    print('  FAIL:', f)
