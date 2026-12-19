# DIY Galvanic Electrolysis :3

A battery-powered galvanic hair electrolysis machine, built on a BusBoard SB830 solderable board in a 3D-printed case.

It is based on sophie's open hardware design ([hair-electrolysis-machine-hardware](https://gitlab.scd31.com/sophie/hair-electrolysis-machine-hardware) and the [scd31.com write-up](https://www.scd31.com/posts/diy-hair-electrolysis-machine)), reworked for a Raspberry Pi Pico H.

> **Status:** Circuit and firmware have been checked in SPICE and in an RP2040 emulator, no board has been built nor bench tested yet. This is NOT an FDA approved medical device.

## Pictures

![Assembled unit with foot pedal, return pad and needle pen](docs/renders/render-1-assembled.png)

| From above | Lid open | Lid off |
|---|---|---|
| ![Top view, closed](docs/renders/render-6-top-angle.png) | ![Lid open: board, battery holder, screen, knob and buzzer](docs/renders/render-7-lid-open-from-above.png) | ![Board and battery holder from above, lid removed](docs/renders/render-8-internals-lid-off.png) |

Board parts, pedal and return pad are stand-ins. Probe and return are shown as leads through the printed collars (jack holes TBD).

## Screens

Firmware screens, captured in an RP2040 emulator (B4; unchanged in B5).

| | |
|---|---|
| ![Menu screens](docs/ui/ui-1-menu.png) | ![Treatment screens](docs/ui/ui-2-treatment.png) |
| **Menu** | **Treatment** |
| ![Bench test screens](docs/ui/ui-3-bench-test.png) | ![Lock and fault screens](docs/ui/ui-4-locks-and-faults.png) |
| **Bench test** | **Locks and faults** |

## Schematics and wiring

| | |
|---|---|
| ![Schematic](docs/sheets/wiring-1-schematic.png) | ![Breadboard, top view](docs/sheets/wiring-2-breadboard.png) |
| **Schematic** | **Breadboard, top view** |
| ![SB830 board and off-board wires](docs/sheets/wiring-4-soldered-board-wiring.png) | ![Solder side, mirrored](docs/sheets/wiring-5-solder-side.png) |
| **SB830 board and off-board wires** | **Solder side, mirrored** |
| ![Parts and jumpers](docs/sheets/wiring-3-parts-and-jumpers.png) | ![Bench test plug](docs/sheets/wiring-6-bench-test-plug.png) |
| **Parts and jumpers** | **Bench test plug** |

All six sheets: `docs/wiring-set-rev-B.pdf`.

## Current revision

| | |
|---|---|
| Hardware | Rev B |
| Firmware | B5 (`firmware/main.py`, MicroPython) |
| Values | R5 2 kΩ, R8 33 kΩ, R9 15 kΩ, C6 47 nF (473) |
| Probe | Jack J2 PROBE −, 3.5 mm, tip only, to j50 |
| Return | Jack J3 RETURN +, 3.5 mm, tip, ring and sleeve joined, to j60. Takes an electrode pad lead |
| Pedal | Adafruit 423, through the printed grommet in the back wall |
| Bench test | Test plug: two 3.5 mm plugs joined by 2 kΩ + 2 kΩ + 680 Ω (about 4.68 kΩ) |

The eight resistor types used are: R5, R6, R7, R8, R9, R12, R14 and R15, which must be 1%, or hand-picked to within 1%.

## Folders

- `firmware/`: `main.py`, firmware B5 for the Pico H.
- `case/`: `case.scad` (OpenSCAD source) and STLs for the base, lid, screen plate and knob.
- `pen/`: `needle-pen.scad` STLs for the printed needle pen.
- `docs/`
  - `build-guide.html`: full build guide (schematic, breadboard layout, parts and current prices, bench tests, pen and case).
  - `wiring-set-rev-B.pdf`: The same sheets are in `docs/sheets/` as images: schematic, breadboard, parts and jumpers, soldered-board wiring, solder side, bench test plug.
  - `renders/`: assembled unit, controls, back wall, inside, and the cable exits.
  - `ui/`: firmware screens captured from the emulator. Single screens in `ui/screens/`.
- `bom/digikey-order.csv`: DigiKey order as placed :p 

## Build order

1. Build the bench test plug (sheet 6) and ensure it reads 4.6 to 4.75 kΩ tip to tip.
2. Build the circuit on the breadboard (sheets 2 and 3). Check Q1 with a meter before power.
3. Power it from a bench supply at 4.5 V with a 200 mA limit, load firmware B5, and run the bench tests from the build guide with the test plug.
4. Move it to the SB830 (sheets 4 and 5) and fit it to the case.

## Safety

- The needle is always **negative** and the return is always **positive**. Reversed, the follicle becomes acidic and can scar.
- Never touch skin until the bench test passes. The device refuses to treat skin until it has.
- Treatment is locked while USB is connected to the pi.
- Battery: 3×AA alkaline or NiMH. do not run more than 5.5 V on VSYS.
- Keep the return pad on clean, unbroken skin on the same side as the area being treated, and away from the neck and chest.
- Use sterile, single-use needles.

## TBD

- **Case:** the PROBE and RETURN exits are still printed collars. They need holes for the 3.5 mm jacks, which needs the jack's thread size.
- **Pen:** the wire hole is sized for 2 mm wire. It needs widening for a 3.5 mm cable, which needs the cable's outside diameter.
- both of these are not finished purely because I'm still waiting on digikey orders lol

## License and credit

This project is derived from sophie's [hair-electrolysis-machine-hardware](https://gitlab.scd31.com/sophie/hair-electrolysis-machine-hardware), which is under the CERN Open Hardware Licence Version 2 - Permissive.

- `LICENSE`: MIT License (this repository).
- `LICENSE-CERN-OHL-P-2.0.txt`: licence of the original design. Section 3.4 permits redistribution of the modified design under MIT with the notices and this licence included.
- `NOTICE.md`: original design credit and dated change list.

Keep all three files with any copy.
