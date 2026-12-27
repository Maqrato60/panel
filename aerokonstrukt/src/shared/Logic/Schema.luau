--!strict
-- Schemat profilu gracza: wartości domyślne i migracje między wersjami.
-- Dane żyją dłużej niż kod — każda zmiana struktury dostaje nową wersję i migrację.

local Config = require("../Config")
local Types = require("../Types")

type Profile = Types.Profile

local Schema = {}

Schema.CURRENT_VERSION = 5

function Schema.newProfile(now: number): Profile
	return {
		version = Schema.CURRENT_VERSION,
		money = Config.STARTING_MONEY,
		reputation = 0,
		hq = nil,
		factories = {},
		inventory = {},
		offers = {},
		contracts = {},
		nextId = 1,
		nextOfferRefreshAt = 0,
		lastUpkeepAt = now,
		stats = {
			unitsBuilt = 0,
			revenue = 0,
			contractsCompleted = 0,
			contractsFailed = 0,
			tendersWon = 0,
			loansRepaid = 0,
			latePayments = 0,
			eventsSeen = 0,
		},
		createdAt = now,
		research = {},
		researching = nil,
		designs = {},
		rivals = {},
		tenders = {},
		nextTenderAt = 0,
		lastRivalTickAt = now,
		loans = {},
		event = nil,
		nextEventAt = 0,
		achievements = {},
	}
end

-- Migracje: MIGRATIONS[n] przenosi dane z wersji n do n + 1.
local MIGRATIONS: { [number]: (any) -> any } = {
	-- v1 -> v2: badania, własne projekty, konkurencja i przetargi.
	[1] = function(data)
		data.research = data.research or {}
		data.designs = data.designs or {}
		data.rivals = data.rivals or {}
		data.tenders = data.tenders or {}
		data.nextTenderAt = data.nextTenderAt or 0
		data.lastRivalTickAt = data.lastRivalTickAt or 0
		data.stats.tendersWon = data.stats.tendersWon or 0
		return data
	end,
	-- v2 -> v3: kredyty bankowe.
	[2] = function(data)
		data.loans = data.loans or {}
		data.stats.loansRepaid = data.stats.loansRepaid or 0
		data.stats.latePayments = data.stats.latePayments or 0
		return data
	end,
	-- v3 -> v4: wydarzenia rynkowe.
	[3] = function(data)
		data.nextEventAt = data.nextEventAt or 0
		data.stats.eventsSeen = data.stats.eventsSeen or 0
		return data
	end,
	-- v4 -> v5: osiągnięcia. Zdobywa się je przy pierwszym sprawdzeniu, więc
	-- starzy gracze od razu dostaną to, na co już zapracowali.
	[4] = function(data)
		data.achievements = data.achievements or {}
		return data
	end,
}

function Schema.migrate(data: any): Profile
	if typeof(data) ~= "table" or typeof(data.version) ~= "number" then
		error("profil bez wersji")
	end
	if data.version > Schema.CURRENT_VERSION then
		-- Nowszy serwer zapisał dane; ten (starszy) nie może ich bezpiecznie nadpisać.
		error(`profil w wersji {data.version} jest nowszy niż {Schema.CURRENT_VERSION}`)
	end
	while data.version < Schema.CURRENT_VERSION do
		local step = MIGRATIONS[data.version]
		if not step then
			error(`brak migracji z wersji {data.version}`)
		end
		data = step(data)
		data.version += 1
	end
	return data :: Profile
end

-- Głęboka kopia danych JSON (bez metatabel i cykli).
function Schema.deepCopy<T>(value: T): T
	if typeof(value) ~= "table" then
		return value
	end
	local copy = {}
	for key, item in value :: any do
		copy[key] = Schema.deepCopy(item)
	end
	return copy :: any
end

return table.freeze(Schema)
