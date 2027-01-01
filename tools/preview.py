"""Draws a move with Blender (pip install bpy). No Roblox Studio needed.
python tools/preview.py moves/NAME.json --out previews
Makes NAME.gif and NAME.png (a strip of frames). --quick is a small rough sheet."""
import argparse, math, os, shutil, subprocess, sys, tempfile
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(Path(__file__).parent))
from motion import Move, FLOOR, corners, euler_to_quat, quat_to_matrix

COLOURS = {"skin": "FFD08A", "shirt": "F4512C", "pants": "2B4A9B", "glove": "FFD08A", "shoe": "1E2F66",
           "floor": "C9B79C", "wood": "B9783F", "ball": "F7C548", "dark": "22242E", "steel": "DDE6F2",
           "target": "8E93A6", "target dark": "5F6478", "flash": "FFFFFF"}
TO_BLENDER = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)


def material(name):
    if name in bpy.data.materials: return bpy.data.materials[name]
    c = [int(COLOURS[name][i:i+2], 16)/255 for i in (0, 2, 4)]
    c = [(x/12.92 if x < .04045 else ((x+.055)/1.055)**2.4) for x in c]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = .55
    return m


def box(size, colour, round_=.07, centre=(0, 0, 0), parent=None):
    """size and centre in Roblox axes"""
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.data.transform(Matrix.Diagonal((size[0], size[2], size[1], 1)))
    o.data.transform(Matrix.Translation((centre[0], -centre[2], centre[1])))
    b = o.modifiers.new("b", "BEVEL"); b.width = round_; b.segments = 4
    for p in o.data.polygons: p.use_smooth = True
    o.data.materials.append(material(colour)); o.parent = parent
    return o


def cylinder(radius, height, colour, centre, parent=None, round_=.02, verts=32):
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=height, vertices=verts)
    o = bpy.context.object
    o.data.transform(Matrix.Translation((centre[0], -centre[2], centre[1])))
    if round_:
        b = o.modifiers.new("b", "BEVEL"); b.width = round_; b.segments = 3
    for p in o.data.polygons: p.use_smooth = True
    o.data.materials.append(material(colour)); o.parent = parent
    return o


def glow(name, colour, strength, alpha):
    """Light that is partly see-through: swoosh and hit flash"""
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
    o, x, e, c = (t.nodes.new("ShaderNode"+n) for n in ("OutputMaterial", "MixShader", "Emission", "BsdfTransparent"))
    e.inputs[0].default_value = (*colour, 1); e.inputs[1].default_value = strength; x.inputs[0].default_value = alpha
    t.links.new(c.outputs[0], x.inputs[1]); t.links.new(e.outputs[0], x.inputs[2]); t.links.new(x.outputs[0], o.inputs[0])
    return m


def mesh(points, faces, mats, which):
    """Roblox positions in, one see-through object out. It throws no shadow."""
    me = bpy.data.meshes.new("fx"); me.from_pydata([tuple(TO_BLENDER @ np.array(p, float)) for p in points], [], faces)
    o = bpy.data.objects.new("fx", me); bpy.context.collection.objects.link(o)
    for m in mats: me.materials.append(m)
    for p, w in zip(me.polygons, which): p.material_index = w
    o.visible_shadow = False; o.visible_diffuse = False
    return o


def build_r6(shirt="shirt", skin="skin", pants="pants", glove="glove", shoe="shoe"):
    e = {}
    for n in ("Torso", "Head", "Right Arm", "Left Arm", "Right Leg", "Left Leg"):
        bpy.ops.object.empty_add(); e[n] = bpy.context.object
    g = .02
    box((2-g, 2-g, 1-g), shirt, parent=e["Torso"])
    cylinder(.6, 1.15, skin, (0, 0, 0), e["Head"], round_=.2, verts=48)
    for x in (-.2, .2): box((.13, .3, .1), "dark", .04, (x, .07, -.58), e["Head"])
    for s in ("Right", "Left"):
        a, l = e[s+" Arm"], e[s+" Leg"]
        box((1-g, .8, 1-g), shirt, centre=(0, .6, 0), parent=a)
        box((.95, .75, .95), skin, centre=(0, -.15, 0), parent=a)
        box((1-g, .55, 1-g), glove, centre=(0, -.72, 0), parent=a)
        box((1-g, 1.5, 1-g), pants, centre=(0, .24, 0), parent=l)
        box((1-g, .5, 1-g), shoe, centre=(0, -.74, 0), parent=l)
    return e


