local hit_effects = require("__base__.prototypes.entity.hit-effects")
local item_sounds = require("__base__.prototypes.item_sounds")
local smoke_animations = require("__base__.prototypes.entity.smoke-animations")
local sounds = require("__base__.prototypes.entity.sounds")
local constants = require("__mac-level-gauge__.constants")
local graphics = require("__mac-level-gauge__.prototypes.graphics")
require("__mac-level-gauge__.prototypes.styles")

data:extend(graphics.parts)

-- The invisible lamps that draw the power for a gauge, because combinators can't.
for name, box in pairs({
  [constants.power.north] = { { -0.35, -1.85 }, { 0.35, 1.85 } },
  [constants.power.east] = { { -1.85, -0.35 }, { 1.85, 0.35 } },
}) do
  data:extend({
    {
      type = "lamp",
      name = name,
      localised_name = { "entity-name." .. constants.entity },
      icon = graphics.icon,
      flags = {
        "placeable-neutral",
        "placeable-off-grid",
        "not-on-map",
        "not-blueprintable",
        "not-deconstructable",
        "not-upgradable",
        "not-selectable-in-game",
        "not-in-kill-statistics",
        "hide-alt-info",
        "no-copy-paste",
      },
      hidden = true,
      hidden_in_factoriopedia = true,
      selectable_in_game = false,
      collision_box = box,
      collision_mask = { layers = {} },
      energy_source = { type = "electric", usage_priority = "secondary-input" },
      energy_usage_per_tick = constants.power_kilowatts .. "kW",
      always_on = true,
    },
  })
end

data:extend({
  {
    type = "item",
    name = constants.entity,
    icon = graphics.icon,
    subgroup = "circuit-network",
    order = "s[display-panel]-b[gauge]",
    inventory_move_sound = item_sounds.mechanical_inventory_move,
    pick_sound = item_sounds.mechanical_inventory_pickup,
    drop_sound = item_sounds.mechanical_inventory_move,
    place_result = constants.entity,
    stack_size = 20,
  },
  {
    type = "recipe",
    name = constants.entity,
    enabled = false,
    ingredients = {
      { type = "item", name = "iron-plate", amount = 4 },
      { type = "item", name = "copper-cable", amount = 10 },
      { type = "item", name = "electronic-circuit", amount = 4 },
    },
    results = { { type = "item", name = constants.entity, amount = 1 } },
  },
  graphics.remnants,
  smoke_animations.trivial_smoke({
    name = constants.steam,
    duration = 70,
    fade_in_duration = 4,
    fade_away_duration = 55,
    spread_duration = 70,
    start_scale = 0.05,
    end_scale = 0.4,
    color = { 0.95, 0.95, 0.95, 0.8 },
    affected_by_wind = true,
  }),
  {
    -- A constant combinator that never sends anything. Its slots hold the settings, so blueprints and their parameters,
    -- copy and paste, undo and ghosts work without any help from the script. See settings.lua.
    type = "constant-combinator",
    name = constants.entity,
    icon = graphics.icon,
    flags = { "placeable-neutral", "player-creation" },
    minable = { mining_time = 0.1, result = constants.entity },
    max_health = 150,
    custom_tooltip_fields = {
      {
        name = { "description.energy-consumption" },
        value = {
          "",
          tostring(constants.power_kilowatts),
          " ",
          { "si-prefix-symbol-kilo" },
          { "si-unit-symbol-watt" },
        },
      },
    },
    corpse = graphics.remnants.name,
    dying_explosion = "constant-combinator-explosion",
    collision_box = { { -0.35, -1.85 }, { 0.35, 1.85 } },
    selection_box = { { -0.5, -2 }, { 0.5, 2 } },
    drawing_box_vertical_extension = 0.2,
    damaged_trigger_effect = hit_effects.entity(),
    impact_category = "metal",
    open_sound = sounds.combinator_open,
    close_sound = sounds.combinator_close,
    sprites = graphics.sprites,
    activity_led_light_offsets = { { 0, 0 }, { 0, 0 }, { 0, 0 }, { 0, 0 } },
    circuit_wire_connection_points = graphics.wire_points,
    circuit_wire_max_distance = default_circuit_wire_max_distance,
    -- The slots hold settings, not contents. The script draws the icon of the measured signal instead.
    icon_draw_specification = { scale = 0, scale_for_many = 0 },
  },
})
