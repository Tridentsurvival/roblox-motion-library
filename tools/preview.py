"""Draws a move with Blender (pip install bpy). No Roblox Studio needed.
python tools/preview.py moves/NAME.json --out previews
Makes NAME.gif and NAME.png (a strip of frames). --quick is a small rough sheet."""
import argparse, math, os, shutil, subprocess, sys, tempfile
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(Path(__file__).parent))
from motion import Move, FLOOR, euler_to_quat, quat_to_matrix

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
    from mathutils import Vector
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


FREEZE = 4  # pictures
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
    first = [m for m in marks if t < m+.12][0]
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
        e = [(m+u*.5*(1-i/steps), m-u*.5*(1-i/steps)) for i, (m, u) in enumerate(zip(mid, up))]
    pts = [p for i, (a, b) in enumerate(e) for p in (b + (a-b)*(1-i/steps), b)]; faces, which = [], []
    for i in range(steps):
        if speed[i] > 26: faces.append((2*i, 2*i+1, 2*i+3, 2*i+2)); which.append(min(7, i*8//steps))
    if not faces: return None
    return mesh(pts, faces, [glow(f"swoosh{i}", (1, .93, .75), 1.5, .8*(1-i/8)**1.3) for i in range(8)], which)


def burst(at, age, towards, seed, big=1.0):
    """A star and a few sparks where the hit lands. age goes from 0 to 1."""
    rng = np.random.default_rng(seed); z = towards/np.linalg.norm(towards); x = np.cross([0, 1, 0], z); x /= np.linalg.norm(x); y = np.cross(z, x)
    pts, faces, which = [], [], []; n = 11; grow = 1-(1-age)**3
    for i in range(n):
        a = 2*math.pi*(i+rng.uniform(-.3, .3))/n; d = math.cos(a)*x + math.sin(a)*y; s = math.cos(a)*y - math.sin(a)*x
        far = big*rng.uniform(1.3, 2.9)*(.55+.6*grow); near = far*grow*.6; w = big*(.22*(1-age)+.02); k = len(pts)
        pts += [at+d*near, at+d*(near+far)/2+s*w, at+d*far, at+d*(near+far)/2-s*w]; faces.append((k, k+1, k+2, k+3)); which.append(0)
    if age < .45:
        k = len(pts); r = .95*big*(1-age*1.6)
        pts += [at+z*.05+(math.cos(a)*x+math.sin(a)*y)*r*(1 if i % 2 else .55) for i, a in enumerate(np.linspace(0, 2*math.pi, 16, endpoint=False))]; faces.append(tuple(range(k, k+16))); which.append(0)
    return mesh(pts, faces, [glow("burst", (1, .95, .8), 3, .95)], which)


def dust(at, age, seed):
    """Small blocks that fly up where something heavy lands"""
    rng = np.random.default_rng(seed); out = []
    for i in range(9):
        a = 2*math.pi*i/9+rng.uniform(-.3, .3); s = rng.uniform(.14, .36)*(1-age**3); t = age*.55; v = rng.uniform(4, 8)
        o = box((s, s, s), "floor", .02); place(o, quat_to_matrix(euler_to_quat(*(rng.uniform(-400, 400, 3)*t))), np.array([at[0]+math.cos(a)*v*t, max(FLOOR+s/2, FLOOR+.1+rng.uniform(6, 11)*t-22*t*t), at[2]+math.sin(a)*v*t])); out.append(o)
    return out


def hurt(target, age, frozen, small=False):
    """The dummy: stands, then flies. {part: (rotation, position)}"""
    at = np.array(target["at"], float); push = np.array(target["push"], float); face = quat_to_matrix(euler_to_quat(0, 180, 0))
    if age is None: body, limb, P = face, 0, at
    else:
        t = max(0, age); limb = 1-math.exp(-16*(t+.03)); turn = target.get("turn", 60)
        P = at + push*t + np.array([0, -34, 0])*t*t/2; P[1] = max(P[1], at[1]-1.9 if abs(turn) > 45 else at[1])
        if small: limb = .6*math.exp(-9*t); P = at + np.array([0, 0, -.5])*math.exp(-9*t)
        if frozen: P = at + push*.012 + np.array([.1*(-1)**frozen, 0, 0]); limb = .55
        body = quat_to_matrix(euler_to_quat(turn*(1-math.exp(-5*t)) if not small else 22*math.exp(-9*t), 0, 0)) @ face
    out = {"Torso": (body, P)}
    for n, j, c, r in (("Head", (0, 1, 0), (0, -.5, 0), (-35, 0, 0)), ("Right Arm", (1, .5, 0), (-.5, .5, 0), (80, 0, 35)), ("Left Arm", (-1, .5, 0), (.5, .5, 0), (95, 0, -25)),
                       ("Right Leg", (1, -1, 0), (.5, 1, 0), (55, 0, 8)), ("Left Leg", (-1, -1, 0), (-.5, 1, 0), (25, 0, -10))):
        R = body @ quat_to_matrix(euler_to_quat(*(np.array(r, float)*limb))); out[n] = (R, P + body @ np.array(j, float) - R @ np.array(c, float))
    return out


def render(move, times, size, samples, folder, stops=None):
    """stops[i] > 0: this picture is part of the short freeze on the hit"""
    cam = {"yaw": 25, "pitch": 14, "distance": 15, "look": (0, -.9, -.4), "sun": 75, **move.data.get("camera", {})}
    s = scene(size, samples, cam); parts = build_r6(); d = move.data
    prop = build_prop(d["prop"]["shape"]) if "prop" in d else None
    hits = [e[0] for e in d.get("events", []) if e[1].startswith("Hit")]; grounds = [e[0] for e in d.get("events", []) if e[1] in ("Land", "Slam")]
    dummy = build_r6("target", "target", "target dark", "target", "target dark") if "target" in d else None
    normal = {o: o.data.materials[0] for o in bpy.data.objects if dummy and o.parent in dummy.values()}; base = s.camera.location.copy()
    out = []
    for i, t in enumerate(times):
        fx = []; stop = stops[i] if stops else 0
        for n, (R, P) in move.world(t).items():
            if n in parts: place(parts[n], R, P)
        if prop: place(prop, *prop_position(move, t))
        last = max([h for h in hits if h <= t+1e-4], default=None); age = None if last is None else t-last
        if (w := swoosh(move, t)): fx.append(w)
        if dummy:
            for n, (R, P) in hurt(d["target"] if last == hits[-1] else {"at": d["target"]["at"], "push": [0, 0, 0], "turn": 0}, age, stop, last != hits[-1]).items(): place(dummy[n], R, P)
            white = stop == 1  # one picture only: no strobing
            for o, m in normal.items(): o.data.materials[0] = glow("white", (1, .86, .8), .8, .6) if white else m
            if age is not None and age < .09:
                at = np.array(d["target"]["at"], float)+np.array([0, .3, .75])
                if edge(move, last): at = at*.5+np.clip(edge(move, last)[1], at-1.2, at+1.2)*.5
                see = np.array(TO_BLENDER.T @ np.array(base))-at; at = at+see/np.linalg.norm(see)*1.6
                fx.append(burst(at, min(.99, (age+stop*.01)/.13), np.array(TO_BLENDER.T @ np.array(base))-at, 3+hits.index(last), 1 if last == hits[-1] else .62))
        for g in grounds:
            if 0 <= t-g < .4:
                e = edge(move, g); at = e[1] if e and d.get("prop") and any(x[1] == "Slam" and x[0] == g for x in d["events"]) else move.world(g)["Torso"][1]
                fx += dust(at, (t-g)/.4, 5)
        shake = 0 if age is None or age > .2 else .14*(1-age/.2)
        s.camera.location = base; s.camera.location.z += shake*math.cos(i*2.6); s.camera.location.x += shake*.6*math.sin(i*2.1)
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
    a.add_argument("--quick", action="store_true"); a.add_argument("--frames", type=int, default=18)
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
            fps = 50; n = round(mv.length*fps); ts = [min(i/fps, mv.length) for i in range(n + (0 if mv.loop else 1))]; stops = [0]*len(ts)
            # like in a game: everything stands still for a blink when the hit lands
            for h in [e[0] for e in mv.data.get("events", []) if e[1].startswith("Hit") and "target" in mv.data]:
                k = next(i for i, t in enumerate(ts) if t >= h-1e-6); ts[k:k+1] = [h]*FREEZE; stops[k:k+1] = list(range(1, FREEZE+1))
            files = render(mv, ts, 360, 8, tmp, stops)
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
