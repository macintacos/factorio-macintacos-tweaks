-- The window of a gauge. It replaces the one of the constant combinator the gauge is made from.
--
-- On the left a live view of the gauge, on the right its settings. Changes apply at once, as in the game's own windows.

local constants = require("features.gauge.constants")
local settings = require("features.gauge.settings")

local gui = {}

local FRAME = "mac_gauge"
local CHANNELS = { "r", "g", "b" }
local CHANNEL_SLIDERS = { r = "red_slider", g = "green_slider", b = "blue_slider" }
-- Colours to pick from. The game's colour signals where there is one, so that blueprints stay easy to read.
local PALETTE = {
  { signal = { type = "virtual", name = "signal-red" } },
  { custom = { r = 1, g = 128 / 255, b = 0 } },
  { signal = { type = "virtual", name = "signal-yellow" } },
  { signal = { type = "virtual", name = "signal-green" } },
  { signal = { type = "virtual", name = "signal-cyan" } },
  { signal = { type = "virtual", name = "signal-blue" } },
  { signal = { type = "virtual", name = "signal-pink" } },
  { signal = { type = "virtual", name = "signal-white" } },
}
local SWATCH, SWATCH_CHOSEN = "slot_button_in_shallow_frame", "yellow_slot_button"
local DARK = { 0.1, 0.1, 0.1 }

local function tags(action, band, channel)
  return { mac_gauge = action, band = band, channel = channel }
end

local function window(player)
  local frame = player and player.gui.screen[FRAME]
  return frame and frame.valid and frame or nil
end

local function with_commas(number)
  local sign, digits = string.match(string.format("%.0f", number), "^(-?)(%d+)$")
  local grouped = digits:reverse():gsub("(%d%d%d)", "%1,"):reverse():gsub("^,", "")
  return sign .. grouped
end

-- Building -----------------------------------------------------------------------------------------------------------

local function add_title_bar(frame)
  local bar = frame.add({ type = "flow", direction = "horizontal" })
  bar.drag_target = frame
  bar.style.horizontal_spacing = 8
  bar.add({
    type = "label", caption = { "entity-name." .. constants.entity }, style = "frame_title", ignored_by_interaction = true,
  })
  local handle = bar.add({ type = "empty-widget", style = "draggable_space_header", ignored_by_interaction = true })
  handle.style.height = 24
  handle.style.horizontally_stretchable = true
  handle.style.right_margin = 4
  bar.add({
    type = "sprite-button", style = "frame_action_button", sprite = "utility/close", tooltip = { "gui.close-instruction" },
    tags = tags("close"),
  })
end

local function add_view(parent, player, entity)
  local sideways = entity.direction == defines.direction.east or entity.direction == defines.direction.west
  local holder = parent.add({ type = "frame", style = "inside_deep_frame" })
  local position = entity.position
  local camera = holder.add({
    type = "camera", position = { position.x, position.y - 0.05 }, surface_index = entity.surface_index,
    -- Widgets follow the interface scale, but what a camera shows doesn't.
    zoom = 2.2 * player.display_scale,
  })
  camera.style.minimal_width = 120
  camera.style.height = sideways and 120 or 330
  if sideways then
    holder.style.horizontally_stretchable = true
    camera.style.horizontally_stretchable = true
  end
end

local function add_number(parent, name, action, band, width, allow_negative)
  local field = parent.add({
    type = "textfield", name = name, numeric = true, allow_negative = allow_negative or false, lose_focus_on_confirm = true,
    tags = tags(action, band),
  })
  field.style.width = width
  field.style.horizontal_align = "center"
  return field
end

local function add_reading(parent)
  parent.add({ type = "label", caption = { "mac-gauge.reading" }, style = "semibold_label" })
  local row = parent.add({ type = "flow", name = "reading", direction = "horizontal" })
  row.style.vertical_align = "center"
  row.style.horizontal_spacing = 12
  row.add({
    type = "choose-elem-button", name = "measured", elem_type = "signal", style = "slot_button_in_shallow_frame",
    tooltip = { "mac-gauge.measured-tooltip" }, tags = tags("measured"),
  })
  local ends = row.add({ type = "table", name = "ends", column_count = 2 })
  ends.style.vertical_align = "center"
  ends.style.horizontal_spacing = 8
  for _, name in pairs({ "full", "empty" }) do
    ends.add({ type = "label", caption = { "mac-gauge." .. name }, tooltip = { "mac-gauge." .. name .. "-tooltip" } })
    add_number(ends, name, name, nil, 110, true)
  end
