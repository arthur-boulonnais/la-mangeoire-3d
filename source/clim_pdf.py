# Plan pour l'étude de climatisation — La Mangeoire (A3 paysage, plan à l'échelle 1/50 + données).
# Géométrie : murs du relevé 1/50 (solid.json), bar et arrière-bar d'après les plans Kieffer 26-0880.
import json, math, os, sys
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, white
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

D = os.path.dirname(os.path.abspath(__file__)); out = sys.argv[1]
SOLID = json.load(open(os.path.join(D, 'solid.json')))
RINGS = json.load(open(os.path.join(D, 'ceil_rings.json')))
F = '/usr/share/fonts/truetype/dejavu/'
pdfmetrics.registerFont(TTFont('S', F + 'DejaVuSans.ttf')); pdfmetrics.registerFont(TTFont('SB', F + 'DejaVuSans-Bold.ttf'))
W, H = landscape(A3)
INK = HexColor('#1f1a17'); GREY = HexColor('#8a837c'); LGREY = HexColor('#d8d3cd'); RED = HexColor('#a3202b'); BLUE = HexColor('#2a7ab8')
Z_SALLE = HexColor('#f3ece2'); Z_SERV = HexColor('#e6d6c2'); Z_CUIS = HexColor('#e3e6ea'); Z_WC = HexColor('#e4efe4'); Z_BAR = HexColor('#b99a7a')
fr = lambda v, d=1: f"{v:.{d}f}".replace('.', ',')
c = canvas.Canvas(out, pagesize=(W, H)); c.setTitle('La Mangeoire — plan pour étude climatisation')

def T(x, y, s, size=8, font='S', col=INK, align='l'):
    c.setFont(font, size); c.setFillColor(col); {'l': c.drawString, 'c': c.drawCentredString, 'r': c.drawRightString}[align](x, y, s)

# ---------- géométrie (mètres, repère du plan) ----------
ROOM = [[4.4,10.5],[4.4,5.3],[5.5,5.3],[5.6,5.2],[11.65,5.12],[12.38,4.42],[14.12,4.36],[14.12,4.93],[14.55,4.93],[14.55,4.52],[16.69,4.71],[16.48,7.93],[16.19,8.79],[14.96,10.44],[11.44,10.44],[11.44,10.55],[4.4,10.55]]
KITCHEN = [[3.4,3.45],[5.3,3.3],[5.4,5.3],[4.55,5.32],[4.55,6.92],[3.7,6.92]]   # zone sale (plonge)
PROPRE = [[0.40,7.05],[3.45,7.0],[3.571,6.998],[4.377,6.99],[4.377,10.16],[0.22,10.17]]   # cuisine propre (croquis Plan 02, approximatif)
KWALLS = [[[0.22,10.17],[0.40,7.05],[0.20,7.05],[0.02,10.17]],[[0.20,7.05],[3.45,7.0],[3.45,6.8],[0.20,6.85]],[[0.02,10.17],[4.377,10.158],[4.377,10.56],[0.02,10.57]]]
PLONGE = [[4.4,5.3],[5.33,5.3],[5.33,6.56],[4.4,6.56]]
WC = [[5.39,3.18],[7.39,3.18],[7.39,5.18],[5.39,5.18]]
BAR_INNER = [[5.99,10.14],[5.987,9.614],[5.988,9.356],[6.068,9.101],[6.209,8.841],[6.387,8.577],[6.56,8.309],[6.692,8.036],[6.736,7.76],[6.695,7.527],[6.599,7.386],[6.447,7.322],[6.283,7.315],[6.196,7.344]]
BAR_OUTER = [[6.158,6.598],[6.372,6.605],[6.653,6.64],[6.921,6.725],[7.134,6.84],[7.285,6.994],[7.374,7.186],[7.433,7.47],[7.436,7.751],[7.386,8.028],[7.298,8.256],[7.167,8.481],[7.009,8.677],[6.872,8.879],[6.746,9.095],[6.666,9.309],[6.628,9.519],[6.63,9.848],[6.64,10.14]]
BACKBAR = [[4.578,6.66],[5.178,6.66],[5.178,10.13],[4.578,10.13]]
SINKCTR = [[5.178,9.563],[5.99,9.563],[5.99,10.135],[5.178,10.135]]
ESTRADE = [[5.178,6.60],[5.178,10.13]] + BAR_INNER[::-1] + [[6.158,6.598]]
GLASS = [('V1', [6.627,10.14], [9.694,10.10], 'Façade entrée 2 (porte comprise)'), ('V2', [11.441,10.425], [14.942,10.416], 'Façade banquette'),
         ('V3', [14.942,10.416], [16.167,8.769], 'Façade en biais'), ('V4', [16.216,8.805], [16.48,7.925], 'Entrée 1 (porte vitrée)'),
         ('V5', [16.658,4.733], [16.453,7.923], 'Façade droite'), ('V6', [14.548,4.549], [16.658,4.733], 'Façade banquette B1')]
