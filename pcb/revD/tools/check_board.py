# Independent check of the routed rev D board: every IC pin against its datasheet function, the firmware's GPIO
# numbers against the RP2040 pins they land on, part values against the circuit's targets, and copper connectivity.
import re, sys, math
import pcbnew

b = pcbnew.LoadBoard(sys.argv[1] if len(sys.argv) > 1 else 'board.kicad_pcb')
FW = open(sys.argv[2] if len(sys.argv) > 2 else 'firmware/main.py').read()
FP = {f.GetReference(): f for f in b.GetFootprints()}
fails, notes = [], []

def net(ref, pin):
    for p in FP[ref].Pads():
        if p.GetNumber() == pin:
            return p.GetNetname()
    raise KeyError((ref, pin))

def val(ref):
    return FP[ref].GetValue().split()[0]

def ohms(v):
    m = re.match(r'([\d.]+)([kM]?)', v)
    return float(m.group(1)) * {'': 1, 'k': 1e3, 'M': 1e6}[m.group(2)]

def same(desc, *pins):
    nets = {net(r, p) for r, p in pins}
    if len(nets) != 1 or '' in nets:
        fails.append('%s: %s on %s' % (desc, ', '.join('%s.%s' % rp for rp in pins), nets))

def on(desc, ref, pin, want):
    n = net(ref, pin)
    if n != want:
        fails.append('%s: %s.%s is on %r, expected %r' % (desc, ref, pin, n, want))

def two_terminal(ref):
    return {net(ref, '1'), net(ref, '2')}

# ---------------------------------------------------------------- RP2040 power, clock, flash, USB (datasheet table 1)
for p in ('1', '10', '22', '33', '42', '49'): on('RP2040 IOVDD', 'U5', p, '3V3')
on('RP2040 ADC_AVDD', 'U5', '43', '3V3'); on('RP2040 USB_VDD', 'U5', '48', '3V3'); on('RP2040 VREG_VIN', 'U5', '44', '3V3')
same('RP2040 DVDD = VREG_VOUT', ('U5', '23'), ('U5', '50'), ('U5', '45'))
on('RP2040 TESTEN', 'U5', '19', 'GND'); on('RP2040 GND pad', 'U5', '57', 'GND')
same('crystal XIN', ('U5', '20'), ('Y1', '1'), ('C42', '1'))
same('crystal XOUT via R30', ('U5', '21'), ('R30', '1')); same('crystal XO2', ('R30', '2'), ('Y1', '3'), ('C43', '1'))
for p in ('2', '4'): on('crystal case', 'Y1', p, 'GND')
# QSPI: SS 56, SCLK 52, SD0 53, SD1 55, SD2 54, SD3 51  ->  W25Q16 CS 1, CLK 6, DI/IO0 5, DO/IO1 2, WP/IO2 3, HOLD/IO3 7
for rp, fp_ in (('56', '1'), ('52', '6'), ('53', '5'), ('55', '2'), ('54', '3'), ('51', '7')):
    same('QSPI RP2040.%s -> flash.%s' % (rp, fp_), ('U5', rp), ('U6', fp_))
on('flash VCC', 'U6', '8', '3V3'); on('flash GND', 'U6', '4', 'GND')
same('BOOTSEL', ('U5', '56'), ('R34', '1')); same('BOOTSEL button', ('R34', '2'), ('SW20', '1')); on('BOOTSEL button', 'SW20', '2', 'GND')
same('RUN button', ('U5', '26'), ('SW21', '1'), ('R31', '1')); on('RUN pull-up', 'R31', '2', '3V3')
same('USB D-', ('U5', '46'), ('R32', '1')); same('USB D- conn', ('R32', '2'), ('J1', 'A7'), ('J1', 'B7'))
same('USB D+', ('U5', '47'), ('R33', '1')); same('USB D+ conn', ('R33', '2'), ('J1', 'A6'), ('J1', 'B6'))
for p in ('A4', 'A9', 'B4', 'B9'): on('USB VBUS', 'J1', p, 'VBUS')
for p in ('A1', 'A12', 'B1', 'B12'): on('USB GND', 'J1', p, 'GND')
same('USB CC1 pull-down', ('J1', 'A5'), ('R27', '1')); on('CC1 pull-down to GND', 'R27', '2', 'GND')
same('USB CC2 pull-down', ('J1', 'B5'), ('R28', '1')); on('CC2 pull-down to GND', 'R28', '2', 'GND')
if ohms(val('R27')) != 5100 or ohms(val('R28')) != 5100: fails.append('CC pull-downs must be 5.1k for a 5 V sink')

