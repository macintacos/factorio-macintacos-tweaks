-- The parts that are drawn on a gauge: which sprite each one takes, and where it goes.

local constants = require("__mac-level-gauge__.constants")
local facing = require("__mac-level-gauge__.scripts.facing")

local parts = {}

---@class GaugeParts
---@field all LuaRenderObject[]
---@field rows LuaRenderObject[] the lights, from the empty end to the full one
---@field slider LuaRenderObject
---@field lamp LuaRenderObject
---@field light LuaRenderObject what the lamp casts on its surroundings

local ROWS, LIGHTS = constants.rows, constants.lights_per_row
local PITCH = constants.scale_length / ROWS
local PREFIX = constants.entity .. "-"
-- The slider and the lights look the same on a gauge that was turned around, so there is one set for either way to stand.
local DISPLAYS = { north = "north", south = "north", east = "east", west = "east" }
-- The same layer as the body, so that a player who walks in front of the gauge is in front of all of it.
local LAYER = "object"
local LAMP_SPEED = 0.22
-- One tile towards each end, to the right and down.
local AHEAD = { north = { 0, -1 }, east = { 1, 0 }, south = { 0, 1 }, west = { -1, 0 } }

--- A point on a gauge, in tiles from its middle.
---@class GaugePoint
---@field along number towards one of its ends
---@field across? number to the right for somebody who looks towards that end
---@field up? number how much further up the screen it is, because it is above the ground

-- On the plate at the foot, and in the bulb of the lamp. See _build_foot and LAMP_Y in art/src/mac_tweaks_art/gauge.py.
local PLATE = { along = -1.5, across = -0.02, up = 0.08 }
local LAMP = { along = 1.55, up = 0.12 }

--- The offset of a point from the middle of a gauge.
---@param side GaugeSide the end that the point is measured towards
---@param point GaugePoint
---@return { [1]: number, [2]: number }
function parts.offset(side, point)
  local right, down = AHEAD[side][1], AHEAD[side][2]
  local along, across = point.along, point.across or 0
  return {
    along * right - across * down,
    along * down + across * right - (point.up or 0),
  }
end

--- Name and offset of a part that sits `along` tiles from the middle of the gauge towards one of its ends.
---
--- Within a layer the game draws from north to south, so whatever stands north of the middle of the gauge would vanish
--- behind the body. Those parts stand just south of the middle instead, and use a copy of the sprite that is drawn further
--- up. See prototypes/graphics.lua for the copies.
---@param side GaugeSide
---@param part string with the way that the gauge on its sprite stands, like "north-slider"
---@param along number
---@return string name
---@return { [1]: number, [2]: number } offset
local function place(side, part, along)
  local name, at = PREFIX .. part, parts.offset(side, { along = along })
  local copy = at[2] < 0 and math.ceil(-at[2] / constants.copy_shift) or 0
  if copy > 0 then
    name = name .. "-" .. copy
  end
  return name, { at[1], at[2] + copy * constants.copy_shift + 0.01 }
end

-- How far towards the full end a position on the scale is, from 0 where the gauge is empty to 1 where it is full.
local function scale_along(position)
  return (position - 0.5) * constants.scale_length
end

--- Name and offset of the slider.
---@param full_end GaugeSide
---@param position number from 0 to 1
---@return string name
---@return { [1]: number, [2]: number } offset
function parts.place_slider(full_end, position)
  return place(full_end, DISPLAYS[full_end] .. "-slider", scale_along(position))
end

--- Name and offset of the glow of the lamp.
---@param lamp_end GaugeSide
---@param part "lamp"|"alarm"
---@return string name
---@return { [1]: number, [2]: number } offset
function parts.place_lamp(lamp_end, part)
  return place(lamp_end, lamp_end .. "-" .. part, 0)
end

-- Rows count from the empty end. The row on the sprite has another number when that is at the top or on the right.
local function row_along(full_end, index)
  local is_reversed = full_end ~= DISPLAYS[full_end]
  local drawn_row = is_reversed and ROWS + 1 - constants.drawn_row or constants.drawn_row
  return (index - drawn_row) * PITCH
end

