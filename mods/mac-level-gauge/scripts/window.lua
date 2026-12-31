-- The window of a gauge. It replaces the one of the constant combinator the gauge is made from.
--
-- On the left a live view of the gauge, on the right its settings. Changes apply at once, as in the game's own windows.

local util = require("__core__.lualib.util")
local feedback = require("__mac-core__.scripts.feedback")
local number_field = require("__mac-core__.scripts.number_field")
local signals = require("__mac-core__.scripts.signals")
local constants = require("__mac-level-gauge__.constants")
local bands = require("__mac-level-gauge__.scripts.bands")
local colors = require("__mac-level-gauge__.scripts.colors")
local palette = require("__mac-level-gauge__.scripts.palette")
local scale = require("__mac-level-gauge__.scripts.scale")
local edit = require("__mac-level-gauge__.scripts.window.edit")
local layout = require("__mac-level-gauge__.scripts.window.layout")
local numbers = require("__mac-level-gauge__.scripts.window.numbers")

local window = {}

local DARK = { 0.1, 0.1, 0.1 }

local function frame_of(player)
  local frame = player.gui.screen[layout.FRAME]
  return frame and frame.valid and frame or nil
end

local function content_of(frame)
  return frame.body.panel.scroll.content
end

-- Colors the swatch, and puts a yellow frame around it if it is the chosen one.
local function show_swatch(button, style, color, is_chosen)
  style = is_chosen and style .. "_chosen" or style
  if button.style.name ~= style then
    button.style = style
  end
  button.color.style.color = color or DARK
end

---@class GaugeView
---@field config GaugeConfig
---@field record? GaugeRecord nil for a ghost

--- Opens the window of a gauge or ghost.
---@param player LuaPlayer
---@param entity LuaEntity
---@param view GaugeView
function window.open(player, entity, view)
  window.close(player)
  local frame = layout.build(player, entity)
  window.write_out(player, view)
  player.opened = frame
end

--- Closes the window, if it is open.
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
---@param element any what an event or player.opened says
---@return boolean
function window.is_window(element)
  return element ~= nil
    and element.object_name == "LuaGuiElement"
    and element.valid
    and element.name == layout.FRAME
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
  local lines = frame.body.panel.header.lines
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
  lines.detail.caption = amount
      and {
        "mac-gauge.amount-now",
        name_of(record.config.signal),
        util.format_number(amount),
      }
    or { "mac-gauge.fix-" .. (status and record.status or "ghost") }
end

-- The nearest number that a color can have in one channel.
local function whole_channel(number)
  return math.max(0, math.min(255, math.floor(number + 0.5)))
end

-- What becomes of a typed number, by the action in the tags of its field.
local ROUND = {
  full = signals.to_amount,
  empty = signals.to_amount,
  from = bands.percentage,
  mix = whole_channel,
}

-- Whether to leave the text of a field alone, because somebody may still be typing it.
local function is_draft(field, number)
  return number_field.is_draft(field, number, function(text)
    local typed = numbers.parse(text)
    return typed and ROUND[field.tags.mac_gauge](typed)
  end)
end

-- In what follows, keeps_text(field, number) says whether to leave the text of a field alone. Without it, none is.

local function show_number(field, number, keeps_text)
  if not (keeps_text and keeps_text(field, number)) then
    number_field.show(field, number)
  end
end

local function show_levels(content, config, keeps_text)
  local rows, count, chosen = content.levels, #config.bands, content.chooser.tags.band
  if rows.tags.count ~= count then
    layout.build_rows(rows, count)
    -- Nobody is typing in fields that are new.
    keeps_text = nil
  end
  for band, listed_level in ipairs(config.bands) do
    show_swatch(rows["swatch" .. band], layout.SWATCH, listed_level.color, band == chosen)
    rows["name" .. band].caption = { "mac-gauge.level-" .. bands.name(config, band) }
    rows["slider" .. band].slider_value = listed_level.from
    show_number(rows["from" .. band], listed_level.from, keeps_text)
    rows["amount" .. band].caption =
      { "mac-gauge.amount", util.format_number(scale.amount(config, listed_level.from)) }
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

local function show_chooser(chooser, config, keeps_text)
  local chosen = chooser.tags.band
  chooser.visible = chosen ~= nil
  if not chosen then
    return
  end
  local chosen_level = config.bands[chosen]
  local color = chosen_level.color or { r = 0, g = 0, b = 0 }
  chooser.heading.caption = {
    "mac-gauge.chooser",
    { "mac-gauge.level-" .. bands.name(config, chosen) },
    tostring(chosen_level.from),
  }
  local is_preset = false
  for index, entry in ipairs(palette.entries) do
    local preset = palette.color(entry)
    local is_chosen = preset ~= nil and colors.same(preset, color)
    is_preset = is_preset or is_chosen
    show_swatch(
      chooser.palette["preset" .. index],
      layout.SMALL_SWATCH,
      preset,
      is_chosen
    )
  end
  for _, name in ipairs(layout.CHANNELS) do
    local value = whole_channel(color[name] * 255)
    chooser.rows["slider_" .. name].slider_value = value
    show_number(chooser.rows["field_" .. name], value, keeps_text)
  end
  chooser.same.signal.elem_value = not is_preset
      and not chosen_level.custom
      and chosen_level.signal
    or nil
