#!/usr/bin/env python3
"""Visual preview of the improved unslop themes: swatch sheets drawn from
the final verified values. v2 layout: no clipping, no duplicate rows."""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch

DARK = {
    'Graphite': dict(deepest='#0f0f10', page='#141415', card='#19191b', raised='#232325',
                     primary='#ededed', secondary='#a1a1a6', muted='#8d8d93'),
    'Warm':     dict(deepest='#12110f', page='#161513', card='#1c1a18', raised='#262421',
                     primary='#efe9de', secondary='#aaa398', muted='#948e83'),
    'Ink':      dict(deepest='#07080d', page='#0b0d14', card='#11141c', raised='#1a1e28',
                     primary='#eef0f5', secondary='#a3a9b8', muted='#828ba1'),
    'Moss':     dict(deepest='#0e100d', page='#131612', card='#181c17', raised='#222620',
                     primary='#e8ebe4', secondary='#a1a89c', muted='#8b9284'),
}
LIGHT = {
    'Graphite': dict(page='#fafafa', card='#ffffff', raised='#f4f4f5',
                     primary='#171717', secondary='#525252', muted='#6c6c6c'),
    'Warm':     dict(page='#f7f4ee', card='#fdfbf7', raised='#efe9df',
                     primary='#1f1b16', secondary='#5e554a', muted='#6d665a'),
    'Ink':      dict(page='#f5f7fa', card='#ffffff', raised='#eceff4',
                     primary='#111827', secondary='#4b5565', muted='#5f6b7c'),
    'Moss':     dict(page='#f5f7f2', card='#ffffff', raised='#e9ede6',
                     primary='#171a14', secondary='#525a4c', muted='#626b5a'),
}
SEM_DARK = [('Positive', '#4cc38a'), ('Negative', '#ea5f64'), ('Warning', '#d29922')]
SEM_LIGHT = [('Positive', '#187834'), ('Negative', '#c5281b'), ('Warning', '#955a07')]
ACCENTS = [
    ('Warm', [('amber', '#a94d09', '#f0b429'), ('coral', '#b83b2c', '#f27059'), ('ember', '#b63e0c', '#f97316')]),
    ('Cool', [('cobalt', '#1d4ed8', '#8ab4f8'), ('teal', '#0f746c', '#3fd8c2'), ('sky', '#0369a1', '#7cc4f8')]),
    ('Natural', [('moss', '#3f6212', '#b5d454'), ('sage', '#566d46', '#a9c2a0')]),
]
DARK_PAGE = '#141415'

fig, ax = plt.subplots(figsize=(15, 9.6), constrained_layout=True)
ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis('off')
AX_YMAX = 100

def bar(x, y, w, h, color):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=color, edgecolor=color, lw=1))

def label(x, y, s, size=10, color='#444444', weight='normal', ha='left'):
    ax.text(x, y, s, fontsize=size, color=color, weight=weight, ha=ha, va='center')

def ramp_block(y_top, ramps, mode_name):
    label(2, y_top, mode_name, 12, '#222222', 'bold')
    y_name = y_top - 3.0
    colw, gap, barh, barg = 22, 2.6, 4.9, 0.8
    for i, (name, r) in enumerate(ramps.items()):
        x = 2 + i * (colw + gap)
        label(x + colw / 2, y_name, name, 11, '#222222', 'bold', ha='center')
        if 'deepest' in r:
            rows = [('deepest', None, 'deepest surface'),
                    ('page', ('Primary text', 'primary'), ''),
                    ('card', ('Secondary text', 'secondary'), ''),
                    ('raised', ('Muted text on raised', 'muted'), '')]
        else:
            rows = [('page', ('Primary text', 'primary'), ''),
                    ('card', ('Secondary text', 'secondary'), ''),
                    ('raised', ('Muted text on raised', 'muted'), '')]
        for j, (surf, txt, extra) in enumerate(rows):
            y = y_name - 2.4 - (j + 1) * barh - j * barg
            bar(x, y, colw, barh, r[surf])
            if txt:
                t, crole = txt
                label(x + 1.2, y + barh / 2, t, 9.5, r[crole])
            else:
                label(x + 1.2, y + barh / 2, extra, 8.5, r['primary'])
    n = 4 if 'deepest' in ramps[list(ramps)[0]] else 3
    return y_name - 2.4 - n * barh - (n - 1) * barg

y1 = ramp_block(98, DARK, 'Dark ramps (after: muted text clears 4.5:1 on raised in every ramp)')
y2 = ramp_block(y1 - 2.2, LIGHT, 'Light ramps (after: muted text clears 4.5:1 on page, card and raised)')

# left bottom: semantics
y_top = y2 - 2.0
label(2, y_top, 'Semantic colors (readable as text on every ramp surface)', 12, '#222222', 'bold')
y0 = y_top - 4.6
for i, (name, c) in enumerate(SEM_DARK):
    x = 2 + i * 16
    ax.add_patch(FancyBboxPatch((x, y0 - 3.0), 8.6, 3.0, boxstyle='round,pad=0.15', facecolor=c, edgecolor=c))
    label(x + 4.3, y0 - 1.5, name, 9, DARK_PAGE, 'bold', ha='center')
    label(x + 9.2, y0 - 1.5, c, 8.5, '#555555')
for i, (name, c) in enumerate(SEM_LIGHT):
    x = 2 + i * 16
    ax.add_patch(FancyBboxPatch((x, y0 - 6.8), 8.6, 3.0, boxstyle='round,pad=0.15', facecolor=c, edgecolor=c))
    label(x + 4.3, y0 - 5.3, name, 9, '#ffffff', 'bold', ha='center')
    label(x + 9.2, y0 - 5.3, c, 8.5, '#555555')

# right bottom: accents (3 columns of families)
label(56, y_top, 'Accent starting values (every pair checked >= 4.5:1)', 12, '#222222', 'bold')
y0r = y_top - 4.6
fam_x = {'Warm': 56, 'Cool': 70.5, 'Natural': 85}
min_y = y0
for fam, vals in ACCENTS:
    x = fam_x[fam]
    label(x, y0r, fam, 10, '#333333', 'bold')
    for j, (nm, lv, dv) in enumerate(vals):
        y = y0r - 3.0 - j * 4.4
        ax.add_patch(FancyBboxPatch((x, y - 1.1), 4.2, 2.2, boxstyle='round,pad=0.12', facecolor=lv, edgecolor=lv))
        label(x + 2.1, y, 'Aa', 8.5, '#ffffff', 'bold', ha='center')
        label(x + 2.1, y - 2.15, lv, 7, '#777777', ha='center')
        ax.add_patch(FancyBboxPatch((x + 5.4, y - 1.1), 4.2, 2.2, boxstyle='round,pad=0.12', facecolor=dv, edgecolor=dv))
        label(x + 7.5, y, 'Aa', 8.5, DARK_PAGE, 'bold', ha='center')
        label(x + 7.5, y - 2.15, dv, 7, '#777777', ha='center')
        min_y = min(min_y, y - 2.9)

ax.set_ylim(max(0, min_y - 1.5), AX_YMAX)
fig.savefig('/home/z/my-project/download/unslop_themes_preview.png', dpi=150, facecolor='#fbfbfa')
print('saved')