POTEAU = [[13.871,7.049],[14.334,7.084],[14.277,7.772],[13.82,8.198],[13.492,7.857],[13.824,7.546]]

# ---------- page 1 : plan 1/50 ----------
SC = 20*mm; X0, Y0 = -0.3, 3.0; OX, OY = 14*mm, H-26*mm
Q = lambda x, y: (OX + (x-X0)*SC, OY - (y-Y0)*SC)
def poly(pts, fill=None, stroke=INK, lw=0.5, dash=None, close=True):
    p = c.beginPath(); p.moveTo(*Q(*pts[0]))
    for q in pts[1:]: p.lineTo(*Q(*q))
    if close: p.close()
    c.setLineWidth(lw); c.setStrokeColor(stroke or INK); c.setDash(*(dash or ()))
    if fill is not None: c.setFillColor(fill)
    c.drawPath(p, stroke=1 if stroke else 0, fill=1 if fill is not None else 0); c.setDash()
def area(pts):
    return abs(sum(pts[i][0]*pts[(i+1)%len(pts)][1]-pts[(i+1)%len(pts)][0]*pts[i][1] for i in range(len(pts))))/2

T(14*mm, H-13*mm, 'La Mangeoire — plan pour étude de climatisation', 15, 'SB')
T(14*mm, H-19*mm, "16 rue de Mars, 51100 Reims · vue de dessus à l'échelle 1/50 (imprimer en A3 sans mise à l'échelle) · cotes en mètres", 8.5, 'S', GREY)
c.setStrokeColor(LGREY); c.setLineWidth(0.5); c.line(14*mm, H-22*mm, W-14*mm, H-22*mm)

poly(ROOM, fill=Z_SALLE, stroke=None)
poly(ESTRADE, fill=Z_SERV, stroke=None)
poly(PROPRE, fill=Z_CUIS, stroke=None); poly(KITCHEN, fill=Z_CUIS, stroke=None); poly(PLONGE, fill=Z_CUIS, stroke=None); poly(WC, fill=Z_WC, stroke=None)
# retombée bois du plafond (bande périphérique de 62 cm)
poly(RINGS['0.62'], fill=None, stroke=HexColor('#9c7a52'), lw=0.6, dash=(3, 2))
for s in SOLID + KWALLS: poly(s, fill=HexColor('#5b544e'), stroke=INK, lw=0.3)
poly(POTEAU, fill=HexColor('#5b544e'), stroke=INK, lw=0.3)
poly(BACKBAR, fill=Z_BAR, stroke=INK, lw=0.4); poly(SINKCTR, fill=Z_BAR, stroke=INK, lw=0.4)
poly(BAR_INNER + BAR_OUTER, fill=Z_BAR, stroke=INK, lw=0.5)
for vid, a, b, lab in GLASS:
    c.setStrokeColor(BLUE); c.setLineWidth(3.2); c.line(*Q(*a), *Q(*b))
    mx, my = (a[0]+b[0])/2, (a[1]+b[1])/2; L = math.dist(a, b)
    nx, ny = -(b[1]-a[1])/L, (b[0]-a[0])/L
    cx, cy = 10.9, 7.4
    if (mx-cx)*nx + (my-cy)*ny < 0: nx, ny = -nx, -ny
    off = {'V4': 0.85, 'V5': 0.62, 'V3': 0.55}.get(vid, 0.32)
    x, y = Q(mx+nx*off, my+ny*off); T(x, y-3, f'{vid} · {fr(L,2)} m', 7, 'SB', BLUE, 'c')
