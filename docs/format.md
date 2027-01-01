# The move file

One move is one JSON file in `moves/`. It holds only numbers and words, never code.

| Line | What it is |
|---|---|
| `format` | always `1` |
| `name`, `about`, `tags` | what people see and search for |
| `by` | your GitHub name, without @ |
| `rig` | `R6` (R15 comes later) |
| `priority` | `Action` for most moves. Also `Idle`, `Movement`, `Action2` to `Action4` |
| `length`, `loop` | seconds, and `true` if it repeats |
| `events` | moments a game can react to: `[[0.57, "Hit"]]` |
| `curve` | `smooth` draws a curve through your keys, `linear` goes straight between them. Files from Studio use `linear` |
| `tracks` | the keys of each body part: `Torso`, `Head`, `Right Arm`, `Left Arm`, `Right Leg`, `Left Leg` |
| `starts`, `ends` | only if the move does not start or end in the normal standing pose, for example `"ends": "holding"` |
| `slides` | `true` if a foot slides on purpose |
| `camera`, `prop`, `target`, `trail` | only for the preview picture |

## One key

`[time, x, y, z, turn x, turn y, turn z]`

Position is in studs and turns are in degrees, both measured from the normal standing pose. All zeros is standing still.
Arms, legs and head follow the torso. The character looks along -Z.

| Turn | Arm or leg | Torso or head |
|---|---|---|
| x, positive | swings forward and up (90 = straight ahead) | leans back |
| y, positive | turns to the character's left | turns to the character's left |
| z, positive | right arm lifts out to the side (the left arm uses negative) | tilts to the character's left |

The turns work like `CFrame.fromEulerAnglesYXZ(x, y, z)`.

## Preview extras

- `"camera": {"yaw": 60, "pitch": 14, "distance": 15, "look": [0, -1, 0]}`. Yaw 0 is straight in front, 90 is the character's right side.
- `"prop": {"shape": "ball", "hands": ["Right Arm"], "release": 0.52, "velocity": [-2, 14, -46]}`. The shape is `ball`, `crate`, `bat`, `sword` or `hammer` (the last three point straight out of the hand). `grab` is when the hands take it, and `rest` is where it lies before that.
- `"target": {"at": [0, 0, -4], "push": [0, 10, -20], "turn": 70}` puts a dummy in front. It is pushed away on the last event whose name starts with `Hit`, at that speed in studs a second, and falls on its back (over 90 = it flips first). `"react": ["head", "side", "gut", "launch"]` is optional and says how it takes each hit.
- `"trail": "Right Leg"` draws the swoosh from a fist or foot. Tools draw their own.
