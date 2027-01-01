"""python tests/test_all.py        (the Luau test needs the `luau` program, else it is skipped)"""
import copy, json, shutil, subprocess, sys, tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT/"tools"))
from motion import Move
from check import check_file, check_motion
import build

moves = {f.stem: json.loads(f.read_text()) for f in sorted((ROOT/"moves").glob("*.json"))}


def test_animation_files_show_the_same_pose():
    """Put a body together the way Roblox does (Part0 * C0 * Transform * C1 inverse) and compare it with the preview."""
    for name, d in moves.items():
        mv = Move(d); xml = ET.fromstring(build.file(build.sequence(mv)))
        for kf in xml.iter("Item"):
            if kf.get("class") != "Keyframe": continue
            t = float(kf.find("Properties/float[@name='Time']").text); world = {"Root": (np.eye(3), np.zeros(3))}; want = mv.world(t)
            for p in kf.iter("Item"):
                part = p.find("Properties/string[@name='Name']").text
                if p.get("class") != "Pose" or part == "HumanoidRootPart": continue
                v = [float(x.text) for x in p.find("Properties/CoordinateFrame")]
                T, r = np.array(v[:3]), np.array(v[3:]).reshape(3, 3)
                parent, j0, j1, _ = mv.rig[part]; c = build.TURN[part]; R0, P0 = world[parent]
                R = R0 @ c @ r @ c.T; P = P0 + R0 @ (np.array(j0) + c @ T) - R @ np.array(j1); world[part] = (R, P)
                assert np.abs(R-want[part][0]).max() < .002 and np.abs(P-want[part][1]).max() < .002, (name, part, t)


def test_luau_player_gives_the_same_numbers():
    luau = shutil.which("luau")
    if not luau: print("  skipped: no luau program"); return
    src = (ROOT/"src/MotionPlayer.luau").read_text().replace("return MotionPlayer\n", "")
    src = "local game = { GetService = function() return {} end }\n" + src
    loop = copy.deepcopy(next(iter(moves.values()))); loop["loop"] = True
    line = copy.deepcopy(loop); line["curve"] = "linear"
    for name, d in {**moves, "loop": loop, "linear": line}.items():
        mv = Move(d); ts = [mv.length*i/23 for i in range(24)]
        code = src + f"\nlocal move = {build.lua({k: d[k] for k in ('length', 'loop', 'curve', 'tracks')})}\nfor _, t in {build.lua([float(f'{t:g}') for t in ts])} do for part, v in MotionPlayer.sample(move, t) do print(t, part, table.concat(v, ' ')) end end"
        with tempfile.NamedTemporaryFile("w", suffix=".luau") as f:
            f.write(code); f.flush(); r = subprocess.run([luau, f.name], capture_output=True, text=True, timeout=60)
        assert r.returncode == 0 and r.stdout, r.stderr + r.stdout[:500]
        for row in r.stdout.splitlines():
            t, part, v = row.split("\t"); v = np.array(v.split(), float); p, q = mv.local(part, float(t))
            assert np.abs(v[:3]-p).max() < 1e-3 and abs(abs(v[3:]@q)-1) < 1e-5, (name, part, t)


