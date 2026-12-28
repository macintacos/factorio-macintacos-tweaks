local constants = require("features.offshore-outfall.constants")
local graphics = require("features.offshore-outfall.graphics")

local offshore_pump = data.raw["offshore-pump"]["offshore-pump"]
local outfall = data.raw["assembling-machine"][constants.entity]

-- Placement follows whatever other mods did to the offshore pump ------------------------------------------------------

-- The pump stands on one tile and the outfall on two by two. Its front row is where the pump would stand, half a tile
-- ahead of its centre, so each rule moves there and widens to both tiles. A rule for the ground under the pump also
-- stretches back over the second row.
local HALF_WIDTH, FRONT_ROW = 0.9, -0.5
outfall.tile_buildability_rules = table.deepcopy(offshore_pump.tile_buildability_rules)
for _, rule in pairs(outfall.tile_buildability_rules or {}) do
  local from, to = rule.area.left_top or rule.area[1], rule.area.right_bottom or rule.area[2]
  local x = from.x and "x" or 1
  local y = from.y and "y" or 2
  local underneath = to[y] > 0
  from[x], to[x] = math.min(from[x], -HALF_WIDTH), math.max(to[x], HALF_WIDTH)
  from[y], to[y] = from[y] + FRONT_ROW, underneath and math.max(to[y] + FRONT_ROW, HALF_WIDTH) or to[y] + FRONT_ROW
end
outfall.collision_mask = table.deepcopy(offshore_pump.collision_mask)
outfall.surface_conditions = table.deepcopy(offshore_pump.surface_conditions)
outfall.heating_energy = offshore_pump.heating_energy

local pump_item, item = data.raw.item["offshore-pump"], data.raw.item[constants.entity]
if pump_item then
  item.subgroup = pump_item.subgroup
  item.order = (pump_item.order or "") .. "-b[outfall]"
end

-- Power and unlock follow the regular pump. The offshore pump is no guide here: in the base game it runs for free. ------

local pump = data.raw.pump["pump"]
if pump and pump.energy_source.type == "electric" then
  local function times_pumps(energy)
    local number, unit = energy:match("^%s*([%d.]+)%s*(%a+)%s*$")
    return number and (tonumber(number) * constants.pumps .. unit) or energy
  end
  outfall.energy_source = table.deepcopy(pump.energy_source)
  outfall.energy_source.drain = pump.energy_source.drain and times_pumps(pump.energy_source.drain)
  outfall.energy_usage = times_pumps(pump.energy_usage)
end

local pump_recipe, recipe = data.raw.recipe["pump"], data.raw.recipe[constants.entity]
local unlocked_by_technology = false
for _, technology in pairs(data.raw.technology) do
  for index, effect in ipairs(technology.effects or {}) do
    if effect.type == "unlock-recipe" and effect.recipe == "pump" then
      table.insert(technology.effects, index + 1, { type = "unlock-recipe", recipe = constants.entity })
      unlocked_by_technology = true
      break
    end
  end
end
recipe.enabled = not unlocked_by_technology or (pump_recipe ~= nil and pump_recipe.enabled ~= false)

-- One dumping recipe per fluid that a body of fluid is made of --------------------------------------------------------

-- Keeps up with that many offshore pumps, in short batches. With less fluid it pauses between them, which also slows down
-- its animation.
local batch = math.max(1, offshore_pump.pumping_speed * constants.pumps * constants.batch_ticks)
outfall.fluid_boxes[1].volume = batch * 7

local function rgb(color)
  local r, g, b = color.r or color[1] or 0, color.g or color[2] or 0, color.b or color[3] or 0
  if r > 1 or g > 1 or b > 1 then
    r, g, b = r / 255, g / 255, b / 255
  end
  return { r, g, b }
end

local function lighten(color, amount)
  return {
    color[1] + (1 - color[1]) * amount,
    color[2] + (1 - color[2]) * amount,
    color[3] + (1 - color[3]) * amount,
    1,
  }
end

-- Hand-picked colours for the fluids of the vanilla planets; anything else is derived from the fluid itself.
-- graphics.lua says what each tint colours.
local NO_GLOW = { 0, 0, 0, 0 }
local TINTS = {
  ["water"] = {
    primary = { 0.5, 0.79, 1, 1 }, secondary = { 0.86, 0.96, 1, 1 }, tertiary = NO_GLOW, quaternary = { 0.42, 0.72, 0.96, 1 },
  },
  ["lava"] = {
    primary = { 0.85, 0.2, 0.02, 1 }, secondary = { 1, 0.36, 0.06, 1 }, tertiary = { 0.95, 0.52, 0.1, 1 }, quaternary = { 0.8, 0.17, 0.02, 1 },
  },
  ["heavy-oil"] = {
    primary = { 0.42, 0.21, 0.1, 1 }, secondary = { 0.48, 0.27, 0.15, 1 }, tertiary = NO_GLOW, quaternary = { 0.36, 0.17, 0.08, 1 },
  },
}

local function tints(fluid)
  if TINTS[fluid.name] then
    return TINTS[fluid.name]
  end
  local base, flow = rgb(fluid.base_color), rgb(fluid.flow_color)
  local average = { (base[1] + flow[1]) / 2, (base[2] + flow[2]) / 2, (base[3] + flow[3]) / 2 }
  return {
    primary = lighten(average, 0.35),
    secondary = lighten(average, 0.75),
    tertiary = NO_GLOW,
    quaternary = lighten(base, 0.2),
  }
end

local fluids = {}
for _, tile in pairs(data.raw.tile) do
  if tile.fluid and data.raw.fluid[tile.fluid] then
    fluids[tile.fluid] = true
  end
end

for name in pairs(fluids) do
  local fluid = data.raw.fluid[name]
  data:extend({
    {
      type = "recipe",
      name = constants.recipe_prefix .. name,
      localised_name = { "recipe-name.mac-outfall-dump", fluid.localised_name or { "fluid-name." .. name } },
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
      crafting_machine_tint = tints(fluid),
    },
  })
  data:extend(graphics.falling_fluid(name, tints(fluid)))
end
