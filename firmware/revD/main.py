# Galvanic electrolysis controller, hardware rev B (breadboard), rev C (PCB with Pico) and rev D (RP2040 on the PCB).
# RP2040, MicroPython 1.22+ (rev D: flash the Raspberry Pi Pico build). Save to the board as main.py.
#
# Requires the booster drive on GP6-GP9 (GP6/GP8 phase A to
# rows 24/32, GP7/GP9 phase B to rows 28/36); GP16-GP19 unused. GP20 supplies the booster, the pedal is in series with
# the output, and the ADC reads both sides of R5.
#
# Knob held at power-up: Python prompt, outputs off.

from machine import Pin, I2C, PWM, ADC, WDT, mem32, reset_cause, WDT_RESET
import framebuf
import gc
import json
import os
import rp2
import time

VERSION = "B9"

# ---- Board values ----
R5_K = 2.0          # kOhm, in series with the output
R12_K = 1.0         # kOhm, current sense. 1 V = 1 mA
DAC_DIV = 3.2       # (R8 + R9) / R9 = (33k + 15k) / 15k
MON_DIV = 6.6       # (560k + 100k) / 100k on rev D. 5.7 (470k) on rev B and rev C
MON_LOAD = 1.025    # corrects for ADC input load on the dividers
V33 = 3.3
ENC_STEPS = 4       # encoder transitions per detent (2 if it skips detents)

# ---- Hard limits (menus are clamped to these) ----
I_MAX = 1.00        # mA, highest setting
I_TRIP = 1.15       # mA, instant fault
LU_MAX = 90         # LU (units of lye) per shot
T_MAX = 60.0        # seconds per shot
LEAK_MAX = 0.03     # mA allowed while the current is set to zero
HV_FLOOR = 9.0      # V, booster output below this means a failed stage (BOOSTER LOW)
HV_BASE = 4.0       # V, Q1 headroom plus margin
HV_PER_MA = 8.0     # V per mA: R5 + R12 (3 kOhm) plus 5 kOhm for skin and needle
BATT_FLAT = 3.3     # V, VSYS below this locks treatment. Rev D 1S Li-ion; 2.9 on rev B and rev C (3 x NiMH)
BATT_LOW = 3.5      # V, VSYS below this shows LOW. 3.2 on rev B and rev C
BATT_OFF = 3.2      # V, idle below this for 10 s: outputs and screen off until USB power returns. 2.8 on rev B and rev C
LIMIT_V = 1.3       # V, drop across the rev D current limiter (Q2, Q3) at 1 mA. 0.0 on rev B and rev C
PLUG_K = 4.7        # kOhm, bench test resistor
STALL_US = 60000    # us, maximum gap between current readings
WDT_MS = 800

DEFAULTS = {"lu": 10, "ma": 0.30, "ramp": 0.5, "bench": ""}
BENCH_STEPS = (0.10, 0.30, 0.50, 0.70, 1.00)


class Fault(Exception):
    pass


def hv_need(ma):
    """Booster output needed to drive ma through R5, R12, Q1, the limiter and 5 kOhm of skin and needle."""
    return max(HV_FLOOR, HV_BASE + LIMIT_V + HV_PER_MA * ma)


# ======================================================================
# Hardware
# ======================================================================

# Each FIFO word runs the booster for 10 cycles (10 ms). With the FIFO empty
# the booster stops with all four pins low.
@rp2.asm_pio(set_init=(rp2.PIO.OUT_LOW,) * 4)
def _pump_prog():
    wrap_target()
    pull(block)
    mov(x, osr)
    label("cycle")
    set(pins, 0b0101)[31]
    set(pins, 0b1010)[30]
    jmp(x_dec, "cycle")
    set(pins, 0b0000)
    wrap()


class Pump:
    def __init__(self):
        for n in (6, 7, 8, 9, 20):
            Pin(n, Pin.OUT, value=0)
            # Pad control: 12 mA drive strength. 0x4001C004 is GPIO0 on the RP2040
            # (different on the RP2350 / Pico 2).
            r = 0x4001C004 + 4 * n
            mem32[r] = mem32[r] | 0x30
        # GP20 supplies the booster. Low: no output, even with Q1 failed and the
        # pedal held. Low after reset.
        self.supply = Pin(20, Pin.OUT, value=0)
        self.on = False
        self.sm = rp2.StateMachine(0, _pump_prog, freq=64000, set_base=Pin(6))
        self.stop()

    def stop(self):
        self.sm.active(0)
        # Re-initialising empties the FIFO and drives the pins low.
        self.sm.init(_pump_prog, freq=64000, set_base=Pin(6))
        self.on = False

    def kill(self):
        self.supply.value(0)
        self.stop()

    def feed(self):
        if not self.on:
            self.sm.active(1)
            self.on = True
        while self.sm.tx_fifo() < 3:
            self.sm.put(9)


