-- The latch settings of every outfall and ghost, and the latches at work.

local constants = require("__mac-offshore-outfall__.constants")
local latch = require("__mac-offshore-outfall__.scripts.latch")
local machine = require("__mac-offshore-outfall__.scripts.machine")

local latches = {}

---@class LatchView
---@field config LatchConfig
---@field on boolean

---@class LatchRecord: LatchView
---@field entity LuaEntity
---@field surface_index uint32 where it stands, to know after it is gone
---@field position MapPosition

-- storage.latches[unit_number] = record    every outfall that has settings
-- storage.latched[unit_number] = record    the same records, only those with the latch switched on

--- Makes room in the storage for what isn't there yet.
function latches.init()
  storage.latches = storage.latches or {}
  storage.latched = storage.latched or {}
end

--- The settings and the state of an outfall or ghost, or the ones it starts with. The latch of a ghost is never on.
---@param entity LuaEntity
---@return LatchView
function latches.view(entity)
  if entity.type == "entity-ghost" then
    return { config = latch.sanitize((entity.tags or {})[constants.tag]), on = false }
  end
  return storage.latches[entity.unit_number]
    or { config = latch.default_config(), on = false }
end

--- Whether an outfall or ghost was ever given settings.
---@param entity LuaEntity
---@return boolean
function latches.has_config(entity)
  if entity.type == "entity-ghost" then
    return (entity.tags or {})[constants.tag] ~= nil
  end
  return storage.latches[entity.unit_number] ~= nil
end

--- Makes the machine follow its latch. Has to be called again when the outfall moves.
---@param entity LuaEntity
function latches.apply(entity)
  local record = storage.latches[entity.unit_number]
  if record then
    record.surface_index, record.position = entity.surface_index, entity.position
  end
  machine.set_held_off(entity, record ~= nil and record.config.enabled and not record.on)
end

--- Gives an outfall or ghost new settings.
---@param entity LuaEntity
---@param config LatchConfig
---@param on? boolean the state to start in; leaves it as it is when nil
function latches.set(entity, config, on)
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
  end
  script.register_on_object_destroyed(entity)
  record.config = config
  if on ~= nil then
    record.on = on
  end
  if not config.enabled then
    record.on = false
  end
  storage.latched[unit_number] = config.enabled and record or nil
  latches.apply(entity)
end

--- Drops what was kept about an outfall that is gone.
---@param unit_number uint64
---@return LatchRecord? record what was kept
function latches.forget(unit_number)
  local record = storage.latches[unit_number]
  storage.latches[unit_number] = nil
  storage.latched[unit_number] = nil
  return record
end

--- Moves every latch to the state its signals ask for.
---@param on_change fun(entity: LuaEntity, on: boolean)
function latches.update(on_change)
  for unit_number, record in pairs(storage.latched) do
    local entity = record.entity
    if not entity.valid then
      storage.latched[unit_number] = nil
    else
      local on = latch.next_state(entity, record.config, record.on)
      if on ~= record.on then
        record.on = on
        latches.apply(entity)
        on_change(entity, on)
      end
    end
  end
end

return latches
