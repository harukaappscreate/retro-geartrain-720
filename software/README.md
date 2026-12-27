# The movement, and an imitated clock

| Folder | |
|---|---|
| `movement` | Rust, `no_std`. From the time of day to the currents in the two windings: where the cage has to be, how the hands run to the time, how twelve o'clock is found, what the crown does, what happens when something holds the cage. It knows neither the ESP32-S3 nor the browser |
| `bench` | An imitated clock: push of the windings, weight, friction, play between the teeth, noise of the sensors. Its numbers come from the calculations in [`../hardware/shape`](../hardware/shape). `Tour` is a walk through everything the clock can do |
| `web`, `page` | The page. `web` is both of them as WebAssembly, `page/app.js` turns the wheels tooth by tooth and shows them in 3D with [three.js](https://threejs.org) |

**Counting.** One turn of the cage is 1280 units, twelve hours are 921,600. The place is always a whole number, so nothing is lost however long the clock runs.

`build.sh` runs the tests, `build.sh web` also makes `../docs/index.html`, one file with everything in it. It needs Rust, and for the page a nightly Rust with its source, Node, Python 3 with OpenCV, and `gerbv`.

| Test | |
|---|---|
| `movement/tests/vectors.rs` | The answers of the first draft in JavaScript (`../hardware/data/movement.js`) |
| `movement/tests/clock.rs` | 60 clocks, each put together differently, find twelve and learn their zero. A power cut, a day of running, a finger on the cage, pushed hands, a count that is wrong, the crown, the worst friction with weak magnets |
| `page/test_page.py` | Uses the finished page like a person, in the size of a computer and of a phone |

`page/pictures` has the scripts for the pictures of the README: `clock.py` (Blender), `figures.py` (gears and motor), `gifs.py` (films the page with a clock that goes step by step).
`page/make_textures.py` turns the Gerber files into what you see on the boards of the 3D clock.
