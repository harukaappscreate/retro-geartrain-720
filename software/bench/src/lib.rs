//! An imitated clock for the program to run: the push of the windings, the
//! weight and friction of the cage, the play between the teeth, and what the
//! four sensors see. The numbers come from the scripts in `hardware/shape`
//! (`torque.py`, `coil.py`, `motor.py`). It is a calculation, not a measurement.
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

#![no_std]

mod tour;
pub use tour::Tour;

use geartrain_movement::{cos, sin, Drive, Sensors, DAY12, HOUR, PAIR, TURN};

/// How one clock was put together. No two are alike.
#[derive(Clone, Copy)]
pub struct Build {
    /// Where the white mark points up, 0 to 1279 units.
    pub white: i32,
    /// Where the hands stand at twelve, in units of the cage.
    pub twelve: i32,
    /// How far the magnet of the minute wheel is off its sensor then.
    pub minute_mark: i32,
    /// The same for the hour wheel.
    pub hour_mark: i32,
    /// Friction at the cage, in thousandths of a mN·m. 190 is expected, 320 the worst.
    pub friction: f32,
    /// Strength of the magnets, 1 = as calculated.
    pub magnets: f32,
}

impl Build {
    pub const GOOD: Build = Build { white: 0, twelve: 0, minute_mark: 0, hour_mark: 0, friction: 190.0, magnets: 1.0 };
}

pub struct Bench {
    pub build: Build,
    /// Whole units and the rest of the cage, counted without end.
    pub cage: i64,
    rest: f32,
    speed: f32,
    /// The centre wheel is dragged along by the cage, with play between them.
    centre: i64,
    /// A finger on the cage.
    pub finger: bool,
    noise: u32,
}

const PLAY: i64 = 139;
/// mN·m/1000 at the currents that the clock uses.
const PUSH: f32 = 540.0;
/// Units per ms² for a thousandth of a mN·m: the cage weighs 22 g, 4.9e-6 kg·m².
const EASE: f32 = 1e-6 / 4.9e-6 * (TURN as f32 / core::f32::consts::TAU) * 1e-6;

impl Bench {
    pub const fn new(build: Build, cage: i64) -> Self {
        Bench { build, cage, rest: 0.0, speed: 0.0, centre: cage, finger: false, noise: 1 }
    }

    /// One millisecond.
    pub fn step(&mut self, d: Drive) {
        let e = |u: f32| u * (core::f32::consts::TAU / PAIR as f32);
        let at = e(self.cage.rem_euclid(PAIR as i64) as f32 + self.rest);
        let (x, y) = if d.on { (d.a as f32 / 430.0, -d.b as f32 / 790.0) } else { (0.0, 0.0) };
        // the field stands at (x, y), the magnets want to stand there too
        let push = PUSH * self.build.magnets * (y * cos(at) - x * sin(at));
        let f = self.build.friction;
        if self.finger || (abs(self.speed) < 1e-4 && abs(push) < f) {
            self.speed = 0.0;
        } else {
            let way = if self.speed > 1e-4 || (self.speed >= -1e-4 && push > 0.0) { 1.0 } else { -1.0 };
            let v = self.speed + (push - way * f) * EASE;
            // friction stops, it never turns things round
            self.speed = if v * way < 0.0 && abs(push) < f { 0.0 } else { v };
        }
        self.shift(self.speed);
    }

    /// Something else turns the cage: a hand that is pushed, for example.
    pub fn shift(&mut self, by: f32) {
        self.rest += by;
        let whole = self.rest as i32 - (self.rest < 0.0) as i32;
        self.rest -= whole as f32;
        self.cage += whole as i64;
        self.centre = self.centre.clamp(self.cage - PLAY, self.cage + PLAY);
    }

    pub fn sensors(&mut self) -> Sensors {
        let e = (self.cage.rem_euclid(PAIR as i64) as f32 + self.rest) * (core::f32::consts::TAU / PAIR as f32);
        let deg = core::f32::consts::PI / 180.0;
        let k = 0.5 * self.build.magnets;
        // a magnet of the wheel, `r` mm from its axle, goes by at a distance of `z`
        let mark = |u: i64, round: i64, r: f32, z: f32| {
            let a = (u + round / 2).rem_euclid(round) - round / 2;
            let a = a as f32 / round as f32 * core::f32::consts::TAU;
            if abs(a) > 1.5 {
                return 0.0;
            }
            let p2 = 2.0 * r * r * (1.0 - cos(a));
            let q = z * z / (z * z + p2);
            q * q * geartrain_movement::sqrt(q) * (1.0 - p2 / (2.0 * z * z))
        };
        let hands = self.centre + PLAY - self.build.twelve as i64;
        let m = mark(hands - self.build.minute_mark as i64, HOUR as i64, 27.6, 11.4);
        let h = mark(hands - self.build.hour_mark as i64, DAY12 as i64, 11.2, 11.0);
        Sensors {
            a: k * cos(e + 59.5 * deg) + self.hiss(),
            b: k * cos(e + 119.5 * deg) + self.hiss(),
            minute: 0.47 * m + self.hiss(),
            hour: 0.52 * h + self.hiss(),
        }
    }

    fn hiss(&mut self) -> f32 {
        self.noise = self.noise.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
        ((self.noise >> 16) as f32 / 65536.0 - 0.5) * 0.012
    }

    /// The cage in turns, with the part of a unit too.
    pub fn turns(&self) -> f64 {
        (self.cage as f64 + self.rest as f64) / TURN as f64
    }
    /// Where the white mark points, 0 to 1279, 0 = up.
    pub fn second(&self) -> i32 {
        (self.cage - self.build.white as i64).rem_euclid(TURN as i64) as i32
    }
    /// What the two hands show, 0 to 921,599.
    pub fn hands(&self) -> i32 {
        (self.centre + PLAY - self.build.twelve as i64).rem_euclid(DAY12 as i64) as i32
    }
}

fn abs(x: f32) -> f32 {
    if x < 0.0 {
        -x
    } else {
        x
    }
}
