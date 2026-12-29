# DIY Galvanic Electrolysis :3

A battery-powered galvanic hair electrolysis machine on a JLCPCB-assembled PCB, in a 3D-printed case. Rev C carries a Pico H; rev D puts the RP2040, Li-ion charger and every other part on one board.

It is based on sophie's open hardware design ([hair-electrolysis-machine-hardware](https://gitlab.scd31.com/sophie/hair-electrolysis-machine-hardware) and the [scd31.com write-up](https://www.scd31.com/posts/diy-hair-electrolysis-machine)), reworked for a Raspberry Pi Pico H.

> **Status:** The rev B board (SB830) has been built and bench tested. Rev C (PCB) has been ordered and not yet assembled. Rev D has been designed and checked in simulation; it has not been built. This is NOT an FDA approved medical device.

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

## Rev D

![Rev D case, assembled](docs/renders/case-revD.png)

| Board | Lid off |
|---|---|
| ![Rev D board with all parts](pcb/revD/PCB-revD-assembled.png) | ![Rev D base with the board, lid removed](docs/renders/case-revD-lid-off.png) |

One 128 × 56 mm two-layer board, fully assembled by JLCPCB. Only the OLED module is hand soldered.

| | |
|---|---|
| Controller | RP2040 with W25Q16JV flash and 12 MHz crystal. Same GPIO map as rev C |
| Battery | 1S LiPo on JST-PH J6 (pin 1 −, pin 2 +), 0.5 A PTC, DW01A and 8205A protection in the negative lead |
| Charging | TP4056 from the USB-C port at about 364 mA. 10 kΩ B3950 thermistor on J7, taped to the pack: charges between about 1 and 42.5 °C, and not at all with the thermistor open or shorted. Red CHG LED |
| Power path | AO3401A load sharing: USB runs the board while the pack charges. TPS63001 buck-boost to 3.3 V, switched on its EN pin by SW1 |
| Booster | 6-stage Dickson pump, phases driven by two 74LVC2G34 buffers from GP6–GP9. Simulated: 19.2 V open circuit, up to 1.11 mA into 10 kΩ and 0.69 mA into 20 kΩ |
| Current limit | Q2/Q3 limiter, trips at about 1.6 mA, independent of the firmware |
| Monitors | HV and RET dividers 560 kΩ / 100 kΩ. VSYS/3 on GP29, VBUS on GP24 |
| Jacks | PJ-320D 3.5 mm: return J3 (left wall, RETURN +), probe J4 and pedal J2 (right wall, PROBE −, PEDAL). Tip and sleeve joined on J3 and J4 |
| Firmware | B9 (`firmware/revD/main.py`): MON_DIV 6.6, LIMIT_V 1.3 V, Li-ion battery thresholds (locked below 3.3 V, LOW below 3.5 V, off after 10 s idle below 3.2 V). A shot stops if USB is plugged in |
| Case | 135.2 × 65.8 × 30.6 mm, base, lid and battery door in resin on a Halot Lite. Battery bay under the board, 11.8 mm deep, for the EEMB 963450 pack (9.6 × 34 × 50 mm); ribs on the door hold it in the front left corner. Takes any 1S pack up to 60 × 50 × 10 mm. Jack openings 10 mm wide for plug bodies up to about 9.5 mm. Recessed pinholes in the lid over BOOT (SW20) and RESET (SW21), pressed with a paperclip. Lid held by 4 M3 × 16 DIN 965 screws through the board's corner holes; door by 2 M3 × 8 flat head screws |

Parts: `bom/parts-revD.md`.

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

