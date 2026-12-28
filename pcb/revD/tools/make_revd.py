# Builds the unrouted rev D board: RP2040, flash, buck-boost supply, battery holders, OLED module pads,
# encoder, buzzer, pedal jack and electrode terminals on one PCB for JLC assembly.
# Analog front end and GPIO map are the same as rev C (firmware B8), plus a series current limiter (Q2, Q3).
# Writes board_unrouted.kicad_pcb and parts.json (ref -> value, LCSC, footprint).
import json, sys
import pcbnew

MM = pcbnew.FromMM
LIB = '/usr/share/kicad/footprints/'
BW, BH = 128.0, 56.0
board = pcbnew.BOARD()
ds = board.GetDesignSettings()
ds.SetCopperLayerCount(2)
nc = ds.m_NetSettings.m_DefaultNetClass
nc.SetTrackWidth(MM(0.2)); nc.SetClearance(MM(0.15)); nc.SetViaDiameter(MM(0.6)); nc.SetViaDrill(MM(0.3))
ds.m_TrackMinWidth = MM(0.15); ds.m_ViasMinSize = MM(0.6); ds.m_MinThroughDrill = MM(0.3)

nets = {}
def net(name):
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name); board.Add(n); nets[name] = n
    return nets[name]

def seg(x1, y1, x2, y2, layer, w=0.15):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(layer)
    s.SetStart(pcbnew.VECTOR2I(MM(x1), MM(y1))); s.SetEnd(pcbnew.VECTOR2I(MM(x2), MM(y2))); s.SetWidth(MM(w)); board.Add(s)

def rect(x1, y1, x2, y2, layer, w=0.15):
    for a, b in (((x1, y1), (x2, y1)), ((x2, y1), (x2, y2)), ((x2, y2), (x1, y2)), ((x1, y2), (x1, y1))):
        seg(*a, *b, layer, w)

def text(s, x, y, size=1.0, angle=0, layer=pcbnew.F_SilkS, bold=False):
    t = pcbnew.PCB_TEXT(board); t.SetText(s); t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size))); t.SetTextThickness(MM(max(0.15, size * 0.15)))
    t.SetBold(bold)
    t.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y))); t.SetTextAngle(pcbnew.EDA_ANGLE(angle, pcbnew.DEGREES_T))
    board.Add(t)

# corner radius 0: plain rectangle, drawn on Edge.Cuts
rect(0, 0, BW, BH, pcbnew.Edge_Cuts, 0.1)

PARTS = {}          # ref -> dict(value, lcsc, fp)
FPS = {}

def place(ref, value, lcsc, fpid, x, y, rot, pins, ref_at=None, ref_size=0.8, show_ref=True):
    lib, name = fpid.split(':')
    fp = pcbnew.FootprintLoad(LIB + lib + '.pretty', name)
    if fp is None: raise SystemExit('missing footprint ' + fpid)
    fp.SetReference(ref); fp.SetValue(value)
    fp.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
    fp.SetOrientationDegrees(rot)
    for p in fp.Pads():
        n = pins.get(p.GetNumber())
        if n: p.SetNet(net(n))
    unknown = set(pins) - {p.GetNumber() for p in fp.Pads()}
    if unknown: raise SystemExit('%s: no pads %s' % (ref, unknown))
    r = fp.Reference(); r.SetTextSize(pcbnew.VECTOR2I(MM(ref_size), MM(ref_size))); r.SetTextThickness(MM(0.12))
    r.SetVisible(show_ref)
    if ref_at: r.SetPosition(pcbnew.VECTOR2I(MM(ref_at[0]), MM(ref_at[1])))
    fp.Value().SetLayer(pcbnew.F_Fab)
    board.Add(fp)
    PARTS[ref] = dict(value=value, lcsc=lcsc, fp=name, x=x, y=y, rot=rot)
    FPS[ref] = fp
    return fp

