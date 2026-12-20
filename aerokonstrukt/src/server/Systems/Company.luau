--!strict
-- Firma gracza: fabryki, linie produkcyjne, magazyn, sprzedaż na rynku i koszty utrzymania.
-- Serwer liczy wszystko; klient tylko prosi o akcje.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Catalog = require(ReplicatedStorage.Shared.Catalog)
local Config = require(ReplicatedStorage.Shared.Config)
local Economy = require(ReplicatedStorage.Shared.Logic.Economy)
local Events = require(ReplicatedStorage.Shared.Logic.Events)
local Finance = require(ReplicatedStorage.Shared.Logic.Finance)
local Format = require(ReplicatedStorage.Shared.Format)
local Production = require(ReplicatedStorage.Shared.Logic.Production)
local Products = require(ReplicatedStorage.Shared.Logic.Products)
local Research = require(ReplicatedStorage.Shared.Logic.Research)
local Types = require(ReplicatedStorage.Shared.Types)
local Validate = require(ReplicatedStorage.Shared.Logic.Validate)

local Net = require(script.Parent.Net)
local PlayerData = require(script.Parent.PlayerData)
local StateSync = require(script.Parent.StateSync)

type Profile = Types.Profile
type ActionResult = Types.ActionResult

local Company = {}

local MAX_LINE_INDEX = 16

local function fail(message: string): ActionResult
	return Net.result(false, message)
end

local function done(player: Player, message: string): ActionResult
	StateSync.markDirty(player)
	return Net.result(true, message)
end

-- API wewnętrzne (używane też przez inne systemy) --------------------------------

function Company.addRevenue(profile: Profile, gross: number): number
	local net = Economy.afterTax(profile, gross)
	profile.money += net
	profile.stats.revenue += net
	return net
end

-- Przesuwa produkcję wszystkich linii do chwili `now`. Zwraca true, jeśli coś się zmieniło.
function Company.advance(profile: Profile, now: number): boolean
	local changed = false
	local free = Production.warehouseCapacity(profile) - Production.warehouseUsed(profile)
	local bonuses = Research.bonuses(profile)
	for locationId, factory in profile.factories do
		local location = Catalog.Locations[locationId]
		if location then
			for _, line in factory.lines do
				local spec = line.modelId and Products.spec(profile, line.modelId)
				if spec then
					local wasBlocked = line.blocked
					local produced = Production.advanceLine(
						line,
						Production.buildSeconds(spec, location, bonuses),
						spec.size,
						now,
						free
					)
					if produced > 0 then
						profile.inventory[spec.id] = (profile.inventory[spec.id] or 0) + produced
						profile.stats.unitsBuilt += produced
						free -= produced * spec.size
						changed = true
					end
					if line.blocked ~= wasBlocked then
						changed = true
					end
				end
			end
		end
	end
	return changed
end

-- Pobiera utrzymanie i raty kredytów za każdy pełny „miesiąc”, który minął w trakcie gry.
-- Zwraca, czy coś się zmieniło, i ewentualny komunikat dla gracza.
function Company.chargeUpkeep(profile: Profile, now: number): (boolean, string?, boolean)
	local periods = (now - profile.lastUpkeepAt) // Config.UPKEEP_INTERVAL
	if periods <= 0 then
		return false, nil, false
	end
	profile.lastUpkeepAt += periods * Config.UPKEEP_INTERVAL
	local changed = false
	local cost = Economy.upkeep(profile) * periods
	if cost > 0 then
		profile.money -= cost
		changed = true
	end
	local notice: string? = nil
	local positive = false
	if #profile.loans > 0 then
		local result = Finance.charge(profile, periods)
		changed = true
		if result.late > 0 then
			notice =
				`Zabrakło pieniędzy na ratę kredytu — reputacja spada o {result.late * Config.LOAN_LATE_REPUTATION}.`
		elseif result.repaid > 0 then
			notice = "Kredyt spłacony w całości!"
			positive = true
		end
	end
	return changed, notice, positive
end

