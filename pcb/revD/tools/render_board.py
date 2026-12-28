# Renders the assembled rev D board, top view: solder mask, copper, silkscreen and every part body.
# Usage: python3 render_board.py board.kicad_pcb out.png
import subprocess, sys, math, io
import numpy as np
import cairosvg, cairocffi as cairo
from PIL import Image
import pcbnew

BRD, OUT = sys.argv[1], sys.argv[2]
W_PX = 3000
b = pcbnew.LoadBoard(BRD)

def layer_png(layer):
    svg = '/tmp/lay.svg'
    subprocess.run(['kicad-cli', 'pcb', 'export', 'svg', '-o', svg, '-l', layer + ',Edge.Cuts', '--page-size-mode', '2',
                    '--exclude-drawing-sheet', '--black-and-white', BRD], capture_output=True)
    png = cairosvg.svg2png(url=svg, output_width=W_PX)
    return np.array(Image.open(io.BytesIO(png)))[..., 3].astype(np.float32) / 255.0

edge = layer_png('Edge.Cuts')
ys, xs = np.nonzero(edge > 0.5)
x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
S = (x1 - x0) / 128.0
def P(x, y): return (x0 + x * S, y0 + y * S)
H, Wd = edge.shape
cu, mask, silk = layer_png('F.Cu'), layer_png('F.Mask'), layer_png('F.SilkS')
for a in (cu, mask, silk):
    a -= np.where(edge > 0.5, a, 0) * 0      # edge drawn in each layer; masked below
inside = np.zeros_like(edge, dtype=bool); inside[y0 + 2:y1 - 1, x0 + 2:x1 - 1] = True
img = np.zeros((H, Wd, 3), np.float32); img[:] = (0.93, 0.93, 0.92)
green = np.array([0.08, 0.33, 0.17]); green_cu = np.array([0.13, 0.43, 0.22]); gold = np.array([0.84, 0.66, 0.30])
white = np.array([0.95, 0.95, 0.93])
img[inside] = green
c = (cu[..., None] * inside[..., None])
img = img * (1 - c) + green_cu * c
m = (np.minimum(mask, cu)[..., None] * inside[..., None])
img = img * (1 - m) + gold * m
s = (silk[..., None] * inside[..., None]) * (1 - m)
img = img * (1 - s) + white * s
# edge shadow
base = Image.fromarray((img * 255).astype(np.uint8))
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, Wd, H)
ctx = cairo.Context(surf)
buf = io.BytesIO(); base.save(buf, 'PNG'); buf.seek(0)
bg = cairo.ImageSurface.create_from_png(buf)
ctx.set_source_surface(bg); ctx.paint()

# drilled holes
for fp in b.GetFootprints():
    for p in fp.Pads():
        d = pcbnew.ToMM(p.GetDrillSize().x)
        if d > 0:
            x, y = P(pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y))
            ctx.arc(x, y, d / 2 * S, 0, 2 * math.pi); ctx.set_source_rgb(0.12, 0.12, 0.12); ctx.fill()
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        x, y = P(pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y))
        ctx.arc(x, y, 0.15 * S, 0, 2 * math.pi); ctx.set_source_rgb(0.05, 0.2, 0.1); ctx.fill()

def fab_box(fp):
    xs, ys = [], []
    for g in fp.GraphicalItems():
        if g.GetLayer() == pcbnew.F_Fab and g.GetClass() in ('FP_SHAPE', 'PCB_SHAPE'):
            bb = g.GetBoundingBox(); xs += [bb.GetLeft(), bb.GetRight()]; ys += [bb.GetTop(), bb.GetBottom()]
    if not xs:
        fp.BuildCourtyardCaches(); bb = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
        xs, ys = [bb.GetLeft(), bb.GetRight()], [bb.GetTop(), bb.GetBottom()]
    T = pcbnew.ToMM
    return T(min(xs)), T(min(ys)), T(max(xs)), T(max(ys))

