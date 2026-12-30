--- Sprite sheets, described by the sprites.lua that the art scripts write.

local sprites = {}

---@class SheetSize
---@field width integer
---@field height integer
---@field frame_count integer
---@field line_length integer
---@field scale double
---@field shift Vector

--- Returns a function that builds the sprite or animation for a sheet, with any extra properties on top.
---@param folder string where the sheets are, such as "__mac-level-gauge__/graphics/"
---@param sizes table<string, SheetSize>
---@param priority data.SpritePriority
---@return fun(name: string, extra?: table): table
function sprites.sheets(folder, sizes, priority)
  return function(name, extra)
    local sheet = table.deepcopy(sizes[name])
    sheet.filename = folder .. name .. ".png"
    sheet.priority = priority
    for key, value in pairs(extra or {}) do
      sheet[key] = value
    end
    return sheet
  end
end

return sprites
