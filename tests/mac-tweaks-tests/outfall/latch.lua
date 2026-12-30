-- Tests of the outfall's latch: how it switches, its panel, and what keeps its settings.

local make_shore = require("__mac-tweaks-tests__.outfall.shore")
local handlers = require("__mac-offshore-outfall__.scripts.outfall").events
local latch = require("__mac-offshore-outfall__.scripts.latch")
local latch_panel = require("__mac-offshore-outfall__.scripts.panel")

local OUTFALL = "mac-offshore-outfall"
local WATER = "water"

return function(env)
  local check, equal, at, surface, player =
    env.check, env.equal, env.at, env.surface, env.player
  local shore = make_shore(env)
  local place, wired_signal = shore.place, shore.wired_signal
  local A, LATCH, TAG = shore.A, shore.LATCH, shore.TAG

  -- SR latch --------------------------------------------------------------------------------------------------------
  local latched, lwhere, ld = place(WATER, "south", "water")
  local lsend = wired_signal(latched, lwhere, ld)
  latched.destroy()
  local ghost = surface.create_entity({
    name = "entity-ghost",
    inner_name = OUTFALL,
    position = lwhere,
    direction = ld[1],
    force = "player",
    tags = { [TAG] = LATCH },
  })
  local _, revived = ghost.revive({ raise_revive = true })
  latched = revived
  lsend = wired_signal(latched, { x = lwhere.x, y = lwhere.y - 1 }, ld)
  lsend("signal-A", 50)
  local sequence = {
    { 50, false },
    { 150, true },
    { 50, true },
    { 10, false },
    { 50, false },
    { 101, true },
    { 20, true },
    { 19, false },
  }
  for index, case in ipairs(sequence) do
    at(10 + index * 10, function()
      lsend("signal-A", case[1])
    end)
    at(17 + index * 10, function()
      equal(
        not latched.disabled_by_script,
        case[2],
        "latch step " .. index .. " with A=" .. case[1]
      )
      equal(latched.custom_status == nil, case[2], "latch status step " .. index)
    end)
  end
  -- Set wins over Reset.
  local both, bwhere, bd = place(WATER, "south", "water")
  both.destroy()
  local both_config = {
    enabled = true,
    set = { signal = A, comparator = ">", constant = 0 },
    reset = { signal = A, comparator = ">", constant = 0 },
  }
  ghost = surface.create_entity({
    name = "entity-ghost",
    inner_name = OUTFALL,
    position = bwhere,
    direction = bd[1],
    force = "player",
    tags = { [TAG] = both_config },
  })
  _, both = ghost.revive({ raise_revive = true })
  local bsend = wired_signal(both, bwhere, bd)
  bsend("signal-A", 5)
  at(20, function()
    equal(both.disabled_by_script, false, "Set wins when both hold")
  end)

  local unlatched = place(WATER, "east")
  local green, gposition, gd = shore.latched(LATCH)
  local gsend =
    wired_signal(green, gposition, gd, defines.wire_connector_id.circuit_green)
  gsend("signal-A", 150)
  at(20, function()
    equal(green.disabled_by_script, false, "a latch listens to the green wire")
    for comparator, expected in pairs({
      [">"] = "false false true",
      ["<"] = "true false false",
      ["="] = "false true false",
      ["≥"] = "false true true",
      ["≤"] = "true true false",
      ["≠"] = "true false true",
    }) do
      local results = {}
      for constant = 151, 149, -1 do
        local config = latch.default_config()
        config.set = { signal = A, comparator = comparator, constant = constant }
        results[#results + 1] = tostring(latch.next_state(green, config, false))
      end
      equal(
        table.concat(results, " "),
        expected,
        "150 " .. comparator .. " 151, 150 and 149"
      )
    end
  end)

  -- With a condition as well --------------------------------------------------------------------------------------------
  local double, dposition, dd = place(WATER, "north", "water")
  double.copy_settings(green, player)
  local double_behavior = double.get_or_create_control_behavior()
  double_behavior.circuit_enable_disable = true
  double_behavior.circuit_condition =
    { first_signal = A, comparator = "<", constant = 200 }
  local dsend = wired_signal(double, dposition, dd)
  for index, case in ipairs({
    { 150, true, "the latch is on and the condition is met" },
    { 250, false, "only the latch is on" },
    { 10, false, "only the condition is met" },
  }) do
    local pumped
    at(index * 40, function()
      dsend("signal-A", case[1])
    end)
    at(index * 40 + 10, function()
      pumped = double.products_finished
    end)
    at(index * 40 + 30, function()
      equal(
        double.products_finished > pumped,
        case[2],
        "whether it runs when " .. case[3]
      )
    end)
  end

  -- The latch panel ---------------------------------------------------------------------------------------------------
  at(100, function()
    player.opened = both
    local panel = player.gui.relative.mac_outfall_latch
    check(panel, "opens the latch panel next to the outfall's window")
    if panel then
      local content = panel.content
      local conditions = content.conditions
      equal(content.use_latch.state, true, "panel: the latch is in use")
      equal(conditions.set.watched_signal.elem_value.name, "signal-A", "panel: signal")
      equal(conditions.set_label.enabled, true, "panel: a used condition isn't gray")
      equal(
        content.latch_state.status_text.caption[1],
        "mac-outfall.state-on",
        "panel: shows the state"
      )

      local function before()
        local condition = { signal = A, comparator = ">", constant = 7 }
        return {
          config = { enabled = true, set = condition, reset = condition },
          on = true,
        }
      end
      local field = conditions.set.threshold
      local function type_in(text)
        field.text = text
        local _, config = latch_panel.edited_config(
          { element = field, player_index = player.index },
          before
        )
        return config and config.set.constant
      end
      equal(type_in("-"), 7, "panel: half a number changes nothing")
      equal(field.style.name, "invalid_value_textfield", "panel: and turns red")
      equal(type_in("-12"), -12, "panel: a whole one counts")
      equal(field.style.name, "textbox", "panel: and isn't red any more")

      conditions.set.comparison.selected_index = 4
      content.use_latch.state = false
      local _, edited = latch_panel.edited_config(
        { element = content.use_latch, player_index = player.index },
        before
      )
      equal(edited and edited.set.comparator, "≥", "panel: takes the comparator")
      equal(edited and edited.enabled, false, "panel: takes the checkbox")

      local picker = conditions.reset.watched_signal
      picker.elem_value = { type = "virtual", name = "signal-each" }
      local _, config = latch_panel.edited_config(
        { element = picker, player_index = player.index },
        before
      )
      equal(picker.elem_value.name, "signal-A", "panel: refuses a signal for many")
      equal(
        config and config.reset.signal.name,
        "signal-A",
        "panel: and keeps the one that was there"
      )
    end
    player.opened = nil
    equal(player.gui.relative.mac_outfall_latch, nil, "closes the latch panel again")

    player.opened = unlatched
    local label = player.gui.relative.mac_outfall_latch.content.conditions.set_label
    equal(label.enabled, false, "panel: an unused condition is gray")
    unlatched.copy_settings(both, player)
    equal(label.enabled, true, "an open panel shows pasted settings")
    player.opened = nil
  end)

  -- A number from a blueprint -------------------------------------------------------------------------------------------
  local cleaned =
    latch.sanitize({ set = { constant = 1.5 }, reset = { constant = 1e12 } })
  equal(cleaned.set.constant, 2, "a blueprint's number is made whole")
  equal(cleaned.reset.constant, 2147483647, "and kept to what a wire can carry")

  -- Replacing ------------------------------------------------------------------------------------------------------------
  if prototypes.quality["uncommon"] then
    local better = { name = OUTFALL, quality = "uncommon" }
    local by_hand, hposition = place(WATER, "north", "water")
    local by_robot, rposition = place(WATER, "north", "water")
    at(115, function()
      by_hand.copy_settings(latched, player)
      by_robot.copy_settings(latched, player)
      equal(by_hand.disabled_by_script, true, "a pasted latch starts switched off")
    end)
    at(150, function()
      local from = player.position
      player.teleport({ hposition.x, hposition.y + 4 })
      player.cursor_stack.set_stack({ name = OUTFALL, count = 1, quality = "uncommon" })
      player.build_from_cursor({
        position = hposition,
        direction = defines.direction.north,
      })
      player.clear_cursor()
      player.teleport(from)
      by_robot.order_upgrade({ target = better, force = "player" })
      by_robot.apply_upgrade()
    end)
    at(153, function()
      for how, spot in pairs({ ["by hand"] = hposition, upgraded = rposition }) do
        local filter = { name = OUTFALL, position = spot }
        local new = surface.find_entities_filtered(filter)[1]
        equal(new and new.quality.name, "uncommon", how .. ": replaced by a better one")
        equal(new and new.disabled_by_script, true, how .. ": keeps its latch")
      end
    end)
  end

  -- Mods can't send events of windows to each other, so this calls the mod's own handler. A ghost keeps its settings to
  -- itself, so nothing gets mixed up with what the mod has stored.
  at(155, function()
    local ghost_outfall = surface.create_entity({
      name = "entity-ghost",
      ghost_name = OUTFALL,
      position = bwhere,
      direction = bd[1],
      force = "player",
      tags = { [TAG] = LATCH },
    })
    player.opened = ghost_outfall
    local field = player.gui.relative.mac_outfall_latch.content.conditions.set.threshold
    local function fill_in(name, text)
      field.text = text
      handlers[name]({ name = name, element = field, player_index = player.index })
    end
    fill_in(defines.events.on_gui_text_changed, "")
    equal(field.text, "", "panel: a field is left alone while somebody types in it")
    fill_in(defines.events.on_gui_confirmed, "")
    equal(field.text, "100", "panel: Enter brings back the number that counts")
    equal(field.style.name, "textbox", "panel: which isn't red")
    fill_in(defines.events.on_gui_confirmed, "99999999999")
    equal(field.text, "2147483647", "panel: Enter shows the most a wire can carry")

    -- There is only one player here, so an event of the mod stands in for another one.
    local source = surface.create_entity({
      name = "entity-ghost",
      ghost_name = OUTFALL,
      position = { bwhere.x + 4, bwhere.y },
      direction = bd[1],
      force = "player",
      tags = { [TAG] = both_config },
    })
    local pasted = defines.events.on_entity_settings_pasted
    local function somebody_pastes()
      handlers[pasted]({
        source = source,
        destination = ghost_outfall,
        player_index = player.index + 1,
      })
    end
    fill_in(defines.events.on_gui_text_changed, "-")
    somebody_pastes()
    equal(field.text, "-", "panel: others leave half a number alone")
    equal(field.style.name, "invalid_value_textfield", "panel: which stays red")
    fill_in(defines.events.on_gui_confirmed, "-")
    equal(field.text, "0", "panel: Enter shows the number that came from somebody else")
    fill_in(defines.events.on_gui_text_changed, "00")
    somebody_pastes()
    equal(field.text, "00", "panel: others leave the same number alone")
    source.destroy()

    local somebody_else = player.index + 1
    field.text = "5"
    latch_panel.refresh(ghost_outfall, { config = LATCH, on = false }, somebody_else)
    equal(field.text, "100", "panel: shows what somebody else types")

    local content = player.gui.relative.mac_outfall_latch.content
    content.use_latch.state = false
    local name = defines.events.on_gui_checked_state_changed
    handlers[name]({
      name = name,
      element = content.use_latch,
      player_index = player.index,
    })
    equal(ghost_outfall.tags[TAG].enabled, false, "panel: the checkbox counts at once")
    player.opened = nil
    ghost_outfall.destroy()
  end)

  at(160, function()
    player.opened = green
    gsend("signal-A", 10)
  end)
  at(165, function()
    equal(
      player.gui.relative.mac_outfall_latch.content.latch_state.status_text.caption[1],
      "mac-outfall.state-off",
      "an open panel follows the latch"
    )
    player.opened = nil
  end)

  -- Cloning -------------------------------------------------------------------------------------------------------------
  local _, over = shore.latched(LATCH)
  local _, model_position = place(WATER, "north")
  at(130, function()
    surface.clone_area({
      source_area = {
        { model_position.x - 1, model_position.y - 1 },
        { model_position.x + 1, model_position.y + 1 },
      },
      destination_area = { { over.x - 1, over.y - 1 }, { over.x + 1, over.y + 1 } },
      clear_destination_entities = true,
    })
  end)
  at(133, function()
    local filter = { name = OUTFALL, position = over }
    local clones = surface.find_entities_filtered(filter)
    equal(#clones, 1, "a clone replaces the outfall that was there")
    equal(
      clones[1] and clones[1].disabled_by_script,
      false,
      "a clone without a latch doesn't take over the one from before"
    )
  end)

  -- Death ---------------------------------------------------------------------------------------------------------------
  at(110, function()
    local copy = latched.clone({ position = { lwhere.x + 4, lwhere.y } })
    check(copy and copy.disabled_by_script, "a clone keeps the latch and its state")
    if copy then
      copy.destroy()
    end
  end)
  at(120, function()
    equal(
      latched.valid and latched.disabled_by_script,
      true,
      "latch is off after the sequence"
    )
    latched.die()
    local ghosts = surface.find_entities_filtered({ ghost_name = OUTFALL })
    equal(#ghosts, 1, "dead outfall leaves a ghost")
    local tags = ghosts[1] and ghosts[1].tags and ghosts[1].tags[TAG]
    equal(tags and tags.set.constant, 100, "ghost keeps the latch settings")
  end)
end
