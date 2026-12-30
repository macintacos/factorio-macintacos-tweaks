-- The colors that signals stand for.

local constants = require("__mac-level-gauge__.constants")

local colors = {}

---@class GaugeColor
---@field r float
---@field g float
---@field b float

--- The color a signal stands for, or nil if it has none. Fluids have a color of their own.
---@param signal? SignalID
---@return GaugeColor?
function colors.of(signal)
  if signal and signal.type == "virtual" then
    return prototypes.mod_data[constants.colors].data[signal.name]
  elseif signal and signal.type == "fluid" then
    local fluid = prototypes.fluid[signal.name]
    return fluid and fluid.base_color --[[@as GaugeColor]]
  end
  return nil
end

--- Whether two colors are the same, give or take what a signal's slot rounds off.
---@param a GaugeColor
---@param b GaugeColor
---@return boolean
function colors.same(a, b)
  for _, channel in ipairs({ "r", "g", "b" }) do
    if math.abs(a[channel] - b[channel]) > 0.002 then
      return false
    end
  end
  return true
end

return colors
