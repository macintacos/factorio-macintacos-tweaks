-- The parts that are drawn on a gauge: which sprite each one takes, and where it goes.

local constants = require("__mac-level-gauge__.constants")
local facing = require("__mac-level-gauge__.scripts.facing")

local parts = {}

---@class GaugeParts
---@field all LuaRenderObject[]
---@field rows LuaRenderObject[] the lights, from the bottom up
---@field slider LuaRenderObject
---@field lamp LuaRenderObject
---@field light LuaRenderObject what the lamp casts on its surroundings

local ROWS, LIGHTS = constants.rows, constants.lights_per_row
local PITCH = constants.scale_length / ROWS
local PREFIX = constants.entity .. "-"
-- The same layer as the body, so that a player who walks in front of the gauge is in front of all of it.
local LAYER = "object"
local LAMP_SPEED = 0.22

--- The offset of a point from the middle of a gauge.
---@param side GaugeFacing
---@param along number tiles towards the full end
---@param across? number tiles to the right on an upright gauge, down on a lying one
---@return { [1]: number, [2]: number }
function parts.offset(side, along, across)
  if side == "north" then
    return { across or 0, -along }
  end
  return { along, across or 0 }
end

--- Name and offset of a part that sits `along` tiles from the middle of the gauge towards its full end.
---
--- Within a layer the game draws from north to south, so whatever stands north of the middle of the gauge would vanish
--- behind the body. Those parts stand just south of the middle instead, and use a copy of the sprite that is drawn further
--- up. See prototypes/graphics.lua for the copies.
---@param side GaugeFacing
---@param part string
---@param along number
---@return string name
---@return { [1]: number, [2]: number } offset
function parts.place(side, part, along)
  local name, at = PREFIX .. side .. "-" .. part, parts.offset(side, along)
  local copy = at[2] < 0 and math.ceil(-at[2] / constants.copy_shift) or 0
  if copy > 0 then
    name = name .. "-" .. copy
  end
  return name, { at[1], at[2] + copy * constants.copy_shift + 0.01 }
end

--- How far along the gauge a position on its scale is.
---@param position number 0 at the bottom, 1 at the top
---@return number
function parts.along(position)
  return (position - 0.5) * constants.scale_length
end

local function row_along(index)
  return (index - constants.drawn_row) * PITCH
end

-- Worked out once, because the lights change all the time: ROW_NAMES[side][has_arrows][index][lit]
local ROW_NAMES = {}
for _, side in pairs({ "north", "east" }) do
  ROW_NAMES[side] = {}
  for has_arrows, part in pairs({ [false] = "glow", [true] = "arrow" }) do
    local rows = {}
    for index = 1, ROWS do
      rows[index] = {}
      for lit = 1, LIGHTS do
        rows[index][lit] = parts.place(side, part .. lit, row_along(index))
      end
    end
    ROW_NAMES[side][has_arrows] = rows
  end
end

--- The animation of a row with this many lights on.
---@param side GaugeFacing
---@param has_arrows boolean
---@param index integer
---@param lit integer
---@return string
function parts.row_name(side, has_arrows, index, lit)
  return ROW_NAMES[side][has_arrows][index][lit]
end

-- Drawing ------------------------------------------------------------------------------------------------------------

local function draw_sprite(entity, part, along, tint)
  local name, at = parts.place(facing.of(entity), part, along)
  return rendering.draw_sprite({
    sprite = name,
    tint = tint,
    surface = entity.surface,
    render_layer = LAYER,
    target = { entity = entity, offset = at },
  })
end

local function draw_glow(entity, part, along, speed)
  local name, at = parts.place(facing.of(entity), part, along)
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
  local side = facing.of(entity)
  return rendering.draw_light({
    sprite = "utility/light_medium",
    surface = entity.surface,
    scale = 0.35,
    intensity = 0.45,
    minimum_darkness = 0.2,
    visible = false,
    target = {
      entity = entity,
      offset = parts.offset(side, 1.55, side == "east" and -0.2 or 0),
    },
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
  local is_lying = facing.of(entity) == "east"
  return rendering.draw_sprite({
    sprite = sprite,
    surface = entity.surface,
    render_layer = "entity-info-icon",
    only_in_alt_mode = true,
    x_scale = 0.34,
    y_scale = 0.34,
    target = {
      entity = entity,
      offset = is_lying and parts.offset("east", -1.5, -0.09)
        or parts.offset("north", -1.42, -0.02),
    },
  })
end

--- Draws all parts of a gauge, with its lights and its lamp off.
---@param entity LuaEntity
---@param config GaugeConfig
---@param position number of the slider
---@return GaugeParts
function parts.draw(entity, config, position)
  local all, rows = {}, {}
  local function add(object)
    all[#all + 1] = object
    return object
  end

  for index = 1, ROWS do
    rows[index] = add(draw_glow(entity, "glow1", row_along(index)))
  end
  for _, band in ipairs(config.signal and config.bands or {}) do
    if band.color then
      add(draw_sprite(entity, "tag", parts.along(band.from / 100), band.color))
    end
  end
  local icon = icon_sprite(config.signal)
  if icon then
    add(draw_icon(entity, icon))
  end
  return {
    all = all,
    rows = rows,
    slider = add(draw_sprite(entity, "slider", parts.along(position))),
    lamp = add(draw_glow(entity, "lamp", 0, LAMP_SPEED)),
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
