"""Zombie apocalypse decision reel: cinematic street scene rendered with Blender Cycles.
Run: bvenv/bin/python zombie3d.py <out_dir> <frames "a-b" or "1,5,9"> [res_x res_y samples]"""
import bpy, math, sys, os, random
from mathutils import Vector, Euler

FPS = 8
args = sys.argv[1:]
OUT = args[0]
if "-" in args[1]:
    a, b = args[1].split("-"); FRAMES = list(range(int(a), int(b) + 1))
else:
    FRAMES = [int(x) for x in args[1].split(",")]
RX, RY, SAMPLES = (int(args[2]), int(args[3]), int(args[4])) if len(args) > 4 else (540, 960, 24)
os.makedirs(OUT, exist_ok=True)
R = random.Random(11)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
sc.cycles.transmission_bounces = 2; sc.cycles.volume_bounces = 0
sc.cycles.volume_step_rate = 4.0
sc.render.resolution_x, sc.render.resolution_y = RX, RY
sc.render.film_transparent = False
sc.view_settings.view_transform = "AgX"
try: sc.view_settings.look = "AgX - Medium High Contrast"
except Exception: pass

# ------------------------------------------------------------------ materials
MATS = {}
def mat(name, rgb, rough=0.6, metal=0.0, emit=0.0, ecol=None):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*(ecol or rgb), 1)
        b.inputs["Emission Strength"].default_value = emit
    MATS[name] = m; return m

def node_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; return m, nt, nt.nodes, nt.links, nt.nodes["Principled BSDF"]

def building_mat(name, wall, seed):
    m, nt, N, L, b = node_mat(name)
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    add = N.new("ShaderNodeMath"); add.operation = "ADD"
    L.new(sep.outputs[0], add.inputs[0]); L.new(sep.outputs[1], add.inputs[1])
    comb = N.new("ShaderNodeCombineXYZ"); L.new(add.outputs[0], comb.inputs[0]); L.new(sep.outputs[2], comb.inputs[1])
    off = N.new("ShaderNodeVectorMath"); off.operation = "ADD"; off.inputs[1].default_value = (seed * 3.7, seed * 1.3, 0)
    L.new(comb.outputs[0], off.inputs[0])
    br = N.new("ShaderNodeTexBrick")
    br.offset = 0.0; br.squash_frequency = 1
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.55
    br.inputs["Brick Width"].default_value = 2.6
    br.inputs["Row Height"].default_value = 3.1
    br.inputs["Color1"].default_value = (0, 0, 0, 1); br.inputs["Color2"].default_value = (1, 1, 1, 1)
    br.inputs["Mortar"].default_value = (0, 0, 0, 1)
    L.new(off.outputs[0], br.inputs["Vector"])
    # window mask = 1 - mortar fac ; lit windows = random brick colour > 0.88
    inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    L.new(br.outputs["Fac"], inv.inputs[1])
    gt = N.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.94
    sepc = N.new("ShaderNodeSeparateColor"); L.new(br.outputs["Color"], sepc.inputs[0]); L.new(sepc.outputs[0], gt.inputs[0])
    lit = N.new("ShaderNodeMath"); lit.operation = "MULTIPLY"; L.new(inv.outputs[0], lit.inputs[0]); L.new(gt.outputs[0], lit.inputs[1])
    # grime noise on wall
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.6; nz.inputs["Detail"].default_value = 8
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = N.new("ShaderNodeMix"); ramp.data_type = "RGBA"
    ramp.inputs[6].default_value = (*[c * 0.45 for c in wall], 1); ramp.inputs[7].default_value = (*wall, 1)
    L.new(nz.outputs["Fac"], ramp.inputs[0])
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
    L.new(inv.outputs[0], mix.inputs[0]); L.new(ramp.outputs[2], mix.inputs[6]); mix.inputs[7].default_value = (0.01, 0.012, 0.015, 1)
    L.new(mix.outputs[2], b.inputs["Base Color"])
    rr = N.new("ShaderNodeMath"); rr.operation = "MULTIPLY_ADD"; rr.inputs[1].default_value = -0.75; rr.inputs[2].default_value = 0.9
    L.new(inv.outputs[0], rr.inputs[0]); L.new(rr.outputs[0], b.inputs["Roughness"])
    b.inputs["Emission Color"].default_value = (1.0, 0.55, 0.25, 1)
    es = N.new("ShaderNodeMath"); es.operation = "MULTIPLY"; es.inputs[1].default_value = 1.2
    L.new(lit.outputs[0], es.inputs[0]); L.new(es.outputs[0], b.inputs["Emission Strength"])
    return m

