-- Everything that moves on a gauge: the lights of the display, the slider and the warning lamp.
--
-- The glow itself is a looping animation the game plays on its own. The script only steps in while something changes, only
-- for gauges on somebody's screen, and only touches the parts that look different afterwards.

local color = require("__mac-core__.color")
local constants = require("__mac-level-gauge__.constants")
local bands = require("__mac-level-gauge__.scripts.bands")
local facing = require("__mac-level-gauge__.scripts.facing")
local parts = require("__mac-level-gauge__.scripts.parts")

local display = {}

local ROWS, LIGHTS = constants.rows, constants.lights_per_row

-- The slider hangs on a spring: it overshoots a little and settles. It goes straight to a level that is this close.
local PULL, DRAG = 0.006, 0.066
local AT_REST, AT_REST_SPEED = 0.004, 0.001
local CLOSE = 0.011
-- It is only redrawn once it has moved this far, about a tenth of a pixel.
local SLIDER_STEP = 0.0015
-- A row that comes on sparkles for a moment. In ticks.
local SPARKLE = 4
-- A new color, and the flash on filling up, climb the display row by row, from the empty end.
local TICKS_PER_ROW = 1.5
local FLASH_LENGTH = 10
-- Once the flash has reached the full end, the relief valve lets off some steam.
local PUFFS, PUFF_EVERY = 6, 4
-- Where the valve is on the model, see _build_wiring in art/src/mac_tweaks_art/gauge.py.
local UPRIGHT_VALVE = { along = 1.785, across = 0.33, up = 0.145 }
local LYING_VALVE = { along = -1.40, across = 0.315, up = 0.115 }
-- While the level rises or falls, arrows run through the lit rows in that direction. They move on by one row every few
-- frames, see art/src/mac_tweaks_art/pack_gauge.py. Otherwise the lights twinkle a little, each row in its own time.
local FRAMES_PER_ROW, ARROW_SPEED = 4, 0.5
local TWINKLE_SPEED, TWINKLE_OFFSET = 0.22, 11

---@class GaugeTint
---@field normal Color of the lights
---@field flash Color of the lights while they flash

--- A row of lights. What it looks like at the moment is kept, so that nothing is written twice.
---@class GaugeRow
---@field object LuaRenderObject
---@field band? integer the level whose color it should have, nil while it is off
---@field lit integer how many of its lights are on
---@field name? string
---@field wave? integer
---@field tint? Color

---@class GaugeDisplay
---@field entity LuaEntity
---@field config GaugeConfig
---@field lamp_end GaugeSide
---@field full_end GaugeSide
---@field parts GaugeParts
---@field tints table<integer, GaugeTint> by level
---@field is_moving boolean display.animate has to be called every tick
---@field position number of the slider, from 0 to 1
---@field speed number
---@field target number
---@field drawn_at number the position at which the slider is drawn
---@field slider_name? string
---@field band? integer the level whose color shows
---@field lights integer how many are on
---@field rows GaugeRow[]
---@field sparkles table<integer, uint32> when the rows stop that came on just now
---@field wave -1|0|1 which way the arrows run, see display.set_wave
---@field climb? uint32 when a new color started to climb
---@field climbed integer how many rows have it
---@field is_armed boolean the next time it fills up is celebrated
---@field flash? uint32 when the flash started
---@field flash_low integer the rows that flash
---@field flash_high integer

local floor, max, min, abs = math.floor, math.max, math.min, math.abs

---@generic T: number
---@param value T
---@param low T
---@param high T
---@return T
local function clamp(value, low, high)
  return max(low, min(high, value))
end

-- A little of every channel, or pure red and blue would look dull next to yellow. Black stays black.
---@return GaugeTint
local function tint_of(band_color)
  local r, g, b = color.channels(band_color)
  local least = 0.05 * max(r, g, b)
  return {
    normal = { r = max(r, least), g = max(g, least), b = max(b, least), a = 1 },
    flash = {
      r = min(1, (r + 1.4) / 2),
      g = min(1, (g + 1.4) / 2),
      b = min(1, (b + 1.4) / 2),
      a = 1,
    },
  }
