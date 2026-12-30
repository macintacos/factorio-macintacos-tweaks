--- Signals of the circuit network, and the numbers a wire can carry.

local signals = {}

local WILDCARDS =
  { ["signal-everything"] = true, ["signal-anything"] = true, ["signal-each"] = true }
local LEAST, MOST = -2147483648, 2147483647

-- Which prototypes a type of signal is about.
local PROTOTYPES = {
  item = "item",
  fluid = "fluid",
  virtual = "virtual_signal",
  entity = "entity",
  recipe = "recipe",
  quality = "quality",
  ["space-location"] = "space_location",
  ["asteroid-chunk"] = "asteroid_chunk",
}

--- True for "everything", "anything" and "each", which stand for no signal in particular.
---@param signal? SignalID
---@return boolean
function signals.is_wildcard(signal)
  return signal ~= nil and signal.type == "virtual" and WILDCARDS[signal.name] == true
end

--- What a signal stands for, or nil if the mod that added it is gone.
---@param signal SignalID
---@return LuaPrototypeBase?
function signals.prototype(signal)
  local kind = PROTOTYPES[signal.type or "item"]
  return kind and prototypes[kind][signal.name]
end

--- The nearest whole number that a wire can carry.
---@param number double
---@return int
function signals.to_amount(number)
  return math.max(LEAST, math.min(MOST, math.floor(number + 0.5)))
end

return signals
