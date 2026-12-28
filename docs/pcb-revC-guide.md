# PCB rev C wiring and component guide

## Overview

On the rev C board you solder 29 through-hole parts plus the Pico, solder the buzzer onto its pads, then wire 8 pad groups to the battery, pedal, jacks, encoder and screen. JLC has already fitted the ADC, DAC, op-amp and their small parts, and there are no jumper wires. The board runs firmware B7 or later, which drives the booster from GP6–GP9.

| Fitted by JLC | Part | Job |
| --- | --- | --- |
| U1 | MCP6002 (SOIC-8) | op-amp current loop |
| U2 | ADS1115 (VSSOP-10) | ADC, I2C 0x48 |
| U3 | MCP4725 (SOT-23-6) | DAC, I2C 0x62 |
| C6, C8, C9 | 100 nF | chip supply decoupling |
| C7 | 1 nF | stops the op-amp ringing |
| C10 | 1 µF | DAC supply |
| R18, R19 | 4.7 kΩ | I2C pull-ups (SDA, SCL) |

**How the silkscreen marks orientation:**

- **Square pad:** the diode’s cathode (stripe end, also marked K), the capacitor’s + lead (also marked +), and pin 1 of the Pico and of each wire pad group.
- **Q1:** the silkscreen line marks the flat face, which points toward the bottom edge. The pads are labelled D G S.
- **Pico:** the outline is marked USB at the end that sits at the board edge.

**Tools:** soldering iron, solder, flux, flush cutters, a multimeter and hookup wire. Keep the iron off the JLC chips; their joints are already done.

## Board map

The maps show the board from the top, USB end on the left, with every part in its place and the right way round. The left half holds the Pico and the booster; the right half holds the output stage and the current loop. Grey shapes are JLC’s chips, orange pads take off-board wires, and a square pad marks K, + or pin 1.

![Rev C assembly map, whole board](pcb-revC/assembly-map-full.png)

**Left half: Pico, booster, encoder pads and buzzer**

![Rev C assembly map, left half](pcb-revC/assembly-map-left.png)

**Right half: output stage, current loop, pedal and jack pads**

![Rev C assembly map, right half](pcb-revC/assembly-map-right.png)

## Component list

The resistors can go in either way round. Every part in the second table has a polarity, and the square pad marks which way it goes.

**Resistors (all 1/4 W)**

| Value | Parts | Qty | 5-band code (1%) | 4-band code |
| --- | --- | --- | --- | --- |
| 220 Ω | R1, R2, R3, R4, R17 | 5 | red red black black brown | red red brown gold |
| 1 kΩ | R10, R12 | 2 | brown black black brown brown | brown black red gold |
| 2 kΩ | R5 | 1 | red black black brown brown | red black red gold |
| 10 kΩ | R11, R13 | 2 | brown black black red brown | brown black orange gold |
| 15 kΩ | R9 | 1 | brown green black red brown | brown green orange gold |
| 33 kΩ | R8 | 1 | orange orange black red brown | orange orange orange gold |
| 100 kΩ | R7, R15, R16 | 3 | brown black black orange brown | brown black yellow gold |
| 470 kΩ | R6, R14 | 2 | yellow violet black orange brown | yellow violet yellow gold |

1% resistors usually carry 5 bands; parts pulled from your kit carry 4. Measure each one with the meter before soldering if the bands are hard to read.

**Parts with a polarity**

| Parts | Value | Orientation |
| --- | --- | --- |
| D1–D6 | 1N5819 Schottky diode | stripe on the square pad marked K |
| C1–C5 | 4.7 µF 50 V electrolytic | longer lead (+) in the square pad marked +; the stripe on the can is the − side |
| Q1 | ZVNL110A MOSFET | flat face toward the bottom edge, matching the silkscreen line; legs D G S left to right |
| Pico | Raspberry Pi Pico H | USB end at the board edge marked USB; pin 1 on the square pad |

The capacitor pads are 5 mm apart and the capacitor leads 2 mm, so bend the leads out slightly to reach the pads.

## Soldering order, step by step

Solder the lowest parts first so each one stays flat when the board is face down. Put a part in from the top, bend its leads out underneath, solder, then trim.

