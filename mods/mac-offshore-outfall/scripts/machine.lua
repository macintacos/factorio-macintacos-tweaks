-- An outfall as a machine: the fluid it is locked to, and whether it may run.

local constants = require("__mac-offshore-outfall__.constants")

local machine = {}

--- One tile ahead of an outfall, by its direction.
---@type table<defines.direction, { [1]: integer, [2]: integer }>
machine.AHEAD = {
  [defines.direction.north] = { 0, -1 },
  [defines.direction.east] = { 1, 0 },
  [defines.direction.south] = { 0, 1 },
  [defines.direction.west] = { -1, 0 },
}

-- The recipe that dumps the fluid the outfall points into, judged by the two tiles right in front of it.
---@param entity LuaEntity
---@return LuaRecipePrototype?
local function local_recipe(entity)
  local ahead, position = machine.AHEAD[entity.direction], entity.position
  for side = -0.5, 0.5 do
    local tile = entity.surface.get_tile(
      math.floor(position.x + 1.5 * ahead[1] + side * ahead[2]),
      math.floor(position.y + 1.5 * ahead[2] + side * ahead[1])
    )
    local fluid = tile.valid and tile.prototype.fluid
    if fluid then
      return prototypes.recipe[constants.recipe_prefix .. fluid.name]
    end
  end
  return nil
end

-- storage.waking[unit_number] = entity    switched back on, starting next tick

--- Makes room in the storage for what isn't there yet.
function machine.init()
  storage.waking = storage.waking or {}
end

--- Starts or stops an outfall for its latch, and says in its status why it stands still.
---@param entity LuaEntity
---@param is_held_off boolean
function machine.set_held_off(entity, is_held_off)
  if not entity.get_recipe() then
    entity.custom_status =
      { diode = defines.entity_status_diode.red, label = { "mac-outfall.no-fluid" } }
  elseif is_held_off then
    entity.custom_status =
      { diode = defines.entity_status_diode.red, label = { "mac-outfall.latched-off" } }
  else
    entity.custom_status = nil
  end

  -- An open window only notices that the custom status is gone when the entity's own status changes after it. So clear
  -- the label first and start the machine a tick later.
  storage.waking[entity.unit_number] = not is_held_off
      and entity.disabled_by_script
      and entity
    or nil
  if is_held_off then
    entity.disabled_by_script = true
  end
end

--- Starts the machines that were switched back on in the last tick.
function machine.wake()
  for unit_number, entity in pairs(storage.waking) do
    if entity.valid then
      entity.disabled_by_script = false
    end
    storage.waking[unit_number] = nil
  end
end

--- Locks an outfall to the fluid in front of it.
---@param entity LuaEntity
function machine.lock(entity)
  local recipe, current = local_recipe(entity), entity.get_recipe()
  if (recipe and recipe.name) ~= (current and current.name) then
    entity.set_recipe(recipe)
  end
  entity.recipe_locked = true

  local behavior = entity.get_control_behavior() --[[@as LuaAssemblingMachineControlBehavior?]]
  if behavior and behavior.circuit_set_recipe then
    behavior.circuit_set_recipe = false
  end
end

return machine
