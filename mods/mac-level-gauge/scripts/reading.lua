-- What a gauge shows: the amount on its wires, its level, and whether that rises or falls.

local bands = require("__mac-level-gauge__.scripts.bands")
local display = require("__mac-level-gauge__.scripts.display")
local power = require("__mac-level-gauge__.scripts.power")
local scale = require("__mac-level-gauge__.scripts.scale")

local reading = {}

-- The level is compared with what it was this many readings ago to tell whether it rises or falls.
local TREND_READINGS, TREND_CHANGE = 4, 0.004

local RED, GREEN =
  defines.wire_connector_id.circuit_red, defines.wire_connector_id.circuit_green
local DIODE = defines.entity_status_diode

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
  local band = level and bands.at(record.config, level)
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
      or band and bands.name(record.config, band)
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

local function show_no_power(record)
  record.is_powered, record.is_shown = false, true
  record.amount, record.level, record.status = nil, nil, "power"
  record.entity.custom_status =
    { diode = DIODE.red, label = { "entity-status.no-power" } }
  display.switch_off(record.display)
end

-- Lets the arrows run while the level rises or falls.
local function follow_trend(record)
  record.readings = record.readings + 1
  if record.readings < TREND_READINGS then
    return
  end
  record.readings = 0

  local level, before = record.level, record.trend_level
  local change = level and before and level > 0 and level < 1 and level - before or 0
  local wave = change > TREND_CHANGE and 1 or change < -TREND_CHANGE and -1 or 0
  -- The arrows stay for one more round, or they would come and go all the time where things arrive in bursts.
  if wave ~= 0 or record.is_calm or level == 0 or level == 1 then
    display.set_wave(record.display, wave)
  end
  record.is_calm = wave == 0
  record.trend_level = level
end

--- Forgets the trend, so that the next reading shows everything anew.
---@param record GaugeRecord
function reading.restart(record)
  record.is_shown, record.readings, record.trend_level, record.is_calm =
    false, 0, nil, true
end

--- Reads the wires of a gauge and shows what changed.
---@param record GaugeRecord
---@param tick uint32
---@return boolean is_moving display.animate has to be called every tick to show it
function reading.update(record, tick)
  local control = record.control
  -- The settings must never get onto the wires, whoever switched the combinator on.
  if control.enabled then
    control.enabled = false
  end
  if not record.power.valid then
    power.connect(record)
  end
  if not power.is_on(record) then
    if record.is_powered or not record.is_shown then
      show_no_power(record)
    end
    return false
  elseif not record.is_powered then
    record.is_powered, record.is_shown = true, false
  end

  local amount = read_amount(record)
  if record.amount ~= amount or not record.is_shown then
    local level = amount and scale.level(record.config, amount) or nil
    record.amount, record.level, record.is_shown = amount, level, true
    show_status(record, amount, level)
    if record.is_seen then
      display.move_to(record.display, level, tick)
    else
      display.jump_to(record.display, level)
    end
  end
  follow_trend(record)
  return record.display.is_moving
end

return reading
