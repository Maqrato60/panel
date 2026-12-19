--!strict
-- Tablica kontraktów: oferty od klientów, podpisywanie, dostawy i rozliczanie terminów.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Catalog = require(ReplicatedStorage.Shared.Catalog)
local Config = require(ReplicatedStorage.Shared.Config)
local Contracts = require(ReplicatedStorage.Shared.Logic.Contracts)
local Economy = require(ReplicatedStorage.Shared.Logic.Economy)
local Events = require(ReplicatedStorage.Shared.Logic.Events)
local Format = require(ReplicatedStorage.Shared.Format)
local Products = require(ReplicatedStorage.Shared.Logic.Products)
local Types = require(ReplicatedStorage.Shared.Types)
local Validate = require(ReplicatedStorage.Shared.Logic.Validate)

local Company = require(script.Parent.Company)
local Net = require(script.Parent.Net)
local PlayerData = require(script.Parent.PlayerData)
local StateSync = require(script.Parent.StateSync)

type Profile = Types.Profile
type ActionResult = Types.ActionResult
type Rng = Types.Rng

local ContractBoard = {}

local random = Random.new()
local rng: Rng = {
	nextInteger = function(min: number, max: number): number
		return random:NextInteger(min, max)
	end,
	nextNumber = function(min: number, max: number): number
		return random:NextNumber(min, max)
	end,
}

local function fail(message: string): ActionResult
	return Net.result(false, message)
end

local function done(player: Player, message: string): ActionResult
	StateSync.markDirty(player)
	return Net.result(true, message)
end

local function nextId(profile: Profile): string
	local id = `k{profile.nextId}`
	profile.nextId += 1
	return id
end

-- Usuwa wygasłe oferty i uzupełnia tablicę. Zwraca true, jeśli coś się zmieniło.
function ContractBoard.refreshOffers(profile: Profile, now: number): boolean
	local changed = false
	for index = #profile.offers, 1, -1 do
		if profile.offers[index].expiresAt <= now then
			table.remove(profile.offers, index)
			changed = true
		end
	end
	if profile.hq == nil then
		return changed -- bez fabryki nikt nie składa zamówień
	end
	if now >= profile.nextOfferRefreshAt or #profile.offers == 0 then
		profile.nextOfferRefreshAt = now + Config.OFFER_REFRESH_SECONDS
		while #profile.offers < Config.MAX_OFFERS do
			local offer = Contracts.generateOffer(rng, profile.reputation, now, nextId(profile))
			if not offer then
				break
			end
			local model = Catalog.Models[offer.modelId]
			if model then
				Contracts.scalePrice(offer, Events.priceMult(profile, model.category))
			end
			table.insert(profile.offers, offer)
			changed = true
		end
	end
	return changed
end

-- Rozlicza kontrakty po terminie: kara i utrata reputacji.
function ContractBoard.checkDeadlines(player: Player, profile: Profile, now: number): boolean
	local changed = false
	for index = #profile.contracts, 1, -1 do
		local contract = profile.contracts[index]
		if contract.deadline > 0 and now > contract.deadline then
			table.remove(profile.contracts, index)
			profile.money -= contract.penalty
			profile.reputation = Contracts.clampReputation(profile.reputation - contract.reputation)
			profile.stats.contractsFailed += 1
			changed = true
			local customer = Catalog.Customers[contract.customerId]
			StateSync.notify(
				player,
				`Termin minął: {customer and customer.name or "klient"}. Kara {Format.money(
					contract.penalty
				)}.`
			)
		end
	end
	return changed
end

-- Dodaje kontrakt wygrany w przetargu (bez sprawdzania limitu — sprawdzono przy licytacji).
function ContractBoard.awardContract(
	profile: Profile,
	contract: Types.Contract,
	now: number
): number
	contract.deadline = now + contract.duration
	table.insert(profile.contracts, contract)
	return Company.addRevenue(profile, contract.advance)
end

local function sign(player: Player, rawOfferId: unknown): ActionResult
	local offerId = Validate.id(rawOfferId)
	if not offerId then
		return fail("Nieprawidłowa oferta.")
	end
	local profile = PlayerData.get(player)
	if not profile then
		return fail("Dane jeszcze się wczytują.")
	end
	local index = Contracts.findIndex(profile.offers, offerId)
	if not index then
		return fail("Ta oferta jest już nieaktualna.")
	end
	local offer = profile.offers[index]
	local now = os.time()
	if offer.expiresAt <= now then
		return fail("Ta oferta właśnie wygasła.")
	end
	if #profile.contracts >= Economy.contractSlots(profile) then
		return fail(
			"Realizujesz już maksymalną liczbę kontraktów. Zdobądź reputację, by brać więcej."
		)
	end

	table.remove(profile.offers, index)
	offer.deadline = now + offer.duration
	table.insert(profile.contracts, offer)
	local net = Company.addRevenue(profile, offer.advance)
	local model = Catalog.Models[offer.modelId]
	return done(
		player,
		`Podpisano: {offer.quantity} × {model and model.name or offer.modelId}. Zaliczka {Format.money(
			net
		)}.`
	)
end

local function deliver(player: Player, rawContractId: unknown, rawProductId: unknown): ActionResult
	local contractId = Validate.id(rawContractId)
	local productId = Validate.id(rawProductId)
	if not contractId or not productId then
		return fail("Nieprawidłowy kontrakt.")
	end
	local profile = PlayerData.get(player)
	if not profile then
		return fail("Dane jeszcze się wczytują.")
	end
	local index = Contracts.findIndex(profile.contracts, contractId)
	if not index then
		return fail("Nie ma takiego kontraktu.")
	end
	local contract = profile.contracts[index]
	if os.time() > contract.deadline then
		return fail("Termin tego kontraktu minął.")
	end
	local spec = Products.spec(profile, productId)
	if not spec or not Contracts.accepts(contract, spec) then
		return fail("Ten produkt nie pasuje do kontraktu.")
	end
	local remaining = contract.quantity - contract.delivered
	local available = profile.inventory[spec.id] or 0
	local amount = math.min(remaining, available)
	if amount <= 0 then
		return fail("Brak gotowych sztuk w magazynie.")
	end

	Company.removeInventory(profile, spec.id, amount)
	contract.delivered += amount
	local net = Company.addRevenue(profile, Contracts.unitPayout(profile, contract, spec) * amount)

	if contract.delivered >= contract.quantity then
		table.remove(profile.contracts, index)
		profile.reputation = Contracts.clampReputation(profile.reputation + contract.reputation)
		profile.stats.contractsCompleted += 1
		return done(
			player,
			`Kontrakt wykonany! +{Format.money(net)}, +{contract.reputation} reputacji.`
		)
	end
	return done(player, `Dostarczono {amount} × {spec.name} (+{Format.money(net)}).`)
end

function ContractBoard.init()
	Net.action("SignContract", 2, 4, sign)
	Net.action("DeliverContract", 3, 6, deliver)

	PlayerData.onLoaded(function(player, profile)
		local now = os.time()
		-- Terminy biegną także offline — rozlicz je po powrocie.
		ContractBoard.checkDeadlines(player, profile, now)
		ContractBoard.refreshOffers(profile, now)
		StateSync.markDirty(player)
	end)
end

function ContractBoard.start()
	while true do
		task.wait(Config.TICK_SECONDS)
		local now = os.time()
		for player, profile in PlayerData.loadedPlayers() do
			local a = ContractBoard.checkDeadlines(player, profile, now)
			local b = ContractBoard.refreshOffers(profile, now)
			if a or b then
				StateSync.markDirty(player)
			end
		end
	end
end

return ContractBoard
