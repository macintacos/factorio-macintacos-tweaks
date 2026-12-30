local entities = require("__mac-core__.scripts.entities")
local events = require("__mac-core__.scripts.events")
local feedback = require("__mac-core__.scripts.feedback")
local constants = require("constants")
local display = require("scripts.display")
local gui = require("scripts.gui")
local power = require("scripts.power")
local settings = require("scripts.settings")

local ENTITY = constants.entity
local gauge = entities.kind(ENTITY)

-- A gauge that is on nobody's screen isn't touched at all. The others are read this often. They take turns, so that a
-- hundred of them don't all fall on the same tick.
local READ_EVERY = 10
-- How often to check what is on the screens.
local LOOK_EVERY = 10
-- Gauges are filed by square areas this many tiles wide. Areas count as visible from this far outside the screen, which
-- leaves time to notice that a player walks towards them.
local AREA, MARGIN = 32, 10
local AREA_KEYS = 0x10000
local TILE_PIXELS = 32
-- The level is compared with what it was this many readings ago to tell whether it rises or falls.
local TREND_READINGS, TREND_CHANGE = 4, 0.004

local RED, GREEN =
  defines.wire_connector_id.circuit_red, defines.wire_connector_id.circuit_green
local DIODE = defines.entity_status_diode

-- storage.gauges[unit_number] = record
-- storage.areas[surface_index][area][unit_number]    the same records by place, see area_key
-- storage.turns[turn][unit_number]    the ones on somebody's screen, by the tick on which they are read
-- storage.moving[unit_number]        the ones of these that are animated at the moment
-- storage.views                       the areas on the screens when they were last checked: four numbers and the surface
--                                           for every view, one after the other
-- storage.viewers[player_index]       the gauge or ghost whose window the player has open

local function init_storage()
  storage.gauges, storage.areas, storage.moving = {}, {}, {}
  storage.views, storage.turns = {}, {}
  for turn = 0, READ_EVERY - 1 do
    storage.turns[turn] = {}
  end
  storage.viewers = storage.viewers or {}
end

-- Where gauges are ---------------------------------------------------------------------------------------------------

local function area_key(x, y)
  return x * AREA_KEYS + y
end

local function file(record)
  local position, surface_index = record.entity.position, record.entity.surface_index
  local key = area_key(math.floor(position.x / AREA), math.floor(position.y / AREA))
  if record.area == key and record.surface_index == surface_index then
    return
  end
  local areas = storage.areas
  if record.area then
    areas[record.surface_index][record.area][record.unit_number] = nil
  end
  record.area, record.surface_index = key, surface_index
  areas[surface_index] = areas[surface_index] or {}
  areas[surface_index][key] = areas[surface_index][key] or {}
  areas[surface_index][key][record.unit_number] = record
  -- Unlike anything a look can find, so the next one counts this gauge in.
  storage.views = { false }
end

local function forget(unit_number)
  local record = storage.gauges[unit_number]
  if not record then
    return
  end
  power.disconnect(record)
  storage.gauges[unit_number] = nil
  storage.moving[unit_number] = nil
  storage.turns[unit_number % READ_EVERY][unit_number] = nil
  local areas = storage.areas[record.surface_index]
  areas[record.area][unit_number] = nil
  if not next(areas[record.area]) then
    areas[record.area] = nil
  end
end

-- Reading ------------------------------------------------------------------------------------------------------------

-- The measured amount on both wires together, or nil without a signal to look for or a wire to read it from.
local function read_amount(record)
  local entity, signal = record.entity, record.config.signal
  if not signal then
    return nil
  end
  local amount = entity.get_signal(signal, RED, GREEN)
  if
    amount == 0
    and not entity.get_circuit_network(RED)
    and not entity.get_circuit_network(GREEN)
  then
    return nil
  end
  return amount
end

-- The game has three status dots. This is the one that comes closest to the color of the pixels.
local function nearest_diode(color)
  if color.r < 0.5 and color.r <= color.g then
    return DIODE.green
  end
  return color.g < 0.5 and DIODE.red or DIODE.yellow
end

local function show_status(record, amount, level)
  local band = level and settings.band_at(record.config, level)
  local percentage = level and math.floor(level * 100 + 1e-6) or 0
  -- Without a level there are three things that can be wrong. An amount without a level means a scale without a length.
  local problem = not record.config.signal and "signal"
    or not amount and "wire"
    or "scale"
  local key = level and percentage .. "/" .. (band or 0) or problem
  if record.status == key then
    return
  end
  record.status = key
  if level then
    local word = percentage >= 100 and "full"
      or percentage <= 0 and "empty"
      or band and settings.name(record.config, band)
      or "none"
    record.entity.custom_status = {
      diode = band and nearest_diode(record.config.bands[band].color) or DIODE.red,
      label = { "mac-gauge.status", { "mac-gauge.level-" .. word }, percentage },
    }
  else
    record.entity.custom_status =
      { diode = DIODE.red, label = { "mac-gauge.no-" .. key } }
  end
