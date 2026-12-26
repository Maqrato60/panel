--!strict
-- Czysta logika osiągnięć: postęp liczony z profilu i jednorazowe nagrody.
-- Gracz niczego nie wywołuje — serwer sprawdza cele sam.

local Catalog = require("../Catalog")
local Config = require("../Config")
local Types = require("../Types")

type Profile = Types.Profile
type Achievement = Types.Achievement

local Achievements = {}

local function count(map: { [string]: any }): number
	local n = 0
	for _, value in map do
		if value then
			n += 1
		end
	end
	return n
end

-- Bieżąca wartość licznika, do którego porównujemy cel.
function Achievements.progress(profile: Profile, achievement: Achievement): number
	local kind = achievement.kind
	local stats = profile.stats
	if kind == "units" then
		return stats.unitsBuilt
	elseif kind == "contracts" then
		return stats.contractsCompleted
	elseif kind == "factories" then
		return count(profile.factories)
	elseif kind == "tenders" then
		return stats.tendersWon
	elseif kind == "research" then
		return count(profile.research)
	elseif kind == "designs" then
		return #profile.designs
	elseif kind == "revenue" then
		return stats.revenue
	elseif kind == "reputation" then
		return profile.reputation
	elseif kind == "loansRepaid" then
		return stats.loansRepaid
	else
		return stats.eventsSeen
	end
end

function Achievements.isUnlocked(profile: Profile, achievement: Achievement): boolean
	return profile.achievements[achievement.id] ~= nil
end

-- Przyznaje wszystkie osiągnięcia, których cel został spełniony. Nagrody idą od razu
-- na konto (bez podatku). Zwraca listę nowo zdobytych.
function Achievements.check(profile: Profile, now: number): { Achievement }
	local unlocked: { Achievement } = {}
	for _, achievement in Catalog.AchievementList do
		if
			not Achievements.isUnlocked(profile, achievement)
			and Achievements.progress(profile, achievement) >= achievement.target
		then
			profile.achievements[achievement.id] = now
			profile.money += achievement.rewardMoney
			profile.reputation = math.clamp(
				profile.reputation + achievement.rewardReputation,
				0,
				Config.REPUTATION_MAX
			)
			table.insert(unlocked, achievement)
		end
	end
	return unlocked
end

function Achievements.unlockedCount(profile: Profile): number
	return count(profile.achievements)
end

return table.freeze(Achievements)
