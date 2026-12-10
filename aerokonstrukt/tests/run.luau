--!strict
-- Testy czystej logiki, uruchamiane poza Robloxem: `luau tests/run.luau`

local Catalog = require("../src/shared/Catalog")
local Config = require("../src/shared/Config")
local Contracts = require("../src/shared/Logic/Contracts")
local Economy = require("../src/shared/Logic/Economy")
local Format = require("../src/shared/Format")
local Production = require("../src/shared/Logic/Production")
local Schema = require("../src/shared/Logic/Schema")
local Validate = require("../src/shared/Logic/Validate")

local passed, failed = 0, 0

local function test(name: string, fn: () -> ())
	local ok, err = pcall(fn)
	if ok then
		passed += 1
	else
		failed += 1
		print(`FAIL {name}: {err}`)
	end
end

local function eq(actual: any, expected: any, label: string?)
	if actual ~= expected then
		error(`{label or "wartość"}: oczekiwano {tostring(expected)}, jest {tostring(actual)}`, 2)
	end
end

-- Deterministyczny generator (LCG) zamiast Random, którego nie ma poza Robloxem.
local function makeRng(seed: number)
	local state = seed
	local function nextFloat(): number
		state = (state * 1103515245 + 12345) % 2147483648
		return state / 2147483648
	end
	return {
		nextInteger = function(min: number, max: number): number
			return min + math.floor(nextFloat() * (max - min + 1))
		end,
		nextNumber = function(min: number, max: number): number
			return min + nextFloat() * (max - min)
		end,
	}
end

test("katalog: unikalne id i poprawne odwołania", function()
	for _, customer in Catalog.CustomerList do
		for _, modelId in customer.interests do
			assert(
				Catalog.Models[modelId],
				`klient {customer.id} zna nieistniejący model {modelId}`
			)
		end
	end
	local seen = {}
	for _, model in Catalog.ModelList do
		assert(not seen[model.id], `powtórzone id {model.id}`)
		seen[model.id] = true
		assert(
			model.basePrice > model.materialCost,
			`model {model.id} sprzedaje się poniżej kosztów`
		)
		assert(Validate.id(model.id), `id {model.id} nie przejdzie walidacji`)
	end
	for _, location in Catalog.LocationList do
		assert(Validate.id(location.id), `id {location.id} nie przejdzie walidacji`)
	end
end)

test("katalog: każda kategoria ma modele", function()
	local categories = {}
	for _, model in Catalog.ModelList do
		categories[model.category] = true
	end
	assert(categories.dron and categories.helikopter and categories.samolot, "brak kategorii")
end)

test("walidacja liczb", function()
	eq(Validate.int(5, 1, 10), 5)
	eq(Validate.int(0 / 0, 1, 10), nil, "NaN")
	eq(Validate.int(math.huge, 1, 10), nil, "inf")
	eq(Validate.int(2.5, 1, 10), nil, "ułamek")
	eq(Validate.int(11, 1, 10), nil, "zakres")
	eq(Validate.int("5", 1, 10), nil, "string")
	eq(Validate.id("rzeszow"), "rzeszow")
	eq(Validate.id("../x"), nil, "znaki")
	eq(Validate.id(string.rep("a", 33)), nil, "długość")
	eq(Validate.id({}), nil, "tabela")
end)

test("produkcja: czas i koszt zależą od lokalizacji", function()
	local model = Catalog.Models.pelikan
	eq(Production.buildSeconds(model, Catalog.Locations.monachium), math.ceil(45 / 1.3))
	eq(Production.materialCost(model, Catalog.Locations.gdansk, 3), math.ceil(6000 * 0.9) * 3)
end)

test("produkcja: linia nadrabia czas (offline)", function()
	local line = { modelId = "wrobel", queued = 5, finishAt = 100 }
	local produced = Production.advanceLine(line, 20, 1, 150, 100)
	-- sztuki kończą się w 100, 120, 140 -> 3 gotowe, następna w 160
	eq(produced, 3, "wyprodukowane")
	eq(line.queued, 2, "kolejka")
	eq(line.finishAt, 160, "następny termin")
	produced = Production.advanceLine(line, 20, 1, 10_000, 100)
	eq(produced, 2)
	eq(line.queued, 0)
	eq(line.finishAt, 0)
	eq(line.modelId, nil)
end)

test("produkcja: pełny magazyn wstrzymuje linię", function()
	local line = { modelId = "zuraw", queued = 3, finishAt = 100 }
	local produced = Production.advanceLine(line, 50, 2, 300, 3)
	eq(produced, 1, "zmieściła się jedna sztuka")
	eq(line.blocked, true)
	eq(line.queued, 2)
	-- Miejsce się zwolniło w chwili 500: sztuka schodzi od razu, kolejna startuje od 500.
	produced = Production.advanceLine(line, 50, 2, 500, 10)
	eq(produced, 1)
	eq(line.blocked, nil)
	eq(line.finishAt, 550)
end)

