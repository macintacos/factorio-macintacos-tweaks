-- The window of a gauge. It replaces the one of the constant combinator the gauge is made from.
--
-- On the left a live view of the gauge, on the right its settings. Changes apply at once, as in the game's own windows.

local feedback = require("__mac-core__.scripts.feedback")
local signals = require("__mac-core__.scripts.signals")
local constants = require("constants")
local palette = require("scripts.palette")
local settings = require("scripts.settings")

local gui = {}

local FRAME = "mac_gauge"
local CHANNELS = { "r", "g", "b" }
local CHANNEL_SLIDERS = { r = "red_slider", g = "green_slider", b = "blue_slider" }
local ENDS = { "full", "empty" }
local SWATCH, SMALL_SWATCH = "mac_gauge_swatch", "mac_gauge_small_swatch"
local DARK = { 0.1, 0.1, 0.1 }
local VALID_FIELD, INVALID_FIELD = "textbox", "invalid_value_textfield"
-- Sizes to work out how much of the screen the window needs, without the interface scale.
local ROW_HEIGHT, CHOOSER_HEIGHT, VIEW_HEIGHT, SPARE_HEIGHT = 42, 232, 132, 302

local function tags(action, band, channel)
  return { mac_gauge = action, band = band, channel = channel }
end

local function window(player)
  local frame = player and player.gui.screen[FRAME]
  return frame and frame.valid and frame or nil
end

local function content_of(frame)
  return frame.body.panel.scroll.content
end

local function is_sideways(entity)
  return entity.direction == defines.direction.east
    or entity.direction == defines.direction.west
end

-- Numbers ------------------------------------------------------------------------------------------------------------

local function with_commas(number)
  local sign, digits = string.match(string.format("%.0f", number), "^(-?)(%d+)$")
  local grouped = digits:reverse():gsub("(%d%d%d)", "%1,"):reverse():gsub("^,", "")
  return sign .. grouped
end

-- Fields take what the game's own number fields take: formulas, and k, M and G for thousands, millions and billions.
-- Returns nil for anything that isn't a number, which includes an empty field.
local SUFFIXES = { k = 1e3, K = 1e3, m = 1e6, M = 1e6, g = 1e9, G = 1e9 }
local function number_in(text)
  local is_number, number = pcall(helpers.evaluate_expression, text, SUFFIXES)
  if is_number and number == number and math.abs(number) ~= math.huge then
    return number
  end
  return nil
end

-- Building -----------------------------------------------------------------------------------------------------------

local function add_title_bar(frame)
  local bar = frame.add({ type = "flow", direction = "horizontal" })
  bar.drag_target = frame
  bar.style.horizontal_spacing = 8
  bar.add({
    type = "label",
    caption = { "entity-name." .. constants.entity },
    style = "frame_title",
    ignored_by_interaction = true,
  })
  local handle = bar.add({
    type = "empty-widget",
    style = "draggable_space_header",
    ignored_by_interaction = true,
  })
  handle.style.height = 24
  handle.style.horizontally_stretchable = true
  handle.style.right_margin = 4
  bar.add({
    type = "sprite-button",
    style = "frame_action_button",
    sprite = "utility/close",
    tooltip = { "gui.close-instruction" },
    tags = tags("close"),
  })
end

