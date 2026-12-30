-- The events of the outfall, and what each of them sets off.

local util = require("__core__.lualib.util")
local entities = require("__mac-core__.scripts.entities")
local events = require("__mac-core__.scripts.events")
local constants = require("__mac-offshore-outfall__.constants")
local falling = require("__mac-offshore-outfall__.scripts.falling")
local latch = require("__mac-offshore-outfall__.scripts.latch")
local latches = require("__mac-offshore-outfall__.scripts.latches")
local machine = require("__mac-offshore-outfall__.scripts.machine")
local panel = require("__mac-offshore-outfall__.scripts.panel")
local undo = require("__mac-offshore-outfall__.scripts.undo")
local upgrade = require("__mac-offshore-outfall__.scripts.upgrade")

local ENTITY = constants.entity
local outfall = entities.kind(ENTITY)

local function refresh(entity)
  machine.lock(entity)
  latches.apply(entity)
  falling.watch(entity)
end

local function on_tick()
  machine.wake()
  undo.update()
  latches.update(panel.show_state)
end

local function on_built(event)
  local entity = event.entity
  if not outfall.is_built(entity) then
    return
  end
  local config = event.tags and event.tags[constants.tag]
  if config then
    latches.set(entity, latch.sanitize(config))
  end
  refresh(entity)
end

local function on_moved(event)
  if outfall.is_built(event.entity) then
    refresh(event.entity)
  end
end

local function on_cloned(event)
  if outfall.is_built(event.destination) then
    if outfall.is_built(event.source) then
      local view = latches.view(event.source)
      latches.set(event.destination, util.table.deepcopy(view.config), view.on)
    end
    refresh(event.destination)
  end
end

local function on_pasted(event)
  local source, destination = event.source, event.destination
  if not outfall.is_either(destination) then
    return
  end
  if outfall.is_either(source) then
    latches.set(destination, util.table.deepcopy(latches.view(source).config))
    panel.refresh(destination, latches.view(destination), event.player_index)
  end
  if outfall.is_built(destination) then
    refresh(destination)
  end
end

local function on_blueprint_pasted(event)
  local entity = event.entity
  if not outfall.is_either(entity) then
    return
  end

  -- The game writes a ghost's tags itself, and event.tags is missing for one.
  if outfall.is_built(entity) then
    local config = event.tags and event.tags[constants.tag]
    latches.set(entity, latch.sanitize(config))
    refresh(entity)
  end

  panel.refresh(entity, latches.view(entity), event.player_index)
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
      blueprint.set_blueprint_entity_tag(
        index,
        constants.tag,
        latches.view(entity).config
      )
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

local function on_removed(event)
  if event.player_index and outfall.is_built(event.entity) then
    undo.remember(event.entity, event.player_index)
  end
end

-- When an outfall was replaced by another, such as one of a better quality, that one takes over its latch.
local function on_destroyed(event)
  local record = event.type == defines.target_type.entity
    and latches.forget(event.useful_id)
  local surface = record and game.get_surface(record.surface_index)
  if not (record and surface) then
    return
  end
  local filter = { name = ENTITY, position = record.position }
  local heir = surface.find_entities_filtered(filter)[1]
  if heir and not latches.has_config(heir) then
    latches.set(heir, record.config, record.on)
  end
end

-- What is in front of the outfalls near these tiles may have changed.
local function refresh_around(surface, positions)
  if not next(positions) then
    return
  end
  local left, top, right, bottom = math.huge, math.huge, -math.huge, -math.huge
  for _, position in pairs(positions) do
    local x, y = position.x, position.y
    left, top, right, bottom =
      math.min(left, x), math.min(top, y), math.max(right, x), math.max(bottom, y)
  end
  local area = { { left - 2, top - 2 }, { right + 3, bottom + 3 } }
  for _, entity in pairs(surface.find_entities_filtered({ name = ENTITY, area = area })) do
    refresh(entity)
  end
end

local function on_tiles_changed(event)
  local surface = game.get_surface(event.surface_index)
  if not surface then
    return
  end
  local positions = {}
  for index, tile in pairs(event.tiles) do
    positions[index] = tile.position
  end
  refresh_around(surface, positions)