def road_mat():
    m, nt, N, L, b = node_mat("asphalt")
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.35; nz.inputs["Detail"].default_value = 6
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB"); L.new(nz.outputs["Fac"], cr.inputs[0])
    cr.color_ramp.elements[0].position = 0.45; cr.color_ramp.elements[0].color = (0.02, 0, 0, 1)   # puddles glossy
    cr.color_ramp.elements[1].position = 0.55; cr.color_ramp.elements[1].color = (0.55, 0, 0, 1)
    L.new(cr.outputs["Color"], b.inputs["Roughness"])
    fine = N.new("ShaderNodeTexNoise"); fine.inputs["Scale"].default_value = 40
    L.new(tc.outputs["Object"], fine.inputs["Vector"])
    col = N.new("ShaderNodeMix"); col.data_type = "RGBA"
    col.inputs[6].default_value = (0.018, 0.018, 0.02, 1); col.inputs[7].default_value = (0.05, 0.05, 0.052, 1)
    L.new(fine.outputs["Fac"], col.inputs[0]); L.new(col.outputs[2], b.inputs["Base Color"])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.15
    L.new(fine.outputs["Fac"], bump.inputs["Height"]); L.new(bump.outputs[0], b.inputs["Normal"])
    return m

def fire_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    N.remove(N["Principled BSDF"])
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (1.0, 0.38, 0.08, 1)
    em.inputs["Strength"].default_value = 7
    L.new(em.outputs[0], N["Material Output"].inputs["Surface"])
    return m

# ------------------------------------------------------------------ primitives
def _fin(o, m, parent=None, smooth=True, sub=0, bevel=0):
    if m: o.data.materials.append(m)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    if bevel:
        bm = o.modifiers.new("bv", "BEVEL"); bm.width = bevel; bm.segments = 2
    if sub:
        sm = o.modifiers.new("ss", "SUBSURF"); sm.levels = sub; sm.render_levels = sub
    if parent: o.parent = parent
    return o

