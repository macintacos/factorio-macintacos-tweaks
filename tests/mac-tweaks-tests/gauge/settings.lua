-- Tests of where a gauge keeps its settings, and of how they get to another one.

local make_field = require("__mac-tweaks-tests__.gauge.field")
local settings = require("__mac-level-gauge__.scripts.settings")

return function(env)
  local equal, at, surface, player = env.equal, env.at, env.surface, env.player
  local field = make_field(env)
  local rig, gauge_at, source, fill, reload, shown, slots =
    field.rig,
    field.gauge_at,
    field.source,
    field.fill,
    field.reload,
    field.shown,
    field.slots

  -- Blueprints ----------------------------------------------------------------------------------------------------------
  local inventory = game.create_inventory(1)
  local stack = inventory[1]
  local original = field.custom()
  stack.set_stack("blueprint")
  local corner = original.position
  stack.create_blueprint({
    surface = surface,
    force = "player",
    area = { { corner.x - 0.4, corner.y - 1.9 }, { corner.x + 0.4, corner.y + 1.9 } },
  })
  equal(stack.get_blueprint_entity_count(), 1, "goes into a blueprint")
  local text = stack.export_stack()
  stack.set_stack("blueprint")
  stack.import_stack(text)
  local ghosts = stack.build_blueprint({
    surface = surface,
    force = "player",
    position = { 280.5, 40 },
    direction = defines.direction.east,
  })
  equal(#ghosts, 1, "builds a ghost")
  local _, revived = ghosts[1].revive({ raise_revive = true })
  equal(slots(revived), slots(original), "a blueprint keeps all settings")
  equal(
    slots(revived),
    "iron-plate=80 - iron-plate=-20 - signal-cyan=11 signal-info="
      .. 18 * 65536 + 52 * 256 + 86
      .. " signal-info=40 - signal-green=70 -",
    "the slots hold what they should"
  )
  equal(
    revived.get_or_create_control_behavior().enabled,
    false,
    "still sends nothing after a blueprint"
  )
  at(5, function()
    equal(shown(revived).is_lying, true, "a turned blueprint gives a lying gauge")
    equal(shown(revived).tags, 2, "a threshold without a color is left out")
  end)

  -- Copy and paste ----------------------------------------------------------------------------------------------------
  local target = gauge_at({ 285.5, 40 })
  target.copy_settings(original, player)
  local plain = source({ 285.5, 45.5 }, 77)
  plain.copy_settings(original, player)
  local kept = gauge_at({ 288.5, 40 })
  kept.copy_settings(plain, player)
  local ghost_combinator = surface.create_entity({
    name = "entity-ghost",
    ghost_name = "constant-combinator",
    position = { 285.5, 47.5 },
    force = "player",
  })
  fill(ghost_combinator, 1, 1, field.IRON, 88)
  ghost_combinator.copy_settings(original, player)
  local covered = gauge_at({ 276.5, 40 })
  stack.build_blueprint({
    surface = surface,
    force = "player",
    position = { 276.5, 40 },
    by_player = player,
    build_mode = defines.build_mode.forced,
  })
  at(5, function()
    equal(slots(target), slots(original), "settings can be pasted from gauge to gauge")
    equal(
      slots(ghost_combinator),
      "iron-plate=88 -",
      "a ghost combinator keeps its signals"
    )
    equal(slots(covered), slots(original), "takes over a blueprint pasted on top of it")
    equal(shown(covered).tags, 2, "shows the settings of that blueprint")
    equal(shown(target).tags, 2, "shows pasted settings")
    equal(
      plain.get_or_create_control_behavior().enabled,
      true,
      "a combinator stays on after pasting a gauge"
    )
    equal(
      plain.get_or_create_control_behavior().get_section(1).get_slot(1).min,
      77,
      "a combinator keeps its signals"
    )
    equal(
      plain.get_or_create_control_behavior().sections_count,
      1,
      "a combinator keeps its sections"
    )
    equal(
      kept.get_or_create_control_behavior().sections_count,
      5,
      "a gauge keeps its settings"
    )
    equal(
      kept.get_or_create_control_behavior().enabled,
      false,
      "a gauge stays quiet after pasting a combinator"
    )
  end)

  local off = source({ 285.5, 50.5 }, 66)
  local kept_off = off.get_or_create_control_behavior().get_section(1)
  kept_off.active, kept_off.multiplier = false, 3
  off.copy_settings(original, player)
  kept_off = off.get_or_create_control_behavior().get_section(1)
  equal(kept_off.active, false, "a section of a combinator stays off")
  equal(kept_off.multiplier, 3, "a section of a combinator keeps its multiplier")

  local undone = rig(500)
  at(140, function()
    undone.copy_settings(original, player)
  end)
  at(142, function()
    equal(shown(undone).tags, 2, "shows what was pasted")
    player.undo_redo_stack.undo()
  end)
  at(144, function()
    equal(shown(undone).tags, 3, "shows its own settings again when the paste is undone")
    player.undo_redo_stack.redo()
  end)
  at(146, function()
    equal(shown(undone).tags, 2, "shows what was pasted when it is redone")
  end)

  -- Slots -----------------------------------------------------------------------------------------------------------------
  local written = rig(500)
  local config = settings.defaults()
  local quality = prototypes.quality["uncommon"] and "uncommon" or "normal"
  config.signal = { type = "item", name = "iron-plate", quality = quality }
  settings.write(written, config)
  equal(
    field.config_of(written).signal.quality,
    quality,
    "keeps the quality of the signal"
  )

  equal(field.config_of(written).is_reversed, false, "fills upwards at first")
  config.is_reversed = true
  settings.write(written, config)
  equal(field.config_of(written).is_reversed, true, "keeps which way it fills")
  equal(field.config_of(written).empty, 0, "and the amount in front of that")
  config.signal, config.empty = nil, -5
  settings.write(written, config)
  equal(
    slots(written),
    "signal-info=1000 - signal-white=-5 signal-info=1 signal-red=0 - signal-yellow=30 - signal-green=70 -",
    "without a signal to measure, some other one keeps the marker apart"
  )
  local without_signal = field.config_of(written)
  equal(without_signal.is_reversed, true, "keeps which way it fills without a signal")
  equal(without_signal.signal, nil, "and doesn't take the other one for it")
  equal(without_signal.empty, -5, "and keeps the amount without a signal")
  -- A formula in a blueprint replaces every number that is the same as its parameter.
  fill(written, 2, 2, { type = "virtual", name = "signal-info" }, 0)
  equal(field.config_of(written).is_reversed, true, "whatever number is with the marker")
  config.is_reversed = false
  settings.write(written, config)
  equal(field.config_of(written).is_reversed, false, "can be turned back")
  config.bands = { { custom = { r = 1, g = 0, b = 0 }, from = 40 } }
  settings.write(written, config)
  equal(
    slots(written),
    "signal-info=1000 - signal-info=-5 - signal-white=40 signal-info=" .. 255 * 65536,
    "a custom color without a signal keeps its marker apart too"
  )

  -- The mod of the measured signal is removed ----------------------------------------------------------------------------
  local orphan = rig(500)
  fill(orphan, 4, 1, { type = "virtual", name = "signal-cyan" }, 42)
  for index = 1, 2 do
    orphan.get_or_create_control_behavior().get_section(index).clear_slot(1)
  end
  reload(orphan)
  equal(
    slots(orphan),
    "- - - - signal-red=0 - signal-cyan=42 - signal-green=70 -",
    "keeps its levels without a signal to measure"
  )
end
