--!strict
-- Czysta logika produkcji i magazynu. Bez dostępu do usług Robloxa, żeby dało się
-- ją testować poza silnikiem. Serwer jest jedynym miejscem, które jej używa do zmian stanu;
-- klient może z niej korzystać tylko do wyświetlania.

local Catalog = require("../Catalog")
local Config = require("../Config")
local Types = require("../Types")

type Line = Types.Line
type Model = Types.Model
type Location = Types.Location
type Profile = Types.Profile

local Production = {}

-- Czas budowy jednej sztuki w danej lokalizacji (pełne sekundy, min. 1).
function Production.buildSeconds(model: Model, location: Location): number
	return math.max(1, math.ceil(model.buildTime / location.speedMult))
end

-- Koszt materiałów dla zamówienia.
function Production.materialCost(model: Model, location: Location, quantity: number): number
	return math.ceil(model.materialCost * location.materialMult) * quantity
end

function Production.factoryCount(profile: Profile): number
	local count = 0
	for _ in profile.factories do
		count += 1
	end
	return count
end

function Production.warehouseCapacity(profile: Profile): number
	return Production.factoryCount(profile) * Config.WAREHOUSE_PER_FACTORY
end

function Production.warehouseUsed(profile: Profile): number
	local used = 0
	for modelId, count in profile.inventory do
		local model = Catalog.Models[modelId]
		if model then
			used += model.size * count
		end
	end
	return used
end

-- Przesuwa linię do chwili `now`. Zwraca liczbę ukończonych sztuk.
-- `freeSlots` to wolne miejsce w magazynie; sztuka, która się nie mieści,
-- wstrzymuje linię (blocked = true) do czasu zwolnienia miejsca.
function Production.advanceLine(
	line: Line,
	buildSeconds: number,
	size: number,
	now: number,
	freeSlots: number
): number
	if line.queued <= 0 or line.finishAt <= 0 then
		return 0
	end

	local produced = 0
	while line.queued > 0 and now >= line.finishAt do
		if freeSlots < size then
			line.blocked = true
			return produced
		end
		local wasBlocked = line.blocked == true
		line.blocked = nil
		produced += 1
		freeSlots -= size
		line.queued -= 1
		if line.queued > 0 then
			-- Po wstrzymaniu następna sztuka startuje od teraz, a nie od dawnego terminu.
			local startAt = if wasBlocked then now else line.finishAt
			line.finishAt = startAt + buildSeconds
		else
			line.finishAt = 0
			line.modelId = nil
		end
	end
	return produced
end

-- Postęp bieżącej sztuki w przedziale 0..1 (do wyświetlania).
function Production.progress(line: Line, buildSeconds: number, now: number): number
	if line.queued <= 0 or line.finishAt <= 0 then
		return 0
	end
	local remaining = line.finishAt - now
	return math.clamp(1 - remaining / buildSeconds, 0, 1)
end

function Production.newLine(): Line
	return { modelId = nil, queued = 0, finishAt = 0 }
end

return table.freeze(Production)
