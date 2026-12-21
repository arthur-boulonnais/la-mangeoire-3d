# Demande de devis tables (français) pour fournisseurs de tables bistrot — La Mangeoire
# usage : python3 tables_fournisseur_pdf.py sortie.pdf   (images : ../rendus/table-*.png, table-reference.jpg)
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
c = canvas.Canvas(out, pagesize=(W, H)); c.setTitle('Restaurant La Mangeoire — demande de devis tables bistrot')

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
T(12*mm, H-13*mm, 'Restaurant La Mangeoire (Reims) — Demande de devis : tables bistrot', 14, 'SB')
T(12*mm, H-18.5*mm, '20 plateaux noir brillant uni à cerclage laiton : 12 plateaux seuls, 7 tables carrées complètes, 1 table ronde complète. Usage restaurant intérieur.', 8, 'S', RED)
T(W-12*mm, H-13*mm, 'Page 1/2', 8, 'S', GREY, 'r')
c.setStrokeColor(LGREY); c.setLineWidth(0.5); c.line(12*mm, H-21*mm, W-12*mm, H-21*mm)

# ---- visuals
top = H - 25*mm; vh = 82*mm
img(os.path.join(ROOT, 'rendus', 'table-60x60.png'), 12*mm, top - vh, 82*mm, vh)
img(os.path.join(ROOT, 'rendus', 'table-ronde-90.png'), 96*mm, top - vh, 92*mm, vh)
img(os.path.join(D, 'table-reference.jpg'), 196*mm, top - vh + 8*mm, 88*mm, vh - 8*mm)
T(53*mm, top - vh - 1*mm, 'Table carrée 60 × 60 cm', 9.5, 'SB', INK, 'c')
T(142*mm, top - vh - 1*mm, 'Table ronde Ø 90 cm', 9.5, 'SB', INK, 'c')
T(240*mm, top - vh - 1*mm, 'Référence de style (finition et cerclage)', 9.5, 'SB', INK, 'c')
T(240*mm, top - vh - 5*mm, 'Noir brillant uni, PAS d’effet marbre', 7.5, 'S', RED, 'c')

