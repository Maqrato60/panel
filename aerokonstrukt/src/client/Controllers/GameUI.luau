--!strict
-- Interfejs gry budowany w kodzie: górny pasek, zakładki (Produkcja, Kontrakty,
-- Przetargi, Badania, Fabryki, Bank, Osiągnięcia, Magazyn), ekran wyboru siedziby i powiadomienia.
-- Wyświetla wyłącznie stan od serwera; przyciski tylko wysyłają prośby.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Catalog = require(ReplicatedStorage.Shared.Catalog)
local Config = require(ReplicatedStorage.Shared.Config)
local Achievements = require(ReplicatedStorage.Shared.Logic.Achievements)
local Economy = require(ReplicatedStorage.Shared.Logic.Economy)
local Events = require(ReplicatedStorage.Shared.Logic.Events)
local Finance = require(ReplicatedStorage.Shared.Logic.Finance)
local Format = require(ReplicatedStorage.Shared.Format)
local Production = require(ReplicatedStorage.Shared.Logic.Production)
local Products = require(ReplicatedStorage.Shared.Logic.Products)
local Research = require(ReplicatedStorage.Shared.Logic.Research)
local Tenders = require(ReplicatedStorage.Shared.Logic.Tenders)
local Types = require(ReplicatedStorage.Shared.Types)

local ClientState = require(script.Parent.ClientState)

