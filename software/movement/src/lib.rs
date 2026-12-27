//! The movement of RETRO GEARTRAIN 720 as plain arithmetic: from the time of
//! day to the place of the cage, and from there to the currents in the two
//! windings. The wheels do the rest: they are the only way to the hands.
//!
//! One turn of the cage = 1280 units (5 pairs of magnets x 256 steps).
//! Twelve hours = 720 turns = 921,600 units. The place is always a whole
//! number, so nothing is lost however long the clock runs.
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

#![no_std]

mod clock;
mod crown;
mod trig;
pub use clock::{Crown, Clock, Drive, Mode, Sensors, Zero, CROWN_HOLD};
pub use crown::Knob;
pub use trig::{atan2, cos, sin, sqrt};

/// Units in one turn of the cage, in an hour, and in twelve hours.
pub const TURN: i32 = 1280;
pub const HOUR: i32 = TURN * 60;
pub const DAY12: i32 = HOUR * 12;
/// Units from one pair of magnets to the next.
pub const PAIR: i32 = 256;
/// Milliseconds in twelve hours.
pub const MS12: u32 = 43_200_000;

/// Teeth: the cage drives the third wheel, that one the centre wheel, and so on.
pub const TEETH: [(u32, u32); 4] = [(10, 75), (10, 80), (12, 36), (10, 40)];

/// Units for a time of day in milliseconds.
pub fn units_at(ms: u32) -> i32 {
    ((ms % MS12) as u64 * TURN as u64 / 60_000) as i32
}

/// The first millisecond that belongs to these units.
pub fn ms_at(units: i32) -> u32 {
    (units.rem_euclid(DAY12) as u64 * 60_000).div_ceil(TURN as u64) as u32
}

/// The short way round the twelve hours, never more than six.
pub fn shortest(from: i32, to: i32) -> i32 {
    let d = (to - from).rem_euclid(DAY12);
    if d > DAY12 / 2 {
        d - DAY12
    } else {
        d
    }
}

/// Half the width of the minute mark in the reference model.
pub const MARK: i32 = 320;

/// Does the minute mark show here? It passes once an hour.
pub fn minute_mark(u: i32) -> bool {
    let r = u.rem_euclid(HOUR);
    r.min(HOUR - r) <= MARK
}

/// Does the hour mark show here? It passes once in twelve hours.
pub fn hour_mark(u: i32) -> bool {
    let r = u.rem_euclid(DAY12);
    r.min(DAY12 - r) <= 9600
}

/// Currents for a place of the cage, -127 to 127: cosine and sine.
pub fn currents(u: i32) -> (i32, i32) {
    let a = u.rem_euclid(PAIR) as f32 * (core::f32::consts::TAU / PAIR as f32);
    let r = |x: f32| (if x < 0.0 { x - 0.5 } else { x + 0.5 }) as i32;
    (r(127.0 * cos(a)), r(127.0 * sin(a)))
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum State {
    /// Nobody knows where the hands are.
    Search,
    /// On the way to the time.
    Go,
    /// The hands show the time.
    Run,
}

/// What the reference model sees in one step.
#[derive(Clone, Copy, Default)]
pub struct Seen {
    pub minute: bool,
    pub hour: bool,
    pub phase: Option<i32>,
}

/// 2.56 units a millisecond = 120 turns a minute.
pub const FAST: f32 = 2.56;
const PULL: f32 = 0.004;

/// Where the cage is and how it gets to where it should be.
#[derive(Clone)]
pub struct Movement {
    /// The place, 0 to 921,599.
    pub pos: i32,
    pub state: State,
    pub speed: f32,
    /// The fastest it may go, normally [`FAST`].
    pub top: f32,
    rest: f32,
}

impl Movement {
    pub const fn new(saved: Option<i32>) -> Self {
        match saved {
            Some(p) => Movement { pos: p.rem_euclid(DAY12), state: State::Go, speed: 0.0, top: FAST, rest: 0.0 },
            None => Movement { pos: 0, state: State::Search, speed: 0.0, top: FAST, rest: 0.0 },
        }
    }

    /// The sensors of the cage give the place inside one pair of magnets
    /// (0 to 255) exactly: pull the count onto it.
    pub fn fit(&mut self, phase: i32) -> i32 {
        let d = self.slip(phase);
        self.pos = (self.pos + d).rem_euclid(DAY12);
        d
    }

    /// How far the cage is from where the count says, -128 to 127.
    pub fn slip(&self, phase: i32) -> i32 {
        (phase - self.pos + 128).rem_euclid(PAIR) - 128
    }

    /// The marks have been read: this is where the hands are.
    pub fn found(&mut self, pos: i32) {
        self.pos = pos.rem_euclid(DAY12);
        self.state = State::Go;
    }

    /// One step of `dt` milliseconds. Returns the units to turn in it.
    pub fn tick(&mut self, now: u32, dt: f32, seen: Seen) -> i32 {
        if self.state == State::Search && seen.hour && seen.minute {
            // coming from below, the mark starts MARK units before 12:00
            self.found(DAY12 - MARK);
            if let Some(p) = seen.phase {
                self.fit(p);
            }
        }
        let mut want = self.top;
        if self.state != State::Search {
            let d = shortest(self.pos, units_at(now));
            if d.abs() < 8 && self.speed < 0.1 {
                self.state = State::Run;
                self.pos = (self.pos + d).rem_euclid(DAY12);
                self.speed = 0.0;
                return d;
            }
            self.state = State::Go;
            let brake = sqrt(2.0 * PULL * d.abs() as f32);
            want = if d == 0 { 0.0 } else { brake.min(self.top) * d.signum() as f32 };
        }
        self.turn(want, dt)
    }

    /// Speeds up or slows down towards `want`, and turns.
    pub fn turn(&mut self, want: f32, dt: f32) -> i32 {
        self.speed += (want - self.speed).clamp(-PULL * dt, PULL * dt);
        let way = self.speed * dt + self.rest;
        let s = way as i32;
        self.rest = way - s as f32;
        self.pos = (self.pos + s).rem_euclid(DAY12);
        s
    }
}
