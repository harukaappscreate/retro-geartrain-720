# Firmware of RETRO GEARTRAIN 720

For the ESP32-S3-WROOM-1 N16R8. Rust with esp-hal, no operating system. The radio is never switched on.

**The board has not been manufactured, so this firmware has never run on it.**

| | |
|---|---|
| The movement (`../software`) | 14 tests pass |
| The pins in `src/`, against KiCad's netlist (`tools/check_pins.py`) | 16 of 16 |
| Espressif's QEMU, with an imitated board (`tools/run_qemu.py`) | A new clock finds twelve o'clock, learns its zero, gets its time, is held, pushed, and unplugged. All 19 lines that it writes are the same as on the computer |
| Espressif's QEMU, the real program without the sensors | It starts, sets up the motor driver, takes a time that is typed. QEMU has neither the clock chip nor an ADC |
| Real motor, magnets, sensors, clock chip, crown | **not tested**. Written from the data sheets and from calculations |

This is an unofficial project, not affiliated with Espressif. No warranty.

## Put it on the board

`dist/retro-geartrain-720.bin` goes to address `0x0`:

    esptool --chip esp32s3 write-flash 0x0 retro-geartrain-720.bin

If the computer does not see the board, hold BOOT, press EN, let go of BOOT, and try again. Both are on the back.

## What it tells

On the USB port and on GPIO 43 and 44 (115200 baud): what the clock is doing, where the hands are, how often something held the cage. `?` asks for it.
You can also type the time: `10:08` and Enter.

## How it works

- A thousand times a second it reads the four sensors and the crown, asks the movement what to do, and sets the two currents (PWM of 25 kHz).
- **The magnets are the ruler.** Two sensors under the cage see where it stands, about 0.3 degrees exact. So the clock notices when a finger holds it, and counts along when somebody pushes a hand.
- **The way the current has to go was calculated,** from the drawn windings and the places of the sensors. For the cage to turn clockwise, the second winding gets the current the other way round than one would think. If the cage of a real board turned backwards, one minus sign in
  `../software/movement/src/clock.rs` (`Drive { ... b: -k(...) }`) and one in `phase()` would have to go.
- **The clock chip remembers everything:** the time, in its RAM the place of the hands, in its EEPROM the zero of this clock. The flash of the ESP32-S3 is never written.
- If the cage does not come on for a minute, the current goes off, and every ten seconds it tries once more.

## Build

Needs Rust with the `esp` toolchain ([espup](https://github.com/esp-rs/espup)) and `espflash`.

    ./build.sh                               # tests, then dist/retro-geartrain-720.bin
    BARE=a.bin BLIND=b.bin ./build.sh        # also the two for qemu-system-xtensa -M esp32s3

## License

MIT (c) 2026 haruka_apps. The image in `dist/` contains software by others:
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and `licenses/`.
