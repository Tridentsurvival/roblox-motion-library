--!nonstrict
--[[
	MotionPlayer: plays moves from the Roblox Motion Library on an R6 character.

	local MotionPlayer = require(path.to.MotionPlayer)
	local slam = require(path.to.Moves.heavy_slam)

	local playing = MotionPlayer.play(character, slam, {
		onEvent = function(name)
			if name == "Hit" then print("boom") end
		end,
	})
	playing:stop()

	A move that ends holding something (like pick_up) stays in that pose until you call stop().

	Run it from a LocalScript. Nothing has to be uploaded, but every client only sees
	what its own scripts play, so tell the other clients with a RemoteEvent.
	Want normal Roblox animations instead? Use the .rbxmx files in the animations folder.
]]

local RunService = game:GetService("RunService")

type Sample = { number }
export type Move = {
	name: string,
	rig: string,
	length: number,
	loop: boolean,
	priority: string,
	curve: string?,
	ends: string?,
	events: { { any } }?,
	tracks: { [string]: { Sample } },
}
export type Options = {
	speed: number?,
	fadeIn: number?,
	fadeOut: number?,
	onEvent: ((name: string) -> ())?,
	onEnd: (() -> ())?,
}

local MotionPlayer = {}

-- The joint that moves each body part of an R6 character.
local JOINTS: { [string]: string } = {
	["Torso"] = "RootJoint",
	["Head"] = "Neck",
	["Right Arm"] = "Right Shoulder",
	["Left Arm"] = "Left Shoulder",
	["Right Leg"] = "Right Hip",
	["Left Leg"] = "Left Hip",
}

type Quat = { number } -- w, x, y, z
type Track = { times: { number }, values: { { number } }, slopes: { { number } }, smooth: boolean }

local function quat(rx: number, ry: number, rz: number): Quat
	local hx, hy, hz = math.rad(rx) / 2, math.rad(ry) / 2, math.rad(rz) / 2
	local cx, sx, cy, sy, cz, sz = math.cos(hx), math.sin(hx), math.cos(hy), math.sin(hy), math.cos(hz), math.sin(hz)
	return {
		cy * cx * cz + sy * sx * sz,
		cy * sx * cz + sy * cx * sz,
		sy * cx * cz - cy * sx * sz,
		cy * cx * sz - sy * sx * cz,
	}
end

-- Turns the keys of one body part into a curve. Same maths as tools/motion.py.
local function buildTrack(keys: { Sample }, smooth: boolean, loop: boolean): Track
	local times, values, slopes = {}, {}, {}
	for i, key in keys do
		local q = quat(key[5], key[6], key[7])
		if i > 1 then
			local last = values[i - 1]
			if last[4] * q[1] + last[5] * q[2] + last[6] * q[3] + last[7] * q[4] < 0 then
				q = { -q[1], -q[2], -q[3], -q[4] }
			end
		end
		times[i] = key[1]
		values[i] = { key[2], key[3], key[4], q[1], q[2], q[3], q[4] }
		slopes[i] = { 0, 0, 0, 0, 0, 0, 0 }
	end
	local n = #keys
	if smooth and n > 2 then
		local function slope(i: number, c: number): number
			return (values[i + 1][c] - values[i][c]) / (times[i + 1] - times[i])
		end
		for i = 2, n - 1 do
			local before, after = times[i] - times[i - 1], times[i + 1] - times[i]
			for c = 1, 7 do
				slopes[i][c] = (after * slope(i - 1, c) + before * slope(i, c)) / (before + after)
			end
		end
		if loop then
			local a, b, dot = values[1], values[n], 0
			for c = 4, 7 do
				dot += a[c] * b[c]
			end
			local first, last = times[2] - times[1], times[n] - times[n - 1]
			for c = 1, 7 do
				local flip = if c > 3 and dot < 0 then -1 else 1
				local m = (first * slope(n - 1, c) * flip + last * slope(1, c)) / (first + last)
				slopes[1][c] = m
				slopes[n][c] = m * flip
			end
		end
	end
	return { times = times, values = values, slopes = slopes, smooth = smooth }
end

