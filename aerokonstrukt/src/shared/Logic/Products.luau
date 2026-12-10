--!strict
-- Produkty: modele z katalogu i własne projekty gracza sprowadzone do jednej
-- specyfikacji (Spec), z której korzysta produkcja, magazyn, rynek i kontrakty.

local Catalog = require("../Catalog")
local Config = require("../Config")
local Research = require("./Research")
local Types = require("../Types")

type Profile = Types.Profile
type Design = Types.Design
type Spec = Types.Spec
type Model = Types.Model
type Component = Types.Component
type Slot = Types.Slot

local Products = {}

local SLOTS: { Slot } = { "naped", "awionika", "konstrukcja" }
Products.SLOTS = table.freeze(SLOTS)

local function modelSpec(model: Model): Spec
	return {
		id = model.id,
		name = model.name,
		category = model.category,
		baseModelId = model.id,
		buildTime = model.buildTime,
		materialCost = model.materialCost,
		basePrice = model.basePrice,
		size = model.size,
		quality = 0,
		isDesign = false,
	}
end

local function designComponents(design: Design): { Component }?
	local naped = Catalog.Components[design.naped]
	local awionika = Catalog.Components[design.awionika]
	local konstrukcja = Catalog.Components[design.konstrukcja]
	if not naped or not awionika or not konstrukcja then
		return nil
	end
	if
		naped.slot ~= "naped"
		or awionika.slot ~= "awionika"
		or konstrukcja.slot ~= "konstrukcja"
	then
		return nil
	end
	return { naped, awionika, konstrukcja }
end

-- Specyfikacja projektu: model bazowy zmodyfikowany przez podzespoły.
function Products.designSpec(design: Design): Spec?
	local base = Catalog.Models[design.baseModelId]
	local components = designComponents(design)
	if not base or not components then
		return nil
	end
	local costMult, timeMult, quality = 1, 1, 0
	local code = ""
	for _, component in components do
		costMult *= component.costMult
		timeMult *= component.timeMult
		quality += component.quality
		code ..= component.code
	end
	return {
		id = design.id,
		name = if code ~= "" then `{base.name} {code}` else base.name,
		category = base.category,
		baseModelId = base.id,
		buildTime = math.max(1, math.ceil(base.buildTime * timeMult)),
		materialCost = math.ceil(base.materialCost * costMult),
		basePrice = math.floor(base.basePrice * (1 + quality / 100)),
		size = base.size,
		quality = quality,
		isDesign = true,
	}
end

function Products.findDesign(profile: Profile, id: string): Design?
	for _, design in profile.designs do
		if design.id == id then
			return design
		end
	end
	return nil
end

-- Specyfikacja dowolnego produktu gracza (model z katalogu albo projekt).
function Products.spec(profile: Profile, productId: string): Spec?
	local model = Catalog.Models[productId]
	if model then
		return modelSpec(model)
	end
	local design = Products.findDesign(profile, productId)
	return if design then Products.designSpec(design) else nil
end

-- Czy gracz może produkować dany produkt (reputacja dla modelu bazowego).
function Products.isUnlocked(profile: Profile, spec: Spec): boolean
	local base = Catalog.Models[spec.baseModelId]
	return base ~= nil and profile.reputation >= base.requiredReputation
end

-- Wszystkie produkty dostępne do produkcji, w kolejności katalogu, projekty za modelem bazowym.
function Products.available(profile: Profile): { Spec }
	local list = {}
	for _, model in Catalog.ModelList do
		if profile.reputation >= model.requiredReputation then
			table.insert(list, modelSpec(model))
			for _, design in profile.designs do
				if design.baseModelId == model.id then
					local spec = Products.designSpec(design)
					if spec then
						table.insert(list, spec)
					end
				end
			end
		end
	end
	return list
end

function Products.componentUnlocked(profile: Profile, component: Component): boolean
	return component.requiresTech == nil or Research.isDone(profile, component.requiresTech)
end

function Products.designCost(model: Model): number
	return math.ceil(Config.DESIGN_COST_BASE + model.basePrice * Config.DESIGN_COST_SHARE)
end

-- Czy taki sam projekt już istnieje (te same podzespoły na tej samej bazie).
function Products.duplicate(profile: Profile, candidate: Design): boolean
	for _, design in profile.designs do
		if
			design.baseModelId == candidate.baseModelId
			and design.naped == candidate.naped
			and design.awionika == candidate.awionika
			and design.konstrukcja == candidate.konstrukcja
		then
			return true
		end
	end
	return false
end

function Products.isAllStandard(design: Design): boolean
	return design.naped == Catalog.DEFAULT_COMPONENTS.naped
		and design.awionika == Catalog.DEFAULT_COMPONENTS.awionika
		and design.konstrukcja == Catalog.DEFAULT_COMPONENTS.konstrukcja
end

return table.freeze(Products)
