set -e
python3 make_board.py | tail -1
python3 route.py | tail -2
python3 add_routes.py
python3 -c "
import pcbnew
b=pcbnew.LoadBoard('board.kicad_pcb'); pcbnew.WriteDRCReport(b,'drc.rpt',pcbnew.EDA_UNITS_MILLIMETRES,True)"
grep -E "^\[" drc.rpt | sed 's/\].*/]/' | sort | uniq -c; grep "Found" drc.rpt
rm -rf gerber out && mkdir gerber out
kicad-cli pcb export gerbers -o gerber/ -l F.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,F.Paste,Edge.Cuts --ev --subtract-soldermask --no-x2 board.kicad_pcb >/dev/null
kicad-cli pcb export drill -o gerber/ --format excellon --drill-origin absolute --excellon-zeros-format decimal --excellon-units mm board.kicad_pcb >/dev/null
rm -f gerber/*.gbrjob
