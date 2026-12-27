//! RETRO GEARTRAIN 720: the firmware.
//!
//! A thousand times a second: look at the four sensors and the crown, ask the
//! movement what to do, and set the currents in the board. What the movement
//! does is in ../software/movement, the same as on the browser page.
//!
//! Text on the USB port and on GPIO 43 and 44 (115200 baud) tells what goes on.
//! The time can be typed there too: 10:08 and Enter. `?` asks how things are.
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

#![no_std]
#![no_main]

#[cfg(not(feature = "bare"))]
mod board;
#[cfg(not(feature = "bare"))]
mod rtc;
mod serial;

use core::fmt::Write as _;
use esp_hal::clock::CpuClock;
use esp_hal::main;
use esp_hal::time::Instant;
use serial::Serial;

esp_bootloader_esp_idf::esp_app_desc!();

fn now() -> u64 {
    Instant::now().duration_since_epoch().as_micros()
}

#[main]
fn main() -> ! {
    let p = esp_hal::init(esp_hal::Config::default().with_cpu_clock(CpuClock::max()));
    let mut out = Serial::new(p.USB_DEVICE, p.UART0, p.GPIO43, p.GPIO44);
    let _ = write!(out, "\nRETRO GEARTRAIN 720 {}\n", env!("CARGO_PKG_VERSION"));

    #[cfg(not(feature = "bare"))]
    {
        let motor = board::Motor::new(p.MCPWM0, p.GPIO13, p.GPIO12, p.GPIO47, p.GPIO48, p.GPIO21, p.GPIO14);
        let eyes = board::Eyes::new(p.ADC1, p.GPIO4, p.GPIO5, p.GPIO6, p.GPIO7);
        let contacts = board::Contacts::new(p.GPIO9, p.GPIO10, p.GPIO11);
        let rtc = rtc::Rtc::new(p.I2C0, p.GPIO39, p.GPIO40, p.GPIO38);
        run(out, motor, eyes, contacts, rtc)
    }
    #[cfg(feature = "bare")]
    {
        // The walk through everything, on an imitated board, as fast as it goes.
        // SAFETY: used once.
        static mut TOUR: geartrain_bench::Tour = geartrain_bench::Tour::new();
        let tour = unsafe { &mut *core::ptr::addr_of_mut!(TOUR) };
        let (begin, mut longest) = (now(), 0);
        loop {
            let t = now();
            let more = tour.step(&mut out);
            longest = longest.max(now() - t);
            out.send();
            if !more {
                break;
            }
        }
        let _ = writeln!(out, "{} ms of the clock in {} ms, the longest step {longest} us", tour.ms(), (now() - begin) / 1000);
        loop {
            out.send();
        }
    }
}

#[cfg(not(feature = "bare"))]
fn run(mut out: Serial, mut motor: board::Motor, mut eyes: board::Eyes, mut contacts: board::Contacts, mut rtc: rtc::Rtc) -> ! {
    use geartrain_movement::{Clock, Drive, Mode, HOUR, TURN};
    let _ = writeln!(out, "{}", if !rtc.here { "CLOCK CHIP NOT FOUND: the time is lost with the power" } else if rtc.empty { "the clock chip was empty: it is twelve" } else { "the clock chip knows the time" });
    if rtc.empty {
        rtc.set(0);
    }
    let (time, place, zero) = (rtc.time().unwrap_or(0), rtc.place(), rtc.zero());
    let mut clock = Clock::new(time, place, zero.unwrap_or_default());
    let mut set = false;
    let (mut said, mut line, mut n) = (None, [0u8; 8], 0);
    let (mut last, mut longest, mut cool) = (now(), 0u32, 0u32);
    loop {
        let begin = now();
        let ms = ((begin - last) / 1000) as u32;
        if ms == 0 {
            out.send();
            continue;
        }
        last += ms as u64 * 1000;

        let drive = clock.tick(ms.min(50) as f32, eyes.read(), contacts.read());
        cool = cool.saturating_sub(ms);
        if motor.fault() {
            if cool == 0 {
                let _ = writeln!(out, "the motor driver switched itself off");
            }
            cool = 2000;
        }
        motor.drive(if cool > 0 { Drive::default() } else { drive });

        // the clock chip leads, except while somebody sets it
        set |= clock.take_set().is_some();
        if rtc.second() && !set {
            if let Some(t) = rtc.time() {
                clock.sync(t);
            }
        }
        if set && clock.time() % 1000 < ms {
            rtc.set(clock.time());
            set = false;
        }
        rtc.follow(clock.place());
        if let Some(z) = clock.take_learnt() {
            let _ = writeln!(out, "learnt the zero of this clock: {} {}", z.mark, z.phase);
            rtc.learn(z);
        }
        rtc.work();

        let mut tell = said != Some(clock.mode());
        match out.key() {
            Some(b'?') => tell = true,
            Some(b'\r' | b'\n') => {
                if let Some(t) = time_of(&line[..n]) {
                    clock.set_time(t);
                    tell = true;
                }
                n = 0;
            }
            Some(k) if n < line.len() => {
                line[n] = k;
                n += 1;
            }
            _ => {}
        }
        if tell {
            said = Some(clock.mode());
            let t = clock.time() / 1000;
            let what = match clock.mode() {
                Mode::Search => "looks for twelve o'clock",
                Mode::Go => "the hands run to the time",
                Mode::Run => "runs",
                Mode::Stopped => "stopped with the crown",
                Mode::Rest => "something holds the cage, no current",
            };
            let _ = write!(out, "{:02}:{:02}:{:02} {what}", t / 3600, t / 60 % 60, t % 60);
            if let Some(p) = clock.place() {
                let _ = write!(out, ", hands at {:02}:{:02}.{}", p / HOUR, p / TURN % 60, p % TURN * 10 / TURN);
            }
            let _ = writeln!(out, ", held {} times, count corrected {} times, a step took at most {longest} us", clock.blocks, clock.fixes);
            longest = 0;
        }
        longest = longest.max((now() - begin) as u32);
    }
}

/// "10:08" or "10:08:30" as milliseconds since twelve.
#[cfg(not(feature = "bare"))]
fn time_of(text: &[u8]) -> Option<u32> {
    let mut part = [0u32; 3];
    let mut i = 0;
    for c in text {
        match c {
            b'0'..=b'9' => part[i] = part[i] * 10 + (c - b'0') as u32,
            b':' if i < 2 => i += 1,
            _ => return None,
        }
    }
    (i > 0 && part[0] < 24 && part[1] < 60 && part[2] < 60).then(|| (part[0] % 12 * 3600 + part[1] * 60 + part[2]) * 1000)
}

#[panic_handler]
fn panic(info: &core::panic::PanicInfo) -> ! {
    // SAFETY: nothing else runs any more.
    let p = unsafe { esp_hal::peripherals::Peripherals::steal() };
    // no current in the windings while nobody watches it
    let _sleep = esp_hal::gpio::Output::new(p.GPIO21, esp_hal::gpio::Level::Low, esp_hal::gpio::OutputConfig::default());
    let mut out = Serial::new(p.USB_DEVICE, p.UART0, p.GPIO43, p.GPIO44);
    loop {
        let _ = writeln!(out, "\n*** PANIC: {info}");
        let t = now();
        while now() - t < 2_000_000 {
            out.send();
        }
    }
}
