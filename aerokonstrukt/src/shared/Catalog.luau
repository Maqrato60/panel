--!strict
-- Katalog gry: lokalizacje fabryk, modele i klienci. Dane są zamrożone; serwer
-- czyta ceny i parametry wyłącznie stąd, nigdy z argumentów klienta.

local Types = require("./Types")

type Location = Types.Location
type Model = Types.Model
type Customer = Types.Customer

local function freezeAll<T>(list: { T }): { T }
	for _, item in list do
		table.freeze(item :: any)
	end
	return table.freeze(list)
end

local LocationListRaw: { Location } = {
	{
		id = "rzeszow",
		name = "Rzeszów – Dolina Lotnicza",
		region = "PL",
		description = "Doświadczeni inżynierowie lotniczy i rozsądne płace. Solidny wybór na start.",
		buildCost = 150_000,
		laborMult = 0.8,
		speedMult = 1.1,
		materialMult = 1.0,
		taxRate = 0.19,
		maxLines = 4,
	},
	{
		id = "gdansk",
		name = "Gdańsk – Port Północny",
		region = "PL",
		description = "Port morski obniża koszty materiałów. Produkcja w normalnym tempie.",
		buildCost = 120_000,
		laborMult = 0.85,
		speedMult = 1.0,
		materialMult = 0.9,
		taxRate = 0.19,
		maxLines = 3,
	},
	{
		id = "ostrawa",
		name = "Ostrawa – Śląsk Przemysłowy",
		region = "CZ",
		description = "Tanie hale i niskie płace, ale wolniejsza produkcja.",
		buildCost = 100_000,
		laborMult = 0.7,
		speedMult = 0.9,
		materialMult = 1.05,
		taxRate = 0.21,
		maxLines = 3,
	},
	{
		id = "kowno",
		name = "Kowno – Strefa Bałtycka",
		region = "LT",
		description = "Najtańsza budowa i najniższe podatki. Mało miejsca na linie.",
		buildCost = 80_000,
		laborMult = 0.6,
		speedMult = 0.85,
		materialMult = 1.1,
		taxRate = 0.15,
		maxLines = 2,
	},
	{
		id = "lyon",
		name = "Lyon – Zagłębie Rodanu",
		region = "FR",
		description = "Szybka, precyzyjna produkcja. Wyższe płace i podatki.",
		buildCost = 220_000,
		laborMult = 1.2,
		speedMult = 1.25,
		materialMult = 1.0,
		taxRate = 0.25,
		maxLines = 5,
	},
	{
		id = "monachium",
		name = "Monachium – Bawarski Klaster",
		region = "DE",
		description = "Najszybsze linie i najwięcej miejsca. Drogo w budowie i utrzymaniu.",
		buildCost = 260_000,
		laborMult = 1.35,
		speedMult = 1.3,
		materialMult = 0.95,
		taxRate = 0.30,
		maxLines = 6,
	},
}
local LocationList = freezeAll(LocationListRaw)