def scene(size, samples, cam):
    s = bpy.context.scene
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    s.render.engine = "CYCLES"; s.cycles.samples = samples; s.cycles.use_denoising = True
    s.cycles.max_bounces = 2; s.cycles.transparent_max_bounces = 12; s.render.use_persistent_data = True
    s.render.resolution_x = s.render.resolution_y = size
    s.view_settings.view_transform = "Standard"
    s.render.image_settings.file_format = "PNG"
    # floor: one big stud tile pattern
    fl = box((60, 1, 60), "floor", 0, (0, FLOOR-.5, 0))
    st = cylinder(.3, .2, "floor", (0, 0, 0), None, .03, 24)
    st.location = (-13.5, -13.5, FLOOR)
    for i in (0, 1):
        m = st.modifiers.new("a", "ARRAY"); m.count = 28; m.use_relative_offset = False
        m.use_constant_offset = True; m.constant_offset_displace = [(1, 0, 0), (0, 1, 0)][i]
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True
    bg = w.node_tree.nodes.get("Background"); bg.inputs[0].default_value = (.36, .58, .9, 1); bg.inputs[1].default_value = .95
    bpy.ops.object.light_add(type="SUN"); sun = bpy.context.object
    sun.data.energy = 4.6; sun.data.angle = .08; sun.data.color = (1, .84, .62)
    sun.rotation_euler = (math.radians(48), 0, math.radians(cam["sun"]))
    bpy.ops.object.camera_add(); c = bpy.context.object; s.camera = c
    c.data.lens = 60
    tgt = Vector((cam["look"][0], -cam["look"][2], cam["look"][1]))
    y, p = math.radians(cam["yaw"]), math.radians(cam["pitch"])
    # yaw 0 = camera straight in front of the character
    d = Vector((math.sin(y)*math.cos(p), math.cos(y)*math.cos(p), math.sin(p)))
    c.location = tgt + d*cam["distance"]
    c.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    return s


def place(o, R, P):
    m = TO_BLENDER @ R @ TO_BLENDER.T; p = TO_BLENDER @ P
    o.matrix_world = Matrix([[*m[i], p[i]] for i in range(3)] + [[0, 0, 0, 1]])


def prop_position(move, t):
    """Props only exist in the preview: they make a throw or a lift readable."""
    p = move.data["prop"]; rest = np.array(p.get("rest", (0, FLOOR+.7, -2.2)), float)
    def held(t):
        w = move.world(t); hands = [w[h][1] + w[h][0] @ np.array([0, -1, 0]) for h in p["hands"]]
        R = w[p["hands"][0]][0] if len(hands) == 1 else np.eye(3)  # a carried crate stays level
        return R, sum(hands)/len(hands) + R @ np.array(p.get("offset", (0, 0, 0)), float)
    if t < p.get("grab", -1): return np.eye(3), rest
    rel = p.get("release")
    if rel is not None and t > rel:
        R, P = held(rel); dt = t-rel; v = np.array(p["velocity"], float)
        return R, P + v*dt + np.array([0, -40, 0])*dt*dt/2
    return held(t)


def freeze(final): return 7 if final else 3  # pictures the world stands still: 0.14 s for the big hit, 0.06 s for small ones


PROPS = {"bat": 2.9, "sword": 3.6, "hammer": 3.1}  # how far each tool reaches out of the hand