function Company.removeInventory(profile: Profile, modelId: string, quantity: number): boolean
	local have = profile.inventory[modelId] or 0
	if have < quantity then
		return false
	end
	local left = have - quantity
	if left > 0 then
		profile.inventory[modelId] = left
	else
		profile.inventory[modelId] = nil
	end
	return true
end

-- Akcje gracza -------------------------------------------------------------------

local function buildFactory(player: Player, rawLocationId: unknown): ActionResult
	local locationId = Validate.id(rawLocationId)
	if not locationId then
		return fail("Nieprawidłowa lokalizacja.")
	end
	local location = Catalog.Locations[locationId]
	if not location then
		return fail("Nieznana lokalizacja.")
	end
	local profile = PlayerData.get(player)
	if not profile then
		return fail("Dane jeszcze się wczytują.")
	end
	if profile.factories[locationId] then
		return fail("Masz już fabrykę w tym miejscu.")
	end

	local isFirst = profile.hq == nil
	local cost = if isFirst and Config.FIRST_FACTORY_FREE then 0 else location.buildCost
	if not Economy.canSpend(profile, cost) then
		return fail(`Brakuje środków: budowa kosztuje {Format.money(cost)}.`)
	end

	profile.money -= cost
	profile.factories[locationId] = { lines = { Production.newLine() }, builtAt = os.time() }
	if isFirst then
		profile.hq = locationId
		return done(player, `Siedziba firmy powstała: {location.name}.`)
	end
	return done(player, `Zbudowano fabrykę: {location.name}.`)
end

