-- Settings of a gauge, and how they are kept in the slots of its combinator.
--
--   section 1    measured signal = amount at the top of the scale
--   section 2    measured signal = amount at the bottom of the scale
--   section 3+   one for each level, up to ten: colour signal = percentage from which this colour shows;
--                then, for a custom colour, the marker = red * 65536 + green * 256 + blue, which counts instead
--
-- Every section has its first slot filled, with the marker where there is no signal. The code calls the levels bands, to
-- tell them from the level that the gauge shows.

local constants = require("features.gauge.constants")

local settings = {}

local MARKER = "signal-info"
local CUSTOM = { type = "virtual", name = "signal-white" }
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
  if control.sections_count < FIRST_BAND - 1 then
    return nil
  end
  local signal, full = read_slot(control.get_section(1), 1)
  local _, empty = read_slot(control.get_section(2), 1)
  if not (full and empty) then
    return nil
  end
  local config = { signal = signal, empty = empty, full = full, bands = {} }
  for index = FIRST_BAND, math.min(control.sections_count, FIRST_BAND + constants.max_levels - 1) do
    local section = control.get_section(index)
    local colour_signal, from = read_slot(section, 1)
    local _, packed = read_slot(section, 2)
    local custom = nil
    if packed then
      custom = {
        r = bit32.extract(packed, 16, 8) / 255, g = bit32.extract(packed, 8, 8) / 255, b = bit32.extract(packed, 0, 8) / 255,
      }
    end
    if colour_signal or custom then
      config.bands[#config.bands + 1] = { signal = colour_signal, from = whole(from, 0, 100), custom = custom }
    end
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
  local count = FIRST_BAND - 1 + #config.bands
  while control.sections_count < count do
    control.add_section()
  end
  for index = control.sections_count, count + 1, -1 do
    control.remove_section(index)
  end
  fill(control.get_section(1), { { signal = config.signal, count = whole(config.full, INT_MIN, INT_MAX) } })
  fill(control.get_section(2), { { signal = config.signal, count = whole(config.empty, INT_MIN, INT_MAX) } })
  for index, band in ipairs(config.bands) do
    -- A section can't hold the marker twice, so a custom colour has some other signal in front of it.
    local slots = { { signal = band.signal or (band.custom and CUSTOM), count = whole(band.from, 0, 100) } }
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

-- Levels -------------------------------------------------------------------------------------------------------------

-- Of two levels at the same percentage the later one is on top, and the other one never shows.
local function is_below(bands, a, b)
  return bands[a].from < bands[b].from or (bands[a].from == bands[b].from and a < b)
end

-- The next level below and the next one above, whatever order they are in.
function settings.neighbours(config, index)
  local bands, below, above = config.bands, nil, nil
  for other in ipairs(bands) do
    if other ~= index then
      if is_below(bands, other, index) then
        below = (not below or is_below(bands, below, other)) and other or below
      else
        above = (not above or is_below(bands, other, above)) and other or above
      end
    end
  end
  return below, above
end

-- Puts the levels in order, lowest first. Returns the new place of each, and whether any of them moved.
function settings.sort(config)
  local bands, order, places, moved = config.bands, {}, {}, false
  for index in ipairs(bands) do
    order[index] = index
  end
  table.sort(order, function(a, b) return is_below(bands, a, b) end)
  config.bands = {}
  for place, index in ipairs(order) do
    config.bands[place], places[index] = bands[index], place
    moved = moved or place ~= index
  end
  return places, moved
end

-- What to call a level: how full things are in the middle of it. A level that covers a lot gets one of the simpler names.
local WIDE = 20
local NAMES = {
  wide = { { 30, "low" }, { 45, "fairly-low" }, { 55, "half-full" }, { 70, "fairly-high" }, { 100, "high" } },
  narrow = {
    { 10, "nearly-empty" }, { 20, "very-low" }, { 30, "low" }, { 42, "fairly-low" }, { 48, "under-half" }, { 53, "half-full" },
    { 58, "over-half" }, { 70, "fairly-high" }, { 80, "high" }, { 90, "very-high" }, { 100, "nearly-full" },
  },
}

function settings.name(config, index)
  local _, above = settings.neighbours(config, index)
  local from = config.bands[index].from
  local to = above and config.bands[above].from or 100
  if above and from == to then
    return "never"
  elseif to - from > 90 then
    return "any"
  end
  for _, name in ipairs(NAMES[to - from > WIDE and "wide" or "narrow"]) do
    if (from + to) / 2 < name[1] then
      return name[2]
    end
  end
  return "full"
end

-- Where a new level goes right above this one, or below all of them for 0: the percentage, and how much room there is.
-- Nil if there is none. The levels have to be in order.
function settings.gap(config, index)
  local below, above = config.bands[index], config.bands[index + 1]
  if #config.bands >= constants.max_levels then
    return nil
  elseif not below then
    if above and above.from == 0 then
      return nil
    end
    return 0, above and above.from or 100
  end
  local room = (above and above.from or 100) - below.from
  if room < 2 then
    return nil
  end
  return below.from + math.floor(room / 2), room
end

-- The place with the most room, for settings.gap. Nil if there is no room anywhere.
function settings.widest_gap(config)
  local best, most = nil, 0
  for index = #config.bands, 0, -1 do
    local _, room = settings.gap(config, index)
    if room and room > most then
      best, most = index, room
    end
  end
  return best
end

return settings
