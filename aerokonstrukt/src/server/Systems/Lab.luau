--!strict
-- Laboratorium: badania technologii i biuro konstrukcyjne (własne projekty modeli).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Catalog = require(ReplicatedStorage.Shared.Catalog)
local Config = require(ReplicatedStorage.Shared.Config)
local Economy = require(ReplicatedStorage.Shared.Logic.Economy)
local Format = require(ReplicatedStorage.Shared.Format)
local Products = require(ReplicatedStorage.Shared.Logic.Products)
local Research = require(ReplicatedStorage.Shared.Logic.Research)
local Types = require(ReplicatedStorage.Shared.Types)
local Validate = require(ReplicatedStorage.Shared.Logic.Validate)

local Net = require(script.Parent.Net)
local PlayerData = require(script.Parent.PlayerData)
local StateSync = require(script.Parent.StateSync)

type Profile = Types.Profile
type ActionResult = Types.ActionResult
type Design = Types.Design
type Slot = Types.Slot

local Lab = {}

local function fail(message: string): ActionResult
	return Net.result(false, message)
end

local function done(player: Player, message: string): ActionResult
	StateSync.markDirty(player)
	return Net.result(true, message)
end

local function startResearch(player: Player, rawTechId: unknown): ActionResult
	local techId = Validate.id(rawTechId)
	local tech = techId and Catalog.Techs[techId]
	if not tech then
		return fail("Nieznana technologia.")
	end
	local profile = PlayerData.get(player)
	if not profile then
		return fail("Dane jeszcze się wczytują.")
	end
	if profile.hq == nil then
		return fail("Najpierw załóż siedzibę.")
	end
	if profile.researching then
		return fail("Laboratorium już prowadzi badanie.")
	end
	local blocker = Research.blocker(profile, tech)
	if blocker then
		return fail(blocker)
	end
	if not Economy.canSpend(profile, tech.cost) then
		return fail(`Brakuje środków: badanie kosztuje {Format.money(tech.cost)}.`)
	end
	profile.money -= tech.cost
	profile.researching = { techId = tech.id, finishAt = os.time() + tech.duration }
	return done(player, `Rozpoczęto badanie: {tech.name}.`)
end

local function componentFor(profile: Profile, raw: unknown, slot: Slot): (string?, string?)
	local id = Validate.id(raw)
	local component = id and Catalog.Components[id]
	if not id or not component or component.slot ~= slot then
		return nil, "Nieprawidłowy podzespół."
	end
	if not Products.componentUnlocked(profile, component) then
		return nil, `{component.name} wymaga badań.`
	end
	return id, nil
end

local function createDesign(
	player: Player,
	rawBaseId: unknown,
	rawNaped: unknown,
	rawAwionika: unknown,
	rawKonstrukcja: unknown
): ActionResult
	local baseId = Validate.id(rawBaseId)
	local base = baseId and Catalog.Models[baseId]
	if not base then
		return fail("Nieznany model bazowy.")
	end
	local profile = PlayerData.get(player)
	if not profile then
		return fail("Dane jeszcze się wczytują.")
	end
	if not Research.bonuses(profile).designs then
		return fail("Najpierw zbadaj: Biuro konstrukcyjne.")
	end
	if profile.reputation < base.requiredReputation then
		return fail(`{base.name} wymaga {base.requiredReputation} reputacji.`)
	end
	if #profile.designs >= Config.MAX_DESIGNS then
		return fail(`Masz już maksymalnie {Config.MAX_DESIGNS} projektów.`)
	end
	local naped, napedError = componentFor(profile, rawNaped, "naped")
	local awionika, awionikaError = componentFor(profile, rawAwionika, "awionika")
	local konstrukcja, konstrukcjaError = componentFor(profile, rawKonstrukcja, "konstrukcja")
	if not naped or not awionika or not konstrukcja then
		return fail(napedError or awionikaError or konstrukcjaError or "Nieprawidłowy projekt.")
	end

	local design: Design = {
		id = `d{profile.nextId}`,
		baseModelId = base.id,
		naped = naped,
		awionika = awionika,
		konstrukcja = konstrukcja,
		createdAt = os.time(),
	}
	if Products.isAllStandard(design) then
		return fail("Wybierz co najmniej jeden niestandardowy podzespół.")
	end
	if Products.duplicate(profile, design) then
		return fail("Taki projekt już istnieje.")
	end
	local cost = Products.designCost(base)
	if not Economy.canSpend(profile, cost) then
		return fail(`Brakuje środków: projekt kosztuje {Format.money(cost)}.`)
	end
	local spec = Products.designSpec(design)
	if not spec then
		return fail("Nieprawidłowy projekt.")
	end

	profile.money -= cost
	profile.nextId += 1
	table.insert(profile.designs, design)
	return done(
		player,
		`Nowy projekt: {spec.name} (jakość {if spec.quality >= 0 then "+" else ""}{spec.quality}).`
	)
end

function Lab.advance(player: Player, profile: Profile, now: number): boolean
	local finished = Research.advance(profile, now)
	if finished then
		local tech = Catalog.Techs[finished]
		if tech then
			StateSync.notify(player, `Badanie zakończone: {tech.name}!`, true)
		end
		return true
	end
	return false
end

function Lab.init()
	Net.action("StartResearch", 1, 3, startResearch)
	Net.action("CreateDesign", 1, 3, createDesign)

	PlayerData.onLoaded(function(player, profile)
		Lab.advance(player, profile, os.time())
	end)
end

function Lab.start()
	while true do
		task.wait(Config.TICK_SECONDS)
		local now = os.time()
		for player, profile in PlayerData.loadedPlayers() do
			if Lab.advance(player, profile, now) then
				StateSync.markDirty(player)
			end
		end
	end
end

return Lab
