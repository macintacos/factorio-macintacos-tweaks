-- The window of a gauge. It replaces the one of the constant combinator the gauge is made from.
--
-- On the left a live view of the gauge, on the right its settings. Changes apply at once, as in the game's own windows.

local feedback = require("__mac-core__.scripts.feedback")
local signals = require("__mac-core__.scripts.signals")
local constants = require("__mac-level-gauge__.constants")
local bands = require("__mac-level-gauge__.scripts.bands")
local palette = require("__mac-level-gauge__.scripts.palette")
local settings = require("__mac-level-gauge__.scripts.settings")
local edit = require("__mac-level-gauge__.scripts.window.edit")
local layout = require("__mac-level-gauge__.scripts.window.layout")
local numbers = require("__mac-level-gauge__.scripts.window.numbers")

local window = {}

local DARK = { 0.1, 0.1, 0.1 }
local VALID_FIELD, INVALID_FIELD = "textbox", "invalid_value_textfield"
-- Sizes to work out how much of the screen the window needs, without the interface scale.
local ROW_HEIGHT, CHOOSER_HEIGHT, SPARE_HEIGHT = 42, 232, 302

local function frame_of(player)
  local frame = player.gui.screen[layout.FRAME]
  return frame and frame.valid and frame or nil
end

local function content_of(frame)
  return frame.body.panel.scroll.content
end

-- Red while it holds something that isn't a number. A new style resets the rest.
local function mark_field(field, is_valid)
  field.style = is_valid and VALID_FIELD or INVALID_FIELD
  local style = field.style --[[@as LuaStyle]]
  style.width = field.tags.width --[[@as int32]]
  style.horizontal_align = "center"
end

-- Colors the swatch, and puts a yellow frame around it if it is the chosen one.
local function show_swatch(button, style, color, is_chosen)
  style = is_chosen and style .. "_chosen" or style
  if button.style.name ~= style then
    button.style = style
  end
  button.color.style.color = color or DARK
end

--- Opens the window of a gauge or ghost.
---@param player LuaPlayer
---@param entity LuaEntity
---@param config GaugeConfig
---@param record? GaugeRecord nil for a ghost
function window.open(player, entity, config, record)
  window.close(player)
  local frame = layout.build(player, entity)
  window.refresh(player, config, record)
  player.opened = frame
end

---@param player LuaPlayer
function window.close(player)
  local frame = frame_of(player)
  if frame then
    frame.destroy()
  end
end

--- Whether an element is a part of a gauge's window.
---@param element? LuaGuiElement
---@return boolean
function window.is_ours(element)
  return element ~= nil and element.valid and element.tags.mac_gauge ~= nil
end

--- Whether an element is a gauge's window itself.
---@param element? LuaGuiElement
---@return boolean
function window.is_window(element)
  return element ~= nil and element.valid and element.name == layout.FRAME
end

-- Showing ------------------------------------------------------------------------------------------------------------

local function name_of(signal)
  local prototype = signals.prototype(signal)
  return prototype and prototype.localised_name or signal.name
end

--- Shows what the gauge measures at the moment.
---@param player LuaPlayer
---@param record? GaugeRecord
function window.show_level(player, record)
  local frame = frame_of(player)
  if not frame then
    return
  end
  local header = frame.body.panel.header
  local lines = header.lines
  local status, amount = record and record.entity.custom_status, record and record.amount
  -- While the gauge shows something, the dot has the color of its pixels.
  local band = record and record.level and bands.at(record.config, record.level)
  lines.dot.lit.visible, lines.dot.diode.visible = band ~= nil, band == nil
  if band then
    lines.dot.lit.style.color = record.config.bands[band].color
  end
  lines.dot.diode.sprite = status and not record.level and "utility/status_not_working"
    or "utility/status_inactive"
  if not status then
    lines.status.caption = { "mac-gauge.ghost" }
  else
    lines.status.caption = record.level and { "mac-gauge.level-now", status.label }
      or status.label
  end
  lines.amount.visible = amount ~= nil
  if amount then
    lines.amount.caption = {
      "mac-gauge.amount-now",
      name_of(record.config.signal),
      numbers.with_commas(amount),
    }
  end
  header.style.height = amount and 60 or 36
end

local function show_number(field, number, typing_in)
  if field == typing_in then
    return
  end
  local text = string.format("%.0f", number)
  if field.text ~= text then
    field.text = text
  end
  if field.style.name ~= VALID_FIELD or field.style.horizontal_align ~= "center" then
    mark_field(field, true)
  end
end

local function show_levels(content, config, chosen, typing_in)
  local rows, count = content.levels, #config.bands
  for band, light in ipairs(config.bands) do
    show_swatch(rows["swatch" .. band], layout.SWATCH, light.color, band == chosen)
    rows["name" .. band].caption = { "mac-gauge.level-" .. bands.name(config, band) }
    rows["slider" .. band].slider_value = light.from
    show_number(rows["from" .. band], light.from, typing_in)
    rows["amount" .. band].caption =
      { "mac-gauge.amount", numbers.with_commas(settings.amount(config, light.from)) }
    local insert, has_room = rows["insert" .. band], bands.gap(config, band) ~= nil
    insert.enabled = has_room
    insert.tooltip = has_room and { "mac-gauge.insert-tooltip" }
      or { "mac-gauge.insert-full-tooltip" }
  end
  local has_room = count < constants.max_levels
  content.add_level.enabled = has_room
  content.add_level.tooltip = has_room and { "mac-gauge.add-tooltip" }
    or { "mac-gauge.add-full-tooltip", tostring(constants.max_levels) }