def rrect(x0_, y0_, x1_, y1_, r, rgb, line=None, grad=True):
    (ax, ay), (bx, by) = P(x0_, y0_), P(x1_, y1_)
    r = min(r * S, (bx - ax) / 2, (by - ay) / 2)
    # drop shadow
    ctx.new_path(); _rr(ax + 0.25 * S, ay + 0.35 * S, bx + 0.25 * S, by + 0.35 * S, r); ctx.set_source_rgba(0, 0, 0, 0.35); ctx.fill()
    ctx.new_path(); _rr(ax, ay, bx, by, r)
    if grad:
        g = cairo.LinearGradient(ax, ay, bx, by)
        g.add_color_stop_rgb(0, *[min(1, v * 1.25 + 0.04) for v in rgb]); g.add_color_stop_rgb(1, *[v * 0.8 for v in rgb])
        ctx.set_source(g)
    else:
        ctx.set_source_rgb(*rgb)
    ctx.fill_preserve()
    ctx.set_source_rgba(0, 0, 0, 0.5) if line is None else ctx.set_source_rgb(*line)
    ctx.set_line_width(0.06 * S); ctx.stroke()

def _rr(ax, ay, bx, by, r):
    ctx.move_to(ax + r, ay); ctx.line_to(bx - r, ay); ctx.arc(bx - r, ay + r, r, -math.pi / 2, 0)
    ctx.line_to(bx, by - r); ctx.arc(bx - r, by - r, r, 0, math.pi / 2); ctx.line_to(ax + r, by)
    ctx.arc(ax + r, by - r, r, math.pi / 2, math.pi); ctx.line_to(ax, ay + r); ctx.arc(ax + r, ay + r, r, math.pi, 1.5 * math.pi); ctx.close_path()

def label(txt, x, y, size, rgb=(0.85, 0.85, 0.85), angle=0):
    cx, cy = P(x, y)
    ctx.save(); ctx.translate(cx, cy); ctx.rotate(math.radians(angle))
    ctx.select_font_face('DejaVu Sans', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(size * S)
    xb, yb, tw, th = ctx.text_extents(txt)[:4]; ctx.move_to(-tw / 2 - xb, -th / 2 - yb)
    ctx.set_source_rgb(*rgb); ctx.show_text(txt); ctx.restore()

def circle(x, y, r, rgb, grad=True, line=True):
    cx, cy = P(x, y)
    ctx.new_path(); ctx.arc(cx + 0.3 * S, cy + 0.4 * S, r * S, 0, 2 * math.pi); ctx.set_source_rgba(0, 0, 0, 0.35); ctx.fill()
    ctx.new_path(); ctx.arc(cx, cy, r * S, 0, 2 * math.pi)
    if grad:
        g = cairo.RadialGradient(cx - r * S * 0.35, cy - r * S * 0.35, r * S * 0.1, cx, cy, r * S)
        g.add_color_stop_rgb(0, *[min(1, v * 1.4 + 0.08) for v in rgb]); g.add_color_stop_rgb(1, *[v * 0.75 for v in rgb])
        ctx.set_source(g)
    else:
        ctx.set_source_rgb(*rgb)
    ctx.fill_preserve()
    if line: ctx.set_source_rgba(0, 0, 0, 0.5); ctx.set_line_width(0.06 * S); ctx.stroke()
    else: ctx.new_path()

def pad(fp, num):
    for p in fp.Pads():
        if p.GetNumber() == num: return pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)

