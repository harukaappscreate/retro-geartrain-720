# 回路図（KiCad 7 形式）を、ブロックごとのシートに分けて作る。最初のページは構成図
#   - ピンから短い線を出して、その先にラベル（ほかのシートとつながるものはグローバルラベル）
#   - GND は GND の記号
import uuid, copy, json
from sexp import *
import libinfo, design

PROJ = design.NAME; TI = design.TITLE
OUT = '../'
G = 2.54
import random as _r; _R=_r.Random(30)
def U(): return str(uuid.UUID(int=_R.getrandbits(128),version=4))   # 毎回同じ番号になる
def snap(v, g=1.27): return round(v / g) * g
def S(x): return Sym(x)
def font(sz=1.27, extra=None, bold=False):
    f = [S('font'), [S('size'), sz, sz]]
    if bold: f.append(S('bold'))
    e = [S('effects'), f]
    if extra: e += extra
    return e

_nl = parse(open(OUT + 'lib/GearParts.kicad_sym').read())[0]
def get_sym(libname, name):
    if libname == 'GearParts': return copy.deepcopy(next(s for s in find(_nl, 'symbol') if s[1] == name))
    return copy.deepcopy(libinfo.resolve(libname, name))

def sym_extent(sym):
    ps = libinfo.pins(sym); xs = [p['x'] for p in ps]; ys = [p['y'] for p in ps]
    def walk(x):
        for e in x:
            if isinstance(e, list) and e:
                if e[0] == 'rectangle':
                    for k in ('start', 'end'): q = find1(e, k); xs.append(float(q[1])); ys.append(float(q[2]))
                elif e[0] == 'polyline':
                    for q in find(find1(e, 'pts'), 'xy'): xs.append(float(q[1])); ys.append(float(q[2]))
                elif e[0] == 'symbol': walk(e)
    walk(sym)
    if not xs: return (-2.54, -2.54, 2.54, 2.54)
    return (min(xs), min(ys), max(xs), max(ys))

# ---------- シート ----------
SHEETS = [
    ('PWR', 'Power', 'power', 'Power: USB-C input (5 V), protection, 3.3 V for the brain, 3.3 V for the motor', (255, 236, 214)),
    ('MCU', 'MCU', 'mcu', 'MCU: ESP32-S3-WROOM-1-N16R8, BOOT / EN, test points', (222, 236, 255)),
    ('TIME', 'Clock chip and crown', 'time', 'Clock chip with its backup capacitor, and the crown', (255, 244, 204)),
    ('MOTOR', 'Motor', 'motor', 'Motor: two windings in the copper of the main board, and their driver', (226, 244, 226)),
    ('SENSE', 'Sensors', 'sensors', 'Magnet sensors: the cage, the minute wheel, the hour wheel', (255, 226, 226)),
]
root_uuid = U()
sheet_uuid = {b: U() for b, *_ in SHEETS}

# どのネットがどのシートに出てくるか
net_sheets = {}
for Pt in design.PARTS:
    for n in Pt['pins'].values():
        if n: net_sheets.setdefault(n, set()).add(Pt['block'])
for n in design.PWR_FLAGS: net_sheets.setdefault(n, set()).add('PWR')

ANG_VEC = {0: (1, 0), 90: (0, -1), 180: (-1, 0), 270: (0, 1)}  # 画面の向き（90 = 上）
records = {}

