-- Tests that undo brings back the latch of the outfall it brings back. The game undoes the newest step first, so each
-- scenario finishes before the next one starts.

local make_shore = require("__mac-tweaks-tests__.outfall.shore")
local undo = require("__mac-offshore-outfall__.scripts.undo")

local OUTFALL = "mac-offshore-outfall"
local WATER = "water"

return function(env)
  local check, equal, at, surface, player =
    env.check, env.equal, env.at, env.surface, env.player
  local shore = make_shore(env)
  local place, latched, TAG = shore.place, shore.latched, shore.TAG

  -- Settings that are told apart by the number in Set.
  local function latch(constant)
    return {
      enabled = true,
      set = { signal = shore.A, comparator = ">", constant = constant },
      reset = { signal = shore.A, comparator = "<", constant = 0 },
    }
  end
  local function find(filter, position)
    filter.position = position
    return surface.find_entities_filtered(filter)[1]
  end
  local function ghost_at(position)
    return find({ ghost_name = OUTFALL }, position)
  end
  local function constant_of(ghost)
    local config = ghost and ghost.tags and ghost.tags[TAG]
    return config and config.set.constant
  end
  -- What the latch panel shows for an outfall, whose settings only its mod knows.
  local function shown_constant(outfall)
    player.opened = outfall
    local content = player.gui.relative.mac_outfall_latch.content
    local text = content.use_latch.state and content.conditions.set.threshold.text
    player.opened = nil
    return text
  end
  local function undo_step()
    check(player.undo_redo_stack.undo(), "there is a step to undo")
  end
  local function build_by_hand(position, build_facing, quality)
    player.teleport({ position.x, position.y + 6 })
    player.cursor_stack.set_stack({ name = OUTFALL, count = 1, quality = quality })
    player.build_from_cursor({ position = position, direction = build_facing[1] })
    player.clear_cursor()
    return find({ name = OUTFALL }, position)
  end

  -- Another outfall was built where the mined one stood ---------------------------------------------------------------
  local first, position, first_facing = latched(latch(100))
  at(10, function()
    player.mine_entity(first, true)
  end)
  at(12, function()
    check(build_by_hand(position, first_facing), "builds another one there")
  end)
  at(14, function()
    undo_step()
    find({ name = OUTFALL }, position).mine()
  end)
  at(16, function()
    undo_step()
    equal(constant_of(ghost_at(position)), 100, "undoing twice brings back the latch")
  end)

  local plain, plain_position, plain_facing = place(WATER, "north")
  local source = latched(latch(300))
  at(20, function()
    player.mine_entity(plain, true)
  end)
  at(22, function()
    source.copy_settings(source, player)
    local second = build_by_hand(plain_position, plain_facing)
    second.copy_settings(source, player)
    equal(shown_constant(second), "300", "the second one has a latch")
  end)
  at(24, function()
    undo_step()
  end)
  at(26, function()
    find({ name = OUTFALL }, plain_position).mine()
    undo_step()
    local ghost = ghost_at(plain_position)
    check(ghost, "undoing twice brings back the plain outfall")
    equal(constant_of(ghost), nil, "which gets no latch from the one after it")
  end)

  local before, shared_position, shared_facing = latched(latch(100))
  at(90, function()
    player.mine_entity(before, true)
  end)
  at(92, function()
    build_by_hand(shared_position, shared_facing)
  end)
  at(94, function()
    player.mine_entity(find({ name = OUTFALL }, shared_position), true)
  end)
  at(96, function()
    undo_step()
    local ghost = ghost_at(shared_position)
    check(ghost, "undoing a removal brings back a ghost")
    equal(
      constant_of(ghost),
      nil,
      "without the latch of an outfall that stood there before"
    )
  end)

  -- A ghost with settings of its own ------------------------------------------------------------------------------------
  local mined, ghost_position, ghost_facing = latched(latch(100))
  at(30, function()
    player.mine_entity(mined, true)
  end)
  at(32, function()
    local ghost = surface.create_entity({
      name = "entity-ghost",
      ghost_name = OUTFALL,
      position = ghost_position,
      direction = ghost_facing[1],
      force = "player",
      tags = { [TAG] = latch(777) },
    })
    player.mine_entity(ghost, true)
  end)
  at(34, function()
    undo_step()
    local ghost = ghost_at(ghost_position)
    equal(constant_of(ghost), 777, "a ghost that comes back has its own latch")
    ghost.destroy()
  end)
  at(36, function()
    undo_step()
    local ghost = ghost_at(ghost_position)
    equal(constant_of(ghost), 100, "and the outfall from before has the other")
    ghost.tags = { [TAG] = latch(555) }
  end)
  at(38, function()
    check(player.undo_redo_stack.redo(), "there is a step to redo")
    equal(ghost_at(ghost_position), nil, "redoing the removal removes the ghost")
  end)
  at(40, function()
    undo_step()
    equal(
      constant_of(ghost_at(ghost_position)),
      555,
      "undo after redo brings back what the ghost was last set to"
    )
  end)

  -- Many at once, with a deconstruction planner ---------------------------------------------------------------------------
  ---@type { outfall: LuaEntity, position: MapPosition.struct }[]
  local many = {}
  for index = 1, 3 do
    local outfall, where = latched(latch(index))
    many[index] = { outfall = outfall, position = where }
  end
  at(50, function()
    local from, to = many[1].position, many[3].position
    player.cursor_stack.set_stack("deconstruction-planner")
    player.cursor_stack.deconstruct_area({
      surface = surface,
      force = "player",
      area = { { from.x - 1, from.y - 1 }, { to.x + 1, to.y + 1 } },
      by_player = player,
    })
    player.clear_cursor()
  end)
  at(52, function()
    for _, case in pairs(many) do
      check(case.outfall.to_be_deconstructed(), "the planner marks every outfall")
      case.outfall.mine()
    end
  end)
  at(54, function()
    undo_step()
    for index, case in pairs(many) do
      equal(constant_of(ghost_at(case.position)), index, "each gets its own latch back")
    end
  end)

  -- Marked, but still there -----------------------------------------------------------------------------------------------
  local standing = latched(latch(100))
  at(60, function()
    standing.order_deconstruction("player", player)
  end)
  at(62, function()
    standing.copy_settings(source, player)
    undo_step()
    equal(standing.to_be_deconstructed(), false, "undo takes the mark away")
    equal(shown_constant(standing), "300", "and leaves the latch as it is now")
  end)

  -- Marked by a script, for no player -----------------------------------------------------------------------------------
  -- A handler that needs a player would stop the game.
  local by_script = latched(latch(100))
  at(66, function()
    by_script.order_deconstruction("player")
  end)

  -- A player or a surface that is gone a tick later -------------------------------------------------------------------------
  at(70, function()
    -- The code runs with the storage of the tests here.
    storage.removed = { [99] = { ["1:0:0"] = latch(100) } }
    undo.update()
    equal(next(storage.removed), nil, "forgets the removals of a player who left")
  end)
  local doomed = game.create_surface("mac-tweaks-tests-doomed")
  doomed.request_to_generate_chunks({ 0, 0 }, 1)
  doomed.force_generate_chunk_requests()
  at(72, function()
    local tiles = {}
    for x = -4, 3 do
      for y = -4, 3 do
        tiles[#tiles + 1] = { name = y < 0 and WATER or shore.LAND, position = { x, y } }
      end
    end
    doomed.set_tiles(tiles)
    local outfall = doomed.create_entity({
      name = OUTFALL,
      position = { 0, 1 },
      direction = defines.direction.north,
      force = "player",
      raise_built = true,
    })
    outfall.copy_settings(source, player)
    player.mine_entity(outfall, true)
    game.delete_surface(doomed)
  end)

  -- In the map editor, undo builds at once --------------------------------------------------------------------------------
  local edited, edited_position = latched(latch(100))
  at(80, function()
    player.toggle_map_editor()
    game.tick_paused = false
    player.mine_entity(edited, true)
  end)
  at(82, function()
    undo_step()
    local outfall = find({ name = OUTFALL }, edited_position)
    check(outfall, "undo in the map editor builds the outfall")
    equal(outfall and shown_constant(outfall), "100", "with its latch")
    player.toggle_map_editor()
    game.tick_paused = false
  end)

  if prototypes.quality["uncommon"] then
    -- Replaced by a better one, after another had been mined there ----------------------------------------------------------
    local by_hand, hand_position, hand_facing = latched(latch(100))
    at(100, function()
      player.mine_entity(by_hand, true)
    end)
    at(102, function()
      build_by_hand(hand_position, hand_facing).copy_settings(source, player)
    end)
    at(104, function()
      local better = build_by_hand(hand_position, hand_facing, "uncommon")
      equal(better.quality.name, "uncommon", "a better one replaces it")
    end)
    at(106, function()
      undo_step()
      equal(constant_of(ghost_at(hand_position)), 300, "the replaced one has its latch")
      ghost_at(hand_position).destroy()
    end)
    at(108, function()
      undo_step()
      find({ name = OUTFALL }, hand_position).mine()
    end)
    at(110, function()
      undo_step()
      equal(constant_of(ghost_at(hand_position)), 100, "and the one before it, too")
    end)

    -- In the map editor an upgrade happens at once, as if the player had mined the old one.
    local in_editor, editor_position, editor_facing = latched(latch(100))
    at(120, function()
      player.mine_entity(in_editor, true)
    end)
    at(122, function()
      build_by_hand(editor_position, editor_facing).copy_settings(source, player)
      player.toggle_map_editor()
      game.tick_paused = false
    end)
    at(124, function()
      find({ name = OUTFALL }, editor_position).order_upgrade({
        target = { name = OUTFALL, quality = "uncommon" },
        force = "player",
        player = player,
      })
      local better = find({ name = OUTFALL }, editor_position)
      equal(better.quality.name, "uncommon", "the map editor upgrades at once")
    end)
    at(126, function()
      local better = find({ name = OUTFALL }, editor_position)
      equal(shown_constant(better), "300", "and the latch stays")
      undo_step()
    end)
    at(128, undo_step)
    at(130, function()
      undo_step()
      local outfall = find({ name = OUTFALL }, editor_position)
      equal(
        outfall and shown_constant(outfall),
        "100",
        "the one that was mined before the upgrade gets its own latch back"
      )
      player.toggle_map_editor()
      game.tick_paused = false
    end)
  end
end