# ---------------------------------------------------------------- firmware GPIO numbers -> RP2040 pins -> nets
def gpio_pin(g):
    return str(g + 2 if g <= 7 else g + 3 if g <= 15 else g + 11 if g <= 21 else g + 12)
fw_pins = {}
for name, num in re.findall(r'^(\w+)\s*=\s*(\d+)\s*(?:#.*)?$', FW, re.M):
    fw_pins[name] = int(num)
uses = {int(g) for g in re.findall(r'Pin\((\d+)', FW)} | {int(g) for g in re.findall(r'ADC\((\d+)\)', FW)}
uses |= {v for k, v in fw_pins.items() if k.startswith('P_') or k.endswith('_PIN') or k.startswith('PIN')}
expect = {4: 'SDA', 5: 'SCL', 6: 'GP6', 7: 'GP7', 8: 'GP8', 9: 'GP9', 10: 'EA', 11: 'EB', 12: 'ES', 15: 'BZ',
          20: 'FEED', 23: 'PS', 24: 'VBUSS', 25: 'LED', 29: 'VSYS3'}
for g, n in sorted(expect.items()):
    on('GP%d' % g, 'U5', gpio_pin(g), n)
used_unknown = sorted(g for g in uses if g not in expect and g < 30)
notes.append('firmware GPIO numbers found: %s' % sorted(g for g in uses if g < 30))
if used_unknown: fails.append('firmware uses GPIO %s, which has no board net' % used_unknown)
# booster phases: A = GP6 + GP8, B = GP7 + GP9 through 220 ohm each
# 74LVC2G34: 1 1A, 2 GND, 3 2A, 4 2Y, 5 VCC, 6 1Y
for u, ga, gb in (('U10', 'GP6', 'GP7'), ('U11', 'GP8', 'GP9')):
    on(u + ' 1A', u, '1', ga); on(u + ' 2A', u, '3', gb); on(u + ' VCC', u, '5', '3V3'); on(u + ' GND', u, '2', 'GND')
for r, u, pin, ph in (('R1', 'U10', '6', 'PA'), ('R2', 'U11', '6', 'PA'), ('R3', 'U10', '4', 'PB'), ('R4', 'U11', '4', 'PB')):
    if two_terminal(r) != {net(u, pin), ph}: fails.append('%s should join %s.%s and %s' % (r, u, pin, ph))

# ---------------------------------------------------------------- supply: TPS63001, load sharing, charger, protection
for p, n in (('1', '3V3'), ('10', '3V3'), ('5', 'VSYS'), ('8', 'VSYS'), ('3', 'GND'), ('9', 'GND'), ('11', 'GND')):
    on('TPS63001', 'U4', p, n)