def build_sheet(block, title, sheetname, fname, page):
    items = []; lib_symbols = [S('lib_symbols')]; seen = set(); pwr_n = [0]
    def add_lib(lib_id, sym):
        if lib_id not in seen:
            s = copy.deepcopy(sym); s[1] = lib_id; lib_symbols.append(s); seen.add(lib_id)
    path = '/' + root_uuid + '/' + sheet_uuid[block]
    def wire(x1, y1, x2, y2):
        items.append([S('wire'), [S('pts'), [S('xy'), x1, y1], [S('xy'), x2, y2]], [S('stroke'), [S('width'), 0], [S('type'), S('default')]], [S('uuid'), U()]])
    def label(net, x, y, ang):
        just = S('left') if ang in (0, 90) else S('right')
        if net == 'GND':
            sym = get_sym('power', 'GND'); add_lib('power:GND', sym)
            rot = {270: 0, 0: 90, 90: 180, 180: 270}[ang]
            pwr_n[0] += 1
            ref = f'#PWR_{block}_{pwr_n[0]:02d}'
            items.append([S('symbol'), [S('lib_id'), 'power:GND'], [S('at'), x, y, rot], [S('unit'), 1], [S('in_bom'), S('no')], [S('on_board'), S('no')], [S('dnp'), S('no')],
                          [S('uuid'), U()],
                          [S('property'), 'Reference', ref, [S('at'), x, y + 6, 0], font(extra=[S('hide')])],
                          [S('property'), 'Value', 'GND', [S('at'), x, y + 3.8, 0], font(1.0, extra=[S('hide')])],
                          [S('property'), 'Footprint', '', [S('at'), x, y, 0], font(extra=[S('hide')])],
                          [S('property'), 'Datasheet', '', [S('at'), x, y, 0], font(extra=[S('hide')])],
                          [S('pin'), '1', [S('uuid'), U()]],
                          [S('instances'), [S('project'), PROJ, [S('path'), path, [S('reference'), ref], [S('unit'), 1]]]]])
        elif len(net_sheets.get(net, ())) > 1:
            items.append([S('global_label'), net, [S('shape'), S('bidirectional')], [S('at'), x, y, ang], [S('fields_autoplaced')],
                          font(extra=[[S('justify'), just]]), [S('uuid'), U()],
                          [S('property'), 'Intersheetrefs', '${INTERSHEET_REFS}', [S('at'), x, y, 0], font(extra=[[S('justify'), just], S('hide')])]])
        else:
            items.append([S('label'), net, [S('at'), x, y, ang], [S('fields_autoplaced')], font(extra=[[S('justify'), just, S('bottom')]]), [S('uuid'), U()]])
    def place(Pt, X, Y, sym, show_val=True, grid=False, rot=0, rp0=None, vp0=None):
        lib_id = f"{Pt['lib']}:{Pt['sym']}"
        add_lib(lib_id, sym)
        ex = sym_extent(sym); sid = U()
        sides = {int((p['rot'] + 180) % 360) for p in libinfo.pins(sym)}
        if 0 in sides and Pt['pins']:
            h2 = 90 in sides; b2 = 270 in sides
            rp = (X + (ex[0] + 2.54 if ex[2] - ex[0] > 8 else 0), Y - ex[3] - (2.5 if ex[3] - ex[1] < 1 else 3.6)); vp = (rp[0], Y - ex[1] + (3.0 if ex[3] - ex[1] < 1 else 4.6))
            if h2: rp = (X + ex[0] + 2.54, Y - ex[3] + 1.0)
            if h2 or b2: vp = (X + 5, Y - ex[1] + 0.5) if b2 else (X + 5, Y - ex[1] + 3)
        else: rp = (X + ex[2] + 1.27, Y - ex[3] - 1.27); vp = (X + ex[2] + 1.27, Y - ex[1] + 2.54)
        if grid: rp = (X - 3.0, Y - 2.6)
        if rp0: rp = (X + rp0[0], Y + rp0[1]); vp = (X + vp0[0], Y + vp0[1])
        ta = 90 if rot % 180 else 0
        inst = [S('symbol'), [S('lib_id'), lib_id], [S('at'), X, Y, rot], [S('unit'), 1],
                [S('in_bom'), S('no' if Pt.get('nobom') else 'yes')], [S('on_board'), S('yes')], [S('dnp'), S('no')], [S('uuid'), sid],
                [S('property'), 'Reference', Pt['ref'], [S('at'), *rp, ta], font(1.0 if rp0 else 1.27, extra=[[S('justify'), S('left')]])],
                [S('property'), 'Value', Pt['value'], [S('at'), *vp, ta], font(1.0 if rp0 else 1.27, extra=[[S('justify'), S('left')]] + ([S('hide')] if grid and not vp0 else []))],
                [S('property'), 'Footprint', Pt['fp'], [S('at'), X, Y, 0], font(extra=[S('hide')])],
                [S('property'), 'Datasheet', '~', [S('at'), X, Y, 0], font(extra=[S('hide')])]]
        if Pt.get('mpn'): inst.append([S('property'), 'MPN', Pt['mpn'], [S('at'), X, Y, 0], font(extra=[S('hide')])])
        pins = libinfo.pins(sym)
        for p in pins: inst.append([S('pin'), p['num'], [S('uuid'), U()]])
        inst.append([S('instances'), [S('project'), PROJ, [S('path'), path, [S('reference'), Pt['ref']], [S('unit'), 1]]]])
        items.append(inst)
        done = set()
        for p in ([] if grid else pins):
            px, py = X + p['x'], Y - p['y']
            key = (round(px, 2), round(py, 2))
            net = Pt['pins'].get(p['num'])
            if key in done: continue
            done.add(key)
            ang = int((p['rot'] + 180) % 360)
            dx, dy = ANG_VEC[ang]
            if net:
                L = 2.54
                ex_, ey_ = px + dx * L, py + dy * L
                wire(px, py, ex_, ey_)
                label(net, ex_, ey_, ang)
            elif p['type'] != 'no_connect':
                items.append([S('no_connect'), [S('at'), px, py], [S('uuid'), U()]])
        records[Pt['ref']] = dict(sheet=sheet_uuid[block], sym=sid, sheetname=sheetname, sheetfile=fname)
    PAPER = {'A4': (297, 210), 'A3': (420, 297), 'A2': (594, 420), 'A1': (841, 594)}
    todo = [p for p in design.PARTS if p['block'] == block]
    groups = []
    for p in todo:
        if not groups or groups[-1][0] != p['grp']: groups.append((p['grp'], []))
        groups[-1][1].append(p)
    CW, RH = 22.86, 13.97
    def junction(x, y): items.append([S('junction'), [S('at'), x, y], [S('diameter'), 0], [S('color'), 0, 0, 0, 0], [S('uuid'), U()]])
    def ladder(ps_, X0, Y0):            # 1 行：抵抗のはしごと、下へ落とすボタン 8 個
        y = snap(Y0, 1.27); P = 45.72; gx = lambda c: snap(X0 + 22.86 + c * P, 1.27)
        by = {(p['cell'][0], p['ref'][0]): p for p in ps_}
        label('3V3', gx(0) - 7.62, y, 180); wire(gx(0) - 7.62, y, gx(0) - 3.81, y)
        for c in range(8):
            r_, w_ = by[(c, 'R')], by[(c, 'S')]; x = gx(c); xn = x + 12.7; net = w_['pins']['1']
            place(r_, x, y, get_sym(r_['lib'], r_['sym']), grid=True, rot=90, rp0=(-3.4, -2.6), vp0=(1.6, -2.6))
            place(w_, xn, y + 7.62, get_sym(w_['lib'], w_['sym']), grid=True, rot=270, rp0=(3.4, -0.6), vp0=(3.4, 1.8))
            wire(x + 3.81, y, xn, y); wire(xn, y, xn, y + 2.54); label('GND', xn, y + 12.7, 270)
            if c < 7: wire(xn, y, gx(c + 1) - 3.81, y); junction(xn, y); (label(net, xn + 1.27, y, 0) if c else None)
            else: label(net, xn, y, 0)
            if c == 0: wire(xn, y, xn, y - 5.08); label(net, xn, y - 5.08, 90)
    def chain(ps_, X0, Y0):             # 1 行：LED 8 個の数珠つなぎと 0.1 uF
        y = snap(Y0, 1.27); P = 45.72; gx = lambda c: snap(X0 + 30.48 + c * P, 1.27); yr = y - 15.24
        L_ = [p for p in ps_ if p['kind'] == 'LED']; C_ = [p for p in ps_ if p['kind'] == 'C']; n_ = len(L_)
        label('5V0', gx(0) - 7.62, yr, 180); wire(gx(0) - 7.62, yr, gx(0), yr); label(L_[0]['pins']['3'], gx(0) - 12.7, y, 180); wire(gx(0) - 12.7, y, gx(0) - 7.62, y)
        for i, (p, c_) in enumerate(zip(L_, C_)):
            x = gx(i); xc = x + 20.32; place(p, x, y, get_sym(p['lib'], p['sym']), grid=True, rp0=(3.0, -6.6), vp0=(1.6, 6.8))
            place(c_, xc, yr + 3.81, get_sym(c_['lib'], c_['sym']), grid=True, rp0=(2.6, -1.0), vp0=(2.6, 1.6))
            wire(x, yr, x, y - 7.62); wire(x, yr, xc, yr); label('GND', xc, yr + 7.62, 270); label('GND', x, y + 7.62, 270); junction(x, yr)
            net = p['pins']['1']
            if i < n_ - 1: wire(xc, yr, gx(i + 1), yr); junction(xc, yr); wire(x + 7.62, y, gx(i + 1) - 7.62, y); label(net, x + 10.16, y, 0)
            elif net: wire(x + 7.62, y, x + 12.7, y); label(net, x + 12.7, y, 0)
            else: items.append([S('no_connect'), [S('at'), x + 7.62, y], [S('uuid'), U()]])
    def layout(bw):
        cy = 0; out = []; frames = []
        for title_, ps_ in groups:
            top = cy; cy += 9; cx = rh = 0; wmax = 0; row = []
            if ps_[0].get('cell'):
                hh = (10, 16) if block == 'KEYS_' else (19, 13); out.append((None, ps_, 0, cy + hh[0])); cy += sum(hh)
                frames.append((title_, top, cy + 1, 374 if block == 'KEYS_' else 392)); cy += 3; continue
            def flush():
                nonlocal row
                mu = max([r[5] for r in row] + [0])
                for r in row: out.append((r[0], r[1], r[2], cy + mu + r[4]))
                hh = mu + max([r[6] for r in row] + [0]); row = []; return hh
            for Pt in ps_:
                sym = get_sym(Pt['lib'], Pt['sym']); ex = sym_extent(sym); ps = libinfo.pins(sym)
                ln = lambda s: max([(len(Pt['pins'].get(p['num']) or '') if Pt['pins'].get(p['num']) != 'GND' else 2) for p in ps if int((p['rot'] + 180) % 360) == s] + [0])
                sides = {int((p['rot'] + 180) % 360) for p in ps}
                lm = 5 + 1.3 * ln(180) + (4 if ln(180) else 0); txt = 1.2 * max(len(Pt['ref']), len(Pt['value'])) + 3
                rm = 5 + 1.3 * ln(0) + 4 if 0 in sides else txt
                up = 5 + 1.3 * ln(90) + (4 if ln(90) else 0); dn = 6 + 1.3 * ln(270) + (4 if ln(270) else 0)
                w = max(ex[2] - ex[0] + lm + rm, (lm + txt + 6) if 0 in sides else 0) + 3
                if cx + w > bw - 6 and cx > 0: cy += flush(); cx = 0
                row.append((Pt, sym, cx + 3 + lm - ex[0], None, ex[3], up, ex[3] - ex[1] + dn)); cx += w; wmax = max(wmax, cx)
            cy += flush(); frames.append((title_, top, cy + 1, max(wmax + 6, len(title_) * 1.75 + 8))); cy += 5
        return out, frames, cy
    for paper, (pw_, ph_) in PAPER.items():
        plan, frames, tall = layout(pw_ - 45)
        if max(f[3] for f in frames) <= pw_ - 40 and tall + 33 + (22 if block == 'PWR' else 0) < ph_ - 13 - (0 if all(f[3] < pw_ - 145 for f in frames if f[2] + 33 > ph_ - 48) else 34): break
    x0, y0 = 22.86, 30.48
    for title_, t, b_, w_ in frames:
        items.append([S('text'), title_, [S('at'), x0 + 2, y0 + t + 5, 0], font(1.6, [[S('justify'), S('left'), S('bottom')]], bold=True), [S('uuid'), U()]])
        items.append([S('polyline'), [S('pts')] + [[S('xy'), a_, c_] for a_, c_ in ((x0, y0 + t), (x0 + w_, y0 + t), (x0 + w_, y0 + b_), (x0, y0 + b_), (x0, y0 + t))], [S('stroke'), [S('width'), 0.15], [S('type'), S('dash')]], [S('uuid'), U()]])
    for Pt, sym, X, Y in plan:
        if Pt is None: (ladder if block == 'KEYS_' else chain)(sym, x0 + X, y0 + Y); continue
        place(Pt, snap(x0 + X, 1.27), snap(y0 + Y, 1.27), sym)
    cy, rh = tall, 0
    if block == 'PWR':
        fy = snap(y0 + cy + rh + 8, 2.54)
        for i, net in enumerate(design.PWR_FLAGS):
            sym = get_sym('power', 'PWR_FLAG'); add_lib('power:PWR_FLAG', sym)
            X = snap(32 + i * 27, 2.54); ref = f'#FLG0{i+1}'
            items.append([S('symbol'), [S('lib_id'), 'power:PWR_FLAG'], [S('at'), X, fy, 0], [S('unit'), 1], [S('in_bom'), S('no')], [S('on_board'), S('no')], [S('dnp'), S('no')],
                          [S('uuid'), U()],
                          [S('property'), 'Reference', ref, [S('at'), X, fy - 5, 0], font(extra=[S('hide')])],
                          [S('property'), 'Value', 'PWR_FLAG', [S('at'), X, fy - 3.8, 0], font(1.0)],
                          [S('property'), 'Footprint', '', [S('at'), X, fy, 0], font(extra=[S('hide')])],
                          [S('property'), 'Datasheet', '~', [S('at'), X, fy, 0], font(extra=[S('hide')])],
                          [S('pin'), '1', [S('uuid'), U()]],
                          [S('instances'), [S('project'), PROJ, [S('path'), path, [S('reference'), ref], [S('unit'), 1]]]]])
            wire(X, fy, X, fy + 2.54); label(net, X, fy + 2.54, 270)
    items.append([S('text'), title, [S('at'), 22.86, 22.86, 0], font(2.2, [[S('justify'), S('left'), S('bottom')]], bold=True), [S('uuid'), U()]])
    sch = [S('kicad_sch'), [S('version'), S('20230121')], [S('generator'), S('eeschema')], [S('uuid'), U()], [S('paper'), paper],
           [S('title_block'), [S('title'), TI + ' - ' + sheetname], [S('date'), design.DATE], [S('rev'), design.REV],
            [S('company'), 'haruka_apps'], [S('comment'), 1, 'Not built, not tested'], [S('comment'), 2, 'License: MIT (c) 2026 haruka_apps']],
           lib_symbols] + items
    open(OUT + fname, 'w').write(dump(sch) + '\n')

