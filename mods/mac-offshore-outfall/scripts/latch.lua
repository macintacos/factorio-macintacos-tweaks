-- The built-in SR latch: Set switches the outfall on, Reset switches it off, and in between it remembers. As on the
-- Factorio wiki, Set wins if both conditions are true.

local signals = require("__mac-core__.scripts.signals")

local latch = {}

---@alias LatchComparator ">"|"<"|"="|"≥"|"≤"|"≠"

---@class LatchCondition
---@field signal? SignalID
---@field comparator LatchComparator
---@field constant int

---@class LatchConfig
---@field enabled boolean
---@field set LatchCondition
---@field reset LatchCondition

--- In the order of the game's own list.
---@type LatchComparator[]
latch.comparators = { ">", "<", "=", "≥", "≤", "≠" }

---@type table<LatchComparator, fun(a: int, b: int): boolean>
local compare = {
  [">"] = function(a, b)
    return a > b
  end,
  ["<"] = function(a, b)
    return a < b
  end,
  ["="] = function(a, b)
    return a == b
  end,
  ["≥"] = function(a, b)
    return a >= b
  end,
  ["≤"] = function(a, b)
    return a <= b
  end,
  ["≠"] = function(a, b)
    return a ~= b
  end,
}

--- The settings of an outfall that was given none.
---@return LatchConfig
function latch.default_config()
  return {
    enabled = false,
    set = { comparator = ">", constant = 0 },
    reset = { comparator = "<", constant = 0 },
  }
end

local RED, GREEN =
  defines.wire_connector_id.circuit_red, defines.wire_connector_id.circuit_green

local function holds(entity, condition)
  local signal = condition.signal
  return signal ~= nil
    and compare[condition.comparator](
      entity.get_signal(signal, RED, GREEN),
      condition.constant
    )
end

--- The state the latch moves to, given the signals on the outfall's wires.
---@param entity LuaEntity
---@param config LatchConfig
---@param state boolean
---@return boolean
function latch.next_state(entity, config, state)
  return holds(entity, config.set) or (state and not holds(entity, config.reset))
end

local function valid_condition(condition, default)
  condition = type(condition) == "table" and condition or {}
  local signal = condition.signal
  if signal then
    -- A blueprint can outlive the mod that added the signal.
    local is_well_formed = type(signal) == "table" and type(signal.name) == "string"
    if
      not (is_well_formed and signals.prototype(signal))
      or (signal.quality and not prototypes.quality[signal.quality])
    then
      signal = nil
    end
  end
  local number = tonumber(condition.constant)
  return {
    signal = signal,
    comparator = compare[condition.comparator] and condition.comparator
      or default.comparator,
    constant = number and signals.to_amount(number) or default.constant,
  }
end

--- Settings from a blueprint or ghost, cleaned up so the rest of the code can trust them.
---@param config any
---@return LatchConfig
function latch.sanitize(config)
  local default = latch.default_config()
  if type(config) ~= "table" then
    return default
  end
  return {
    enabled = config.enabled == true,
    set = valid_condition(config.set, default.set),
    reset = valid_condition(config.reset, default.reset),
  }
end

return latch