end

local function show_chooser(chooser, config, chosen, typing_in)
  chooser.visible = chosen ~= nil
  if not chosen then
    return
  end
  local light = config.bands[chosen]
  local color = light.color or { r = 0, g = 0, b = 0 }
  chooser.heading.caption = {
    "mac-gauge.chooser",
    { "mac-gauge.level-" .. bands.name(config, chosen) },
    tostring(light.from),
  }
  local is_preset = false
  for index, entry in ipairs(palette.entries) do
    local preset = palette.color(entry)
    local is_chosen = preset ~= nil and palette.same(preset, color)
    is_preset = is_preset or is_chosen
    show_swatch(
      chooser.palette["preset" .. index],
      layout.SMALL_SWATCH,
      preset,
      is_chosen
    )
  end
  for _, channel in ipairs(layout.CHANNELS) do
    local value = math.floor((color[channel] or 0) * 255 + 0.5)
    chooser.rows["slider_" .. channel].slider_value = value
    show_number(chooser.rows["field_" .. channel], value, typing_in)
  end
  chooser.same.signal.elem_value = not is_preset and not light.custom and light.signal
    or nil
end

-- A window that grew moves up as far as it has to.
local function keep_on_screen(player, frame, count, has_chooser)
  local location, scale, screen =
    frame.location, player.display_scale, player.display_resolution
  local height = SPARE_HEIGHT
    + frame.body.tags.extra_height
    + count * ROW_HEIGHT
    + (has_chooser and CHOOSER_HEIGHT or 0)
  local lowest = math.max(0, math.floor(screen.height - height * scale))
  if location and location.y > lowest then
    frame.location = { x = location.x, y = lowest }
  end
end

--- Shows the settings of a gauge.
---@param player LuaPlayer
---@param config GaugeConfig
---@param record? GaugeRecord nil for a ghost
---@param typing_in? LuaGuiElement the text field somebody is typing in at the moment, which is left alone
function window.refresh(player, config, record, typing_in)
  local frame = frame_of(player)
  if not frame then
    return
  end
  local content = content_of(frame)
  local chooser, count = content.chooser, #config.bands
  content.reading.measured.elem_value = config.signal
  for _, name in ipairs(layout.ENDS) do
    local field, result =
      content.reading.ends[name], content.reading.ends[name .. "_result"]
    show_number(field, config[name], typing_in)
    result.caption = tonumber(field.text) == config[name] and ""
      or { "mac-gauge.in-effect", numbers.with_commas(config[name]) }
  end
  if content.levels.tags.count ~= count then
    layout.build_rows(content.levels, count)
  end
  -- The number of levels the choice was made for. If another player added or removed some, it means a different one now.
  local chosen = chooser.tags.count == count
      and config.bands[chooser.tags.band or 0]
      and chooser.tags.band
    or nil
  local has_grown = frame.tags.count ~= count or (chosen ~= nil and not chooser.visible)
  show_levels(content, config, chosen, typing_in)
  show_chooser(chooser, config, chosen, typing_in)
  if has_grown then
    frame.tags = { mac_gauge = "window", count = count }
    keep_on_screen(player, frame, count, chosen ~= nil)
  end
  window.show_level(player, record)
end

-- Editing ------------------------------------------------------------------------------------------------------------

local HOW = {
  [defines.events.on_gui_click] = "clicked",
  [defines.events.on_gui_text_changed] = "typed",
  [defines.events.on_gui_value_changed] = "slid",
  [defines.events.on_gui_elem_changed] = "picked",
  [defines.events.on_gui_confirmed] = "confirmed",
}

-- What the player just did, or nil if it changes nothing. That includes typing something that isn't a number.
---@param event table
---@return GaugeRequest?
local function request_of(event)
  local element, how = event.element, HOW[event.name]
  local tags = element.tags
  local request =
    { action = tags.mac_gauge, band = tags.band, channel = tags.channel, how = how }
  if how == "clicked" then
    return edit.is_button(request.action) and request or nil
  elseif how == "typed" then
    request.number = numbers.parse(element.text)
    mark_field(element, request.number ~= nil)
    return request.number and request or nil
  elseif how == "slid" then
    request.number = element.slider_value
  elseif how == "picked" then
    request.signal = element.elem_value
  end
  return request
end

--- Applies what the player just did to config.
---@param event table
---@param config GaugeConfig
---@return GaugeConfig? config nil if there is nothing to apply
---@return LuaGuiElement? typing_in the text field the player is typing in, if any
function window.edit(event, config)
  local player = game.players[event.player_index]
  local frame = frame_of(player)
  if not frame then
    return nil
  elseif
    event.name == defines.events.on_gui_click
    and event.element.tags.mac_gauge == "close"
  then
    player.opened = nil
    return nil
  end

  local request = request_of(event)
  if not request then
    return nil
  end
  local chooser = content_of(frame).chooser
  local chosen, refusal = edit.apply(config, request, chooser.tags.band)
  if refusal then
    -- Showing the settings again puts the old signal back into the button.
    feedback.refuse(player, { "mac-gauge." .. refusal })
  end
  chooser.tags = { band = chosen, count = #config.bands }
  return config, request.how == "typed" and event.element or nil
end

return window
