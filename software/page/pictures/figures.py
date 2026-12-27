#!/usr/bin/env python3
"""Two drawings for the README, from the numbers of the board: python3 figures.py OUT_FOLDER     (needs matplotlib, Pillow)
train.png: the wheels that carry the time from the cage to the hands. motor.png: the two windings, the magnets, the sensors.
Copyright (c) 2026 haruka_apps. MIT License."""
import json, math, os, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch, Circle, FancyArrowPatch
HERE = os.path.dirname(os.path.abspath(__file__)); J = json.load(open(HERE + '/../model.json')); C = json.load(open(HERE + '/../../../hardware/data/coil.json')); OUT = sys.argv[1]
plt.rcParams['font.family'] = 'DejaVu Sans'; NAVY, GOLD, MAT, INK = '#17386f', '#d9a548', '#eef2ec', '#14233c'; A = J['axles']; TAU = 2 * math.pi
def nxt(p, za, zb, a, b): th = math.atan2(b[1] - a[1], b[0] - a[0]); return th + math.pi + math.pi / zb - (p - th) * za / zb
R = math.pi / 2; T = nxt(R, 10, 75, A['R'], A['T']); Q = nxt(T, 10, 80, A['T'], A['C']); M = nxt(Q, 12, 36, A['C'], A['M']); H = nxt(M, 10, 40, A['M'], A['C']); PH = dict(R=R, T=T, C=Q, MH=0, M=M, H=H, HH=0)
def shape(ax, n, face, edge, z, alpha=1, lw=.8, dx=0, dy=0):
    p = J['pieces'][n]; c = A['R'] if n.startswith('pR') else p['o']; a = PH[p['x']]; V, K = [], []
    for r in [p['e'], *p['h']]:
        q = [(c[0] + dx + math.cos(a) * x - math.sin(a) * y, c[1] + dy + math.sin(a) * x + math.cos(a) * y) for x, y in zip(r[::2], r[1::2])]; V += q + [q[0]]; K += [Path.MOVETO] + [Path.LINETO] * (len(q) - 1) + [Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(V, K), facecolor=face, edgecolor=edge, lw=lw, zorder=z, alpha=alpha))
def frame(w, h, box):
    f = plt.figure(figsize=(w / 200, h / 200), dpi=200, facecolor=MAT); ax = f.add_axes([0, 0, 1, 1]); ax.set_xlim(box[0], box[1]); ax.set_ylim(box[2], box[2] + (box[1] - box[0]) * h / w); ax.axis('off'); ax.set_aspect('equal'); return f, ax
def save(f, n): f.savefig(f'{OUT}/{n}.png', facecolor=MAT); plt.close(f); from PIL import Image; Image.open(f'{OUT}/{n}.png').convert('RGB').quantize(96).save(f'{OUT}/{n}.png', optimize=True); print(n, os.path.getsize(f'{OUT}/{n}.png') // 1024, 'KB')
say = lambda ax, x, y, s, size=11, c=INK, w='normal', ha='center': ax.text(x, y, s, fontsize=size, color=c, ha=ha, va='center', weight=w, zorder=50, linespacing=1.45)
# ---- the train, in two layers side by side: behind the dial, and in front of it
f, ax = frame(1800, 1000, (-88, 196, -74)); D = 126
shape(ax, 'w80', GOLD, INK, 2); shape(ax, 'w75', '#ecc67e', INK, 1); shape(ax, 'pT1', NAVY, MAT, 4); shape(ax, 'pR1', NAVY, MAT, 4)
shape(ax, 'w40', GOLD, INK, 2, dx=D); shape(ax, 'w36', '#ecc67e', INK, 1, dx=D); shape(ax, 'pM1', NAVY, MAT, 4, dx=D); shape(ax, 'pC1', NAVY, MAT, 3, dx=D)
def lead(p, q, s, ha='left', w='bold'): ax.plot([p[0], q[0]], [p[1], q[1]], color=INK, lw=.9, zorder=40); ax.plot(*p, 'o', color=INK, ms=3, zorder=41); say(ax, q[0] + (1.5 if ha == 'left' else -1.5), q[1], s, 10.5, ha=ha)
lead((0, -46), (-22, -58), 'cage, 10 teeth\n1 turn a minute', 'right'); lead((49, -48), (62, -60), '75 teeth\n7½ minutes'); lead((32.2, -24.9), (62, 6), '10 teeth'); lead((-24, 22), (-36, 40), '80 teeth,\nminute hand,\n1 hour', 'right')
lead((D - 20.6 - 13, -20), (D - 37, -36), '36 teeth\n3 hours', 'right'); lead((D - 20.6, -9.6), (D - 37, 14), '10 teeth', 'right'); lead((D + 2.5, -3.5), (D + 26, -30), '12 teeth, on the\naxle of the 80'); lead((D + 8, 12), (D + 26, 24), '40 teeth,\nhour hand,\n12 hours')
say(ax, -84, 73, 'Behind the dial', 14, w='bold', ha='left'); say(ax, -84, 66.5, '10 : 75 and 10 : 80 make 1 : 60', 11, ha='left'); say(ax, 84, 73, 'In front of the dial', 14, w='bold', ha='left'); say(ax, 84, 66.5, '12 : 36 and 10 : 40 make 1 : 12', 11, ha='left'); save(f, 'train')
# ---- the motor
f, ax = frame(1600, 880, (-29, 65, -24.9)); c0 = (0, -46)
for k, col, z in (('B', '#5f8fd6', 2), ('A', '#c2543a', 3)): t = C['phases'][k]['track']; ax.plot([p[0] for p in t], [p[1] + 46 for p in t], color=col, lw=.75, zorder=z, solid_joinstyle='round')
for i in range(10): a = i * TAU / 10 + .31; x, y = 16.5 * math.cos(a), 16.5 * math.sin(a); ax.add_patch(Circle((x, y), 4, facecolor='#ffffff', edgecolor=INK, lw=1.1, alpha=.62, zorder=5)); say(ax, x, y, 'NS'[i % 2], 11, w='bold')
ax.add_patch(Circle((0, 0), 5.05, facecolor=MAT, edgecolor=INK, lw=1, zorder=6))
for n, (dx, dy) in (('HALL_A', (-16, -23)), ('HALL_B', (24, -20))): x, y = C['sensors'][n]['at']; y += 46; ax.add_patch(Circle((x, y), 1.35, facecolor=INK, edgecolor=MAT, lw=1, zorder=7))
x, y = C['sensors']['HALL_B']['at']; ax.plot([x, 27.5], [y + 46, -16], color=INK, lw=.9, zorder=8); say(ax, 28.4, -16, 'Two sensors on the back,\nin gaps of the winding,\nsee where the magnets are', 10.5, ha='left')
for y, col, s in ((17.5, '#c2543a', 'Front of the board:\n3.4 m of copper, 0.15 mm wide,\n16 turns, one single line'), (8.2, '#5f8fd6', 'Back: the same,\nhalf a pole further')): ax.plot([26.2, 28], [y, y], color=col, lw=5, solid_capstyle='butt'); say(ax, 29.4, y, s, 10.5, ha='left')
ax.add_patch(Circle((27.1, -2.2), 1.2, facecolor='#fff', edgecolor=INK, lw=1.1)); say(ax, 29.4, -2.2, 'Ten magnets in the cage, 8 x 2.5 mm,\n1.1 mm above the board', 10.5, ha='left'); save(f, 'motor')
