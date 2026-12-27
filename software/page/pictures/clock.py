#!/usr/bin/env python3
"""The clock as a picture, with Blender (pip install bpy): python3 clock.py VIEW OUT.png WIDTH HEIGHT SAMPLES 10:08:36
What you see on the boards are the Gerber files (textures from ../make_textures.py, in the folder TEX), the shapes are ../model.json.
Copyright (c) 2026 haruka_apps. MIT License."""
import bpy, json, math, os, re, sys, cv2, numpy as np
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); J = json.load(open(HERE + '/../model.json')); TEX = os.environ['TEX']; U = .1; T = J['T']; PW, PH = J['panel']
view, out, w, h, spp, clock = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), [int(v) for v in sys.argv[6].split(':')]; TMP = os.environ.get('TMPDIR', '/tmp')
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; mats = {}
def picture(n):     # red: open gold, green: white print, blue: copper under the mask
    i = cv2.imread(f'{TEX}/{n}.webp').astype(np.float32)[:, :, ::-1] / 255; a, s, u = (i[:, :, k:k + 1] for k in range(3)); c = np.array([10, 34, 88], np.float32) + u * np.array([12, 24, 42], np.float32); c += (np.array([232, 186, 104], np.float32) - c) * a; c += (np.array([236, 232, 220], np.float32) - c) * s
    m = np.concatenate([a, .34 - .09 * a + .2 * s, np.clip(u * .6 + a * .6 + s * .35, 0, 1)], 2); cv2.imwrite(f'{TMP}/{n}_c.png', c[:, :, ::-1].astype(np.uint8)); cv2.imwrite(f'{TMP}/{n}_m.png', (m[:, :, ::-1] * 255).astype(np.uint8))
def board(n):
    if n in mats: return mats[n]
    picture(n); m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; im = lambda f, cs: (lambda q: (setattr(q.colorspace_settings, 'name', cs), q)[1])(bpy.data.images.load(f'{TMP}/{f}.png'))
    c = t.nodes.new('ShaderNodeTexImage'); c.image = im(n + '_c', 'sRGB'); r = t.nodes.new('ShaderNodeTexImage'); r.image = im(n + '_m', 'Non-Color'); s = t.nodes.new('ShaderNodeSeparateColor'); L = t.links.new
    L(c.outputs[0], b.inputs['Base Color']); L(r.outputs[0], s.inputs[0]); L(s.outputs[0], b.inputs['Metallic']); L(s.outputs[1], b.inputs['Roughness']); p = t.nodes.new('ShaderNodeBump'); p.inputs['Strength'].default_value = .25; p.inputs['Distance'].default_value = .004; L(s.outputs[2], p.inputs['Height']); L(p.outputs[0], b.inputs['Normal']); mats[n] = m; return m
def flat(n, col, met=0, rough=.5):
    if n not in mats: m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*[(x / 255) ** 2.2 for x in col], 1); b.inputs['Metallic'].default_value = met; b.inputs['Roughness'].default_value = rough; mats[n] = m
    return mats[n]
