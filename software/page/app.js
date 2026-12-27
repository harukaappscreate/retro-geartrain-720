// RETRO GEARTRAIN 720 in a browser. The movement is the program in WASM (../web), the same as in the firmware; this file turns the wheels and shows them.
// Copyright (c) 2026 haruka_apps. MIT License.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import J from './model.json';
import WASM from 'bin:wasm';
import FRONT from 'bin:front';
import BACKS from 'bin:back';

const $ = q => document.querySelector(q), all = q => [...document.querySelectorAll(q)], bytes = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
const X = (await WebAssembly.instantiate(bytes(WASM), {})).instance.exports, H12 = 43200000;
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches, small = Math.min(screen.width, innerWidth) < 700;

// ---------------------------------------------------------------- words
const JA = { head: '歯車も、針も、モーターも、基板でできた時計。', v1: '時計', v2: '回るかご', v3: '正面', v4: '横', v5: '裏', v6: 'ばらす', v7: '1枚の板',
  t1: 'りゅうずを回す', t2: 'いたずらする', t3: '早送り', c1: '−1時間', c2: '−1分', c3: '＋1分', c4: '＋1時間', now: '今の時刻', plug: 'コードを1時間抜く', hold: 'かごを指で止める（押し続ける）', push: '分針を押す', forget: '全部忘れさせる',
  m0: '12時の印をさがしています', m1: '針が時刻まで走っています', m2: '動いています', m3: '止まっています', m4: '何かに止められたので、電気を切りました。10秒ごとに試します',
  h2a: '60対1、そして12対1', p1: '回るのは「かご」だけです。1分で1回転します。あとは歯が伝えます。', w0: 'かご', w1: '3番の歯車', w2: 'まん中の歯車と分針', w3: '日の裏の歯車', w4: '時針の歯車', th1: '歯', th2: '1回転', th3: '針が12時から回った数', r0: '1分', r1: '7分30秒', r2: '1時間', r3: '3時間', r4: '12時間', p2: '10 : 75 と 10 : 80 で60分の1。12 : 36 と 10 : 40 で12分の1。かごが720回まわると、時針が1周します。',
  h2b: 'モーターは、板に描いてある', p3: '大きい板の表と裏に、長さ3.4mの銅の線が1本ずつ、渦のように描いてあります。かごの磁石10個が、その上を1.1mm浮いて回ります。電気の向きを少しずつ回すと、磁石がついてきます。', k1: '電気が引く向き', k2: '磁石のいる所（センサーが見た値）', p4: 'かごを指で止めると、2つの針が離れます。0.2秒で気づいて、力をゆるめます。',
  h2c: '1枚の基板が、時計になる', p5: '歯車、針、文字盤、バンドまで、38枚が250 × 445mmの1枚の基板から折り取れます。ここに貼ってある絵は、工場に送るファイルそのものです。丸い窓の小さな歯車は、一緒に転がるだけの飾りです。',
  p6: '基板は、まだ作っていません。針を動かしているのは基板と同じプログラムで、重さや摩擦は計算で作った物です。本物でも針は1秒に2分ぶん走る計算です。本物の機械時計のような「チクタク」と区切る部品はありません。音は出ません。このページは、何もどこにも送りません。', files: 'ファイルとくわしい説明（GitHub、英語）', clock: '基板で組んだ大きな腕時計。押した部品の名前が出ます', look: '見る所', tap: '部品を押すと、名前が出ます。',
  P: { cage: ['回るかご', '1分で1回転。白い印が秒針です。裏の磁石10個を、板に描いた線が引きます。'], w75: ['3番の歯車、75枚', '7分30秒で1回転。'], w80: ['まん中の歯車、80枚', '1時間で1回転。分針と同じ軸です。'], w36: ['日の裏の歯車、36枚', '3時間で1回転。'], w40: ['時針の歯車、40枚', '12時間で1回転。'], minute: ['分針', '金めっきの基板です。'], hour: ['時針', '金めっきの基板です。'], dial: ['文字盤', '下の丸い窓のふちに、歯が48枚あります。'], main: ['本体の板', 'モーターの線と、裏に電子部品。'], strap: ['バンド', '横の板2枚と、渡しの板11枚。そのまま足になります。'], crown: ['りゅうず', '回すと1分ずつ、押しながら回すと1時間ずつ。3秒押すと止まります。'], tbridge: ['かごの橋', 'かごの軸を前で支えます。'], hw: ['ねじ、軸受け、磁石、柱', '買う部品です。'], back: ['電子部品', '頭脳、モーターを動かすIC、時計のIC、USB-C。'] } };
