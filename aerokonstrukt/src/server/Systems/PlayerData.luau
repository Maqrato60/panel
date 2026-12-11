--!strict
-- Trwały zapis profili graczy.
--  * każde wywołanie DataStore: pcall + ponowienia z rosnącym odstępem,
--  * tylko UpdateAsync (nigdy GetAsync + SetAsync),
--  * blokada sesji: profil należy naraz do jednego serwera (chroni przed duplikacją),
--  * zapis: autozapis (rozłożony w czasie), wyjście gracza i BindToClose,
--  * błąd wczytania = wyrzucenie gracza, nigdy gra na pustym profilu nadpisującym dane.
-- Reszta gry zmienia wyłącznie profil w pamięci (PlayerData.get).

local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage.Shared.Config)
local Schema = require(ReplicatedStorage.Shared.Logic.Schema)
local Types = require(ReplicatedStorage.Shared.Types)

type Profile = Types.Profile
type Lock = { jobId: string, time: number }
type Record = { profile: any, lock: Lock? }

type Session = {
	profile: Profile,
	persistent: boolean, -- false = profil tymczasowy (Studio bez dostępu do API)
	saving: boolean,
}

local STORE_NAME = "AeroKonstrukt_Profiles_v1"
local MAX_ATTEMPTS = 5
local LOCK_RETRIES = 5
local LOCK_RETRY_DELAY = 4

local PlayerData = {}

local store: DataStore? = nil
local sessions: { [Player]: Session } = {}
local loadedCallbacks: { (Player, Profile) -> () } = {}
local releasingCallbacks: { (Player, Profile) -> () } = {}
local shuttingDown = false

local function jobId(): string
	-- W Studio JobId jest pusty; nadajemy stały identyfikator sesji.
	return if game.JobId ~= "" then game.JobId else "studio"
end

local function keyFor(player: Player): string
	return `u_{player.UserId}`
end

local function withRetry<T>(label: string, fn: () -> T): (boolean, T?)
	local delaySeconds = 1
	for attempt = 1, MAX_ATTEMPTS do
		local ok, result = pcall(fn)
		if ok then
			return true, result
		end
		warn(`[PlayerData] {label}: próba {attempt}/{MAX_ATTEMPTS} nieudana: {result}`)
		if attempt < MAX_ATTEMPTS then
			task.wait(delaySeconds)
			delaySeconds = math.min(delaySeconds * 2, 16)
		end
	end
	return false, nil
end

type ClaimOutcome = "ok" | "locked" | "error"

-- Atomowo przejmuje blokadę i wczytuje (lub tworzy) profil.
local function claim(ds: DataStore, player: Player): (ClaimOutcome, Profile?)
	local lockedElsewhere = false
	local loaded: Profile? = nil
	local migrateError: string? = nil

	local ok = withRetry(`wczytanie {player.UserId}`, function()
		return ds:UpdateAsync(keyFor(player), function(old: Record?): Record?
			-- Funkcja może być wołana kilka razy: zerujemy wyniki przy każdym wywołaniu.
			lockedElsewhere = false
			loaded = nil
			migrateError = nil
			local now = os.time()

			if old and old.lock and old.lock.jobId ~= jobId() then
				if now - old.lock.time < Config.LOCK_STALE_SECONDS then
					lockedElsewhere = true
					return nil -- przerwij zapis
				end
			end

			local profile: Profile
			if old and old.profile ~= nil then
				local migrated, result = pcall(Schema.migrate, old.profile)
				if not migrated then
					migrateError = tostring(result)
					return nil
				end
				profile = result
			else
				profile = Schema.newProfile(now)
			end
			loaded = profile
			return { profile = profile, lock = { jobId = jobId(), time = now } }
		end)
	end)

	if not ok then
		return "error", nil
	end
	if migrateError then
		warn(`[PlayerData] migracja {player.UserId} nieudana: {migrateError}`)
		return "error", nil
	end
	if lockedElsewhere then
		return "locked", nil
	end
	return "ok", loaded
end

-- Zapisuje profil; przy release zdejmuje blokadę. Nie nadpisuje danych,
-- jeśli blokadę przejął inny serwer.
local function write(player: Player, session: Session, release: boolean): boolean
	local ds = store
	if not session.persistent or not ds then
		return true
	end
	local snapshot = Schema.deepCopy(session.profile)
	local lostLock = false
	local ok = withRetry(`zapis {player.UserId}`, function()
		return ds:UpdateAsync(keyFor(player), function(old: Record?): Record?
			lostLock = false
			if not release and session.saving then
				return nil -- trwa ostateczny zapis; autozapis nie może przywrócić blokady
			end
			if old and old.lock and old.lock.jobId ~= jobId() then
				lostLock = true
				return nil
			end
			local lock: Lock? = if release then nil else { jobId = jobId(), time = os.time() }
			return { profile = snapshot, lock = lock }
		end)
	end)
	if lostLock then
		warn(`[PlayerData] {player.UserId}: blokada należy do innego serwera, zapis pominięty`)
		return false
	end
	return ok
