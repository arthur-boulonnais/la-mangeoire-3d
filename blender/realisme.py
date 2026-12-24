"""
La Mangeoire - passage « photo » de la scène importée de la maquette web.

Appelé par render_blender.py (sauf avec --simple). Remplace les objets trop schématiques
(chaises, nappes, couverts, verres, fleurs), refait les matières en procédural,
allume les bougies et règle l'appareil photo (profondeur de champ, halo, grain).
Aucune cote d'implantation n'est modifiée : tables, banquettes, bar et murs restent en place.
"""
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, Matrix, noise

ICI = os.path.dirname(os.path.abspath(__file__))
REFS = os.path.join(ICI, "..", "source", "refs")
TAU = 2 * math.pi
rnd = random.Random(7)

# Températures de couleur (après balance des blancs de l'appareil photo)
LAMPE = (1.0, 0.69, 0.45)
LED = (1.0, 0.66, 0.36)
BOUGIE = (1.0, 0.50, 0.17)


# ================================================================ outils nœuds
def nom(mat):
    return mat.name.split(".")[0] if mat else ""


def bsdf(mat):
    if mat and mat.use_nodes:
        for n in mat.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                return n
    return None


def entree(node, *noms):
    """Première entrée existante (les noms changent entre Blender 3 et 4)."""
    for n in noms:
        if n in node.inputs:
            return node.inputs[n]
    return None


ALIAS = {
    "coat": ("Coat Weight", "Clearcoat"), "coat_rough": ("Coat Roughness", "Clearcoat Roughness"),
    "sheen": ("Sheen Weight", "Sheen"), "trans": ("Transmission Weight", "Transmission"),
    "sss": ("Subsurface Weight", "Subsurface"), "spec": ("Specular IOR Level", "Specular"),
    "emit_col": ("Emission Color", "Emission"), "emit": ("Emission Strength",),
    "col": ("Base Color",), "rough": ("Roughness",), "metal": ("Metallic",), "ior": ("IOR",),
    "normal": ("Normal",), "aniso": ("Anisotropic",),
}


class G:
    """Petit assistant pour écrire des graphes de nœuds."""

    def __init__(self, mat):
        self.nt = mat.node_tree
        self.b = bsdf(mat)

    def n(self, typ, ins=None, **props):
        node = self.nt.nodes.new(typ)
        for k, v in props.items():
            setattr(node, k, v)
        for k, v in (ins or {}).items():
            self.relie(node.inputs[k], v)
        return node

    def relie(self, inp, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, inp)
        else:
            if inp.type == "RGBA" and len(v) == 3:
                v = (*v, 1)
            inp.default_value = v

    def set(self, **kw):
        for k, v in kw.items():
            i = entree(self.b, *ALIAS[k])
            if i is None:
                continue
            for l in list(i.links):
                self.nt.links.remove(l)
            self.relie(i, v)

    def lien(self, k):
        i = entree(self.b, *ALIAS[k])
        return i.links[0].from_socket if i and i.is_linked else None

    def math(self, op, a, b=0.0, clamp=False):
        return self.n("ShaderNodeMath", {0: a, 1: b}, operation=op, use_clamp=clamp).outputs[0]

    def vmath(self, op, a, b):
        return self.n("ShaderNodeVectorMath", {0: a, 1: b}, operation=op).outputs[0]

    def monde(self):
        return self.n("ShaderNodeNewGeometry").outputs["Position"]

    def objet(self):
        return self.n("ShaderNodeTexCoord").outputs["Object"]

    def uv(self):
        return self.n("ShaderNodeTexCoord").outputs["UV"]

    def hasard(self):
        return self.n("ShaderNodeObjectInfo").outputs["Random"]

    def bruit(self, vec, scale, detail=4.0, rough=0.55, dist=0.0):
        return self.n("ShaderNodeTexNoise", {"Vector": vec, "Scale": scale, "Detail": detail,
                                             "Roughness": rough, "Distortion": dist}).outputs["Fac"]

    def plage(self, v, a, b, c, d):
        return self.n("ShaderNodeMapRange", {"Value": v, "From Min": a, "From Max": b,
                                             "To Min": c, "To Max": d}).outputs[0]

    def rampe(self, v, stops):
        r = self.n("ShaderNodeValToRGB", {0: v})
        e = r.color_ramp.elements
        while len(e) < len(stops):
            e.new(0.5)
        for el, (p, c) in zip(e, stops):
            el.position, el.color = p, (*c, 1)
        return r.outputs[0]

    def mix(self, fac, a, b, mode="MIX"):
        return self.n("ShaderNodeMixRGB", {0: fac, 1: a, 2: b}, blend_type=mode).outputs[0]

    def relief(self, *couches, base=None):
        """couches : (hauteur, force, distance en mètres)"""
        nrm = base
        for h, force, dist in couches:
            ins = {"Height": h, "Strength": force, "Distance": dist}
            if nrm is not None:
                ins["Normal"] = nrm
            nrm = self.n("ShaderNodeBump", ins).outputs[0]
        return nrm

    def etirer(self, vec, sx, sy, sz):
        return self.vmath("MULTIPLY", vec, (sx, sy, sz))


def usure(g, rough, var, scale=9.0):
    """Rugosité irrégulière : traces de chiffon, doigts, poussière."""
    p = g.monde()
    v = g.math("ADD", g.math("MULTIPLY", g.bruit(p, scale, 5, 0.65, 0.6), 0.65),
               g.math("MULTIPLY", g.bruit(p, scale * 9, 3), 0.35))
    g.set(rough=g.plage(v, 0.15, 0.85, max(0.01, rough - var * 0.5), rough + var))


# ================================================================ matières
def bois(mat, sombre, clair, axe=2, rough=0.38, coat=0.12, uv=False, pores=0.10):
    """Fil du bois étiré le long de la pièce, pores fins, vernis satiné."""
    g = G(mat)
    v = g.uv() if uv else g.objet()
    dec = g.math("MULTIPLY", g.hasard(), 37.0)
    v = g.vmath("ADD", v, g.n("ShaderNodeCombineXYZ", {0: dec, 1: dec, 2: dec}).outputs[0])
    if uv:
        large, fin = (1.6, 22, 1), (7, 420, 1)
    else:
        large, fin = [16.0] * 3, [330.0] * 3
        large[axe], fin[axe] = 1.1, 6.0
    veine = g.bruit(g.etirer(v, *large), 1.0, 5, 0.6, 1.4)
    fil = g.bruit(g.etirer(v, *fin), 1.0, 3, 0.6)
    t = g.math("ADD", g.math("MULTIPLY", veine, 0.62), g.math("MULTIPLY", fil, 0.38))
    col = g.rampe(t, [(0.36, sombre), (0.52, [(a + b) / 2 for a, b in zip(sombre, clair)]), (0.66, clair)])
    ton = g.plage(g.hasard(), 0, 1, 0.82, 1.12)
    col = g.mix(1.0, col, g.n("ShaderNodeCombineXYZ", {0: ton, 1: ton, 2: ton}).outputs[0], "MULTIPLY")
    g.set(col=col, metal=0.0, coat=coat, coat_rough=0.22,
          rough=g.plage(fil, 0.3, 0.7, rough + 0.1, rough - 0.04),
          normal=g.relief((fil, pores, 0.0006)))


