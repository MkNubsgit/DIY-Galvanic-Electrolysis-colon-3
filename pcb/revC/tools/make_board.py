# Builds the unrouted PCB (rev C) from the breadboard layout: through-hole parts at their SB830 holes,
# SMD ADC/DAC/op-amp for JLC assembly, booster drive on GP6-GP9 (firmware B7). Writes board_unrouted.kicad_pcb
# and pads.json for the router.
import json, math, sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import pcbnew
import layout as LY

MM = pcbnew.FromMM
LIB = '/usr/share/kicad/footprints/'
BW, BH = 184.2, 47.0
X0 = 2.61                      # row 1; the Pico's USB end sits 1 mm inside the board edge
PITCH = 2.54
POS = dict(LY.POS)
RAIL = {'L+': -3, 'L-': -2, 'R+': 13, 'R-': 14}

def X(row): return X0 + (row - 1) * PITCH
def Y(p): return 23.5 - (p - 5.5) * PITCH      # column a at the bottom (large y), j at the top

def hole(h, row_hint=None):
    if h in RAIL: return (X(row_hint), Y(RAIL[h]))
    return (X(int(h[1:])), Y(POS[h[0]]))

board = pcbnew.BOARD()
ds = board.GetDesignSettings()
ds.SetCopperLayerCount(2)
nets = {}
def net(name):
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name); board.Add(n); nets[name] = n
    return nets[name]

# ---- outline ----
def edge(x1, y1, x2, y2):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts)
    s.SetStart(pcbnew.VECTOR2I(MM(x1), MM(y1))); s.SetEnd(pcbnew.VECTOR2I(MM(x2), MM(y2))); s.SetWidth(MM(0.1)); board.Add(s)
for a, b in (((0, 0), (BW, 0)), ((BW, 0), (BW, BH)), ((BW, BH), (0, BH)), ((0, BH), (0, 0))):
    edge(*a, *b)

def text(fp_or_board, s, x, y, size=1.0, layer=pcbnew.F_SilkS, angle=0):
    t = pcbnew.PCB_TEXT(board); t.SetText(s); t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size))); t.SetTextThickness(MM(0.15))
    t.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y))); t.SetTextAngle(pcbnew.EDA_ANGLE(angle, pcbnew.DEGREES_T))
    board.Add(t)

# ---- through-hole footprints built from hole positions ----
def th_fp(ref, value, pins, drill=0.9, pad=1.7, square=None, silk=None):
    """pins: list of (number, x, y, netname)."""
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference(ref); fp.SetValue(value)
    x0, y0 = pins[0][1], pins[0][2]
    fp.SetPosition(pcbnew.VECTOR2I(MM(x0), MM(y0)))
    for num, x, y, nn in pins:
        p = pcbnew.PAD(fp)
        p.SetNumber(str(num)); p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        p.SetShape(pcbnew.PAD_SHAPE_RECT if num == square else pcbnew.PAD_SHAPE_CIRCLE)
        p.SetSize(pcbnew.VECTOR2I(MM(pad), MM(pad))); p.SetDrillSize(pcbnew.VECTOR2I(MM(drill), MM(drill)))
        p.SetLayerSet(pcbnew.PAD.PTHMask())
        p.SetPos0(pcbnew.VECTOR2I(MM(x - x0), MM(y - y0))); p.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        if nn: p.SetNet(net(nn))
        fp.Add(p)
    cx = sum(p[1] for p in pins) / len(pins); cy = sum(p[2] for p in pins) / len(pins)
    r = fp.Reference(); r.SetTextSize(pcbnew.VECTOR2I(MM(0.9), MM(0.9))); r.SetTextThickness(MM(0.14))
    r.SetPosition(pcbnew.VECTOR2I(MM(silk[0] if silk else cx), MM(silk[1] if silk else cy)))
    v = fp.Value(); v.SetLayer(pcbnew.F_Fab); v.SetPosition(pcbnew.VECTOR2I(MM(cx), MM(cy + 1.2)))
    board.Add(fp)
    return fp

