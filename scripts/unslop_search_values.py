#!/usr/bin/env python3
"""Search the lightest/darkest hex that passes a contrast target,
preserving the hue by scaling channels."""

def lum(hexs):
    h = hexs.lstrip('#')
    r, g, b = (int(h[i:i+2], 16) / 255 for i in (0, 2, 4))
    def f(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)

def cr(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)

def darken(h, factor):
    h = h.lstrip('#')
    r, g, b = (int(h[i:i+2], 16) for i in (0, 2, 4))
    return '#%02x%02x%02x' % (round(r*factor), round(g*factor), round(b*factor))

def lighten(h, factor):
    h = h.lstrip('#')
    r, g, b = (int(h[i:i+2], 16) for i in (0, 2, 4))
    return '#%02x%02x%02x' % (round(r+(255-r)*factor), round(g+(255-g)*factor), round(b+(255-b)*factor))

def search(base, bg, target, up):
    h = base
    for i in range(60):
        if cr(h, bg) >= target:
            return h, cr(h, bg), i
        h = lighten(h, 0.02) if up else darken(h, 0.98)
    return h, cr(h, bg), -1

def search_min(base, bgs, target, up):
    """Darken/lighten until contrast >= target against EVERY bg."""
    h = base
    for i in range(80):
        if min(cr(h, bg) for bg in bgs) >= target:
            return h, min(cr(h, bg) for bg in bgs), i
        h = lighten(h, 0.02) if up else darken(h, 0.98)
    return h, min(cr(h, bg) for bg in bgs), -1

LIGHT_RAISED = ['#efe9df', '#e9ede6', '#eceff4', '#f4f4f5']
jobs2 = [
    ('light amber', '#b45309', LIGHT_RAISED, 4.60, False),
    ('light coral', '#c03d2e', LIGHT_RAISED, 4.60, False),
    ('light ember', '#c2410c', LIGHT_RAISED, 4.60, False),
    ('light teal',  '#0f766e', LIGHT_RAISED, 4.60, False),
]
for label, base, bgs, target, up in jobs2:
    h, c, steps = search_min(base, bgs, target, up)
    print(f'{label:22s} {base} -> {h}  worst={c:.2f}  steps={steps}')

jobs = [
    # label, base, worst bg, target, direction
    ('light graphite muted', '#6c6c6c', '#f4f4f5', 4.60, False),
    ('light warm muted',     '#716a5e', '#efe9df', 4.60, False),
    ('light ink muted',      '#636f82', '#eceff4', 4.60, False),
    ('light moss muted',     '#6a7362', '#e9ede6', 4.60, False),
    ('light positive',       '#1a7f37', '#efe9df', 4.60, False),
    ('light negative',       '#d92d20', '#efe9df', 4.60, False),
    ('light warning',        '#a16207', '#efe9df', 4.60, False),
    ('dark negative',        '#ea565b', '#262421', 4.60, True),
]
for label, base, bg, target, up in jobs:
    h, c, steps = search(base, bg, target, up)
    print(f'{label:22s} {base} -> {h}  cr={c:.2f}  steps={steps}')