if two_terminal('L20') != {net('U4', '4'), net('U4', '2')}: fails.append('L20 must sit between L1 (4) and L2 (2)')
same('TPS63001 EN to switch common', ('U4', '6'), ('SW1', '2')); on('switch ON throw', 'SW1', '3', 'VSYS'); on('switch OFF throw', 'SW1', '1', 'GND')
same('TPS63001 PS from GP23', ('U4', '7'), ('U5', '35'))
on('D20 anode (USB)', 'D20', '2', 'VBUS'); on('D20 cathode', 'D20', '1', 'VSYS')
on('Q4 gate (USB present = off)', 'Q4', '1', 'VBUS'); on('Q4 source', 'Q4', '2', 'VSYS'); on('Q4 drain (fused cell)', 'Q4', '3', 'BATF')
on('fuse in', 'F1', '1', 'BAT'); on('fuse out', 'F1', '2', 'BATF')
on('battery +', 'J6', '2', 'BAT'); on('battery -', 'J6', '1', 'BATN')
# TP4056: 1 TEMP 2 PROG 3 GND 4 VCC 5 BAT 6 STDBY 7 CHRG 8 CE, EP GND
for p, n in (('4', 'VBUS'), ('8', 'VBUS'), ('5', 'BATF'), ('3', 'GND'), ('9', 'GND'), ('6', ''), ('1', 'TEMP'), ('7', 'CHG')):
    on('TP4056', 'U7', p, n)
rprog = ohms(val('R55')); ichg = 1200 / rprog * 1000
notes.append('charge current %.0f mA (PROG %s)' % (ichg, val('R55')))
if ichg > 450: fails.append('charge current %.0f mA is too close to the 0.5 A fuse' % ichg)
same('TP4056 TEMP to NTC', ('U7', '1'), ('J7', '1')); on('NTC return', 'J7', '2', 'GND')
r1, r2 = ohms(val('R57')), ohms(val('R58'))
def ntc(tc, r25=10e3, beta=3950): return r25 * math.exp(beta * (1 / (tc + 273.15) - 1 / 298.15))
def ratio(tc): rb = 1 / (1 / r2 + 1 / ntc(tc)); return rb / (r1 + rb)
lo = next(t for t in [x / 2 for x in range(-40, 120)] if ratio(t) < 0.80)
hi = next(t for t in [x / 2 for x in range(-40, 160)] if ratio(t) < 0.45)
notes.append('TP4056 charges from %.1f C to %.1f C (10k B3950 NTC); open NTC ratio %.2f, shorted 0.00' % (lo, hi, r2 / (r1 + r2)))
if not (-3 <= lo <= 5 and 40 <= hi <= 48): fails.append('NTC window %.1f-%.1f C is off target' % (lo, hi))
if r2 / (r1 + r2) < 0.80: fails.append('open NTC would not stop charging')
on('CHG LED cathode to CHRG', 'D23', '1', 'CHG'); same('CHG LED anode', ('D23', '2'), ('R56', '2')); on('CHG LED supply', 'R56', '1', 'VBUS')
# DW01A 1 OD 2 CS 3 OC 5 VCC 6 VSS;  FS8205A 1,8 D  2,3 S1  4 G1  5 G2  6,7 S2
same('DW01A OD -> FET G1', ('U8', '1'), ('U9', '4')); same('DW01A OC -> FET G2', ('U8', '3'), ('U9', '5'))
same('FET common drain', ('U9', '1'), ('U9', '8'))
for p in ('2', '3'): on('FET S1 at cell -', 'U9', p, 'BATN')
for p in ('6', '7'): on('FET S2 at system ground', 'U9', p, 'GND')
on('DW01A VSS at cell -', 'U8', '6', 'BATN')
same('DW01A VCC filter', ('U8', '5'), ('R53', '2'), ('C52', '1')); on('DW01A VCC from cell +', 'R53', '1', 'BAT'); on('DW01A cap', 'C52', '2', 'BATN')
same('DW01A CS via R54', ('U8', '2'), ('R54', '1')); on('DW01A CS sense point', 'R54', '2', 'GND')
# sense dividers
if two_terminal('R23') != {'VSYS', 'VSYS3'} or two_terminal('R24') != {'VSYS3', 'GND'}: fails.append('VSYS divider wiring')
notes.append('VSYS sense ratio %.3f (firmware multiplies by 3)' % (ohms(val('R24')) / (ohms(val('R23')) + ohms(val('R24')))))
vb = 5.25 * ohms(val('R26')) / (ohms(val('R25')) + ohms(val('R26')))
notes.append('VBUS sense at GP24: %.2f V at 5.25 V in' % vb)
if vb > 3.6: fails.append('VBUS sense exceeds the GPIO limit')

