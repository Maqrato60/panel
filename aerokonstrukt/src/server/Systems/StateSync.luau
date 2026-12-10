--!strict
-- Wysyła klientowi migawkę jego stanu. Zmiany w ciągu jednej klatki są łączone
-- w jedną wiadomość (markDirty + task.defer), żeby nie zalewać sieci.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Net = require(script.Parent.Net)
local PlayerData = require(script.Parent.PlayerData)
local Types = require(ReplicatedStorage.Shared.Types)

type Snapshot = Types.Snapshot

local StateSync = {}

local stateChanged: RemoteEvent
local notifyEvent: RemoteEvent
local dirtyListeners: { (Player) -> () } = {}
local pending: { [Player]: boolean } = {}

local function snapshotFor(player: Player): Snapshot?
	local profile = PlayerData.get(player)
	if not profile then
		return nil
	end
	return {
		profile = profile,
		serverTime = os.time(),
		persistent = PlayerData.isPersistent(player),
	}
end

-- Krótki komunikat dla gracza (powiadomienie w rogu ekranu).
function StateSync.notify(player: Player, message: string, positive: boolean?)
	notifyEvent:FireClient(player, message, positive == true)
end

-- Inne systemy (np. świat 3D) mogą reagować na zmianę stanu gracza.
function StateSync.onDirty(listener: (Player) -> ())
	table.insert(dirtyListeners, listener)
end

function StateSync.markDirty(player: Player)
	if pending[player] then
		return
	end
	pending[player] = true
	task.defer(function()
		pending[player] = nil
		if not player.Parent then
			return
		end
		local snapshot = snapshotFor(player)
		if snapshot then
			stateChanged:FireClient(player, snapshot)
			for _, listener in dirtyListeners do
				task.spawn(listener, player)
			end
		end
	end)
end

function StateSync.init()
	stateChanged = Net.event("StateChanged")
	notifyEvent = Net.event("Notify")
	-- Klient pyta o pełny stan po dołączeniu (obsługa spóźnionego startu).
	Net.query("GetState", 2, 5, snapshotFor)
	PlayerData.onLoaded(function(player)
		StateSync.markDirty(player)
	end)
end

return StateSync
