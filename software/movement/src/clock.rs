//! What the clock does with its sensors, its crown and its motor.
//!
//! Two things are known from the geometry of the board and never change:
//! where the two cage sensors sit against the windings, and which way the
//! current has to go for the cage to turn clockwise. Two other things are
//! different in every clock that is put together, and are learnt once: where
//! the white mark of the cage sits against the magnets, and where the marks
//! of the wheels are found. See [`Zero`].
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

use crate::{atan2, currents, ms_at, shortest, sqrt, units_at, Movement, Seen, State, DAY12, HOUR, MS12, PAIR, TURN};

/// Milliseconds that the crown is pushed to stop or start the cage.
pub const CROWN_HOLD: u32 = 3000;
/// Current of the two windings in thousandths of the supply. The back one is
/// further from the magnets, so it gets more: 0.12 A and 0.22 A.
const LEVEL: (i32, i32) = (430, 790);
/// While the hands run to the time, a quarter more. That is all the back winding can get.
const HURRY: i32 = 1250;
/// Between two teeth there is play. When the hands have to go back, they go
/// this much too far and then forward, so that the same side touches always.
const BEHIND: i32 = 700;
/// So far apart, for so long: somebody holds the cage.
const HELD: i32 = 64;
const HELD_MS: u32 = 200;
/// After a minute of that the current goes off, and every ten seconds the
/// clock tries once more.
const GIVE_UP: u32 = 60_000;
const TRY_AGAIN: u32 = 10_000;
/// A mark is seen from here on, with 1 = the whole swing of a sensor.
const EDGE: f32 = 0.12;
/// So strong is the mark of the hour wheel only at twelve. Weaker magnets are compared with their neighbours.
const PLAIN: f32 = 0.38;

/// The four sensors, -1 to 1 around half of the supply.
#[derive(Clone, Copy, Default, Debug)]
pub struct Sensors {
    pub a: f32,
    pub b: f32,
    pub minute: f32,
    pub hour: f32,
}

/// The crown since the last step.
#[derive(Clone, Copy, Default, Debug)]
pub struct Crown {
    pub steps: i32,
    pub down: bool,
}

/// What the motor driver has to do, -1000 to 1000 thousandths of the supply.
#[derive(Clone, Copy, Default, PartialEq, Eq, Debug)]
pub struct Drive {
    pub on: bool,
    pub a: i32,
    pub b: i32,
}

/// Learnt once, when the white mark is set to 60 for the first time.
#[derive(Clone, Copy, Default, PartialEq, Eq, Debug)]
pub struct Zero {
    /// The place of the hands where both marks are found.
    pub mark: i32,
    /// From the place of the magnets to the place of the white mark, 0 to 255.
    pub phase: i32,
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Mode {
    /// Runs forward and looks for the two marks.
    Search,
    /// The hands run to the time.
    Go,
    /// One turn a minute.
    Run,
    /// Stopped with the crown.
    Stopped,
    /// Something holds the cage. No current.
    Rest,
}

/// Finds the middle of the minute mark, and which of them is twelve o'clock.
/// The magnet shows for almost six minutes of the hand, so the middle is
/// taken between coming and going. The sensors are averaged over every 16
/// units of the way, which gives the same place at any speed.
#[derive(Clone)]
struct Finder {
    way: i32,
    high: i32,
    /// This stretch of 16 units: where it began, sums and number of readings.
    from: i32,
    sum: (f32, f32),
    n: u32,
    /// The mark was dark since the cage last went back.
    dark: bool,
    rose: Option<i32>,
    fell: i32,
    top: f32,
    hour: [f32; 2],
    count: u8,
}

/// The middle of a minute mark has passed.
struct Mark {
    /// Units turned since its middle.
    ago: i32,
    /// Hours since twelve o'clock, if that can be told: 0 or 1.
    twelve: Option<i32>,
}

impl Finder {
    const fn new() -> Self {
        Finder { way: 0, high: 0, from: 0, sum: (0.0, 0.0), n: 0, dark: false, rose: None, fell: 0, top: 0.0, hour: [0.0; 2], count: 0 }
    }

