# Moves people want

Pick one and [add it](CONTRIBUTING.md). Two people may do the same move, and both can be accepted if they look different. Write in an [issue](../../issues) if you want to say "this one is mine".

Everything is R6. The times are only tips.

| Move | File name | Tip |
|---|---|---|
| Punch | `punch` | One straight punch. The hips turn first |
| Kick | `kick` | Stand on one leg, hold the kick for a moment |
| Getting hit | `hit_light` | A small one, 0.4 s, for fast combos |
| Uppercut | `uppercut` | Dip first, then everything goes up. Feet may leave the floor |
| Block | `block` | Arms up within 0.1 s. `"ends": "blocking"` |
| Block hit | `block_hit` | Starts and ends blocking, pushed back half a step |
| Dodge left | `dodge_left` | Push off with the right foot |
| Dodge right | `dodge_right` | Its own move, not only mirrored |
| Back dash | `back_dash` | Low and quick, 0.4 s |
| Front roll | `front_roll` | One full turn, lands on the feet |
| Knockdown | `knockdown` | Ends on the back. `"ends": "lying"` |
| Get up | `get_up` | Starts on the back. `"starts": "lying"` |
| Stunned | `stunned` | A loop, heavy head, 1.5 s |
| Sword swing down | `sword_down` | The hit within 0.1 s |
| Sword swing side | `sword_side` | The chest turns first, the arm follows |
| Sword stab | `sword_stab` | Long step forward |
| Ground pound from the air | `air_slam` | `"starts": "falling"` |
| Drink | `drink` | Head back, small pause |
| Pull a lever | `pull_lever` | It is stuck at first, then gives way |
| Wave | `wave` | The whole body, not only the hand |
| Sit down | `sit_down` | `"ends": "sitting"` |
| Hard landing | `landing` | `"starts": "falling"`, the body sinks deep |
| Dance | `dance` | A loop of 1 to 4 s, your own steps |