local function add_view(parent, player, entity)
  local sideways = is_sideways(entity)
  local holder = parent.add({ type = "frame", style = "inside_deep_frame" })
  local position = entity.position
  local camera = holder.add({
    type = "camera",
    position = { position.x, position.y - 0.05 },
    surface_index = entity.surface_index,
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

-- What the gauge shows at the moment, and what it makes that from.
local function add_header(parent)
  local header = parent.add({
    type = "frame",
    name = "header",
    style = "subheader_frame",
    direction = "horizontal",
  })
  header.style.horizontally_stretchable = true
  header.style.padding = { 6, 12, 6, 12 }
  local lines = header.add({ type = "table", name = "lines", column_count = 2 })
  lines.style.vertical_align = "center"
  lines.style.horizontal_spacing = 8
  lines.style.vertical_spacing = 2
  local dot = lines.add({ type = "flow", name = "dot" })
  dot.style.width = 16
  dot.style.horizontal_align = "center"
  dot.add({ type = "sprite", name = "diode", style = "status_image" }).style.stretch_image_to_widget_size =
    true
  dot.add({ type = "progressbar", name = "lit", value = 1, style = "mac_gauge_dot" })
  lines.add({ type = "label", name = "status" })
  lines.add({ type = "empty-widget" })
  lines.add({ type = "label", name = "amount" })
end

local function add_field(parent, name, field_tags, width, tooltip)
  field_tags.width = width
  parent.add({
    type = "textfield",
    name = name,
    lose_focus_on_confirm = true,
    tooltip = tooltip,
    tags = field_tags,
  })
end

-- Red while it holds something that isn't a number. A new style resets the rest.
local function mark_field(field, is_valid)
  field.style = is_valid and VALID_FIELD or INVALID_FIELD
  field.style.width = field.tags.width
  field.style.horizontal_align = "center"
end

local function add_reading(parent)
  parent.add({
    type = "label",
    caption = { "mac-gauge.reading" },
    style = "semibold_label",
  })
  local row = parent.add({ type = "flow", name = "reading", direction = "horizontal" })
  row.style.vertical_align = "center"
  row.style.horizontal_spacing = 12
  row.add({
    type = "choose-elem-button",
    name = "measured",
    elem_type = "signal",
    style = "slot_button_in_shallow_frame",
    tooltip = { "mac-gauge.measured-tooltip" },
    tags = tags("measured"),
  })
  local ends = row.add({ type = "table", name = "ends", column_count = 3 })
  ends.style.vertical_align = "center"
  ends.style.horizontal_spacing = 8
  for _, name in ipairs(ENDS) do
    local tooltip = {
      "",
      { "mac-gauge." .. name .. "-tooltip" },
      "\n\n",
      { "mac-gauge.number-tooltip" },
    }
    ends.add({ type = "label", caption = { "mac-gauge." .. name }, tooltip = tooltip })
    add_field(ends, name, tags(name), 130, tooltip)
    -- What a formula comes to while it is being typed.
    ends.add({ type = "label", name = name .. "_result" })
  end
end

local function add_swatch(parent, name, style, element_tags, tooltip)
  local button = parent.add({
    type = "button",
    name = name,
    style = style,
    tooltip = tooltip,
    tags = element_tags,
  })
  button.add({
    type = "progressbar",
    name = "color",
    value = 1,
    style = style .. "_color",
    ignored_by_interaction = true,
  })
end

-- Colors the swatch, and puts a yellow frame around it if it is the chosen one.
local function show_swatch(button, style, color, is_chosen)
  style = is_chosen and style .. "_chosen" or style
  if button.style.name ~= style then
    button.style = style
  end
  button.color.style.color = color or DARK
end

local function add_levels(parent)
  parent.add({
    type = "label",
    caption = { "mac-gauge.levels" },
    tooltip = { "mac-gauge.levels-tooltip" },
    style = "semibold_label",
  })
  local rows = parent.add({ type = "table", name = "levels", column_count = 9 })
  rows.style.vertical_align = "center"
  rows.style.horizontal_spacing = 8
  rows.style.vertical_spacing = 6
  rows.style.column_alignments[7] = "right"
  parent.add({
    type = "button",
    name = "add_level",
    tags = tags("add"),
    caption = { "", "[img=" .. constants.icons .. "add]", { "mac-gauge.add" } },
  })
end

-- From the top down, like the gauge itself. One color to a row, and that is the one the gauge shows.
local function build_rows(rows, count)
  rows.clear()
  rows.tags = { count = count }
  for band = count, 1, -1 do
    local move =
      rows.add({ type = "flow", name = "move" .. band, direction = "vertical" })
    move.style.vertical_spacing = 0
    for _, way in ipairs({ "up", "down" }) do
      move.add({
        type = "sprite-button",
        name = way,
        style = "mac_gauge_move_button",
        sprite = constants.icons .. way,
        tooltip = { "mac-gauge." .. way .. "-tooltip" },
        tags = tags(way, band),
        enabled = way == "up" and band < count or way == "down" and band > 1,
      })
    end
    add_swatch(
      rows,
      "swatch" .. band,
      SWATCH,
      tags("swatch", band),
      { "mac-gauge.swatch-tooltip" }
    )
    rows.add({ type = "label", name = "name" .. band }).style.minimal_width = 100
    rows.add({
      type = "slider",
      name = "slider" .. band,
      minimum_value = 0,
      maximum_value = 100,
      value_step = 1,
      tags = tags("from", band),
      tooltip = { "mac-gauge.from-tooltip" },
    }).style.width =
      120
    add_field(
      rows,
      "from" .. band,
      tags("from", band),
      56,
      { "", { "mac-gauge.from-tooltip" }, "\n\n", { "mac-gauge.number-tooltip" } }
    )
    rows.add({ type = "label", caption = "%" })
    local amount = rows.add({ type = "label", name = "amount" .. band })
    amount.style.minimal_width = 80
    amount.style.horizontal_align = "right"
    rows.add({
      type = "sprite-button",
      name = "insert" .. band,
      style = "mac_gauge_row_button",
      sprite = "utility/add",
      tags = tags("insert", band),
    })
    rows.add({
      type = "sprite-button",
      name = "remove" .. band,
      style = "mac_gauge_row_button",
      sprite = "utility/trash",
      tooltip = { "mac-gauge.remove-tooltip" },
      tags = tags("remove", band),
      enabled = count > 1,
    })
  end
end

-- Opens below the rows when a swatch is clicked. All three ways to choose show the same color at any time.
local function add_chooser(parent)
  local chooser = parent.add({
    type = "flow",
    name = "chooser",
    direction = "vertical",
    visible = false,
  })
  chooser.style.vertical_spacing = 8
  chooser.add({ type = "line" })
  chooser.add({ type = "label", name = "heading", style = "semibold_label" })
  local presets =
    chooser.add({ type = "table", name = "palette", column_count = #palette.entries })
  presets.style.horizontal_spacing = 4
  for index in ipairs(palette.entries) do
    add_swatch(presets, "preset" .. index, SMALL_SWATCH, tags("preset", index))
  end
  local rows = chooser.add({ type = "table", name = "rows", column_count = 3 })
  rows.style.vertical_align = "center"
  rows.style.horizontal_spacing = 8
  for _, channel in ipairs(CHANNELS) do
    rows.add({ type = "label", caption = { "mac-gauge.channel-" .. channel } })
    rows.add({
      type = "slider",
      name = "slider_" .. channel,
      minimum_value = 0,
      maximum_value = 255,
      value_step = 1,
      style = CHANNEL_SLIDERS[channel],
      tags = tags("mix", nil, channel),
    }).style.horizontally_stretchable =
      true
    add_field(
      rows,
      "field_" .. channel,
      tags("mix", nil, channel),
      56,
      { "mac-gauge.number-tooltip" }
    )
  end
  local same = chooser.add({ type = "flow", name = "same", direction = "horizontal" })
  same.style.vertical_align = "center"
  same.style.horizontal_spacing = 8
  same.add({ type = "label", caption = { "mac-gauge.same" } })
  same.add({
    type = "choose-elem-button",
    name = "signal",
    elem_type = "signal",
    style = "slot_button_in_shallow_frame",
    tooltip = { "mac-gauge.same-tooltip" },
    tags = tags("color"),
  })
end

function gui.open(player, entity, config, record)
  gui.close(player)
  local sideways = is_sideways(entity)
  local frame = player.gui.screen.add({
    type = "frame",
    name = FRAME,
    direction = "vertical",
    tags = tags("window"),
  })
  frame.auto_center = true
  add_title_bar(frame)
  local body = frame.add({
    type = "flow",
    name = "body",
    direction = sideways and "vertical" or "horizontal",
  })
  body.style[sideways and "vertical_spacing" or "horizontal_spacing"] = 12
  body.tags = { extra_height = sideways and VIEW_HEIGHT or 0 }
  add_view(body, player, entity)

  local panel = body.add({
    type = "frame",
    name = "panel",
    style = "inside_shallow_frame",
    direction = "vertical",
  })
  add_header(panel)
  -- Ten levels and the colors need more height than a small screen has.
  local scroll = panel.add({
    type = "scroll-pane",
    name = "scroll",
    style = "naked_scroll_pane",
    horizontal_scroll_policy = "never",
  })
  scroll.style.maximal_height = player.display_resolution.height / player.display_scale
    - 140
    - body.tags.extra_height
  local content = scroll.add({ type = "flow", name = "content", direction = "vertical" })
  content.style.padding = 12
  content.style.vertical_spacing = 8
  add_reading(content)
  content.add({ type = "line" })
  add_levels(content)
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

local function name_of(signal)
  local prototype = signals.prototype(signal)
  return prototype and prototype.localised_name or signal.name
end

function gui.show_level(player, record)
  local frame = window(player)
  if not frame then
    return
  end
  local header = frame.body.panel.header
  local lines = header.lines
  local status, amount = record and record.entity.custom_status, record and record.amount
  -- While the gauge shows something, the dot has the color of its pixels.
  local band = record and record.level and settings.band_at(record.config, record.level)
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
    lines.amount.caption =
      { "mac-gauge.amount-now", name_of(record.config.signal), with_commas(amount) }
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
    show_swatch(rows["swatch" .. band], SWATCH, light.color, band == chosen)
    rows["name" .. band].caption = { "mac-gauge.level-" .. settings.name(config, band) }
    rows["slider" .. band].slider_value = light.from
    show_number(rows["from" .. band], light.from, typing_in)
    rows["amount" .. band].caption =
      { "mac-gauge.amount", with_commas(settings.amount(config, light.from)) }
    local insert, has_room = rows["insert" .. band], settings.gap(config, band) ~= nil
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
    { "mac-gauge.level-" .. settings.name(config, chosen) },
    tostring(light.from),
  }
  local is_preset = false
  for index, entry in ipairs(palette.entries) do
    local preset = palette.color(entry)
    local is_chosen = preset ~= nil and palette.same(preset, color)
    is_preset = is_preset or is_chosen
    show_swatch(chooser.palette["preset" .. index], SMALL_SWATCH, preset, is_chosen)
  end
  for _, channel in ipairs(CHANNELS) do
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

-- typing_in: the text field somebody is typing in at the moment, which is left alone.
function gui.refresh(player, config, record, typing_in)
  local frame = window(player)
  if not frame then
    return
  end
  local content = content_of(frame)
  local chooser, count = content.chooser, #config.bands
  content.reading.measured.elem_value = config.signal
  for _, name in ipairs(ENDS) do
    local field, result =
      content.reading.ends[name], content.reading.ends[name .. "_result"]
    show_number(field, config[name], typing_in)
    result.caption = tonumber(field.text) == config[name] and ""
      or { "mac-gauge.in-effect", with_commas(config[name]) }
  end
  if content.levels.tags.count ~= count then
    build_rows(content.levels, count)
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
  gui.show_level(player, record)
end

-- Editing ------------------------------------------------------------------------------------------------------------

-- Adds a level above the one at index, with a color that suits its place. Returns its index.
local function add_level(config, index)
  local from = index and settings.gap(config, index)
  if not from then
    return nil
  end
  local entry = palette.pick(config, config.bands[index], config.bands[index + 1])
  table.insert(config.bands, index + 1, {
    signal = entry.signal,
    custom = entry.custom,
    color = palette.color(entry),
    from = from,
  })
  return index + 1
end

local function swap_colors(config, a, b)
  for _, key in ipairs({ "signal", "custom", "color" }) do
    config.bands[a][key], config.bands[b][key] =
      config.bands[b][key], config.bands[a][key]
  end
end

-- What the buttons do to config. They get the level they belong to and the chosen one, and return the one to choose next.
local BUTTONS = {
  swatch = function(_, band, chosen)
    return band ~= chosen and band or nil
  end,
  preset = function(config, index, chosen)
    local light, entry = config.bands[chosen or 0], palette.entries[index]
    if light then
      light.signal, light.custom = entry.signal, entry.custom
    end
    return chosen
  end,
  add = function(config, _, chosen)
    return add_level(config, settings.widest_gap(config)) or chosen
  end,
  insert = function(config, band, chosen)
    return add_level(config, band) or chosen
  end,
  remove = function(config, band, chosen)
    if #config.bands > 1 then
      table.remove(config.bands, band)
      if chosen == band then
        return nil
      elseif chosen and chosen > band then
        return chosen - 1
      end
    end
    return chosen
  end,
  up = function(config, band, chosen)
    if config.bands[band + 1] then
      swap_colors(config, band, band + 1)
      return chosen == band and band + 1 or chosen == band + 1 and band or chosen
    end
    return chosen
  end,
}
BUTTONS.down = function(config, band, chosen)
  return BUTTONS.up(config, band - 1, chosen)
end

-- A slider stops at the levels above and below, so that rows don't change places while somebody drags.
local function slide(config, band, value)
  local below, above = settings.neighbours(config, band)
  local low, high =
    below and config.bands[below].from + 1 or 0,
    above and config.bands[above].from - 1 or 100
  if low <= high then
    config.bands[band].from = math.max(low, math.min(high, value))
  end
end

-- Applies what the player just did to config and returns it, or nil if there is nothing to apply. A signal that can't be
-- used leaves config as it was, and showing that again puts the old signal back into the button.
-- The second result is the text field the player is typing in, if any.
function gui.edit(event, config)
  local element, player = event.element, game.get_player(event.player_index)
  local action, band, channel =
    element.tags.mac_gauge, element.tags.band, element.tags.channel
  local frame = window(player)
  if not frame then
    return nil
  end
  local chooser = content_of(frame).chooser
  local chosen = chooser.tags.band
  local is_typing, is_sliding =
    event.name == defines.events.on_gui_text_changed,
    event.name == defines.events.on_gui_value_changed

  local number = nil
  if is_typing then
    number = number_in(element.text)
    mark_field(element, number ~= nil)
    if not number then
      return nil
    end
  elseif is_sliding then
    number = element.slider_value
  else
    -- Typed numbers can put a level above or below another one. The rows follow once the player is done typing.
    local places = settings.sort(config)
    chosen = places[chosen or 0]
    if action ~= "preset" then
      band = places[band or 0]
    end
  end

  if event.name == defines.events.on_gui_click then
    if action == "close" then
      player.opened = nil
      return nil
    elseif not BUTTONS[action] then
      return nil
    end
    chosen = BUTTONS[action](config, band, chosen)
  elseif action == "measured" and element.type == "choose-elem-button" then
    local signal = element.elem_value
    if signals.is_wildcard(signal) then
      feedback.refuse(player, { "mac-gauge.no-wildcards" })
    else
      config.signal = signal
    end
  elseif action == "color" then
    local signal, light = element.elem_value, config.bands[chosen or 0]
    if signal and not settings.signal_color(signal) then
      feedback.refuse(player, { "mac-gauge.no-color" })
    elseif signal and light then
      light.signal, light.custom = signal, nil
    end
  elseif number and (action == "full" or action == "empty") then
    config[action] = number
  elseif number and action == "from" and config.bands[band] then
    if is_sliding then
      slide(config, band, number)
    else
      config.bands[band].from = number
    end
  elseif number and action == "mix" and config.bands[chosen or 0] then
    local light = config.bands[chosen]
    local color = light.color or { r = 0, g = 0, b = 0 }
    light.custom = { r = color.r or 0, g = color.g or 0, b = color.b or 0 }
    light.custom[channel] = math.max(0, math.min(255, number)) / 255
  end
  chooser.tags = { band = chosen, count = #config.bands }
  return config, is_typing and element or nil
end

return gui
