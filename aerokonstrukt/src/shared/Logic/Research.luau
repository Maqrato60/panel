--!strict
-- Czysta logika badań: dostępność technologii i suma bonusów z ukończonych badań.

local Catalog = require("../Catalog")
local Events = require("./Events")
local Types = require("../Types")

type Profile = Types.Profile
type Tech = Types.Tech
type Bonuses = Types.Bonuses

local Research = {}

-- Suma bonusów z badań oraz bieżącego wydarzenia rynkowego (może być ujemne).
function Research.bonuses(profile: Profile): Bonuses
	local result: Bonuses =
		{ speed = 0, material = 0, warehouse = 0, contractSlots = 0, designs = false }
	for techId, done in profile.research do
		local tech = Catalog.Techs[techId]
		if done and tech then
			local effect = tech.effect
			result.speed += effect.speed or 0
			result.material += effect.material or 0
			result.warehouse += effect.warehouse or 0
			result.contractSlots += effect.contractSlots or 0
			if effect.designs then
				result.designs = true
			end
		end
	end
	result.speed += Events.speed(profile)
	result.material += Events.material(profile)
	return result
end

function Research.isDone(profile: Profile, techId: string): boolean
	return profile.research[techId] == true
end

-- Zwraca nil, gdy technologię można badać, albo powód blokady.
function Research.blocker(profile: Profile, tech: Tech): string?
	if Research.isDone(profile, tech.id) then
		return "Już zbadane."
	end
	if profile.reputation < tech.requiredReputation then
		return `Wymaga {tech.requiredReputation} reputacji.`
	end
	for _, requiredId in tech.requires do
		if not Research.isDone(profile, requiredId) then
			local required = Catalog.Techs[requiredId]
			return `Najpierw: {required and required.name or requiredId}.`
		end
	end
	return nil
end

-- Kończy badanie, jeśli minął jego czas. Zwraca id ukończonej technologii.
function Research.advance(profile: Profile, now: number): string?
	local current = profile.researching
	if current and now >= current.finishAt then
		profile.research[current.techId] = true
		profile.researching = nil
		return current.techId
	end
	return nil
end

return table.freeze(Research)
