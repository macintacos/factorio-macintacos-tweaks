-- Colors to pick from in the window, and the one that suits a new level.

local settings = require("features.gauge.settings")

local palette = {}

-- The game's color signals where there is one, so that blueprints stay easy to read. Hues are in degrees.
palette.entries = {
  { hue = 0, signal = { type = "virtual", name = "signal-red" } },
  { hue = 30, custom = { r = 1, g = 128 / 255, b = 0 } },
  { hue = 60, signal = { type = "virtual", name = "signal-yellow" } },
  { hue = 90, custom = { r = 128 / 255, g = 1, b = 0 } },
  { hue = 120, signal = { type = "virtual", name = "signal-green" } },
  { hue = 180, signal = { type = "virtual", name = "signal-cyan" } },
  { hue = 240, signal = { type = "virtual", name = "signal-blue" } },
  { hue = 270, custom = { r = 128 / 255, g = 0, b = 1 } },
  { hue = 300, signal = { type = "virtual", name = "signal-pink" } },
  { signal = { type = "virtual", name = "signal-white" } },
}

function palette.color(entry)
  return entry.custom or settings.signal_color(entry.signal)
end

function palette.same(a, b)
  for _, channel in ipairs({ "r", "g", "b" }) do
    if math.abs((a[channel] or 0) - (b[channel] or 0)) > 0.002 then
      return false
    end
  end
  return true
end

-- Nil for greys.
local function hue(color)
  local r, g, b = color.r or 0, color.g or 0, color.b or 0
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

-- An entry that no level uses yet. Between two levels it comes from between their colors, like orange between red and
-- yellow. At either end it carries on round the color wheel.
function palette.pick(config, below, above)
  below, above = below and below.color and hue(below.color), above and above.color and hue(above.color)
  local wanted = 0
  if below and above then
    wanted = below + turn(below, above) / 2
  elseif below or above then
    wanted = below and below + 60 or above - 60
  end
  local best, best_distance = nil, nil
  for _, entry in ipairs(palette.entries) do
    local color, is_used = palette.color(entry), false
    for _, band in ipairs(config.bands) do
      is_used = is_used or (band.color and color and palette.same(band.color, color))
    end
    local distance = entry.hue and math.abs(turn(entry.hue, wanted)) or 360
    if color and not is_used and (not best or distance < best_distance) then
      best, best_distance = entry, distance
    end
  end
  return best or palette.entries[1]
end

return palette