class Dac:
    ADDR = 0x62

    def __init__(self, i2c):
        self.i2c = i2c
        self.off()
        # EEPROM power-on state: power-down (1k to ground), code 0. Factory default is half scale.
        d = i2c.readfrom(self.ADDR, 5)
        if (d[3] & 0x6F) != 0x20 or d[4] != 0:
            i2c.writeto(self.ADDR, b"\x62\x00\x00")
            time.sleep_ms(60)
            d = i2c.readfrom(self.ADDR, 5)
            if (d[3] & 0x6F) != 0x20 or d[4] != 0:
                raise Fault("DAC EEPROM")
        self.off()

    def off(self):
        self.i2c.writeto(self.ADDR, b"\x10\x00")  # output pulled to ground

    def set_ma(self, ma):
        ma = min(max(ma, 0.0), I_MAX)
        code = min(4095, int(ma * R12_K * DAC_DIV / V33 * 4096 + 0.5))
        self.i2c.writeto(self.ADDR, bytes((code >> 8, code & 0xFF)))


class Adc:
    ADDR = 0x48
    SENSE = (0xC5, 2.048)   # A0 to ground
    HV = (0xE3, 4.096)      # A2 to ground
    # A2 - A3: drop across R5 (divided). 4.096 V range: lower ranges load the
    # 560k dividers and read several percent low.
    DROP = (0xB3, 4.096)

    def __init__(self, i2c):
        self.i2c = i2c
        self.buf = bytearray(2)

    def read(self, ch):
        hi, fs = ch
        self.i2c.writeto(self.ADDR, bytes((1, hi, 0xE3)))
        t = time.ticks_us()
        time.sleep_us(1150)
        while True:
            self.i2c.readfrom_mem_into(self.ADDR, 1, self.buf)
            if self.buf[0] & 0x80:
                break
            if time.ticks_diff(time.ticks_us(), t) > 6000:
                raise Fault("ADC TIMEOUT")
        self.i2c.readfrom_mem_into(self.ADDR, 0, self.buf)
        v = (self.buf[0] << 8) | self.buf[1]
        if v & 0x8000:
            v -= 65536
        return v * fs / 32768


class Oled:
    ADDR = 0x3C
    INIT = (0xAE, 0xD5, 0x80, 0xA8, 0x3F, 0xD3, 0x00, 0x40, 0x8D, 0x14, 0x20, 0x00,
            0xA1, 0xC8, 0xDA, 0x12, 0x81, 0x8F, 0xD9, 0xF1, 0xDB, 0x40, 0xA4, 0xA6, 0xAF)

    def __init__(self, i2c):
        self.i2c = i2c
        self.buf = bytearray(1024)
        self.fb = framebuf.FrameBuffer(self.buf, 128, 64, framebuf.MONO_VLSB)
        self.tx = bytearray(129)
        self.tx[0] = 0x40
        self.page = 0
        self.ok = True
        try:
            for c in self.INIT:
                i2c.writeto(self.ADDR, bytes((0, c)))
        except OSError:
            self.ok = False

    def lines(self, rows, sel=-1):
        self.fb.fill(0)
        for i, t in enumerate(rows):
            if i == sel:
                self.fb.fill_rect(0, i * 8, 128, 8, 1)
            self.fb.text(t, 0, i * 8, 0 if i == sel else 1)

    def push_page(self):
        # One of 8 pages per call, so a redraw never delays a reading.
        if not self.ok:
            return
        p = self.page
        try:
            self.i2c.writeto(self.ADDR, bytes((0, 0x21, 0, 127, 0x22, p, p)))
            self.tx[1:129] = self.buf[p * 128:p * 128 + 128]
            self.i2c.writeto(self.ADDR, self.tx)
        except OSError:
            self.ok = False
        self.page = (p + 1) & 7

    def push_all(self):
        self.page = 0
        for _ in range(8):
            self.push_page()