end

local function read(record, tick)
  local control = record.control
  -- The settings must never get onto the wires, whoever switched the combinator on.
  if control.enabled then
    control.enabled = false
  end
  if not power.is_on(record) then
    if record.is_powered or not record.is_shown then
      record.is_powered, record.amount, record.level, record.is_shown =
        false, nil, nil, true
      record.status = "power"
      record.entity.custom_status =
        { diode = DIODE.red, label = { "entity-status.no-power" } }
      display.switch_off(record)
      record.is_moving, storage.moving[record.unit_number] = false, nil
    end
    return
  elseif not record.is_powered then
    record.is_powered, record.is_shown = true, false
  end
  local amount = read_amount(record)
  if record.amount ~= amount or not record.is_shown then
    local level = amount and settings.level(record.config, amount) or nil
    record.amount, record.level, record.is_shown = amount, level, true
    show_status(record, amount, level)
    record.is_moving = display.set_level(record, level, tick, record.is_seen)
    storage.moving[record.unit_number] = record.is_moving and record or nil
  end

  record.readings = record.readings + 1
  if record.readings >= TREND_READINGS then
    record.readings = 0
    local level, before = record.level, record.trend_level
    local change = level and before and level > 0 and level < 1 and level - before or 0
    local wave = change > TREND_CHANGE and 1 or change < -TREND_CHANGE and -1 or 0
    -- The arrows stay for one more round, or they would come and go all the time where things arrive in bursts.
    if wave ~= 0 or record.is_calm or level == 0 or level == 1 then
      display.set_wave(record, wave)
    end
    record.is_calm = wave == 0
    record.trend_level = level
  end
end

-- Which gauges are on a screen ---------------------------------------------------------------------------------------

-- Lists the areas on all screens, in the form of storage.views.
local function views()
  local list, count = {}, 0
  for _, player in pairs(game.connected_players) do
    -- The map only shows icons.
    if player.render_mode ~= defines.render_mode.chart then
      local position, resolution = player.position, player.display_resolution
      local tiles = 1 / (2 * TILE_PIXELS * player.zoom)
      local across, down =
        resolution.width * tiles + MARGIN, resolution.height * tiles + MARGIN
      list[count + 1] = math.floor((position.x - across) / AREA)
      list[count + 2] = math.floor((position.y - down) / AREA)
      list[count + 3] = math.floor((position.x + across) / AREA)
      list[count + 4] = math.floor((position.y + down) / AREA)
      list[count + 5] = player.surface_index
      count = count + 5
    end
  end
  for _, entity in pairs(storage.viewers) do
    -- An open window has a live picture of its gauge, wherever the player looks.
    local record = entity.valid
      and entity.unit_number
      and storage.gauges[entity.unit_number]
    if record then
      local position = entity.position
      local x, y = math.floor(position.x / AREA), math.floor(position.y / AREA)
      list[count + 1], list[count + 2], list[count + 3], list[count + 4], list[count + 5] =
        x, y, x, y, record.surface_index
      count = count + 5
    end
  end
  return list, count
end

local function look(tick)
  local list, count = views()
  local old, changed = storage.views, count ~= #storage.views
  for index = 1, count do
    changed = changed or list[index] ~= old[index]
  end
  if not changed then
    return
  end
  storage.views = list

  local seen = {}
  for index = 1, count, 5 do
    local areas = storage.areas[list[index + 4]]
    if areas then
      for x = list[index], list[index + 2] do
        for y = list[index + 1], list[index + 3] do
          for unit_number, record in pairs(areas[area_key(x, y)] or {}) do
            seen[unit_number] = record
          end
        end
      end
    end
  end
  for _, turn in pairs(storage.turns) do
    for unit_number, record in pairs(turn) do
      if not seen[unit_number] then
        turn[unit_number] = nil
        storage.moving[unit_number] = nil
        record.is_seen, record.is_moving = false, false
      end
    end
  end
  for unit_number, record in pairs(seen) do
    if not record.is_seen then
      if record.entity.valid then
        -- Straight to the present level, before it comes into the picture.
        record.is_shown, record.readings, record.trend_level, record.is_calm =
          false, 0, nil, true
        display.set_wave(record, 0)
        read(record, tick)
        record.is_seen = true
        storage.turns[unit_number % READ_EVERY][unit_number] = record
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
  local unit_number = entity.unit_number
  local record = storage.gauges[unit_number]
  if not record then
    record = {
      entity = entity,
      unit_number = unit_number,
      position = 0,
      speed = 0,
      target = 0,
      armed = false,
    }
    storage.gauges[unit_number] = record
    script.register_on_object_destroyed(entity)
  end
  file(record)
  power.connect(record)
  record.control = entity.get_or_create_control_behavior()
  record.config = config
  record.readings, record.trend_level, record.is_calm, record.status, record.is_shown =
    0, nil, true, nil, false
  display.draw(record)
  read(record, game.tick)
  return record
