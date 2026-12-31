-- Which way a gauge stands. Flipping a gauge moves its lamp and its terminals to the other end, but it always fills upwards
-- or to the right.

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

--- The end that the lights reach when the gauge is full: the top or the right one.
---@param entity LuaEntity
---@return GaugeSide
function facing.full_end(entity)
  return facing.is_lying(entity) and "east" or "north"
end

return facing
