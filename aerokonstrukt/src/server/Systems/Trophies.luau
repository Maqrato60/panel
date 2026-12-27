--!strict
-- Osiągnięcia: serwer co chwilę sprawdza cele graczy i wypłaca nagrody.
-- Brak remote'ów — klient tylko wyświetla stan z migawki.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Achievements = require(ReplicatedStorage.Shared.Logic.Achievements)
local Format = require(ReplicatedStorage.Shared.Format)
local Types = require(ReplicatedStorage.Shared.Types)

local PlayerData = require(script.Parent.PlayerData)
local StateSync = require(script.Parent.StateSync)

type Profile = Types.Profile

local Trophies = {}

local CHECK_SECONDS = 2

local function check(player: Player, profile: Profile)
	local unlocked = Achievements.check(profile, os.time())
	if #unlocked == 0 then
		return
	end
	for _, achievement in unlocked do
		local reward = Format.money(achievement.rewardMoney)
		local reputation = if achievement.rewardReputation > 0
			then ` i ★ {achievement.rewardReputation}`
			else ""
		StateSync.notify(
			player,
			`🏆 Osiągnięcie: {achievement.name}! Nagroda {reward}{reputation}.`,
			true
		)
	end
	StateSync.markDirty(player)
end

function Trophies.start()
	while true do
		task.wait(CHECK_SECONDS)
		for player, profile in PlayerData.loadedPlayers() do
			check(player, profile)
		end
	end
end

return Trophies
