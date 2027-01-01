
local function character()
	local joint = { C0 = n(0), Transform = n(0), IsA = function() return true end }
	local c = { joint = joint, FindFirstChildOfClass = function() return { RigType = "R6" } end, IsDescendantOf = function() return true end }
	c.FindFirstChild = function(_, name) return if name == "Right Shoulder" then joint else nil end
	return c
end
local function move(x, more)
	local m = { name = "t", rig = "R6", length = 1, loop = false, priority = "Action", curve = "linear", events = { { 0.5, "Hit" } }, tracks = { ["Right Arm"] = { { 0, 0, 0, 0, 0, 0, 0 }, { 0.2, x, 0, 0, 0, 0, 0 }, { 0.8, x, 0, 0, 0, 0, 0 }, { 1, 0, 0, 0, 0, 0, 0 } } } }
	for k, v in more or {} do m[k] = v end
	return m
end
local function run(seconds, each) for _ = 1, math.floor(seconds * 60 + 0.5) do if each then each() end if loop then loop(1 / 60) end end end

-- the event comes once, also when the code in it breaks
local c, hits, ended = character(), 0, 0
MotionPlayer.play(c, move(5), { onEvent = function() hits += 1 error("oops") end, onEnd = function() ended += 1 end })
run(0.5) assert(math.abs(c.joint.Transform.v - 5) < 0.01, "the move does not show")
run(1.5) assert(hits == 1, "Hit came " .. hits .. " times") assert(ended == 1, "onEnd") assert(loop == nil, "the loop keeps running")
assert(c.joint.Transform.v == 0, "the joint is not given back")

-- a stopped attack does not hit, and a character without animations is not stuck
c, hits = character(), 0
local p = MotionPlayer.play(c, move(5), { onEvent = function() hits += 1 end })
run(0.45) p:stop() run(1) assert(hits == 0, "a stopped move still hits") assert(c.joint.Transform.v == 0, "stuck after stop")

-- it holds the last pose when it should, then a new move takes over and wins
c = character()
local hold = move(3, { ends = "holding" }) hold.tracks["Right Arm"][4] = { 1, 3, 0, 0, 0, 0, 0 }
local held = MotionPlayer.play(c, hold) run(3) assert(held.isPlaying and math.abs(c.joint.Transform.v - 3) < 1e-6, "does not hold")
MotionPlayer.play(c, move(9)) run(0.5) assert(math.abs(c.joint.Transform.v - 9) < 0.01, "the new move does not win") assert(not held.isPlaying, "the old move still plays")
run(2) assert(c.joint.Transform.v == 0, "not given back after two moves")

-- on top of a walk: fades back to the walk, not to zero
c = character() local walk = 0
MotionPlayer.play(c, move(5)) run(2, function() walk += 0.01 c.joint.Transform = n(walk) end) assert(math.abs(c.joint.Transform.v - walk) < 1e-6, "the walk is not given back")

-- a loop sends its event every round
c, hits = character(), 0
p = MotionPlayer.play(c, move(5, { loop = true }), { onEvent = function() hits += 1 end }) run(3.2) assert(hits == 3, "loop hit " .. hits) p:stop() run(1) assert(loop == nil, "loop leak")
-- freeze: the move stands still for that long, then goes on and still hits once
c, hits = character(), 0
p = MotionPlayer.play(c, move(5), { onEvent = function() hits += 1 p:freeze(0.1) end })
run(0.52) local t = p.time run(0.08) assert(p.time == t, "it moves in the freeze") run(0.1) assert(p.time > t, "stuck in the freeze") run(1) assert(hits == 1 and not p.isPlaying, "freeze breaks the end")
print("good")
