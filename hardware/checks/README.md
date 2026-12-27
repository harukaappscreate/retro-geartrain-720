# checks

Reports of KiCad 10.0.9 for the files in this repository (2026-12-28).

- `ERC.rpt` (schematic): 0 errors, 0 warnings.
- `DRC.rpt` (board): 0 errors, 0 warnings, 0 unconnected pads.

More is checked by the scripts [`check_boards.py`](../tools/check_boards.py) (the finished board file: cut lines, teeth, bridges, windings, places of the sensors)
and [`check_fit.py`](../tools/check_fit.py) (the clock put together, with its parts, axles and screws). The calculations of the gears and the motor are in [`shape/`](../shape).

A clean report does not mean that the clock works. It has not been manufactured.
