# Writes out/BOM-JLCPCB.csv and out/CPL-JLCPCB.csv for rev D from board.kicad_pcb and parts.json.
# Rotation offsets convert KiCad footprint orientation to JLC library orientation; confirm in JLC's placement preview.
import csv, json, re, os
import pcbnew

b = pcbnew.LoadBoard('board.kicad_pcb')
parts = json.load(open('parts.json'))
SKIP = re.compile(r'^(H\d+|TP\d+|J5)$')          # mounting holes, test pads, OLED module (soldered by hand)
ROT = [(r'^SOT-23', 180), (r'^SOIC-', 270), (r'^VSSOP-', 270), (r'^QFN-', 270), (r'^VSON-', 270),
       (r'^D_SOD-123', 180), (r'^USB_C_Receptacle_HRO_TYPE-C-31-M-12', 180)]
BB = json.load(open('bbox.json'))
BODY_CENTRE = {'BZ1', 'J6', 'J7'}
BODY_AT = {'SW1': (76.0, 2.4), 'SW2': (46.0, 17.0)}   # body centre; the courtyard also holds the lever or shaft
os.makedirs('out', exist_ok=True)
rows, bom = [], {}
for fp in b.GetFootprints():
    ref = fp.GetReference()
    if SKIP.match(ref): continue
    p = parts[ref]
    name = str(fp.GetFPID().GetLibItemName()) or p['fp']
    rot = fp.GetOrientationDegrees()
    for pat, off in ROT:
        if re.match(pat, name): rot += off
    th = any(pd.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and pd.GetNumber() for pd in fp.Pads()) and not name.startswith('USB_C')
    x, y = pcbnew.ToMM(fp.GetPosition().x), pcbnew.ToMM(fp.GetPosition().y)
    if ref in BODY_CENTRE:                       # origin is a pin, not the body: JLC places by body centre
        x1, y1, x2, y2 = BB[ref]; x, y = (x1 + x2) / 2, (y1 + y2) / 2
    if ref in BODY_AT:
        x, y = BODY_AT[ref]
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
