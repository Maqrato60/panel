--!strict
-- Wartości do strojenia rozgrywki. UWAGA: replikowane do klientów — nic tajnego,
-- a serwer nigdy nie ufa wartościom z tego pliku przysłanym przez klienta.

return table.freeze({
	-- Zapis danych
	AUTOSAVE_INTERVAL = 60,
	LOCK_STALE_SECONDS = 300, -- blokada sesji starsza niż to uznawana jest za porzuconą

	-- Start
	STARTING_MONEY = 300_000,
	FIRST_FACTORY_FREE = true,

	-- Produkcja
	MAX_QUEUE_PER_LINE = 50,
	MAX_ORDER_PER_REQUEST = 25,
	CANCEL_REFUND = 0.5, -- zwrot za materiały niewyprodukowanych sztuk
	LINE_COST_BASE = 50_000, -- koszt n-tej dodatkowej linii = baza * n * laborMult
	WAREHOUSE_PER_FACTORY = 30,

	-- Ekonomia
	UPKEEP_INTERVAL = 60, -- „miesiąc” gry w sekundach
	FACTORY_UPKEEP = 3_000,
	LINE_UPKEEP = 2_000,
	MARKET_SELL_FACTOR = 0.65,
	REGION_BONUS = 0.10, -- premia za dostawę do klienta w regionie, gdzie masz fabrykę

	-- Kontrakty
	MAX_OFFERS = 5,
	OFFER_REFRESH_SECONDS = 180,
	MAX_ACTIVE_CONTRACTS = 3,
	CONTRACT_SLOT_PER_REPUTATION = 200, -- +1 aktywny kontrakt co tyle reputacji
	MAX_ACTIVE_CONTRACTS_CAP = 8,
	ADVANCE_SHARE = 0.10,
	PENALTY_SHARE = 0.20,
	REPUTATION_MAX = 1000,

	-- Badania i projekty
	DESIGN_COST_BASE = 20_000,
	DESIGN_COST_SHARE = 0.2, -- + taki ułamek ceny bazowej modelu
	MAX_DESIGNS = 12,

	-- Konkurencja i przetargi
	RIVAL_TICK_SECONDS = 20,
	RIVAL_SNIPE_CHANCE = 0.06, -- szansa, że rywal przejmie ofertę przy każdym ticku
	TENDER_INTERVAL = 300,
	TENDER_OPEN_SECONDS = 150,
	MAX_OPEN_TENDERS = 2,
	TENDER_MIN_BID_SHARE = 0.7, -- minimalna oferta = taki ułamek ceny bazowej
	TENDER_MAX_PRICE_SHARE = 1.6,

	-- Symulacja
	TICK_SECONDS = 1,
})
