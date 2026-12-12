--!strict
-- Bank: zaciąganie i wcześniejsza spłata kredytów. Raty pobiera Company
-- razem z utrzymaniem (Finance.charge), więc tu są tylko akcje gracza.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Catalog = require(ReplicatedStorage.Shared.Catalog)
local Config = require(ReplicatedStorage.Shared.Config)
local Finance = require(ReplicatedStorage.Shared.Logic.Finance)
local Format = require(ReplicatedStorage.Shared.Format)
local Types = require(ReplicatedStorage.Shared.Types)
local Validate = require(ReplicatedStorage.Shared.Logic.Validate)

local Net = require(script.Parent.Net)
local PlayerData = require(script.Parent.PlayerData)
local StateSync = require(script.Parent.StateSync)

type ActionResult = Types.ActionResult

local Bank = {}

local function fail(message: string): ActionResult
	return Net.result(false, message)
end

local function done(player: Player, message: string): ActionResult
	StateSync.markDirty(player)
	return Net.result(true, message)
end

local function takeLoan(player: Player, rawProductId: unknown, rawAmount: unknown): ActionResult
	local productId = Validate.id(rawProductId)
	local amount = Validate.int(rawAmount, Config.LOAN_STEP, Config.CREDIT_CAP)
	if not productId or not amount then
		return fail("Nieprawidłowy wniosek kredytowy.")
	end
	local product = Catalog.LoanProducts[productId]
	if not product then
		return fail("Nieznana oferta kredytu.")
	end
	local profile = PlayerData.get(player)
	if not profile then
		return fail("Dane jeszcze się wczytują.")
	end
	local refusal = Finance.refusal(profile, product, amount)
	if refusal then
		return fail(refusal)
	end

	local loan = Finance.newLoan(profile, product, amount, `b{profile.nextId}`, os.time())
	profile.nextId += 1
	table.insert(profile.loans, loan)
	profile.money += amount
	return done(
		player,
		`{product.name}: wypłacono {Format.money(amount)}. Rata {Format.money(loan.installment)} × {loan.periodsLeft}.`
	)
end

local function repayLoan(player: Player, rawLoanId: unknown): ActionResult
	local loanId = Validate.id(rawLoanId)
	if not loanId then
		return fail("Nieprawidłowy kredyt.")
	end
	local profile = PlayerData.get(player)
	if not profile then
		return fail("Dane jeszcze się wczytują.")
	end
	local loan, index = Finance.find(profile, loanId)
	if not loan or not index then
		return fail("Nie masz takiego kredytu.")
	end
	local cost = Finance.repayCost(loan)
	if profile.money < cost then
		return fail(`Brakuje środków: spłata kosztuje {Format.money(cost)}.`)
	end
	profile.money -= cost
	table.remove(profile.loans, index)
	profile.stats.loansRepaid += 1
	return done(player, `Kredyt spłacony przed terminem za {Format.money(cost)}.`)
end

function Bank.init()
	Net.action("TakeLoan", 0.5, 2, takeLoan)
	Net.action("RepayLoan", 1, 3, repayLoan)
end

return Bank
