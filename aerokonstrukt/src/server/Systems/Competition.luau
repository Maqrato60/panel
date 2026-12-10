--!strict
-- Konkurencja: rywale AI przejmują oferty, rosną i licytują w przetargach.
-- Przetarg: gracz składa ofertę ceny jednostkowej, po zamknięciu wygrywa najlepszy wynik
-- (cena, reputacja, jakość). Wszystko liczy serwer.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Catalog = require(ReplicatedStorage.Shared.Catalog)
local Config = require(ReplicatedStorage.Shared.Config)
local Contracts = require(ReplicatedStorage.Shared.Logic.Contracts)
local Economy = require(ReplicatedStorage.Shared.Logic.Economy)
local Format = require(ReplicatedStorage.Shared.Format)
local Products = require(ReplicatedStorage.Shared.Logic.Products)
local Tenders = require(ReplicatedStorage.Shared.Logic.Tenders)
local Types = require(ReplicatedStorage.Shared.Types)
local Validate = require(ReplicatedStorage.Shared.Logic.Validate)

local ContractBoard = require(script.Parent.ContractBoard)
local Net = require(script.Parent.Net)
local PlayerData = require(script.Parent.PlayerData)
local StateSync = require(script.Parent.StateSync)

type Profile = Types.Profile
type Tender = Types.Tender
type ActionResult = Types.ActionResult
type Rng = Types.Rng

local Competition = {}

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

local function ensureRivals(profile: Profile)
	if next(profile.rivals) == nil then
		profile.rivals = Tenders.initialRivals(rng)
	end
	-- Nowy rywal dodany w aktualizacji gry dostaje stan startowy.
	for _, rival in Catalog.RivalList do
		if not profile.rivals[rival.id] then
			profile.rivals[rival.id] = { reputation = 60, value = 500_000, tendersWon = 0 }
		end
	end
end

-- Najlepsza jakość, jaką gracz może zaoferować dla danego modelu bazowego.
local function bestQuality(profile: Profile, modelId: string): number
	local best = 0
	for _, design in profile.designs do
		if design.baseModelId == modelId then
			local spec = Products.designSpec(design)
			if spec and spec.quality > best then
				best = spec.quality
			end
		end
	end
	return best
end

local function closeTender(player: Player, profile: Profile, tender: Tender, now: number)
	local model = Catalog.Models[tender.modelId]
	local customer = Catalog.Customers[tender.customerId]
	if not model or not customer then
		return
	end
	local bids = Tenders.rivalBids(rng, profile, tender)
	local playerBid = tender.bid
	local slotsFree = #profile.contracts < Economy.contractSlots(profile)
	if playerBid and slotsFree then
		local quality = bestQuality(profile, model.id)
		table.insert(bids, {
			bidder = "player",
			unitPrice = playerBid,
			reputation = profile.reputation,
			quality = quality,
			score = Tenders.score(playerBid, model.basePrice, profile.reputation, quality),
		})
	end
	local winner = Tenders.winner(bids)
	if not winner then
		if playerBid then
			StateSync.notify(player, `Przetarg {customer.name} zamknięty bez rozstrzygnięcia.`)
		end
		return
	end

	if winner.bidder == "player" then
		local total = winner.unitPrice * tender.quantity
		local contract: Types.Contract = {
			id = tender.id,
			customerId = tender.customerId,
			modelId = tender.modelId,
			quantity = tender.quantity,
			delivered = 0,
			unitPrice = winner.unitPrice,
			advance = math.floor(total * Config.ADVANCE_SHARE),
			penalty = math.floor(total * Config.PENALTY_SHARE),
			reputation = math.clamp(math.floor(math.sqrt(total) / 20), 2, 120),
			duration = tender.duration,
			deadline = 0,
			expiresAt = now,
		}
		local net = ContractBoard.awardContract(profile, contract, now)
		profile.stats.tendersWon += 1
		StateSync.notify(
			player,
			`Wygrałeś przetarg {customer.name}: {tender.quantity} × {model.name}! Zaliczka {Format.money(
				net
			)}.`,
			true
		)
	else
		local rival = Catalog.Rivals[winner.bidder]
		local state = profile.rivals[winner.bidder]
		if state then
			state.tendersWon += 1
			state.reputation = Contracts.clampReputation(state.reputation + 8)
			state.value += math.floor(winner.unitPrice * tender.quantity * 0.15)
		end
		if playerBid and rival then
			local reason = if slotsFree then "" else " (nie miałeś wolnego miejsca na kontrakt)"
			StateSync.notify(
				player,
				`Przetarg {customer.name} wygrała {rival.name} ({Format.money(winner.unitPrice)}/szt.){reason}.`
			)
		end
	end
