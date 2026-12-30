-- Tests of the outfall as a machine: its fluids, flow, placement, power, circuit condition and recipe.

local make_shore = require("__mac-tweaks-tests__.outfall.shore")
local falling = require("__mac-offshore-outfall__.scripts.falling")
local handlers = require("__mac-offshore-outfall__.scripts.outfall").events

local OUTFALL = "mac-offshore-outfall"
local RED = defines.wire_connector_id.circuit_red

return function(env)
  local check, equal, at, surface, player =
    env.check, env.equal, env.at, env.surface, env.player
  local shore = make_shore(env)
  local site, place, wired_signal = shore.site, shore.place, shore.wired_signal
  local DIRECTIONS, LAND, A = shore.DIRECTIONS, shore.LAND, shore.A

  local rate = prototypes.entity["offshore-pump"].get_pumping_speed()
  -- How strongly the falling fluid is drawn -------------------------------------------------------------------------------
  for what, case in pairs({
    ["nothing at all without a flow"] = { flow = 0, idle = 0, strength = 0 },
    ["fully at full flow"] = { flow = 1, idle = 0, strength = 1 },
    ["no more than fully"] = { flow = 2, idle = 0, strength = 1 },
    ["less at half the flow"] = { flow = 0.5, idle = 0, strength = 0.7 },
    ["fainter when more should have come long ago"] = {
      flow = 1,
      idle = 44,
      strength = 0.3,
    },
    ["as before when such a wait is normal"] = { flow = 0.1, idle = 44, strength = 0.5 },
    ["nothing after a long wait"] = { flow = 1, idle = 59, strength = 0 },
  }) do
    equal(falling.strength_of(case.flow, case.idle), case.strength, "draws " .. what)
  end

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
      running[#running + 1] = { outfall, fluid .. " " .. direction, direction, fluid }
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
      local pouring = {}
      for _, object in pairs(drawings(case[1])) do
        pouring[object.animation] = true
      end
      for _, part in pairs({ "jet", "foam" }) do
        local animation = ("mac-outfall-%s-%s-%s"):format(part, case[3], case[4])
        check(pouring[animation], "pours " .. case[2] .. ": " .. part)
      end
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
  local _, taken_position = place(tile_of["water"], "north")
  probe.position = { taken_position.x + 1, taken_position.y }
  equal(surface.can_place_entity(probe), false, "takes up two tiles along the shore")
  probe.position = { taken_position.x + 2, taken_position.y }
  equal(surface.can_place_entity(probe), true, "fits side by side")
  local chest = {
    name = "wooden-chest",
    position = { taken_position.x + 0.5, taken_position.y + 0.5 },
    force = "player",
  }
  equal(surface.can_place_entity(chest), false, "takes up two tiles inland")
  chest.position = { taken_position.x + 0.5, taken_position.y + 1.5 }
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
  equal(
    prototypes.entity[OUTFALL].electric_energy_source_prototype.drain,
    prototypes.entity["pump"].electric_energy_source_prototype.drain * 2,
    "and drains as much as two when it stands still"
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
  local switched, where, switched_facing = place(tile_of["water"], "east", "water")
  local send = wired_signal(switched, where, switched_facing)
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

  -- Moved by another mod --------------------------------------------------------------------------------------------------
  local moved, moved_position = place(tile_of["water"], "north", "water")
  at(150, function()
    moved.teleport({ moved_position.x + 4, moved_position.y + 4 }, nil, true)
    equal(moved.get_recipe(), nil, "stops when it is moved inland")
  end)

  -- The circuit network's "Set recipe" can't get around the fluid lock --------------------------------------------------
  if tile_of["lava"] then
    local stubborn, stubborn_position = place(tile_of["water"], "north", "water")
    local combinator = surface.create_entity({
      name = "constant-combinator",
      position = { stubborn_position.x + 3, stubborn_position.y + 3 },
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
      player.opened = stubborn
      player.opened = nil
      equal(
        stubborn.get_or_create_control_behavior().circuit_set_recipe,
        false,
        "'Set recipe' is unticked when the window closes"
      )
    end)
  end

  -- Ground changing in front ------------------------------------------------------------------------------------------
  local buried, buried_position = place(tile_of["water"], "north", "water")
  at(100, function()
    local tiles = {}
    for x = -3, 3 do
      for y = -4, -1 do
        tiles[#tiles + 1] =
          { name = LAND, position = { buried_position.x + x, buried_position.y + y } }
      end
    end
    surface.set_tiles(tiles, true, true, true, true)
    check(buried.valid, "stays when the water is filled in")
    equal(buried.get_recipe(), nil, "stops when the water is filled in")
    equal(
      buried.custom_status and buried.custom_status.label[1],
      "mac-outfall.no-fluid",
      "says why it stopped"
    )
  end)

  local landlocked, landlocked_position = place(tile_of["water"], "north", "water")
  at(100, function()
    local tiles = {}
    for _, x in pairs({ -0.5, 0.5 }) do
      tiles[#tiles + 1] = {
        name = "landfill",
        position = { landlocked_position.x + x, landlocked_position.y - 1.5 },
      }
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

  -- Cloning tiles raises no event for the tiles themselves.
  local by_area, area_position = place(tile_of["water"], "north", "water")
  local by_brush, brush_position = place(tile_of["water"], "north", "water")
  local dry = site(LAND, "north")
  at(100, function()
    surface.clone_area({
      source_area = { { dry.x - 1, dry.y - 3 }, { dry.x + 1, dry.y - 1 } },
      destination_area = {
        { area_position.x - 1, area_position.y - 3 },
        { area_position.x + 1, area_position.y - 1 },
      },
      clone_entities = false,
      clear_destination_entities = false,
    })
    equal(by_area.get_recipe(), nil, "stops when an area of land is cloned there")
    surface.clone_brush({
      source_offset = { dry.x, dry.y },
      destination_offset = { brush_position.x, brush_position.y },
      source_positions = { { dry.x - 1, dry.y - 2 }, { dry.x, dry.y - 2 } },
      clone_entities = false,
      clear_destination_entities = false,
    })
    equal(by_brush.get_recipe(), nil, "stops when a brush of land is cloned there")
  end)

  -- Built by hand, and by others ---------------------------------------------------------------------------------------
  local free = site(tile_of["water"], "north")
  at(20, function()
    local from = player.position
    player.teleport({ free.x, free.y + 4 })
    player.cursor_stack.set_stack({ name = OUTFALL, count = 1 })
    player.build_from_cursor({ position = free, direction = defines.direction.north })
    player.clear_cursor()
    player.teleport(from)
    local built = surface.find_entities_filtered({ name = OUTFALL, position = free })[1]
    equal(
      built and built.get_recipe() and built.get_recipe().name,
      "mac-outfall-water",
      "recipe of an outfall that was built by hand"
    )
  end)
  -- Real robots and platforms would take too much to set up.
  for _, event in pairs({
    "on_robot_built_entity",
    "on_space_platform_built_entity",
    "on_robot_built_tile",
    "on_robot_mined_tile",
  }) do
    check(handlers[defines.events[event]], "listens to " .. event)
  end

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
end
