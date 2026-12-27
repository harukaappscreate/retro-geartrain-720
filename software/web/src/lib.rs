//! The clock in a browser: the same movement as in the firmware, on the
//! imitated board that the tests use. The page turns the wheels by the teeth.
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

#![no_std]

use geartrain_bench::{Bench, Build};
use geartrain_movement::{ms_at, units_at, Clock, Crown, Drive, Mode, Sensors, Zero, DAY12, TURN};

const ZERO: Zero = Zero { mark: 0, phase: 0 };
static mut CLOCK: Clock = Clock::new(0, None, ZERO);
static mut BENCH: Bench = Bench::new(Build::GOOD, 0);
static mut SEEN: Sensors = Sensors { a: 0.0, b: 0.0, minute: 0.0, hour: 0.0 };
static mut DRIVE: Drive = Drive { on: false, a: 0, b: 0 };

macro_rules! the {
    // SAFETY: a page has one thread, and no function here calls another one of them.
    ($x:ident) => { unsafe { &mut *core::ptr::addr_of_mut!($x) } };
}

/// The plug goes in at `now`. The hands stand where they stood at `then`.
#[no_mangle]
pub extern "C" fn begin(now: u32, then: u32) {
    let place = units_at(then);
    *the!(BENCH) = Bench::new(Build::GOOD, place as i64);
    *the!(CLOCK) = Clock::new(now, Some(place), ZERO);
}
/// The plug goes in, and the clock chip has forgotten everything.
#[no_mangle]
pub extern "C" fn forget() {
    *the!(CLOCK) = Clock::new(0, None, ZERO);
}
/// The plug was out for a while. The hands have not moved.
#[no_mangle]
pub extern "C" fn unplug(ms: u32) {
    let c = the!(CLOCK);
    let place = c.place().or(Some((the!(BENCH).cage.rem_euclid(DAY12 as i64)) as i32));
    *c = Clock::new(c.time().wrapping_add(ms), place, ZERO);
}
/// `n` milliseconds. The crown turns in the first of them. A finger holds the cage, or pushes the hands by `push` units each time.
#[no_mangle]
pub extern "C" fn step(n: u32, crown: i32, hour: u32, finger: u32, push: f32) {
    let (c, b) = (the!(CLOCK), the!(BENCH));
    b.finger = finger != 0;
    for i in 0..n {
        let s = b.sensors();
        let d = c.tick(1.0, s, Crown { steps: if i == 0 { crown } else { 0 }, down: hour != 0 && i == 0 });
        b.step(d);
        if push != 0.0 {
            b.shift(push);
        }
        (*the!(SEEN), *the!(DRIVE)) = (s, d);
    }
}
#[no_mangle]
pub extern "C" fn set(ms: u32) {
    the!(CLOCK).set_time(ms);
}
#[no_mangle]
pub extern "C" fn time() -> u32 {
    the!(CLOCK).time()
}
/// 0 looks for twelve, 1 the hands run, 2 runs, 3 stopped, 4 no current.
#[no_mangle]
pub extern "C" fn mode() -> u32 {
    match the!(CLOCK).mode() {
        Mode::Search => 0,
        Mode::Go => 1,
        Mode::Run => 2,
        Mode::Stopped => 3,
        Mode::Rest => 4,
    }
}
/// The cage in turns since twelve o'clock.
#[no_mangle]
pub extern "C" fn cage() -> f64 {
    the!(BENCH).turns()
}
#[no_mangle]
pub extern "C" fn front() -> f32 {
    the!(DRIVE).a as f32 / 1000.0
}
#[no_mangle]
pub extern "C" fn back() -> f32 {
    the!(DRIVE).b as f32 / 1000.0
}
#[no_mangle]
pub extern "C" fn sensor(i: u32) -> f32 {
    let s = the!(SEEN);
    [s.a, s.b, s.minute, s.hour][i as usize & 3]
}
#[no_mangle]
pub extern "C" fn blocks() -> u32 {
    the!(CLOCK).blocks
}
/// For the tests of the page: whole minutes of the hands.
#[no_mangle]
pub extern "C" fn minutes() -> u32 {
    ms_at((the!(BENCH).hands() + TURN / 2).rem_euclid(DAY12)) / 60_000
}

#[cfg(target_arch = "wasm32")]
#[panic_handler]
fn panic(_: &core::panic::PanicInfo) -> ! {
    core::arch::wasm32::unreachable()
}
