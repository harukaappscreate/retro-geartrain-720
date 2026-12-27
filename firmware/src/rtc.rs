//! The RV-3032-C7. It keeps the time while the plug is out, on a small
//! capacitor, and two things more: its 16 bytes of RAM know where the hands
//! stand, its EEPROM knows the zero of this clock. So the flash of the
//! ESP32-S3 is never written.
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

use esp_hal::gpio::{Input, InputConfig, Pull};
use esp_hal::i2c::master::{Config, I2c, SoftwareTimeout};
use esp_hal::peripherals as p;
use esp_hal::time::{Duration, Rate};
use esp_hal::Blocking;
use geartrain_movement::{shortest, Zero, DAY12};

const CHIP: u8 = 0x51;
const SECONDS: u8 = 0x01;
const STATUS: u8 = 0x0D;
const TEMPERATURE: u8 = 0x0E; // bit 2: the EEPROM is busy
const CONTROL1: u8 = 0x10;
const EE_ADDRESS: u8 = 0x3D;
const RAM: u8 = 0x40;
const POWER: u8 = 0xC0;
const EEPROM: u8 = 0xCB;
/// No clock output, switch to the capacitor when the supply falls below it,
/// and charge it from the supply through 0.6 kOhm and a diode.
const POWER_SET: u8 = 0x51;
const MARK: u8 = 0x72;

pub struct Rtc {
    i2c: I2c<'static, Blocking>,
    int: Input<'static>,
    was_low: bool,
    pub here: bool,
    /// It had no power for too long: neither the time nor the place is known.
    pub empty: bool,
    turn: u8,
    kept: Option<i32>,
    /// Bytes for the EEPROM. Each takes 5 ms, and the clock does not wait for it.
    queue: [(u8, u8); 8],
    waiting: usize,
    pause: u8,
}

fn bcd(x: u8) -> u8 {
    x / 10 << 4 | x % 10
}
fn number(x: u8) -> u32 {
    (x >> 4) as u32 * 10 + (x & 15) as u32
}
/// Four bytes and a check, for a place on the dial and a small number.
fn pack(place: i32, small: u8) -> [u8; 6] {
    let [a, b, c, _] = place.to_le_bytes();
    let sum = [MARK, a, b, c, small].iter().fold(0xA5u8, |s, x| s.rotate_left(3) ^ x);
    [MARK, a, b, c, small, sum]
}
fn unpack(x: &[u8]) -> Option<(i32, u8)> {
    let place = i32::from_le_bytes([x[1], x[2], x[3], 0]);
    (pack(place, x[4])[..] == x[..6] && place < DAY12).then_some((place, x[4]))
}

impl Rtc {
    pub fn new(
        i2c: p::I2C0<'static>,
        sda: p::GPIO39<'static>, // I2C_SDA
        scl: p::GPIO40<'static>, // I2C_SCL
        int: p::GPIO38<'static>, // RTC_INT
    ) -> Self {
        let c = Config::default().with_frequency(Rate::from_khz(400)).with_software_timeout(SoftwareTimeout::Transaction(Duration::from_millis(5)));
        let i2c = I2c::new(i2c, c).unwrap().with_sda(sda).with_scl(scl);
        let int = Input::new(int, InputConfig::default().with_pull(Pull::Up));
        let mut r = Rtc { i2c, int, was_low: true, here: false, empty: true, turn: 0, kept: None, queue: [(0, 0); 8], waiting: 0, pause: 0 };
        let mut s = [0];
        // the chip needs 66 ms after the power has come
        for _ in 0..40 {
            r.here = r.read(STATUS, &mut s);
            if r.here && r.idle() {
                break;
            }
            esp_hal::delay::Delay::new().delay_millis(5);
        }
        if r.here {
            r.empty = s[0] & 3 != 0; // PORF, VLF
            // 24 hours, a mark on INT every second, and no other alarm
            r.write(&[CONTROL1, 0, 1 << 5, 0]);
            r.write(&[STATUS, 0]);
            let mut now = [0];
            if r.read(POWER, &mut now) && now[0] != POWER_SET {
                r.write(&[POWER, POWER_SET]);
                r.keep(POWER, &[POWER_SET]);
            }
        }
        r
    }

