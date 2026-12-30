-- The SR latch panel, docked to the right of the outfall's own window.

local feedback = require("__mac-core__.scripts.feedback")
local signals = require("__mac-core__.scripts.signals")
local constants = require("__mac-offshore-outfall__.constants")
local latch = require("__mac-offshore-outfall__.scripts.latch")

local panel = {}

local FRAME = "mac_outfall_latch"

local comparator_index = {}
for index, comparator in ipairs(latch.comparators) do
  comparator_index[comparator] = index
end

local function add_condition(parent, name)
  parent.add({
    type = "label",
    name = name .. "_label",
    caption = { "mac-outfall." .. name },
    tooltip = { "mac-outfall." .. name .. "-tooltip" },
  })
  local row = parent.add({ type = "flow", name = name, direction = "horizontal" })
  row.style.vertical_align = "center"
  local tags = { mac_outfall = true }
  row.add({
    type = "choose-elem-button",
    name = "watched_signal",
    elem_type = "signal",
    style = "slot_button_in_shallow_frame",
    tags = tags,
  })
  row.add({
    type = "drop-down",
    name = "comparison",
    items = latch.comparators,
    style = "circuit_condition_comparator_dropdown",
    tags = tags,
  })
  local constant = row.add({
    type = "textfield",
    name = "threshold",
    numeric = true,
    allow_negative = true,
    lose_focus_on_confirm = true,
    tags = tags,
  })
  constant.style.width = 100
  constant.style.horizontal_align = "center"
end

local function content_of(player)
  local frame = player.gui.relative[FRAME]
  return frame and frame.valid and frame.content or nil
end

local function show_state(content, on)
  content.latch_state.diode.sprite = on and "utility/status_working"
    or "utility/status_not_working"
  content.latch_state.status_text.caption =
    { on and "mac-outfall.state-on" or "mac-outfall.state-off" }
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
    content.conditions[name .. "_label"].enabled = config.enabled
    for _, element in pairs(row.children) do
      element.enabled = config.enabled
    end
  end
  content.latch_state.visible = config.enabled
  show_state(content, on)
end

--- Shows the panel next to the window that is opening.
---@param player LuaPlayer
---@param config LatchConfig
---@param on boolean
function panel.open(player, config, on)
  panel.close(player)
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
    type = "frame",
    name = "content",
    direction = "vertical",
    style = "inside_shallow_frame_with_padding_and_vertical_spacing",
  })
  content.add({
    type = "checkbox",
    name = "use_latch",
    state = false,
    caption = { "mac-outfall.use-latch" },
    tooltip = { "mac-outfall.use-latch-tooltip" },
    style = "caption_checkbox",
    tags = { mac_outfall = true },
  })
  local conditions =
    content.add({ type = "flow", name = "conditions", direction = "vertical" })
  add_condition(conditions, "set")
  add_condition(conditions, "reset")
  local state =
    content.add({ type = "flow", name = "latch_state", direction = "horizontal" })
  state.style.vertical_align = "center"
  state.add({ type = "sprite", name = "diode", style = "status_image" }).style.stretch_image_to_widget_size =
    true
  state.add({ type = "label", name = "status_text" })
  show(content, config, on)
end

---@param player LuaPlayer
function panel.close(player)
  local frame = player.gui.relative[FRAME]
  if frame then
    frame.destroy()
  end
end

-- Runs callback(content, player) for everyone who has this outfall open.
local function for_each_viewer(entity, callback)
  for _, player in pairs(game.connected_players) do
    if player.opened == entity then
      local content = content_of(player)
      if content then
        callback(content, player)
      end
    end
  end
end

--- Shows new settings to everyone who has this outfall open.
---@param entity LuaEntity
---@param config LatchConfig
---@param on boolean
---@param editor_index? uint32 the player who is typing, whose text fields are left alone
function panel.refresh(entity, config, on, editor_index)
  for_each_viewer(entity, function(content, player)
    show(content, config, on, player.index == editor_index)
  end)
end

--- Shows everyone who has this outfall open that its latch switched.
---@param entity LuaEntity
---@param on boolean
function panel.show_state(entity, on)
  for_each_viewer(entity, function(content)
    show_state(content, on)
  end)
end

---@return LatchCondition
local function read_condition(row)
  return {
    signal = row.watched_signal.elem_value,
    comparator = latch.comparators[row.comparison.selected_index] --[[@as string]],
    constant = signals.to_amount(tonumber(row.threshold.text) or 0),
  }
end

--- If the event came from our panel, returns the open outfall (or ghost) and the settings now shown.
---@param event table
---@return LuaEntity? entity
---@return LatchConfig? config
function panel.edited_config(event)
  local element = event.element
  if not (element and element.valid and element.tags.mac_outfall) then
    return nil
  end
  local player = game.players[event.player_index]
  local content, entity = content_of(player), player.opened
  if not (content and entity and entity.object_name == "LuaEntity") then
    return nil
  end
  if element.type == "choose-elem-button" then
    local signal = element.elem_value
    if signals.is_wildcard(signal) then
      element.elem_value = nil
      feedback.refuse(player, { "mac-outfall.no-wildcards" })
    end
  end
  return entity,
    {
      enabled = content.use_latch.state --[[@as boolean]],
      set = read_condition(content.conditions.set),
      reset = read_condition(content.conditions.reset),
    }
end

return panel
