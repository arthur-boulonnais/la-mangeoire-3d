"""
La Mangeoire - rendu photo-réaliste dans Blender (Cycles).

Usage (sur Mac) :
  /Applications/Blender.app/Contents/MacOS/Blender -b -P blender/render_blender.py -- [options]

Options :
  --views bar,banquettes,fond   vues à rendre (défaut : bar,banquettes,fond,entree1)
                                 dispo : bar, barman, entree1, entree2, fond, banquettes, facade, wc, wcCave,
                                 table (gros plan sur une table dressée)
  --samples 256                 échantillons Cycles (64 pour un test rapide)
  --width 2400 --height 1500    taille des images
  --exposure 0.6                exposition (+1 = 2x plus clair)
  --lamp 80                     puissance des appliques / lampes (W par unité three.js)
  --emit 1.0                    multiplicateur des LED, étagères et corniches lumineuses
  --nosave                      ne pas enregistrer le .blend
  --cpu                         forcer le CPU
  --bougie 0.9                  puissance de chaque bougie (W)
  --fstop 5.6                   ouverture de l'appareil (plus petit = plus de flou)
  --simple                      rendu brut de la maquette, sans le passage « photo » de realisme.py

Les images sortent dans blender/rendus/, le fichier Blender dans blender/la-mangeoire.blend.
"""
import bpy, sys, os, math, argparse
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
GLB = os.path.join(HERE, "la-mangeoire.glb")
OUT = os.path.join(HERE, "rendus")

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--views", default="bar,banquettes,fond,entree1")
ap.add_argument("--samples", type=int, default=256)
ap.add_argument("--width", type=int, default=2400)
ap.add_argument("--height", type=int, default=1500)
ap.add_argument("--exposure", type=float, default=0.6)
ap.add_argument("--lamp", type=float, default=80.0)
ap.add_argument("--emit", type=float, default=1.0)
ap.add_argument("--nosave", action="store_true")
ap.add_argument("--cpu", action="store_true")
ap.add_argument("--bougie", type=float, default=0.9)
ap.add_argument("--fstop", type=float, default=5.6)
ap.add_argument("--simple", action="store_true")
args = ap.parse_args(argv)

# Plan : x, hauteur, z (mètres, repère du plan). Même liste que la 3D web.
# ev_photo : correction supplémentaire du mode photo (0.25 par défaut) ; point : distance de mise au point (m).
# ev : exposition ajoutée à --exposure pour les vues plus sombres que la salle.
CX, CZ = 10.2, 7.4
VIEWS = {
    "entree1":    dict(pos=(13.35, 1.62, 7.9),  tgt=(7.6, 1.05, 7.75)),
    "bar":        dict(pos=(9.7, 1.7, 8.3),     tgt=(5.2, 1.3, 8.4), ev=0.35, ev_photo=0.45),
    "barman":     dict(pos=(5.55, 1.65, 8.9),   tgt=(12.5, 1.0, 7.6)),
    "entree2":    dict(pos=(7.6, 1.6, 9.75),    tgt=(13.5, 1.1, 6.3)),
    "fond":       dict(pos=(16.2, 1.65, 5.35),  tgt=(9.0, 0.9, 8.3)),
    "banquettes": dict(pos=(12.6, 1.55, 7.75),  tgt=(7.0, 1.0, 7.6)),
    "table":      dict(pos=(10.75, 1.28, 8.25), tgt=(9.65, 0.80, 9.25), fov=38, point=1.45, ev_photo=-0.35),
    "facade":     dict(pos=(22.6, 1.7, 16.2),   tgt=(13.6, 2.9, 8.6)),
    "wc":         dict(pos=(7.33, 1.5, 4.8),    tgt=(5.39, 1.35, 4.45), fov=72),
    "wcCave":     dict(pos=(5.75, 1.55, 4.75),  tgt=(7.39, 1.6, 4.0),   fov=72),
}

def plan_to_blender(p):
    x, h, z = p
    return Vector((x - CX, -(z - CZ), h))

# ---------------------------------------------------------------- scène
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
scene = bpy.context.scene

# ---------------------------------------------------------------- matières
def bsdf_of(mat):
    if not mat or not mat.use_nodes:
        return None
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            return n
    return None

