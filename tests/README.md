# Tests

## sim/

Runs the firmware's shot controller on a desktop with simulated ADC readings. No board needed.

```
python3 tests/sim/test_shot_logic.py
```

Covers the B8 voltage thresholds: a 12.13 V booster at 1 mA (DONE), 11 V at 1 mA (LOW VOLTAGE), 8.5 V (BOOSTER LOW), no current with good voltage (NO CONTACT), a sag during a shot (LOW VOLTAGE), and the bench test at 12.13 V (DONE). Exits with 1 if any case fails.

## bench/

MicroPython scripts for the assembled board. Start the Pico in safe mode (hold the knob while plugging in USB), open a script in Thonny and click Run without saving it to the Pico. Each script imports `main.py` from the Pico for its classes and constants. Use the 4.7 kΩ test plug in the jacks, never skin.

| Script | Use |
|---|---|
| `fault_check.py` | Lists the I2C devices found and prints the fault the firmware stops on. |
| `tick_check.py` | Runs the main loop for 30 s without the watchdog and prints the fault it stops on. |
| `booster_check.py` | Charges the booster with the output off and logs its voltage, then holds it running for meter checks of each stage. |
| `charge_check.py` | Repeats the firmware's charge-up with the current at zero and logs both current readings, to trace OVERCURRENT or CURRENT MISMATCH. |
| `drive_check.py` | Holds the current control at 0.30 mA with the booster off, for measuring the op-amp and gate drive. |
| `loop_check.py` | Steps the current setting at low voltage (booster powered, not pumping) and logs the readings, to check that the current loop regulates. |
| `pedal_check.py` | Reads ADC A0, A2 and A3 with the booster idle, to trace LEAK AT ZERO. |

Booster drive pins: GP6–GP9 (firmware B7 and later).
