--!strict
-- Ostatnia migawka stanu od serwera + wywoływanie akcji. Nic tu nie jest autorytatywne.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Types = require(ReplicatedStorage.Shared.Types)

type Snapshot = Types.Snapshot
type ActionResult = Types.ActionResult

local ClientState = {}

local remotes: Folder
local snapshot: Snapshot? = nil
local clockOffset = 0 -- serverTime - os.clock() w chwili odebrania migawki
local listeners: { (Snapshot) -> () } = {}
local notifyListeners: { (string, boolean) -> () } = {}

local function apply(newSnapshot: Snapshot)
	snapshot = newSnapshot
	clockOffset = newSnapshot.serverTime - os.clock()
	for _, listener in listeners do
		task.spawn(listener, newSnapshot)
	end
end

function ClientState.get(): Snapshot?
	return snapshot
end

-- Szacowany czas serwera (os.time() serwera) do liczenia odliczań w UI.
function ClientState.now(): number
	return os.clock() + clockOffset
end

function ClientState.onChanged(listener: (Snapshot) -> ())
	table.insert(listeners, listener)
end

function ClientState.onNotify(listener: (string, boolean) -> ())
	table.insert(notifyListeners, listener)
end

function ClientState.notify(message: string, ok: boolean)
	for _, listener in notifyListeners do
		task.spawn(listener, message, ok)
	end
end

-- Wysyła prośbę o akcję i pokazuje wynik. Serwer i tak sprawdzi wszystko sam.
function ClientState.request(action: string, ...: any)
	local remote = remotes:FindFirstChild(action)
	if not remote or not remote:IsA("RemoteFunction") then
		ClientState.notify("Akcja niedostępna.", false)
		return
	end
	local args = table.pack(...)
	task.spawn(function()
		local ok, result = pcall(function(): ActionResult
			return remote:InvokeServer(table.unpack(args, 1, args.n))
		end)
		if ok and typeof(result) == "table" and typeof(result.message) == "string" then
			ClientState.notify(result.message, result.ok == true)
		else
			ClientState.notify("Brak odpowiedzi serwera.", false)
		end
	end)
end

function ClientState.init()
	remotes = ReplicatedStorage:WaitForChild("Remotes") :: Folder
	local stateChanged = remotes:WaitForChild("StateChanged") :: RemoteEvent
	stateChanged.OnClientEvent:Connect(apply)
	local notify = remotes:WaitForChild("Notify") :: RemoteEvent
	notify.OnClientEvent:Connect(function(message: string, positive: boolean?)
		ClientState.notify(message, positive == true)
	end)
end

function ClientState.start()
	-- Spóźniony start: pobierz pełny stan, jeśli migawka jeszcze nie przyszła.
	local getState = remotes:WaitForChild("GetState") :: RemoteFunction
	for _ = 1, 20 do
		if snapshot then
			return
		end
		local ok, result = pcall(function()
			return getState:InvokeServer()
		end)
		if ok and typeof(result) == "table" then
			apply(result)
			return
		end
		task.wait(1)
	end
end

return ClientState
