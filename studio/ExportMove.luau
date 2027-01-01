--[[
	Turns an R6 animation from Studio into a move file.

	1. Save your animation in the Animation Editor (or "Export Rigs" in Moon Animator 2).
	2. Fill in the four lines below (do it in a text editor first).
	3. Click the KeyframeSequence in the Explorer (ServerStorage > RBX_ANIMSAVES > your rig).
	4. Open the Command Bar, paste all of this in it and press Enter.
	5. A script called MOVE_FILE opens. Copy everything in it.
]]
local NAME = "My Move"
local GITHUB_NAME = "your-github-name"
local ABOUT = "One plain sentence about the move."
local TAGS = { "combat" }

local function rot(a, b, c, d, e, f, g, h, i)
	return CFrame.new(0, 0, 0, a, b, c, d, e, f, g, h, i)
end
local MIDDLE = rot(-1, 0, 0, 0, 0, 1, 0, 1, 0)
local RIGHT = rot(0, 0, 1, 0, 1, 0, -1, 0, 0)
local LEFT = rot(0, 0, -1, 0, 1, 0, 1, 0, 0)
local TURN = {
	["Torso"] = MIDDLE, ["Head"] = MIDDLE,
	["Right Arm"] = RIGHT, ["Right Leg"] = RIGHT,
	["Left Arm"] = LEFT, ["Left Leg"] = LEFT,
}

local function ease(a, b, u)
	local style, direction = a.style, a.direction
	if style == "Constant" then return 0 end
	if style == "Linear" then return u end
	if style == "Cubic" then -- Roblox plays this one the wrong way round, so we do too
		if direction == "In" then direction = "Out" elseif direction == "Out" then direction = "In" end
	end
	if style == "CubicV2" then style = "Cubic" end
	return game:GetService("TweenService"):GetValue(u, Enum.EasingStyle[style], Enum.EasingDirection[direction])
end

local function exportMove(sequence)
	assert(sequence and sequence:IsA("KeyframeSequence"), "Click your KeyframeSequence in the Explorer first")
	local frames = sequence:GetKeyframes()
	table.sort(frames, function(a, b) return a.Time < b.Time end)
	local start, length = frames[1].Time, frames[#frames].Time - frames[1].Time
	local keys, events = {}, {}
	for _, frame in frames do
		for _, pose in frame:GetDescendants() do
			if pose:IsA("Pose") and pose.Weight > 0 and pose.Name ~= "HumanoidRootPart" then
				assert(TURN[pose.Name], pose.Name .. " is not an R6 body part. Only R6 works for now")
				keys[pose.Name] = keys[pose.Name] or {}
				table.insert(keys[pose.Name], {
					t = frame.Time - start, cf = pose.CFrame,
					style = pose.EasingStyle.Name, direction = pose.EasingDirection.Name,
				})
			elseif pose:IsA("KeyframeMarker") then
				table.insert(events, string.format('[%.3f, "%s"]', frame.Time - start, (string.gsub(pose.Name, "[^%w_]", ""))))
			end
		end
	end
	local steps = math.max(1, math.ceil(length * 30 - 0.01))
	local tracks = {}
	for _, part in { "Torso", "Head", "Right Arm", "Left Arm", "Right Leg", "Left Leg" } do
		local list = keys[part]
		if list then
			local rows = {}
			for i = 0, steps do
				local t = length * i / steps
				local a, b = list[1], list[1]
				for j, key in list do
					if key.t <= t + 1e-5 then a, b = key, list[j + 1] or key end
				end
				local u = if b.t > a.t then math.clamp((t - a.t) / (b.t - a.t), 0, 1) else 0
				local joint = a.cf:Lerp(b.cf, ease(a, b, u))
				local body = TURN[part] * joint * TURN[part]:Inverse()
				local x, y, z = body:ToEulerAnglesYXZ()
				table.insert(rows, string.format("      [%.4f, %.3f, %.3f, %.3f, %.1f, %.1f, %.1f]",
					t, body.X, body.Y, body.Z, math.deg(x), math.deg(y), math.deg(z)))
			end
			table.insert(tracks, string.format('    "%s": [\n%s\n    ]', part, table.concat(rows, ",\n")))
		end
	end
	local tags = {}
	for _, tag in TAGS do table.insert(tags, '"' .. tag .. '"') end
	return string.format([[{
  "format": 1,
  "name": "%s",
  "rig": "R6",
  "by": "%s",
  "about": "%s",
  "tags": [%s],
  "priority": "Action",
  "length": %.4f,
  "loop": %s,
  "events": [%s],
  "curve": "linear",
  "tracks": {
%s
  }
}
]], NAME, GITHUB_NAME, ABOUT, table.concat(tags, ", "), length, tostring(sequence.Loop), table.concat(events, ", "), table.concat(tracks, ",\n"))
end

local out = Instance.new("ModuleScript")
out.Name = "MOVE_FILE"
out.Source = exportMove(game:GetService("Selection"):Get()[1])
out.Parent = game:GetService("ServerStorage")
game:GetService("ScriptEditorService"):OpenScriptDocumentAsync(out)