def cuir(mat):
    """Cuir Vintage 101 Anthracite, à partir de la photo de l'échantillon."""
    g = G(mat)
    im = tuile_cuir()
    p = g.monde()
    if im:
        t = g.n("ShaderNodeTexImage", {"Vector": g.etirer(p, 1.7, 1.7, 1.7)}, projection="BOX", projection_blend=0.25)
        t.image = im
        photo = t.outputs[0]
    else:
        photo = g.rampe(g.bruit(p, 7, 8, 0.65), [(0.3, (0.05, 0.05, 0.047)), (0.7, (0.13, 0.13, 0.12))])
    gris = g.n("ShaderNodeRGBToBW", {0: photo}).outputs[0]
    col = g.mix(1.0, photo, (0.150, 0.137, 0.134), "MULTIPLY")
    grain = g.n("ShaderNodeTexVoronoi", {"Vector": p, "Scale": 480.0}, feature="F1").outputs["Distance"]
    plis = g.bruit(p, 13, 4, 0.55, 1.2)
    creux = g.bruit(g.vmath("ADD", p, (3.1, 1.7, 0.4)), 4.5, 2, 0.5)
    g.set(col=col, rough=g.plage(gris, 0.05, 0.30, 0.40, 0.60), spec=0.5, coat=0.06, coat_rough=0.35, sheen=0.0,
          normal=g.relief((creux, 0.55, 0.030), (plis, 0.35, 0.010), (gris, 0.35, 0.0025), (grain, 0.28, 0.0006)))


def tuile_cuir():
    """Découpe la photo du cuir, retire l'ombrage de la prise de vue et la rend raccordable (miroir)."""
    f = os.path.join(REFS, "cuir-vintage-101-anthracite.jpg")
    if not os.path.exists(f):
        return None
    src = bpy.data.images.load(f)
    w, h = src.size
    a = np.empty(w * h * 4, "f")
    src.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)[int(h * 0.06):int(h * 0.62), int(w * 0.24):int(w * 0.92), :3]
    # moyenne locale (grands blocs interpolés) pour enlever le dégradé de lumière
    k = 6
    H, W = a.shape[0] // k * k, a.shape[1] // k * k
    a = a[:H, :W]
    blocs = a.reshape(k, H // k, k, W // k, 3).mean((1, 3))
    yi, xi = np.linspace(0, k - 1, H), np.linspace(0, k - 1, W)
    y0, x0 = np.minimum(yi.astype(int), k - 2), np.minimum(xi.astype(int), k - 2)
    fy, fx = (yi - y0)[:, None, None], (xi - x0)[None, :, None]
    bas = (blocs[y0][:, x0] * (1 - fy) + blocs[y0 + 1][:, x0] * fy) * (1 - fx) + \
          (blocs[y0][:, x0 + 1] * (1 - fy) + blocs[y0 + 1][:, x0 + 1] * fy) * fx
    a = np.clip(a - 0.75 * (bas - a.mean((0, 1))), 0, 1)
    a = np.vstack([a, a[::-1]])
    a = np.hstack([a, a[:, ::-1]])
    out = bpy.data.images.new("cuir_vintage_101", a.shape[1], a.shape[0])
    out.pixels.foreach_set(np.dstack([a, np.ones(a.shape[:2])]).astype("f").ravel())
    out.pack()
    bpy.data.images.remove(src)
    return out


def nappe_mat(mat):
    g = G(mat)
    o, p = g.objet(), g.monde()
    s = g.n("ShaderNodeSeparateXYZ", {0: o})
    # plis de repassage en croix
    croix = None
    for axe in (0, 1):
        d = g.math("ABSOLUTE", s.outputs[axe])
        c = g.plage(d, 0.0, 0.006, 1.0, 0.0)
        croix = c if croix is None else g.math("MAXIMUM", croix, c)
    froisse = g.bruit(p, 6.5, 4, 0.5, 0.8)
    trame = g.math("MULTIPLY",
                   g.math("SINE", g.math("MULTIPLY", s.outputs[0], 5200.0)),
                   g.math("SINE", g.math("MULTIPLY", s.outputs[1], 5200.0)))
    g.set(col=g.mix(g.bruit(p, 3, 3), (0.70, 0.675, 0.63), (0.79, 0.77, 0.73)), rough=0.88, sheen=0.25, spec=0.25,
          normal=g.relief((froisse, 0.30, 0.012), (croix, 0.45, 0.0014), (trame, 0.10, 0.0003)))


def velours(mat, col):
    """Velours : bords clairs, poil couché par endroits."""
    g = G(mat)
    p = g.monde()
    poil = g.bruit(p, 5, 4, 0.6, 1.5)
    lw = g.n("ShaderNodeLayerWeight", {0: 0.35}).outputs["Facing"]
    base = g.mix(poil, [c * 0.62 for c in col], [min(1, c * 1.25) for c in col])
    base = g.mix(g.math("MULTIPLY", lw, 0.45), base, [min(1, c * 2.2 + 0.015) for c in col])
    g.set(col=base, rough=0.82, sheen=0.7, spec=0.2, normal=g.relief((g.bruit(p, 900, 2), 0.18, 0.0008)))


def velours_mural(mat):
    """Panneaux muraux : garde l'image, le relief et l'échelle du site (Arte Kanso « Anicca »), ajoute le poil."""
    g = G(mat)
    photo, rel = g.lien("col"), g.lien("normal")
    if photo is None:
        return velours(mat, (.095, .007, .010))
    p = g.monde()
    ton = g.plage(g.bruit(p, 5, 4, 0.6, 1.5), 0.3, 0.7, 0.82, 1.10)
    col = g.mix(1.0, photo, g.n("ShaderNodeCombineXYZ", {0: ton, 1: ton, 2: ton}).outputs[0], "MULTIPLY")
    gris = g.n("ShaderNodeRGBToBW", {0: photo}).outputs[0]
    h = g.plage(gris, 0.022, 0.050, 0.0, 1.0)          # nervures claires, rainures sombres
    col = g.mix(g.plage(h, 0.0, 0.7, 0.70, 0.0), col, (0.018, 0.001, 0.003))
    g.set(col=col, rough=0.80, sheen=0.35, spec=0.2,
          normal=g.relief((h, 0.9, 0.006), (g.bruit(p, 900, 2), 0.18, 0.0008), base=rel))


def moquette(mat):
    """Le motif d'origine, avec des bords de taches « peignés » par les fibres et du poil en relief."""
    g = G(mat)
    tex = next((n for n in g.nt.nodes if n.type == "TEX_IMAGE" and entree(g.b, "Base Color").is_linked
                and entree(g.b, "Base Color").links[0].from_node == n), None)
    p = g.monde()
    fibre = g.n("ShaderNodeTexNoise", {"Vector": p, "Scale": 420.0, "Detail": 2.0})
    touffe = g.n("ShaderNodeTexVoronoi", {"Vector": p, "Scale": 260.0}).outputs["Distance"]
    if tex:
        src = tex.inputs[0].links[0].from_socket if tex.inputs[0].is_linked else g.uv()
        dec = g.vmath("MULTIPLY", g.vmath("SUBTRACT", fibre.outputs["Color"], (0.5, 0.5, 0.5)), (0.005, 0.005, 0))
        g.nt.links.new(g.vmath("ADD", src, dec), tex.inputs[0])
        passage = g.plage(g.bruit(p, 1.3, 4, 0.6), 0.3, 0.7, 0.72, 1.02)
        ombre = g.math("MULTIPLY", passage, g.plage(touffe, 0.0, 0.6, 1.12, 0.62))
        g.set(col=g.mix(1.0, tex.outputs[0], g.n("ShaderNodeCombineXYZ", {0: ombre, 1: ombre, 2: ombre}).outputs[0],
                        "MULTIPLY"))
    g.set(rough=1.0, sheen=0.35, spec=0.1,
          normal=g.relief((g.bruit(p, 9, 3), 0.25, 0.01), (touffe, 0.8, 0.004), (fibre.outputs["Fac"], 0.5, 0.002)))


def peinture(mat, k=1.0, rough=0.55):
    """Peinture satinée : léger grain de rouleau, teinte et brillance pas tout à fait uniformes."""
    g = G(mat)
    c = tuple(entree(g.b, "Base Color").default_value)[:3]
    p = g.monde()
    col = g.mix(g.bruit(p, 1.8, 5, 0.6), [x * 0.85 * k for x in c], [x * 1.15 * k for x in c])
    g.set(col=col, normal=g.relief((g.bruit(p, 2.2, 2), 0.12, 0.02), (g.bruit(p, 260, 3), 0.10, 0.0012)))
    usure(g, rough, 0.16, 4)


def metal(mat, col, rough, var=0.06, brosse=None):
    g = G(mat)
    p = g.monde()
    g.set(col=g.mix(g.bruit(p, 14, 5, 0.65), [c * 0.93 for c in col], col), metal=1.0)
    usure(g, rough, var, 5)
    if brosse is not None:
        k = [900.0] * 3
        k[brosse] = 4.0
        g.set(normal=g.relief((g.bruit(g.etirer(g.objet(), *k), 1, 2), 0.05, 0.0002)), aniso=0.4)
    else:
        g.set(normal=g.relief((g.bruit(p, 38, 3), 0.05, 0.002)))


def pierre(mat):
    g = G(mat)
    g.set(coat=0.5, coat_rough=0.03, spec=0.5, normal=g.relief((g.bruit(g.monde(), 7, 2), 0.02, 0.004)))
    usure(g, 0.06, 0.06, 7)


def verre(mat, col=(1, 1, 1), rough=0.0):
    """Verre dont l'ombre laisse passer la lumière (sinon les ombres sont noires sans caustiques)."""
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    v = nt.nodes.new("ShaderNodeBsdfGlass")
    v.inputs["Color"].default_value = (*col, 1)
    v.inputs["Roughness"].default_value = rough
    v.inputs["IOR"].default_value = 1.5
    t = nt.nodes.new("ShaderNodeBsdfTransparent")
    t.inputs[0].default_value = (*[0.25 + 0.67 * c for c in col], 1)
    lp = nt.nodes.new("ShaderNodeLightPath")
    mx = nt.nodes.new("ShaderNodeMath")
    mx.operation = "MAXIMUM"
    m = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs[0])
    nt.links.new(lp.outputs["Is Diffuse Ray"], mx.inputs[1])
    nt.links.new(mx.outputs[0], m.inputs[0])
    nt.links.new(v.outputs[0], m.inputs[1])
    nt.links.new(t.outputs[0], m.inputs[2])
    nt.links.new(m.outputs[0], out.inputs[0])


