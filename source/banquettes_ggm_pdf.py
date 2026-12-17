# Calepinage des banquettes (modules ≤ 2000 mm) + détail de l'angle C1/C2 — La Mangeoire
import json, math, os, sys
from reportlab.lib.utils import ImageReader
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, white
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

D = os.path.dirname(os.path.abspath(__file__)); out = sys.argv[1]
SOLID = json.load(open(os.path.join(D, 'solid.json')))
F = '/usr/share/fonts/truetype/dejavu/'
pdfmetrics.registerFont(TTFont('S', F + 'DejaVuSans.ttf')); pdfmetrics.registerFont(TTFont('SB', F + 'DejaVuSans-Bold.ttf'))
W, H = landscape(A4)
INK = HexColor('#1f1a17'); GREY = HexColor('#8a837c'); LGREY = HexColor('#d8d3cd'); BLUE = HexColor('#1d4e89'); RED = HexColor('#a3202b')
SEAT = HexColor('#5f5b57'); SEAT2 = HexColor('#8a8580'); CORN = HexColor('#b5414c')
fr = lambda v, d=0: f"{v:,.{d}f}"
c = canvas.Canvas(out, pagesize=(W, H)); c.setTitle('La Mangeoire restaurant — order: banquettes, chairs, tables (offer 523005630526-1)'); page = [0]
def T(x, y, s, size=8, font='S', col=INK, align='l'):
    c.setFont(font, size); c.setFillColor(col); {'l': c.drawString, 'c': c.drawCentredString, 'r': c.drawRightString}[align](x, y, s)
def header(title, sub):
    page[0] += 1
    T(12*mm, H-13*mm, 'La Mangeoire restaurant — ' + title, 14, 'SB'); T(12*mm, H-18.5*mm, sub, 8, 'S', GREY)
    T(W-12*mm, H-13*mm, f'Offer 523005630526-1 · corrections for GGM · page {page[0]}/3', 8, 'S', GREY, 'r')
    c.setStrokeColor(LGREY); c.setLineWidth(0.5); c.line(12*mm, H-21*mm, W-12*mm, H-21*mm)
    T(12*mm, 7*mm, "All dimensions in mm, measured on the architect's floor plan (scale 1:50). Banquette depth taken as 600 mm: please replace with your standard depth. Final lengths will be confirmed by an on-site survey before production.", 6.5, 'S', RED)

DEPTH = 0.60
CORNER = (14.942, 10.416); U2 = (0.59669, -0.80224); N2 = (-0.80224, -0.59669)
ANG = math.degrees(math.acos(-U2[0]))                        # 126,6°
SHORT = DEPTH / math.tan(math.radians(ANG/2))                # raccourcissement de l'avant
LEG = 0.35                                                    # dos de l'élément d'angle, de chaque côté
SCREEN_S = 1.840 - 0.025                                      # paroi du sas (demi-épaisseur déduite)
add = lambda p, v, k=1: (p[0] + v[0]*k, p[1] + v[1]*k)

# runs: (name, back start, unit dir, inward normal, back length, number of modules, places)
RUNS = [
 ('A1', (7.92, 5.3625), (0.99990, -0.01408), (0.01408, 0.99990), 4.00, 2, 5),
 ('D1', (8.12, 10.106), (0.99996, -0.00867), (0.0, -1.0), 3.20, 2, 5),
 ('B1', (14.548, 4.549), (0.99622, 0.08693), (-0.08693, 0.99622), 2.00, 1, 3),
 ('C1', (11.83, 10.42), (1.0, -0.0013), (0.0, -1.0), CORNER[0] - LEG - 11.83, 2, 3),
 ('C2', add(CORNER, U2, LEG), U2, N2, SCREEN_S - LEG, 1, 1),
]
MODS = []
for name, a, u, n, Lr, k, pl in RUNS:
    for i in range(k):
        s0, s1 = Lr*i/k, Lr*(i+1)/k
        b0 = add(a, u, s0); b1 = add(a, u, s1)
        MODS.append((f'{name}-{i+1}' if k > 1 else name, [b0, b1, add(b1, n, DEPTH), add(b0, n, DEPTH)], round((s1-s0)*1000/5)*5, name))
