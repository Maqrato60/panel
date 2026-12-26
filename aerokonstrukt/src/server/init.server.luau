--!strict
-- AeroKonstrukt — punkt startowy serwera. Dwie fazy: init() wszystkich systemów
-- (rejestracja remote'ów i callbacków), potem start() (pętle). Kolejność jest jawna,
-- bo Net musi utworzyć folder Remotes, zanim inne systemy zarejestrują akcje.

local Systems = script.Systems

local ORDER = {
	"Net",
	"PlayerData",
	"StateSync",
	"Company",
	"Bank",
	"Market",
	"Trophies",
	"ContractBoard",
	"Lab",
	"Competition",
	"World",
}

type System = { init: (() -> ())?, start: (() -> ())? }

local loaded: { System } = {}
for _, name in ORDER do
	local module = Systems:FindFirstChild(name)
	assert(module and module:IsA("ModuleScript"), `brak systemu {name}`)
	table.insert(loaded, (require :: any)(module) :: System)
end

for _, system in loaded do
	if system.init then
		system.init()
	end
end

for _, system in loaded do
	if system.start then
		task.spawn(system.start)
	end
end

print("[AeroKonstrukt] serwer uruchomiony")