const EN = { m0: 'looks for its twelve o’clock mark', m1: 'the hands run to the time', m2: 'running', m3: 'stopped', m4: 'something holds it: the current is off, and every ten seconds it tries again',
  P: { cage: ['The cage', 'One turn a minute. Its white mark is the second hand. The lines in the board pull at the ten magnets behind it.'], w75: ['Third wheel, 75 teeth', 'One turn in seven and a half minutes.'], w80: ['Centre wheel, 80 teeth', 'One turn an hour, on the axle of the minute hand.'], w36: ['Minute wheel, 36 teeth', 'One turn in three hours.'], w40: ['Hour wheel, 40 teeth', 'One turn in twelve hours.'], minute: ['Minute hand', 'Circuit board with gold on it.'], hour: ['Hour hand', 'Circuit board with gold on it.'], dial: ['Dial', 'The rim of the round window has 48 teeth.'], main: ['Main board', 'It holds the lines of the motor, and the electronics on its back.'], strap: ['Strap', 'Two sides and eleven slats. It is the stand, too.'], crown: ['Crown', 'A click is a minute. Pushed in, an hour. Hold it for three seconds and the clock stops.'], tbridge: ['Bridge', 'Holds the axle of the cage in front.'], hw: ['Screws, bearings, magnets, pillars', 'These are bought.'], back: ['Electronics', 'The controller, the motor driver, the clock chip, USB-C.'] } };
all('[data-t]').forEach(e => EN[e.dataset.t] = e.textContent); all('[data-a]').forEach(e => EN[e.dataset.a] = e.getAttribute('aria-label'));
let ja = false; const T = k => (ja ? JA : EN)[k];
const keep = (k, v) => { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; } };
function words() { document.documentElement.lang = ja ? 'ja' : 'en'; all('[data-t]').forEach(e => e.textContent = T(e.dataset.t)); all('[data-a]').forEach(e => e.setAttribute('aria-label', T(e.dataset.a))); $('#lang').textContent = ja ? 'English' : '日本語'; $('#lang').lang = ja ? 'en' : 'ja'; told = -1; card(null); }

// ---------------------------------------------------------------- the picture of the board
async function picture(b64, scale) {   // red: open gold, green: white print, blue: copper under the solder mask
  const im = await createImageBitmap(new Blob([bytes(b64)], { type: 'image/webp' })), w = Math.round(im.width * scale), h = Math.round(im.height * scale), mk = (a, b) => { const c = document.createElement('canvas'); c.width = a; c.height = b; return c; };
  const c = mk(w, h), g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(im, 0, 0, w, h); const d = g.getImageData(0, 0, w, h), p = d.data, m = mk(w >> 1, h >> 1), mg = m.getContext('2d'), md = mg.createImageData(w >> 1, h >> 1), q = md.data;
  for (let y = 0; y < h >> 1; y++) for (let x = 0; x < w >> 1; x++) { const i = (y * 2 * w + x * 2) * 4, o = (y * (w >> 1) + x) * 4, a = p[i] / 255, s = p[i + 1] / 255; q[o] = 255; q[o + 1] = 255 * (.42 - .13 * a + .2 * s); q[o + 2] = 255 * a; q[o + 3] = 255; }
  for (let i = 0; i < p.length; i += 4) { const a = p[i] / 255, s = p[i + 1] / 255, u = p[i + 2] / 255; for (let k = 0; k < 3; k++) { let v = [16, 48, 108][k] + u * [20, 32, 46][k]; v += ([236, 186, 96][k] - v) * a; v += ([238, 238, 234][k] - v) * s; p[i + k] = v; } p[i + 3] = 255; }
  g.putImageData(d, 0, 0); mg.putImageData(md, 0, 0); const t = (e, srgb) => { const t = new THREE.CanvasTexture(e); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
  const r = t(m); return new THREE.MeshStandardMaterial({ map: t(c, true), roughnessMap: r, metalnessMap: r, metalness: 1, roughness: 1 });
}
const canvas = $('#gl'), R = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'low-power' }); R.setPixelRatio(Math.min(devicePixelRatio, 2)); R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFShadowMap; R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = 1.02;
const S = new THREE.Scene(); S.background = new THREE.Color('#c6cfc4');
{ // soft boxes for the gold to reflect
  const e = new THREE.Scene(), O = new THREE.Vector3(); e.add(new THREE.Mesh(new THREE.BoxGeometry(100, 60, 100), new THREE.MeshBasicMaterial({ color: 0x656a64, side: THREE.BackSide })));
  for (const [w, h, i, c, x, y, z] of [[44, 20, 3.1, 0xffffff, 0, 28, 18], [8, 46, 2.2, 0xfff1de, -45, 6, 10], [8, 46, 1.8, 0xe8f0ff, 45, 6, 4], [30, 8, 1.6, 0xffe0b8, 0, 4, 46], [16, 16, 2, 0xffffff, 30, 22, 30], [30, 16, 1.6, 0xffffff, 0, 20, -44]]) { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(i), side: THREE.DoubleSide })); m.position.set(x, y, z); m.lookAt(O); e.add(m); }
  const p = new THREE.PMREMGenerator(R); S.environment = p.fromScene(e, .03).texture; S.environmentIntensity = 1.2; }