end

local function saveAndRelease(player: Player)
	local session = sessions[player]
	if not session or session.saving then
		return
	end
	for _, callback in releasingCallbacks do
		-- Synchronicznie: rozliczenie musi trafić do profilu przed zapisem.
		local ok, err = pcall(function()
			callback(player, session.profile)
		end)
		if not ok then
			warn(`[PlayerData] błąd przed zapisem {player.UserId}: {err}`)
		end
	end
	session.saving = true
	write(player, session, true)
	sessions[player] = nil
end

local function onPlayerAdded(player: Player)
	local ds = store
	local profile: Profile? = nil
	local persistent = true

	if ds then
		for attempt = 1, LOCK_RETRIES do
			local outcome, result = claim(ds, player)
			if outcome == "ok" then
				profile = result
				break
			elseif outcome == "locked" then
				if attempt < LOCK_RETRIES then
					task.wait(LOCK_RETRY_DELAY)
				end
			else
				break
			end
			if not player.Parent then
				return
			end
		end
	end

	if not profile then
		if RunService:IsStudio() then
			warn(
				"[PlayerData] brak dostępu do DataStore w Studio — profil tymczasowy, bez zapisu"
			)
			profile = Schema.newProfile(os.time())
			persistent = false
		else
			player:Kick(
				"Nie udało się wczytać Twojej firmy (dane mogą się jeszcze zapisywać). Wejdź ponownie za chwilę."
			)
			return
		end
	end

	local session: Session =
		{ profile = profile :: Profile, persistent = persistent, saving = false }
	sessions[player] = session

	if not player.Parent then
		-- Gracz wyszedł w trakcie wczytywania: oddaj blokadę od razu.
		saveAndRelease(player)
		return
	end

	-- Utrzymanie liczone tylko w trakcie gry: po powrocie startujemy od teraz.
	session.profile.lastUpkeepAt = os.time()

	for _, callback in loadedCallbacks do
		task.spawn(callback, player, session.profile)
	end

	-- Autozapis rozłożony w czasie, żeby gracze nie zapisywali się w tej samej sekundzie.
	task.spawn(function()
		task.wait(player.UserId % Config.AUTOSAVE_INTERVAL)
		while sessions[player] == session and not shuttingDown do
			if not session.saving then
				write(player, session, false)
			end
			task.wait(Config.AUTOSAVE_INTERVAL)
		end
	end)
end

function PlayerData.get(player: Player): Profile?
	local session = sessions[player]
	return if session and not session.saving then session.profile else nil
end

function PlayerData.isPersistent(player: Player): boolean
	local session = sessions[player]
	return session ~= nil and session.persistent
end

function PlayerData.loadedPlayers(): { [Player]: Profile }
	local result = {}
	for player, session in sessions do
		if not session.saving then
			result[player] = session.profile
		end
	end
	return result
end

function PlayerData.onLoaded(callback: (Player, Profile) -> ())
	table.insert(loadedCallbacks, callback)
end

-- Wywoływane tuż przed ostatnim zapisem (np. do rozliczenia produkcji).
function PlayerData.onReleasing(callback: (Player, Profile) -> ())
	table.insert(releasingCallbacks, callback)
end

function PlayerData.init()
	local ok, result = pcall(function()
		return DataStoreService:GetDataStore(STORE_NAME)
	end)
	if ok then
		store = result
	else
		warn(`[PlayerData] DataStore niedostępny: {result}`)
	end
end

function PlayerData.start()
	Players.PlayerAdded:Connect(onPlayerAdded)
	for _, player in Players:GetPlayers() do
		task.spawn(onPlayerAdded, player)
	end

	Players.PlayerRemoving:Connect(function(player)
		saveAndRelease(player)
	end)

	game:BindToClose(function()
		shuttingDown = true
		if RunService:IsStudio() and not next(sessions) then
			return
		end
		local pending = 0
		for player in sessions do
			pending += 1
			task.spawn(function()
				saveAndRelease(player)
				pending -= 1
			end)
		end
		local deadline = os.clock() + 25
		while pending > 0 and os.clock() < deadline do
			task.wait(0.1)
		end
	end)
end

return PlayerData
