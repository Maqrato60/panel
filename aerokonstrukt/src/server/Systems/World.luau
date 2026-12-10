--!strict
-- Świat 3D: każdy gracz dostaje działkę, na której stoją jego hale (po jednej na fabrykę),
-- linie produkcyjne z aktualnie budowaną maszyną i płyta z gotowymi maszynami z magazynu.
-- Budowane wyłącznie po stronie serwera z prostych części; przebudowa po zmianie stanu.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Catalog = require(ReplicatedStorage.Shared.Catalog)
local Products = require(ReplicatedStorage.Shared.Logic.Products)
local Types = require(ReplicatedStorage.Shared.Types)

local PlayerData = require(script.Parent.PlayerData)
local StateSync = require(script.Parent.StateSync)

type Profile = Types.Profile
type Category = Types.Category

local World = {}

local PLOT_COLUMNS = 4
local PLOT_ROWS = 2
local PLOT_SPACING_X = 250
local PLOT_ROW_Z = { -130, 130 }
local PLOT_SIZE_X = 236
local PLOT_SIZE = 200
local LANE_WIDTH = 8
local HANGAR_GAP = 4
local HANGAR_DEPTH = 60
local MAX_PARKED = 16
local REBUILD_DELAY = 1

local plotsFolder: Folder
local assignments: { [Player]: number } = {}
local plotModels: { [Player]: Model } = {}
local rebuildScheduled: { [Player]: boolean } = {}

local CATEGORY_COLORS: { [string]: Color3 } = {
	dron = Color3.fromRGB(70, 160, 255),
	helikopter = Color3.fromRGB(240, 180, 60),
	samolot = Color3.fromRGB(230, 235, 245),
}

-- Pomocniki budowy ---------------------------------------------------------------

local function part(parent: Instance, props: { [string]: any }): Part
	local p = Instance.new("Part")
	p.Anchored = true
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	for key, value in props do
		(p :: any)[key] = value
	end
	p.Parent = parent
	return p
end

local function textBoard(
	parent: Instance,
	cf: CFrame,
	size: Vector3,
	text: string,
	textColor: Color3
)
	local board = part(parent, {
		Name = "Tablica",
		Size = size,
		CFrame = cf,
		Color = Color3.fromRGB(20, 28, 44),
		Material = Enum.Material.SmoothPlastic,
	})
	local gui = Instance.new("SurfaceGui")
	gui.Face = Enum.NormalId.Front
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = 20
	gui.Parent = board
	local label = Instance.new("TextLabel")
	label.BackgroundTransparency = 1
	label.Size = UDim2.fromScale(1, 1)
	label.Font = Enum.Font.GothamBold
	label.TextScaled = true
	label.TextColor3 = textColor
	label.Text = text
	label.Parent = gui
end

local function billboard(parent: BasePart, text: string)
	local gui = Instance.new("BillboardGui")
	gui.Size = UDim2.fromOffset(180, 40)
	gui.StudsOffset = Vector3.new(0, 4, 0)
	gui.MaxDistance = 90
	gui.AlwaysOnTop = false
	gui.Parent = parent
	local label = Instance.new("TextLabel")
	label.BackgroundColor3 = Color3.fromRGB(16, 22, 34)
	label.BackgroundTransparency = 0.2
	label.Size = UDim2.fromScale(1, 1)
	label.Font = Enum.Font.GothamMedium
	label.TextScaled = true
	label.TextColor3 = Color3.fromRGB(235, 240, 248)
	label.Text = text
	label.Parent = gui
end

