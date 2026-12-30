-- The fluid falling from the chute. The game can only show or hide such an animation while a machine works, which
-- flickers whenever the outfall gets less than its full flow. So measure how much it pumps and draw the fluid to match:
-- less of it, and slower, the less there is.

local constants = require("__mac-offshore-outfall__.constants")

local falling = {}

--- Ticks between looks at an outfall.
falling.INTERVAL = 5

-- Frames per tick at full flow.
local SPEED = 0.5
-- The states in graphics.lua take this many ticks to decide that the outfall is off.
local PATIENCE = (constants.waits + 1) * constants.ticks_per_state
-- How strong and how fast the least fluid is, as a share of the full flow.
local LEAST = 0.4
-- How much stronger the fluid can get from one look to the next.
local EASE_IN = 0.2
-- Smaller changes of the speed, as a share of it, aren't worth telling the game.
local SPEED_TOLERANCE = 0.1

-- The fluid starts to thin out when this many ticks more than two batches take have passed, but always this many ticks
-- before the states turn the outfall off. It is gone a little after that.
local GRACE, LEAST_THINNING, AFTERGLOW = 10, 10, 5

-- A dozen batches says more than one, but don't wait for them forever.
local ENOUGH_BATCHES, ENOUGH_TICKS = 12, 60
-- Counting whole batches is never exact, so ignore differences up to this share of the flow.
local FLOW_TOLERANCE = 0.12

local PARTS = {
  jet = { render_layer = "object" },
  glow = { render_layer = "object", light_mode = "glow" },
  foam = { render_layer = "ground-patch-higher2" },
}

---@class FallingRecord
---@field entity LuaEntity
---@field fluid string
---@field direction defines.direction
---@field batches uint32 how many were finished when the running measurement began
---@field tick uint32 when the running measurement began
---@field seen uint32 the last count
---@field seen_tick uint32 when the count last changed
---@field flow number pumped fluid, where 1 is the full flow of an outfall
---@field strength number how strongly the fluid is drawn, in steps of a tenth
---@field parts? table<string, LuaRenderObject> the drawings, while there are any

-- storage.falling[unit_number] = record

---@param record FallingRecord
local function hide(record)
  for _, part in pairs(record.parts or {}) do
    if part.valid then
      part.destroy()
    end
  end
  record.parts, record.strength = nil, 0
end

--- Starts watching an outfall, or starts over after it was turned or got another fluid.
---@param entity LuaEntity
function falling.watch(entity)
  local recipe, old = entity.get_recipe(), storage.falling[entity.unit_number]
  local fluid = recipe and recipe.ingredients[1].name
  if old and old.fluid == fluid and old.direction == entity.direction then
    return
  end
  if old then
    hide(old)
  end
  local batches = entity.products_finished
  storage.falling[entity.unit_number] = fluid
      and {
        entity = entity,
        fluid = fluid,
        direction = entity.direction,
        batches = batches,
        tick = game.tick,
        seen = batches,
        seen_tick = game.tick - PATIENCE,
        flow = 0,
        strength = 0,
      }
    or nil
end

--- Draws everything anew, as the mod's animations may have changed.
function falling.reset()
  rendering.clear(script.mod_name)
  storage.falling = {}
end

---@param record FallingRecord
---@param tick uint32
local function measure(record, tick)
  local count = record.entity.products_finished
  if count ~= record.seen then
    if tick - record.seen_tick >= PATIENCE then
      -- Just switched on.
      record.batches, record.tick, record.flow = record.seen, tick - falling.INTERVAL, 0
    end
    record.seen, record.seen_tick = count, tick
  end

  local batches, ticks = count - record.batches, tick - record.tick
  local done = batches >= ENOUGH_BATCHES or ticks >= ENOUGH_TICKS
  if done or (record.flow == 0 and batches > 0) then
    local flow = batches * constants.batch_ticks / ticks
    if math.abs(flow - record.flow) > FLOW_TOLERANCE * record.flow then
      record.flow = flow
    end
  end

  if done then
    record.batches, record.tick = count, tick
  end
end

-- What a flow comes to between the least that is drawn and all of it.
local function share_of(flow)
  return LEAST + (1 - LEAST) * flow
end

--- How strongly to draw the fluid, in steps of a tenth. It thins out while nothing more comes, unless waits this long are
--- normal for the flow.
---@param flow number pumped fluid, where 1 is the full flow of an outfall
---@param idle number ticks since the last batch
---@return number
function falling.strength_of(flow, idle)
  if flow <= 0 then
    return 0
  end

  local wait = GRACE + 2 * constants.batch_ticks / math.max(flow, 0.01)
  local start, gone = math.min(wait, PATIENCE - LEAST_THINNING), PATIENCE + AFTERGLOW
  local left = math.max(0, math.min(1, (gone - idle) / (gone - start)))
  return math.floor(share_of(math.min(flow, 1)) * left * 10 + 0.5) / 10
end

-- Creates the drawings, still hidden, unless they are there.
---@param record FallingRecord
local function ensure_parts(record)
  if record.parts and not record.parts.jet.valid then
    hide(record)
  end
  if record.parts then
    return
  end

  record.parts = {}
  for name, how in pairs(PARTS) do
    local animation = constants.falling(name, record.fluid, record.direction)
    if helpers.is_valid_animation_path(animation) then
      record.parts[name] = rendering.draw_animation({
        animation = animation,
        target = record.entity,
        surface = record.entity.surface,
        animation_speed = SPEED,
        render_layer = how.render_layer,
        light_mode = how.light_mode,
        visible = false,
      })
    end
  end
end

---@param record FallingRecord
---@param strength number
local function ease_to(record, strength)
  if strength == record.strength then
    return
  end

  record.strength = math.min(strength, record.strength + EASE_IN)
  for _, part in pairs(record.parts or {}) do
    part.color = { record.strength, record.strength, record.strength, record.strength }
    part.visible = true
  end
end

---@param record FallingRecord
local function set_speed(record)
  local speed = SPEED * share_of(record.flow)
  for _, part in pairs(record.parts or {}) do
    if math.abs(part.animation_speed - speed) > SPEED_TOLERANCE * speed then
      part.animation_speed = speed
    end
  end
end

---@param record FallingRecord
---@param tick uint32
local function draw(record, tick)
  local strength = falling.strength_of(record.flow, tick - record.seen_tick)
  if strength == 0 then
    if record.parts then
      hide(record)
    end
    return
  end

  ensure_parts(record)
  ease_to(record, strength)
  set_speed(record)
end

--- Has to run every falling.INTERVAL ticks.
---@param event NthTickEventData
function falling.update(event)
  for unit_number, record in pairs(storage.falling) do
    if record.entity.valid then
      measure(record, event.tick)
      draw(record, event.tick)
    else
      storage.falling[unit_number] = nil
    end
  end
end

return falling