const cam = new THREE.PerspectiveCamera(27, 1, .1, 60), orbit = new OrbitControls(cam, canvas); Object.assign(orbit, { enableDamping: true, enablePan: false, enableZoom: false, minDistance: .8, maxDistance: 18, maxPolarAngle: 1.55 });
const sun = new THREE.DirectionalLight('#fff3e0', 1.7); sun.position.set(-2.6, 4.6, 3.6); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -2.6, right: 2.6, top: 2.8, bottom: -2.6, near: 1, far: 12 }); sun.shadow.bias = -.0005; sun.shadow.normalBias = .008; S.add(sun, new THREE.HemisphereLight('#ffffff', '#aab3a6', .6));
const floor = new THREE.Mesh(new THREE.PlaneGeometry(60, 60), new THREE.ShadowMaterial({ opacity: .24, color: '#23302a' })); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; S.add(floor);
// inside M: x right, y up the dial, z to the viewer, in mm. The whole clock leans back
const U = .01, M = new THREE.Group(); M.scale.setScalar(U); M.rotation.x = -J.lean * Math.PI / 180; M.position.y = -J.floor * U; M.updateMatrix(); M.updateMatrixWorld(); S.add(M);
const [front, back] = await Promise.all([picture(FRONT, small ? .7 : 1), picture(BACKS, small ? .8 : 1)]);
const plain = (c, r, m = 0) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m }), fr4 = plain('#a8945c', .7), steel = plain('#c4c6ca', .3, 1), solder = plain('#c9c9c4', .32, 1), black = plain('#17181b', .5), chip = plain('#1b1c1f', .6), HM = { steel, bearing: plain('#a9adb4', .35, 1), brass: plain('#d9a95a', .28, 1), magnet: plain('#d0d2d6', .18, 1), red: plain('#b01c30', .3, .8) };
const v3 = (x, y, z) => new THREE.Vector3(x, y, z), mat = () => new THREE.Matrix4(), move = (x, y, z) => mat().makeTranslation(x, y, z), turn = a => mat().makeRotationZ(a);
const v2 = f => { const r = []; for (let i = 0; i < f.length; i += 2) r.push(new THREE.Vector2(f[i], f[i + 1])); return r; };
function slab(p, z, h_, uv) {   // two faces and the edge of a flat piece
  const e = v2(p.e), h = p.h.map(v2); if (THREE.ShapeUtils.isClockWise(e)) e.reverse(); h.forEach(x => { if (!THREE.ShapeUtils.isClockWise(x)) x.reverse(); }); const pts = e.concat(...h), f = THREE.ShapeUtils.triangulateShape(e, h);
  const mk = (pos, uvs) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2)); g.computeVertexNormals(); return g; };
  const face = (zz, rev) => { const a = [], u = []; for (const t of f) for (const i of rev ? [t[0], t[2], t[1]] : t) { const q = pts[i]; a.push(q.x, q.y, zz); u.push(...uv(q.x, q.y)); } return mk(a, u); }, a = [], u = [];
  for (const c of [e, ...h]) c.forEach((q, i) => { const r = c[(i + 1) % c.length]; a.push(q.x, q.y, z, r.x, r.y, z, r.x, r.y, z + h_, q.x, q.y, z, r.x, r.y, z + h_, q.x, q.y, z + h_); for (let k = 0; k < 12; k++) u.push(0); });
  return [face(z + h_), face(z, true), mk(a, u)];
}
const mesh = (g, m, to, n) => { const x = new THREE.Mesh(g, m); x.castShadow = x.receiveShadow = true; x.userData.n = n; to.add(x); pick.push(x); return x; }, pick = [], O = {}, A = J.axles, [PW, PH] = J.panel;
const kind = n => /^(rotor|spider|planet|pR|sR|mag|sP|nP|spR|shR|capR|redR)/.test(n) ? 'cage' : /^(w75|pT)/.test(n) ? 'w75' : /^(w80|pC\d)/.test(n) ? 'w80' : /^(w36|pM)/.test(n) ? 'w36' : /^(rail|slat)/.test(n) ? 'strap' : /^crown/.test(n) ? 'crown' : ['w40', 'minute', 'hour', 'dial', 'main', 'tbridge'].includes(n) ? n : 'hw';
// the panel lies on the table: from its own millimetres into M
const FLAT = M.matrix.clone().invert().multiply(mat().makeRotationX(-Math.PI / 2).setPosition(-PW / 2 * U, .001, (PH / 2) * U).scale(v3(U, U, U)));
const split = m => { const o = { p: v3(), q: new THREE.Quaternion(), s: v3() }; m.decompose(o.p, o.q, o.s); return o; };
// how far a piece goes when the clock is taken apart: along the axles
const away = (n, z) => /^(rail|slat)/.test(n) ? [0, 0, -95] : /^crown/.test(n) ? [26 + 8 * n.slice(-1), 0, -28] : n === 'main' || /^(pilb|bC1|bT1|bR1)/.test(n) ? [0, 0, -28] : [0, 0, (z + 1.6) * 4.8 - 28];
for (const [n, p] of Object.entries(J.pieces)) {
  const [c, s, dx, dy] = p.m, uv = (x, y) => [(c * x - s * y + dx) / PW, (s * x + c * y + dy) / PH], g = new THREE.Group(), z = p.z ?? 0, lone = !p.o; slab(p, z, J.T, uv).forEach((q, i) => mesh(q, [front, back, fr4][i], g, kind(n))); g.matrixAutoUpdate = false; M.add(g);
  const flat = FLAT.clone().multiply(mat().set(c, -s, 0, dx, s, c, 0, dy, 0, 0, 1, -z, 0, 0, 0, 1)); let home = null; if (!lone) { const a = v3(...p.a), b = v3(...p.b); home = mat().makeBasis(a, b, a.clone().cross(b)).setPosition(...p.o); }
  O[n] = { g, home, F: split(flat), away: v3(...away(n, z)), x: p.x, piece: true, lone, wait: Math.random() };
}
{ const low = {}, kin = n => n.replace(/_(fl|bd|in|hd|a|b|c)$/, ''); for (const h of J.hw) low[kin(h.n)] = Math.min(low[kin(h.n)] ?? 99, h.z);     // the slices of one bearing or screw travel together
  for (const h of J.hw) { const g = new THREE.Group(); slab(h, h.z, h.t, () => [0, 0]).forEach(q => mesh(q, HM[h.m], g, kind(h.n))); g.matrixAutoUpdate = false; M.add(g); O['hw ' + h.n] = { g, home: move(...h.c, 0), away: v3(...away(h.n, low[kin(h.n)])), x: h.x }; } }
