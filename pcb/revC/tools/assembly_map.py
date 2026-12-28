# Draws the rev C assembly map (through-hole parts, orientation, wire pads) from the routed board.
import math, sys
import cairocffi as cairo
import pcbnew

b = pcbnew.LoadBoard('out/Electrolysis-revC.kicad_pcb')
BW, BH = 184.2, 47.0
VAL = {'R1': '220', 'R2': '220', 'R3': '220', 'R4': '220', 'R17': '220', 'R5': '2k', 'R6': '470k', 'R7': '100k',
       'R8': '33k', 'R9': '15k', 'R10': '1k', 'R11': '10k', 'R12': '1k', 'R13': '10k', 'R14': '470k',
       'R15': '100k', 'R16': '100k'}
JL = {'J1': 'BAT+', 'J2': 'BAT-', 'J3': 'PEDAL C', 'J4': 'PEDAL NO', 'J5': 'RETURN', 'J6': 'PROBE',
      'J7': 'OLED  G  V  SCL  SDA', 'J8': 'ENC  G  A  B  SW  G', 'J9': 'BUZ  -  +'}

parts = []
for fp in b.GetFootprints():
    pads = {p.GetNumber(): (pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y),
                            p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH) for p in fp.Pads()}
    parts.append((fp.GetReference(), pads))