    fn read(&mut self, from: u8, to: &mut [u8]) -> bool {
        self.i2c.write_read(CHIP, &[from], to).is_ok()
    }
    fn write(&mut self, bytes: &[u8]) -> bool {
        self.i2c.write(CHIP, bytes).is_ok()
    }
    fn idle(&mut self) -> bool {
        let mut t = [0];
        self.read(TEMPERATURE, &mut t) && t[0] & 4 == 0
    }

    /// Milliseconds since twelve.
    pub fn time(&mut self) -> Option<u32> {
        let mut t = [0; 4];
        let ok = self.read(0, &mut t) && t[1] < 0x60 && t[2] < 0x60 && t[3] < 0x24;
        ok.then(|| ((number(t[3]) % 12 * 60 + number(t[2])) * 60 + number(t[1])) * 1000 + number(t[0]) * 10)
    }
    pub fn set(&mut self, ms: u32) {
        let s = ms / 1000;
        self.write(&[SECONDS, bcd((s % 60) as u8), bcd((s / 60 % 60) as u8), bcd((s / 3600 % 12) as u8)]);
    }
    /// True once, when a new second begins.
    pub fn second(&mut self) -> bool {
        let low = self.int.is_low();
        let begins = low && !self.was_low;
        self.was_low = low;
        begins
    }

    /// The place of the hands: two copies, and the newer one that is whole counts.
    pub fn place(&mut self) -> Option<i32> {
        let mut m = [0; 16];
        if self.empty || !self.read(RAM, &mut m) {
            return None;
        }
        let (a, b) = (unpack(&m[..8]), unpack(&m[8..]));
        let newest = match (a, b) {
            (Some(x), Some(y)) => Some(if y.1.wrapping_sub(x.1) < 128 { y } else { x }),
            (x, y) => x.or(y),
        };
        newest.map(|(place, turn)| {
            self.turn = turn;
            place
        })
    }
    /// Writes the place down when the cage has moved by 64 units, a twentieth of a turn.
    pub fn follow(&mut self, place: Option<i32>) {
        let Some(place) = place else { return };
        if self.kept.is_some_and(|k| shortest(k, place).abs() < 64) {
            return;
        }
        self.kept = Some(place);
        self.turn = self.turn.wrapping_add(1);
        let mut m = [0; 7];
        m[0] = RAM + 8 * (self.turn & 1);
        m[1..].copy_from_slice(&pack(place, self.turn));
        self.write(&m);
    }

    /// The zero of this clock, learnt with the crown.
    pub fn zero(&mut self) -> Option<Zero> {
        let mut z = [0; 6];
        for (i, b) in z.iter_mut().enumerate() {
            // one byte at a time: address, then the order to read
            if !(self.write(&[CONTROL1, 4]) && self.write(&[EE_ADDRESS, EEPROM + i as u8]) && self.write(&[EE_ADDRESS + 2, 0x22])) {
                return None;
            }
            esp_hal::delay::Delay::new().delay_millis(2);
            let mut one = [0];
            if !self.read(EE_ADDRESS + 1, &mut one) {
                return None;
            }
            *b = one[0];
        }
        self.write(&[CONTROL1, 0]);
        unpack(&z).map(|(mark, phase)| Zero { mark, phase: phase as i32 })
    }
    pub fn learn(&mut self, z: Zero) {
        self.keep(EEPROM, &pack(z.mark, z.phase as u8));
    }

    fn keep(&mut self, at: u8, bytes: &[u8]) {
        for (i, b) in bytes.iter().enumerate() {
            if self.waiting < self.queue.len() {
                self.queue[self.waiting] = (at + i as u8, *b);
                self.waiting += 1;
            }
        }
    }
    /// Call it every millisecond: writes one byte of the EEPROM at a time.
    pub fn work(&mut self) {
        if self.pause > 0 {
            self.pause -= 1;
            if self.pause == 0 && self.waiting == 0 {
                self.write(&[CONTROL1, 0]);
            }
            return;
        }
        if self.waiting == 0 || !self.idle() {
            return;
        }
        let (at, byte) = self.queue[0];
        if self.write(&[CONTROL1, 4]) && self.write(&[EE_ADDRESS, at, byte]) && self.write(&[EE_ADDRESS + 2, 0x21]) {
            self.queue.copy_within(1.., 0);
            self.waiting -= 1;
            self.pause = 10;
        }
    }
}
