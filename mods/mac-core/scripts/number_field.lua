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

--- Whether somebody may still be typing: the text already comes to this number, or can't be read yet.
---@param field LuaGuiElement
---@param number number
---@param read fun(text: string): number? what a text counts as, or nil if it can't be read
---@return boolean
function number_field.is_draft(field, number, read)
  local typed = read(field.text)
  return typed == nil or typed == number
end

--- Writes a whole number out, and takes the red away.
---@param field LuaGuiElement
---@param number number
function number_field.show(field, number)
  local text = string.format("%.0f", number)
  if field.text ~= text then
    field.text = text
  end
  number_field.mark(field, true)
end

return number_field