# portes
def door(p, label):
    x, y = Q(*p); c.setFillColor(white); c.setStrokeColor(INK); c.setLineWidth(0.5); c.circle(x, y, 2.6*mm, fill=1); T(x, y-2.4, label, 6.5, 'SB', INK, 'c')
door((7.54, 10.35), 'E2'); door((16.6, 8.32), 'E1')
# zones
def zone(x, y, title, lines, size=9):
    X, Y = Q(x, y); T(X, Y, title, size, 'SB', INK, 'c')
    for i, l in enumerate(lines): T(X, Y-4.2*mm*(i+1)+1, l, 7, 'S', INK, 'c')
A_SALLE = 60.35
zone(10.6, 7.0, 'SALLE + BAR', [f'≈ {fr(A_SALLE)} m² · HSP 2,65 m', f'volume ≈ {fr(A_SALLE*2.65,0)} m³', '42 places assises + bar'], 11)
zone(5.65, 8.3, 'service', ['estrade +15 cm', 'HSP 2,50 m'], 7)
A_PROPRE = area(PROPRE)
zone(2.3, 8.75, 'CUISINE', [f'≈ {fr(A_PROPRE)} m² · HSP ≈ 2,65 m', f'volume ≈ {fr(A_PROPRE*2.65,0)} m³', 'hotte + compensation', '(croquis approximatif)'], 10)
zone(4.3, 5.0, 'ZONE SALE', ['plonge · L.V.', '≈ 4,7 m²'], 7.5)
zone(4.87, 6.05, 'dégagement', ['≈ 1,2 m²'], 6)
zone(6.39, 4.3, 'WC', ['≈ 4,0 m²', 'extraction'], 8)
# sources de chaleur
HEAT = [(1, (4.9, 7.17), 'Machine à café 2 groupes'), (2, (4.9, 8.85), 'Vitrine Gamko 3 portes'), (3, (6.05, 9.2), 'Lave-verres'),
        (4, (6.55, 8.35), 'Machine à glaçons'), (5, (4.2, 3.75), 'Lave-vaisselle (zone sale)'), (6, (0.8, 8.6), 'Ligne de cuisson sous hotte')]
for n, (x, y), lab in HEAT:
    X, Y = Q(x, y); c.setFillColor(RED); c.setStrokeColor(white); c.setLineWidth(0.6); c.circle(X, Y, 2.5*mm, fill=1, stroke=1); T(X, Y-2.3, str(n), 7, 'SB', white, 'c')
# cotes générales
def dim(a, b, off, txt):
    (x1, y1), (x2, y2) = Q(*a), Q(*b); c.setStrokeColor(GREY); c.setLineWidth(0.4)
    if abs(y1-y2) < 1: c.line(x1, y1+off, x2, y2+off); [c.line(x, y1+off-1.5*mm, x, y1+off+1.5*mm) for x in (x1, x2)]; T((x1+x2)/2, y1+off+1.2*mm, txt, 7.5, 'S', INK, 'c')
    else:
        c.line(x1+off, y1, x2+off, y2); [c.line(x1+off-1.5*mm, y, x1+off+1.5*mm, y) for y in (y1, y2)]
        c.saveState(); c.translate(x1+off-1.5*mm, (y1+y2)/2); c.rotate(90); T(0, 0, txt, 7.5, 'S', INK, 'c'); c.restoreState()