def test_studio_export_gives_the_move_back():
    luau = shutil.which("luau")
    if not luau: print("  skipped: no luau program"); return
    d = copy.deepcopy(moves["flying_kick"]); d["events"] = [[.2, "Hit1"], [.5, "Hit2"]]; mv = Move(d); mv.length = 1.5
    frames = []
    for i in range(round(mv.length*30)+1):
        t = i/30; poses = []
        for part in mv.tracks:
            p, r = build.joint_space(part, *mv.local(part, t)); poses.append([part, *map(float, p), *map(float, r.flatten())])
        frames.append({"t": t, "poses": poses, "marks": [e[1] for e in d["events"] if abs(e[0]-t) < .001]})
    code = (ROOT/"tests/export_test.luau").read_text() + f"\nSEQUENCE = build({build.lua({'frames': frames})})\n" + (ROOT/"studio/ExportMove.luau").read_text().replace("My Move", "Test").replace("your-github-name", "someone").replace("One plain sentence about the move.", "A test.")
    with tempfile.NamedTemporaryFile("w", suffix=".luau") as f:
        f.write(code); f.flush(); r = subprocess.run([luau, f.name], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr + r.stdout[:300]
    with tempfile.TemporaryDirectory() as t:
        f = Path(t)/"my_move.json"; f.write_text(r.stdout); back, bad = check_file(f); assert not bad, bad
        bad = [b for b in check_motion(back)[0] if "normal standing pose" not in b]; assert not bad, bad
    new = Move(back); assert len(back["events"]) == 2
    for i in range(round(mv.length*30)):
        for part in mv.tracks:
            (p, q), (P, Q) = mv.local(part, i/30), new.local(part, i/30)
            assert np.abs(p-P).max() < .005 and abs(q@Q) > .99999, (part, i/30)


def test_player_events_stop_and_take_over():
    luau = shutil.which("luau")
    if not luau: print("  skipped: no luau program"); return
    code = (ROOT/"tests/player_test.luau").read_text() + (ROOT/"src/MotionPlayer.luau").read_text().replace("return MotionPlayer\n", "") + (ROOT/"tests/player_test_2.luau").read_text()
    with tempfile.NamedTemporaryFile("w", suffix=".luau") as f:
        f.write(code); f.flush(); r = subprocess.run([luau, f.name], capture_output=True, text=True, timeout=60)
    assert r.stdout.strip() == "good", r.stderr + r.stdout


def test_impact_cleans_up():
    luau = shutil.which("luau")
    if not luau: print("  skipped: no luau program"); return
    code = (ROOT/"tests/impact_test.luau").read_text().replace("--IMPACT--", (ROOT/"src/Impact.luau").read_text().replace("return Impact\n", ""))
    with tempfile.NamedTemporaryFile("w", suffix=".luau") as f:
        f.write(code); f.flush(); r = subprocess.run([luau, f.name], capture_output=True, text=True, timeout=60)
    assert r.stdout.strip() == "good", r.stderr + r.stdout


def test_bad_moves_are_stopped():
    base = {"format": 1, "name": "Bad", "rig": "R6", "by": "someone", "about": "A bad move.", "tags": ["test"], "priority": "Action", "length": 1.0, "loop": False}
    def arm(*k): return {**base, "tracks": {"Right Arm": [[t, 0, 0, 0, a, 0, 0] for t, a in k]}}
    def says(d, word): bad = check_motion(d)[0]; assert any(word in b for b in bad), (word, bad)
    says(arm((0, 0), (.4, 50), (.44, 20), (.48, 50), (.52, 20), (.56, 50), (1, 0)), "twitches")
    says(arm((0, 0), (.5, 0), (.505, 150), (1, 0)), "jumps")
    says(arm((0, 0), (1, 90)), "normal standing pose")
    says({**arm((0, 0), (.5, 60), (1, 0)), "curve": "linear"}, "robotic")
    says({**arm((0, 0), (1, 90)), "loop": True}, "loop")
    says({**base, "tracks": {"Torso": [[0]*7, [.5, 0, -2, 0, 0, 0, 0], [1, 0, 0, 0, 0, 0, 0]]}}, "into the floor")
    says({**base, "tracks": {"Torso": [[0]*7, [.5, 0, 0, -2, 0, 0, 0], [1, 0, 0, 0, 0, 0, 0]]}}, "slides")
    good = json.dumps(arm((0, 0), (.3, 90), (1, 0)))
    for change in (good.replace('"someone"', '"<b>x"'), good[:-1], good.replace("Right Arm", "Tail"), good.replace("90", "NaN"), good.replace('"rig"', '"run": "x", "rig"')):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t)/"bad_move.json"; f.write_text(change); assert check_file(f)[1], change


def test_every_move_passes():
    for f in (ROOT/"moves").glob("*.json"):
        d, bad = check_file(f); assert not bad, (f.name, bad); bad = check_motion(d)[0]; assert not bad, (f.name, bad)


if __name__ == "__main__":
    failed = 0
    for name, t in list(globals().items()):
        if name.startswith("test_"):
            try: t(); print("ok  ", name)
            except AssertionError as e: failed += 1; print("FAIL", name, str(e)[:400])
    sys.exit(failed)
