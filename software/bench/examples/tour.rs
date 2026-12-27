//! Writes down the walk of `Tour`. `firmware/tools/run_qemu.py` compares it with the firmware.
fn main() {
    let mut t = geartrain_bench::Tour::new();
    let mut s = String::new();
    while t.step(&mut s) {}
    print!("{s}");
}
