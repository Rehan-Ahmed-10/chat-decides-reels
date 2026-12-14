"""Ezhuthachan vs George Washington: claymation-style 3D comedy, rendered with Blender Cycles.
Run: bvenv/bin/python scene3d.py <out_dir> <first_frame> <last_frame> [res_x res_y samples]"""
import bpy, math, sys, os, random
from mathutils import Vector

FPS = 12
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = args[0]
FLIST = [int(x) for x in args[1].split(",")] if "," in args[1] else None
F0, F1 = (0, 0) if FLIST else (int(args[1]), int(args[2]))
RX, RY, SAMPLES = (int(args[3]), int(args[4]), int(args[5])) if len(args) > 5 else (540, 960, 10)
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ------------------------------------------------------------------ helpers
MATS = {}
def mat(name, rgb, rough=0.55, emit=0.0):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*rgb, 1); b.inputs["Emission Strength"].default_value = emit
    MATS[name] = m; return m

def _fin(o, m, parent, smooth=True):
    if m: o.data.materials.append(m)
    if smooth and hasattr(o.data, "polygons"):
        for p in o.data.polygons: p.use_smooth = True
    if parent: o.parent = parent
    return o

def sphere(loc, scale, m, parent=None, seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, location=loc)
    o = bpy.context.object; o.scale = scale if isinstance(scale, tuple) else (scale,) * 3
    return _fin(o, m, parent)

def cyl(loc, r, depth, m, parent=None, rot=(0, 0, 0), verts=32, r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=depth, location=loc, rotation=rot)
    return _fin(bpy.context.object, m, parent)

