-- The levels a player sets up. The code calls them bands, to tell them from the level that the gauge shows.

local constants = require("__mac-level-gauge__.constants")

local bands = {}

--- The nearest percentage at which a band can start.
---@param number number
---@return integer
function bands.percentage(number)
  return math.max(0, math.min(100, math.floor(number + 0.5)))
end

--- The band whose color shows at a level: the highest threshold it has reached. Nil below all of them.
---@param config GaugeConfig
---@param level number 0 where the gauge is empty, 1 where it is full
---@return integer? index
function bands.at(config, level)
  local best = nil
  for index, band in ipairs(config.bands) do
    -- A hair of tolerance, so that a third of 300 counts as having reached a third.
    if
      band.color
      and level * 100 + 1e-6 >= band.from
      and (not best or band.from >= config.bands[best].from)
    then
      best = index
    end
  end
  return best
end

-- Of two levels at the same percentage the later one is on top, and the other one never shows.
---@param list GaugeBand[]
local function is_below(list, a, b)
  return list[a].from < list[b].from or (list[a].from == list[b].from and a < b)
end

--- The next band below and the next one above, whatever order they are in.
---@param config GaugeConfig
---@param index integer
---@return integer? below
---@return integer? above
function bands.neighbors(config, index)
  local list, below, above = config.bands, nil, nil
  for other in ipairs(list) do
    if other ~= index then
      if is_below(list, other, index) then
        below = (not below or is_below(list, below, other)) and other or below
      else
        above = (not above or is_below(list, other, above)) and other or above
      end
    end
  end
  return below, above
end

--- Puts the bands in order, lowest first.
---@param config GaugeConfig
---@return integer[] places the new place of each
---@return boolean moved whether any of them is in another place now
function bands.sort(config)
  local list, order, places, moved = config.bands, {}, {}, false
  for index in ipairs(list) do
    order[index] = index
  end
  table.sort(order, function(a, b)
    return is_below(list, a, b)
  end)
  config.bands = {}
  for place, index in ipairs(order) do
    config.bands[place], places[index] = list[index], place
    moved = moved or place ~= index
  end
  return places, moved
end

-- What to call a level: how full things are in the middle of it. A level that covers a lot gets one of the simpler names.
local WIDE = 20
local NAMES = {
  wide = {
    { 30, "low" },
    { 45, "fairly-low" },
    { 55, "half-full" },
    { 70, "fairly-high" },
    { 100, "high" },
  },
  narrow = {
    { 10, "nearly-empty" },
    { 20, "very-low" },
    { 30, "low" },
    { 42, "fairly-low" },
    { 48, "under-half" },
    { 53, "half-full" },
    { 58, "over-half" },
    { 70, "fairly-high" },
    { 80, "high" },
    { 90, "very-high" },
    { 100, "nearly-full" },
  },
}

--- The name of a band, as in the locale file after "level-".
---@param config GaugeConfig
---@param index integer
---@return string
function bands.name(config, index)
  local _, above = bands.neighbors(config, index)
  local from = config.bands[index].from
  local to = above and config.bands[above].from or 100
  if above and from == to then
    return "never"
  elseif to - from > 90 then
    return "any"
  end
  for _, name in ipairs(NAMES[to - from > WIDE and "wide" or "narrow"]) do
    if (from + to) / 2 < name[1] then
      return name[2]
    end
  end
  return "full"
end

--- Where a new band goes right above this one, or below all of them for 0. Nil if there is no room. The bands have to be
--- in order.
---@param config GaugeConfig
---@param index integer
---@return integer? from the percentage
---@return integer? room
function bands.gap(config, index)
  local below, above = config.bands[index], config.bands[index + 1]
  if #config.bands >= constants.max_levels then
    return nil
  elseif not below then
    if above and above.from == 0 then
      return nil
    end
    return 0, above and above.from or 100
  end
  local room = (above and above.from or 100) - below.from
  if room < 2 then
    return nil
  end
  return below.from + math.floor(room / 2), room
end

--- The place with the most room, for bands.gap. Nil if there is no room anywhere.
---@param config GaugeConfig
---@return integer? index
function bands.widest_gap(config)
  local best, most = nil, 0
  for index = #config.bands, 0, -1 do
    local _, room = bands.gap(config, index)
    if room and room > most then
      best, most = index, room
    end
  end
  return best
end

return bands
