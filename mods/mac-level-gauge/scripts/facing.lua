-- Which way a gauge stands. It reads upwards or to the right, whichever way it was turned.

local facing = {}

---@alias GaugeFacing "north"|"east" upright, or lying on its side

--- Which way a gauge reads.
---@param entity LuaEntity
---@return GaugeFacing
function facing.of(entity)
  local is_lying = entity.direction == defines.direction.east
    or entity.direction == defines.direction.west
  return is_lying and "east" or "north"
end

return facing
