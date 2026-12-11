--!strict
-- Walidatory argumentów remote'ów. Każdy argument od klienta jest wrogi,
-- dopóki nie przejdzie tych sprawdzeń.

local Validate = {}

-- Liczba całkowita w zakresie [min, max]; odrzuca NaN i nieskończoności.
function Validate.int(value: unknown, min: number, max: number): number?
	if typeof(value) ~= "number" then
		return nil
	end
	local n = value :: number
	if n ~= n or n == math.huge or n == -math.huge then
		return nil
	end
	if n ~= math.floor(n) or n < min or n > max then
		return nil
	end
	return n
end

-- Krótki identyfikator: litery, cyfry, podkreślnik, maks. 32 znaki.
function Validate.id(value: unknown): string?
	if typeof(value) ~= "string" then
		return nil
	end
	local s = value :: string
	if #s == 0 or #s > 32 or not string.match(s, "^[%w_]+$") then
		return nil
	end
	return s
end

return table.freeze(Validate)
