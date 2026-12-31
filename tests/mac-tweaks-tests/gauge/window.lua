-- Tests of the window of a gauge.

local make_field = require("__mac-tweaks-tests__.gauge.field")
local bands = require("__mac-level-gauge__.scripts.bands")
local edit = require("__mac-level-gauge__.scripts.window.edit")
local handlers = require("__mac-level-gauge__.scripts.gauge").events
local colors = require("__mac-level-gauge__.scripts.colors")
local settings = require("__mac-level-gauge__.scripts.settings")

local GAUGE = "mac-level-gauge"

return function(env)
  local check, equal, at, surface, player =
    env.check, env.equal, env.at, env.surface, env.player
  local field = make_field(env)
  local rig, fill, slots, window_of, config_of =
    field.rig, field.fill, field.slots, field.window_of, field.config_of

  local plain = field.gauge_at({ 290.5, 0 })
  for index, direction in pairs({ defines.direction.north, defines.direction.east }) do
    local opened = rig(250, 0, 12000, direction)
    at(20 + index * 30, function()
      local panel = window_of(opened)
      local content = panel.scroll.content
      equal(
        content.reading.measured.elem_value and content.reading.measured.elem_value.name,
        "iron-plate",
        "window: signal"
      )
      equal(content.reading.ends.full.text, "12000", "window: full")
      equal(content.levels.slider2.slider_value, 30, "window: start of a level")
      equal(
        content.levels.amount2.caption[2],
        "3,600",
        "window: start of a level as an amount"
      )
      equal(
        content.levels.name2.caption[1],
        "mac-gauge.level-half-full",
        "window: name of a level"
      )
      equal(content.levels.swatch3.color.style.color.g, 1, "window: color")
      equal(
        content.chooser.visible,
        false,
        "window: the colors to choose from open on a click"
      )
      equal(panel.header.lines.detail.caption[3], "250", "window: measured amount")
      equal(
        panel.header.lines.detail.caption[2][1],
        prototypes.item["iron-plate"].localised_name[1],
        "window: name of what is measured"
      )
      equal(
        panel.header.lines.status.caption[1],
        "mac-gauge.level-now",
        "window: level at the moment"
      )
      equal(content.fill.way.switch_state, "left", "window: fills the usual way")
      equal(
        content.fill.way.left_label_caption[1],
        index == 1 and "mac-gauge.fill-up" or "mac-gauge.fill-right",
        "window: says which way that is"
      )
      equal(
        content.fill.way.right_label_caption[1],
        index == 1 and "mac-gauge.fill-down" or "mac-gauge.fill-left",
        "window: and what the other way is"
      )
      equal(player.opened, player.gui.screen.mac_gauge, "the window can be closed with E")
    end)
    at(40 + index * 30, function()
      if index == 1 then
        player.opened = nil
        equal(player.gui.screen.mac_gauge, nil, "closes on E")
      else
        opened.destroy()
      end
    end)
  end
  at(115, function()
    equal(player.gui.screen.mac_gauge, nil, "closes when the gauge is gone")
    local ghost = surface.create_entity({
      name = "entity-ghost",
      ghost_name = GAUGE,
      position = { 280.5, 50 },
      force = "player",
    })
    local panel = window_of(ghost)
    equal(
      panel.header.lines.status.caption[1],
      "mac-gauge.ghost",
      "a ghost can be set up too"
    )
    equal(
      panel.header.lines.detail.caption[1],
      "mac-gauge.fix-ghost",
      "window: says when a ghost's settings apply"
    )
    ghost.destroy()
    equal(
      window_of(plain).header.lines.detail.caption[1],
      "mac-gauge.fix-signal",
      "window: says what is missing"
    )
    player.opened = nil
  end)

  local built
  at(230, function()
    local ghost = surface.create_entity({
      name = "entity-ghost",
      ghost_name = GAUGE,
      position = { 284.5, 50 },
      force = "player",
    }) --[[@as LuaEntity]]
    window_of(ghost)
    _, built = ghost.revive({ raise_revive = true })
  end)
  at(245, function()
    check(built and built.valid, "a ghost gets built while its window is open")
    equal(player.gui.screen.mac_gauge, nil, "the window of the ghost closes")
  end)

  -- The game closes a window without an event when its player dies or becomes a spectator.
  at(160, function()
    window_of(plain)
    player.set_controller({ type = defines.controllers.spectator })
    equal(player.opened, nil, "a spectator has no window open")
  end)
  at(175, function()
    equal(player.gui.screen.mac_gauge, nil, "the window closes when the player dies")
    player.set_controller({ type = defines.controllers.god })
    player.create_character()
  end)

  -- Too far away to be on the screen ------------------------------------------------------------------------------------
  local far, far_source = rig(100, 0, 1000, nil, { -230, -230 })
  field.power_at(-232, -236)
  at(180, function()
    window_of(far)
  end)
  at(195, function()
    fill(far_source, 1, 1, { type = "item", name = "iron-plate" }, 800)
  end)
  at(220, function()
    local lines = player.gui.screen.mac_gauge.body.panel.header.lines
    equal(lines.detail.caption[3], "800", "an open window follows its gauge")
    local color = lines.dot.lit.style.color
    check(color.g > color.r, "the dot of the window has the color of the level")
    player.opened = nil
  end)

  local unsorted = rig(500)
  fill(unsorted, 3, 1, { type = "virtual", name = "signal-red" }, 90)
  at(120, function()
    window_of(unsorted)
    equal(
      slots(unsorted),
      "iron-plate=1000 - iron-plate=0 - signal-yellow=30 - signal-green=70 - signal-red=90 -",
      "the window puts the levels in order"
    )
    player.opened = nil
  end)

  local everything = { type = "virtual", name = "signal-everything" }
  local _, refusal = edit.apply(
    settings.defaults(),
    { action = "measured", how = "picked", signal = everything }
  )
  equal(refusal, "no-wildcards", "says why it can't measure everything")

  -- Levels in the window ----------------------------------------------------------------------------------------------
  -- Mods can't send clicks to each other, so this calls the mod's own handlers, with the storage of the tests here. A
  -- ghost is all they need for that. A gauge would get a second lamp.
  local edited = surface.create_entity({
    name = "entity-ghost",
    ghost_name = GAUGE,
    position = { 276.5, 50 },
    force = "player",
  })
  settings.write(edited, settings.defaults())
  at(125, function()
    local panel = window_of(edited)
    local content = panel.scroll.content
    storage.viewers = { [player.index] = edited }
    local function send(name, element, value)
      if name == "text" then
        element.text = value
      elseif name == "slide" then
        element.slider_value = value
      elseif name == "pick" then
        element.elem_value = value
      elseif name == "switch" then
        element.switch_state = value
      end
      local events = {
        click = defines.events.on_gui_click,
        text = defines.events.on_gui_text_changed,
        slide = defines.events.on_gui_value_changed,
        enter = defines.events.on_gui_confirmed,
        pick = defines.events.on_gui_elem_changed,
        switch = defines.events.on_gui_switch_state_changed,
      }
      handlers[events[name]]({
        name = events[name],
        element = element,
        player_index = player.index,
      })
    end
    local function levels()
      local list = {}
      for index, band in ipairs(config_of(edited).bands) do
        local name = band.custom and "custom" or tostring(band.signal.name)
        list[index] = band.from .. " " .. name:gsub("signal%-", "")
      end
      return table.concat(list, ", ")
    end
    local rows = content.levels
    equal(levels(), "0 red, 30 yellow, 70 green", "three levels to start with")

    send("click", content.add_level)
    equal(
      levels(),
      "0 red, 30 yellow, 50 custom, 70 green",
      "a new level goes where there is the most room"
    )
    equal(content.chooser.visible, true, "the colors of a new level are open")
    equal(content.chooser.tags.band, 3, "the new level is the chosen one")
    equal(
      content.chooser.palette.preset4.style.name,
      "mac_gauge_small_swatch_chosen",
      "lime comes between yellow and green"
    )
    send("click", rows.insert1)
    equal(
      levels(),
      "0 red, 15 custom, 30 yellow, 50 custom, 70 green",
      "a level can go in between two others"
    )
    equal(
      content.chooser.palette.preset2.style.name,
      "mac_gauge_small_swatch_chosen",
      "orange comes between red and yellow"
    )
    send("click", rows.insert5)
    equal(
      levels(),
      "0 red, 15 custom, 30 yellow, 50 custom, 70 green, 85 cyan",
      "a level can go on top"
    )
    send("click", rows.remove2)
    send("click", rows.remove3)
    equal(levels(), "0 red, 30 yellow, 70 green, 85 cyan", "levels can be removed")
    equal(content.chooser.tags.band, 4, "the chosen level stays chosen when others go")
    send("click", rows.move4.down)
    equal(
      levels(),
      "0 red, 30 yellow, 70 cyan, 85 green",
      "moving a level swaps the colors"
    )
    equal(content.chooser.tags.band, 3, "the chosen level stays chosen when it moves")
    send("click", rows.move3.up)
    send("click", rows.remove4)
    equal(content.chooser.visible, false, "removing the chosen level closes its colors")

    for _ = 1, 9 do
      send("click", content.add_level)
    end
    local config = config_of(edited)
    equal(#config.bands, 10, "up to ten levels")
    equal(content.add_level.enabled, false, "no more than ten levels")
    equal(rows.insert1.enabled, false, "no more than ten levels in between")
    for index, band in ipairs(config.bands) do
      for other = index + 1, 10 do
        check(
          not colors.same(
            band.color --[[@as GaugeColor]],
            config.bands[other].color --[[@as GaugeColor]]
          ),
          "new levels get colors of their own: " .. index .. " and " .. other
        )
      end
    end
    equal(
      edited.get_or_create_control_behavior().sections_count,
      12,
      "one section for every level"
    )
    for _ = 1, 9 do
      send("click", rows.remove1)
    end
    equal(#config_of(edited).bands, 1, "down to one level")
    equal(rows.remove1.enabled, false, "the last level stays")
    send("click", rows.remove1)
    equal(#config_of(edited).bands, 1, "the last level can't be removed")
    equal(
      edited.get_or_create_control_behavior().sections_count,
      3,
      "removed levels leave nothing behind"
    )

    -- Numbers
    settings.write(edited, settings.defaults())
    handlers[defines.events.on_blueprint_settings_pasted]({ entity = edited })
    send("slide", rows.slider2, 90)
    equal(levels(), "0 red, 69 yellow, 70 green", "a slider stops at the level above")
    send("slide", rows.slider3, 5)
    equal(levels(), "0 red, 69 yellow, 70 green", "a slider stops at the level below")
    send("slide", rows.slider2, 40)
    send("text", rows.from2, "8")
    send("text", rows.from2, "80")
    equal(rows.from2.text, "80", "a field is left alone while somebody types in it")
    equal(levels(), "0 red, 80 yellow, 70 green", "typed numbers count at once")
    equal(
      bands.at(config_of(edited), 0.9),
      2,
      "the highest level wins, whatever order they are in"
    )
    send("enter", rows.from2)
    equal(levels(), "0 red, 70 green, 80 yellow", "the rows are put in order after that")
    equal(rows.from2.text .. " " .. rows.from3.text, "70 80", "and show that")

    -- The arrows were enabled for the places from before the typing.
    settings.write(edited, settings.defaults())
    handlers[defines.events.on_blueprint_settings_pasted]({ entity = edited })
    send("text", rows.from1, "40")
    send("click", rows.move2.down)
    equal(
      levels(),
      "30 yellow, 40 red, 70 green",
      "a color can't move down from a level that became the lowest"
    )
    settings.write(edited, settings.defaults())
    handlers[defines.events.on_blueprint_settings_pasted]({ entity = edited })
    send("text", rows.from3, "20")
    send("click", rows.move2.up)
    equal(
      levels(),
      "0 red, 20 green, 30 yellow",
      "a color can't move up from a level that became the highest"
    )

    local ends = content.reading.ends
    for formula, amount in pairs({
      ["12k"] = 12000,
      ["12*480"] = 5760,
      ["(1+2)*1.5K"] = 4500,
      ["-3"] = -3,
      ["2M"] = 2000000,
      ["10G"] = 2147483647,
    }) do
      send("text", ends.full, formula)
      equal(config_of(edited).full, amount, "formula " .. formula)
      equal(ends.full.text, formula, "a formula stays while it is typed: " .. formula)
      equal(
        ends.full_result.caption ~= "",
        formula ~= tostring(amount),
        "a formula shows its result: " .. formula
      )
      send("enter", ends.full)
      equal(
        ends.full.text,
        tostring(amount),
        "a formula turns into its result: " .. formula
      )
    end
    send("text", ends.full, "750")
    for _, invalid in pairs({ "", " ", "12*", "abc", "1/0", "0/0", "1e999" }) do
      send("text", ends.full, invalid)
      equal(
        config_of(edited).full,
        750,
        "no number, so nothing changes: '" .. invalid .. "'"
      )
      equal(
        ends.full.style.name,
        "invalid_value_textfield",
        "no number, so the field is red: '" .. invalid .. "'"
      )
    end
    send("enter", ends.full)
    equal(ends.full.text, "750", "goes back to the last number")
    equal(ends.full.style.name, "textbox", "and isn't red any more")
    send("text", rows.from1, "100/8")
    send("enter", rows.from1)
    equal(rows.from1.text, "13", "percentages take formulas and are rounded")
    send("text", rows.from1, "150")
    send("enter", rows.from3)
    equal(config_of(edited).bands[3].from, 100, "no more than 100%")

    local way = content.fill.way
    send("switch", way, "right")
    equal(config_of(edited).is_reversed, true, "the switch turns the fill around")
    local usual = config_of(edited)
    usual.is_reversed = false
    settings.write(edited, usual)
    handlers[defines.events.on_blueprint_settings_pasted]({ entity = edited })
    equal(way.switch_state, "left", "the switch follows a change from elsewhere")

    local measured, same = content.reading.measured, content.chooser.same.signal
    send("pick", measured, { type = "item", name = "copper-plate" })
    equal(config_of(edited).signal.name, "copper-plate", "measures another signal")
    send("pick", measured, { type = "virtual", name = "signal-everything" })
    equal(config_of(edited).signal.name, "copper-plate", "can't measure everything")
    equal(measured.elem_value.name, "copper-plate", "and the button shows that")
    send("pick", measured, { type = "virtual", name = "signal-info" })
    equal(
      (config_of(edited).signal or {}).name,
      "copper-plate",
      "can't measure the signal that marks empty settings"
    )
    if not content.chooser.visible then
      send("click", rows.swatch1)
    end
    local chosen = content.chooser.tags.band
    send("pick", same, { type = "fluid", name = "water" })
    equal(config_of(edited).bands[chosen].signal.name, "water", "the color of a fluid")
    send("pick", same, { type = "item", name = "iron-plate" })
    equal(config_of(edited).bands[chosen].signal.name, "water", "an item has no color")

    local chooser = content.chooser
    send("click", chooser.palette.preset6)
    equal(
      config_of(edited).bands[chosen].signal.name,
      "signal-cyan",
      "a ready-made color"
    )
    equal(
      chooser.palette.preset6.style.name,
      "mac_gauge_small_swatch_chosen",
      "the ready-made color is marked"
    )
    send("slide", chooser.rows.slider_r, 51)
    send("text", chooser.rows.field_g, "102")
    local mix = config_of(edited).bands[chosen].custom --[[@as GaugeColor]]
    equal(serpent.line({ mix.r, mix.g, mix.b }), "{0.2, 0.4, 1}", "mixes a color")
    equal(chooser.rows.field_r.text, "51", "the field follows its slider")
    equal(chooser.rows.slider_g.slider_value, 102, "the slider follows its field")
    send("pick", same, { type = "fluid", name = "water" })
    equal(config_of(edited).bands[chosen].custom, nil, "a signal replaces a mix")
    send("slide", chooser.rows.slider_r, 51)
    equal(
      config_of(edited).bands[chosen].signal.name,
      "signal-white",
      "a mix doesn't need the signal it was made from, whose mod may go"
    )

    local frame = player.gui.screen.mac_gauge
    local low = player.display_resolution.height - 50
    frame.location = { x = 20, y = low }
    send("click", content.add_level)
    check(frame.location.y < low, "a window that grows stays on the screen")
    send("click", frame.children[1].children[3])
    equal(player.gui.screen.mac_gauge, nil, "the close button closes the window")
    edited.destroy()
  end)

  -- Another player changes the levels while the colors of one are open ------------------------------------------------------------
  local shared = surface.create_entity({
    name = "entity-ghost",
    ghost_name = GAUGE,
    position = { 276.5, 60 },
    force = "player",
  })
  at(148, function()
    settings.write(shared, settings.defaults())
    local content = window_of(shared).scroll.content
    storage.viewers = { [player.index] = shared }
    local function send(name, element)
      handlers[name]({ name = name, element = element, player_index = player.index })
    end
    local function somebody(change)
      local config = config_of(shared)
      change(config.bands)
      settings.write(shared, config)
      handlers[defines.events.on_blueprint_settings_pasted]({ entity = shared })
    end
    local function add_level(levels)
      local blue = { type = "virtual", name = "signal-blue" }
      table.insert(levels, 2, { signal = blue, from = 20 - #levels })
    end

    send(defines.events.on_gui_click, content.levels.swatch3)
    somebody(add_level)
    equal(content.chooser.visible, false, "closes the colors, which level is it now?")
    equal(
      content.levels.from2.text,
      "17",
      "somebody else's new level shows its percentage"
    )
    content.reading.ends.full.text = "500"
    send(defines.events.on_gui_text_changed, content.reading.ends.full)
    equal(content.chooser.visible, false, "the colors stay closed until somebody asks")
    send(defines.events.on_gui_click, content.levels.swatch3)
    equal(content.chooser.visible, true, "one click opens them again")
    somebody(add_level)
    somebody(function(levels)
      table.remove(levels, 5)
    end)
    equal(
      content.chooser.visible,
      false,
      "as many levels as before don't open the colors of another one"
    )
    send(defines.events.on_gui_click, content.levels.swatch3)
    somebody(function(levels)
      levels[3].from = 90
      levels[3], levels[4] = levels[4], levels[3]
    end)
    equal(content.chooser.visible, false, "closes the colors of a level that moved")

    local ends = content.reading.ends
    local function lower(levels)
      levels[4].from = levels[4].from - 1
    end
    for name, text in pairs({ full = "12*", empty = "0*480" }) do
      ends[name].text = text
      send(defines.events.on_gui_text_changed, ends[name])
      somebody(lower)
      equal(ends[name].text, text, "somebody else's change leaves what is being typed")
    end
    send(defines.events.on_gui_confirmed, ends.full)
    equal(ends.full.text .. " " .. ends.empty.text, "500 0", "Enter writes numbers out")
    player.opened = nil
  end)
  -- Somebody else types a percentage that puts a level above the next one, when this player opens the same gauge.
  at(149, function()
    local config = settings.defaults()
    config.bands[2].from = 80
    settings.write(shared, config)
    local before = slots(shared)
    storage.viewers = { [player.index + 1] = shared }
    handlers[defines.events.on_gui_opened]({
      gui_type = defines.gui_type.entity,
      entity = shared,
      player_index = player.index,
    })
    equal(slots(shared), before, "the levels keep their places while somebody edits them")
    equal(
      player.gui.screen.mac_gauge.body.panel.scroll.content.levels.from2.text,
      "80",
      "and a second window shows them the same way"
    )
    player.opened = nil
  end)
  -- Undoing a paste onto a ghost, with its window open.
  local ghost_field
  at(150, function()
    settings.write(shared, settings.defaults())
    shared.copy_settings(field.custom(), player)
  end)
  at(152, function()
    ghost_field = window_of(shared).scroll.content.reading.ends.full
    equal(ghost_field.text, "80", "a ghost's window shows a paste")
    player.undo_redo_stack.undo()
  end)
  at(154, function()
    equal(ghost_field.text, "1000", "and that it was undone")
    player.opened = nil
    shared.destroy()
  end)
end