# corner wedge (back 350 + 350 along each wall, square ends)
c1end = add(CORNER, (-1, 0), LEG); c2start = add(CORNER, U2, LEG)
bis = (-(1 + -U2[0]) , 0)  # not used
mitre_front = (CORNER[0] - SHORT, CORNER[1] - DEPTH)
WEDGE = [c1end, CORNER, c2start, add(c2start, N2, DEPTH), mitre_front, (c1end[0], c1end[1] - DEPTH)]

# ---------------- page 0 : order summary with photos ----------------
R_ = os.path.join(D, 'refs')
def img(name, x, y, w, h):
    ir = ImageReader(os.path.join(R_, name + '.jpg')); iw, ih = ir.getSize(); s_ = min(w/iw, h/ih)
    c.setFillColor(white); c.rect(x, y, w, h, fill=1, stroke=0); c.drawImage(ir, x + (w-iw*s_)/2, y + (h-ih*s_)/2, iw*s_, ih*s_)
header('Order summary', "Corrected order for offer 523005630526-1 · please send us the corrected offer")
colw = (W - 24*mm - 2*8*mm) / 3; top = H - 28*mm; ih_ = 72*mm
BLOCKS = [
 ('banquette', '1. Banquettes', '14,125 mm in total · 9 pieces', [
   'A1 · 4,000 mm = 2 × 2,000 mm', 'D1 · 3,200 mm = 2 × 1,600 mm', 'B1 · 2,000 mm = 1 × 2,000 mm', 'C1 · 2,760 mm = 2 × 1,380 mm',
   'C2 · EXACTLY 1,465 mm = 1 × 1,465 mm', 'Corner unit · 350 + 350 mm (page 3)', '',
   'Aged anthracite leather (same as chairs)', 'Vertical channel tufting, dark wood base', 'Brass nailheads on top of the backrest', 'Modules joined with your connectors']),
 ('chaise', '2. Chairs', '26 pieces', [
   'Bentwood bistro armchair', 'Seat: aged anthracite leather,', '  the same leather as the banquettes', 'Brass nailheads on top of the backrest']),
 ('table', '3. Tables', '20 tops · 8 bases', [
   '12 square tops 60 × 60 cm (top only, no base)', '7 complete square tables 60 × 60 cm', '1 complete round table Ø 90 cm', '  (complete = top + black cast-iron bistro base)', '', 'Plain glossy black glass, NO marble effect', 'Gold / brass rim all around', 'Bistro style, height about 75 cm', 'Details: attached table sheet']),
]
for k, (ph, title, qty, lines) in enumerate(BLOCKS):
    x = 12*mm + k*(colw + 8*mm)
    img(ph, x, top - ih_, colw, ih_)
    if ph == 'table': img('showroom-1', x + colw - 30*mm, top - ih_ + 2*mm, 28*mm, 36*mm)
    y = top - ih_ - 9*mm
    T(x, y, title, 13, 'SB'); y -= 6.5*mm
    T(x, y, qty, 10, 'SB', RED); y -= 7*mm
    for ln in lines:
        if ln: T(x + (3*mm if ln.startswith('  ') else 0), y, ('• ' if not ln.startswith('  ') else '') + ln.strip(), 7.6)
        y -= 4.4*mm
c.setFillColor(HexColor('#f4efe8')); c.rect(12*mm, 14*mm, W - 24*mm, 12*mm, fill=1, stroke=0)
T(16*mm, 21.5*mm, 'Please send us the corrected offer with these quantities and dimensions, the lead time and the delivery cost,', 8.5, 'SB')
T(16*mm, 17*mm, 'without German VAT (intra-community supply). Pages 2 and 3: banquette modules and corner detail (126.6°).', 8.5, 'S')
c.showPage()

# ---------------- page 1 ----------------
header('Banquettes: modules of max. 2,000 mm', "Each banquette is split into equal modules of 2,000 mm maximum, joined with your connectors · floor plan at 1:100")
SC = 10*mm; X0, Y0 = 4.4, 4.0; OX, OY = 150*mm, H-30*mm
Q = lambda x, y: (OX + (x-X0)*SC, OY - (y-Y0)*SC)
def poly(pts, fill=None, stroke=INK, lw=0.4):
    p = c.beginPath(); p.moveTo(*Q(*pts[0]))
    for q in pts[1:]: p.lineTo(*Q(*q))
    p.close(); c.setLineWidth(lw)
    if stroke: c.setStrokeColor(stroke)
    if fill is not None: c.setFillColor(fill)
    c.drawPath(p, stroke=1 if stroke else 0, fill=1 if fill is not None else 0)
