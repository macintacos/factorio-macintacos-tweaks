local entities = require("__mac-core__.scripts.entities")
local events = require("__mac-core__.scripts.events")
local feedback = require("__mac-core__.scripts.feedback")
local constants = require("__mac-level-gauge__.constants")
local bands = require("__mac-level-gauge__.scripts.bands")
local display = require("__mac-level-gauge__.scripts.display")
local paste = require("__mac-level-gauge__.scripts.paste")
local power = require("__mac-level-gauge__.scripts.power")
local reading = require("__mac-level-gauge__.scripts.reading")
local screens = require("__mac-level-gauge__.scripts.screens")
local settings = require("__mac-level-gauge__.scripts.settings")
local window = require("__mac-level-gauge__.scripts.window")

local ENTITY = constants.entity
local gauge = entities.kind(ENTITY)

-- A gauge that is on nobody's screen isn't touched at all. The others are read this often. They take turns, so that a
-- hundred of them don't all fall on the same tick.
local READ_EVERY = 10
-- How often to check what is on the screens.
local LOOK_EVERY = 10

---@class GaugeRecord
---@field entity LuaEntity
---@field unit_number uint64
---@field control LuaConstantCombinatorControlBehavior
---@field config GaugeConfig
---@field display GaugeDisplay
---@field power LuaEntity the hidden lamp, see power.lua
---@field area integer where it is filed, see screens.lua
---@field surface_index uint32
---@field is_seen boolean on somebody's screen
---@field is_powered boolean
---@field is_shown boolean false when everything has to be shown anew
---@field amount? int
---@field level? number 0 at the bottom of the scale, 1 at the top
---@field status? string what the status line says, to tell when it changes
---@field readings integer since the trend was last checked
---@field trend_level? number the level at that time
---@field is_calm boolean the level neither rose nor fell

-- storage.gauges[unit_number] = record
-- storage.turns[turn][unit_number] = record    the ones on somebody's screen, by the tick on which they are read
-- storage.moving[unit_number] = record         the ones of these that are animated at the moment
-- storage.viewers[player_index] = entity       the gauge or ghost whose window the player has open

local function forget(unit_number)
  local record = storage.gauges[unit_number]
  if not record then
    return
  end
  power.disconnect(record)
  screens.remove(record)
  storage.gauges[unit_number] = nil
  storage.moving[unit_number] = nil
  storage.turns[unit_number % READ_EVERY][unit_number] = nil
end

-- Reads what a gauge measures, and animates it for as long as it takes to show that.
local function read(record, tick)
  local is_moving = reading.update(record, tick)
  storage.moving[record.unit_number] = is_moving and record or nil
end

local function set_seen(record, is_seen)
  local unit_number = record.unit_number
  record.is_seen = is_seen
  storage.turns[unit_number % READ_EVERY][unit_number] = is_seen and record or nil
  if not is_seen then
    storage.moving[unit_number] = nil
  end
end

-- Starts reading the gauges that came onto a screen and stops with the ones that left.
local function look(tick)
  local seen = screens.look()
  if not seen then
    return
  end

  for _, turn in pairs(storage.turns) do
    for unit_number, record in pairs(turn) do
      if not seen[unit_number] then
        set_seen(record, false)
      end
    end
  end
  for unit_number, record in pairs(seen) do
    if not record.is_seen then
      if record.entity.valid then
        -- Straight to the present level, before it comes into the picture.
        reading.restart(record)
        display.set_wave(record.display, 0)
        read(record, tick)
        set_seen(record, true)
      else
        forget(unit_number)
      end
    end
  end
end

-- Takes over the settings in the combinator's slots, after giving a new gauge the usual ones.
local function refresh(entity)
  local config = settings.read(entity)
  if not config then
    config = settings.defaults()
    settings.write(entity, config)
  end
  settings.silence(entity)
  local unit_number = entity.unit_number
  local record = storage.gauges[unit_number]
  if not record then
    record = { entity = entity, unit_number = unit_number, is_seen = false }
    storage.gauges[unit_number] = record
    script.register_on_object_destroyed(entity)
  end
  screens.add(record)
  power.connect(record)
  record.control = entity.get_or_create_control_behavior() --[[@as LuaConstantCombinatorControlBehavior]]
  record.config = config
  record.status = nil
  reading.restart(record)
  local old = record.display
  record.display = display.draw(entity, config, old)
  if old then
    display.resume(record.display, old)
  end
  read(record, game.tick)
  return record