local function buyLine(player: Player, rawLocationId: unknown): ActionResult
	local locationId = Validate.id(rawLocationId)
	local location = locationId and Catalog.Locations[locationId]
	if not locationId or not location then
		return fail("Nieznana lokalizacja.")
	end
	local profile = PlayerData.get(player)
	if not profile then
		return fail("Dane jeszcze się wczytują.")
	end
	local factory = profile.factories[locationId]
	if not factory then
		return fail("Nie masz tu fabryki.")
	end
	if #factory.lines >= location.maxLines then
		return fail("Hala jest pełna — brak miejsca na kolejną linię.")
	end
	local cost = Economy.lineCost(location, #factory.lines)
	if not Economy.canSpend(profile, cost) then
		return fail(`Brakuje środków: linia kosztuje {Format.money(cost)}.`)
	end
	profile.money -= cost
	table.insert(factory.lines, Production.newLine())
	return done(player, `Nowa linia produkcyjna w hali {location.name}.`)
end

local function startProduction(
	player: Player,
	rawLocationId: unknown,
	rawLineIndex: unknown,
	rawModelId: unknown,
	rawQuantity: unknown
): ActionResult
	local locationId = Validate.id(rawLocationId)
	local lineIndex = Validate.int(rawLineIndex, 1, MAX_LINE_INDEX)
	local modelId = Validate.id(rawModelId)
	local quantity = Validate.int(rawQuantity, 1, Config.MAX_ORDER_PER_REQUEST)
	if not locationId or not lineIndex or not modelId or not quantity then
		return fail("Nieprawidłowe zlecenie.")
	end
	local location = Catalog.Locations[locationId]
	local profile = PlayerData.get(player)
	if not profile then
		return fail("Dane jeszcze się wczytują.")
	end
	local model = Products.spec(profile, modelId)
	if not location or not model then
		return fail("Nieznana lokalizacja lub produkt.")
	end
	local factory = profile.factories[locationId]
	local line = factory and factory.lines[lineIndex]
	if not line then
		return fail("Nie ma takiej linii.")
	end
	if not Products.isUnlocked(profile, model) then
		return fail(`{model.name}: za mało reputacji.`)
	end
	if line.queued > 0 and line.modelId ~= model.id then
		return fail("Linia produkuje inny model. Anuluj kolejkę albo wybierz inną linię.")
	end
	if line.queued + quantity > Config.MAX_QUEUE_PER_LINE then
		return fail(`Kolejka linii mieści maks. {Config.MAX_QUEUE_PER_LINE} sztuk.`)
	end
	local bonuses = Research.bonuses(profile)
	local cost = Production.materialCost(model, location, quantity, bonuses)
	if not Economy.canSpend(profile, cost) then
		return fail(`Brakuje środków: materiały kosztują {Format.money(cost)}.`)
	end

	profile.money -= cost
	if line.queued == 0 then
		line.modelId = model.id
		line.finishAt = os.time() + Production.buildSeconds(model, location, bonuses)
		line.blocked = nil
	end
	line.queued += quantity
	return done(player, `Zlecono {quantity} × {model.name}.`)
end

local function cancelProduction(
	player: Player,
	rawLocationId: unknown,
	rawLineIndex: unknown
): ActionResult
	local locationId = Validate.id(rawLocationId)
	local lineIndex = Validate.int(rawLineIndex, 1, MAX_LINE_INDEX)
	if not locationId or not lineIndex then
		return fail("Nieprawidłowa linia.")
	end
	local profile = PlayerData.get(player)
	if not profile then
		return fail("Dane jeszcze się wczytują.")
	end
	local factory = profile.factories[locationId]
	local line = factory and factory.lines[lineIndex]
	local location = Catalog.Locations[locationId]
	if not line or not location then
		return fail("Nie ma takiej linii.")
	end
	-- Najpierw rozlicz to, co już zeszło z taśmy.
	Company.advance(profile, os.time())
	local model = line.modelId and Products.spec(profile, line.modelId)
	if line.queued <= 0 or not model then
		return done(player, "Linia jest już wolna.")
	end
	local cost = Production.materialCost(model, location, line.queued, Research.bonuses(profile))
	local refund = math.floor(cost * Config.CANCEL_REFUND)
	profile.money += refund
	line.queued = 0
	line.finishAt = 0
	line.modelId = nil
	line.blocked = nil
	return done(player, `Anulowano. Zwrot za materiały: {Format.money(refund)}.`)
end

local function sellOnMarket(player: Player, rawModelId: unknown, rawQuantity: unknown): ActionResult
	local modelId = Validate.id(rawModelId)
	local quantity = Validate.int(rawQuantity, 1, 10_000)
	if not modelId or not quantity then
		return fail("Nieprawidłowa sprzedaż.")
	end
	local profile = PlayerData.get(player)
	if not profile then
		return fail("Dane jeszcze się wczytują.")
	end
	local model = Products.spec(profile, modelId)
	if not model then
		return fail("Nieznany produkt.")
	end
	if not Company.removeInventory(profile, modelId, quantity) then
		return fail("Nie masz tylu sztuk w magazynie.")
	end
	local net = Company.addRevenue(profile, Economy.marketUnitPrice(profile, model) * quantity)
	return done(player, `Sprzedano {quantity} × {model.name} za {Format.money(net)} (po podatku).`)
end

function Company.init()
	Net.action("BuildFactory", 1, 3, buildFactory)
	Net.action("BuyLine", 1, 3, buyLine)
	Net.action("StartProduction", 3, 6, startProduction)
	Net.action("CancelProduction", 2, 4, cancelProduction)
	Net.action("SellOnMarket", 3, 6, sellOnMarket)

	PlayerData.onLoaded(function(_player, profile)
		-- Najpierw usuń wydarzenie z poprzedniej sesji, żeby nie zmieniało tempa
		-- nadrabianej produkcji, potem nadrób produkcję z czasu nieobecności.
		Events.onLoad(profile, os.time())
		Company.advance(profile, os.time())
	end)
	PlayerData.onReleasing(function(_player, profile)
		Company.advance(profile, os.time())
	end)
end

function Company.start()
	while true do
		task.wait(Config.TICK_SECONDS)
		local now = os.time()
		for player, profile in PlayerData.loadedPlayers() do
			local produced = Company.advance(profile, now)
			local charged, notice, positive = Company.chargeUpkeep(profile, now)
			if notice then
				StateSync.notify(player, notice, positive)
			end
			if produced or charged then
				StateSync.markDirty(player)
			end
		end
	end
end

return Company
