# Exports board.dsn for Freerouting. Supply nets get 0.3 mm traces (they meet 0.5 mm pitch pads at U4).
import re
import pcbnew
b = pcbnew.LoadBoard('board_unrouted.kicad_pcb')
pw = pcbnew.NETCLASS('PWR'); pw.SetTrackWidth(pcbnew.FromMM(0.3)); pw.SetClearance(pcbnew.FromMM(0.15))
pw.SetViaDiameter(pcbnew.FromMM(0.6)); pw.SetViaDrill(pcbnew.FromMM(0.3))
b.GetDesignSettings().m_NetSettings.m_NetClasses['PWR'] = pw
b.BuildConnectivity()
assert pcbnew.ExportSpecctraDSN(b, 'board.dsn')
PWR = ['BAT', 'BATM', 'BATF', 'VSYS', 'VBUS', 'LX1', 'LX2']
s = open('board.dsn').read()
m = re.search(r'\(class kicad_default ""(.*?)\n      \(circuit', s, re.S)
names = m.group(1).split()
keep = [n for n in names if n not in PWR]
s = s[:m.start(1)] + ' ' + ' '.join(keep) + s[m.end(1):]
s = re.sub(r'\(class PWR\n', '(class PWR ' + ' '.join(PWR) + '\n', s)
s = s.replace('(use_via Via[0-1]_800:400_um)', '(use_via Via[0-1]_600:300_um)')
open('board.dsn', 'w').write(s)
print('PWR class:', re.search(r'\(class PWR[^\n]*', s).group(0))
b.Save('board_prerouted.kicad_pcb')
