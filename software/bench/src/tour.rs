//! A walk through everything the clock can do, on the imitated board: it is
//! new, looks for twelve o'clock, its white mark is set, somebody sets the
//! time, holds the cage, and pulls the plug. The firmware in QEMU and the
//! computer both take it, and have to write the same lines.
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

use crate::{Bench, Build};
use core::fmt::{Result, Write};
use geartrain_movement::{Clock, Crown, Mode, Zero, TURN};

pub struct Tour {
    clock: Clock,
    bench: Bench,
    zero: Zero,
    act: u8,
    ms: u32,
    at: u32,
}

/// One of the many ways to put it together.
const BUILD: Build = Build { white: 333, twelve: 500_123, minute_mark: 40, hour_mark: -3000, friction: 210.0, magnets: 0.97 };

impl Default for Tour {
    fn default() -> Self {
        Self::new()
    }
}

impl Tour {
    pub const fn new() -> Self {
        Tour { clock: Clock::new(0, None, Zero { mark: 0, phase: 0 }), bench: Bench::new(BUILD, 777_777), zero: Zero { mark: 0, phase: 0 }, act: 0, ms: 0, at: 0 }
    }

    fn next(&mut self) {
        self.act += 1;
        self.at = self.ms;
    }

    fn say(&self, out: &mut dyn Write, what: &str) -> Result {
        let (hand, white, t) = (self.bench.hands() * 10 / TURN, self.bench.second() * 60 / TURN, self.clock.time() / 1000);
        let (h, m, tenth) = (hand / 600, hand / 10 % 60, hand % 10);
        writeln!(out, "{:4}.{:03} s  clock {:02}:{:02}:{:02}  hands {h:02}:{m:02}.{tenth}  white mark {white:02}  cage {:7}  {what}", self.ms / 1000, self.ms % 1000, t / 3600, t / 60 % 60, t % 60, self.bench.cage)
    }

    /// One millisecond. False when the walk is over.
    pub fn step(&mut self, out: &mut dyn Write) -> bool {
        let since = self.ms - self.at;
        let mut crown = Crown::default();
        let running = self.clock.mode() == Mode::Run;
        match self.act {
            0 => {
                let _ = self.say(out, "new, looks for twelve o'clock");
                self.next();
            }
            1 if running => {
                let _ = self.say(out, "found");
                self.next();
            }
            // pushed for three seconds: it stops
            2 | 4 | 9 | 11 => {
                crown.down = since < 3100;
                if since > 5000 {
                    let _ = self.say(out, if self.clock.mode() == Mode::Stopped { "stopped with the crown" } else { "started with the crown" });
                    self.next();
                }
            }
            // turned until the white mark points up
            3 => {
                let s = (self.bench.second() + TURN / 2).rem_euclid(TURN) - TURN / 2;
                if since % 400 == 0 {
                    if s.abs() <= 12 {
                        // and the minute hand is turned on its axle until it stands on a line
                        let off = (self.bench.hands() + TURN / 2).rem_euclid(TURN) - TURN / 2;
                        self.bench.build.twelve += off;
                        self.bench.build.minute_mark -= off;
                        self.bench.build.hour_mark -= off;
                        let _ = self.say(out, "white mark up, minute hand on a line");
                        self.next();
                    } else {
                        crown.steps = -s.signum();
                    }
                }
            }
            5 => {
                if let Some(z) = self.clock.take_learnt() {
                    self.zero = z;
                    let _ = writeln!(out, "learnt: mark {} phase {}", z.mark, z.phase);
                }
                self.next();
            }
            // pushed and turned: ten hours; then nine minutes
            6 => {
                crown.down = since < 1200;
                crown.steps = (since % 100 == 50 && !(1000..1200).contains(&since) && since < 2100) as i32;
                if since > 2500 && running {
                    let _ = self.say(out, "time set");
                    self.next();
                }
            }
            7 => {
                self.bench.finger = since < 70_000;
                if self.clock.mode() == Mode::Rest && since % 5000 == 0 {
                    let _ = self.say(out, "somebody holds the cage: no current");
                }
                if since > 75_000 && running {
                    let _ = self.say(out, "free again");
                    self.next();
                }
            }
            // a hand is pushed forward by almost an hour
            8 => {
                if since < 2500 {
                    self.bench.shift(28.0);
                }
                if since > 3000 && running {
                    let _ = self.say(out, "a hand was pushed, and it came back");
                    self.next();
                }
            }
            10 if since > 20_000 => {
                let _ = self.say(out, "still stopped");
                self.next();
            }
            12 if running => {
                // the plug is pulled for an hour. The clock chip keeps time and place
                let _ = self.say(out, "the plug is pulled for an hour");
                let _ = writeln!(out, "blocks {} fixes {}", self.clock.blocks, self.clock.fixes);
                let place = self.clock.place();
                self.clock = Clock::new(self.clock.time() + 3_600_000, place, self.zero);
                self.next();
            }
            13 if since > 2000 && running => {
                let _ = self.say(out, "plugged in, and right again");
                self.next();
            }
            14 if since > 60_000 => {
                let _ = self.say(out, "one minute later");
                self.next();
            }
            15 => {
                let _ = writeln!(out, "END blocks {} fixes {}", self.clock.blocks, self.clock.fixes);
                return false;
            }
            _ => {}
        }
        let s = self.bench.sensors();
        let d = self.clock.tick(1.0, s, crown);
        self.bench.step(d);
        self.ms += 1;
        true
    }

    pub fn ms(&self) -> u32 {
        self.ms
    }
}