c.saveState(); cl = c.beginPath(); x0, y0 = Q(4.4, 11.0); x1, y1 = Q(17.2, 4.0); cl.rect(x0, y0, x1-x0, y1-y0); c.clipPath(cl, stroke=0, fill=0)
for s in SOLID: poly(s, fill=HexColor('#cfc9c2'), stroke=GREY, lw=0.25)
for (a, b) in [((6.627,10.14),(9.694,10.10)), ((11.441,10.425),(14.942,10.416)), ((14.942,10.416),(16.167,8.769)), ((16.658,4.733),(16.453,7.923)), ((14.548,4.549),(16.658,4.733))]:
    c.setStrokeColor(HexColor('#5aa0c8')); c.setLineWidth(1.2); c.line(*Q(*a), *Q(*b))
c.setStrokeColor(INK); c.setLineWidth(1.2); c.line(*Q(16.04, 8.94), *Q(15.24, 8.37))
for k, (nm, pts, L, run) in enumerate(MODS): poly(pts, fill=SEAT if k % 2 == 0 else SEAT2, stroke=white, lw=0.6)
poly(WEDGE, fill=CORN, stroke=white, lw=0.6)
c.restoreState()
for nm, pts, L, run in MODS:
    cx = sum(p[0] for p in pts)/4; cy = sum(p[1] for p in pts)/4; x, y = Q(cx, cy)
    T(x, y - 1*mm, nm, 5.6, 'SB', white, 'c')
T(*Q(14.4, 9.35), 'corner', 6, 'SB', CORN, 'c'); T(*Q(15.95, 8.45), 'entrance screen', 6, 'S', GREY, 'c'); T(*Q(13.2, 4.95), 'piano', 6, 'S', GREY, 'c')
T(*Q(5.2, 4.6), 'kitchen', 6, 'S', GREY); T(*Q(6.0, 8.3), 'bar', 6, 'S', GREY)
# table
cols = [12*mm, 30*mm, 58*mm, 92*mm]
y = H-30*mm
for x, t in zip(cols, ['Banquette', 'Length', 'Modules', 'Seats']): T(x, y, t, 7.5, 'SB', GREY)
y -= 2*mm; c.setStrokeColor(LGREY); c.line(12*mm, y, 138*mm, y)
tot_mod = 0; tot_conn = 0; tot_len = 0
for name, a, u, n, Lr, k, pl in RUNS:
    Lmm = round(Lr*1000/5)*5; mlen = round(Lr*1000/k/5)*5; tot_len += Lmm; tot_mod += k; tot_conn += k-1
    y -= 7*mm; T(cols[0], y, name, 9, 'SB'); T(cols[1], y, fr(Lmm) + ' mm', 8.5, 'SB', BLUE)
    T(cols[2], y, (f'{k} × {fr(mlen)} mm' if k > 1 else f'1 × {fr(mlen)} mm'), 8.5); T(cols[3], y, str(pl), 8.5)
y -= 7*mm; T(cols[0], y, 'Corner', 9, 'SB', CORN); T(cols[1], y, '350 + 350 mm', 8.5, 'SB', BLUE); T(cols[2], y, '1 corner unit', 8.5); T(cols[3], y, '—', 8.5)
tot_mod += 1; tot_conn += 2
y -= 3*mm; c.line(12*mm, y, 138*mm, y)
y -= 7*mm; T(cols[0], y, 'Total', 9, 'SB'); T(cols[1], y, fr(tot_len + 700) + ' mm', 8.5, 'SB', BLUE); T(cols[2], y, f'{tot_mod} pieces', 8.5, 'SB'); T(cols[3], y, '17', 8.5, 'SB')
y -= 6*mm; T(cols[0], y, f'Connectors: {tot_conn} joints (one in the middle of A1, D1 and C1; two at the corner unit, C1 side and C2 side).', 7.5)
y -= 12*mm
T(12*mm, y, 'Specification (same for all banquettes)', 8.5, 'SB'); y -= 5.5*mm
for s in ["Upholstery: aged anthracite leather, the same leather as the 26 chairs.",
          "Vertical channel tufting on the backrest and the seat; dark wood base, set back.",
          "Decorative brass nailheads along the top of the backrest.",
          "Seat height, backrest height and depth: please use your standard and tell us the values."]:
    T(14*mm, y, '• ' + s, 7.3); y -= 4.6*mm
