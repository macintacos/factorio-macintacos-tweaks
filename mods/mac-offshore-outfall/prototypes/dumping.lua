-- The recipes that make an outfall pump: one for each fluid that a body of fluid is made of.

local color = require("__mac-core__.color")
local constants = require("__mac-offshore-outfall__.constants")
local graphics = require("__mac-offshore-outfall__.prototypes.graphics")

local dumping = {}

local function lighten(rgb, amount)
  return {
    rgb[1] + (1 - rgb[1]) * amount,
    rgb[2] + (1 - rgb[2]) * amount,
    rgb[3] + (1 - rgb[3]) * amount,
    1,
  }
end

-- Hand-picked colors for the fluids of the vanilla planets; anything else is derived from the fluid itself.
-- graphics.lua says what each tint colors.
local NO_GLOW = { 0, 0, 0, 0 }
local TINTS = {
  ["water"] = {
    primary = { 0.5, 0.79, 1, 1 },
    secondary = { 0.86, 0.96, 1, 1 },
    tertiary = NO_GLOW,
    quaternary = { 0.42, 0.72, 0.96, 1 },
  },
  ["lava"] = {
    primary = { 0.85, 0.2, 0.02, 1 },
    secondary = { 1, 0.36, 0.06, 1 },
    tertiary = { 0.95, 0.52, 0.1, 1 },
    quaternary = { 0.8, 0.17, 0.02, 1 },
  },
  ["heavy-oil"] = {
    primary = { 0.42, 0.21, 0.1, 1 },
    secondary = { 0.48, 0.27, 0.15, 1 },
    tertiary = NO_GLOW,
    quaternary = { 0.36, 0.17, 0.08, 1 },
  },
}

local function tints(fluid)
  if TINTS[fluid.name] then
    return TINTS[fluid.name]
  end
  local base, flow =
    { color.channels(fluid.base_color) }, { color.channels(fluid.flow_color) }
  local average =
    { (base[1] + flow[1]) / 2, (base[2] + flow[2]) / 2, (base[3] + flow[3]) / 2 }
  return {
    primary = lighten(average, 0.35),
    secondary = lighten(average, 0.75),
    tertiary = NO_GLOW,
    quaternary = lighten(base, 0.2),
  }
end

--- Adds the recipes. Belongs in data-final-fixes, when all mods have added their tiles.
---@param pumping_speed double of one offshore pump, in fluid per tick
---@return double batch how much fluid a recipe takes
function dumping.add_recipes(pumping_speed)
  -- Short batches that keep up with all the pumps. With less fluid the machine pauses between them, which also slows
  -- down its animation.
  local batch = math.max(1, pumping_speed * constants.pumps * constants.batch_ticks)

  local fluids = {}
  for _, tile in pairs(data.raw.tile) do
    if tile.fluid and data.raw.fluid[tile.fluid] then
      fluids[tile.fluid] = true
    end
  end

  for name in pairs(fluids) do
    local fluid = data.raw.fluid[name]
    local tint = tints(fluid)
    data:extend({
      {
        type = "recipe",
        name = constants.recipe_prefix .. name,
        localised_name = {
          "recipe-name.mac-outfall-dump",
          fluid.localised_name or { "fluid-name." .. name },
        },
        icon = fluid.icon,
        icon_size = fluid.icon_size,
        icons = fluid.icons and table.deepcopy(fluid.icons) or nil,
        categories = { constants.category },
        subgroup = "fluid-recipes",
        order = "z[mac-outfall]-" .. name,
        enabled = true,
        hidden = true,
        hidden_in_factoriopedia = true,
        hide_from_player_crafting = true,
        hide_from_signal_gui = true,
        allow_productivity = false,
        allow_quality = false,
        auto_recycle = false,
        energy_required = constants.batch_ticks / 60,
        ingredients = { { type = "fluid", name = name, amount = batch } },
        results = {},
        crafting_machine_tint = tint,
      },
    })
    data:extend(graphics.falling_fluid(name, tint))
  end

  return batch
end

return dumping
