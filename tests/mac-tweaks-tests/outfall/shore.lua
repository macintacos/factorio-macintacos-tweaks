-- What the tests of the offshore outfall share: patches of shore, and outfalls to put there.

local OUTFALL = "mac-offshore-outfall"
local DIRECTIONS = {
  north = { defines.direction.north, 0, -1 },
  east = { defines.direction.east, 1, 0 },
  south = { defines.direction.south, 0, 1 },
  west = { defines.direction.west, -1, 0 },
}
local LAND = prototypes.tile["grass-1"] and "grass-1" or "landfill"
local TAG = "mac-offshore-outfall-latch"
local A = { type = "virtual", name = "signal-A" }

return function(env)
  local surface = env.surface
  local next_site = 0
  -- A 16x16 patch of land with `tile` covering the half that `direction` faces. Returns the outfall's position.
  local function site(tile, direction)
    local origin_x, origin_y =
      (next_site % 24) * 20 - 240, math.floor(next_site / 24) * 20 - 200
    next_site = next_site + 1
    local facing, tiles = DIRECTIONS[direction], {}
    for x = -8, 7 do
      for y = -8, 7 do
        local ahead = x * facing[2] + y * facing[3]
        tiles[#tiles + 1] =
          { name = ahead > 0 and tile or LAND, position = { origin_x + x, origin_y + y } }
      end
    end
    surface.set_tiles(tiles, false)
    -- The middle of its four tiles, the front two on the shore.
    return {
      x = origin_x + 0.5 + 0.5 * math.abs(facing[3]) - 0.5 * facing[2],
      y = origin_y + 0.5 + 0.5 * math.abs(facing[2]) - 0.5 * facing[3],
    },
      facing
  end

  local function place(tile, direction, fluid, extra)
    local position, facing = site(tile, direction)
    local args = {
      name = OUTFALL,
      position = position,
      direction = facing[1],
      force = "player",
      raise_built = true,
    }
    local powered = not (extra and extra.unpowered)
    for key, value in pairs(extra or {}) do
      if key ~= "unpowered" and key ~= "inlet" then
        args[key] = value
      end
    end
    local inlet = extra and extra.inlet or -0.5
    if fluid then
      local source = surface.create_entity({
        name = "infinity-pipe",
        force = "player",
        position = {
          position.x - 1.5 * facing[2] + inlet * math.abs(facing[3]),
          position.y - 1.5 * facing[3] + inlet * math.abs(facing[2]),
        },
      })
      source.set_infinity_pipe_filter({ name = fluid, percentage = 1, mode = "at-least" })
    end
    local outfall = surface.create_entity(args)
    if
      outfall
      and outfall.valid
      and outfall.name == OUTFALL
      and outfall.electric_buffer_size
      and powered
    then
      surface.create_entity({
        name = "electric-energy-interface",
        position = {
          position.x - facing[2] * 4 + facing[3] * 3,
          position.y - facing[3] * 4 + facing[2] * 3,
        },
        force = "player",
      })
      surface.create_entity({
        name = "substation",
        position = {
          position.x - facing[2] * 3 - facing[3] * 3,
          position.y - facing[3] * 3 - facing[2] * 3,
        },
        force = "player",
      })
    end
    return outfall, position, facing
  end

  -- An outfall on water that starts with these latch settings, built from a ghost. It faces north unless told otherwise.
  local function latched(config, direction)
    local ghost, position, facing = place("water", direction or "north", nil, {
      name = "entity-ghost",
      inner_name = OUTFALL,
      tags = { [TAG] = config },
    })
    local _, outfall = ghost.revive({ raise_revive = true })
    return outfall, position, facing
  end

  local RED = defines.wire_connector_id.circuit_red
  local function wired_signal(outfall, position, facing, wire)
    local combinator = surface.create_entity({
      name = "constant-combinator",
      position = {
        position.x - facing[2] * 2 + facing[3] * 2,
        position.y - facing[3] * 2 + facing[2] * 2,
      },
      force = "player",
    })
    combinator
      .get_wire_connector(wire or RED, true)
      .connect_to(outfall.get_wire_connector(wire or RED, true))
    local section = combinator.get_or_create_control_behavior().get_section(1)
    return function(name, value)
      section.set_slot(
        1,
        { value = { type = "virtual", name = name, quality = "normal" }, min = value }
      )
    end
  end

  return {
    site = site,
    place = place,
    latched = latched,
    wired_signal = wired_signal,
    DIRECTIONS = DIRECTIONS,
    LAND = LAND,
    A = A,
    LATCH = {
      enabled = true,
      set = { signal = A, comparator = ">", constant = 100 },
      reset = { signal = A, comparator = "<", constant = 20 },
    },
    TAG = TAG,
  }
end