def box(loc, size, m, parent=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.scale = size
    return _fin(o, m, parent, smooth=False)

def torus(loc, R, r, m, parent=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=loc, rotation=rot)
    return _fin(bpy.context.object, m, parent)

def empty(loc, parent=None, name="e"):
    bpy.ops.object.empty_add(location=loc); o = bpy.context.object; o.name = name
    if parent: o.parent = parent
    return o

def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

def seg(t, a, b):
    return max(0.0, min(1.0, (t - a) / (b - a)))

# ------------------------------------------------------------------ materials
SKIN_E = mat("skinE", (0.42, 0.22, 0.12)); SKIN_W = mat("skinW", (0.9, 0.68, 0.56))
WHITE = mat("white", (0.92, 0.9, 0.85)); GOLD = mat("gold", (0.85, 0.6, 0.12), 0.3)
BLUE = mat("coat", (0.05, 0.12, 0.38)); CREAM = mat("cream", (0.9, 0.85, 0.7)); BLACK = mat("black", (0.02, 0.02, 0.02), 0.3)
EYEW = mat("eyew", (1, 1, 1), 0.15); GREEN = mat("parrot", (0.1, 0.65, 0.15)); RED = mat("red", (0.85, 0.08, 0.05))
WOOD = mat("wood", (0.35, 0.2, 0.08)); LEAF = mat("leaf", (0.83, 0.72, 0.45)); WATER = mat("water", (0.05, 0.35, 0.6), 0.08)
PALM = mat("palm", (0.15, 0.5, 0.12)); TRUNK = mat("trunk", (0.45, 0.32, 0.18)); COCO = mat("coco", (0.3, 0.18, 0.08))
CHERRY = mat("cherryleaf", (0.2, 0.55, 0.2)); STEEL = mat("steel", (0.6, 0.62, 0.65), 0.2); INK = mat("ink", (0.01, 0.01, 0.05), 0.1)
STAR = mat("star", (1, 0.85, 0.1), 0.3, emit=2.0); WIGM = mat("wig", (0.96, 0.95, 0.93), 0.8)

# ------------------------------------------------------------------ stage
sphere((0, 0, -50), (60, 60, 50), mat("floor", (0.55, 0.45, 0.35)))      # big curved floor
box((-3.2, 5, 6), (6.4, 0.2, 14), mat("bgK", (0.25, 0.55, 0.3)))           # Kerala backdrop (green)
box((3.2, 5, 6), (6.4, 0.2, 14), mat("bgU", (0.12, 0.2, 0.5)))             # USA backdrop (blue)
for i in range(7):                                                         # red/white stripes on US side
    box((4.4, 4.85, 0.6 + i * 0.62), (4.0, 0.05, 0.31), RED if i % 2 == 0 else WHITE)
for i in range(3):
    for j in range(3): sphere((1.2 + i * 0.4, 4.85, 3.8 + j * 0.4), 0.08, mat("starw", (1, 1, 1)))
def palm_tree(x, z0, h, parent=None, name="palm"):
    root = empty((x, 0, z0), parent, name)
    tr = cyl((0, 0, h / 2), 0.12, h, TRUNK, root, verts=12, r2=0.08); tr.name = name + "_trunk"
    crown = empty((0, 0, h), root, name + "_crown")
    for k in range(7):
        a = k / 7 * 2 * math.pi
        lf = cyl((0.55 * math.cos(a), 0.55 * math.sin(a), -0.1), 0.18, 1.2, PALM, crown, rot=(math.pi / 2 + 0.5, 0, a + math.pi / 2), verts=8, r2=0.01)
        lf.scale = (1, 0.35, 1)
    return root
for x in (-5.5, -4.0, -2.2):
    r = palm_tree(x, 0, 3.4 + (x % 1), name=f"bgpalm{x}"); r.location.y = 4.6
# podium label blocks
PODS = [box((-1.4, -0.2, 0.1), (1.6, 1.2, 0.2), mat("podK", (0.8, 0.5, 0.15))),
        box((1.4, -0.2, 0.1), (1.6, 1.2, 0.2), mat("podU", (0.6, 0.62, 0.7)))]

# ------------------------------------------------------------------ characters
def face(head, skin, r, eyes_dy=0.07):
    parts = {}
    for side in (-1, 1):
        sphere((side * 0.13, -r * 0.86, eyes_dy), (0.1, 0.07, 0.11), EYEW, head)
        parts[f"pupil{side}"] = sphere((side * 0.13, -r * 0.86 - 0.07, eyes_dy), 0.045, BLACK, head)
        sphere((side * r * 0.98, 0, 0), (0.06, 0.1, 0.12), skin, head)    # ears
    sphere((0, -r - 0.02, -0.04), (0.08, 0.09, 0.08), skin, head)          # nose
    parts["mouth"] = sphere((0, -r * 0.88, -0.17), (0.11, 0.03, 0.035), mat("mouth", (0.35, 0.05, 0.05)), head)
    return parts

def arm(parent, side, loc, sleeve, skin, length=0.72):
    piv = empty(loc, parent, f"arm{side}")
    cyl((0, 0, -length / 2), 0.1, length, sleeve, piv, verts=16)
    hand = sphere((0, 0, -length - 0.02), 0.12, skin, piv)
    return piv, hand

# Ezhuthachan: white mundu, shawl, bald with grey tuft, sandal marks, white beard; parrot on shoulder
E = {}
E["root"] = empty((-1.4, -0.2, 0.2), name="E_root")
E["body"] = empty((0, 0, 0), E["root"], "E_body")
cyl((0, 0, 0.55), 0.42, 1.1, WHITE, E["body"], r2=0.36)                                   # mundu
box((0, -0.2, 0.75), (0.06, 0.02, 0.7), GOLD, E["body"])                                    # kasavu border stripe
for s in (-1, 1): sphere((s * 0.17, -0.1, 0.03), (0.12, 0.2, 0.06), SKIN_E, E["body"])      # feet
sphere((0, 0, 1.38), (0.44, 0.34, 0.5), SKIN_E, E["body"])                                  # bare torso
box((0, -0.05, 1.4), (0.14, 0.72, 0.95), WHITE, E["body"], rot=(0, 0.6, 0))                 # shawl
E["head"] = empty((0, 0, 2.05), E["body"], "E_head")
sphere((0, 0, 0), 0.38, SKIN_E, E["head"])
sphere((0, 0.27, 0.27), 0.1, mat("grey", (0.75, 0.75, 0.75)), E["head"])                   # kudumi tuft
sphere((0, -0.2, -0.3), (0.27, 0.18, 0.22), WHITE, E["head"])                                # beard
for k in (-1, 0, 1): box((0, -0.36, 0.2 + k * 0.05), (0.2, 0.02, 0.02), WHITE, E["head"])   # sandal paste lines
E.update(face(E["head"], SKIN_E, 0.38))
E["mouth"].hide_render = True
E["armL"], E["handL"] = arm(E["body"], -1, (-0.48, 0, 1.6), SKIN_E, SKIN_E)
E["armR"], E["handR"] = arm(E["body"], 1, (0.48, 0, 1.6), SKIN_E, SKIN_E)
E["ola"] = box((0, -0.12, -0.8), (0.75, 0.16, 0.015), LEAF, E["armL"], rot=(0.3, 0, 0))     # palm-leaf manuscript
E["narayam"] = cyl((0, -0.12, -0.7), 0.015, 0.4, STEEL, E["armR"], rot=(0.6, 0, 0))         # iron stylus

# Parrot (the kilippattu narrator)
P = {}
P["root"] = empty((-0.95, -0.2, 2.0), name="P_root")
sphere((0, 0, 0), (0.15, 0.13, 0.2), GREEN, P["root"])
P["head"] = sphere((0, -0.05, 0.22), 0.11, GREEN, P["root"])
cyl((0, -0.17, 0.2), 0.04, 0.1, RED, P["root"], rot=(math.pi / 2 + 0.4, 0, 0), verts=12, r2=0.0)
for s in (-1, 1): sphere((s * 0.06, -0.12, 0.26), 0.025, BLACK, P["root"])
cyl((0, 0.12, -0.22), 0.07, 0.35, GREEN, P["root"], rot=(0.5, 0, 0), verts=12, r2=0.0)
P["wingL"] = sphere((-0.14, 0.02, 0.02), (0.04, 0.1, 0.16), mat("wing", (0.05, 0.45, 0.1)), P["root"])
P["wingR"] = sphere((0.14, 0.02, 0.02), (0.04, 0.1, 0.16), mat("wing", (0.05, 0.45, 0.1)), P["root"])

# George Washington: blue coat, cream breeches, white wig, tricorn hat
G = {}
G["root"] = empty((1.4, -0.2, 0.2), name="G_root")
G["body"] = empty((0, 0, 0), G["root"], "G_body")
for s in (-1, 1):
    cyl((s * 0.16, 0, 0.32), 0.12, 0.6, CREAM, G["body"], verts=16)
    sphere((s * 0.16, -0.08, 0.05), (0.13, 0.22, 0.08), BLACK, G["body"])
cyl((0, 0, 1.15), 0.4, 1.1, BLUE, G["body"], r2=0.36)                                       # coat
for k in range(5): sphere((0, -0.37 - 0.005 * k, 0.8 + k * 0.17), 0.04, GOLD, G["body"])
sphere((0, -0.25, 1.68), (0.17, 0.1, 0.14), WHITE, G["body"])                               # cravat
G["head"] = empty((0, 0, 2.05), G["body"], "G_head")
sphere((0, 0, 0), 0.36, SKIN_W, G["head"])
G.update(face(G["head"], SKIN_W, 0.36))
G["wig"] = empty((0, 0, 0), G["head"], "G_wig")
sphere((0, 0.05, 0.08), (0.39, 0.38, 0.36), WIGM, G["wig"])                                 # wig cap
for s in (-1, 1):
    for k in range(2): torus((s * 0.36, 0.02, -0.02 - k * 0.14), 0.07, 0.045, WIGM, G["wig"], rot=(0, math.pi / 2, 0))
sphere((0, 0.38, -0.1), (0.1, 0.12, 0.18), WIGM, G["wig"])
for s in (-1, 1): sphere((s * 0.07, 0.43, 0.02), 0.06, BLACK, G["wig"])                     # black bow
G["hat"] = empty((0, 0, 0.36), G["wig"], "G_hat")
cyl((0, 0, 0), 0.55, 0.1, BLACK, G["hat"], verts=3, rot=(0, 0, math.pi / 2))
sphere((0, 0, 0.08), (0.3, 0.3, 0.18), BLACK, G["hat"])
G["armL"], G["handL"] = arm(G["body"], -1, (-0.47, 0, 1.6), BLUE, SKIN_W)
G["armR"], G["handR"] = arm(G["body"], 1, (0.47, 0, 1.6), BLUE, SKIN_W)
G["quill"] = cyl((0, -0.1, -0.95), 0.05, 0.5, WHITE, G["armR"], rot=(0.4, 0, 0), verts=12, r2=0.005)
G["hatchet"] = empty((0, -0.05, -0.75), G["armR"], "hatchet")
cyl((0, 0, 0.1), 0.03, 0.7, WOOD, G["hatchet"], verts=10)
box((0.12, 0, 0.42), (0.22, 0.03, 0.16), STEEL, G["hatchet"])

# ------------------------------------------------------------------ round props
R1 = [box((-1.4, -0.85, 0.75), (1.2, 0.5, 0.06), WOOD), box((1.4, -0.85, 0.75), (1.2, 0.5, 0.06), WOOD)]
for x in (-1.9, -0.9, 0.9, 1.9): R1.append(box((x, -0.85, 0.4), (0.07, 0.07, 0.7), WOOD))
PAPER = box((1.4, -0.85, 0.79), (0.5, 0.35, 0.01), mat("paper", (0.97, 0.95, 0.88))); R1.append(PAPER)
INKBLOT = sphere((1.4, -0.85, 0.8), (0.3, 0.25, 0.015), INK); R1.append(INKBLOT)
LEAVES = []
for k in range(14):
    LEAVES.append(box((-1.4, -0.85, 0.8 + 0.02 * k), (0.75, 0.16, 0.012), LEAF, rot=(0, 0, random.uniform(-0.3, 0.3))))
R1 += LEAVES

R2 = [box((0, 0, 0.12), (12, 14, 0.06), WATER)]
EB = empty((-1.4, 0, 0.2), name="E_boat"); GB = empty((1.4, 0, 0.2), name="G_boat")
cyl((0, 0.6, 0.1), 0.35, 3.2, mat("snakeboat", (0.12, 0.08, 0.05)), EB, rot=(math.pi / 2, 0, 0), verts=24).scale = (1.4, 0.4, 1)
cyl((0, 2.25, 0.75), 0.12, 1.3, mat("snakeboat", (0.12, 0.08, 0.05)), EB, rot=(-0.4, 0, 0), verts=12, r2=0.03)   # raised stern
box((0, 0, 0.1), (1.0, 1.5, 0.3), WOOD, GB)
OARP = empty((0.3, -0.4, 0.4), EB, "oar")
cyl((0, 0, -0.3), 0.03, 1.0, WOOD, OARP, rot=(0.3, 0, 0), verts=8)
R2 += [EB, GB] + list(EB.children_recursive) + list(GB.children_recursive)

CT = empty((2.9, 0.4, 0.2), name="cherry")
cyl((0, 0, 1.0), 0.12, 2.0, TRUNK, CT, verts=12)
sphere((0, 0, 2.2), (0.75, 0.75, 0.65), CHERRY, CT)
for k in range(9):
    a = k * 0.7; sphere((0.6 * math.cos(a), -0.5 * abs(math.sin(a)) - 0.2, 2.0 + 0.4 * math.sin(k)), 0.08, RED, CT)
PT = palm_tree(-2.9, 0.2, 3.6, name="growpalm"); PT.location.y = 0.4
COCONUT = sphere((-2.9, 0.4, 3.7), 0.17, COCO)
SEED = sphere((-2.4, -0.5, 0.25), 0.12, COCO)
R3 = [CT, PT, COCONUT, SEED] + list(CT.children_recursive) + list(PT.children_recursive)

STARS = [sphere((0, 0, 0), 0.06, STAR) for _ in range(5)]
ZZZ = []

# ------------------------------------------------------------------ camera & light
bpy.ops.object.camera_add(location=(0, -10.5, 2.4)); cam = bpy.context.object; sc.camera = cam
cam.data.lens = 38; cam.data.sensor_fit = 'VERTICAL'
tgt = empty((0, 0, 1.7), name="camtgt")
c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
bpy.ops.object.light_add(type='SUN', location=(4, -6, 8)); sun = bpy.context.object; sun.data.energy = 3.2
sun.rotation_euler = (0.75, 0.25, 0.5); sun.data.angle = 0.2
bpy.ops.object.light_add(type='AREA', location=(-4, -5, 4)); a = bpy.context.object; a.data.energy = 500; a.data.size = 4
a.rotation_euler = (1.0, -0.6, 0)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.82, 0.95, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.6

sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 1; sc.cycles.transparent_max_bounces = 2
sc.render.resolution_x, sc.render.resolution_y = RX, RY; sc.render.film_transparent = False
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'

# ------------------------------------------------------------------ choreography
def show(objs, on):
    for o in objs: o.hide_render = not on

def look(ch, dx, dz=0.0):
    for side in (-1, 1):
        p = ch[f"pupil{side}"]; p.location.x = side * 0.13 + dx * 0.05; p.location.z = 0.07 + dz * 0.04

def mouth(ch, open_):
    ch["mouth"].scale = (0.11, 0.03, 0.035 + 0.09 * open_)

def bob(ch, t, amt=0.03, sp=3.0, ph=0.0):
    ch["body"].location.z = abs(math.sin(t * sp + ph)) * amt

ROUND = [(0, 3.5), (3.5, 14), (14, 24.5), (24.5, 36), (36, 41)]

def pose(t):
    random.seed(int(t * FPS))
    # defaults
    for ch in (E, G):
        ch["root"].rotation_euler = (0, 0, 0); ch["body"].rotation_euler = (0, 0, 0); ch["body"].location = (0, 0, 0)
        ch["head"].rotation_euler = (0, 0, 0); ch["armL"].rotation_euler = (0, 0, 0); ch["armR"].rotation_euler = (0, 0, 0)
        look(ch, 0); mouth(ch, 0.1)
    E["root"].location = (-1.4, -0.2, 0.2); G["root"].location = (1.4, -0.2, 0.2)
    G["wig"].location = (0, 0, 0); G["wig"].rotation_euler = (0, 0, 0); G["wig"].parent = G["head"]
    P["root"].location = (-0.95, -0.2, 2.2); P["root"].rotation_euler = (0, 0, 0)
    for wgt in (P["wingL"], P["wingR"]): wgt.rotation_euler = (0, 0, 0)
    show(R1, False); show(R2, False); show(R3, False); show(STARS, False)
    E["ola"].hide_render = False; E["narayam"].hide_render = False
    G["quill"].hide_render = True; G["hatchet"].hide_render = True
    tgt.location = (0, 0, 1.7); cam.location = (0, -10.5, 2.4); cam.data.lens = 26
    show(PODS, True)

    if t < 3.5:   # ---------------- intro: salute vs namaskaram, parrot hops
        bob(E, t); bob(G, t, ph=1)
        k = ease(seg(t, 1.0, 1.6))
        E["armL"].rotation_euler = (-1.2 * k, 0, 0.5 * k); E["armR"].rotation_euler = (-1.2 * k, 0, -0.5 * k)   # hands together
        G["armR"].rotation_euler = (0, 2.4 * k, 0); G["head"].rotation_euler = (0, 0.15 * k, 0)             # salute
        P["root"].location.z = 2.2 + abs(math.sin(t * 8)) * 0.15
        look(E, 1); look(G, -1)
        mouth(E, 0.3 * k); mouth(G, 0.3 * k)
        cam.location = (0, -10.5 + 1.5 * (1 - ease(seg(t, 0, 1.5))), 2.4)

    elif t < 14:  # ---------------- round 1: writing
        lt = t - 3.5
        show(R1, True)
        for i, lf in enumerate(LEAVES):   # palm leaves pile up fast, some fly off
            appear = 1.0 + i * 0.45
            lf.hide_render = lt < appear
            if lt > appear and i % 3 == 2:
                fly = lt - appear
                lf.location = (-1.4 - fly * 1.2, -0.85 - fly * 0.4, 0.8 + 0.02 * i + 2.0 * fly - 2.5 * fly * fly)
                lf.rotation_euler = (fly * 4, fly * 3, fly * 5)
            elif lt > appear:
                lf.location = (-1.4, -0.85, 0.8 + 0.02 * i); lf.rotation_euler = (0, 0, 0.3 * math.sin(i))
        E["armR"].rotation_euler = (-1.1 + 0.25 * math.sin(t * 40), 0, -0.3 + 0.2 * math.cos(t * 37))   # blur-fast writing
        E["armL"].rotation_euler = (-1.0, 0, 0.3)
        E["head"].rotation_euler = (0.25, 0, 0)
        look(E, 0, -1); mouth(E, 0.05)
        P["root"].location = (-0.95, -0.2, 2.2 + abs(math.sin(t * 10)) * 0.2)          # parrot reads aloud, bouncing
        P["head"].scale = (0.11, 0.11, 0.11 + 0.03 * abs(math.sin(t * 14)))
        G["quill"].hide_render = False
        G["armR"].rotation_euler = (-1.1 + 0.08 * math.sin(t * 2), 0, 0.1)          # slow careful writing
        G["head"].rotation_euler = (0.25, 0, 0); look(G, 0, -1)
        inkk = ease(seg(lt, 6.5, 7.5))
        INKBLOT.scale = (0.05 + 0.3 * inkk, 0.04 + 0.25 * inkk, 0.015); INKBLOT.hide_render = inkk <= 0
        if lt > 6.5:   # ink disaster: Washington stares at Ezhuthachan's pile in shock
            G["head"].rotation_euler = (0, 0, 0.5); look(G, -1); mouth(G, 0.9)
            G["armR"].rotation_euler = (-0.3, 0, 0)
        if lt > 8.0: E["head"].rotation_euler = (0, 0, -0.3); look(E, 1); mouth(E, 0.4)
        tgt.location = (0, 0, 1.4); cam.location = (0, -9.2, 3.2); cam.data.lens = 28

    elif t < 24.5:  # ---------------- round 2: boat race
        lt = t - 14
        show(R2, True); show(PODS, False); E["ola"].hide_render = True; E["narayam"].hide_render = True
        e_prog = min(1, ease(lt / 3.0) * 0.6) if lt < 5 else 0.6                       # fast start then parrot sleeps
        g_prog = ease(seg(lt, 1.0, 9.0))
        ey = 4.2 - 4.4 * e_prog; gy = 4.2 - 4.4 * g_prog
        EB.location = (-1.4, ey, 0.2); GB.location = (1.4, gy, 0.2)
        E["root"].location = (-1.4, ey - 0.3, 0.35); G["root"].location = (1.4, gy, 0.55)
        for ch, ph in ((E, 0), (G, 1)): ch["body"].rotation_euler = (0, 0.05 * math.sin(t * 3 + ph), 0)
        G["armR"].rotation_euler = (-1.6, 0, 0.2); G["head"].rotation_euler = (-0.1, 0, 0)  # heroic pointing pose
        G["armL"].rotation_euler = (0, 0, 0.3)
        P["root"].location = (-1.1, ey - 1.0, 1.0)                                      # parrot rowing at front
        sleeping = lt > 4.5
        OARP.rotation_euler = (0.8 * math.sin(t * 14) if not sleeping else 0.2, 0, 0)
        if sleeping:
            P["root"].rotation_euler = (0.6, 0, 0.4); P["head"].scale = (0.11, 0.11, 0.09)
            E["armL"].rotation_euler = (0, 2.6, 0); E["armR"].rotation_euler = (0, -2.6, 0)   # arms up in despair
            mouth(E, 0.9); look(E, 0, 1)
        else:
            E["armL"].rotation_euler = (-0.8, 0, 0.2); look(E, 0, -0.5)
        if lt > 9: mouth(G, 0.7); G["armL"].rotation_euler = (0, 2.4, 0)                # victory
        tgt.location = (0, 1.5, 1.2); cam.location = (0, -9.5, 4.0); cam.data.lens = 26

    elif t < 36:   # ---------------- round 3: cherry tree vs coconut tree
        lt = t - 24.5
        show(R3, True); E["ola"].hide_render = True; E["narayam"].hide_render = True
        G["hatchet"].hide_render = lt > 3.5
        # Washington chops the cherry tree (0-3.5s)
        if lt < 3.5:
            G["root"].rotation_euler = (0, 0, -0.8)
            G["armR"].rotation_euler = (-1.2 + 1.0 * abs(math.sin(lt * 6)), 0, 0.6)
            CT.rotation_euler = (0, 0, 0)
        fall = ease(seg(lt, 2.5, 3.5))
        CT.rotation_euler = (0, -1.5 * fall, 0)                                     # falls away to the right
        if 3.5 <= lt < 5:
            G["armL"].rotation_euler = (0, 2.5, 0); G["armR"].rotation_euler = (0, -2.5, 0); mouth(G, 0.8)   # proud
        # Ezhuthachan plants a seed; coconut palm shoots up (4.5-7.5s)
        plant = ease(seg(lt, 4.0, 4.8))
        SEED.location = (-2.4, -0.5, 1.5 - 1.25 * plant); SEED.hide_render = lt < 4.0 or lt > 5.0
        E["armL"].rotation_euler = (-0.9 * (1 - plant), 0, 0.6) if lt < 5 else (0, 0, 0)
        grow = ease(seg(lt, 5.0, 7.5))
        PT.scale = (max(0.01, grow), max(0.01, grow), max(0.01, grow)); PT.hide_render = grow <= 0
        PT.location = (-2.9, 0.4, 0.2)
        PT.rotation_euler = (0, 0.35 * grow, 0)                                     # leans over toward Washington
        # coconut falls on Washington (7.5-8.3s)
        drop = seg(lt, 7.6, 8.4)
        top = Vector((-2.9 + 3.6 * math.sin(0.35 * grow) * 1.0, 0.4, 0.2 + 3.6 * math.cos(0.35 * grow)))
        headp = Vector((1.4, -0.2, 2.9))
        if lt < 7.6:
            COCONUT.location = top; COCONUT.hide_render = grow < 0.95
        elif lt < 8.4:
            p = top.lerp(headp, drop); p.z += 1.2 * math.sin(drop * math.pi); COCONUT.location = p
        else:
            bounce = lt - 8.4
            COCONUT.location = (1.4 + 1.5 * bounce, -0.6, max(0.37, 2.9 + 3 * bounce - 9 * bounce * bounce))
        if lt > 8.4:   # bonk: wig flies off, stars circle, parrot steals the wig
            G["head"].rotation_euler = (0.2 * math.sin(lt * 9), 0.2 * math.cos(lt * 7), 0)
            look(G, math.sin(lt * 10), math.cos(lt * 10)); mouth(G, 0.5)
            show(STARS, True)
            for k, s in enumerate(STARS):
                a = lt * 5 + k / 5 * 2 * math.pi
                s.location = (1.4 + 0.45 * math.cos(a), -0.2 + 0.45 * math.sin(a), 2.75)
            wf = seg(lt, 8.4, 9.4)
            wig_world = Vector((1.4 + 1.0 * wf, -0.2, 2.25 + 2.5 * math.sin(wf * math.pi) * (1 - 0.6 * wf) + 0.5 * wf))
            grab = ease(seg(lt, 9.4, 10.6))
            G["wig"].parent = None
            if lt < 9.4:
                G["wig"].location = wig_world; G["wig"].rotation_euler = (wf * 6, wf * 4, 0)
                P["root"].location = (-0.95, -0.2, 2.2)
            else:
                start = Vector((2.4, -0.2, 3.3)); P["root"].location = Vector((2.4 - 3.35 * grab, -0.2, 3.3 - 0.9 * grab + 0.6 * math.sin(grab * math.pi)))
                for wgt, s in ((P["wingL"], -1), (P["wingR"], 1)): wgt.rotation_euler = (0, s * 0.9 * abs(math.sin(lt * 18)), 0)
                G["wig"].location = P["root"].location + Vector((0, 0.02, 0.05)); G["wig"].scale = (0.45, 0.45, 0.45)
                G["wig"].rotation_euler = (0, 0, 0)
            E["head"].rotation_euler = (0, 0, -0.3); look(E, 1); mouth(E, 0.6)
        else:
            G["wig"].scale = (1, 1, 1)
        tgt.location = (0, 0.3, 1.9); cam.location = (0, -11.5, 2.8); cam.data.lens = 24

    else:          # ---------------- finale: parrot wears the wig, Ezhuthachan namaskaram, Washington dazed
        lt = t - 36
        show(R3, True); CT.rotation_euler = (0, -1.5, 0); PT.scale = (1, 1, 1); PT.rotation_euler = (0, 0.35, 0); PT.location = (-2.9, 0.4, 0.2)
        COCONUT.location = (2.8, -0.6, 0.37); SEED.hide_render = True
        G["hatchet"].hide_render = True; E["ola"].hide_render = True; E["narayam"].hide_render = True
        G["wig"].parent = None; G["wig"].location = Vector((-0.95, -0.15, 2.48)); G["wig"].scale = (0.45, 0.45, 0.45)
        G["wig"].rotation_euler = (0, 0, 0)
        E["armL"].rotation_euler = (-1.2, 0, 0.5); E["armR"].rotation_euler = (-1.2, 0, -0.5); mouth(E, 0.3)
        bob(E, t, 0.05, 4)
        P["root"].location.z = 2.2 + abs(math.sin(t * 6)) * 0.1
        show(STARS, True)
        for k, s in enumerate(STARS):
            a = t * 5 + k / 5 * 2 * math.pi
            s.location = (1.4 + 0.45 * math.cos(a), -0.2 + 0.45 * math.sin(a), 2.65)
        G["head"].rotation_euler = (0.15 * math.sin(t * 6), 0, 0.15 * math.cos(t * 5)); look(G, math.sin(t * 9), math.cos(t * 9))
        mouth(G, 0.4)
        cam.location = (0, -10.5 + 1.2 * ease(seg(lt, 0, 2)), 2.4)

TOTAL = 41.0
NF = int(TOTAL * FPS)
if __name__ == "__main__":
    for f in (FLIST or range(F0, min(F1, NF - 1) + 1)):
        path = f"{OUT}/f{f:04d}.png"
        if os.path.exists(path): continue
        pose(f / FPS)
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print("frame", f, flush=True)
