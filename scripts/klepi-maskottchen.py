# Rendert Klepi mit Requisiten für die Website (Hinweisboxen, Akademie-Start, Kursabschluss).
# Das Modell klepi.blend liegt im Skill klepi-film und wird nur gelesen, nie gespeichert.
#   blender -b ~/.claude/skills/klepi-film/assets/klepi/klepi.blend --python scripts/klepi-maskottchen.py -- zielordner [name ...]
# Danach: python scripts/klepi-zuschneiden.py zielordner
import bpy, sys, os, math, json, random
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

A = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(A[0]); NUR = A[1:]
os.makedirs(OUT, exist_ok=True)
S = bpy.context.scene; O = bpy.data.objects; D = math.radians
koerper, kopf, fL, fR = O["koerper"], O["kopf"], O["fuehler_L"], O["fuehler_R"]
stangen = [(o, Vector(o["unten"]), Vector(o["oben"])) for o in O if o.name.startswith("stange_")]
SCHRIFT = bpy.data.fonts.load(os.path.join(os.path.dirname(bpy.data.filepath), "..", "schrift", "Rubik-Bold.ttf"))
W = 1200

def mat(n, col, rough=.35, metal=0, coat=.3, em=0, alpha=1):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat
    if em: b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = em
    return m
GELB = mat("p_gelb", (1, .36, .0)); GOLD = mat("p_gold", (1, .33, .01), .24, .45); DUNKEL = mat("p_dunkel", (.02, .025, .035), .45)
TEAL = mat("p_teal", (.0, .20, .18)); WEISS = mat("p_weiss", (.9, .9, .88)); GRAU = mat("p_grau", (.32, .35, .38), .35, .7)
LICHT = mat("p_licht", (1, .42, .02), .15, 0, 1, .55); HOLZ = mat("p_holz", (.42, .17, .05), .5); ROT = mat("p_rot", (.75, .06, .04))

teile = []
def fertig(o, m, par=None, loc=(0, 0, 0), rot=(0, 0, 0), bev=0):
    if o.name not in S.collection.all_objects: S.collection.objects.link(o)
    o.data.materials.clear(); o.data.materials.append(m); o.parent = par; o.location = loc; o.rotation_euler = rot
    if o.type == "MESH":
        for p in o.data.polygons: p.use_smooth = True
        if bev:
            b = o.modifiers.new("b", "BEVEL"); b.width = bev; b.segments = 5; b.limit_method = "ANGLE"
            o.modifiers.new("n", "WEIGHTED_NORMAL")
    teile.append(o); return o
def platte(pts, dicke, m, **k):  # 2D-Umriss (x,z), Vorderseite zeigt nach -Y
    n = len(pts); v = [(x, -dicke / 2, z) for x, z in pts] + [(x, dicke / 2, z) for x, z in pts]
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [((i + 1) % n, i, i + n, (i + 1) % n + n) for i in range(n)]
    me = bpy.data.meshes.new("p"); me.from_pydata(v, [], f); me.update()
    return fertig(bpy.data.objects.new("p", me), m, **k)
def rund(ecken, r, n=8):  # Ecken eines konvexen Vielecks (gegen Uhrzeigersinn) abrunden
    out = []; N = len(ecken)
    for i in range(N):
        p, a, b = Vector(ecken[i]), Vector(ecken[i - 1]), Vector(ecken[(i + 1) % N])
        u, w = (a - p).normalized(), (b - p).normalized(); h = u.angle(w) / 2; t = r / math.tan(h)
        c = p + (u + w).normalized() * r / math.sin(h); s, e = p + u * t - c, p + w * t - c
        g = s.angle(e)
        for j in range(n + 1):
            q = j / n; out.append(tuple(c + (s * math.sin((1 - q) * g) + e * math.sin(q * g)) / math.sin(g)))
    return out
def kreis(r, n=72): return [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]
def zyl(r, d, m, bev=.01, r2=None, **k):
    bpy.ops.mesh.primitive_cone_add(vertices=72, radius1=r, radius2=r if r2 is None else r2, depth=d); return fertig(bpy.context.object, m, bev=bev, **k)
def kugel(r, m, sc=(1, 1, 1), **k):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=r); o = fertig(bpy.context.object, m, **k); o.scale = sc; return o
def ring(R, r, m, **k):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=72, minor_segments=20); return fertig(bpy.context.object, m, **k)
def text(t, g, m, **k):
    c = bpy.data.curves.new("t", "FONT"); c.body = t; c.font = SCHRIFT; c.size = g; c.extrude = .02; c.bevel_depth = .008
    c.align_x = "CENTER"; c.align_y = "CENTER"; k.setdefault("rot", (math.pi / 2, 0, 0)); return fertig(bpy.data.objects.new("t", c), m, **k)