for page, (block, sheetname, short, title, color) in enumerate(SHEETS, start=2):
    build_sheet(block, title, sheetname, f'{PROJ}-{short}.kicad_sch', page)

# ---------- 最初のページ：構成図 ----------
items = []
def text(t, x, y, sz=1.8, bold=False, just='left'):
    items.append([S('text'), t, [S('at'), x, y, 0], font(sz, [[S('justify'), S(just), S('bottom')]], bold=bold), [S('uuid'), U()]])
def line(pts, w=0.4):
    items.append([S('polyline'), [S('pts')] + [[S('xy'), x, y] for x, y in pts], [S('stroke'), [S('width'), w], [S('type'), S('default')]], [S('uuid'), U()]])
def arrow(x1, y1, x2, y2, lab=None, both=False):
    line([(x1, y1), (x2, y2)])
    import math
    a = math.atan2(y2 - y1, x2 - x1)
    for (px, py, aa) in ([(x2, y2, a)] + ([(x1, y1, a + math.pi)] if both else [])):
        l = 2.5
        line([(px - l * math.cos(aa - 0.45), py - l * math.sin(aa - 0.45)), (px, py), (px - l * math.cos(aa + 0.45), py - l * math.sin(aa + 0.45))])
    if lab: text(lab, (x1 + x2) / 2 + 1.5, (y1 + y2) / 2 - 1.0, 1.6)