def box(loc, size, m, parent=None, rot=(0, 0, 0), bevel=0, sub=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return _fin(o, m, parent, smooth=bool(sub or bevel), sub=sub, bevel=bevel)

def sphere(loc, scale, m, parent=None, seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, location=loc)
    o = bpy.context.object; o.scale = scale if isinstance(scale, tuple) else (scale,) * 3
    return _fin(o, m, parent)

def cyl(loc, r, depth, m, parent=None, rot=(0, 0, 0), verts=20, r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=depth, location=loc, rotation=rot)
    return _fin(bpy.context.object, m, parent)

def empty(loc, parent=None, rot=(0, 0, 0)):
    bpy.ops.object.empty_add(location=loc, rotation=rot); o = bpy.context.object
    if parent: o.parent = parent
    return o

def light(kind, loc, energy, rgb, size=0.2, rot=(0, 0, 0), spot=None):
    ld = bpy.data.lights.new(f"L{len(bpy.data.lights)}", kind); ld.energy = energy; ld.color = rgb
    if kind in ("POINT", "SPOT"): ld.shadow_soft_size = size
    if kind == "AREA": ld.size = size
    if spot: ld.spot_size = spot; ld.spot_blend = 0.6
    o = bpy.data.objects.new(ld.name, ld); o.location = loc; o.rotation_euler = rot
    sc.collection.objects.link(o); return o

# ------------------------------------------------------------------ world: dusk sky + fog
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
WN = world.node_tree.nodes; WL = world.node_tree.links
bg = WN["Background"]
grad_tc = WN.new("ShaderNodeTexCoord"); sepw = WN.new("ShaderNodeSeparateXYZ")
WL.new(grad_tc.outputs["Generated"], sepw.inputs[0])
wr = WN.new("ShaderNodeValToRGB"); WL.new(sepw.outputs[2], wr.inputs[0])
wr.color_ramp.elements[0].position = 0.5; wr.color_ramp.elements[0].color = (0.07, 0.028, 0.014, 1)  # burning horizon
wr.color_ramp.elements[1].position = 0.62; wr.color_ramp.elements[1].color = (0.004, 0.006, 0.011, 1)
WL.new(wr.outputs["Color"], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 1.0
world.mist_settings.start = 3; world.mist_settings.depth = 70; world.mist_settings.falloff = "LINEAR"
sc.view_layers[0].use_pass_mist = True
ng = bpy.data.node_groups.new("comp", "CompositorNodeTree"); sc.compositing_node_group = ng
rl = ng.nodes.new("CompositorNodeRLayers"); go = ng.nodes.new("NodeGroupOutput")
ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
ng.links.new(rl.outputs["Mist"], go.inputs[0])
MIST_MAT = bpy.data.materials.new("mistonly")

# moon-ish cool key from behind-left, warm fire glow from horde end
sun = light("SUN", (0, 0, 20), 0.25, (0.55, 0.65, 1.0), rot=(math.radians(60), 0, math.radians(200)))
sun.data.angle = math.radians(3)

# ------------------------------------------------------------------ ground
ROAD = road_mat()
box((0, 40, -0.05), (12, 140, 0.1), ROAD)
SIDEW = mat("sidewalk", (0.09, 0.09, 0.095), 0.75)
box((-8.0, 40, 0.07), (4.0, 140, 0.15), SIDEW)
MY0 = 22   # hole in the right sidewalk for the metro stairs
box((8.0, (-30 + MY0 - 2.5) / 2, 0.07), (4.0, MY0 - 2.5 + 30, 0.15), SIDEW)
box((8.0, (MY0 + 2.5 + 110) / 2, 0.07), (4.0, 110 - MY0 - 2.5, 0.15), SIDEW)
for xc, wd in ((6.3, 0.6), (9.6, 0.8)): box((xc, MY0, 0.07), (wd, 5.0, 0.15), SIDEW)
for s in (-1, 1):
    box((s * 6.05, 40, 0.07), (0.12, 140, 0.16), mat("curb", (0.16, 0.16, 0.16), 0.7))
LANE = mat("lane", (0.6, 0.5, 0.15), 0.6)
for k in range(24):
    box((0, -4 + k * 5, 0.002), (0.14, 2.6, 0.01), LANE)

# ------------------------------------------------------------------ buildings
walls = [(0.28, 0.26, 0.24), (0.22, 0.2, 0.19), (0.3, 0.25, 0.2), (0.2, 0.21, 0.23)]
for s in (-1, 1):
    y = -10
    i = 0
    while y < 110:
        w = R.uniform(8, 14); h = R.uniform(14, 40)
        mm = building_mat(f"bld{s}{i}", walls[i % 4], R.uniform(0, 10))
        box((s * (10.0 + 5), y + w / 2, h / 2), (10, w - 0.4, h), mm)
        # ground-floor shop shutter
        box((s * 10.02, y + w / 2, 1.6), (0.1, w - 2, 3.2), mat("shutter", (0.12, 0.13, 0.14), 0.4, 0.6))
        y += w; i += 1

# fire escape on left building (option B)
FE = mat("rust", (0.12, 0.06, 0.04), 0.55, 0.6)
FE_Y = 14
for lvl in range(6):
    z = 4 + lvl * 3.2
    box((-9.3, FE_Y, z), (1.3, 3.2, 0.06), FE)
    for yy in (-1.6, 1.6): box((-8.65, FE_Y + yy, z + 0.5), (0.05, 0.05, 1.0), FE)
    box((-8.65, FE_Y, z + 1.0), (0.05, 3.2, 0.05), FE)
    for k in range(9):
        box((-9.3, FE_Y - 1.5 + k * 0.17 + (lvl % 2) * 0.5, z + 0.2 + k * 0.33), (0.9, 0.08, 0.03), FE, rot=(0, 0, 0))
for yy in (-0.35, 0.35):  # drop ladder
    box((-8.7, FE_Y + yy, 2.2), (0.05, 0.05, 3.6), FE)
for k in range(10): box((-8.7, FE_Y, 0.6 + k * 0.35), (0.05, 0.7, 0.04), FE)
light("POINT", (-7.0, FE_Y, 6.5), 250, (0.7, 0.85, 1.0), 0.5)
light("POINT", (-7.0, FE_Y, 14.0), 250, (0.7, 0.85, 1.0), 0.5)

# metro entrance on right sidewalk (option C)
MY = 22
MG = mat("metal_rail", (0.15, 0.2, 0.17), 0.35, 0.8)
PIT = mat("tile", (0.12, 0.13, 0.12), 0.35)
box((7.8, MY + 1.0, -3.0), (2.8, 7.0, 0.1), PIT)                      # floor
for xx in (6.45, 9.15): box((xx, MY + 1.0, -1.45), (0.1, 7.0, 3.0), PIT)  # side walls
box((7.8, MY + 3.2, -1.45), (2.8, 0.1, 3.0), mat("tunnel", (0.01, 0.01, 0.012), 0.9))
for k in range(10):
    box((7.8, MY - 2.2 + k * 0.45, 0.0 - k * 0.27), (2.4, 0.45, 0.12), SIDEW)
for xx in (6.45, 9.15):
    box((xx, MY, 0.95), (0.06, 5.0, 0.06), MG)
    for k in range(6): box((xx, MY - 2.4 + k * 0.96, 0.5), (0.05, 0.05, 0.9), MG)
SIGN = mat("metro_sign", (0.02, 0.25, 0.1), 0.4, emit=1.5)
box((7.8, MY - 2.6, 2.3), (1.6, 0.12, 0.5), SIGN)
bpy.ops.object.text_add(location=(7.8, MY - 2.67, 2.3), rotation=(math.pi / 2, 0, 0))
tx = bpy.context.object; tx.data.body = "METRO"; tx.data.align_x = "CENTER"; tx.data.align_y = "CENTER"; tx.data.size = 0.36
tx.data.extrude = 0.005; tx.data.materials.append(mat("metro_txt", (1, 1, 1), 0.4, emit=8.0))
light("POINT", (7.8, MY + 1.5, -2.2), 40, (0.85, 0.95, 1.0), 0.4)
for xx in (7.1, 8.5): box((xx, MY - 2.6, 1.15), (0.08, 0.08, 2.0), MG)
light("POINT", (7.8, MY - 3.0, 2.2), 25, (0.2, 1.0, 0.45), 0.3)
light("POINT", (7.8, MY + 1.0, -1.5), 8, (0.2, 1.0, 0.45), 0.3)

# ------------------------------------------------------------------ cars
PAINTS = [(0.5, 0.03, 0.03), (0.04, 0.06, 0.12), (0.5, 0.5, 0.52), (0.08, 0.08, 0.08), (0.25, 0.22, 0.15)]
GLASS = mat("glass", (0.02, 0.025, 0.03), 0.05, 0.0)
TIRE = mat("tire", (0.015, 0.015, 0.015), 0.8)
CHAR = mat("charred", (0.02, 0.018, 0.016), 0.9)
def car(x, y, yaw, paint, burnt=False, lights=False):
    root = empty((x, y, 0), rot=(0, 0, yaw))
    pm = CHAR if burnt else mat(f"paint{paint}", PAINTS[paint], 0.25, 0.6)
    box((0, 0, 0.72), (1.85, 4.5, 0.7), pm, root, bevel=0.12)
    box((0, -0.25, 1.32), (1.6, 2.3, 0.6), pm if burnt else GLASS, root, bevel=0.1)
    box((0, -0.25, 1.64), (1.5, 2.0, 0.06), pm, root, bevel=0.03)
    for sx in (-0.88, 0.88):
        for sy in (-1.45, 1.45):
            cyl((sx, sy, 0.36), 0.36, 0.25, TIRE, root, rot=(0, math.pi / 2, 0))
    if lights:
        HL = mat("headlight", (1, 0.95, 0.85), 0.2, emit=30)
        for sx in (-0.65, 0.65):
            box((sx, -2.26, 0.85), (0.35, 0.04, 0.14), HL, root)
            l = light("SPOT", (sx, -2.4, 0.85), 220, (1, 0.93, 0.8), 0.05, spot=math.radians(55))
            l.parent = root; l.rotation_euler = (math.radians(87), 0, 0)
        TL = mat("taillight", (1, 0.05, 0.02), 0.3, emit=12)
        for sx in (-0.7, 0.7): box((sx, 2.26, 0.85), (0.3, 0.04, 0.12), TL, root)
    return root

# option A: car with headlights on, driver door open, pointing toward camera side
carA = car(3.2, 9.0, math.radians(-8), 2, lights=True)
door = box((0.95, -0.55, 0.95), (0.08, 1.1, 0.9), mat("paint2", PAINTS[2], 0.25, 0.6), carA)
door.rotation_euler = (0, 0, math.radians(-50)); door.location = (1.25, -0.2, 0.95)
light("POINT", (3.2, 8.4, 1.2), 6, (1, 0.9, 0.7), 0.3)  # interior dome light
# wrecks
car(-3.6, 26, math.radians(20), 0, burnt=True)
car(2.5, 34, math.radians(-35), 1)
car(-1.0, 46, math.radians(80), 3, burnt=True)
car(4.4, 55, math.radians(5), 4)
car(-4.2, 62, math.radians(-12), 0)
# overturned bus-ish block
bus = box((1.5, 74, 1.4), (2.6, 11, 2.8), mat("bus", (0.55, 0.42, 0.05), 0.5, 0.3), rot=(0, math.radians(80), math.radians(25)), bevel=0.15)

# ------------------------------------------------------------------ fires (backlight for the horde)
FIRES = []
FM = fire_mat("fire")
for (fx, fy, s, e) in [(-1.0, 46, 1.2, 2500), (1.5, 72, 2.2, 6000), (-3.6, 26, 0.8, 900), (-6.5, 88, 2.5, 7000)]:
    blobs = []
    for k in range(5):
        o = sphere((fx + R.uniform(-0.6, 0.6) * s, fy + R.uniform(-0.6, 0.6) * s, 0.9 + R.uniform(0, 0.5) * s),
                   (0.22 * s, 0.22 * s, 0.5 * s), FM, seg=12)
        o.visible_shadow = False
        blobs.append(o)
    l = light("POINT", (fx, fy, 2.0 + s), e, (1.0, 0.42, 0.12), 0.8 * s)
    FIRES.append((l, e, blobs, R.uniform(0, 10)))

# streetlights
POLE = mat("pole", (0.06, 0.06, 0.06), 0.5, 0.7)
LAMP = mat("lamp", (1, 0.75, 0.45), 0.3, emit=25)
STREET = []
for k, (sx, sy) in enumerate([(-6.3, 4), (6.3, 18), (-6.3, 32), (6.3, 48), (-6.3, 64)]):
    cyl((sx, sy, 3.5), 0.08, 7.0, POLE)
    box((sx * 0.86, sy, 7.0), (1.6, 0.12, 0.08), POLE)
    box((sx * 0.75, sy, 6.92), (0.5, 0.25, 0.1), LAMP)
    l = light("SPOT", (sx * 0.75, sy, 6.8), 900, (1, 0.72, 0.42), 0.15, spot=math.radians(110))
    STREET.append((l, k))

# debris
DEB = mat("debris", (0.1, 0.09, 0.085), 0.85)
DEBRIS = []
for k in range(70):
    DEBRIS.append(box((R.uniform(-5.5, 5.5), R.uniform(0, 80), 0.05), (R.uniform(0.1, 0.6), R.uniform(0.1, 0.6), R.uniform(0.04, 0.2)), DEB,
        rot=(0, 0, R.uniform(0, 6.28))))
PAPER = mat("paper", (0.6, 0.58, 0.52), 0.8)
for k in range(40):
    box((R.uniform(-5.5, 7.5), R.uniform(0, 60), 0.01), (0.3, 0.22, 0.004), PAPER, rot=(0, 0, R.uniform(0, 6.28)))

# ------------------------------------------------------------------ zombies
SKIN = [mat(f"skin{k}", c, 0.55) for k, c in enumerate([(0.36, 0.38, 0.31), (0.28, 0.27, 0.22), (0.42, 0.4, 0.36), (0.22, 0.2, 0.17)])]
CLOTH = [mat(f"cloth{k}", c, 0.9) for k, c in enumerate([(0.08, 0.09, 0.11), (0.18, 0.15, 0.12), (0.25, 0.04, 0.04),
                                                          (0.12, 0.14, 0.1), (0.35, 0.33, 0.3), (0.05, 0.05, 0.06), (0.1, 0.12, 0.2)])]
BLOOD = mat("blood", (0.12, 0.005, 0.005), 0.3)
PANTS = [mat(f"pants{k}", c, 0.85) for k, c in enumerate([(0.05, 0.06, 0.09), (0.12, 0.1, 0.08), (0.04, 0.04, 0.04)])]

def zombie_mat(k):
    """Pants below the hips, ragged shirt above, grey skin on neck/head/hands, blood and dirt noise."""
    m, nt, N, L, b = node_mat(f"zmat{k}")
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6; nz.inputs["Detail"].default_value = 6
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    zz = N.new("ShaderNodeMath"); zz.operation = "MULTIPLY_ADD"; zz.inputs[1].default_value = 0.08
    L.new(nz.outputs["Fac"], zz.inputs[0]); L.new(sep.outputs[2], zz.inputs[2])   # ragged hem lines
    half = N.new("ShaderNodeMath"); half.operation = "MULTIPLY"; half.inputs[1].default_value = 0.5
    L.new(zz.outputs[0], half.inputs[0])
    cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.interpolation = "CONSTANT"; L.new(half.outputs[0], cr.inputs[0])
    pants = R.choice([(0.03, 0.04, 0.07), (0.09, 0.075, 0.06), (0.03, 0.03, 0.03), (0.12, 0.12, 0.13)])
    shirt = R.choice([(0.06, 0.07, 0.09), (0.16, 0.13, 0.1), (0.25, 0.04, 0.04), (0.1, 0.12, 0.08), (0.32, 0.3, 0.27),
                      (0.05, 0.08, 0.16), (0.4, 0.38, 0.33)])
    skin = R.choice([(0.33, 0.35, 0.29), (0.27, 0.26, 0.21), (0.38, 0.36, 0.33), (0.21, 0.19, 0.16)])
    cr.color_ramp.elements[0].position = 0.0; cr.color_ramp.elements[0].color = (*skin, 1)      # feet/ankles (bare or dirt)
    e = cr.color_ramp.elements.new(0.06); e.color = (*[c * 0.6 for c in pants], 1)
    e = cr.color_ramp.elements.new(0.49); e.color = (*[c * 0.55 for c in shirt], 1)
    cr.color_ramp.elements[1].position = 0.77; cr.color_ramp.elements[1].color = (*[c * 0.7 for c in skin], 1)
    # blood splotches
    bn = N.new("ShaderNodeTexNoise"); bn.inputs["Scale"].default_value = 3.0; bn.inputs["Detail"].default_value = 4
    nzs = N.new("ShaderNodeVectorMath"); nzs.operation = "ADD"; nzs.inputs[1].default_value = (k * 7.1, k * 3.3, 0)
    L.new(tc.outputs["Object"], nzs.inputs[0]); L.new(nzs.outputs[0], bn.inputs["Vector"])
    bm = N.new("ShaderNodeValToRGB"); L.new(bn.outputs["Fac"], bm.inputs[0])
    bm.color_ramp.elements[0].position = 0.62; bm.color_ramp.elements[0].color = (0, 0, 0, 1)
    bm.color_ramp.elements[1].position = 0.66; bm.color_ramp.elements[1].color = (1, 1, 1, 1)
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
    L.new(bm.outputs["Color"], mix.inputs[0]); L.new(cr.outputs["Color"], mix.inputs[6]); mix.inputs[7].default_value = (0.09, 0.003, 0.003, 1)
    dirt = N.new("ShaderNodeMix"); dirt.data_type = "RGBA"; dirt.blend_type = "MULTIPLY"
    L.new(nz.outputs["Fac"], dirt.inputs[0]); L.new(mix.outputs[2], dirt.inputs[6]); dirt.inputs[7].default_value = (0.3, 0.27, 0.24, 1)
    L.new(dirt.outputs[2], b.inputs["Base Color"])
    rr = N.new("ShaderNodeMath"); rr.operation = "MULTIPLY_ADD"; rr.inputs[1].default_value = -0.55; rr.inputs[2].default_value = 0.85
    L.new(bm.outputs["Color"], rr.inputs[0]); L.new(rr.outputs[0], b.inputs["Roughness"])
    b.inputs["Subsurface Weight"].default_value = 0.05
    return m

def zombie(k, x, y, scale):
    mb = bpy.data.metaballs.new(f"zb{k:02d}"); mb.resolution = 0.06; mb.render_resolution = 0.035; mb.threshold = 0.6
    o = bpy.data.objects.new(f"zom{k:02d}", mb); sc.collection.objects.link(o)
    o.data.materials.append(zombie_mat(k)); o.scale = (scale,) * 3
    return dict(o=o, mb=mb, els=[], ph=R.uniform(0, 6.28), spd=R.uniform(0.45, 0.85), lean=R.uniform(0.15, 0.45),
                reach=R.random() < 0.55, x0=x, y0=y, limp=R.uniform(0.0, 0.45), tilt=R.uniform(-0.45, 0.45),
                build=R.uniform(0.9, 1.15), arm_drop=R.uniform(0, 1))

def _bone(pts, a, b, r0, r1, n):
    for i in range(n + 1):
        f = i / n
        pts.append((Vector(a).lerp(Vector(b), f), r0 + (r1 - r0) * f))

def body_points(z, ph):
    """Forward-kinematics shamble. Zombie faces -Y (toward camera)."""
    pts = []; bw = z["build"]
    bob = 0.03 * abs(math.sin(ph)) - z["limp"] * 0.06 * max(0, math.sin(ph))
    pelvis = Vector((0.03 * math.sin(ph), 0, 0.95 + bob))
    lean = z["lean"] + 0.05 * math.sin(ph * 2)
    side = 0.08 * math.sin(ph) + z["limp"] * 0.12
    chest = pelvis + Vector((side * 0.5, -math.sin(lean) * 0.5, math.cos(lean) * 0.5))
    neck = chest + Vector((side * 0.3, -math.sin(lean + 0.25) * 0.2, math.cos(lean + 0.25) * 0.2))
    head = neck + Vector((z["tilt"] * 0.1 + 0.02 * math.sin(ph * 0.7), -0.08, 0.12))
    # torso
    _bone(pts, pelvis, chest, 0.2 * bw, 0.24 * bw, 4)
    for s in (-1, 1):
        pts.append((chest + Vector((s * 0.13 * bw, 0.02, -0.06)), 0.19 * bw))
        pts.append((pelvis + Vector((s * 0.09 * bw, 0, 0.0)), 0.17 * bw))
    _bone(pts, chest, neck, 0.11, 0.09, 2)
    pts.append((head, 0.17)); pts.append((head + Vector((0, -0.05, -0.07)), 0.12))   # skull + jaw
    # legs
    for s in (-1, 1):
        amp = 0.42 if s < 0 else 0.42 * (1 - z["limp"])
        a = amp * math.sin(ph + (0 if s < 0 else math.pi))
        bend = 0.25 + 0.35 * max(0, math.sin(ph + (math.pi / 2 if s < 0 else -math.pi / 2)))
        hip = pelvis + Vector((s * 0.1 * bw, 0, -0.05))
        knee = hip + 0.46 * Vector((0, -math.sin(a), -math.cos(a)))
        ank = knee + 0.45 * Vector((0, -math.sin(a - bend), -math.cos(a - bend)))
        if ank.z < 0.07: ank.z = 0.07
        _bone(pts, hip, knee, 0.12, 0.085, 3); _bone(pts, knee, ank, 0.085, 0.06, 3)
        _bone(pts, ank, ank + Vector((0, -0.17, -0.03)), 0.065, 0.055, 2)
    # arms
    for s in (-1, 1):
        sh = chest + Vector((s * 0.21 * bw, 0.02, 0.02))
        if z["reach"]:
            up = math.radians(70 + 12 * math.sin(ph + s)) - 0.4 * z["arm_drop"] * (s > 0)
        else:
            up = 0.35 * math.sin(ph + (0 if s < 0 else math.pi)) - 0.1
        d = Vector((s * 0.06, -math.sin(up), -math.cos(up)))
        elb = sh + 0.3 * d
        d2 = Vector((s * 0.02, -math.sin(up + 0.25), -math.cos(up + 0.25)))
        wr = elb + 0.27 * d2
        _bone(pts, sh, elb, 0.075, 0.06, 3); _bone(pts, elb, wr, 0.06, 0.045, 3)
        pts.append((wr + 0.06 * d2, 0.055))
    return pts

Z = []
for k in range(34):
    Z.append(zombie(k, R.uniform(-5.0, 5.0), R.uniform(28, 62), R.uniform(0.93, 1.07)))
for k in range(4):   # stragglers nearer the camera
    Z.append(zombie(34 + k, R.uniform(-4, 4), R.uniform(20, 26), 1.0))
for k, z in enumerate(Z): z["ymin"] = 9.0 + (k % 9) * 1.1 + R.uniform(0, 1.5)

def pose_zombies(t):
    for z in Z:
        ph = z["ph"] + t * z["spd"] * 4.0
        z["o"].location = (z["x0"] + 0.15 * math.sin(ph * 0.5), max(z["y0"] - t * z["spd"] * 1.15, z["ymin"]), 0)
        z["o"].rotation_euler = (0, 0, 0.2 * math.sin(ph * 0.3))
        pts = body_points(z, ph)
        while len(z["els"]) < len(pts):
            z["els"].append(z["mb"].elements.new())
        for el, (p, r) in zip(z["els"], pts):
            el.co = p; el.radius = r * 1.25; el.stiffness = 2.0

# ------------------------------------------------------------------ camera + shots
camd = bpy.data.cameras.new("cam"); camd.lens = 28; camd.sensor_width = 36
camd.dof.use_dof = True; camd.dof.aperture_fstop = 2.8
cam = bpy.data.objects.new("cam", camd); sc.collection.objects.link(cam); sc.camera = cam
focus = empty((0, 20, 1.6)); camd.dof.focus_object = focus

def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def lerp(a, b, k): return tuple(a[i] + (b[i] - a[i]) * k for i in range(len(a)))

# (t0, t1, cam_from, cam_to, look_from, look_to, lens)
SHOTS = [
    (0.0, 5.0, (0.8, -6.0, 1.7), (0.6, -1.0, 1.7), (0.0, 40, 2.6), (0.2, 40, 2.4), 26),        # wide street, horde far
    (5.0, 9.0, (-0.6, 17.0, 0.95), (-0.5, 19.0, 0.9), (0.0, 32, 1.7), (0.0, 30, 1.6), 32),     # low angle, horde close
    (9.0, 12.0, (0.2, 2.0, 1.6), (0.9, 3.0, 1.5), (3.2, 9.0, 0.9), (3.2, 9.0, 0.9), 35),       # A: car
    (12.0, 15.0, (2.0, 7.0, 1.6), (1.6, 8.0, 1.7), (-8.8, 14.0, 4.5), (-8.8, 14.0, 11.0), 26), # B: fire escape (tilt up)
    (15.0, 18.0, (7.8, 15.4, 2.9), (7.8, 16.8, 2.5), (7.8, 22.0, -0.6), (7.8, 23.0, -1.6), 24),  # C: metro stairs
    (18.0, 27.0, (0.0, 6.0, 1.7), (0.0, 3.0, 1.75), (0.0, 30, 1.7), (0.0, 26, 1.6), 30),       # horde closing in
]
def setup_camera(t):
    for (t0, t1, c0, c1, l0, l1, lens) in SHOTS:
        if t0 <= t < t1 or (t1 == SHOTS[-1][1] and t >= t0):
            k = ease((t - t0) / (t1 - t0))
            c = Vector(lerp(c0, c1, k)); l = Vector(lerp(l0, l1, k))
            # handheld wobble
            c += Vector((0.025 * math.sin(t * 2.1), 0.0, 0.02 * math.sin(t * 2.9 + 1)))
            cam.location = c
            for d_ in DEBRIS: d_.hide_render = (d_.location - c).length < 3.0
            d = l - c; cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
            cam.rotation_euler.rotate_axis("Z", 0.01 * math.sin(t * 1.7))
            camd.lens = lens; focus.location = l
            return

def animate(t):
    pose_zombies(t)
    for (l, e, blobs, ph) in FIRES:
        fl = 0.75 + 0.25 * math.sin(t * 13 + ph) * math.sin(t * 7.3 + ph * 2)
        l.data.energy = e * fl
        for j, o in enumerate(blobs):
            o.scale.z = o.scale.x * (2.0 + 0.6 * math.sin(t * 9 + j + ph))
    for (l, k) in STREET:
        if k == 1:  # flickering lamp near the metro
            on = (math.sin(t * 23) > -0.2) and not (2.0 < (t % 4.0) < 2.4)
            l.data.energy = 900 if on else 40
    setup_camera(t)

def render_main(path):
    sc.render.use_compositing = False; sc.view_layers[0].material_override = None
    sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
    sc.view_settings.view_transform = "AgX"
    try: sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception: pass
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"; sc.render.image_settings.color_depth = "16"
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)

def render_mist(path):
    sc.render.use_compositing = True; sc.view_layers[0].material_override = MIST_MAT
    sc.cycles.samples = 2; sc.cycles.use_denoising = False
    sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "BW"; sc.render.image_settings.color_depth = "16"
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)

for f in FRAMES:
    t = f / FPS
    animate(t)
    render_main(os.path.join(OUT, f"f{f:04d}.png"))
    render_mist(os.path.join(OUT, f"m{f:04d}.png"))
    print("frame", f, flush=True)