// the frame that is left over
const scrap = new THREE.Group(); { const uv = (x, y) => [x / PW, y / PH]; for (const p of J.scrap) slab(p, 0, J.T, uv).forEach((q, i) => { const x = new THREE.Mesh(q, [front, back, fr4][i]); x.castShadow = x.receiveShadow = true; scrap.add(x); }); scrap.matrixAutoUpdate = false; M.add(scrap); }
// ---------------------------------------------------------------- the electronics, on the back
const box = new THREE.BoxGeometry(1, 1, 1), rod = new THREE.CylinderGeometry(1, 1, 1, 32).rotateX(Math.PI / 2), main = O.main.g, dial = O.dial.g, BZ = { main: -1.6, dial: 15 };
const put = (geo, m, to, x, y, z, a, b, c, t = 0) => { const o = mesh(geo, m, to, 'back'); o.position.set(x, y, z); o.scale.set(a, b, c); o.rotation.z = t; return o; };       // z = middle
const many = (geo, m, to, list) => { const I = new THREE.InstancedMesh(geo, m, list.length); list.forEach(([x, y, z, a, b, c, t], i) => I.setMatrixAt(i, move(x, y, z).multiply(turn(t)).scale(v3(a, b, c)))); I.castShadow = I.receiveShadow = true; I.userData.n = 'back'; I.computeBoundingSphere(); to.add(I); pick.push(I); };
for (const [to, name] of [[main, 'main'], [dial, 'dial']]) { const z = BZ[name], rad = Math.PI / 180;
  many(box, solder, to, J.pads.filter(p => p[0] === name).map(([, x, y, w, h, a]) => [x, y, z - .04, w * .94, h * .94, .09, a * rad]));
  const COL = { R: plain('#26272b', .5), C: plain('#9a7b50', .6), IC: chip, HALL: chip, F: plain('#2f4a3a', .55), DP: chip, TACT: steel }; for (const k in COL) { const l = J.parts.filter(p => p[0] === k && p[1] === name); if (l.length) many(box, COL[k], to, l.map(([, , x, y, w, h, t, a]) => [x, y, z - t / 2 - .08, w, h, t, -a * rad])); } }
{ const [x, y] = J.s3; put(box, plain('#22242a', .6), main, x, y, -2, 18, 25.5, .8); put(box, steel, main, x, y - 3.1, -3.6, 15.8, 17.6, 2.4); }
{ const [x, y] = J.usb, s = new THREE.Shape(), w = 4.47, h = 1.58; s.absarc(w - h, 0, h, -Math.PI / 2, Math.PI / 2); s.absarc(-w + h, 0, h, Math.PI / 2, 3 * Math.PI / 2); const i = new THREE.Path(); i.absarc(w - h, 0, h - .3, -Math.PI / 2, Math.PI / 2); i.absarc(-w + h, 0, h - .3, Math.PI / 2, 3 * Math.PI / 2); s.holes.push(i); const m = mesh(new THREE.ExtrudeGeometry(s, { depth: 7.4, bevelEnabled: false }), steel, main, 'back'); m.position.set(x, y, -9.06); put(box, black, main, x, y, -5.4, 6.6, .7, 6); }
{ const [x, y] = J.cap; put(rod, plain('#1d3a63', .4), main, x, y, -4.2, 5.75, 5.75, 5); put(rod, steel, main, x, y, -6.72, 5, 5, .1); }
{ const [x, y] = J.enc, g = new THREE.CylinderGeometry(1, 1, 1, 32).rotateZ(Math.PI / 2); put(box, black, main, x - .6, y, -11.6, 6, 12.5, 13.4); put(box, HM.brass, main, x - 1.2, y, -3.4, 3, 11, 3.6); put(g, steel, main, x + 4.9, y, -11.6, 5, 3.5, 3.5); O.shaft = { g: new THREE.Group(), home: move(x + 10.7, y, -11.6), away: v3(0, 0, -28), x: null }; O.shaft.g.matrixAutoUpdate = false; M.add(O.shaft.g); mesh(g, steel, O.shaft.g, 'crown').scale.set(6.6, 3, 3); }
// the cord, only on the finished clock
const [ux, uy] = J.usb, cord = [mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([v3(ux, uy, -30), v3(ux, uy, -44), v3(26, 8, -58), v3(44, -22, -62), v3(74, -62, -50), v3(110, -79, -42), v3(190, -74, -60), v3(330, -52, -128)]), 90, 1.9, 12), black, M, 'back'), put(box, black, M, ux, uy, -20, 12, 6.2, 24)];

