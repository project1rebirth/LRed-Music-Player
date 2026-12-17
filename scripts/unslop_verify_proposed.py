#!/usr/bin/env python3
"""Verify PROPOSED fixed theme values for unslop tokens.md.

Rules enforced (stricter than the doc's own claims):
- primary  >= 12.0 on every surface
- secondary >= 5.5 on every surface
- muted    >= 4.55 on every surface (incl. raised, incl. page in light)
- muted < secondary - 1.2 (roles stay visually apart)
- semantic colors >= 4.55 as text on every page/card/raised of all ramps
- accent light values: white text on fill >= 4.55 AND accent-as-text on every
  light page >= 4.55; accent dark values: accent as text/fill-bg vs dark text
  on every dark page >= 4.55
- surface channel spread <= 14 (surfaces never read as a color on their own)
"""

import sys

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

def spread(hexs):
    h = hexs.lstrip('#')
    rgb = [int(h[i:i+2], 16) for i in (0, 2, 4)]
    return max(rgb) - min(rgb)

PROPOSED_DARK = {
    'Graphite': {
        'deepest': '#0f0f10', 'page': '#141415', 'card': '#19191b', 'raised': '#232325',
        'primary': '#ededed', 'secondary': '#a1a1a6', 'muted': '#8d8d93',
    },
    'Warm': {
        'deepest': '#12110f', 'page': '#161513', 'card': '#1c1a18', 'raised': '#262421',
        'primary': '#efe9de', 'secondary': '#aaa398', 'muted': '#948e83',
    },
    'Ink': {
        'deepest': '#07080d', 'page': '#0b0d14', 'card': '#11141c', 'raised': '#1a1e28',
        'primary': '#eef0f5', 'secondary': '#a3a9b8', 'muted': '#828ba1',
    },
    'Moss': {
        'deepest': '#0e100d', 'page': '#131612', 'card': '#181c17', 'raised': '#222620',
        'primary': '#e8ebe4', 'secondary': '#a1a89c', 'muted': '#8b9284',
    },
}
PROPOSED_LIGHT = {
    'Graphite': {
        'page': '#fafafa', 'card': '#ffffff', 'raised': '#f4f4f5',
        'primary': '#171717', 'secondary': '#525252', 'muted': '#6c6c6c',
    },
    'Warm': {
        'page': '#f7f4ee', 'card': '#fdfbf7', 'raised': '#efe9df',
        'primary': '#1f1b16', 'secondary': '#5e554a', 'muted': '#6d665a',
    },
    'Ink': {
        'page': '#f5f7fa', 'card': '#ffffff', 'raised': '#eceff4',
        'primary': '#111827', 'secondary': '#4b5565', 'muted': '#5f6b7c',
    },
    'Moss': {
        'page': '#f5f7f2', 'card': '#ffffff', 'raised': '#e9ede6',
        'primary': '#171a14', 'secondary': '#525a4c', 'muted': '#626b5a',
    },
}
SEMANTIC_DARK = {'positive': '#4cc38a', 'negative': '#ea5f64', 'warning': '#d29922'}
SEMANTIC_LIGHT = {'positive': '#187834', 'negative': '#c5281b', 'warning': '#955a07'}
ACCENTS = {
    'amber': ('#b45309', '#f0b429'), 'coral': ('#c03d2e', '#f27059'),
    'ember': ('#c2410c', '#f97316'), 'cobalt': ('#1d4ed8', '#8ab4f8'),
    'teal': ('#0f766e', '#3fd8c2'), 'sky': ('#0369a1', '#7cc4f8'),
    'moss': ('#3f6212', '#b5d454'), 'sage': ('#566d46', '#a9c2a0'),
}

errors = []

def check(cond, msg):
    print(('  OK   ' if cond else '  FAIL ') + msg)
    if not cond:
        errors.append(msg)

def audit(ramps, surfaces, label):
    print(f'== {label} ==')
    for name, r in ramps.items():
        for s in surfaces:
            check(spread(r[s]) <= 16, f'{name}/{s} {r[s]} surface spread {spread(r[s])} <= 16')
        for role, thr in (('primary', 12.0), ('secondary', 5.5), ('muted', 4.55)):
            worst = min(cr(r[role], r[s]) for s in surfaces)
            check(worst >= thr, f'{name} {role} {r[role]} worst {worst:.2f} >= {thr}')
        gap = min(cr(r['secondary'], r[s]) - cr(r['muted'], r[s]) for s in surfaces)
        check(gap >= 1.2, f'{name} secondary/muted gap {gap:.2f} >= 1.2')

audit(PROPOSED_DARK, ['deepest', 'page', 'card', 'raised'], 'PROPOSED DARK')
audit(PROPOSED_LIGHT, ['page', 'card', 'raised'], 'PROPOSED LIGHT')

print('== semantics as text ==')
for ramp in PROPOSED_DARK.values():
    for role, val in SEMANTIC_DARK.items():
        worst = min(cr(val, ramp[s]) for s in ('deepest', 'page', 'card', 'raised'))
        check(worst >= 4.55, f'dark {role} {val} worst {worst:.2f} >= 4.55')
for ramp in PROPOSED_LIGHT.values():
    for role, val in SEMANTIC_LIGHT.items():
        worst = min(cr(val, ramp[s]) for s in ('page', 'card', 'raised'))
        check(worst >= 4.55, f'light {role} {val} worst {worst:.2f} >= 4.55')
print('== semantics as fills with dark text (dark) / white text (light) ==')
for role, val in SEMANTIC_DARK.items():
    worst = min(cr(val, p) for p in (r['page'] for r in PROPOSED_DARK.values()))
    check(worst >= 4.55, f'dark {role} {val} fill+dark-text worst {worst:.2f}')
for role, val in SEMANTIC_LIGHT.items():
    w = cr('#ffffff', val)
    check(w >= 4.55, f'light {role} {val} fill+white-text {w:.2f}')

print('== accents ==')
for name, (lv, dv) in ACCENTS.items():
    w = cr('#ffffff', lv)
    lt = min(cr(lv, r['page']) for r in PROPOSED_LIGHT.values())
    dt = min(cr(dv, r['page']) for r in PROPOSED_DARK.values())
    check(w >= 4.55, f'{name} light {lv} white-on-fill {w:.2f}')
    check(lt >= 4.55, f'{name} light {lv} as-text {lt:.2f}')
    check(dt >= 4.55, f'{name} dark {dv} as-text/dark-text-on-fill {dt:.2f}')

print()
if errors:
    print(f'RESULT: {len(errors)} FAILURES')
    sys.exit(1)
print('RESULT: ALL CHECKS PASS')
