local sprites = require("features.offshore-outfall.sprites")

local PATH = "__factorio-macintacos-tweaks__/graphics/offshore-outfall/"
local FRAMES = 32

local graphics = { icon = PATH .. "icon.png" }

-- Still sheets are repeated so they can share a layer stack with the 32-frame ones.
local function sheet(name, extra)
  local size = sprites[name]
  local still = size.frame_count == 1
  local animation = {
    filename = PATH .. name .. ".png",
    priority = "high",
    width = size.width,
    height = size.height,
    line_length = size.line_length,
    frame_count = size.frame_count,
    repeat_count = still and FRAMES or nil,
    scale = size.scale,
    shift = size.shift,
  }
  for key, value in pairs(extra or {}) do
    animation[key] = value
  end
  return animation
end

local function machine(direction)
  return {
    layers = {
      sheet(direction .. "-body", { animation_speed = 0.5 }),
      sheet(direction .. "-moving", { animation_speed = 0.5 }),
      sheet(direction .. "-shadow", { animation_speed = 0.5, draw_as_shadow = true }),
    },
  }
end

local function visualisation(suffix, properties, extra)
  for _, direction in pairs({ "north", "east", "south", "west" }) do
    properties[direction .. "_animation"] = sheet(direction .. suffix, extra)
  end
  return properties
end

graphics.graphics_set = {
  animation = { north = machine("north"), east = machine("east"), south = machine("south"), west = machine("west") },
  working_visualisations = {
    visualisation("-foam", {
      fadeout = true, constant_speed = true, apply_recipe_tint = "secondary", render_layer = "ground-patch-higher2",
    }, { animation_speed = 0.5 }),
    -- The sight glass always shows which fluid the outfall is locked to.
    visualisation("-window", {
      always_draw = true, apply_recipe_tint = "quaternary", secondary_draw_order = 1,
    }, { animation_speed = 0.5 }),
    visualisation("-jet", {
      fadeout = true, constant_speed = true, apply_recipe_tint = "primary", secondary_draw_order = 2,
    }, { animation_speed = 0.5 }),
    -- Lava lights itself up; every other fluid has a transparent tint here.
    visualisation("-jet", {
      fadeout = true, constant_speed = true, apply_recipe_tint = "tertiary", secondary_draw_order = 3,
    }, { animation_speed = 0.5, draw_as_glow = true, blend_mode = "additive" }),
  },
}

graphics.circuit_connector = circuit_connector_definitions.create_vector(universal_connector_template, {
  { variation = 24, main_offset = util.by_pixel(-17, 5), shadow_offset = util.by_pixel(-15, 7), show_shadow = false },
  { variation = 26, main_offset = util.by_pixel(18, 8), shadow_offset = util.by_pixel(20, 17), show_shadow = true },
  { variation = 16, main_offset = util.by_pixel(-15, 5), shadow_offset = util.by_pixel(-13, 13), show_shadow = false },
  { variation = 26, main_offset = util.by_pixel(-22, 8), shadow_offset = util.by_pixel(-20, 17), show_shadow = true },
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
  selection_box = { { -0.5, -0.5 }, { 0.5, 0.5 } },
  tile_width = 1,
  tile_height = 1,
  selectable_in_game = false,
  subgroup = "extraction-machine-remnants",
  order = "a-d-c",
  time_before_removed = 60 * 60 * 15,
  expires = false,
  final_render_layer = "remnants",
  remove_on_tile_placement = false,
  animation = sheet("remnants", { direction_count = 1, repeat_count = 1 }),
}

return graphics