// ---------------------------------------------------------------- the wheels: every angle follows from the cage, tooth by tooth
const TAU = Math.PI * 2, mesh2 = (p, za, zb, a, b) => { const th = Math.atan2(b[1] - a[1], b[0] - a[0]); return th + Math.PI + Math.PI / zb - (p - th) * za / zb; };
function angles(turns) { const t = turns % 720, cage = -TAU * t, R_ = cage + Math.PI / 2, T_ = mesh2(R_, 10, 75, A.R, A.T), C = mesh2(T_, 10, 80, A.T, A.C), M_ = mesh2(C, 12, 36, A.C, A.M), H = mesh2(M_, 10, 40, A.M, A.C); return { cage, R: R_, T: T_, C, M: M_, H, MH: -TAU * t / 60, HH: -TAU * t / 720 }; }
let stage = 0, want = 0, crown = 0, crownTo = 0; const ease = t => t < .5 ? 4 * t ** 3 : 1 - (2 - 2 * t) ** 3 / 2, one = a => Math.max(0, Math.min(1, a)), S1 = v3(1, 1, 1), P0 = v3(), Q0 = new THREE.Quaternion(), D0 = { p: v3(), q: new THREE.Quaternion(), s: v3() };
function pose() {   // stage 0: the clock, 1: apart, 2: flat, one board
  const w = angles(X.cage()), a = ease(one(stage));
  for (const n in O) { const o = O[n]; let m;
    if (o.lone) { const f = ease(one((stage - 1) * 1.5 - .25)); o.g.visible = stage > 1.02; P0.copy(o.F.p); P0.z += 60 * (1 - f); o.g.matrix.compose(P0, o.F.q, o.F.s); o.g.matrixWorldNeedsUpdate = true; continue; }
    if (o.x && o.x[0] === 'P') { const b = Math.PI / 2 + o.x[1] * TAU / 3 + w.cage; m = move(A.R[0] + J.orbit * Math.cos(b), A.R[1] + J.orbit * Math.sin(b), 0).multiply(turn(b - b * J.zr / J.zp)); }
    else if (o.x === 'K') m = o.home.clone().multiply(turn(crown));
    else if (o.x) m = o.home.clone().multiply(turn(o.x === 'R' ? (/^(rotor|spider|hw)/.test(n) ? w.cage : w.R) : o.x === 'H' ? w.HH : w[o.x]));
    else m = o.home.clone();
    if (a) m.premultiply(move(o.away.x * a, o.away.y * a, o.away.z * a));
    if (o.piece) { const f = ease(one((stage - 1) * 1.5 - o.wait * .5)); if (f > 0) { m.decompose(D0.p, D0.q, D0.s); P0.lerpVectors(D0.p, o.F.p, f); P0.z += Math.sin(f * Math.PI) * 40; Q0.slerpQuaternions(D0.q, o.F.q, f); m.compose(P0, Q0, S1); } } else o.g.visible = stage < 1.02;
    o.g.matrix.copy(m); o.g.matrixWorldNeedsUpdate = true; }
  cord.forEach(c => c.visible = stage < .02); { const f = ease(one((stage - 1.55) / .45)); scrap.visible = stage > 1.55; scrap.matrix.copy(FLAT).multiply(move(0, 0, -30 * (1 - f))); scrap.matrixWorldNeedsUpdate = true; }
}