end

local function on_area_cloned(event)
  if event.clone_tiles then
    local area = event.destination_area
    refresh_around(event.destination_surface, { area.left_top, area.right_bottom })
  end
end

local function on_brush_cloned(event)
  if not event.clone_tiles then
    return
  end
  local from, to = event.source_offset, event.destination_offset
  local positions = {}
  for index, position in pairs(event.source_positions) do
    positions[index] = { x = position.x + to.x - from.x, y = position.y + to.y - from.y }
  end
  refresh_around(event.destination_surface, positions)
end

local function on_gui_opened(event)
  local entity = event.entity
  if outfall.is_either(entity) then
    panel.open(game.players[event.player_index], latches.view(entity))
  end
end

local function on_gui_closed(event)
  panel.close(game.players[event.player_index])
  if outfall.is_built(event.entity) then
    refresh(event.entity)
  end
end

local function on_gui_changed(event)
  local entity, config = panel.edited_config(event, latches.view)
  if entity and config then
    latches.set(entity, config)
    local is_typing = event.name == defines.events.on_gui_text_changed
    local editor_index = not is_typing and event.player_index or nil
    panel.refresh(entity, latches.view(entity), editor_index)
  end
end

-- Checks what is stored, as a mod that a signal came from may be gone.
local function clean_latches()
  for unit_number, record in pairs(storage.latches) do
    if record.entity.valid then
      latches.set(record.entity, latch.sanitize(record.config), record.on)
    else
      latches.forget(unit_number)
    end
  end
end

-- A panel that was open when the game was saved may have been built by another version.
local function close_panels()
  for _, player in pairs(game.players) do
    panel.close(player)
  end
end

local function bring_up_to_date(surface)
  for _, entity in pairs(surface.find_entities_filtered({ name = ENTITY })) do
    upgrade.enlarge(entity)
  end

  for _, entity in pairs(surface.find_entities_filtered({ name = ENTITY })) do
    refresh(entity)
  end
end

-- Runs when the mod is added to a save and whenever the mod list changes.
local function on_configuration_changed()
  upgrade.adopt_predecessor()
  latches.init()
  machine.init()
  undo.init()
  upgrade.tag_mined()
  falling.reset()

  clean_latches()
  close_panels()
  for _, surface in pairs(game.surfaces) do
    bring_up_to_date(surface)
  end
end

local handlers = {
  [defines.events.on_tick] = on_tick,
  [defines.events.on_player_rotated_entity] = on_moved,
  [defines.events.on_player_flipped_entity] = on_moved,
  [defines.events.script_raised_teleported] = on_moved,
  [defines.events.on_entity_cloned] = on_cloned,
  [defines.events.on_entity_settings_pasted] = on_pasted,
  [defines.events.on_blueprint_settings_pasted] = on_blueprint_pasted,
  [defines.events.on_player_setup_blueprint] = on_setup_blueprint,
  [defines.events.on_post_entity_died] = on_died,
  [defines.events.on_player_mined_entity] = on_removed,
  [defines.events.on_marked_for_deconstruction] = on_removed,
  [defines.events.on_undo_applied] = undo.apply,
  [defines.events.on_object_destroyed] = on_destroyed,
  [defines.events.on_player_built_tile] = on_tiles_changed,
  [defines.events.on_robot_built_tile] = on_tiles_changed,
  [defines.events.on_player_mined_tile] = on_tiles_changed,
  [defines.events.on_robot_mined_tile] = on_tiles_changed,
  [defines.events.script_raised_set_tiles] = on_tiles_changed,
  [defines.events.on_area_cloned] = on_area_cloned,
  [defines.events.on_brush_cloned] = on_brush_cloned,
  [defines.events.on_gui_opened] = on_gui_opened,
  [defines.events.on_gui_closed] = on_gui_closed,
  [defines.events.on_gui_checked_state_changed] = on_gui_changed,
  [defines.events.on_gui_confirmed] = on_gui_changed,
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