# ---- dimension drawings (scale 1:20 -> 1 cm = 0.5 mm)
s = 0.5*mm  # per cm
by = 30*mm                      # baseline (floor) of side views
# square: top view
x0 = 16*mm; y0 = by + 4*mm; L = 60*s
c.setFillColor(black); c.setStrokeColor(GOLD); c.setLineWidth(1.6); c.rect(x0, y0, L, L, fill=1, stroke=1)
arrow_dim(x0, y0 + L + 3*mm, x0 + L, y0 + L + 3*mm, '600 mm')
arrow_dim(x0 - 3*mm, y0, x0 - 3*mm, y0 + L, '600 mm', vertical=True)
T(x0 + L/2, y0 - 5*mm, 'vue de dessus', 7, 'S', GREY, 'c')
# square: side view
x1 = x0 + L + 12*mm; ht = 75*s
c.setFillColor(INK); c.setStrokeColor(INK); c.setLineWidth(0.4)
c.rect(x1 + L/2 - 1.2*mm, by, 2.4*mm, ht - 1.5*mm, fill=1, stroke=0)
c.rect(x1 + L/2 - 9*mm, by, 18*mm, 1.6*mm, fill=1, stroke=0)
c.setFillColor(black); c.rect(x1, by + ht - 1.5*mm, L, 1.5*mm, fill=1, stroke=0)
c.setStrokeColor(GOLD); c.setLineWidth(1.2); c.line(x1, by + ht - 1.5*mm, x1, by + ht); c.line(x1 + L, by + ht - 1.5*mm, x1 + L, by + ht)
c.setStrokeColor(LGREY); c.setLineWidth(0.5); c.line(x1 - 4*mm, by, x1 + L + 4*mm, by)
arrow_dim(x1 + L + 5*mm, by, x1 + L + 5*mm, by + ht, '≈ 750 mm', vertical=True)
T(x1 + L/2, by - 5*mm, 'vue de côté', 7, 'S', GREY, 'c')
# round: top view
cx = 120*mm; r = 45*s; cy = y0 + r
c.setFillColor(black); c.setStrokeColor(GOLD); c.setLineWidth(1.6); c.circle(cx, cy, r, fill=1, stroke=1)
arrow_dim(cx - r, cy + r + 3*mm, cx + r, cy + r + 3*mm, 'Ø 900 mm')
T(cx, y0 - 5*mm, 'vue de dessus', 7, 'S', GREY, 'c')
# round: side view
x2 = cx + r + 12*mm; D2 = 90*s
c.setFillColor(INK); c.rect(x2 + D2/2 - 1.4*mm, by, 2.8*mm, ht - 1.5*mm, fill=1, stroke=0)
c.rect(x2 + D2/2 - 12*mm, by, 24*mm, 1.6*mm, fill=1, stroke=0)
c.setFillColor(black); c.rect(x2, by + ht - 1.5*mm, D2, 1.5*mm, fill=1, stroke=0)
c.setStrokeColor(GOLD); c.setLineWidth(1.2); c.line(x2, by + ht - 1.5*mm, x2, by + ht); c.line(x2 + D2, by + ht - 1.5*mm, x2 + D2, by + ht)
c.setStrokeColor(LGREY); c.setLineWidth(0.5); c.line(x2 - 4*mm, by, x2 + D2 + 4*mm, by)
arrow_dim(x2 + D2 + 5*mm, by, x2 + D2 + 5*mm, by + ht, '≈ 750 mm', vertical=True)
T(x2 + D2/2, by - 5*mm, 'vue de côté', 7, 'S', GREY, 'c')
T(16*mm, 17*mm, 'Dessins à l’échelle 1:20 (impression A4). Hauteur de table : hauteur repas standard, environ 750 mm.', 6.5, 'S', GREY)

# ---- quantities box
bx = 206*mm; bw = W - 12*mm - bx; byb = 14*mm; bh = 72*mm
c.setFillColor(BG); c.roundRect(bx, byb, bw, bh, 2*mm, fill=1, stroke=0)
yy = byb + bh - 8*mm
T(bx + 5*mm, yy, 'Quantités à chiffrer', 11, 'SB'); yy -= 9*mm
rows = [('12 ×', 'PLATEAU carré 60 × 60 cm, seul', 'sans pied : nous avons déjà 12 pieds'),
        ('7 ×', 'TABLE carrée 60 × 60 cm, complète', 'plateau + pied bistrot fonte noire'),
        ('1 ×', 'TABLE ronde Ø 90 cm, complète', 'plateau + pied bistrot fonte noire pour Ø 90')]
for q, a, b in rows:
    T(bx + 5*mm, yy, q, 10, 'SB', RED); T(bx + 16.5*mm, yy, a, 8.6, 'SB'); T(bx + 16.5*mm, yy - 4.2*mm, b, 7.5, 'S', GREY); yy -= 11.5*mm
c.setStrokeColor(LGREY); c.line(bx + 5*mm, yy + 5*mm, bx + bw - 5*mm, yy + 5*mm)
T(bx + 5*mm, yy, 'Total : 20 plateaux (19 carrés + 1 rond), 8 pieds', 7.2, 'SB'); yy -= 7*mm
for t in ['• Surface : noir brillant uni (verre, émail ou stratifié)', '• Bord : cerclage laiton / doré sur tout le pourtour', '• Style bistrot, usage restaurant intensif']:
    T(bx + 5*mm, yy, t, 7.8); yy -= 4.6*mm
