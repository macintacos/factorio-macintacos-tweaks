-- What it takes to go on with a save from an older version.

local util = require("__core__.lualib.util")
local latches = require("__mac-offshore-outfall__.scripts.latches")
local machine = require("__mac-offshore-outfall__.scripts.machine")
local undo = require("__mac-offshore-outfall__.scripts.undo")
local constants = require("__mac-offshore-outfall__.constants")

local upgrade = {}

-- The outfall was part of this mod up to 0.8.0. info.json names it in migrates_from, so the game hands over what it left
-- behind: its storage, and all that it had drawn or opened, including what belonged to the level gauge.
local PREDECESSOR = "factorio-macintacos-tweaks"

--- Takes over the storage of the predecessor, and closes the windows it left open.
function upgrade.adopt_predecessor()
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

--- Moves the settings of mined outfalls into the undo actions. Up to 0.8.0 they were kept in storage.mined, by place.
function upgrade.tag_mined()
  for _, player in pairs(game.players) do
    undo.tag(player, util.table.deepcopy(storage.mined or {}))
  end
  storage.mined = nil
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

---@class OldWire
---@field id defines.wire_connector_id
---@field target LuaWireConnector
---@field origin defines.wire_origin

---@class OldOutfall
---@field health float
---@field latch? LatchRecord
---@field behavior table<string, any>
---@field wires OldWire[]

-- Everything about an outfall that has to survive while it is rebuilt.
---@param entity LuaEntity
---@return OldOutfall
local function describe(entity)
  local behavior, kept = entity.get_control_behavior(), {}
  for _, field in pairs(behavior and BEHAVIOR_FIELDS or {}) do
    kept[field] = behavior[field]
  end

  local wires = {}
  for _, id in pairs(CIRCUIT_CONNECTORS) do
    local connector = entity.get_wire_connector(id, false)
    for _, connection in pairs(connector and connector.real_connections or {}) do
      wires[#wires + 1] =
        { id = id, target = connection.target, origin = connection.origin }
    end
  end
  return {
    health = entity.get_health_ratio() or 1,
    latch = storage.latches[entity.unit_number],
    behavior = kept,
    wires = wires,
  }
end

---@param entity LuaEntity
---@param old OldOutfall
local function restore(entity, old)
  entity.health = entity.max_health * old.health
  for field, value in pairs(old.behavior) do
    entity.get_or_create_control_behavior()[field] = value
  end
  for _, wire in pairs(old.wires) do
    if wire.target.valid then
      entity.get_wire_connector(wire.id, true).connect_to(wire.target, false, wire.origin)
    end
  end
  if old.latch then
    latches.set(entity, old.latch.config, old.latch.on)
  end
end

-- Removes the pipes on these tiles. Returns what it takes to build them again.
local function lift_pipes(surface, tiles, force)
  local pipes = {}
  for _, tile in pairs(tiles) do
    local found =
      surface.find_entities_filtered({ type = "pipe", position = tile, force = force })
    for _, pipe in pairs(found) do
      pipes[#pipes + 1] = {
        name = pipe.name,
        position = pipe.position,
        quality = pipe.quality,
        force = force,
      }
      pipe.destroy()
    end
  end
  return pipes
end

local function spill(surface, name, build)
  surface.spill_item_stack({
    position = build.position,
    stack = { name = name, count = 1, quality = build.quality },
    force = build.force,
  })
end

local function gps(surface, position)
  return ("[gps=%s,%s,%s]"):format(position.x, position.y, surface.name)
end

--- Outfalls stood on one tile before 0.3.0 and on two before 0.5.0. Rebuilds an old one on two by two, keeping its front
--- where it was, with its wires and settings. It takes the place of pipes right behind it, which are dropped beside it.
--- If it doesn't fit, everything stays as it was except the outfall, which is handed back as an item.
---@param entity LuaEntity
function upgrade.enlarge(entity)
  local ahead, position = machine.AHEAD[entity.direction], entity.position --[[@as MapPosition.struct]]
  local across, along = ahead[1] == 0 and "x" or "y", ahead[1] == 0 and "y" or "x"
  if position[along] % 1 == 0 then
    return
  end

  local surface, force, old = entity.surface, entity.force, describe(entity)
  local build = {
    name = constants.entity,
    position = position,
    direction = entity.direction,
    force = force,
    quality = entity.quality,
    create_build_effect_smoke = false,
  }
  entity.destroy()

  local back = -(ahead[1] + ahead[2])
  for _, shift in pairs(position[across] % 1 == 0 and { 0 } or { 0.5, -0.5 }) do
    local center = position[across] + shift
    build.position = { x = center, y = center }
    build.position[along] = position[along] + 0.5 * back
    local pipes = lift_pipes(surface, {
      { [across] = center - 0.5, [along] = position[along] + back },
      { [across] = center + 0.5, [along] = position[along] + back },
    }, force)

    if surface.can_place_entity(build) then
      local new = surface.create_entity(build) --[[@as LuaEntity]]
      restore(new, old)
      for _, pipe in pairs(pipes) do
        local product = (prototypes.entity[pipe.name].items_to_place_this or {})[1]
        if product then
          spill(surface, product.name, pipe)
        end
      end
      force.print({ "mac-outfall.enlarged", gps(surface, new.position) })
      return
    end
    for _, pipe in pairs(pipes) do
      surface.create_entity(pipe)
    end
  end

  build.position = position
  spill(surface, constants.entity, build)
  force.print({ "mac-outfall.no-room", gps(surface, position) })
end

return upgrade