def build_prop(shape):
    bpy.ops.object.empty_add(); prop = bpy.context.object
    if shape == "crate":
        box((1.7, 1.4, 1.5), "wood", .08, parent=prop)
        for y in (-.6, .6): box((1.8, .26, 1.6), "glove", .05, (0, y, 0), prop)
    elif shape == "bat":  # points out of the hand, along the arm
        cylinder(.14, 1.0, "dark", (0, -.2, 0), prop, .04)
        cylinder(.3, 2.0, "wood", (0, -1.6, 0), prop, .12)
    elif shape == "sword":
        box((.22, .9, .22), "dark", .04, (0, -.1, 0), prop); box((.3, .18, .95), "ball", .04, (0, -.6, 0), prop)
        box((.14, 2.7, .46), "steel", .05, (0, -2.0, 0), prop); box((.13, .33, .33), "steel", .04, (0, -3.35, 0), prop)
    elif shape == "hammer":
        cylinder(.13, 2.5, "wood", (0, -1.1, 0), prop, .03)
        box((1.15, 1.1, 1.9), "dark", .1, (0, -2.5, 0), prop); box((1.25, 1.2, .3), "ball", .06, (0, -2.5, -.75), prop); box((1.25, 1.2, .3), "ball", .06, (0, -2.5, .75), prop)
    else:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.5, segments=32, ring_count=20); b = bpy.context.object
        for f in b.data.polygons: f.use_smooth = True
        b.data.materials.append(material("ball")); b.parent = prop
    return prop


def edge(move, t):
    """The two ends of the line that draws the swoosh: on the tool, or on the fist or foot."""
    shape = move.data.get("prop", {}).get("shape"); marks = [e[0] for e in move.data.get("events", []) if e[1].startswith(("Hit", "Release"))]
    if not any(-.3 < t-m < .12 for m in marks): return None  # only around the hit
    if shape in PROPS and "trail" not in move.data:
        R, P = prop_position(move, t); return P + R @ np.array([0, -PROPS[shape]*.4, 0]), P + R @ np.array([0, -PROPS[shape], 0])
    part = move.data.get("trail")
    if not part: return None
    first = [m for m in marks if t-m < .12][0]
    if len(marks) > 1: part = max((n for n in move.rig if n[-3:] in ("Arm", "Leg")), key=lambda n: -move.world(first)[n][1][2]-.5*abs(move.world(first)[n][0][2][1]) + (.0 if n.endswith("Arm") else -.6 if first != marks[-1] else 1))
    R, P = move.world(t)[part]; side = np.array([.45, -.95, 0])
    return P + R @ side, P + R @ (side * [-1, 1, 1])


