//! The whole clock on the imitated board: starting, the crown, fingers, power cuts.
use geartrain_bench::{Bench, Build};
use geartrain_movement::*;

struct Dice(u32);
impl Dice {
    fn roll(&mut self, n: i32) -> i32 {
        self.0 = self.0.wrapping_mul(1_103_515_245).wrapping_add(12_345);
        ((self.0 >> 8) % n as u32) as i32
    }
}

struct Room {
    clock: Clock,
    bench: Bench,
    ms: u64,
}
impl Room {
    fn new(build: Build, cage: i64, time: u32, saved: Option<i32>, zero: Zero) -> Room {
        Room { clock: Clock::new(time, saved, zero), bench: Bench::new(build, cage), ms: 0 }
    }
    fn step(&mut self, crown: Crown) -> Drive {
        let s = self.bench.sensors();
        let d = self.clock.tick(1.0, s, crown);
        self.bench.step(d);
        self.ms += 1;
        d
    }
    fn run(&mut self, ms: u32) {
        for _ in 0..ms {
            self.step(Crown::default());
        }
    }
    /// Until the hands show the time. Returns the minutes it took.
    fn settle(&mut self) -> f32 {
        let from = self.ms;
        while self.clock.mode() != Mode::Run {
            self.step(Crown::default());
            assert!(self.ms - from < 10 * 60_000, "ten minutes, still {:?} at {:?}", self.clock.mode(), self.clock.place());
        }
        let took = (self.ms - from) as f32 / 60_000.0;
        self.run(3000);
        took
    }
    fn turn(&mut self, steps: i32, down: bool) {
        for _ in 0..steps.abs() {
            self.step(Crown { steps: steps.signum(), down });
            for _ in 0..40 {
                self.step(Crown { steps: 0, down });
            }
        }
    }
    fn hold(&mut self) {
        for _ in 0..CROWN_HOLD + 100 {
            self.step(Crown { steps: 0, down: true });
        }
        self.run(2000);
    }
    /// Hands against the time of the clock, in units, and the white mark against its second.
    fn error(&self) -> (i32, i32) {
        let want = units_at(self.clock.time());
        let s = (self.bench.second() - want + TURN / 2).rem_euclid(TURN) - TURN / 2;
        (shortest(want, self.bench.hands()), s)
    }
}

fn some_build(d: &mut Dice) -> Build {
    Build { white: d.roll(TURN), twelve: d.roll(DAY12), minute_mark: d.roll(1200) - 600, hour_mark: d.roll(16_000) - 8000, friction: 100.0 + d.roll(130) as f32, magnets: 0.75 + d.roll(35) as f32 * 0.01 }
}

#[test]
fn a_clock_just_built_finds_twelve_and_learns_its_zero() {
    let mut d = Dice(7);
    let (mut longest, mut again) = (0f32, 0f32);
    for i in 0..60 {
        let b = some_build(&mut d);
        let at = d.roll(DAY12) as i64;
        let mut r = Room::new(b, at, 0, None, Zero::default());
        longest = longest.max(r.settle());
        let (hands, _) = r.error();
        assert!(hands.abs() < TURN + 700, "{i}: the hands are {hands} units off before anything was learnt");
        // the crown is pushed for three seconds, the white mark is set to 60, and it is pushed again
        r.hold();
        assert_eq!(r.clock.mode(), Mode::Stopped);
        r.turn(1, false);
        r.run(300);
        for _ in 0..80 {
            let s = (r.bench.second() + TURN / 2).rem_euclid(TURN) - TURN / 2;
            if s.abs() <= 12 {
                break;
            }
            r.turn(-s.signum(), false);
            r.run(300);
        }
        r.hold();
        let zero = r.clock.take_learnt().expect("learnt");
        assert!(r.clock.take_set().is_some());
        r.settle();
        r.run(20_000); // until the teeth touch
        let (h0, s) = r.error();
        assert!(s.abs() < 25, "{i}: the white mark is {s} units off");
        // power off, the count is lost, the hands were moved: the marks bring everything back
        let mut q = Room::new(b, r.bench.cage + d.roll(DAY12) as i64, 36_608_000, None, zero);
        again = again.max(q.settle());
        let (h, s) = q.error();
        assert!(s.abs() < 25 && (h - h0).abs() < 30, "{i}: after the search {h} and {s}, before {h0}");
    }
    println!("longest search: {longest:.1} minutes, with a way to another time behind it {again:.1}");
    assert!(longest < 7.5 && again < 9.8);
}

#[test]
fn after_a_power_cut_it_runs_to_the_time() {
    let mut d = Dice(3);
    let mut longest = 0f32;
    for i in 0..30 {
        let b = Build { friction: 100.0 + d.roll(200) as f32, ..Build::GOOD };
        let at = d.roll(DAY12);
        // the last place that was written down is up to 64 units old
        let mut r = Room::new(b, at as i64, d.roll(DAY12) as u32 * 46, Some(at - d.roll(64)), Zero::default());
        longest = longest.max(r.settle());
        let (h, s) = r.error();
        assert!(h.abs() < 30 && s.abs() < 30, "{i}: {h} {s}");
        assert_eq!(r.clock.blocks, 0);
    }
    println!("longest way to the time: {longest:.1} minutes");
    assert!(longest < 3.1);
}