def smd_fp(ref, value, lib, name, x, y, pinnets, want=None, rot=0):
    fp = pcbnew.FootprintLoad(LIB + lib + '.pretty', name)
    fp.SetReference(ref); fp.SetValue(value)
    fp.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
    fp.SetOrientationDegrees(rot)
    for p in fp.Pads():
        nn = pinnets.get(p.GetNumber())
        if nn: p.SetNet(net(nn))
    r = fp.Reference(); r.SetTextSize(pcbnew.VECTOR2I(MM(0.8), MM(0.8))); r.SetTextThickness(MM(0.12))
    board.Add(fp)
    return fp

# ---- nets per part pin (rev C) ----
PIN = {}   # (ref, pin) -> net
want = {
 '3V3': 'Pico.36', 'VSYS': 'Pico.39 D6.K', 'BAT': 'D6.A J1.1',
 'PA': 'R1.2 R2.2 C1.- C3.-', 'PB': 'R3.2 R4.2 C2.- C4.-',
 'GP6': 'Pico.9 R1.1', 'GP8': 'Pico.11 R2.1', 'GP7': 'Pico.10 R3.1', 'GP9': 'Pico.12 R4.1',
 'N1': 'D1.K D2.A C1.+', 'N2': 'D2.K D3.A C2.+', 'N3': 'D3.K D4.A C3.+', 'N4': 'D4.K D5.A C4.+',
 'FEED': 'Pico.26 R17.1', 'BIN': 'R17.2 D1.A', 'HV': 'D5.K C5.+ R5.1 R6.1', 'P1': 'R5.2 J3.1',
 'RET': 'J5.1 J4.1 R14.1', 'MON': 'R6.2 R7.1', 'MONR': 'R14.2 R15.1', 'NDL': 'Q1.D J6.1',
 'GATE': 'Q1.G R10.2 R16.1', 'SENSE': 'Q1.S R12.1 R11.2 R13.1', 'OUT': 'R10.1', 'INN': 'R11.1',
 'INP': 'R8.2 R9.1', 'DACO': 'R8.1', 'ADC0': 'R13.2', 'SDA': 'Pico.6', 'SCL': 'Pico.7',
 'EA': 'Pico.14 J8.2', 'EB': 'Pico.15 J8.3', 'ES': 'Pico.16 J8.4', 'BZ': 'Pico.20 J9.2',
 'GND': 'Pico.3 Pico.8 Pico.13 Pico.18 Pico.23 Pico.28 Pico.33 Pico.38 C5.- R7.2 R9.2 R12.2 R15.2 R16.2 J2.1 J8.1 J8.5 J9.1',
}
for n, s in want.items():
    for t in s.split():
        r, p = t.split('.'); PIN[(r, p)] = n

DROP = {'C6', 'C7', 'U1', 'ADS1115', 'MCP4725'}          # replaced by SMD parts
for ref, val, kind, pins, note in LY.parts:
    if ref in DROP: continue
    pl = []
    for q, h in pins.items():
        other = [hh for hh in pins.values() if hh not in RAIL]
        hint = int(other[0][1:]) if h in RAIL else None
        x, y = hole(h, hint)
        pl.append((q, x, y, PIN.get((ref, q))))
    if kind == 'pico':
        pl.sort(key=lambda t: int(t[0]))
        fp = th_fp(ref, 'Pico H', pl, drill=1.0, pad=1.7, square='1', silk=(X(10.5), 23.5))
        # outline 21 x 51 mm, USB end at row 1
        xs, xe = X(1) - 1.61, X(20) + 1.35
        for a, b in (((xs, 13.0), (xe, 13.0)), ((xe, 13.0), (xe, 34.0)), ((xe, 34.0), (xs, 34.0)), ((xs, 34.0), (xs, 13.0))):
            s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.F_SilkS)
            s.SetStart(pcbnew.VECTOR2I(MM(a[0]), MM(a[1]))); s.SetEnd(pcbnew.VECTOR2I(MM(b[0]), MM(b[1]))); s.SetWidth(MM(0.15)); board.Add(s)
        text(board, 'USB', xs + 2.2, 23.5, 1.0, angle=90)
        continue
    sq = {'diode': 'K', 'cap': '+', 'mos': None}.get(kind)
    drill = {'diode': 1.0, 'cap': 0.8, 'mos': 0.8}.get(kind, 0.9)
    th_fp(ref, val, pl, drill=drill, square=sq, silk=(pl[0][1] - 2.0, pl[0][2]) if kind == 'mos' else None)
    if kind == 'diode':
        kx, ky = [(x, y) for q, x, y, n in pl if q == 'K'][0]
        text(board, 'K', kx + 1.3, ky - 1.1, 0.8)
    if kind == 'mos':      # flat face toward column a (bottom edge)
        xa, xb = min(t[1] for t in pl) - 1.0, max(t[1] for t in pl) + 1.0
        sl = pcbnew.PCB_SHAPE(board); sl.SetShape(pcbnew.SHAPE_T_SEGMENT); sl.SetLayer(pcbnew.F_SilkS)
        sl.SetStart(pcbnew.VECTOR2I(MM(xa), MM(pl[0][2] + 1.5))); sl.SetEnd(pcbnew.VECTOR2I(MM(xb), MM(pl[0][2] + 1.5))); sl.SetWidth(MM(0.15)); board.Add(sl)
        text(board, 'D G S', (xa + xb) / 2, pl[0][2] - 1.8, 0.8)
    if kind == 'cap':
        px, py = [(x, y) for q, x, y, n in pl if q == '+'][0]
        text(board, '+', px - 1.4, py - 1.1, 1.0)

