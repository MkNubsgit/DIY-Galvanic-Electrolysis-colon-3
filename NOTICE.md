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

## Licensing

Under CERN-OHL-P-2.0 section 3.4, this modified design is distributed under the MIT License (`LICENSE`), with these notices and a copy of CERN-OHL-P-2.0.

Redistribution requires:

1. `NOTICE.md`, `LICENSE` and `LICENSE-CERN-OHL-P-2.0.txt` included.
2. A dated note here describing any further changes.