local ModelListRaw: { Model } = {
	{
		id = "wrobel",
		name = "Wróbel R1",
		category = "dron",
		description = "Lekki dron rekreacyjny z kamerą. Szybki w produkcji, niska marża.",
		buildTime = 20,
		materialCost = 1_200,
		basePrice = 2_600,
		requiredReputation = 0,
		size = 1,
	},
	{
		id = "pelikan",
		name = "Pelikan D4",
		category = "dron",
		description = "Dron dostawczy do 5 kg ładunku. Chętnie kupowany przez firmy kurierskie.",
		buildTime = 45,
		materialCost = 6_000,
		basePrice = 12_500,
		requiredReputation = 0,
		size = 1,
	},
	{
		id = "zuraw",
		name = "Żuraw AG-8",
		category = "dron",
		description = "Dron rolniczy do oprysków i mapowania pól.",
		buildTime = 70,
		materialCost = 14_000,
		basePrice = 29_000,
		requiredReputation = 50,
		size = 2,
	},
	{
		id = "sokol",
		name = "Sokół P-12",
		category = "dron",
		description = "Długodystansowy dron patrolowy dla służb i inspekcji infrastruktury.",
		buildTime = 120,
		materialCost = 38_000,
		basePrice = 82_000,
		requiredReputation = 150,
		size = 2,
	},
	{
		id = "osa",
		name = "Osa H-1",
		category = "helikopter",
		description = "Lekki dwumiejscowy śmigłowiec szkolno-turystyczny.",
		buildTime = 200,
		materialCost = 95_000,
		basePrice = 210_000,
		requiredReputation = 220,
		size = 3,
	},
	{
		id = "jaskolka",
		name = "Jaskółka T-2",
		category = "samolot",
		description = "Dwumiejscowy samolot szkolny dla aeroklubów i szkół lotniczych.",
		buildTime = 240,
		materialCost = 120_000,
		basePrice = 260_000,
		requiredReputation = 300,
		size = 4,
	},
	{
		id = "kondor",
		name = "Kondor H-6",
		category = "helikopter",
		description = "Średni śmigłowiec ratowniczy i transportowy dla służb medycznych.",
		buildTime = 400,
		materialCost = 380_000,
		basePrice = 840_000,
		requiredReputation = 420,
		size = 5,
	},
	{
		id = "albatros",
		name = "Albatros J-7",
		category = "samolot",
		description = "Odrzutowiec dyspozycyjny na 8 pasażerów. Prestiż i ogromne kontrakty.",
		buildTime = 480,
		materialCost = 520_000,
		basePrice = 1_150_000,
		requiredReputation = 550,
		size = 6,
	},
	{
		id = "orlik",
		name = "Orlik R-40",
		category = "samolot",
		description = "Turbośmigłowy samolot regionalny na 40 pasażerów. Szczyt możliwości fabryki.",
		buildTime = 900,
		materialCost = 1_600_000,
		basePrice = 3_400_000,
		requiredReputation = 750,
		size = 10,
	},
}
local ModelList = freezeAll(ModelListRaw)

local CustomerListRaw: { Customer } = {
	{
		id = "poczta",
		name = "Poczta Krajowa Ekspres",
		region = "PL",
		interests = { "pelikan", "wrobel" },
		minReputation = 0,
	},
	{
		id = "nebula",
		name = "Nebula Toys",
		region = "DE",
		interests = { "wrobel" },
		minReputation = 0,
	},
	{
		id = "kadr",
		name = "Studio Filmowe Kadr",
		region = "PL",
		interests = { "wrobel", "sokol" },
		minReputation = 0,
	},
	{
		id = "baltcargo",
		name = "BaltCargo Logistics",
		region = "LT",
		interests = { "pelikan", "zuraw" },
		minReputation = 0,
	},
	{
		id = "klos",
		name = "AgroSpółdzielnia Kłos",
		region = "PL",
		interests = { "zuraw" },
		minReputation = 40,
	},
	{
		id = "vinea",
		name = "Winnice Vinea",
		region = "FR",
		interests = { "zuraw", "wrobel" },
		minReputation = 40,
	},
	{
		id = "straz",
		name = "Straż Graniczna Regionu Śląsk",
		region = "CZ",
		interests = { "sokol", "pelikan" },
		minReputation = 120,
	},
	{
		id = "aeroklub",
		name = "Aeroklub Rodański",
		region = "FR",
		interests = { "jaskolka", "wrobel" },
		minReputation = 250,
	},
	{
		id = "lpr",
		name = "Ratownictwo Lotnicze Bałtyk",
		region = "LT",
		interests = { "kondor", "osa" },
		minReputation = 200,
	},
	{
		id = "panorama",
		name = "Panorama Lotów Widokowych",
		region = "CZ",
		interests = { "osa", "wrobel" },
		minReputation = 200,
	},
	{
		id = "regiolot",
		name = "RegioLot Linie Lotnicze",
		region = "PL",
		interests = { "orlik", "jaskolka" },
		minReputation = 650,
	},
	{
		id = "hanse",
		name = "Hanse Executive Charter",
		region = "DE",
		interests = { "albatros", "kondor", "jaskolka" },
		minReputation = 450,
	},
}
local CustomerList = freezeAll(CustomerListRaw)

local function indexById<T>(list: { T }): { [string]: T }
	local map: { [string]: T } = {}
	for _, item in list do
		map[(item :: any).id] = item
	end
	return table.freeze(map)
end

return table.freeze({
	LocationList = LocationList,
	ModelList = ModelList,
	CustomerList = CustomerList,
	Locations = indexById(LocationList),
	Models = indexById(ModelList),
	Customers = indexById(CustomerList),
})
