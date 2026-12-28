# Checks that the current control regulates, at low voltage: the booster is powered but not
# pumping (about 3 V), so at most about 0.37 mA can flow through the 4.7 k test plug.
# Test plug in both jacks, never skin. Run from Thonny in safe mode and hold the pedal down.
import time
from machine import I2C, Pin
import main

i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=400000)
dac = main.Dac(i2c)
adc = main.Adc(i2c)
pump = main.Pump()                  # pins low, not pumping

def read():
    lo = adc.read(main.Adc.SENSE) / main.R12_K
    mon = adc.read(main.Adc.HV)
    drop = adc.read(main.Adc.DROP)
    hi = drop * main.MON_DIV * main.MON_LOAD / main.R5_K
    return lo, hi, mon * main.MON_DIV, (mon - drop) * main.MON_DIV

try:
    pump.supply.value(1)
    print("Hold the pedal down now.")
    time.sleep(3)
    print(" set mA   low mA  high mA   HV V   return V")
    for ma in (0.0, 0.05, 0.10, 0.20, 0.30):
        dac.set_ma(ma)
        time.sleep_ms(300)
        r = [read() for _ in range(5)]
        lo, hi, hv, ret = [sum(x[i] for x in r) / 5 for i in range(4)]
        print("  %.2f    %6.3f   %6.3f   %5.2f   %5.2f" % (ma, lo, hi, hv, ret))
    print("With nothing limiting it, about 0.37 mA flows (3 V across 7.7 k).")
    dac.set_ma(0.20)
    print("Holding 0.20 mA. Keep the pedal down, measure a46, a60, a50, d50 and d52, then click Stop.")
    while True:
        time.sleep(1)
        lo, hi, hv, ret = read()
        print("  low %.3f  high %.3f  HV %.2f  return %.2f" % (lo, hi, hv, ret))
except KeyboardInterrupt:
    pass
finally:
    dac.off()
    pump.kill()
    print("Off. You can let go.")
