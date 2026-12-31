-- The scale of a gauge, from the amount at which it is empty to the one at which it is full.

local scale = {}

--- Where an amount sits on the scale: 0 where the gauge is empty, 1 where it is full, and beyond that if it is off the
--- scale. Nil if there is nothing to measure or the scale has no length.
---@param config GaugeConfig
---@param amount number
---@return number?
function scale.level(config, amount)
  if not config.signal or config.full == config.empty then
    return nil
  end
  return (amount - config.empty) / (config.full - config.empty)
end

--- The amount at a percentage of the scale.
---@param config GaugeConfig
---@param percentage number
---@return integer
function scale.amount(config, percentage)
  return math.floor(config.empty + (config.full - config.empty) * percentage / 100 + 0.5)
end

return scale
