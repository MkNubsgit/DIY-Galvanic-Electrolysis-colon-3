# Parts list, rev C (PCB)

One complete unit. Files: `jlcpcb-revC-bom.csv` and `jlcpcb-revC-cpl.csv` (JLC assembly), `digikey-pcb-revC.csv` (DigiKey order).

## Fitted by JLCPCB

PCB: `pcb/revC/Electrolysis-revC-gerbers.zip`, 2 layers, 184.2 × 47 mm, economic PCBA.

| Ref | Part | LCSC |
|---|---|---|
| U1 | MCP6002T-I/SN, SOIC-8 | C7377 |
| U2 | ADS1115IDGSR, VSSOP-10 | C37593 |
| U3 | MCP4725A1T-E/CH, SOT-23-6 | C61423 |
| C6, C8, C9 | 100 nF 50 V X7R 0603 | C14663 |
| C7 | 1 nF 50 V X7R 0603 | C1588 |
| C10 | 1 µF 50 V X5R 0603 | C15849 |
| R18, R19 | 4.7 kΩ 1% 0603 | C23162 |

## DigiKey (through-hole and controls)

| Qty | DigiKey | Part | Use |
|---|---|---|---|
| 1 | 2648-SC0917-ND | Raspberry Pi Pico H | controller |
| 1 | 1528-423-ND | Adafruit 423 foot switch | pedal |
| 1 | PEC11R-4220F-S0024-ND | Bourns PEC11R encoder, 6 mm D shaft | knob |
| 1 | 4654-CL178883-ND | CLIFF CL178883 knob, 6 mm D | encoder knob |
| 2 | ZVNL110A-ND | ZVNL110A MOSFET | Q1 plus spare |
| 10 | 641-1466-1-ND | 1N5819 Schottky | D1–D6 |
| 10 | P5177-ND | 4.7 µF 50 V electrolytic | C1–C5 |
| 1 | 445-2525-1-ND | TDK PS1240P02BT piezo | buzzer, soldered beside J9 |
| 3 | A1680-ND | crimp sockets | needle pen |

Resistors, Stackpole RNMF 1% 1/4 W, packs of 10:

| Value | DigiKey | Refs |
|---|---|---|
| 220 Ω | S220CACT-ND | R1–R4, R17 |
| 1 kΩ | S1KCACT-ND | R10, R12 |
| 2 kΩ | S2KCACT-ND | R5 |
| 4.7 kΩ | S4.7KCACT-ND | bench test plug |
| 10 kΩ | S10KCACT-ND | R11, R13 |
| 15 kΩ | S15KCACT-ND | R9 |
| 33 kΩ | RNMF14FTC33K0CT-ND | R8 |
| 100 kΩ | S100KCACT-ND | R7, R15, R16 |
| 470 kΩ | S473KCACT-ND | R6, R14 |

## Amazon (sized for the case)

| Qty | Part | Use |
|---|---|---|
| 1 | 0.96" SSD1306 I2C OLED, 4 pin (GND VCC SCL SDA), 128 × 64 | screen, address 0x3C |
| 1 | Arnorin 3.5 mm stereo panel-mount terminal-block jack, 2 pack | probe and return jacks, 6.5 mm holes |
| 1 | 3 × AA battery holder with switch | power, 3 × Ni-MH AA |
| 2 | 3.5 mm plug to bare wire cable | needle pen lead, return pad lead |

## Other

- Sterile single-use galvanic electrolysis needles (Texas Electrolysis Supply).
- Return electrode pad or strap.
- Bench test plug: two 3.5 mm plugs joined through 4.7 kΩ (see the build guide).
- Hookup wire, solder, flux, isopropyl alcohol.
- 5 × M3 self-tapping screws for the compact case lid.
