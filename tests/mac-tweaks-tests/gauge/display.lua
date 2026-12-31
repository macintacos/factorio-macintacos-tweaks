-- Tests of what a gauge shows: its level, lights, slider, arrows and status.

local make_field = require("__mac-tweaks-tests__.gauge.field")
local bands = require("__mac-level-gauge__.scripts.bands")
local settings = require("__mac-level-gauge__.scripts.settings")

local RED = defines.wire_connector_id.circuit_red
local GREEN = defines.wire_connector_id.circuit_green

return function(env)
  local check, equal, at = env.check, env.equal, env.at
  local field = make_field(env)
  local IRON, SETTLED = field.IRON, field.SETTLED
  local rig, source, connect, fill, reload, shown, status =
    field.rig,
    field.source,
    field.connect,
    field.fill,
    field.reload,
    field.shown,
    field.status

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
      if case[5] then
        equal(now.lamp_color, case[5], name .. ": color of the lamp")
      end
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

  -- Setting it up while it shows something ------------------------------------------------------------------------------
  -- Somebody drags a slider in its window, so the settings change every other tick.
  local dragged = rig(800)
  local fewest = 100
  for tick = SETTLED, SETTLED + 40, 2 do
    at(tick, function()
      reload(dragged)
    end)
    at(tick + 1, function()
      fewest = math.min(fewest, shown(dragged).lights)
    end)
  end
  at(SETTLED + 42, function()
    equal(fewest, 80, "stays lit while its settings change")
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

  -- One change in every other round of readings, as with a train that unloads now and then.
  local bursts, bursts_source = rig(100)
  local gaps = 0
  for step = 0, 4 do
    at(SETTLED + step * 80, function()
      fill(bursts_source, 1, 1, IRON, 150 + step * 50)
    end)
  end
  for tick = SETTLED + 81, SETTLED + 320, 10 do
    at(tick, function()
      gaps = gaps + (shown(bursts).arrows and 0 or 1)
    end)
  end
  at(SETTLED + 321, function()
    equal(gaps, 0, "the arrows keep running when things arrive in bursts")
  end)

  -- Counting backwards, the level rises while the amount falls.
  local backwards, backwards_source = rig(600, 1000, 0)
  for step = 1, 40 do
    at(SETTLED + step * 5, function()
      fill(backwards_source, 1, 1, IRON, 600 - step * 5)
    end)
  end
  at(SETTLED + 190, function()
    local now = shown(backwards)
    equal(now.arrows, true, "arrows while an amount falls that is counted backwards")
    check(now.arrow_offsets[1] > now.arrow_offsets[2], "arrows that run upwards for it")
  end)

  -- Filling the other way round -----------------------------------------------------------------------------------------
  for name, direction in pairs(defines.direction) do
    if direction % 4 == 0 then
      local reversed, its_source = rig(200, 0, 1000, direction)
      local config = field.config_of(reversed)
      config.is_reversed = true
      settings.write(reversed, config)
      reload(reversed)
      at(SETTLED, function()
        local now = shown(reversed)
        equal(now.lights, 20, name .. ", reversed: lights")
        equal(now.color, "red", name .. ", reversed: color")
        check(math.abs(now.slider - 0.8) < 0.005, name .. ", reversed: slider")
        check(
          math.abs(now.lit_from - 0.8) < 0.001 and math.abs(now.lit_to - 1) < 0.001,
          name .. ", reversed: is lit from the other end"
        )
        equal(
          table.concat(now.tag_levels, " "),
          "100 70 30",
          name .. ", reversed: the tags are where the levels start"
        )
        equal(now.lamp_end, name, name .. ", reversed: the lamp stays where it is")
      end)
      for step = 1, 40 do
        at(SETTLED + step * 5, function()
          fill(its_source, 1, 1, IRON, 200 + step * 5)
        end)
      end
      at(SETTLED + 190, function()
        local offsets = shown(reversed).arrow_offsets
        check(offsets[1] > offsets[2], name .. ", reversed: arrows towards the full end")
      end)
    end
  end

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
end
