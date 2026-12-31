-- The events of the gauge, and what each of them sets off.

local entities = require("__mac-core__.scripts.entities")
local events = require("__mac-core__.scripts.events")
local feedback = require("__mac-core__.scripts.feedback")
local constants = require("__mac-level-gauge__.constants")
local bands = require("__mac-level-gauge__.scripts.bands")
local paste = require("__mac-level-gauge__.scripts.paste")
local power = require("__mac-level-gauge__.scripts.power")
local records = require("__mac-level-gauge__.scripts.records")
local settings = require("__mac-level-gauge__.scripts.settings")
local window = require("__mac-level-gauge__.scripts.window")

local ENTITY = constants.entity
local gauge = entities.kind(ENTITY)

-- How often an open window shows the level.
local SHOW_EVERY = 10

-- storage.viewers[player_index] = entity    the gauge or ghost whose window the player has open

---@param entity LuaEntity a gauge or ghost
---@param done? uint32 the player whose window can write its numbers out, because they are done typing
local function refresh_viewers(entity, done)
  for player_index, open in pairs(storage.viewers) do
    local player = open == entity and game.get_player(player_index)
    if player then
      local show = player_index == done and window.write_out or window.refresh
      show(player, {
        config = settings.read(entity) or settings.defaults(),
        record = records.of(entity),
      })
    end
  end
end

local function on_tick(event)
  local tick = event.tick
  records.update(tick, storage.viewers)
  if tick % SHOW_EVERY == 0 then
    for player_index, entity in pairs(storage.viewers) do
      -- The game doesn't say so when a window is closed because its player died, left or was removed.
      local player = game.get_player(player_index)
      if not (player and entity.valid and window.is_window(player.opened)) then
        storage.viewers[player_index] = nil
        if player then
          window.close(player)
        end
      elseif entity.type ~= "entity-ghost" then
        window.show_level(player, records.of(entity))
      end
    end
  end
end

-- Building and copying -----------------------------------------------------------------------------------------------

local function on_built(event)
  local entity = event.entity or event.destination
  if gauge.is_built(entity) then
    records.refresh(entity)
  end
end

-- Cloning an area copies the invisible lamps as well, but the clone of a gauge gets its own.
local function on_cloned(event)
  local clone = event.destination
  -- Another mod may have removed it already.
  if clone.valid and power.is_lamp(clone) then
    clone.destroy()
  else
    on_built(event)
  end
end

local function on_teleported(event)
  if gauge.is_built(event.entity) then
    records.move(event.entity)
  end
end

local function on_destroyed(event)
  if event.type == defines.target_type.entity then
    records.forget(event.useful_id)
  end
end

-- Takes over settings that changed outside the window.
local function reread(entity)
  if gauge.is_built(entity) then
    records.refresh(entity)
  end
  if gauge.is_either(entity) then
    refresh_viewers(entity)
  end
end

local function on_changed(event)
  reread(event.entity)
end

local function on_before_paste(event)
  paste.before(event.source, event.destination, gauge.is_either)
end

local function on_pasted(event)
  if paste.after(event.destination) then
    feedback.refuse(game.players[event.player_index], { "mac-gauge.no-paste" })
  end
  reread(event.destination)
end

-- Undoing a paste changes the slots without any other event.
local function on_undo(event)
  for _, action in pairs(event.actions) do
    local target = action.type == "copy-entity-settings" and action.target
    if target and target.name == ENTITY then
      local surface = game.get_surface(action.surface_index)
      local at = target.position
      local entity = surface
        and (
          surface.find_entities_filtered({ name = ENTITY, position = at })[1]
          or surface.find_entities_filtered({ ghost_name = ENTITY, position = at })[1]
        )
      if entity then
        reread(entity)
      end
    end
  end
end

-- Window -------------------------------------------------------------------------------------------------------------

local function is_open_for_others(entity, player_index)
  for other, open in pairs(storage.viewers) do
    if other ~= player_index and open == entity then
      return true
    end
  end
  return false
end

local function on_gui_opened(event)
  local entity = event.entity
  if event.gui_type ~= defines.gui_type.entity or not gauge.is_either(entity) then
    return
  end
  local record = records.of(entity)
  if not record and gauge.is_built(entity) then
    record = records.refresh(entity)
  end
  storage.viewers[event.player_index] = entity
  local config = settings.read(entity) or settings.defaults()
  -- Somebody else may be typing a percentage, and their rows would change places.
  local moved = false
  if not is_open_for_others(entity, event.player_index) then
    moved = select(2, bands.sort(config))
  end
  if moved then
    settings.write(entity, config)
    record = record and records.refresh(entity)
    refresh_viewers(entity)
  end
  window.open(
    game.players[event.player_index],
    entity,
    { config = config, record = record }
  )
end

local function on_gui_closed(event)
  if window.is_window(event.element) then
    storage.viewers[event.player_index] = nil
    window.close(game.players[event.player_index])
  end
end

local function on_gui_changed(event)
  local entity = storage.viewers[event.player_index]
  if not (window.is_ours(event.element) and gauge.is_either(entity)) then
    return
  end
  local config, is_typing =
    window.edit(event, settings.read(entity) or settings.defaults())
  if config then
    settings.write(entity, config)
    if gauge.is_built(entity) then
      records.refresh(entity)
    end
    refresh_viewers(entity, not is_typing and event.player_index or nil)
  end
end

-- Life cycle ---------------------------------------------------------------------------------------------------------

local function on_configuration_changed()
  -- Start over: the parts to draw may be different ones now.
  records.reset()
  storage.viewers = {}
  -- Windows that were open when the game was saved may have been built by another version.
  for _, player in pairs(game.players) do
    window.close(player)
  end
  for _, surface in pairs(game.surfaces) do
    for _, entity in pairs(surface.find_entities_filtered({ name = ENTITY })) do
      records.refresh(entity)
    end
  end
end

local handlers = {
  [defines.events.on_tick] = on_tick,
  [defines.events.on_entity_cloned] = on_cloned,
  [defines.events.script_raised_teleported] = on_teleported,
  [defines.events.on_object_destroyed] = on_destroyed,
  [defines.events.on_player_rotated_entity] = on_changed,
  [defines.events.on_player_flipped_entity] = on_changed,
  [defines.events.on_blueprint_settings_pasted] = on_changed,
  [defines.events.on_pre_entity_settings_pasted] = on_before_paste,
  [defines.events.on_entity_settings_pasted] = on_pasted,
  [defines.events.on_undo_applied] = on_undo,
  [defines.events.on_redo_applied] = on_undo,
  [defines.events.on_gui_opened] = on_gui_opened,
  [defines.events.on_gui_closed] = on_gui_closed,
  [defines.events.on_gui_click] = on_gui_changed,
  [defines.events.on_gui_confirmed] = on_gui_changed,
  [defines.events.on_gui_elem_changed] = on_gui_changed,
  [defines.events.on_gui_switch_state_changed] = on_gui_changed,
  [defines.events.on_gui_text_changed] = on_gui_changed,
  [defines.events.on_gui_value_changed] = on_gui_changed,
}
events.on_any(handlers, events.BUILT, on_built)

return {
  on_init = on_configuration_changed,
  on_configuration_changed = on_configuration_changed,
  events = handlers,
}
