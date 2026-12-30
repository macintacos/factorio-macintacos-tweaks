-- Runs the suites named in script.test_arg, separated by spaces, then ends the game. `mise run test` picks the mods and
-- the suites that go with them.

local wanted = script.test_arg
if not wanted then
  return
end

-- The files of each suite.
local SUITES = {
  core = { "core" },
  tabs = { "tabs" },
  outfall = {
    "outfall.machine",
    "outfall.latch",
    "outfall.settings",
    "outfall.undo",
    "outfall.old_saves",
  },
  gauge = {
    "gauge.display",
    "gauge.screens",
    "gauge.building",
    "gauge.settings",
    "gauge.blueprints",
    "gauge.window",
  },
  upgrade = { "upgrade" },
}

---@type { name: string, run: fun(env: table) }[]
local files = {}
for name in wanted:gmatch("%S+") do
  for _, file in ipairs(SUITES[name] or error("there is no suite " .. name)) do
    files[#files + 1] = { name = file, run = require("__mac-tweaks-tests__." .. file) }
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

-- What the current file wants to do later, by the number of ticks after its start.
local steps, last_step = {}, 0
local planned, done = 0, 0

local function at(tick, step)
  planned = planned + 1
  steps[tick] = steps[tick] or {}
  table.insert(steps[tick], step)
  last_step = math.max(last_step, tick)
end

-- A surface of its own, and a player without a window.
local function prepare_field(name)
  local player = game.players[1]
  local surface = game.create_surface("mac-tweaks-tests-" .. name)
  surface.generate_with_lab_tiles = true
  surface.request_to_generate_chunks({ 0, 0 }, 16)
  surface.request_to_generate_chunks({ 1000, 1000 }, 1)
  surface.force_generate_chunk_requests()

  player.opened = nil
  player.force.character_reach_distance_bonus = 2000
  player.force.create_ghost_on_entity_death = true
  -- The suites put water where they like, which a character wouldn't survive.
  player.set_controller({ type = defines.controllers.god })
  player.teleport({ -245, -205 }, surface)
  return surface, player
end

local current, start, checks_before = 0, 0, 0

local function start_next(tick)
  current, start, checks_before = current + 1, tick, checks
  steps, last_step, planned, done = {}, 0, 0, 0
  local file = files[current]
  local surface, player = prepare_field(file.name)
  file.run({ check = check, equal = equal, at = at, surface = surface, player = player })
end

script.on_event(defines.events.on_tick, function(event)
  if current == 0 then
    start_next(event.tick)
  end

  local now = event.tick - start
  for _, step in ipairs(steps[now] or {}) do
    step()
    done = done + 1
  end
  if now <= last_step then
    return
  end

  local name = files[current].name
  check(checks > checks_before, name .. " checks something")
  -- Half a tick never comes, and neither does one that has passed.
  equal(done, planned, "steps that ran in " .. name)
  if files[current + 1] then
    start_next(event.tick)
  else
    log(("RESULT %d checks, %d failed"):format(checks, failures))
    script.finish_test(failures == 0)
  end
end)
