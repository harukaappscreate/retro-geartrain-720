//! Sine and its relatives, because `core` has none. Good to about 1e-6.

use core::f32::consts::{FRAC_PI_2, PI, TAU};

pub fn sin(x: f32) -> f32 {
    let mut a = x - ((x / TAU) as i32) as f32 * TAU;
    if a > PI {
        a -= TAU;
    } else if a < -PI {
        a += TAU;
    }
    if a > FRAC_PI_2 {
        a = PI - a;
    } else if a < -FRAC_PI_2 {
        a = -PI - a;
    }
    let q = a * a;
    a * (1.0 - q / 6.0 * (1.0 - q / 20.0 * (1.0 - q / 42.0 * (1.0 - q / 72.0 * (1.0 - q / 110.0)))))
}

pub fn cos(x: f32) -> f32 {
    sin(x + FRAC_PI_2)
}

pub fn sqrt(x: f32) -> f32 {
    if x <= 0.0 {
        return 0.0;
    }
    // a first guess from the exponent, then Newton
    let mut y = f32::from_bits((x.to_bits() >> 1) + 0x1fbd_1df5);
    for _ in 0..3 {
        y = 0.5 * (y + x / y);
    }
    y
}

pub fn atan2(y: f32, x: f32) -> f32 {
    let (a, b) = (x.abs(), y.abs());
    if a + b == 0.0 {
        return 0.0;
    }
    let (n, d, flip) = if b > a { (a, b, true) } else { (b, a, false) };
    let mut t = n / d;
    // 45 degrees are folded to 22.5, where the series is short
    let fold = t > 0.414_213_56;
    if fold {
        t = (t - 1.0) / (t + 1.0);
    }
    let q = t * t;
    let mut r = t * (1.0 - q * (1.0 / 3.0 - q * (0.2 - q * (1.0 / 7.0 - q * (1.0 / 9.0 - q / 11.0)))));
    if fold {
        r += PI / 4.0;
    }
    if flip {
        r = FRAC_PI_2 - r;
    }
    if x < 0.0 {
        r = PI - r;
    }
    if y < 0.0 {
        -r
    } else {
        r
    }
}
