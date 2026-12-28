# Adds the router's tracks and vias to the board, pours ground on both layers, saves board.kicad_pcb.
import json, pcbnew
MM = pcbnew.FromMM
b = pcbnew.LoadBoard('board_unrouted.kicad_pcb')
R = json.load(open('routes.json'))
nets = b.GetNetsByName()
ds = b.GetDesignSettings()
ds.m_TrackMinWidth = MM(0.2); ds.m_MinClearance = MM(0.15); ds.m_ViasMinSize = MM(0.6); ds.m_ViasMinDrill = MM(0.3)
ds.m_CopperEdgeClearance = MM(0.3); ds.m_HoleClearance = MM(0.25); ds.m_HoleToHoleMin = MM(0.5)
ds.m_MinThroughDrill = MM(0.3); ds.m_SolderMaskExpansion = MM(0.05) if hasattr(ds, 'm_SolderMaskExpansion') else 0
nc = ds.m_NetSettings.m_DefaultNetClass if hasattr(ds.m_NetSettings, 'm_DefaultNetClass') else None
try:
    dflt = ds.m_NetSettings.m_DefaultNetClass
    dflt.SetClearance(MM(0.15)); dflt.SetTrackWidth(MM(0.25)); dflt.SetViaDiameter(MM(0.6)); dflt.SetViaDrill(MM(0.3))
except Exception as e:
    print('netclass', e)
for s in R['segments']:
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(pcbnew.VECTOR2I(MM(s['x1']), MM(s['y1']))); t.SetEnd(pcbnew.VECTOR2I(MM(s['x2']), MM(s['y2'])))
    t.SetWidth(MM(0.25)); t.SetLayer(pcbnew.F_Cu if s['layer'] == 0 else pcbnew.B_Cu); t.SetNet(nets[s['net']])
    b.Add(t)
for v in R['vias']:
    t = pcbnew.PCB_VIA(b)
    t.SetPosition(pcbnew.VECTOR2I(MM(v['x']), MM(v['y']))); t.SetWidth(MM(0.6)); t.SetDrill(MM(0.3))
    t.SetViaType(pcbnew.VIATYPE_THROUGH); t.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); t.SetNet(nets[v['net']])
    b.Add(t)

BW, BH = 184.2, 47.0
def poly(pts):
    ch = pcbnew.SHAPE_POLY_SET(); ch.NewOutline()
    for x, y in pts: ch.Append(MM(x), MM(y))
    return ch
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(nets['GND'])
    z.Outline().NewOutline()
    for x, y in ((0.3, 0.3), (BW - 0.3, 0.3), (BW - 0.3, BH - 0.3), (0.3, BH - 0.3)):
        z.Outline().Append(MM(x), MM(y))
    z.SetLocalClearance(MM(0.3)); z.SetMinThickness(MM(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(MM(0.3)); z.SetThermalReliefSpokeWidth(MM(0.4))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    b.Add(z)
# no copper under the case's corner hold-down posts
for cx, cy in ((0, 0), (BW, 0), (BW, BH), (0, BH)):
    k = pcbnew.ZONE(b); k.SetIsRuleArea(True); k.SetDoNotAllowCopperPour(True); k.SetDoNotAllowTracks(True); k.SetDoNotAllowVias(True)
    k.SetDoNotAllowPads(False); k.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); k.SetLayerSet(ls)
    x0, x1 = (0, 5.5) if cx == 0 else (BW - 5.5, BW); y0, y1 = (0, 5.5) if cy == 0 else (BH - 5.5, BH)
    k.Outline().NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)): k.Outline().Append(MM(x), MM(y))
    b.Add(k)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save('board.kicad_pcb')
print('tracks', len(R['segments']), 'vias', len(R['vias']))
