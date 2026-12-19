--!strict
-- Czysta logika wydarzeń rynkowych: losowanie, czas trwania i wpływ na ceny,
-- koszt materiałów i tempo produkcji. Naraz trwa najwyżej jedno wydarzenie.

local Catalog = require("../Catalog")
local Config = require("../Config")
local Types = require("../Types")

type Profile = Types.Profile
type MarketEvent = Types.MarketEvent
type Category = Types.Category
type Rng = Types.Rng

local Events = {}

-- Bieżące wydarzenie. Serwer czyści je zaraz po końcu, więc nie sprawdzamy czasu
-- (dzięki temu klient i serwer liczą ceny tak samo).
function Events.current(profile: Profile): MarketEvent?
	local active = profile.event
	return if active then Catalog.Events[active.id] else nil
end

-- Mnożnik ceny (kontrakty i wolny rynek) dla kategorii.
function Events.priceMult(profile: Profile, category: Category): number
	local event = Events.current(profile)
	if not event then
		return 1
	end
	local effect = event.effect
	if effect.price == nil or (effect.category ~= nil and effect.category ~= category) then
		return 1
	end
	return effect.price
end

function Events.speed(profile: Profile): number
	local event = Events.current(profile)
	return if event then event.effect.speed or 0 else 0
end

function Events.material(profile: Profile): number
	local event = Events.current(profile)
	return if event then event.effect.material or 0 else 0
end

-- Czy wydarzenie pomaga graczowi (do koloru powiadomienia).
function Events.isGood(event: MarketEvent): boolean
	local effect = event.effect
	return (effect.price or 1) > 1 or (effect.material or 0) > 0 or (effect.speed or 0) > 0
end

-- Losuje wydarzenie według wag; nie powtarza poprzedniego, jeśli jest wybór.
function Events.pick(rng: Rng, previousId: string?): MarketEvent
	local pool: { MarketEvent } = {}
	local total = 0
	for _, event in Catalog.EventList do
		if event.id ~= previousId or #Catalog.EventList == 1 then
			table.insert(pool, event)
			total += event.weight
		end
	end
	local roll = rng.nextNumber(0, total)
	for _, event in pool do
		roll -= event.weight
		if roll <= 0 then
			return event
		end
	end
	return pool[#pool]
end

-- Po wczytaniu profilu: wydarzenia biegną tylko w trakcie gry, więc stare
-- wydarzenie znika po cichu, a następne pojawi się dopiero po chwili.
function Events.onLoad(profile: Profile, now: number)
	if profile.event and profile.event.endsAt <= now then
		profile.lastEventId = profile.event.id
		profile.event = nil
	end
	if profile.event == nil then
		profile.nextEventAt = now + Config.EVENT_FIRST_DELAY
	end
end

export type TickResult = "started" | "ended" | "none"

-- Przesuwa wydarzenia do chwili `now`. Zwraca, co się stało, i dotyczące tego wydarzenie.
function Events.tick(profile: Profile, now: number, rng: Rng): (TickResult, MarketEvent?)
	if profile.hq == nil then
		return "none", nil
	end
	local active = profile.event
	if active then
		if now < active.endsAt then
			return "none", nil
		end
		local ended = Catalog.Events[active.id]
		profile.event = nil
		profile.lastEventId = active.id
		profile.nextEventAt = now + rng.nextInteger(Config.EVENT_GAP_MIN, Config.EVENT_GAP_MAX)
		return "ended", ended
	end
	if profile.nextEventAt <= 0 then
		-- Pierwsze wydarzenie dopiero po chwili gry (np. po wczytaniu starego profilu).
		profile.nextEventAt = now + Config.EVENT_FIRST_DELAY
		return "none", nil
	end
	if now < profile.nextEventAt then
		return "none", nil
	end
	local event = Events.pick(rng, profile.lastEventId)
	profile.event = { id = event.id, endsAt = now + event.duration }
	profile.stats.eventsSeen += 1
	return "started", event
end

return table.freeze(Events)