# ---------------------------------------------------------------- analog front end (rev C nets) and limiter
for p, n in (('1', 'GND'), ('3', 'GND'), ('4', 'ADC0'), ('6', 'MON'), ('7', 'MONR'), ('8', '3V3'), ('9', 'SDA'), ('10', 'SCL')):
    on('ADS1115', 'U2', p, n)
notes.append('ADS1115 ADDR to GND -> 0x48')
for p, n in (('1', 'DACO'), ('2', 'GND'), ('3', '3V3'), ('4', 'SDA'), ('5', 'SCL'), ('6', 'GND')): on('MCP4725', 'U3', p, n)
for p, n in (('1', 'OUT'), ('2', 'INN'), ('3', 'INP'), ('4', 'GND'), ('5', 'GND'), ('8', '3V3')): on('MCP6002', 'U1', p, n)
same('MCP6002 B as follower', ('U1', '6'), ('U1', '7'))
for r, a, c in (('R8', 'DACO', 'INP'), ('R9', 'INP', 'GND'), ('R11', 'INN', 'SENSE'), ('R13', 'ADC0', 'SENSE'),
                ('R10', 'OUT', 'GATE'), ('R16', 'GATE', 'GND'), ('R12', 'SENSE', 'GND'), ('R5', 'HV', 'P1'),
                ('R6', 'HV', 'MON'), ('R7', 'MON', 'GND'), ('R14', 'RET', 'MONR'), ('R15', 'MONR', 'GND'),
                ('R17', 'FEED', 'BIN'), ('R40', 'NDL', 'QB'), ('R41', 'QE', 'X'), ('C7', 'OUT', 'INN')):
    if two_terminal(r) != {a, c}: fails.append('%s should join %s and %s, joins %s' % (r, a, c, two_terminal(r)))
chain = ['BIN', 'N1', 'N2', 'N3', 'N4', 'N5', 'HV']
for k in range(6):
    on('D%d anode' % (k + 1), 'D%d' % (k + 1), '2', chain[k]); on('D%d cathode' % (k + 1), 'D%d' % (k + 1), '1', chain[k + 1])
for ref, k, lo_ in (('C1', 1, 'PA'), ('C2', 2, 'PB'), ('C3', 3, 'PA'), ('C4', 4, 'PB'), ('C60', 5, 'PA'), ('C5', 6, 'GND')):
    if two_terminal(ref) != {chain[k], lo_}: fails.append('%s pump cap wiring' % ref)
fw_div = float(re.search(r'MON_DIV = ([\d.]+)', FW).group(1))
bd_div = (ohms(val('R6')) + ohms(val('R7'))) / ohms(val('R7'))
if abs(fw_div - bd_div) > 0.01: fails.append('firmware MON_DIV %.2f does not match R6/R7 %.2f' % (fw_div, bd_div))
if abs((ohms(val('R14')) + ohms(val('R15'))) / ohms(val('R15')) - bd_div) > 0.01: fails.append('R14/R15 must match R6/R7')
on('Q1 gate', 'Q1', '1', 'GATE'); on('Q1 source', 'Q1', '2', 'SENSE'); on('Q1 drain', 'Q1', '3', 'X')
on('Q2 base', 'Q2', '1', 'QB'); on('Q2 emitter', 'Q2', '2', 'QE'); on('Q2 collector', 'Q2', '3', 'NDL')
on('Q3 base', 'Q3', '1', 'QE'); on('Q3 emitter', 'Q3', '2', 'X'); on('Q3 collector', 'Q3', '3', 'QB')
notes.append('limiter trip about %.2f mA (0.62 V / %s)' % (0.62 / ohms(val('R41')) * 1000, val('R41')))
notes.append('DAC full scale at the loop: %.2f V -> %.2f mA set point limit' % (
    3.3 * ohms(val('R9')) / (ohms(val('R8')) + ohms(val('R9'))), 3.3 * ohms(val('R9')) / (ohms(val('R8')) + ohms(val('R9'))) / ohms(val('R12')) * 1000))
