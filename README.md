# RETRO GEARTRAIN 720 (rev 0.1)

**A clock whose gears, hands and motor are circuit boards. The gears are not decoration: they are the only thing that moves the hands.**

![A blue and gold clock in the shape of a large wristwatch. Through the open dial you see golden gears](images/clock.jpg)

One flat panel breaks into 38 pieces: 15 gears, two hands, a dial, a strap and more. The motor is not bought either. Its windings are drawn in the copper of the main board, and pull ten magnets around.
A cage turns once a minute. Its teeth turn a wheel, that one turns the next, and after 720 turns the hour hand has gone round once.

### ▶ [Let it run in the browser](https://harukaappscreate.github.io/retro-geartrain-720/)

[![The clock gets its time, all gears turn, the hands run to 10:08, and the cage goes on alone](images/running.gif)](https://harukaappscreate.github.io/retro-geartrain-720/)

On the page you can take it apart, hold the cage with a finger, push the minute hand, and pull the plug. **The program that finds the time again is the one of the board.**

*All pictures are 3D drawings, not photos. What you see on the boards comes from the files for the factory.*

An entry for **Retro Board Jam 2026** (fabPlane) by haruka_apps.

> **This is an unofficial project by one person, not affiliated with fabPlane, Espressif, or any maker of watches.**
> **Nothing of it has been manufactured or tested yet.** Use at your own risk. No warranty.

## One board becomes a clock

![The flat panel breaks into its pieces, they fly up, line up on their axles, and close to the clock](images/board.gif)

![The clock taken apart along its axles](images/apart.jpg)

| The panel, front | Back |
|---|---|
| ![The panel: dial, main board, gears, hands, strap, all in blue and gold](images/panel_front.jpg) | ![The other side, with the electronics on the main board](images/panel_back.jpg) |

One panel of 250 x 445 mm, 1.6 mm, **2 layers**, blue, white silkscreen, ENIG. 38 pieces, and a jig that you need once.

- **Dial and main board** are 160 and 156 mm wide, with five pillars between them.
- **The strap is the stand.** Two sides and eleven slats, soldered, lean the clock back by 18 degrees.
- **All electronics sit on the back,** so the factory solders one side, in one go. On the dial there is one sensor. Three of the pillars are its wires.
- **No lamp, no sound, no battery, no radio.** It is just a clock.

## The gears

![Left: the cage with 10 teeth drives 75, and 10 more drive 80. Right: 12 drive 36, and 10 drive 40](images/train.png)

| | Teeth | One turn in |
|---|---|---|
| Cage, with the second hand | 10 | 1 minute |
| Third wheel | 75, and 10 on its axle | 7½ minutes |
| Centre wheel, with the minute hand | 80, and 12 on its axle | 1 hour |
| Minute wheel | 36, and 10 on its axle | 3 hours |
| Hour wheel, with the hour hand | 40 | 12 hours |

(10 / 75) x (10 / 80) = 1 / 60, and (12 / 36) x (10 / 40) = 1 / 12.

A router cannot cut a sharp corner, and a factory is allowed to be 0.2 mm off. So the teeth are drawn for that: the shape is close to the one that watches have, every valley is round enough for a **1.0 mm cutter**, each flank gives 0.2 mm away, and the axles stand 0.2 mm further apart than the book says.
What is left is 0.83 mm of play. That would make a hand wobble, but gravity and the direction of turning keep the same side of the teeth together, and the program does the rest: when the hands have to go back, they go a little too far, and then forward.

The little wheels are two boards thick. A wheel of 73 mm may be bent by half a millimetre, and stays in mesh.

**In the round window** three small wheels roll along 48 teeth in the rim of the dial. They carry nothing. It is a look, borrowed from the tourbillon, that Abraham-Louis Breguet patented in 1801: a watch whose heart turns in a cage. **This is not one.** In a real one the power comes from a spring, through the gears, to the cage, and
an escapement lets it go tick by tick. Here the cage is the motor, and the power goes the other way.

## The motor is drawn in the board

![Two windings like a maze, one on each side of the board, half a pole apart, and ten magnets above them](images/motor.png)

One line of copper on the front, one on the back, each 3.4 m long, 0.15 mm wide, without a branch. No iron, so nothing sticks, and it should run almost without a sound.

- **Strength:** the clock needs about 0.19 mN·m at the cage, 0.32 in the worst of 100,000 dice rolls over friction, grease and weight. The windings give 0.54 with 0.12 and 0.22 A. All of this is calculated.
- **It knows where it is.** Two sensors in gaps of the back winding see the magnets. If a finger holds the cage, the clock notices after 0.2 seconds, lets go, and tries again. If somebody pushes the minute hand, it counts along, and brings it back.
- **It knows where twelve is.** One magnet in the minute wheel and one in the hour wheel pass a sensor each. If everything is forgotten, the hands run until both marks have shown. That takes six minutes at most.

![The cage close up: ten magnets behind it, three small wheels in the window, a white mark that is the second hand](images/cage.jpg)

## Using it

| | |
|---|---|
| **Plug in USB-C** | The hands run to the time, two minutes in a second. Three minutes at most |
| **Turn the crown** | One minute a click |
| **Push it in and turn** | One hour a click |
| **Push it in for three seconds** | It stops, or goes on. While it stands, a click moves the second hand by one second |

When the plug is out, the clock chip lives on a small capacitor. It keeps the time, and it remembers where the hands stand. For how long, nobody has measured. When it is empty, the clock begins at twelve.

## The parts

| Part | What it does |
|---|---|
| ESP32-S3-WROOM-1 N16R8 | Counts, a thousand times a second |
| TI DRV8833PWPR | Two bridges for the two windings |
| 2 x TI DRV5055A3, 2 x DRV5055A1 | See the magnets of the cage, and the two marks |
| Micro Crystal RV-3032-C7, Eaton KR-5R5H224-R (0.22 F) | The time, also without power |
| Bourns PEC12R-2217F-S0024 | The crown |
| GCT USB4145-03-0230-C, fuse, two protection parts, 2 x AP2112K | 5 V, and 3.3 V twice: one for the brain, one for the motor |

All with a shop and a link in the [parts list](hardware/manufacturing/retro-geartrain-720_bom.csv).

| GPIO | |
|---|---|
| 13, 12, 47, 48, 21, 14 | Motor driver: AIN1, AIN2, BIN1, BIN2, on, fault |
| 4, 5, 6, 7 | Sensors: cage A, cage B, minute mark, hour mark |
| 39, 40, 38 | Clock chip: SDA, SCL, interrupt |
| 9, 10, 11 | Crown: A, B, push |
| 0, 19, 20, 43, 44 | BOOT, USB, serial port on the test points |

**By hand** you add: 12 magnets of 8 x 2.5 mm, N35SH, magnetised through their thickness (Radial Magnets 9029), 7 flanged bearings F623ZZ (3 x 10 x 4 mm), 5 hex pillars M3 x 15 mm with threads on both ends, screws, nuts and spacers from the table below. Some lengths of spacers are not
common; then stack shorter ones.

## Building one

Nobody has built it yet, so take this as the plan.

1. **Order the panel with assembly on the back.** `hardware/manufacturing/retro-geartrain-720_gerbers.zip`: 2 layers, 250 x 445 mm, 1.6 mm, blue, white silkscreen, ENIG. Parts are in `..._bom.csv`, their places in `..._positions.csv`.
2. **Write this into the notes of the order:** *"Please mill the outline with a 1.0 mm cutter; the valleys between the gear teeth have a radius of 0.5 mm. The seven non-plated holes of 10.1 mm hold ball bearings: 10.1 +0.1 / -0 mm. Do not widen the 1.0 mm bridges at the tips of the gear teeth. This is one panel with bridges and
   breaking holes, please deliver it in one piece."* **Ask first whether they do it, and what it costs.** On its pages PCBWay names neither the 1.0 mm cutter nor this tolerance for the holes, and it may count the pieces as many designs. If they cannot keep the tolerance, a hole that is too small can be opened with a round file.
   `WayWayWay` is printed on the frame. PCBWay puts the order number there if you choose "Specify a location".
3. **Test the main board before you break anything.** Plug in USB-C, measure 5V, 3V3 and 3V3 MOTOR against GND at the test points on the back, write `firmware/dist/retro-geartrain-720.bin` to address `0x0` ([how](firmware/README.md#put-it-on-the-board)).
4. **Break the pieces out.** Dial, main board, hands and strap snap off. **The gears hang by the tips of their teeth: cut those with nippers,** and smooth the tips with fine sandpaper. Wipe the dust away with a wet cloth, do not breathe it. Every piece has its name on the frame next to it.
5. **Glue the small gears,** always two of a kind: three pairs with 10 teeth, one with 12. The jig keeps their teeth in line. Glue the three plates of the crown together too.
6. **Magnets:** ten into the plate of the cage, **every other one upside down**. Mark them before, while they stick together in a row. They stand out to the back by 0.4 mm. One more goes into the wheel with 80 teeth and one into the wheel with 40, both with the same pole to the front.
7. **Strap:** put the tabs of the eleven slats through the two sides and solder them on the gold. Then put the four tabs of the sides through the slots of the main board, and solder from the front.
8. **Pillars and bearings:** screw the five pillars to the front of the main board. Press three bearings into it from the front.
9. **The three axles** go through the main board from behind: centre, third, cage. Stack the pieces in the order of the table.
10. **The dial:** first give it its two bearings, the screw for the minute wheel, and the three small wheels on the front of the cage. Then lower it over the three axles and screw it to the pillars. Now the bridge over the cage, on two spacers of 6 mm.
11. **In front of the dial:** the 12-tooth wheel, the minute wheel, the hour wheel with the hour hand on it. Turn the cage until the magnets of the wheels with 80 and 40 teeth stand before their sensors. Then the hour hand has to point to twelve, and you put the minute hand on twelve and tighten its nut.
12. **Turn the cage by hand once.** If it catches somewhere, smooth that tooth. Then plug it in.
13. **Teach it its zero, once:** push the crown for three seconds, turn it until the white mark of the cage points up, push it for three seconds again. If the minute hand stands between two lines now, loosen its nut and set it on a line.

| Axle, from the back to the front | |
|---|---|
| **Centre,** M3 x 45 | washer 0.5, bearing, spacer 7, **wheel 80**, spacer 4, bearing, spacer 1, **2 x 12 teeth**, spacer 1, bearing (the **wheel 40** sits on it), spacer 8, **minute hand**, washer, cap nut |
| **Third,** M3 x 25 | washer 0.5, bearing, spacer 4, **wheel 75**, spacer 1, **2 x 10 teeth**, spacer 3, bearing, washer 0.5, washer, cap nut |
| **Cage,** M3 x 35 | spacer 2, bearing, washer 0.5, **magnet plate**, spacer 1, **2 x 10 teeth**, spacer 11, **front of the cage**, spacer 1.5, bearing, washer 0.5, washer, cap nut |
| **Minute wheel,** M3 x 14, fixed in the dial | nut, washer 0.5, **wheel 36**, spacer 2 and **2 x 10 teeth**, glued to one piece, and a nut that leaves 0.2 mm |

- Spacers next to a bearing must not be wider than 5 mm, or they rub on its shield. Leave 0.2 to 0.5 mm of play along each axle; boards may be 10 % thicker or thinner.
- **Screws near the cage must not be magnetic:** stainless steel A2 or brass.
- The bearings come with grease in them. A grain of grease on the axle of the minute wheel and of the three small wheels is enough.

![The clock from behind: the strap is the stand, the cord comes out between its slats](images/back.jpg)

## What has been checked, and what has not

| | |
|---|---|
| Schematic and board in KiCad 10.0.9 ([reports](hardware/checks)) | 0 errors, 0 unconnected |
| [The finished board file](hardware/tools/check_boards.py) against the plan | The cut lines are at most 0.01 mm off. Teeth, counted again: 75, 80, 36, 40, 12, 10, 16, 48. Each piece hangs on at least two bridges. A 1.0 mm cutter reaches every valley |
| The gears, calculated tooth by tooth ([script](hardware/shape/check_mesh.py)) | 600 clocks with random errors, each pair of gears: none jams. If every edge is 0.2 mm too fat and the axles are also 0.2 mm too close, the teeth touch by 0.02 mm |
| Everything put together, calculated ([1](hardware/shape/collide.py), [2](hardware/tools/check_fit.py)) | At 42 times of the day nothing touches that should not. The nearest things are magnets and board, 1.1 mm. 277 g, it falls over beyond 13.8 degrees |
| [Which way the cage turns](hardware/shape/phase.py), calculated from the drawn windings and the places of the sensors | Clockwise. My first guess would have turned it backwards |
| The movement in Rust against the first draft in JavaScript | Every answer the same |
| 60 imitated clocks, each put together a little differently | All find twelve, learn their zero, and are right again after the power was gone |
| The pins of the firmware, against the schematic | 16 of 16 |
| The firmware in Espressif's QEMU, with an imitated board | Searching, setting, holding, pushing, unplugging: every line it writes is the same as on the computer |
| The page, in Chrome, on a computer and in the size of a phone | All buttons and views, no errors |
| Parts, looked up on 2026-12-27 and 28 | Every part was in stock somewhere, for at least five boards |
| **The clock: does it turn, how loud, how warm, how exact** | **not made, not tested** |
| **How long teeth of glass fibre last** | **not known.** They are slow: the fastest turns once a minute |
| **Whether a factory mills it as drawn** | **not asked** |

## Is it new?

The parts of the idea are not. Carl Bugeja showed a [motor with windings in a circuit board](https://hackaday.io/project/39494-pcb-motor) in 2018. Christoph Laimer 3D-printed a [clock with a real tourbillon](https://makezine.com/projects/3d-printed-tourbillon-clock). There are clocks with visible gears of
[plywood](https://hackaday.io/project/202562-mechanical-clock) and of [plastic](https://hackaday.io/project/169562), driven by a motor, and watches with a [circuit board as their dial](https://hackaday.com/2024/08/26/turns-out-a-pcb-makes-a-nice-watch-dial).

When I searched on 2026-12-27, in English and Japanese, I found no clock whose gears are cut from circuit board. I may have missed one.

**From my own earlier work:** [Watch3D](https://github.com/harukaappscreate/Watch3D), a watch in the browser, was public before the jam. The numbers of the teeth and the look of the dial come from there. The shapes of teeth and boards, the motor, the panel, the wiring and the program were made during the jam. The circuits for power and the ESP32-S3 come from
[retro-giant-68k](https://github.com/harukaappscreate/retro-giant-68k).

## Files

| Folder | |
|---|---|
| [hardware](hardware) | KiCad project (made with KiCad 7, checked with KiCad 10), [schematic as PDF](hardware/retro-geartrain-720-schematic.pdf), `manufacturing/` with Gerbers, parts list and positions, `data/` with the shapes, `shape/` with the calculations, [checks](hardware/checks), and the [scripts](hardware/tools) that made it |
| [software](software) | The movement, in Rust, and an imitated clock to try it on. The page and the firmware both use it |
| [firmware](firmware) | Source for the ESP32-S3, how to build, and `dist/` with the file to flash |
| [docs](docs) | The page |

## How AI was used

Two AI assistants worked on this. I chose the idea, the name, the colours and the look from what they offered, and ran the checks in KiCad 10 on my computer.

- **An AI chat** worked out the first draft with me: the shape of the teeth and a simulation of how they mesh, the windings, the pieces and how they lie on the panel, the parts and their shops, a prototype of the page.
- **Claude** (Anthropic) made the board: the scripts that make the schematic, the board and the Gerber files (`hardware/tools`), and a router for the wires. It wrote the movement, the firmware, the page and the tests.

What we learned:

- A motor that is only a drawing can also be wrong like a drawing. The plan said cosine for one winding and sine for the other. The calculation with the real lines showed that the clock would have run backwards.
- A first plan is worth checking against data sheets. The USB socket in it was made for boards of 1 mm, and the shaft of the crown would have stood straight up from the board.
- The numbers said that every piece hangs on two bridges. Measured in the drawing, one of them was 0.17 mm wide.
- The hands do not have to go to the right place at once. Going too far, and then coming back forward, hides the play of the gears.

## License

MIT (c) 2026 haruka_apps. Parts by others: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

The names of parts and companies belong to their owners. They are used here only to say what is meant.
