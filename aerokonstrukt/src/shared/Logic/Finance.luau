--!strict
-- Czysta logika banku: limit kredytowy, oprocentowanie, raty (annuitet) i spłaty.
-- Raty pobierane są co „miesiąc” gry razem z utrzymaniem fabryk.

local Catalog = require("../Catalog")
local Config = require("../Config")
local Types = require("../Types")

type Profile = Types.Profile
type Loan = Types.Loan
type LoanProduct = Types.LoanProduct

local Finance = {}

-- Oprocentowanie za „miesiąc” dla gracza: im wyższa reputacja, tym taniej.
function Finance.rate(profile: Profile, product: LoanProduct): number
	local trust = math.clamp(profile.reputation / Config.REPUTATION_MAX, 0, 1)
	local rate = product.rate * (1 - Config.LOAN_REPUTATION_DISCOUNT * trust)
	-- Zaokrąglenie do 0,01 p.p., żeby klient i serwer pokazywały to samo.
	return math.round(rate * 10_000) / 10_000
end

-- Stała rata kredytu (annuitet), zaokrąglona w górę do pełnych złotych.
function Finance.installment(amount: number, rate: number, periods: number): number
	if periods <= 0 then
		return amount
	end
	if rate <= 0 then
		return math.ceil(amount / periods)
	end
	return math.ceil(amount * rate / (1 - (1 + rate) ^ -periods))
end

-- Łączne zadłużenie (saldo kapitału wszystkich kredytów).
function Finance.debt(profile: Profile): number
	local total = 0
	for _, loan in profile.loans do
		total += loan.remaining
	end
	return total
end

-- Suma rat pobieranych w najbliższym „miesiącu”.
function Finance.monthlyPayments(profile: Profile): number
	local total = 0
	for _, loan in profile.loans do
		-- Ostatnia rata zamyka kredyt (saldo + odsetki), więc może różnić się od stałej.
		local due = Finance.periodDue(loan)
		total += if loan.periodsLeft <= 1 then due else math.min(loan.installment, due)
	end
	return total
end

-- Wartość majątku trwałego (fabryki i dodatkowe linie) — zabezpieczenie kredytu.
function Finance.assets(profile: Profile): number
	local value = 0
	for locationId, factory in profile.factories do
		local location = Catalog.Locations[locationId]
		if location then
			value += location.buildCost + Config.LINE_COST_BASE * math.max(0, #factory.lines - 1)
		end
	end
	return value
end

-- Maksymalne łączne zadłużenie, na jakie bank się zgodzi.
function Finance.creditLimit(profile: Profile): number
	if profile.hq == nil then
		return 0
	end
	local limit = Config.CREDIT_BASE
		+ Finance.assets(profile) * Config.CREDIT_ASSET_SHARE
		+ profile.reputation * Config.CREDIT_PER_REPUTATION
	limit = math.min(limit, Config.CREDIT_CAP)
	return math.floor(limit / Config.LOAN_STEP) * Config.LOAN_STEP
end

-- Kwota, którą gracz może jeszcze pożyczyć.
function Finance.available(profile: Profile): number
	return math.max(0, Finance.creditLimit(profile) - Finance.debt(profile))
end

-- Sprawdza, czy można zaciągnąć kredyt. Zwraca nil albo powód odmowy.
function Finance.refusal(profile: Profile, product: LoanProduct, amount: number): string?
	if profile.hq == nil then
		return "Najpierw załóż siedzibę firmy."
	end
	if #profile.loans >= Config.MAX_LOANS then
		return `Możesz mieć najwyżej {Config.MAX_LOANS} kredyty naraz.`
	end
	if amount % Config.LOAN_STEP ~= 0 then
		return "Nieprawidłowa kwota."
	end
	if amount < product.minAmount or amount > product.maxAmount then
		return "Kwota poza zakresem tej oferty."
	end
	if profile.money < 0 then
		return "Bank nie pożycza firmom z ujemnym saldem. Najpierw wyjdź na plus."
	end
	if amount > Finance.available(profile) then
		return "Kwota przekracza Twój limit kredytowy."
	end
	return nil
end

function Finance.newLoan(
	profile: Profile,
	product: LoanProduct,
	amount: number,
	id: string,
	now: number
): Loan
	local rate = Finance.rate(profile, product)
	return {
		id = id,
		productId = product.id,
		principal = amount,
		remaining = amount,
		rate = rate,
		installment = Finance.installment(amount, rate, product.periods),
		periodsLeft = product.periods,
		takenAt = now,
	}
end

-- Odsetki za bieżący „miesiąc”.
function Finance.interest(loan: Loan): number
	return math.ceil(loan.remaining * loan.rate)
end

-- Ile trzeba zapłacić, żeby zamknąć kredyt w tym „miesiącu” (saldo + odsetki).
function Finance.periodDue(loan: Loan): number
	return loan.remaining + Finance.interest(loan)
end

-- Koszt wcześniejszej spłaty całości: saldo + prowizja.
function Finance.repayCost(loan: Loan): number
	return loan.remaining + math.ceil(loan.remaining * Config.LOAN_EARLY_FEE)
end

-- Pobiera jedną ratę. Zwraca zapłaconą kwotę; po ostatniej racie saldo = 0.
function Finance.payInstallment(loan: Loan): number
	local interest = Finance.interest(loan)
	local payment: number
	if loan.periodsLeft <= 1 or loan.installment >= loan.remaining + interest then
		payment = loan.remaining + interest
		loan.remaining = 0
		loan.periodsLeft = 0
	else
		payment = loan.installment
		loan.remaining -= payment - interest
		loan.periodsLeft -= 1
	end
	return payment
end

export type ChargeResult = {
	paid: number,
	repaid: number, -- liczba kredytów spłaconych w całości
	late: number, -- raty, po których saldo firmy spadło poniżej zera
}

-- Pobiera raty za `periods` „miesięcy”. Bank ściąga raty nawet na minus,
-- ale każda rata, po której firma jest pod kreską, kosztuje reputację.
function Finance.charge(profile: Profile, periods: number): ChargeResult
	local result: ChargeResult = { paid = 0, repaid = 0, late = 0 }
	for _ = 1, periods do
		if #profile.loans == 0 then
			break
		end
		local active: { Loan } = {}
		for _, loan in profile.loans do
			local payment = Finance.payInstallment(loan)
			profile.money -= payment
			result.paid += payment
			if profile.money < 0 then
				result.late += 1
			end
			if loan.remaining <= 0 then
				result.repaid += 1
			else
				table.insert(active, loan)
			end
		end
		profile.loans = active
	end
	if result.late > 0 then
		profile.reputation =
			math.max(0, profile.reputation - Config.LOAN_LATE_REPUTATION * result.late)
		profile.stats.latePayments += result.late
	end
	profile.stats.loansRepaid += result.repaid
	return result
end

function Finance.find(profile: Profile, loanId: string): (Loan?, number?)
	for index, loan in profile.loans do
		if loan.id == loanId then
			return loan, index
		end
	end
	return nil, nil
end

return table.freeze(Finance)
