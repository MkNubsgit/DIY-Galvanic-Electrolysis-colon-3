# Notices

## Original design

This project is derived from **hair-electrolysis-machine-hardware** by Sophie D (sophie):
https://gitlab.scd31.com/sophie/hair-electrolysis-machine-hardware
with its write-up at https://www.scd31.com/posts/diy-hair-electrolysis-machine

That design is licensed under the **CERN Open Hardware Licence Version 2 - Permissive** (CERN-OHL-P-2.0). A copy of that licence is in `LICENSE-CERN-OHL-P-2.0.txt`. Any copyright and licence notices in the original design remain in force and must be kept.

## Modification notice

Modified by Misha Evans, 17 to 18 December 2026 (hardware revision B, firmware B4):

- Laid out as a breadboard build, then moved hole for hole to a BusBoard SB830 solderable board, around a Raspberry Pi Pico H with an ADS1115 ADC and an MCP4725 DAC on breakout boards.
- Component values changed to parts on hand: R5 2 kΩ, R8 33 kΩ, R9 15 kΩ, C6 47 nF.
- Probe and return moved to 3.5 mm jacks: J2 PROBE − (tip only) and J3 RETURN + (tip, ring and sleeve joined).
- New MicroPython firmware (`firmware/`).
- New 3D-printed case with a printed pedal grommet (`case/`), and a new printed needle pen (`pen/`).
- Added a bench test plug of about 4.68 kΩ (`docs/sheets/wiring-6-bench-test-plug.png`).
- New drawings, build guide and renders (`docs/`).

## How this repository is licensed

Section 3.4 of CERN-OHL-P-2.0 allows the modified design to be passed on under different terms, as long as these notices are kept and a copy of CERN-OHL-P-2.0 goes with it. This repository is therefore under the **MIT License** (`LICENSE`).

Anyone copying or redistributing this project must:

1. Keep this file, `LICENSE` and `LICENSE-CERN-OHL-P-2.0.txt` with it.
2. Add their own dated note here describing any further changes they make.
