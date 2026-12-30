-- Tests of how the settings of a latch get to another outfall.

local util = require("__core__.lualib.util")
local make_shore = require("__mac-tweaks-tests__.outfall.shore")
local handlers = require("__mac-offshore-outfall__.scripts.outfall").events
local latch = require("__mac-offshore-outfall__.scripts.latch")

local OUTFALL = "mac-offshore-outfall"
local WATER = "water"

return function(env)
  local equal, at, surface, player = env.equal, env.at, env.surface, env.player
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

  if prototypes.quality["uncommon"] then
    local in_the_way, spot, spot_facing = latched(LATCH)
    local signal = wired_signal(in_the_way, spot, spot_facing)
    signal("signal-A", 150)
    at(10, function()
      signal("signal-A", 50)
    end)
    at(30, function()
      player.teleport({ spot.x, spot.y + 6 })
      player.cursor_stack.set_stack({ name = OUTFALL, count = 1, quality = "uncommon" })
      player.build_from_cursor({ position = spot, direction = spot_facing[1] })
      player.clear_cursor()
    end)
    at(34, function()
      local new = surface.find_entities_filtered({ name = OUTFALL, position = spot })[1]
      equal(new and new.quality.name, "uncommon", "replaced by the one in hand")
      equal(new and new.disabled_by_script, false, "goes on when replaced by hand")
    end)
  end

  -- Blueprints ----------------------------------------------------------------------------------------------------------
  local original, corner = latched(LATCH)
  local stack = game.create_inventory(1)[1]
  -- Only a player who selects an area raises this event, so this calls the mod's handler, with the storage of the tests.
  local function select_for_blueprint(center)
    stack.set_stack("blueprint")
    local mapping = stack.create_blueprint({
      surface = surface,
      force = "player",
      area = { { center.x - 0.5, center.y - 0.5 }, { center.x + 0.5, center.y + 0.5 } },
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
    return stack.get_blueprint_entity_tag(1, TAG)
  end
  local function paste_over(spot)
    stack.build_blueprint({
      surface = surface,
      force = "player",
      position = spot,
      by_player = player,
      build_mode = defines.build_mode.forced,
    })
  end

  local tag = select_for_blueprint(corner)
  equal(tag and tag.set.constant, 100, "a blueprint takes the latch along")

  local covered, spot = place(WATER, "north")
  equal(covered.disabled_by_script, false, "an outfall without a latch isn't held off")
  paste_over(spot)
  equal(covered.disabled_by_script, true, "a blueprint on top of it brings its latch")

  local _, plain_corner = place(WATER, "north")
  equal(select_for_blueprint(plain_corner), nil, "a blueprint without a latch has none")
  local cleared, cleared_spot = latched(LATCH)
  paste_over(cleared_spot)
  at(2, function()
    equal(cleared.disabled_by_script, false, "and takes away the latch it is pasted over")
  end)

  local _, shaded = place(WATER, "north", nil, {
    name = "entity-ghost",
    inner_name = OUTFALL,
    tags = { [TAG] = LATCH },
  })
  at(40, function()
    local ghost =
      surface.find_entities_filtered({ ghost_name = OUTFALL, position = shaded })[1]
    player.opened = ghost
    local content = player.gui.relative.mac_outfall_latch.content
    local field = content.conditions.set.threshold
    equal(field.text, "100", "the panel of a ghost shows its latch")

    local newer = util.table.deepcopy(LATCH)
    newer.set.constant = 300
    stack.set_blueprint_entity_tag(1, TAG, newer)
    paste_over(shaded)
    equal(ghost.tags[TAG].set.constant, 300, "a blueprint gives a ghost its latch")
    equal(field.text, "300", "and the open panel of the ghost shows it")
    player.opened = nil
  end)

  local sanitized = latch.sanitize({
    enabled = true,
    set = { signal = { type = "item", name = "gone" }, comparator = "=", constant = 3 },
  })
  equal(sanitized.set.signal, nil, "a signal whose mod is gone is left out")
  equal(sanitized.set.constant, 3, "and the rest of its condition stays")
end
