# Runs the booster with the output switched off and prints its voltage as it charges, then holds
# it running until you click Stop, so each stage can be measured with a meter. The jacks stay dead as long as
# the pedal is not pressed. Run from Thonny in safe mode.
import time
from machine import I2C, Pin
import main

i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=400000)
dac = main.Dac(i2c)                  # current control off: Q1 stays off
adc = main.Adc(i2c)
pump = main.Pump()

def hv():
    return adc.read(main.Adc.HV) * main.MON_DIV

try:
    print("Before start: %.2f V" % hv())
    pump.supply.value(1)
    time.sleep_ms(200)
    print("Supply on, not pumping: %.2f V (expect about 2.5 to 3 V)" % hv())
    t0 = time.ticks_ms(); t12 = None
    while time.ticks_diff(time.ticks_ms(), t0) < 1000:
        pump.feed()
        v = hv(); t = time.ticks_diff(time.ticks_ms(), t0)
        if t12 is None and v >= main.HV_MIN: t12 = t
        if t % 100 < 8: print("%4d ms  %5.2f V" % (t, v))
    print("Reached 12 V at", t12, "ms (the firmware allows 800 ms)")
    print("Holding until you click Stop. Measure rows 22-42 and 24-36 (column a side) to a - rail.")
    t0 = time.ticks_ms()
    while True:
        pump.feed()
        if time.ticks_diff(time.ticks_ms(), t0) % 10000 < 3: print("  %.2f V" % hv())
        time.sleep_ms(2)
except KeyboardInterrupt:
    pass
finally:
    pump.kill()
    dac.off()
    print("Booster off.")
