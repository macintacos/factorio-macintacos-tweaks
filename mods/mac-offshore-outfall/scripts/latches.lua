-- The latch settings of every outfall and ghost, and the latches at work.

local latch = require("__mac-offshore-outfall__.scripts.latch")
local machine = require("__mac-offshore-outfall__.scripts.machine")
local constants = require("__mac-offshore-outfall__.constants")

local latches = {}

---@class LatchRecord
---@field entity LuaEntity
---@field config LatchConfig
---@field on boolean

-- storage.latches[unit_number] = record    every outfall that has settings
-- storage.latched[unit_number] = record    the same records, only those with the latch switched on

--- The settings an outfall or ghost has, or the ones it starts with.
---@param entity LuaEntity
---@return LatchConfig
function latches.config(entity)
  if entity.type == "entity-ghost" then
    return latch.sanitize((entity.tags or {})[constants.tag])
  end
  local record = storage.latches[entity.unit_number]
  return record and record.config or latch.default_config()
end

--- Whether the latch of an outfall is on. A ghost's never is.
---@param entity LuaEntity
---@return boolean
function latches.is_on(entity)
  local record = entity.type ~= "entity-ghost" and storage.latches[entity.unit_number]
  return record and record.on or false
end

--- Whether an outfall was ever given settings.
---@param entity LuaEntity
---@return boolean
function latches.has_config(entity)
  return storage.latches[entity.unit_number] ~= nil
end

--- Makes the machine follow its latch.
---@param entity LuaEntity
function latches.apply(entity)
  local record = storage.latched[entity.unit_number]
  machine.hold(entity, record ~= nil and not record.on)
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
  latches.apply(entity)
end

--- Drops what was kept about an outfall that is gone.
---@param unit_number uint64
function latches.forget(unit_number)
  storage.latches[unit_number] = nil
  storage.latched[unit_number] = nil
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