end

-- Jeden krok konkurencji. Zwraca true, gdy zmienił się stan gracza.
function Competition.tick(player: Player, profile: Profile, now: number): boolean
	if profile.hq == nil then
		return false
	end
	ensureRivals(profile)
	local changed = false

	-- Zamknij przetargi po terminie.
	for index = #profile.tenders, 1, -1 do
		local tender = profile.tenders[index]
		if now >= tender.closesAt then
			table.remove(profile.tenders, index)
			closeTender(player, profile, tender, now)
			changed = true
		end
	end

	-- Ogłoś nowy przetarg.
	if now >= profile.nextTenderAt and #profile.tenders < Config.MAX_OPEN_TENDERS then
		local tender = Tenders.generate(rng, profile, now, `p{profile.nextId}`)
		profile.nextTenderAt = now + Config.TENDER_INTERVAL
		if tender then
			profile.nextId += 1
			table.insert(profile.tenders, tender)
			StateSync.notify(
				player,
				"Ogłoszono nowy przetarg! Zajrzyj do zakładki Przetargi.",
				true
			)
			changed = true
		end
	end

	-- Rywale działają co RIVAL_TICK_SECONDS: rosną i podbierają oferty.
	if now - profile.lastRivalTickAt >= Config.RIVAL_TICK_SECONDS then
		profile.lastRivalTickAt = now
		Tenders.growRivals(rng, profile)
		for index = #profile.offers, 1, -1 do
			if rng.nextNumber(0, 1) < Config.RIVAL_SNIPE_CHANCE then
				local offer = table.remove(profile.offers, index)
				local rival = Catalog.RivalList[rng.nextInteger(1, #Catalog.RivalList)]
				local customer = offer and Catalog.Customers[offer.customerId]
				if customer then
					StateSync.notify(player, `{rival.name} przejęła ofertę od {customer.name}.`)
				end
			end
		end
		changed = true
	end
	return changed
end

local function placeBid(player: Player, rawTenderId: unknown, rawUnitPrice: unknown): ActionResult
	local tenderId = Validate.id(rawTenderId)
	if not tenderId then
		return fail("Nieprawidłowy przetarg.")
	end
	local profile = PlayerData.get(player)
	if not profile then
		return fail("Dane jeszcze się wczytują.")
	end
	local tender: Tender? = nil
	for _, candidate in profile.tenders do
		if candidate.id == tenderId then
			tender = candidate
		end
	end
	if not tender then
		return fail("Ten przetarg jest już zamknięty.")
	end
	local model = Catalog.Models[tender.modelId]
	if not model then
		return fail("Nieznany model.")
	end
	local unitPrice = Validate.int(rawUnitPrice, Tenders.minBid(model), tender.maxUnitPrice)
	if not unitPrice then
		return fail(
			`Oferta musi mieścić się w {Format.money(Tenders.minBid(model))} – {Format.money(
				tender.maxUnitPrice
			)} za sztukę.`
		)
	end
	if os.time() >= tender.closesAt then
		return fail("Ten przetarg właśnie się zamyka.")
	end
	tender.bid = unitPrice
	local warning = if #profile.contracts >= Economy.contractSlots(profile)
		then " Uwaga: zwolnij miejsce na kontrakt przed zamknięciem przetargu."
		else ""
	return done(player, `Złożono ofertę: {Format.money(unitPrice)} za sztukę.{warning}`)
end

function Competition.init()
	Net.action("PlaceBid", 3, 6, placeBid)
	PlayerData.onLoaded(function(player, profile)
		if profile.hq ~= nil then
			ensureRivals(profile)
			StateSync.markDirty(player)
		end
		-- Przetargi zamknięte podczas nieobecności rozstrzyga pierwszy tick.
		profile.lastRivalTickAt = os.time()
	end)
end

function Competition.start()
	while true do
		task.wait(Config.TICK_SECONDS)
		local now = os.time()
		for player, profile in PlayerData.loadedPlayers() do
			if Competition.tick(player, profile, now) then
				StateSync.markDirty(player)
			end
		end
	end
end

return Competition
