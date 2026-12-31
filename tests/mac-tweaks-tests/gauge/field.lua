-- What the tests of the level gauge share: a powered field with the player in front of it, and gauges to put there. What
-- a gauge shows is read back from the objects it draws.

local settings = require("__mac-level-gauge__.scripts.settings")

local GAUGE = "mac-level-gauge"
local RED = defines.wire_connector_id.circuit_red
local IRON = { type = "item", name = "iron-plate" }
-- Enough time for the slider to settle after a change.
local SETTLED = 260
-- One number for red, green and blue.
local CUSTOM = 18 * 65536 + 52 * 256 + 86

return function(env)
  local check, surface, player = env.check, env.surface, env.player
  local next_site = 0
  -- Without a body, the game ignores what is done in the player's name.
  player.set_controller({ type = defines.controllers.god })
  player.create_character()
  -- Gauges on nobody's screen are left alone, so look at the field where the tests put them.
  player.teleport({ 380, 20 }, surface)
  player.zoom = 0.3

  local function power_at(x, y)
    surface.create_entity({
      name = "electric-energy-interface",
      position = { x, y },
      force = "player",
    })
    return surface.create_entity({
      name = "substation",
      position = { x + 4, y },
      force = "player",
    })
  end
  power_at(274, 5)
  for x = 278, 454, 16 do
    for y = 5, 53, 16 do
      if x > 278 or y > 5 then
        surface.create_entity({
          name = "substation",
          position = { x, y },
          force = "player",
        })
      end
    end
  end

  local function gauge_at(position, direction)
    return surface.create_entity({
      name = GAUGE,
      position = position,
      direction = direction or defines.direction.north,
      force = "player",
      raise_built = true,
    })
  end

  local function fill(entity, section, slot, signal, count)
    entity.get_or_create_control_behavior().get_section(section).set_slot(slot, {
      value = {
        type = signal.type,
        name = signal.name,
        quality = "normal",
        comparator = "=",
      },
      min = count,
    })
  end

  -- Makes the mod read the slots again.
  local function reload(entity)
    script.raise_script_revive({ entity = entity })
  end

  local function source(position, amount)
    local entity = surface.create_entity({
      name = "constant-combinator",
      position = position,
      force = "player",
    })
    if amount then
      fill(entity, 1, 1, IRON, amount)
    end
    return entity
  end

  local function connect(from, to, wire)
    from
      .get_wire_connector(wire or RED, true)
      .connect_to(to.get_wire_connector(wire or RED, true))
  end

  -- A gauge for iron plates with a combinator on its red wire that sends `amount`.
  local function rig(amount, empty, full, direction, where)
    local x, y = 300 + (next_site % 20) * 8, math.floor(next_site / 20) * 10
    if where then
      x, y = where[1], where[2]
    end
    next_site = next_site + 1
    local gauge = gauge_at({ x + 0.5, y }, direction)
    fill(gauge, 1, 1, IRON, full or 1000)
    fill(gauge, 2, 1, IRON, empty or 0)
    reload(gauge)
    local combinator = source({ x + 3.5, y + 2.5 }, amount)
    connect(gauge, combinator)
    return gauge, combinator
  end

  local function name_of_color(c)
    return c.r > 0.5 and c.g > 0.5 and "yellow"
      or c.r > c.g and c.r > c.b and "red"
      or c.g > c.b and "green"
      or "blue"
  end

  local function shown(entity)
    local result = { lights = 0, tags = 0, objects = 0, white_rows = 0, tag_levels = {} }
    -- Sprites with a number at the end are drawn that many steps further up.
    local function level_of(object, name)
      local offset, copy = object.target.offset, tonumber(name:match("%-(%d+)$")) or 0
      local is_lying = name:find("-east-", 1, true) or name:find("-west-", 1, true)
      local along = is_lying and (offset.x or offset[1])
        or copy * 0.32 + 0.01 - (offset.y or offset[2])
      return along / 2.5 + 0.5
    end
    for _, object in pairs(rendering.get_all_objects(GAUGE)) do
      if object.target and object.target.entity == entity then
        result.objects = result.objects + 1
        local name = object.type == "animation" and object.animation
          or object.type == "sprite" and object.sprite
          or ""
        local lights = name:match("%-glow(%d)") or name:match("%-arrow(%d)")
        if lights then
          result.is_lying = name:find("-east-", 1, true) ~= nil
          if object.visible then
            -- The part of the display that is lit: 0 is at the bottom or on the left, 1 at the top or on the right.
            local edge = level_of(object, name)
            result.lit_from = math.min(result.lit_from or 1, edge)
            result.lit_to = math.max(result.lit_to or 0, edge + 1 / 20)
            result.lights = result.lights + tonumber(lights)
            result.arrows = name:find("-arrow", 1, true) ~= nil
            -- The rows start one after the other, from the empty end or from the full one.
            result.arrow_offsets = result.arrow_offsets or {}
            table.insert(result.arrow_offsets, object.animation_offset)
            local c = object.color --[[@as GaugeColor]]
            if math.min(c.r, c.g, c.b) > 0.69 then
              result.white_rows = result.white_rows + 1
            end
            result.color = name_of_color(c)
          end
        elseif name:find("-slider", 1, true) then
          result.slider = level_of(object, name)
        elseif name:find("-tag", 1, true) then
          result.tags = result.tags + 1
          result.tag_levels[result.tags] = math.floor(level_of(object, name) * 100 + 0.5)
        elseif object.only_in_alt_mode then
          result.icon = name
        elseif object.type == "light" then
          local offset = object.target.offset
          result.light_at = { offset.x or offset[1], offset.y or offset[2] }
        elseif name:find("-lamp", 1, true) or name:find("-alarm", 1, true) then
          result.lamp = object.visible
              and (name:find("-alarm", 1, true) and "alarm" or "lamp")
            or "off"
          result.lamp_color = name_of_color(object.color)
          result.lamp_end = name:match("%-(%a+)%-lamp") or name:match("%-(%a+)%-alarm")
        end
      end
    end
    return result
  end

  local function status(entity)
    local label = entity.custom_status and entity.custom_status.label
    return label and (label[2] and label[2][1] .. " " .. label[3] or label[1])
  end

  local function slots(entity)
    local list = {}
    for _, section in pairs(entity.get_or_create_control_behavior().sections) do
      for index = 1, 2 do
        local slot = section.get_slot(index)
        list[#list + 1] = slot.value and slot.value.name .. "=" .. slot.min or "-"
      end
    end
    return table.concat(list, " ")
  end

  local function window_of(entity)
    player.opened = entity
    local frame = player.gui.screen.mac_gauge
    check(frame, "opens its own window")
    return frame and frame.body.panel
  end

  local function config_of(entity)
    return settings.read(entity) --[[@as GaugeConfig]]
  end

  -- A gauge with a color of its own in its settings, and a threshold without a color.
  local function custom()
    local gauge = rig(500, -20, 80)
    fill(gauge, 3, 1, { type = "virtual", name = "signal-cyan" }, 11)
    fill(gauge, 3, 2, { type = "virtual", name = "signal-info" }, CUSTOM)
    fill(gauge, 4, 1, { type = "virtual", name = "signal-info" }, 40)
    reload(gauge)
    return gauge
  end

  return {
    IRON = IRON,
    SETTLED = SETTLED,
    rig = rig,
    gauge_at = gauge_at,
    source = source,
    connect = connect,
    fill = fill,
    reload = reload,
    power_at = power_at,
    shown = shown,
    status = status,
    slots = slots,
    window_of = window_of,
    config_of = config_of,
    custom = custom,
  }
end
