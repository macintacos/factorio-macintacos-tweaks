-- Which way a gauge stands. It reads upwards or to the right, whichever way it was turned.

local facing = {}

--- True for a gauge that lies on its side.
---@param entity LuaEntity
---@return boolean
function facing.is_lying(entity)
  return entity.direction == defines.direction.east
    or entity.direction == defines.direction.west
end

return facing
