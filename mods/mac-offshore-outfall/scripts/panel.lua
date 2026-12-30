-- The SR latch panel, docked to the right of the outfall's own window.

local feedback = require("__mac-core__.scripts.feedback")
local number_field = require("__mac-core__.scripts.number_field")
local signals = require("__mac-core__.scripts.signals")
local constants = require("__mac-offshore-outfall__.constants")
local latch = require("__mac-offshore-outfall__.scripts.latch")

local panel = {}

local FRAME = "mac_outfall_latch"
-- What shows of the 40 pixels of a slot: its art has an empty pixel at every edge, and that of a dropdown doesn't.
local SLOT_HEIGHT = 38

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
  }).style.height =
    SLOT_HEIGHT
  row.add({
    type = "textfield",
    name = "threshold",
    numeric = true,
    allow_negative = true,
    lose_focus_on_confirm = true,
    tags = { mac_outfall = true, width = 100 },
  })
end

local function content_of(player)
  local frame = player.gui.relative[FRAME]
  return frame and frame.valid and frame.content or nil
end

local STATE_SPRITES = {
  on = "utility/status_working",
  off = "utility/status_not_working",
  unused = "utility/status_inactive",
}

local function show_state(content, is_used, on)
  local state = not is_used and "unused" or on and "on" or "off"
  content.latch_state.diode.sprite = STATE_SPRITES[state]
  content.latch_state.status_text.caption = { "mac-outfall.state-" .. state }
end

-- keeps_text(field, constant) says whether to leave the text of a number field alone.
local function show(content, view, keeps_text)
  local config = view.config
  show_state(content, config.enabled, view.on)
  content.use_latch.state = config.enabled
  for _, name in pairs({ "set", "reset" }) do
    local row, condition = content.conditions[name], config[name]
    row.watched_signal.elem_value = condition.signal
    row.comparison.selected_index = comparator_index[condition.comparator]
    if not (keeps_text and keeps_text(row.threshold, condition.constant)) then
      row.threshold.text = tostring(condition.constant)
      number_field.mark(row.threshold, true)
    end
    content.conditions[name .. "_label"].enabled = config.enabled
    for _, element in pairs(row.children) do
      element.enabled = config.enabled
    end
  end
end

--- Shows the panel next to the window that is opening.
---@param player LuaPlayer
---@param view LatchView
function panel.open(player, view)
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

  local state =
    content.add({ type = "flow", name = "latch_state", direction = "horizontal" })
  state.style.vertical_align = "center"
  state.add({ type = "sprite", name = "diode", style = "status_image" }).style.stretch_image_to_widget_size =
    true
  state.add({ type = "label", name = "status_text" })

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

  show(content, view)
end

--- Removes the panel, if it is there.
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

-- Whether a text already comes to this number, or can't be read yet, because somebody is typing it.
local function can_stay(field, constant)
  local number = tonumber(field.text)
  return number == nil or signals.to_amount(number) == constant
end

--- Shows new settings to everyone who has this outfall open. Nobody loses what they are typing to somebody else.
---@param entity LuaEntity
---@param view LatchView
---@param editor_index? uint32 the player who changed them
---@param is_typing? boolean whether that player is still typing
function panel.refresh(entity, view, editor_index, is_typing)
  for_each_viewer(entity, function(content, player)
    show(content, view, function(field, constant)
      if player.index == editor_index then
        return is_typing
      end
      return can_stay(field, constant)
    end)
  end)
end

--- Shows everyone who has this outfall open that its latch switched.
---@param entity LuaEntity
---@param on boolean
function panel.show_state(entity, on)
  for_each_viewer(entity, function(content)
    show_state(content, content.use_latch.state, on)
  end)
end

-- What a row shows now. While its number can't be read, the one from before counts.
---@param before LatchCondition
---@return LatchCondition
local function read_condition(row, before)
  local number = tonumber(row.threshold.text)
  number_field.mark(row.threshold, number ~= nil)
  return {
    signal = row.watched_signal.elem_value,
    comparator = latch.comparators[row.comparison.selected_index] --[[@as LatchComparator]],
    constant = number and signals.to_amount(number) or before.constant,
  }
end

--- If the event came from our panel, returns the open outfall (or ghost) and the settings now shown.
---@param event table
---@param view_of fun(entity: LuaEntity): LatchView to look up the settings from before
---@return LuaEntity? entity
---@return LatchConfig? config
function panel.edited_config(event, view_of)
  local element = event.element
  if not (element and element.valid and element.tags.mac_outfall) then
    return nil
  end
  local player = game.players[event.player_index]
  local content, entity = content_of(player), player.opened
  if not (content and entity and entity.object_name == "LuaEntity") then
    return nil
  end
  local before = view_of(entity).config
  if element.type == "choose-elem-button" and signals.is_wildcard(element.elem_value) then
    element.elem_value = before[element.parent.name].signal
    feedback.refuse(player, { "mac-outfall.no-wildcards" })
  end
  return entity,
    {
      enabled = content.use_latch.state --[[@as boolean]],
      set = read_condition(content.conditions.set, before.set),
      reset = read_condition(content.conditions.reset, before.reset),
    }
end

return panel
