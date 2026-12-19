--!strict
-- Czysta logika produkcji i magazynu. Bez dostępu do usług Robloxa, żeby dało się
-- ją testować poza silnikiem. Serwer jest jedynym miejscem, które jej używa do zmian stanu;
-- klient może z niej korzystać tylko do wyświetlania.

local Config = require("../Config")
local Products = require("./Products")
local Research = require("./Research")
local Types = require("../Types")

type Line = Types.Line
type Spec = Types.Spec
type Location = Types.Location
type Profile = Types.Profile
type Bonuses = Types.Bonuses

local Production = {}

-- Czas budowy jednej sztuki w danej lokalizacji (pełne sekundy, min. 1).
function Production.buildSeconds(spec: Spec, location: Location, bonuses: Bonuses): number
	local speed = math.max(0.3, 1 + bonuses.speed)
	return math.max(1, math.ceil(spec.buildTime / (location.speedMult * speed)))
end

-- Koszt materiałów dla zamówienia.
function Production.materialCost(
	spec: Spec,
	location: Location,
	quantity: number,
	bonuses: Bonuses
): number
	-- Ujemny bonus (np. niedobór surowców) podnosi koszt, maks. o połowę.
	local discount = math.clamp(1 - bonuses.material, 0.5, 1.5)
	return math.ceil(spec.materialCost * location.materialMult * discount) * quantity
end

function Production.factoryCount(profile: Profile): number
	local count = 0
	for _ in profile.factories do
		count += 1
	end
	return count
end

function Production.warehouseCapacity(profile: Profile): number
	local perFactory = Config.WAREHOUSE_PER_FACTORY + Research.bonuses(profile).warehouse
	return Production.factoryCount(profile) * perFactory
end

function Production.warehouseUsed(profile: Profile): number
	local used = 0
	for productId, count in profile.inventory do
		local spec = Products.spec(profile, productId)
		-- Nieznany produkt (np. usunięty projekt) zajmuje 1 miejsce na sztukę.
		used += (if spec then spec.size else 1) * count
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