// ---------------------------------------------------------------- time
const wall = () => { const d = new Date(); return (d.getHours() % 12 * 3600 + d.getMinutes() * 60 + d.getSeconds()) * 1000 + d.getMilliseconds(); }, circle = d => ((d + H12 / 2) % H12 + H12) % H12 - H12 / 2;
let lapse = 1, follow = true, clicks = 0, hour = 0, finger = 0, push = 0, told = -1;
const speed = n => { lapse = n; all('[data-s]').forEach(b => b.setAttribute('aria-pressed', +b.dataset.s === n)); if (n > 1) follow = false; };
all('[data-s]').forEach(b => b.onclick = () => speed(+b.dataset.s));
all('[data-c]').forEach(b => b.onclick = () => { const s = Math.sign(b.dataset.c); follow = false; clicks = s; hour = Math.abs(b.dataset.c) > 1 ? 1 : 0; crownTo -= s * TAU / 24; wake(); });
$('#now').onclick = () => { speed(1); follow = true; X.set(wall()); };
$('#plug').onclick = () => { follow = false; X.unplug(3600000); }; $('#forget').onclick = () => { speed(1); follow = false; X.forget(); };
$('#push').onclick = () => { follow = false; push = 1500; };
{ const b = $('#hold'), on = e => { e.preventDefault(); finger = 1; b.setAttribute('aria-pressed', 'true'); }, off = () => { finger = 0; b.setAttribute('aria-pressed', 'false'); }; b.addEventListener('pointerdown', on); for (const t of ['pointerup', 'pointerleave', 'pointercancel', 'blur']) b.addEventListener(t, off); b.addEventListener('contextmenu', e => e.preventDefault()); b.addEventListener('keydown', e => { if (e.key === ' ' || e.key === 'Enter') on(e); }); b.addEventListener('keyup', off); }
$('#lang').onclick = () => { ja = !ja; keep('geartrain.lang', ja ? 'ja' : 'en'); words(); wake(); };
const two = n => String(n).padStart(2, '0'); let lastText = ''; const SMALL = [1, 7.5, 60, 180, 720];
function tell() { const t = Math.floor(X.time() / 1000), h = Math.floor(t / 3600) || 12, s = `${h}:${two(Math.floor(t / 60) % 60)}:${two(t % 60)}`; if (s !== lastText) { lastText = s; $('#time').textContent = s; const c = ((X.cage() % 720) + 720) % 720; all('[data-w]').forEach((e, i) => e.textContent = (c / SMALL[i]).toFixed(i ? 2 : 1)); } const m = X.mode(); if (m !== told) { told = m; $('#say').textContent = T('m' + m); } }