POS = {  # x, y, w, h
    'PWR': (35, 60, 88, 34), 'MCU': (165, 60, 88, 44), 'TIME': (300, 60, 88, 40), 'MOTOR': (165, 132, 88, 40), 'SENSE': (300, 132, 88, 40),
}
for page, (block, sheetname, short, title, color) in enumerate(SHEETS, start=2):
    x, y, w, h = POS[block]
    items.append([S('sheet'), [S('at'), x, y], [S('size'), w, h], [S('fields_autoplaced')],
                  [S('stroke'), [S('width'), 0.3], [S('type'), S('solid')]],
                  [S('fill'), [S('color'), color[0], color[1], color[2], 1.0]],
                  [S('uuid'), sheet_uuid[block]],
                  [S('property'), 'Sheetname', sheetname, [S('at'), x, y - 0.7, 0], font(2.0, [[S('justify'), S('left'), S('bottom')]])],
                  [S('property'), 'Sheetfile', f'{PROJ}-{short}.kicad_sch', [S('at'), x, y + h + 0.6, 0], font(1.27, [[S('justify'), S('left'), S('top')]])],
                  [S('instances'), [S('project'), PROJ, [S('path'), '/' + root_uuid, [S('page'), str(page)]]]]])
DESC = {
    'PWR': ['USB-C, 5 V (power and USB of the ESP32-S3)', 'ESD, PTC 1.1 A, surge diode', '2 x AP2112K: 3.3 V for the brain,', '3.3 V only for the motor'],
    'MCU': ['ESP32-S3-WROOM-1-N16R8', 'From the time to the place of the cage,', 'from there to the current in two windings.', 'No radio is used'],
    'TIME': ['RV-3032-C7, keeps the time without power', '0.22 F, charged by the clock chip itself', 'Crown: encoder with push switch'],
    'MOTOR': ['The motor is the board: two windings of', '16 turns, 10 poles, 3.4 m each', 'DRV8833, two bridges, PWM above 20 kHz'],
    'SENSE': ['DRV5055A3 x 2: magnets of the cage', 'DRV5055A1: mark of the minute wheel', 'DRV5055A1 on the dial: mark of the hour wheel,', 'its three wires are the metal pillars'],
}
for b, lines in DESC.items():
    x, y, w, h = POS[b]
    for i, t in enumerate(lines): text(t, x + 3, y + 7.5 + i * 5.2, 1.6)