def nouvelle(nom_, **kw):
    m = bpy.data.materials.new(nom_)
    m.use_nodes = True
    G(m).set(**kw)
    return m


def opale(mat, force):
    """Verre opalin éclairé de l'intérieur : plus lumineux près des ampoules, bords plus doux."""
    g = G(mat)
    z = g.n("ShaderNodeSeparateXYZ", {0: g.n("ShaderNodeTexCoord").outputs["Generated"]}).outputs[2]
    cloche = g.math("SUBTRACT", 1.0, g.math("POWER", g.math("ABSOLUTE", g.math("SUBTRACT", g.math("MULTIPLY", z, 2.0), 1.0)), 2.0))
    face = g.n("ShaderNodeLayerWeight", {0: 0.4}).outputs["Facing"]
    e = g.math("MULTIPLY", g.plage(cloche, 0, 1, 0.45, 1.0), g.plage(face, 0, 1, 1.0, 0.5))
    e = g.math("MULTIPLY", e, g.plage(g.bruit(g.monde(), 11, 3), 0.3, 0.7, 0.88, 1.08))
    g.set(col=(0.85, 0.80, 0.72), rough=0.25, coat=0.3, coat_rough=0.08,
          emit_col=(1.0, 0.70, 0.42), emit=g.math("MULTIPLY", e, force))


# ================================================================ outils maillage
def maillage(nom_, parts, mats):
    """parts : liste de (verts, faces, uvs par face ou None, index matière)"""
    V, F, U, M = [], [], [], []
    for vs, fs, uvs, mi in parts:
        k = len(V)
        V += [tuple(v) for v in vs]
        for i, f in enumerate(fs):
            F.append([a + k for a in f])
            U += uvs[i] if uvs else [(0, 0)] * len(f)
            M.append(mi)
    me = bpy.data.meshes.new(nom_)
    me.from_pydata(V, [], F)
    uvl = me.uv_layers.new(name="UVMap")
    uvl.data.foreach_set("uv", [c for uv in U for c in uv])
    me.polygons.foreach_set("material_index", M)
    me.polygons.foreach_set("use_smooth", [True] * len(F))
    for m in mats:
        me.materials.append(m)
    bm = bmesh.new()
    bm.from_mesh(me)
    # souder les pôles des objets tournés, sinon l'orientation des normales (donc le verre) est fausse
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=3e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if not any(e.is_boundary for e in bm.edges) and bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        print("normales retournées :", nom_)
    bm.to_mesh(me)
    bm.free()
    me.update()
    return me


def anneaux(rings, uvs, ferme_debut=True, ferme_fin=True, mi=0):
    """Relie des anneaux de n points ; UV en mètres."""
    n = len(rings[0])
    vs = [p for r in rings for p in r]
    fs, uv = [], []
    for i in range(len(rings) - 1):
        for j in range(n):
            k = (j + 1) % n
            fs.append((i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j))
            u0, u1 = uvs[i], uvs[i + 1]
            uv.append([u0[j], u0[j + 1], u1[j + 1], u1[j]])
    for ok, i in ((ferme_debut, 0), (ferme_fin, len(rings) - 1)):
        if ok:
            fs.append(tuple(i * n + j for j in range(n)))
            uv.append([(rings[i][j][0], rings[i][j][1]) for j in range(n)])
    return vs, fs, uv, mi


def courbe(pts, pas=10):
    """Catmull-Rom."""
    P = [Vector(p) for p in pts]
    P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for k in range(pas):
            t = k / pas
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-2]]


def tube(pts, a, b=None, ref=(0, 0, 1), n=16, expo=2.0, pas=10, mi=0):
    """Pièce de bois : section a (côté) × b (selon ref) le long d'une courbe. a, b : nombre ou (début, milieu, fin)."""
    C = courbe(pts, pas)
    b = a if b is None else b
    f = lambda v, t: v if not isinstance(v, tuple) else np.interp(t, [0, 0.5, 1], v)
    ref = Vector(ref)
    rings, uvs, L, dv = [], [], 0.0, rnd.random() * 9
    for i, c in enumerate(C):
        T = (C[min(i + 1, len(C) - 1)] - C[max(i - 1, 0)]).normalized()
        S = T.cross(ref).normalized()
        W = S.cross(T)
        t = i / (len(C) - 1)
        A, B = f(a, t), f(b, t)
        if i:
            L += (c - C[i - 1]).length
        ring, uv = [], []
        for j in range(n + 1):
            th = TAU * j / n
            cs, sn = math.cos(th), math.sin(th)
            x = math.copysign(abs(cs) ** (2 / expo), cs) * A
            y = math.copysign(abs(sn) ** (2 / expo), sn) * B
            if j < n:
                ring.append(c + S * x + W * y)
            uv.append((L + dv, dv + (x + y) * 0.7))
        rings.append(ring)
        uvs.append(uv)
    # bouts arrondis
    for bout, i, s in ((0, 0, -1), (1, len(C) - 1, 1)):
        T = (C[1] - C[0] if not bout else C[-1] - C[-2]).normalized() * s
        r = min(f(a, bout), f(b, bout)) * 0.45
        cap = [C[i] + (p - C[i]) * 0.72 + T * r for p in rings[0 if not bout else -1]]
        if bout:
            rings.append(cap); uvs.append(uvs[-1])
        else:
            rings.insert(0, cap); uvs.insert(0, uvs[0])
    return anneaux(rings, uvs, mi=mi)


