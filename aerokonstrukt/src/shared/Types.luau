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

-- Gniazda podzespołów w projekcie własnego modelu.
export type Slot = "naped" | "awionika" | "konstrukcja"

export type Component = {
	id: string,
	name: string,
	slot: Slot,
	code: string, -- skrót dopisywany do nazwy projektu
	description: string,
	costMult: number,
	timeMult: number,
	quality: number, -- punkty jakości (1 pkt = +1% ceny w kontraktach)
	requiresTech: string?,
}

export type TechEffect = {
	speed: number?, -- +x do szybkości produkcji (0.1 = +10%)
	material: number?, -- -x do kosztu materiałów (0.08 = -8%)
	warehouse: number?, -- dodatkowe miejsca magazynu na fabrykę
	contractSlots: number?, -- dodatkowe aktywne kontrakty
	designs: boolean?, -- odblokowuje biuro konstrukcyjne (projekty)
}

export type Tech = {
	id: string,
	name: string,
	branch: string,
	description: string,
	cost: number,
	duration: number,
	requires: { string },
	requiredReputation: number,
	effect: TechEffect,
}

export type Bonuses = {
	speed: number,
	material: number,
	warehouse: number,
	contractSlots: number,
	designs: boolean,
}

export type Design = {
	id: string,
	baseModelId: string,
	naped: string,
	awionika: string,
	konstrukcja: string,
	createdAt: number,
}

-- Produkt gotowy do produkcji: model z katalogu albo własny projekt.
export type Spec = {
	id: string,
	name: string,
	category: Category,
	baseModelId: string,
	buildTime: number,
	materialCost: number,
	basePrice: number,
	size: number,
	quality: number,
	isDesign: boolean,
}

export type Research = {
	techId: string,
	finishAt: number,
}

export type RivalInfo = {
	id: string,
	name: string,
	region: string,
	specialty: { Category },
	strength: number, -- 0..1, jak agresywnie zbija ceny
}

export type RivalState = {
	reputation: number,
	value: number,
	tendersWon: number,
}

export type Tender = {
	id: string,
	customerId: string,
	modelId: string, -- model bazowy (pasuje też własny projekt na tej bazie)
	quantity: number,
	maxUnitPrice: number,
	duration: number, -- czas realizacji po wygraniu
	closesAt: number,
	bid: number?, -- cena jednostkowa zaoferowana przez gracza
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

-- Wydarzenie rynkowe: chwilowa zmiana warunków (ceny, materiały, tempo produkcji).
export type EventEffect = {
	speed: number?, -- +x do szybkości produkcji (ujemne = wolniej)
	material: number?, -- -x do kosztu materiałów (ujemne = drożej)
	price: number?, -- mnożnik cen kontraktów i rynku (1.2 = +20%)
	category: Category?, -- jeśli ustawione, `price` dotyczy tylko tej kategorii
}

export type MarketEvent = {
	id: string,
	name: string,
	description: string,
	duration: number, -- sekundy
	weight: number, -- względna szansa wylosowania
	effect: EventEffect,
}

export type ActiveEvent = {
	id: string,
	endsAt: number,
}

-- Osiągnięcie: cel liczony z postępów firmy, z jednorazową nagrodą.
export type AchievementKind =
	"units"
	| "contracts"
	| "factories"
	| "tenders"
	| "research"
	| "designs"
	| "revenue"
	| "reputation"
	| "loansRepaid"
	| "events"

export type Achievement = {
	id: string,
	name: string,
	description: string,
	kind: AchievementKind,
	target: number,
	rewardMoney: number,
	rewardReputation: number,
}

-- Oferta kredytowa banku (katalog).
export type LoanProduct = {
	id: string,
	name: string,
	description: string,
	periods: number, -- liczba rat („miesięcy” gry)
	rate: number, -- oprocentowanie za „miesiąc” przy zerowej reputacji
	minAmount: number,
	maxAmount: number,
}

-- Zaciągnięty kredyt. Rata jest stała (annuitet), odsetki liczone od salda.
export type Loan = {
	id: string,
	productId: string,
	principal: number, -- kwota pożyczona
	remaining: number, -- saldo kapitału do spłaty
	rate: number, -- oprocentowanie za „miesiąc” ustalone przy podpisaniu
	installment: number, -- stała rata
	periodsLeft: number,
	takenAt: number,
}

export type Stats = {
	unitsBuilt: number,
	revenue: number,
	contractsCompleted: number,
	contractsFailed: number,
	tendersWon: number,
	loansRepaid: number,
	latePayments: number,
	eventsSeen: number,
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
	-- v2: badania, projekty, konkurencja
	research: { [string]: boolean },
	researching: Research?,
	designs: { Design },
	rivals: { [string]: RivalState },
	tenders: { Tender },
	nextTenderAt: number,
	lastRivalTickAt: number,
	-- v3: kredyty
	loans: { Loan },
	-- v4: wydarzenia rynkowe
	event: ActiveEvent?,
	lastEventId: string?,
	nextEventAt: number,
	-- v5: osiągnięcia (id -> os.time() zdobycia)
	achievements: { [string]: number },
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