notes.append('HV monitor: 19.4 V open circuit -> %.2f V at AIN2' % (19.4 * ohms(val('R7')) / (ohms(val('R6')) + ohms(val('R7')))))
on('pedal tip', 'J2', 'T', 'P1'); on('pedal sleeve', 'J2', 'S', 'RET')
on('return tip', 'J3', 'T', 'RET'); on('return sleeve', 'J3', 'S', 'RET')
on('probe tip', 'J4', 'T', 'NDL'); on('probe sleeve', 'J4', 'S', 'NDL')
for p, n in (('1', 'GND'), ('2', '3V3'), ('3', 'SCL'), ('4', 'SDA')): on('OLED header', 'J5', p, n)
for p, n in (('A', 'EA'), ('B', 'EB'), ('C', 'GND'), ('S1', 'GND'), ('S2', 'ES'), ('MP', '')): on('encoder', 'SW2', p, n)
on('buzzer', 'BZ1', '1', 'BZ'); on('buzzer', 'BZ1', '2', 'GND')
on('status LED anode', 'D22', '2', 'LEDA'); on('status LED cathode', 'D22', '1', 'GND'); same('status LED drive', ('R36', '1'), ('U5', '37'))
for r in ('R18', 'R19'):
    if '3V3' not in two_terminal(r): fails.append('%s I2C pull-up not to 3V3' % r)

# ---------------------------------------------------------------- decoupling: a cap from each IC supply pin to GND within 6 mm
def pad_pos(ref, pin):
    for p in FP[ref].Pads():
        if p.GetNumber() == pin: return pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)
caps = [r for r in FP if r.startswith('C') and 'GND' in two_terminal(r)]
for ref, pin, rail in (('U1', '8', '3V3'), ('U2', '8', '3V3'), ('U3', '3', '3V3'), ('U6', '8', '3V3'), ('U4', '5', 'VSYS'),
                       ('U4', '1', '3V3'), ('U7', '4', 'VBUS'), ('U7', '5', 'BATF'), ('U5', '44', '3V3'), ('U5', '45', '1V1')):
    x, y = pad_pos(ref, pin)
    d = min((math.hypot(x - pcbnew.ToMM(FP[c].GetPosition().x), y - pcbnew.ToMM(FP[c].GetPosition().y)) for c in caps
             if rail in two_terminal(c)), default=99)
    if d > 6.5: fails.append('%s.%s (%s) has no decoupling cap within 6.5 mm (nearest %.1f mm)' % (ref, pin, rail, d))

# ---------------------------------------------------------------- copper: every pad of a net joined, nothing shorted
b.BuildConnectivity()
unc = b.GetConnectivity().GetUnconnectedCount(True)
if unc: fails.append('%d unconnected copper items' % unc)
counts = {}
for f in FP.values():
    for p in f.Pads():
        if p.GetNetname(): counts.setdefault(p.GetNetname(), set()).add(f.GetReference())
single = sorted(n for n, r in counts.items() if len(r) < 2 and n not in ('SP', 'BDRN'))
if single: fails.append('nets on one part only: %s' % single)
notes.append('%d nets, %d unconnected copper items' % (len(counts), unc))
print('\n'.join('  ' + n for n in notes))
print('FAIL\n' + '\n'.join('  ' + f for f in fails) if fails else 'PASS: every check above')