def tour(profil, n=48, mi=0):
    """Objet tourné (r, z)."""
    rings = [[(max(r, 1e-5) * math.cos(TAU * j / n), max(r, 1e-5) * math.sin(TAU * j / n), z) for j in range(n)] for r, z in profil]
    uvs = [[(TAU * j / n * 0.05, z) for j in range(n + 1)] for r, z in profil]
    return anneaux(rings, uvs, mi=mi)


def soutien(profil, d=.0006):
    """Points d'appui près de chaque angle : la normale lissée ne déborde pas sur les parois droites."""
    out = [profil[0]]
    for (r0, z0), (r1, z1) in zip(profil, profil[1:]):
        L = math.hypot(r1 - r0, z1 - z0)
        if L > 6 * d:
            out += [(r0 + (r1 - r0) * d / L, z0 + (z1 - z0) * d / L), (r1 - (r1 - r0) * d / L, z1 - (z1 - z0) * d / L)]
        out.append((r1, z1))
    return out


def lisse(profil, pas=5):
    return [(p.x, p.y) for p in courbe([(r, z, 0) for r, z in profil], pas)]


def dalle(contour, coupes, mi=0):
    """Volume à contour quelconque : coupes = (retrait, z)."""
    rings, uvs = [], []
    for ret, z in coupes:
        r, u, L = [], [], 0.0
        c = [Vector((x, y)) for x, y in contour]
        for j, q in enumerate(c):
            k = max(0.0, 1 - ret / max(q.length, 1e-6))
            r.append((q.x * k, q.y * k, z))
        for j in range(len(c) + 1):
            u.append((L, z + ret * 0.6))
            L += (c[(j + 1) % len(c)] - c[j % len(c)]).length
        rings.append(r)
        uvs.append(u)
    return anneaux(rings, uvs, mi=mi)


# ================================================================ mobilier et art de la table
def maille_chaise(m_bois, m_cuir):
    """Fauteuil bistrot bois courbé d'après source/refs/chaise.jpg, sans clous. Avant = -Y."""
    P = []
    contour = []
    for j in range(72):
        t = TAU * j / 72
        c, s = math.cos(t), math.sin(t)
        e = 2 / 3.4
        y = math.copysign(abs(s) ** e, s) * 0.212 - 0.008
        larg = 0.222 - 0.028 * (y / 0.21)
        contour.append((math.copysign(abs(c) ** e, c) * larg, y))
    P.append(dalle(contour, [(0.02, 0.405), (0.003, 0.406), (0, 0.410), (0, 0.452), (0.003, 0.457), (0.012, 0.459), (0.03, 0.459)]))
    P.append(dalle(contour, [(0.012, 0.452), (0.007, 0.462), (0.006, 0.470), (0.011, 0.479), (0.024, 0.486),
                             (0.050, 0.4915), (0.09, 0.495), (0.14, 0.497), (0.205, 0.498)], mi=1))
    P.append(dalle(contour, [(0.012, 0.458), (0.0035, 0.459), (0.0025, 0.462), (0.0045, 0.465), (0.012, 0.466)], mi=1))
    for s in (-1, 1):
        P.append(tube([(s * .176, -.168, .43), (s * .184, -.180, .24), (s * .196, -.198, .0)], (.0195, .018, .0135)))
        P.append(tube([(s * .142, .150, .43), (s * .150, .172, .24), (s * .170, .232, .0)], (.0185, .017, .0135)))
        P.append(tube([(s * .150, .158, .40), (s * .168, .172, .55), (s * .186, .186, .70)], (.016, .0145, .014), ref=(0, 1, 0)))
        # support d'accoudoir cintré
        P.append(tube([(s * .208, .070, .425), (s * .226, -.020, .436), (s * .240, -.098, .488), (s * .247, -.140, .575),
                       (s * .249, -.150, .690)], .0125, ref=(1, 0, 0)))
        # équerres cintrées sous l'assise
        P.append(tube([(s * .184, -.176, .275), (s * .166, -.181, .345), (s * .122, -.186, .390), (s * .060, -.188, .407)], .0095, ref=(0, 1, 0)))
        P.append(tube([(s * .188, -.166, .275), (s * .189, -.140, .345), (s * .188, -.095, .390), (s * .186, -.040, .407)], .0095, ref=(1, 0, 0)))
        P.append(tube([(s * .152, .160, .275), (s * .138, .158, .345), (s * .100, .160, .390), (s * .050, .163, .407)], .0095, ref=(0, 1, 0)))
    # ceinture dossier + accoudoirs
    fer = [(.246, -.205, .700), (.258, -.110, .700), (.261, .000, .700), (.232, .115, .702), (.152, .205, .704), (0, .243, .705)]
    P.append(tube(fer + [(-x, y, z) for x, y, z in fer[-2::-1]], (.027, .022, .027), .0135, n=28, expo=3.2))
    # dosseret
    arc = lambda a, r, z: (r * math.cos(a), r * math.sin(a), z)
    P.append(tube([arc(math.pi / 2 + k * 0.86 / 3, 0.249 + 0.004, 0.768) for k in range(-3, 4)], .0105, (.034, .056, .034), n=28, expo=3.2))
    # barrettes en éventail
    for i in range(7):
        k = (i - 3) / 3
        a = math.pi / 2 + k * 0.72
        haut = Vector(arc(a, 0.240, 0.700))
        bas = Vector((-k * 0.092, 0.176 - abs(k) * 0.012, 0.450))
        mil = bas.lerp(haut, 0.5) + Vector((k * 0.020, 0.004, 0))
        P.append(tube([bas, mil, haut], (.0085, .0125, .0165), .0042, ref=(math.cos(a), math.sin(a), 0), n=12, expo=3))
    return maillage("chaise_bistrot", P, [m_bois, m_cuir])


def chaises():
    groupes = {}
    for ob in list(bpy.context.scene.objects):
        if ob.type == "MESH" and ob.parent and ob.material_slots and nom(ob.material_slots[0].material) == "chairWood":
            groupes.setdefault(ob.parent.name, ob.parent)
    if not groupes:
        return
    mb, mc = bpy.data.materials["chairWood"], bpy.data.materials["leather"]
    me = maille_chaise(mb, mc)
    for par in groupes.values():
        for c in list(par.children):
            bpy.data.objects.remove(c, do_unlink=True)
        o = bpy.data.objects.new("chaise", me)
        bpy.context.scene.collection.objects.link(o)
        o.parent = par
        # une salle réelle n'est jamais rangée au millimètre
        o.location = (rnd.uniform(-.012, .012), rnd.uniform(-.005, .03), 0)
        o.rotation_euler = (0, 0, math.radians(rnd.gauss(0, 3.2)))
    print(len(groupes), "chaises remplacées")


def nappe_carree(graine, demi=0.303, bord=0.2):
    n, r = 110, demi
    lim = demi + bord
    V, F = [], []
    ph = [graine * 1.7 + k for k in range(4)]
    for i in range(n + 1):
        for j in range(n + 1):
            x, y = -lim + 2 * lim * i / n, -lim + 2 * lim * j / n
            cx, cy = max(-r, min(r, x)), max(-r, min(r, y))
            ex, ey = x - cx, y - cy
            d = math.hypot(ex, ey)
            if d < 1e-6:
                V.append((x, y, 0.0004 * noise.noise((x * 9, y * 9, graine))))
                continue
            ux, uy = ex / d, ey / d
            coin = abs(2 * ux * uy)                     # 0 sur les côtés, 1 dans l'angle
            q = min(1.0, d / bord)
            s = (cy if abs(ux) > abs(uy) else cx)
            onde = math.sin(s * 21 + ph[0] + 2.2 * noise.noise((s * 3, graine, 0))) + 0.5 * math.sin(s * 47 + ph[1])
            sortie = min(d, 0.007) + 0.012 * q + 0.0075 * q ** 1.4 * onde * (1 - coin) + 0.34 * d * coin ** 1.5
            chute = d * (1 - 0.05 * coin) if d > 0.007 else d * d / 0.014
            V.append((cx + ux * sortie, cy + uy * sortie, -max(0.0, chute - 0.0035 if d > 0.007 else chute)))
    for i in range(n):
        for j in range(n):
            a = i * (n + 1) + j
            F.append((a, a + n + 1, a + n + 2, a + 1))
    return V, F


