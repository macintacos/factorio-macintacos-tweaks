-- Tests of how the settings of a latch get to another outfall, or back to the same place.

local make_shore = require("__mac-tweaks-tests__.outfall.shore")
local handlers = require("__mac-offshore-outfall__.scripts.outfall").events
local latch = require("__mac-offshore-outfall__.scripts.latch")

local OUTFALL = "mac-offshore-outfall"
local WATER = "water"

return function(env)
  local check, equal, at, surface, player =
    env.check, env.equal, env.at, env.surface, env.player
  local shore = make_shore(env)
  local place, latched, wired_signal = shore.place, shore.latched, shore.wired_signal
  local LATCH, TAG = shore.LATCH, shore.TAG

  -- With a latch that is on, between Set and Reset ------------------------------------------------------------------------
  local on, position, facing = latched(LATCH)
  local send = wired_signal(on, position, facing)
  send("signal-A", 150)
  at(10, function()
    send("signal-A", 50)
  end)
  at(15, function()
    local copy = on.clone({ position = { position.x + 4, position.y } })
    equal(
      copy and copy.disabled_by_script,
      false,
      "the clone of an outfall that is on is on"
    )
  end)

  if prototypes.quality["uncommon"] then
    at(20, function()
      on.order_upgrade({
        target = { name = OUTFALL, quality = "uncommon" },
        force = "player",
      })
      on.apply_upgrade()
    end)
    at(25, function()
      local new =
        surface.find_entities_filtered({ name = OUTFALL, position = position })[1]
      equal(new and new.quality.name, "uncommon", "replaced by a better one")
      equal(new and new.disabled_by_script, false, "goes on when it is replaced")
    end)
  end

  -- Blueprints ----------------------------------------------------------------------------------------------------------
  -- Only a player who selects an area raises this event, so this calls the mod's handler, with the storage of the tests.
  local original, corner = latched(LATCH)
  local stack = game.create_inventory(1)[1]
  stack.set_stack("blueprint")
  local mapping = stack.create_blueprint({
    surface = surface,
    force = "player",
    area = { { corner.x - 0.5, corner.y - 0.5 }, { corner.x + 0.5, corner.y + 0.5 } },
  })
  storage.latches = { [original.unit_number] = { config = LATCH, on = false } }
  handlers[defines.events.on_player_setup_blueprint]({
    player_index = player.index,
    stack = stack,
    mapping = {
      get = function()
        return mapping
      end,
    },
  })
  storage.latches = {}
  local tag = stack.get_blueprint_entity_tag(1, TAG)
  equal(tag and tag.set.constant, 100, "a blueprint takes the latch along")

  local covered, spot = place(WATER, "north")
  equal(covered.disabled_by_script, false, "an outfall without a latch isn't held off")
  stack.build_blueprint({
    surface = surface,
    force = "player",
    position = spot,
    by_player = player,
    build_mode = defines.build_mode.forced,
  })
  equal(covered.disabled_by_script, true, "a blueprint on top of it brings its latch")

  local sanitized = latch.sanitize({
    enabled = true,
    set = { signal = { type = "item", name = "gone" }, comparator = "=", constant = 3 },
  })
  equal(sanitized.set.signal, nil, "a signal whose mod is gone is left out")
  equal(sanitized.set.constant, 3, "and the rest of its condition stays")

  -- Undo ----------------------------------------------------------------------------------------------------------------
  local first, place_of_both = latched(LATCH)
  local function outfall_there()
    return surface.find_entities_filtered({ name = OUTFALL, position = place_of_both })[1]
  end
  at(5, function()
    player.mine_entity(first, true)
  end)
  at(10, function()
    surface.create_entity({
      name = OUTFALL,
      position = place_of_both,
      direction = defines.direction.north,
      force = "player",
      raise_built = true,
    })
  end)
  at(15, function()
    player.mine_entity(outfall_there(), true)
  end)
  at(20, function()
    player.undo_redo_stack.undo()
    local ghost = surface.find_entities_filtered({
      ghost_name = OUTFALL,
      position = place_of_both,
    })[1]
    check(ghost, "undoing a removal brings back a ghost")
    equal(
      ghost and ghost.tags and ghost.tags[TAG],
      nil,
      "without the latch of an outfall that stood there before"
    )
  end)
end
