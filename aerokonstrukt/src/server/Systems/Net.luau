--!strict
-- Rejestr remote'ów. Tylko serwer tworzy remote'y (folder ReplicatedStorage.Remotes).
-- Każda akcja przechodzi przez limit wywołań i pcall, a klient dostaje zwięzły wynik.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Types = require(ReplicatedStorage.Shared.Types)

type ActionResult = Types.ActionResult
type Bucket = { tokens: number, last: number }

local Net = {}

local folder: Folder
local buckets: { [Player]: { [string]: Bucket } } = {}

local function allow(player: Player, key: string, ratePerSec: number, burst: number): boolean
	local now = os.clock()
	local playerBuckets = buckets[player]
	if not playerBuckets then
		playerBuckets = {}
		buckets[player] = playerBuckets
	end
	local bucket = playerBuckets[key]
	if not bucket then
		bucket = { tokens = burst, last = now }
		playerBuckets[key] = bucket
	end
	bucket.tokens = math.min(burst, bucket.tokens + (now - bucket.last) * ratePerSec)
	bucket.last = now
	if bucket.tokens < 1 then
		return false
	end
	bucket.tokens -= 1
	return true
end

function Net.result(ok: boolean, message: string): ActionResult
	return { ok = ok, message = message }
end

-- Rejestruje akcję klienta. Handler dostaje surowe (niezweryfikowane!) argumenty
-- i sam musi je sprawdzić. Błąd w handlerze nie wycieka do klienta.
function Net.action(
	name: string,
	ratePerSec: number,
	burst: number,
	handler: (player: Player, ...unknown) -> ActionResult
)
	local remote = Instance.new("RemoteFunction")
	remote.Name = name
	remote.OnServerInvoke = function(player: Player, ...: unknown): ActionResult
		if not allow(player, name, ratePerSec, burst) then
			return Net.result(false, "Za szybko. Odczekaj chwilę.")
		end
		local ok, result = pcall(handler, player, ...)
		if not ok then
			warn(`[Net] błąd w akcji {name} gracza {player.UserId}: {result}`)
			return Net.result(false, "Błąd serwera. Spróbuj ponownie.")
		end
		return result
	end
	remote.Parent = folder
end

-- Zapytanie bez zmiany stanu (np. pobranie migawki).
function Net.query(
	name: string,
	ratePerSec: number,
	burst: number,
	handler: (player: Player) -> any
)
	local remote = Instance.new("RemoteFunction")
	remote.Name = name
	remote.OnServerInvoke = function(player: Player): any
		if not allow(player, name, ratePerSec, burst) then
			return nil
		end
		return handler(player)
	end
	remote.Parent = folder
end

function Net.event(name: string): RemoteEvent
	local remote = Instance.new("RemoteEvent")
	remote.Name = name
	remote.Parent = folder
	return remote
end

function Net.init()
	folder = Instance.new("Folder")
	folder.Name = "Remotes"
	folder.Parent = ReplicatedStorage

	Players.PlayerRemoving:Connect(function(player)
		buckets[player] = nil
	end)
end

return Net