end

-- typing_in: the text field somebody is typing in at the moment, which is left alone.
local function refresh_viewers(entity, typing_in)
  for player_index, open in pairs(storage.viewers) do
    if open == entity then
      local record = entity.type ~= "entity-ghost" and storage.gauges[entity.unit_number]
        or nil
      gui.refresh(
        game.get_player(player_index),
        settings.read(entity) or settings.defaults(),
        record,
        typing_in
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
    elseif not display.animate(record, tick) then
      storage.moving[unit_number], record.is_moving = nil, false
    end
  end
  if tick % READ_EVERY == 0 then
    for player_index, entity in pairs(storage.viewers) do
      local player = game.get_player(player_index)
      if not entity.valid then
        storage.viewers[player_index] = nil
        gui.close(player)
      elseif entity.type ~= "entity-ghost" then
        gui.show_level(player, storage.gauges[entity.unit_number])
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
  if power.is_lamp(event.destination) then
    event.destination.destroy()
  else
    on_built(event)
  end
end

local function on_teleported(event)
  local record = gauge.is_built(event.entity) and storage.gauges[event.entity.unit_number]
  if record then
    file(record)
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

-- The game lets players paste between any two constant combinators. A gauge's settings make no sense in a real one and
-- the other way round, so that is undone.
local function is_combinator(entity)
  return entity.type == "constant-combinator"
    or (entity.type == "entity-ghost" and entity.ghost_type == "constant-combinator")
end

local function on_before_paste(event)
  local source, destination = event.source, event.destination
  storage.undo_paste = nil
  if
    is_combinator(source)
    and is_combinator(destination)
    and gauge.is_either(source) ~= gauge.is_either(destination)
  then
    local control = destination.get_or_create_control_behavior()
    local kept = { enabled = control.enabled, sections = {} }
    for index, section in ipairs(control.sections) do
      kept.sections[index] = {
        group = section.group,
        active = section.active,
        multiplier = section.multiplier,
        filters = section.filters,
      }
    end
    storage.undo_paste = kept
  end
end

local function on_pasted(event)
  local destination, kept = event.destination, storage.undo_paste
  if kept then
    storage.undo_paste = nil
    local control = destination.get_or_create_control_behavior()
    for index = control.sections_count, 1, -1 do
      control.remove_section(index)
    end
    for _, old in ipairs(kept.sections) do
      local section = control.add_section(old.group)
      if section then
        section.filters, section.active, section.multiplier =
          old.filters, old.active, old.multiplier
      end
    end
    control.enabled = kept.enabled
    feedback.refuse(game.get_player(event.player_index), { "mac-gauge.no-paste" })
  end
  if gauge.is_built(destination) then
    refresh(destination)
  end
  if gauge.is_either(destination) then
    refresh_viewers(destination)
  end
end

-- Window -------------------------------------------------------------------------------------------------------------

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
  local _, moved = settings.sort(config)
  if moved then
    settings.write(entity, config)
    record = record and refresh(entity)
  end
  gui.open(game.get_player(event.player_index), entity, config, record)
end

local function on_gui_closed(event)
  if gui.is_window(event.element) then
    storage.viewers[event.player_index] = nil
    gui.close(game.get_player(event.player_index))
  end
end

local function on_gui_changed(event)
  local entity = storage.viewers[event.player_index]
  if not (gui.is_ours(event.element) and gauge.is_either(entity)) then
    return
  end
  local config, typing_in = gui.edit(event, settings.read(entity) or settings.defaults())
  if config then
    settings.write(entity, config)
    if gauge.is_built(entity) then
      refresh(entity)
    end
    refresh_viewers(entity, typing_in)
  end
end

-- Life cycle ---------------------------------------------------------------------------------------------------------

local function on_configuration_changed()
  -- Start over: the parts to draw may be different ones now.
  for _, record in pairs(storage.gauges or {}) do
    display.clear(record)
  end
  power.clear()
  init_storage()
  -- Windows that were open when the game was saved may have been built by another version.
  storage.viewers = {}
  for _, player in pairs(game.players) do
    gui.close(player)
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
