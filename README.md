# Roblox Motion Library

**Free R6 moves that feel like a real game. Drop them into yours, no credit needed.**

<!-- moves -->
<table>
<tr><td align="center" width="33%"><img src="previews/heavy_slam.gif" width="260" alt="Heavy Slam"><br><b>Heavy Slam</b><br>Both fists go up, hang for a moment, then smash the ground.<br><sub>1.55 s, R6, by <a href="https://github.com/Tridentsurvival">Tridentsurvival</a><br>Passed AI check</sub><br><a href="../../releases/latest/download/heavy_slam.rbxmx">Download</a></td><td align="center" width="33%"><img src="previews/flying_kick.gif" width="260" alt="Flying Kick"><br><b>Flying Kick</b><br>A short run-up, a leap, and one leg goes straight through the target.<br><sub>1.6 s, R6, by <a href="https://github.com/Tridentsurvival">Tridentsurvival</a><br>Passed AI check</sub><br><a href="../../releases/latest/download/flying_kick.rbxmx">Download</a></td><td align="center" width="33%"><img src="previews/spin_slash.gif" width="260" alt="Spin Slash"><br><b>Spin Slash</b><br>Leaps up, spins all the way round and cuts through the front on the way down. For swords, axes and bats.<br><sub>1.95 s, R6, by <a href="https://github.com/Tridentsurvival">Tridentsurvival</a><br>Passed AI check</sub><br><a href="../../releases/latest/download/spin_slash.rbxmx">Download</a></td></tr>
<tr><td align="center" width="33%"><img src="previews/big_swing.gif" width="260" alt="Big Swing"><br><b>Big Swing</b><br>A full-body swing with a bat, hammer or any long tool. Hit lands in front.<br><sub>1.45 s, R6, by <a href="https://github.com/Tridentsurvival">Tridentsurvival</a><br>Passed AI check</sub><br><a href="../../releases/latest/download/big_swing.rbxmx">Download</a></td><td align="center" width="33%"><img src="previews/rising_uppercut.gif" width="260" alt="Rising Uppercut"><br><b>Rising Uppercut</b><br>Winds up low, then the fist takes the whole body off the floor.<br><sub>1.5 s, R6, by <a href="https://github.com/Tridentsurvival">Tridentsurvival</a><br>Passed AI check</sub><br><a href="../../releases/latest/download/rising_uppercut.rbxmx">Download</a></td><td align="center" width="33%"><img src="previews/throw.gif" width="260" alt="Throw"><br><b>Throw</b><br>Long wind-up, a step, and the arm whips over the top. Let go of your item on Release.<br><sub>1.3 s, R6, by <a href="https://github.com/Tridentsurvival">Tridentsurvival</a><br>Passed AI check</sub><br><a href="../../releases/latest/download/throw.rbxmx">Download</a></td></tr>
<tr><td align="center" width="33%"><img src="previews/victory.gif" width="260" alt="Victory"><br><b>Victory</b><br>Crouch, jump with both fists up, land and pump twice. For wins, level ups and big rewards.<br><sub>1.9 s, R6, by <a href="https://github.com/Tridentsurvival">Tridentsurvival</a><br>Passed AI check</sub><br><a href="../../releases/latest/download/victory.rbxmx">Download</a></td><td align="center" width="33%"><img src="previews/hard_landing.gif" width="260" alt="Hard Landing"><br><b>Hard Landing</b><br>Play it when the feet touch the floor after a big drop. One fist hits the ground, then a slow rise.<br><sub>1.1 s, R6, by <a href="https://github.com/Tridentsurvival">Tridentsurvival</a><br>Passed AI check</sub><br><a href="../../releases/latest/download/hard_landing.rbxmx">Download</a></td></tr>
</table>
<!-- /moves -->

### [Download everything](../../releases/latest/download/RobloxMotionLibrary.rbxmx) &nbsp; | &nbsp; [Add your move](CONTRIBUTING.md) &nbsp; | &nbsp; [Moves people want](WANTED.md)

Why this exists: an uploaded Roblox animation only plays for the person or group that owns it. So we share the movement itself. You upload your own copy, and it works in your game.

> **New project.** The maths is tested, and the files give the same poses as the previews. The test inside Roblox Studio is planned for January 2027, so until then, tell us if something looks wrong.

## Use a move

1. **[Download the library](../../releases/latest/download/RobloxMotionLibrary.rbxmx)** and drag the file into Roblox Studio.
2. Put the `RobloxMotionLibrary` folder in `ReplicatedStorage`.
3. Play a move from a LocalScript:

```lua
local Library = game.ReplicatedStorage.RobloxMotionLibrary
local MotionPlayer = require(Library.MotionPlayer)
local character = game.Players.LocalPlayer.Character

MotionPlayer.play(character, require(Library.Moves.heavy_slam), {
	onEvent = function(name)
		if name == "Hit" then print("shake the camera here") end
	end,
})
```

Your character must be R6. This way only you see the move, so tell the other players' scripts with a RemoteEvent.

**Rather use normal Roblox animations?** Open `Animations` in the folder, right-click a move, choose **Save to Roblox**, and use the ID you get. Then everyone sees it, and it works with your normal animation code.

## What the labels mean


- **Draft:** new, and passes the automatic checks.
- **Passed AI check:** an AI judge that did not make the move, and did not know whose it was, scored it at least as high as the average of two clips from a hit Roblox game.
- **Works in Studio:** tried in Roblox Studio.
- **Approved by people:** real developers said they like it.

## Add your move

You do not need to code. Make a move in Studio, turn it into text with our script, paste it on GitHub. The [guide](CONTRIBUTING.md) takes about 10 minutes.

- One move is one small file, so nothing can break.
- A robot checks it and draws the preview for you.
- A person answers within a day.
- Your name goes under your move and in the list here.

## Helpers

<!-- helpers -->
- [Tridentsurvival](https://github.com/Tridentsurvival): Heavy Slam, Flying Kick, Spin Slash, Big Swing, Rising Uppercut, Throw, Victory, Hard Landing
<!-- /helpers -->

## How it was made

The first moves, the tools and this page were made with AI (Claude). Every move has to pass the checks in [`tools/check.py`](tools/check.py): no twitching, no joints that jump, feet that stay where they stand, no even robot speed. Moves made by hand are just as welcome, or more.

[MIT licence](LICENSE): use it in any game, also ones that earn money. Not connected to Roblox Corporation.