def nappe_ronde(graine, r=0.453, bord=0.25):
    nr, na = 60, 220
    V, F = [(0, 0, 0)], []
    for i in range(1, nr + 1):
        R = (r + bord) * i / nr
        for j in range(na):
            t = TAU * j / na
            d = max(0.0, R - r)
            q = d / bord
            onde = math.sin(12 * t + graine + 1.1 * math.sin(3 * t + graine)) + 0.35 * math.sin(23 * t + 2 * graine)
            rad = min(R, r) + min(d, 0.007) + 0.018 * q + 0.026 * q ** 1.3 * onde
            V.append((rad * math.cos(t), rad * math.sin(t), -max(0, d - 0.0035) if d > .007 else -d * d / .014))
    for j in range(na):
        F.append((0, 1 + j, 1 + (j + 1) % na))
        for i in range(nr - 1):
            a, b = 1 + i * na + j, 1 + i * na + (j + 1) % na
            F.append((a, a + na, b + na, b))
    return V, F


def couverts(m_acier):
    """Fourchette et couteau (pointe vers -Y), à la place des barrettes rectangulaires."""
    def plat(profil, z, ep):
        """profil : (y, demi-largeur) ; z(y) : galbe"""
        rings, uvs = [], []
        for y, w in profil:
            h = z(y)
            ring = [(-w, y, h), (-w * .8, y, h + ep), (0, y, h + ep * 1.25), (w * .8, y, h + ep), (w, y, h), (w * .8, y, h - ep * .3), (0, y, h - ep * .3), (-w * .8, y, h - ep * .3)]
            rings.append(ring)
            uvs.append([(y, k * .002) for k in range(9)])
        return rings, uvs
    gf = lambda y: 0.004 + 0.011 * max(0, (-y - 0.02) / 0.075) * max(0, 1 - ((-y - 0.052) / 0.05) ** 2) - 0.001 * (y > .05)
    corps = [(.100, .003), (.097, .0085), (.085, .0105), (.06, .0078), (.03, .0042), (0, .0032), (-.025, .0036), (-.034, .009), (-.042, .0122), (-.052, .0127)]
    P = [anneaux(*plat(corps, gf, .0013))]
    for k in range(4):
        x = (k - 1.5) * .0068
        rings, uvs = plat([(-.050, .0023), (-.075, .0019), (-.094, .0014), (-.098, .0006)], gf, .0011)
        P.append(anneaux([[(px + x, y, z) for px, y, z in r] for r in rings], uvs))
    fourchette = maillage("fourchette", P, [m_acier])
    r, u = plat([(.112, .004), (.108, .0085), (.09, .0092), (.05, .0072), (.012, .0055), (.006, .0065), (0, .0095), (-.05, .0105), (-.085, .0092), (-.102, .006), (-.110, .0012)],
                lambda y: 0.0008, .0012)
    couteau = maillage("couteau", [anneaux(r, u)], [m_acier])
    return fourchette, couteau


def maille_serviette(mat):
    contour = []
    for j in range(80):
        t = TAU * j / 80
        c, s = math.cos(t), math.sin(t)
        contour.append((math.copysign(abs(c) ** .2, c) * .046, math.copysign(abs(s) ** .2, s) * .082))
    coupes, z = [(0.03, -.0205)], -.0205
    for k in range(4):                                  # quatre épaisseurs de tissu
        e = .0016
        coupes += [(.0022 + .0006 * k, z), (.0003 + .0008 * k, z + e * .3), (.0003 + .0008 * k, z + e * .7), (.0022 + .0006 * k, z + e * .97)]
        z += e
    coupes += [(.012, z + .0008), (.03, z + .0014), (.045, z + .0016)]
    return maillage("serviette", [dalle(contour, coupes)], [mat])


def art_de_la_table():
    M = bpy.data.materials
    assiette = maillage("assiette", [tour(lisse([(.0, -.0065), (.05, -.0065), (.068, -.0080), (.074, -.0070), (.098, .0005), (.130, .0088),
                                                 (.1335, .0105), (.131, .0116), (.100, .0040), (.086, -.0012), (.076, -.0032), (.05, -.0036), (.0, -.0036)], 4), 72)], [M["porcelain"]])
    vin = maillage("verre_vin", [tour(lisse([(0, .0006), (.030, 0), (.0345, .0008), (.033, .0018), (.016, .0030), (.0060, .0095), (.0040, .030), (.0038, .080), (.0058, .096),
                                             (.0185, .107), (.0325, .124), (.0402, .147), (.0392, .175), (.0342, .2085), (.0336, .2090), (.0332, .2085), (.0382, .175), (.0392, .147),
                                             (.0316, .1255), (.0175, .1095), (0, .1062)], 4), 64)], [M["glassware"]])
    eau = maillage("gobelet", [tour(soutien([(0, -.0465), (.027, -.0475), (.0295, -.0462), (.0305, -.043), (.0342, .0465), (.0338, .0475), (.0332, .0465), (.0295, -.034), (.028, -.0375), (0, -.0385)]), 64)], [M["glassware"]])
    fourchette, couteau = couverts(M["steel"])
    serviette = maille_serviette(M["cloth"])
    n = 0
    for ob in list(bpy.context.scene.objects):
        if ob.type != "MESH" or not ob.material_slots:
            continue
        m = nom(ob.material_slots[0].material)
        xs, ys, zs = zip(*ob.bound_box)
        dx, dy, dz = max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)
        neuf, angle, dec = None, 2.0, .003
        if m == "porcelain" and .25 < dx < .27 and dz < .03:
            neuf, dec = assiette, .003
        elif m == "glassware" and .19 < dz < .22:
            neuf, dec = vin, .006
        elif m == "glassware" and .09 < dz < .10:
            neuf, dec = eau, .006
        elif m == "steel" and dz < .006 and .15 < dy < .20 and dx < .03:
            neuf, dec = fourchette, .002
        elif m == "steel" and dz < .006 and .20 <= dy < .22 and dx < .03:
            neuf, dec = couteau, .002
        elif m == "cloth" and .1 < dx < .14 and dz < .03:
            neuf, angle, dec = serviette, 5.0, .002
        elif m == "cloth" and dz > .1:
            V, F = (nappe_ronde if dx > .8 else nappe_carree)(rnd.uniform(0, 50))
            me = bpy.data.meshes.new("nappe")
            me.from_pydata(V, [], F)
            me.polygons.foreach_set("use_smooth", [True] * len(F))
            me.materials.append(M["cloth"])
            ob.data = me
            continue
        if neuf:
            ob.data = neuf
            ob.rotation_mode = "XYZ" if ob.rotation_mode == "QUATERNION" else ob.rotation_mode
            ob.rotation_euler.z += math.radians(rnd.gauss(0, angle))
            ob.location.x += rnd.gauss(0, dec)
            ob.location.y += rnd.gauss(0, dec)
            n += 1
    print(n, "pièces de vaisselle remplacées")


