require("util") -- table.deepcopy

local entities = require("__mac-core__.scripts.entities")
local events = require("__mac-core__.scripts.events")
local constants = require("constants")
local falling = require("scripts.falling")
local gui = require("scripts.gui")
local latch = require("scripts.latch")

local ENTITY = constants.entity
local outfall = entities.kind(ENTITY)

-- storage.latches[unit_number] = { entity, config, on }   settings of every outfall that has any
-- storage.latched[unit_number] = the same record          only those with the latch switched on
-- storage.mined[place] = config                           settings of mined outfalls, for undo
-- storage.waking[unit_number] = entity                    switched back on, starting next tick
-- storage.falling                                         see falling.lua

-- Fluid ---------------------------------------------------------------------------------------------------------------

local AHEAD = {
  [defines.direction.north] = { 0, -1 },
  [defines.direction.east] = { 1, 0 },
  [defines.direction.south] = { 0, 1 },
  [defines.direction.west] = { -1, 0 },
}

-- The recipe that dumps the fluid the outfall points into, judged by the two tiles right in front of it.
local function local_recipe(entity)
  local ahead, position = AHEAD[entity.direction], entity.position
  for side = -0.5, 0.5 do
    local tile = entity.surface.get_tile(
      position.x + 1.5 * ahead[1] + side * ahead[2],
      position.y + 1.5 * ahead[2] + side * ahead[1]
    )
    local fluid = tile.valid and tile.prototype.fluid
    if fluid then
      return prototypes.recipe[constants.recipe_prefix .. fluid.name]
    end
  end
end

-- Running state -------------------------------------------------------------------------------------------------------

local function update_status(entity)
  local unit_number = entity.unit_number
  local record = storage.latched[unit_number]
  local held_off = record ~= nil and not record.on
  if not entity.get_recipe() then
    entity.custom_status =
      { diode = defines.entity_status_diode.red, label = { "mac-outfall.no-fluid" } }
  elseif held_off then
    entity.custom_status =
      { diode = defines.entity_status_diode.red, label = { "mac-outfall.latched-off" } }
  else
    entity.custom_status = nil
  end
  -- An open window only notices that the custom status is gone when the entity's own status changes after it. So clear
  -- the label first and start the machine a tick later.
  storage.waking[unit_number] = not held_off and entity.disabled_by_script and entity
    or nil
  if held_off then
    entity.disabled_by_script = true
  end
end

-- Locks the outfall to the fluid in front of it.
local function refresh(entity)
  local recipe, current = local_recipe(entity), entity.get_recipe()
  if (recipe and recipe.name) ~= (current and current.name) then
    entity.set_recipe(recipe)
  end
  entity.recipe_locked = true
  local behavior = entity.get_control_behavior()
  if behavior and behavior.circuit_set_recipe then
    behavior.circuit_set_recipe = false
  end
  update_status(entity)
  falling.watch(entity)
end

-- Latch settings ------------------------------------------------------------------------------------------------------

local function get_config(entity)
  if entity.type == "entity-ghost" then
    return latch.sanitise((entity.tags or {})[constants.tag])
  end
  local record = storage.latches[entity.unit_number]
  return record and record.config or latch.default_config()
end

local function get_state(entity)
  local record = entity.type ~= "entity-ghost" and storage.latches[entity.unit_number]
  return record and record.on or false
end

local function set_config(entity, config, on)
  if entity.type == "entity-ghost" then
    local tags = entity.tags or {}
    tags[constants.tag] = config
    entity.tags = tags
    return
  end
  local unit_number = entity.unit_number
  local record = storage.latches[unit_number]
  if not record then
    record = { entity = entity, on = false }
    storage.latches[unit_number] = record
    script.register_on_object_destroyed(entity)
  end
  record.config = config
  if on ~= nil then
    record.on = on
  end
  if not config.enabled then
    record.on = false
  end
  storage.latched[unit_number] = config.enabled and record or nil
  update_status(entity)
end

local function on_tick()
  for unit_number, entity in pairs(storage.waking) do
    if entity.valid then
      entity.disabled_by_script = false
    end
    storage.waking[unit_number] = nil
  end
  for unit_number, record in pairs(storage.latched) do
    local entity = record.entity
    if not entity.valid then
      storage.latched[unit_number] = nil
    else
      local on = latch.next_state(entity, record.config, record.on)
      if on ~= record.on then
        record.on = on
        update_status(entity)
        gui.show_state(entity, on)
      end
    end
  end