end

local function add_swatch(parent, name, size, element_tags, tooltip)
  local button = parent.add({ type = "button", name = name, style = SWATCH, tooltip = tooltip, tags = element_tags })
  -- A bar is the one element that takes any colour, so a full one shows it.
  local bar = button.add({ type = "progressbar", name = "bar", value = 1, ignored_by_interaction = true })
  bar.style.width, bar.style.bar_width = size - 10, size - 10
  bar.style.top_margin, bar.style.left_margin = 3, 1
  return button
end

-- Colours the swatch, and puts a yellow frame around it if it is the chosen one. A new style resets the size.
local function show_swatch(button, colour, is_chosen, size)
  local style = is_chosen and SWATCH_CHOSEN or SWATCH
  if button.style.name ~= style then
    button.style = style
  end
  button.style.size, button.style.padding = size, 0
  button.bar.style.color = colour or DARK
end

local ROW_SWATCH, PALETTE_SWATCH = 36, 34

local function add_lights(parent)
  parent.add({
    type = "label", caption = { "mac-gauge.lights" }, tooltip = { "mac-gauge.lights-tooltip" }, style = "semibold_label",
  })
  -- From the top down, like the gauge itself. One colour to a row, and that is the one the gauge shows.
  local rows = parent.add({ type = "table", name = "lights", column_count = 6 })
  rows.style.vertical_align = "center"
  rows.style.horizontal_spacing = 8
  rows.style.vertical_spacing = 6
  rows.style.column_alignments[6] = "right"
  for band = #constants.bands, 1, -1 do
    rows.add({
      type = "checkbox", name = "used" .. band, state = true, caption = { "mac-gauge." .. constants.bands[band] },
      tooltip = { "mac-gauge.used-tooltip" }, tags = tags("used", band),
    }).style.right_margin = 4
    add_swatch(rows, "swatch" .. band, ROW_SWATCH, tags("swatch", band), { "mac-gauge.swatch-tooltip" })
    local slider = rows.add({
      type = "slider", name = "slider" .. band, minimum_value = 0, maximum_value = 100, value_step = 1, tags = tags("from", band),
    })
    slider.style.width = 130
    add_number(rows, "from" .. band, "from", band, 46)
    rows.add({ type = "label", caption = "%" })
    local amount = rows.add({ type = "label", name = "amount" .. band })
    amount.style.minimal_width = 70
    amount.style.horizontal_align = "right"
  end
end

