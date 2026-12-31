-- Tests of the gauges in blueprints/, and of what the requesters there ask for. Players keep those strings, so every later
-- gauge has to understand them.

---@diagnostic disable-next-line: unresolved-require -- `mise run test` writes this mod
local strings = require("__mac-tweaks-test-blueprints__.strings")
local settings = require("__mac-level-gauge__.scripts.settings")

local GAUGE = "mac-level-gauge"

-- The settings of the gauge at each station. The one across the track has the same.
local EXPECTED = {
  ["Cybersyn Provider 1-2"] = "item parameter-0 from 0 to 57600, signal-red 0%, signal-yellow 14%, signal-green 50%",
  ["Cybersyn Requester 1-2"] = "item parameter-0 from -38400 to 0, signal-red 0%, signal-yellow 30%, signal-green 70%",
  ["Cybersyn Fluid Provider 1-2"] = "fluid parameter-0 from 0 to 200000, signal-red 0%, signal-yellow 50%, signal-green 80%",
  ["Cybersyn Fluid Requester 1-2"] = "fluid parameter-0 from -200000 to 0, signal-red 0%, signal-yellow 30%, signal-green 70%",
}

local function describe(config)
  local signal = config.signal or {}
  local parts = {
    ("%s %s from %d to %d"):format(signal.type, signal.name, config.empty, config.full),
  }
  if config.is_reversed then
    parts[#parts + 1] = "reversed"
  end
  for _, band in ipairs(config.bands) do
    parts[#parts + 1] = ("%s %d%%"):format(band.signal and band.signal.name, band.from)
  end
  return table.concat(parts, ", ")
end

-- After the first character, a string is packed JSON.
local function unpack_string(text)
  local json = helpers.decode_string(text:sub(2)) --[[@as string]]
  return helpers.json_to_table(json) --[[@as table]]
end

--- What a requester asks for once the player has filled in the parameters.
local function requested_amount(blueprint, variables)
  local combinator_count = 0
  for _, entity in pairs(blueprint.entities) do
    if entity.name == "constant-combinator" then
      for _, filter in pairs(entity.control_behavior.sections.sections[1].filters) do
        if filter.name == "parameter-0" then
          combinator_count = filter.count
        end
      end
    end
  end

  -- The game replaces a number that has a formula wherever the blueprint uses it.
  for _, parameter in pairs(blueprint.parameters) do
    if parameter.formula and tonumber(parameter.number) == combinator_count then
      return -helpers.evaluate_expression(parameter.formula, variables)
    end
  end
  return -combinator_count
end

--- What the boxes and tanks of a station hold.
local function capacity(blueprint, stack_size)
  local total = 0 ---@type number
  for _, entity in pairs(blueprint.entities) do
    local prototype = prototypes.entity[entity.name]
    if prototype.type == "container" then
      total = total + prototype.get_inventory_size(defines.inventory.chest) * stack_size
    elseif prototype.type == "storage-tank" then
      total = total + prototype.fluid_capacity
    end
  end
  return total
end

return function(env)
  local equal, surface = env.equal, env.surface

  local function build(blueprint)
    local ghosts = blueprint.build_blueprint({
      surface = surface,
      force = "player",
      position = { 0, 0 },
      build_mode = defines.build_mode.forced,
    })

    local gauges = {}
    for _, ghost in pairs(ghosts) do
      if ghost.ghost_name == GAUGE then
        local _, gauge = ghost.revive({ raise_revive = true })
        gauges[#gauges + 1] = gauge
      end
    end
    return ghosts, gauges
  end

  local function destroy(entities)
    for _, entity in pairs(entities) do
      -- The ghost of a gauge is gone once the gauge is built.
      if entity.valid then
        entity.destroy()
      end
    end
  end

  local function check_blueprints(stack, file)
    if stack.is_blueprint_book then
      local pages = stack.get_inventory(defines.inventory.item_main)
      for index = 1, #pages do
        check_blueprints(pages[index], file)
      end
      return
    end

    local name = file .. ", " .. stack.label
    local ghosts, gauges = build(stack)
    equal(#gauges, 1, name .. ": has one gauge")
    local config = gauges[1] and settings.read(gauges[1])
    equal(
      config and describe(config),
      EXPECTED[stack.label:gsub(" Opposite$", "")],
      name .. ": the gauge has its settings"
    )

    if stack.label:find("Requester") then
      -- Only the exported string holds the formulas of the parameters.
      local blueprint = unpack_string(stack.export_stack()).blueprint
      -- A low train limit (n) must not make the station ask for less.
      equal(
        requested_amount(blueprint, { p0_s = 50, n = 1 }),
        capacity(blueprint, 50),
        name .. ": asks for as much as its boxes or tanks hold"
      )
    end

    -- The next blueprint is built in the same place.
    destroy(ghosts)
    destroy(gauges)
  end

  local stack = game.create_inventory(1)[1]
  for file, text in pairs(strings) do
    -- A string only goes into the kind of item that it was exported from.
    local _, exported = next(unpack_string(text))
    stack.set_stack(exported.item)
    equal(stack.import_stack(text), 0, file .. ": the game imports it without errors")
    check_blueprints(stack, file)
  end
end