class Beeper:
    def __init__(self):
        self.pwm = PWM(Pin(15), freq=2000, duty_u16=0)
        self.queue = []
        self.until = time.ticks_ms()

    def play(self, *notes):  # (Hz, ms). 0 Hz is a pause
        self.queue = list(notes)
        self.until = time.ticks_ms()

    def poll(self):
        if time.ticks_diff(time.ticks_ms(), self.until) < 0:
            return
        if self.queue:
            f, ms = self.queue.pop(0)
            if f:
                self.pwm.freq(f)
            self.pwm.duty_u16(32768 if f else 0)
            self.until = time.ticks_add(time.ticks_ms(), ms)
        else:
            self.pwm.duty_u16(0)


class Knob:
    TABLE = (0, -1, 1, 0, 1, 0, 0, -1, -1, 0, 0, 1, 0, 1, -1, 0)

    def __init__(self):
        self.a = Pin(10, Pin.IN, Pin.PULL_UP)
        self.b = Pin(11, Pin.IN, Pin.PULL_UP)
        self.sw = Pin(12, Pin.IN, Pin.PULL_UP)
        self.state = (self.a.value() << 1) | self.b.value()
        self.count = 0
        self.down = 0
        self.held = False
        for p in (self.a, self.b):
            p.irq(self._irq, Pin.IRQ_RISING | Pin.IRQ_FALLING)

    def _irq(self, _):
        s = (self.a.value() << 1) | self.b.value()
        self.count += self.TABLE[(self.state << 2) | s]
        self.state = s

    def turned(self):
        n = int(self.count / ENC_STEPS)
        if n:
            self.count -= n * ENC_STEPS
        return n

    def pushed(self):  # True once per press, after two matching reads
        if self.sw.value():
            self.down = 0
            self.held = False
            return False
        self.down += 1
        if self.down >= 2 and not self.held:
            self.held = True
            return True
        return False


# ======================================================================
# Current profiles
# ======================================================================

class TreatProfile:
    """Ramp up, hold, ramp down; total equals the target dose."""

    def __init__(self, lu, ma, ramp):
        self.target = min(lu, LU_MAX)
        self.ma = min(ma, I_MAX)
        self.ramp = max(ramp, 0.1)
        self.set = 0.0
        self.falling = False
        self.done = False
        self.limit_s = min(T_MAX, 3 * (self.target / (10 * self.ma) + 2 * self.ramp) + 2)
        self.hv_min = hv_need(self.ma)

    def next(self, dt, dose, lo, hi):
        step = self.ma * dt / self.ramp
        tail = 5 * self.set * self.set * self.ramp / self.ma  # dose still to come
        if dose + tail >= self.target:
            self.falling = True
        if self.falling:
            self.set -= step
            if self.set <= 0:
                self.set = 0.0
                self.done = True
        else:
            self.set = min(self.ma, self.set + step)
        return self.set


class BenchProfile:
    """Step through fixed currents into the 4.7k test resistor and record readings."""
    HOLD = 0.5

    def __init__(self):
        self.i = 0
        self.t = 0.0
        self.set = 0.0
        self.sum_lo = self.sum_hi = 0.0
        self.n = 0
        self.rows = []
        self.done = False
        self.target = 0
        self.limit_s = 10.0
        # Top step into the plug resistor plus 1 V for Q1
        self.hv_min = max(HV_FLOOR, 1.0 + LIMIT_V + max(BENCH_STEPS) * (R5_K + R12_K + PLUG_K))

    def next(self, dt, dose, lo, hi):
        want = BENCH_STEPS[self.i]
        if self.set < want:
            self.set = min(want, self.set + 2.0 * dt)
            self.t = 0.0
            return self.set
        self.t += dt
        if self.t > 0.2:
            self.sum_lo += lo
            self.sum_hi += hi
            self.n += 1
        if self.t >= self.HOLD:
            self.rows.append((want, self.sum_lo / self.n, self.sum_hi / self.n))
            self.sum_lo = self.sum_hi = 0.0
            self.n = 0
            self.t = 0.0
            self.i += 1
            if self.i == len(BENCH_STEPS):
                self.done = True
                self.set = 0.0
        return self.set

    def passed(self):
        if len(self.rows) != len(BENCH_STEPS):
            return False
        for want, lo, hi in self.rows:
            if abs(lo - want) > 0.05 * want + 0.01 or abs(hi - lo) > 0.05 * want + 0.02:
                return False
        return True


