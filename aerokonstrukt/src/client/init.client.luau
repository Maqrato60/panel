--!strict
-- AeroKonstrukt — punkt startowy klienta. Klient tylko wyświetla stan
-- i wysyła prośby o akcje; o wszystkim decyduje serwer.

local Controllers = script.Controllers

local ORDER = {
	"ClientState",
	"GameUI",
}

type Controller = { init: (() -> ())?, start: (() -> ())? }

local loaded: { Controller } = {}
for _, name in ORDER do
	local module = Controllers:FindFirstChild(name)
	assert(module and module:IsA("ModuleScript"), `brak kontrolera {name}`)
	table.insert(loaded, (require :: any)(module) :: Controller)
end

for _, controller in loaded do
	if controller.init then
		controller.init()
	end
end

for _, controller in loaded do
	if controller.start then
		task.spawn(controller.start)
	end
end
