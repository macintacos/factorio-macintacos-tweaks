--- Telling one kind of building from everything else.

local entities = {}

---@class EntityKind
---@field is_built fun(entity?: LuaEntity): TypeGuard<LuaEntity>
---@field is_ghost fun(entity?: LuaEntity): TypeGuard<LuaEntity>
---@field is_either fun(entity?: LuaEntity): TypeGuard<LuaEntity>

--- Checks for the building with this name. All of them take nil and entities that are gone.
---@param name string
---@return EntityKind
function entities.kind(name)
  local function is_built(entity)
    return entity ~= nil and entity.valid and entity.name == name
  end
  local function is_ghost(entity)
    return entity ~= nil
      and entity.valid
      and entity.type == "entity-ghost"
      and entity.ghost_name == name
  end
  return {
    is_built = is_built,
    is_ghost = is_ghost,
    is_either = function(entity)
      return is_built(entity) or is_ghost(entity)
    end,
  }
end

return entities