y -= 5*mm
T(12*mm, y, 'Corrections to your offer 523005630526-1', 8.5, 'SB', RED); y -= 5.5*mm
for s in ["A1 4,000 mm (2 × 2,000) and D1 3,200 mm (2 × 1,600): OK, as in your offer.",
          "C2 must be EXACTLY 1,465 mm (one module): it stops against the entrance screen, 1,600 mm does not fit.",
          "C1 2,760 mm (2 × 1,380). Corner unit 350 + 350 mm for a 126.6° angle, not 90° (page 3)."]:
    T(14*mm, y, s, 7.3); y -= 4.6*mm
y -= 5*mm
T(12*mm, y, 'Rest of the order', 8.5, 'SB'); y -= 5.5*mm
for s in ["26 bentwood bistro armchairs, seat in the same anthracite leather, nailheads on top of the backrest.",
          "Tables: 12 square tops 60 × 60 cm (top only) + 7 complete square tables 60 × 60 cm + 1 complete round table Ø 90 cm.",
          "All tops: plain glossy black glass (no marble effect), gold / brass rim all around."]:
    T(14*mm, y, '• ' + s, 7.3); y -= 4.6*mm
c.showPage()

# ---------------- page 2 : angle ----------------
header('Corner between C1 and C2', "Top view · scale 1:20 · the two shop windows meet at " + fr(ANG, 1).replace(',', '.') + "° (not 90°)")
K = 50*mm  # 1/20
cx0, cy0 = 112*mm, 62*mm
def L2(p):  # local view: corner at origin, C1 wall running left
    return (cx0 + (p[0]-CORNER[0])*K, cy0 - (p[1]-CORNER[1])*K)
def lpoly(pts, fill=None, stroke=INK, lw=0.7, dash=None):
    p = c.beginPath(); p.moveTo(*L2(pts[0]))
    for q in pts[1:]: p.lineTo(*L2(q))
    p.close(); c.setLineWidth(lw); c.setStrokeColor(stroke)
    if dash: c.setDash(*dash)
    if fill is not None: c.setFillColor(fill)
    c.drawPath(p, stroke=1, fill=1 if fill is not None else 0); c.setDash()
# walls (glass façades) as thick lines
c.setStrokeColor(HexColor('#5aa0c8')); c.setLineWidth(4)
c.line(*L2(add(CORNER, (-1, 0), 1.6)), *L2(CORNER)); c.line(*L2(CORNER), *L2(add(CORNER, U2, 1.95)))
T(*L2(add(add(CORNER, (-1, 0), 1.3), (0, 1), 0.12)), 'shop window (C1)', 7, 'S', HexColor('#3c7fa8'), 'c')
# C1 last module (partial), wedge, C2 module
c1a = add(c1end, (-1, 0), 1.2)
lpoly([c1a, c1end, (c1end[0], c1end[1]-DEPTH), (c1a[0], c1a[1]-DEPTH)], fill=SEAT2, stroke=INK)
lpoly(WEDGE, fill=HexColor('#e7b9be'), stroke=CORN, lw=1.2)
c2e = add(CORNER, U2, SCREEN_S)
lpoly([c2start, c2e, add(c2e, N2, DEPTH), add(c2start, N2, DEPTH)], fill=SEAT2, stroke=INK)
# sas screen
scr0 = add(CORNER, U2, 1.84); c.setStrokeColor(INK); c.setLineWidth(3); c.line(*L2(scr0), *L2(add(scr0, N2, 0.95)))
T(*L2(add(add(scr0, N2, 0.98), U2, 0.03)), 'entrance screen', 7, 'SB', INK)
# connectors
for p, q in [(c1end, (c1end[0], c1end[1]-DEPTH)), (c2start, add(c2start, N2, DEPTH))]:
    c.setStrokeColor(RED); c.setLineWidth(1.6); c.setDash(3, 2); c.line(*L2(p), *L2(q)); c.setDash()
