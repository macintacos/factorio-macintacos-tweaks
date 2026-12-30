local item_sounds = require("__base__.prototypes.item_sounds")
local hit_effects = require("__base__.prototypes.entity.hit-effects")
local sounds = require("__base__.prototypes.entity.sounds")
local constants = require("__mac-offshore-outfall__.constants")
local graphics = require("__mac-offshore-outfall__.prototypes.graphics")

-- Placement and flow rate are copied from the offshore pump, and power and unlock from the regular pump, in
-- data-final-fixes once other mods have finished changing them. The values here are the vanilla ones.
local pump = data.raw["offshore-pump"]["offshore-pump"]

data:extend({
  { type = "recipe-category", name = constants.category, hidden = true },
  {
    type = "item",
    name = constants.entity,
    icon = graphics.icon,
    subgroup = "extraction-machine",
    order = "b[fluids]-a[offshore-pump]-b[outfall]",
    inventory_move_sound = item_sounds.fluid_inventory_move,
    pick_sound = item_sounds.fluid_inventory_pickup,
    drop_sound = item_sounds.fluid_inventory_move,
    place_result = constants.entity,
    stack_size = 20,
  },
  {
    type = "recipe",
    name = constants.entity,
    enabled = false,
    ingredients = {
      { type = "item", name = "pipe", amount = 6 },
      { type = "item", name = "iron-gear-wheel", amount = 4 },
      { type = "item", name = "electronic-circuit", amount = 4 },
    },
    results = { { type = "item", name = constants.entity, amount = 1 } },
  },
  graphics.remnants,
  {
    -- An assembling machine whose recipe is locked to the fluid it stands in. That gives us an input that refuses other
    -- fluids, circuit conditions and consumption statistics from the engine, with no per-tick script.
    type = "assembling-machine",
    name = constants.entity,
    icon = graphics.icon,
    flags = { "placeable-neutral", "player-creation", "filter-directions" },
    minable = { mining_time = 0.1, result = constants.entity },
    max_health = 300,
    corpse = graphics.remnants.name,
    dying_explosion = "offshore-pump-explosion",
    resistances = table.deepcopy(pump.resistances),
    collision_mask = table.deepcopy(pump.collision_mask),
    -- Two by two tiles on land. The front reaches out over the fluid as far as the offshore pump does.
    collision_box = { { -0.95, -1.55 }, { 0.95, 0.8 } },
    selection_box = { { -1, -1.99 }, { 1, 0.99 } },
    tile_width = 2,
    tile_height = 2,
    tile_buildability_rules = table.deepcopy(pump.tile_buildability_rules),
    placeable_position_visualization = table.deepcopy(
      pump.placeable_position_visualization
    ),
    damaged_trigger_effect = hit_effects.entity(),
    impact_category = "metal",
    crafting_categories = { constants.category },
    crafting_speed = 1,
    energy_source = {
      type = "electric",
      usage_priority = "secondary-input",
      drain = "2kW",
    },
    energy_usage = "58kW",
    allowed_effects = {},
    module_slots = 0,
    fluid_boxes_off_when_no_fluid_recipe = false,
    fluid_boxes = {
      {
        production_type = "input",
        volume = 800,
        pipe_covers = pipecoverspictures(),
        pipe_connections = {
          {
            flow_direction = "input",
            direction = defines.direction.south,
            position = { -0.5, 0.5 },
          },
          {
            flow_direction = "input",
            direction = defines.direction.south,
            position = { 0.5, 0.5 },
          },
        },
      },
    },
    circuit_connector = graphics.circuit_connector,
    circuit_wire_max_distance = default_circuit_wire_max_distance,
    icon_draw_specification = { scale = 0.5, shift = { 0, -0.1 } },
    show_recipe_icon_on_map = false,
    open_sound = sounds.machine_open,
    close_sound = sounds.machine_close,
    working_sound = {
      sound = {
        filename = "__base__/sound/entity/pump/pump-fluid-flow.ogg",
        volume = 0.5,
        audible_distance_modifier = 0.6,
      },
      max_sounds_per_prototype = 3,
      fade_in_ticks = 10,
      fade_out_ticks = 30,
    },
    graphics_set = graphics.graphics_set,
    water_reflection = graphics.water_reflection,
  },
})
