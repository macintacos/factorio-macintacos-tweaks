-- What the elements of the window do to the settings of a gauge.

local signals = require("__mac-core__.scripts.signals")
local constants = require("__mac-level-gauge__.constants")
local bands = require("__mac-level-gauge__.scripts.bands")
local colors = require("__mac-level-gauge__.scripts.colors")
local palette = require("__mac-level-gauge__.scripts.palette")

local edit = {}

---@class GaugeRequest
---@field action string what the element is for, from its tags
---@field band? integer the level it belongs to
---@field entry? integer the ready-made color it stands for, by its place in the palette
---@field channel? "r"|"g"|"b"
---@field how "clicked"|"typed"|"slid"|"picked"|"switched"|"confirmed"
---@field number? number what was typed or slid to
---@field signal? SignalID what was picked
---@field is_reversed? boolean what the fill direction was switched to

-- Adds a level above the one at index, with a color that suits its place. Returns its index.
local function add_level(config, index)
  local from = index and bands.gap(config, index)
  if not from then
    return nil
  end
  local entry = palette.pick(config, config.bands[index], config.bands[index + 1])
  table.insert(config.bands, index + 1, {
    signal = entry.signal,
    custom = entry.custom,
    from = from,
  })
  return index + 1
end

local function swap_colors(config, a, b)
  for _, key in ipairs({ "signal", "custom" }) do
    config.bands[a][key], config.bands[b][key] =
      config.bands[b][key], config.bands[a][key]
  end
end

-- Swaps the colors of a level and the one above it, if there is one. Returns the one to choose next.
local function move_up(config, band, chosen)
  if config.bands[band + 1] then
    swap_colors(config, band, band + 1)
    return chosen == band and band + 1 or chosen == band + 1 and band or chosen
  end
  return chosen
end

-- What the buttons do. They get the chosen level, and return the one to choose next.
local BUTTONS = {
  swatch = function(_, request, chosen)
    return request.band ~= chosen and request.band or nil
  end,
  preset = function(config, request, chosen)
    local chosen_level, entry = config.bands[chosen or 0], palette.entries[request.entry]
    if chosen_level then
      chosen_level.signal, chosen_level.custom = entry.signal, entry.custom
    end
    return chosen
  end,
  add = function(config, _, chosen)
    return add_level(config, bands.widest_gap(config)) or chosen
  end,
  insert = function(config, request, chosen)
    return add_level(config, request.band) or chosen
  end,
  remove = function(config, request, chosen)
    local band = request.band
    if #config.bands > 1 then
      table.remove(config.bands, band)
      if chosen == band then
        return nil
      elseif chosen and chosen > band then
        return chosen - 1
      end
    end
    return chosen
  end,
  up = function(config, request, chosen)
    return move_up(config, request.band, chosen)
  end,
  down = function(config, request, chosen)
    return request.band > 1 and move_up(config, request.band - 1, chosen) or chosen
  end,
}

-- A slider stops at the levels above and below, so that rows don't change places while somebody drags.
local function slide(config, band, value)
  local below, above = bands.neighbors(config, band)
  local low, high =
    below and config.bands[below].from + 1 or 0,
    above and config.bands[above].from - 1 or 100
  if low <= high then
    config.bands[band].from = math.max(low, math.min(high, value))
  end
end

-- What the fields and sliders do.
local NUMBERS = {
  full = function(config, request)
    config.full = request.number
  end,
  empty = function(config, request)
    config.empty = request.number
  end,
  from = function(config, request)
    if not config.bands[request.band] then
      return
    elseif request.how == "slid" then
      slide(config, request.band, request.number)
    else
      config.bands[request.band].from = bands.percentage(request.number)
    end
  end,
  mix = function(config, request, chosen)
    local chosen_level = config.bands[chosen or 0]
    if not chosen_level then
      return
    end
    local color = chosen_level.color or { r = 0, g = 0, b = 0 }
    chosen_level.signal = nil
    chosen_level.custom = { r = color.r, g = color.g, b = color.b }
    chosen_level.custom[request.channel] = math.max(0, math.min(255, request.number))
      / 255
  end,
}

-- What picking a signal does. Returns why it can't be used, if so.
local SIGNALS = {
  measured = function(config, signal)
    if signals.is_wildcard(signal) then
      return "no-wildcards"
    elseif signal and signal.name == constants.marker then
      return "no-marker"
    end
    config.signal = signal
    return nil
  end,
  color = function(config, signal, chosen)
    local chosen_level = config.bands[chosen or 0]
    if signal and not colors.of(signal) then
      return "no-color"
    elseif signal and chosen_level then
      chosen_level.signal, chosen_level.custom = signal, nil
    end
    return nil
  end,
}

--- Whether clicking an element with this action does anything.
---@param action string
---@return boolean
function edit.is_button(action)
  return BUTTONS[action] ~= nil
end

---@class GaugeChoice what the window remembers about the level whose color is being chosen
---@field band? integer
---@field from? integer its percentage at that time
---@field count? integer how many levels there were

--- The level whose color is still being chosen. If another player added, removed or moved levels since the choice was made,
--- it means a different one now.
---@param choice GaugeChoice
---@param config GaugeConfig
---@return integer? band
function edit.still_chosen(choice, config)
  local chosen_level = config.bands[choice.band or 0]
  local is_same = chosen_level
    and choice.count == #config.bands
    and choice.from == chosen_level.from
  return is_same and choice.band or nil
end

--- Changes the settings the way a player asked for. A signal that can't be used leaves them as they were.
---@param config GaugeConfig
---@param request GaugeRequest
---@param chosen? integer the level whose color is being chosen
---@return integer? chosen the one to choose next
---@return string? refusal why the signal can't be used, as in the locale file
function edit.apply(config, request, chosen)
  if request.number then
    NUMBERS[request.action](config, request, chosen)
    return chosen
  end

  -- Typed numbers can put a level above or below another one. The rows follow once the player is done typing.
  local places = bands.sort(config)
  chosen = places[chosen or 0]
  if request.how == "clicked" then
    request.band = places[request.band or 0]
    return BUTTONS[request.action](config, request, chosen)
  elseif request.how == "picked" then
    return chosen, SIGNALS[request.action](config, request.signal, chosen)
  elseif request.how == "switched" then
    config.is_reversed = request.is_reversed
  end
  return chosen
end

return edit
