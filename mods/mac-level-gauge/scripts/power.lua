-- A gauge is a constant combinator, and the game has no powered ones. So an invisible lamp under it draws the power. That
-- way the game does the rest: supply areas, statistics and the flashing icon without power. Lamps are what it handles
-- fastest: thousands of them take no measurable time.

local constants = require("constants")

local power = {}

local NAMES = constants.power
local NO_POWER = defines.entity_status.no_power

-- Makes sure that the gauge has its lamp, in the right place.
function power.connect(record)
  local entity, lamp = record.entity, record.power
  local sideways = entity.direction == defines.direction.east
    or entity.direction == defines.direction.west
  local name = sideways and NAMES.lying or NAMES.upright
  if lamp and lamp.valid then
    if lamp.name == name and lamp.surface_index == entity.surface_index then
      lamp.teleport(entity.position)
      return
    end
    lamp.destroy()
  end
  lamp = entity.surface.create_entity({
    name = name,
    position = entity.position,
    force = entity.force,
  })
  lamp.destructible = false
  record.power = lamp
end

function power.disconnect(record)
  if record.power and record.power.valid then
    record.power.destroy()
  end
end

function power.is_on(record)
  if not record.power.valid then
    power.connect(record)
  end
  return record.power.status ~= NO_POWER
end

function power.is_lamp(entity)
  return entity.name == NAMES.upright or entity.name == NAMES.lying
end

-- Removes the lamps of all gauges.
function power.clear()
  for _, surface in pairs(game.surfaces) do
    for _, lamp in
      pairs(surface.find_entities_filtered({ name = { NAMES.upright, NAMES.lying } }))
    do
      lamp.destroy()
    end
  end
end

return power