c.showPage()
# ---- page 2 : détail de la demande
T(12*mm, H-13*mm, 'Restaurant La Mangeoire (Reims) — Détail de la demande', 14, 'SB')
T(W-12*mm, H-13*mm, 'Page 2/2', 8, 'S', GREY, 'r')
c.setStrokeColor(LGREY); c.setLineWidth(0.5); c.line(12*mm, H-21*mm, W-12*mm, H-21*mm)
cols = [12*mm, 30*mm, 92*mm, 140*mm]; y = H - 32*mm
for x, t in zip(cols, ['Qté', 'Article', 'Dimensions', 'Détail']): T(x, y, t, 8, 'SB', GREY)
y -= 2.5*mm; c.line(12*mm, y, W-12*mm, y)
L = [('12', 'Plateau carré seul', '60 × 60 cm', 'Sans pied : se fixe sur nos 12 pieds bistrot existants (voir « Pieds »).'),
     ('7', 'Table carrée complète', '60 × 60 cm, H ≈ 75 cm', 'Plateau + pied bistrot en fonte noire, colonne centrale.'),
     ('1', 'Table ronde complète', 'Ø 90 cm, H ≈ 75 cm', 'Plateau + pied bistrot en fonte noire, stable pour un plateau de Ø 90 cm.')]
for q, a, d_, e in L:
    y -= 8*mm; T(cols[0], y, q, 11, 'SB', RED); T(cols[1], y, a, 9.5, 'SB'); T(cols[2], y, d_, 9.5, 'S'); T(cols[3], y, e, 8.3, 'S')
y -= 4*mm; c.line(12*mm, y, W-12*mm, y)
y -= 7*mm; T(cols[1], y, 'Total : 20 plateaux (19 carrés 60 × 60 cm + 1 rond Ø 90 cm) et 8 pieds', 9.5, 'SB')
def block(title, lines, y, x=12*mm):
    T(x, y, title, 10, 'SB'); y -= 6*mm
    for ln in lines: T(x + 2*mm, y, ('• ' if not ln.startswith('  ') else '   ') + ln.strip(), 8.4); y -= 5*mm
    return y - 4*mm
y -= 12*mm
yl = block('Finition (identique pour les 20 plateaux)', [
    'Surface : noir brillant UNI, sans veinage ni effet marbre.',
    'Matière : verre noir de préférence, sinon émail ou stratifié noir brillant.',
    'Bord : cerclage laiton (ou finition dorée) sur tout le pourtour.',
    'Plateaux carrés à bords droits : ils sont accolés par 2 ou 3',
    '  (tables de 4 et de 6), les cerclages doivent s’aligner.',
    'Usage restaurant intérieur, intensif (chaleur, rayures, nettoyage).'], y)
yr = block('Pieds', [
    'Style bistrot parisien en fonte noire, comme sur la photo.',
    'Hauteur finie des tables : environ 75 cm.',
    '12 plateaux seuls : fixation adaptée à nos 12 pieds existants',
    '  (photo et cotes de la platine envoyées sur demande).'], y, 150*mm)
y = min(yl, yr)
y = block('Merci de nous indiquer', [
    'le prix unitaire et total HT (tarif professionnel), par article ;',
    'la matière exacte proposée pour le plateau et le cerclage, avec photo ou échantillon ;',
    'le délai de fabrication et de livraison : nous ouvrons bientôt, le délai est décisif ;',
    'les frais de livraison jusqu’à Reims (51100).'], y)
c.setFillColor(BG); c.roundRect(12*mm, 12*mm, W-24*mm, 16*mm, 2*mm, fill=1, stroke=0)
T(17*mm, 22*mm, 'SAS La Mangeoire · Café-Restaurant La Mangeoire · 16 rue de Mars, 51100 Reims', 9, 'SB')
T(17*mm, 16.5*mm, 'Contact : Léopold Boulonnais · 06 51 78 27 78 · leopoldboulonnais@me.com', 8.5, 'S')
c.showPage(); c.save(); print('ok', out)