def custom_th(ref, value, lcsc, pads, body, drill=1.3, size=2.4, ref_at=None):
    """pads: [(num, x, y, net)], body: (x1, y1, x2, y2) silk and courtyard outline."""
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference(ref); fp.SetValue(value)
    x0, y0 = pads[0][1], pads[0][2]
    fp.SetPosition(pcbnew.VECTOR2I(MM(x0), MM(y0)))
    for num, x, y, n in pads:
        p = pcbnew.PAD(fp); p.SetNumber(str(num)); p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        p.SetShape(pcbnew.PAD_SHAPE_RECT if num == 1 else pcbnew.PAD_SHAPE_CIRCLE)
        p.SetSize(pcbnew.VECTOR2I(MM(size), MM(size))); p.SetDrillSize(pcbnew.VECTOR2I(MM(drill), MM(drill)))
        p.SetLayerSet(pcbnew.PAD.PTHMask())
        p.SetPos0(pcbnew.VECTOR2I(MM(x - x0), MM(y - y0))); p.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        if n: p.SetNet(net(n))
        fp.Add(p)
    x1, y1, x2, y2 = body
    for layer, w in ((pcbnew.F_SilkS, 0.15), (pcbnew.F_CrtYd, 0.05)):
        for a, b in (((x1, y1), (x2, y1)), ((x2, y1), (x2, y2)), ((x2, y2), (x1, y2)), ((x1, y2), (x1, y1))):
            s = pcbnew.FP_SHAPE(fp); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(layer)
            s.SetStart0(pcbnew.VECTOR2I(MM(a[0] - x0), MM(a[1] - y0))); s.SetEnd0(pcbnew.VECTOR2I(MM(b[0] - x0), MM(b[1] - y0)))
            s.SetWidth(MM(w)); fp.Add(s)
            s.SetDrawCoord()
    r = fp.Reference(); r.SetTextSize(pcbnew.VECTOR2I(MM(0.8), MM(0.8))); r.SetTextThickness(MM(0.12))
    if ref_at: r.SetPosition(pcbnew.VECTOR2I(MM(ref_at[0]), MM(ref_at[1])))
    fp.Value().SetLayer(pcbnew.F_Fab)
    board.Add(fp)
    PARTS[ref] = dict(value=value, lcsc=lcsc, fp='custom_' + value.replace(' ', '_'), x=x0, y=y0, rot=0)
    FPS[ref] = fp
    return fp

def pad_xy(ref, num):
    for p in FPS[ref].Pads():
        if p.GetNumber() == num:
            return pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)
    raise KeyError((ref, num))

R0603 = 'Resistor_SMD:R_0603_1608Metric'
C0603 = 'Capacitor_SMD:C_0603_1608Metric'
C0805 = 'Capacitor_SMD:C_0805_2012Metric'
C1206 = 'Capacitor_SMD:C_1206_3216Metric'
SOD123 = 'Diode_SMD:D_SOD-123'
SOT23 = 'Package_TO_SOT_SMD:SOT-23'

RES = {'220': 'C22962', '2k': 'C22975', '470k': 'C23178', '100k': 'C25803', '1k': 'C21190', '10k': 'C25804',
       '33k': 'C4216', '15k': 'C22809', '4.7k': 'C23162', '5.1k': 'C23186', '27': 'C25190', '22k': 'C31850',
       '390': 'C23151', '200k': 'C25811', '5.6k': 'C23189', '100': 'C22775', '2.7k': 'C13167', '3.3k': 'C22978', '75k': 'C23242', '82': 'C23255', '560k': 'C23203'}
CAP = {'100nF': ('C14663', C0603), '1uF': ('C15849', C0603), '1nF': ('C1588', C0603), '33pF': ('C1663', C0603),
       '10uF': ('C15850', C0805), '22uF': ('C45783', C0805), '10uF 25V': ('C13585', C1206), '4.7uF': ('C1779', C0805)}

def R(ref, val, x, y, n1, n2, rot=0):
    return place(ref, val + (' 1%' if val != '27' else ' 1%'), RES[val], R0603, x, y, rot, {'1': n1, '2': n2})
def C(ref, val, x, y, n1, n2, rot=0):
    lc, f = CAP[val]
    return place(ref, val, lc, f, x, y, rot, {'1': n1, '2': n2})

# ------------------------------------------------------------------ connectors and user parts
# USB-C, opening toward the top edge
place('J1', 'USB-C 16P', 'C165948', 'Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12', 61.0, 4.2, 180,
      {'A1': 'GND', 'B12': 'GND', 'A12': 'GND', 'B1': 'GND', 'A4': 'VBUS', 'B9': 'VBUS', 'B4': 'VBUS', 'A9': 'VBUS',
       'A5': 'CC1', 'B5': 'CC2', 'A6': 'UDP', 'B6': 'UDP', 'A7': 'UDM', 'B7': 'UDM', 'S1': 'GND'}, ref_at=(61, 10.4))
# power switch, actuator through the top edge. Pin 2 is the common.
place('SW1', 'OS102011MA1QN1', 'C226259', 'Button_Switch_THT:SW_Slide_SPDT_Angled_CK_OS102011MA1Q', 78.0, 2.4, 180,
      {'1': 'GND', '2': 'EN', '3': 'VSYS'}, ref_at=(76, 6.4))   # VSYS on the left pin leaves EN a path to U4