def setin(node, names, value):
    for name in (names if isinstance(names, (list, tuple)) else [names]):
        if name in node.inputs:
            try:
                node.inputs[name].default_value = value
            except Exception:
                pass
            return True
    return False

def base_name(mat):
    # « leather.001 » -> « leather »
    return mat.name.split(".")[0]

EMIT = {  # nom de la matière : force d'émission (×args.emit)
    "backlit": 6.0, "opal": 5.0, "cove": 10.0, "ledUp": 12.0,
    "awningText": 4.0, "flame": 20.0, "globe": 6.0, "crystal": 1.0,
}
GLASS = {"glassBar": (1, 1, 1), "glassware": (0.95, 0.98, 0.98), "glass": (0.85, 0.92, 0.94)}

for mat in bpy.data.materials:
    b = bsdf_of(mat)
    if not b:
        continue
    n = base_name(mat)
    # pas de « fausse lumière » : le plafond était légèrement émissif dans la 3D web
    if n not in EMIT:
        setin(b, ["Emission Strength"], 0.0)
    else:
        setin(b, ["Emission Strength"], EMIT[n] * args.emit)
    if n in GLASS:
        setin(b, ["Base Color"], (*GLASS[n], 1))
        setin(b, ["Transmission Weight", "Transmission"], 1.0)
        setin(b, ["Roughness"], 0.02)
        setin(b, ["IOR"], 1.5)
        setin(b, ["Alpha"], 1.0)
    elif n.startswith("bottle"):
        setin(b, ["Transmission Weight", "Transmission"], 0.9)
        setin(b, ["Roughness"], 0.05)
        setin(b, ["IOR"], 1.5)
        setin(b, ["Alpha"], 1.0)
    elif n == "mirror":
        setin(b, ["Base Color"], (0.92, 0.9, 0.86, 1))
        setin(b, ["Metallic"], 1.0)
        setin(b, ["Roughness"], 0.02)
    elif n == "silver":
        setin(b, ["Base Color"], (0.86, 0.86, 0.88, 1))
        setin(b, ["Metallic"], 1.0)
        setin(b, ["Roughness"], 0.14)
    elif n == "brass":
        setin(b, ["Base Color"], (0.78, 0.55, 0.25, 1))
        setin(b, ["Metallic"], 1.0)
        setin(b, ["Roughness"], 0.22)
    elif n in ("rossoBar", "rosso", "granite", "blackTop", "marbleBlack", "whiteMarble", "piano", "wcLacquer"):
        setin(b, ["Coat Weight", "Clearcoat"], 0.6)
        setin(b, ["Coat Roughness", "Clearcoat Roughness"], 0.04)
    elif n in ("leather",):
        setin(b, ["Roughness"], 0.55)
        setin(b, ["Coat Weight", "Clearcoat"], 0.15)
    elif n in ("boucle", "velvet", "curtain"):
        setin(b, ["Sheen Weight", "Sheen"], 1.0)
        setin(b, ["Sheen Roughness"], 0.4)
    elif n == "carpet":
        setin(b, ["Roughness"], 1.0)
        setin(b, ["Sheen Weight", "Sheen"], 0.4)
    # aucune transparence parasite sur les matières opaques
    if n not in GLASS and not n.startswith("bottle") and n != "crystal":
        setin(b, ["Alpha"], 1.0)

# ---------------------------------------------------------------- lumières
# l'import convertit les intensités three.js en puissances trop faibles :
# on garde leurs proportions et on fixe la plus forte à --lamp watts
points = [ob for ob in scene.objects if ob.type == "LIGHT" and ob.data.type == "POINT"]
emax = max([ob.data.energy for ob in points] + [1e-9])
for ob in points:
    ob.data.energy = args.lamp * ob.data.energy / emax
    ob.data.shadow_soft_size = 0.06
    if hasattr(ob.data, "use_custom_distance"):
        ob.data.use_custom_distance = False
print(len(points), "lampes")

