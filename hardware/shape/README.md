# shape

The numbers of the clock. These scripts calculated the gears, the 38 pieces, the motor and the panel. Their result is in [`../data`](../data), and everything else reads it from there.
Python 3 with `shapely`, `numpy`, `scipy`, `ezdxf`, `matplotlib`, `trimesh` and `manifold3d`.

| | |
|---|---|
| `gears.py`, `spec_gears.py` | The shape of the teeth, and what a cutter of 1.0 mm leaves of it |
| `parts.py` | Every piece, its outline, its place in the clock, and the angle of every axle at a time of day |
| `hw.py` | The bought parts: screws, bearings, spacers, magnets |
| `coil.py`, `motor.py` | The windings, the field of the magnets, the push |
| `art.py` | Gold, print, and copper under the solder mask |
| `nest.py`, `tabs.py` | All pieces on one panel, and the 125 bridges between them |
| `export_spec.py` | Writes all of it to `../data` |

| Questions | |
|---|---|
| `check_mesh.py`, `mesh.py` | Do two gears turn together, with the errors a factory is allowed to make? |
| `check_ring.py` | The same with another method, and the wheels in the round window |
| `check_panel.py` | Can a 1.0 mm cutter make it? Is everything one piece? |
| `collide.py`, `clear.py` | Does anything touch at 42 times of the day? How near do things come? Does it fall over? |
| `torque.py` | Is the motor strong enough? |
| `phase.py` | Which way does the cage turn, and do the sensors see it where the current puts it? |