def fleurs():
    """Boules lisses -> hortensias faits de petits fleurons à quatre pétales."""
    n = 0
    for ob in list(bpy.context.scene.objects):
        if ob.type != "MESH" or not ob.material_slots:
            continue
        mat = ob.material_slots[0].material
        if nom(mat) not in ("whiteFlower", "pinkFlower", "flowers"):
            continue
        c = sum((Vector(p) for p in ob.bound_box), Vector()) / 8
        R = (Vector(ob.bound_box[6]) - Vector(ob.bound_box[0])).length / 2 / math.sqrt(3)
        V, F = [], []
        N = 260
        t = R * 0.185
        for i in range(N):
            z = 1 - 2 * (i + .5) / N
            a = i * 2.39996
            d = Vector((math.sqrt(1 - z * z) * math.cos(a), math.sqrt(1 - z * z) * math.sin(a), z))
            d = (d + Vector([rnd.gauss(0, .10) for _ in range(3)])).normalized()
            q = d.to_track_quat("Z", "Y") @ Matrix.Rotation(rnd.random() * TAU, 3, "Z").to_quaternion()
            o = c + d * R * rnd.uniform(.86, 1.0)
            for k in range(4):
                rot = Matrix.Rotation(k * TAU / 4, 3, "Z")
                k0 = len(V)
                for x, y, h in ((0, 0, 0), (.42, .45, .10), (1.0, .38, .16), (1.12, 0, .10), (1.0, -.38, .16), (.42, -.45, .10), (.6, 0, .02)):
                    V.append(o + q @ (rot @ Vector((x * t, y * t, h * t * rnd.uniform(.5, 1.6)))))
                for u, v in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0)):
                    F.append((k0 + 6, k0 + u, k0 + v))
        # cœur plein : pas de trou sombre entre les fleurons
        k0, a, b = len(V), 14, 20
        V += [c + R * .84 * Vector((math.sin(math.pi * i / a) * math.cos(TAU * j / b), math.sin(math.pi * i / a) * math.sin(TAU * j / b), math.cos(math.pi * i / a)))
              for i in range(a + 1) for j in range(b)]
        F += [(k0 + i * b + j, k0 + (i + 1) * b + j, k0 + (i + 1) * b + (j + 1) % b, k0 + i * b + (j + 1) % b) for i in range(a) for j in range(b)]
        me = bpy.data.meshes.new("hortensia")
        me.from_pydata([tuple(v) for v in V], [], F)
        me.polygons.foreach_set("use_smooth", [True] * len(F))
        me.materials.append(mat)
        ob.data = me
        n += 1
    print(n, "fleurs refaites")


def rideaux():
    """Vrais plis de velours, irréguliers, à l'emplacement exact des panneaux d'origine."""
    n = 0
    for ob in list(bpy.context.scene.objects):
        if ob.type != "MESH" or not ob.material_slots or nom(ob.material_slots[0].material) != "curtain":
            continue
        b = np.array(ob.bound_box)
        lo, hi = b.min(0), b.max(0)
        t = hi - lo
        l = 0 if t[0] >= t[1] else 1
        e = 1 - l
        if t[2] < .4 or t[l] < .15:
            continue
        plis = max(2, round(t[l] / .088))
        amp, mil = max(.020, min(.034, t[e] * .5)), (lo[e] + hi[e]) / 2
        nx, nz, g0 = plis * 16, 40, rnd.uniform(0, 90)
        V, F, U = [], [], []
        for k in range(nz + 1):
            z = k / nz                                  # 0 en bas, 1 à la tringle
            for i in range(nx + 1):
                u = i / nx
                w = u + (.020 * noise.noise((u * 5, z * .9, g0)) + .007 * noise.noise((u * 13, z * 2.2, g0))) * math.sin(math.pi * u) * (1.3 - z)
                ph = TAU * plis * w
                a = amp * (1 + .45 * noise.noise((u * plis * .8, z * .7, g0 + 9))) * (.72 + .28 * (1 - z))
                q = [0, 0, lo[2] + z * t[2]]
                q[l] = lo[l] + t[l] * (w + .20 / plis * math.sin(2 * ph) / 2)
                q[e] = mil + a * (math.sin(ph) + .16 * math.sin(3 * ph + 5 * noise.noise((u * 3, z, g0)))) + .006 * noise.noise((u * 9, z * 5, g0))
                V.append(q)
        for k in range(nz):
            for i in range(nx):
                a = k * (nx + 1) + i
                F.append((a, a + 1, a + nx + 2, a + nx + 1))
        ob.data = maillage("rideau", [(V, F, None, 0)], [ob.material_slots[0].material])
        n += 1
    print(n, "rideaux replissés")


def bouteilles():
    """Bouteilles du gradin : mêmes formes que sur le site, verre rond et lisse. Étiquettes et bouchons inchangés."""
    neuf = {}
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH" or not ob.material_slots or not nom(ob.material_slots[0].material).startswith("bottle"):
            continue
        me = ob.data
        if me.name not in neuf:
            co = np.array([v.co for v in me.vertices])
            rz = sorted({(round(float(z), 4), round(float(math.hypot(x, y)), 4)) for x, y, z in co})
            angles = {round(math.atan2(y, x), 2) for x, y, z in co if math.hypot(x, y) > .02}
            if len(angles) <= 5:                        # bouteille carrée : gardée telle quelle, arêtes adoucies plus bas
                neuf[me.name] = me
            else:
                zmax = rz[-1][0]
                bas = [(a, z) for z, a in rz if z < zmax]
                haut = sorted(((a, z) for z, a in rz if z == zmax), reverse=True)
                v, f, u, mi = tour(soutien(bas + haut, .0015), 56)
                neuf[me.name] = maillage("bouteille", [(v, f, u, mi)], [ob.material_slots[0].material])
        ob.data = neuf[me.name]
    print(len(neuf), "modèles de bouteilles")


