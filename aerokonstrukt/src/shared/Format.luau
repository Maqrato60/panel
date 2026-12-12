--!strict
-- Formatowanie liczb i czasu do interfejsu.

local Format = {}

-- 1234567 -> "1 234 567 zł"
function Format.money(amount: number): string
	local negative = amount < 0
	local digits = tostring(math.floor(math.abs(amount)))
	local grouped = string.reverse((string.gsub(string.reverse(digits), "(%d%d%d)", "%1 ")))
	grouped = string.gsub(grouped, "^ ", "")
	return (if negative then "-" else "") .. grouped .. " zł"
end

-- 125 -> "2:05", 3725 -> "1:02:05"
function Format.duration(seconds: number): string
	local s = math.max(0, math.floor(seconds))
	local h = s // 3600
	local m = (s % 3600) // 60
	local rest = s % 60
	if h > 0 then
		return string.format("%d:%02d:%02d", h, m, rest)
	end
	return string.format("%d:%02d", m, rest)
end

function Format.percent(value: number): string
	return `{math.floor(value * 100 + 0.5)}%`
end

-- Procent z jednym miejscem po przecinku (oprocentowanie kredytów): 0.025 -> "2,5%".
function Format.rate(value: number): string
	local tenths = math.floor(value * 1000 + 0.5)
	local whole = tenths // 10
	local fraction = tenths % 10
	if fraction == 0 then
		return `{whole}%`
	end
	return `{whole},{fraction}%`
end

return table.freeze(Format)
