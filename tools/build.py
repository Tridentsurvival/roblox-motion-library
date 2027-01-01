"""Makes the files people download, from the move files:
  animations/NAME.rbxmx       a normal Roblox KeyframeSequence, to upload from Studio
  RobloxMotionLibrary.rbxmx   everything in one file: player, moves and animations
  README.md and HELPERS.md    the lists between the <!-- moves --> and <!-- helpers --> marks
python tools/build.py"""
import json, re, sys
from html import escape
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from motion import Move, quat_to_matrix
from check import check_file

ROOT = Path(__file__).resolve().parent.parent
PRIORITY = {"Idle": 0, "Movement": 1, "Action": 2, "Action2": 3, "Action3": 4, "Action4": 5}
MIDDLE = np.array([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], float)
RIGHT = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float)
LEFT = np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], float)
# How each R6 joint is turned (the rotation of its C0 and C1)
TURN = {"Torso": MIDDLE, "Head": MIDDLE, "Right Arm": RIGHT, "Right Leg": RIGHT, "Left Arm": LEFT, "Left Leg": LEFT}


def joint_space(part, p, q):
    c = TURN[part]; return c.T @ p, c.T @ quat_to_matrix(q) @ c


def item(cls, props, inner=""): return f'<Item class="{cls}"><Properties>{props}</Properties>{inner}</Item>\n'


def s(name, v): return f'<string name="{name}">{escape(str(v), quote=False)}</string>'


def pose(name, p, r, inner=""):
    v = [*p, *r.flatten()]; keys = ["X", "Y", "Z"] + [f"R{a}{b}" for a in range(3) for b in range(3)]
    cf = "".join(f"<{k}>{round(float(x), 5)+0:g}</{k}>" for k, x in zip(keys, v))
    return item("Pose", s("Name", name) + f'<CoordinateFrame name="CFrame">{cf}</CoordinateFrame><token name="EasingDirection">0</token>'
                '<token name="EasingStyle">0</token><float name="Weight">1</float>', inner)


def sequence(mv):
    """60 keyframes a second plus one on every event, straight lines between them."""
    d = mv.data; n = round(mv.length*60); times = {round(min(i/60, mv.length), 4) for i in range(n+1)} | {round(mv.length, 4)}
    events = d.get("events", [])
    times = sorted(t for t in times if all(abs(t-e[0]) > .008 for e in events) or t in (0, round(mv.length, 4)))
    times = sorted(set(times) | {round(e[0], 4) for e in events}); out = ""
    for t in times:
        made = {part: joint_space(part, *mv.local(part, t)) for part in mv.tracks}
        zero = (np.zeros(3), np.eye(3))
        limbs = "".join(pose(part, *made[part]) for part in mv.rig if part != "Torso" and part in made)
        body = pose("HumanoidRootPart", *zero, pose("Torso", *made.get("Torso", zero), limbs))
        marks = "".join(item("KeyframeMarker", s("Name", e[1]) + s("Value", "")) for e in events if abs(round(e[0], 4)-t) < 1e-6)
        out += item("Keyframe", s("Name", "Keyframe") + f'<float name="Time">{t:g}</float>', body + marks)
    return item("KeyframeSequence", s("Name", d["name"]) + f'<bool name="Loop">{str(mv.loop).lower()}</bool>'
                f'<token name="Priority">{PRIORITY[d["priority"]]}</token><float name="AuthoredHipHeight">0</float>', out)


def lua(v):
    if isinstance(v, bool): return str(v).lower()
    if isinstance(v, (int, float)): return f"{v:.7g}"
    if isinstance(v, str): return json.dumps(v)
    if isinstance(v, list): return "{" + ", ".join(map(lua, v)) + "}"
    return "{\n" + "".join(f"[{json.dumps(k)}] = {lua(x)},\n" for k, x in v.items()) + "}"


def module(name, source): return item("ModuleScript", s("Name", name) + f'<ProtectedString name="Source">{escape(source, quote=False)}</ProtectedString>')


def folder(name, inner): return item("Folder", s("Name", name), inner)


def file(inner): return f'<roblox version="4">\n{inner}</roblox>\n'


def between(path, mark, text):
    old = path.read_text(encoding="utf-8")
    new = re.sub(rf"(<!-- {mark} -->).*?(<!-- /{mark} -->)", lambda m: f"{m[1]}\n{text}\n{m[2]}", old, flags=re.S)
    path.write_text(new, encoding="utf-8", newline="\n")


def main():
    out = ROOT/"animations"; out.mkdir(exist_ok=True); [f.unlink() for f in out.glob("*.rbxmx")]
    labels = json.loads((ROOT/"labels.json").read_text()); moves = []
    for f in sorted((ROOT/"moves").glob("*.json")):
        d, bad = check_file(f)
        if bad: sys.exit(f"{f.name}: {bad[0]}")
        moves.append((f.stem, Move(d)))
    first = {n: i for i, n in enumerate(labels)}; moves.sort(key=lambda m: (first.get(m[0], 999), m[0]))
    seqs, mods = "", ""
    for name, mv in moves:
        q = sequence(mv); seqs += q; (out/f"{name}.rbxmx").write_text(file(q), newline="\n")
        data = {k: v for k, v in mv.data.items() if k not in ("camera", "prop", "format", "slides", "target", "trail")}
        mods += module(name, f'-- {mv.data["name"]} by {mv.data["by"]}. MIT licence.\nreturn {lua(data)}\n')
    player, impact = ((ROOT/"src"/f"{n}.luau").read_text() for n in ("MotionPlayer", "Impact"))
    (ROOT/"RobloxMotionLibrary.rbxmx").write_text(file(folder("RobloxMotionLibrary", module("MotionPlayer", player) + module("Impact", impact) + folder("Moves", mods) + folder("Animations", seqs))), newline="\n")
    page = "https://github.com/Tridentsurvival/roblox-motion-library/releases/latest/download"
    pictures = "\n".join(f'<a href="{page}/{n}.rbxmx"><img src="previews/{n}.gif" width="49%" alt="{m.data["name"]}"></a>' for n, m in moves)
    rows = "\n".join(f'| [{m.data["name"]}]({page}/{n}.rbxmx) | {m.data["about"]} | {labels.get(n, "Draft")} | [{m.data["by"]}](https://github.com/{m.data["by"]}) |' for n, m in moves)
    between(ROOT/"README.md", "pictures", pictures)
    between(ROOT/"README.md", "moves", "| Download | What it does | Label | Made by |\n|---|---|---|---|\n" + rows)
    who = {}
    for n, m in moves: who.setdefault(m.data["by"], []).append(m.data["name"])
    between(ROOT/"README.md", "helpers", "\n".join(f"- [{b}](https://github.com/{b}): {', '.join(x)}" for b, x in sorted(who.items())))
    print(f"built {len(moves)} moves")


if __name__ == "__main__":
    main()
