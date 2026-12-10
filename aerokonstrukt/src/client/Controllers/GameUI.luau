--!strict
-- Interfejs gry budowany w kodzie: górny pasek, zakładki (Fabryki, Produkcja,
-- Kontrakty, Magazyn), ekran wyboru siedziby i powiadomienia.
-- Wyświetla wyłącznie stan od serwera; przyciski tylko wysyłają prośby.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Catalog = require(ReplicatedStorage.Shared.Catalog)
local Config = require(ReplicatedStorage.Shared.Config)
local Economy = require(ReplicatedStorage.Shared.Logic.Economy)
local Format = require(ReplicatedStorage.Shared.Format)
local Production = require(ReplicatedStorage.Shared.Logic.Production)
local Types = require(ReplicatedStorage.Shared.Types)

local ClientState = require(script.Parent.ClientState)

type Snapshot = Types.Snapshot
type Profile = Types.Profile
type Model = Types.Model
type Tab = "fabryki" | "produkcja" | "kontrakty" | "magazyn"
type Timer = { label: TextLabel, bar: Frame?, finishAt: number, total: number, prefix: string }

local GameUI = {}

local COLORS = {
	bg = Color3.fromRGB(16, 22, 34),
	panel = Color3.fromRGB(26, 35, 52),
	card = Color3.fromRGB(36, 48, 70),
	accent = Color3.fromRGB(70, 160, 255),
	good = Color3.fromRGB(70, 190, 120),
	bad = Color3.fromRGB(225, 85, 85),
	warn = Color3.fromRGB(240, 180, 60),
	text = Color3.fromRGB(235, 240, 248),
	muted = Color3.fromRGB(150, 165, 190),
	button = Color3.fromRGB(55, 75, 110),
	disabled = Color3.fromRGB(60, 64, 74),
}

local CATEGORY_LABEL: { [string]: string } = {
	dron = "Dron",
	helikopter = "Helikopter",
	samolot = "Samolot",
}

local screen: ScreenGui
local topLabels: { money: TextLabel, reputation: TextLabel, info: TextLabel }
local content: ScrollingFrame
local tabButtons: { [Tab]: TextButton } = {}
local onboarding: Frame
local onboardingList: ScrollingFrame
local toastHolder: Frame

local currentTab: Tab = "produkcja"
local timers: { Timer } = {}
local lineSelection: { [string]: { modelIndex: number, quantity: number } } = {}

-- Pomocniki ----------------------------------------------------------------------

local function make<T>(className: string, props: { [string]: any }, children: { any }?): T
	local instance = Instance.new(className)
	for key, value in props do
		if key ~= "Parent" then
			(instance :: any)[key] = value
		end
	end
	if children then
		for _, child in children do
			child.Parent = instance
		end
	end
	if props.Parent then
		instance.Parent = props.Parent
	end
	return instance :: any
end

local function corner(radius: number): Instance
	return make("UICorner", { CornerRadius = UDim.new(0, radius) })
end

local function padding(px: number): Instance
	return make("UIPadding", {
		PaddingTop = UDim.new(0, px),
		PaddingBottom = UDim.new(0, px),
		PaddingLeft = UDim.new(0, px),
		PaddingRight = UDim.new(0, px),
	})
end

local function vlist(gap: number): Instance
	return make("UIListLayout", {
		FillDirection = Enum.FillDirection.Vertical,
		Padding = UDim.new(0, gap),
		SortOrder = Enum.SortOrder.LayoutOrder,
	})
end

local function hlist(gap: number): Instance
	return make("UIListLayout", {
		FillDirection = Enum.FillDirection.Horizontal,
		Padding = UDim.new(0, gap),
		SortOrder = Enum.SortOrder.LayoutOrder,
		VerticalAlignment = Enum.VerticalAlignment.Center,
	})
end

