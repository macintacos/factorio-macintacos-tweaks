-- The gauges that the script knows, and when each of them is read.

local display = require("__mac-level-gauge__.scripts.display")
local power = require("__mac-level-gauge__.scripts.power")
local reading = require("__mac-level-gauge__.scripts.reading")
local screens = require("__mac-level-gauge__.scripts.screens")
local settings = require("__mac-level-gauge__.scripts.settings")

local records = {}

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
---@field level? number 0 where the gauge is empty, 1 where it is full
---@field status? string what the status line says, to tell when it changes
---@field readings integer since the trend was last checked
---@field trend_level? number the level at that time
---@field is_calm boolean the level neither rose nor fell

-- storage.gauges[unit_number] = record
-- storage.turns[turn][unit_number] = record    the ones on somebody's screen, by the tick on which they are read
-- storage.moving[unit_number] = record         the ones of these that are animated at the moment

--- Starts without any gauges, and removes everything that was drawn or built for them.
function records.reset()
  rendering.clear(script.mod_name)
  power.clear()
  screens.reset()
  storage.gauges, storage.moving, storage.turns = {}, {}, {}
  for turn = 0, READ_EVERY - 1 do
    storage.turns[turn] = {}
  end
end

--- What the script knows about a gauge. Nil for a ghost.
---@param entity LuaEntity
---@return GaugeRecord?
function records.of(entity)
  return entity.type ~= "entity-ghost" and storage.gauges[entity.unit_number] or nil
end

--- Removes what belongs to a gauge that is gone.
---@param unit_number uint64
function records.forget(unit_number)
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
local function look(tick, viewed)
  local open = {}
  for _, entity in pairs(viewed) do
    open[#open + 1] = entity.valid and records.of(entity) or nil
  end
  local seen = screens.look(open)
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
        records.forget(unit_number)
      end
    end
  end
end

--- Takes over the settings in the combinator's slots, after giving a new gauge the usual ones.
---@param entity LuaEntity
---@return GaugeRecord
function records.refresh(entity)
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

--- Follows a gauge that was moved.
---@param entity LuaEntity
function records.move(entity)
  local record = records.of(entity)
  if record then
    screens.add(record)
    power.connect(record)
  end
end

--- Does what is due for the gauges on somebody's screen.
---@param tick uint32
---@param viewed table<uint32, LuaEntity> the gauges and ghosts with an open window, by player
function records.update(tick, viewed)
  if tick % LOOK_EVERY == 0 then
    look(tick, viewed)
  end
  for unit_number, record in pairs(storage.turns[tick % READ_EVERY]) do
    if record.entity.valid then
      read(record, tick)
    else
      records.forget(unit_number)
    end
  end
  for unit_number, record in pairs(storage.moving) do
    if not record.entity.valid then
      records.forget(unit_number)
    elseif not display.animate(record.display, tick) then
      storage.moving[unit_number] = nil
    end
  end
end

return records
