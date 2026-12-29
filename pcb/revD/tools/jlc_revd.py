# Writes out/BOM-JLCPCB.csv and out/CPL-JLCPCB.csv for rev D from board.kicad_pcb and parts.json.
# Rotation offsets convert KiCad footprint orientation to JLC library orientation; confirm in JLC's placement preview.
import csv, json, re, os
import pcbnew

b = pcbnew.LoadBoard('board.kicad_pcb')
parts = json.load(open('parts.json'))
SKIP = re.compile(r'^(H\d+|TP\d+|J5)$')          # mounting holes, test pads, OLED module (soldered by hand)
ROT = [(r'^SOT-23', 180), (r'^SOIC-', 270), (r'^VSSOP-', 270), (r'^QFN-', 270), (r'^VSON-', 270),
       (r'^D_SOD-123', 180), (r'^USB_C_Receptacle_HRO_TYPE-C-31-M-12', 180)]
# Per-part offsets from JLC's own footprints (pad 1 position and row direction), used in place of ROT
LCSC_ROT = {'C351410': 270,    # DW01A, SOT-23-6 drawn horizontally, pin 1 bottom left
            'C5148694': 270,   # 8205A, TSSOP-8, pin 1 bottom left
            'C426709': 270,    # 74LVC2G34, SC-88-6, pin 1 bottom left
            'C370970': 270}    # EC11E encoder, A-B-C row along the bottom
BB = json.load(open('bbox.json'))
# Rotation and centre fitted from JLC's own footprint pads (ref -> [rotation, Mid X, Mid Y]); overrides the rules above
FIT = json.load(open('cpl_fit.json')) if os.path.exists('cpl_fit.json') else {}
BODY_CENTRE = {'BZ1', 'J6', 'J7'}
BODY_AT = {'SW1': (76.0, 2.4), 'SW2': (45.75, 17.0)}  # centre of JLC's footprint; the courtyard also holds the lever or shaft
os.makedirs('out', exist_ok=True)
rows, bom = [], {}
for fp in b.GetFootprints():
    ref = fp.GetReference()
    if SKIP.match(ref): continue
    p = parts[ref]
    name = str(fp.GetFPID().GetLibItemName()) or p['fp']
    rot = fp.GetOrientationDegrees()
    if p['lcsc'] in LCSC_ROT:
        rot += LCSC_ROT[p['lcsc']]
    else:
        for pat, off in ROT:
            if re.match(pat, name): rot += off
    th = any(pd.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and pd.GetNumber() for pd in fp.Pads()) and not name.startswith('USB_C')
    x, y = pcbnew.ToMM(fp.GetPosition().x), pcbnew.ToMM(fp.GetPosition().y)
    if ref in BODY_CENTRE:                       # origin is a pin, not the body: JLC places by body centre
        x1, y1, x2, y2 = BB[ref]; x, y = (x1 + x2) / 2, (y1 + y2) / 2
    if ref in BODY_AT:
        x, y = BODY_AT[ref]
    if ref in FIT:
        rot, x, y = FIT[ref][0], FIT[ref][1], -FIT[ref][2]
    rows.append((ref, '%.4f' % x, '%.4f' % -y, 'Top', '%g' % (rot % 360)))
    bom.setdefault((p['value'], name, p['lcsc']), []).append(ref)

def key(r):
    m = re.match(r'([A-Z]+)(\d+)', r); return (m.group(1), int(m.group(2)))
with open('out/CPL-JLCPCB.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
    w.writerows(sorted(rows, key=lambda r: key(r[0])))
with open('out/BOM-JLCPCB.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
    for (val, name, lc), refs in sorted(bom.items(), key=lambda kv: key(sorted(kv[1], key=key)[0])):
        w.writerow([val, ','.join(sorted(refs, key=key)), name, lc])
print(len(rows), 'placements,', len(bom), 'BOM lines')
