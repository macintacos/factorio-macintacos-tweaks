-- Undoing a removal brings back an outfall with its circuit settings, but the game knows nothing of ours. So they go
-- along in a tag of the undo action.

local entities = require("__mac-core__.scripts.entities")
local constants = require("__mac-offshore-outfall__.constants")
local latch = require("__mac-offshore-outfall__.scripts.latch")
local latches = require("__mac-offshore-outfall__.scripts.latches")

local undo = {}

local outfall = entities.kind(constants.entity)

-- storage.removed[player_index][place] = config    what was removed since the last tick

--- Makes room in the storage for what isn't there yet.
function undo.init()
  storage.removed = storage.removed or {}
end

local function place_of(surface_index, position)
  return surface_index .. ":" .. position.x .. ":" .. position.y
end

local function is_about_outfall(action, type)
  -- An action on a surface that was deleted has no target.
  return action.type == type
    and action.target ~= nil
    and action.target.name == constants.entity
end

--- Keeps the settings of an outfall that a player removes. Its undo action only exists a tick later.
---@param entity LuaEntity
---@param player_index uint32
function undo.remember(entity, player_index)
  if latches.has_config(entity) then
    local configs = storage.removed[player_index] or {}
    configs[place_of(entity.surface_index, entity.position)] = latches.view(entity).config
    storage.removed[player_index] = configs
  end
end

--- Adds settings to the latest removal at each place that the player can undo.
---@param player LuaPlayer
---@param configs table<string, LatchConfig> by place; loses those that are dealt with
function undo.tag(player, configs)
  local stack = player.undo_redo_stack
  for item_index = 1, stack.get_undo_item_count() do
    if not next(configs) then
      return
    end
    for action_index, action in pairs(stack.get_undo_item(item_index)) do
      if is_about_outfall(action, "removed-entity") then
        local place = place_of(action.surface_index, action.target.position)
        if configs[place] then
          stack.set_undo_tag(item_index, action_index, constants.tag, configs[place])
          configs[place] = nil
        end
      elseif is_about_outfall(action, "upgraded-entity") then
        -- The map editor upgrades at once, and says that the player mined the old one. Its settings went to the new one.
        configs[place_of(action.surface_index, action.target.position)] = nil
      end
    end
  end
end

--- Has to run every tick.
function undo.update()
  for player_index, configs in pairs(storage.removed) do
    local player = game.get_player(player_index)
    if player then
      undo.tag(player, configs)
    end
    storage.removed[player_index] = nil
  end
end

local function restore(action)
  local config = action.tags and action.tags[constants.tag]
  local surface = config and game.get_surface(action.surface_index)
  if not surface then
    return
  end
  for _, entity in
    pairs(surface.find_entities_filtered({ position = action.target.position }))
  do
    -- One with settings was only marked, or is a ghost that the game brought back with its tags.
    if outfall.is_either(entity) and not latches.has_config(entity) then
      latches.set(entity, latch.sanitize(config))
    end
  end
end

--- Gives the outfalls and ghosts that came back their settings.
---@param event EventData.on_undo_applied
function undo.apply(event)
  -- Undoing the building of an outfall removes it as well, but that can't be undone, only redone.
  storage.removed[event.player_index] = nil
  for _, action in pairs(event.actions) do
    if is_about_outfall(action, "removed-entity") then
      restore(action)
    end
  end
end

return undo
