# Reads ADC A0, A2 and A3 with the booster idle, to trace a LEAK AT ZERO fault.
# Start the Pico in safe mode (hold the knob while plugging in USB), nothing in the jacks.
# Run from Thonny without saving it to the Pico. Hold the pedal for a few seconds partway through.
from machine import Pin, I2C
import time

i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=400000)
i2c.writeto(0x62, b"\x10\x00")      # DAC output off
Pin(20, Pin.OUT, value=1)            # booster supply on, booster not pumping (about 3 V on the ladder)


def rd(mux):                         # single-ended, 4.096 V range: 4 = A0, 6 = A2, 7 = A3
    i2c.writeto(0x48, bytes((1, 0x83 | (mux << 4), 0xE3)))
    time.sleep_ms(5)
    b = i2c.readfrom_mem(0x48, 0, 2)
    v = (b[0] << 8) | b[1]
    if v & 0x8000:
        v -= 65536
    return v * 4.096 / 32768


try:
    for k in range(30):
        a0, a2, a3 = rd(4), rd(6), rd(7)
        off = (a2 - a3) / a2 if a2 > 0.05 else 0.0
        print("A0 %.3f V   A2 %.3f V   A3 %.3f V   A2-A3 %+.1f%%" % (a0, a2, a3, off * 100))
        time.sleep_ms(500)
finally:
    Pin(20, Pin.OUT, value=0)        # booster supply off again