    fn step(&mut self, turned: i32, s: &Sensors) -> Option<Mark> {
        self.way += turned;
        self.high = self.high.max(self.way);
        if self.high - self.way > 40 {
            // it went back. Only a mark that is passed forward, with all teeth touching, counts
            *self = Finder::new();
            return None;
        }
        self.sum = (self.sum.0 + abs(s.minute), self.sum.1 + abs(s.hour));
        self.n += 1;
        if self.way - self.from < 16 {
            return None;
        }
        let (m, h) = (self.sum.0 / self.n as f32, self.sum.1 / self.n as f32);
        let mid = (self.from + self.way) / 2;
        (self.from, self.sum, self.n) = (self.way, (0.0, 0.0), 0);
        let Some(rose) = self.rose else {
            if m < EDGE {
                self.dark |= m < EDGE * 0.8 && self.way > TURN;
            } else if self.dark {
                self.rose = Some(mid);
                self.top = h;
            }
            if self.way > 1 << 28 {
                (self.way, self.high, self.from) = (TURN, TURN, TURN);
            }
            return None;
        };
        self.top = self.top.max(h);
        if m >= EDGE {
            self.fell = mid + 16;
        }
        if m >= EDGE * 0.8 {
            return None;
        }
        self.rose = None;
        let width = self.fell - rose;
        if width < 1000 {
            return None;
        }
        let [h2, h1] = self.hour;
        // at twelve the hour sensor sees twice as much as an hour before or after
        let twelve = if self.top > PLAIN {
            Some(0)
        } else if self.count >= 2 && h1 > EDGE && h1 >= h2 && self.top < 0.85 * h1 {
            Some(1)
        } else {
            None
        };
        self.hour = [h1, self.top];
        self.count = (self.count + 1).min(9);
        Some(Mark { ago: self.way - (rose + self.fell) / 2, twelve })
    }
}

/// The whole clock, without a pin and without a browser.
#[derive(Clone)]
pub struct Clock {
    mv: Movement,
    zero: Zero,
    /// Milliseconds since twelve, as the hands should show it.
    time: u32,
    part: f32,
    /// Where the sensors say the cage is. They are read a thousand times a
    /// second, so not even a hand that is pushed by a finger can get lost.
    real: Option<i32>,
    known: bool,
    find: Finder,
    mode: Mode,
    level: i32,
    push: i32,
    lead: f32,
    held_for: u32,
    /// For how long the cage has not come on, and since which place.
    stuck: u32,
    since: i32,
    /// Where the marks were found this time.
    twelve: Option<i32>,
    under: bool,
    down_for: u32,
    turned_down: bool,
    nudged: bool,
    still: u32,
    set: bool,
    learnt: bool,
    /// How often something held the cage, and how often a mark corrected the count.
    pub blocks: u32,
    pub fixes: u32,
}

fn abs(x: f32) -> f32 {
    if x < 0.0 {
        -x
    } else {
        x
    }
}

impl Clock {
    /// `time`: milliseconds since twelve, `saved`: the last known place.
    pub const fn new(time: u32, saved: Option<i32>, zero: Zero) -> Self {
        Clock {
            mv: Movement::new(saved),
            zero,
            time: time % MS12,
            part: 0.0,
            real: None,
            known: saved.is_some(),
            find: Finder::new(),
            mode: if saved.is_some() { Mode::Go } else { Mode::Search },
            level: 0,
            push: 1000,
            lead: 0.0,
            held_for: 0,
            stuck: 0,
            since: 0,
            twelve: None,
            under: false,
            down_for: 0,
            turned_down: false,
            nudged: false,
            still: 0,
            set: false,
            learnt: false,
            blocks: 0,
            fixes: 0,
        }
    }

    pub fn mode(&self) -> Mode {
        self.mode
    }
    pub fn time(&self) -> u32 {
        self.time
    }
    pub fn zero(&self) -> Zero {
        self.zero
    }
    /// The place to remember, if it is known.
    pub fn place(&self) -> Option<i32> {
        if self.known {
            self.real
        } else {
            None
        }
    }
    /// The time was set with the crown: write it into the clock chip.
    pub fn take_set(&mut self) -> Option<u32> {
        core::mem::take(&mut self.set).then_some(self.time)
    }
    /// The white mark was set to 60: write this down for good.
    pub fn take_learnt(&mut self) -> Option<Zero> {
        core::mem::take(&mut self.learnt).then_some(self.zero)
    }
    /// Somebody says what time it is, for example on the serial port.
    pub fn set_time(&mut self, time: u32) {
        self.time = time % MS12;
        self.set = true;
        self.still = self.still.max(if self.mode == Mode::Rest { TRY_AGAIN } else { 0 });
    }
    /// The clock chip says what time it is. Small differences are smoothed.
    pub fn sync(&mut self, time: u32) {
        let d = (time % MS12) as i32 - self.time as i32;
        let d = (d + MS12 as i32 / 2).rem_euclid(MS12 as i32) - MS12 as i32 / 2;
        let step = if d.abs() < 500 { d.clamp(-2, 2) } else { d };
        self.time = (self.time as i32 + step).rem_euclid(MS12 as i32) as u32;
    }