#[test]
fn it_keeps_time_for_a_day() {
    let mut r = Room::new(Build::GOOD, 500, 0, Some(500), Zero::default());
    r.settle();
    let mut worst = 0;
    for m in 0..24 * 60 {
        r.run(60_000);
        let (h, s) = r.error();
        worst = worst.max(h.abs()).max(s.abs());
        assert!(h.abs() < 25 && s.abs() < 25, "minute {m}: {h} {s} {} {}", r.clock.fixes, r.clock.blocks);
    }
    assert_eq!((r.clock.blocks, r.clock.fixes, r.clock.mode()), (0, 0, Mode::Run));
    println!("never more than {worst} of 1280 units off, that is {:.1} seconds", worst as f32 / TURN as f32 * 60.0);
}

#[test]
fn a_finger_on_the_cage_gets_no_fight() {
    let mut r = Room::new(Build::GOOD, 0, 0, Some(0), Zero::default());
    r.settle();
    r.bench.finger = true;
    let mut on = 0;
    for t in 0..180_000u32 {
        let d = r.step(Crown::default());
        on += (t > 90_000 && d.on) as u32;
    }
    assert!(r.clock.blocks > 3 && on < 30_000, "current for {on} of 90,000 ms");
    r.bench.finger = false;
    r.run(12_000);
    r.settle();
    let (h, s) = r.error();
    assert!(h.abs() < 30 && s.abs() < 30, "{h} {s}");
}

#[test]
fn pushed_hands_come_back() {
    let mut r = Room::new(Build::GOOD, 0, 0, Some(0), Zero::default());
    r.settle();
    for way in [30.0f32, -30.0, 12.0] {
        // an hour or more in a few seconds, by hand
        for _ in 0..3000 {
            r.bench.shift(way);
            r.step(Crown::default());
        }
        r.settle();
        let (h, s) = r.error();
        assert!(h.abs() < 30 && s.abs() < 30, "{way}: {h} {s}, {} fixes", r.clock.fixes);
    }
}

#[test]
fn a_wrong_count_is_found_at_the_next_mark() {
    // seven pairs of magnets lost: 84 seconds
    let mut r = Room::new(Build::GOOD, 70_000, ms_at(70_000), Some(70_000 - 7 * PAIR), Zero::default());
    r.settle();
    assert!(r.error().0.abs() > 1500);
    r.run(20 * 60_000);
    assert!(r.clock.fixes >= 1, "{:?} {:?}", r.clock.place(), r.bench.hands());
    r.settle();
    let (h, s) = r.error();
    assert!(h.abs() < 30 && s.abs() < 30, "{h} {s}");
}

#[test]
fn the_crown_sets_the_time() {
    let mut r = Room::new(Build::GOOD, 0, 0, Some(0), Zero::default());
    r.settle();
    r.turn(2, true); // two hours
    r.turn(-25, false); // back by 25 minutes
    let t = r.clock.take_set().expect("time was set");
    assert_eq!(t / 60_000, 95);
    assert!(r.clock.take_set().is_none());
    r.settle();
    let (h, s) = r.error();
    assert!(h.abs() < 30 && s.abs() < 30, "{h} {s}");
    // stop for a picture, no current, start again without a change
    r.hold();
    let place = r.bench.cage;
    for _ in 0..60_000 {
        assert!(!r.step(Crown::default()).on);
    }
    assert_eq!(r.bench.cage, place);
    r.hold();
    assert!(r.clock.take_learnt().is_none() && r.clock.take_set().is_none());
    r.settle();
    assert!(r.error().0.abs() < 30);
}

#[test]
fn the_currents_never_jump() {
    let mut r = Room::new(Build::GOOD, 90, 7_000_000, Some(77), Zero::default());
    let mut old = Drive::default();
    let mut most = 0;
    for _ in 0..200_000 {
        let d = r.step(Crown::default());
        assert!(d.a.abs() <= 540 && d.b.abs() <= 990);
        if d.on && old.on {
            most = most.max((d.a - old.a).abs()).max((d.b - old.b).abs());
        }
        old = d;
    }
    assert!(most < 80, "{most} thousandths in one millisecond");
}

#[test]
fn it_also_runs_with_the_worst_friction_and_weak_magnets() {
    let mut r = Room::new(Build { friction: 320.0, magnets: 0.9, ..Build::GOOD }, 0, 20_000_000, Some(0), Zero::default());
    r.settle();
    r.run(600_000);
    assert_eq!(r.clock.blocks, 0);
    let (h, s) = r.error();
    assert!(h.abs() < 40 && s.abs() < 40, "{h} {s}");
}

#[test]
fn the_crown_counts_clicks() {
    let mut k = Knob::new();
    let right = [(false, true), (false, false), (true, false), (true, true)];
    let mut n = 0;
    for _ in 0..24 {
        for (a, b) in right {
            for _ in 0..3 {
                n += k.read(a, b, true).steps;
            }
        }
    }
    assert_eq!(n, 24);
    for _ in 0..24 {
        for (a, b) in [(true, false), (false, false), (false, true), (true, true)] {
            n += k.read(a, b, true).steps;
        }
    }
    assert_eq!(n, 0);
    // a contact that bounces makes no click
    for i in 0..50 {
        n += k.read(i % 2 == 0, true, true).steps.abs();
    }
    k.read(true, true, true);
    assert_eq!(n, 0);
    assert!((0..9).all(|_| !k.read(true, true, false).down));
    assert!(k.read(true, true, false).down && k.read(true, true, true).down);
}