def render(path, x0, x1, S, title):
    M = 6.0
    W = int((x1 - x0 + 2 * M) * S); H = int((BH + 2 * M + 4) * S)
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(surf)
    c.set_source_rgb(1, 1, 1); c.paint()
    c.translate((M - x0) * S, (M + 4) * S); c.scale(S, S)
    c.select_font_face('DejaVu Sans', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)

    def txt(s, x, y, size, rgb=(1, 1, 1), ang=0, anchor='c'):
        c.save(); c.set_font_size(size); c.set_source_rgb(*rgb)
        xb, yb, ew, eh, _, _ = c.text_extents(s)
        c.translate(x, y); c.rotate(math.radians(ang))
        dx = {"c": -ew / 2 - xb, "l": -xb, "r": -ew - xb}[anchor]
        c.move_to(dx, -eh / 2 - yb); c.show_text(s); c.restore()

    def rrect(x, y, w, h, r):
        c.new_sub_path()
        c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
        c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

    # board
    rrect(0, 0, BW, BH, 1.0); c.set_source_rgb(0.10, 0.36, 0.22); c.fill_preserve()
    c.set_source_rgb(0.05, 0.2, 0.12); c.set_line_width(0.3); c.stroke()
    txt(title, x0 + 1, -2.6, 2.2, (0.1, 0.1, 0.1), anchor='l')

    def pad(x, y, square=False, col=(0.85, 0.72, 0.35)):
        c.set_source_rgb(*col)
        if square: c.rectangle(x - 0.85, y - 0.85, 1.7, 1.7)
        else: c.arc(x, y, 0.85, 0, 2 * math.pi)
        c.fill(); c.set_source_rgb(0.15, 0.15, 0.15); c.arc(x, y, 0.4, 0, 2 * math.pi); c.fill()

    # Pico
    P = dict(parts)['Pico']
    xs, xe = P['1'][0] - 1.61, P['20'][0] + 1.35
    rrect(xs, 13.0, xe - xs, 21.0, 1.0); c.set_source_rgb(0.12, 0.45, 0.30); c.fill_preserve()
    c.set_source_rgb(0.9, 0.9, 0.9); c.set_line_width(0.2); c.stroke()
    c.set_source_rgb(0.75, 0.75, 0.78); c.rectangle(xs - 1.2, 20.0, 5.0, 7.0); c.fill()
    txt('USB', xs + 1.3, 23.5, 1.3, (0.2, 0.2, 0.2), ang=90)
    txt('Raspberry Pi Pico H', (xs + xe) / 2 + 2, 21.8, 2.0)
    txt('pin 1 = square pad', (xs + xe) / 2 + 2, 25.0, 1.4, (0.85, 0.95, 0.85))
    for n, (x, y, th) in P.items(): pad(x, y, n == '1')
    txt('1', P['1'][0], P['1'][1] + 1.9, 1.1, (1, 0.9, 0.4))
    txt('40', P['40'][0], P['40'][1] - 1.9, 1.1, (1, 0.9, 0.4)) if '40' in P else None

    for ref, pads in parts:
        th = all(v[2] for v in pads.values())
        if ref == 'Pico': continue
        if not th:   # JLC SMD
            xsa = [v[0] for v in pads.values()]; ysa = [v[1] for v in pads.values()]
            bx0, bx1, by0, by1 = min(xsa) - 0.6, max(xsa) + 0.6, min(ysa) - 0.6, max(ysa) + 0.6
            c.set_source_rgba(0.6, 0.6, 0.6, 0.55); c.rectangle(bx0, by0, bx1 - bx0, by1 - by0); c.fill()
            if ref.startswith('U'):
                txt(ref + ' (JLC)', (bx0 + bx1) / 2, by1 + 1.2 if by1 < 20 else by0 - 1.2, 1.1, (0.8, 0.8, 0.8))
            continue
        if ref.startswith('R'):
            (x1, y1, _), (x2, y2, _) = pads['1'], pads['2']
            c.set_source_rgb(0.75, 0.75, 0.75); c.set_line_width(0.5); c.move_to(x1, y1); c.line_to(x2, y2); c.stroke()
            cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
            vert = abs(x1 - x2) < 0.1
            L = min(6.3, math.hypot(x2 - x1, y2 - y1) - 2.4)
            c.save(); c.translate(cx, cy)
            if vert: c.rotate(math.pi / 2)
            rrect(-L / 2, -1.15, L, 2.3, 0.9); c.set_source_rgb(0.42, 0.62, 0.85); c.fill(); c.restore()
            pad(x1, y1); pad(x2, y2)
            if vert:
                txt(ref, cx, cy, 1.15, (0.05, 0.05, 0.2), ang=-90)
                if ref == 'R16': txt(ref + ' ' + VAL[ref], cx - 2.3, 34.0, 1.0, (1, 1, 1), ang=-90)
                else: txt(ref + ' ' + VAL[ref], cx + 2.3, cy, 1.15, (1, 1, 1), ang=-90)
            else:
                txt(ref + ' ' + VAL[ref], cx, cy, 1.15, (0.05, 0.05, 0.2))
        elif ref.startswith('D'):
            (ax, ay, _), (kx, ky, _) = pads['A'], pads['K']
            c.set_source_rgb(0.75, 0.75, 0.75); c.set_line_width(0.5); c.move_to(ax, ay); c.line_to(kx, ky); c.stroke()
            cx = (ax + kx) / 2; s = 1 if kx > ax else -1
            c.set_source_rgb(0.12, 0.12, 0.12); rrect(cx - 2.6, ay - 1.35, 5.2, 2.7, 0.5); c.fill()
            c.set_source_rgb(0.8, 0.8, 0.8); c.rectangle(cx + s * 1.6 - 0.45, ay - 1.35, 0.9, 2.7); c.fill()
            pad(ax, ay); pad(kx, ky, True)
            txt(ref, cx - s * 0.6, ay, 1.15, (1, 1, 1))
            (txt('K', kx + 1.7, ky, 1.1, (1, 0.9, 0.4), anchor='l') if ky > 31 else txt('K', kx, ky - 1.8, 1.1, (1, 0.9, 0.4)))
        elif ref.startswith('C'):
            (px, py, _), (mx, my, _) = pads['+'], pads['-']
            cx = (px + mx) / 2
            c.set_source_rgb(0.15, 0.22, 0.55); c.arc(cx, py, 2.5, 0, 2 * math.pi); c.fill()
            c.save(); c.arc(cx, py, 2.5, 0, 2 * math.pi); c.clip()
            c.set_source_rgb(0.75, 0.78, 0.85); c.rectangle(cx - 2.6 if mx < px else cx + 1.3, py - 3, 1.3, 6); c.fill(); c.restore()
            txt('-', cx - 1.95 if mx < px else cx + 1.95, py, 1.6, (0.1, 0.1, 0.3))
            pad(px, py, True); pad(mx, my)
            txt('+', px, py - 1.9, 1.5, (1, 0.9, 0.4))
            txt(ref, cx, py + 3.4, 1.2, (1, 1, 1))
        elif ref == 'Q1':
            xsq = [pads[k][0] for k in 'DGS']; y = pads['D'][1]
            c.set_source_rgb(0.12, 0.12, 0.12)
            xm = (xsq[0] + xsq[2]) / 2
            c.move_to(xm + 2.7, y + 1.0); c.arc_negative(xm, y + 1.0, 2.7, 0, math.pi); c.close_path(); c.fill()
            c.set_source_rgb(1, 1, 1); c.set_line_width(0.25); c.move_to(xm - 3.0, y + 1.15); c.line_to(xm + 3.0, y + 1.15); c.stroke()
            for k in 'DGS': pad(pads[k][0], pads[k][1])
            for k in 'DGS': txt(k, pads[k][0], y - 1.5, 0.9, (1, 0.9, 0.4))
            txt('Q1', xsq[0] - 4.6, y, 1.3, (1, 1, 1))
            txt('flat', xsq[0] - 4.6, y + 1.5, 0.9, (1, 1, 1))
        elif ref.startswith('J'):
            ks = sorted(pads, key=int)
            if ref == 'J9':      # buzzer soldered here: its body sits just below the pads
                c.set_source_rgba(0.12, 0.12, 0.12, 0.92); c.arc(50.5, 40.6, 6.1, 0, 2 * math.pi); c.fill()
                c.set_source_rgb(0.35, 0.35, 0.35); c.arc(50.5, 40.6, 1.2, 0, 2 * math.pi); c.fill()
                for k in ks: pad(pads[k][0], pads[k][1], k == '1')
                txt('BUZZER', 50.5, 41.0 + 2.9, 1.15, (1, 1, 1))
                txt('leads bent to J9', 50.5, 45.3, 0.85, (0.85, 0.85, 0.85))
                continue
            for k in ks: pad(pads[k][0], pads[k][1], k == '1', (0.98, 0.55, 0.2))
            xsj = [pads[k][0] for k in ks]; y = pads[ks[0]][1]
            lab = JL[ref]
            if ref in ('J7',): txt(lab, (min(xsj) + max(xsj)) / 2, y + 2.0, 1.2, (1, 0.75, 0.45))
            elif ref in ('J8', 'J9'): txt(lab, (min(xsj) + max(xsj)) / 2, y + 2.0, 1.15, (1, 0.75, 0.45))
            elif ref == 'J1': txt(lab, pads['1'][0] + 1.4, y + 0.2, 1.15, (1, 0.75, 0.45), anchor='l')
            elif ref == 'J6': txt(lab, pads['1'][0] - 1.0, y + 4.2, 1.0, (1, 0.75, 0.45))
            elif ref == 'J2': txt(lab, pads['1'][0] + 1.4, y, 1.15, (1, 0.75, 0.45), anchor='l')
            elif ref == 'J4': txt(lab, pads['1'][0] + 1.4, y - 0.1, 1.05, (1, 0.75, 0.45), anchor='l')
            elif ref == 'J5': txt(lab, pads['1'][0] + 1.4, y, 1.15, (1, 0.75, 0.45), anchor='l')
            else: txt(lab, pads['1'][0], y + 2.3, 1.15, (1, 0.75, 0.45))
    # :3
    txt(':3', 172.6, 23.5, 16, (0.95, 0.95, 0.85))
    txt('grey = fitted by JLC   orange = wire pads   square pad = K / + / pin 1', x0 + 1, BH + 2.6, 1.6,
        (0.2, 0.2, 0.2), anchor='l')
    surf.write_to_png(path)

O = 'out/'
render(O + 'Assembly map full board.png', 0, BW, 14, 'Rev C assembly map - top side')
render(O + 'Assembly map left half.png', 0, 96, 22, 'Rev C assembly map - left half (Pico, booster)')
render(O + 'Assembly map right half.png', 92, BW, 22, 'Rev C assembly map - right half (output, current loop)')