end

-- A window that grew moves up as far as it has to.
---@param height integer without the interface scale
local function keep_on_screen(player, frame, height)
  local location, screen = frame.location, player.display_resolution
  local lowest = math.max(0, math.floor(screen.height - height * player.display_scale))
  if location and location.y > lowest then
    frame.location = { x = location.x, y = lowest }
  end
end

---@param player LuaPlayer
---@param view GaugeView
---@param keeps_text? fun(field: LuaGuiElement, number: number): boolean
local function show(player, view, keeps_text)
  local frame = frame_of(player)
  if not frame then
    return
  end

  local config, content = view.config, content_of(frame)
  local chooser, count = content.chooser, #config.bands

  content.reading.measured.elem_value = config.signal
  for _, name in ipairs(layout.ENDS) do
    local field, result =
      content.reading.ends[name], content.reading.ends[name .. "_result"]
    show_number(field, config[name], keeps_text)
    result.caption = tonumber(field.text) == config[name] and ""
      or { "mac-gauge.in-effect", util.format_number(config[name]) }
  end

  content.fill.way.switch_state = config.is_reversed and "right" or "left"

  local chosen = edit.still_chosen(chooser.tags, config)
  if not chosen then
    chooser.tags = {}
  end

  local has_grown = frame.tags.count ~= count or (chosen ~= nil and not chooser.visible)
  show_levels(content, config, keeps_text)
  show_chooser(chooser, config, keeps_text)
  if has_grown then
    frame.tags = { mac_gauge = "window", count = count }
    local height = layout.height(count, chosen ~= nil, frame.body.tags.extra_height)
    keep_on_screen(player, frame, height)
  end

  window.show_level(player, view.record)
end

--- Shows the settings of a gauge, but leaves alone what the player may still be typing.
---@param player LuaPlayer
---@param view GaugeView
function window.refresh(player, view)
  show(player, view, is_draft)
end

--- Shows the settings of a gauge to a player who is done typing, with every number written out.
---@param player LuaPlayer
---@param view GaugeView
function window.write_out(player, view)
  show(player, view)
end

-- Editing ------------------------------------------------------------------------------------------------------------

local HOW = {
  [defines.events.on_gui_click] = "clicked",
  [defines.events.on_gui_text_changed] = "typed",
  [defines.events.on_gui_value_changed] = "slid",
  [defines.events.on_gui_elem_changed] = "picked",
  [defines.events.on_gui_confirmed] = "confirmed",
  [defines.events.on_gui_switch_state_changed] = "switched",
}

-- What the player just did, or nil if it changes nothing. That includes typing something that isn't a number.
---@param event table
---@return GaugeRequest?
local function request_of(event)
  local element, how = event.element, HOW[event.name]
  local tags = element.tags
  local request = {
    action = tags.mac_gauge,
    band = tags.band,
    entry = tags.entry,
    channel = tags.channel,
    how = how,
  }
  if how == "clicked" then
    return edit.is_button(request.action) and request or nil
  elseif how == "typed" then
    request.number = numbers.parse(element.text)
    number_field.mark(element, request.number ~= nil)
    return request.number and request or nil
  elseif how == "slid" then
    request.number = element.slider_value
  elseif how == "picked" then
    request.signal = element.elem_value
  elseif how == "switched" then
    request.is_reversed = element.switch_state == "right"
  end
  return request
end

--- Applies what the player just did to config.
---@param event table
---@param config GaugeConfig
---@return GaugeConfig? config nil if there is nothing to apply
---@return boolean is_typing
function window.edit(event, config)
  local player = game.players[event.player_index]
  local frame = frame_of(player)
  if not frame then
    return nil, false
  elseif
    event.name == defines.events.on_gui_click
    and event.element.tags.mac_gauge == "close"
  then
    player.opened = nil
    return nil, false
  end

  local request = request_of(event)
  if not request then
    return nil, false
  end
  local chooser = content_of(frame).chooser
  local chosen, refusal = edit.apply(config, request, chooser.tags.band)
  if refusal then
    -- Showing the settings again puts the old signal back into the button.
    feedback.refuse(player, { "mac-gauge." .. refusal })
  end
  chooser.tags = {
    band = chosen,
    from = chosen and config.bands[chosen].from,
    count = #config.bands,
  }
  return config, request.how == "typed"
end

return window
