# Repeats the firmware's booster charge-up with the current set to zero and logs High and Low,
# to see why a fault trips before any dose (0.0 LU): OVERCURRENT or CURRENT MISMATCH.
# 4.7 kOhm test plug in the jacks, never skin. Start in safe mode (hold the knob while plugging in
# USB), then Run this from Thonny without saving it to the Pico. Hold the pedal when asked.
import time
from machine import Pin, I2C
import main as fw                      # the firmware's own classes and constants; does not start the app

i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=400000, timeout=10000)
dac = fw.Dac(i2c)                      # DAC output off: Q1 stays off, no current
adc = fw.Adc(i2c)
pump = fw.Pump()                       # booster stopped
K = fw.MON_DIV * fw.MON_LOAD / fw.R5_K


def read():                            # same order as the firmware loop: sense, HV, drop across R5
    s = adc.read(fw.Adc.SENSE)
    m = adc.read(fw.Adc.HV)
    d = adc.read(fw.Adc.DROP)
    return s / fw.R12_K, m, d


rows = []
ok = False
off = 0.0
try:
    pump.supply.value(1)
    print("Hold the pedal down now and keep holding.")
    time.sleep_ms(3000)
    lo, m, d = read()
    if d < 1.0 and m - d > 0.15 and m - d > 0.3 * m:
        for i in range(6):             # same offset measurement as the firmware's CHECK step
            lo, m, d = read()
            off += (d - lo * fw.R5_K / (fw.MON_DIV * fw.MON_LOAD)) / m
        off /= 6
        t0 = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), t0) < 1000:
            pump.feed()
            lo, m, d = read()
            rows.append((time.ticks_diff(time.ticks_ms(), t0), m * fw.MON_DIV, lo, (d - off * m) * K))
        ok = True
    else:
        print("Pedal not seen as pressed: A2 %.3f V, A3 %.3f V" % (m, m - d))
finally:
    pump.kill()                        # booster stopped, supply off
    dac.off()

if ok:
    print("Done, you can let go. Offset %.2f%%" % (off * 100))
    print("  ms    HV V   Low mA  High mA")
    run = worst = ov = ovw = 0
    for i, (t, hv, lo, hi) in enumerate(rows):
        run = run + 1 if abs(hi - lo) > 0.05 else 0
        ov = ov + 1 if max(lo, hi - 0.03) > 0.05 else 0
        worst = max(worst, run); ovw = max(ovw, ov)
        if i < 40 or i % 10 == 0 or run or ov:
            print("%4d  %6.2f  %7.3f  %7.3f%s%s" % (t, hv, lo, hi, "  mismatch" if run else "", "  over" if ov else ""))
    t12 = None
    for t, hv, lo, hi in rows:
        if hv >= 12:
            t12 = t
            break
    print("Low max %.3f mA. High max %.3f, min %.3f mA." % (max(r[2] for r in rows), max(r[3] for r in rows), min(r[3] for r in rows)))
    print("Longest run flagged over: %d (2 trips OVERCURRENT). Mismatch: %d (3 trips CURRENT MISMATCH)." % (ovw, worst))
    print("HV reached 12 V at %s ms, ended at %.2f V." % (t12, rows[-1][1]))
