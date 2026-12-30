-- Tests of what older versions left in a save: windows, latches and smaller outfalls.

local make_shore = require("__mac-tweaks-tests__.outfall.shore")
local latches = require("__mac-offshore-outfall__.scripts.latches")
local upgrade = require("__mac-offshore-outfall__.scripts.upgrade")

local OUTFALL = "mac-offshore-outfall"
local WATER = "water"
local RED = defines.wire_connector_id.circuit_red

return function(env)
  local equal, at, surface, player = env.equal, env.at, env.surface, env.player
  local shore = make_shore(env)
  local place, wired_signal = shore.place, shore.wired_signal
  local DIRECTIONS, LATCH = shore.DIRECTIONS, shore.LATCH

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
      local old, stand, facing = place(WATER, direction)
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