type Snapshot = Types.Snapshot
type Profile = Types.Profile
type Spec = Types.Spec
type Tab =
	"fabryki"
	| "produkcja"
	| "kontrakty"
	| "przetargi"
	| "badania"
	| "bank"
	| "trofea"
	| "magazyn"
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
local designDraft = { baseIndex = 1, naped = 1, awionika = 1, konstrukcja = 1 }
local bidDrafts: { [string]: number } = {}
local loanDrafts: { [string]: number } = {}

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
		make("UIPadding", { PaddingLeft = UDim.new(0, 9), PaddingRight = UDim.new(0, 9) }),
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
	local models = Products.available(profile)
	local bonuses = Research.bonuses(profile)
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

				local active = line.modelId and Products.spec(profile, line.modelId)
				if active and line.queued > 0 then
					local seconds = Production.buildSeconds(active, location, bonuses)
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
					local cost =
						Production.materialCost(chosen, location, selection.quantity, bonuses)
					local seconds = Production.buildSeconds(chosen, location, bonuses)
					label(
						c,
						`{CATEGORY_LABEL[chosen.category]} <b>{chosen.name}</b>{if chosen.quality
								~= 0
							then ` (jakość {if chosen.quality > 0 then "+" else ""}{chosen.quality})`
							else ""} · {Format.duration(seconds)}/szt. · materiały {Format.money(
							cost
						)} · cena rynkowa {Format.money(chosen.basePrice)}`,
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
		local matching: { { spec: Spec, count: number } } = {}
		local have = 0
		for productId, count in profile.inventory do
			local spec = Products.spec(profile, productId)
			if spec and spec.baseModelId == contract.modelId and count > 0 then
				table.insert(matching, { spec = spec, count = count })
				have += count
			end
		end
		table.sort(matching, function(a, b)
			return a.spec.quality > b.spec.quality
		end)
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
		if #matching == 0 then
			button(r, "Dostarcz", false, function() end)
		end
		for _, item in matching do
			local spec = item.spec
			button(r, `Dostarcz {spec.name} ({item.count})`, true, function()
				ClientState.request("DeliverContract", contract.id, spec.id)
			end, COLORS.accent)
		end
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

local function renderResearch(profile: Profile)
	local order = 1
	heading("Laboratorium", order)
	order += 1
	local current = profile.researching
	local currentTech = current and Catalog.Techs[current.techId]
	if current and currentTech then
		local c = card(content, order)
		order += 1
		label(c, `Trwa badanie: <b>{currentTech.name}</b>`, 15)
		local status = label(c, "", 13, COLORS.muted)
		local bar = progressBar(c)
		table.insert(timers, {
			label = status,
			bar = bar,
			finishAt = current.finishAt,
			total = currentTech.duration,
			prefix = "Koniec za ",
		})
	else
		label(content, "Laboratorium jest wolne — wybierz badanie poniżej.", 14, COLORS.muted).LayoutOrder =
			order
		order += 1
	end

	-- Drzewko technologii pogrupowane według gałęzi.
	local branches: { string } = {}
	for _, tech in Catalog.TechList do
		if not table.find(branches, tech.branch) then
			table.insert(branches, tech.branch)
		end
	end
	for _, branch in branches do
		heading(branch, order)
		order += 1
		for _, tech in Catalog.TechList do
			if tech.branch == branch then
				local c = card(content, order)
				order += 1
				local done = Research.isDone(profile, tech.id)
				local prefix = if done then "✅ " else ""
				label(c, `{prefix}<b>{tech.name}</b>`, 15)
				label(c, tech.description, 13, COLORS.muted)
				if not done then
					local blocker = Research.blocker(profile, tech)
					local r = row(c)
					if blocker then
						label(r, `🔒 {blocker}`, 13, COLORS.warn).Size = UDim2.new(1, 0, 0, 32)
					else
						local can = profile.researching == nil
							and Economy.canSpend(profile, tech.cost)
						button(
							r,
							`Badaj ({Format.money(tech.cost)}, {Format.duration(tech.duration)})`,
							can,
							function()
								ClientState.request("StartResearch", tech.id)
							end,
							COLORS.accent
						)
					end
				end
			end
		end
	end

	-- Biuro konstrukcyjne: własne odmiany modeli z podzespołów.
	heading("Biuro konstrukcyjne", order)
	order += 1
	if not Research.bonuses(profile).designs then
		label(
			content,
			"Zbadaj „Biuro konstrukcyjne”, aby projektować własne modele.",
			14,
			COLORS.muted
		).LayoutOrder =
			order
		return
	end

	local bases: { Types.Model } = {}
	for _, model in Catalog.ModelList do
		if profile.reputation >= model.requiredReputation then
			table.insert(bases, model)
		end
	end
	local options: { [string]: { Types.Component } } =
		{ naped = {}, awionika = {}, konstrukcja = {} }
	for _, component in Catalog.ComponentList do
		if Products.componentUnlocked(profile, component) then
			table.insert(options[component.slot], component)
		end
	end
	designDraft.baseIndex = math.clamp(designDraft.baseIndex, 1, math.max(1, #bases))
	local draftKeys: { Types.Slot } = { "naped", "awionika", "konstrukcja" }
	for _, slot in draftKeys do
		local draft = designDraft :: any
		draft[slot] = math.clamp(draft[slot], 1, math.max(1, #options[slot]))
	end

	local base = bases[designDraft.baseIndex]
	local c = card(content, order)
	order += 1
	label(c, "<b>Nowy projekt</b>", 15)

	local function selector(title: string, value: string, count: number, onStep: (number) -> ())
		local r = row(c)
		button(r, "◀", count > 1, function()
			onStep(-1)
		end)
		button(r, "▶", count > 1, function()
			onStep(1)
		end)
		label(r, `{title}: <b>{value}</b>`, 14).Size = UDim2.new(0.7, 0, 0, 32)
	end
	local function step(index: number, delta: number, count: number): number
		return (index - 1 + delta) % math.max(count, 1) + 1
	end

	if base then
		selector("Model bazowy", base.name, #bases, function(delta)
			designDraft.baseIndex = step(designDraft.baseIndex, delta, #bases)
			GameUI.render()
		end)
	end
	local chosen: { [string]: Types.Component } = {}
	local slotTitles = { naped = "Napęd", awionika = "Awionika", konstrukcja = "Konstrukcja" }
	for _, slot in draftKeys do
		local list = options[slot]
		local draft = designDraft :: any
		local component = list[draft[slot]]
		if component then
			chosen[slot] = component
			selector(slotTitles[slot], component.name, #list, function(delta)
				draft[slot] = step(draft[slot], delta, #list)
				GameUI.render()
			end)
		end
	end

	if base and chosen.naped and chosen.awionika and chosen.konstrukcja then
		local design: Types.Design = {
			id = "podglad",
			baseModelId = base.id,
			naped = chosen.naped.id,
			awionika = chosen.awionika.id,
			konstrukcja = chosen.konstrukcja.id,
			createdAt = 0,
		}
		local spec = Products.designSpec(design)
		if spec then
			label(
				c,
				`{spec.name}: jakość {spec.quality >= 0 and "+" or ""}{spec.quality} · czas {Format.duration(
					spec.buildTime
				)} (baza {Format.duration(base.buildTime)}) · materiały {Format.money(
					spec.materialCost
				)} · cena {Format.money(spec.basePrice)}`,
				13,
				COLORS.muted
			)
			local cost = Products.designCost(base)
			local valid = not Products.isAllStandard(design)
				and not Products.duplicate(profile, design)
				and #profile.designs < Config.MAX_DESIGNS
			local r = row(c)
			button(
				r,
				`Zaprojektuj ({Format.money(cost)})`,
				valid and Economy.canSpend(profile, cost),
				function()
					ClientState.request(
						"CreateDesign",
						design.baseModelId,
						design.naped,
						design.awionika,
						design.konstrukcja
					)
				end,
				COLORS.good
			)
		end
	end

	heading(`Twoje projekty ({#profile.designs}/{Config.MAX_DESIGNS})`, order)
	order += 1
	for _, design in profile.designs do
		local spec = Products.designSpec(design)
		if spec then
			local dc = card(content, order)
			order += 1
			label(
				dc,
				`<b>{spec.name}</b> — {CATEGORY_LABEL[spec.category]}, jakość {spec.quality}`,
				14
			)
			label(
				dc,
				`Czas {Format.duration(spec.buildTime)} · materiały {Format.money(
					spec.materialCost
				)} · cena {Format.money(spec.basePrice)}. Pasuje do kontraktów na model bazowy, płacą +{math.max(
					0,
					spec.quality
				)}%.`,
				13,
				COLORS.muted
			)
		end
	end
end

local function renderTenders(profile: Profile)
	local order = 1
	heading("Otwarte przetargi", order)
	order += 1
	if #profile.tenders == 0 then
		label(
			content,
			"Brak otwartych przetargów. Nowe ogłaszane są co kilka minut.",
			14,
			COLORS.muted
		).LayoutOrder =
			order
		order += 1
	end
	for _, tender in profile.tenders do
		local customer = Catalog.Customers[tender.customerId]
		local model = Catalog.Models[tender.modelId]
		if customer and model then
			local c = card(content, order)
			order += 1
			label(c, `<b>{customer.name}</b>  ({customer.region})`, 15)
			label(
				c,
				`{tender.quantity} × {model.name} · cena maks. {Format.money(tender.maxUnitPrice)}/szt. · realizacja {Format.duration(
					tender.duration
				)}`,
				14
			)
			local yourBid = if tender.bid
				then `Twoja oferta: <b>{Format.money(tender.bid)}</b>/szt.`
				else "Nie złożyłeś jeszcze oferty."
			label(
				c,
				`{yourBid} Wygrywa najlepszy bilans ceny, reputacji i jakości projektu.`,
				13,
				COLORS.muted
			)
			local status = label(c, "", 13, COLORS.warn)
			table.insert(timers, {
				label = status,
				bar = nil,
				finishAt = tender.closesAt,
				total = Config.TENDER_OPEN_SECONDS,
				prefix = "Zamknięcie za ",
			})
			local minBid = Tenders.minBid(model)
			local draft = bidDrafts[tender.id] or tender.bid or math.floor(model.basePrice * 1.2)
			draft = math.clamp(draft, minBid, tender.maxUnitPrice)
			bidDrafts[tender.id] = draft
			local r = row(c)
			local function adjust(share: number)
				local value = bidDrafts[tender.id] or draft
				bidDrafts[tender.id] = math.clamp(
					math.floor(value + model.basePrice * share),
					minBid,
					tender.maxUnitPrice
				)
				GameUI.render()
			end
			button(r, "−10%", draft > minBid, function()
				adjust(-0.1)
			end)
			button(r, "−1%", draft > minBid, function()
				adjust(-0.01)
			end)
			label(r, Format.money(draft), 14, COLORS.text, true).Size = UDim2.new(0, 110, 0, 32)
			button(r, "+1%", draft < tender.maxUnitPrice, function()
				adjust(0.01)
			end)
			button(r, "+10%", draft < tender.maxUnitPrice, function()
				adjust(0.1)
			end)
			button(r, "Złóż ofertę", true, function()
				ClientState.request("PlaceBid", tender.id, bidDrafts[tender.id] or draft)
			end, COLORS.good)
		end
	end

	-- Ranking firm: gracz na tle rywali.
	heading("Ranking producentów", order)
	order += 1
	type Entry = { name: string, value: number, reputation: number, won: number, isPlayer: boolean }
	local entries: { Entry } = {
		{
			name = "Twoja firma",
			value = Economy.companyValue(profile),
			reputation = profile.reputation,
			won = profile.stats.tendersWon,
			isPlayer = true,
		},
	}
	for _, rival in Catalog.RivalList do
		local state = profile.rivals[rival.id]
		if state then
			table.insert(entries, {
				name = `{rival.name} ({rival.region})`,
				value = state.value,
				reputation = state.reputation,
				won = state.tendersWon,
				isPlayer = false,
			})
		end
	end
	table.sort(entries, function(a, b)
		return a.value > b.value
	end)
	local c = card(content, order)
	for place, entry in entries do
		local text =
			`{place}. {entry.name} — {Format.money(entry.value)} · ★ {entry.reputation} · przetargi: {entry.won}`
		label(
			c,
			if entry.isPlayer then `<b>{text}</b>` else text,
			14,
			if entry.isPlayer then COLORS.good else nil
		)
	end
end

local function renderBank(profile: Profile)
	local order = 1
	local limit = Finance.creditLimit(profile)
	local debt = Finance.debt(profile)
	local available = Finance.available(profile)
	heading("Bank", order)
	order += 1
	local summary = card(content, order)
	order += 1
	label(
		summary,
		`Limit kredytowy: <b>{Format.money(limit)}</b>  ·  zadłużenie: <b>{Format.money(debt)}</b>  ·  dostępne: <b>{Format.money(
			available
		)}</b>`,
		15
	)
	label(
		summary,
		`Limit rośnie z wartością fabryk i reputacją; reputacja obniża też oprocentowanie. Raty ({Format.money(
			Finance.monthlyPayments(profile)
		)}) pobierane są co {Config.UPKEEP_INTERVAL} s razem z utrzymaniem — jeśli zabraknie pieniędzy, tracisz {Config.LOAN_LATE_REPUTATION} reputacji za każdą ratę.`,
		13,
		COLORS.muted
	)
	if #profile.loans > 0 then
		local nextLabel = label(summary, "", 13, COLORS.warn)
		table.insert(timers, {
			label = nextLabel,
			bar = nil,
			finishAt = profile.lastUpkeepAt + Config.UPKEEP_INTERVAL,
			total = Config.UPKEEP_INTERVAL,
			prefix = "Najbliższa rata za ",
		})
	end

	-- Aktywne kredyty
	if #profile.loans > 0 then
		heading(`Twoje kredyty ({#profile.loans}/{Config.MAX_LOANS})`, order)
		order += 1
		for _, loan in profile.loans do
			local product = Catalog.LoanProducts[loan.productId]
			local c = card(content, order)
			order += 1
			label(
				c,
				`<b>{product and product.name or "Kredyt"}</b>  ·  {Format.money(loan.principal)}`,
				15
			)
			label(
				c,
				`Do spłaty: {Format.money(loan.remaining)}  ·  rata {Format.money(
					loan.installment
				)}  ·  zostało rat: {loan.periodsLeft}  ·  {Format.rate(loan.rate)}/mies.`,
				14
			)
			local cost = Finance.repayCost(loan)
			local r = row(c)
			button(r, `Spłać całość ({Format.money(cost)})`, profile.money >= cost, function()
				ClientState.request("RepayLoan", loan.id)
			end, COLORS.warn)
		end
	end

	-- Oferty
	heading("Oferty kredytów", order)
	order += 1
	local canBorrow = #profile.loans < Config.MAX_LOANS and profile.money >= 0
	for _, product in Catalog.LoanProductList do
		local c = card(content, order)
		order += 1
		local rate = Finance.rate(profile, product)
		label(c, `<b>{product.name}</b>`, 15)
		label(c, product.description, 13, COLORS.muted)
		local maxAmount = math.min(product.maxAmount, available)
		maxAmount = math.floor(maxAmount / Config.LOAN_STEP) * Config.LOAN_STEP
		if maxAmount < product.minAmount then
			label(
				c,
				`Od {Format.money(product.minAmount)} · {product.periods} rat · {Format.rate(rate)}/mies. — za mały limit kredytowy.`,
				13,
				COLORS.muted
			)
			continue
		end
		local draft =
			math.clamp(loanDrafts[product.id] or product.minAmount, product.minAmount, maxAmount)
		loanDrafts[product.id] = draft
		local installment = Finance.installment(draft, rate, product.periods)
		label(
			c,
			`{product.periods} rat po {Format.money(installment)} · {Format.rate(rate)}/mies. · łącznie oddasz ok. {Format.money(
				installment * product.periods
			)}`,
			14
		)
		local r = row(c)
		local function adjust(delta: number)
			local value = (loanDrafts[product.id] or draft) + delta
			loanDrafts[product.id] = math.clamp(value, product.minAmount, maxAmount)
			GameUI.render()
		end
		local bigStep = math.max(
			Config.LOAN_STEP,
			math.floor(product.maxAmount / 10 / Config.LOAN_STEP) * Config.LOAN_STEP
		)
		button(r, "−−", draft > product.minAmount, function()
			adjust(-bigStep)
		end)
		button(r, "−", draft > product.minAmount, function()
			adjust(-Config.LOAN_STEP)
		end)
		label(r, Format.money(draft), 14, COLORS.text, true).Size = UDim2.new(0, 120, 0, 32)
		button(r, "+", draft < maxAmount, function()
			adjust(Config.LOAN_STEP)
		end)
		button(r, "++", draft < maxAmount, function()
			adjust(bigStep)
		end)
		button(r, "Weź kredyt", canBorrow, function()
			ClientState.request("TakeLoan", product.id, loanDrafts[product.id] or draft)
		end, COLORS.good)
	end
	if profile.money < 0 then
		label(content, "Bank nie pożycza firmom z ujemnym saldem.", 13, COLORS.bad).LayoutOrder =
			order
	end
end

local function renderTrophies(profile: Profile)
	local total = #Catalog.AchievementList
	heading(`Osiągnięcia: {Achievements.unlockedCount(profile)}/{total}`, 1)
	label(
		content,
		"Cele zdobywasz same, grając. Za każdy dostajesz jednorazową nagrodę.",
		13,
		COLORS.muted
	).LayoutOrder =
		2
	-- Najpierw niezdobyte (od najbliższych celu), potem zdobyte.
	type Item = { achievement: Types.Achievement, ratio: number, done: boolean }
	local items: { Item } = {}
	for _, achievement in Catalog.AchievementList do
		local done = Achievements.isUnlocked(profile, achievement)
		local ratio =
			math.clamp(Achievements.progress(profile, achievement) / achievement.target, 0, 1)
		table.insert(items, { achievement = achievement, ratio = ratio, done = done })
	end
	table.sort(items, function(a, b)
		if a.done ~= b.done then
			return not a.done
		end
		if a.ratio ~= b.ratio then
			return a.ratio > b.ratio
		end
		return a.achievement.name < b.achievement.name
	end)
	local order = 3
	for _, item in items do
		local achievement = item.achievement
		local c = card(content, order)
		order += 1
		local reward = Format.money(achievement.rewardMoney)
			.. (
				if achievement.rewardReputation > 0
					then `  ·  ★ {achievement.rewardReputation}`
					else ""
			)
		if item.done then
			label(c, `🏆 <b>{achievement.name}</b>`, 15, COLORS.good)
			label(c, `{achievement.description}  ·  nagroda odebrana: {reward}`, 13, COLORS.muted)
		else
			label(c, `<b>{achievement.name}</b>`, 15)
			local current =
				math.min(Achievements.progress(profile, achievement), achievement.target)
			local shown = if achievement.kind == "revenue"
				then `{Format.money(current)} / {Format.money(achievement.target)}`
				else `{current} / {achievement.target}`
			label(
				c,
				`{achievement.description}  ·  {shown}  ·  nagroda: {reward}`,
				13,
				COLORS.muted
			)
			local bar = progressBar(c)
			bar.Size = UDim2.new(item.ratio, 0, 1, 0)
		end
	end
end

local function renderWarehouse(profile: Profile)
	local used = Production.warehouseUsed(profile)
	local capacity = Production.warehouseCapacity(profile)
	heading(`Magazyn: {used}/{capacity} miejsc`, 1)
	local order = 2
	local any = false
	local items: { { spec: Spec, count: number } } = {}
	for productId, count in profile.inventory do
		local spec = Products.spec(profile, productId)
		if spec and count > 0 then
			table.insert(items, { spec = spec, count = count })
		end
	end
	table.sort(items, function(a, b)
		return a.spec.name < b.spec.name
	end)
	for _, item in items do
		local model = item.spec
		local count = item.count
		do
			any = true
			local c = card(content, order)
			order += 1
			local price = Economy.marketUnitPrice(profile, model)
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
	label(
		c,
		`Kredyty spłacone: {profile.stats.loansRepaid}  ·  spóźnione raty: {profile.stats.latePayments}  ·  wydarzenia rynkowe: {profile.stats.eventsSeen}`,
		14
	)
	label(c, `Osiągnięcia: {Achievements.unlockedCount(profile)}/{#Catalog.AchievementList}`, 14)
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

-- Baner bieżącego wydarzenia rynkowego, widoczny nad każdą zakładką.
local function renderEventBanner(profile: Profile)
	local event = Events.current(profile)
	local active = profile.event
	if not event or not active then
		return
	end
	local good = Events.isGood(event)
	local c = card(content, 0)
	c.BackgroundColor3 = if good then Color3.fromRGB(30, 80, 60) else Color3.fromRGB(90, 45, 45)
	label(c, `⚡ <b>{event.name}</b>`, 16, if good then COLORS.good else COLORS.bad)
	label(c, event.description, 13, COLORS.text)
	local status = label(c, "", 13, COLORS.muted)
	table.insert(timers, {
		label = status,
		bar = progressBar(c),
		finishAt = active.endsAt,
		total = event.duration,
		prefix = "Koniec za ",
	})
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
	local debt = Finance.debt(profile)
	local debtText = if debt > 0 then `  ·  Dług {Format.money(debt)}` else ""
	local currentEvent = Events.current(profile)
	if currentEvent then
		debtText ..= `  ·  ⚡ {currentEvent.name}`
	end
	topLabels.info.Text = `{hq and hq.name or "Brak siedziby"}  ·  {warehouse}{debtText}{saving}`

	onboarding.Visible = profile.hq == nil
	if profile.hq == nil then
		renderOnboarding(profile)
		return
	end

	for tab, btn in tabButtons do
		btn.BackgroundColor3 = if tab == currentTab then COLORS.accent else COLORS.button
	end
	local trophiesButton = tabButtons["trofea" :: Tab]
	if trophiesButton then
		trophiesButton.Text =
			`Osiągnięcia {Achievements.unlockedCount(profile)}/{#Catalog.AchievementList}`
	end

	clearContent()
	renderEventBanner(profile)
	if currentTab == "fabryki" then
		renderFactories(profile)
	elseif currentTab == "produkcja" then
		renderProduction(profile)
	elseif currentTab == "kontrakty" then
		renderContracts(profile)
	elseif currentTab == "przetargi" then
		renderTenders(profile)
	elseif currentTab == "badania" then
		renderResearch(profile)
	elseif currentTab == "bank" then
		renderBank(profile)
	elseif currentTab == "trofea" then
		renderTrophies(profile)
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
	-- Pasek zakładek przewijany w poziomie (na wąskich ekranach się nie mieści).
	local tabs: ScrollingFrame = make("ScrollingFrame", {
		Parent = main,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		Position = UDim2.new(0, 10, 0, 72),
		Size = UDim2.new(1, -20, 0, 38),
		CanvasSize = UDim2.new(0, 0, 0, 0),
		AutomaticCanvasSize = Enum.AutomaticSize.X,
		ScrollingDirection = Enum.ScrollingDirection.X,
		ScrollBarThickness = 3,
	}, { hlist(6) })
	local tabDefs: { { id: Tab, text: string } } = {
		{ id = "produkcja", text = "Produkcja" },
		{ id = "kontrakty", text = "Kontrakty" },
		{ id = "przetargi", text = "Przetargi" },
		{ id = "badania", text = "Badania" },
		{ id = "fabryki", text = "Fabryki" },
		{ id = "bank", text = "Bank" },
		{ id = "trofea", text = "Osiągnięcia" },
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
