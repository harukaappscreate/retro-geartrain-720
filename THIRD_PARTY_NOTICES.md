# Third-party notices

## Hardware

- Most symbols and footprints come from the KiCad libraries (CC-BY-SA 4.0 with the KiCad library exception,
  https://www.kicad.org/libraries/license/). `hardware/lib` holds copies of them. Some are changed: the ESP32-S3 module (without the keep-out area at the
  antenna, because no radio is used), 3D shapes, silkscreen.
- The USB socket, the clock chip, the windings, the pillars and the 3D shapes in `hardware/lib` were drawn from the makers' data sheets and from the calculations in `hardware/shape`.
- The letters on the boards are drawn from the fonts DejaVu Serif Bold and DejaVu Sans Bold (Bitstream Vera license, changes by DejaVu in the public domain):
  `software/page/licenses/LICENSE-DejaVu.txt`

## The page in the browser (`docs/`)

- [three.js](https://threejs.org) 0.188.0, MIT License, Copyright (c) 2010-2026 three.js authors: `software/page/licenses/LICENSE-three.txt`
- DejaVu Serif Bold, some of its letters (`software/page/dial.woff2`): `software/page/licenses/LICENSE-DejaVu.txt`
- Rust's `core` library (MIT OR Apache-2.0); texts in `firmware/licenses/`.
- It loads nothing from other places.

## Firmware (`firmware/dist/`)

- The image contains ESP-IDF's boot program, Rust crates and others:
  [firmware/THIRD_PARTY_NOTICES.md](firmware/THIRD_PARTY_NOTICES.md), texts in `firmware/licenses/`.

## By haruka_apps (MIT, as this repository)

- the numbers of the teeth and the look of the dial from https://github.com/harukaappscreate/Watch3D
- the circuits for USB-C, 3.3 V and the ESP32-S3 from https://github.com/harukaappscreate/retro-giant-68k

The names ESP32-S3, DRV8833, RV-3032-C7 and others belong to their owners. They are used here only to say what is meant.