# halo derrière le miroir rond : anneau lumineux invisible à la caméra, qui éclaire le papier peint
for ob in list(scene.objects):
    if ob.type != "MESH" or not ob.material_slots:
        continue
    if not any(s.material and base_name(s.material) == "mirror" for s in ob.material_slots):
        continue
    dims = ob.dimensions
    big, small = max(dims), min(dims)
    if not (0.7 < big < 1.1 and small < 0.08):
        continue
    corners = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    center = sum(corners, Vector()) / 8
    axis = [i for i in range(3) if dims[i] == small][0]
    bpy.ops.mesh.primitive_torus_add(major_radius=big / 2 + 0.04, minor_radius=0.015,
                                     location=center)
    ring = bpy.context.active_object
    ring.name = "halo_miroir"
    ring.rotation_mode = "QUATERNION"
    ring.rotation_quaternion = (ob.matrix_world.to_quaternion() @
                                Vector([1 if i == axis else 0 for i in range(3)])).to_track_quat("Z", "Y")
    m = bpy.data.materials.new("halo_miroir")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.72, 0.42, 1)
    em.inputs["Strength"].default_value = 25.0 * args.emit
    outn = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], outn.inputs[0])
    ring.data.materials.append(m)
    ring.visible_camera = False
    ring.visible_glossy = False

# ---------------------------------------------------------------- passage « photo »
if not args.simple:
    sys.path.insert(0, HERE)
    import realisme
    bpy.context.view_layer.update()
    realisme.appliquer(emit=args.emit, bougie=args.bougie)

# ---------------------------------------------------------------- monde & rendu
world = bpy.data.worlds.new("nuit")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.02, 0.022, 0.035, 1)
bg.inputs["Strength"].default_value = 0.6

scene.render.engine = "CYCLES"
cy = scene.cycles
cy.samples = args.samples
cy.use_denoising = True
try:
    cy.denoiser = "OPENIMAGEDENOISE"
except Exception:
    pass
cy.max_bounces = 10
cy.transmission_bounces = 12
cy.transparent_max_bounces = 16
cy.caustics_reflective = False
cy.caustics_refractive = False
cy.sample_clamp_indirect = 10.0

if not args.cpu:
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                if any(d.type == dev_type for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = True
                    cy.device = "GPU"
                    print("Cycles : GPU", dev_type)
                    break
            except Exception:
                continue
    except Exception as e:
        print("GPU indisponible, CPU utilisé :", e)

scene.render.resolution_x = args.width
scene.render.resolution_y = args.height
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
vs = scene.view_settings
for vt in ("AgX", "Filmic"):
    try:
        vs.view_transform = vt
        break
    except Exception:
        continue
for look in (("AgX - Medium High Contrast", "Medium High Contrast") if args.simple else
             ("AgX - High Contrast", "High Contrast")):
    try:
        vs.look = look
        break
    except Exception:
        continue
vs.exposure = args.exposure

# ---------------------------------------------------------------- caméras & rendus
os.makedirs(OUT, exist_ok=True)
cams = {}
for vid, v in VIEWS.items():
    cd = bpy.data.cameras.new("cam_" + vid)
    cd.sensor_fit = "VERTICAL"
    cd.angle_y = math.radians(v.get("fov", 45))
    cd.clip_start = 0.05
    co = bpy.data.objects.new("cam_" + vid, cd)
    scene.collection.objects.link(co)
    p, t = plan_to_blender(v["pos"]), plan_to_blender(v["tgt"])
    co.location = p
    co.rotation_mode = "QUATERNION"
    co.rotation_quaternion = (t - p).to_track_quat("-Z", "Y")
    if not args.simple:
        realisme.appareil(co, p, t, v.get("fov", 45), args.fstop, v.get("point"))
    cams[vid] = co
if not args.simple:
    realisme.objectif(scene)

if not args.nosave:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "la-mangeoire.blend"))
    print("Fichier Blender :", os.path.join(HERE, "la-mangeoire.blend"))

for vid in [v.strip() for v in args.views.split(",") if v.strip()]:
    if vid not in cams:
        print("Vue inconnue :", vid)
        continue
    scene.camera = cams[vid]
    bg.inputs["Strength"].default_value = 2.0 if vid == "facade" else 0.6
    vs.exposure = args.exposure + VIEWS[vid].get("ev", 0.0) + (0 if args.simple else VIEWS[vid].get("ev_photo", 0.25))
    scene.render.filepath = os.path.join(OUT, vid + ".png")
    print("Rendu", vid, "...")
    bpy.ops.render.render(write_still=True)
    if not args.simple:
        realisme.grain(scene.render.filepath)
    print("OK", scene.render.filepath)
