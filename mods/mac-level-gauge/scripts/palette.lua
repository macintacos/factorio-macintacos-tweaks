-- Colors to pick from in the window, and the one that suits a new level.

local colors = require("__mac-level-gauge__.scripts.colors")

local palette = {}

--- The game's color signals where there is one, so that blueprints stay easy to read.
---@type PaletteEntry[]
palette.entries = {
  { name = "red", signal = { type = "virtual", name = "signal-red" } },
  { name = "orange", custom = { r = 1, g = 128 / 255, b = 0 } },
  { name = "yellow", signal = { type = "virtual", name = "signal-yellow" } },
  { name = "lime", custom = { r = 128 / 255, g = 1, b = 0 } },
  { name = "green", signal = { type = "virtual", name = "signal-green" } },
  { name = "cyan", signal = { type = "virtual", name = "signal-cyan" } },
  { name = "blue", signal = { type = "virtual", name = "signal-blue" } },
  { name = "purple", custom = { r = 128 / 255, g = 0, b = 1 } },
  { name = "pink", signal = { type = "virtual", name = "signal-pink" } },
  { name = "white", signal = { type = "virtual", name = "signal-white" } },
}

---@class PaletteEntry
---@field name string
---@field signal? SignalID
---@field custom? GaugeColor

--- The color of an entry, or nil if its signal has none.
---@param entry PaletteEntry
---@return GaugeColor?
function palette.color(entry)
  return entry.custom or colors.of(entry.signal)
end

-- The place of a color on the color wheel, in degrees. Nil for grays.
---@param color GaugeColor
---@return number?
local function hue(color)
  local r, g, b = color.r, color.g, color.b
  local most, least = math.max(r, g, b), math.min(r, g, b)
  local span = most - least
  if span < 0.05 then
    return nil
  elseif most == r then
    return (g - b) / span * 60 % 360
  elseif most == g then
    return (b - r) / span * 60 + 120
  end
  return (r - g) / span * 60 + 240
end

-- From -180 to 180.
local function turn(from, to)
  return (to - from + 540) % 360 - 180
end

--- An entry that no level uses yet. Between two levels it comes from between their colors, like orange between red and
--- yellow. At either end it carries on round the color wheel.
---@param config GaugeConfig
---@param below? GaugeBand
---@param above? GaugeBand
---@return PaletteEntry
function palette.pick(config, below, above)
  local low, high =
    below and below.color and hue(below.color), above and above.color and hue(above.color)
  ---@type number
  local wanted = 0
  if low and high then
    wanted = low + turn(low, high) / 2
  elseif low then
    wanted = low + 60
  elseif high then
    wanted = high - 60
  end
  ---@type PaletteEntry?, number?
  local best, best_distance = nil, nil
  for _, entry in ipairs(palette.entries) do
    local color = palette.color(entry)
    ---@type boolean?
    local is_used = false
    for _, band in ipairs(config.bands) do
      is_used = is_used or (band.color and color and colors.same(band.color, color))
    end
    local at = color and hue(color)
    local distance = at and math.abs(turn(at, wanted)) or 360
    if color and not is_used and (not best or distance < best_distance) then
      best, best_distance = entry, distance
    end
  end
  return best or palette.entries[1] --[[@as PaletteEntry]]
end

return palette
