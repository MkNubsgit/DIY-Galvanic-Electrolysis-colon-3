# DIY Galvanic Electrolysis :3

A battery-powered galvanic hair electrolysis machine for personal use, built on a breadboard first and then on a BusBoard SB830 solderable board in a 3D-printed case.

It is based on sophie's open hardware design ([hair-electrolysis-machine-hardware](https://gitlab.scd31.com/sophie/hair-electrolysis-machine-hardware) and the [scd31.com write-up](https://www.scd31.com/posts/diy-hair-electrolysis-machine)), reworked for a Raspberry Pi Pico H and parts on hand.

> **Status: simulated, not yet built.** The circuit and firmware have been checked in SPICE and in an RP2040 emulator, but no board has been built or bench tested yet. This is not a medical device.

## Pictures

![Assembled unit with the foot pedal, return pad and needle pen](docs/renders/render-1-assembled.png)

| From above | Lid open | Lid off |
|---|---|---|
| ![Top view of the closed unit](docs/renders/render-6-top-angle.png) | ![Lid opened back, showing the board, battery holder and the screen, knob and buzzer on the lid](docs/renders/render-7-lid-open-from-above.png) | ![Board and battery holder from directly above, lid removed](docs/renders/render-8-internals-lid-off.png) |

More views are in `docs/renders/`. These are renders of the case and pen models. The board parts, pedal and return pad are simple stand-ins. The renders still show the probe and return as leads through printed collars; the 3.5 mm jacks J2 and J3 aren't in the case model yet.

## Screens

Every screen of firmware B4, captured by running it in an RP2040 emulator.

| | |
|---|---|
| ![Menu screens](docs/ui/ui-1-menu.png) | ![Treatment screens](docs/ui/ui-2-treatment.png) |
| **Menu** | **Treatment** |
| ![Bench test screens](docs/ui/ui-3-bench-test.png) | ![Lock and fault screens](docs/ui/ui-4-locks-and-faults.png) |
| **Bench test** | **Locks and faults** |

## Schematics and wiring

| | |
|---|---|
| ![Schematic](docs/sheets/wiring-1-schematic.png) | ![Breadboard layout, top view](docs/sheets/wiring-2-breadboard.png) |
| **Schematic** | **Breadboard, top view** |
| ![Solderable board with its off-board wires](docs/sheets/wiring-4-soldered-board-wiring.png) | ![Solder side, mirrored](docs/sheets/wiring-5-solder-side.png) |
| **SB830 board and off-board wires** | **Solder side, mirrored** |
| ![Parts and jumpers](docs/sheets/wiring-3-parts-and-jumpers.png) | ![Bench test plug](docs/sheets/wiring-6-bench-test-plug.png) |
| **Parts and jumpers** | **Bench test plug** |

All six sheets are also in one printable PDF: `docs/wiring-set-rev-B.pdf`.

## Current revision

| | |
|---|---|
| Hardware | Rev B |
| Firmware | B4 (`firmware/main.py`, MicroPython) |
| Values changed for parts on hand | R5 2 kΩ, R8 33 kΩ, R9 15 kΩ, C6 47 nF (473) |
| Probe | Jack J2 PROBE −, 3.5 mm, tip only, to j50 |
| Return | Jack J3 RETURN +, 3.5 mm, tip, ring and sleeve joined, to j60. Takes the Verseo gel pad lead |
| Pedal | Adafruit 423, through the printed grommet in the back wall |
| Bench test | Test plug: two 3.5 mm plugs joined by 2 kΩ + 2 kΩ + 680 Ω (about 4.68 kΩ) |

The eight resistors R5, R6, R7, R8, R9, R12, R14 and R15 must be 1%, or hand-picked to within 1%.

## Folders

- `firmware/`: `main.py`, firmware B4 for the Pico H.
- `case/`: `case.scad` (OpenSCAD source) and STLs for the base, lid, screen plate and knob.
- `pen/`: `needle-pen.scad` and STLs for the printed needle pen.
- `docs/`
  - `build-guide.html`: the full build guide (schematic, breadboard layout, parts and prices, bench tests, pen and case). Open it in a browser.
  - `wiring-set-rev-B.pdf`: six printable sheets. The same sheets are in `docs/sheets/` as images: schematic, breadboard, parts and jumpers, soldered-board wiring, solder side, bench test plug.
  - `renders/`: the assembled unit, the controls, the back wall, the inside and the cable exits.
  - `ui/`: every screen of the firmware, captured from the emulator. Four captioned sheets, plus each screen on its own in `ui/screens/`.
- `bom/digikey-order.csv`: the DigiKey order as placed.

## Build order

1. Build the bench test plug (sheet 6) and check it reads 4.6 to 4.75 kΩ tip to tip.
2. Build the circuit on the breadboard (sheets 2 and 3). Check Q1 with a meter before power.
3. Power it from a bench supply at 4.5 V with a 200 mA limit, load firmware B4, and run the bench tests from the build guide with the test plug.
4. Move it to the SB830 (sheets 4 and 5, same holes) and fit it in the case.
5. Run the bench test again before every session.

## Safety

- The needle is always **negative** and the return is always **positive**. Reversed, the follicle becomes acidic and can scar.
- Never touch skin until every bench test passes. The firmware refuses to treat until one has.
- Treatment is locked while USB is connected.
- Battery: 3×AA alkaline or NiMH. Never more than 5.5 V on VSYS, so no 4×AA alkalines.
- Keep the return pad on clean, unbroken skin on the same side as the area being treated, and off the neck and chest.
- Use sterile, single-use needles.

## Not done yet

- **Case:** the PROBE and RETURN exits are still printed collars. They need holes for the 3.5 mm jacks, which needs the jack's thread size.
- **Pen:** the wire hole is sized for 2 mm wire. It needs widening for the 3.5 mm cable, which needs the cable's outside diameter.

## License and credit

This project is derived from sophie's [hair-electrolysis-machine-hardware](https://gitlab.scd31.com/sophie/hair-electrolysis-machine-hardware), which is under the CERN Open Hardware Licence Version 2 - Permissive.

- `LICENSE`: this repository is under the MIT License.
- `LICENSE-CERN-OHL-P-2.0.txt`: the licence of the original design. Its section 3.4 allows the modified design to be passed on under MIT, as long as the notices are kept and this licence goes with it.
- `NOTICE.md`: credit for the original design and a dated list of what was changed.

Keep all three files with any copy of this project.
