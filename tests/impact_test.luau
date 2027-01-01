-- Runs Impact with a pretend Roblox: does every line run, and is everything gone afterwards?
local V = {}
local function vec(x, y, z) return setmetatable({ X = x, Y = y, Z = z }, V) end
V.__add = function(a, b) return vec(a.X + b.X, a.Y + b.Y, a.Z + b.Z) end
V.__sub = function(a, b) return vec(a.X - b.X, a.Y - b.Y, a.Z - b.Z) end
V.__mul = function(a, b) if type(b) == "number" then return vec(a.X * b, a.Y * b, a.Z * b) end return vec(a.X * b.X, a.Y * b.Y, a.Z * b.Z) end
V.__div = function(a, b) return vec(a.X / b, a.Y / b, a.Z / b) end
V.__index = function(a, k)
	if k == "Magnitude" then return math.sqrt(a.X ^ 2 + a.Y ^ 2 + a.Z ^ 2) end
	if k == "Unit" then return a / a.Magnitude end
	if k == "Cross" then return function(p, q) return vec(p.Y * q.Z - p.Z * q.Y, p.Z * q.X - p.X * q.Z, p.X * q.Y - p.Y * q.X) end end
	error("Vector3 has no " .. k)
end
local function number(...) for _, v in { ... } do assert(type(v) == "number" and v == v, "not a number") end end
Vector3 = { new = function(x, y, z) number(x, y, z) return vec(x, y, z) end, xAxis = vec(1, 0, 0), yAxis = vec(0, 1, 0) }
local C = {} C.__index = { VectorToWorldSpace = function(_, v) return v end } C.__mul = function(a) return a end C.__add = function(a) return a end
local function cf() return setmetatable({}, C) end
CFrame = { new = function(...) number(...) return cf() end, Angles = function(...) number(...) return cf() end, lookAt = cf, lookAlong = function(a, b) assert(a.Unit and b.Unit) return cf() end }
Color3 = { new = function() return {} end, fromRGB = function() return {} end }
Enum = setmetatable({ RenderPriority = { Camera = { Value = 200 } } }, { __index = function() return setmetatable({}, { __index = function(_, k) return k end }) end })
local alive, heart, render, later, clock, junk = 0, {}, {}, {}, 0, 0
Instance = { new = function(class) if class == "Part" then alive += 1 end return { Destroy = function() alive -= 1 end } end }
typeof = function(v) return if type(v) == "table" and v.AdjustSpeed then "Instance" else type(v) end
os = { clock = function() return clock end }
task = { delay = function(s, f) table.insert(later, { at = clock + s, f = f }) end }
workspace = { CurrentCamera = { CFrame = cf() } }
local services = {
	Debris = { AddItem = function() junk += 1 end }, GuiService = { ReducedMotionEnabled = false },
	RunService = { Heartbeat = { Connect = function(_, f) heart[f] = true return { Disconnect = function() heart[f] = nil end } end },
		BindToRenderStep = function(_, n, _, f) render[n] = f end, UnbindFromRenderStep = function(_, n) render[n] = nil end } }
game = { GetService = function(_, n) return services[n] end }
local function run(seconds)
	for _ = 1, seconds * 60 do
		clock += 1 / 60
		for f in table.clone(heart) do f(1 / 60) end
		for _, f in table.clone(render) do f() end
		for i = #later, 1, -1 do if later[i].at <= clock then table.remove(later, i).f() end end
	end
end
--IMPACT--
local function body(z) return { GetPivot = function() return { Position = vec(0, 3, z), LookVector = vec(0, 0, -1) } end } end
local track = { Speed = 1.5, IsPlaying = true } function track:AdjustSpeed(s) self.Speed = s end
Impact.hit(track, body(0), body(-4), 1) assert(track.Speed == 0, "no freeze") assert(alive > 20, "no effects")
run(0.05) Impact.hit(track, body(0), body(-4), 0.5) -- a second hit in the freeze must not lose the speed
run(1) assert(track.Speed == 1.5, "speed is " .. track.Speed) assert(alive == 0, alive .. " parts left") assert(next(heart) == nil and next(render) == nil, "a loop keeps running")
local frozen Impact.hit({ freeze = function(_, s) frozen = s end }, body(0), body(0)) assert(frozen == 0.06, "player not frozen") run(1)
local root, state = {}, nil
local humanoid = { Health = 100, Parent = true, ChangeState = function(_, s) state = s end }
Impact.launch({ FindFirstChild = function() return root end, FindFirstChildOfClass = function() return humanoid end }, vec(0, 0, -1), 1)
assert(humanoid.PlatformStand and root.AssemblyLinearVelocity.Z == -48 and root.AssemblyLinearVelocity.Y == 26, "no launch") assert(root.AssemblyAngularVelocity.X < 0, "turns the wrong way")
run(1) assert(humanoid.PlatformStand == false and state == "GettingUp", "does not get up")
print("good")
