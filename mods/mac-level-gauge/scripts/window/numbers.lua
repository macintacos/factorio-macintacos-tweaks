-- Numbers in the text fields of the window.

local numbers = {}

local SUFFIXES = { k = 1e3, K = 1e3, m = 1e6, M = 1e6, g = 1e9, G = 1e9 }

--- Reads what the game's own number fields take: formulas, and k, M and G for thousands, millions and billions.
---@param text string
---@return number? number nil for anything that isn't one, which includes an empty field
function numbers.parse(text)
  local is_number, number = pcall(helpers.evaluate_expression, text, SUFFIXES)
  if is_number and number == number and math.abs(number) ~= math.huge then
    return number
  end
  return nil
end

return numbers
