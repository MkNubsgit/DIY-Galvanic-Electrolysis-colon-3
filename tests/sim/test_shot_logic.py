# Runs the firmware's Shot controller (firmware/main.py) on the desktop with simulated readings.
# MicroPython modules are replaced by stubs.py. Run: python3 tests/sim/test_shot_logic.py [path to main.py]
# Default: firmware/main.py (B8, rev C). For rev D: python3 tests/sim/test_shot_logic.py firmware/revD/main.py
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stubs  # noqa: F401  (installs machine, rp2 and framebuf stubs)

MAIN = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "firmware", "main.py")
src = open(MAIN).read().split("\n# ======================================================================\n# Settings and screens")[0]
fw = {}
exec(compile(src, "main.py", "exec"), fw)


class Pump:
    def stop(self): pass
    def feed(self): pass


class Dac:
    def set_ma(self, ma): pass
    def off(self): pass


def readings(hv, ma):
    """sense, mon, drop as the ADC would report them for booster voltage hv and current ma."""
    mon = hv / fw["MON_DIV"]
    drop = ma * fw["R5_K"] / (fw["MON_DIV"] * fw["MON_LOAD"])
    return ma * fw["R12_K"], mon, drop


def run(profile, hv_charge, hv_run=None, current_frac=1.0, secs=3.0):
    """Pedal released, then held. Returns the shot result or 'FAULT <name>'."""
    sh = fw["Shot"](Pump(), Dac())
    dt = 0.01
    try:
        for _ in range(12):                       # pedal up: RELEASE -> READY
            sh.step(dt, 0.0, 2.0, 2.0, lambda: profile)
        t = 0.0
        while t < secs and sh.result == "":
            running = sh.state == fw["RUN"]
            ma = sh.set * current_frac if running else 0.0
            hv = hv_run if (running and hv_run) else hv_charge
            sh.step(dt, *readings(hv, ma), lambda: profile)
            t += dt
    except fw["Fault"] as e:
        return "FAULT " + str(e)
    return sh.result or "RUNNING"


def treat(ma):
    return fw["TreatProfile"](10, ma, 0.5)


CASES = [
    ("Booster 0.13 V over need, 1.0 mA", lambda: run(treat(1.0), fw["hv_need"](1.0) + 0.13), "DONE"),
    ("Booster 1 V under need, 1.0 mA", lambda: run(treat(1.0), fw["hv_need"](1.0) - 1.0), "LOW VOLTAGE"),
    ("8.5 V booster", lambda: run(treat(0.3), 8.5), "FAULT BOOSTER LOW"),
    ("No current, booster fine", lambda: run(treat(0.5), 12.0, current_frac=0.0), "NO CONTACT"),
    ("Booster sags to 6 V in a shot", lambda: run(treat(0.5), 12.0, hv_run=6.0, current_frac=0.3), "LOW VOLTAGE"),
    ("Bench test at need + 0.13 V", lambda: run(fw["BenchProfile"](), fw["BenchProfile"]().hv_min + 0.13, secs=8), "DONE"),
    ("Bench test 1 V under need", lambda: run(fw["BenchProfile"](), fw["BenchProfile"]().hv_min - 1.0, secs=8),
     # B8 (rev C) needs only the 9 V floor, so 1 V under is a failed stage; B9 (rev D) needs more than 10 V
     "LOW VOLTAGE" if fw["BenchProfile"]().hv_min - 1.0 >= fw["HV_FLOOR"] else "FAULT BOOSTER LOW"),
]


def main():
    lim = fw.get("LIMIT_V", 0.0)
    assert fw["hv_need"](0.3) == 9.0 and abs(fw["hv_need"](1.0) - (12.0 + lim)) < 1e-9
    failed = 0
    for name, fn, want in CASES:
        got = fn()
        ok = got == want
        failed += not ok
        print("%-32s %-18s %s" % (name, got, "ok" if ok else "FAIL (want %s)" % want))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