-- Proste, oryginalne bryły maszyn budowane z części (skala 1 = dron).
local function buildMachine(category: Category, color: Color3): Model
	local model = Instance.new("Model")
	model.Name = "Maszyna"
	local function piece(props: { [string]: any }): Part
		local p = part(model, props)
		p.CanCollide = false
		p.CastShadow = true
		return p
	end
	local dark = Color3.fromRGB(45, 50, 60)
	local root: Part
	if category == "dron" then
		root = piece({ Name = "Kadlub", Size = Vector3.new(2, 0.6, 2), Color = color })
		for i = 0, 3 do
			local angle = math.rad(45 + i * 90)
			local dir = Vector3.new(math.cos(angle), 0, math.sin(angle))
			piece({
				Name = "Ramie",
				Size = Vector3.new(2.4, 0.2, 0.3),
				CFrame = CFrame.lookAt(dir * 1.2, dir * 3) * CFrame.Angles(0, math.rad(90), 0),
				Color = dark,
			})
			piece({
				Name = "Wirnik",
				Shape = Enum.PartType.Cylinder,
				Size = Vector3.new(0.1, 1.6, 1.6),
				CFrame = CFrame.new(dir * 2.3 + Vector3.new(0, 0.3, 0))
					* CFrame.Angles(0, 0, math.rad(90)),
				Color = dark,
				Transparency = 0.3,
			})
		end
	elseif category == "helikopter" then
		root = piece({
			Name = "Kabina",
			Shape = Enum.PartType.Ball,
			Size = Vector3.new(4, 4, 4),
			Color = color,
		})
		piece({
			Name = "Belka",
			Size = Vector3.new(0.6, 0.6, 6),
			CFrame = CFrame.new(0, 0.6, 4.5),
			Color = color,
		})
		piece({
			Name = "Statecznik",
			Size = Vector3.new(0.2, 1.6, 1),
			CFrame = CFrame.new(0, 1.2, 7.3),
			Color = color,
		})
		piece({
			Name = "Os",
			Size = Vector3.new(0.4, 1, 0.4),
			CFrame = CFrame.new(0, 2.4, 0),
			Color = dark,
		})
		for i = 0, 1 do
			piece({
				Name = "Lopata",
				Size = Vector3.new(12, 0.1, 0.5),
				CFrame = CFrame.new(0, 2.9, 0) * CFrame.Angles(0, math.rad(i * 90 + 20), 0),
				Color = dark,
			})
		end
		for side = -1, 1, 2 do
			piece({
				Name = "Ploza",
				Size = Vector3.new(0.3, 0.3, 5),
				CFrame = CFrame.new(side * 1.6, -2.1, 0),
				Color = dark,
			})
		end
	else
		root = piece({
			Name = "Kadlub",
			Shape = Enum.PartType.Cylinder,
			Size = Vector3.new(12, 2, 2),
			CFrame = CFrame.Angles(0, math.rad(90), 0),
			Color = color,
		})
		piece({
			Name = "Skrzydlo",
			Size = Vector3.new(14, 0.3, 2.2),
			CFrame = CFrame.new(0, -0.3, -0.5),
			Color = color,
		})
		piece({
			Name = "Usterzenie",
			Size = Vector3.new(5, 0.2, 1.2),
			CFrame = CFrame.new(0, 0.2, 5.4),
			Color = color,
		})
		piece({
			Name = "Ster",
			Size = Vector3.new(0.2, 2.2, 1.4),
			CFrame = CFrame.new(0, 1.3, 5.4),
			Color = color,
		})
		piece({
			Name = "Kokpit",
			Size = Vector3.new(1.4, 0.8, 2),
			CFrame = CFrame.new(0, 0.9, -3.5),
			Color = Color3.fromRGB(60, 120, 170),
			Material = Enum.Material.Glass,
			Transparency = 0.3,
		})
	end
	model.PrimaryPart = root
	return model
end

local function machineScale(category: Category, size: number): number
	if category == "dron" then
		return 0.8 + size * 0.3
	elseif category == "helikopter" then
		return 0.5 + size * 0.1
	end
	return 0.5 + size * 0.08
end

local function placeMachine(parent: Instance, category: Category, size: number, cf: CFrame)
	local machine = buildMachine(category, CATEGORY_COLORS[category] or Color3.new(1, 1, 1))
	machine:ScaleTo(machineScale(category, size))
	local _, extents = machine:GetBoundingBox()
	machine:PivotTo(cf * CFrame.new(0, extents.Y / 2, 0))
	machine.Parent = parent
end

-- Działki --------------------------------------------------------------------------

local function plotOrigin(index: number): CFrame
	local column = (index - 1) % PLOT_COLUMNS
	local row = (index - 1) // PLOT_COLUMNS + 1
	local x = (column - (PLOT_COLUMNS - 1) / 2) * PLOT_SPACING_X
	local z = PLOT_ROW_Z[row]
	-- Przód działki (+Z lokalnie) zwrócony do drogi pośrodku mapy.
	local facing = if row == 1 then CFrame.identity else CFrame.Angles(0, math.rad(180), 0)
	return CFrame.new(x, 0, z) * facing
end