dim((4.578, 10.9), (16.69, 10.9), 0, '12,11 m (salle : mur de l’arrière-bar → façade droite)')
dim((0.22, 10.9), (4.377, 10.9), 0, '≈ 4,2 m (cuisine)')
dim((17.35, 4.71), (17.35, 10.44), 0, '≈ 5,7 m')
# échelle + nord
sx, sy = Q(0.0, 11.45); c.setStrokeColor(INK); c.setLineWidth(0.6)
for i in range(5):
    c.setFillColor(INK if i % 2 == 0 else white); c.rect(sx+i*SC, sy, SC, 1.6*mm, fill=1)
for i in (0, 1, 5): T(sx+i*SC, sy-3.2*mm, f'{i} m', 6.5, 'S', INK, 'c')
T(sx, sy+3*mm, 'Échelle 1/50 — 1 m = 20 mm', 7, 'SB')
nx, ny = Q(1.0, 4.0); c.setStrokeColor(INK); c.circle(nx, ny, 5*mm); T(nx, ny-1.5, 'N ?', 8, 'SB', RED, 'c'); T(nx, ny-9*mm, 'nord à reporter', 6.5, 'S', RED, 'c')

# ---------- légende et notes (colonne de droite) ----------
LX = 14*mm; ly = Q(0, 12.15)[1]; LY0 = ly
def leg(col, txt, kind='rect'):
    global ly
    if kind == 'rect': c.setFillColor(col); c.setStrokeColor(GREY); c.setLineWidth(0.3); c.rect(LX, ly-1, 7*mm, 3.6*mm, fill=1)
    elif kind == 'line': c.setStrokeColor(col); c.setLineWidth(3); c.line(LX, ly+0.8*mm, LX+7*mm, ly+0.8*mm)
    elif kind == 'dash': c.setStrokeColor(col); c.setLineWidth(0.8); c.setDash(3, 2); c.line(LX, ly+0.8*mm, LX+7*mm, ly+0.8*mm); c.setDash()
    T(LX+9*mm, ly, txt, 7.5); ly -= 6*mm
T(LX, ly+5*mm, 'Légende', 10, 'SB')
leg(Z_SALLE, 'Salle (hauteur sous plafond 2,65 m)'); leg(Z_SERV, 'Zone service sur estrade +15 cm (HSP 2,50 m)')
leg(Z_BAR, 'Bar et arrière-bar (menuiserie Kieffer)'); leg(Z_CUIS, 'Cuisine / plonge'); leg(Z_WC, 'WC')
leg(HexColor('#5b544e'), 'Murs, poteau'); leg(BLUE, 'Vitrages sur rue (V1 à V6)', 'line'); leg(HexColor('#9c7a52'), 'Bord intérieur de la retombée bois du plafond', 'dash')
LX = 120*mm; ly = LY0; T(LX, ly+5*mm, 'Sources de chaleur', 10, 'SB')
for n, _, lab in HEAT:
    c.setFillColor(RED); c.circle(LX+2.5*mm, ly+1.2*mm, 2.2*mm, fill=1, stroke=0); T(LX+2.5*mm, ly-0.6, str(n), 6.5, 'SB', white, 'c'); T(LX+7*mm, ly, lab, 7.5); ly -= 5.5*mm
LX = 205*mm; ly = LY0; T(LX, ly+5*mm, 'Plafond de la salle', 10, 'SB')
for l in ["Plafond à caissons : champ central laqué à 2,65 m.", "Retombée bois de 12 cm (sous-face à 2,53 m)", "sur 62 cm tout autour de la salle, avec 2 gorges", "moulurées et un ruban LED.", "→ passage possible de gaines et de grilles", "   linéaires dans cette bande périphérique.", "Arrière-bar jusqu'à 2,58 m (corniche)."]:
    T(LX, ly, l, 7.3); ly -= 4.3*mm