end

--- Draws a gauge from scratch. Needed when it is built, turned or set up differently.
---@param entity LuaEntity
---@param config GaugeConfig
---@param old? GaugeDisplay goes on with the slider where it was
---@return GaugeDisplay
function display.draw(entity, config, old)
  if old then
    parts.clear(old.parts)
  end
  local position = old and old.position or 0
  local drawn = parts.draw(entity, config, position)

  local rows, tints = {}, {}
  for index, object in ipairs(drawn.rows) do
    rows[index] = { object = object, lit = 0 }
  end
  for index, band in ipairs(config.bands) do
    tints[index] = band.color and tint_of(band.color)
  end
  return {
    entity = entity,
    config = config,
    lamp_end = facing.lamp_end(entity),
    full_end = facing.full_end(entity, config),
    parts = drawn,
    tints = tints,
    is_moving = old ~= nil and old.is_moving,
    position = position,
    speed = old and old.speed or 0,
    target = old and old.target or 0,
    drawn_at = position,
    lights = 0,
    rows = rows,
    sparkles = {},
    wave = 0,
    climbed = 0,
    is_armed = old ~= nil and old.is_armed,
    flash_low = 0,
    flash_high = 0,
  }
end

-- Lights and lamp ----------------------------------------------------------------------------------------------------

local function lowest_band(config)
  local lowest, count = nil, 0
  for index, band in ipairs(config.bands) do
    if band.color then
      count = count + 1
      if not lowest or band.from < config.bands[lowest].from then
        lowest = index
      end
    end
  end
  return count > 1 and lowest or nil
end

---@param shown GaugeDisplay
local function show_lamp(shown)
  local lamp, light, band = shown.parts.lamp, shown.parts.light, shown.band
  lamp.visible, light.visible = band ~= nil, band ~= nil
  if band then
    local part = band == lowest_band(shown.config) and "alarm" or "lamp"
    lamp.animation = parts.place_lamp(shown.lamp_end, part)
    lamp.color = shown.config.bands[band].color
    light.color = shown.config.bands[band].color
  end
end

-- How many lights are on when the slider is at this position: one for every full percent.
local function lights_at(position)
  return floor(position * ROWS * LIGHTS + 1e-6)
end

-- Makes a row look the way it should by now.
---@param shown GaugeDisplay
---@param index integer
local function show_row(shown, index)
  local row = shown.rows[index]
  local object, band = row.object, row.band
  local is_flashing = shown.flash ~= nil
    and index >= shown.flash_low
    and index <= shown.flash_high
  local lit = not band and 0
    or is_flashing and LIGHTS
    or clamp(shown.lights - (index - 1) * LIGHTS, 0, LIGHTS)
  if lit == 0 then
    if row.lit ~= 0 then
      row.lit = 0
      object.visible = false
    end
    return
  end

  local wave = shown.wave
  local name = parts.row_name(shown.full_end, wave ~= 0, index, lit)
  if row.name ~= name then
    row.name = name
    object.animation = name
  end
  if row.wave ~= wave then
    row.wave = wave
    object.animation_speed = wave == 0 and TWINKLE_SPEED or ARROW_SPEED
    object.animation_offset = wave == 0 and index * TWINKLE_OFFSET
      or -wave * index * FRAMES_PER_ROW
  end
  local tints = shown.tints[band]
  local tint = (is_flashing or shown.sparkles[index]) and tints.flash or tints.normal
  if row.tint ~= tint then
    row.tint = tint
    object.color = tint
  end
  if row.lit == 0 then
    object.visible = true
  end
  row.lit = lit
end

local function show_rows(shown, from, to)
  for index = max(1, from), min(ROWS, to) do
    show_row(shown, index)
  end
end

-- Gives every row the color of a level, or none for nil.
---@param shown GaugeDisplay
---@param band? integer
local function show_all(shown, band)
  for index, row in ipairs(shown.rows) do
    row.band = band
    show_row(shown, index)
  end