# pedal jack, opening toward the right edge
place('J2', 'PJ-320D', 'C431535', 'Connector_Audio:Jack_3.5mm_PJ320D_Horizontal', 120.0, 12.0, 180,
      {'T': 'P1', 'S': 'RET'}, ref_at=(120, 18.0))
# electrode jacks, the same 3.5 mm part as the pedal: RETURN on the left edge, PROBE on the right edge.
# Tip and sleeve on one net, so a lead works whichever contact its wire is on
place('J3', 'PJ-320D', 'C431535', 'Connector_Audio:Jack_3.5mm_PJ320D_Horizontal', 8.0, 37.5, 0,
      {'T': 'RET', 'S': 'RET'}, ref_at=(8.0, 43.6))
place('J4', 'PJ-320D', 'C431535', 'Connector_Audio:Jack_3.5mm_PJ320D_Horizontal', 120.0, 36.0, 180,
      {'T': 'NDL', 'S': 'NDL'}, ref_at=(120.0, 42.2))
# OLED module (0.96 in, SSD1306, I2C, pins GND VCC SCL SDA) soldered by its own header
place('J5', 'OLED 0.96in module', '', 'Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical', 17.0, 5.0, 90,
      {'1': 'GND', '2': '3V3', '3': 'SCL', '4': 'SDA'}, show_ref=False)
# encoder with push switch, shaft at (46, 17)
place('SW2', 'EC11E15244G1', 'C370970', 'Rotary_Encoder:RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm', 38.5, 14.5, 0,
      {'A': 'EA', 'B': 'EB', 'C': 'GND', 'S1': 'GND', 'S2': 'ES'}, ref_at=(46, 26.0))   # MP tabs unconnected: the shaft is not a ground path for the user's hand
place('BZ1', 'PS1240P02BT', 'C76871', 'Buzzer_Beeper:Buzzer_TDK_PS1240P02BT_D12.2mm_H6.5mm', 41.5, 35.0, 0,
      {'1': 'BZ', '2': 'GND'}, ref_at=(44, 42.6))
# battery: one Li-ion/LiPo cell (1S) on a JST-PH plug; the pack sits under the board.
# Pin 1 = cell -, pin 2 = cell + (Adafruit convention). Pack polarities vary: check before plugging in.
place('J6', 'JST B2B-PH-K-S', 'C131337', 'Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical', 14.0, 52.6, 0,
      {'1': 'BATN', '2': 'BAT'}, ref_at=(9.0, 52.6))
# cell protection in the negative lead: DW01A + FS8205A (over-charge, over-discharge, over-current, short)
place('U9', '8205A', 'C5148694', 'Package_SO:TSSOP-8_4.4x3mm_P0.65mm', 30.0, 52.6, 0,
      {'1': 'BDRN', '8': 'BDRN', '2': 'BATN', '3': 'BATN', '4': 'DOD', '5': 'DOC', '6': 'GND', '7': 'GND'}, ref_at=(30, 49.6))
place('U8', 'DW01A', 'C351410', 'Package_TO_SOT_SMD:SOT-23-6', 38.4, 52.6, 0,
      {'1': 'DOD', '2': 'DCS', '3': 'DOC', '5': 'DVCC', '6': 'BATN'}, ref_at=(38.4, 55.0))
R('R53', '100', 42.6, 51.4, 'BAT', 'DVCC', rot=0)
C('C52', '100nF', 42.6, 53.6, 'DVCC', 'BATN', rot=0)
R('R54', '1k', 34.4, 49.6, 'DCS', 'GND', rot=0)
for i, (x, y) in enumerate(((3.3, 3.3), (124.5, 3.5), (3.5, 52.5), (124.5, 52.5), (64.0, 52.5))):
    place('H%d' % (i + 1), 'M3', '', 'MountingHole:MountingHole_3.2mm_M3', x, y, 0, {}, show_ref=False)

# ------------------------------------------------------------------ power
# fuse right at the battery's positive pin, so the long supply trace is protected
place('F1', 'BSMD1206-050-30V', 'C883126', 'Fuse:Fuse_1206_3216Metric', 21.6, 52.6, 0, {'1': 'BAT', '2': 'BATF'})
place('D20', 'B5819W', 'C8598', SOD123, 69.5, 10.5, 180, {'1': 'VSYS', '2': 'VBUS'})
# load sharing: P-FET on from the cell while USB is absent; USB lifts its gate and feeds VSYS through D20
place('Q4', 'AO3401A', 'C15127', SOT23, 75.2, 14.6, 180, {'1': 'VBUS', '2': 'VSYS', '3': 'BATF'}, ref_at=(77.8, 15.0))
R('R52', '100k', 72.2, 14.4, 'VBUS', 'GND', rot=90)
# charger: TP4056, about 364 mA (PROG 3.3k). TEMP reads a 10k B3950 NTC taped to the pack (J7):
# charging pauses outside about 0-45 C, and with the NTC open or shorted. CHRG lights the red CHG LED.
place('U7', 'TP4056-42-ESOP8', 'C16581', 'Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.29x3mm', 45.6, 5.0, 0,
      {'1': 'TEMP', '2': 'PROG', '3': 'GND', '4': 'VBUS', '5': 'BATF', '6': '', '7': 'CHG', '8': 'VBUS', '9': 'GND'},
      ref_at=(45.6, 1.2))