LX = 300*mm; ly = LY0; T(LX, ly+5*mm, 'Souhaits du client', 10, 'SB', RED)
for l in ["Système le plus discret possible :", "pas de split mural ni de cassette visible", "dans la salle (décor Art déco).", "Grilles linéaires noires ou laiton à étudier.", "Groupe extérieur : emplacement à proposer.", "Chaud + froid (réversible) si possible."]:
    T(LX, ly, l, 7.3); ly -= 4.3*mm

# ---------- page 2 : tableau ----------
c.showPage(); T(14*mm, H-13*mm, 'La Mangeoire — données pour l’étude de climatisation', 15, 'SB'); c.setStrokeColor(LGREY); c.setLineWidth(0.5); c.line(14*mm, H-22*mm, W-14*mm, H-22*mm)
ty = H-32*mm; tx = 14*mm
T(tx, ty, 'Données pour le dimensionnement (indicatives, à vérifier sur place)', 12, 'SB'); ty -= 9*mm
cols = [0, 66, 92, 118, 146, 212]
hdr = ['Zone', 'Surface', 'HSP', 'Volume', 'Occupation / usage', 'Remarques']
for i, h in enumerate(hdr): T(tx+cols[i]*mm, ty, h, 9.5, 'SB')
c.setStrokeColor(LGREY); c.line(tx, ty-2*mm, tx+390*mm, ty-2*mm); ty -= 7.5*mm
ROWS = [('Salle + bar + zone service', f'{fr(A_SALLE)} m²', '2,65 m', f'≈ {fr(A_SALLE*2.65,0)} m³', '42 couverts + bar, 3 à 4 serveurs', "Estrade +15 cm côté service (HSP 2,50 m) ; ~15 m linéaires de vitrages"),
        ('Cuisine (propre)', f'≈ {fr(A_PROPRE)} m²', '≈ 2,65 m', f'≈ {fr(A_PROPRE*2.65,0)} m³', '1 à 2 cuisiniers', 'Ligne de cuisson sous hotte : extraction + compensation d’air ; dimensions d’après un croquis, à relever'),
        ('Zone sale (plonge) + dégagement', '≈ 5,9 m²', '≈ 2,65 m', '≈ 16 m³', 'lave-vaisselle', 'Accès salle par la porte coulissante 800 au bout de l’arrière-bar ; porte vers la cuisine'),
        ('WC', '≈ 4,0 m²', '≈ 2,65 m', '≈ 11 m³', '—', 'Extraction (VMC) — pas de climatisation nécessaire')]
for r in ROWS:
    for i, v in enumerate(r): T(tx+cols[i]*mm, ty, v, 9, 'SB' if i == 0 else 'S')
    ty -= 7*mm
ty -= 2*mm
GL = '  ·  '.join(f'{vid} {fr(math.dist(a,b),2)} m' for vid, a, b, _ in GLASS)
T(tx, ty, f'Vitrages sur rue : {GL}  ·  total ≈ {fr(sum(math.dist(a,b) for _,a,b,_ in GLASS),1)} m linéaires (hauteur vitrée et orientation à relever).', 9); ty -= 6.5*mm
T(tx, ty, 'Équipements du bar dégageant de la chaleur : machine à café 2 groupes, vitrine réfrigérée Gamko 3 portes, machine à glaçons, lave-verres ; éclairage LED (corniches, étagères, appliques) ; cuisine : ligne de cuisson sous hotte.', 9); ty -= 6.5*mm
T(tx, ty, 'Surfaces calculées sur le relevé du local et la maquette 3D ; dimensions du bar d’après les plans Kieffer Menuiserie 26-0880 (indice A). Cuisine dessinée d’après un croquis non coté. Tout est à vérifier sur place avant devis.', 9, 'S', RED)
c.showPage(); c.save(); print('ok', out)
