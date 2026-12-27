//! The answers of the first draft in JavaScript (`hardware/data/movement.js`).
use geartrain_movement::*;
use serde_json::Value;

fn all() -> Value {
    serde_json::from_str(include_str!("../../../hardware/data/test_vectors.json")).unwrap()
}
fn rows(v: &Value, name: &str) -> Vec<Vec<i64>> {
    let one = |x: &Value| x.as_i64().unwrap_or_else(|| x.as_bool().unwrap() as i64);
    v[name].as_array().unwrap().iter().map(|r| r.as_array().unwrap().iter().map(one).collect()).collect()
}

#[test]
fn whole_numbers_are_the_same() {
    let v = all();
    assert_eq!((v["units_per_turn"].as_i64(), v["units_per_12h"].as_i64()), (Some(TURN as i64), Some(DAY12 as i64)));
    for r in rows(&v, "unitsAt") {
        assert_eq!(units_at(r[0] as u32) as i64, r[1], "units_at {r:?}");
    }
    for r in rows(&v, "shortest") {
        assert_eq!(shortest(r[0] as i32, r[1] as i32) as i64, r[2], "shortest {r:?}");
    }
    for r in rows(&v, "currents") {
        let (a, b) = currents(r[0] as i32);
        assert!((a as i64 - r[1]).abs() <= 1 && (b as i64 - r[2]).abs() <= 1, "currents {r:?} {a} {b}");
    }
    for r in rows(&v, "marks") {
        assert_eq!((minute_mark(r[0] as i32) as i64, hour_mark(r[0] as i32) as i64), (r[1], r[2]), "marks {r:?}");
    }
}

#[test]
fn starting_up_is_the_same() {
    for s in all()["startup"].as_array().unwrap() {
        let n = |k: &str| s[k].as_i64().unwrap();
        let (mut real, mut ms, mut i) = (n("real0") as i32, n("now_ms") as u32, 0);
        let mut m = Movement::new(s["saved"].as_i64().map(|x| x as i32));
        let mut log = s["pos_at_tick"].as_array().unwrap().iter();
        let mut next = log.next();
        while m.state != State::Run && i < 120_000 {
            real += m.tick(ms, 10.0, Seen { minute: minute_mark(real), hour: hour_mark(real), phase: Some(real.rem_euclid(PAIR)) });
            ms += 10;
            i += 1;
            if let Some(l) = next.filter(|l| l[0].as_i64() == Some(i)) {
                let d = shortest(m.pos, (l[1].as_i64().unwrap() as i32).rem_euclid(DAY12));
                assert!(d.abs() <= 16, "after {i} steps {d} apart");
                next = log.next();
            }
        }
        assert!((i - n("ticks")).abs() <= 5, "{i} steps, not {}", n("ticks"));
        assert!(shortest(m.pos, n("final_pos_mod") as i32).abs() <= 16 && shortest(real, n("final_real_mod") as i32).abs() <= 16);
    }
}

#[test]
fn every_minute_of_twelve_hours() {
    for m in 0..720 {
        let u = units_at(m * 60_000);
        assert_eq!((u / HOUR, u % HOUR / TURN, u % TURN), (m as i32 / 60, m as i32 % 60, 0));
        assert_eq!(ms_at(u), m * 60_000);
    }
    let [a, b, c, d] = TEETH;
    assert_eq!((a.1 * b.1, a.0 * b.0 * 60), (6000, 6000));
    assert_eq!((c.1 * d.1, c.0 * d.0 * 12), (1440, 1440));
}

#[test]
fn sines_are_good_enough() {
    for i in -2000i32..2000 {
        let x = i as f32 * 0.01;
        assert!((sin(x) - x.sin()).abs() < 2e-5 && (cos(x) - x.cos()).abs() < 2e-5, "{x}");
        let (y, z) = (x.sin(), x.cos());
        assert!((atan2(y, z) - y.atan2(z)).abs() < 1e-4, "{x}");
        assert!((sqrt(i.abs() as f32) - (i.abs() as f32).sqrt()).abs() < 1e-3);
    }
}