C('C53', '4.7uF', 40.6, 6.2, 'VBUS', 'GND', rot=90)
C('C54', '4.7uF', 50.8, 5.6, 'BATF', 'GND', rot=90)
R('R55', '3.3k', 51.6, 1.9, 'PROG', 'GND', rot=0)
# NTC window: 5.6k from VBUS, 75k in parallel with the NTC to ground puts 0 C at 80 % and 45 C at 45 % of VBUS
R('R57', '5.6k', 53.4, 5.6, 'VBUS', 'TEMP', rot=90)
R('R58', '75k', 52.0, 9.0, 'TEMP', 'GND', rot=0)
place('J7', 'JST B2B-PH-K-S', 'C131337', 'Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical', 48.0, 52.6, 0,
      {'1': 'TEMP', '2': 'GND'}, ref_at=(54.6, 52.6))
place('D23', 'LED red 0603', 'C2286', 'LED_SMD:LED_0603_1608Metric', 39.4, 2.2, 0, {'1': 'CHG', '2': 'LEDC'}, ref_at=(39.4, 0.9))
R('R56', '1k', 37.6, 6.6, 'VBUS', 'LEDC', rot=90)
C('C25', '10uF', 66.5, 13.6, 'VBUS', 'GND', rot=90)
R('R27', '5.1k', 56.0, 11.5, 'CC1', 'GND', rot=90)
R('R28', '5.1k', 67.4, 6.0, 'CC2', 'GND', rot=90)
C('C20', '10uF', 77.6, 10.0, 'VSYS', 'GND', rot=0)
C('C23', '100nF', 77.6, 12.0, 'VSYS', 'GND', rot=0)
place('U4', 'TPS63001DRCR', 'C28060', 'Package_SON:VSON-10-1EP_3x3mm_P0.5mm_EP1.65x2.4mm', 81.5, 16.0, 180,
      {'1': '3V3', '2': 'LX2', '3': 'GND', '4': 'LX1', '5': 'VSYS', '6': 'EN', '7': 'PS', '8': 'VSYS', '9': 'GND',
       '10': '3V3', '11': 'GND'}, ref_at=(78.6, 16.0))
place('L20', '2.2uH FNR4020S', 'C167825', 'Inductor_SMD:L_Changjiang_FNR4020S', 86.5, 15.75, 270, {'1': 'LX1', '2': 'LX2'})
C('C21', '22uF', 78.0, 19.6, '3V3', 'GND', rot=0)
C('C22', '22uF', 81.5, 20.6, '3V3', 'GND', rot=0)
R('R21', '100k', 81.5, 12.0, 'PS', 'GND', rot=0)
R('R23', '200k', 73.0, 18.8, 'VSYS', 'VSYS3', rot=90)
R('R24', '100k', 74.6, 18.8, 'VSYS3', 'GND', rot=90)
R('R25', '5.6k', 70.0, 18.8, 'VBUS', 'VBUSS', rot=90)
R('R26', '10k', 71.5, 18.8, 'VBUSS', 'GND', rot=90)

# ------------------------------------------------------------------ RP2040, flash, crystal
U5 = {'1': '3V3', '10': '3V3', '22': '3V3', '33': '3V3', '42': '3V3', '49': '3V3', '43': '3V3', '48': '3V3', '44': '3V3',
      '45': '1V1', '23': '1V1', '50': '1V1', '19': 'GND', '57': 'GND', '20': 'XIN', '21': 'XOUT', '24': 'SWCLK',
      '25': 'SWDIO', '26': 'RUN', '46': 'UDM_R', '47': 'UDP_R', '56': 'QSS', '52': 'QCLK', '53': 'QD0', '55': 'QD1',
      '54': 'QD2', '51': 'QD3',
      '6': 'SDA', '7': 'SCL', '8': 'GP6', '9': 'GP7', '11': 'GP8', '12': 'GP9', '13': 'EA', '14': 'EB', '15': 'ES',
      '18': 'BZ', '31': 'FEED', '35': 'PS', '36': 'VBUSS', '37': 'LED', '41': 'VSYS3'}
