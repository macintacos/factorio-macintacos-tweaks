-- Everything that moves on a gauge: the lights of the display, the slider, the threshold tags and the warning lamp.
--
-- The glow itself is a looping animation the game plays on its own. The script only steps in while something changes, only
-- for gauges on somebody's screen, and only touches the parts that look different afterwards.

local color = require("__mac-core__.color")
local constants = require("__mac-level-gauge__.constants")
local bands = require("__mac-level-gauge__.scripts.bands")
local facing = require("__mac-level-gauge__.scripts.facing")

local display = {}

local ROWS, LIGHTS = constants.rows, constants.lights_per_row
local PITCH = constants.scale_length / ROWS
local PREFIX = constants.entity .. "-"
-- The same layer as the body, so that a player who walks in front of the gauge is in front of all of it.
local LAYER = "object"

-- The slider hangs on a spring: it overshoots a little and settles. It goes straight to a level that is this close.
local PULL, DRAG = 0.006, 0.066
local AT_REST, AT_REST_SPEED = 0.004, 0.001
local CLOSE = 0.011
-- It is only redrawn once it has moved this far, about a tenth of a pixel.
local SLIDER_STEP = 0.0015
-- A row that comes on sparkles for a moment. In ticks.
local SPARKLE = 4
-- A new color, and the flash on filling up, climb the display row by row.
local TICKS_PER_ROW = 1.5
local FLASH_LENGTH = 10
-- Once the flash has reached the top, the relief valve lets off some steam.
local PUFFS, PUFF_EVERY = 5, 4
-- While the level rises or falls, arrows run through the lit rows in that direction. They move on by one row every few
-- frames, see art/pack_gauge.py. Otherwise the lights twinkle a little, each row in its own time.
local FRAMES_PER_ROW, ARROW_SPEED = 4, 0.5
local TWINKLE_SPEED, TWINKLE_OFFSET = 0.22, 11

local floor, max, min, abs = math.floor, math.max, math.min, math.abs

local function offset(record, along, across)
  if record.facing == "north" then
    return { across or 0, -along }
  end
  return { along, across or 0 }
end

-- Name and offset of a part that sits `along` tiles from the middle of the gauge towards its full end.
--
-- Within a layer the game draws from north to south, so whatever stands north of the middle of the gauge would vanish
-- behind the body. Those parts stand just south of the middle instead, and use a copy of the sprite that is drawn further
-- up. See graphics.lua for the copies.
local function place(record, part, along)
  local name, at = PREFIX .. record.facing .. "-" .. part, offset(record, along)
  local copy = at[2] < 0 and math.ceil(-at[2] / constants.copy_shift) or 0
  if copy > 0 then
    name = name .. "-" .. copy
  end
  return name, { at[1], at[2] + copy * constants.copy_shift + 0.01 }
end

-- Names of the animations of every row, worked out once: ROW_NAMES[facing][arrows][row][lights]
local ROW_NAMES = {}
for _, side in pairs({ "north", "east" }) do
  ROW_NAMES[side] = {}
  for arrows, part in pairs({ [false] = "glow", [true] = "arrow" }) do
    local rows = {}
    for index = 1, ROWS do
      rows[index] = {}
      for lit = 1, LIGHTS do
        rows[index][lit] =
          place({ facing = side }, part .. lit, (index - constants.drawn_row) * PITCH)
      end
    end
    ROW_NAMES[side][arrows] = rows
  end
end

-- The same for the slider: SLIDER_NAMES[facing][copy]
local SLIDER_NAMES =
  { north = { [0] = PREFIX .. "north-slider" }, east = { [0] = PREFIX .. "east-slider" } }
for copy = 1, math.ceil(constants.scale_length / 2 / constants.copy_shift) do
  SLIDER_NAMES.north[copy] = PREFIX .. "north-slider-" .. copy
end

local function clamp(value, low, high)
  return max(low, min(high, value))
end

-- Drawing ------------------------------------------------------------------------------------------------------------

