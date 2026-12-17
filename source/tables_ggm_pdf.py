# Fiche tables pour GGM (anglais) : visuel, cotes et quantités corrigées — La Mangeoire
# usage : python3 tables_ggm_pdf.py sortie.pdf   (images : ../rendus/table-*.png, table-reference.jpg)
import os, sys
from reportlab.lib.utils import ImageReader
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, white, black
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

D = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(D); out = sys.argv[1]
F = '/usr/share/fonts/truetype/dejavu/'
pdfmetrics.registerFont(TTFont('S', F + 'DejaVuSans.ttf')); pdfmetrics.registerFont(TTFont('SB', F + 'DejaVuSans-Bold.ttf'))
W, H = landscape(A4)
INK = HexColor('#1f1a17'); GREY = HexColor('#8a837c'); LGREY = HexColor('#d8d3cd'); RED = HexColor('#a3202b')
GOLD = HexColor('#c39a45'); BG = HexColor('#f3efe9')
c = canvas.Canvas(out, pagesize=(W, H)); c.setTitle('La Mangeoire restaurant — tables (corrected quantities)')

def T(x, y, s, size=8, font='S', col=INK, align='l'):
    c.setFont(font, size); c.setFillColor(col); {'l': c.drawString, 'c': c.drawCentredString, 'r': c.drawRightString}[align](x, y, s)
def img(path, x, y, w, h):
    im = ImageReader(path); iw, ih = im.getSize(); k = min(w/iw, h/ih)
    c.drawImage(im, x + (w - iw*k)/2, y + (h - ih*k)/2, iw*k, ih*k)
def arrow_dim(x1, y1, x2, y2, label, off=0, vertical=False):
    c.setStrokeColor(INK); c.setLineWidth(0.6); c.line(x1, y1, x2, y2)
    for (px, py) in ((x1, y1), (x2, y2)):
        if vertical: c.line(px - 1.6*mm, py, px + 1.6*mm, py)
        else: c.line(px, py - 1.6*mm, px, py + 1.6*mm)
    if vertical:
        c.saveState(); c.translate(x1 - 2.2*mm, (y1 + y2)/2); c.rotate(90); T(0, 0, label, 8, 'SB', INK, 'c'); c.restoreState()
    else: T((x1 + x2)/2, y1 + 2*mm + off, label, 8, 'SB', INK, 'c')

# ---- header
T(12*mm, H-13*mm, 'La Mangeoire restaurant — Tables (corrected order)', 14, 'SB')
T(12*mm, H-18.5*mm, 'Replaces position 6 of offer 523005630526-1 (STONE sintered stone tops 80 × 80, black marble × 20), which is not what we need.', 8, 'S', RED)
T(W-12*mm, H-13*mm, 'Quotation request for GGM', 8, 'S', GREY, 'r')
c.setStrokeColor(LGREY); c.setLineWidth(0.5); c.line(12*mm, H-21*mm, W-12*mm, H-21*mm)

# ---- visuals
top = H - 25*mm; vh = 82*mm
img(os.path.join(ROOT, 'rendus', 'table-60x60.png'), 12*mm, top - vh, 82*mm, vh)
img(os.path.join(ROOT, 'rendus', 'table-ronde-90.png'), 96*mm, top - vh, 92*mm, vh)
img(os.path.join(D, 'table-reference.jpg'), 196*mm, top - vh + 8*mm, 88*mm, vh - 8*mm)
T(53*mm, top - vh - 1*mm, 'Square table 60 × 60 cm', 9.5, 'SB', INK, 'c')
T(142*mm, top - vh - 1*mm, 'Round table Ø 90 cm', 9.5, 'SB', INK, 'c')
T(240*mm, top - vh - 1*mm, 'Style reference (finish and edge)', 9.5, 'SB', INK, 'c')
T(240*mm, top - vh - 5*mm, 'Plain glossy black top, NOT marble', 7.5, 'S', RED, 'c')