1. **Inspect the JLC side.** Under good light, check U1, U2 and U3 for bridges between neighbouring legs. A bridge on these chips is the one fault you can’t fix by reworking your own joints, so raise it with JLC if you find one.
2. **Resistors R1–R17.** Do one value at a time, using the resistor table. Measure each one before it goes in.
3. **Diodes D1–D6.** Stripe on the square K pad. D1–D5 make the zig-zag chain in the middle; D6 sits just right of the Pico’s top corner.
4. **Q1.** Flat face toward the bottom edge. Leave about 3 mm of leg above the board so the iron doesn’t heat the body for long.
5. **Capacitors C1–C5.** + lead in the square pad. They sit in the bottom row, under the diodes.
6. **Buzzer.** Its leads are 6.5 mm apart and the J9 pads 2.54 mm, so bend the leads inward to reach them, then solder it sitting flat just beside the pads. It has no polarity. The case’s sound holes sit over this spot.
7. **Pico.** Solder two opposite corner pins first, check it’s flat against the board, then do the other 38. Look along each header row for bridges when you’re done.
8. **Clean the flux** off the back with isopropyl alcohol and a brush. Then check under a light for bridges, especially between the Pico pins and around D1–D5.
9. **Off-board wires.** Wire the other 8 pad groups last, using the wiring table in the next section. Tin each wire end before you solder it to the pad.

After step 8, run the meter checks in the last section before any wires go on. A short is much easier to find on a bare board.

## Off-board wiring

Every off-board connection goes to a labelled pad, so you only need the label on the board and the part’s own pin name. Pin 1 of each group is the square pad.

| Pad (board label) | Goes to | Notes |
| --- | --- | --- |
| J1 BAT+ | AA holder red wire, after its switch | through D6, so a reversed battery can’t power the board |
| J2 BAT− | AA holder black wire | top-left corner, beside the Pico |
| J3 PEDAL C | foot switch common wire | bottom edge, middle |
| J4 PEDAL NO | foot switch normally-open wire | find it with the meter: it connects to common only while you press the pedal |
| J5 RETURN | return jack: tip, ring and sleeve, all three joined | right of R9, bottom right |
| J6 PROBE | probe jack: tip only | leave the probe jack’s ring and sleeve unconnected |
| J7 OLED G V SCL SDA | screen GND, VCC, SCL, SDA, in that order | check the labels on your screen: some modules swap GND and VCC |
| J8 ENC G A B SW G | encoder C, A, B, one switch pin, other switch pin | encoder pins run A–C–B with C in the middle; the two switch pins are on the other side |
| J9 BUZ − + | the buzzer itself, soldered on the board (soldering step 6) | the TDK piezo has no polarity |

Keep the probe and return wires away from the booster area (R1–R4, D1–D5, C1–C5) so switching noise doesn’t couple into the current measurement.

## Checks before first power-up

Do these with the board unpowered and no wires attached. Put the meter’s black lead on any square GND pad (J8 pin 1 or J9 pin 1) and the red lead on the point listed. The meter should never beep on any of them.

| Red lead on | Expect | If it’s wrong |
| --- | --- | --- |
| Pico pin 36 (3V3) | well above 100 Ω, no beep | bridge on the Pico header or around U1–U3 |
| Pico pin 39 (VSYS) | no beep | bridge at D6 or the Pico header |
| C5 + pad (HV) | climbs to about 570 kΩ as C5 charges | R6 or R7 wrong value or not soldered |
| J5 RETURN | about 570 kΩ | R14 or R15 |
| Q1 middle leg (gate) | about 100 kΩ | R16 |
| Q1 right leg (source) | about 1 kΩ | R12 |
| J6 PROBE | open, or very high | Q1 shorted or a bridge at its legs |

**First power-up, in this order:**

1. **USB only, no battery.** Flash firmware B8 if the Pico is new. The screen should come up.
2. **Run fault\_check.py.** It should find the screen at 0x3C, the ADC at 0x48 and the DAC at 0x62, with no fault.
3. **Run booster\_check.py.** HV should pass 12 V within 0.8 s and settle around 14–15 V. If it stops near 12 V or lower, measure the top pad of R1–R4 while it runs: each should read about 1.6 V.
4. **Plug in the test plug and run the bench test.** It should pass with no NO CONTACT, LOW VOLTAGE or OVERCURRENT result.
5. **Battery last.** Switch to the AA holder and repeat the bench test.