UX, UY = 69.0, 31.0
# rotated 90: power/USB/QSPI pins face west (flash), GP18-29 north (supply), GP0-11 south, crystal/SWD east
place('U5', 'RP2040', 'C2040', 'Package_DFN_QFN:QFN-56-1EP_7x7mm_P0.4mm_EP3.2x3.2mm', UX, UY, 90, U5, ref_at=(UX, UY))
# decoupling at the corners so every side keeps an escape channel
C('C38', '1uF', 63.2, 27.0, '3V3', 'GND', rot=0)              # pin 44 VREG_VIN
C('C39', '1uF', 63.2, 25.3, '1V1', 'GND', rot=0)              # pin 45 VREG_VOUT
C('C36', '100nF', 66.4, 24.6, '3V3', 'GND', rot=90)           # pin 43 ADC_AVDD
C('C34', '100nF', 68.0, 24.6, '3V3', 'GND', rot=90)           # pin 42
C('C33', '100nF', 72.2, 24.6, '3V3', 'GND', rot=90)           # pin 33
C('C35', '100nF', 60.2, 25.3, '3V3', 'GND', rot=90)           # pin 49
C('C37', '100nF', 58.6, 25.3, '3V3', 'GND', rot=90)           # pin 48 USB_VDD
C('C41', '100nF', 57.0, 25.3, '1V1', 'GND', rot=90)           # pin 50 DVDD
C('C30', '100nF', 64.8, 37.4, '3V3', 'GND', rot=90)           # pin 1
C('C31', '100nF', 73.4, 37.4, '3V3', 'GND', rot=90)           # pin 10
C('C32', '100nF', 75.2, 25.4, '3V3', 'GND', rot=90)           # pin 22
C('C40', '100nF', 76.8, 25.4, '1V1', 'GND', rot=90)           # pin 23 DVDD
R('R32', '27', 62.6, 21.0, 'UDM_R', 'UDM', rot=90)
R('R33', '27', 61.0, 21.0, 'UDP_R', 'UDP', rot=90)

place('U6', 'W25Q16JVSSIQ', 'C131025', 'Package_SO:SOIC-8_5.23x5.23mm_P1.27mm', 57.5, 33.6, 0,
      {'1': 'QSS', '2': 'QD1', '3': 'QD2', '4': 'GND', '5': 'QD0', '6': 'QCLK', '7': 'QD3', '8': '3V3'}, ref_at=(57.5, 29.4))
C('C44', '100nF', 61.4, 38.2, '3V3', 'GND', rot=90)
R('R34', '1k', 54.0, 37.7, 'QSS', 'BOOT', rot=0)
place('SW20', 'TS-1187A-B-A-B', 'C318884', 'Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A', 56.8, 41.4, 0,
      {'1': 'BOOT', '2': 'GND'}, ref_at=(62.2, 43.6))
place('SW21', 'TS-1187A-B-A-B', 'C318884', 'Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A', 82.0, 39.6, 0,
      {'1': 'RUN', '2': 'GND'}, ref_at=(82.0, 43.0))
R('R31', '10k', 76.0, 37.4, 'RUN', '3V3', rot=90)

place('Y1', '12MHz 20pF', 'C9002', 'Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm', 78.4, 31.4, 90,
      {'1': 'XIN', '2': 'GND', '3': 'XO2', '4': 'GND'}, ref_at=(81.4, 31.4))
C('C42', '33pF', 78.4, 34.8, 'XIN', 'GND', rot=0)
C('C43', '33pF', 78.4, 28.0, 'XO2', 'GND', rot=0)
R('R30', '1k', 75.2, 30.4, 'XOUT', 'XO2', rot=90)

place('D22', 'LED yellow-green 0603', 'C2289', 'LED_SMD:LED_0603_1608Metric', 84.6, 25.6, 0, {'1': 'GND', '2': 'LEDA'})
R('R36', '1k', 81.6, 25.6, 'LED', 'LEDA', rot=0)
for i, (n, x, y) in enumerate((('SWCLK', 70.0, 42.6), ('SWDIO', 72.4, 42.6), ('GND', 74.8, 42.6))):
    place('TP%d' % (i + 1), n, '', 'TestPoint:TestPoint_Pad_D1.0mm', x, y, 0, {'1': n}, ref_at=(x, y + 1.7), ref_size=0.8)

# ------------------------------------------------------------------ analog front end (rev C nets)
# booster: Dickson 5 stages, phase A on GP6 + GP8, phase B on GP7 + GP9, fed from GP20
# booster drive: each phase from two 74LVC2G34 buffer outputs (3.3 V, 32 mA parts) through 82 ohm, so the
# RP2040 pins only drive logic inputs. Phase A = GP6 + GP8, phase B = GP7 + GP9, as on rev C.
place('U10', '74LVC2G34GW', 'C426709', 'Package_TO_SOT_SMD:SOT-363_SC-70-6', 90.6, 16.4, 0,
      {'1': 'GP6', '2': 'GND', '3': 'GP7', '4': 'DB1', '5': '3V3', '6': 'DA1'}, ref_at=(90.6, 14.9), ref_size=0.8)
