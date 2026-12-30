require("util") -- table.deepcopy

local entities = require("__mac-core__.scripts.entities")
local events = require("__mac-core__.scripts.events")
local constants = require("__mac-offshore-outfall__.constants")
local falling = require("__mac-offshore-outfall__.scripts.falling")
local latch = require("__mac-offshore-outfall__.scripts.latch")
local latches = require("__mac-offshore-outfall__.scripts.latches")
local machine = require("__mac-offshore-outfall__.scripts.machine")
local panel = require("__mac-offshore-outfall__.scripts.panel")
local upgrade = require("__mac-offshore-outfall__.scripts.upgrade")

local ENTITY = constants.entity
local outfall = entities.kind(ENTITY)

-- storage.mined[place] = config    settings of mined outfalls, for undo

local function refresh(entity)
  machine.lock(entity)
  latches.apply(entity)
end

local function on_tick()
  machine.wake()
  latches.update(panel.show_state)
end

local function place_key(surface_index, position)
  return surface_index .. ":" .. position.x .. ":" .. position.y
end

local function on_built(event)
  local entity = event.entity
  if not outfall.is_built(entity) then
    return
  end
  storage.mined[place_key(entity.surface_index, entity.position)] = nil
  local config = event.tags and event.tags[constants.tag]
  if config then
    latches.set(entity, latch.sanitize(config))
  end
  refresh(entity)
end

local function on_turned(event)
  if outfall.is_built(event.entity) then
    refresh(event.entity)
  end
end

local function on_cloned(event)
  if outfall.is_built(event.destination) then
    if outfall.is_built(event.source) and latches.has_config(event.source) then
      latches.set(
        event.destination,
        table.deepcopy(latches.config(event.source)),
        latches.is_on(event.source)
      )
    end
    refresh(event.destination)
  end
end

local function on_settings_pasted(event)
  local source, destination = event.source, event.destination
  if not outfall.is_either(destination) then
    return
  end
  if outfall.is_either(source) then
    latches.set(destination, table.deepcopy(latches.config(source)))
    panel.refresh(destination, latches.config(destination), latches.is_on(destination))
  end
  if outfall.is_built(destination) then
    refresh(destination)
  end
end

local function on_blueprint_pasted(event)
  local entity = event.entity
  if outfall.is_built(entity) then
    local config = event.tags and event.tags[constants.tag]
    latches.set(entity, latch.sanitize(config))
    refresh(entity)
    panel.refresh(entity, latches.config(entity), latches.is_on(entity))
  end
end

local function on_setup_blueprint(event)
  local player = game.players[event.player_index]
  local blueprint = event.stack or event.record or (player and player.cursor_stack)
  if
    not (blueprint and blueprint.valid)
    or (blueprint.object_name == "LuaItemStack" and not blueprint.valid_for_read)
  then
    return
  end
  for index, entity in pairs(event.mapping.get()) do
    if outfall.is_built(entity) and latches.has_config(entity) then
      blueprint.set_blueprint_entity_tag(index, constants.tag, latches.config(entity))
    end
  end
end

local function on_died(event)
  -- The outfall itself is gone already, so there is only its number to go by.
  local record = event.unit_number and storage.latches[event.unit_number]
  if record and outfall.is_ghost(event.ghost) then
    latches.set(event.ghost, record.config)
  end
end

-- Undoing a removal brings back a ghost with its circuit settings, but knows nothing of ours.
local function on_mined(event)
  local entity = event.entity
  if outfall.is_built(entity) and latches.has_config(entity) then
    storage.mined[place_key(entity.surface_index, entity.position)] =
      latches.config(entity)
  end
end

local function on_undo(event)
  for _, action in pairs(event.actions) do
    if action.type == "removed-entity" and action.target.name == ENTITY then
      local position, surface =
        action.target.position, game.get_surface(action.surface_index)
      local key = place_key(action.surface_index, position)
      local config = storage.mined[key]
      local ghost = config
        and surface
        and surface.find_entities_filtered({ ghost_name = ENTITY, position = position })[1]
      if ghost then
        latches.set(ghost, config)
        storage.mined[key] = nil
      end
    end
  end
