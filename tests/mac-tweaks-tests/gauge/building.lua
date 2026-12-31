-- Tests of a gauge as a building: placed, powered, turned, copied, moved, mined and wrecked.

local make_field = require("__mac-tweaks-tests__.gauge.field")
local handlers = require("__mac-level-gauge__.scripts.gauge").events

local GAUGE = "mac-level-gauge"
local RED = defines.wire_connector_id.circuit_red

return function(env)
  local check, equal, at, surface, player =
    env.check, env.equal, env.at, env.surface, env.player
  local field = make_field(env)
  local IRON, SETTLED = field.IRON, field.SETTLED
  local rig, gauge_at, source, connect, power_at, shown, status =
    field.rig,
    field.gauge_at,
    field.source,
    field.connect,
    field.power_at,
    field.shown,
    field.status
  -- In view of the field, but off its power network.
  local ALONE = { 472, 0 }

  -- A new gauge ------------------------------------------------------------------------------------------------------
  local new = gauge_at({ 290.5, 0 })
  local control = new.get_or_create_control_behavior()
  equal(control.enabled, false, "a new gauge sends nothing")
  equal(control.sections_count, 5, "a new gauge gets its settings")
  -- The game crashes when it loads a save with lamps whose prototype was always_on and is gone.
  for _, name in pairs({ "upright", "lying" }) do
    local lamp = prototypes.entity[GAUGE .. "-power-" .. name]
    equal(lamp.always_on, false, "the save survives without the mod: " .. name)
  end
  local hidden = surface.find_entities_filtered({
    name = GAUGE .. "-power-upright",
    position = new.position,
  })[1]
  equal(hidden and hidden.always_on, true, "draws power by day too")
  at(15, function()
    equal(status(new), "mac-gauge.no-signal", "a new gauge asks for a signal")
    equal(shown(new).lights, 0, "a new gauge is dark")
  end)

  at(20, function()
    local from = player.position
    player.teleport({ 285.5, 5 })
    player.cursor_stack.set_stack({ name = GAUGE, count = 1 })
    player.build_from_cursor({
      position = { 285.5, 0 },
      direction = defines.direction.north,
    })
    player.clear_cursor()
    player.teleport(from)
    local built =
      surface.find_entities_filtered({ name = GAUGE, position = { 285.5, 0 } })[1]
    equal(
      built and built.get_or_create_control_behavior().sections_count,
      5,
      "a gauge that was built by hand gets its settings"
    )
  end)
  -- Real robots and platforms would take too much to set up.
  for _, event in pairs({ "on_robot_built_entity", "on_space_platform_built_entity" }) do
    check(handlers[defines.events[event]], "listens to " .. event)
  end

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
  local most = 0
  for tick = 21, 40 do
    at(tick, function()
      most = math.max(most, quiet_source.get_signal(IRON, RED))
    end)
  end
  at(41, function()
    equal(most, 500, "sends nothing, not even in the ticks after it is switched on")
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
    equal(shown(turned).lamp_end, "south", "its lamp turns with it")
    equal(shown(turned).is_lying, false, "stays upright when it turns around")
    check(math.abs(shown(turned).slider - 0.2) < 0.005, "slider after turning")
    equal(shown(lying).is_lying, true, "lies on its side")
    equal(shown(lying).lights, 50, "lights of a lying gauge")
    for _, gauge in pairs({ lying, turned }) do
      local now = shown(gauge)
      equal(
        table.concat(now.tag_levels, " "),
        "0 30 70",
        now.lamp_end .. ": the tags are where the levels start"
      )
      equal(now.icon, "item/iron-plate", now.lamp_end .. ": shows the signal in alt mode")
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

  -- Flipping ------------------------------------------------------------------------------------------------------------
  for name, case in pairs({
    ["upright, vertically"] = { from = "north", to = "south", horizontal = false },
    ["upright, horizontally"] = { from = "north", to = "north", horizontal = true },
    ["lying, horizontally"] = { from = "east", to = "west", horizontal = true },
    ["lying, vertically"] = { from = "east", to = "east", horizontal = false },
  }) do
    local flipped = rig(400, 0, 1000, defines.direction[case.from])
    at(SETTLED, function()
      equal(shown(flipped).lamp_end, case.from, name .. ": before the flip")
      flipped.flip({ horizontal = case.horizontal, by_player = player })
      local now = shown(flipped)
      equal(flipped.direction, defines.direction[case.to], name .. ": the way it faces")
      equal(now.lamp_end, case.to, name .. ": where its lamp is")
      equal(now.lights, 40, name .. ": stays lit")
      check(math.abs(now.lit_from) < 0.001, name .. ": still fills from the same end")
    end)
  end

  -- After the flips above, because undo takes back the player's newest step.
  local returned = rig(400)
  at(SETTLED + 10, function()
    returned.flip({ horizontal = false, by_player = player })
    equal(shown(returned).lamp_end, "south", "its lamp turns with a flip")
  end)
  at(SETTLED + 12, function()
    check(player.undo_redo_stack.undo(), "there is a flip to undo")
  end)
  at(SETTLED + 14, function()
    equal(returned.direction, defines.direction.north, "undo turns the gauge back")
    equal(shown(returned).lamp_end, "north", "its lamp turns back with it")
    check(player.undo_redo_stack.redo(), "there is a flip to redo")
  end)
  at(SETTLED + 16, function()
    equal(returned.direction, defines.direction.south, "redo turns the gauge again")
    equal(shown(returned).lamp_end, "south", "its lamp turns again with it")
  end)

  -- Where the glow of the lamp is on the sprites, from the shifts in prototypes/sprites.lua.
  for name, glow in pairs({
    north = { -0.03, -1.63 },
    east = { 1.56, -0.13 },
    south = { 0.03, 1.39 },
    west = { -1.56, -0.13 },
  }) do
    local light = shown(rig(500, 0, 1000, defines.direction[name])).light_at
    check(
      math.abs(light[1] - glow[1]) < 0.06 and math.abs(light[2] - glow[2]) < 0.06,
      name .. ": the light comes from the lamp"
    )
  end

  -- Another mod removed the clone before the gauge heard of it.
  local gone = source({ 280.5, 50 })
  gone.destroy()
  equal(
    pcall(handlers[defines.events.on_entity_cloned], { source = new, destination = gone }),
    true,
    "a clone that is gone already does no harm"
  )

  -- Without the quality mod there is nothing to upgrade a gauge to.
  if script.active_mods["quality"] then
    local better, its_source = rig(800)
    local replaced = surface.create_entity({
      name = GAUGE,
      position = better.position,
      force = "player",
      quality = "uncommon",
      fast_replace = true,
      player = player,
      raise_built = true,
    }) --[[@as LuaEntity]]
    equal(better.valid, false, "an upgrade takes the place of the old gauge")
    equal(field.slots(replaced), field.slots(rig(800)), "and keeps its settings")
    connect(replaced, its_source)
    at(SETTLED, function()
      equal(shown(replaced).lights, 80, "and shows its level")
    end)
  end

  -- One lamp for every gauge --------------------------------------------------------------------------------------------
  local moved = rig(500)
  at(SETTLED, function()
    moved.teleport({ 290.5, 50 })
    script.raise_script_teleported({
      entity = moved,
      old_position = { 0, 0 },
      old_surface_index = surface.index,
    })
  end)
  at(SETTLED + 5, function()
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
      local on_its_side = gauge.direction == defines.direction.east
        or gauge.direction == defines.direction.west
      equal(
        lamps[gauge.position.x .. " " .. gauge.position.y],
        GAUGE .. (on_its_side and "-power-lying" or "-power-upright"),
        "the lamp is under its gauge"
      )
    end
  end)

  -- Wreck ---------------------------------------------------------------------------------------------------------------
  for index, facing in ipairs({ "north", "east", "south", "west" }) do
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