end

-- Switches lights on or off, up to where the slider is. With a tick, rows that come on sparkle.
---@param shown GaugeDisplay
---@param tick? uint32
local function show_lights(shown, tick)
  local old, new = shown.lights, shown.band and lights_at(shown.position) or 0
  if new == old then
    return
  end
  shown.lights = new
  local from, to =
    floor(min(old, new) / LIGHTS) + 1, floor((max(old, new) - 1) / LIGHTS) + 1
  if tick and new > old then
    for index = floor((old + LIGHTS - 1) / LIGHTS) + 1, to do
      shown.sparkles[index] = tick + SPARKLE
    end
  end
  show_rows(shown, from, to)
end

--- Lets arrows run through the lights.
---@param shown GaugeDisplay
---@param wave -1|0|1 towards the full end for 1, away from it for -1, none for 0
function display.set_wave(shown, wave)
  if shown.wave ~= wave then
    shown.wave = wave
    show_rows(shown, 1, floor((shown.lights - 1) / LIGHTS) + 1)
  end
end

--- Lights a gauge that was drawn from scratch the way it was before. Otherwise its colors would climb from the empty end
--- again with every change to its settings, and it would stay dark while somebody drags a slider.
---@param shown GaugeDisplay
---@param old GaugeDisplay
function display.resume(shown, old)
  if not old.band then
    return
  end
  shown.band, shown.wave = bands.at(shown.config, shown.position), old.wave
  shown.lights = shown.band and lights_at(shown.position) or 0
  show_lamp(shown)
  show_all(shown, shown.band)
end

-- Levels -------------------------------------------------------------------------------------------------------------

---@param shown GaugeDisplay
local function show_slider(shown)
  local slider = shown.parts.slider
  local name, at = parts.place_slider(shown.full_end, shown.position)
  if shown.slider_name ~= name then
    shown.slider_name = name
    slider.sprite = name
  end
  slider.target = { entity = shown.entity, offset = at }
  shown.drawn_at = shown.position
end

-- Takes up a new level: the color changes at once, and shown.target says where the slider has to go.
---@param shown GaugeDisplay
---@param level? number
---@return boolean has_new_color
local function aim(shown, level)
  local band = level and bands.at(shown.config, level) or nil
  local has_new_color = band ~= shown.band
  if has_new_color then
    shown.band = band
    show_lamp(shown)
  end

  shown.target = level and clamp(level, 0, 1) or 0
  -- Filling up is only celebrated again after the level has been well below full.
  if shown.target < 0.9 then
    shown.is_armed = true
  end
  return has_new_color
end

--- Shows a level at once, for a gauge that nobody sees.
---@param shown GaugeDisplay
---@param level? number nil switches it off
function display.jump_to(shown, level)
  aim(shown, level)
  shown.position, shown.speed, shown.is_moving = shown.target, 0, false
  shown.climb, shown.flash, shown.sparkles = nil, nil, {}
  if shown.target >= 1 then
    shown.is_armed = false
  end
  if shown.drawn_at ~= shown.position then
    show_slider(shown)
  end
  shown.lights = shown.band and lights_at(shown.position) or 0
  show_all(shown, shown.band)
end

--- Sends a gauge to a level. Unless it is a small step, display.animate then moves it there.
---@param shown GaugeDisplay
---@param level? number nil switches it off
---@param tick uint32
function display.move_to(shown, level, tick)
  local has_new_color = aim(shown, level)
  local target = shown.target
  if has_new_color then
    shown.climb, shown.climbed = tick, 0
  end
  shown.is_moving = shown.is_moving
    or has_new_color
    or abs(target - shown.position) > CLOSE
    or (shown.is_armed and target >= 1)
  if shown.is_moving then
    return
  end

  shown.position, shown.speed = target, 0
  if abs(target - shown.drawn_at) > SLIDER_STEP or target == 0 or target == 1 then
    show_slider(shown)
  end
  show_lights(shown)
end