EDGE, BLK, STEEL, SOLD, BRASS, CHIP, TAN = flat('fr4', (150, 132, 84), 0, .7), flat('plastic', (20, 20, 22), 0, .45), flat('steel', (190, 190, 188), 1, .3), flat('solder', (205, 205, 200), 1, .3), flat('brass', (196, 150, 74), 1, .35), flat('chip', (26, 27, 30), 0, .5), flat('tan', (140, 108, 66), 0, .6)
frame = lambda o, a, b: (lambda A, B: (lambda N: Matrix(((A.x, B.x, N.x, o[0] * U), (A.y, B.y, N.y, o[1] * U), (A.z, B.z, N.z, o[2] * U), (0, 0, 0, 1))))(A.cross(B)))(Vector(a), Vector(b))
root = bpy.data.objects.new('root', None); sc.collection.objects.link(root); move = lambda x, y, z: Matrix.Translation((x * U, y * U, z * U))
def plate(rings, M, front, back, edge, z0, t, uv=None):
    cu = bpy.data.curves.new('p', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = t / 2 * U
    for r in rings: s = cu.splines.new('POLY'); s.points.add(len(r) // 2 - 1); s.use_cyclic_u = True; [setattr(s.points[i], 'co', (r[2 * i] * U, r[2 * i + 1] * U, 0, 1)) for i in range(len(r) // 2)]
    ob = bpy.data.objects.new('p', cu); sc.collection.objects.link(ob); me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(ob); ob = bpy.data.objects.new('p', me); sc.collection.objects.link(ob); me.materials.clear(); [me.materials.append(m) for m in (front, back, edge)]
    for v in me.vertices: v.co.z += (z0 + t / 2) * U
    l = (me.uv_layers.active or me.uv_layers.new()).data
    for f in me.polygons:
        f.use_smooth = False; f.material_index = 0 if f.normal.z > .5 else 1 if f.normal.z < -.5 else 2
        if uv:
            for i in f.loop_indices: c = me.vertices[me.loops[i].vertex_index].co; l[i].uv = uv(c.x / U, c.y / U)
    ob.matrix_world = M; ob.parent = root; return ob
box = lambda dx, dy, dz, M, m: plate([[-dx / 2, -dy / 2, dx / 2, -dy / 2, dx / 2, dy / 2, -dx / 2, dy / 2]], M, m, m, m, 0, dz)
rod = lambda r, dz, M, m, n=48: plate([[v for k in range(n) for v in (r * math.cos(k * 2 * math.pi / n), r * math.sin(k * 2 * math.pi / n))]], M, m, m, m, 0, dz)
# the wheels: every angle follows from the cage, tooth by tooth, as on the page
AX = J['axles']; TAU = 2 * math.pi
def nxt(p, za, zb, a, b): th = math.atan2(b[1] - a[1], b[0] - a[0]); return th + math.pi + math.pi / zb - (p - th) * za / zb
turns = clock[0] % 12 * 60 + clock[1] + clock[2] / 60; ph = dict(cage=-TAU * turns); ph['R'] = ph['cage'] + math.pi / 2; ph['T'] = nxt(ph['R'], 10, 75, AX['R'], AX['T']); ph['C'] = nxt(ph['T'], 10, 80, AX['T'], AX['C']); ph['M'] = nxt(ph['C'], 12, 36, AX['C'], AX['M']); ph['MH'] = -TAU * turns / 60; ph['HH'] = ph['H'] = -TAU * turns / 720
rz = lambda a: Matrix.Rotation(a, 4, 'Z'); apart = view == 'apart'
AWAY = lambda n, z: move(0, 0, -95) if n.startswith(('rail', 'slat')) else move(26 + 8 * int(n[-1]), 0, -28) if n.startswith('crown') else move(0, 0, -28) if n == 'main' or n.startswith(('pilb', 'bC1', 'bT1', 'bR1')) else move(0, 0, (z + 1.6) * 4.8 - 28)
def place(n, x, home, z):
    if x and x[0] == 'P': b = math.pi / 2 + int(x[1]) * TAU / 3 + ph['cage']; m = move(AX['R'][0] + J['orbit'] * math.cos(b), AX['R'][1] + J['orbit'] * math.sin(b), 0) @ rz(b - b * J['zr'] / J['zp'])
    elif x and x != 'K': m = home @ rz(ph['cage'] if x == 'R' and not n.startswith('pR') else ph[x])
    else: m = home
    return AWAY(n, z) @ m if apart else m
f, g = board('f'), board('b'); BASE = {}
for n, p in J['pieces'].items():
    if 'o' not in p: continue
    c, s, tx, ty = p['m']; BASE[n] = place(n, p['x'], frame(p['o'], p['a'], p['b']), p['z']); plate([p['e'], *p['h']], BASE[n], f, g, EDGE, p['z'], T, lambda x, y: ((c * x - s * y + tx) / PW, (s * x + c * y + ty) / PH))
HM = dict(steel=STEEL, bearing=flat('bearing', (168, 172, 178), 1, .32), brass=BRASS, magnet=flat('magnet', (208, 210, 214), 1, .15), red=flat('red', (176, 28, 48), .8, .3)); kin = lambda n: re.sub(r'_(fl|bd|in|hd|a|b|c)$', '', n); low = {}
for q in J['hw']: low[kin(q['n'])] = min(low.get(kin(q['n']), 99), q['z'])
for q in J['hw']: plate([q['e'], *q['h']], place(q['n'], q['x'], move(*q['c'], 0), low[kin(q['n'])]), *[HM[q['m']]] * 3, q['z'], q['t'])
# the electronics, on the back: z = how far behind the board
CK = dict(R=CHIP, C=TAN, IC=CHIP, HALL=CHIP, F=flat('fuse', (47, 74, 58), 0, .5), DP=CHIP, TACT=STEEL)
for o_, x, y, dx, dy, t in J['pads']: box(dx * .95, dy * .95, .09, BASE[o_] @ move(x, y, (-1.6 if o_ == 'main' else 15) - .09) @ rz(math.radians(t)), SOLD)
for k, o_, x, y, dx, dy, z, t in J['parts']: box(dx, dy, z - .08, BASE[o_] @ move(x, y, (-1.6 if o_ == 'main' else 15) - z) @ rz(-math.radians(t)), CK[k])
B = lambda x, y, z: BASE['main'] @ move(x, y, -1.6 - z); x, y = J['s3']; box(18, 25.5, .8, B(x, y, .8), CHIP); box(15.8, 17.6, 2.4, B(x, y - 3.1, 3.2), STEEL)
pill = lambda w, h, n=14: [v for s_ in (1, -1) for i in range(n + 1) for v in ((s_ * (w / 2 - h / 2) + s_ * h / 2 * math.cos(math.pi * (i / n - .5))), s_ * h / 2 * math.sin(math.pi * (i / n - .5)))]
x, y = J['usb']; plate([pill(8.94, 3.16), pill(8.3, 2.5)], B(x, y, 7.46), STEEL, STEEL, STEEL, 0, 7.36); box(6.6, .7, 6, B(x, y, 7), BLK)
x, y = J['cap']; rod(5.75, 4.8, B(x, y, 5), flat('cap', (29, 58, 99), .3, .35)); rod(5, .1, B(x, y, 5.1), STEEL)
x, y = J['enc']; box(6, 12.5, 13.4, B(x - .6, y, 16.7), BLK); box(3, 11, 3.2, B(x - 1.2, y, 3.3), BRASS); X = lambda x_, r, l: rod(r, l, B(x_, y, 10) @ Matrix.Rotation(math.pi / 2, 4, 'Y'), STEEL); X(x + 2.4, 3.5, 5); X(x + 7.4, 3, 6.6)
if not apart:
    ux, uy = J['usb']; cu = bpy.data.curves.new('cord', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 1.9 * U; cu.bevel_resolution = 6; s = cu.splines.new('NURBS'); P = [(ux, uy, -28), (ux, uy, -44), (26, 8, -58), (44, -22, -62), (74, -62, -50), (110, -79, -42), (190, -74, -60), (330, -52, -128), (600, 4, -300)]; s.points.add(len(P) - 1); s.use_endpoint_u = True; s.order_u = 4
    for q, v in zip(s.points, P): q.co = (*[k * U for k in v], 1)
    cu.materials.append(BLK); o = bpy.data.objects.new('cord', cu); sc.collection.objects.link(o); o.parent = root; box(12, 6.2, 24, B(ux, uy, 30.5), BLK)
# the room
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; g = wd.node_tree.nodes['Background']; g.inputs[0].default_value = (.80, .88, .82, 1); g.inputs[1].default_value = .7
def room(n, prof):     # table and wall are one surface, without an edge between them
    k = 64; me = bpy.data.meshes.new(n); me.from_pydata([(r * math.cos(i * TAU / k), r * math.sin(i * TAU / k), h) for r, h in prof for i in range(k)], [], [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for j in range(len(prof) - 1) for i in range(k)]); [setattr(q, 'use_smooth', True) for q in me.polygons]; o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); me.materials.append(flat('table', (186, 200, 184), 0, .7)); return o
room('floor', [(0, 0), (110, 0)]); o = room('wall', [(110, 0)] + [(110 + 60 * math.sin(k * math.pi / 24), 60 - 60 * math.cos(k * math.pi / 24)) for k in range(1, 13)] + [(170, 260)]); o.visible_diffuse = o.visible_glossy = o.visible_shadow = False      # only the camera sees the wall, the light passes through it
for loc, to, size, power, col in (((-26, -20, 34), (0, 0, 8), 14, 5200, (1, .95, .88)), ((30, -26, 20), (0, 0, 8), 12, 1700, (.92, .96, 1)), ((6, 36, 30), (0, 0, 8), 14, 3000, (1, .97, .92)), ((0, -46, 14), (0, 0, 8), 14, 700, (1, 1, 1))): l = bpy.data.lights.new('a', 'AREA'); l.size, l.energy, l.color = size, power, col; o = bpy.data.objects.new('a', l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
root.matrix_world = Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Translation((0, (-J['floor'] + (46 if apart else 0)) * U, 0)) @ Matrix.Rotation(-math.radians(J['lean']), 4, 'X')
loc, to, lens = dict(main=((190, -430, 190), (12, 0, 82), 62), cage=((52, -190, 96), (3, -14, 47), 62), back=((-250, 400, 190), (0, 30, 82), 58), side=((-520, -60, 130), (0, 20, 84), 62), apart=((560, -400, 265), (12, -30, 122), 52))[view]; c = bpy.data.cameras.new('c'); c.lens = lens; o = bpy.data.objects.new('c', c); sc.collection.objects.link(o); o.location = [v * U for v in loc]; o.rotation_euler = (Vector([v * U for v in to]) - o.location).to_track_quat('-Z', 'Y').to_euler(); sc.camera = o
if view == 'cage': c.dof.use_dof = True; c.dof.focus_distance = (Vector([v * U for v in (0, -20, 47)]) - o.location).length; c.dof.aperture_fstop = 1.1
r = sc.render; r.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = spp; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.max_bounces = 6; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .42; r.image_settings.file_format = 'PNG'; r.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)
