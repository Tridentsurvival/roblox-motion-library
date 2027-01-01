"""Draws a move with Blender (pip install bpy). No Roblox Studio needed.
python tools/preview.py moves/NAME.json --out previews
Makes NAME.gif and NAME.png (a strip of frames). --quick is a small rough sheet."""
import argparse, math, os, shutil, subprocess, sys, tempfile
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(Path(__file__).parent))
from motion import Move, FLOOR

COLOURS = {"skin": "F2C48D", "shirt": "E8553A", "pants": "2E4057", "glove": "FFF1DC",
           "shoe": "FFF1DC", "floor": "6C8A76", "wood": "B9783F", "ball": "F7C548", "dark": "22242E"}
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


def build_r6():
    e = {}
    for n in ("Torso", "Head", "Right Arm", "Left Arm", "Right Leg", "Left Leg"):
        bpy.ops.object.empty_add(); e[n] = bpy.context.object
    g = .02
    box((2-g, 2-g, 1-g), "shirt", parent=e["Torso"])
    cylinder(.6, 1.15, "skin", (0, 0, 0), e["Head"], round_=.2, verts=48)
    for x in (-.2, .2): box((.13, .3, .1), "dark", .04, (x, .07, -.58), e["Head"])
    for s in ("Right", "Left"):
        a, l = e[s+" Arm"], e[s+" Leg"]
        box((1-g, .8, 1-g), "shirt", centre=(0, .6, 0), parent=a)
        box((.95, .75, .95), "skin", centre=(0, -.15, 0), parent=a)
        box((1-g, .55, 1-g), "glove", centre=(0, -.72, 0), parent=a)
        box((1-g, 1.5, 1-g), "pants", centre=(0, .24, 0), parent=l)
        box((1-g, .5, 1-g), "shoe", centre=(0, -.74, 0), parent=l)
    return e


def scene(size, samples, cam):
    s = bpy.context.scene
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    s.render.engine = "CYCLES"; s.cycles.samples = samples; s.cycles.use_denoising = True
    s.cycles.max_bounces = 3; s.render.use_persistent_data = True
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
    bg = w.node_tree.nodes.get("Background"); bg.inputs[0].default_value = (.42, .36, .62, 1); bg.inputs[1].default_value = .9
    bpy.ops.object.light_add(type="SUN"); sun = bpy.context.object
    sun.data.energy = 4.2; sun.data.angle = .08; sun.data.color = (1, .78, .52)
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


def render(move, times, size, samples, folder):
    cam = {"yaw": 25, "pitch": 14, "distance": 15, "look": (0, -.9, -.4), "sun": 75, **move.data.get("camera", {})}
    s = scene(size, samples, cam); parts = build_r6(); prop = None
    if "prop" in move.data:
        bpy.ops.object.empty_add(); prop = bpy.context.object
        if move.data["prop"]["shape"] == "crate":
            box((1.7, 1.4, 1.5), "wood", .08, parent=prop)
            for y in (-.6, .6): box((1.8, .26, 1.6), "glove", .05, (0, y, 0), prop)
        elif move.data["prop"]["shape"] == "bat":  # points out of the hand, along the arm
            cylinder(.14, 1.0, "dark", (0, -.2, 0), prop, .04)
            cylinder(.3, 2.0, "wood", (0, -1.6, 0), prop, .12)
        else:
            bpy.ops.mesh.primitive_uv_sphere_add(radius=.5, segments=32, ring_count=20); b = bpy.context.object
            for f in b.data.polygons: f.use_smooth = True
            b.data.materials.append(material("ball")); b.parent = prop
    out = []
    for i, t in enumerate(times):
        for n, (R, P) in move.world(t).items():
            if n in parts: place(parts[n], R, P)
        if prop: place(prop, *prop_position(move, t))
        f = f"{folder}/{i:03d}.png"; s.render.filepath = f
        bpy.ops.render.render(write_still=True); out.append(f)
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
            sheet(render(mv, ts, 200, 6, tmp), ts, f"{o.out}/{name}.quick.png", 6)
        else:
            fps = 25; n = round(mv.length*fps)
            ts = [i/fps for i in range(n + (0 if mv.loop else 1))]; files = render(mv, ts, 360, 16, tmp)
            hold = [] if mv.loop else [files[0]]*6
            tail = [] if mv.loop else [files[-1]]*10
            for f in files: title(f, mv.data["name"])
            seq = hold+files+tail
            os.makedirs(tmp+"/g"); [shutil.copy(f, f"{tmp}/g/{i:03d}.png") for i, f in enumerate(seq)]
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", f"{tmp}/g/%03d.png", "-vf",
                "split[a][b];[a]palettegen=max_colors=128:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle",
                f"{o.out}/{name}.gif"], check=True)
            pick = [round(i*(len(files)-1)/7) for i in range(8)]
            ims = [files[i] for i in pick]; sheet(ims, [ts[i] for i in pick], f"{o.out}/{name}.png", 8)
    finally:
        os.dup2(log, 1); shutil.rmtree(tmp, ignore_errors=True)
    print("made", name)


if __name__ == "__main__":
    main()
