# Roblox Motion Library

**Free R6 moves that feel like a real game. Drop them into yours, no credit needed.**

**[Download everything](../../releases/latest/download/RobloxMotionLibrary.rbxmx) &nbsp; | &nbsp; [Add your move](CONTRIBUTING.md) &nbsp; | &nbsp; [Moves people want](WANTED.md)**

<!-- pictures -->
<a href="https://github.com/Tridentsurvival/roblox-motion-library/releases/latest/download/leap_smash.rbxmx"><img src="previews/leap_smash.gif" width="49%" alt="Leap Smash"></a>
<a href="https://github.com/Tridentsurvival/roblox-motion-library/releases/latest/download/flying_kick.rbxmx"><img src="previews/flying_kick.gif" width="49%" alt="Flying Kick"></a>
<a href="https://github.com/Tridentsurvival/roblox-motion-library/releases/latest/download/big_swing.rbxmx"><img src="previews/big_swing.gif" width="49%" alt="Big Swing"></a>
<a href="https://github.com/Tridentsurvival/roblox-motion-library/releases/latest/download/spin_slash.rbxmx"><img src="previews/spin_slash.gif" width="49%" alt="Spin Slash"></a>
<a href="https://github.com/Tridentsurvival/roblox-motion-library/releases/latest/download/rising_uppercut.rbxmx"><img src="previews/rising_uppercut.gif" width="49%" alt="Rising Uppercut"></a>
<a href="https://github.com/Tridentsurvival/roblox-motion-library/releases/latest/download/throw.rbxmx"><img src="previews/throw.gif" width="49%" alt="Throw"></a>
<!-- /pictures -->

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

MotionPlayer.play(character, require(Library.Moves.flying_kick), {
	onEvent = function(name)
		if name == "Hit" then print("shake the camera here") end
	end,
})
```

Your character must be R6. This way only you see the move, so tell the other players' scripts with a RemoteEvent.

**Rather use normal Roblox animations?** Open `Animations` in the folder, right-click a move, choose **Save to Roblox**, and use the ID you get. Then everyone sees it, and it works with your normal animation code.

## The moves

<!-- moves -->
| Download | What it does | Label | Made by |
|---|---|---|---|
| [Leap Smash](https://github.com/Tridentsurvival/roblox-motion-library/releases/latest/download/leap_smash.rbxmx) | Jumps up with a big tool over the head and brings it down hard in front. For hammers, axes and boss hits. | Passed AI check | [Tridentsurvival](https://github.com/Tridentsurvival) |
| [Flying Kick](https://github.com/Tridentsurvival/roblox-motion-library/releases/latest/download/flying_kick.rbxmx) | A short run-up, a leap, and one leg goes straight through the target. | Passed AI check | [Tridentsurvival](https://github.com/Tridentsurvival) |
| [Big Swing](https://github.com/Tridentsurvival/roblox-motion-library/releases/latest/download/big_swing.rbxmx) | A full-body swing with a bat, hammer or any long tool. Hit lands in front. | Passed AI check | [Tridentsurvival](https://github.com/Tridentsurvival) |
| [Spin Slash](https://github.com/Tridentsurvival/roblox-motion-library/releases/latest/download/spin_slash.rbxmx) | Leaps up, spins all the way round and cuts through the front on the way down. For swords, axes and bats. | Passed AI check | [Tridentsurvival](https://github.com/Tridentsurvival) |
| [Rising Uppercut](https://github.com/Tridentsurvival/roblox-motion-library/releases/latest/download/rising_uppercut.rbxmx) | Winds up low, then the fist takes the whole body off the floor. | Passed AI check | [Tridentsurvival](https://github.com/Tridentsurvival) |
| [Throw](https://github.com/Tridentsurvival/roblox-motion-library/releases/latest/download/throw.rbxmx) | Long wind-up, a step, and the arm whips over the top. Let go of your item on Release. | Passed AI check | [Tridentsurvival](https://github.com/Tridentsurvival) |
<!-- /moves -->

The labels:

- **Draft:** new, and passes the automatic checks.
- **Passed AI check:** three AI judges that did not know who made it scored it at least as high as two clips from a hit Roblox game, on average.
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
- [Tridentsurvival](https://github.com/Tridentsurvival): Leap Smash, Flying Kick, Big Swing, Spin Slash, Rising Uppercut, Throw
<!-- /helpers -->

## How it was made

The first moves, the tools and this page were made with AI (Claude). Every move has to pass the checks in [`tools/check.py`](tools/check.py): no twitching, no joints that jump, feet that stay where they stand, no even robot speed. Moves made by hand are just as welcome, or more.

[MIT licence](LICENSE): use it in any game, also ones that earn money. Not connected to Roblox Corporation.