T(*L2(add(add(c1end, (0, -1), DEPTH + 0.06), (-1, 0), 0.3)), 'connector', 6.5, 'S', RED, 'c'); T(*L2(add(add(c2start, N2, DEPTH + 0.12), U2, 0.3)), 'connector', 6.5, 'S', RED)
T(*L2(add(add(c1end, (-1, 0), 0.6), (0, -1), 0.3)), 'C1 (module 2)', 7, 'SB', white, 'c')
cc2 = add(add(CORNER, U2, (LEG + SCREEN_S)/2), N2, DEPTH/2); T(*L2(cc2), 'C2', 8, 'SB', white, 'c')
wc_ = (sum(p[0] for p in WEDGE)/len(WEDGE), sum(p[1] for p in WEDGE)/len(WEDGE)); T(*L2(wc_), 'CORNER', 7, 'SB', CORN, 'c')
# dimensions
def dim(a, b, text, off, col=BLUE, size=7):
    dx, dy = b[0]-a[0], b[1]-a[1]; l = math.hypot(dx, dy); n = (-dy/l*off, dx/l*off)
    A = L2(add(a, n)); B = L2(add(b, n)); c.setStrokeColor(col); c.setLineWidth(0.5); c.line(*A, *B)
    for P in (a, b): c.setDash(1, 1); c.line(*L2(P), *L2(add(P, n, 1.15))); c.setDash()
    m = ((A[0]+B[0])/2, (A[1]+B[1])/2); ang = math.degrees(math.atan2(B[1]-A[1], B[0]-A[0]))
    if ang > 90: ang -= 180
    if ang < -90: ang += 180
    c.saveState(); c.translate(*m); c.rotate(ang); c.setFont('SB', size); tw = c.stringWidth(text, 'SB', size)
    c.setFillColor(white); c.rect(-tw/2-1*mm, -1*mm, tw+2*mm, size*0.4*mm+3*mm, stroke=0, fill=1); c.setFillColor(col); c.drawCentredString(0, 0, text); c.restoreState()
dim(c1end, CORNER, '350', 0.10)
dim(CORNER, c2start, '350', 0.10)
dim(c2start, c2e, fr(round((SCREEN_S - LEG)*1000/5)*5) + ' (C2)', 0.10)
dim((c1end[0], c1end[1]-DEPTH), c1end, '600', 0.12)
dim(add(c2start, N2, DEPTH), c2start, '600', -0.12)
dim(CORNER, add(CORNER, U2, 1.84), '1840 (corner → entrance screen)', 0.32, GREY, 6.5)
# angle arc
c.setStrokeColor(INK); c.setLineWidth(0.6)
r = 0.25*K; X, Y = L2(CORNER)
a1 = 180; a2 = math.degrees(math.atan2(-U2[1], U2[0]))
c.arc(X - r, Y - r, X + r, Y + r, startAng=a2, extent=180 - a2)
T(X + 0.33*K*math.cos(math.radians(150)), Y + 0.33*K*math.sin(math.radians(150)), fr(ANG, 1).replace(',', '.') + '°', 9, 'SB', INK, 'c')
# notes
x0 = 196*mm; y = H - 34*mm
T(x0, y, 'Corner unit (pink)', 9, 'SB', CORN); y -= 6*mm
for s in ["Wedge-shaped unit that sits in the corner of the two windows.",
          "Back: 350 mm along C1 + 350 mm along C2 (700 mm in total).",
          "Depth: 600 mm. Both ends are cut square to the wall",
          "(90°), so they join C1 and C2 with your connectors.",
          "Front: the two front edges meet at 63.3° (half of 126.6°)",
          "and form a narrow point of about " + str(round(2*(LEG - SHORT)*1000)) + " mm.",
          "Same leather, same channel tufting and nailheads."]:
    T(x0, y, s, 7.3); y -= 4.4*mm
y -= 4*mm; T(x0, y, 'If you cannot make the corner unit', 8.5, 'SB'); y -= 5.5*mm
for s in ["Cut C1 and C2 with a 63.3° mitre and join them directly",
          "with a connector, without a corner unit:",
          "C1 = 3,110 mm at the back (" + str(round(3110 - SHORT*1000)) + " mm at the front),",
          "C2 = 1,815 mm at the back (" + str(round(1815 - SHORT*1000)) + " mm at the front)."]:
    T(x0, y, s, 7.3); y -= 4.4*mm
y -= 4*mm; T(x0, y, 'If your banquette depth is not 600 mm', 8.5, 'SB', RED); y -= 5.5*mm
for s in ["The front is shorter than the back by depth × 0.503",
          "(" + str(round(SHORT*1000)) + " mm for a 600 mm depth). The back lengths do not change."]:
    T(x0, y, s, 7.3); y -= 4.4*mm
c.showPage(); c.save()
print('ok', round(ANG, 2), round(SHORT, 3), [(m[0], m[2]) for m in MODS])
