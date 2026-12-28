import sys, types
m = types.ModuleType('machine')
class Pin:
    OUT=IN=PULL_UP=0; IRQ_FALLING=IRQ_RISING=0
    def __init__(s,*a,**k): pass
    def value(s,*a): return 0
    def irq(s,*a,**k): pass
for n in ('I2C','PWM','ADC','WDT'):
    setattr(m,n,type(n,(),{'__init__':lambda s,*a,**k:None}))
m.Pin=Pin; m.mem32={}; m.reset_cause=lambda:0; m.WDT_RESET=3
sys.modules['machine']=m
rp2=types.ModuleType('rp2')
rp2.asm_pio=lambda **k:(lambda f:f)
class PIO: OUT_LOW=0
rp2.PIO=PIO; rp2.StateMachine=object
sys.modules['rp2']=rp2
sys.modules['framebuf']=types.ModuleType('framebuf')
import time
time.ticks_us=lambda:0; time.ticks_diff=lambda a,b:a-b; time.sleep_ms=lambda x:None
