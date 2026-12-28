# Reads Freerouting's board.ses into board_prerouted.kicad_pcb, adds ground pours on both layers and
# stitching vias, then saves board.kicad_pcb and prints unconnected counts.
import re, sys
import pcbnew

MM = pcbnew.FromMM

def tokens(s):
    for m in re.finditer(r'\(|\)|"[^"]*"|[^\s()]+', s):
        yield m.group(0)

def parse(s):
    stack = [[]]
    for t in tokens(s):
        if t == '(':
            stack.append([])
        elif t == ')':
            x = stack.pop(); stack[-1].append(x)
        else:
            stack[-1].append(t.strip('"'))
    return stack[0][0]

def find(node, key):
    for c in node:
        if isinstance(c, list) and c and c[0] == key:
            yield c

b = pcbnew.LoadBoard(sys.argv[1] if len(sys.argv) > 1 else 'board_prerouted.kicad_pcb')
_nc = b.GetDesignSettings().m_NetSettings.m_DefaultNetClass
_nc.SetTrackWidth(MM(0.2)); _nc.SetClearance(MM(0.15)); _nc.SetViaDiameter(MM(0.6)); _nc.SetViaDrill(MM(0.3))
ses = parse(open('board.ses').read())
routes = next(find(ses, 'routes'))
res = next(find(routes, 'resolution'))
scale = 1.0 / float(res[2]) / 1000.0          # units -> mm  (um 10: 0.1 um per unit)
pads = {}
for lib in find(routes, 'library_out'):
    for ps in find(lib, 'padstack'):
        shp = next(find(ps, 'shape'))
        circ = next(find(shp, 'circle'))
        pads[ps[1]] = float(circ[2]) * scale
nets = b.GetNetsByName()
layer = {'F.Cu': pcbnew.F_Cu, 'B.Cu': pcbnew.B_Cu}
nw = nv = 0
no = next(find(routes, 'network_out'))
for n in find(no, 'net'):
    ni = nets[n[1]]
    for w in find(n, 'wire'):
        p = next(find(w, 'path'))
        L, width = layer[p[1]], float(p[2]) * scale
        xy = [float(v) * scale for v in p[3:]]
        pts = [(xy[i], -xy[i + 1]) for i in range(0, len(xy), 2)]
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(MM(x1), MM(y1))); t.SetEnd(pcbnew.VECTOR2I(MM(x2), MM(y2)))
            t.SetWidth(MM(width)); t.SetLayer(L); t.SetNet(ni); b.Add(t); nw += 1
    for v in find(n, 'via'):
        x, y = float(v[2]) * scale, -float(v[3]) * scale
        dia = pads.get(v[1], 0.6)
        via = pcbnew.PCB_VIA(b); via.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        via.SetWidth(MM(dia)); via.SetDrill(MM(0.4 if dia > 0.7 else 0.3)); via.SetNet(ni); b.Add(via); nv += 1
print('segments', nw, 'vias', nv)

# ground pours, both layers, 0.3 mm from the edge
gnd = nets['GND']
def zone(L, pri):
    z = pcbnew.ZONE(b); z.SetLayer(L); z.SetNet(gnd); z.SetAssignedPriority(pri)
    z.SetLocalClearance(MM(0.25)); z.SetMinThickness(MM(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetThermalReliefGap(MM(0.3)); z.SetThermalReliefSpokeWidth(MM(0.4))
    o = z.Outline(); o.NewOutline()
    for x, y in ((0.3, 0.3), (127.7, 0.3), (127.7, 83.7), (0.3, 83.7)):
        o.Append(MM(x), MM(y))
    b.Add(z)
    return z
zone(pcbnew.F_Cu, 0); zone(pcbnew.B_Cu, 0)
filler = pcbnew.ZONE_FILLER(b)
filler.Fill(b.Zones())
b.BuildConnectivity()
print('unconnected', b.GetConnectivity().GetUnconnectedCount(True))
b.Save('board_routed_nostitch.kicad_pcb')

# stitching vias: 6 mm grid, only where a 1.1 mm circle sits inside the ground fill on both layers
zs = list(b.Zones())
fills = [z.GetFilledPolysList(z.GetLayer()) for z in zs]
import math
added = 0
y = 2.0
while y < 82.5:
    x = 2.0
    while x < 126.5:
        ok = True
        for f in fills:
            for k in range(9):
                if k == 8: px, py = x, y
                else: px, py = x + 0.55 * math.cos(k * math.pi / 4), y + 0.55 * math.sin(k * math.pi / 4)
                if not f.Contains(pcbnew.VECTOR2I(MM(px), MM(py))):
                    ok = False; break
            if not ok: break
        if ok:
            v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y))); v.SetWidth(MM(0.6)); v.SetDrill(MM(0.3))
            v.SetNet(gnd); b.Add(v); added += 1
        x += 6.0
    y += 6.0
print('stitching vias', added)
filler = pcbnew.ZONE_FILLER(b); filler.Fill(b.Zones())
b.BuildConnectivity()
print('unconnected after stitching', b.GetConnectivity().GetUnconnectedCount(True))
b.Save('board.kicad_pcb')
pcbnew.WriteDRCReport(b, 'drc.rpt', pcbnew.EDA_UNITS_MILLIMETRES, True)