// ---------------------------------------------------------------- the small picture of the motor: which way the current pulls, and where the magnets are
const mo = $('#motor'), mc = mo.getContext('2d'); let seen = false; new IntersectionObserver(e => seen = e[0].isIntersecting).observe(mo);
function motor() { if (!seen) return; const d = Math.min(devicePixelRatio, 2), w = mo.clientWidth; if (mo.width !== Math.round(w * d)) mo.width = mo.height = Math.round(w * d); mc.setTransform(d * w / 200, 0, 0, d * w / 200, 0, 0); mc.clearRect(0, 0, 200, 200); mc.lineCap = 'round';
  mc.strokeStyle = '#7f8f84'; mc.lineWidth = 1.5; mc.beginPath(); mc.arc(100, 100, 86, 0, 7); mc.stroke(); for (let i = 0; i < 12; i++) { const a = i * TAU / 12; mc.beginPath(); mc.moveTo(100 + 86 * Math.cos(a), 100 + 86 * Math.sin(a)); mc.lineTo(100 + 81 * Math.cos(a), 100 + 81 * Math.sin(a)); mc.stroke(); }
  const x = X.front() / .43, y = -X.back() / .79, a = X.sensor(0), b = X.sensor(1), u = a - b, v = -(a + b) / Math.sqrt(3), arm = (x, y, l, c, w) => { const k = Math.hypot(x, y); if (k < .05) return; mc.strokeStyle = c; mc.lineWidth = w; mc.beginPath(); mc.moveTo(100, 100); mc.lineTo(100 + y / k * l, 100 - x / k * l); mc.stroke(); };
  arm(x, y, 76 * Math.min(1, Math.hypot(x, y)), '#17386f', 11); arm(u, v, 66, '#c58a24', 4); mc.fillStyle = '#17386f'; mc.beginPath(); mc.arc(100, 100, 7, 0, 7); mc.fill(); }