--- Without power everything goes dark, and the slider stays where it is.
---@param shown GaugeDisplay
function display.switch_off(shown)
  shown.band = nil
  show_lamp(shown)
  shown.climb, shown.flash, shown.sparkles, shown.lights = nil, nil, {}, 0
  shown.target, shown.speed, shown.is_moving = shown.position, 0, false
  show_all(shown, nil)
end

-- Movement -----------------------------------------------------------------------------------------------------------
-- Each of these does one tick of one movement, and returns whether there is more of it to come.

---@param shown GaugeDisplay
---@return boolean
local function swing(shown)
  local position, speed, target = shown.position, shown.speed, shown.target
  if position == target and speed == 0 then
    return false
  end

  local is_moving = abs(target - position) > AT_REST or abs(speed) > AT_REST_SPEED
  if is_moving then
    speed = speed + (target - position) * PULL - speed * DRAG
    position = position + speed
    if position < 0 or position > 1 then
      position, speed = clamp(position, 0, 1), -speed * 0.35
    end
  else
    position, speed = target, 0
  end
  shown.position, shown.speed = position, speed
  if abs(position - shown.drawn_at) > SLIDER_STEP or not is_moving then
    show_slider(shown)
  end
  return is_moving
end

---@param shown GaugeDisplay
---@param tick uint32
---@return boolean
local function climb(shown, tick)
  if not shown.climb then
    return false
  end
  local climbed = min(ROWS, floor((tick - shown.climb) / TICKS_PER_ROW) + 1)
  for index = shown.climbed + 1, climbed do
    shown.rows[index].band = shown.band
    show_row(shown, index)
  end
  shown.climbed = climbed
  if climbed == ROWS then
    shown.climb = nil
  end
  return true
end

---@param shown GaugeDisplay
local function let_off_steam(shown)
  local position = shown.entity.position
  local valve = parts.offset(
    shown.lamp_end,
    facing.is_lying(shown.entity) and LYING_VALVE or UPRIGHT_VALVE
  )
  shown.entity.surface.create_trivial_smoke({
    name = constants.steam,
    position = { position.x + valve[1], position.y + valve[2] },
  })
end

-- The flash is a window of a few rows that moves towards the full end. Only the rows at its two ends change.
---@param shown GaugeDisplay
---@param tick uint32
---@return boolean
local function flash(shown, tick)
  if shown.is_armed and shown.target >= 1 and shown.position > 0.97 then
    shown.is_armed, shown.flash, shown.flash_low, shown.flash_high = false, tick, 1, 0
  end
  if not shown.flash then
    return false
  end

  local since = tick - shown.flash
  local old_low, old_high = shown.flash_low, shown.flash_high
  shown.flash_high = min(ROWS, floor(since / TICKS_PER_ROW) + 1)
  shown.flash_low = max(1, floor((since - FLASH_LENGTH) / TICKS_PER_ROW) + 2)
  show_rows(shown, old_high + 1, shown.flash_high)
  show_rows(shown, old_low, shown.flash_low - 1)

  local after = since - ROWS * TICKS_PER_ROW
  if after >= PUFFS * PUFF_EVERY then
    shown.flash = nil
  elseif after >= 0 and after % PUFF_EVERY == 0 then
    let_off_steam(shown)
  end
  return true
end

---@param shown GaugeDisplay
---@param tick uint32
---@return boolean
local function sparkle(shown, tick)
  local is_moving = false
  for index, over in pairs(shown.sparkles) do
    if tick >= over then
      shown.sparkles[index] = nil
      show_row(shown, index)
    else
      is_moving = true
    end
  end
  return is_moving
end

--- One tick of movement.
---@param shown GaugeDisplay
---@param tick uint32
---@return boolean is_moving false once everything has settled
function display.animate(shown, tick)
  local is_swinging = swing(shown)
  show_lights(shown, tick)
  local is_climbing = climb(shown, tick)
  local is_flashing = flash(shown, tick)
  local is_sparkling = sparkle(shown, tick)
  shown.is_moving = is_swinging or is_climbing or is_flashing or is_sparkling
  return shown.is_moving
end

return display