FP = {f.GetReference(): f for f in b.GetFootprints()}
BLACK = (0.10, 0.10, 0.11); METAL = (0.72, 0.73, 0.75); CERAMIC = (0.70, 0.56, 0.38)
order = sorted(FP, key=lambda r: (r.startswith('BT'), r == 'J5'))
for ref in order:
    fp = FP[ref]; name = str(fp.GetFPID().GetLibItemName()); X0, Y0, X1, Y1 = fab_box(fp)
    cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2; w, h = X1 - X0, Y1 - Y0
    rot = fp.GetOrientationDegrees() % 180
    if ref.startswith('H') or ref.startswith('TP') or ref == 'J5':
        continue
    if name.startswith('R_0603'):
        if rot == 90: rrect(cx - 0.4, cy - 0.55, cx + 0.4, cy + 0.55, 0.05, BLACK)
        else: rrect(cx - 0.55, cy - 0.4, cx + 0.55, cy + 0.4, 0.05, BLACK)
    elif name.startswith('C_') or name.startswith('Fuse'):
        col = (0.80, 0.70, 0.30) if ref == 'F1' else CERAMIC
        rrect(X0, Y0, X1, Y1, 0.1, col)
        # end terminations
        if w > h:
            for ex in (X0, X1 - w * 0.2): rrect(ex, Y0, ex + w * 0.2, Y1, 0.05, METAL)
        else:
            for ey in (Y0, Y1 - h * 0.2): rrect(X0, ey, X1, ey + h * 0.2, 0.05, METAL)
    elif name.startswith('D_SOD-123'):
        rrect(X0, Y0, X1, Y1, 0.15, BLACK)
        kx, ky = pad(fp, '1')
        if w > h: bx = X0 + 0.25 if kx < cx else X1 - 0.65; rrect(bx, Y0 + 0.1, bx + 0.4, Y1 - 0.1, 0, (0.75, 0.75, 0.75), grad=False)
        else: by = Y0 + 0.25 if ky < cy else Y1 - 0.65; rrect(X0 + 0.1, by, X1 - 0.1, by + 0.4, 0, (0.75, 0.75, 0.75), grad=False)
    elif name.startswith('LED_'):
        rrect(X0, Y0, X1, Y1, 0.1, (0.85, 0.95, 0.85)); rrect(cx - 0.3, Y0 + 0.1, cx + 0.3, Y1 - 0.1, 0.1, (0.3, 0.9, 0.4))
    elif name.startswith('SOT-23') or name.startswith('TSSOP') or name.startswith('VSSOP') or name.startswith('SOIC') or name.startswith('VSON') or name.startswith('QFN'):
        rrect(X0, Y0, X1, Y1, 0.2, BLACK if not name.startswith('QFN') else (0.16, 0.16, 0.17))
        p1 = pad(fp, '1'); dx, dy = p1[0] - cx, p1[1] - cy
        dotx = cx + math.copysign(min(abs(dx), w / 2 - 0.6), dx) * 0.8 if dx else cx
        doty = cy + math.copysign(min(abs(dy), h / 2 - 0.6), dy) * 0.8 if dy else cy
        circle(dotx, doty, 0.25 if w > 2.5 else 0.15, (0.3, 0.3, 0.3), grad=False, line=False)
        txt = fp.GetValue().replace('MCP73831T-2ACI/OT', '73831').split('T-')[0].split('IDGSR')[0].split('JVSS')[0].split('DRCR')[0].replace('MCP6002', '6002').replace('MCP4725A1', '4725')
        if w >= 2.8 and h >= 2.8:
            label(txt[:8], cx, cy, min(1.0, w / max(4, len(txt[:8])) * 1.3), angle=0)
    elif name.startswith('L_'):
        rrect(X0, Y0, X1, Y1, 0.4, (0.25, 0.25, 0.27)); circle(cx, cy, w * 0.33, (0.15, 0.15, 0.16)); label('2R2', cx, cy, 0.9)
    elif name.startswith('Crystal'):
        rrect(X0, Y0, X1, Y1, 0.2, METAL); label('12.000', cx, cy, 0.55, (0.3, 0.3, 0.3), angle=90 if h > w else 0)
    elif name.startswith('USB_C'):
        rrect(X0 + 0.1, Y0, X1 - 0.1, Y1 - 0.2, 0.8, METAL); rrect(cx - 3.6, Y0 + 0.3, cx + 3.6, Y0 + 2.2, 0.9, (0.25, 0.25, 0.27))
    elif name.startswith('SW_Slide'):
        rrect(X0 + 1.3, Y0 + 4.2, X1 - 1.3, Y1 - 0.3, 0.3, BLACK); rrect(cx - 1.5, Y0 - 0.2, cx + 0.5, Y0 + 4.4, 0.2, (0.2, 0.2, 0.22))
    elif name.startswith('Jack_3.5mm'):
        rrect(X0 + 2, Y0, X1, Y1, 0.4, BLACK); rrect(X1 - 0.1, cy - 2.3, X1 + 2.0, cy + 2.3, 0.4, (0.18, 0.18, 0.2))
    elif ref in ('J3', 'J4'):
        rrect(X0 + 0.3, Y0 + 0.3, X1 - 0.3, Y1 - 0.3, 0.4, (0.15, 0.42, 0.85))
        for k in (0, 5.0):
            px, py = pad(fp, '1'); circle(px, py + k, 1.6, METAL); label('—', px, py + k, 1.8, (0.3, 0.3, 0.3), angle=45)
    elif name.startswith('RotaryEncoder'):
        ex, ey = pad(fp, 'A')[0] + 7.5, pad(fp, 'A')[1] + 2.5
        rrect(ex - 6.2, ey - 6.7, ex + 6.2, ey + 6.7, 0.6, METAL); circle(ex, ey, 4.2, (0.15, 0.15, 0.17)); circle(ex, ey, 3.0, (0.75, 0.75, 0.78))
        rrect(ex - 3.0, ey - 0.5, ex + 3.0, ey + 0.5, 0.1, (0.5, 0.5, 0.52), grad=False)
    elif name.startswith('Buzzer'):
        bx, by = pad(fp, '1')[0] + 2.5, pad(fp, '1')[1]
        circle(bx, by, 6.1, BLACK); circle(bx, by, 1.0, (0.02, 0.02, 0.02), grad=False)
    elif name.startswith('SW_Push'):
        rrect(cx - 2.55, cy - 2.55, cx + 2.55, cy + 2.55, 0.2, METAL); circle(cx, cy, 1.5, BLACK)
    elif name.startswith('JST_PH'):
        rrect(X0 + 0.5, Y0 + 0.4, X1 - 0.5, Y1 - 0.4, 0.2, (0.93, 0.91, 0.84))
        rrect(X0 + 1.1, Y0 + 1.0, X1 - 1.1, Y1 - 1.6, 0.1, (0.55, 0.53, 0.48), grad=False)
    elif name.startswith('BatteryHolder'):
        rrect(X0, Y0, X1, Y1, 1.2, (0.12, 0.12, 0.13))
        n = 2 if '2xAA' in name else 1
        cell_h = (Y1 - Y0 - 2.0) / n
        for k in range(n):
            ty = Y0 + 1.0 + k * cell_h
            rrect(X0 + 3.5, ty + 0.6, X1 - 3.5, ty + cell_h - 0.6, cell_h / 2 - 0.6, (0.07, 0.07, 0.08), grad=False)
            # springs and contacts
            rrect(X0 + 1.4, ty + cell_h / 2 - 3.5, X0 + 3.2, ty + cell_h / 2 + 3.5, 0.3, METAL)
            rrect(X1 - 3.2, ty + cell_h / 2 - 3.5, X1 - 1.4, ty + cell_h / 2 + 3.5, 0.3, METAL)
        label('AA', (X0 + X1) / 2, (Y0 + Y1) / 2, 4.0, (0.25, 0.25, 0.27))
    else:
        rrect(X0, Y0, X1, Y1, 0.2, (0.5, 0.5, 0.5))

