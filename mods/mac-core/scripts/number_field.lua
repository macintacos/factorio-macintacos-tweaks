--- Text fields for a number.

local number_field = {}

local VALID, INVALID = "textbox", "invalid_value_textfield"

--- Styles a field, red if it holds something that isn't a number. The field's tags say how wide it is.
---@param field LuaGuiElement
---@param is_valid boolean
function number_field.mark(field, is_valid)
  local name = is_valid and VALID or INVALID
  if field.style.name ~= name then
    field.style = name
  end
  local style = field.style --[[@as LuaStyle]]
  style.width = field.tags.width --[[@as int32]]
  style.horizontal_align = "center"
end

return number_field
