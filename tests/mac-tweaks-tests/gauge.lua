-- Tests of the level gauge. What it shows is read back from the objects it draws.

local bands = require("__mac-level-gauge__.scripts.bands")
local handlers = require("__mac-level-gauge__.scripts.gauge").events
local colors = require("__mac-level-gauge__.scripts.colors")
local settings = require("__mac-level-gauge__.scripts.settings")

local GAUGE = "mac-level-gauge"
local RED, GREEN =
  defines.wire_connector_id.circuit_red, defines.wire_connector_id.circuit_green
local IRON = { type = "item", name = "iron-plate" }

return function(env)
  local check, equal, at, surface, player =
    env.check, env.equal, env.at, env.surface, env.player
  local next_site = 0
  -- Without a body, the game ignores what is done in the player's name.
  player.set_controller({ type = defines.controllers.god })
  player.create_character()
  -- Gauges on nobody's screen are left alone, so look at the field where the tests put them.
  local FIELD, FAR_AWAY = { 380, 20 }, { -230, -230 }
  -- In view of the field, but off its power network.
  local ALONE = { 472, 0 }
  local home = player.position
  player.teleport(FIELD, surface)
  player.zoom = 0.3

  -- Enough time for the slider to settle after a change.
  local SETTLED = 260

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

  local function shown(entity)
    local result = { lights = 0, tags = 0, objects = 0, white_rows = 0, tag_levels = {} }
    -- Sprites with a number at the end are drawn that many steps further up.
    local function level_of(object, name)
      local offset, copy = object.target.offset, tonumber(name:match("%-(%d+)$")) or 0
      local along = name:find("-east-", 1, true) and (offset.x or offset[1])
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
          result.facing = name:find("-east-", 1, true) and "east" or "north"
          if object.visible then
            result.lights = result.lights + tonumber(lights)
            result.arrows = name:find("-arrow", 1, true) ~= nil
            -- The rows start one after the other, from the bottom or from the top.
            result.arrow_offsets = result.arrow_offsets or {}
            table.insert(result.arrow_offsets, object.animation_offset)
            local c = object.color --[[@as GaugeColor]]
            if math.min(c.r, c.g, c.b) > 0.69 then
              result.white_rows = result.white_rows + 1
            end
            result.color = c.r > 0.5 and c.g > 0.5 and "yellow"
              or c.r > c.g and c.r > c.b and "red"
              or c.g > c.b and "green"
              or "blue"
          end
        elseif name:find("-slider", 1, true) then
          result.slider = level_of(object, name)
        elseif name:find("-tag", 1, true) then
          result.tags = result.tags + 1
          result.tag_levels[result.tags] = math.floor(level_of(object, name) * 100 + 0.5)
        elseif object.only_in_alt_mode then
          result.icon = name
        elseif name:find("-lamp", 1, true) or name:find("-alarm", 1, true) then
          result.lamp = object.visible
              and (name:find("-alarm", 1, true) and "alarm" or "lamp")
            or "off"
        end
      end
    end
    return result
  end

  local function status(entity)
    local label = entity.custom_status and entity.custom_status.label
    return label and (label[2] and label[2][1] .. " " .. label[3] or label[1])
  end

  -- A new gauge ------------------------------------------------------------------------------------------------------
  local new = gauge_at({ 290.5, 0 })
  local control = new.get_or_create_control_behavior()
  equal(control.enabled, false, "a new gauge sends nothing")
  equal(control.sections_count, 5, "a new gauge gets its settings")
  at(15, function()
    equal(status(new), "mac-gauge.no-signal", "a new gauge asks for a signal")
    equal(shown(new).lights, 0, "a new gauge is dark")
  end)

  -- Levels and thresholds --------------------------------------------------------------------------------------------
  local cases = {
    { 0, 0, 1000, 0, nil, "alarm", "mac-gauge.level-empty 0" },
    { 230, 0, 1000, 23, "red", "alarm", "mac-gauge.level-low 23" },
    { 299, 0, 1000, 29, "red", "alarm", "mac-gauge.level-low 29" },
    { 300, 0, 1000, 30, "yellow", "lamp", "mac-gauge.level-half-full 30" },
    { 699, 0, 1000, 69, "yellow", "lamp", "mac-gauge.level-half-full 69" },
    { 700, 0, 1000, 70, "green", "lamp", "mac-gauge.level-high 70" },
    { 1000, 0, 1000, 100, "green", "lamp", "mac-gauge.level-full 100" },
    { 2500, 0, 1000, 100, "green", "lamp", "mac-gauge.level-full 250" },
    { -50, 0, 1000, 0, nil, "off", "mac-gauge.level-empty -5" },
    -- A station that shows how much it still needs.
    { -12000, -12000, 0, 0, nil, "alarm", "mac-gauge.level-empty 0" },
    { -6000, -12000, 0, 50, "yellow", "lamp", "mac-gauge.level-half-full 50" },
    -- Counting backwards.
    { 100, 1000, 0, 90, "green", "lamp", "mac-gauge.level-high 90" },
    -- The largest numbers a wire can carry.
    {
      2147483647,
      -2147483648,
      2147483647,
      100,
      "green",
      "lamp",
      "mac-gauge.level-full 100",
    },
    { 1, 0, 3, 33, "yellow", "lamp", "mac-gauge.level-half-full 33" },
  }
  for _, case in pairs(cases) do
    local gauge = rig(case[1], case[2], case[3])
    local name = ("%d between %d and %d"):format(case[1], case[2], case[3])
    at(SETTLED, function()
      local now = shown(gauge)
      equal(now.lights, case[4], name .. ": lights")
      equal(now.color, case[5], name .. ": color")
      equal(now.lamp, case[6], name .. ": lamp")
      equal(now.tags, 3, name .. ": threshold tags")
      equal(status(gauge), case[7], name .. ": status")
      local level = math.max(0, math.min(1, (case[1] - case[2]) / (case[3] - case[2])))
      check(math.abs(now.slider - level) < 0.005, name .. ": slider at " .. now.slider)
    end)
  end

  -- A scale without a length ------------------------------------------------------------------------------------------
  for _, ends in pairs({ { 0, 0 }, { 50, 50 } }) do
    local connected = rig(500, ends[1], ends[2])
    local unconnected, its_source = rig(500, ends[1], ends[2])
    its_source.destroy()
    unconnected.get_wire_connector(RED, true).disconnect_all()
    at(SETTLED, function()
      equal(
        status(connected),
        "mac-gauge.no-scale",
        "connected, but both ends at " .. ends[1]
      )
      equal(
        status(unconnected),
        "mac-gauge.no-wire",
        "not connected, and both ends at " .. ends[1]
      )
    end)
  end

  -- Nothing to read ---------------------------------------------------------------------------------------------------
  local loose, loose_source = rig(0, -500, 0)
  local both = rig(200)
  local more = source({ both.position.x + 5, both.position.y }, 300)
  connect(both, more, GREEN)
  at(SETTLED, function()
    equal(
      status(loose),
      "mac-gauge.level-full 100",
      "a connected wire without the signal counts as 0"
    )
    equal(
      status(both),
      "mac-gauge.level-half-full 50",
      "red and green wires are added together"
    )
    loose_source.destroy()
    loose.get_wire_connector(RED, true).disconnect_all()
  end)
  at(2 * SETTLED, function()
    equal(status(loose), "mac-gauge.no-wire", "says that it isn't connected")
    equal(shown(loose).lights, 0, "dark without a wire")
    equal(shown(loose).lamp, "off", "lamp off without a wire")
    equal(
      status(both),
      "mac-gauge.level-half-full 50",
      "the other gauge still shows its level"
    )
  end)

  -- Changes: up, down and back ----------------------------------------------------------------------------------------
  local changing, changing_source = rig(100)
  at(SETTLED, function()
    fill(changing_source, 1, 1, IRON, 1000)
  end)
  at(SETTLED + 14, function()
    check(shown(changing).slider < 0.95, "the slider takes its time")
    equal(shown(changing).lamp, "lamp", "the lamp changes at once")
  end)
  -- Rows that come on sparkle for a moment, but never this many at once.
  local most_white = 0
  for tick = SETTLED + 1, 2 * SETTLED - 1, 2 do
    at(tick, function()
      most_white = math.max(most_white, shown(changing).white_rows)
    end)
  end
  at(2 * SETTLED, function()
    check(most_white >= 5, "a flash runs up when it is full, over " .. most_white)
    equal(shown(changing).white_rows, 0, "the flash is over")
    equal(shown(changing).lights, 100, "lights after rising")
    equal(shown(changing).color, "green", "color after rising")
    check(math.abs(shown(changing).slider - 1) < 0.005, "slider after rising")
    fill(changing_source, 1, 1, IRON, 400)
  end)
  at(3 * SETTLED, function()
    equal(shown(changing).lights, 40, "lights after falling")
    equal(shown(changing).color, "yellow", "color after falling")
    check(math.abs(shown(changing).slider - 0.4) < 0.005, "slider after falling")
    fill(changing_source, 1, 1, IRON, 405)
  end)
  at(3 * SETTLED + 12, function()
    check(
      math.abs(shown(changing).slider - 0.405) < 0.001,
      "a small step is shown at once"
    )
    fill(changing_source, 1, 1, IRON, 411)
  end)
  at(3 * SETTLED + 24, function()
    equal(shown(changing).lights, 41, "a small step switches a light on")
  end)

  -- The status dot has the color the user chose, as far as the game has one ----------------------------------------------
  local dots = {
    ["signal-red"] = "red",
    ["signal-yellow"] = "yellow",
    ["signal-green"] = "green",
    ["signal-cyan"] = "green",
    ["signal-pink"] = "red",
  }
  for name, dot in pairs(dots) do
    local gauge = rig(500)
    fill(gauge, 4, 1, { type = "virtual", name = name }, 30)
    reload(gauge)
    at(SETTLED, function()
      equal(
        gauge.custom_status.diode,
        defines.entity_status_diode[dot],
        "status dot for " .. name
      )
    end)
  end

  -- Out of sight, out of mind ------------------------------------------------------------------------------------------
  local unseen, unseen_source = rig(100, 0, 1000, nil, FAR_AWAY)
  power_at(FAR_AWAY[1] - 2, FAR_AWAY[2] - 6)
  local before
  at(SETTLED, function()
    before = shown(unseen)
    fill(unseen_source, 1, 1, IRON, 1000)
  end)
  at(4 * SETTLED, function()
    local now = shown(unseen)
    check(
      now.lights == before.lights
        and now.slider == before.slider
        and now.lamp == before.lamp,
      "a gauge that nobody sees is left alone"
    )
    fill(changing_source, 1, 1, IRON, 900)
    player.teleport(FAR_AWAY)
  end)
  at(4 * SETTLED + 11, function()
    local now = shown(unseen)
    equal(now.lights, 100, "shows the right level as soon as somebody looks")
    equal(now.color, "green", "right color as soon as somebody looks")
    equal(now.lamp, "lamp", "right lamp as soon as somebody looks")
    check(math.abs(now.slider - 1) < 0.001, "right slider as soon as somebody looks")
    equal(
      status(unseen),
      "mac-gauge.level-full 100",
      "right status as soon as somebody looks"
    )
    check(shown(changing).lights < 60, "the gauges that went out of sight stop")
    -- The remote view counts as looking.
    player.set_controller({
      type = defines.controllers.remote,
      position = FIELD,
      surface = surface,
    })
    player.zoom = 0.3
  end)
  at(4 * SETTLED + 22, function()
    equal(shown(changing).lights, 90, "catches up when seen in the remote view")
    changing.teleport({ FAR_AWAY[1] + 10, FAR_AWAY[2] })
    script.raise_script_teleported({
      entity = changing,
      old_position = { 0, 0 },
      old_surface_index = surface.index,
    })
  end)
  -- Which gauges are in view is worked out every 10 ticks, so up to then it still counts as seen.
  at(4 * SETTLED + 33, function()
    fill(changing_source, 1, 1, IRON, 200)
  end)
  at(4 * SETTLED + 44, function()
    equal(shown(changing).lights, 90, "a gauge that was moved out of sight is left alone")
  end)
  at(4 * SETTLED + 45, function()
    local lamps, count = {}, 0
    local gauges = surface.find_entities_filtered({ name = GAUGE })
    for _, lamp in
      pairs(surface.find_entities_filtered({
        name = { GAUGE .. "-power-upright", GAUGE .. "-power-lying" },
      }))
    do
      lamps[lamp.position.x .. " " .. lamp.position.y] = lamp.name
      count = count + 1
    end
    equal(count, #gauges, "one hidden lamp for every gauge")
    for _, gauge in pairs(gauges) do
      local lying = gauge.direction == defines.direction.east
        or gauge.direction == defines.direction.west
      equal(
        lamps[gauge.position.x .. " " .. gauge.position.y],
        GAUGE .. (lying and "-power-lying" or "-power-upright"),
        "the lamp is under its gauge"
      )
    end
    player.exit_remote_view()
    player.teleport(home)
  end)

  -- Arrows run through the lights only while the level keeps changing.
  local filling, filling_source = rig(400)
  for step = 1, 40 do
    at(SETTLED + step * 5, function()
      fill(filling_source, 1, 1, IRON, 400 + step * 5)
    end)
  end
  at(SETTLED - 5, function()
    equal(shown(filling).arrows, false, "steady lights at a steady level")
  end)
  at(SETTLED + 190, function()
    local now = shown(filling)
    equal(now.arrows, true, "arrows while the level rises")
    check(now.arrow_offsets[1] > now.arrow_offsets[2], "arrows that run upwards")
  end)
  at(2 * SETTLED + 200, function()
    equal(shown(filling).arrows, false, "steady lights again afterwards")
    equal(shown(filling).lights, 60, "all lights are back after the arrows")
  end)

  local draining, draining_source = rig(600)
  for step = 1, 40 do
    at(SETTLED + step * 5, function()
      fill(draining_source, 1, 1, IRON, 600 - step * 5)
    end)
  end
  at(SETTLED + 190, function()
    local now = shown(draining)
    equal(now.arrows, true, "arrows while the level falls")
    check(now.arrow_offsets[1] < now.arrow_offsets[2], "arrows that run downwards")
  end)

  -- Power --------------------------------------------------------------------------------------------------------------
  local powered = rig(800, 0, 1000, nil, ALONE)
  at(SETTLED, function()
    equal(shown(powered).lights, 0, "dark without power")
    equal(shown(powered).lamp, "off", "lamp off without power")
    equal(status(powered), "entity-status.no-power", "says that it has no power")
    power_at(ALONE[1], ALONE[2] + 6)
  end)
  at(2 * SETTLED, function()
    equal(shown(powered).lights, 80, "comes on with power")
    equal(status(powered), "mac-gauge.level-high 80", "status with power")
    for _, pole in
      pairs(surface.find_entities_filtered({
        name = "substation",
        position = { ALONE[1] + 4, ALONE[2] + 6 },
        radius = 2,
      }))
    do
      pole.destroy()
    end
  end)
  at(2 * SETTLED + 20, function()
    equal(shown(powered).lights, 0, "goes dark when the power fails")
    equal(shown(powered).lamp, "off", "lamp goes off when the power fails")
    check(math.abs(shown(powered).slider - 0.8) < 0.005, "the slider stays where it was")
  end)

  -- Settings never reach the wires -----------------------------------------------------------------------------------
  local quiet, quiet_source = rig(500)
  at(20, function()
    quiet.get_or_create_control_behavior().enabled = true
  end)
  at(SETTLED, function()
    equal(
      quiet.get_or_create_control_behavior().enabled,
      false,
      "switches itself off again"
    )
    equal(
      quiet_source.get_signal(IRON, RED),
      500,
      "the wire only carries the source's signal"
    )
    equal(
      quiet_source.get_signal({ type = "virtual", name = "signal-yellow" }, RED),
      0,
      "colors stay off the wire"
    )
  end)

  -- Turning, cloning, mining --------------------------------------------------------------------------------------------
  local turned = rig(200)
  turned.rotate({ by_player = player })
  local lying = rig(500, 0, 1000, defines.direction.west)
  local cloned = rig(500).clone({ position = { 290.5, 20 } })
  surface.clone_area({
    source_area = { { 289, 18 }, { 292, 22 } },
    destination_area = { { 289, 28 }, { 292, 32 } },
    clear_destination_entities = false,
  })
  local mined = rig(500)
  at(SETTLED, function()
    equal(turned.direction, defines.direction.south, "turns around in place")
    equal(shown(turned).facing, "north", "still reads upwards after turning")
    check(math.abs(shown(turned).slider - 0.2) < 0.005, "slider after turning")
    equal(shown(lying).facing, "east", "lies on its side")
    equal(shown(lying).lights, 50, "lights of a lying gauge")
    for _, gauge in pairs({ lying, turned }) do
      local now = shown(gauge)
      equal(
        table.concat(now.tag_levels, " "),
        "0 30 70",
        now.facing .. ": the tags are where the levels start"
      )
      equal(now.icon, "item/iron-plate", now.facing .. ": shows the signal in alt mode")
    end
    check(math.abs(shown(lying).slider - 0.5) < 0.005, "slider of a lying gauge")
    equal(status(cloned), "mac-gauge.no-wire", "a clone keeps the settings")
    equal(shown(cloned).tags, 3, "a clone draws itself")
    local drawn = #rendering.get_all_objects(GAUGE)
    local own = shown(mined).objects
    mined.destroy({ raise_destroy = false })
    equal(
      #rendering.get_all_objects(GAUGE),
      drawn - own,
      "nothing is left of a mined gauge"
    )
  end)

  -- Blueprints ----------------------------------------------------------------------------------------------------------
  local inventory = game.create_inventory(1)
  local stack = inventory[1]
  local original = rig(500, -20, 80)
  local custom = 18 * 65536 + 52 * 256 + 86
  fill(original, 3, 1, { type = "virtual", name = "signal-cyan" }, 11)
  fill(original, 3, 2, { type = "virtual", name = "signal-info" }, custom)
  fill(original, 4, 1, { type = "virtual", name = "signal-info" }, 40)
  reload(original)
  stack.set_stack("blueprint")
  local corner = original.position
  stack.create_blueprint({
    surface = surface,
    force = "player",
    area = { { corner.x - 0.4, corner.y - 1.9 }, { corner.x + 0.4, corner.y + 1.9 } },
  })
  equal(stack.get_blueprint_entity_count(), 1, "goes into a blueprint")
  local text = stack.export_stack()
  stack.set_stack("blueprint")
  stack.import_stack(text)
  local ghosts = stack.build_blueprint({
    surface = surface,
    force = "player",
    position = { 280.5, 40 },
    direction = defines.direction.east,
  })
  equal(#ghosts, 1, "builds a ghost")
  local _, revived = ghosts[1].revive({ raise_revive = true })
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
  equal(slots(revived), slots(original), "a blueprint keeps all settings")
  equal(
    slots(revived),
    "iron-plate=80 - iron-plate=-20 - signal-cyan=11 signal-info="
      .. custom
      .. " signal-info=40 - signal-green=70 -",
    "the slots hold what they should"
  )
  equal(
    revived.get_or_create_control_behavior().enabled,
    false,
    "still sends nothing after a blueprint"
  )
  at(5, function()
    equal(shown(revived).facing, "east", "a turned blueprint gives a lying gauge")
    equal(shown(revived).tags, 2, "a threshold without a color is left out")
  end)

  -- Copy and paste ----------------------------------------------------------------------------------------------------
  local target = gauge_at({ 285.5, 40 })
  target.copy_settings(original, player)
  local plain = source({ 285.5, 45.5 }, 77)
  plain.copy_settings(original, player)
  local kept = gauge_at({ 288.5, 40 })
  kept.copy_settings(plain, player)
  local ghost_combinator = surface.create_entity({
    name = "entity-ghost",
    ghost_name = "constant-combinator",
    position = { 285.5, 47.5 },
    force = "player",
  })
  fill(ghost_combinator, 1, 1, IRON, 88)
  ghost_combinator.copy_settings(original, player)
  local covered = gauge_at({ 276.5, 40 })
  stack.build_blueprint({
    surface = surface,
    force = "player",
    position = { 276.5, 40 },
    by_player = player,
    build_mode = defines.build_mode.forced,
  })
  at(5, function()
    equal(slots(target), slots(original), "settings can be pasted from gauge to gauge")
    equal(
      slots(ghost_combinator),
      "iron-plate=88 -",
      "a ghost combinator keeps its signals"
    )
    equal(slots(covered), slots(original), "takes over a blueprint pasted on top of it")
    equal(shown(covered).tags, 2, "shows the settings of that blueprint")
    equal(shown(target).tags, 2, "shows pasted settings")
    equal(
      plain.get_or_create_control_behavior().enabled,
      true,
      "a combinator stays on after pasting a gauge"
    )
    equal(
      plain.get_or_create_control_behavior().get_section(1).get_slot(1).min,
      77,
      "a combinator keeps its signals"
    )
    equal(
      plain.get_or_create_control_behavior().sections_count,
      1,
      "a combinator keeps its sections"
    )
    equal(
      kept.get_or_create_control_behavior().sections_count,
      5,
      "a gauge keeps its settings"
    )
    equal(
      kept.get_or_create_control_behavior().enabled,
      false,
      "a gauge stays quiet after pasting a combinator"
    )
  end)

  local undone = rig(500)
  at(140, function()
    undone.copy_settings(original, player)
  end)
  at(142, function()
    equal(shown(undone).tags, 2, "shows what was pasted")
    player.undo_redo_stack.undo()
  end)
  at(144, function()
    equal(shown(undone).tags, 3, "shows its own settings again when the paste is undone")
    player.undo_redo_stack.redo()
  end)
  at(146, function()
    equal(shown(undone).tags, 2, "shows what was pasted when it is redone")
  end)

  -- The mod of the measured signal is removed ----------------------------------------------------------------------------
  local orphan = rig(500)
  fill(orphan, 4, 1, { type = "virtual", name = "signal-cyan" }, 42)
  for index = 1, 2 do
    orphan.get_or_create_control_behavior().get_section(index).clear_slot(1)
  end
  reload(orphan)
  equal(
    slots(orphan),
    "- - - - signal-red=0 - signal-cyan=42 - signal-green=70 -",
    "keeps its levels without a signal to measure"
  )

  -- Window ------------------------------------------------------------------------------------------------------------
  local function window_of(entity)
    player.opened = entity
    local frame = player.gui.screen.mac_gauge
    check(frame, "opens its own window")
    return frame and frame.body.panel
  end
  for index, direction in pairs({ defines.direction.north, defines.direction.east }) do
    local opened = rig(250, 0, 12000, direction)
    at(20 + index * 30, function()
      local panel = window_of(opened)
      local content = panel.scroll.content
      equal(
        content.reading.measured.elem_value and content.reading.measured.elem_value.name,
        "iron-plate",
        "window: signal"
      )
      equal(content.reading.ends.full.text, "12000", "window: full")
      equal(content.levels.slider2.slider_value, 30, "window: start of a level")
      equal(
        content.levels.amount2.caption[2],
        "3,600",
        "window: start of a level as an amount"
      )
      equal(
        content.levels.name2.caption[1],
        "mac-gauge.level-half-full",
        "window: name of a level"
      )
      equal(content.levels.swatch3.color.style.color.g, 1, "window: color")
      equal(
        content.chooser.visible,
        false,
        "window: the colors to choose from open on a click"
      )
      equal(panel.header.lines.detail.caption[3], "250", "window: measured amount")
      equal(
        panel.header.lines.status.caption[1],
        "mac-gauge.level-now",
        "window: level at the moment"
      )
      equal(player.opened, player.gui.screen.mac_gauge, "the window can be closed with E")
    end)
    at(40 + index * 30, function()
      if index == 1 then
        player.opened = nil
        equal(player.gui.screen.mac_gauge, nil, "closes on E")
      else
        opened.destroy()
      end
    end)
  end
  at(115, function()
    equal(player.gui.screen.mac_gauge, nil, "closes when the gauge is gone")
    local ghost = surface.create_entity({
      name = "entity-ghost",
      ghost_name = GAUGE,
      position = { 280.5, 50 },
      force = "player",
    })
    local panel = window_of(ghost)
    equal(
      panel.header.lines.status.caption[1],
      "mac-gauge.ghost",
      "a ghost can be set up too"
    )
    equal(
      panel.header.lines.detail.caption[1],
      "mac-gauge.fix-ghost",
      "window: says when a ghost's settings apply"
    )
    ghost.destroy()
    equal(
      window_of(new).header.lines.detail.caption[1],
      "mac-gauge.fix-signal",
      "window: says what is missing"
    )
    player.opened = nil
  end)

  -- The game closes a window without an event when its player dies or becomes a spectator.
  at(4 * SETTLED + 60, function()
    window_of(new)
    player.set_controller({ type = defines.controllers.spectator })
    equal(player.opened, nil, "a spectator has no window open")
  end)
  at(4 * SETTLED + 75, function()
    equal(player.gui.screen.mac_gauge, nil, "the window closes when the player dies")
    player.set_controller({ type = defines.controllers.god })
    player.create_character()
  end)

  local unsorted = rig(500)
  fill(unsorted, 3, 1, { type = "virtual", name = "signal-red" }, 90)
  at(120, function()
    window_of(unsorted)
    equal(
      slots(unsorted),
      "iron-plate=1000 - iron-plate=0 - signal-yellow=30 - signal-green=70 - signal-red=90 -",
      "the window puts the levels in order"
    )
    player.opened = nil
  end)

  -- Levels in the window ----------------------------------------------------------------------------------------------
  -- Mods can't send clicks to each other, so this calls the mod's own handlers, with the storage of the tests here. A
  -- ghost is all they need for that. A gauge would get a second lamp.
  local edited = surface.create_entity({
    name = "entity-ghost",
    ghost_name = GAUGE,
    position = { 276.5, 50 },
    force = "player",
  })
  settings.write(edited, settings.defaults())
  local function config_of(entity)
    return settings.read(entity) --[[@as GaugeConfig]]
  end
  at(125, function()
    local panel = window_of(edited)
    local content = panel.scroll.content
    storage.viewers = { [player.index] = edited }
    local function send(name, element, value)
      if name == "text" then
        element.text = value
      elseif name == "slide" then
        element.slider_value = value
      elseif name == "pick" then
        element.elem_value = value
      end
      local events = {
        click = defines.events.on_gui_click,
        text = defines.events.on_gui_text_changed,
        slide = defines.events.on_gui_value_changed,
        enter = defines.events.on_gui_confirmed,
        pick = defines.events.on_gui_elem_changed,
      }
      handlers[events[name]]({
        name = events[name],
        element = element,
        player_index = player.index,
      })
    end
    local function levels()
      local list = {}
      for index, band in ipairs(config_of(edited).bands) do
        local name = band.custom and "custom" or tostring(band.signal.name)
        list[index] = band.from .. " " .. name:gsub("signal%-", "")
      end
      return table.concat(list, ", ")
    end
    local rows = content.levels
    equal(levels(), "0 red, 30 yellow, 70 green", "three levels to start with")

    send("click", content.add_level)
    equal(
      levels(),
      "0 red, 30 yellow, 50 custom, 70 green",
      "a new level goes where there is the most room"
    )
    equal(content.chooser.visible, true, "the colors of a new level are open")
    equal(content.chooser.tags.band, 3, "the new level is the chosen one")
    equal(
      content.chooser.palette.preset4.style.name,
      "mac_gauge_small_swatch_chosen",
      "lime comes between yellow and green"
    )
    send("click", rows.insert1)
    equal(
      levels(),
      "0 red, 15 custom, 30 yellow, 50 custom, 70 green",
      "a level can go in between two others"
    )
    equal(
      content.chooser.palette.preset2.style.name,
      "mac_gauge_small_swatch_chosen",
      "orange comes between red and yellow"
    )
    send("click", rows.insert5)
    equal(
      levels(),
      "0 red, 15 custom, 30 yellow, 50 custom, 70 green, 85 cyan",
      "a level can go on top"
    )
    send("click", rows.remove2)
    send("click", rows.remove3)
    equal(levels(), "0 red, 30 yellow, 70 green, 85 cyan", "levels can be removed")
    equal(content.chooser.tags.band, 4, "the chosen level stays chosen when others go")
    send("click", rows.move4.down)
    equal(
      levels(),
      "0 red, 30 yellow, 70 cyan, 85 green",
      "moving a level swaps the colors"
    )
    equal(content.chooser.tags.band, 3, "the chosen level stays chosen when it moves")
    send("click", rows.move3.up)
    send("click", rows.remove4)
    equal(content.chooser.visible, false, "removing the chosen level closes its colors")

    for _ = 1, 9 do
      send("click", content.add_level)
    end
    local config = config_of(edited)
    equal(#config.bands, 10, "up to ten levels")
    equal(content.add_level.enabled, false, "no more than ten levels")
    equal(rows.insert1.enabled, false, "no more than ten levels in between")
    for index, band in ipairs(config.bands) do
      for other = index + 1, 10 do
        check(
          not colors.same(
            band.color --[[@as GaugeColor]],
            config.bands[other].color --[[@as GaugeColor]]
          ),
          "new levels get colors of their own: " .. index .. " and " .. other
        )
      end
    end
    equal(
      edited.get_or_create_control_behavior().sections_count,
      12,
      "one section for every level"
    )
    for _ = 1, 9 do
      send("click", rows.remove1)
    end
    equal(#config_of(edited).bands, 1, "down to one level")
    equal(rows.remove1.enabled, false, "the last level stays")
    send("click", rows.remove1)
    equal(#config_of(edited).bands, 1, "the last level can't be removed")
    equal(
      edited.get_or_create_control_behavior().sections_count,
      3,
      "removed levels leave nothing behind"
    )

    -- Numbers
    settings.write(edited, settings.defaults())
    handlers[defines.events.on_blueprint_settings_pasted]({ entity = edited })
    send("slide", rows.slider2, 90)
    equal(levels(), "0 red, 69 yellow, 70 green", "a slider stops at the level above")
    send("slide", rows.slider3, 5)
    equal(levels(), "0 red, 69 yellow, 70 green", "a slider stops at the level below")
    send("slide", rows.slider2, 40)
    send("text", rows.from2, "8")
    send("text", rows.from2, "80")
    equal(rows.from2.text, "80", "a field is left alone while somebody types in it")
    equal(levels(), "0 red, 80 yellow, 70 green", "typed numbers count at once")
    equal(
      bands.at(config_of(edited), 0.9),
      2,
      "the highest level wins, whatever order they are in"
    )
    send("enter", rows.from2)
    equal(levels(), "0 red, 70 green, 80 yellow", "the rows are put in order after that")
    equal(rows.from2.text .. " " .. rows.from3.text, "70 80", "and show that")
    local ends = content.reading.ends
    for formula, amount in pairs({
      ["12k"] = 12000,
      ["12*480"] = 5760,
      ["(1+2)*1.5K"] = 4500,
      ["-3"] = -3,
      ["2M"] = 2000000,
      ["10G"] = 2147483647,
    }) do
      send("text", ends.full, formula)
      equal(config_of(edited).full, amount, "formula " .. formula)
      equal(ends.full.text, formula, "a formula stays while it is typed: " .. formula)
      equal(
        ends.full_result.caption ~= "",
        formula ~= tostring(amount),
        "a formula shows its result: " .. formula
      )
      send("enter", ends.full)
      equal(
        ends.full.text,
        tostring(amount),
        "a formula turns into its result: " .. formula
      )
    end
    send("text", ends.full, "750")
    for _, invalid in pairs({ "", " ", "12*", "abc", "1/0", "0/0", "1e999" }) do
      send("text", ends.full, invalid)
      equal(
        config_of(edited).full,
        750,
        "no number, so nothing changes: '" .. invalid .. "'"
      )
      equal(
        ends.full.style.name,
        "invalid_value_textfield",
        "no number, so the field is red: '" .. invalid .. "'"
      )
    end
    send("enter", ends.full)
    equal(ends.full.text, "750", "goes back to the last number")
    equal(ends.full.style.name, "textbox", "and isn't red any more")
    send("text", rows.from1, "100/8")
    send("enter", rows.from1)
    equal(rows.from1.text, "13", "percentages take formulas and are rounded")
    send("text", rows.from1, "150")
    send("enter", rows.from3)
    equal(config_of(edited).bands[3].from, 100, "no more than 100%")

    local measured, same = content.reading.measured, content.chooser.same.signal
    send("pick", measured, { type = "item", name = "copper-plate" })
    equal(config_of(edited).signal.name, "copper-plate", "measures another signal")
    send("pick", measured, { type = "virtual", name = "signal-everything" })
    equal(config_of(edited).signal.name, "copper-plate", "can't measure everything")
    equal(measured.elem_value.name, "copper-plate", "and the button shows that")
    if not content.chooser.visible then
      send("click", rows.swatch1)
    end
    local chosen = content.chooser.tags.band
    send("pick", same, { type = "fluid", name = "water" })
    equal(config_of(edited).bands[chosen].signal.name, "water", "the color of a fluid")
    send("pick", same, { type = "item", name = "iron-plate" })
    equal(config_of(edited).bands[chosen].signal.name, "water", "an item has no color")

    local chooser = content.chooser
    send("click", chooser.palette.preset6)
    equal(
      config_of(edited).bands[chosen].signal.name,
      "signal-cyan",
      "a ready-made color"
    )
    equal(
      chooser.palette.preset6.style.name,
      "mac_gauge_small_swatch_chosen",
      "the ready-made color is marked"
    )
    send("slide", chooser.rows.slider_r, 51)
    send("text", chooser.rows.field_g, "102")
    local mix = config_of(edited).bands[chosen].custom --[[@as GaugeColor]]
    equal(serpent.line({ mix.r, mix.g, mix.b }), "{0.2, 0.4, 1}", "mixes a color")
    equal(chooser.rows.field_r.text, "51", "the field follows its slider")
    equal(chooser.rows.slider_g.slider_value, 102, "the slider follows its field")
    send("pick", same, { type = "fluid", name = "water" })
    equal(config_of(edited).bands[chosen].custom, nil, "a signal replaces a mix")
    player.opened = nil
    edited.destroy()
  end)

  -- Another player adds a level while the colors of one are open ------------------------------------------------------------
  local shared = surface.create_entity({
    name = "entity-ghost",
    ghost_name = GAUGE,
    position = { 276.5, 60 },
    force = "player",
  })
  at(148, function()
    settings.write(shared, settings.defaults())
    local content = window_of(shared).scroll.content
    storage.viewers = { [player.index] = shared }
    local function send(name, element)
      handlers[name]({ name = name, element = element, player_index = player.index })
    end
    local function somebody_adds_a_level()
      local config = config_of(shared)
      local blue = { type = "virtual", name = "signal-blue" }
      table.insert(config.bands, 2, { signal = blue, from = 5 + #config.bands })
      settings.write(shared, config)
      handlers[defines.events.on_blueprint_settings_pasted]({ entity = shared })
    end

    send(defines.events.on_gui_click, content.levels.swatch3)
    somebody_adds_a_level()
    equal(content.chooser.visible, false, "closes the colors, which level is it now?")
    content.reading.ends.full.text = "500"
    send(defines.events.on_gui_text_changed, content.reading.ends.full)
    equal(content.chooser.visible, false, "the colors stay closed until somebody asks")
    send(defines.events.on_gui_click, content.levels.swatch3)
    equal(content.chooser.visible, true, "one click opens them again")
    player.opened = nil
  end)
  -- Undoing a paste onto a ghost, with its window open.
  local ghost_field
  at(150, function()
    settings.write(shared, settings.defaults())
    shared.copy_settings(original, player)
  end)
  at(152, function()
    ghost_field = window_of(shared).scroll.content.reading.ends.full
    equal(ghost_field.text, "80", "a ghost's window shows a paste")
    player.undo_redo_stack.undo()
  end)
  at(154, function()
    equal(ghost_field.text, "1000", "and that it was undone")
    player.opened = nil
    shared.destroy()
  end)

  -- Names of levels -----------------------------------------------------------------------------------------------------
  for starts, names in pairs({
    ["0 30 70"] = "low half-full high",
    ["0 14 50"] = "nearly-empty fairly-low high",
    ["0 50 80"] = "low fairly-high nearly-full",
    ["0 25 50 75"] = "low fairly-low fairly-high high",
    ["0"] = "any",
    ["0 20 40 60 80"] = "very-low fairly-low half-full high nearly-full",
    ["0 30 50 70"] = "low fairly-low fairly-high high",
    ["0 40 40 100"] = "low never high full",
    ["0 10 20 30 40 50 60 70 80 90"] = "nearly-empty very-low low fairly-low under-half over-half fairly-high high very-high nearly-full",
  }) do
    local config, found = settings.defaults(), {}
    config.bands = {}
    for from in starts:gmatch("%d+") do
      config.bands[#config.bands + 1] = {
        from = tonumber(from) --[[@as integer]],
      }
    end
    for index in ipairs(config.bands) do
      found[index] = bands.name(config, index)
    end
    equal(table.concat(found, " "), names, "names of levels from " .. starts)
  end

  -- Wreck ---------------------------------------------------------------------------------------------------------------
  for index, facing in ipairs({ "north", "east" }) do
    local area = { { 290 + index * 10, 45 }, { 299 + index * 10, 55 } }
    local position = { 295 + index * 10, 50 }
    surface
      .create_entity({
        name = GAUGE,
        position = position,
        direction = defines.direction[facing],
        force = "player",
      })
      .die()
    local wreck = surface.find_entities_filtered({
      type = "corpse",
      name = GAUGE .. "-remnants",
      area = area,
    })[1]
    equal(
      wreck and wreck.direction,
      defines.direction[facing],
      "a gauge facing " .. facing .. " leaves a wreck that faces the same way"
    )
  end

  -- Unlock --------------------------------------------------------------------------------------------------------------
  local recipes = player.force.recipes
  equal(
    recipes[GAUGE].enabled,
    recipes["display-panel"].enabled,
    "gauges are available exactly when display panels are"
  )
  local fresh = game.create_force("mac-gauge-fresh")
  equal(fresh.recipes[GAUGE].enabled, false, "gauge locked at the start")
  for name, technology in pairs(prototypes.technology) do
    for _, effect in pairs(technology.effects) do
      if effect.type == "unlock-recipe" and effect.recipe == "display-panel" then
        fresh.technologies[name].researched = true
      end
    end
  end
  equal(fresh.recipes[GAUGE].enabled, true, "gauge unlocked by research")
end
