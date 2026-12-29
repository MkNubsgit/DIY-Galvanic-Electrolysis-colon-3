# Parts list, rev D (integrated PCB)

One complete unit. Files: `jlcpcb-revD-bom.csv` and `jlcpcb-revD-cpl.csv` (JLC assembly).

## Fitted by JLCPCB

PCB: `pcb/revD/Electrolysis-revD-gerbers.zip`, 2 layers, 128 × 56 mm, standard PCBA (through-hole jacks, switch, encoder and battery connectors included).

Every part on the board, 115 placements, is in `jlcpcb-revD-bom.csv` with its LCSC number. Rotations and centres in `jlcpcb-revD-cpl.csv` are fitted to JLC's own footprints (`pcb/revD/tools/cpl_fit.json`); every JLC pad lands on its board pad. Diode and LED polarity was checked against JLC's placement preview.

## Other parts

| Qty | Part | Use |
|---|---|---|
| 1 | 0.96 in SSD1306 I2C OLED module, pin order GND VCC SCL SDA | screen, soldered into J5 |
| 1 | Knob for a 6 mm D shaft | encoder |
| 1 | EEMB 963450 LiPo, 3.7 V 1800 mAh, 9.6 × 34 × 50 mm, JST-PH 2.0 plug, protection board ([Amazon](https://www.amazon.com/dp/B08ZCQXFX4)) | battery, J6. Any 1S pack of 500 mAh or more up to 60 × 50 × 10 mm fits the bay |
| 1 | 10 kΩ NTC thermistor, B3950, 1%, epoxy bead (MF52B or similar) | pack temperature, J7 |
| 1 | JST-PH 2.0 2-pin pigtail ([20-pack](https://www.amazon.com/JST-PH-Connector-Silicone-Cables-Female/dp/B0D7Q9HJLQ)) | spliced onto the thermistor's legs |
| 4 | M3 × 16 flat head screws, DIN 965 | lid and board |
| 2 | M3 × 8 flat head screws | battery door |
| 1 | Double-sided foam tape, about 0.5 mm | under the pack |
| 1 | Kapton or electrical tape | holds the thermistor on the pack |
| 1 | Heat-shrink, small and red/black | thermistor legs and joints; marking the return (red) and probe (black) plugs |
| 1 | Standard resin, about 80 g | case base, lid and door (`case/revD/`) |
| 1 | Probe pen, return electrode and foot pedal, each on a 3.5 mm plug | from rev B/C |
| 1 | 4.7 kΩ resistor | firmware bench test |
| 1 | Paperclip | presses BOOT and RESET through the lid pinholes |

## Before plugging in the pack

JST-PH packs are sold wired both ways round. J6 pin 1 is negative and pin 2 is positive (Adafruit convention, + marked on the silkscreen). Check the pack with a meter first; if it is reversed, swap the two crimp pins in the plug housing.

The thermistor should read about 10 kΩ at room temperature. The charger does not charge with it open or shorted.