local function sampleTrack(track: Track, t: number): { number }
	local times, values = track.times, track.values
	local n = #times
	local out = table.create(7, 0)
	if t <= times[1] or t >= times[n] then
		out = table.clone(values[if t <= times[1] then 1 else n])
	else
		local low, high = 1, n
		while high - low > 1 do
			local mid = (low + high) // 2
			if times[mid] <= t then low = mid else high = mid end
		end
		local h = times[high] - times[low]
		local u = (t - times[low]) / h
		local a, b, ma, mb = values[low], values[high], track.slopes[low], track.slopes[high]
		local u2, u3 = u * u, u * u * u
		for c = 1, 7 do
			if track.smooth then
				out[c] = (2 * u3 - 3 * u2 + 1) * a[c]
					+ (u3 - 2 * u2 + u) * h * ma[c]
					+ (3 * u2 - 2 * u3) * b[c]
					+ (u3 - u2) * h * mb[c]
			else
				out[c] = a[c] + (b[c] - a[c]) * u
			end
		end
	end
	local size = math.sqrt(out[4] ^ 2 + out[5] ^ 2 + out[6] ^ 2 + out[7] ^ 2)
	for c = 4, 7 do
		out[c] /= size
	end
	return out
end

-- {x, y, z, qw, qx, qy, qz} for every body part at time t. Plain numbers, easy to test.
function MotionPlayer.sample(move: Move, t: number): { [string]: { number } }
	local out = {}
	for part, keys in move.tracks do
		out[part] = sampleTrack(buildTrack(keys, move.curve ~= "linear", move.loop), t)
	end
	return out
end

local function toCFrame(s: { number }): CFrame
	return CFrame.new(s[1], s[2], s[3], s[5], s[6], s[7], s[4])
end

function MotionPlayer.play(character: Model, move: Move, options: Options?)
	local o: Options = options or {}
	local speed, fadeIn, fadeOut = o.speed or 1, o.fadeIn or 0.08, o.fadeOut or 0.15
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	assert(humanoid and humanoid.RigType == Enum.HumanoidRigType.R6, "MotionPlayer needs an R6 character")

	local parts: { { joint: Motor6D, turn: CFrame, track: Track } } = {}
	for part, keys in move.tracks do
		local joint = character:FindFirstChild(JOINTS[part], true)
		if joint and joint:IsA("Motor6D") then
			table.insert(parts, {
				joint = joint,
				turn = joint.C0.Rotation, -- our angles are body angles, Roblox wants joint angles
				track = buildTrack(keys, move.curve ~= "linear", move.loop),
			})
		end
	end

	local playing = { time = 0, isPlaying = true }
	local weight, stopping = 0, false
	local connection: RBXScriptConnection

	local function finish()
		if not playing.isPlaying then return end
		playing.isPlaying = false
		connection:Disconnect()
		if o.onEnd then o.onEnd() end
	end

	local function events(from: number, to: number)
		if not o.onEvent then return end
		for _, event in move.events or {} do
			local at = event[1]
			if (at > from or (at == 0 and from == 0)) and at <= to then o.onEvent(event[2]) end
		end
	end

	-- PreSimulation runs after the normal animations, so the move is laid on top of them.
	connection = RunService.PreSimulation:Connect(function(dt: number)
		if not character:IsDescendantOf(workspace) then finish() return end
		local before = playing.time
		local now = before + dt * speed
		if move.loop then
			if now >= move.length then
				events(before, move.length)
				now %= move.length
				before = 0
			end
			events(before, now)
		else
			now = math.min(now, move.length)
			events(before, now)
			if now >= move.length and (move.ends or "neutral") == "neutral" then stopping = true end
		end
		playing.time = now
		if stopping then weight -= dt / math.max(fadeOut, 1e-3) else weight = math.min(1, weight + dt / math.max(fadeIn, 1e-3)) end
		if weight <= 0 then finish() return end
		for _, p in parts do
			local goal = p.turn:Inverse() * toCFrame(sampleTrack(p.track, now)) * p.turn
			p.joint.Transform = p.joint.Transform:Lerp(goal, weight)
		end
	end)

	function playing.stop(_self: any)
		stopping = true
	end
	return playing
end

return MotionPlayer
