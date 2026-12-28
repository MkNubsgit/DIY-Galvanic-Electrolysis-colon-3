# Holds the current control at 0.30 mA with the booster off, so the gate drive can be measured
# with a meter. No output voltage is made. Run from Thonny in safe mode; it runs until you click Stop.
import time
from machine import I2C, Pin
import main

for n in (6, 7, 8, 9, 20):
    Pin(n, Pin.OUT, value=0)          # booster off and unpowered
i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=100000)
dac = main.Dac(i2c)
try:
    dac.set_ma(0.30)
    d = i2c.readfrom(main.Dac.ADDR, 5)
    print("DAC reports: power-down bits %d (0 = output on), code %d (expect about 1192)"
          % ((d[0] >> 1) & 3, (d[1] << 4) | (d[2] >> 4)))
    print("DAC set for 0.30 mA, booster off. Measure now. Click Stop when done:")
    print("  DAC VOUT (j54) ~0.96 V | U1 pin 3 (row 58) ~0.30 V | U1 pin 1 (row 56) ~3 V | Q1 gate (row 51) ~3 V")
    t0 = time.time()
    while True:
        time.sleep(30)
        print("still on, %d s" % (time.time() - t0))
except KeyboardInterrupt:
    pass
finally:
    dac.off()
    print("DAC off.")
