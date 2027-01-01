"""Checks move files. Uses only Python and numpy, and never runs anything from a move file.
python tools/check.py moves/flying_kick.json     (or no names = every move)"""
import json, math, re, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from motion import Move, RIGS, FLOOR, corners

NEED = {"format", "name", "rig", "by", "about", "tags", "priority", "length", "loop", "tracks"}
MAY = {"starts", "ends", "events", "curve", "camera", "prop", "slides", "target", "trail"}
PRIORITY = {"Idle", "Movement", "Action", "Action2", "Action3", "Action4"}
STEP = 1/60


def num(x): return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def text(x, n): return isinstance(x, str) and 0 < len(x.strip()) <= n and not re.search(r"[<>\[\]`|\n\r]", x)


def check_file(path):
    """Is the file written correctly? Returns (data, problems)."""
    bad = []
    if not re.fullmatch(r"[a-z0-9]+(_[a-z0-9]+)*\.json", path.name):
        bad.append("the file name must look like my_move.json (small letters, numbers and _)")
    if path.is_symlink() or path.stat().st_size > 300_000: return None, ["the file is over 300 KB or is a link"]
    try: d = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e: return None, [f"this is not correct JSON: {e}"]
    if not isinstance(d, dict): return None, ["the file must start with { and end with }"]
    if NEED - d.keys(): return None, [f"missing: {', '.join(sorted(NEED - d.keys()))}"]
    if d.keys() - NEED - MAY: bad.append(f"unknown: {', '.join(sorted(d.keys() - NEED - MAY))}")
    if d["format"] != 1: bad.append("format must be 1")
    if d["rig"] not in RIGS: return None, bad + [f"rig must be one of: {', '.join(RIGS)}"]
    if not text(d["name"], 30): bad.append("name: 1 to 30 plain letters")
    if not text(d["about"], 140): bad.append("about: one plain sentence, 140 letters at most")
    if not (isinstance(d["by"], str) and re.fullmatch(r"[A-Za-z0-9](?:-?[A-Za-z0-9]){0,38}", d["by"])): bad.append("by: your GitHub name, without @")
    elif d["by"] == "your-github-name": bad.append("by: write your own GitHub name instead of your-github-name")
    if d["name"] == "My Move" or d["about"] == "One plain sentence about the move.": bad.append("name and about: write your own")
    if not (isinstance(d["tags"], list) and 0 < len(d["tags"]) < 7 and all(isinstance(t, str) and re.fullmatch("[a-z0-9-]{2,20}", t) for t in d["tags"])):
        bad.append("tags: 1 to 6 words in small letters")
    if d["priority"] not in PRIORITY: bad.append(f"priority must be one of: {', '.join(sorted(PRIORITY))}")
    if not isinstance(d["loop"], bool): bad.append("loop must be true or false")
    if d.get("curve", "smooth") not in ("smooth", "linear"): bad.append("curve must be smooth or linear")
    if not isinstance(d.get("slides", False), bool): bad.append("slides must be true or false")
    for k in ("starts", "ends"):
        if not text(d.get(k, "neutral"), 20): bad.append(f"{k}: one word, like neutral")
    if not (num(d["length"]) and .1 <= d["length"] <= 10): return None, bad + ["length must be 0.1 to 10 seconds"]
    L = d["length"]; ev = d.get("events", [])
    if not (isinstance(ev, list) and len(ev) <= 20 and all(isinstance(e, list) and len(e) == 2 and num(e[0]) and 0 <= e[0] <= L and isinstance(e[1], str) and re.fullmatch("[A-Za-z0-9_]{1,30}", e[1]) for e in ev)):
        bad.append('events must look like [[0.5, "Hit"]], inside the length')
    cam = d.get("camera", {}); rng = {"yaw": 360, "pitch": 60, "distance": 40, "sun": 360}
    if not (isinstance(cam, dict) and all((k in rng and num(v) and abs(v) <= rng[k]) or (k == "look" and vec(v)) for k, v in cam.items())):
        bad.append("camera: only yaw, pitch, distance, sun and look")
    if "prop" in d:
        p = d["prop"]
        ok = (isinstance(p, dict) and p.get("shape") in ("ball", "crate", "bat", "sword", "hammer") and isinstance(p.get("hands"), list) and p["hands"]
              and all(h in ("Right Arm", "Left Arm") for h in p["hands"]) and not p.keys() - {"shape", "hands", "offset", "grab", "release", "rest", "velocity"}
              and all(num(p[k]) for k in ("grab", "release") if k in p) and all(vec(p[k]) for k in ("offset", "rest", "velocity") if k in p)
              and ("release" not in p or "velocity" in p))
        if not ok: bad.append("prop: see docs/format.md")
    if "target" in d:
        g = d["target"]
        if not (isinstance(g, dict) and not g.keys() - {"at", "push", "turn", "react"} and {"at", "push"} <= g.keys() and vec(g["at"]) and vec(g["push"]) and num(g.get("turn", 0)) and abs(g.get("turn", 0)) <= 1080
                and isinstance(g.get("react", []), list) and all(r in ("head", "side", "gut", "launch") for r in g.get("react", []))):
            bad.append("target: see docs/format.md")
    if "trail" in d and d["trail"] not in RIGS[d["rig"]]: bad.append("trail: the name of a body part")
    if not (isinstance(d["tracks"], dict) and d["tracks"]): return None, bad + ["tracks must have at least one body part"]
    for n, ks in d["tracks"].items():
        if n not in RIGS[d["rig"]]: bad.append(f"unknown body part: {str(n)[:30]}"); continue
        if not (isinstance(ks, list) and 2 <= len(ks) <= 700 and all(isinstance(k, list) and len(k) == 7 and all(map(num, k)) for k in ks)):
            bad.append(f"{n}: every key needs 7 numbers: time, 3 for position, 3 for angle"); continue
        t = [k[0] for k in ks]
        if t[0] != 0 or abs(t[-1]-L) > .002 or any(b-a < .004 for a, b in zip(t, t[1:])): bad.append(f"{n}: times must go up from 0 to {L}")
        if any(abs(v) > 30 for k in ks for v in k[1:4]) or any(abs(v) > 1080 for k in ks for v in k[4:]): bad.append(f"{n}: a number is far too big")
    return (None if bad else d), bad


