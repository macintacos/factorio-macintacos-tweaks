-- Which way a gauge stands, and which way it fills. Flipping a gauge moves its lamp and its terminals to the other end, but
-- which end is the full one is a setting.

local facing = {}

---@alias GaugeSide "north"|"east"|"south"|"west" one end of a gauge, by where it points

local SIDES = {
  [defines.direction.north] = "north",
  [defines.direction.east] = "east",
  [defines.direction.south] = "south",
  [defines.direction.west] = "west",
}

--- The end with the lamp.
---@param entity LuaEntity
---@return GaugeSide
function facing.lamp_end(entity)
  return SIDES[entity.direction]
end

--- Whether a gauge lies on its side.
---@param entity LuaEntity
---@return boolean
function facing.is_lying(entity)
  return entity.direction == defines.direction.east
    or entity.direction == defines.direction.west
end

--- The end that the lights reach when the gauge is full: the top or the right one, unless the settings turn it around.
---@param entity LuaEntity
---@param config GaugeConfig
---@return GaugeSide
function facing.full_end(entity, config)
  if facing.is_lying(entity) then
    return config.is_reversed and "west" or "east"
  end
  return config.is_reversed and "south" or "north"
end

return facing