def bougies(watts):
    fl = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.material_slots and nom(o.material_slots[0].material) == "flame"]
    if not fl:
        return
    m = bpy.data.materials.new("flamme")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    z = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], z.inputs[0])
    r = nt.nodes.new("ShaderNodeValToRGB")
    e = r.color_ramp.elements
    e[0].position, e[0].color = 0.0, (.10, .10, .35, 1)
    e[1].position, e[1].color = 1.0, (1.0, .42, .08, 1)
    x = e.new(.30)
    x.color = (1.0, .62, .24, 1)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[1].default_value = 28
    nt.links.new(z.outputs[2], r.inputs[0])
    nt.links.new(r.outputs[0], em.inputs[0])
    nt.links.new(em.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    me = maillage("flamme", [tour(lisse([(0, -.010), (.0035, -.008), (.0056, -.002), (.0050, .006), (.0026, .016), (.0008, .025), (0, .028)]), 20)], [m])
    noir = nouvelle("meche", col=(.01, .01, .01), rough=.9)
    meche = maillage("meche", [tube([(0, 0, -.017), (.0004, 0, -.010), (.0014, 0, -.004)], .0008, ref=(0, 1, 0), n=8)], [noir])
    # la maquette a déjà une lampe d'appoint sur chaque bougeoir du bar : une seule source par bougie
    pos = [o.matrix_world.translation.copy() for o in fl]
    for l in [o for o in bpy.context.scene.objects if o.type == "LIGHT"]:
        if any((l.matrix_world.translation - q).length < .15 for q in pos):
            bpy.data.objects.remove(l, do_unlink=True)
    for o in fl:
        p = o.matrix_world.translation.copy()
        bpy.data.objects.remove(o, do_unlink=True)
        for d in (me, meche):
            f = bpy.data.objects.new(d.name, d)
            f.location = p
            f.scale = (1, 1, rnd.uniform(.85, 1.25)) if d is me else (1, 1, 1)
            f.rotation_euler = (rnd.gauss(0, .05), rnd.gauss(0, .05), rnd.random() * 6)
            f.visible_shadow = False
            bpy.context.scene.collection.objects.link(f)
        l = bpy.data.lights.new("bougie", "POINT")
        l.energy, l.color, l.shadow_soft_size = watts * rnd.uniform(.8, 1.15), BOUGIE, .008
        lo = bpy.data.objects.new("bougie", l)
        lo.location = p + Vector((0, 0, .008))
        bpy.context.scene.collection.objects.link(lo)
    print(len(fl), "bougies allumées")


def aretes():
    """Aucune arête réelle n'est parfaitement vive : petit chanfrein qui accroche la lumière."""
    exclus = {"street", "sidewalk", "brick", "render", "whiteBrick", "winGlass", "glass", "mirror", "carpet", "wallpaper", "cove", "ledUp",
              "backlit", "flame", "awningText", "bbWallpaper", "opal", "cloth"}
    n = 0
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH" or not ob.material_slots or len(ob.data.polygons) > 700 or ob.name.startswith("chaise"):
            continue
        if nom(ob.material_slots[0].material) in exclus or nom(ob.material_slots[0].material).startswith("label"):
            continue
        d = sorted(ob.dimensions)
        larg = min(.0022, d[0] * .22)
        if larg < .0003:
            continue
        b = ob.modifiers.new("arete", "BEVEL")
        b.width, b.segments, b.limit_method, b.angle_limit = larg, 2, "ANGLE", math.radians(38)
        if hasattr(b, "harden_normals") and hasattr(ob.data, "use_auto_smooth"):
            ob.data.use_auto_smooth = True
            ob.data.auto_smooth_angle = math.radians(38)
            b.harden_normals = True
        ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
        n += 1
    print(n, "objets aux arêtes adoucies")


def tabourets():
    """Tabourets légèrement tournés, comme après le passage des clients."""
    par = {o.parent.name: o.parent for o in bpy.context.scene.objects
           if o.type == "MESH" and o.parent and o.material_slots and nom(o.material_slots[0].material) == "boucle"}
    for p in par.values():
        p.rotation_mode = "XYZ"
        p.rotation_euler.z += math.radians(rnd.gauss(0, 5))


def par_axe(noms, fabrique, horizontal=False):
    """Une variante de matière par orientation, pour que le fil du bois suive la pièce."""
    cache = {}
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH":
            continue
        for s in ob.material_slots:
            n = nom(s.material)
            if n not in noms:
                continue
            t = [max(c[i] for c in ob.bound_box) - min(c[i] for c in ob.bound_box) for i in range(3)]
            axe = int(t[1] > t[0]) if horizontal else t.index(max(t))
            if (n, axe) not in cache:
                m = s.material.copy()
                m.name = "%s.axe%d" % (n, axe)
                fabrique(m, n, axe)
                cache[n, axe] = m
            s.link = "OBJECT"
            s.material = cache[n, axe]


# ================================================================ tout appliquer
def matieres(emit):
    M = bpy.data.materials
    BOIS = {"wood": ((.020, .008, .005), (.066, .026, .014)), "frame": ((.045, .016, .006), (.135, .052, .018)),
            "bar": ((.018, .007, .004), (.060, .023, .012)), "dipoWood": ((.014, .006, .004), (.050, .021, .011)),
            "estrade": ((.012, .007, .005), (.036, .019, .012)), "plinth": ((.012, .009, .007), (.036, .025, .019))}
    par_axe(BOIS, lambda m, n, a: bois(m, *BOIS[n], axe=a, rough=.36))
    par_axe({"steel"}, lambda m, n, a: metal(m, (.60, .59, .57), .24, brosse=a))
    for m in list(M):
        n, b = nom(m), bsdf(m)
        if not b or ".axe" in m.name:
            continue
        g = G(m)
        if n == "chairWood":
            bois(m, (.030, .012, .005), (.122, .054, .023), uv=True, rough=.36, coat=.18)
        elif n == "leather":
            cuir(m)
        elif n == "cloth":
            nappe_mat(m)
        elif n == "velvet":
            velours_mural(m)
        elif n == "curtain":
            velours(m, (.085, .004, .007))
        elif n == "carpet":
            moquette(m)
        elif n == "ceiling":                            # champ central laqué bronze
            c = tuple(entree(b, "Base Color").default_value)[:3]
            p = g.monde()
            g.set(col=g.mix(g.bruit(p, 1.8, 4), [x * .9 for x in c], [x * 1.1 for x in c]), metal=.25, coat=.25, coat_rough=.18,
                  normal=g.relief((g.bruit(p, 1.6, 2), .05, .02)))
            usure(g, .32, .08, 2)
        elif n == "silver":
            metal(m, (.80, .79, .77), .12, .08)
        elif n == "blackGloss":
            g.set(col=(.008, .008, .008), coat=.5, coat_rough=.04)
            usure(g, .16, .06, 8)
        elif n in ("wall", "whitePaint", "facadePaint", "wcPanel"):
            peinture(m, rough=.50)
        elif n == "brass":
            metal(m, (.70, .51, .29), .20)
        elif n == "iron":
            g.set(col=(.012, .011, .010), metal=.6, normal=g.relief((g.bruit(g.monde(), 320, 2), .08, .0006)))
            usure(g, .40, .08, 5)
        elif n in ("rossoBar", "rosso", "granite", "blackTop", "marbleBlack", "whiteMarble"):
            pierre(m)
        elif n in ("rosewood", "oak", "oakDark", "burl", "piano", "wcLacquer", "wcBlack"):
            g.set(coat=.45, coat_rough=.05, normal=g.relief((g.bruit(g.monde(), 5, 2), .012, .004)))
            usure(g, .22 if n not in ("oak", "oakDark") else .34, .12)
            if n in ("oak", "oakDark") and g.lien("col"):   # chêne teinté brun, comme sur le site
                g.set(col=g.mix(1.0, g.lien("col"), (.50, .56, .60), "MULTIPLY"))
        elif n == "boucle":
            p = g.monde()
            v = g.n("ShaderNodeTexVoronoi", {"Vector": g.vmath("ADD", p, g.vmath("MULTIPLY", g.n("ShaderNodeTexNoise", {"Vector": p, "Scale": 90.0}).outputs["Color"], (.012, .012, .012))),
                                             "Scale": 170.0}, feature="SMOOTH_F1").outputs["Distance"]
            c = g.lien("col")
            if c:
                g.set(col=g.mix(g.plage(v, .1, .6, 0.0, .75), c, (.035, .009, .005)))
            g.set(rough=1.0, sheen=.6, spec=.1, normal=g.relief((g.bruit(p, 14, 3), .3, .01), (v, 1.0, .005), (g.bruit(p, 900, 2), .3, .001)))
        elif n in ("wallpaper",):
            g.set(rough=.62, normal=g.relief((g.bruit(g.monde(), 420, 3), .14, .0006)))
        elif n == "bbWallpaper":
            c = g.lien("col")
            if c:
                h = g.n("ShaderNodeRGBToBW", {0: c}).outputs[0]
                g.set(metal=.45, rough=g.plage(h, .1, .7, .46, .26), normal=g.relief((h, .35, .0012)))
        elif n in ("whiteFlower", "pinkFlower", "flowers"):
            c = {"pinkFlower": (.62, .20, .26)}.get(n, (.92, .89, .82))
            t = g.bruit(g.monde(), 60, 3)
            g.set(col=g.mix(t, [x * .72 for x in c], c), rough=.65, sheen=.2)
        elif n in ("foliage", "foliageLight"):
            g.set(col=g.mix(g.bruit(g.monde(), 26, 4), (.018, .040, .010), (.075, .115, .030)), rough=.42)
        elif n == "porcelain":
            g.set(col=(.80, .785, .75), coat=.6, coat_rough=.03, spec=.5)
            usure(g, .13, .06, 12)
        elif n == "candle":
            g.set(col=(.86, .80, .68), rough=.42, sss=.35)
            i = entree(b, "Subsurface Radius")
            if i:
                i.default_value = (.012, .006, .003)
        elif n == "opal":
            opale(m, 2.7 * emit)
        elif n == "backlit":
            g.set(col=(.9, .85, .75), emit_col=LED, emit=2.6 * emit)
        elif n == "cove":
            g.set(emit_col=LED, emit=5.0 * emit)
        elif n == "ledUp":
            g.set(emit_col=LED, emit=10.0 * emit)
        elif n == "mirror":
            g.set(col=(.86, .85, .82), metal=1.0, rough=g.plage(g.bruit(g.monde(), 5, 6, .7), .45, .8, .006, .05))
        elif n == "glassBar" or n == "glassware":
            verre(m, (.985, .995, .99))
        elif n == "glass":
            verre(m, (.92, .96, .95))
        elif n.startswith("bottle"):
            verre(m, {"bottle0": (.90, .55, .20), "bottle1": (.72, .38, .16), "bottle2": (.95, .74, .36), "bottle3": (.36, .62, .32),
                      "bottle4": (.96, .98, .97), "bottle5": (.38, .62, .88), "bottle6": (.75, .20, .18)}.get(n, (.5, .3, .1)), .005)


def verres_etageres():
    """Verres du bar : gobelets, verres à vin et coupes à vraie paroi, aux dimensions d'origine."""
    # profils normalisés (rayon, hauteur)
    gob = [(0, .012), (.80, 0), (.87, .015), (.90, .05), (1, .985), (.985, 1), (.965, .985), (.86, .13), (.80, .10), (0, .09)]
    vin = [(0, .003), (.74, 0), (.85, .004), (.81, .009), (.40, .015), (.15, .045), (.10, .14), (.094, .38), (.14, .46), (.46, .512), (.80, .593), (.99, .703),
           (.965, .837), (.842, .997), (.828, 1), (.818, .997), (.940, .837), (.965, .703), (.778, .600), (.43, .524), (0, .508)]
    coupe = [(0, .004), (.52, 0), (.60, .006), (.57, .014), (.26, .024), (.08, .07), (.058, .30), (.07, .52), (.18, .585), (.55, .66), (.86, .80), (.985, .995),
             (.975, 1), (.965, .995), (.84, .812), (.53, .676), (.17, .605), (0, .592)]
    neuf = {}
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH" or not ob.material_slots or nom(ob.material_slots[0].material) != "glassBar":
            continue
        me = ob.data
        if me.name not in neuf:
            b = np.array([v.co for v in me.vertices])
            lo, hi = b.min(0), b.max(0)
            R, H = (hi[0] - lo[0]) / 2, hi[2] - lo[2]
            cx, cy = (hi[0] + lo[0]) / 2, (hi[1] + lo[1]) / 2
            modele = gob if H < .12 or (R < .036 and H < .17) else vin if H / R > 3.5 else coupe
            pts = [(r * R, lo[2] + z * H) for r, z in modele]
            pr = soutien(pts) if modele is gob else lisse(pts, 4)
            v, f, u, mi = tour(pr, 56)
            neuf[me.name] = maillage("verre_bar", [([(x + cx, y + cy, z) for x, y, z in v], f, u, mi)], [me.materials[0]])
        ob.data = neuf[me.name]
    print(len(neuf), "modèles de verres de bar")


def lumieres():
    for ob in list(bpy.context.scene.objects):
        if ob.type == "MESH" and ob.material_slots and nom(ob.material_slots[0].material) in ("backlit", "opal") and min(ob.dimensions) < .01 and 1.3 < max(ob.dimensions) < 1.6:   # verre dépoli des 2 étagères à bouteilles (plan Kieffer)
            l = bpy.data.lights.new("led_gradin", "AREA")
            l.shape, l.size, l.size_y, l.energy, l.color = "RECTANGLE", 1.42, .012, 2.2, LED
            o = bpy.data.objects.new("led_gradin", l)
            bas = ob.matrix_world.translation
            # derrière les bouteilles de la marche (le bar regarde vers +X), dirigée vers le haut et la salle
            o.location = bas + Vector((-.075, 0, .012))
            o.rotation_euler = Vector((.35, 0, 1)).to_track_quat("-Z", "Y").to_euler()
            o.visible_camera = False
            bpy.context.scene.collection.objects.link(o)
    for ob in bpy.context.scene.objects:
        if ob.type == "LIGHT" and ob.data.type == "POINT" and not ob.name.startswith("bougie"):
            ob.data.color = LAMPE
            ob.data.shadow_soft_size = .14
            ob.visible_glossy = False                   # seuls les abat-jour se reflètent, pas la source cachée
    h = bpy.data.materials.get("halo_miroir")
    if h:
        for n in h.node_tree.nodes:
            if n.type == "EMISSION":
                n.inputs[0].default_value = (*LED, 1)


def appliquer(emit=1.0, bougie=0.9):
    matieres(emit)
    chaises()
    art_de_la_table()
    fleurs()
    rideaux()
    verres_etageres()
    bouteilles()
    aretes()
    tabourets()
    lumieres()
    bougies(bougie)


# ================================================================ appareil photo
def appareil(cam, pos, cible, fov, ouverture=5.6, point=None):
    """Appareil de niveau + décentrement, comme en photo d'architecture : les verticales restent verticales."""
    d = cible - pos
    plat = Vector((d.x, d.y, 0))
    cam.location = pos
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = plat.to_track_quat("-Z", "Y")
    c = cam.data
    c.shift_y = (d.z / plat.length) / (2 * math.tan(math.radians(fov) / 2))
    c.dof.use_dof = True
    c.dof.focus_distance = point or plat.length * .85
    c.dof.aperture_fstop = ouverture
    c.dof.aperture_blades = 9


def objectif(scene):
    """Halo des sources lumineuses, infime dispersion et vignettage de l'optique."""
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    rl = N("CompositorNodeRLayers")
    gl = N("CompositorNodeGlare")
    gl.glare_type, gl.quality, gl.threshold, gl.size, gl.mix = "FOG_GLOW", "HIGH", 2.0, 7, -.90
    ld = N("CompositorNodeLensdist")
    ld.use_fit = True
    ld.inputs["Distort"].default_value = .002
    ld.inputs["Dispersion"].default_value = .0015
    el = N("CompositorNodeEllipseMask")
    el.width, el.height = .92, .86
    fl = N("CompositorNodeBlur")
    fl.filter_type, fl.use_relative, fl.factor_x, fl.factor_y = "FAST_GAUSS", True, 28, 28
    mr = N("CompositorNodeMapRange")
    for k, v in ((1, 0), (2, 1), (3, .66), (4, 1)):
        mr.inputs[k].default_value = v
    mx = N("CompositorNodeMixRGB")
    mx.blend_type = "MULTIPLY"
    out = N("CompositorNodeComposite")
    L(rl.outputs["Image"], gl.inputs[0])
    L(gl.outputs[0], ld.inputs["Image"])
    L(ld.outputs[0], mx.inputs[1])
    L(el.outputs[0], fl.inputs[0])
    L(fl.outputs[0], mr.inputs[0])
    L(mr.outputs[0], mx.inputs[2])
    L(mx.outputs[0], out.inputs[0])


def grain(chemin, force=.007):
    """Bruit de capteur léger, plus présent dans les ombres."""
    im = bpy.data.images.load(chemin, check_existing=False)
    w, h = im.size
    a = np.empty(w * h * 4, "f")
    im.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)
    r = np.random.RandomState(3)
    b = r.normal(0, 1, (h, w, 1)) * .8 + r.normal(0, 1, (h, w, 3)) * .35
    b = (b + np.roll(b, 1, 0) + np.roll(b, 1, 1)) / 1.73
    lum = a[..., :3].mean(-1, keepdims=True)
    a[..., :3] = np.clip(a[..., :3] + b * force * (1.15 - .8 * lum), 0, 1)
    im.pixels.foreach_set(a.ravel())
    im.filepath_raw = chemin
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)
