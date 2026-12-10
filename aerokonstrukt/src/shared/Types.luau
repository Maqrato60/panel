--!strict
-- Wspólne typy. Wszystko, co przechodzi między serwerem a klientem
-- (migawka stanu, schemat profilu), jest zdefiniowane tutaj.

export type Category = "dron" | "helikopter" | "samolot"

export type Location = {
	id: string,
	name: string,
	region: string,
	description: string,
	buildCost: number,
	laborMult: number, -- mnożnik kosztów utrzymania (płace)
	speedMult: number, -- mnożnik szybkości produkcji (wyższy = szybciej)
	materialMult: number, -- mnożnik kosztów materiałów
	taxRate: number, -- podatek od przychodu ze sprzedaży
	maxLines: number,
}

export type Model = {
	id: string,
	name: string,
	category: Category,
	description: string,
	buildTime: number, -- sekundy na jedną sztukę przy speedMult = 1
	materialCost: number,
	basePrice: number,
	requiredReputation: number,
	size: number, -- miejsca w magazynie na sztukę
}

export type Customer = {
	id: string,
	name: string,
	region: string,
	interests: { string }, -- id modeli
	minReputation: number,
}

export type Line = {
	modelId: string?,
	queued: number, -- sztuki w kolejce, łącznie z tą w produkcji
	finishAt: number, -- os.time() końca bieżącej sztuki, 0 = bezczynna
	blocked: boolean?, -- true, gdy pełny magazyn wstrzymał linię
}

export type Factory = {
	lines: { Line },
	builtAt: number,
}

export type Contract = {
	id: string,
	customerId: string,
	modelId: string,
	quantity: number,
	delivered: number,
	unitPrice: number,
	advance: number, -- zaliczka wypłacana przy podpisaniu
	penalty: number, -- kara za niedotrzymanie terminu
	reputation: number, -- reputacja za wykonanie (i utracona przy porażce)
	duration: number, -- sekundy na realizację liczone od podpisania
	deadline: number, -- os.time() terminu (0 dla oferty)
	expiresAt: number, -- os.time() wygaśnięcia oferty
}

export type Stats = {
	unitsBuilt: number,
	revenue: number,
	contractsCompleted: number,
	contractsFailed: number,
}

export type Profile = {
	version: number,
	money: number,
	reputation: number,
	hq: string?, -- id lokalizacji pierwszej fabryki (siedziba)
	factories: { [string]: Factory },
	inventory: { [string]: number },
	offers: { Contract },
	contracts: { Contract },
	nextId: number,
	nextOfferRefreshAt: number,
	lastUpkeepAt: number,
	stats: Stats,
	createdAt: number,
}

-- Wynik każdej akcji zwracany klientowi.
export type ActionResult = {
	ok: boolean,
	message: string,
}

-- Migawka stanu wysyłana klientowi (profil + czas serwera).
export type Snapshot = {
	profile: Profile,
	serverTime: number,
	persistent: boolean, -- false, gdy dane nie będą zapisane (np. Studio bez API)
}

-- Abstrakcja generatora losowego, żeby czysta logika była testowalna poza Robloxem.
export type Rng = {
	nextInteger: (min: number, max: number) -> number,
	nextNumber: (min: number, max: number) -> number,
}

return nil
