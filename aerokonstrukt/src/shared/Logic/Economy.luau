--!strict
-- Czysta logika ekonomii: utrzymanie, ceny rynkowe, koszty rozbudowy, podatki.

local Catalog = require("../Catalog")
local Config = require("../Config")
local Events = require("./Events")
local Finance = require("./Finance")
local Research = require("./Research")
local Types = require("../Types")

type Profile = Types.Profile
type Model = Types.Model
type Spec = Types.Spec
type Location = Types.Location

local Economy = {}

-- Koszt utrzymania wszystkich fabryk za jeden „miesiąc” gry.
function Economy.upkeep(profile: Profile): number
	local total = 0
	for locationId, factory in profile.factories do
		local location = Catalog.Locations[locationId]
		if location then
			local perPeriod = Config.FACTORY_UPKEEP + Config.LINE_UPKEEP * #factory.lines
			total += math.ceil(perPeriod * location.laborMult)
		end
	end
	return total
end

-- Koszt kolejnej linii w fabryce, która ma już `currentLines` linii.
function Economy.lineCost(location: Location, currentLines: number): number
	return math.ceil(Config.LINE_COST_BASE * currentLines * location.laborMult)
end

-- Cena na wolnym rynku; wydarzenie rynkowe może ją podbić lub obniżyć.
function Economy.marketUnitPrice(profile: Profile, spec: Spec): number
	return math.floor(
		spec.basePrice * Config.MARKET_SELL_FACTOR * Events.priceMult(profile, spec.category)
	)
end

-- Stawka podatku liczona według siedziby firmy.
function Economy.taxRate(profile: Profile): number
	local hq = profile.hq and Catalog.Locations[profile.hq]
	return if hq then hq.taxRate else 0
end

-- Przychód netto po podatku (zaokrąglony w dół do pełnych jednostek).
function Economy.afterTax(profile: Profile, gross: number): number
	return math.floor(gross * (1 - Economy.taxRate(profile)))
end

function Economy.canSpend(profile: Profile, amount: number): boolean
	-- Na minusie (np. po opłaceniu utrzymania) nie można nic kupić ani zlecić.
	return amount >= 0 and profile.money >= amount
end

function Economy.ownsRegion(profile: Profile, region: string): boolean
	for locationId in profile.factories do
		local location = Catalog.Locations[locationId]
		if location and location.region == region then
			return true
		end
	end
	return false
end

-- Liczba kontraktów, które gracz może realizować jednocześnie.
function Economy.contractSlots(profile: Profile): number
	local bonus = math.floor(profile.reputation / Config.CONTRACT_SLOT_PER_REPUTATION)
		+ Research.bonuses(profile).contractSlots
	return math.min(Config.MAX_ACTIVE_CONTRACTS + bonus, Config.MAX_ACTIVE_CONTRACTS_CAP)
end

-- Szacunkowa wartość firmy do rankingu: gotówka + fabryki i linie − zadłużenie.
function Economy.companyValue(profile: Profile): number
	return profile.money + Finance.assets(profile) - Finance.debt(profile)
end

function Economy.isModelUnlocked(profile: Profile, model: Model): boolean
	return profile.reputation >= model.requiredReputation
end

return table.freeze(Economy)
