# DIY Galvanic Electrolysis :3

A battery-powered galvanic hair electrolysis machine on a JLCPCB-assembled PCB (rev C), in a 3D-printed case.

It is based on sophie's open hardware design ([hair-electrolysis-machine-hardware](https://gitlab.scd31.com/sophie/hair-electrolysis-machine-hardware) and the [scd31.com write-up](https://www.scd31.com/posts/diy-hair-electrolysis-machine)), reworked for a Raspberry Pi Pico H.

> **Status:** The rev B board (SB830) has been built and bench tested. Rev C (PCB) has been ordered and not yet assembled. This is NOT an FDA approved medical device.

## Pictures

![Case, assembled: battery bay, screen window, knob hole, buzzer holes, jacks on the end wall](docs/renders/case-assembled.png)

| From above | Lid off |
|---|---|
| ![Lid from above](docs/renders/case-top.png) | ![Base with the PCB and battery holder, lid removed](docs/renders/case-lid-off.png) |

The PCB and battery holder are stand-ins. The screen, encoder, jacks and pedal cable are not modelled.

## Board

![Rev C assembly map](docs/pcb-revC/assembly-map-full.png)

Same circuit as rev B on a 184.2 × 47 mm two-layer PCB with the SB830 outline. JLCPCB fits the ADC, DAC and op-amp as surface-mount chips. The through-hole parts, Pico and buzzer are hand soldered, and off-board wires go to labelled pads J1–J8.

![Rev C copper, top and bottom](docs/renders/pcb-revC-copper.png)

## Screens

Firmware screens, captured in an RP2040 emulator (B4). B8 adds the LOW VOLTAGE result.

| | |
|---|---|
| ![Menu screens](docs/ui/ui-1-menu.png) | ![Treatment screens](docs/ui/ui-2-treatment.png) |
| **Menu** | **Treatment** |
| ![Bench test screens](docs/ui/ui-3-bench-test.png) | ![Lock and fault screens](docs/ui/ui-4-locks-and-faults.png) |
| **Bench test** | **Locks and faults** |

## Schematic

![Schematic](archive/rev-B/docs/sheets/wiring-1-schematic.png)

Rev B schematic. Rev C differs in:

- Booster drive on GP6–GP9 (GP16–GP19 unused).
- ADS1115, MCP4725 and MCP6002 as surface-mount chips, with 100 nF decoupling on each, 1 µF on the DAC, 1 nF across the op-amp, and 4.7 kΩ pull-ups on SDA and SCL.

## Current revision

| | |
|---|---|
| Hardware | Rev C (PCB) |
| Firmware | B8 (`firmware/main.py`, MicroPython). Booster drive on GP6–GP9 |
| Values | R5 2 kΩ, R8 33 kΩ, R9 15 kΩ |
| Probe | Pad J6 PROBE to the probe jack, 3.5 mm, tip only |
| Return | Pad J5 RETURN to the return jack, 3.5 mm, tip, ring and sleeve joined. Takes an electrode pad lead |
| Pedal | Adafruit 423 to pads J3 and J4, through the printed grommet in the back wall |
| Case | 189.9 × 115.7 × 30.5 mm, base and lid each print flat on a 192 × 120 mm resin plate. 4 mm lid with the screen pocket. Probe and return jacks in 6.5 mm holes in the end wall opposite the USB slot. Battery holder sits in a bay open through the lid and pushes out through the floor. Board on 5 mm standoffs. Lid held by 5 M3 self-tapping screws in 2.8 mm pilots |
| Bench test | Test plug: two 3.5 mm plugs joined by 2 kΩ + 2 kΩ + 680 Ω (about 4.68 kΩ) |

The eight resistor types used are: R5, R6, R7, R8, R9, R12, R14 and R15, which must be 1%, or hand-picked to within 1%.

## Folders

- `firmware/`: `main.py`, firmware B8 for the Pico H.
- `pcb/revC/`: Gerbers, KiCad board file and preview. `tools/`: Python scripts that generate, route and export the board from the breadboard layout (KiCad 7 `pcbnew`).
- `bom/`
  - `parts-revC.md`: every part for one unit, by source (JLCPCB, DigiKey, Amazon, other).
  - `digikey-pcb-revC.csv`: DigiKey order.
  - `jlcpcb-revC-bom.csv`, `jlcpcb-revC-cpl.csv`: JLCPCB assembly files.
- `case/`: base and lid STLs. `source/`: Partdown model of the case with stand-ins for the PCB and battery holder.
- `pen/`: `needle-pen.scad` STLs for the printed needle pen.
- `docs/`
  - `pcb-revC-guide.md`: component list, board maps, soldering order, off-board wiring and first power-up checks.
  - `pcb-revC/`: board maps.
  - `renders/`: case and PCB pictures.
  - `ui/`: firmware screens captured from the emulator. Single screens in `ui/screens/`.
- `tests/`: desktop simulation of the firmware's shot logic (`sim/`) and MicroPython bench scripts for the board (`bench/`). See `tests/README.md`.
- `archive/rev-B/`: the SB830 build: case, wiring sheets, build guide, renders, DigiKey order and firmware B5. See `archive/rev-B/README.md`.

## Build order

1. Build the bench test plug (`archive/rev-B/docs/sheets/wiring-6-bench-test-plug.png`) and ensure it reads 4.6 to 4.75 kΩ tip to tip.
2. Solder the board in the order in `docs/pcb-revC-guide.md`.
3. Run the guide's meter checks, then power from USB only, flash firmware B8, and run `tests/bench/fault_check.py` and `booster_check.py`.
4. Run the bench test with the test plug, fit the board to the case, wire the jacks, pedal, battery, screen and encoder, and repeat the bench test on battery.

## Safety

- The needle is always **negative** and the return is always **positive**. Reversed, the follicle becomes acidic and can scar. The two jacks take the same plug, so check with a meter that the probe jack is negative before first use.
- Never touch skin until the bench test passes. The device refuses to treat skin until it has.
- Treatment is locked while USB is connected to the pi.
- Battery: 3×AA alkaline or NiMH. do not run more than 5.5 V on VSYS.
- Keep the return pad on clean, unbroken skin on the same side as the area being treated, and away from the neck and chest.
- Use sterile, single-use needles.

## TBD

- **Pen:** the wire hole is sized for 2 mm wire. It needs widening for a 3.5 mm cable, which needs the cable's outside diameter.
- this is not finished purely because I'm still waiting on digikey orders lol

## License and credit

This project is derived from sophie's [hair-electrolysis-machine-hardware](https://gitlab.scd31.com/sophie/hair-electrolysis-machine-hardware), which is under the CERN Open Hardware Licence Version 2 - Permissive.

- `LICENSE`: MIT License (this repository).
- `LICENSE-CERN-OHL-P-2.0.txt`: licence of the original design. Section 3.4 permits redistribution of the modified design under MIT with the notices and this licence included.
- `NOTICE.md`: original design credit and dated change list.

Keep all three files with any copy.
