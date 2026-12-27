// node test_movement.mjs  -> checks the arithmetic, the start-up search and the angles against the Python model
import fs from 'fs'; import * as M from './movement.js';
let bad = 0; const ok = (c, m) => { if (!c) { bad++; console.log('NG', m); } };
const g = M.TEETH, ratio = (g.third / g.cagePinion) * (g.centre / g.thirdPinion); ok(ratio === 60, 'cage to minute hand 60:1'); ok((g.minuteWheel / g.cannon) * (g.hour / g.minutePinion) === 12, 'minute to hour 12:1');
ok(M.unitsAt(43199999) < M.DAY12 && M.unitsAt(0) === 0, 'range'); ok(M.shortest(0, M.DAY12 - 1) === -1, 'shortest'); ok(M.shortest(0, M.DAY12 / 2) === M.DAY12 / 2, 'half way');
for (let h = 0; h < 12; h++) for (let m = 0; m < 60; m++) { const u = M.unitsAt((h * 60 + m) * 60000); ok(Math.floor(u / M.HOUR) === h && Math.floor(u % M.HOUR / M.TURN) === m, `${h}:${m}`); }
let both = 0; for (let u = 0; u < M.DAY12; u += 160) both += M.minuteMark(u) && M.hourMark(u); ok(both * 160 <= 640 + 320, 'both marks together only at 12:00');
// start-up from 24 unknown places and 24 known ones, 10 ms ticks
let worstS = 0, worstK = 0;
for (let i = 0; i < 24; i++) { const real0 = Math.round(M.DAY12 * (i + .37) / 24); for (const known of [false, true]) { let real = real0, ms = 36608000, n = 0; const mv = new M.Movement(known ? real0 : undefined);
  while (mv.state !== 'run' && n < 120000) { real += mv.tick(ms, 10, { minute: M.minuteMark(real), hour: M.hourMark(real), phase: M.mod(real, 256) }); ms += 10; n++; }
  const err = Math.abs(M.shortest(real, M.unitsAt(ms))); ok(mv.state === 'run' && err <= 40, `start ${i} known ${known} error ${err}`); if (known) worstK = Math.max(worstK, n / 6000); else worstS = Math.max(worstS, n / 6000); } }
{ const m = new M.Movement(1000); ok(m.slip(M.mod(1000, 256)) === 0 && m.slip(M.mod(1070, 256)) === 70 && m.slip(M.mod(900, 256)) === -100, 'slip'); ok(m.fit(M.mod(1070, 256)) === 70 && m.pos === 1070, 'fit'); }
console.log('longest start-up: hands unknown', worstS.toFixed(1), 'min, hands remembered', worstK.toFixed(1), 'min');
const geo = process.argv[2]; if (geo) { const G = JSON.parse(fs.readFileSync(geo)); let e = 0; for (const v of G.test) { const a = M.angles(v.t, G.axles); for (const k of ['R', 'T', 'C', 'M', 'H', 'HH', 'MH']) e = Math.max(e, Math.abs(a[k] - v[k])); v.planet.forEach((m, k) => { const p = M.planet(k, v.t, G.axles, G.orbit); e = Math.max(e, Math.abs(p.x - m[3]), Math.abs(p.y - m[7]), Math.abs(Math.cos(p.a) - m[0]), Math.abs(Math.sin(p.a) - m[4])); }); } ok(e < 1e-3, 'angles differ from Python by ' + e); console.log('largest difference to the Python model', e.toExponential(1)); }
console.log(bad ? bad + ' problems' : 'all good'); process.exit(bad ? 1 : 0);