local function label(
	parent: Instance,
	text: string,
	size: number,
	color: Color3?,
	bold: boolean?
): TextLabel
	return make("TextLabel", {
		Parent = parent,
		BackgroundTransparency = 1,
		Size = UDim2.new(1, 0, 0, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		Font = if bold then Enum.Font.GothamBold else Enum.Font.Gotham,
		Text = text,
		TextSize = size,
		TextColor3 = color or COLORS.text,
		TextWrapped = true,
		TextXAlignment = Enum.TextXAlignment.Left,
		RichText = true,
	})
end

local function button(
	parent: Instance,
	text: string,
	enabled: boolean,
	onClick: () -> (),
	color: Color3?
): TextButton
	local btn: TextButton = make("TextButton", {
		Parent = parent,
		AutoButtonColor = enabled,
		BackgroundColor3 = if enabled then (color or COLORS.button) else COLORS.disabled,
		Size = UDim2.new(0, 0, 0, 32),
		AutomaticSize = Enum.AutomaticSize.X,
		Font = Enum.Font.GothamMedium,
		Text = text,
		TextSize = 14,
		TextColor3 = if enabled then COLORS.text else COLORS.muted,
	}, {
		corner(6),
		make("UIPadding", { PaddingLeft = UDim.new(0, 12), PaddingRight = UDim.new(0, 12) }),
	})
	btn.Activated:Connect(function()
		if enabled then
			onClick()
		end
	end)
	return btn
end

local function card(parent: Instance, order: number?): Frame
	return make("Frame", {
		Parent = parent,
		BackgroundColor3 = COLORS.card,
		Size = UDim2.new(1, 0, 0, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		LayoutOrder = order or 0,
	}, { corner(8), padding(12), vlist(6) })
end

local function row(parent: Instance): Frame
	return make("Frame", {
		Parent = parent,
		BackgroundTransparency = 1,
		Size = UDim2.new(1, 0, 0, 32),
		LayoutOrder = 100,
	}, { hlist(8) })
end

local function progressBar(parent: Instance): Frame
	local back = make("Frame", {
		Parent = parent,
		BackgroundColor3 = COLORS.bg,
		Size = UDim2.new(1, 0, 0, 8),
	}, { corner(4) })
	return make("Frame", {
		Parent = back,
		BackgroundColor3 = COLORS.accent,
		Size = UDim2.new(0, 0, 1, 0),
	}, { corner(4) })
end

local function heading(text: string, order: number)
	local l = label(content, text, 18, COLORS.text, true)
	l.LayoutOrder = order
end

local function clearContent()
	timers = {}
	for _, child in content:GetChildren() do
		if not child:IsA("UIListLayout") and not child:IsA("UIPadding") then
			child:Destroy()
		end
	end
end

local function unlockedModels(profile: Profile): { Model }
	local list = {}
	for _, model in Catalog.ModelList do
		if Economy.isModelUnlocked(profile, model) then
			table.insert(list, model)
		end
	end
	return list
end

-- Powiadomienia -------------------------------------------------------------------

local function toast(message: string, ok: boolean)
	local frame: Frame = make("Frame", {
		Parent = toastHolder,
		BackgroundColor3 = if ok then COLORS.good else COLORS.bad,
		Size = UDim2.new(1, 0, 0, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
	}, { corner(8), padding(10) })
	label(frame, message, 15, COLORS.text, true)
	task.delay(4, function()
		local tween = TweenService:Create(frame, TweenInfo.new(0.3), { BackgroundTransparency = 1 })
		tween:Play()
		tween.Completed:Wait()
		frame:Destroy()
	end)
end

-- Zakładki ------------------------------------------------------------------------

local function renderFactories(profile: Profile)
	heading("Twoje fabryki", 1)
	local order = 2
	for _, location in Catalog.LocationList do
		local factory = profile.factories[location.id]
		if factory then
			local c = card(content, order)
			order += 1
			local hq = if profile.hq == location.id
				then '  <font color="#F0B43C">★ siedziba</font>'
				else ""
			label(c, `<b>{location.name}</b>{hq}`, 16)
			label(
				c,
				`Linie: {#factory.lines}/{location.maxLines}  ·  Szybkość ×{location.speedMult}  ·  Materiały ×{location.materialMult}  ·  Płace ×{location.laborMult}`,
				13,
				COLORS.muted
			)
			local r = row(c)
			if #factory.lines < location.maxLines then
				local cost = Economy.lineCost(location, #factory.lines)
				button(
					r,
					`Kup linię ({Format.money(cost)})`,
					Economy.canSpend(profile, cost),
					function()
						ClientState.request("BuyLine", location.id)
					end,
					COLORS.accent
				)
			else
				label(r, "Hala zapełniona", 13, COLORS.muted).Size = UDim2.new(0, 200, 0, 32)
			end
		end
	end

	heading("Nowe lokalizacje", order)
	order += 1
	for _, location in Catalog.LocationList do
		if not profile.factories[location.id] then
			local c = card(content, order)
			order += 1
			label(c, `<b>{location.name}</b>  ({location.region})`, 16)
			label(c, location.description, 13, COLORS.muted)
			label(
				c,
				`Szybkość ×{location.speedMult}  ·  Materiały ×{location.materialMult}  ·  Płace ×{location.laborMult}  ·  Podatek {Format.percent(
					location.taxRate
				)}  ·  Maks. linii {location.maxLines}`,
				13,
				COLORS.muted
			)
			local r = row(c)
			button(
				r,
				`Zbuduj ({Format.money(location.buildCost)})`,
				Economy.canSpend(profile, location.buildCost),
				function()
					ClientState.request("BuildFactory", location.id)
				end,
				COLORS.accent
			)
		end
	end
end

local function renderProduction(profile: Profile)
	local models = unlockedModels(profile)
	local order = 1
	for _, location in Catalog.LocationList do
		local factory = profile.factories[location.id]
		if factory then
			heading(location.name, order)
			order += 1
			for index, line in factory.lines do
				local c = card(content, order)
				order += 1
				local key = `{location.id}:{index}`
				local selection = lineSelection[key]
				if not selection then
					selection = { modelIndex = 1, quantity = 1 }
					lineSelection[key] = selection
				end
				selection.modelIndex = math.clamp(selection.modelIndex, 1, math.max(1, #models))

				local active = line.modelId and Catalog.Models[line.modelId]
				if active and line.queued > 0 then
					local seconds = Production.buildSeconds(active, location)
					label(
						c,
						`<b>Linia {index}</b> — {active.name}  ·  w kolejce: {line.queued}`,
						15
					)
					local status = label(c, "", 13, COLORS.muted)
					local bar = progressBar(c)
					if line.blocked then
						status.Text =
							"⚠ Magazyn pełny — sprzedaj lub dostarcz towar, by wznowić."
						status.TextColor3 = COLORS.warn
					else
						table.insert(timers, {
							label = status,
							bar = bar,
							finishAt = line.finishAt,
							total = seconds,
							prefix = "Następna sztuka za ",
						})
					end
				else
					label(c, `<b>Linia {index}</b> — wolna`, 15, COLORS.muted)
				end

				local chosen = models[selection.modelIndex]
				if chosen then
					local cost = Production.materialCost(chosen, location, selection.quantity)
					local seconds = Production.buildSeconds(chosen, location)
					label(
						c,
						`{CATEGORY_LABEL[chosen.category]} <b>{chosen.name}</b> · {Format.duration(
							seconds
						)}/szt. · materiały {Format.money(cost)} · cena rynkowa {Format.money(
							chosen.basePrice
						)}`,
						13,
						COLORS.muted
					)
					local r = row(c)
					button(r, "◀", #models > 1, function()
						selection.modelIndex = (selection.modelIndex - 2) % #models + 1
						GameUI.render()
					end)
					button(r, "▶", #models > 1, function()
						selection.modelIndex = selection.modelIndex % #models + 1
						GameUI.render()
					end)
					button(r, "−", selection.quantity > 1, function()
						selection.quantity = math.max(1, selection.quantity - 1)
						GameUI.render()
					end)
					label(r, `{selection.quantity} szt.`, 14).Size = UDim2.new(0, 56, 0, 32)
					button(r, "+", selection.quantity < Config.MAX_ORDER_PER_REQUEST, function()
						selection.quantity =
							math.min(Config.MAX_ORDER_PER_REQUEST, selection.quantity + 1)
						GameUI.render()
					end)
					local compatible = line.queued == 0 or line.modelId == chosen.id
					button(r, "Zleć", compatible and Economy.canSpend(profile, cost), function()
						ClientState.request(
							"StartProduction",
							location.id,
							index,
							chosen.id,
							selection.quantity
						)
					end, COLORS.good)
					if line.queued > 0 then
						button(r, "Anuluj", true, function()
							ClientState.request("CancelProduction", location.id, index)
						end, COLORS.bad)
					end
				end
			end
		end
	end

	-- Podgląd modeli zablokowanych reputacją
	heading("Do odblokowania", order)
	order += 1
	for _, model in Catalog.ModelList do
		if not Economy.isModelUnlocked(profile, model) then
			local c = card(content, order)
			order += 1
			label(
				c,
				`🔒 {CATEGORY_LABEL[model.category]} <b>{model.name}</b> — wymaga {model.requiredReputation} reputacji`,
				14
			)
			label(c, model.description, 13, COLORS.muted)
		end
	end
end

local function contractCard(
	profile: Profile,
	contract: Types.Contract,
	isOffer: boolean,
	order: number
)
	local customer = Catalog.Customers[contract.customerId]
	local model = Catalog.Models[contract.modelId]
	if not customer or not model then
		return
	end
	local c = card(content, order)
	local regional = if Economy.ownsRegion(profile, customer.region)
		then `  <font color="#46BE78">+{Format.percent(Config.REGION_BONUS)} region</font>`
		else ""
	label(c, `<b>{customer.name}</b>  ({customer.region}){regional}`, 15)
	label(
		c,
		`{contract.quantity} × {model.name}  ·  {Format.money(contract.unitPrice)}/szt.  ·  wartość {Format.money(
			contract.unitPrice * contract.quantity
		)}`,
		14
	)
	label(
		c,
		`Zaliczka {Format.money(contract.advance)}  ·  kara {Format.money(contract.penalty)}  ·  reputacja +{contract.reputation}`,
		13,
		COLORS.muted
	)
	local status = label(c, "", 13, COLORS.muted)
	local r = row(c)
	if isOffer then
		table.insert(timers, {
			label = status,
			bar = nil,
			finishAt = contract.expiresAt,
			total = Config.OFFER_REFRESH_SECONDS,
			prefix = `Czas realizacji {Format.duration(contract.duration)} · oferta wygasa za `,
		})
		local free = #profile.contracts < Economy.contractSlots(profile)
		button(r, "Podpisz", free, function()
			ClientState.request("SignContract", contract.id)
		end, COLORS.good)
	else
		local have = profile.inventory[contract.modelId] or 0
		local bar = progressBar(c)
		bar.Size = UDim2.new(contract.delivered / contract.quantity, 0, 1, 0)
		bar.BackgroundColor3 = COLORS.good
		table.insert(timers, {
			label = status,
			bar = nil,
			finishAt = contract.deadline,
			total = contract.duration,
			prefix = `Dostarczono {contract.delivered}/{contract.quantity} · w magazynie {have} · termin za `,
		})
		button(r, "Dostarcz", have > 0, function()
			ClientState.request("DeliverContract", contract.id)
		end, COLORS.accent)
	end
end

local function renderContracts(profile: Profile)
	heading(`Aktywne kontrakty ({#profile.contracts}/{Economy.contractSlots(profile)})`, 1)
	local order = 2
	if #profile.contracts == 0 then
		label(content, "Brak aktywnych kontraktów. Podpisz ofertę poniżej.", 14, COLORS.muted).LayoutOrder =
			order
		order += 1
	end
	for _, contract in profile.contracts do
		contractCard(profile, contract, false, order)
		order += 1
	end
	heading("Oferty klientów", order)
	order += 1
	if #profile.offers == 0 then
		label(content, "Brak ofert. Nowe pojawią się wkrótce.", 14, COLORS.muted).LayoutOrder =
			order
		order += 1
	end
	for _, offer in profile.offers do
		contractCard(profile, offer, true, order)
		order += 1
	end
end

local function renderWarehouse(profile: Profile)
	local used = Production.warehouseUsed(profile)
	local capacity = Production.warehouseCapacity(profile)
	heading(`Magazyn: {used}/{capacity} miejsc`, 1)
	local order = 2
	local any = false
	for _, model in Catalog.ModelList do
		local count = profile.inventory[model.id] or 0
		if count > 0 then
			any = true
			local c = card(content, order)
			order += 1
			local price = Economy.marketUnitPrice(model)
			label(c, `<b>{model.name}</b> × {count}  ({model.size} miejsc/szt.)`, 15)
			label(
				c,
				`Wolny rynek: {Format.money(price)}/szt. przed podatkiem {Format.percent(
					Economy.taxRate(profile)
				)}. Kontrakty płacą więcej.`,
				13,
				COLORS.muted
			)
			local r = row(c)
			button(r, "Sprzedaj 1", true, function()
				ClientState.request("SellOnMarket", model.id, 1)
			end)
			button(r, `Sprzedaj wszystko ({count})`, true, function()
				ClientState.request("SellOnMarket", model.id, count)
			end, COLORS.warn)
		end
	end
	if not any then
		label(
			content,
			"Magazyn jest pusty. Zleć produkcję w zakładce Produkcja.",
			14,
			COLORS.muted
		).LayoutOrder =
			order
		order += 1
	end

	heading("Statystyki firmy", order)
	order += 1
	local c = card(content, order)
	label(c, `Wyprodukowane maszyny: {profile.stats.unitsBuilt}`, 14)
	label(c, `Przychód netto łącznie: {Format.money(profile.stats.revenue)}`, 14)
	label(
		c,
		`Kontrakty wykonane: {profile.stats.contractsCompleted}  ·  zerwane: {profile.stats.contractsFailed}`,
		14
	)
	label(
		c,
		`Utrzymanie: {Format.money(Economy.upkeep(profile))} co {Config.UPKEEP_INTERVAL} s`,
		14
	)
end

local function renderOnboarding(profile: Profile)
	for _, child in onboardingList:GetChildren() do
		if not child:IsA("UIListLayout") and not child:IsA("UIPadding") then
			child:Destroy()
		end
	end
	for order, location in Catalog.LocationList do
		local c = card(onboardingList, order)
		label(c, `<b>{location.name}</b>  ({location.region})`, 17)
		label(c, location.description, 14, COLORS.muted)
		label(
			c,
			`Szybkość ×{location.speedMult}  ·  Materiały ×{location.materialMult}  ·  Płace ×{location.laborMult}  ·  Podatek {Format.percent(
				location.taxRate
			)}  ·  Maks. linii {location.maxLines}`,
			13,
			COLORS.muted
		)
		local r = row(c)
		button(r, "Tu stawiam siedzibę", profile.hq == nil, function()
			ClientState.request("BuildFactory", location.id)
		end, COLORS.good)
	end
end

-- Główne renderowanie ----------------------------------------------------------------

function GameUI.render()
	local snapshot = ClientState.get()
	if not snapshot then
		return
	end
	local profile = snapshot.profile

	topLabels.money.Text = Format.money(profile.money)
	topLabels.money.TextColor3 = if profile.money < 0 then COLORS.bad else COLORS.good
	topLabels.reputation.Text = `★ {profile.reputation}`
	local hq = profile.hq and Catalog.Locations[profile.hq]
	local warehouse =
		`Magazyn {Production.warehouseUsed(profile)}/{Production.warehouseCapacity(profile)}`
	local saving = if snapshot.persistent
		then ""
		else "  ·  ⚠ tryb testowy: postęp nie jest zapisywany"
	topLabels.info.Text = `{hq and hq.name or "Brak siedziby"}  ·  {warehouse}{saving}`

	onboarding.Visible = profile.hq == nil
	if profile.hq == nil then
		renderOnboarding(profile)
		return
	end

	for tab, btn in tabButtons do
		btn.BackgroundColor3 = if tab == currentTab then COLORS.accent else COLORS.button
	end

	clearContent()
	if currentTab == "fabryki" then
		renderFactories(profile)
	elseif currentTab == "produkcja" then
		renderProduction(profile)
	elseif currentTab == "kontrakty" then
		renderContracts(profile)
	else
		renderWarehouse(profile)
	end
end

local function updateTimers()
	local now = ClientState.now()
	for _, timer in timers do
		if timer.label.Parent then
			local remaining = timer.finishAt - now
			timer.label.Text = timer.prefix .. Format.duration(remaining)
			if timer.bar then
				local progress = math.clamp(1 - remaining / timer.total, 0, 1)
				timer.bar.Size = UDim2.new(progress, 0, 1, 0)
			end
		end
	end
end

-- Budowa szkieletu interfejsu ---------------------------------------------------------

local function buildShell()
	local playerGui = Players.LocalPlayer:WaitForChild("PlayerGui")
	screen = make("ScreenGui", {
		Name = "AeroKonstruktUI",
		ResetOnSpawn = false,
		IgnoreGuiInset = true,
		ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
		Parent = playerGui,
	})

	local main: Frame = make("Frame", {
		Parent = screen,
		BackgroundColor3 = COLORS.bg,
		BackgroundTransparency = 0.05,
		AnchorPoint = Vector2.new(1, 0.5),
		Position = UDim2.new(1, -12, 0.5, 0),
		Size = UDim2.new(0.5, 0, 0.9, 0),
	}, {
		corner(10),
		make(
			"UISizeConstraint",
			{ MinSize = Vector2.new(360, 300), MaxSize = Vector2.new(760, 2000) }
		),
	}) :: Frame

	-- Górny pasek
	local top: Frame = make("Frame", {
		Parent = main,
		BackgroundColor3 = COLORS.panel,
		Size = UDim2.new(1, 0, 0, 64),
	}, { corner(10), padding(10) })
	local title = label(top, "<b>AeroKonstrukt</b>", 18)
	title.Size = UDim2.new(0.5, 0, 0, 22)
	title.AutomaticSize = Enum.AutomaticSize.None
	local money = label(top, "", 20, COLORS.good, true)
	money.Size = UDim2.new(0.5, 0, 0, 22)
	money.AutomaticSize = Enum.AutomaticSize.None
	money.Position = UDim2.new(0.5, 0, 0, 0)
	money.TextXAlignment = Enum.TextXAlignment.Right
	local info = label(top, "", 13, COLORS.muted)
	info.Position = UDim2.new(0, 0, 0, 26)
	info.Size = UDim2.new(0.8, 0, 0, 18)
	info.AutomaticSize = Enum.AutomaticSize.None
	info.TextTruncate = Enum.TextTruncate.AtEnd
	local reputation = label(top, "", 15, COLORS.warn, true)
	reputation.Position = UDim2.new(0.8, 0, 0, 26)
	reputation.Size = UDim2.new(0.2, 0, 0, 18)
	reputation.AutomaticSize = Enum.AutomaticSize.None
	reputation.TextXAlignment = Enum.TextXAlignment.Right
	topLabels = { money = money, reputation = reputation, info = info }

	-- Zakładki
	local tabs: Frame = make("Frame", {
		Parent = main,
		BackgroundTransparency = 1,
		Position = UDim2.new(0, 10, 0, 72),
		Size = UDim2.new(1, -20, 0, 34),
	}, { hlist(6) })
	local tabDefs: { { id: Tab, text: string } } = {
		{ id = "produkcja", text = "Produkcja" },
		{ id = "kontrakty", text = "Kontrakty" },
		{ id = "fabryki", text = "Fabryki" },
		{ id = "magazyn", text = "Magazyn" },
	}
	for index, def in tabDefs do
		local btn = button(tabs, def.text, true, function()
			currentTab = def.id
			content.CanvasPosition = Vector2.zero
			GameUI.render()
		end)
		btn.LayoutOrder = index
		tabButtons[def.id] = btn
	end

	content = make("ScrollingFrame", {
		Parent = main,
		BackgroundTransparency = 1,
		Position = UDim2.new(0, 0, 0, 112),
		Size = UDim2.new(1, 0, 1, -112),
		CanvasSize = UDim2.new(0, 0, 0, 0),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		ScrollBarThickness = 6,
		BorderSizePixel = 0,
	}, { vlist(8), padding(10) })

	-- Ekran wyboru siedziby
	onboarding = make("Frame", {
		Parent = screen,
		BackgroundColor3 = COLORS.bg,
		BackgroundTransparency = 0.02,
		Size = UDim2.fromScale(1, 1),
		Visible = false,
		ZIndex = 5,
	}, { padding(24) })
	local intro = make("Frame", {
		Parent = onboarding,
		BackgroundTransparency = 1,
		Size = UDim2.new(1, 0, 0, 90),
	}, { vlist(4) })
	label(intro, "<b>Witaj w AeroKonstrukt!</b>", 26)
	label(
		intro,
		"Zakładasz firmę produkującą drony, helikoptery i samoloty. Wybierz miejsce pierwszej fabryki — "
			.. "to będzie Twoja siedziba (tu płacisz podatki). Pierwsza hala jest za darmo.",
		15,
		COLORS.muted
	)
	onboardingList = make("ScrollingFrame", {
		Parent = onboarding,
		BackgroundTransparency = 1,
		Position = UDim2.new(0, 0, 0, 100),
		Size = UDim2.new(1, 0, 1, -100),
		CanvasSize = UDim2.new(0, 0, 0, 0),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		ScrollBarThickness = 6,
		BorderSizePixel = 0,
	}, { vlist(10) })

	-- Powiadomienia
	toastHolder = make("Frame", {
		Parent = screen,
		BackgroundTransparency = 1,
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.new(0, 12, 1, -12),
		Size = UDim2.new(0, 360, 0, 300),
		ZIndex = 10,
	}, {
		make("UIListLayout", {
			FillDirection = Enum.FillDirection.Vertical,
			VerticalAlignment = Enum.VerticalAlignment.Bottom,
			Padding = UDim.new(0, 6),
			SortOrder = Enum.SortOrder.LayoutOrder,
		}),
	})
end

function GameUI.init()
	buildShell()
	ClientState.onChanged(function()
		GameUI.render()
	end)
	ClientState.onNotify(toast)
end

function GameUI.start()
	GameUI.render()
	while true do
		task.wait(0.25)
		updateTimers()
	end
end

return GameUI
