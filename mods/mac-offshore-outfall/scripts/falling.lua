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
local PATIENCE = 54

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
  -- A dozen batches says more than one, but don't wait for them forever. Counting whole batches is never exact, so ignore
  -- small differences.
  local batches, ticks = count - record.batches, tick - record.tick
  local done = batches >= 12 or ticks >= 60
  if done or (record.flow == 0 and batches > 0) then
    local flow = batches * constants.batch_ticks / ticks
    if math.abs(flow - record.flow) > 0.12 * record.flow then
      record.flow = flow
    end
  end
  if done then
    record.batches, record.tick = count, tick
  end
end

---@param record FallingRecord
---@param tick uint32
local function draw(record, tick)
  local flow, idle = math.min(record.flow, 1), tick - record.seen_tick
  -- Thin out while nothing more comes, unless waits this long are normal for the flow.
  local normal =
    math.min(10 + 2 * constants.batch_ticks / math.max(record.flow, 0.01), PATIENCE - 10)
  ---@type number
  local left = math.max(0, math.min(1, (PATIENCE + 5 - idle) / (PATIENCE + 5 - normal)))
  local strength = flow > 0 and math.floor((0.4 + 0.6 * flow) * left * 10 + 0.5) / 10 or 0
  if strength == 0 then
    if record.parts then
      hide(record)
    end
    return
  end
  if record.parts and not record.parts.jet.valid then
    hide(record)
  end
  if not record.parts then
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
  if strength ~= record.strength then
    -- Ease in, one step at a time.
    record.strength = math.min(strength, record.strength + 0.2)
    for _, part in pairs(record.parts) do
      part.color = { record.strength, record.strength, record.strength, record.strength }
      part.visible = true
    end
  end
  local speed = SPEED * (0.4 + 0.6 * record.flow)
  for _, part in pairs(record.parts) do
    if math.abs(part.animation_speed - speed) > 0.1 * speed then
      -- Without this it would jump to where it had been, had it always run at the new speed.
      local frame = part.animation_frame
      part.animation_speed = speed
      part.animation_frame = frame
    end
  end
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
