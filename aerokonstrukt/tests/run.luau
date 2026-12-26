--!strict
-- Testy czystej logiki, uruchamiane poza Robloxem: `luau tests/run.luau`

local Achievements = require("../src/shared/Logic/Achievements")
local Catalog = require("../src/shared/Catalog")
local Config = require("../src/shared/Config")
local Contracts = require("../src/shared/Logic/Contracts")
local Economy = require("../src/shared/Logic/Economy")
local Events = require("../src/shared/Logic/Events")
local Finance = require("../src/shared/Logic/Finance")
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
	old.loans = nil
	local migrated = Schema.migrate(old)
	eq(migrated.version, Schema.CURRENT_VERSION)
	assert(migrated.research and migrated.designs and migrated.tenders, "nowe pola")
	assert(migrated.loans, "migracje przechodzą łańcuchem aż do najnowszej wersji")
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

test("schemat: migracja v2 -> v3 (kredyty)", function()
	local old: any = Schema.newProfile(0)
	old.version = 2
	old.loans = nil
	old.stats.loansRepaid = nil
	old.stats.latePayments = nil
	local migrated = Schema.migrate(old)
	eq(migrated.version, Schema.CURRENT_VERSION)
	eq(#migrated.loans, 0)
	eq(migrated.stats.loansRepaid, 0)
	eq(migrated.stats.latePayments, 0)
end)

test("bank: katalog kredytów", function()
	for _, product in Catalog.LoanProductList do
		assert(Validate.id(product.id), `id {product.id}`)
		eq(product.minAmount % Config.LOAN_STEP, 0, `min {product.id}`)
		eq(product.maxAmount % Config.LOAN_STEP, 0, `max {product.id}`)
		assert(product.maxAmount <= Config.CREDIT_CAP, `limit {product.id}`)
		assert(product.periods > 0 and product.rate > 0, `parametry {product.id}`)
	end
end)

test("bank: limit, oprocentowanie i odmowy", function()
	local profile = Schema.newProfile(0)
	local product = Catalog.LoanProducts.obrotowy
	eq(Finance.creditLimit(profile), 0, "bez siedziby brak limitu")
	assert(Finance.refusal(profile, product, 50_000), "bez siedziby odmowa")

	profile.hq = "kowno"
	profile.factories.kowno = { lines = { Production.newLine() }, builtAt = 0 }
	local limit = Finance.creditLimit(profile)
	eq(limit % Config.LOAN_STEP, 0, "limit w krokach")
	assert(limit >= Config.CREDIT_BASE, "limit co najmniej bazowy")
	eq(Finance.refusal(profile, product, 50_000), nil, "zwykły kredyt przechodzi")
	assert(Finance.refusal(profile, product, 55_000), "kwota spoza kroku")
	assert(Finance.refusal(profile, product, limit + Config.LOAN_STEP), "ponad limit")
	assert(
		Finance.refusal(profile, Catalog.LoanProducts.inwestycyjny, 50_000),
		"poniżej minimum oferty"
	)

	profile.reputation = 50
	assert(Finance.creditLimit(profile) > limit, "reputacja podnosi limit")
	local cheap = Schema.newProfile(0)
	cheap.reputation = Config.REPUTATION_MAX
	assert(
		Finance.rate(cheap, product) < Finance.rate(profile, product),
		"reputacja obniża oprocentowanie"
	)

	profile.money = -1
	assert(Finance.refusal(profile, product, 50_000), "ujemne saldo")
	profile.money = 1_000_000
	for i = 1, Config.MAX_LOANS do
		table.insert(profile.loans, Finance.newLoan(profile, product, 20_000, `b{i}`, 0))
	end
	assert(Finance.refusal(profile, product, 20_000), "za dużo kredytów")
	eq(Finance.debt(profile), 20_000 * Config.MAX_LOANS)
	eq(Finance.available(profile), Finance.creditLimit(profile) - Finance.debt(profile))
end)

test("bank: raty spłacają kredyt dokładnie w terminie", function()
	local profile = Schema.newProfile(0)
	profile.hq = "kowno"
	profile.money = 0
	local product = Catalog.LoanProducts.obrotowy
	local loan = Finance.newLoan(profile, product, 100_000, "b1", 0)
	table.insert(profile.loans, loan)
	profile.money += 100_000
	profile.money += 1_000_000 -- zapas, żeby nie było spóźnień
	local before = profile.money
	local result = Finance.charge(profile, product.periods - 1)
	eq(#profile.loans, 1, "jeszcze jedna rata")
	eq(loan.periodsLeft, 1)
	eq(result.late, 0)
	result = Finance.charge(profile, 5)
	eq(#profile.loans, 0, "spłacony po ostatniej racie")
	eq(result.repaid, 1)
	eq(profile.stats.loansRepaid, 1)
	local paid = before - profile.money
	assert(paid > 100_000, "odsetki są naliczone")
	assert(
		paid <= loan.installment * product.periods + product.periods,
		"suma rat ≈ rata × liczba rat"
	)
	eq(Finance.installment(120_000, 0, 12), 10_000, "bez odsetek")
end)

test("bank: brak pieniędzy na ratę kosztuje reputację", function()
	local profile = Schema.newProfile(0)
	profile.hq = "kowno"
	profile.reputation = 30
	local product = Catalog.LoanProducts.obrotowy
	table.insert(profile.loans, Finance.newLoan(profile, product, 50_000, "b1", 0))
	profile.money = 0
	local result = Finance.charge(profile, 2)
	eq(result.late, 2)
	eq(profile.reputation, 30 - 2 * Config.LOAN_LATE_REPUTATION)
	eq(profile.stats.latePayments, 2)
	assert(profile.money < 0, "bank ściąga ratę na minus")
end)

test("bank: wcześniejsza spłata i wartość firmy", function()
	local profile = Schema.newProfile(0)
	profile.hq = "kowno"
	profile.factories.kowno = { lines = { Production.newLine() }, builtAt = 0 }
	local valueBefore = Economy.companyValue(profile)
	local loan = Finance.newLoan(profile, Catalog.LoanProducts.obrotowy, 100_000, "b1", 0)
	table.insert(profile.loans, loan)
	profile.money += 100_000
	eq(Economy.companyValue(profile), valueBefore, "kredyt nie podbija wartości firmy")
	eq(Finance.repayCost(loan), 100_000 + math.ceil(100_000 * Config.LOAN_EARLY_FEE))
	local found, index = Finance.find(profile, "b1")
	eq(found, loan)
	eq(index, 1)
	eq((Finance.find(profile, "x")), nil)
end)

test("schemat: migracja v3 -> v4 (wydarzenia)", function()
	local old: any = Schema.newProfile(0)
	old.version = 3
	old.nextEventAt = nil
	old.stats.eventsSeen = nil
	local migrated = Schema.migrate(old)
	eq(migrated.version, Schema.CURRENT_VERSION)
	eq(migrated.nextEventAt, 0)
	eq(migrated.stats.eventsSeen, 0)
	eq(migrated.event, nil)
end)

test("wydarzenia: katalog", function()
	local seen = {}
	for _, event in Catalog.EventList do
		assert(Validate.id(event.id), `id {event.id}`)
		assert(not seen[event.id], `powtórzone id {event.id}`)
		seen[event.id] = true
		assert(event.duration > 0 and event.weight > 0, `parametry {event.id}`)
		local effect = event.effect
		assert(effect.price or effect.material or effect.speed, `brak efektu {event.id}`)
	end
end)

test("wydarzenia: cykl startu i końca", function()
	local rng = makeRng(7)
	local profile = Schema.newProfile(0)
	local result = Events.tick(profile, 0, rng)
	eq(result, "none", "bez siedziby nic się nie dzieje")
	profile.hq = "kowno"
	Events.onLoad(profile, 100)
	eq(profile.nextEventAt, 100 + Config.EVENT_FIRST_DELAY)
	eq((Events.tick(profile, 101, rng)), "none")
	local started, event = Events.tick(profile, profile.nextEventAt, rng)
	eq(started, "started")
	assert(event and profile.event, "wydarzenie trwa")
	eq(profile.stats.eventsSeen, 1)
	local endsAt = (profile.event :: any).endsAt
	eq((Events.tick(profile, endsAt - 1, rng)), "none")
	local ended, endedEvent = Events.tick(profile, endsAt, rng)
	eq(ended, "ended")
	eq(endedEvent, event)
	eq(profile.event, nil)
	eq(profile.lastEventId, (event :: any).id)
	assert(profile.nextEventAt >= endsAt + Config.EVENT_GAP_MIN, "przerwa po wydarzeniu")
	assert(profile.nextEventAt <= endsAt + Config.EVENT_GAP_MAX, "przerwa nie za długa")
	-- Kolejne wydarzenie nie powtarza poprzedniego.
	for seed = 1, 30 do
		local picked = Events.pick(makeRng(seed), profile.lastEventId)
		assert(picked.id ~= profile.lastEventId, "bez powtórki")
	end
end)

test("wydarzenia: wydarzenie z poprzedniej sesji znika po wczytaniu", function()
	for _, endsAt in { 50, 5000 } do
		local profile = Schema.newProfile(0)
		profile.hq = "kowno"
		profile.event = { id = "strajk", endsAt = endsAt }
		Events.onLoad(profile, 1000)
		eq(profile.event, nil, "nie wpływa na produkcję offline")
		eq(profile.lastEventId, "strajk")
		eq(profile.nextEventAt, 1000 + Config.EVENT_FIRST_DELAY)
	end
end)

test("wydarzenia: wpływ na ceny, materiały i tempo", function()
	local profile = Schema.newProfile(0)
	local location = Catalog.Locations.kowno
	local drone = Products.spec(profile, "wrobel")
	assert(drone, "model wrobel")
	local plane = Products.spec(profile, "jaskolka")
	assert(plane, "model jaskolka")
	local basePrice = Economy.marketUnitPrice(profile, drone)
	local baseCost = Production.materialCost(drone, location, 1, Research.bonuses(profile))
	local baseTime = Production.buildSeconds(drone, location, Research.bonuses(profile))

	profile.event = { id = "boom_dronow", endsAt = 999 }
	assert(Economy.marketUnitPrice(profile, drone) > basePrice, "drony drożeją")
	eq(Events.priceMult(profile, "samolot"), 1, "samoloty bez zmian")
	eq(
		Economy.marketUnitPrice(profile, plane),
		math.floor(plane.basePrice * Config.MARKET_SELL_FACTOR)
	)

	profile.event = { id = "niedobor_aluminium", endsAt = 999 }
	assert(
		Production.materialCost(drone, location, 1, Research.bonuses(profile)) > baseCost,
		"niedobór podnosi koszt"
	)
	profile.event = { id = "dotacje", endsAt = 999 }
	assert(
		Production.materialCost(drone, location, 1, Research.bonuses(profile)) < baseCost,
		"dotacje obniżają koszt"
	)
	profile.event = { id = "strajk", endsAt = 999 }
	assert(
		Production.buildSeconds(drone, location, Research.bonuses(profile)) >= baseTime,
		"strajk spowalnia"
	)
	profile.event = { id = "nowa_automatyka", endsAt = 999 }
	assert(
		Production.buildSeconds(drone, location, Research.bonuses(profile)) <= baseTime,
		"automatyka przyspiesza"
	)

	local offer = Contracts.generateOffer(makeRng(3), 0, 0, "k1")
	assert(offer, "oferta")
	local price = offer.unitPrice
	Contracts.scalePrice(offer, 1.25)
	eq(offer.unitPrice, math.floor(price * 1.25))
	eq(offer.advance, math.floor(offer.unitPrice * offer.quantity * Config.ADVANCE_SHARE))
	eq(offer.penalty, math.floor(offer.unitPrice * offer.quantity * Config.PENALTY_SHARE))
end)

test("schemat: migracja v4 -> v5 (osiągnięcia)", function()
	local old: any = Schema.newProfile(0)
	old.version = 4
	old.achievements = nil
	local migrated = Schema.migrate(old)
	eq(migrated.version, Schema.CURRENT_VERSION)
	assert(migrated.achievements and next(migrated.achievements) == nil, "puste osiągnięcia")
end)

test("osiągnięcia: katalog", function()
	local seen = {}
	for _, achievement in Catalog.AchievementList do
		assert(Validate.id(achievement.id), `id {achievement.id}`)
		assert(not seen[achievement.id], `powtórzone id {achievement.id}`)
		seen[achievement.id] = true
		assert(
			achievement.target > 0 and achievement.rewardMoney >= 0,
			`parametry {achievement.id}`
		)
	end
	-- Cele „wszystko” muszą być osiągalne przy obecnym katalogu.
	eq(Catalog.Achievements.innowator.target, #Catalog.TechList, "wszystkie badania")
	eq(Catalog.Achievements.imperium.target, #Catalog.LocationList, "wszystkie lokalizacje")
end)

test("osiągnięcia: zdobycie, nagroda i brak powtórek", function()
	local profile = Schema.newProfile(0)
	eq(#Achievements.check(profile, 10), 0, "nowa firma nic nie ma")
	profile.stats.unitsBuilt = 1
	local money = profile.money
	local unlocked = Achievements.check(profile, 20)
	eq(#unlocked, 1)
	eq(unlocked[1].id, "pierwszy_lot")
	eq(profile.achievements.pierwszy_lot, 20)
	eq(profile.money, money + Catalog.Achievements.pierwszy_lot.rewardMoney)
	eq(profile.reputation, Catalog.Achievements.pierwszy_lot.rewardReputation)
	eq(#Achievements.check(profile, 30), 0, "nagroda tylko raz")
	eq(Achievements.unlockedCount(profile), 1)

	-- Kilka celów naraz (np. stary gracz po migracji).
	profile.stats.unitsBuilt = 150
	profile.stats.contractsCompleted = 5
	profile.factories.kowno = { lines = { Production.newLine() }, builtAt = 0 }
	profile.factories.rzeszow = { lines = { Production.newLine() }, builtAt = 0 }
	profile.factories.gdansk = { lines = { Production.newLine() }, builtAt = 0 }
	unlocked = Achievements.check(profile, 40)
	local ids = {}
	for _, achievement in unlocked do
		ids[achievement.id] = true
	end
	assert(ids.seria and ids.slowny and ids.ekspansja, "seria, słowny, ekspansja")
	assert(not ids.gigafabryka, "1000 maszyn jeszcze nie")

	profile.reputation = Config.REPUTATION_MAX - 1
	profile.stats.revenue = 1_000_000
	Achievements.check(profile, 50)
	assert(profile.reputation <= Config.REPUTATION_MAX, "reputacja nie przekracza maksimum")
end)

test("format", function()
	eq(Format.money(1234567), "1 234 567 zł")
	eq(Format.money(-500), "-500 zł")
	eq(Format.money(100), "100 zł")
	eq(Format.duration(125), "2:05")
	eq(Format.duration(3725), "1:02:05")
	eq(Format.rate(0.025), "2,5%")
	eq(Format.rate(0.012), "1,2%")
	eq(Format.rate(0.02), "2%")
end)

print(`Testy: {passed} OK, {failed} błędów`)
if failed > 0 then
	error("testy nie przeszły")
end
