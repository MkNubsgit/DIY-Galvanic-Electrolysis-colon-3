# Shows which fault the firmware stopped on, for use while the screen isn't fitted.
# Thonny: click Stop, open this file, click Run. Nothing is saved to the Pico and the outputs stay off.
from machine import I2C, Pin
import main

i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=100000)
found = i2c.scan()
names = {0x48: "ADC", 0x62: "DAC", 0x3C: "screen"}
print("I2C:", ", ".join("%s 0x%02X" % (names.get(a, "?"), a) for a in found) or "nothing answered")
for a, n in ((0x48, "ADC"), (0x62, "DAC")):
    if a not in found:
        print(n, "not answering")

app = main.App()
try:
    if app.fault:
        print("Fault at startup:", app.fault)
    else:
        for _ in range(200):
            app.tick()
        print("No fault in 200 loops. VSYS %.2f V" % app.batt)
except main.Fault as e:
    print("Fault in the loop:", e)
except OSError as e:
    print("Fault in the loop: I2C BUS ERROR", e)
except Exception as e:
    print("Fault in the loop: BUG", type(e).__name__, e)
finally:
    app.make_safe()
