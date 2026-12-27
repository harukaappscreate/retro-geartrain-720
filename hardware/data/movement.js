// The movement as plain arithmetic. This file is the reference for the firmware (Rust) and for the browser version.
// One turn of the cage = 1280 units (5 pole pairs x 256 steps). Twelve hours = 720 turns = 921,600 units.
export const TURN = 1280, HOUR = TURN * 60, DAY12 = HOUR * 12;
export const TEETH = { cagePinion: 10, third: 75, thirdPinion: 10, centre: 80, cannon: 12, minuteWheel: 36, minutePinion: 10, hour: 40 };
/** units for a time of day in milliseconds */
export const unitsAt = ms => Math.floor((ms % 43200000) * TURN / 60000);
export const mod = (a, n) => ((a % n) + n) % n;
/** shortest way round the 12-hour circle, signed units (never more than 6 hours) */
export function shortest(from, to) { const d = mod(to - from, DAY12); return d > DAY12 / 2 ? d - DAY12 : d; }
/** what the two index sensors see: true within +-w units of the mark. The minute mark passes every hour, the hour mark at 12:00 */
export const MARK = 320;                 // half width of the minute mark; the real one is measured once and kept in flash
export const minuteMark = (u, w = MARK) => { const r = mod(u, HOUR); return Math.min(r, HOUR - r) <= w; };
export const hourMark = (u, w = 9600) => { const r = mod(u, DAY12); return Math.min(r, DAY12 - r) <= w; };
/** coil currents for a cage position, -127..127, phase A on the front copper, phase B on the back */
export function currents(u) { const e = mod(u, 256) / 256 * 2 * Math.PI; return [Math.round(127 * Math.cos(e)), Math.round(127 * Math.sin(e))]; }

/** power-up and running. seen = {minute, hour} sensor bits; returns the units to move in this tick */
export class Movement {
  constructor(saved) { this.pos = saved ?? 0; this.known = saved !== undefined; this.state = this.known ? 'go' : 'search'; this.speed = 0; }
  /** the two cage sensors give the place inside one pole pair (0..255) exactly: pull the count onto it. Returns the correction */
  fit(phase) { if (phase === undefined) return 0; const d = mod(phase - this.pos + 128, 256) - 128; this.pos += d; return d; }
  /** running check: how far the cage is from where the coils want it, in units (+-128). More than 64 for 0.2 s means it was held or has slipped: go and search */
  slip(phase) { return mod(phase - this.pos + 128, 256) - 128; }
  tick(nowMs, dtMs, seen, max = 2.56, acc = 0.004) {        // max: 2.56 units/ms = 120 turns a minute
    let want;
    if (this.state === 'search') {                          // no idea where the hands are: run forward to the first place where both marks show
      if (seen.hour && seen.minute) { this.pos = DAY12 - MARK; this.fit(seen.phase); this.known = true; this.state = 'go'; }   // coming from below, the minute mark starts MARK units before 12:00
      want = max;
    }
    if (this.state !== 'search') {
      const d = shortest(this.pos, unitsAt(nowMs));
      if (Math.abs(d) < 8 && this.speed < .1) { this.state = 'run'; this.pos += d; this.speed = 0; return d; }
      this.state = 'go'; const brake = Math.sqrt(2 * acc * Math.abs(d)); want = Math.sign(d) * Math.min(max, brake);
    }
    this.speed += Math.max(-acc * dtMs, Math.min(acc * dtMs, want - this.speed));
    const s = Math.trunc(this.speed * dtMs + (this.rest || 0)); this.rest = this.speed * dtMs + (this.rest || 0) - s; this.pos += s; return s;
  }
}
/** wheel angles (rad, ccw +, seen from the front) for t seconds after 12:00; pos = axle positions in mm. Same numbers as tools/parts.py */
export function angles(t, X) {
  const T2 = 2 * Math.PI, ph = { cage: -T2 * t / 60 };
  const nxt = (p, za, zb, a, b) => { const th = Math.atan2(b[1] - a[1], b[0] - a[0]); return th + Math.PI + Math.PI / zb - (p - th) * za / zb; };
  ph.R = ph.cage + Math.PI / 2; ph.T = nxt(ph.R, 10, 75, X.R, X.T); ph.C = nxt(ph.T, 10, 80, X.T, X.C); ph.M = nxt(ph.C, 12, 36, X.C, X.M); ph.H = nxt(ph.M, 10, 40, X.M, X.C);
  ph.MH = -T2 * t / 3600; ph.HH = -T2 * t / 43200; return ph;
}
/** planet k (0..2): centre and own angle */
export function planet(k, t, X, orbit, ZR = 48, ZP = 16) { const b = Math.PI / 2 + k * 2 * Math.PI / 3 - 2 * Math.PI * t / 60; return { x: X.R[0] + orbit * Math.cos(b), y: X.R[1] + orbit * Math.sin(b), a: b - b * ZR / ZP }; }
