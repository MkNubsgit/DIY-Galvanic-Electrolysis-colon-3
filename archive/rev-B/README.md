# Rev B (SB830) archive

The hand-wired build on a BusBoard SB830 solderable board, as it stood before rev C. Superseded by the PCB in the repository root.

![Assembled unit with foot pedal, return pad and needle pen](docs/renders/render-1-assembled.png)

| From above | Lid open | Lid off |
|---|---|---|
| ![Top view, closed](docs/renders/render-6-top-angle.png) | ![Lid open: board, battery holder, screen, knob and buzzer](docs/renders/render-7-lid-open-from-above.png) | ![Board and battery holder from above, lid removed](docs/renders/render-8-internals-lid-off.png) |

Board parts, pedal and return pad are stand-ins.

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

## Revision

| | |
|---|---|
| Hardware | Rev B, BusBoard SB830 with underside jumpers 1–33 |
| Firmware | B5 (`firmware/main_B5.py`). Booster drive on GP16–GP19, as in the sheets |
| Modules | Adafruit ADS1115 (j37–j42) and MCP4725 (j49–j54) breakouts, MCP6002 DIP |
| Values | R5 2 kΩ, R8 33 kΩ, R9 15 kΩ, C6 47 nF (473) |
| Probe | Jack J2 PROBE −, 3.5 mm, tip only, to j50 |
| Return | Jack J3 RETURN +, 3.5 mm, tip, ring and sleeve joined, to j60. Takes an electrode pad lead |
| Pedal | Adafruit 423, through the printed grommet in the back wall |
| Case | 206 × 109 × 36 mm. 4 mm lid, separate screen plate and printed knob. Probe and return jacks in 6.5 mm holes in the end wall opposite the USB slot. Battery holder pushes out through the floor |
| Bench test | Test plug: two 3.5 mm plugs joined by 2 kΩ + 2 kΩ + 680 Ω (about 4.68 kΩ) |

Firmware B7 and later move the booster drive to GP6–GP9. To run them on this board, move the four drive jumpers from Pico pins 21, 22, 24 and 25 (GP16–GP19) to pins 9, 10, 11 and 12 (GP6–GP9), in that order.

## Folders

- `case/`: `case.scad` (OpenSCAD source) and STLs for the base, lid, screen plate and knob.
- `docs/build-guide.html`: build guide (schematic, breadboard layout, parts and prices, bench tests, pen and case).
- `docs/wiring-set-rev-B.pdf` and `docs/sheets/`: schematic, breadboard, parts and jumpers, soldered-board wiring, solder side, bench test plug.
- `docs/renders/`: assembled unit, controls, back wall, inside and the cable exits.
- `bom/digikey-order.csv`: DigiKey order for rev B.
- `firmware/main_B5.py`: firmware that matches the sheets.