def swoosh(move, t, length=.12, steps=16):
    now = [max(0, t-length*i/steps) for i in range(steps+1)]; e = [edge(move, x) for x in now]
    if any(x is None for x in e): return None
    speed = np.array([np.linalg.norm(a[1]-b[1]) for a, b in zip(e, e[1:])])/(length/steps)
    if speed.max() < 32: return None
    if "trail" in move.data:  # a fist or foot: a flat band that always faces the camera
        mid = np.array([(a+b)/2 for a, b in e]); eye = TO_BLENDER.T @ np.array(bpy.context.scene.camera.location); way = np.gradient(mid, axis=0)
        up = np.cross(way, eye-mid); up /= np.linalg.norm(up, axis=1)[:, None]+1e-9
        e = [(m+u*.42*(1-i/steps), m-u*.42*(1-i/steps)) for i, (m, u) in enumerate(zip(mid, up))]
    pts = [p for i, (a, b) in enumerate(e) for p in (b + (a-b)*(1-i/steps), b)]; faces, which = [], []
    for i in range(steps):
        if speed[i] > 26: faces.append((2*i, 2*i+1, 2*i+3, 2*i+2)); which.append(min(7, i*8//steps))
    if not faces: return None
    return mesh(pts, faces, [glow(f"swoosh{i}", (1, .93, .75), 1.5, .8*(1-i/8)**1.3) for i in range(8)], which)


def burst(at, age, towards, way, seed, big=1.0):
    """What a hit looks like: a bright core, a shockwave ring, and streaks that shoot out the far side. age goes from 0 to 1."""
    rng = np.random.default_rng(seed); unit = lambda v: v/(np.linalg.norm(v)+1e-9); z = unit(towards); way = unit(np.array(way, float)); pts, faces, which = [], [], []
    grow = 1-(1-age)**3
    def blade(a, b, w):  # a long thin diamond that faces the camera, thickest near the back
        s = unit(np.cross(b-a, z))*w; k = len(pts); m = a+(b-a)*.35; pts.extend([a, m+s, b, m-s]); faces.append((k, k+1, k+2, k+3)); which.append(2)
    x = unit(np.cross(way, [0, 1, .01])); y = np.cross(x, way)
    for i in range(round(9+7*big)):  # streaks go WITH the hit, they say where the force went
        a = rng.uniform(0, 2*math.pi); d = unit(way+(math.cos(a)*x+math.sin(a)*y)*rng.uniform(.12, .75)); far = big*rng.uniform(2.6, 6.2)*grow
        if age < .95: blade(at+d*far*min(.93, age*1.15), at+d*far, big*.15*(1-age)+.015)
    u = unit(np.cross(z, [0, 1, 0])); v = np.cross(z, u)
    if age < .42:  # the core: a sharp star for two or three pictures
        k = len(pts); r = big*(1.75-2.2*age); n = 18; turn = rng.uniform(0, 1)
        pts.extend([at+z*.3+(math.cos(a+turn)*u+math.sin(a+turn)*v)*r*(rng.uniform(.8, 1.25) if i % 2 else .38) for i, a in enumerate(np.linspace(0, 2*math.pi, n, endpoint=False))]); faces.append(tuple(range(k, k+n))); which.append(0)
    # the ring stands across the hit, turned a bit to the camera so it can be seen
    c = unit(way*.8+z*.75); p = unit(np.cross(c, [0, 1, 0])); q = np.cross(c, p); k = len(pts); r = big*(.5+2.7*grow); w = big*.5*(1-age)**1.3; n = 40
    for a in np.linspace(0, 2*math.pi, n, endpoint=False):
        e = math.cos(a)*p+math.sin(a)*q; f = w*(.55+.45*math.sin(a*3+seed)); pts.extend([at+e*r, at+e*max(0, r-f)])
    for i in range(n): faces.append((k+2*i, k+2*i+1, k+(2*i+3) % (2*n), k+(2*i+2) % (2*n))); which.append(1)
    return mesh(pts, faces, [glow("burst", (1, .95, .8), 3, .95), glow(f"ring{int(age*8)}", (1, .9, .62), 2, .75*(1-age)+.05), glow("streak", (1, .8, .38), 2, .95)], which)


def dust(at, age, seed, n=9, big=1.0):
    """Small blocks that fly up where something heavy lands"""
    rng = np.random.default_rng(seed); out = []
    for i in range(n):
        a = 2*math.pi*i/n+rng.uniform(-.3, .3); s = big*rng.uniform(.14, .36)*(1-age**3); t = age*.55; v = rng.uniform(4, 8)
        o = box((s, s, s), "floor", .02); place(o, quat_to_matrix(euler_to_quat(*(rng.uniform(-400, 400, 3)*t))), np.array([at[0]+math.cos(a)*v*t, max(FLOOR+s/2, FLOOR+.1+rng.uniform(6, 11)*t-22*t*t), at[2]+math.sin(a)*v*t])); out.append(o)
    return out


# The dummy's body when it is hit. Body: turn x, y, z and shift y, z. Then head, right arm, left arm, right leg, left leg.
REACT = {"head": ((-24, 24, 4, -.1, -.35), (34, 30, 0), (48, 0, 22), (-35, 0, -14), (-34, 0, 4), (16, 0, -4)),
         "side": ((-20, -34, -12, -.15, -.4), (22, -42, -14), (-40, 0, 30), (62, 0, -20), (20, 0, 6), (-38, 0, -5)),
         "gut": ((50, 0, 0, .1, -.75), (-30, 0, 0), (74, 0, 6), (82, 0, -6), (36, 0, 5), (22, 0, -6)),
         "launch": ((0, 0, 0, 0, 0), (-38, 0, 0), (104, 0, 38), (118, 0, -30), (72, 0, 10), (38, 0, -12))}


def fly(target, t):
    """Where a launched dummy is after t seconds: (position, turn, seconds since it touched the floor). It bounces once, then skids."""
    push = np.array(target["push"], float); low = -2.3-target["at"][1]; g = 70; vy = push[1]; flat = lambda t: (1-math.exp(-6.5*t))/6.5
    down = (vy+math.sqrt(vy*vy-2*g*low))/g; end = -90 if target.get("turn", 60) <= 90 else -450; way = push*[1, 0, 1]
    if t < down: return way*flat(t)+np.array([0, vy*t-g*t*t/2, 0]), end*(1-(1-t/down)**1.6), None
    b = t-down; up = .26*abs(vy-g*down); T = 2*up/g
    return way*flat(t)+np.array([0, low+max(0, up*b-g*b*b/2), 0]), end-14*math.sin(math.pi*min(1, b/T)), b


def hurt(target, hits, t, stop):
    """The dummy at time t, {part: (rotation, position)}. Every hit leaves it hurt and further back. The last one launches it."""
    at = np.array(target["at"], float); face = quat_to_matrix(euler_to_quat(0, 180, 0)); done = [h for h in hits if h <= t+1e-4]
    kinds = target.get("react") or ["head", "side"]*len(hits); kinds = [*kinds[:len(hits)-1], "launch"]; pose = np.zeros((6, 5)); P = at.copy(); body = (0, 0, 0)
    as_pose = lambda k: np.array([list(r)+[0]*(5-len(r)) for r in REACT[k]], float)
    for i, h in enumerate(done):
        age = t-h; now = as_pose(kinds[i]); gone = min(1, .5+age*14) if not (stop and h == done[-1]) else .5
        if i < len(hits)-1:
            over = 1+.25*math.exp(-20*age)*(age > .03); hold = .5+.5*math.exp(-5*max(0, age-.06))  # snaps, then sags but never stands up straight again
            pose = pose*(1-gone)+now*gone*(over*hold); P = P+np.array([0, 0, -.42*(1-math.exp(-13*age))])
        else:
            pose = pose*(1-gone)+now*gone; move, turn, floor = fly(target, 0 if stop else age); P = P+move; body = (turn, 0, 0)
            if floor is not None: pose[1:] *= .3+.7*math.exp(-9*floor)  # goes limp
    if stop: P = P+np.array([.05, .03, .17])*(-1)**stop*(1-.1*stop)  # it shakes in the freeze, the attacker does not
    (x, y, z, dy, dz), limbs = pose[0], pose[1:, :3]; R0 = quat_to_matrix(euler_to_quat(body[0]+x, y, z)) @ face; P = P+np.array([0, dy, dz]); out = {"Torso": (R0, P)}
    for (n, j, c), r in zip((("Head", (0, 1, 0), (0, -.5, 0)), ("Right Arm", (1, .5, 0), (-.5, .5, 0)), ("Left Arm", (-1, .5, 0), (.5, .5, 0)), ("Right Leg", (1, -1, 0), (.5, 1, 0)), ("Left Leg", (-1, -1, 0), (-.5, 1, 0))), limbs):
        R = R0 @ quat_to_matrix(euler_to_quat(*r)); out[n] = (R, P + R0 @ np.array(j, float) - R @ np.array(c, float))
    sizes = {"Torso": (2, 2, 1), "Head": (1.2, 1.2, 1.2)}
    low = min((p + corners(sizes.get(n, (1, 2, 1))) @ R.T)[:, 1].min() for n, (R, p) in out.items())-FLOOR
    if low < 0 or (done and body[0] == 0): out = {n: (R, p-np.array([0, low, 0])) for n, (R, p) in out.items()}
    return out


def render(move, times, size, samples, folder, stops=None):
    """stops[i] > 0: this picture is part of the short freeze on the hit"""
    cam = {"yaw": 25, "pitch": 14, "distance": 15, "look": (0, -.9, -.4), "sun": 75, **move.data.get("camera", {})}
    s = scene(size, samples, cam); parts = build_r6(); d = move.data
    prop = build_prop(d["prop"]["shape"]) if "prop" in d else None
    hits = [e[0] for e in d.get("events", []) if e[1].startswith("Hit")]; grounds = [e[0] for e in d.get("events", []) if e[1] in ("Land", "Slam")]
    dummy = build_r6("target", "target", "target dark", "target", "target dark") if "target" in d else None
    normal = {o: o.data.materials[0] for o in bpy.data.objects if dummy and o.parent in dummy.values()}; base = s.camera.location.copy(); turned = s.camera.rotation_euler.copy()
    sun = next(o.data for o in bpy.data.objects if o.type == "LIGHT"); bg = s.world.node_tree.nodes.get("Background")
    out = []
    for i, t in enumerate(times):
        fx = []; stop = stops[i] if stops else 0
        for n, (R, P) in move.world(t).items():
            if n in parts: place(parts[n], R, P)
        if prop: place(prop, *prop_position(move, t))
        last = max([h for h in hits if h <= t+1e-4], default=None); age = None if last is None else t-last; final = bool(hits) and last == hits[-1]; power = 1 if final else .55
        if (w := swoosh(move, t)): fx.append(w)
        dark = final and 0 < stop <= 4  # the world goes dim once, on the last hit only
        sun.energy = 1.1 if dark else 4.6; bg.inputs[1].default_value = .16 if dark else .95
        if dummy:
            for n, (R, P) in hurt(d["target"], hits, t, stop).items(): place(dummy[n], R, P)
            white = 0 < stop <= (2 if final else 1)  # once per hit: no strobing
            for o, m in normal.items(): o.data.materials[0] = glow("white", (1, .9, .82), 1.1, .6) if white else m
            clock = None if age is None else age+stop*.011+(0 if stop else freeze(final)*.011)  # effects keep moving in the freeze
            if clock is not None and clock < (.26 if final else .17):
                back = np.array(d["target"]["at"], float)+np.array([0, .3, .6-.42*hits.index(last)]); at = back
                if edge(move, last): at = back*.4+np.clip(np.mean(edge(move, last), axis=0), back-1.4, back+1.4)*.6
                see = np.array(TO_BLENDER.T @ np.array(base))-at; way = np.array(d["target"]["push"], float) if final else np.array([0, .05, -1])
                fx.append(burst(at+see/np.linalg.norm(see)*1.4, clock/(.26 if final else .17), see, way, 3+hits.index(last), 1.15 if final else .6))
            if final and not stop:
                where, _, floor = fly(d["target"], age)
                if floor is not None and floor < .4: fx += dust(hurt(d["target"], hits, last+age-floor, 0)["Torso"][1], floor/.4, 8, 12, 1.25)
        for g in grounds:
            if 0 <= t-g < .4:
                e = edge(move, g); slam = any(x[1] == "Slam" and x[0] == g for x in d["events"]); at = e[1] if e and d.get("prop") and slam else move.world(g)["Torso"][1]
                fx += dust(at, (t-g)/.4, 5, 16 if slam else 7, 1.5 if slam else .8)
        # the camera gets pushed the way the hit goes, comes a little closer, and then follows the dummy
        c = s.camera; c.location = base; c.data.lens = 60
        if age is not None and dummy:
            k = power*math.exp(-9*age); wob = math.cos(i*2.4); c.location += Vector(TO_BLENDER @ np.array([0, .16*wob*k, -.45*k])); c.data.lens = 60+7*k
            if final and not stop:
                u = min(1, age/.42); u = u*u*(3-2*u); where = fly(d["target"], .6)[0]; c.location += Vector(TO_BLENDER @ np.array([0, 0, where[2]*.5*u])); c.data.lens -= 12*u
        c.rotation_euler = turned; c.rotation_euler.rotate_axis("Z", 0 if age is None else .02*power*math.exp(-10*age)*math.sin(i*2.1+1))
        f = f"{folder}/{i:03d}.png"; s.render.filepath = f
        bpy.ops.render.render(write_still=True); out.append(f)
        for o in fx:
            me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    return out


def title(path, name):
    im = Image.open(path).convert("RGB"); w = im.width; f = ImageFont.load_default(w//14)
    ImageDraw.Draw(im).text((w//24, w-w//28), name, fill="white", font=f, anchor="ls", stroke_width=max(1, w//120), stroke_fill="#22242E"); im.save(path)


def sheet(files, times, path, cols):
    ims = [Image.open(f).convert("RGB") for f in files]; w = ims[0].width
    rows = math.ceil(len(ims)/cols); S = Image.new("RGB", (w*cols, w*rows)); d = ImageDraw.Draw(S)
    font = ImageFont.load_default(max(12, w//14))
    for i, (im, t) in enumerate(zip(ims, times)):
        x, y = i % cols*w, i//cols*w; S.paste(im, (x, y))
        d.text((x+6, y+4), f"{t:.2f}s", fill="white", font=font, stroke_width=2, stroke_fill="black")
    S.save(path, optimize=True)


def main():
    a = argparse.ArgumentParser(description=__doc__); a.add_argument("move"); a.add_argument("--out", default="previews")
    a.add_argument("--quick", action="store_true"); a.add_argument("--frames", type=int, default=18); a.add_argument("--size", type=int, default=360)
    a.add_argument("--yaw", type=float); a.add_argument("--from", dest="a", type=float, default=0); a.add_argument("--to", dest="b", type=float)
    o = a.parse_args(); mv = Move.load(o.move); name = Path(o.move).stem; os.makedirs(o.out, exist_ok=True)
    if o.yaw is not None: mv.data.setdefault("camera", {})["yaw"] = o.yaw
    tmp = tempfile.mkdtemp()
    # keep Blender's own messages out of the way
    log = os.dup(1); null = os.open(os.devnull, os.O_WRONLY); os.dup2(null, 1)
    try:
        if o.quick:
            b = o.b or mv.length; ts = [o.a+(b-o.a)*i/(o.frames-1) for i in range(o.frames)]
            sheet(render(mv, ts, 200, 4, tmp), ts, f"{o.out}/{name}.quick.png", 6)
        else:
            fps = 50; n = round(mv.length*fps); ts = [min(i/fps, mv.length) for i in range(n + (0 if mv.loop else 1))]
            hits = [e[0] for e in mv.data.get("events", []) if e[1].startswith("Hit") and "target" in mv.data]
            if hits: ts += [ts[-1]+(i+1)/fps for i in range(max(0, round((hits[-1]+1.0-ts[-1])*fps)))]  # long enough to see it land
            stops = [0]*len(ts)
            for h in hits:  # like in a game: everything stands still for a blink when the hit lands
                k = next(i for i, t in enumerate(ts) if t >= h-1e-6); f = freeze(h == hits[-1]); ts[k:k+1] = [h]*f; stops[k:k+1] = list(range(1, f+1))
            files = render(mv, ts, o.size, 8 if o.size > 300 else 3, tmp, stops)
            for f in files: title(f, mv.data["name"])
            seq = files if mv.loop else [files[0]]*10+files+[files[-1]]*12
            os.makedirs(tmp+"/g"); [shutil.copy(f, f"{tmp}/g/{i:03d}.png") for i, f in enumerate(seq)]
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", f"{tmp}/g/%03d.png", "-vf",
                "split[a][b];[a]palettegen=max_colors=112:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle",
                f"{o.out}/{name}.gif"], check=True)
            pick = [round(i*(len(files)-1)/7) for i in range(8)]
            ims = [files[i] for i in pick]; sheet(ims, [ts[i] for i in pick], f"{o.out}/{name}.png", 8)
    finally:
        os.dup2(log, 1); shutil.rmtree(tmp, ignore_errors=True)
    print("made", name)


if __name__ == "__main__":
    main()
