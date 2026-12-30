-- Tests of the offshore outfall.

local upgrade = require("__mac-offshore-outfall__.scripts.upgrade")
local handlers = require("__mac-offshore-outfall__.scripts.outfall").events
local latches = require("__mac-offshore-outfall__.scripts.latches")
local latch_panel = require("__mac-offshore-outfall__.scripts.panel")

local OUTFALL = "mac-offshore-outfall"
local DIRECTIONS = {
  north = { defines.direction.north, 0, -1 },
  east = { defines.direction.east, 1, 0 },
  south = { defines.direction.south, 0, 1 },
  west = { defines.direction.west, -1, 0 },
}
local LAND = prototypes.tile["grass-1"] and "grass-1" or "landfill"

return function(env)
  local check, equal, at, surface, player =
    env.check, env.equal, env.at, env.surface, env.player
  local next_site = 0
  -- A 16x16 patch of land with `tile` covering the half that `direction` faces. Returns the outfall's position.
  local function site(tile, direction)
    local ox, oy = (next_site % 24) * 20 - 240, math.floor(next_site / 24) * 20 - 200
    next_site = next_site + 1
    local d, tiles = DIRECTIONS[direction], {}
    for x = -8, 7 do
      for y = -8, 7 do
        local ahead = x * d[2] + y * d[3]
        tiles[#tiles + 1] =
          { name = ahead > 0 and tile or LAND, position = { ox + x, oy + y } }
      end
    end
    surface.set_tiles(tiles, false)
    -- The middle of its four tiles, the front two on the shore.
    return {
      x = ox + 0.5 + 0.5 * math.abs(d[3]) - 0.5 * d[2],
      y = oy + 0.5 + 0.5 * math.abs(d[2]) - 0.5 * d[3],
    },
      d
  end

  local function place(tile, direction, fluid, extra)
    local position, d = site(tile, direction)
    local args = {
      name = OUTFALL,
      position = position,
      direction = d[1],
      force = "player",
      raise_built = true,
    }
    local powered = not (extra and extra.unpowered)
    for key, value in pairs(extra or {}) do
      if key ~= "unpowered" and key ~= "inlet" then
        args[key] = value
      end
    end
    local inlet = extra and extra.inlet or -0.5
    if fluid then
      local source = surface.create_entity({
        name = "infinity-pipe",
        force = "player",
        position = {
          position.x - 1.5 * d[2] + inlet * math.abs(d[3]),
          position.y - 1.5 * d[3] + inlet * math.abs(d[2]),
        },
      })
      source.set_infinity_pipe_filter({ name = fluid, percentage = 1, mode = "at-least" })
    end
    local outfall = surface.create_entity(args)
    if
      outfall
      and outfall.valid
      and outfall.name == OUTFALL
      and outfall.electric_buffer_size
      and powered
    then
      surface.create_entity({
        name = "electric-energy-interface",
        position = { position.x - d[2] * 4 + d[3] * 3, position.y - d[3] * 4 + d[2] * 3 },
        force = "player",
      })
      surface.create_entity({
        name = "substation",
        position = { position.x - d[2] * 3 - d[3] * 3, position.y - d[3] * 3 - d[2] * 3 },
        force = "player",
      })
    end
    return outfall, position, d
  end

  local RED = defines.wire_connector_id.circuit_red
  local function wired_signal(outfall, position, d)
    local combinator = surface.create_entity({
      name = "constant-combinator",
      position = { position.x - d[2] * 2 + d[3] * 2, position.y - d[3] * 2 + d[2] * 2 },
      force = "player",
    })
    combinator
      .get_wire_connector(RED, true)
      .connect_to(outfall.get_wire_connector(RED, true))
    local section = combinator.get_or_create_control_behavior().get_section(1)
    return function(name, value)
      section.set_slot(
        1,
        { value = { type = "virtual", name = name, quality = "normal" }, min = value }
      )
    end
  end

  local A = { type = "virtual", name = "signal-A" }
  local LATCH = {
    enabled = true,
    set = { signal = A, comparator = ">", constant = 100 },
    reset = { signal = A, comparator = "<", constant = 20 },
  }
  local TAG = "mac-offshore-outfall-latch"

  local rate = prototypes.entity["offshore-pump"].get_pumping_speed
      and prototypes.entity["offshore-pump"].get_pumping_speed()
    or 20
  -- Every natural fluid, every direction ---------------------------------------------------------------------------
  local tile_of, skipped = {}, {}
  for name, tile in pairs(prototypes.tile) do
    if tile.fluid and not tile_of[tile.fluid.name] then
      -- Only tiles an offshore pump can use.
      surface.set_tiles({ { name = LAND, position = { 990, 990 } } }, false)
      local tiles = {}
      for x = -4, 4 do
        for y = -4, 4 do
          tiles[#tiles + 1] =
            { name = y < 0 and name or LAND, position = { 1000 + x, 1000 + y } }
        end
      end
      surface.set_tiles(tiles, false)
      local where = {
        name = "offshore-pump",
        position = { 1000.5, 1000.5 },
        direction = defines.direction.north,
        force = "player",
      }
      local pump_ok = surface.can_place_entity(where)
      where.name, where.position = OUTFALL, { 1000, 1001 }
      equal(
        surface.can_place_entity(where),
        pump_ok,
        "placement rules match the pump on " .. name
      )
      if pump_ok then
        tile_of[tile.fluid.name] = name
      else
        skipped[name] = tile.fluid.name
      end
    end
  end
  log(
    "fluids: "
      .. serpent.line(tile_of)
      .. " | tiles pumps refuse: "
      .. serpent.line(skipped)
  )
  check(tile_of["water"], "water is a natural fluid")

  local running, refusing = {}, {}
  for fluid, tile in pairs(tile_of) do
    for direction in pairs(DIRECTIONS) do
      local outfall = place(tile, direction, fluid)
      equal(
        outfall.get_recipe() and outfall.get_recipe().name,
        "mac-outfall-" .. fluid,
        "recipe " .. fluid .. " " .. direction
      )
      check(outfall.recipe_locked, "recipe locked")
      running[#running + 1] = { outfall, fluid .. " " .. direction }
    end
    local wrong = fluid == "water" and "sulfuric-acid" or "water"
    refusing[#refusing + 1] = { place(tile, "north", wrong), wrong .. " into " .. fluid }
  end
  at(120, function()
    for _, case in pairs(running) do
      case.before = case[1].products_finished
    end
  end)
  at(240, function()
    for _, case in pairs(running) do
      local batches = case[1].products_finished - case.before
      check(
        batches >= 39 and batches <= 41,
        "full flow for "
          .. case[2]
          .. ": "
          .. batches
          .. " of 40 batches, status "
          .. tostring(case[1].status)
      )
    end
    for _, case in pairs(refusing) do
      equal(case[1].products_finished, 0, "refuses " .. case[2])
      equal(case[1].get_fluid_count(), 0, "takes no " .. case[2])
    end
  end)

  -- Falling fluid ---------------------------------------------------------------------------------------------------
  local function drawings(outfall)
    local found = {}
    for _, object in pairs(rendering.get_all_objects(OUTFALL)) do
      if object.valid and object.target.entity == outfall then
        found[#found + 1] = object
      end
    end
    return found
  end
  local supplied = {}
  for _, share in pairs({ 0.1, 0.25, 0.5, 1 }) do
    supplied[#supplied + 1] =
      { outfall = place(tile_of["water"], "south"), share = share }
  end
  for tick = 1, 200 do
    at(tick, function()
      for _, case in pairs(supplied) do
        case.outfall.insert_fluid({ name = "water", amount = rate * 2 * case.share })
        local shown = drawings(case.outfall)
        if tick >= 100 and #shown == 0 then
          case.gone = true
        end
        if tick == 200 then
          case.speed, case.strength =
            shown[1] and shown[1].animation_speed or 0, shown[1] and shown[1].color.a or 0
        end
      end
    end)
  end
  at(201, function()
    for index, case in pairs(supplied) do
      check(not case.gone, "keeps pouring at " .. case.share .. " of the full flow")
      local less = supplied[index - 1]
      check(
        not less or (case.speed > less.speed and case.strength > less.strength),
        ("pours faster and stronger at %s: %s, %s"):format(
          case.share,
          case.speed,
          case.strength
        )
      )
    end
  end)
  at(280, function()
    for _, case in pairs(supplied) do
      equal(
        #drawings(case.outfall),
        0,
        "stops pouring when nothing comes, after " .. case.share
      )
    end
    for _, case in pairs(refusing) do
      equal(#drawings(case[1]), 0, "never pours " .. case[2])
    end
    for _, case in pairs(running) do
      check(#drawings(case[1]) >= 2, "pours " .. case[2])
    end
    local count = #rendering.get_all_objects(OUTFALL)
    local gone = #drawings(running[1][1])
    running[1][1].destroy()
    equal(#rendering.get_all_objects(OUTFALL), count - gone, "leaves no drawing behind")
  end)

  -- Placement -------------------------------------------------------------------------------------------------------
  local position = site(LAND, "north")
  local probe = {
    name = OUTFALL,
    position = position,
    direction = defines.direction.north --[[@as defines.direction]],
    force = "player",
  }
  equal(surface.can_place_entity(probe), false, "cannot be placed inland")
  position = site(tile_of["water"], "north")
  probe.position = { position.x, position.y - 4 }
  equal(surface.can_place_entity(probe), false, "cannot be placed out in the water")
  probe.position = position
  probe.direction = defines.direction.south
  equal(surface.can_place_entity(probe), false, "cannot be placed facing land")
  probe.direction = defines.direction.north
  equal(surface.can_place_entity(probe), true, "can be placed on the shore")
  for _, x in pairs({ -1, 0 }) do
    position = site(tile_of["water"], "north")
    probe.position = position
    surface.set_tiles(
      { { name = LAND, position = { position.x + x, position.y - 2 } } },
      false
    )
    equal(surface.can_place_entity(probe), false, "needs fluid in front of both columns")
    for _, y in pairs({ -1, 0 }) do
      position = site(tile_of["water"], "north")
      probe.position = position
      surface.set_tiles(
        { { name = tile_of["water"], position = { position.x + x, position.y + y } } },
        false
      )
      equal(surface.can_place_entity(probe), false, "needs land under all four tiles")
    end
  end
  local _, fposition = place(tile_of["water"], "north")
  probe.position = { fposition.x + 1, fposition.y }
  equal(surface.can_place_entity(probe), false, "takes up two tiles along the shore")
  probe.position = { fposition.x + 2, fposition.y }
  equal(surface.can_place_entity(probe), true, "fits side by side")
  local chest = {
    name = "wooden-chest",
    position = { fposition.x + 0.5, fposition.y + 0.5 },
    force = "player",
  }
  equal(surface.can_place_entity(chest), false, "takes up two tiles inland")
  chest.position = { fposition.x + 0.5, fposition.y + 1.5 }
  equal(surface.can_place_entity(chest), true, "takes up no more than two tiles inland")

  -- Capacity --------------------------------------------------------------------------------------------------------
  equal(
    prototypes.recipe["mac-outfall-water"].ingredients[1].amount,
    rate * 2 * 3,
    "a batch every 3 ticks is worth two offshore pumps"
  )
  equal(
    prototypes.entity[OUTFALL].get_max_energy_usage(),
    prototypes.entity["pump"].get_max_energy_usage() * 2,
    "uses as much power as two pumps"
  )

  local right = place(tile_of["water"], "north", "water", { inlet = 0.5 })
  at(60, function()
    check(right.products_finished > 0, "takes fluid from its other inlet")
  end)

  -- Electricity -----------------------------------------------------------------------------------------------------
  local source = prototypes.entity[OUTFALL].electric_energy_source_prototype
  check(
    source and not prototypes.entity[OUTFALL].void_energy_source_prototype,
    "runs on electricity"
  )
  local unpowered = place(tile_of["water"], "west", "water", { unpowered = true })
  local starved = place(tile_of["water"], "west", "water")
  at(60, function()
    equal(unpowered.products_finished, 0, "does nothing without electricity")
    equal(unpowered.status, defines.entity_status.no_power, "says it has no power")
    check(starved.products_finished > 0, "runs once it has electricity")
  end)

  -- Circuit condition -----------------------------------------------------------------------------------------------
  local switched, where, d = place(tile_of["water"], "east", "water")
  local send = wired_signal(switched, where, d)
  local behavior = switched.get_or_create_control_behavior()
  behavior.circuit_enable_disable = true
  behavior.circuit_condition = { first_signal = A, comparator = ">", constant = 5 }
  send("signal-A", 1)
  at(20, function()
    equal(switched.disabled_by_control_behavior, true, "circuit condition off")
    send("signal-A", 9)
  end)
  at(30, function()
    equal(switched.disabled_by_control_behavior, false, "circuit condition on")
  end)
  at(60, function()
    check(switched.products_finished > 0, "pumps once the circuit condition is met")
  end)

  -- SR latch --------------------------------------------------------------------------------------------------------
  local latched, lwhere, ld = place(tile_of["water"], "south", "water")
  local lsend = wired_signal(latched, lwhere, ld)
  latched.destroy()
  local ghost = surface.create_entity({
    name = "entity-ghost",
    inner_name = OUTFALL,
    position = lwhere,
    direction = ld[1],
    force = "player",
    tags = { [TAG] = LATCH },
  })
  local _, revived = ghost.revive({ raise_revive = true })
  latched = revived
  lsend = wired_signal(latched, { x = lwhere.x, y = lwhere.y - 1 }, ld)
  lsend("signal-A", 50)
  local sequence = {
    { 50, false },
    { 150, true },
    { 50, true },
    { 10, false },
    { 50, false },
    { 101, true },
    { 20, true },
    { 19, false },
  }
  for index, case in ipairs(sequence) do
    at(10 + index * 10, function()
      lsend("signal-A", case[1])
    end)
    at(17 + index * 10, function()
      equal(
        not latched.disabled_by_script,
        case[2],
        "latch step " .. index .. " with A=" .. case[1]
      )
      equal(latched.custom_status == nil, case[2], "latch status step " .. index)
    end)
  end
  -- Set wins over Reset.
  local both, bwhere, bd = place(tile_of["water"], "south", "water")
  both.destroy()
  local both_config = {
    enabled = true,
    set = { signal = A, comparator = ">", constant = 0 },
    reset = { signal = A, comparator = ">", constant = 0 },
  }
  ghost = surface.create_entity({
    name = "entity-ghost",
    inner_name = OUTFALL,
    position = bwhere,
    direction = bd[1],
    force = "player",
    tags = { [TAG] = both_config },
  })
  _, both = ghost.revive({ raise_revive = true })
  local bsend = wired_signal(both, bwhere, bd)
  bsend("signal-A", 5)
  at(20, function()
    equal(both.disabled_by_script, false, "Set wins when both hold")
  end)

  -- The latch panel ---------------------------------------------------------------------------------------------------
  at(100, function()
    player.opened = both
    local panel = player.gui.relative.mac_outfall_latch
    check(panel, "opens the latch panel next to the outfall's window")
    if panel then
      local content = panel.content
      local conditions = content.conditions
      equal(content.use_latch.state, true, "panel: the latch is in use")
      equal(conditions.set.watched_signal.elem_value.name, "signal-A", "panel: signal")
      equal(conditions.set_label.enabled, true, "panel: a used condition isn't gray")
      equal(
        content.latch_state.status_text.caption[1],
        "mac-outfall.state-on",
        "panel: shows the state"
      )

      local function before()
        local condition = { signal = A, comparator = ">", constant = 7 }
        return {
          config = { enabled = true, set = condition, reset = condition },
          on = true,
        }
      end
      local field = conditions.set.threshold
      local function type_in(text)
        field.text = text
        local _, config = latch_panel.edited_config(
          { element = field, player_index = player.index },
          before
        )
        return config and config.set.constant
      end
      equal(type_in("-"), 7, "panel: half a number changes nothing")
      equal(field.style.name, "invalid_value_textfield", "panel: and turns red")
      equal(type_in("-12"), -12, "panel: a whole one counts")
      equal(field.style.name, "textbox", "panel: and isn't red any more")

      local picker = conditions.reset.watched_signal
      picker.elem_value = { type = "virtual", name = "signal-each" }
      local _, config = latch_panel.edited_config(
        { element = picker, player_index = player.index },
        before
      )
      equal(picker.elem_value.name, "signal-A", "panel: refuses a signal for many")
      equal(
        config and config.reset.signal.name,
        "signal-A",
        "panel: and keeps the one that was there"
      )
    end
    player.opened = nil
    equal(player.gui.relative.mac_outfall_latch, nil, "closes the latch panel again")

    player.opened = switched
    local label = player.gui.relative.mac_outfall_latch.content.conditions.set_label
    equal(label.enabled, false, "panel: an unused condition is gray")
    switched.copy_settings(both, player)
    equal(label.enabled, true, "an open panel shows pasted settings")
    player.opened = nil
  end)

  -- Replacing ------------------------------------------------------------------------------------------------------------
  if prototypes.quality["uncommon"] then
    local better = { name = OUTFALL, quality = "uncommon" }
    local by_hand, hposition = place(tile_of["water"], "north", "water")
    local by_robot, rposition = place(tile_of["water"], "north", "water")
    at(115, function()
      by_hand.copy_settings(latched, player)
      by_robot.copy_settings(latched, player)
      equal(by_hand.disabled_by_script, true, "a pasted latch starts switched off")
    end)
    at(150, function()
      local from = player.position
      player.teleport({ hposition.x, hposition.y + 4 })
      player.cursor_stack.set_stack({ name = OUTFALL, count = 1, quality = "uncommon" })
      player.build_from_cursor({
        position = hposition,
        direction = defines.direction.north,
      })
      player.clear_cursor()
      player.teleport(from)
      by_robot.order_upgrade({ target = better, force = "player" })
      by_robot.apply_upgrade()
    end)
    at(153, function()
      for how, spot in pairs({ ["by hand"] = hposition, upgraded = rposition }) do
        local filter = { name = OUTFALL, position = spot }
        local new = surface.find_entities_filtered(filter)[1]
        equal(new and new.quality.name, "uncommon", how .. ": replaced by a better one")
        equal(new and new.disabled_by_script, true, how .. ": keeps its latch")
      end
    end)
  end

  -- Moved by another mod --------------------------------------------------------------------------------------------------
  local moved, mposition = place(tile_of["water"], "north", "water")
  at(150, function()
    moved.teleport({ mposition.x + 4, mposition.y + 4 }, nil, true)
    equal(moved.get_recipe(), nil, "stops when it is moved inland")
  end)

  -- Mods can't send events of windows to each other, so this calls the mod's own handler. A ghost keeps its settings to
  -- itself, so nothing gets mixed up with what the mod has stored.
  at(155, function()
    local ghost_outfall = surface.create_entity({
      name = "entity-ghost",
      ghost_name = OUTFALL,
      position = bwhere,
      direction = bd[1],
      force = "player",
      tags = { [TAG] = LATCH },
    })
    player.opened = ghost_outfall
    local field = player.gui.relative.mac_outfall_latch.content.conditions.set.threshold
    local function fill_in(name, text)
      field.text = text
      handlers[name]({ name = name, element = field, player_index = player.index })
    end
    fill_in(defines.events.on_gui_text_changed, "")
    equal(field.text, "", "panel: a field is left alone while somebody types in it")
    fill_in(defines.events.on_gui_confirmed, "")
    equal(field.text, "100", "panel: Enter brings back the number that counts")
    equal(field.style.name, "textbox", "panel: which isn't red")
    fill_in(defines.events.on_gui_confirmed, "99999999999")
    equal(field.text, "2147483647", "panel: Enter shows the most a wire can carry")
    player.opened = nil
    ghost_outfall.destroy()
  end)

  -- Death ---------------------------------------------------------------------------------------------------------------
  at(110, function()
    local copy = latched.clone({ position = { lwhere.x + 4, lwhere.y } })
    check(copy and copy.disabled_by_script, "a clone keeps the latch and its state")
    if copy then
      copy.destroy()
    end
  end)
  at(120, function()
    equal(
      latched.valid and latched.disabled_by_script,
      true,
      "latch is off after the sequence"
    )
    latched.die()
    local ghosts = surface.find_entities_filtered({ ghost_name = OUTFALL })
    equal(#ghosts, 1, "dead outfall leaves a ghost")
    local tags = ghosts[1] and ghosts[1].tags and ghosts[1].tags[TAG]
    equal(tags and tags.set.constant, 100, "ghost keeps the latch settings")
  end)

  -- The circuit network's "Set recipe" can't get around the fluid lock --------------------------------------------------
  if tile_of["lava"] then
    local stubborn, sposition = place(tile_of["water"], "north", "water")
    local combinator = surface.create_entity({
      name = "constant-combinator",
      position = { sposition.x + 3, sposition.y + 3 },
      force = "player",
    })
    combinator
      .get_wire_connector(RED, true)
      .connect_to(stubborn.get_wire_connector(RED, true))
    combinator.get_or_create_control_behavior().get_section(1).set_slot(1, {
      value = { type = "recipe", name = "mac-outfall-lava", quality = "normal" },
      min = 1,
    })
    stubborn.get_or_create_control_behavior().circuit_set_recipe = true
    at(60, function()
      equal(
        stubborn.get_recipe() and stubborn.get_recipe().name,
        "mac-outfall-water",
        "recipe survives 'Set recipe'"
      )
    end)
  end

  -- Ground changing in front ------------------------------------------------------------------------------------------
  local buried, bposition = place(tile_of["water"], "north", "water")
  at(100, function()
    local tiles = {}
    for x = -3, 3 do
      for y = -4, -1 do
        tiles[#tiles + 1] =
          { name = LAND, position = { bposition.x + x, bposition.y + y } }
      end
    end
    surface.set_tiles(tiles, true, true, true, true)
    check(buried.valid, "stays when the water is filled in")
    equal(buried.get_recipe(), nil, "stops when the water is filled in")
    check(buried.custom_status, "says why it stopped")
  end)

  local landlocked, lposition = place(tile_of["water"], "north", "water")
  at(100, function()
    local tiles = {}
    for _, x in pairs({ -0.5, 0.5 }) do
      tiles[#tiles + 1] =
        { name = "landfill", position = { lposition.x + x, lposition.y - 1.5 } }
    end
    surface.set_tiles(tiles, true, true, true, true)
    equal(landlocked.get_recipe(), nil, "stops at landfill")
    for _, tile in pairs(tiles) do
      player.mine_tile(surface.get_tile(tile.position[1], tile.position[2]))
    end
    equal(
      landlocked.get_recipe() and landlocked.get_recipe().name,
      "mac-outfall-water",
      "goes on when the landfill is mined"
    )
  end)

  -- Undo ----------------------------------------------------------------------------------------------------------------
  local removed, rposition = place(tile_of["water"], "north", "water")
  removed.copy_settings(both, player)
  at(100, function()
    player.mine_entity(removed, true)
  end)
  at(102, function()
    player.undo_redo_stack.undo()
    local restored = surface.find_entities_filtered({
      ghost_name = OUTFALL,
      position = rposition,
    })[1]
    local tags = restored and restored.tags and restored.tags[TAG]
    equal(tags and tags.enabled, true, "undoing a removal brings back the latch")
    if restored then
      restored.destroy()
    end
  end)

  -- Unlock ------------------------------------------------------------------------------------------------------------
  local function unlockers(recipe)
    local names = {}
    for name, technology in pairs(prototypes.technology) do
      for _, effect in pairs(technology.effects) do
        if effect.type == "unlock-recipe" and effect.recipe == recipe then
          names[#names + 1] = name
        end
      end
    end
    table.sort(names)
    return names
  end
  local with_pump = unlockers("pump")
  check(#with_pump > 0, "a technology unlocks pumps")
  equal(
    serpent.line(unlockers(OUTFALL)),
    serpent.line(with_pump),
    "unlocked by the same technology as pumps"
  )
  local recipes = player.force.recipes
  equal(
    recipes[OUTFALL].enabled,
    recipes["pump"].enabled,
    "available exactly when pumps are"
  )
  log(
    "pumps come from "
      .. serpent.line(with_pump)
      .. ", available: "
      .. tostring(recipes["pump"].enabled)
  )
  local fresh = game.create_force("mac-tweaks-fresh")
  equal(fresh.recipes[OUTFALL].enabled, false, "locked at the start")
  for _, name in pairs(with_pump) do
    fresh.technologies[name].researched = true
  end
  equal(fresh.recipes[OUTFALL].enabled, true, "unlocked by research")

  -- Windows that the old mod left open --------------------------------------------------------------------------------------
  -- The save for the upgrade test has no player, so this runs the mod's code with the storage of the tests here.
  at(130, function()
    player.gui.screen.add({ type = "frame", name = "left_open" })
    player.gui.relative.add({
      type = "frame",
      name = "left_open",
      anchor = {
        gui = defines.relative_gui_type.assembling_machine_gui,
        position = defines.relative_gui_position.right,
      },
    })
    storage._migrated = {
      ["factorio-macintacos-tweaks"] = { outfall_latches = { "kept" } },
    }
    upgrade.adopt_predecessor()
    equal(player.gui.screen.left_open, nil, "closes a window of the old mod")
    equal(player.gui.relative.left_open, nil, "closes a panel of the old mod")
    equal(storage.latches[1], "kept", "takes over the settings of the old mod")
    storage.latches = {}
  end)

  -- Outfalls from before 0.5.0 ------------------------------------------------------------------------------------------
  -- No save is that old, so this moves new ones to where the old ones stood. The mod's code runs with the storage of the
  -- tests here.
  storage.latches, storage.latched, storage.waking = {}, {}, {}
  for size, off_center in pairs({ ["two tiles"] = 0, ["one tile"] = 0.5 }) do
    for direction in pairs(DIRECTIONS) do
      local name = "an outfall on " .. size .. ", facing " .. direction .. ", "
      local old, stand, facing = place(tile_of["water"], direction)
      wired_signal(old, stand, facing)
      latches.set(old, LATCH, true)
      local function from_center(ahead, across)
        return {
          stand.x + ahead * facing[2] + across * math.abs(facing[3]),
          stand.y + ahead * facing[3] + across * math.abs(facing[2]),
        }
      end
      surface.create_entity({
        name = "pipe",
        position = from_center(-0.5, 0.5),
        force = "player",
      })
      old.teleport(from_center(0.5, off_center), nil, false, false)

      upgrade.enlarge(old)
      equal(old.valid, false, name .. "makes room")
      local corner, opposite = from_center(-2, -3), from_center(2, 3)
      local area = {
        { math.min(corner[1], opposite[1]), math.min(corner[2], opposite[2]) },
        { math.max(corner[1], opposite[1]), math.max(corner[2], opposite[2]) },
      }
      local new = surface.find_entities_filtered({ name = OUTFALL, area = area })
      equal(#new, 1, name .. "is rebuilt")
      if new[1] then
        local front = (new[1].position.x - stand.x) * facing[2]
          + (new[1].position.y - stand.y) * facing[3]
        equal(front, 0, name .. "keeps its front where it was")
        equal(new[1].direction, facing[1], name .. "keeps its direction")
        local wires = new[1].get_wire_connector(RED, true).connection_count
        equal(wires, 1, name .. "keeps its wire")
        equal(latches.view(new[1]).config.set.constant, 100, name .. "keeps its latch")
        equal(latches.view(new[1]).on, true, name .. "keeps what the latch remembers")
      end
      equal(
        #surface.find_entities_filtered({ type = "pipe", area = area }),
        0,
        name .. "takes the place of a pipe"
      )
      local dropped =
        surface.find_entities_filtered({ type = "item-entity", area = area })
      equal(dropped[1] and dropped[1].stack.name, "pipe", name .. "drops the pipe")
    end
  end
end