local function buildHangar(
	parent: Instance,
	origin: CFrame,
	profile: Profile,
	locationId: string,
	isHq: boolean
)
	local location = Catalog.Locations[locationId]
	local factory = profile.factories[locationId]
	if not location or not factory then
		return
	end
	local hangar = Instance.new("Model")
	hangar.Name = `Hala_{locationId}`
	local width, depth, height = LANE_WIDTH * location.maxLines + 4, HANGAR_DEPTH, 18
	local wallColor = Color3.fromRGB(160, 170, 185)

	part(hangar, {
		Name = "Posadzka",
		Size = Vector3.new(width, 0.4, depth),
		CFrame = origin * CFrame.new(0, 0.6, 0),
		Color = Color3.fromRGB(110, 115, 125),
		Material = Enum.Material.Concrete,
	})
	part(hangar, {
		Name = "SciankaTyl",
		Size = Vector3.new(width, height, 1),
		CFrame = origin * CFrame.new(0, height / 2, -depth / 2),
		Color = wallColor,
		Material = Enum.Material.CorrodedMetal,
	})
	for side = -1, 1, 2 do
		part(hangar, {
			Name = "SciankaBok",
			Size = Vector3.new(1, height, depth),
			CFrame = origin * CFrame.new(side * width / 2, height / 2, 0),
			Color = wallColor,
			Material = Enum.Material.CorrodedMetal,
		})
	end
	part(hangar, {
		Name = "Dach",
		Size = Vector3.new(width + 2, 1, depth + 2),
		CFrame = origin * CFrame.new(0, height + 0.5, 0),
		Color = Color3.fromRGB(70, 80, 95),
		Transparency = 0.55,
		Material = Enum.Material.Glass,
	})
	local title = if isHq then `★ {location.name}` else location.name
	textBoard(
		hangar,
		origin * CFrame.new(0, height + 4, depth / 2) * CFrame.Angles(0, math.rad(180), 0),
		Vector3.new(width - 2, 5, 0.5),
		title,
		if isHq then Color3.fromRGB(240, 180, 60) else Color3.fromRGB(235, 240, 248)
	)

	-- Linie produkcyjne: tor wzdłuż hali, stanowisko z tyłu, lampka stanu i budowana maszyna.
	local laneWidth = LANE_WIDTH
	for index = 1, location.maxLines do
		local line = factory.lines[index]
		local x = -width / 2 + 2 + laneWidth * (index - 0.5)
		local laneCf = origin * CFrame.new(x, 0.8, 0)
		if line then
			part(hangar, {
				Name = "Tasma",
				Size = Vector3.new(math.min(laneWidth - 2, 6), 0.6, depth - 16),
				CFrame = laneCf * CFrame.new(0, 0.3, 4),
				Color = Color3.fromRGB(35, 38, 45),
				Material = Enum.Material.DiamondPlate,
			})
			local station = part(hangar, {
				Name = "Stanowisko",
				Size = Vector3.new(math.min(laneWidth - 2, 6), 5, 4),
				CFrame = laneCf * CFrame.new(0, 2.5, -depth / 2 + 5),
				Color = Color3.fromRGB(80, 95, 120),
				Material = Enum.Material.Metal,
			})
			local spec = line.modelId and Products.spec(profile, line.modelId)
			local active = spec ~= nil and line.queued > 0
			local lampColor = if line.blocked
				then Color3.fromRGB(240, 150, 40)
				elseif active then Color3.fromRGB(70, 210, 110)
				else Color3.fromRGB(90, 95, 105)
			part(hangar, {
				Name = "Lampka",
				Shape = Enum.PartType.Ball,
				Size = Vector3.new(1, 1, 1),
				CFrame = laneCf * CFrame.new(0, 5.8, -depth / 2 + 5),
				Color = lampColor,
				Material = Enum.Material.Neon,
			})
			if spec and active then
				placeMachine(hangar, spec.category, spec.size, laneCf * CFrame.new(0, 0.6, 2))
				billboard(station, `L{index}: {spec.name} ×{line.queued}`)
			else
				billboard(station, `L{index}: wolna`)
			end
		else
			-- Wolne miejsce na linię do dokupienia.
			part(hangar, {
				Name = "MiejsceNaLinie",
				Size = Vector3.new(math.min(laneWidth - 2, 6), 0.1, depth - 16),
				CFrame = laneCf * CFrame.new(0, 0.05, 4),
				Color = Color3.fromRGB(200, 200, 90),
				Transparency = 0.6,
			})
		end
	end
	hangar.Parent = parent
end