local function icon_sprite(signal)
  local kind = signal and (signal.type or "item")
  if not kind then
    return nil
  end
  local path = (kind == "virtual" and "virtual-signal" or kind) .. "/" .. signal.name
  return helpers.is_valid_sprite_path(path) and path or nil
end

-- The tints for the lights of a threshold, normally and while they flash. A little of every channel, or pure red and blue
-- would look dull next to yellow. Black stays black.
local function tints(of)
  local r, g, b = color.channels(of)
  local least = 0.05 * max(r, g, b)
  return { r = max(r, least), g = max(g, least), b = max(b, least), a = 1 }, {
    r = min(1, (r + 1.4) / 2),
    g = min(1, (g + 1.4) / 2),
    b = min(1, (b + 1.4) / 2),
    a = 1,
  }
end

--- Removes everything that is drawn on a gauge.
---@param record GaugeRecord
function display.clear(record)
  for _, object in pairs(record.objects or {}) do
    if object.valid then
      object.destroy()
    end
  end
  record.objects, record.rows, record.slider, record.lamp, record.light =
    {}, {}, nil, nil, nil
end

local function add(record, object)
  record.objects[#record.objects + 1] = object
  return object
end

--- Draws all parts from scratch, at the position the gauge had. Needed when it is built, turned or set up differently.
---@param record GaugeRecord
function display.draw(record)
  display.clear(record)
  local entity, config = record.entity, record.config
  local surface = entity.surface
  local sideways = facing.is_lying(entity)
  record.facing = sideways and "east" or "north"
  local function draw(method, part, along, options)
    local name, at = place(record, part, along)
    options[method == "draw_animation" and "animation" or "sprite"] = name
    options.surface, options.render_layer, options.target =
      surface, LAYER, { entity = entity, offset = at }
    return add(record, rendering[method](options)), name
  end

  for index = 1, ROWS do
    -- What the row looks like at the moment, so that nothing is written twice.
    record.rows[index] = {
      lit = 0,
      name = ROW_NAMES[record.facing][false][index][1],
      wave = 0,
      object = draw("draw_animation", "glow1", (index - constants.drawn_row) * PITCH, {
        light_mode = "glow",
        visible = false,
        animation_speed = TWINKLE_SPEED,
        animation_offset = index * TWINKLE_OFFSET,
      }),
    }
  end
  for _, band in pairs(config.bands) do
    if band.color then
      band.tint, band.flash = tints(band.color)
      if config.signal then
        draw(
          "draw_sprite",
          "tag",
          (band.from / 100 - 0.5) * constants.scale_length,
          { tint = band.color }
        )
      end
    end
  end
  record.slider, record.slider_name =
    draw("draw_sprite", "slider", (record.position - 0.5) * constants.scale_length, {})
  record.slider_at = record.position
  record.lamp = draw(
    "draw_animation",
    "lamp",
    0,
    { light_mode = "glow", visible = false, animation_speed = TWINKLE_SPEED }
  )
  record.light = add(
    record,
    rendering.draw_light({
      sprite = "utility/light_medium",
      surface = surface,
      scale = 0.35,
      intensity = 0.45,
      minimum_darkness = 0.2,
      visible = false,
      target = { entity = entity, offset = offset(record, 1.55, sideways and -0.2 or 0) },
    })
  )
  local icon = icon_sprite(config.signal)
  if icon then
    add(
      record,
      rendering.draw_sprite({
        sprite = icon,
        surface = surface,
        render_layer = "entity-info-icon",
        only_in_alt_mode = true,
        x_scale = 0.34,
        y_scale = 0.34,
        target = {
          entity = entity,
          offset = offset(
            record,
            sideways and -1.5 or -1.42,
            sideways and -0.09 or -0.02
          ),
        },
      })
    )
  end
  record.lights, record.row_bands, record.sparkles = 0, {}, {}
  record.lamp_band, record.climb, record.flash = nil, nil, nil
  record.wave = 0
end

-- State --------------------------------------------------------------------------------------------------------------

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

local function show_lamp(record, band)
  local lit = band and record.config.bands[band].color or nil
  record.lamp.visible = lit ~= nil
  record.light.visible = lit ~= nil
  if lit then
    record.lamp.animation =
      place(record, band == lowest_band(record.config) and "alarm" or "lamp", 0)
    record.lamp.color = lit
    record.light.color = lit
  end
end

-- How many lights are on when the slider is at this position: one for every full percent.
local function lights_at(position)
  return floor(position * ROWS * LIGHTS + 1e-6)
end

-- Makes a row look the way it should by now.
local function show_row(record, index)
  local row, band = record.rows[index], record.row_bands[index]
  local flashing = record.flash
    and index >= record.flash_low
    and index <= record.flash_high
  local lit = not band and 0
    or flashing and LIGHTS
    or clamp(record.lights - (index - 1) * LIGHTS, 0, LIGHTS)
  local object = row.object
  if lit == 0 then
    if row.lit ~= 0 then
      row.lit = 0
      object.visible = false
    end
    return
  end

  local wave = record.wave
  local name = ROW_NAMES[record.facing][wave ~= 0][index][lit]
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
  local white = flashing or record.sparkles[index] ~= nil
  if row.band ~= band or row.white ~= white then
    row.band, row.white = band, white
    local colors = record.config.bands[band]
    object.color = white and colors.flash or colors.tint
  end
  if row.lit == 0 then
    object.visible = true
  end
  row.lit = lit
end

local function show_rows(record, from, to)
  for index = max(1, from), min(ROWS, to) do
    show_row(record, index)
  end
end

-- Switches lights on or off, up to this position of the slider. With a tick, rows that come on sparkle.
local function show_lights(record, position, tick)
  local old, new = record.lights, record.band and lights_at(position) or 0
  if new == old then
    return
  end
  record.lights = new
  local from, to =
    floor(min(old, new) / LIGHTS) + 1, floor((max(old, new) - 1) / LIGHTS) + 1
  if tick and new > old then
    for index = floor((old + LIGHTS - 1) / LIGHTS) + 1, to do
      record.sparkles[index] = tick + SPARKLE
    end
  end
  show_rows(record, from, to)
end

local function move_slider(record, position)
  -- What place() does, but this runs every tick while the slider moves.
  local along, side, copy, at =
    (position - 0.5) * constants.scale_length, record.facing, 0, nil
  if side == "north" then
    copy = along > 0 and math.ceil(along / constants.copy_shift) or 0
    at = { 0, copy * constants.copy_shift - along + 0.01 }
  else
    at = { along, 0.01 }
  end
  local name = SLIDER_NAMES[side][copy]
  if record.slider_name ~= name then
    record.slider_name = name
    record.slider.sprite = name
  end
  record.slider.target = { entity = record.entity, offset = at }
  record.slider_at = position
end

--- Which way the arrows run.
---@param record GaugeRecord
---@param wave integer 1: rising, -1: falling, 0: steady
function display.set_wave(record, wave)
  if record.wave ~= wave then
    record.wave = wave
    show_rows(record, 1, floor((record.lights - 1) / LIGHTS) + 1)
  end
end

local function steam(record)
  local entity = record.entity
  local position = entity.position
  local valve = offset(
    record,
    record.facing == "north" and 1.93 or -1.40,
    record.facing == "north" and 0.33 or 0.2
  )
  entity.surface.create_trivial_smoke({
    name = constants.steam,
    position = { position.x + valve[1], position.y + valve[2] },
  })
end

-- Shows the present level at once, without any show.
local function jump(record)
  record.position, record.speed, record.climb, record.flash = record.target, 0, nil, nil
  record.sparkles = {}
  if record.target >= 1 then
    record.armed = false
  end
  if record.slider_at ~= record.position then
    move_slider(record, record.position)
  end
  record.lights = record.band and lights_at(record.position) or 0
  for index = 1, ROWS do
    record.row_bands[index] = record.band
    show_row(record, index)
  end
end

--- Sends a gauge to a level.
---@param record GaugeRecord
---@param level? number nil switches it off
---@param tick uint32
---@param with_show boolean without it, the gauge is at the level at once
---@return boolean is_moving true if display.animate has to be called from now on
function display.set_level(record, level, tick, with_show)
  local target = level and clamp(level, 0, 1) or 0
  local band = level and bands.at(record.config, level) or nil
  local new_band = band ~= record.band or record.lamp_band == nil
  if new_band then
    record.band, record.lamp_band = band, band or 0
    show_lamp(record, band)
  end
  -- Filling up is only celebrated again after the level has been well below full.
  if target < 0.9 then
    record.armed = true
  end
  record.target = target
  if not with_show then
    jump(record)
    return false
  end
  if new_band then
    record.climb, record.climbed = tick, 0
  end
  if
    record.is_moving
    or new_band
    or abs(target - record.position) > CLOSE
    or (record.armed and target >= 1)
  then
    return true
  end
  -- Such a small step doesn't need the spring.
  record.position, record.speed = target, 0
  if abs(target - record.slider_at) > SLIDER_STEP or target == 0 or target == 1 then
    move_slider(record, target)
  end
  show_lights(record, target)
  return false
end

--- Without power everything goes dark, and the slider stays where it is.
---@param record GaugeRecord
function display.switch_off(record)
  record.band, record.lamp_band = nil, nil
  show_lamp(record, nil)
  record.climb, record.flash, record.sparkles, record.lights = nil, nil, {}, 0
  record.target, record.speed = record.position, 0
  for index = 1, ROWS do
    record.row_bands[index] = nil
    show_row(record, index)
  end
end

-- The flash is a window of a few rows that moves up. Only the rows at its two ends change.
local function move_flash(record, tick)
  local since = tick - record.flash
  local old_low, old_high = record.flash_low, record.flash_high
  record.flash_high = min(ROWS, floor(since / TICKS_PER_ROW) + 1)
  record.flash_low = max(1, floor((since - FLASH_LENGTH) / TICKS_PER_ROW) + 2)
  show_rows(record, old_high + 1, record.flash_high)
  show_rows(record, old_low, record.flash_low - 1)

  local after = since - ROWS * TICKS_PER_ROW
  if after >= 0 and after % PUFF_EVERY == 0 then
    steam(record)
  end
  if after > PUFFS * PUFF_EVERY then
    record.flash = nil
  end
end

--- One tick of movement.
---@param record GaugeRecord
---@param tick uint32
---@return boolean is_moving false once everything has settled
function display.animate(record, tick)
  local moving = false

  local position, speed, target = record.position, record.speed, record.target
  if position ~= target or speed ~= 0 then
    if abs(target - position) > AT_REST or abs(speed) > AT_REST_SPEED then
      speed = speed + (target - position) * PULL - speed * DRAG
      position = position + speed
      if position < 0 or position > 1 then
        position, speed = clamp(position, 0, 1), -speed * 0.35
      end
      moving = true
    else
      position, speed = target, 0
    end
    record.position, record.speed = position, speed
    if abs(position - record.slider_at) > SLIDER_STEP or not moving then
      move_slider(record, position)
    end
  end
  show_lights(record, position, tick)

  if record.climb then
    local climbed = min(ROWS, floor((tick - record.climb) / TICKS_PER_ROW) + 1)
    for index = record.climbed + 1, climbed do
      record.row_bands[index] = record.band
      show_row(record, index)
    end
    record.climbed = climbed
    if climbed == ROWS then
      record.climb = nil
    end
    moving = true
  end

  if record.armed and target >= 1 and position > 0.97 then
    record.armed, record.flash, record.flash_low, record.flash_high = false, tick, 1, 0
  end
  if record.flash then
    move_flash(record, tick)
    moving = true
  end

  for index, over in pairs(record.sparkles) do
    if tick >= over then
      record.sparkles[index] = nil
      show_row(record, index)
    else
      moving = true
    end
  end
  return moving
end

return display
