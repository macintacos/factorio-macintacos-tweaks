-- Settings of a gauge, and how they are kept in the slots of its combinator.
--
--   section 1    measured signal = amount at the top of the scale
--   section 2    measured signal = amount at the bottom of the scale
--   section 3-5  colour signal = percentage from which this colour shows, for low, ok and great;
--                then, for a custom colour, the marker = red * 65536 + green * 256 + blue
--
-- Every section has its first slot filled, with the marker where nothing was chosen.

local constants = require("features.gauge.constants")

local settings = {}

local MARKER = "signal-info"
local INT_MIN, INT_MAX = -2147483648, 2147483647
local FIRST_BAND = 3
local WILDCARDS = { ["signal-everything"] = true, ["signal-anything"] = true, ["signal-each"] = true }

local function whole(number, low, high)
  number = tonumber(number) or 0
  return math.max(low, math.min(high, math.floor(number + 0.5)))
end

function settings.is_wildcard(signal)
  return signal ~= nil and signal.type == "virtual" and WILDCARDS[signal.name] or false
end

-- The colour a signal stands for, or nil if it has none. Fluids have a colour of their own.
function settings.signal_colour(signal)
  if signal and signal.type == "virtual" then
    return prototypes.mod_data[constants.colours].data[signal.name]
  elseif signal and signal.type == "fluid" then
    local fluid = prototypes.fluid[signal.name]
    return fluid and fluid.base_color
  end
  return nil
end

-- Bands carry their colour along in `colour`, because looking it up is slow and the display needs it every tick.
local function add_colours(config)
  for _, band in ipairs(config.bands) do
    band.colour = band.custom or settings.signal_colour(band.signal)
  end
  return config
end

function settings.defaults()
  return add_colours({
    signal = nil,
    empty = 0,
    full = 1000,
    bands = {
      { signal = { type = "virtual", name = "signal-red" }, from = 0 },
      { signal = { type = "virtual", name = "signal-yellow" }, from = 30 },
      { signal = { type = "virtual", name = "signal-green" }, from = 70 },
    },
  })
end

-- Reading ------------------------------------------------------------------------------------------------------------

local function read_slot(section, index)
  local filter = section and section.get_slot(index)
  local value = filter and filter.value
  if not value then
    return nil, nil
  end
  if value.name == MARKER then
    return nil, filter.min
  end
  return { type = value.type or "item", name = value.name, quality = value.quality }, filter.min
end

-- Returns nil if the combinator holds no settings yet.
function settings.read(entity)
  local control = entity.get_or_create_control_behavior()
  if control.sections_count < FIRST_BAND + #constants.bands - 1 then
    return nil
  end
  local signal, full = read_slot(control.get_section(1), 1)
  local _, empty = read_slot(control.get_section(2), 1)
  if not (full and empty) then
    return nil
  end
  local config = { signal = signal, empty = empty, full = full, bands = {} }
  for index in ipairs(constants.bands) do
    local section = control.get_section(FIRST_BAND + index - 1)
    local colour_signal, from = read_slot(section, 1)
    local _, packed = read_slot(section, 2)
    local custom = nil
    if packed then
      custom = {
        r = bit32.extract(packed, 16, 8) / 255, g = bit32.extract(packed, 8, 8) / 255, b = bit32.extract(packed, 0, 8) / 255,
      }
    end
    config.bands[index] = { signal = colour_signal, from = whole(from, 0, 100), custom = custom }
  end
  return add_colours(config)
end

-- Writing ------------------------------------------------------------------------------------------------------------

local function fill(section, slots)
  for index = math.max(section.filters_count, 2), 1, -1 do
    section.clear_slot(index)
  end
  section.active = true
  for index, slot in ipairs(slots) do
    local signal = slot.signal or { type = "virtual", name = MARKER }
    section.set_slot(index, {
      value = { type = signal.type or "item", name = signal.name, quality = signal.quality or "normal", comparator = "=" },
      min = slot.count,
    })
  end
end

function settings.write(entity, config)
  local control = entity.get_or_create_control_behavior()
  control.enabled = false
  while control.sections_count < FIRST_BAND + #constants.bands - 1 do
    control.add_section()
  end
  fill(control.get_section(1), { { signal = config.signal, count = whole(config.full, INT_MIN, INT_MAX) } })
  fill(control.get_section(2), { { signal = config.signal, count = whole(config.empty, INT_MIN, INT_MAX) } })
  for index in ipairs(constants.bands) do
    local band = config.bands[index]
    local slots = { { signal = band.signal, count = whole(band.from, 0, 100) } }
    if band.custom then
      local function byte(value)
        return whole(value * 255, 0, 255)
      end
      slots[2] = { count = byte(band.custom.r) * 65536 + byte(band.custom.g) * 256 + byte(band.custom.b) }
    end
    fill(control.get_section(FIRST_BAND + index - 1), slots)
  end
end

-- Meaning ------------------------------------------------------------------------------------------------------------

-- Where an amount sits on the scale: 0 at the bottom, 1 at the top, and beyond that if it is off the scale.
function settings.level(config, amount)
  if not config.signal or config.full == config.empty then
    return nil
  end
  return (amount - config.empty) / (config.full - config.empty)
end

-- The amount at a percentage of the scale.
function settings.amount(config, percentage)
  return math.floor(config.empty + (config.full - config.empty) * percentage / 100 + 0.5)
end

-- The colour that shows at a level: the highest threshold it has reached. Nil below all of them.
function settings.band_at(config, level)
  local best = nil
  for index, band in ipairs(config.bands) do
    -- A hair of tolerance, so that a third of 300 counts as having reached a third.
    if band.colour and level * 100 + 1e-6 >= band.from
      and (not best or band.from >= config.bands[best].from) then
      best = index
    end
  end
  return best
end

return settings
