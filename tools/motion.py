"""Reads a move file (JSON) and works out where every body part is at any time.

Roblox axes: X = right, Y = up, -Z = forward. Angles are degrees, applied like
CFrame.fromEulerAnglesYXZ(x, y, z). Every key is [time, px, py, pz, rx, ry, rz]
and is measured around the joint, in the space of the parent part.
All zeros = the normal standing pose.
"""
import json, math
import numpy as np

# part: (parent, joint position in the parent, joint position in the part, size)
RIGS = {"R6": {
    "Torso":     ("Root",  (0, 0, 0),    (0, 0, 0),      (2, 2, 1)),
    "Head":      ("Torso", (0, 1, 0),    (0, -0.5, 0),   (1.2, 1.2, 1.2)),
    "Right Arm": ("Torso", (1, 0.5, 0),  (-0.5, 0.5, 0), (1, 2, 1)),
    "Left Arm":  ("Torso", (-1, 0.5, 0), (0.5, 0.5, 0),  (1, 2, 1)),
    "Right Leg": ("Torso", (1, -1, 0),   (0.5, 1, 0),    (1, 2, 1)),
    "Left Leg":  ("Torso", (-1, -1, 0),  (-0.5, 1, 0),   (1, 2, 1)),
}}
FLOOR = -3.0  # the floor, measured from the middle of the root part


def euler_to_quat(rx, ry, rz):
    hx, hy, hz = (math.radians(a) / 2 for a in (rx, ry, rz))
    cx, sx, cy, sy, cz, sz = (math.cos(hx), math.sin(hx), math.cos(hy),
                              math.sin(hy), math.cos(hz), math.sin(hz))
    return np.array([cy*cx*cz + sy*sx*sz, cy*sx*cz + sy*cx*sz,
                     sy*cx*cz - cy*sx*sz, cy*cx*sz - sy*sx*cz])


def quat_to_matrix(q):
    w, x, y, z = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                     [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                     [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])


def matrix_to_euler(m):
    x = math.asin(max(-1, min(1, -m[1][2])))
    if abs(m[1][2]) < 0.99999:
        y, z = math.atan2(m[0][2], m[2][2]), math.atan2(m[1][0], m[1][1])
    else:
        y, z = math.atan2(-m[2][0], m[0][0]), 0.0
    return [math.degrees(a) for a in (x, y, z)]


class Track:
    """One body part. 'smooth' runs a curve through the keys, 'linear' goes straight."""

    def __init__(self, keys, smooth, loop):
        self.t = np.array([k[0] for k in keys], float)
        v = []
        for k in keys:
            q = euler_to_quat(*k[4:7])
            if v and np.dot(v[-1][3:], q) < 0:
                q = -q
            v.append(np.concatenate([k[1:4], q]))
        self.v, n = np.array(v, float), len(keys)
        self.m = np.zeros_like(self.v)
        if smooth and n > 2:
            d = (self.v[1:] - self.v[:-1]) / (self.t[1:] - self.t[:-1])[:, None]
            h = self.t[1:] - self.t[:-1]
            for i in range(1, n-1):
                self.m[i] = (h[i]*d[i-1] + h[i-1]*d[i]) / (h[i] + h[i-1])
            if loop:
                flip = 1 if np.dot(self.v[0][3:], self.v[-1][3:]) >= 0 else -1
                last = d[-1].copy(); last[3:] *= flip
                self.m[0] = (h[0]*last + h[-1]*d[0]) / (h[0] + h[-1])
                self.m[-1] = self.m[0].copy(); self.m[-1][3:] *= flip
        self.smooth = smooth

    def at(self, t):
        if t <= self.t[0]: p = self.v[0]
        elif t >= self.t[-1]: p = self.v[-1]
        else:
            i = int(np.searchsorted(self.t, t, side="right")) - 1
            h = self.t[i+1] - self.t[i]; u = (t - self.t[i]) / h
            a, b = self.v[i], self.v[i+1]
            if self.smooth:
                u2, u3 = u*u, u*u*u
                p = ((2*u3-3*u2+1)*a + (u3-2*u2+u)*h*self.m[i]
                     + (3*u2-2*u3)*b + (u3-u2)*h*self.m[i+1])
            else: p = a + (b-a)*u
        return p[:3], p[3:] / np.linalg.norm(p[3:])


class Move:
    def __init__(self, data):
        self.data, self.rig = data, RIGS[data["rig"]]
        self.length, self.loop = data["length"], data.get("loop", False)
        self.tracks = {n: Track(k, data.get("curve", "smooth") == "smooth", self.loop)
                       for n, k in data["tracks"].items()}

    @classmethod
    def load(cls, path):
        with open(path, encoding="utf-8") as f:
            return cls(json.load(f))

    def local(self, part, t):
        if part in self.tracks: return self.tracks[part].at(t)
        return np.zeros(3), np.array([1.0, 0, 0, 0])

    def world(self, t):
        """{part: (3x3 rotation, centre position)}, the root part is at 0,0,0."""
        out = {"Root": (np.eye(3), np.zeros(3))}
        for n, (parent, a, b, _) in self.rig.items():
            R, P = out[parent]; p, q = self.local(n, t)
            r = R @ quat_to_matrix(q)
            out[n] = (r, P + R @ (np.array(a) + p) - r @ np.array(b))
        return out


def corners(size):
    return np.array([[x*size[0]/2, y*size[1]/2, z*size[2]/2]
                     for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)])
