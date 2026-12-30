local unlock = require("__mac-core__.prototypes.unlock")
local constants = require("__mac-offshore-outfall__.constants")
local dumping = require("__mac-offshore-outfall__.prototypes.dumping")

local offshore_pump = data.raw["offshore-pump"]["offshore-pump"]
local outfall = data.raw["assembling-machine"][constants.entity]

-- Placement follows whatever other mods did to the offshore pump ------------------------------------------------------

-- The pump stands on one tile and the outfall on two by two. Its front row is where the pump would stand, half a tile
-- ahead of its center, so each rule moves there and widens to both tiles. A rule for the ground under the pump also
-- stretches back over the second row.
local HALF_WIDTH, FRONT_ROW = 0.9, -0.5
outfall.tile_buildability_rules = table.deepcopy(offshore_pump.tile_buildability_rules)
for _, rule in pairs(outfall.tile_buildability_rules or {}) do
  local from, to =
    rule.area.left_top or rule.area[1], rule.area.right_bottom or rule.area[2]
  local x = from.x and "x" or 1
  local y = from.y and "y" or 2
  local underneath = to[y] > 0
  from[x], to[x] = math.min(from[x], -HALF_WIDTH), math.max(to[x], HALF_WIDTH)
  from[y], to[y] =
    from[y] + FRONT_ROW,
    underneath and math.max(to[y] + FRONT_ROW, HALF_WIDTH) or to[y] + FRONT_ROW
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
  outfall.energy_source.drain = pump.energy_source.drain
    and times_pumps(pump.energy_source.drain)
  outfall.energy_usage = times_pumps(pump.energy_usage)
end

unlock.together(constants.entity, "pump")

-- The fluid it pumps, with room for seven batches ---------------------------------------------------------------------

local batch = dumping.add_recipes(offshore_pump.pumping_speed)
outfall.fluid_boxes[1].volume = batch * 7