end

local function on_object_destroyed(event)
  if event.type == defines.target_type.entity then
    latches.forget(event.useful_id)
  end
end

-- Landfill and the like can change what is in front of an outfall.
local function on_tiles_changed(event)
  local surface = game.get_surface(event.surface_index)
  if not surface or #event.tiles == 0 then
    return
  end
  local left, top, right, bottom = math.huge, math.huge, -math.huge, -math.huge
  for _, tile in pairs(event.tiles) do
    local x, y = tile.position.x, tile.position.y
    left, top, right, bottom =
      math.min(left, x), math.min(top, y), math.max(right, x), math.max(bottom, y)
  end
  local area = { { left - 2, top - 2 }, { right + 3, bottom + 3 } }
  for _, entity in pairs(surface.find_entities_filtered({ name = ENTITY, area = area })) do
    refresh(entity)
  end
end

local function on_gui_opened(event)
  local entity = event.entity
  if outfall.is_either(entity) then
    panel.open(
      game.players[event.player_index],
      latches.config(entity),
      latches.is_on(entity)
    )
  end
end

local function on_gui_closed(event)
  panel.close(game.players[event.player_index])
  if outfall.is_built(event.entity) then
    refresh(event.entity)
  end
end

local function on_gui_changed(event)
  local entity, config = panel.edited_config(event, latches.config)
  if entity and config then
    latches.set(entity, config)
    panel.refresh(entity, config, latches.is_on(entity), event.player_index)
  end
end

-- Runs when the mod is added to a save and whenever the mod list changes.
local function on_configuration_changed()
  upgrade.adopt_predecessor()
  for _, key in pairs({ "latches", "latched", "waking", "mined" }) do
    storage[key] = storage[key] or {}
  end
  falling.reset()
  for _, record in pairs(storage.latches) do
    record.config = latch.sanitize(record.config)
  end
  for _, surface in pairs(game.surfaces) do
    for _, entity in pairs(surface.find_entities_filtered({ name = ENTITY })) do
      upgrade.enlarge(entity)
    end
    for _, entity in pairs(surface.find_entities_filtered({ name = ENTITY })) do
      refresh(entity)
    end
  end
end

local handlers = {
  [defines.events.on_tick] = on_tick,
  [defines.events.on_player_rotated_entity] = on_turned,
  [defines.events.on_player_flipped_entity] = on_turned,
  [defines.events.on_entity_cloned] = on_cloned,
  [defines.events.on_entity_settings_pasted] = on_settings_pasted,
  [defines.events.on_blueprint_settings_pasted] = on_blueprint_pasted,
  [defines.events.on_player_setup_blueprint] = on_setup_blueprint,
  [defines.events.on_post_entity_died] = on_died,
  [defines.events.on_player_mined_entity] = on_mined,
  [defines.events.on_robot_mined_entity] = on_mined,
  [defines.events.on_undo_applied] = on_undo,
  [defines.events.on_redo_applied] = on_undo,
  [defines.events.on_object_destroyed] = on_object_destroyed,
  [defines.events.on_player_built_tile] = on_tiles_changed,
  [defines.events.on_robot_built_tile] = on_tiles_changed,
  [defines.events.on_player_mined_tile] = on_tiles_changed,
  [defines.events.on_robot_mined_tile] = on_tiles_changed,
  [defines.events.script_raised_set_tiles] = on_tiles_changed,
  [defines.events.on_gui_opened] = on_gui_opened,
  [defines.events.on_gui_closed] = on_gui_closed,
  [defines.events.on_gui_checked_state_changed] = on_gui_changed,
  [defines.events.on_gui_elem_changed] = on_gui_changed,
  [defines.events.on_gui_selection_state_changed] = on_gui_changed,
  [defines.events.on_gui_text_changed] = on_gui_changed,
}
events.on_any(handlers, events.BUILT, on_built)

return {
  on_init = on_configuration_changed,
  on_configuration_changed = on_configuration_changed,
  on_nth_tick = { [falling.INTERVAL] = falling.update },
  events = handlers,
}
