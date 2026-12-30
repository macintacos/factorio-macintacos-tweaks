-- Which gauges are on somebody's screen. Only those are worth any work, and a base can have hundreds more.

local screens = {}

-- Gauges are filed by square areas this many tiles wide. Areas count as visible from this far outside the screen, which
-- leaves time to notice that a player walks towards them.
local AREA, MARGIN = 32, 10
local AREA_KEYS = 0x10000
local TILE_PIXELS = 32

-- storage.areas[surface_index][area][unit_number] = record    all gauges by place, see area_key
-- storage.views    the areas on the screens when they were last checked: four numbers and the surface for every view, one
--                  after the other

--- Starts without any gauges.
function screens.reset()
  storage.areas, storage.views = {}, {}
end

local function area_key(x, y)
  return x * AREA_KEYS + y
end

--- Notes where a gauge is. Has to be called again when it moves.
---@param record GaugeRecord
function screens.add(record)
  local position, surface_index = record.entity.position, record.entity.surface_index
  local key = area_key(math.floor(position.x / AREA), math.floor(position.y / AREA))
  if record.area == key and record.surface_index == surface_index then
    return
  end
  local areas = storage.areas
  if record.area then
    areas[record.surface_index][record.area][record.unit_number] = nil
  end
  record.area, record.surface_index = key, surface_index
  areas[surface_index] = areas[surface_index] or {}
  areas[surface_index][key] = areas[surface_index][key] or {}
  areas[surface_index][key][record.unit_number] = record
  -- Unlike anything a look can find, so the next one counts this gauge in.
  storage.views = { false }
end

---@param record GaugeRecord
function screens.remove(record)
  local areas = storage.areas[record.surface_index]
  areas[record.area][record.unit_number] = nil
  if not next(areas[record.area]) then
    areas[record.area] = nil
  end
end

-- Lists the areas on all screens, in the form of storage.views.
local function views()
  local list, count = {}, 0
  for _, player in pairs(game.connected_players) do
    -- The map only shows icons.
    if player.render_mode ~= defines.render_mode.chart then
      local position, resolution = player.position, player.display_resolution
      local tiles = 1 / (2 * TILE_PIXELS * player.zoom)
      local across, down =
        resolution.width * tiles + MARGIN, resolution.height * tiles + MARGIN
      list[count + 1] = math.floor((position.x - across) / AREA)
      list[count + 2] = math.floor((position.y - down) / AREA)
      list[count + 3] = math.floor((position.x + across) / AREA)
      list[count + 4] = math.floor((position.y + down) / AREA)
      list[count + 5] = player.surface_index
      count = count + 5
    end
  end
  for _, entity in pairs(storage.viewers) do
    -- An open window has a live picture of its gauge, wherever the player looks.
    local record = entity.valid
      and entity.unit_number
      and storage.gauges[entity.unit_number]
    if record then
      local position = entity.position
      local x, y = math.floor(position.x / AREA), math.floor(position.y / AREA)
      list[count + 1], list[count + 2], list[count + 3], list[count + 4], list[count + 5] =
        x, y, x, y, record.surface_index
      count = count + 5
    end
  end
  return list, count
end

--- Finds the gauges on all screens.
---@return table<uint64, GaugeRecord>? seen by unit number, or nil if the screens show the same areas as last time
function screens.look()
  local list, count = views()
  local old = storage.views
  local changed = count ~= #old
  for index = 1, count do
    changed = changed or list[index] ~= old[index]
  end
  if not changed then
    return nil
  end
  storage.views = list

  local seen = {}
  for index = 1, count, 5 do
    local areas = storage.areas[list[index + 4]]
    if areas then
      for x = list[index], list[index + 2] do
        for y = list[index + 1], list[index + 3] do
          for unit_number, record in pairs(areas[area_key(x, y)] or {}) do
            seen[unit_number] = record
          end
        end
      end
    end
  end
  return seen
end

return screens