# OLED module on its header, drawn last
m0, n0, m1, n1 = 7.15, 3.7, 34.45, 31.5
rrect(m0, n0, m1, n1, 1.0, (0.10, 0.28, 0.62))
for i in range(4): circle(17.0 + 2.54 * i, 5.0, 0.55, (0.85, 0.7, 0.3))
for hx, hy in ((m0 + 2, n0 + 2), (m1 - 2, n0 + 2), (m0 + 2, n1 - 2), (m1 - 2, n1 - 2)):
    circle(hx, hy, 1.0, (0.85, 0.7, 0.3))
rrect(m0 + 1.0, n0 + 6.5, m1 - 1.0, n1 - 3.5, 0.3, (0.02, 0.02, 0.03), grad=False)
rrect(m0 + 2.4, n0 + 8.0, m1 - 2.4, n1 - 5.0, 0.1, (0.04, 0.05, 0.09), grad=False)
label('0.96" OLED', (m0 + m1) / 2, n0 + 3.6, 1.2, (0.9, 0.9, 0.9))
label('0.30 mA', (m0 + m1) / 2, (n0 + n1) / 2 + 1.0, 2.4, (0.45, 0.85, 1.0))
surf.write_to_png(OUT)
im = Image.open(OUT).convert('RGB').crop((int(x0 - 1.5 * S), int(y0 - 4.5 * S), int(x1 + 3.5 * S), int(y1 + 1.5 * S)))
im.save(OUT)
print('saved', OUT, im.size)
