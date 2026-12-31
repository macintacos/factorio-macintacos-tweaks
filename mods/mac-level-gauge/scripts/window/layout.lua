-- The parts of the window, without anything in them yet.

local constants = require("__mac-level-gauge__.constants")
local facing = require("__mac-level-gauge__.scripts.facing")
local palette = require("__mac-level-gauge__.scripts.palette")

local layout = {}

--- The name of the window in gui.screen.
layout.FRAME = "mac_gauge"
--- The colors of a mix, in the order of their rows.
layout.CHANNELS = { "r", "g", "b" }
--- The ends of the scale, in the order of their rows.
layout.ENDS = { "full", "empty" }
layout.SWATCH, layout.SMALL_SWATCH = "mac_gauge_swatch", "mac_gauge_small_swatch"

local CHANNEL_SLIDERS = { r = "red_slider", g = "green_slider", b = "blue_slider" }
-- How much taller the window is with the picture above the settings instead of beside them.
local VIEW_HEIGHT = 132
-- The height of a row of the levels, of the colors to choose from, and of the window without either.
local ROW_HEIGHT, CHOOSER_HEIGHT, SPARE_HEIGHT = 40, 232, 330
-- What the window needs around the part that scrolls.
local FIXED_HEIGHT = 140

local function tags(action, band, channel)
  return { mac_gauge = action, band = band, channel = channel }
end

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
  local is_lying = facing.is_lying(entity)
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
  camera.style.height = is_lying and 120 or 328
  if is_lying then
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
  header.style.padding = { 8, 12, 8, 12 }
  -- Always room for both lines, so that nothing below moves when the reading comes or goes.
  header.style.height = 60

  local lines = header.add({ type = "table", name = "lines", column_count = 2 })
  lines.style.vertical_align = "center"
  lines.style.horizontal_spacing = 8
  lines.style.vertical_spacing = 4

  local dot = lines.add({ type = "flow", name = "dot" })
  dot.style.width = 16
  dot.style.horizontal_align = "center"
  dot.add({ type = "sprite", name = "diode", style = "status_image" }).style.stretch_image_to_widget_size =
    true
  dot.add({ type = "progressbar", name = "lit", value = 1, style = "mac_gauge_dot" })

  lines.add({ type = "label", name = "status" })
  lines.add({ type = "empty-widget" })
  lines.add({ type = "label", name = "detail" })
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
  for _, name in ipairs(layout.ENDS) do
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

-- The usual way is on the left of the switch, where it starts.
local function add_fill(parent, is_lying)
  local usual, other = is_lying and "right" or "up", is_lying and "left" or "down"
  local tooltip = { "mac-gauge.fill-tooltip" }
  local row = parent.add({ type = "flow", name = "fill", direction = "horizontal" })
  row.style.vertical_align = "center"
  row.style.horizontal_spacing = 12
  row.add({ type = "label", caption = { "mac-gauge.fill" }, tooltip = tooltip })
  row.add({
    type = "switch",
    name = "way",
    left_label_caption = { "mac-gauge.fill-" .. usual },
    right_label_caption = { "mac-gauge.fill-" .. other },
    tooltip = tooltip,
    tags = tags("fill"),
  })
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
  rows.style.vertical_spacing = 4
  rows.style.column_alignments[7] = "right"
  parent.add({
    type = "button",
    name = "add_level",
    tags = tags("add"),
    caption = { "", "[img=" .. constants.icons .. "add]", { "mac-gauge.add" } },
  })
end

--- Fills the table of levels with empty rows, from the highest level down.
---@param rows LuaGuiElement
---@param count integer
function layout.build_rows(rows, count)
  rows.clear()
  rows.tags = { count = count }
  for band = count, 1, -1 do
    local move =
      rows.add({ type = "flow", name = "move" .. band, direction = "horizontal" })
    move.style.horizontal_spacing = 0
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
      layout.SWATCH,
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
  for index, entry in ipairs(palette.entries) do
    add_swatch(
      presets,
      "preset" .. index,
      layout.SMALL_SWATCH,
      { mac_gauge = "preset", entry = index },
      { "mac-gauge.color-" .. entry.name }
    )
  end
  local rows = chooser.add({ type = "table", name = "rows", column_count = 3 })
  rows.style.vertical_align = "center"
  rows.style.horizontal_spacing = 8
  for _, channel in ipairs(layout.CHANNELS) do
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

--- How high the window is, without the interface scale.
---@param count integer of levels
---@param has_chooser boolean
---@param extra integer the extra_height in the tags of the body
---@return integer
function layout.height(count, has_chooser, extra)
  return SPARE_HEIGHT + extra + count * ROW_HEIGHT + (has_chooser and CHOOSER_HEIGHT or 0)
end

--- Builds the window, with a live picture of the gauge.
---@param player LuaPlayer
---@param entity LuaEntity
---@return LuaGuiElement frame
function layout.build(player, entity)
  local is_lying = facing.is_lying(entity)
  local frame = player.gui.screen.add({
    type = "frame",
    name = layout.FRAME,
    direction = "vertical",
    tags = tags("window"),
  })
  frame.auto_center = true
  add_title_bar(frame)
  local body = frame.add({
    type = "flow",
    name = "body",
    direction = is_lying and "vertical" or "horizontal",
  })
  body.style[is_lying and "vertical_spacing" or "horizontal_spacing"] = 12
  body.tags = { extra_height = is_lying and VIEW_HEIGHT or 0 }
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
  scroll.style.maximal_height = math.floor(
    player.display_resolution.height / player.display_scale
      - FIXED_HEIGHT
      - body.tags.extra_height
  )
  local content = scroll.add({ type = "flow", name = "content", direction = "vertical" })
  content.style.padding = 12
  content.style.vertical_spacing = 8
  add_reading(content)
  add_fill(content, is_lying)
  content.add({ type = "line" })
  add_levels(content)
  add_chooser(content)
  return frame
end

return layout