# ======================================================================
# Shot controller (all readings pass through here)
# ======================================================================

RELEASE, READY, CHECK, CHARGE, RUN, FAULT = range(6)


class Shot:
    def __init__(self, pump, dac):
        self.pump = pump
        self.dac = dac
        self.state = RELEASE
        self.n = 0
        self.up = 0
        self.profile = None
        self.result = ""
        self.idle_leak = 0
        self.clear()

    def clear(self):
        self.dose = 0.0
        self.t = 0.0
        self.set = 0.0
        self.prev_set = 0.0
        self.lo = self.hi = self.hv = 0.0
        self.offset = 0.0
        self.acc_leak = self.acc_off = 0.0
        self.over = self.diff = 0
        self.open_s = 0.0
        self.last = (0.0, 0.0, 0.0)

    def active(self):
        return self.state in (CHECK, CHARGE, RUN)

    def safe(self):
        # Booster first: stopping it does not need I2C.
        self.pump.stop()
        self.set = self.prev_set = 0.0
        self.dac.off()

    def finish(self, text):
        self.last = (self.set, self.lo, self.hi)     # before safe() zeroes the setting
        self.safe()
        self.result = text
        self.state = RELEASE
        self.n = 0

    def step(self, dt, sense, mon, drop, profile_factory):
        """Feed one set of readings. Raises Fault if anything is wrong."""
        ret = mon - drop                     # return-lead voltage, divided
        down = drop < 1.0 and ret > 0.15 and ret > 0.3 * mon
        self.up = 0 if down else self.up + 1
        self.lo = sense / R12_K
        # offset covers resistor tolerance and the return divider's own current
        self.hi = (drop - self.offset * mon) * MON_DIV * MON_LOAD / R5_K
        self.hv = mon * MON_DIV
        st = self.state

        if st == RELEASE or st == READY:
            # Between shots: measured current must be zero.
            leak = down and (self.lo > 0.05 or (self.profile and self.hi > 0.10))
            self.idle_leak = self.idle_leak + 1 if leak else 0
            if self.idle_leak >= 8:
                raise Fault("WONT TURN OFF")

        if st == RELEASE:
            self.n = 0 if down else self.n + 1
            if self.n >= 10:
                self.state = READY
                self.n = 0
            return

        if st == READY:
            self.n = self.n + 1 if down else 0
            if self.n >= 3:
                self.profile = profile_factory()
                if self.profile is None:     # treatment is locked
                    self.state = RELEASE
                    self.n = 0
                    return
                self.clear()
                self.dac.set_ma(0)
                self.state = CHECK
                self.n = 0
            return

        if st == RUN:                        # count every reading, even a bounce
            self.dose += max(self.lo, 0.0) * dt * 10

        if self.up >= 2:                     # pedal released: current is already cut
            self.finish("STOPPED")
            return
        if self.up:
            return

        if dt > STALL_US / 1e6:
            raise Fault("LOOP STALLED")

        if st == CHECK:
            # Pedal down, booster off, current set to zero: nothing should flow.
            self.n += 1
            if self.n > 2:
                self.acc_leak += self.lo
                # Subtract U1's leakage at zero so the offset covers divider mismatch only.
                real = self.lo * R5_K / (MON_DIV * MON_LOAD)
                self.acc_off += (drop - real) / mon
            if self.n == 8:
                self.offset = self.acc_off / 6
                if self.acc_leak / 6 > LEAK_MAX or abs(self.offset) > 0.06:
                    raise Fault("LEAK AT ZERO")
                self.state = CHARGE
                self.t = 0.0
                self.pump.feed()
            return

        self.pump.feed()
        self.t += dt
        self.guard()

        if st == CHARGE:
            if self.hv >= self.profile.hv_min:
                self.state = RUN
                self.t = 0.0
            elif self.t > 0.8:
                if self.hv < HV_FLOOR:
                    raise Fault("BOOSTER LOW")
                # Booster works but cannot drive this setting: lower the current.
                self.finish("LOW VOLTAGE")
            return

        # RUN
        if self.t > self.profile.limit_s:
            self.finish("TIME LIMIT")
            return
        if self.dose > LU_MAX + 2:
            raise Fault("DOSE LIMIT")
        if self.set >= 0.08 and self.lo < 0.5 * self.set:
            self.open_s += dt
            if self.open_s > 0.3:
                # Current short of the setting: booster sagging, or no path through the skin.
                self.finish("LOW VOLTAGE" if self.hv < hv_need(self.set) else "NO CONTACT")
                return
        else:
            self.open_s = 0.0
        self.prev_set = self.set
        self.set = self.profile.next(dt, self.dose, self.lo, self.hi)
        if self.profile.done:
            self.finish("DONE")
            return
        self.dac.set_ma(self.set)

    def guard(self):
        lo, hi = self.lo, self.hi
        top = max(self.set, self.prev_set)
        if lo > I_TRIP or hi > I_TRIP + 0.10:
            raise Fault("OVERCURRENT")
        self.over = self.over + 1 if max(lo, hi - 0.03) > top * 1.08 + 0.05 else 0
        if self.over >= 2:
            raise Fault("OVERCURRENT")
        # Current out (sense) must match current back (return).
        self.diff = self.diff + 1 if abs(hi - lo) > 0.05 + 0.08 * top else 0
        if self.diff >= 3:
            raise Fault("CURRENT MISMATCH")


