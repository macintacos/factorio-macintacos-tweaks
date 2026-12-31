-- Settings of a gauge, and how they are kept in the slots of its combinator.
--
--   section 1    measured signal = amount at which the gauge is full
--   section 2    measured signal = amount at which it is empty; then, if it fills to the left or down, the marker, with
--                any number
--   section 3+   one for each level, up to ten: color signal = percentage from which this color shows;
--                then, for a custom color, the marker = red * 65536 + green * 256 + blue, which counts instead
--
-- Every section has its first slot filled: where there is no signal, with the marker, or with signal-white if the marker is
-- in the second slot.

local signals = require("__mac-core__.scripts.signals")
local constants = require("__mac-level-gauge__.constants")
local bands = require("__mac-level-gauge__.scripts.bands")
local colors = require("__mac-level-gauge__.scripts.colors")

local settings = {}

---@class GaugeBand
---@field signal? SignalID the color signal that gives it its color
---@field custom? GaugeColor counts instead of the signal
---@field color? GaugeColor what the two come to. Looking it up is slow, and the display needs it every tick.
---@field from integer the percentage from which it shows

---@class GaugeConfig
---@field signal? SignalID the measured signal
---@field empty number the amount at which the gauge is empty
---@field full number the amount at which it is full
---@field is_reversed boolean it fills to the left or down, instead of to the right or up
---@field bands GaugeBand[]

local MARKER = constants.marker
local STAND_IN = { type = "virtual", name = "signal-white" }
local FIRST_BAND = 3
-- The ends of the scale, unless somebody sets other ones.
local EMPTY, FULL = 0, 1000

---@param color GaugeColor
---@return integer
local function pack_color(color)
  local packed = 0
  for _, channel in ipairs({ color.r, color.g, color.b }) do
    packed = packed * 256 + math.max(0, math.min(255, math.floor(channel * 255 + 0.5)))
  end
  return packed
end

---@param packed integer
---@return GaugeColor
local function unpack_color(packed)
  return {
    r = bit32.extract(packed, 16, 8) / 255,
    g = bit32.extract(packed, 8, 8) / 255,
    b = bit32.extract(packed, 0, 8) / 255,
  }
end

local function add_colors(config)
  for _, band in ipairs(config.bands) do
    band.color = band.custom or colors.of(band.signal)
  end
  return config
end

--- What a new gauge starts with.
---@return GaugeConfig
function settings.defaults()
  return add_colors({
    signal = nil,
    empty = EMPTY,
    full = FULL,
    is_reversed = false,
    bands = {
      { signal = { type = "virtual", name = "signal-red" }, from = 0 },
      { signal = { type = "virtual", name = "signal-yellow" }, from = 30 },
      { signal = { type = "virtual", name = "signal-green" }, from = 70 },
    },
  })
end

-- Reading ------------------------------------------------------------------------------------------------------------

---@param entity LuaEntity
---@return LuaConstantCombinatorControlBehavior
local function slots_of(entity)
  return entity.get_or_create_control_behavior() --[[@as LuaConstantCombinatorControlBehavior]]
end

local function read_slot(section, index)
  local filter = section and section.get_slot(index)
  local value = filter and filter.value
  if not value then
    return nil, nil
  end
  if value.name == MARKER then
    return nil, filter.min
  end
  return { type = value.type or "item", name = value.name, quality = value.quality },
    filter.min
end

--- The settings in the slots of a gauge or ghost, or nil if there are none yet.
---@param entity LuaEntity
---@return GaugeConfig?
function settings.read(entity)
  local control = slots_of(entity)
  if control.sections_count < FIRST_BAND - 1 then
    return nil
  end
  local signal, full = read_slot(control.get_section(1), 1)
  local _, empty = read_slot(control.get_section(2), 1)
  -- Only whether the marker is there, because a parameter of a blueprint may replace its number.
  local _, marker_count = read_slot(control.get_section(2), 2)
  local config = {
    signal = signal,
    -- The game empties the slots of a signal whose mod is gone, and its amounts go with it.
    empty = empty or EMPTY,
    full = full or FULL,
    is_reversed = marker_count ~= nil,
    bands = {},
  }
  for index = FIRST_BAND, math.min(control.sections_count, FIRST_BAND + constants.max_levels - 1) do
    local section = control.get_section(index)
    local color_signal, from = read_slot(section, 1)
    local _, packed = read_slot(section, 2)
    local custom = packed and unpack_color(packed) or nil
    if color_signal or custom then
      config.bands[#config.bands + 1] =
        { signal = color_signal, from = bands.percentage(from or 0), custom = custom }
    end
  end
  return add_colors(config)
end

-- Writing ------------------------------------------------------------------------------------------------------------

local function fill(section, slots)
  for index = math.max(section.filters_count, 2), 1, -1 do
    section.clear_slot(index)
  end
  for index, slot in ipairs(slots) do
    -- A section can't hold the marker twice, so the first of two slots without a signal gets another one.
    local signal = slot.signal
      or (index < #slots and STAND_IN)
      or { type = "virtual", name = MARKER }
    section.set_slot(index, {
      value = {
        type = signal.type or "item",
        name = signal.name,
        quality = signal.quality or "normal",
        comparator = "=",
      },
      min = slot.count,
    })
  end
end

--- Writes the settings into the slots of a gauge or ghost.
---@param entity LuaEntity
---@param config GaugeConfig
function settings.write(entity, config)
  local control = slots_of(entity)
  control.enabled = false
  local count = FIRST_BAND - 1 + #config.bands
  while control.sections_count < count do
    control.add_section()
  end
  for index = control.sections_count, count + 1, -1 do
    control.remove_section(index)
  end
  fill(
    control.get_section(1),
    { { signal = config.signal, count = signals.to_amount(config.full) } }
  )
  fill(control.get_section(2), {
    { signal = config.signal, count = signals.to_amount(config.empty) },
    config.is_reversed and { count = 1 } or nil,
  })
  for index, band in ipairs(config.bands) do
    fill(control.get_section(FIRST_BAND + index - 1), {
      { signal = band.signal, count = band.from },
      band.custom and { count = pack_color(band.custom) } or nil,
    })
  end
end

--- Keeps the settings off the wires, even while the combinator is switched on. That can take a few ticks to notice, or
--- forever on a gauge that nobody sees.
---@param entity LuaEntity
function settings.silence(entity)
  for _, section in ipairs(slots_of(entity).sections) do
    section.active = false
  end
end

return settings