def drehung(prof, m, **k):
    n = len(prof); seg = 72; v = [(r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z) for i in range(seg) for r, z in prof]
    f = [(i * n + j, ((i + 1) % seg) * n + j, ((i + 1) % seg) * n + j + 1, i * n + j + 1) for i in range(seg) for j in range(n - 1)]
    me = bpy.data.meshes.new("d"); me.from_pydata(v, [], f); me.update(); return fertig(bpy.data.objects.new("d", me), m, **k)
def halter(par=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    o = O.new("h", None); S.collection.objects.link(o); o.parent = par; o.location = loc; o.rotation_euler = rot; teile.append(o); return o
def haken(g, m, par, loc, dicke=.05):
    return platte([(x * g, z * g) for x, z in [(-.5, .02), (-.34, .18), (-.12, -.06), (.36, .44), (.5, .28), (-.12, -.36)]], dicke, m, par=par, loc=loc, bev=.012)
def stern(R, r, dicke, m, **k):
    return platte([((R if i % 2 == 0 else r) * math.sin(-math.pi * i / 5), (R if i % 2 == 0 else r) * math.cos(math.pi * i / 5)) for i in range(10)], dicke, m, bev=.07, **k)

# ---- Requisiten ----
def birne():
    h = halter(kopf, (0, 0, 1.12), (0, D(8), 0))
    kugel(.33, LICHT, (1, 1, 1.04), par=h, loc=(0, 0, .20)); zyl(.15, .20, LICHT, r2=.27, par=h, loc=(0, 0, -.10), bev=0)
    for i in range(3): ring(.14, .032, GRAU, par=h, loc=(0, 0, -.22 - i * .06))
    kugel(.09, DUNKEL, par=h, loc=(0, 0, -.40))
    for a in (-62, -31, 0, 31, 62):
        x, z = math.sin(D(a)), math.cos(D(a)); zyl(.028, .15, GELB, par=h, loc=(x * .52, 0, .20 + z * .52), rot=(0, D(a), 0))
def schild(form):
    h = halter(None, (1.62 if form == "!" else 1.54, -.25, 2.16), (0, D(5), D(-8))); zyl(.05, 3, GRAU, par=h, loc=(0, .10, -1.5))
    if form == "i":
        platte(kreis(.56), .12, WEISS, par=h, bev=.03); platte(kreis(.49), .12, TEAL, par=h, loc=(0, -.03, 0), bev=.02)
        text("i", .86, WEISS, par=h, loc=(0, -.11, 0))
    else:
        e = lambda R: [(R * math.sin(D(a)), R * math.cos(D(a)) - .06) for a in (0, -120, 120)]
        platte(rund(e(.92), .17), .12, DUNKEL, par=h, bev=.03); platte(rund(e(.78), .12), .12, GELB, par=h, loc=(0, -.03, 0), bev=.02)
        text("!", .74, DUNKEL, par=h, loc=(0, -.11, -.02))
def goldstern(): stern(.52, .27, .22, GOLD, par=kopf, loc=(0, 0, 1.12), rot=(0, D(-8), D(10)))
def hut():
    h = halter(kopf, (0, .02, .53), (D(10), D(-5), 0))
    zyl(.42, .26, DUNKEL, par=h, loc=(0, 0, .08), bev=.02)
    b = .52; platte(rund([(-b, -b), (b, -b), (b, b), (-b, b)], .04), .06, DUNKEL, par=h, loc=(0, 0, .25), rot=(math.pi / 2, 0, D(38)), bev=.012)
    zyl(.055, .05, GELB, par=h, loc=(0, 0, .30))
    c = bpy.data.curves.new("q", "CURVE"); c.dimensions = "3D"; c.bevel_depth = .020; s = c.splines.new("POLY")
    P = [(0, 0, .31), (.16, -.30, .305), (.29, -.60, .30), (.31, -.66, .22), (.31, -.665, .02)]; s.points.add(len(P) - 1)
    for i, p in enumerate(P): s.points[i].co = (*p, 1)
    fertig(bpy.data.objects.new("q", c), GELB, par=h)
    kugel(.045, GELB, par=h, loc=(.31, -.665, .02)); zyl(.075, .22, GELB, r2=.035, par=h, loc=(.31, -.665, -.11))
def klemmbrett():
    h = halter(None, (1.58, -.35, 1.92), (D(-6), D(7), D(-12)))
    platte(rund([(-.52, -.72), (.52, -.72), (.52, .72), (-.52, .72)], .09), .08, HOLZ, par=h, bev=.02)
    platte(rund([(-.44, -.64), (.44, -.64), (.44, .58), (-.44, .58)], .03), .03, WEISS, par=h, loc=(0, -.055, 0), bev=.005)
    platte(rund([(-.20, -.07), (.20, -.07), (.20, .09), (-.20, .09)], .04), .12, GRAU, par=h, loc=(0, -.05, .68), bev=.02)
    for i, z in enumerate((.32, -.03, -.38)):
        haken(.27, TEAL, h, (-.24, -.09, z)) if i < 2 else platte(rund([(-.10, -.10), (.10, -.10), (.10, .10), (-.10, .10)], .02), .03, GRAU, par=h, loc=(-.24, -.08, z), bev=.005)
        platte(rund([(-.21, -.035), (.21, -.035), (.21, .035), (-.21, .035)], .03), .03, GRAU, par=h, loc=(.14, -.08, z), bev=.005)
def pokal():
    h = halter(None, (1.45, -.45, 0), (0, 0, D(-10)))
    zyl(.36, .22, DUNKEL, par=h, loc=(0, 0, .11), bev=.03); zyl(.28, .10, GOLD, par=h, loc=(0, 0, .27), bev=.02)
    drehung([(.20, .30), (.09, .40), (.07, .52), (.10, .60), (.26, .70), (.37, .88), (.41, 1.10), (.43, 1.30), (.40, 1.31), (.37, 1.10), (.30, .88), (0, .78)], GOLD, par=h)
    for s in (-1, 1): ring(.18, .038, GOLD, par=h, loc=(s * .44, 0, 1.04), rot=(math.pi / 2, 0, 0))
    stern(.17, .08, .06, WEISS, par=h, loc=(0, -.42, 1.04), rot=(D(-6), 0, 0)).modifiers["b"].width = .015
    random.seed(11); farben = [GELB, TEAL, ROT, WEISS]
    for i in range(34):
        a = D(-88 + 176 * (i + .5) / 34 + random.uniform(-3, 3)); r = random.uniform(1.75, 2.25)
        platte([(-.075, -.045), (.075, -.045), (.075, .045), (-.075, .045)], .015, farben[i % 4], loc=(.15 + r * math.sin(a) * .92, random.uniform(-.3, .3), 2.0 + r * math.cos(a) * .92),
               rot=[random.uniform(-.8, .8), random.uniform(0, 6.3), random.uniform(-.8, .8)])

# Pose: Körper, Kopf rechts(+), Kopf runter(+), Neigung, Höhe, Versatz, Fühler L, R (Grad; L = von uns aus rechts, + = nach außen)
# unten: Höhe im Modell, an der das Bild abgeschnitten wird (None = ganze Figur)
BILDER = {
    "tipp":       ((-6, 8, -4, 5, .06, 0, 40, 40), birne, .95),
    "hinweis":    ((8, 10, 2, 7, .03, 0, 14, 30), lambda: schild("i"), .95),
    "achtung":    ((4, 8, 4, -4, -.03, 0, 6, 48), lambda: schild("!"), .95),
    "empfehlung": ((-6, 6, -3, -6, .06, 0, 42, 42), goldstern, .95),
    "wissen":     ((-8, 10, 3, 4, .02, 0, 60, 60), hut, .95),
    "aufgabe":    ((10, 14, 7, 5, .0, 0, 10, 28), klemmbrett, .95),
    "hallo":      ((-10, 6, -4, 12, .05, .03, 52, 8), None, None),
    "geschafft":  ((-6, 4, -9, -8, .10, 0, 24, 24), pokal, None),
}

S.render.engine = "CYCLES"; S.cycles.samples = 160; S.cycles.use_denoising = True
try:
    pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices()
    for d in pr.devices: d.use = d.type == "OPTIX"
    S.cycles.device = "GPU"
except Exception as e: print("rechnet auf der CPU:", e)
S.render.resolution_x = S.render.resolution_y = W; S.render.resolution_percentage = 100
cam = S.camera; ziel = Vector((.3, 0, 2.0))
cam.data.lens = 70; cam.location = ziel + Vector((0, -11, .75)); cam.rotation_euler = (ziel - cam.location).to_track_quat("-Z", "Y").to_euler()

stand = os.path.join(OUT, "schnitt.json"); schnitt = json.load(open(stand)) if os.path.exists(stand) else {}
for name, (q, requisit, unten) in BILDER.items():
    if NUR and name not in NUR: continue
    for o in teile: O.remove(o, do_unlink=True)
    teile.clear()
    koerper.rotation_euler = (0, 0, D(q[0])); kopf.rotation_euler = (D(q[2]), D(q[3]), D(q[1])); kopf.location = (q[5], 0, 2.08 + q[4])
    fL.rotation_euler = (D(-8), D(q[6]), 0); fR.rotation_euler = (D(-8), D(-q[7]), 0)
    if requisit: requisit()
    bpy.context.view_layer.update()
    for o, a, b in stangen:
        p1 = koerper.matrix_world @ a; p2 = kopf.matrix_world @ b; v = p2 - p1
        o.location = (p1 + p2) / 2; o.rotation_euler = v.to_track_quat("Z", "Y").to_euler(); o.scale = (1, 1, v.length)
    bpy.context.view_layer.update()
    schnitt[name] = None if unten is None else round((1 - world_to_camera_view(S, cam, Vector((0, -.8, unten))).y) * W)
    S.render.filepath = os.path.join(OUT, name + ".png"); bpy.ops.render.render(write_still=True)
json.dump(schnitt, open(stand, "w"))