# ---- dimension drawings (scale 1:20 -> 1 cm = 0.5 mm)
s = 0.5*mm  # per cm
by = 30*mm                      # baseline (floor) of side views
# square: top view
x0 = 16*mm; y0 = by + 4*mm; L = 60*s
c.setFillColor(black); c.setStrokeColor(GOLD); c.setLineWidth(1.6); c.rect(x0, y0, L, L, fill=1, stroke=1)
arrow_dim(x0, y0 + L + 3*mm, x0 + L, y0 + L + 3*mm, '600 mm')
arrow_dim(x0 - 3*mm, y0, x0 - 3*mm, y0 + L, '600 mm', vertical=True)
T(x0 + L/2, y0 - 5*mm, 'top view', 7, 'S', GREY, 'c')
# square: side view
x1 = x0 + L + 12*mm; ht = 75*s
c.setFillColor(INK); c.setStrokeColor(INK); c.setLineWidth(0.4)
c.rect(x1 + L/2 - 1.2*mm, by, 2.4*mm, ht - 1.5*mm, fill=1, stroke=0)
c.rect(x1 + L/2 - 9*mm, by, 18*mm, 1.6*mm, fill=1, stroke=0)
c.setFillColor(black); c.rect(x1, by + ht - 1.5*mm, L, 1.5*mm, fill=1, stroke=0)
c.setStrokeColor(GOLD); c.setLineWidth(1.2); c.line(x1, by + ht - 1.5*mm, x1, by + ht); c.line(x1 + L, by + ht - 1.5*mm, x1 + L, by + ht)
c.setStrokeColor(LGREY); c.setLineWidth(0.5); c.line(x1 - 4*mm, by, x1 + L + 4*mm, by)
arrow_dim(x1 + L + 5*mm, by, x1 + L + 5*mm, by + ht, '≈ 750 mm', vertical=True)
T(x1 + L/2, by - 5*mm, 'side view', 7, 'S', GREY, 'c')
# round: top view
cx = 120*mm; r = 45*s; cy = y0 + r
c.setFillColor(black); c.setStrokeColor(GOLD); c.setLineWidth(1.6); c.circle(cx, cy, r, fill=1, stroke=1)
arrow_dim(cx - r, cy + r + 3*mm, cx + r, cy + r + 3*mm, 'Ø 900 mm')
T(cx, y0 - 5*mm, 'top view', 7, 'S', GREY, 'c')
# round: side view
x2 = cx + r + 12*mm; D2 = 90*s
c.setFillColor(INK); c.rect(x2 + D2/2 - 1.4*mm, by, 2.8*mm, ht - 1.5*mm, fill=1, stroke=0)
c.rect(x2 + D2/2 - 12*mm, by, 24*mm, 1.6*mm, fill=1, stroke=0)
c.setFillColor(black); c.rect(x2, by + ht - 1.5*mm, D2, 1.5*mm, fill=1, stroke=0)
c.setStrokeColor(GOLD); c.setLineWidth(1.2); c.line(x2, by + ht - 1.5*mm, x2, by + ht); c.line(x2 + D2, by + ht - 1.5*mm, x2 + D2, by + ht)
c.setStrokeColor(LGREY); c.setLineWidth(0.5); c.line(x2 - 4*mm, by, x2 + D2 + 4*mm, by)
arrow_dim(x2 + D2 + 5*mm, by, x2 + D2 + 5*mm, by + ht, '≈ 750 mm', vertical=True)
T(x2 + D2/2, by - 5*mm, 'side view', 7, 'S', GREY, 'c')
T(16*mm, 17*mm, 'Drawings at scale 1:20 (on A4 print). Table height: your standard dining height (about 750 mm), please confirm.', 6.5, 'S', GREY)

# ---- quantities box
bx = 206*mm; bw = W - 12*mm - bx; byb = 14*mm; bh = 72*mm
c.setFillColor(BG); c.roundRect(bx, byb, bw, bh, 2*mm, fill=1, stroke=0)
yy = byb + bh - 8*mm
T(bx + 5*mm, yy, 'Quantities to quote', 11, 'SB'); yy -= 9*mm
rows = [('12 ×', 'Square table TOP 60 × 60 cm', 'top only, no base (we already have 12 bases)'),
        ('7 ×', 'Complete square table 60 × 60 cm', 'top + black cast-iron bistro base'),
        ('1 ×', 'Complete round table Ø 90 cm', 'top + black cast-iron bistro base for Ø 90')]
for q, a, b in rows:
    T(bx + 5*mm, yy, q, 10, 'SB', RED); T(bx + 15*mm, yy, a, 9, 'SB'); T(bx + 15*mm, yy - 4.2*mm, b, 7.5, 'S', GREY); yy -= 11.5*mm
c.setStrokeColor(LGREY); c.line(bx + 5*mm, yy + 5*mm, bx + bw - 5*mm, yy + 5*mm)
T(bx + 5*mm, yy, 'Total: 20 tops (19 square + 1 round), 8 bases', 7.8, 'SB'); yy -= 7*mm
for t in ['• Surface: plain glossy black glass (no marble effect)', '• Edge: gold / brass rim all around, as on the photo', '• Bistro style, for restaurant use']:
    T(bx + 5*mm, yy, t, 7.8); yy -= 4.6*mm
c.showPage(); c.save(); print('ok', out)