    /// The place inside one pair of magnets, from the two cage sensors.
    /// They sit 60 electrical degrees apart, and with the windings as they
    /// are drawn `a - b` is the cosine and `-(a + b) / sqrt 3` the sine.
    pub fn phase(s: &Sensors) -> Option<i32> {
        let (c, d) = (s.a - s.b, -(s.a + s.b) * 0.577_350_3);
        if sqrt(c * c + d * d) < 0.06 {
            return None;
        }
        let e = atan2(d, c) * (PAIR as f32 / core::f32::consts::TAU);
        Some((e + if e < 0.0 { -0.5 } else { 0.5 }) as i32 & (PAIR - 1))
    }

    /// One step of `dt` milliseconds, best 1.
    pub fn tick(&mut self, dt: f32, s: Sensors, crown: Crown) -> Drive {
        let t = dt + self.part;
        let ms = t as u32;
        self.part = t - ms as f32;
        self.time = (self.time + ms) % MS12;

        // where is the cage?
        let phase = Self::phase(&s).map(|p| p + self.zero.phase);
        let mut turned = 0;
        if let Some(p) = phase {
            match self.real {
                None => {
                    self.mv.fit(p);
                    self.real = Some(self.mv.pos);
                }
                Some(r) => {
                    turned = (p - r + 128).rem_euclid(PAIR) - 128;
                    self.real = Some((r + turned).rem_euclid(DAY12));
                }
            }
        }
        if let Some(m) = self.find.step(turned, &s) {
            self.mark(m);
        }
        self.crown(ms, crown);

        // is it where the current wants it?
        let slip = match self.real {
            Some(r) => shortest(self.mv.pos, r),
            None => 0,
        };
        self.held_for = if slip.abs() > HELD && self.level > 900 { self.held_for + ms } else { 0 };
        if self.held_for >= HELD_MS {
            self.blocks += 1;
            self.held_for = 0;
            self.level = 0;
            self.lead = 0.0;
            self.mv.speed = 0.0;
            // perhaps it was only too fast: slower, and the speed comes back within ten seconds
            self.mv.top = (self.mv.top * 0.7).max(0.4);
            if let Some(r) = self.real {
                self.mv.pos = r;
            }
        }
        self.mv.top = (self.mv.top + 0.0002 * dt).min(crate::FAST);
        self.stuck += ms;
        if let Some(r) = self.real {
            if shortest(self.since, r).abs() > PAIR / 2 {
                self.since = r;
                self.stuck = 0;
            }
        }

        match self.mode {
            Mode::Rest => {
                // the sensors go on counting, whatever turns the cage
                self.still += ms;
                if let Some(r) = self.real {
                    self.mv.pos = r;
                }
                self.level = 0;
                if self.still >= TRY_AGAIN {
                    self.still = 0;
                    self.stuck = GIVE_UP - 1500;
                    self.mode = if self.known { Mode::Go } else { Mode::Search };
                }
                return Drive::default();
            }
            Mode::Stopped => {
                self.stuck = 0;
                if self.still < 1500 {
                    self.still += ms;
                } else {
                    // nothing moves it, so no current is needed
                    self.level = 0;
                    if let Some(r) = self.real {
                        self.mv.pos = r;
                    }
                    return Drive::default();
                }
            }
            _ => {
                if self.stuck > GIVE_UP {
                    self.still = 0;
                    self.mode = Mode::Rest;
                    return Drive::default();
                }
                if self.level >= 900 {
                    if self.known {
                        self.go(dt);
                    } else {
                        let top = self.mv.top;
                        self.mv.turn(top, dt);
                    }
                }
                self.mode = match (self.known, self.mv.state) {
                    (false, _) => Mode::Search,
                    (_, State::Run) if shortest(self.mv.pos, units_at(self.time)).abs() < 20 => Mode::Run,
                    _ => Mode::Go,
                };
            }
        }
        // a third of a second from nothing to full current, so nothing jumps
        self.level = (self.level + 3 * ms as i32).min(1000);
        // friction holds the cage back a little: the current goes ahead by the same amount
        if self.mode == Mode::Run {
            self.lead = (self.lead - slip as f32 * dt * 0.001).clamp(-40.0, 40.0);
        }
        let ahead = (self.lead + if self.lead < 0.0 { -0.5 } else { 0.5 }) as i32;
        let (x, y) = currents(self.mv.pos + ahead - self.zero.phase);
        self.push += ((if self.mode == Mode::Run { 1000 } else { HURRY }) - self.push).clamp(-1, 1);
        let k = |level: i32, x: i32| level * self.level / 1000 * self.push / 1000 * x / 127;
        Drive { on: true, a: k(LEVEL.0, x), b: -k(LEVEL.1, y) }
    }