end

---@param entity LuaEntity a gauge or ghost
---@param done? uint32 the player whose window can write its numbers out, because they are done typing
local function refresh_viewers(entity, done)
  for player_index, open in pairs(storage.viewers) do
    local player = open == entity and game.get_player(player_index)
    if player then
      local record = entity.type ~= "entity-ghost" and storage.gauges[entity.unit_number]
        or nil
      window.refresh(
        player,
        settings.read(entity) or settings.defaults(),
        record,
        player_index ~= done
      )
    end
  end
end

local function on_tick(event)
  local tick = event.tick
  if tick % LOOK_EVERY == 0 then
    look(tick)
  end
  for unit_number, record in pairs(storage.turns[tick % READ_EVERY]) do
    if record.entity.valid then
      read(record, tick)
    else
      forget(unit_number)
    end
  end
  for unit_number, record in pairs(storage.moving) do
    if not record.entity.valid then
      forget(unit_number)
    elseif not display.animate(record.display, tick) then
      storage.moving[unit_number] = nil
    end
  end
  if tick % READ_EVERY == 0 then
    for player_index, entity in pairs(storage.viewers) do
      -- The game doesn't say so when a window is closed because its player died, left or was removed.
      local player = game.get_player(player_index)
      if not (player and entity.valid and window.is_window(player.opened)) then
        storage.viewers[player_index] = nil
        if player then
          window.close(player)
        end
      elseif entity.type ~= "entity-ghost" then
        window.show_level(player, storage.gauges[entity.unit_number])
      end
    end
  end
end

-- Building and copying -----------------------------------------------------------------------------------------------

local function on_built(event)
  local entity = event.entity or event.destination
  if gauge.is_built(entity) then
    refresh(entity)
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
  local record = gauge.is_built(event.entity) and storage.gauges[event.entity.unit_number]
  if record then
    screens.add(record)
    power.connect(record)
  end
end

local function on_destroyed(event)
  if event.type == defines.target_type.entity then
    forget(event.useful_id)
  end
end

local function on_changed(event)
  local entity = event.entity
  if gauge.is_built(entity) then
    refresh(entity)
  end
  if gauge.is_either(entity) then
    refresh_viewers(entity)
  end
end

local function on_before_paste(event)
  paste.before(event.source, event.destination, gauge.is_either)
end

local function on_pasted(event)
  local destination = event.destination
  if paste.after(destination) then
    feedback.refuse(game.players[event.player_index], { "mac-gauge.no-paste" })
  end
  if gauge.is_built(destination) then
    refresh(destination)
  end
  if gauge.is_either(destination) then
    refresh_viewers(destination)
  end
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
        on_changed({ entity = entity })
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
  local record = gauge.is_built(entity)
      and (storage.gauges[entity.unit_number] or refresh(entity))
    or nil
  storage.viewers[event.player_index] = entity
  local config = settings.read(entity) or settings.defaults()
  -- Somebody else may be typing a percentage, and their rows would change places.
  local moved = false
  if not is_open_for_others(entity, event.player_index) then
    moved = select(2, bands.sort(config))
  end
  if moved then
    settings.write(entity, config)
    record = record and refresh(entity)
    refresh_viewers(entity)
  end
  window.open(game.players[event.player_index], entity, config, record)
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
      refresh(entity)
    end
    refresh_viewers(entity, not is_typing and event.player_index or nil)
  end
end

-- Life cycle ---------------------------------------------------------------------------------------------------------

local function on_configuration_changed()
  -- Start over: the parts to draw may be different ones now.
  rendering.clear(script.mod_name)
  power.clear()
  screens.reset()
  storage.gauges, storage.moving, storage.turns, storage.viewers = {}, {}, {}, {}
  for turn = 0, READ_EVERY - 1 do
    storage.turns[turn] = {}
  end
  -- Windows that were open when the game was saved may have been built by another version.
  for _, player in pairs(game.players) do
    window.close(player)
  end
  for _, surface in pairs(game.surfaces) do
    for _, entity in pairs(surface.find_entities_filtered({ name = ENTITY })) do
      refresh(entity)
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
  [defines.events.on_gui_text_changed] = on_gui_changed,
  [defines.events.on_gui_value_changed] = on_gui_changed,
}
events.on_any(handlers, events.BUILT, on_built)

return {
  on_init = on_configuration_changed,
  on_configuration_changed = on_configuration_changed,
  events = handlers,
}
