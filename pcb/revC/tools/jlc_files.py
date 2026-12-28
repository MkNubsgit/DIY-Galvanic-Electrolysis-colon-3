import pcbnew, csv, re
b = pcbnew.LoadBoard('board.kicad_pcb')
LCSC = {'U1': ('MCP6002T-I/SN', 'C7377'), 'U2': ('ADS1115IDGSR', 'C37593'), 'U3': ('MCP4725A1T-E/CH', 'C61423'),
        'C6': ('100nF 50V X7R 0603', 'C14663'), 'C8': ('100nF 50V X7R 0603', 'C14663'), 'C9': ('100nF 50V X7R 0603', 'C14663'),
        'C10': ('1uF 50V X5R 0603', 'C15849'), 'C7': ('1nF 50V X7R 0603', 'C1588'),
        'R18': ('4.7k 1% 0603', 'C23162'), 'R19': ('4.7k 1% 0603', 'C23162')}
ROT = [(r'^SOIC-', 270), (r'^VSSOP-', 270), (r'^SOT-23', 180)]   # KiCad to JLC library rotation
rows, bom = [], {}
for fp in b.GetFootprints():
    ref = fp.GetReference()
    if ref not in LCSC: continue
    name = str(fp.GetFPID().GetLibItemName())
    rot = fp.GetOrientationDegrees()
    for pat, off in ROT:
        if re.match(pat, name): rot += off
    rows.append((ref, '%.4f' % pcbnew.ToMM(fp.GetPosition().x), '%.4f' % -pcbnew.ToMM(fp.GetPosition().y), 'Top', '%g' % (rot % 360)))
    val, lc = LCSC[ref]; bom.setdefault((val, name, lc), []).append(ref)
key = lambda r: (r[0], int(r[1:]))
with open('out/CPL-JLCPCB.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
    w.writerows(sorted(rows, key=lambda r: key(r[0])))
with open('out/BOM-JLCPCB.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
    for (val, name, lc), refs in sorted(bom.items(), key=lambda kv: key(sorted(kv[1], key=key)[0])):
        w.writerow([val, ','.join(sorted(refs, key=key)), name, lc])
print(open('out/BOM-JLCPCB.csv').read())