place('U11', '74LVC2G34GW', 'C426709', 'Package_TO_SOT_SMD:SOT-363_SC-70-6', 94.2, 16.4, 0,
      {'1': 'GP8', '2': 'GND', '3': 'GP9', '4': 'DB2', '5': '3V3', '6': 'DA2'}, ref_at=(94.2, 14.9), ref_size=0.8)
C('C56', '100nF', 90.6, 19.0, '3V3', 'GND', rot=0)
C('C55', '100nF', 96.6, 16.4, '3V3', 'GND', rot=90)
R('R1', '82', 90.0, 13.0, 'DA1', 'PA', rot=90)
R('R2', '82', 91.6, 13.0, 'DA2', 'PA', rot=90)
R('R3', '82', 93.2, 13.0, 'DB1', 'PB', rot=90)
R('R4', '82', 94.8, 13.0, 'DB2', 'PB', rot=90)
R('R17', '100', 86.0, 2.0, 'FEED', 'BIN', rot=0)
# Dickson pump, 6 stages: about 19 V with no load
CHAIN = ('BIN', 'N1', 'N2', 'N3', 'N4', 'N5', 'HV')
for k in range(6):
    x = 88.0 + 4.7 * k
    ka, kk = CHAIN[k], CHAIN[k + 1]
    place('D%d' % (k + 1), 'B5819W', 'C8598', SOD123, x, 4.5, 180, {'1': kk, '2': ka}, ref_at=(x, 2.6))
    lo = ('PA', 'PB', 'PA', 'PB', 'PA', 'GND')[k]
    ref = ('C1', 'C2', 'C3', 'C4', 'C60', 'C5')[k]
    C(ref, '10uF 25V', x, 9.0, kk, lo, rot=0)
R('R5', '2k', 112.0, 13.0, 'HV', 'P1', rot=90)
R('R6', '560k', 109.0, 13.5, 'HV', 'MON', rot=90)
R('R7', '100k', 109.0, 17.0, 'MON', 'GND', rot=90)
R('R14', '560k', 112.5, 21.0, 'RET', 'MONR', rot=90)
R('R15', '100k', 110.9, 21.0, 'MONR', 'GND', rot=90)
place('U2', 'ADS1115IDGSR', 'C37593', 'Package_SO:VSSOP-10_3x3mm_P0.5mm', 104.0, 19.0, 0,
      {'1': 'GND', '3': 'GND', '4': 'ADC0', '6': 'MON', '7': 'MONR', '8': '3V3', '9': 'SDA', '10': 'SCL'}, ref_at=(104, 15.8))
C('C8', '100nF', 104.0, 23.3, '3V3', 'GND', rot=0)
place('U3', 'MCP4725A1T-E/CH', 'C61423', 'Package_TO_SOT_SMD:SOT-23-6', 97.7, 21.4, 0,
      {'1': 'DACO', '2': 'GND', '3': '3V3', '4': 'SDA', '5': 'SCL', '6': 'GND'}, ref_at=(97, 17.8))
C('C9', '100nF', 94.0, 21.6, '3V3', 'GND', rot=90)
C('C10', '1uF', 92.4, 21.6, '3V3', 'GND', rot=90)
R('R18', '4.7k', 89.5, 21.6, '3V3', 'SDA', rot=90)
R('R19', '4.7k', 87.9, 21.6, '3V3', 'SCL', rot=90)
R('R8', '33k', 97.0, 26.0, 'DACO', 'INP', rot=0)
R('R9', '15k', 97.0, 28.0, 'INP', 'GND', rot=0)
place('U1', 'MCP6002T-I/SN', 'C7377', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', 103.0, 31.0, 0,
      {'1': 'OUT', '2': 'INN', '3': 'INP', '4': 'GND', '5': 'GND', '6': 'SP', '7': 'SP', '8': '3V3'}, ref_at=(103, 26.4))
