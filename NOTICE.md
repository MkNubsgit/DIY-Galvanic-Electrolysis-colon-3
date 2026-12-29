# Notices

## Original design

- hair-electrolysis-machine-hardware by Sophie D (sophie): https://gitlab.scd31.com/sophie/hair-electrolysis-machine-hardware
- Write-up: https://www.scd31.com/posts/diy-hair-electrolysis-machine
- Licence: CERN Open Hardware Licence Version 2 - Permissive (CERN-OHL-P-2.0), copy in `LICENSE-CERN-OHL-P-2.0.txt`. Its copyright and licence notices remain in force.

## Modification notice

Modified by Misha Evans, 17–18 December 2026 (hardware rev B, firmware B4):

- Breadboard layout, transferred to a BusBoard SB830. Raspberry Pi Pico H with ADS1115 ADC and MCP4725 DAC breakout boards.
- Values: R5 2 kΩ, R8 33 kΩ, R9 15 kΩ, C6 47 nF.
- Probe and return on 3.5 mm jacks: J2 PROBE − (tip), J3 RETURN + (tip, ring and sleeve joined).
- MicroPython firmware (`firmware/`).
- 3D-printed case with pedal grommet (`case/`) and needle pen (`pen/`).
- Bench test plug, about 4.68 kΩ (`docs/sheets/wiring-6-bench-test-plug.png`).
- Drawings, build guide, renders and screen captures (`docs/`).

19 December 2026 (firmware B5):

- Dose cap per shot raised from 60 to 90 LU.
- Shot results longer than one screen line (16 characters) show whole LU.

21 December 2026 (case):

- Lid 2.4 → 4.0 mm. Rim around the battery opening 2.4 → 4.4 mm. Pocket under the encoder keeps 2.4 mm under its nut.
- Probe and return jacks on the end wall opposite the USB slot, behind the board: 6.5 mm holes, no collars, 18 mm above the floor. Buzzer moved between the screen and the knob. Outside size unchanged (206 × 109 × 36 mm), so the base and lid fit a 192 × 120 × 200 mm resin printer when tilted.
- Battery holder 1 mm below the wall top, open-top wire slot at each end of the bay wall, 62.5 × 41.5 mm push-out hole through the floor.

21 December 2026 (wiring):

- Rail connections use only the rail holes of an 830 breadboard: rows 3 to 61, groups of five. OLED ground moved from rail row 32 to 31.
- SB830 sheets show its rails with a hole beside every row; row 1 is level with the fifth rail hole.

22 December 2026 (wiring):

- Breadboard layout mirrored so the ADC and DAC hang off the j side, toward the middle of the case. The booster, Q1, the pedal and jack wires move to the a-e side. The Pico and U1 keep their holes.
- ADS1115 laid out as the Adafruit STEMMA QT board: I2C row j37 (VIN) to j42 (ALRT). Its analog row hangs off the board edge; jumpers 14, 15 and 18 are soldered to its A2, A3 and A0 pads.
- MCP4725: j49 (VIN) to j54 (VOUT), powered from the ADC's VIN and GND rows.
- Jumper 33 added: R17 to D1, across the centre gap. Q1's flat face toward column a. Battery red to h21.
- Jumpers renumbered 1 to 33 from the top of the board down, by the first row each touches.

27 December 2026 (rev C, firmware B8):

- Rev C PCB: same circuit on a two-layer 184.2 × 47 mm board with the SB830 outline. ADS1115, MCP4725 and MCP6002 are surface-mount chips fitted by JLCPCB, with 100 nF decoupling on each, 1 µF on the DAC, 1 nF across the op-amp and 4.7 kΩ I2C pull-ups. Off-board wires go to pads J1–J9; the buzzer is soldered beside J9.
- Booster drive moved to GP6–GP9 (firmware B7).
- Firmware B8: the booster voltage required to start a shot is max(9 V, 4 V + 8 V/mA × setting); the bench test needs 9 V. LOW VOLTAGE ends a shot when the booster can't reach that voltage, or when the current falls short while the voltage is below it. BOOSTER LOW now means below 9 V. The bench result screen shows the setting at the stop.
- Rev B files (SB830 case, wiring sheets, build guide, renders, DigiKey order, firmware B5) moved to `archive/rev-B/`.
- Compact case for rev C: 189.9 × 115.7 × 30.5 mm, 2 mm walls, board on 5 mm standoffs, screen pocket in the lid, buzzer holes over the board, 2.8 mm screw pilots, lid held by 5 M3 screws including two lugs on the back wall.

28 December 2026 (rev D, firmware B9):

- Rev D PCB: RP2040, flash, crystal, booster, ADC, DAC, op-amp, jacks, encoder and switch on one two-layer 128 × 56 mm board, fully assembled by JLCPCB.
- Power from a 1S LiPo on JST-PH, with DW01A/8205A protection, a 0.5 A PTC, a TP4056 USB-C charger with a 10 kΩ B3950 pack thermistor, AO3401A load sharing and a TPS63001 3.3 V buck-boost.
- Booster increased to six stages, driven by two 74LVC2G34 buffers. Q2/Q3 hardware current limiter. Monitor dividers 560 kΩ / 100 kΩ.
- Firmware B9: rev D divider, limiter drop and Li-ion battery thresholds; stops a shot when USB is plugged in; low-battery power-down.
- Rev D case: 135.2 × 65.8 × 30.6 mm, base, lid and battery door, battery bay under the board for a 9.6 × 34 × 50 mm pack.
- `tests/sim/test_shot_logic.py` takes the firmware path and checks B8 and B9.
- Rev D CPL: rotations and centres fitted to JLC's footprints for U4, U5, U8–U11, SW2, J1–J4, J6, J7, D1–D6 and D20. D23 at 0°: JLC pin 1 of C2286 is the anode.
- Rev D case: jack openings widened to 10 mm U-slots closed by the lid; pinholes with guide tubes over BOOT and RESET.

## Licensing

Under CERN-OHL-P-2.0 section 3.4, this modified design is distributed under the MIT License (`LICENSE`), with these notices and a copy of CERN-OHL-P-2.0.

Redistribution requires:

1. `NOTICE.md`, `LICENSE` and `LICENSE-CERN-OHL-P-2.0.txt` included.
2. A dated note here describing any further changes.
