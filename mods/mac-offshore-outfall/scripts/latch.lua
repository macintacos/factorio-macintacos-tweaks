-- The built-in SR latch: Set switches the outfall on, Reset switches it off, and in between it remembers. As on the
-- Factorio wiki, Set wins if both conditions are true.

local latch = {}

latch.comparators = { ">", "<", "=", "≥", "≤", "≠" }

local compare = {
  [">"] = function(a, b) return a > b end,
  ["<"] = function(a, b) return a < b end,
  ["="] = function(a, b) return a == b end,
  ["≥"] = function(a, b) return a >= b end,
  ["≤"] = function(a, b) return a <= b end,
  ["≠"] = function(a, b) return a ~= b end,
}

function latch.default_config()
  return {
    enabled = false,
    set = { comparator = ">", constant = 0 },
    reset = { comparator = "<", constant = 0 },
  }
end

local RED, GREEN = defines.wire_connector_id.circuit_red, defines.wire_connector_id.circuit_green

local function holds(entity, condition)
  local signal = condition.signal
  return signal ~= nil and compare[condition.comparator](entity.get_signal(signal, RED, GREEN), condition.constant)
end

-- The state the latch moves to, given the signals on the outfall's wires.
function latch.next_state(entity, config, state)
  return holds(entity, config.set) or (state and not holds(entity, config.reset))
end

local function valid_condition(condition, default)
  condition = type(condition) == "table" and condition or {}
  local signal = condition.signal
  if signal then
    -- A blueprint can outlive the mod that added the signal.
    local ok = type(signal) == "table" and type(signal.name) == "string"
    local kinds = {
      item = prototypes.item, fluid = prototypes.fluid, virtual = prototypes.virtual_signal, entity = prototypes.entity,
      recipe = prototypes.recipe, quality = prototypes.quality, ["space-location"] = prototypes.space_location,
      ["asteroid-chunk"] = prototypes.asteroid_chunk,
    }
    local kind = ok and kinds[signal.type or "item"]
    if not (kind and kind[signal.name]) or (signal.quality and not prototypes.quality[signal.quality]) then
      signal = nil
    end
  end
  return {
    signal = signal,
    comparator = compare[condition.comparator] and condition.comparator or default.comparator,
    constant = tonumber(condition.constant) or default.constant,
  }
end

-- Settings from a blueprint or ghost, cleaned up so the rest of the code can trust them.
function latch.sanitise(config)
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
