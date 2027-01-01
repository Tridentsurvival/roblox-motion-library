-- Plays moves on a pretend character. A "CFrame" here is one number, that is enough to test who wins and when.
local CF = {}
local function n(v) return setmetatable({ v = v }, CF) end
CF.__mul = function(a, b) return n(a.v + b.v) end
CF.__index = function(s, k)
	if k == "Rotation" then return n(0) end
	return ({ Inverse = function(a) return n(-a.v) end, Lerp = function(a, b, u) return n(a.v + (b.v - a.v) * u) end, FuzzyEq = function(a, b, e) return math.abs(a.v - b.v) <= e end })[k]
end
CFrame = { new = function(x) return n(x or 0) end }
Enum = { HumanoidRigType = { R6 = "R6" } }
workspace = {}
task = { spawn = function(f, ...) local co = coroutine.create(f) local ok, e = coroutine.resume(co, ...) if not ok then lastError = e end end }
local loop
game = { GetService = function() return { PreSimulation = { Connect = function(_, f) loop = f return { Disconnect = function() loop = nil end } end } } end }
