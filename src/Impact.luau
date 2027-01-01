--!nonstrict
--[[
	Impact: makes a hit feel heavy. Short freeze, white flash, shockwave, streaks and a camera kick.

	local playing
	playing = MotionPlayer.play(character, Moves.punch_combo, {
		onEvent = function(name)
			if name:sub(1, 3) == "Hit" and enemy then          -- only when you really hit someone
				Impact.hit(playing, character, enemy, name == "Hit4" and 1 or 0.5)
			end
		end,
	})

	Impact.hit(playing, attacker, victim, power)   LocalScript. power 0.5 = normal hit, 1 = finisher.
	                                               playing can also be a normal AnimationTrack.
	Impact.launch(victim, direction, power)        Throws the victim away and lets it get up again.
	                                               Server script for NPCs. Damage is always up to your server.
]]

local Debris = game:GetService("Debris")
local GuiService = game:GetService("GuiService")
local RunService = game:GetService("RunService")

local Impact = {}
Impact.Color = Color3.fromRGB(255, 214, 110)

-- Runs step(0..1) every frame for some seconds.
local function animate(seconds: number, step: (number) -> (), done: () -> ())
	local age, connection = 0, nil
	connection = RunService.Heartbeat:Connect(function(dt)
		age += dt
		if age >= seconds then
			connection:Disconnect()
			done()
		else
			step(age / seconds)
		end
	end)
end

local function piece(color: Color3): Part
	local p = Instance.new("Part")
	p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = true, false, false, false, false
	p.Material, p.Color, p.Size = Enum.Material.Neon, color, Vector3.new(0.05, 0.05, 0.05)
	p.Parent = workspace.CurrentCamera -- only on this screen
	Debris:AddItem(p, 2)
	return p
end

local function freeze(playing: any, seconds: number)
	if typeof(playing) == "Instance" then -- an AnimationTrack
		local speed = playing.Speed
		if speed == 0 then return end -- already frozen by another hit
		playing:AdjustSpeed(0)
		task.delay(seconds, function()
			if playing.IsPlaying then playing:AdjustSpeed(speed) end
		end)
	elseif playing then
		playing:freeze(seconds)
	end
end

local function effects(at: Vector3, way: Vector3, power: number)
	local aim = CFrame.lookAt(at, at + way, if math.abs(way.Y) > 0.95 then Vector3.xAxis else Vector3.yAxis)
	local all = {}
	-- Streaks fly out on the far side. They show where the force went.
	local streaks = {}
	for i = 1, math.round(8 + 8 * power) do
		local turn, wide = math.random() * 2 * math.pi, 0.12 + math.random() * 0.6
		local d = aim:VectorToWorldSpace(Vector3.new(math.cos(turn) * wide, math.sin(turn) * wide, -1)).Unit
		local p = piece(Impact.Color)
		table.insert(all, p)
		streaks[i] = { part = p, way = d, far = power * (3 + math.random() * 4) }
	end
	-- The ring stands across the hit and grows.
	local ring, count = {}, 24
	for i = 1, count do
		ring[i] = piece(Color3.new(1, 1, 1))
		table.insert(all, ring[i])
	end
	local core = piece(Color3.new(1, 1, 1))
	core.Shape, core.Position = Enum.PartType.Ball, at
	table.insert(all, core)

	local function step(age: number)
		local grow, left = 1 - (1 - age) ^ 3, 1 - age
		for _, s in streaks do
			local head = s.far * grow
			local tail = head * math.min(0.93, age * 1.15)
			s.part.Size = Vector3.new(0.16 * power * left + 0.02, 0.16 * power * left + 0.02, math.max(0.05, head - tail))
			s.part.CFrame = CFrame.lookAlong(at + s.way * (head + tail) / 2, s.way)
		end
		local r = power * (0.5 + 2.9 * grow)
		for i, p in ring do
			local a = i / count * 2 * math.pi
			p.Size = Vector3.new(0.3 * power * left + 0.02, r * 2 * math.pi / count * 1.08, 0.05)
			p.CFrame = aim * CFrame.Angles(0, 0, a) * CFrame.new(r, 0, 0)
			p.Transparency = age * 0.8
		end
		local size = math.max(0.05, power * 2.4 * (1 - age * 3))
		core.Size = Vector3.new(size, size, size)
		if age > 0.33 then core.Transparency = 1 end
	end
	step(0.05)
	animate(0.16 + 0.1 * power, step, function()
		for _, p in all do
			p:Destroy()
		end
	end)
end

local function flash(victim: Model, seconds: number)
	local h = Instance.new("Highlight")
	h.FillColor, h.FillTransparency, h.OutlineTransparency = Color3.new(1, 1, 1), 0.1, 1
	h.DepthMode = Enum.HighlightDepthMode.Occluded
	h.Adornee, h.Parent = victim, victim
	Debris:AddItem(h, seconds)
end

-- Pushes the camera the way the hit goes and shakes it a little. Off for players who chose less motion.
local kicks = 0
local function kick(way: Vector3, power: number)
	if GuiService.ReducedMotionEnabled then return end
	kicks += 1
	local name, start = "ImpactKick" .. kicks, os.clock()
	RunService:BindToRenderStep(name, Enum.RenderPriority.Camera.Value + 1, function()
		local age = os.clock() - start
		if age > 0.45 then
			RunService:UnbindFromRenderStep(name)
			return
		end
		local k, camera = power * math.exp(-9 * age), workspace.CurrentCamera
		camera.CFrame = (camera.CFrame + way * 0.45 * k)
			* CFrame.Angles(0.012 * k * math.cos(age * 95), 0, 0.02 * k * math.sin(age * 80 + 1))
	end)
end

function Impact.hit(playing: any, attacker: Model, victim: Model, power: number?)
	local p = math.clamp(power or 0.5, 0.1, 2)
	local from, to = attacker:GetPivot().Position, victim:GetPivot().Position
	local flat = (to - from) * Vector3.new(1, 0, 1)
	local way = if flat.Magnitude > 0.01 then flat.Unit else attacker:GetPivot().LookVector
	local hold = if p >= 0.9 then 0.14 else 0.06
	freeze(playing, hold)
	flash(victim, if p >= 0.9 then 0.05 else 0.03)
	effects(to - way * 0.6 + Vector3.new(0, 0.4, 0), way, p)
	kick(way, p)
end

function Impact.launch(victim: Model, direction: Vector3, power: number?)
	local root = victim:FindFirstChild("HumanoidRootPart") :: BasePart?
	local humanoid = victim:FindFirstChildOfClass("Humanoid")
	if not root or not humanoid or humanoid.Health <= 0 then return end
	local p = power or 1
	humanoid.PlatformStand = true
	root.AssemblyLinearVelocity = direction.Unit * 48 * p + Vector3.new(0, 26 * p, 0)
	root.AssemblyAngularVelocity = direction.Unit:Cross(Vector3.yAxis) * -7 * p -- head goes back, feet come up
	task.delay(0.9, function()
		if humanoid.Parent and humanoid.Health > 0 then
			humanoid.PlatformStand = false
			humanoid:ChangeState(Enum.HumanoidStateType.GettingUp)
		end
	end)
end

return Impact
