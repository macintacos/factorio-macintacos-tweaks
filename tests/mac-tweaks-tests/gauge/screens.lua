-- Tests of which gauges are kept up to date: those on somebody's screen.

local make_field = require("__mac-tweaks-tests__.gauge.field")
local IRON = { type = "item", name = "iron-plate" }
-- Enough time for the slider to settle after a change.
local SETTLED = 260

return function(env)
  local check, equal, at, surface, player =
    env.check, env.equal, env.at, env.surface, env.player
  local field = make_field(env)
  local rig, fill, power_at, shown, status =
    field.rig, field.fill, field.power_at, field.shown, field.status
  local FIELD, FAR_AWAY = player.position, { -230, -230 }

  local unseen, unseen_source = rig(100, 0, 1000, nil, FAR_AWAY)
  power_at(FAR_AWAY[1] - 2, FAR_AWAY[2] - 6)
  local changing, changing_source = rig(400)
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

  local distant, distant_source = rig(100)
  at(4 * SETTLED + 45, function()
    player.exit_remote_view()
    player.teleport({ 0, 0 }, game.surfaces[1])
  end)
  at(4 * SETTLED + 60, function()
    fill(distant_source, 1, 1, IRON, 700)
  end)
  at(4 * SETTLED + 75, function()
    equal(shown(distant).lights, 10, "a gauge on another surface is left alone")
    player.set_controller({
      type = defines.controllers.remote,
      position = FIELD,
      surface = surface,
    })
    player.zoom = 0.3
  end)
  at(4 * SETTLED + 90, function()
    equal(shown(distant).lights, 70, "until somebody looks there in the remote view")
  end)
end
