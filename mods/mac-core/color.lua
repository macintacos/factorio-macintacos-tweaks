--- Colors, in the forms the game takes them: { r, g, b } or { r = , g = , b = }, from 0 to 1 or from 0 to 255.

local colors = {}

--- The three channels of a color, from 0 to 1.
---@param color Color
---@return float r
---@return float g
---@return float b
function colors.channels(color)
  local r, g, b =
    color.r or color[1] or 0, color.g or color[2] or 0, color.b or color[3] or 0
  local a = color.a or color[4] or 1
  if math.max(r, g, b, a) > 1 then
    return r / 255, g / 255, b / 255
  end
  return r, g, b
end

return colors