C('C6', '100nF', 107.6, 27.4, '3V3', 'GND', rot=0)
C('C7', '1nF', 97.0, 31.2, 'OUT', 'INN', rot=0)
R('R11', '10k', 97.0, 33.4, 'INN', 'SENSE', rot=0)
R('R13', '10k', 97.0, 35.6, 'ADC0', 'SENSE', rot=0)
R('R10', '1k', 108.5, 31.6, 'OUT', 'GATE', rot=0)
R('R16', '100k', 108.5, 34.0, 'GATE', 'GND', rot=0)
place('Q1', 'AO3400A', 'C20917', SOT23, 112.0, 30.4, 0, {'1': 'GATE', '2': 'SENSE', '3': 'X'}, ref_at=(112.0, 27.6))
R('R12', '1k', 108.5, 37.6, 'SENSE', 'GND', rot=0)
# series current limiter between the probe terminal and Q1: about 1.6 mA
place('Q2', 'MMBT3904', 'C20526', SOT23, 118.4, 23.6, 0, {'1': 'QB', '2': 'QE', '3': 'NDL'}, ref_at=(121.2, 23.6))
place('Q3', 'MMBT3904', 'C20526', SOT23, 118.4, 28.0, 0, {'1': 'QE', '2': 'X', '3': 'QB'}, ref_at=(121.2, 28.0))
R('R40', '22k', 115.6, 23.8, 'NDL', 'QB', rot=90)
R('R41', '390', 115.6, 27.6, 'QE', 'X', rot=90)

# TESTEN (pin 19) to the exposed pad, inside the package outline
_px, _py = pad_xy('U5', '19')
_t = pcbnew.PCB_TRACK(board); _t.SetStart(pcbnew.VECTOR2I(MM(_px), MM(_py))); _t.SetEnd(pcbnew.VECTOR2I(MM(UX + 1.2), MM(_py)))
_t.SetWidth(MM(0.2)); _t.SetLayer(pcbnew.F_Cu); _t.SetNet(net('GND')); board.Add(_t)

# RET runs the full width of the board (return terminal on the left, pedal jack and R14 on the right):
# laid by hand on the bottom layer along the gap above the battery holders, locked for the router
def fixed_track(pts, layer, n, w=0.3):
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board); t.SetStart(pcbnew.VECTOR2I(MM(xa), MM(ya))); t.SetEnd(pcbnew.VECTOR2I(MM(xb), MM(yb)))
        t.SetWidth(MM(w)); t.SetLayer(layer); t.SetNet(net(n)); t.SetLocked(True); board.Add(t)
_rx, _ry = pad_xy('R14', '1')
_sx, _sy = pad_xy('J3', 'S')
fixed_track([(_sx, _sy), (_sx, 43.0)], pcbnew.F_Cu, 'RET')
_v0 = pcbnew.PCB_VIA(board); _v0.SetPosition(pcbnew.VECTOR2I(MM(_sx), MM(43.0))); _v0.SetWidth(MM(0.6)); _v0.SetDrill(MM(0.3))
_v0.SetNet(net('RET')); _v0.SetLocked(True); board.Add(_v0)
fixed_track([(_sx, 43.0), (_sx, 44.6), (_rx, 44.6), (_rx, _ry + 2.0)], pcbnew.B_Cu, 'RET')
_v = pcbnew.PCB_VIA(board); _v.SetPosition(pcbnew.VECTOR2I(MM(_rx), MM(_ry + 2.0))); _v.SetWidth(MM(0.6)); _v.SetDrill(MM(0.3))
_v.SetNet(net('RET')); _v.SetLocked(True); board.Add(_v)
fixed_track([(_rx, _ry + 2.0), (_rx, _ry)], pcbnew.F_Cu, 'RET')

# fused battery feed: bottom layer along y 47.5 (clear of the hand-soldered OLED and terminal pins),
# up x 84 to Q4. Locked for the router
def fixed_via(x, y, n):
    v = pcbnew.PCB_VIA(board); v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y))); v.SetWidth(MM(0.6)); v.SetDrill(MM(0.3))
    v.SetNet(net(n)); v.SetLocked(True); board.Add(v)
_fx, _fy = pad_xy('F1', '2'); _dx, _dy = pad_xy('Q4', '3')
fixed_track([(_fx, _fy), (_fx + 1.4, _fy), (_fx + 1.4, 48.6)], pcbnew.F_Cu, 'BATF', 0.4)
fixed_via(_fx + 1.4, 48.6, 'BATF')
fixed_track([(_fx + 1.4, 48.6), (_fx + 2.5, 47.5), (84.0, 47.5)], pcbnew.B_Cu, 'BATF', 0.4)
# hops over the bottom-layer RET trace on the top layer
fixed_via(84.0, 47.5, 'BATF'); fixed_track([(84.0, 47.5), (84.0, 43.2)], pcbnew.F_Cu, 'BATF', 0.4); fixed_via(84.0, 43.2, 'BATF')
fixed_track([(84.0, 43.2), (84.0, 17.0), (_dx, 17.0)], pcbnew.B_Cu, 'BATF', 0.4)
fixed_via(_dx, 17.0, 'BATF')
fixed_track([(_dx, 17.0), (_dx, _dy)], pcbnew.F_Cu, 'BATF', 0.4)

