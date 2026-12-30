-- The settings of mined outfalls. Undoing a removal brings back a ghost with its circuit settings, but the game knows
-- nothing of ours.

local constants = require("__mac-offshore-outfall__.constants")
local latches = require("__mac-offshore-outfall__.scripts.latches")

local mined = {}

-- storage.mined[place] = config

local function key_of(surface_index, position)
  return surface_index .. ":" .. position.x .. ":" .. position.y
end

--- Keeps the settings of an outfall that is being mined.
---@param entity LuaEntity
function mined.remember(entity)
  if latches.has_config(entity) then
    storage.mined[key_of(entity.surface_index, entity.position)] =
      latches.view(entity).config
  end
end

--- Forgets what was mined where an outfall now stands.
---@param entity LuaEntity
function mined.forget(entity)
  storage.mined[key_of(entity.surface_index, entity.position)] = nil
end

--- Gives the ghost that an undone removal brought back its settings. Redoing a removal leaves no ghost, so the settings
--- stay for the next undo.
---@param action UndoRedoAction
function mined.restore(action)
  if action.type ~= "removed-entity" or action.target.name ~= constants.entity then
    return
  end
  local position, surface =
    action.target.position, game.get_surface(action.surface_index --[[@as uint32]])
  local key = key_of(action.surface_index, position)
  local config = storage.mined[key]
  if not (config and surface) then
    return
  end

  local filter = { ghost_name = constants.entity, position = position }
  local ghost = surface.find_entities_filtered(filter)[1]
  if ghost then
    latches.set(ghost, config)
    storage.mined[key] = nil
  end
end

return mined