# off-board wire pads (single holes, same places as the breadboard build where possible)
def J(ref, label, pins, lx, ly, ang=0):
    fp = th_fp(ref, label, [(i + 1, x, y, PIN.get((ref, str(i + 1)))) for i, (x, y) in enumerate(pins)], drill=1.0, pad=1.8, square=1, silk=(lx, ly))
    fp.Reference().SetVisible(False)
    text(board, label, lx, ly, 0.9, angle=ang)
J('J1', 'BAT+', [hole('h21')], X(21) + 2.2, Y(POS['h']) + 2.0)
J('J2', 'BAT-', [hole('j3')], X(3) + 3.2, Y(POS['j']))
J('J3', 'PEDAL C', [hole('a46')], X(46), Y(0) + 3.0)
J('J4', 'PEDAL NO', [hole('b60')], X(60) - 5.0, Y(1) - 1.2)
J('J5', 'RETURN', [hole('a60')], X(60) + 4.0, Y(0))
J('J6', 'PROBE', [hole('a50')], X(50), Y(0) + 3.0)
J('J8', 'ENC G A B SW G', [hole(f'b{r}') for r in (13, 14, 15, 16, 17)], X(15), Y(1) + 2.4)
J('J9', 'BUZ - +', [hole(f'b{r}') for r in (19, 20)], X(19.5), Y(1) + 2.4)

# ---- SMD parts (JLC assembly) ----
xc, yc = X(57.5), 23.5
U1 = {'1': 'OUT', '2': 'INN', '3': 'INP', '4': 'GND', '5': 'GND', '6': 'SP', '7': 'SP', '8': '3V3'}
U2 = {'1': 'GND', '3': 'GND', '4': 'ADC0', '6': 'MON', '7': 'MONR', '8': '3V3', '9': 'SDA', '10': 'SCL'}   # 1 ADDR (0x48), 2 ALERT, 5 AIN1 unused
U3 = {'1': 'DACO', '2': 'GND', '3': '3V3', '4': 'SDA', '5': 'SCL', '6': 'GND'}                          # A0 low: 0x62 (A1 part)

def place_smd(ref, val, lib, name, x, y, pins, check):
    """check(pads) -> True for the wanted orientation."""
    for rot in (0, 90, 180, 270):
        fp = smd_fp(ref, val, lib, name, x, y, pins, rot=rot)
        pads = {p.GetNumber(): (pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)) for p in fp.Pads()}
        if check(pads): return fp
        board.Remove(fp)
    raise SystemExit('no orientation for ' + ref)

# U1: pins 1-4 along the a side (larger y), pin 1 toward row 56
place_smd('U1', 'MCP6002T-I/SN', 'Package_SO', 'SOIC-8_3.9x4.9mm_P1.27mm', xc, yc, U1,
          lambda P: P['1'][1] > yc and P['1'][0] < xc and P['4'][0] > xc)
# U2 ADS1115: pins 6-10 face the board interior (larger y)
place_smd('U2', 'ADS1115IDGSR', 'Package_SO', 'VSSOP-10_3x3mm_P0.5mm', round(X(40) * 4) / 4, 5.25, U2,
          lambda P: P['8'][1] > 5.25 and P['10'][0] > P['6'][0])
