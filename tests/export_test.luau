-- Runs studio/ExportMove.luau without Studio: a tiny stand-in for the parts of Roblox it uses.
local CF = {}
local function make(p, r) return setmetatable({ p = p, r = r, X = p[1], Y = p[2], Z = p[3] }, CF) end
local function mul3(a, b)
	local o = {}
	for i = 0, 2 do for j = 0, 2 do o[i * 3 + j + 1] = a[i * 3 + 1] * b[j + 1] + a[i * 3 + 2] * b[j + 4] + a[i * 3 + 3] * b[j + 7] end end
	return o
end
local function turn(r, p) return { r[1] * p[1] + r[2] * p[2] + r[3] * p[3], r[4] * p[1] + r[5] * p[2] + r[6] * p[3], r[7] * p[1] + r[8] * p[2] + r[9] * p[3] } end
CF.__mul = function(a, b) local q = turn(a.r, b.p) return make({ q[1] + a.p[1], q[2] + a.p[2], q[3] + a.p[3] }, mul3(a.r, b.r)) end
CF.__index = {
	Inverse = function(s) local r = s.r local t = { r[1], r[4], r[7], r[2], r[5], r[8], r[3], r[6], r[9] } local q = turn(t, s.p) return make({ -q[1], -q[2], -q[3] }, t) end,
	Lerp = function(a, b, u) assert(u < 1e-3 or u > 0.999 or a == b, "the test only uses times that are keys, got " .. u) return if u < 0.5 then a else b end,
	ToEulerAnglesYXZ = function(s) local r = s.r return math.asin(math.clamp(-r[6], -1, 1)), math.atan2(r[3], r[9]), math.atan2(r[4], r[5]) end,
}
CFrame = { new = function(x, y, z, ...) return make({ x, y, z }, { ... }) end }
local function class(name, t) t.IsA = function(_, c) return c == name end return t end
local function enum(n) return { Name = n } end
game = { GetService = function(_, n)
	if n == "Selection" then return { Get = function() return { SEQUENCE } end } end
	if n == "ScriptEditorService" then return { OpenScriptDocumentAsync = function(_, s) print(s.Source) end } end
	return {}
end }
Instance = { new = function() return {} end }
local function build(data)
	local frames = {}
	for _, f in data.frames do
		local all = {}
		for _, p in f.poses do table.insert(all, class("Pose", { Name = p[1], Weight = 1, EasingStyle = enum("Linear"), EasingDirection = enum("In"), CFrame = CFrame.new(table.unpack(p, 2)) })) end
		for _, m in f.marks do table.insert(all, class("KeyframeMarker", { Name = m })) end
		table.insert(frames, { Time = f.t, GetDescendants = function() return all end })
	end
	return class("KeyframeSequence", { Loop = false, GetKeyframes = function() return frames end })
end