-- Opens below the rows when a swatch is clicked. All three ways to choose show the same colour at any time.
local function add_chooser(parent)
  local chooser = parent.add({ type = "flow", name = "chooser", direction = "vertical", visible = false })
  chooser.style.vertical_spacing = 8
  chooser.add({ type = "line" })
  chooser.add({ type = "label", name = "heading", style = "semibold_label" })
  local palette = chooser.add({ type = "table", name = "palette", column_count = #PALETTE })
  palette.style.horizontal_spacing = 4
  for index in ipairs(PALETTE) do
    add_swatch(palette, "preset" .. index, PALETTE_SWATCH, tags("preset", nil, index))
  end
  local rows = chooser.add({ type = "table", name = "rows", column_count = 3 })
  rows.style.vertical_align = "center"
  rows.style.horizontal_spacing = 8
  for _, channel in ipairs(CHANNELS) do
    rows.add({ type = "label", caption = { "mac-gauge.channel-" .. channel } })
    local slider = rows.add({
      type = "slider", name = "slider_" .. channel, minimum_value = 0, maximum_value = 255, value_step = 1,
      style = CHANNEL_SLIDERS[channel], tags = tags("mix", nil, channel),
    })
    slider.style.horizontally_stretchable = true
    local field = add_number(rows, "field_" .. channel, "mix", nil, 46)
    field.tags = tags("mix", nil, channel)
  end
  local same = chooser.add({ type = "flow", name = "same", direction = "horizontal" })
  same.style.vertical_align = "center"
  same.style.horizontal_spacing = 8
  same.add({ type = "label", caption = { "mac-gauge.same" } })
  same.add({
    type = "choose-elem-button", name = "signal", elem_type = "signal", style = "slot_button_in_shallow_frame",
    tooltip = { "mac-gauge.same-tooltip" }, tags = tags("colour"),
  })
end

function gui.open(player, entity, config, record)
  gui.close(player)
  local frame = player.gui.screen.add({ type = "frame", name = FRAME, direction = "vertical", tags = tags("window") })
  frame.auto_center = true
  add_title_bar(frame)
  local sideways = entity.direction == defines.direction.east or entity.direction == defines.direction.west
  local body = frame.add({ type = "flow", name = "body", direction = sideways and "vertical" or "horizontal" })
  body.style[sideways and "vertical_spacing" or "horizontal_spacing"] = 12
  add_view(body, player, entity)

  local panel = body.add({ type = "frame", name = "panel", style = "inside_shallow_frame", direction = "vertical" })
  local header = panel.add({ type = "frame", name = "header", style = "subheader_frame", direction = "horizontal" })
  header.style.horizontally_stretchable = true
  header.style.vertical_align = "center"
  header.style.left_padding = 12
  header.add({ type = "sprite", name = "diode", style = "status_image" }).style.stretch_image_to_widget_size = true
  local lit = header.add({ type = "progressbar", name = "lit", value = 1 })
  lit.style.width, lit.style.bar_width, lit.style.height = 14, 14, 14
  header.add({ type = "label", name = "status" })
  local content = panel.add({ type = "flow", name = "content", direction = "vertical" })
  content.style.padding = 12
  content.style.vertical_spacing = 8
  add_reading(content)
  content.add({ type = "line" })
  add_lights(content)
  add_chooser(content)

  gui.refresh(player, config, record)
  player.opened = frame
end

function gui.close(player)
  local frame = window(player)
  if frame then
    frame.destroy()
  end
end

function gui.is_ours(element)
  return element and element.valid and element.tags.mac_gauge ~= nil
end

function gui.is_window(element)
  return element and element.valid and element.name == FRAME
end

-- Showing ------------------------------------------------------------------------------------------------------------

function gui.show_level(player, record)
  local frame = window(player)
  if not frame then
    return
  end
  local header = frame.body.panel.header
  -- While the gauge shows something, the dot has the colour of its pixels.
  local band = record and record.level and settings.band_at(record.config, record.level)
  header.lit.visible, header.diode.visible = band ~= nil, band == nil
  if band then
    header.lit.style.color = record.config.bands[band].colour
  end
  local status = record and record.entity.custom_status
  if not status then
    header.diode.sprite = "utility/status_inactive"
    header.status.caption = { "mac-gauge.ghost" }
    return
  end
  local sprites = {
    [defines.entity_status_diode.green] = "utility/status_working",
    [defines.entity_status_diode.yellow] = "utility/status_yellow",
    [defines.entity_status_diode.red] = "utility/status_not_working",
  }
  header.diode.sprite = sprites[status.diode] or "utility/status_inactive"
  header.status.caption = record.amount and { "mac-gauge.status-amount", status.label, with_commas(record.amount) } or status.label
end

local function set_text(field, text, keep_text)
  if not keep_text and field.text ~= text then
    field.text = text
  end
end

local function same_colour(a, b)
  for _, channel in ipairs(CHANNELS) do
    if math.abs((a[channel] or 0) - (b[channel] or 0)) > 0.002 then
      return false
    end
  end
  return true
end

local function show_chooser(content, config, band, keep_text)
  local chooser, light = content.chooser, config.bands[band or 0]
  if not (light and light.colour) then
    band = nil
  end
  chooser.visible = band ~= nil
  chooser.tags = { band = band }
  for index, other in ipairs(config.bands) do
    show_swatch(content.lights["swatch" .. index], other.colour, index == band, ROW_SWATCH)
  end
  if not band then
    return
  end
  chooser.heading.caption = { "mac-gauge.chooser", { "mac-gauge." .. constants.bands[band] } }
  local is_preset = false
  for index, preset in ipairs(PALETTE) do
    local colour = preset.custom or settings.signal_colour(preset.signal)
    local is_chosen = colour ~= nil and same_colour(colour, light.colour)
    is_preset = is_preset or is_chosen
    show_swatch(chooser.palette["preset" .. index], colour, is_chosen, PALETTE_SWATCH)
  end
  for _, channel in ipairs(CHANNELS) do
    local value = math.floor((light.colour[channel] or 0) * 255 + 0.5)
    chooser.rows["slider_" .. channel].slider_value = value
    set_text(chooser.rows["field_" .. channel], tostring(value), keep_text)
  end
  chooser.same.signal.elem_value = not is_preset and not light.custom and light.signal or nil
end

-- keep_text: leaves the text fields alone for the player who is typing in one of them.
function gui.refresh(player, config, record, keep_text)
  local frame = window(player)
  if not frame then
    return
  end
  local content = frame.body.panel.content
  content.reading.measured.elem_value = config.signal
  set_text(content.reading.ends.full, tostring(config.full), keep_text)
  set_text(content.reading.ends.empty, tostring(config.empty), keep_text)
  local rows = content.lights
  for band, light in ipairs(config.bands) do
    local is_used = light.colour ~= nil
    rows["used" .. band].state = is_used
    rows["swatch" .. band].enabled = is_used
    rows["slider" .. band].slider_value = light.from
    rows["slider" .. band].enabled = is_used
    rows["from" .. band].enabled = is_used
    set_text(rows["from" .. band], tostring(light.from), keep_text)
    rows["amount" .. band].caption = is_used and { "mac-gauge.amount", with_commas(settings.amount(config, light.from)) } or { "mac-gauge.unused" }
  end
  show_chooser(content, config, content.chooser.tags.band, keep_text)
  gui.show_level(player, record)
end

-- Editing ------------------------------------------------------------------------------------------------------------

local function refuse(player, message)
  player.create_local_flying_text({ text = { message }, create_at_cursor = true })
end

-- Applies what the player just did to config and returns it, or nil if there is nothing to apply. A signal that can't be
-- used leaves config as it was, and showing that again puts the old signal back into the button.
-- The second result tells whether the player is typing.
function gui.edit(event, config)
  local element, player = event.element, game.get_player(event.player_index)
  local action, band, channel = element.tags.mac_gauge, element.tags.band, element.tags.channel
  local content = window(player) and window(player).body.panel.content
  if not content then
    return nil
  end

  if event.name == defines.events.on_gui_click then
    if action == "close" then
      player.opened = nil
    elseif action == "swatch" then
      show_chooser(content, config, content.chooser.tags.band ~= band and band or nil)
    elseif action == "preset" then
      local light, preset = config.bands[content.chooser.tags.band], PALETTE[channel]
      if light then
        light.signal, light.custom = preset.signal, preset.custom
        return config, false
      end
    end
    return nil
  end

  if action == "measured" then
    local signal = element.elem_value
    if settings.is_wildcard(signal) then
      refuse(player, "mac-gauge.no-wildcards")
    else
      config.signal = signal
    end
  elseif action == "full" or action == "empty" then
    config[action] = tonumber(element.text) or 0
  elseif action == "colour" then
    local signal, light = element.elem_value, config.bands[content.chooser.tags.band]
    if signal and not settings.signal_colour(signal) then
      refuse(player, "mac-gauge.no-colour")
    elseif signal and light then
      light.signal, light.custom = signal, nil
    end
  elseif action == "used" then
    -- Switched on again, a threshold gets back its usual colour.
    local light = config.bands[band]
    light.signal, light.custom = element.state and settings.defaults().bands[band].signal or nil, nil
  elseif action == "from" then
    config.bands[band].from = tonumber(element.type == "slider" and element.slider_value or element.text) or 0
  elseif action == "mix" then
    local light = config.bands[content.chooser.tags.band]
    if not light then
      return nil
    end
    local value = tonumber(element.type == "slider" and element.slider_value or element.text) or 0
    local colour = light.colour or { r = 0, g = 0, b = 0 }
    light.custom = { r = colour.r or 0, g = colour.g or 0, b = colour.b or 0 }
    light.custom[channel] = math.max(0, math.min(255, value)) / 255
  else
    return nil
  end
  return config, element.type == "textfield"
end

return gui