end

-- Events --------------------------------------------------------------------------------------------------------------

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
    set_config(entity, latch.sanitise(config))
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
    if outfall.is_built(event.source) and storage.latches[event.source.unit_number] then
      set_config(
        event.destination,
        table.deepcopy(get_config(event.source)),
        get_state(event.source)
      )
    end
    refresh(event.destination)
  end
end

local function on_settings_pasted(event)
  local source, destination = event.source, event.destination
  if not (outfall.is_built(destination) or outfall.is_ghost(destination)) then
    return
  end
  if outfall.is_built(source) or outfall.is_ghost(source) then
    set_config(destination, table.deepcopy(get_config(source)))
    gui.refresh(destination, get_config(destination), get_state(destination))
  end
  if outfall.is_built(destination) then
    refresh(destination)
  end
end

local function on_blueprint_pasted(event)
  local entity = event.entity
  if outfall.is_built(entity) then
    local config = event.tags and event.tags[constants.tag]
    set_config(entity, latch.sanitise(config))
    refresh(entity)
    gui.refresh(entity, get_config(entity), get_state(entity))
  end
end

local function on_setup_blueprint(event)
  local player = game.get_player(event.player_index)
  local blueprint = event.stack or event.record or (player and player.cursor_stack)
  if
    not (blueprint and blueprint.valid)
    or (blueprint.object_name == "LuaItemStack" and not blueprint.valid_for_read)
  then
    return
  end
  for index, entity in pairs(event.mapping.get()) do
    if outfall.is_built(entity) and storage.latches[entity.unit_number] then
      blueprint.set_blueprint_entity_tag(index, constants.tag, get_config(entity))
    end
  end
end

local function on_died(event)
  local record = event.unit_number and storage.latches[event.unit_number]
  if record and outfall.is_ghost(event.ghost) then
    set_config(event.ghost, record.config)
  end
end

-- Undoing a removal brings back a ghost with its circuit settings, but knows nothing of ours.
local function on_mined(event)
  local entity = event.entity
  local record = outfall.is_built(entity) and storage.latches[entity.unit_number]
  if record then
    storage.mined[place_key(entity.surface_index, entity.position)] = record.config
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
        set_config(ghost, config)
        storage.mined[key] = nil
      end
    end
  end
end

local function on_object_destroyed(event)
  if event.type == defines.target_type.entity then
    storage.latches[event.useful_id] = nil
    storage.latched[event.useful_id] = nil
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
  if outfall.is_built(entity) or outfall.is_ghost(entity) then
    gui.open(
      game.get_player(event.player_index),
      entity,
      get_config(entity),
      get_state(entity)
    )
  end
end

local function on_gui_closed(event)
  gui.close(game.get_player(event.player_index))
  if outfall.is_built(event.entity) then
    refresh(event.entity)
  end
end

local function on_gui_changed(event)
  local entity, config = gui.edited_config(event)
  if entity then
    set_config(entity, config)
    gui.refresh(entity, config, get_state(entity), event.player_index)
  end
end

local function init_storage()
  storage.latches = storage.latches or {}
  storage.latched = storage.latched or {}
  storage.waking = storage.waking or {}
  storage.mined = storage.mined or {}
end

-- The outfall was part of this mod up to 0.8.0. info.json names it in migrates_from, so the game hands over what it left
-- behind: its storage, and all that it had drawn or opened, including what belonged to the level gauge.
local PREDECESSOR = "factorio-macintacos-tweaks"

local function adopt_predecessor()
  local old = storage._migrated and storage._migrated[PREDECESSOR]
  if not old then
    return
  end
  storage.latches, storage.latched = old.outfall_latches, old.outfall_latched
  storage.waking, storage.mined = old.outfall_waking, old.outfall_mined
  storage._migrated = nil

  -- falling.reset clears the drawings. Its windows would stay open for good, as nothing answers their buttons any more.
  for _, player in pairs(game.players) do
    for _, root in pairs(player.gui.children) do
      for _, element in pairs(root.children) do
        if element.get_mod() == script.mod_name then
          element.destroy()
        end
      end
    end
  end
end