def vec(v): return isinstance(v, list) and len(v) == 3 and all(num(x) and abs(x) <= 100 for x in v)


def angle(a, b): return math.degrees(2*math.acos(min(1, abs(float(np.dot(a, b))))))


def spin(a, b):
    w = np.array([a[0]*b[0]+a[1:]@b[1:], *(a[0]*b[1:] - b[0]*a[1:] - np.cross(a[1:], b[1:]))]); w = w if w[0] >= 0 else -w
    return 2*np.degrees(w[1:])


def check_motion(d):
    """Does it move well? Returns (problems, numbers)."""
    mv = Move(d); bad = []; N = round(mv.length/STEP); ts = [min(i*STEP, mv.length) for i in range(N+1)]
    speeds = {}
    for n in mv.tracks:
        q = [mv.local(n, t)[1] for t in ts]; p = np.array([mv.local(n, t)[0] for t in ts])
        w = np.array([spin(a, b) for a, b in zip(q, q[1:])]); s = np.linalg.norm(w, axis=1); speeds[n] = s/STEP
        if s.max(initial=0) > 75: bad.append(f"{n} jumps {s.max():.0f} degrees in one frame at {ts[int(s.argmax())]:.2f} s")
        dp = np.linalg.norm(np.diff(p, axis=0), axis=1)
        if dp.max(initial=0) > 1.2: bad.append(f"{n} jumps {dp.max():.1f} studs in one frame at {ts[int(dp.argmax())]:.2f} s")
        # twitch: turns back and forth twice within 0.13 s
        flips = [i for i in range(1, len(w)) if s[i] > 1.2 and s[i-1] > 1.2 and w[i] @ w[i-1] < -.3*s[i]*s[i-1]]
        for a, b, c in zip(flips, flips[1:], flips[2:]):
            if (c-a)*STEP <= .13: bad.append(f"{n} twitches at {ts[a]:.2f} s"); break
        for k, t in (("starts", 0), ("ends", mv.length)):
            if not mv.loop and d.get(k, "neutral") == "neutral":
                P, Q = mv.local(n, t)
                if np.linalg.norm(P) > .05 or angle(Q, np.array([1, 0, 0, 0])) > 3: bad.append(f'{n} does not {k[:-1]} in the normal standing pose. If that is on purpose, write "{k}": "holding" (or another word)')
        if mv.loop:
            (P0, Q0), (P1, Q1) = mv.local(n, 0), mv.local(n, mv.length)
            if np.linalg.norm(P0-P1) > .05 or angle(Q0, Q1) > 3: bad.append(f"{n}: the loop does not end where it starts")
    top = max(speeds, key=lambda n: speeds[n].sum()); s = speeds[top]
    even = float(s.max()/max(s.mean(), 1e-6))
    if not mv.loop and even < 1.8: bad.append(f"the speed is almost the same all the time, which looks robotic (fastest is {even:.1f} x the average, needs 1.8)")
    # feet and floor
    slide, deep = 0.0, 0.0
    W = [mv.world(t) for t in ts]
    for n in mv.rig:
        C = corners(mv.rig[n][3]); low = np.array([(P + C @ R.T)[:, 1].min() for R, P in (w[n] for w in W)]) - FLOOR
        if -low.min() > deep: deep = -low.min(); where = (n, ts[int(low.argmin())])
        if n.endswith("Leg"):
            sole = np.array([P + R @ np.array([0, -1, 0]) for R, P in (w[n] for w in W)]); start = None
            for i in range(N+2):  # how far the foot moves while it stands on the floor
                if i <= N and low[i] < .12:
                    if start is None: start = i
                    continue
                if start is not None:
                    a, b = (start+2 if start else 0), (i-2 if i <= N else N+1)  # not the moments it lands and lifts
                    for j in range(a, b):
                        far = float(np.linalg.norm((sole[j]-sole[a])[[0, 2]]))
                        if far > slide: slide, foot = far, (n, ts[j])
                start = None
    if deep > .45: bad.append(f"{where[0]} goes {deep:.2f} studs into the floor at {where[1]:.2f} s")
    if slide > .5 and not d.get("slides"): bad.append(f'{foot[0]} slides {slide:.1f} studs on the floor near {foot[1]:.2f} s. Lift the foot, or write "slides": true if it is on purpose')
    return bad, f"(fastest part {even:.1f} x the average, feet slide {slide:.2f} studs of 0.50 allowed, {deep:.2f} studs into the floor of 0.45 allowed)"


def main(names):
    root = Path(__file__).resolve().parent.parent
    files = [Path(n) for n in names] or sorted((root/"moves").glob("*")); failed = 0
    for f in files:
        d, bad = check_file(f); info = ""
        if d: bad, info = check_motion(d)
        if d and not bad: print(f"OK    {f.name}  {info}")
        else:
            failed += 1; print(f"FIX   {f.name}"); [print("      -", b) for b in bad]
    if not files: print("no moves found"); return 1
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
