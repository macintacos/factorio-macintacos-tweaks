local constants = require("features.offshore-outfall.constants")
local sprites = require("features.offshore-outfall.sprites")

local PATH = "__factorio-macintacos-tweaks__/graphics/offshore-outfall/"

local graphics = { icon = PATH .. "icon.png" }

local function sheet(name, extra)
  local size = sprites[name]
  local animation = {
    filename = PATH .. name .. ".png",
    priority = "high",
    width = size.width,
    height = size.height,
    line_length = size.line_length,
    frame_count = size.frame_count,
    animation_speed = size.frame_count > 1 and 1 or nil,
    scale = size.scale,
    shift = size.shift,
  }
  for key, value in pairs(extra or {}) do
    animation[key] = value
  end
  return animation
end

local function machine(direction)
  return { layers = { sheet(direction .. "-body"), sheet(direction .. "-shadow", { draw_as_shadow = true }) } }
end

-- Later entries are drawn over earlier ones.
local order = 0
local function visualisation(suffix, properties, extra)
  order = order + 1
  properties.secondary_draw_order = order
  for _, direction in pairs({ "north", "east", "south", "west" }) do
    properties[direction .. "_animation"] = sheet(direction .. suffix, extra)
  end
  return properties
end

local SHINE = { blend_mode = "additive" }
local GLOW = { blend_mode = "additive", draw_as_glow = true }

-- With less than its full flow, the outfall works for a moment and waits for more. The game slows its animations down to
-- match. These states bridge the waits, so the outfall only looks off when it has done nothing for almost a second. A
-- state looks at the machine when it ends, two ticks after it began for each unit of its duration. 32 states are allowed.
local states = {}
local function state(name, duration, next_active, next_inactive)
  states[#states + 1] = { name = name, duration = duration, next_active = next_active, next_inactive = next_inactive }
end
local WAITS = 26
state("off", 1, "filling-1", "off")
state("filling-1", 2, "filling-2", "filling-2")
state("filling-2", 2, "on-0", "on-0")
for i = 0, WAITS do
  state("on-" .. i, 1, "on-0", i < WAITS and "on-" .. (i + 1) or "draining-1")
end
state("draining-1", 3, "on-0", "draining-2")
state("draining-2", 3, "on-0", "off")

local visualisations = {}
local function always(suffix, properties, extra)
  properties.always_draw = true
  visualisations[#visualisations + 1] = visualisation(suffix, properties, extra)
end

-- Draws a still picture in steps of strength: { [1] = states at full strength, [2] = states at two thirds, [3] = ... }.
-- Only still ones, because an animation starts over whenever the state changes.
local function by_state(suffix, properties, extra, steps)
  for step, filter in pairs(steps) do
    local strength = 1 - (step - 1) / 3
    local own, sprite = table.deepcopy(properties), table.deepcopy(extra or {})
    own.draw_in_states, own.draw_when_state_filter_matches = filter.states, not filter.except
    sprite.tint = step > 1 and { strength, strength, strength, strength } or nil
    always(suffix, own, sprite)
  end
end

local HALF_FULL, NEARLY_DRY = { "filling-2", "draining-1" }, { "filling-1", "draining-2" }
local WET = {
  { states = { "off", "filling-1", "filling-2", "draining-1", "draining-2" }, except = true },
  { states = HALF_FULL },
  { states = NEARLY_DRY },
}
local DRY = { { states = { "off" } }, { states = NEARLY_DRY }, { states = HALF_FULL } }

-- The fluid in the basin and the chute is always there, moving at the speed of the machine. When the outfall is off, a
-- picture of the dry basin covers it. Recipe tints: quaternary is the fluid, tertiary the light it gives off (only lava
-- has any). control.lua draws the fluid that falls from the chute.
always("-pool", { apply_recipe_tint = "quaternary" })
always("-pool", { apply_recipe_tint = "tertiary" }, SHINE)
always("-gloss", {}, SHINE)
by_state("-dry", {}, nil, DRY)
by_state("-pool", { apply_recipe_tint = "tertiary" }, { draw_as_light = true, frame_count = 1, line_length = 1 }, WET)
by_state("-lit", { apply_recipe_tint = "tertiary" }, GLOW, WET)
always("-wheel", {})
always("-lamps", { draw_in_states = { "off" }, draw_when_state_filter_matches = false }, {
  blend_mode = "additive", draw_as_glow = true, tint = { 0.25, 1, 0.35, 1 },
})
always("-lamps", { draw_in_states = { "off" }, apply_tint = "status" }, GLOW)

-- The falling fluid, one animation for every fluid and direction. Tints: primary is the fluid, secondary its foam and
-- tertiary the light it gives off.
function graphics.falling_fluid(fluid, tints)
  local animations = {}
  for direction, name in pairs(constants.directions) do
    local function add(part, ...)
      animations[#animations + 1] = { type = "animation", name = constants.falling(part, fluid, direction), layers = { ... } }
    end
    add("jet", sheet(name .. "-jet", { tint = tints.primary }), sheet(name .. "-shine", SHINE))
    add("foam", sheet(name .. "-foam", { tint = tints.secondary }))
    if tints.tertiary[4] > 0 then
      add("glow", sheet(name .. "-jet", { tint = tints.tertiary, blend_mode = "additive" }))
    end
  end
  return animations
end

local AMBER, NONE = { 1, 0.6, 0.1, 1 }, { 0, 0, 0, 0 }
graphics.graphics_set = {
  animation = { north = machine("north"), east = machine("east"), south = machine("south"), west = machine("west") },
  states = states,
  status_colors = {
    working = NONE,
    low_power = NONE,
    idle = AMBER,
    insufficient_input = AMBER,
    full_output = AMBER,
    disabled = { 1, 0.16, 0.1, 1 },
    no_power = NONE,
  },
  working_visualisations = visualisations,
}

-- The model has a mount for the connector in every direction: a cabinet between the domes, or a plate on the deck.
graphics.circuit_connector = circuit_connector_definitions.create_vector(universal_connector_template, {
  { variation = 26, main_offset = util.by_pixel(0, 8.5), shadow_offset = util.by_pixel(0, 8.5), show_shadow = false },
  { variation = 26, main_offset = util.by_pixel(5.5, 12.5), shadow_offset = util.by_pixel(5.5, 12.5), show_shadow = false },
  { variation = 26, main_offset = util.by_pixel(0, -30), shadow_offset = util.by_pixel(0, -30), show_shadow = false },
  { variation = 26, main_offset = util.by_pixel(-5.5, 12.5), shadow_offset = util.by_pixel(-5.5, 12.5), show_shadow = false },
})

graphics.water_reflection = {
  pictures = {
    filename = PATH .. "reflection.png",
    priority = "extra-high",
    width = 132,
    height = 192,
    shift = util.by_pixel(0, 19),
    variation_count = 4,
    scale = 1,
  },
  rotate = false,
  orientation_to_variation = true,
}

graphics.remnants = {
  type = "corpse",
  name = "mac-offshore-outfall-remnants",
  icon = graphics.icon,
  flags = { "placeable-neutral", "building-direction-8-way", "not-on-map" },
  hidden_in_factoriopedia = true,
  selection_box = { { -1, -1 }, { 1, 1 } },
  tile_width = 2,
  tile_height = 2,
  selectable_in_game = false,
  subgroup = "extraction-machine-remnants",
  order = "a-d-c",
  time_before_removed = 60 * 60 * 15,
  expires = false,
  final_render_layer = "remnants",
  remove_on_tile_placement = false,
  animation = sheet("remnants", { direction_count = 1 }),
}

return graphics