    /// The hands run to the time, or on with it.
    fn go(&mut self, dt: f32) {
        let far = shortest(self.mv.pos, units_at(self.time));
        if far < -20 {
            self.under = true;
        }
        let aim = if self.under { ms_at(units_at(self.time) - BEHIND) } else { self.time };
        self.mv.tick(aim, dt, Seen::default());
        if self.mv.state == State::Run {
            self.under = false;
        }
    }

    /// The middle of the minute mark has just gone by.
    fn mark(&mut self, m: Mark) {
        let Some(real) = self.real else { return };
        if !self.known {
            if let Some(hours) = m.twelve {
                let now = self.zero.mark + hours * HOUR + m.ago;
                self.known = true;
                self.settle(now);
                self.twelve = self.real.map(|r| r - m.ago - hours * HOUR);
            }
            return;
        }
        // a check once an hour: is the count still right?
        let off = (self.zero.mark + m.ago - real + HOUR / 2).rem_euclid(HOUR) - HOUR / 2;
        if off.abs() > PAIR * 3 / 4 && off.abs() < TURN * 10 {
            self.fixes += 1;
            self.settle(real + off);
        }
    }

    /// The hands are at about `at`. The magnets know it exactly.
    fn settle(&mut self, at: i32) {
        let Some(real) = self.real else { return };
        // `real` is right within a pair of magnets, so only whole pairs are missing
        let pairs = (shortest(real, at.rem_euclid(DAY12)) + PAIR / 2).div_euclid(PAIR);
        let shift = pairs * PAIR;
        self.real = Some((real + shift).rem_euclid(DAY12));
        self.mv.found(self.mv.pos + shift);
    }

    fn crown(&mut self, ms: u32, c: Crown) {
        if c.down {
            if c.steps != 0 {
                self.turned_down = true;
            }
            let before = self.down_for;
            self.down_for = self.down_for.saturating_add(ms);
            if before < CROWN_HOLD && self.down_for >= CROWN_HOLD && !self.turned_down {
                self.stop_or_start();
            }
        } else {
            self.down_for = 0;
            self.turned_down = false;
        }
        if c.steps == 0 {
            return;
        }
        if self.mode == Mode::Stopped {
            // one second a step
            if let (Some(r), true) = (self.real, self.still >= 1500) {
                self.mv.pos = r;
            }
            self.mv.pos = (self.mv.pos + c.steps * TURN / 60).rem_euclid(DAY12);
            self.nudged = true;
            self.still = 0;
        } else {
            let by = if c.down { 3_600_000 } else { 60_000 };
            self.time = (self.time as i64 + c.steps as i64 * by).rem_euclid(MS12 as i64) as u32;
            self.set = true;
            if self.mode == Mode::Rest {
                self.still = TRY_AGAIN;
            }
        }
    }

    fn stop_or_start(&mut self) {
        if self.mode != Mode::Stopped {
            if self.known {
                self.mode = Mode::Stopped;
                self.nudged = false;
                self.still = 1500;
                self.mv.speed = 0.0;
            }
            return;
        }
        self.mode = Mode::Go;
        self.mv.state = State::Go;
        if let (true, Some(real)) = (self.nudged, self.real) {
            // The white mark points to 60 now. So this is a full minute, and the clock learns its own zero.
            let full = (real + TURN / 2).div_euclid(TURN) * TURN;
            let by = full - real;
            self.zero.phase = (self.zero.phase + by).rem_euclid(PAIR);
            self.zero.mark = (self.twelve.take().unwrap_or(self.zero.mark) + by).rem_euclid(DAY12);
            self.real = Some(full.rem_euclid(DAY12));
            self.mv.pos = full.rem_euclid(DAY12);
            self.time = ms_at(full);
            self.lead = 0.0;
            self.set = true;
            self.learnt = true;
        }
        debug_assert!(units_at(self.time) < DAY12);
    }
}
