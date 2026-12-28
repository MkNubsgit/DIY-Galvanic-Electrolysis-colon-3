# Runs the firmware's main loop for up to 30 s without the watchdog and prints the fault it stops on.
# If it freezes, click Stop: the traceback shows the line it was stuck on. Start in safe mode, then run from Thonny.
import time, sys
import main

app = main.App()
print("Startup fault:", app.fault or "none")
t0 = time.ticks_ms()
last = t0
n = 0
try:
    while not app.fault and time.ticks_diff(time.ticks_ms(), t0) < 30000:
        t = time.ticks_ms()
        app.tick()
        n += 1
        dt = time.ticks_diff(time.ticks_ms(), t)
        if dt > 300:
            print("Slow loop: %d ms at loop %d" % (dt, n))
        if time.ticks_diff(time.ticks_ms(), last) >= 1000:
            last = time.ticks_ms()
            print("%2d s  %d loops  VSYS %.2f V" % (time.ticks_diff(last, t0) // 1000, n, app.batt))
    print("No fault in 30 s" if not app.fault else "Fault: " + app.fault)
except main.Fault as e:
    print("Fault in the loop:", e)
except OSError as e:
    print("I2C BUS ERROR:", e)
    sys.print_exception(e)
except KeyboardInterrupt as e:
    print("Stopped at loop %d" % n)
    sys.print_exception(e)
except Exception as e:
    print("BUG:", type(e).__name__, e)
    sys.print_exception(e)
finally:
    app.make_safe()
