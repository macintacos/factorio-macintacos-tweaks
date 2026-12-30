local constants = {
  entity = "mac-offshore-outfall",
  category = "mac-offshore-outfall",
  -- How many pumps one outfall is worth, in flow and in power.
  pumps = 2,
  -- How long a batch takes. Short ones let the outfall follow the supply closely. With one tick, the game would never see
  -- it working.
  batch_ticks = 3,
  -- How many states of the graphics bridge the wait for more fluid after the first one, and how long each of them takes.
  waits = 26,
  ticks_per_state = 2,
  -- One hidden recipe per natural fluid: prefix .. fluid name.
  recipe_prefix = "mac-outfall-",
  -- Key for the latch settings in blueprint and ghost tags.
  tag = "mac-offshore-outfall-latch",
  directions = {
    [defines.direction.north] = "north",
    [defines.direction.east] = "east",
    [defines.direction.south] = "south",
    [defines.direction.west] = "west",
  },
}

--- The animation of a part of the falling fluid.
---@param part "jet"|"glow"|"foam"
---@param fluid string
---@param direction defines.direction
---@return string
function constants.falling(part, fluid, direction)
  return ("mac-outfall-%s-%s-%s"):format(part, constants.directions[direction], fluid)
end

return constants