# EN from the switch common, bottom layer, clear of the top edge and the switch's mounting pegs
_ex, _ey = pad_xy('SW1', '2')
_ux, _uy = pad_xy('U4', '6')
fixed_track([(_ex, _ey), (_ex, _ey + 1.4), (_ex + 0.8, _ey + 2.2), (82.0, _ey + 2.2), (82.75, _ey + 2.95), (82.75, 11.6),
             (_ux, _uy - 1.4)], pcbnew.B_Cu, 'EN', 0.2)
fixed_via(_ux, _uy - 1.4, 'EN')
fixed_track([(_ux, _uy - 1.4), (_ux, _uy)], pcbnew.F_Cu, 'EN', 0.2)

# ------------------------------------------------------------------ silkscreen
text('RETURN + (anode, hand bar)', 15.0, 45.4, 0.9, bold=True)
text('PROBE - (needle)', 119.6, 44.4, 0.9, bold=True)
text('PEDAL', 121.0, 4.6, 1.0)
text('USB', 54.0, 2.0, 1.0)
text('ON', 73.8, 6.0, 0.8); text('OFF', 81.8, 6.0, 0.8)
text('BOOT', 52.2, 43.2, 0.8); text('RESET', 82.0, 36.4, 0.8)
text('CLK  DIO  GND', 72.4, 40.6, 0.8)
text('OLED  G V SCL SDA', 20.8, 2.0, 0.8)
rect(7.15, 3.7, 34.45, 31.5, pcbnew.F_SilkS, 0.12)        # OLED module outline
text('Galvanic electrolysis', 25.0, 35.0, 1.1)
text('rev D', 25.0, 37.0, 1.1)
text('firmware B9', 25.0, 39.4, 0.8)
text('ADC 48 DAC 62 OLED 3C', 25.0, 41.2, 0.8)
text('BATT 1S LiPo', 22.0, 48.4, 0.8)
text('-', 14.0, 49.6, 1.4, bold=True); text('+', 16.0, 49.6, 1.4, bold=True)
text('CHG', 39.4, 3.9, 0.8)
text('TEMP 10k NTC', 49.0, 48.8, 0.8)
t = pcbnew.PCB_TEXT(board); t.SetText(':3'); t.SetLayer(pcbnew.F_SilkS)
t.SetTextSize(pcbnew.VECTOR2I(MM(6), MM(7))); t.SetTextThickness(MM(1.1))
t.SetPosition(pcbnew.VECTOR2I(MM(104.0), MM(51.6))); board.Add(t)

# ------------------------------------------------------------------ checks: courtyard overlaps, board edge
def bbox(fp):
    fp.BuildCourtyardCaches()
    cy = fp.GetCourtyard(pcbnew.F_CrtYd)
    if cy.OutlineCount():
        b = cy.BBox()
    else:
        b = fp.GetBoundingBox(False, False)
    return (pcbnew.ToMM(b.GetLeft()), pcbnew.ToMM(b.GetTop()), pcbnew.ToMM(b.GetRight()), pcbnew.ToMM(b.GetBottom()))
BB = {r: bbox(f) for r, f in FPS.items()}
OVER_OK = {('J5', x) for x in ()}
bad = []
refs = sorted(BB)
for i, a in enumerate(refs):
    for b in refs[i + 1:]:
        A, B = BB[a], BB[b]
        if A[0] < B[2] and B[0] < A[2] and A[1] < B[3] and B[1] < A[3]:
            if a.startswith('H') or b.startswith('H'):
                pass
            bad.append((a, b, round(min(A[2], B[2]) - max(A[0], B[0]), 2), round(min(A[3], B[3]) - max(A[1], B[1]), 2)))
for r, (x1, y1, x2, y2) in BB.items():
    if x1 < -1.5 or y1 < -4.5 or x2 > BW + 1.5 or y2 > BH:
        print('edge:', r, (round(x1, 1), round(y1, 1), round(x2, 1), round(y2, 1)))
# module keep-out: nothing but J5 under the OLED module
for r, (x1, y1, x2, y2) in BB.items():
    if r != 'J5' and x1 < 34.45 and x2 > 7.15 and y1 < 31.5 and y2 > 3.7:
        print('under OLED:', r)
for o in bad: print('overlap:', o)
json.dump(PARTS, open('parts.json', 'w'), indent=1)
json.dump(BB, open('bbox.json', 'w'))
board.Save('board_unrouted.kicad_pcb')
print('parts', len(PARTS), 'nets', len(nets))
