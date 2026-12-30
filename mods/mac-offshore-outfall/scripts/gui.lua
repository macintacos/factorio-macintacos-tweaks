-- The SR latch panel, docked to the right of the outfall's own window.

local constants = require("features.offshore-outfall.constants")
local latch = require("features.offshore-outfall.latch")

local gui = {}

local FRAME = "mac_outfall_latch"
local INT_MIN, INT_MAX = -2147483648, 2147483647
local WILDCARDS = { ["signal-everything"] = true, ["signal-anything"] = true, ["signal-each"] = true }

local comparator_index = {}
for index, comparator in ipairs(latch.comparators) do
  comparator_index[comparator] = index
end

local function add_condition(parent, name)
  parent.add({
    type = "label", caption = { "mac-outfall." .. name }, tooltip = { "mac-outfall." .. name .. "-tooltip" },
  })
  local row = parent.add({ type = "flow", name = name, direction = "horizontal" })
  row.style.vertical_align = "center"
  local tags = { mac_outfall = true }
  row.add({
    type = "choose-elem-button", name = "watched_signal", elem_type = "signal", style = "slot_button_in_shallow_frame", tags = tags,
  })
  row.add({
    type = "drop-down", name = "comparison", items = latch.comparators, style = "circuit_condition_comparator_dropdown",
    tags = tags,
  })
  local constant = row.add({
    type = "textfield", name = "threshold", numeric = true, allow_negative = true, lose_focus_on_confirm = true, tags = tags,
  })
  constant.style.width = 100
  constant.style.horizontal_align = "center"
end

local function panel(player)
  local frame = player.gui.relative[FRAME]
  return frame and frame.valid and frame.content or nil
end

local function show(content, config, on, keep_text)
  content.use_latch.state = config.enabled
  for _, name in pairs({ "set", "reset" }) do
    local row, condition = content.conditions[name], config[name]
    row.watched_signal.elem_value = condition.signal
    row.comparison.selected_index = comparator_index[condition.comparator]
    if not keep_text then
      row.threshold.text = tostring(condition.constant)
    end
    for _, element in pairs(row.children) do
      element.enabled = config.enabled
    end
  end
  content.latch_state.visible = config.enabled
  content.latch_state.diode.sprite = on and "utility/status_working" or "utility/status_not_working"
  content.latch_state.status_text.caption = { on and "mac-outfall.state-on" or "mac-outfall.state-off" }
end

function gui.open(player, entity, config, on)
  gui.close(player)
  local frame = player.gui.relative.add({
    type = "frame",
    name = FRAME,
    direction = "vertical",
    caption = { "mac-outfall.latch" },
    anchor = {
      gui = defines.relative_gui_type.assembling_machine_gui,
      position = defines.relative_gui_position.right,
      name = constants.entity,
      ghost_mode = "both",
    },
  })
  local content = frame.add({
    type = "frame", name = "content", direction = "vertical", style = "inside_shallow_frame_with_padding_and_vertical_spacing",
  })
  content.add({
    type = "checkbox", name = "use_latch", state = false, caption = { "mac-outfall.use-latch" },
    tooltip = { "mac-outfall.use-latch-tooltip" }, style = "caption_checkbox", tags = { mac_outfall = true },
  })
  local conditions = content.add({ type = "flow", name = "conditions", direction = "vertical" })
  add_condition(conditions, "set")
  add_condition(conditions, "reset")
  local state = content.add({ type = "flow", name = "latch_state", direction = "horizontal" })
  state.style.vertical_align = "center"
  state.add({ type = "sprite", name = "diode", style = "status_image" }).style.stretch_image_to_widget_size = true
  state.add({ type = "label", name = "status_text" })
  show(content, config, on)
end

function gui.close(player)
  local frame = player and player.gui.relative[FRAME]
  if frame then
    frame.destroy()
  end
end

-- Runs callback(content, player) for everyone who has this outfall open.
local function for_each_viewer(entity, callback)
  for _, player in pairs(game.connected_players) do
    if player.opened == entity then
      local content = panel(player)
      if content then
        callback(content, player)
      end
    end
  end
end

-- editor_index: the player who is typing, whose text fields are left alone.
function gui.refresh(entity, config, on, editor_index)
  for_each_viewer(entity, function(content, player)
    show(content, config, on, player.index == editor_index)
  end)
end

function gui.show_state(entity, on)
  for_each_viewer(entity, function(content)
    content.latch_state.diode.sprite = on and "utility/status_working" or "utility/status_not_working"
    content.latch_state.status_text.caption = { on and "mac-outfall.state-on" or "mac-outfall.state-off" }
  end)
end

local function read_condition(row)
  local constant = math.floor(tonumber(row.threshold.text) or 0)
  return {
    signal = row.watched_signal.elem_value,
    comparator = latch.comparators[row.comparison.selected_index],
    constant = math.max(INT_MIN, math.min(INT_MAX, constant)),
  }
end

-- If the event came from our panel, returns the open outfall (or ghost) and the settings now shown.
function gui.edited_config(event)
  local element = event.element
  if not (element and element.valid and element.tags.mac_outfall) then
    return nil
  end
  local player = game.get_player(event.player_index)
  local content, entity = panel(player), player.opened
  if not (content and entity and entity.object_name == "LuaEntity") then
    return nil
  end
  if element.type == "choose-elem-button" then
    local signal = element.elem_value
    if signal and signal.type == "virtual" and WILDCARDS[signal.name] then
      element.elem_value = nil
      player.create_local_flying_text({ text = { "mac-outfall.no-wildcards" }, create_at_cursor = true })
    end
  end
  return entity, {
    enabled = content.use_latch.state,
    set = read_condition(content.conditions.set),
    reset = read_condition(content.conditions.reset),
  }
end

return gui