# ======================================================================
# Settings and screens
# ======================================================================

def load_settings():
    s = dict(DEFAULTS)
    try:
        with open("settings.json") as f:
            d = json.load(f)
        s["lu"] = int(min(max(d["lu"], 5), LU_MAX))
        s["ma"] = min(max(float(d["ma"]), 0.10), I_MAX)
        s["ramp"] = min(max(float(d["ramp"]), 0.2), 2.0)
        s["bench"] = str(d["bench"])
    except (OSError, ValueError, KeyError, TypeError):
        s = dict(DEFAULTS)
    return s


def save_settings(s):
    try:
        with open("settings.json", "w") as f:
            json.dump(s, f)
    except OSError:
        pass


class App:
    def __init__(self):
        self.pump = Pump()                   # booster pins low before anything else
        self.knob = Knob()
        self.beep = Beeper()
        self.vbus = Pin(24, Pin.IN)          # high when USB is plugged in
        self.vsys = ADC(29)
        self.i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=400000, timeout=10000)
        self.dac = None
        self.oled = None
        self.fault = ""
        try:
            self.dac = Dac(self.i2c)
        except (OSError, Fault):
            self.fault = "DAC NOT FOUND"
        else:
            self.pump.supply.value(1)        # only now is the DAC known to be off
        self.oled = Oled(self.i2c)
        self.adc = Adc(self.i2c)
        self.s = load_settings()
        self.shot = Shot(self.pump, self.dac) if self.dac else None
        self.cursor = 0
        self.editing = False
        self.bench = False
        self.report = None                   # last bench run, shown until the knob is used
        self.shots = 0
        self.total = 0.0
        self.msg = "RESTARTED: HUNG" if reset_cause() == WDT_RESET else ""
        self.batt = 4.5
        self.flat_since = None
        self.loops = 0
        self.last = time.ticks_us()
        self.was_active = False
        self.lock = ""

    # ---- rules for starting -------------------------------------------
    def why_locked(self):
        if self.batt < BATT_FLAT:
            return "BATTERY FLAT"
        if self.bench:
            return ""
        if self.s["bench"] != VERSION:
            return "RUN BENCH TEST"
        if self.vbus.value():
            return "UNPLUG USB"
        if self.editing:
            return "FINISH EDITING"
        return ""

    def make_profile(self):
        self.lock = self.why_locked()
        if self.lock:
            self.msg = self.lock
            self.beep.play((300, 200))
            return None
        self.beep.play((1500, 40))
        if self.bench:
            return BenchProfile()
        return TreatProfile(self.s["lu"], self.s["ma"], self.s["ramp"])

    # ---- one pass of the main loop ------------------------------------
    def tick(self):
        sense = self.adc.read(Adc.SENSE)
        now = time.ticks_us()
        mon = self.adc.read(Adc.HV)
        drop = self.adc.read(Adc.DROP)
        dt = time.ticks_diff(now, self.last) / 1e6
        self.last = now
        sh = self.shot
        pushed = self.knob.pushed()
        if sh.active() and pushed:
            sh.finish("STOPPED")
            pushed = False
        # USB ties the electrodes to the charger's ground: end any treatment the moment it is plugged in
        if sh.active() and not self.bench and self.vbus.value():
            sh.finish("UNPLUG USB")
        sh.step(dt, sense, mon, drop, self.make_profile)
        active = sh.active()
        if self.was_active and not active:
            self.ended()
        self.was_active = active
        self.loops += 1
        if active:
            self.knob.count = 0
            if self.oled.page == 0:
                self.draw_run()
        else:
            self.menu(pushed)
            if self.oled.page == 0:
                if self.loops & 63 == 0:
                    gc.collect()
                self.batt = self.vsys.read_u16() * 3 * 3.3 / 65535
                if self.batt < BATT_OFF and not self.vbus.value():
                    if self.flat_since is None:
                        self.flat_since = time.ticks_ms()
                    elif time.ticks_diff(time.ticks_ms(), self.flat_since) > 10000:
                        self.power_down()
                else:
                    self.flat_since = None
                self.draw_menu()
        self.oled.push_page()
        self.beep.poll()

    def ended(self):
        sh = self.shot
        if self.bench:
            p = sh.profile
            ok = sh.result == "DONE" and p.passed()
            self.s["bench"] = VERSION if ok else ""
            self.save()
            if sh.result == "DONE" and self.vbus.value():
                print("set mA, low side, high side")
                for r in p.rows:
                    print("%.2f, %.3f, %.3f" % r)
                    self.wdt.feed()
            self.last = time.ticks_us()
            self.msg = "BENCH PASS" if ok else "BENCH FAIL"
            self.report = (self.msg, sh.result, list(p.rows), sh.last)
            self.bench = False
        else:
            self.msg = "%s %.1fLU" % (sh.result, sh.dose)
            if len(self.msg) > 16:                      # 16 characters per line
                self.msg = "%s %dLU" % (sh.result, round(sh.dose))
            if sh.dose > 0.5:
                self.shots += 1
                self.total += sh.dose
        if sh.result == "DONE":
            self.beep.play((1200, 60), (0, 30), (1800, 90))
        else:
            self.beep.play((500, 150))

    def save(self):
        self.wdt.feed()                      # a flash erase can take a while
        save_settings(self.s)
        self.wdt.feed()
        self.last = time.ticks_us()

    def menu(self, pushed):
        n = self.knob.turned()
        c = self.cursor
        s = self.s
        # Clear a lock message once its cause has gone; any knob action clears the message.
        if self.lock and self.msg == self.lock and self.why_locked() != self.lock:
            self.msg = self.lock = ""
        if pushed or n:
            self.msg = ""
            if self.report:
                self.report = None
                return
        if pushed:
            if c == 3:
                self.bench = not self.bench
                self.msg = "HOLD PEDAL" if self.bench else ""
            else:
                self.editing = not self.editing
                if not self.editing:
                    self.save()
        if not n:
            return
        if not self.editing:
            self.cursor = min(max(c + n, 0), 3)
            self.bench = False
        elif c == 0:
            s["lu"] = min(max(s["lu"] + n, 5), LU_MAX)
        elif c == 1:
            s["ma"] = min(max(round(s["ma"] + 0.05 * n, 2), 0.10), I_MAX)
        elif c == 2:
            s["ramp"] = min(max(round(s["ramp"] + 0.1 * n, 1), 0.2), 2.0)

    def draw_menu(self):
        s = self.s
        why = self.why_locked()
        if self.report:
            # Bench result: how the run ended, then set / low side / high side per step.
            # The first step out of tolerance (or the reading at the stop) is highlighted.
            msg, res, steps, last = self.report
            rows = [msg, res, "Set   Low   High"]
            sel = -1
            for want, lo, hi in steps:
                if sel < 0 and (abs(lo - want) > 0.05 * want + 0.01 or abs(hi - lo) > 0.05 * want + 0.02):
                    sel = len(rows)
                rows.append("%.2f%6.3f%6.3f" % (want, lo, hi))
            if res != "DONE" and len(rows) < 8:
                sel = len(rows)
                rows.append("%.2f%6.3f%6.3f" % last)
            self.oled.lines(rows, sel)
            return
        if self.bench:
            rows = ("BENCH TEST", "", "4.7k RESISTOR", "ONLY. NO SKIN.", "", "Hold pedal 5 s",
                    "Knob cancels", self.msg)
            self.oled.lines(rows)
            return
        e = "*" if self.editing else " "
        head = "READY" if not why and self.shot.state == READY else ("LOCKED" if why else "RELEASE")
        low = "LOW" if self.batt < BATT_LOW else ""
        rows = ("%-8s%-4s%.1fV" % (head, low, self.batt),
                why,
                "%sDose   %3d LU" % (e if self.cursor == 0 else " ", s["lu"]),
                "%sCurr %.2f mA" % (e if self.cursor == 1 else " ", s["ma"]),
                "%sRamp   %.1f s" % (e if self.cursor == 2 else " ", s["ramp"]),
                " Bench test",
                "%d shot%s %.0f LU" % (self.shots, "" if self.shots == 1 else "s", self.total),
                self.msg)
        self.oled.lines(rows, 2 + self.cursor)

    def draw_run(self):
        sh = self.shot
        if self.bench:
            rows = ("BENCH TEST", "", "Set  %.2f mA" % sh.set, "Low  %.3f mA" % sh.lo,
                    "High %.3f mA" % sh.hi, "HV   %.1f V" % sh.hv, "", "KEEP HOLDING")
            self.oled.lines(rows)
            return
        tgt = sh.profile.target
        limited = sh.set > 0.08 and sh.lo < 0.9 * sh.set
        self.oled.lines(("TREATING", "", "%.2f mA" % sh.lo, "%.1f / %d LU" % (sh.dose, tgt),
                         "", "", "HIGH RESISTANCE" if limited else "", "Release to stop"))
        self.oled.fb.rect(0, 34, 128, 10, 1)
        self.oled.fb.fill_rect(2, 36, int(124 * min(sh.dose / tgt, 1.0)), 6, 1)

    # ---- fault: stays here until power is cycled ----------------------
    def power_down(self):
        """Flat cell: outputs off, screen off, slow clock. Restarts when USB power returns."""
        import machine
        self.make_safe()
        try:
            self.oled.lines(("BATTERY FLAT", "", "Switching off.", "Charge by USB."))
            self.oled.page = 0
            for _ in range(8):
                self.oled.push_page()
            for _ in range(10):
                self.wdt.feed()
                time.sleep_ms(300)
            self.oled.i2c.writeto(Oled.ADDR, bytes((0, 0xAE)))
        except OSError:
            pass
        machine.freq(20000000)
        while not self.vbus.value():
            self.wdt.feed()
            time.sleep_ms(300)
        machine.reset()

    def make_safe(self):
        self.pump.kill()
        if self.dac:
            for _ in range(3):
                try:
                    self.dac.off()
                    break
                except OSError:
                    time.sleep_ms(2)

    def fault_loop(self, wdt):
        self.make_safe()
        print("FAULT:", self.fault)
        sh = self.shot
        dose = sh.dose if sh else 0
        self.oled.lines(("**** FAULT ****", "", self.fault, "", "Release pedal.",
                         "Switch off and", "find the cause.", "%.1f LU given" % dose))
        n = 0
        while True:
            wdt.feed()
            if n % 100 == 0:
                self.make_safe()
                self.oled.push_all()
                self.beep.play((900, 150), (0, 100), (600, 250))
            self.beep.poll()
            time.sleep_ms(10)
            n += 1

    def run(self):
        wdt = self.wdt = WDT(timeout=WDT_MS)
        if not self.fault:
            try:
                while True:
                    self.tick()
                    wdt.feed()
            except Fault as e:
                self.fault = str(e)
            except OSError:
                self.fault = "I2C BUS ERROR"
            except KeyboardInterrupt:
                self.make_safe()
                raise
            except Exception as e:           # outputs off on any exception
                self.pump.kill()
                self.fault = "BUG " + type(e).__name__
        self.fault_loop(wdt)


def start():
    if "RP2040" not in os.uname().machine:
        raise RuntimeError("This file is for the original Pico (RP2040) only")
    for n in (6, 7, 8, 9, 20):
        Pin(n, Pin.OUT, value=0)
    if not Pin(12, Pin.IN, Pin.PULL_UP).value():
        time.sleep_ms(30)
        if not Pin(12, Pin.IN, Pin.PULL_UP).value():
            try:
                I2C(0, sda=Pin(4), scl=Pin(5), freq=400000).writeto(Dac.ADDR, b"\x10\x00")
            except OSError:
                pass
            print("Safe mode. Outputs are off.")
            return
    App().run()


if __name__ == "__main__":
    start()
