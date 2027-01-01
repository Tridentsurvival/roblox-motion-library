# Roblox Motion Library

**Free R6 moves that feel like a real game. Drop them into yours, no credit needed.**

**[Download everything](../../releases/latest/download/RobloxMotionLibrary.rbxmx) &nbsp; | &nbsp; [Add your move](CONTRIBUTING.md) &nbsp; | &nbsp; [Moves people want](WANTED.md)**

<!-- pictures -->
<a href="https://github.com/Tridentsurvival/roblox-motion-library/releases/latest/download/punch_combo.rbxmx"><img src="previews/punch_combo.gif" width="49%" alt="Punch Combo"></a>
<a href="https://github.com/Tridentsurvival/roblox-motion-library/releases/latest/download/flying_kick.rbxmx"><img src="previews/flying_kick.gif" width="49%" alt="Flying Kick"></a>
<a href="https://github.com/Tridentsurvival/roblox-motion-library/releases/latest/download/leap_smash.rbxmx"><img src="previews/leap_smash.gif" width="49%" alt="Leap Smash"></a>
<a href="https://github.com/Tridentsurvival/roblox-motion-library/releases/latest/download/big_swing.rbxmx"><img src="previews/big_swing.gif" width="49%" alt="Big Swing"></a>
<a href="https://github.com/Tridentsurvival/roblox-motion-library/releases/latest/download/spin_slash.rbxmx"><img src="previews/spin_slash.gif" width="49%" alt="Spin Slash"></a>
<a href="https://github.com/Tridentsurvival/roblox-motion-library/releases/latest/download/rising_uppercut.rbxmx"><img src="previews/rising_uppercut.gif" width="49%" alt="Rising Uppercut"></a>
<a href="https://github.com/Tridentsurvival/roblox-motion-library/releases/latest/download/throw.rbxmx"><img src="previews/throw.gif" width="49%" alt="Throw"></a>
<!-- /pictures -->

You get the **movement** of the red character, and a small script called `Impact` for the hit: the freeze, flash, shockwave, streaks and camera kick. The preview is a drawing, so it will not look exactly the same in your game. The dummy, its reactions and the swoosh are only in the preview.

Why this exists: an uploaded Roblox animation only plays for the person or group that owns it. So we share the movement itself. You upload your own copy, and it works in your game.

> **New project.** The maths is tested, and the files give the same poses as the previews. `Impact` has only been tried in a pretend Roblox. The test inside Roblox Studio is planned for January 2027, so until then, tell us if something looks wrong.

## Use a move

1. **[Download the library](../../releases/latest/download/RobloxMotionLibrary.rbxmx)** and drag the file into Roblox Studio.
2. Put the `RobloxMotionLibrary` folder in `ReplicatedStorage`.
3. Play a move from a LocalScript:

```lua
local Library = game.ReplicatedStorage.RobloxMotionLibrary
local MotionPlayer = require(Library.MotionPlayer)
local character = game.Players.LocalPlayer.Character

local Impact = require(Library.Impact)

local playing
playing = MotionPlayer.play(character, require(Library.Moves.flying_kick), {
	onEvent = function(name)
		local enemy = workspace:FindFirstChild("Dummy") -- your own hit check goes here
		if name == "Hit" and enemy then Impact.hit(playing, character, enemy, 1) end
	end,
})
```

**Make it hit hard:** use power `0.5` for normal punches and `1` only for the last one, so the big hit feels big. To throw the enemy away, call `Impact.launch(enemy, direction)` on the server. `Impact.hit` also works with a normal `AnimationTrack`.

Your character must be R6. This way only you see the move, so tell the other players' scripts with a RemoteEvent.

**Rather use normal Roblox animations?** Open `Animations` in the folder, right-click a move, choose **Save to Roblox**, and use the ID you get. Then everyone sees it, and it works with your normal animation code.

## The moves

<!-- moves -->
| Download | What it does | Label | Made by |
|---|---|---|---|
| [Punch Combo](https://github.com/Tridentsurvival/roblox-motion-library/releases/latest/download/punch_combo.rbxmx) | Left, right, a body hook, then a big spinning back kick. One event for every hit, so you can stop after any of them. | Draft | [Tridentsurvival](https://github.com/Tridentsurvival) |
| [Flying Kick](https://github.com/Tridentsurvival/roblox-motion-library/releases/latest/download/flying_kick.rbxmx) | Two quick steps, a leap, and one leg goes straight through the target. | Draft | [Tridentsurvival](https://github.com/Tridentsurvival) |
| [Leap Smash](https://github.com/Tridentsurvival/roblox-motion-library/releases/latest/download/leap_smash.rbxmx) | Jumps up with a big tool over the head and brings it down hard in front. For hammers, axes and boss hits. | Draft | [Tridentsurvival](https://github.com/Tridentsurvival) |
| [Big Swing](https://github.com/Tridentsurvival/roblox-motion-library/releases/latest/download/big_swing.rbxmx) | Lifts the front leg like a baseball player and swings all the way through. For bats, hammers and swords. | Draft | [Tridentsurvival](https://github.com/Tridentsurvival) |
| [Spin Slash](https://github.com/Tridentsurvival/roblox-motion-library/releases/latest/download/spin_slash.rbxmx) | Leaps up, spins all the way round and cuts through the front on the way down. | Draft | [Tridentsurvival](https://github.com/Tridentsurvival) |
| [Rising Uppercut](https://github.com/Tridentsurvival/roblox-motion-library/releases/latest/download/rising_uppercut.rbxmx) | Drops low, then the whole body shoots up behind one fist. | Draft | [Tridentsurvival](https://github.com/Tridentsurvival) |
| [Throw](https://github.com/Tridentsurvival/roblox-motion-library/releases/latest/download/throw.rbxmx) | Leg up, long step, and the arm whips over the top. Let go of your item on Release. | Draft | [Tridentsurvival](https://github.com/Tridentsurvival) |
<!-- /moves -->

The labels:

- **Draft:** passes the automatic checks and was compared with clips from hit Roblox games. Not tried in Studio yet. Tell us what looks wrong.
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
- [Tridentsurvival](https://github.com/Tridentsurvival): Punch Combo, Flying Kick, Leap Smash, Big Swing, Spin Slash, Rising Uppercut, Throw
<!-- /helpers -->

## How it was made

The first moves, the tools and this page were made with AI (Claude). Every move has to pass the checks in [`tools/check.py`](tools/check.py): no twitching, no joints that jump, feet that stay where they stand, no even robot speed. Moves made by hand are just as welcome, or more.

[MIT licence](LICENSE): use it in any game, also ones that earn money. Not connected to Roblox Corporation.
