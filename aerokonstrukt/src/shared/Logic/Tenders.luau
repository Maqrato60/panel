--!strict
-- Czysta logika konkurencji: przetargi, oferty rywali, ocena ofert i rozwój rywali.

local Catalog = require("../Catalog")
local Config = require("../Config")
local Types = require("../Types")

type Profile = Types.Profile
type Tender = Types.Tender
type Rng = Types.Rng
type RivalState = Types.RivalState
type Model = Types.Model

local Tenders = {}

export type Bid = {
	bidder: string, -- "player" albo id rywala
	unitPrice: number,
	reputation: number,
	quality: number,
	score: number,
}

-- Ocena oferty: niższa = lepsza. Liczy się cena względem bazowej, reputacja i jakość.
function Tenders.score(
	unitPrice: number,
	basePrice: number,
	reputation: number,
	quality: number
): number
	return unitPrice / basePrice - (reputation / Config.REPUTATION_MAX) * 0.25 - quality / 100 * 0.5
end

function Tenders.minBid(model: Model): number
	return math.ceil(model.basePrice * Config.TENDER_MIN_BID_SHARE)
end

function Tenders.initialRivals(rng: Rng): { [string]: RivalState }
	local result: { [string]: RivalState } = {}
	for _, rival in Catalog.RivalList do
		result[rival.id] = {
			reputation = rng.nextInteger(40, 160),
			value = rng.nextInteger(400_000, 900_000),
			tendersWon = 0,
		}
	end
	return result
end

-- Nowy przetarg: duże zamówienie na model, który gracz już może produkować.
function Tenders.generate(rng: Rng, profile: Profile, now: number, id: string): Tender?
	local pool = {}
	for _, customer in Catalog.CustomerList do
		if profile.reputation >= customer.minReputation then
			for _, modelId in customer.interests do
				local model = Catalog.Models[modelId]
				if model and profile.reputation >= model.requiredReputation then
					table.insert(pool, { customer = customer, model = model })
				end
			end
		end
	end
	if #pool == 0 then
		return nil
	end
	local pick = pool[rng.nextInteger(1, #pool)]
	local model = pick.model
	local base = math.max(2, math.floor(1200 / model.buildTime))
	local quantity = rng.nextInteger(base, base * 2)
	return {
		id = id,
		customerId = pick.customer.id,
		modelId = model.id,
		quantity = quantity,
		maxUnitPrice = math.floor(model.basePrice * Config.TENDER_MAX_PRICE_SHARE),
		duration = math.ceil(quantity * model.buildTime * rng.nextNumber(1.3, 2.0)) + 180,
		closesAt = now + Config.TENDER_OPEN_SECONDS,
		bid = nil,
	}
end

-- Oferty rywali w przetargu. Specjaliści od danej kategorii licytują częściej i taniej.
function Tenders.rivalBids(rng: Rng, profile: Profile, tender: Tender): { Bid }
	local model = Catalog.Models[tender.modelId]
	local bids: { Bid } = {}
	if not model then
		return bids
	end
	for _, rival in Catalog.RivalList do
		local state = profile.rivals[rival.id]
		if state then
			local specialist = table.find(rival.specialty, model.category) ~= nil
			local joins = specialist or rng.nextNumber(0, 1) < 0.35
			if joins then
				local discount = rival.strength * (if specialist then 0.25 else 0.1)
				local unitPrice =
					math.floor(model.basePrice * rng.nextNumber(1.05, 1.5) * (1 - discount))
				unitPrice = math.clamp(unitPrice, Tenders.minBid(model), tender.maxUnitPrice)
				local quality = if specialist then rng.nextInteger(0, 12) else rng.nextInteger(0, 5)
				table.insert(bids, {
					bidder = rival.id,
					unitPrice = unitPrice,
					reputation = state.reputation,
					quality = quality,
					score = Tenders.score(unitPrice, model.basePrice, state.reputation, quality),
				})
			end
		end
	end
	return bids
end

-- Najlepsza oferta (najniższy wynik) albo nil, gdy nikt nie licytował.
function Tenders.winner(bids: { Bid }): Bid?
	local best: Bid? = nil
	for _, bid in bids do
		if not best or bid.score < best.score then
			best = bid
		end
	end
	return best
end

-- Rywale rosną z czasem: wartość firmy i reputacja.
function Tenders.growRivals(rng: Rng, profile: Profile)
	for _, rival in Catalog.RivalList do
		local state = profile.rivals[rival.id]
		if state then
			state.value =
				math.floor(state.value * (1 + rng.nextNumber(0.002, 0.012)) + state.reputation * 40)
			if rng.nextNumber(0, 1) < 0.3 then
				state.reputation =
					math.clamp(state.reputation + rng.nextInteger(0, 3), 0, Config.REPUTATION_MAX)
			end
		end
	end
end

return table.freeze(Tenders)
