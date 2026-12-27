//! From the three contacts of the crown to whole steps.
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

use crate::Crown;

/// Reads the knob a thousand times a second. One click is one full round of
/// the two contacts, and at rest both are open.
#[derive(Clone)]
pub struct Knob {
    old: u8,
    quarters: i32,
    down: bool,
    same: u8,
}

impl Default for Knob {
    fn default() -> Self {
        Self::new()
    }
}

impl Knob {
    pub const fn new() -> Self {
        Knob { old: 3, quarters: 0, down: false, same: 0 }
    }

    /// The levels of the three pins, true = high = open.
    pub fn read(&mut self, a: bool, b: bool, push: bool) -> Crown {
        let new = (a as u8) << 1 | b as u8;
        // 11 -> 01 -> 00 -> 10 -> 11 is one click to the right
        const WAY: [i32; 16] = [0, -1, 1, 0, 1, 0, 0, -1, -1, 0, 0, 1, 0, 1, -1, 0];
        self.quarters += WAY[(self.old << 2 | new) as usize];
        self.old = new;
        let mut steps = 0;
        if new == 3 {
            // two quarters are enough: the other two may have been too fast to see
            steps = if self.quarters >= 2 {
                1
            } else if self.quarters <= -2 {
                -1
            } else {
                0
            };
            self.quarters = 0;
        }
        // the push contact has to stay the same for 10 ms
        if push == self.down {
            self.same += 1;
            if self.same >= 10 {
                self.down = !push;
                self.same = 0;
            }
        } else {
            self.same = 0;
        }
        Crown { steps, down: self.down }
    }
}
