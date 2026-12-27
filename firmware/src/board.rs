//! Motor, sensors and crown. The names behind the pins are the nets of the
//! schematic (tools/check_pins.py compares them).
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

#[cfg(not(feature = "blind"))]
use esp_hal::analog::adc::{Adc, AdcCalCurve, AdcConfig, AdcPin, Attenuation};
use esp_hal::gpio::{Input, InputConfig, Level, Output, OutputConfig, Pull};
use esp_hal::mcpwm::operator::{PwmPin, PwmPinConfig};
use esp_hal::mcpwm::{timer::PwmWorkingMode, McPwm, PeripheralClockConfig};
use esp_hal::peripherals as p;
use esp_hal::time::Rate;
#[cfg(not(feature = "blind"))]
use esp_hal::Blocking;
use geartrain_movement::{Crown, Drive, Knob, Sensors};

/// 40 MHz / 1600 = 25 kHz, above what anybody can hear.
const TOP: u16 = 1600;

/// The DRV8833. Current goes one way while its first input is high, the other
/// way while the second one is.
pub struct Motor {
    a1: PwmPin<'static, p::MCPWM0<'static>, 0, true>,
    a2: PwmPin<'static, p::MCPWM0<'static>, 0, false>,
    b1: PwmPin<'static, p::MCPWM0<'static>, 1, true>,
    b2: PwmPin<'static, p::MCPWM0<'static>, 1, false>,
    sleep: Output<'static>,
    fault: Input<'static>,
}
impl Motor {
    #[allow(clippy::too_many_arguments)]
    pub fn new(
        pwm: p::MCPWM0<'static>,
        a1: p::GPIO13<'static>,    // MOT_AIN1
        a2: p::GPIO12<'static>,    // MOT_AIN2
        b1: p::GPIO47<'static>,    // MOT_BIN1
        b2: p::GPIO48<'static>,    // MOT_BIN2
        sleep: p::GPIO21<'static>, // MOT_SLEEP
        fault: p::GPIO14<'static>, // MOT_FAULT
    ) -> Self {
        let clock = PeripheralClockConfig::with_frequency(Rate::from_mhz(40)).unwrap();
        let mut m = McPwm::new(pwm, clock);
        m.operator0.set_timer(&m.timer0);
        m.operator1.set_timer(&m.timer0);
        let (mut a1, mut a2) = m.operator0.with_pins(a1, PwmPinConfig::UP_ACTIVE_HIGH, a2, PwmPinConfig::UP_ACTIVE_HIGH);
        let (mut b1, mut b2) = m.operator1.with_pins(b1, PwmPinConfig::UP_ACTIVE_HIGH, b2, PwmPinConfig::UP_ACTIVE_HIGH);
        a1.set_timestamp(0);
        a2.set_timestamp(0);
        b1.set_timestamp(0);
        b2.set_timestamp(0);
        m.timer0.start(clock.timer_clock_with_frequency(TOP - 1, PwmWorkingMode::Increase, Rate::from_khz(25)).unwrap());
        let input = InputConfig::default().with_pull(Pull::Up);
        Motor { a1, a2, b1, b2, sleep: Output::new(sleep, Level::Low, OutputConfig::default()), fault: Input::new(fault, input) }
    }

    pub fn drive(&mut self, d: Drive) {
        let t = |x: i32| (x.clamp(0, 1000) * TOP as i32 / 1000) as u16;
        self.a1.set_timestamp(t(d.a));
        self.a2.set_timestamp(t(-d.a));
        self.b1.set_timestamp(t(d.b));
        self.b2.set_timestamp(t(-d.b));
        self.sleep.set_level(d.on.into());
    }

    /// Too hot, or too much current. The chip has switched itself off.
    pub fn fault(&self) -> bool {
        self.sleep.is_set_high() && self.fault.is_low()
    }
}

#[cfg(not(feature = "blind"))]
type Pin<T> = AdcPin<T, p::ADC1<'static>, AdcCalCurve<p::ADC1<'static>>>;

/// QEMU has no ADC, and the calibration would wait for it for ever.
#[cfg(feature = "blind")]
pub struct Eyes;
#[cfg(feature = "blind")]
impl Eyes {
    pub fn new(_: p::ADC1<'static>, _: p::GPIO4<'static>, _: p::GPIO5<'static>, _: p::GPIO6<'static>, _: p::GPIO7<'static>) -> Self {
        Eyes
    }
    pub fn read(&mut self) -> Sensors {
        Sensors::default()
    }
}

/// The four DRV5055. Each gives half of the supply when there is no magnet.
#[cfg(not(feature = "blind"))]
pub struct Eyes {
    adc: Adc<'static, p::ADC1<'static>, Blocking>,
    a: Pin<p::GPIO4<'static>>,
    b: Pin<p::GPIO5<'static>>,
    minute: Pin<p::GPIO6<'static>>,
    hour: Pin<p::GPIO7<'static>>,
}
#[cfg(not(feature = "blind"))]
impl Eyes {
    pub fn new(
        adc: p::ADC1<'static>,
        a: p::GPIO4<'static>,      // HALL_A
        b: p::GPIO5<'static>,      // HALL_B
        minute: p::GPIO6<'static>, // HALL_MIN
        hour: p::GPIO7<'static>,   // HALL_HOUR
    ) -> Self {
        let mut set = AdcConfig::new();
        let a = set.enable_pin_with_cal(a, Attenuation::_11dB);
        let b = set.enable_pin_with_cal(b, Attenuation::_11dB);
        let minute = set.enable_pin_with_cal(minute, Attenuation::_11dB);
        let hour = set.enable_pin_with_cal(hour, Attenuation::_11dB);
        Eyes { adc: Adc::new(adc, set), a, b, minute, hour }
    }

    pub fn read(&mut self) -> Sensors {
        // millivolts, with 1650 in the middle
        let v = |mv: u16| (mv as f32 - 1650.0) / 1650.0;
        Sensors {
            a: v(wait(|| self.adc.read_oneshot(&mut self.a))),
            b: v(wait(|| self.adc.read_oneshot(&mut self.b))),
            minute: v(wait(|| self.adc.read_oneshot(&mut self.minute))),
            hour: v(wait(|| self.adc.read_oneshot(&mut self.hour))),
        }
    }
}
/// Waits for the ADC, some microseconds.
#[cfg(not(feature = "blind"))]
fn wait<E>(mut f: impl FnMut() -> Result<u16, E>) -> u16 {
    for _ in 0..10_000 {
        if let Ok(v) = f() {
            return v;
        }
    }
    1650
}

/// The knob on the side.
pub struct Contacts {
    a: Input<'static>,
    b: Input<'static>,
    push: Input<'static>,
    knob: Knob,
}
impl Contacts {
    pub fn new(
        a: p::GPIO9<'static>,     // CROWN_A
        b: p::GPIO10<'static>,    // CROWN_B
        push: p::GPIO11<'static>, // CROWN_S
    ) -> Self {
        let up = InputConfig::default().with_pull(Pull::Up);
        Contacts { a: Input::new(a, up), b: Input::new(b, up), push: Input::new(push, up), knob: Knob::new() }
    }

    pub fn read(&mut self) -> Crown {
        self.knob.read(self.a.is_high(), self.b.is_high(), self.push.is_high())
    }
}
