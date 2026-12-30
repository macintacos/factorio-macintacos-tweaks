-- Runs the tests of the mods that are active, then ends the game. `mise run test` picks the mods and passes what to test
-- in script.test_arg: "mods" for the mods themselves, or "upgrade" for a save from before they were separate mods.

if not script.test_arg then
  return
end

local suites = {}
if script.test_arg == "upgrade" then
  suites = { require("__mac-tweaks-tests__.upgrade") }
else
  for mod, suite in pairs({
    ["mac-crafting-tabs"] = "tabs",
    ["mac-offshore-outfall"] = "outfall",
    ["mac-level-gauge"] = "gauge",
  }) do
    if script.active_mods[mod] then
      suites[#suites + 1] = require(suite)
    end
  end
end

local failures, checks = 0, 0

local function check(ok, message)
  checks = checks + 1
  if not ok then
    failures = failures + 1
    log("FAIL " .. message)
  end
end

local function equal(actual, expected, message)
  check(
    actual == expected,
    message .. ": expected " .. serpent.line(expected) .. ", got " .. serpent.line(actual)
  )
end

-- What the suites want to do later, by the number of ticks after the start.
local steps, last_step = {}, 0
local planned, done = 0, 0

local function at(tick, step)
  planned = planned + 1
  steps[tick] = steps[tick] or {}
  table.insert(steps[tick], step)
  last_step = math.max(last_step, tick)
end

local function prepare_field()
  local player = game.players[1]
  local surface = game.create_surface("mac-tweaks-tests")
  surface.generate_with_lab_tiles = true
  surface.request_to_generate_chunks({ 0, 0 }, 16)
  surface.request_to_generate_chunks({ 1000, 1000 }, 1)
  surface.force_generate_chunk_requests()

  player.force.character_reach_distance_bonus = 2000
  player.force.create_ghost_on_entity_death = true
  -- The suites put water where they like, which a character wouldn't survive.
  player.set_controller({ type = defines.controllers.god })
  player.teleport({ -245, -205 }, surface)
  return surface, player
end

local start = nil

script.on_event(defines.events.on_tick, function(event)
  if not start then
    start = event.tick
    local surface, player = prepare_field()
    for _, suite in ipairs(suites) do
      suite({ check = check, equal = equal, at = at, surface = surface, player = player })
    end
  end

  local now = event.tick - start
  for _, step in ipairs(steps[now] or {}) do
    step()
    done = done + 1
  end
  if now > last_step then
    -- Half a tick never comes, and neither does one that has passed.
    equal(done, planned, "steps that ran")
    log(("RESULT %d checks, %d failed"):format(checks, failures))
    script.finish_test(checks > 0 and failures == 0)
  end
end)
