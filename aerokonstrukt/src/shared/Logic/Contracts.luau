--!strict
-- Czysta logika kontraktów: generowanie ofert, rozliczanie dostaw i terminów.

local Catalog = require("../Catalog")
local Config = require("../Config")
local Economy = require("./Economy")
local Types = require("../Types")

type Contract = Types.Contract
type Customer = Types.Customer
type Model = Types.Model
type Profile = Types.Profile
type Rng = Types.Rng

local Contracts = {}

-- Klienci, którzy przy danej reputacji mają co zamówić, z listą dostępnych modeli.
local function eligibleCustomers(reputation: number): { { customer: Customer, models: { Model } } }
	local result = {}
	for _, customer in Catalog.CustomerList do
		if reputation >= customer.minReputation then
			local models = {}
			for _, modelId in customer.interests do
				local model = Catalog.Models[modelId]
				if model and reputation >= model.requiredReputation then
					table.insert(models, model)
				end
			end
			if #models > 0 then
				table.insert(result, { customer = customer, models = models })
			end
		end
	end
	return result
end

-- Tworzy jedną ofertę kontraktu. Zwraca nil, jeśli nikt nie ma czego zamówić.
function Contracts.generateOffer(rng: Rng, reputation: number, now: number, id: string): Contract?
	local pool = eligibleCustomers(reputation)
	if #pool == 0 then
		return nil
	end
	local pick = pool[rng.nextInteger(1, #pool)]
	local model = pick.models[rng.nextInteger(1, #pick.models)]

	-- Ilość: tyle, ile jedna linia zrobi w ok. 10 minut, z rozrzutem.
	local maxQuantity = math.max(1, math.floor(600 / model.buildTime))
	local minQuantity = math.max(1, math.floor(maxQuantity / 3))
	local quantity = rng.nextInteger(minQuantity, maxQuantity)

	local unitPrice = math.floor(model.basePrice * rng.nextNumber(1.15, 1.45))
	local total = unitPrice * quantity
	local slack = rng.nextNumber(1.6, 2.6)
	local duration = math.ceil(quantity * model.buildTime * slack) + 120
	local reputationReward = math.clamp(math.floor(math.sqrt(total) / 25), 1, 80)

	return {
		id = id,
		customerId = pick.customer.id,
		modelId = model.id,
		quantity = quantity,
		delivered = 0,
		unitPrice = unitPrice,
		advance = math.floor(total * Config.ADVANCE_SHARE),
		penalty = math.floor(total * Config.PENALTY_SHARE),
		reputation = reputationReward,
		duration = duration,
		deadline = 0,
		expiresAt = now + Config.OFFER_REFRESH_SECONDS,
	}
end

-- Kwota za jedną dostarczoną sztukę (z premią regionalną, przed podatkiem).
-- Zaliczka jest odliczana proporcjonalnie, żeby suma wypłat = wartość kontraktu.
function Contracts.unitPayout(profile: Profile, contract: Contract): number
	local customer = Catalog.Customers[contract.customerId]
	local price = contract.unitPrice
	if customer and Economy.ownsRegion(profile, customer.region) then
		price = math.floor(price * (1 + Config.REGION_BONUS))
	end
	local advancePerUnit = contract.advance / contract.quantity
	return math.max(0, math.floor(price - advancePerUnit))
end

function Contracts.findIndex(list: { Contract }, id: string): number?
	for index, contract in list do
		if contract.id == id then
			return index
		end
	end
	return nil
end

function Contracts.clampReputation(value: number): number
	return math.clamp(value, 0, Config.REPUTATION_MAX)
end

return table.freeze(Contracts)