// ---------------------------------------------------------------- looking
let view = 'all', fly = null, awake = true; const wake = () => { awake = true; };
const VIEW = { all: [[1.7, 1.85, 4.3], [.04, .84, 0], 0], front: [[0, 1.75, 5], [0, .87, 0], 0], cage: [[.42, 1.05, 1.95], [.02, .5, .12], 0], side: [[-4.7, 1.25, .5], [0, .86, -.2], 0], back: [[-2.2, 1.9, -4.1], [0, .82, -.1], 0], apart: [[5.6, 2.3, 3.7], [.1, .84, .42], 1], board: [[0, 10.2, 1.7], [0, 0, 0], 2] };
function look(n) { view = n; const v = VIEW[n], as = Math.max(.42, cam.aspect), w = n === 'cage' ? Math.max(1, .9 / as) : n === 'board' ? Math.max(1, .66 / as) * 1.08 : n === 'apart' ? Math.max(1, 1.45 / as) : Math.max(1, 1.02 / as), t = v3(...v[1]); want = v[2]; fly = { p: v3(...v[0]).sub(t).multiplyScalar(w).add(t), t, a: cam.position.clone(), b: orbit.target.clone(), k: calm ? 1 : 0, d: Math.abs(want - stage) > .5 ? 1.9 : 1 }; all('[data-v]').forEach(b => b.setAttribute('aria-pressed', b.dataset.v === n)); $('h1').classList.toggle('off', n !== 'all'); card(null); wake(); }
all('[data-v]').forEach(b => b.onclick = () => look(b.dataset.v));
function card(n) { const c = $('#card'); if (!n) { c.hidden = true; return; } const [a, b] = T('P')[n]; c.replaceChildren(Object.assign(document.createElement('b'), { textContent: a }), b); c.hidden = false; }
const ray = new THREE.Raycaster(), at = new THREE.Vector2(); let from = null; canvas.addEventListener('pointerdown', e => { from = [e.clientX, e.clientY]; fly = null; });
canvas.addEventListener('pointerup', e => { if (!from || Math.hypot(e.clientX - from[0], e.clientY - from[1]) > 6) return; const r = canvas.getBoundingClientRect(); at.set((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2); ray.setFromCamera(at, cam); const h = ray.intersectObjects(pick, false).find(h => h.object.parent.visible && h.object.visible); card(h && h.object.userData.n); });
orbit.addEventListener('change', wake);

// ---------------------------------------------------------------- every moment
function size() { const w = canvas.clientWidth, h = canvas.clientHeight; R.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); wake(); }
let last = performance.now(), rest = 0, drawn = 0, shown = -1; function step(t) {
  const ms = Math.min(250, Math.max(0, t - last)); last = t; rest += ms * lapse; let n = Math.floor(rest); rest -= n; n = Math.min(n, 60000);
  if (n) { const p = push > 0 ? 24 : 0, k = p ? Math.min(n, push) : n; X.step(k, clicks, hour, finger, p); if (k < n) X.step(n - k, 0, 0, finger, 0); push -= p ? k : 0; clicks = 0; hour = 0; }
  if (follow && lapse === 1 && Math.abs(circle(wall() - X.time())) > 1500) X.set(wall());
  tell(); motor(); const dt = ms / 1000;
  if (stage !== want) { stage = calm ? want : stage < want ? Math.min(want, stage + dt / 1.35) : Math.max(want, stage - dt / 1.2); awake = true; }
  if (Math.abs(crownTo - crown) > .001) { crown += (crownTo - crown) * Math.min(1, dt * 12); awake = true; }
  if (fly) { fly.k = Math.min(1, fly.k + dt / fly.d); const e = ease(fly.k); cam.position.lerpVectors(fly.a, fly.p, e); orbit.target.lerpVectors(fly.b, fly.t, e); awake = true; if (fly.k === 1) fly = null; }
  orbit.update(); const c = X.cage(); if (c !== shown && t - drawn > (lapse === 1 && X.mode() === 2 ? 30 : 0)) awake = true;
  if (awake) { awake = false; shown = c; drawn = t; pose(); R.render(S, cam); } requestAnimationFrame(step);
}
addEventListener('resize', () => { size(); if (!from) look(view); });
X.begin(wall(), (wall() + H12 - 25 * 60000) % H12);      // the plug goes in, 25 minutes after somebody pulled it
size(); { const v = VIEW.all, w = Math.max(1, 1.02 / Math.max(.42, cam.aspect)), t = v3(...v[1]); cam.position.set(...v[0]).sub(t).multiplyScalar(w).add(t); orbit.target.copy(t); }
ja = keep('geartrain.lang') === 'ja'; words(); requestAnimationFrame(step);
window.geartrain = { X, look, speed, state: () => ({ mode: X.mode(), time: X.time(), cage: X.cage(), minutes: X.minutes(), stage, want, view, blocks: X.blocks() }), at: s => { stage = want = s; wake(); }, set: ms => { follow = false; X.set(ms); }, still: ms => { follow = false; X.begin(ms, ms); wake(); }, hold: v => finger = v, draw: () => { pose(); R.render(S, cam); }, O, cam, orbit, angles };