# U3 MCP4725A1: pins 4-6 face the interior
place_smd('U3', 'MCP4725A1T-E/CH', 'Package_TO_SOT_SMD', 'SOT-23-6', round(X(51) * 4) / 4, 5.25, U3,
          lambda P: P['5'][1] > 5.25)

def chip_rc(ref, val, kind, x, y, n1, n2, rot=90):
    lib, name = (('Resistor_SMD', 'R_0603_1608Metric') if kind == 'R' else ('Capacitor_SMD', 'C_0603_1608Metric'))
    smd_fp(ref, val, lib, name, x, y, {'1': n1, '2': n2}, rot=rot)
chip_rc('C6', '100nF', 'C', X(55.4), 19.6, '3V3', 'GND')            # U1 supply
chip_rc('C7', '1nF', 'C', xc - 1.27, 28.7, 'OUT', 'INN', rot=0)      # U1 compensation, pin 1 to pin 2
for fp in board.GetFootprints():
    if fp.GetReference() == 'C7': fp.Reference().SetPosition(pcbnew.VECTOR2I(MM(xc - 1.27), MM(30.3)))
chip_rc('C8', '100nF', 'C', X(37.6), 6.0, '3V3', 'GND')             # U2 supply
chip_rc('C9', '100nF', 'C', X(48.8), 5.2, '3V3', 'GND')             # U3 supply
chip_rc('C10', '1uF', 'C', X(53.2), 5.2, '3V3', 'GND')              # U3 supply (DAC reference)
chip_rc('R18', '4.7k', 'R', X(44.0), 5.2, '3V3', 'SDA')             # I2C pull-ups
chip_rc('R19', '4.7k', 'R', X(45.6), 5.2, '3V3', 'SCL')
J('J7', 'OLED G V SCL SDA', [(X(r), Y(13)) for r in (30, 31, 32, 33)], X(31.5), Y(13) - 2.3)
for i, nn in enumerate(('GND', '3V3', 'SCL', 'SDA')):
    pass
# J7 nets set after creation (pins 1-4)
for fp in board.GetFootprints():
    if fp.GetReference() == 'J7':
        for p in fp.Pads(): p.SetNet(net(('GND', '3V3', 'SCL', 'SDA')[int(p.GetNumber()) - 1]))

text(board, 'Galvanic electrolysis rev C  (firmware B7+)', 86, 44.8, 1.2)
text(board, 'ADC 0x48  DAC 0x62  OLED 0x3C', 86, 42.8, 0.9)

# cosmetic :3 in the free strip past row 63
t = pcbnew.PCB_TEXT(board); t.SetText(':3'); t.SetLayer(pcbnew.F_SilkS)
t.SetTextSize(pcbnew.VECTOR2I(MM(15), MM(17))); t.SetTextThickness(MM(2.4)); t.SetBold(False)
t.SetPosition(pcbnew.VECTOR2I(MM(172.6), MM(23.5)))
board.Add(t)
board.Save('board_unrouted.kicad_pcb')

# ---- pads for the router ----
out = []
for fp in board.GetFootprints():
    for p in fp.Pads():
        sh = {pcbnew.PAD_SHAPE_CIRCLE: 'circle', pcbnew.PAD_SHAPE_RECT: 'rect', pcbnew.PAD_SHAPE_ROUNDRECT: 'rect', pcbnew.PAD_SHAPE_OVAL: 'rect'}[p.GetShape()]
        sz = p.GetSize(); ang = p.GetOrientationDegrees() % 180
        w, h = pcbnew.ToMM(sz.x), pcbnew.ToMM(sz.y)
        if abs(ang - 90) < 1: w, h = h, w
        th = p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
        out.append(dict(ref=fp.GetReference(), num=p.GetNumber(), x=pcbnew.ToMM(p.GetPosition().x), y=pcbnew.ToMM(p.GetPosition().y),
                        w=w, h=h, shape=sh, th=th, net=p.GetNetname() or None))
json.dump(dict(w=BW, h=BH, pads=out), open('pads.json', 'w'), indent=0)
used = {}
for d in out:
    if d['net']: used.setdefault(d['net'], []).append(d['ref'] + '.' + d['num'])
for n in sorted(used): print(n, len(used[n]), ' '.join(used[n]) if len(used[n]) < 2 else '')
print('pads', len(out), 'nets', len(used))