-- Worked out once, because the lights change all the time: ROW_NAMES[full_end][has_arrows][index][lit]
local ROW_NAMES = {}
for full_end, stand in pairs(DISPLAYS) do
  ROW_NAMES[full_end] = {}
  for has_arrows, part in pairs({ [false] = "glow", [true] = "arrow" }) do
    local rows = {}
    for index = 1, ROWS do
      rows[index] = {}
      for lit = 1, LIGHTS do
        rows[index][lit] =
          place(full_end, stand .. "-" .. part .. lit, row_along(full_end, index))
      end
    end
    ROW_NAMES[full_end][has_arrows] = rows
  end
end

--- The animation of a row with this many lights on.
---@param full_end GaugeSide
---@param has_arrows boolean
---@param index integer
---@param lit integer
---@return string
function parts.row_name(full_end, has_arrows, index, lit)
  return ROW_NAMES[full_end][has_arrows][index][lit]
end

-- Drawing ------------------------------------------------------------------------------------------------------------

local function draw_sprite(entity, name, at, tint)
  return rendering.draw_sprite({
    sprite = name,
    tint = tint,
    surface = entity.surface,
    render_layer = LAYER,
    target = { entity = entity, offset = at },
  })
end

local function draw_glow(entity, name, at, speed)
  return rendering.draw_animation({
    animation = name,
    animation_speed = speed,
    light_mode = "glow",
    visible = false,
    surface = entity.surface,
    render_layer = LAYER,
    target = { entity = entity, offset = at },
  })
end

local function draw_light(entity)
  return rendering.draw_light({
    sprite = "utility/light_medium",
    surface = entity.surface,
    scale = 0.35,
    intensity = 0.45,
    minimum_darkness = 0.2,
    visible = false,
    target = { entity = entity, offset = parts.offset(facing.lamp_end(entity), LAMP) },
  })
end

local function icon_sprite(signal)
  local kind = signal and (signal.type or "item")
  if not kind then
    return nil
  end
  local path = (kind == "virtual" and "virtual-signal" or kind) .. "/" .. signal.name
  return helpers.is_valid_sprite_path(path) and path or nil
end

local function draw_icon(entity, sprite)
  return rendering.draw_sprite({
    sprite = sprite,
    surface = entity.surface,
    render_layer = "entity-info-icon",
    only_in_alt_mode = true,
    x_scale = 0.34,
    y_scale = 0.34,
    target = { entity = entity, offset = parts.offset(facing.lamp_end(entity), PLATE) },
  })
end

--- Draws all parts of a gauge, with its lights and its lamp off.
---@param entity LuaEntity
---@param config GaugeConfig
---@param position number of the slider
---@return GaugeParts
function parts.draw(entity, config, position)
  local lamp_end, full_end = facing.lamp_end(entity), facing.full_end(entity, config)
  local all, rows = {}, {}
  local function add(object)
    all[#all + 1] = object
    return object
  end

  for index = 1, ROWS do
    local name, at =
      place(full_end, DISPLAYS[full_end] .. "-glow1", row_along(full_end, index))
    rows[index] = add(draw_glow(entity, name, at))
  end
  for _, band in ipairs(config.signal and config.bands or {}) do
    if band.color then
      -- The scale is on one of the two rails, so its tags depend on where the lamp is.
      local name, at = place(full_end, lamp_end .. "-tag", scale_along(band.from / 100))
      add(draw_sprite(entity, name, at, band.color))
    end
  end
  local icon = icon_sprite(config.signal)
  if icon then
    add(draw_icon(entity, icon))
  end
  local slider_name, slider_at = parts.place_slider(full_end, position)
  local lamp_name, lamp_at = parts.place_lamp(lamp_end, "lamp")
  return {
    all = all,
    rows = rows,
    slider = add(draw_sprite(entity, slider_name, slider_at)),
    lamp = add(draw_glow(entity, lamp_name, lamp_at, LAMP_SPEED)),
    light = add(draw_light(entity)),
  }
end

--- Removes what is drawn on a gauge.
---@param drawn GaugeParts
function parts.clear(drawn)
  for _, object in ipairs(drawn.all) do
    if object.valid then
      object.destroy()
    end
  end
end

return parts
