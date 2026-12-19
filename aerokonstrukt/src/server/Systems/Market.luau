--!strict
-- Wydarzenia rynkowe: co kilka minut gry losuje wydarzenie, które na chwilę zmienia
-- ceny, koszt materiałów albo tempo produkcji. Gracz nie ma tu żadnych akcji.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Events = require(ReplicatedStorage.Shared.Logic.Events)
local Types = require(ReplicatedStorage.Shared.Types)

local PlayerData = require(script.Parent.PlayerData)
local StateSync = require(script.Parent.StateSync)

type Rng = Types.Rng

local Market = {}

local random = Random.new()
local rng: Rng = {
	nextInteger = function(min: number, max: number): number
		return random:NextInteger(min, max)
	end,
	nextNumber = function(min: number, max: number): number
		return random:NextNumber(min, max)
	end,
}

function Market.init()
	PlayerData.onLoaded(function(_player, profile)
		Events.onLoad(profile, os.time())
	end)
end

function Market.start()
	while true do
		task.wait(Config.TICK_SECONDS)
		local now = os.time()
		for player, profile in PlayerData.loadedPlayers() do
			local result, event = Events.tick(profile, now, rng)
			if result == "started" and event then
				StateSync.notify(
					player,
					`Wydarzenie: {event.name}! {event.description}`,
					Events.isGood(event)
				)
				StateSync.markDirty(player)
			elseif result == "ended" and event then
				StateSync.notify(player, `Koniec wydarzenia: {event.name}.`, true)
				StateSync.markDirty(player)
			elseif result == "ended" then
				StateSync.markDirty(player)
			end
		end
	end
end

return Market
