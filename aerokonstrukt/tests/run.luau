--!strict
-- Testy czystej logiki, uruchamiane poza Robloxem: `luau tests/run.luau`

local Catalog = require("../src/shared/Catalog")
local Config = require("../src/shared/Config")
local Contracts = require("../src/shared/Logic/Contracts")
local Economy = require("../src/shared/Logic/Economy")
local Format = require("../src/shared/Format")
local Production = require("../src/shared/Logic/Production")
local Products = require("../src/shared/Logic/Products")
local Research = require("../src/shared/Logic/Research")
local Tenders = require("../src/shared/Logic/Tenders")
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
	local profile = Schema.newProfile(0)
	local spec = Products.spec(profile, "pelikan")
	assert(spec, "spec")
	local none = Research.bonuses(profile)
	eq(Production.buildSeconds(spec, Catalog.Locations.monachium, none), math.ceil(45 / 1.3))
	eq(Production.materialCost(spec, Catalog.Locations.gdansk, 3, none), math.ceil(6000 * 0.9) * 3)
	profile.research.t_lean = true
	profile.research.t_hurt = true
	local bonuses = Research.bonuses(profile)
	eq(Production.buildSeconds(spec, Catalog.Locations.gdansk, bonuses), math.ceil(45 / 1.1))
	eq(
		Production.materialCost(spec, Catalog.Locations.gdansk, 1, bonuses),
		math.ceil(6000 * 0.9 * 0.92)
	)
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
	local spec = Products.spec(profile, contract.modelId)
	assert(spec, "spec")
	local total = contract.advance
		+ Contracts.unitPayout(profile, contract, spec) * contract.quantity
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
	local spec = Products.spec(profile, "pelikan")
	assert(spec, "spec")
	eq(Contracts.unitPayout(profile, contract, spec), 10_000)
	profile.factories.gdansk = { lines = {}, builtAt = 0 }
	eq(Contracts.unitPayout(profile, contract, spec), 11_000)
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

test("schemat: migracja v1 -> v2", function()
	local old: any = Schema.newProfile(0)
	old.version = 1
	old.research, old.designs, old.rivals, old.tenders = nil, nil, nil, nil
	old.stats.tendersWon = nil
	local migrated = Schema.migrate(old)
	eq(migrated.version, 2)
	assert(migrated.research and migrated.designs and migrated.tenders, "nowe pola")
	eq(migrated.stats.tendersWon, 0)
end)

test("badania: wymagania i bonusy", function()
	local profile = Schema.newProfile(0)
	eq(Research.blocker(profile, Catalog.Techs.t_lean), nil, "lean dostępne od razu")
	assert(Research.blocker(profile, Catalog.Techs.t_robot), "robotyzacja wymaga lean i reputacji")
	profile.research.t_lean = true
	profile.reputation = 100
	eq(Research.blocker(profile, Catalog.Techs.t_robot), nil)
	profile.researching = { techId = "t_robot", finishAt = 50 }
	eq(Research.advance(profile, 49), nil)
	eq(Research.advance(profile, 50), "t_robot")
	local bonuses = Research.bonuses(profile)
	assert(math.abs(bonuses.speed - 0.25) < 1e-9, "suma szybkości")
	for _, tech in Catalog.TechList do
		for _, requiredId in tech.requires do
			assert(Catalog.Techs[requiredId], `brak technologii {requiredId}`)
		end
	end
	for _, component in Catalog.ComponentList do
		if component.requiresTech then
			assert(Catalog.Techs[component.requiresTech], `brak technologii dla {component.id}`)
		end
	end
end)

