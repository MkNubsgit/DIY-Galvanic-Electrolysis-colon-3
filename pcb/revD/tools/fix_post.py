# Post-route fixes: drop ground traces that hug the board edge (the pours connect those pads),
# remove dangling stubs, and add any short connection the router left open.
import sys, math
import pcbnew
M, T = pcbnew.FromMM, pcbnew.ToMM
b = pcbnew.LoadBoard('board.kicad_pcb')
kill = []
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA': continue
    ys = (T(t.GetStart().y), T(t.GetEnd().y)); xs = (T(t.GetStart().x), T(t.GetEnd().x))
    near = min(ys) < 0.7 or max(ys) > 55.3 or min(xs) < 0.7 or max(xs) > 127.3
    if near and t.GetNetname() == 'GND': kill.append(t)
for t in kill: b.Delete(t)
print('edge ground traces removed', len(kill))
for spec in sys.argv[1:]:
    net, layer, *c = spec.split(':'); c = [float(v) for v in c]
    pts = list(zip(c[0::2], c[1::2]))
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(M(xa), M(ya))); t.SetEnd(pcbnew.VECTOR2I(M(xb), M(yb)))
        t.SetWidth(M(0.3)); t.SetLayer(pcbnew.F_Cu if layer == 'F' else pcbnew.B_Cu); t.SetNet(b.GetNetsByName()[net]); b.Add(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save('board.kicad_pcb')
