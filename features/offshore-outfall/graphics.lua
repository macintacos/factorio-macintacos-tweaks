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
    animation_speed = size.frame_count > 1 and 0.5 or nil,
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

graphics.graphics_set = {
  animation = { north = machine("north"), east = machine("east"), south = machine("south"), west = machine("west") },
  status_colors = {
    working = { 0.25, 1, 0.35, 1 },
    low_power = { 1, 0.6, 0.1, 1 },
    idle = { 1, 0.6, 0.1, 1 },
    insufficient_input = { 1, 0.6, 0.1, 1 },
    full_output = { 1, 0.6, 0.1, 1 },
    disabled = { 1, 0.16, 0.1, 1 },
    no_power = { 0, 0, 0, 0 },
  },
  -- Recipe tints: primary is the falling fluid, secondary its foam, tertiary the light it gives off (only lava has any)
  -- and quaternary the fluid in the basin, which always shows what the outfall is locked to.
  working_visualisations = {
    visualisation("-foam", {
      fadeout = true, constant_speed = true, apply_recipe_tint = "secondary", render_layer = "ground-patch-higher2",
    }),
    visualisation("-pool", { always_draw = true, apply_recipe_tint = "quaternary" }),
    visualisation("-pool", { always_draw = true, apply_recipe_tint = "tertiary" }, GLOW),
    visualisation("-lit", { always_draw = true, apply_recipe_tint = "tertiary" }, GLOW),
    visualisation("-gloss", { always_draw = true }, SHINE),
    visualisation("-jet", { fadeout = true, constant_speed = true, apply_recipe_tint = "primary" }),
    visualisation("-jet", { fadeout = true, constant_speed = true, apply_recipe_tint = "tertiary" }, GLOW),
    visualisation("-shine", { fadeout = true, constant_speed = true }, SHINE),
    visualisation("-wheel", { always_draw = true }),
    visualisation("-lamps", { always_draw = true, apply_tint = "status" }, GLOW),
  },
}

graphics.circuit_connector = circuit_connector_definitions.create_vector(universal_connector_template, {
  { variation = 24, main_offset = util.by_pixel(-31, 0), shadow_offset = util.by_pixel(-29, 8), show_shadow = false },
  { variation = 26, main_offset = util.by_pixel(-9, 21), shadow_offset = util.by_pixel(-7, 29), show_shadow = true },
  { variation = 24, main_offset = util.by_pixel(-31, 4), shadow_offset = util.by_pixel(-29, 12), show_shadow = false },
  { variation = 26, main_offset = util.by_pixel(7, 21), shadow_offset = util.by_pixel(9, 29), show_shadow = true },
})

graphics.water_reflection = {
  pictures = {
    filename = PATH .. "reflection.png",
    priority = "extra-high",
    width = 132,
    height = 156,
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
  selection_box = { { -1, -0.5 }, { 1, 0.5 } },
  tile_width = 2,
  tile_height = 1,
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