local BEHAVIOR_FIELDS = {
  "circuit_enable_disable",
  "circuit_condition",
  "connect_to_logistic_network",
  "logistic_condition",
  "circuit_read_contents",
  "include_in_crafting",
  "circuit_read_ingredients",
  "circuit_read_recipe_finished",
  "circuit_recipe_finished_signal",
  "circuit_read_working",
  "circuit_working_signal",
}
local CIRCUIT_CONNECTORS =
  { defines.wire_connector_id.circuit_red, defines.wire_connector_id.circuit_green }

-- Outfalls stood on one tile before 0.3.0 and on two before 0.5.0. Rebuilds an old one on two by two, keeping its front
-- where it was, with its wires and settings. It takes the place of pipes right behind it, which are dropped beside it. If
-- it doesn't fit, everything stays as it was except the outfall, which is handed back as an item.
local function enlarge_old_outfall(entity)
  local ahead, old = AHEAD[entity.direction], entity.position
  local across, along = ahead[1] == 0 and "x" or "y", ahead[1] == 0 and "y" or "x"
  -- When the mod was updated while the game runs, the outfall is still the old one until the game restarts.
  if old[along] % 1 == 0 or entity.prototype.tile_height ~= 2 then
    return
  end
  local surface, force, quality, health =
    entity.surface, entity.force, entity.quality, entity.get_health_ratio()
  local record, behavior =
    storage.latches[entity.unit_number], entity.get_control_behavior()
  local settings, wires = {}, {}
  for _, field in pairs(behavior and BEHAVIOR_FIELDS or {}) do
    settings[field] = behavior[field]
  end
  for _, id in pairs(CIRCUIT_CONNECTORS) do
    local connector = entity.get_wire_connector(id, false)
    for _, connection in pairs(connector and connector.real_connections or {}) do
      wires[#wires + 1] =
        { id = id, target = connection.target, origin = connection.origin }
    end
  end
  local build = {
    name = ENTITY,
    direction = entity.direction,
    force = force,
    quality = quality,
    create_build_effect_smoke = false,
  }
  entity.destroy()
  local back = -(ahead[1] + ahead[2])
  for _, shift in pairs(old[across] % 1 == 0 and { 0 } or { 0.5, -0.5 }) do
    build.position = { [across] = old[across] + shift, [along] = old[along] + 0.5 * back }
    local pipes = {}
    for _, side in pairs({ -0.5, 0.5 }) do
      local tile =
        { [across] = build.position[across] + side, [along] = old[along] + back }
      for _, pipe in
        pairs(
          surface.find_entities_filtered({ type = "pipe", position = tile, force = force })
        )
      do
        pipes[#pipes + 1] = {
          name = pipe.name,
          position = pipe.position,
          quality = pipe.quality,
          force = force,
        }
        pipe.destroy()
      end
    end
    if surface.can_place_entity(build) then
      local new = surface.create_entity(build)
      new.health = new.max_health * health
      for field, value in pairs(settings) do
        new.get_or_create_control_behavior()[field] = value
      end
      for _, wire in pairs(wires) do
        if wire.target.valid then
          new
            .get_wire_connector(wire.id, true)
            .connect_to(wire.target, false, wire.origin)
        end
      end
      if record then
        set_config(new, record.config, record.on)
      end
      for _, pipe in pairs(pipes) do
        local product = (prototypes.entity[pipe.name].items_to_place_this or {})[1]
        if product then
          surface.spill_item_stack({
            position = pipe.position,
            stack = { name = product.name, count = 1, quality = pipe.quality },
            force = force,
          })
        end
      end
      force.print({
        "mac-outfall.enlarged",
        ("[gps=%s,%s,%s]"):format(new.position.x, new.position.y, surface.name),
      })
      return
    end
    for _, pipe in pairs(pipes) do
      surface.create_entity(pipe)
    end
  end
  surface.spill_item_stack({
    position = old,
    stack = { name = ENTITY, count = 1, quality = quality },
    force = force,
  })
  force.print({
    "mac-outfall.no-room",
    ("[gps=%s,%s,%s]"):format(old.x, old.y, surface.name),
  })
end

-- Runs when the mod is added to a save and whenever the mod list changes.
local function on_configuration_changed()
  adopt_predecessor()
  init_storage()
  falling.reset()
  for _, record in pairs(storage.latches) do
    record.config = latch.sanitise(record.config)
  end
  for _, surface in pairs(game.surfaces) do
    for _, entity in pairs(surface.find_entities_filtered({ name = ENTITY })) do
      enlarge_old_outfall(entity)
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