local function buildApron(parent: Instance, origin: CFrame, profile: Profile)
	local parked = 0
	local columns = 8
	for productId, count in profile.inventory do
		local spec = Products.spec(profile, productId)
		if spec then
			for _ = 1, count do
				if parked >= MAX_PARKED then
					return
				end
				local column = parked % columns
				local row = parked // columns
				local cf = origin
					* CFrame.new((column - (columns - 1) / 2) * 24, 0.4, 20 + row * 30)
				placeMachine(parent, spec.category, spec.size, cf)
				parked += 1
			end
		end
	end
end

local function rebuild(player: Player)
	local index = assignments[player]
	local profile = PlayerData.get(player)
	if not index or not profile then
		return
	end
	local old = plotModels[player]
	if old then
		old:Destroy()
	end
	local origin = plotOrigin(index)
	local plot = Instance.new("Model")
	plot.Name = `Dzialka_{player.UserId}`

	part(plot, {
		Name = "Plac",
		Size = Vector3.new(PLOT_SIZE_X, 0.4, PLOT_SIZE),
		CFrame = origin * CFrame.new(0, 0.2, 0),
		Color = Color3.fromRGB(70, 72, 78),
		Material = Enum.Material.Asphalt,
	})
	textBoard(
		plot,
		origin
			* CFrame.new(-PLOT_SIZE_X / 2 + 18, 6, PLOT_SIZE / 2 - 2)
			* CFrame.Angles(0, math.rad(180), 0),
		Vector3.new(30, 8, 0.5),
		if profile.hq
			then `{player.DisplayName} — AeroKonstrukt`
			else `{player.DisplayName}: wybierz siedzibę`,
		Color3.fromRGB(70, 160, 255)
	)

	-- Hale w jednym rzędzie, przodem do płyty. Każda lokalizacja ma stałe miejsce,
	-- więc nowa fabryka nie przesuwa istniejących.
	local total = -HANGAR_GAP
	for _, location in Catalog.LocationList do
		total += LANE_WIDTH * location.maxLines + 4 + HANGAR_GAP
	end
	local cursor = -total / 2
	for _, location in Catalog.LocationList do
		local width = LANE_WIDTH * location.maxLines + 4
		if profile.factories[location.id] then
			local hangarCf = origin
				* CFrame.new(cursor + width / 2, 0, -PLOT_SIZE / 2 + 15 + HANGAR_DEPTH / 2)
			buildHangar(plot, hangarCf, profile, location.id, profile.hq == location.id)
		end
		cursor += width + HANGAR_GAP
	end
	buildApron(plot, origin, profile)

	plot.Parent = plotsFolder
	plotModels[player] = plot
end

function World.markDirty(player: Player)
	if rebuildScheduled[player] then
		return
	end
	rebuildScheduled[player] = true
	task.delay(REBUILD_DELAY, function()
		rebuildScheduled[player] = nil
		if player.Parent then
			rebuild(player)
		end
	end)
end

local function spawnAtPlot(player: Player, character: Model)
	local index = assignments[player]
	if not index then
		return
	end
	task.defer(function()
		local origin = plotOrigin(index)
		character:PivotTo(origin * CFrame.new(0, 5, PLOT_SIZE / 2 - 10))
	end)
end

local function assignPlot(player: Player)
	local taken: { [number]: boolean } = {}
	for _, index in assignments do
		taken[index] = true
	end
	for index = 1, PLOT_COLUMNS * PLOT_ROWS do
		if not taken[index] then
			assignments[player] = index
			break
		end
	end
	if not assignments[player] then
		return -- serwer pełny ponad liczbę działek: gracz gra bez działki
	end
	player.CharacterAdded:Connect(function(character)
		spawnAtPlot(player, character)
	end)
	if player.Character then
		spawnAtPlot(player, player.Character)
	end
end

function World.init()
	plotsFolder = Instance.new("Folder")
	plotsFolder.Name = "Dzialki"
	plotsFolder.Parent = Workspace

	StateSync.onDirty(World.markDirty)
	PlayerData.onLoaded(function(player)
		World.markDirty(player)
	end)
end

function World.start()
	Players.PlayerAdded:Connect(assignPlot)
	for _, player in Players:GetPlayers() do
		task.spawn(assignPlot, player)
	end
	Players.PlayerRemoving:Connect(function(player)
		local plot = plotModels[player]
		if plot then
			plot:Destroy()
		end
		plotModels[player] = nil
		assignments[player] = nil
		rebuildScheduled[player] = nil
	end)
end

return World