test("produkcja: magazyn liczy rozmiar modeli", function()
	local profile = Schema.newProfile(0)
	profile.factories.rzeszow = { lines = { Production.newLine() }, builtAt = 0 }
	profile.inventory = { wrobel = 3, orlik = 1 }
	eq(Production.warehouseCapacity(profile), Config.WAREHOUSE_PER_FACTORY)
	eq(Production.warehouseUsed(profile), 3 + Catalog.Models.orlik.size)
end)

test("ekonomia: utrzymanie, linie, podatek", function()
	local profile = Schema.newProfile(0)
	profile.hq = "kowno"
	profile.factories.kowno =
		{ lines = { Production.newLine(), Production.newLine() }, builtAt = 0 }
	eq(Economy.upkeep(profile), math.ceil((Config.FACTORY_UPKEEP + 2 * Config.LINE_UPKEEP) * 0.6))
	eq(Economy.lineCost(Catalog.Locations.kowno, 2), math.ceil(Config.LINE_COST_BASE * 2 * 0.6))
	eq(Economy.afterTax(profile, 1000), 850)
	assert(Economy.canSpend(profile, Config.STARTING_MONEY), "stać na cały budżet")
	assert(not Economy.canSpend(profile, Config.STARTING_MONEY + 1), "nie stać ponad budżet")
	assert(not Economy.canSpend(profile, -5), "ujemna kwota")
	eq(Economy.contractSlots(profile), Config.MAX_ACTIVE_CONTRACTS)
end)

test("kontrakty: oferty pasują do reputacji", function()
	local rng = makeRng(42)
	for i = 1, 300 do
		local offer = Contracts.generateOffer(rng, 0, 1000, `c{i}`)
		assert(offer, "brak oferty przy reputacji 0")
		local model = Catalog.Models[offer.modelId]
		eq(model.requiredReputation, 0, "zablokowany model w ofercie")
		assert(offer.quantity >= 1, "ilość")
		assert(offer.unitPrice > model.basePrice, "cena kontraktu powyżej bazowej")
		assert(offer.duration > offer.quantity * model.buildTime, "realny termin")
		eq(offer.expiresAt, 1000 + Config.OFFER_REFRESH_SECONDS)
	end
	local sawHeli = false
	for i = 1, 300 do
		local offer = Contracts.generateOffer(rng, 1000, 0, `h{i}`)
		if offer and Catalog.Models[offer.modelId].category == "helikopter" then
			sawHeli = true
		end
	end
	assert(sawHeli, "przy wysokiej reputacji pojawiają się helikoptery")
end)

test("kontrakty: suma wypłat = wartość kontraktu (bez premii)", function()
	local profile = Schema.newProfile(0)
	profile.factories.kowno = { lines = {}, builtAt = 0 }
	local contract = Contracts.generateOffer(makeRng(7), 0, 0, "x")
	assert(contract, "oferta")
	local customer = Catalog.Customers[contract.customerId]
	if customer.region == "LT" then
		profile.factories = { lyon = { lines = {}, builtAt = 0 } }
	end
	local total = contract.advance + Contracts.unitPayout(profile, contract) * contract.quantity
	local value = contract.unitPrice * contract.quantity
	assert(math.abs(total - value) <= contract.quantity, `wypłaty {total} vs wartość {value}`)
end)

test("kontrakty: premia regionalna", function()
	local profile = Schema.newProfile(0)
	local contract = {
		id = "a",
		customerId = "poczta",
		modelId = "pelikan",
		quantity = 2,
		delivered = 0,
		unitPrice = 10_000,
		advance = 0,
		penalty = 0,
		reputation = 1,
		duration = 100,
		deadline = 0,
		expiresAt = 0,
	}
	eq(Contracts.unitPayout(profile, contract), 10_000)
	profile.factories.gdansk = { lines = {}, builtAt = 0 }
	eq(Contracts.unitPayout(profile, contract), 11_000)
end)

test("schemat: migracja i kopia", function()
	local profile = Schema.newProfile(5)
	local copy = Schema.deepCopy(profile)
	copy.stats.unitsBuilt = 99
	eq(profile.stats.unitsBuilt, 0, "kopia głęboka")
	eq(Schema.migrate(copy).version, Schema.CURRENT_VERSION)
	assert(not pcall(Schema.migrate, { version = Schema.CURRENT_VERSION + 1 }), "nowsza wersja")
	assert(not pcall(Schema.migrate, nil), "brak danych")
end)

test("format", function()
	eq(Format.money(1234567), "1 234 567 zł")
	eq(Format.money(-500), "-500 zł")
	eq(Format.money(100), "100 zł")
	eq(Format.duration(125), "2:05")
	eq(Format.duration(3725), "1:02:05")
end)

print(`Testy: {passed} OK, {failed} błędów`)
if failed > 0 then
	error("testy nie przeszły")
end