arrow(123, 77, 165, 77); text('3V3, 5V0, USB', 134, 76, 1.6)
arrow(300, 80, 253, 80); text('I2C, crown', 264, 78, 1.6)
arrow(209, 104, 209, 132); text('4 x PWM', 212, 119, 1.6); arrow(79, 94, 165, 148); text('3V3M', 120, 117, 1.6)
arrow(320, 132, 253, 100); text('4 x ADC', 292, 115, 1.6)
text(TI, 35, 30, 4.0, bold=True)
text(f'A clock whose gears, hands and motor are circuit boards.  (rev {design.REV}, {design.DATE})', 35, 37, 2.0)
notes = [
    'Not built, not tested. No warranty.',
    'L1 and L2 are not parts: they are the windings in the copper of the main board. A is on the front, B on the back.',
    'The dial is another board. GND_DIAL, 3V3_DIAL and HOUR_DIAL are joined to GND, 3V3_PIL and HOUR_PIL by three metal pillars.',
    'The driver sleeps until the program wakes it (100k to GND). The crown needs PEC12R-2xxx: its shaft is parallel to the board.',
]
for i, t in enumerate(notes): text(t, 35, 200 + i * 5.5, 1.6)
root = [S('kicad_sch'), [S('version'), S('20230121')], [S('generator'), S('eeschema')], [S('uuid'), root_uuid], [S('paper'), 'A3'],
        [S('title_block'), [S('title'), TI], [S('date'), design.DATE], [S('rev'), design.REV],
         [S('company'), 'haruka_apps'], [S('comment'), 1, 'Retro Board Jam 2026 entry - not built, not tested'], [S('comment'), 2, 'License: MIT (c) 2026 haruka_apps']],
        [S('lib_symbols')]] + items + [[S('sheet_instances'), [S('path'), '/', [S('page'), '1']]]]
open(OUT + PROJ + '.kicad_sch', 'w').write(dump(root) + '\n')
json.dump(records, open(OUT + 'symbol_records.json', 'w'), indent=1)
json.dump({'root': root_uuid}, open(OUT + 'root_uuid.json', 'w'))
print('sheets', len(SHEETS), 'symbols', len(records))