- `firmware/`: `main.py`, firmware B8 for the Pico H (rev C). `revD/main.py`: firmware B9 for rev D.
- `pcb/revC/`: Gerbers, KiCad board file and preview. `tools/`: Python scripts that generate, route and export the board from the breadboard layout (KiCad 7 `pcbnew`).
- `pcb/revD/`: Gerbers, KiCad board file and renders. `tools/`: `make_revd.py` (parts and placement), `route.sh` (Freerouting, jar not included: set `FREEROUTING`), `import_ses.py` (routes, GND pours, DRC), `check_board.py` (pin, net and value checks against the datasheets and firmware), `jlc_revd.py` (BOM and CPL), `render_board.py`, `sim/` (ngspice decks for the booster and limiter). Run from `tools/`.
- `bom/`
  - `parts-revC.md`: every part for one unit, by source (JLCPCB, DigiKey, Amazon, other).
  - `digikey-pcb-revC.csv`: DigiKey order.
  - `jlcpcb-revC-bom.csv`, `jlcpcb-revC-cpl.csv`: JLCPCB assembly files.
  - `parts-revD.md`, `jlcpcb-revD-bom.csv`, `jlcpcb-revD-cpl.csv`: rev D parts and JLCPCB assembly files.
- `case/`: rev C base and lid STLs. `source/`: Partdown model of the case with stand-ins for the PCB and battery holder.
  - `revD/`: rev D base, lid and battery door STLs. `source/`: Partdown model with stand-ins for the board and pack.
- `pen/`: `needle-pen.scad` STLs for the printed needle pen.
- `docs/`
  - `pcb-revC-guide.md`: component list, board maps, soldering order, off-board wiring and first power-up checks.
  - `pcb-revC/`: board maps.
  - `renders/`: case and PCB pictures.
  - `ui/`: firmware screens captured from the emulator. Single screens in `ui/screens/`.
- `tests/`: desktop simulation of the firmware's shot logic (`sim/`, takes the firmware path: B8 by default, `firmware/revD/main.py` for B9) and MicroPython bench scripts for the board (`bench/`). See `tests/README.md`.
- `archive/rev-B/`: the SB830 build: case, wiring sheets, build guide, renders, DigiKey order and firmware B5. See `archive/rev-B/README.md`.

## Build order

1. Build the bench test plug (`archive/rev-B/docs/sheets/wiring-6-bench-test-plug.png`) and ensure it reads 4.6 to 4.75 kΩ tip to tip.
2. Solder the board in the order in `docs/pcb-revC-guide.md`.
3. Run the guide's meter checks, then power from USB only, flash firmware B8, and run `tests/bench/fault_check.py` and `booster_check.py`.
4. Run the bench test with the test plug, fit the board to the case, wire the jacks, pedal, battery, screen and encoder, and repeat the bench test on battery.

Rev D:

1. Order the board from JLCPCB with `pcb/revD/Electrolysis-revD-gerbers.zip`, `bom/jlcpcb-revD-bom.csv` and `bom/jlcpcb-revD-cpl.csv`. Check every placement in JLC's preview.
2. Solder the OLED module into J5. Hold BOOT, plug in USB-C, copy the Raspberry Pi Pico MicroPython UF2, then save `firmware/revD/main.py` to the board as `main.py`.
3. Print `case/revD/` (base, lid, door). Check the pack's and thermistor's plugs with a meter (`bom/parts-revD.md`), tape the thermistor to the pack and fit the pack in the bay.
4. Fit the board, plug in J6 and J7, screw on the lid, and run the bench test on battery with USB unplugged.

## Safety

- The needle is always **negative** and the return is always **positive**. Reversed, the follicle becomes acidic and can scar. The two jacks take the same plug, so check with a meter that the probe jack is negative before first use.
- Never touch skin until the bench test passes. The device refuses to treat skin until it has.
- Treatment is locked while USB is connected to the pi.
- Battery, rev B and C: 3×AA alkaline or NiMH. do not run more than 5.5 V on VSYS.
- Battery, rev D: one 1S LiPo with its own protection board, and the thermistor taped to it. Unplug the probe and return leads before charging: USB joins them to the charger's ground. Stop using a pack that swells, gets hot or smells.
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