test("projekty: specyfikacja, jakość i kontrakty", function()
	local profile = Schema.newProfile(0)
	local design = {
		id = "d1",
		baseModelId = "pelikan",
		naped = "naped_hybryda",
		awionika = "awionika_auto",
		konstrukcja = "konstrukcja_std",
		createdAt = 0,
	}
	table.insert(profile.designs, design)
	local spec = Products.spec(profile, "d1")
	assert(spec, "projekt")
	eq(spec.name, "Pelikan D4 HA")
	eq(spec.quality, 11)
	eq(spec.materialCost, math.ceil(6000 * 1.15 * 1.1))
	eq(spec.basePrice, math.floor(12500 * 1.11))
	assert(Products.duplicate(profile, design), "duplikat")
	assert(not Products.isAllStandard(design), "niestandardowy")
	-- Projekt pasuje do kontraktu na model bazowy i płaci więcej.
	local contract = Contracts.generateOffer(makeRng(3), 0, 0, "x")
	assert(contract, "oferta")
	contract.modelId = "pelikan"
	contract.customerId = "nebula"
	contract.advance = 0
	assert(Contracts.accepts(contract, spec), "akceptuje projekt")
	local baseSpec = Products.spec(profile, "pelikan")
	assert(baseSpec, "baza")
	eq(Contracts.unitPayout(profile, contract, spec), math.floor(contract.unitPrice * 1.11))
	assert(not Contracts.accepts(contract, Products.spec(profile, "wrobel") :: any), "inny model")
	-- Projekt z nieistniejącym podzespołem jest odrzucany.
	local broken = table.clone(design)
	broken.id = "d2"
	broken.naped = "awionika_ai"
	eq(Products.designSpec(broken), nil, "zły slot")
	-- Dostępne produkty zawierają projekt zaraz za modelem bazowym.
	local names = {}
	for _, item in Products.available(profile) do
		table.insert(names, item.id)
	end
	eq(names[table.find(names, "pelikan") :: number + 1], "d1")
end)

test("przetargi: oferty rywali i wybór zwycięzcy", function()
	local rng = makeRng(11)
	local profile = Schema.newProfile(0)
	profile.rivals = Tenders.initialRivals(rng)
	for i = 1, 100 do
		local tender = Tenders.generate(rng, profile, 0, `p{i}`)
		assert(tender, "przetarg")
		local model = Catalog.Models[tender.modelId]
		eq(model.requiredReputation, 0, "tylko dostępne modele")
		eq(tender.closesAt, Config.TENDER_OPEN_SECONDS)
		for _, bid in Tenders.rivalBids(rng, profile, tender) do
			assert(bid.unitPrice >= Tenders.minBid(model), "oferta >= minimum")
			assert(bid.unitPrice <= tender.maxUnitPrice, "oferta <= maksimum")
		end
	end
	local bids = {
		{
			bidder = "a",
			unitPrice = 100,
			reputation = 0,
			quality = 0,
			score = Tenders.score(100, 100, 0, 0),
		},
		{
			bidder = "b",
			unitPrice = 90,
			reputation = 0,
			quality = 0,
			score = Tenders.score(90, 100, 0, 0),
		},
		{
			bidder = "c",
			unitPrice = 105,
			reputation = 1000,
			quality = 10,
			score = Tenders.score(105, 100, 1000, 10),
		},
	}
	local winner = Tenders.winner(bids)
	assert(winner, "zwycięzca")
	eq(winner.bidder, "c", "reputacja i jakość pokonują niewielką różnicę ceny")
	eq(Tenders.winner({}), nil)
end)

test("ekonomia: wartość firmy i bonus kontraktów z badań", function()
	local profile = Schema.newProfile(0)
	profile.factories.kowno =
		{ lines = { Production.newLine(), Production.newLine() }, builtAt = 0 }
	eq(Economy.companyValue(profile), Config.STARTING_MONEY + 80_000 + Config.LINE_COST_BASE)
	profile.research.t_sprzedaz = true
	eq(Economy.contractSlots(profile), Config.MAX_ACTIVE_CONTRACTS + 1)
	profile.research.t_magazyn = true
	eq(Production.warehouseCapacity(profile), Config.WAREHOUSE_PER_FACTORY + 10)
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
