-- A gauge is a constant combinator, and the game has no powered ones. So an invisible lamp under it draws the power. That
-- way the game does the rest: supply areas, statistics and the flashing icon without power. Lamps are what it handles
-- fastest: thousands of them take no measurable time.

local constants = require("__mac-level-gauge__.constants")
local facing = require("__mac-level-gauge__.scripts.facing")

local power = {}

local NAMES = constants.power
local NO_POWER = defines.entity_status.no_power

--- Makes sure that a gauge has its lamp, in the right place.
---@param record GaugeRecord
function power.connect(record)
  local entity, lamp = record.entity, record.power
  local name = facing.is_lying(entity) and NAMES.lying or NAMES.upright
  if lamp and lamp.valid then
    if lamp.name == name then
      lamp.teleport(entity.position)
      return
    end
    lamp.destroy()
  end
  lamp = entity.surface.create_entity({
    name = name,
    position = entity.position,
    force = entity.force,
  }) --[[@as LuaEntity]]
  lamp.destructible = false
  -- Never in the prototype: a save with such a lamp crashes the game once the mod is gone.
  lamp.always_on = true
  record.power = lamp
end

--- Removes the lamp of a gauge.
---@param record GaugeRecord
function power.disconnect(record)
  if record.power and record.power.valid then
    record.power.destroy()
  end
end

--- Whether the gauge has power.
---@param record GaugeRecord
---@return boolean
function power.is_on(record)
  return record.power.status ~= NO_POWER
end

--- Whether an entity is one of the hidden lamps.
---@param entity LuaEntity
---@return boolean
function power.is_lamp(entity)
  return entity.name == NAMES.upright or entity.name == NAMES.lying
end

--- Removes the lamps of all gauges.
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
