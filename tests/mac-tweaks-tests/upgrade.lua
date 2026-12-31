-- Tests that a save from 0.8.0, when Mac's Tweaks was a single mod, goes on as before. In saves/mac-tweaks-0.8.0.zip there
-- are three outfalls that all have water to pump, and a gauge for iron plates:
--
--   x = -6   latched on. Its signal is between Set and Reset now, so only what the latch remembers keeps it on
--   x = -2   latched off
--   x = 2    without a latch
--   x = 8.5  the gauge, at 100 of 400

local settings = require("__mac-level-gauge__.scripts.settings")

local A = { type = "virtual", name = "signal-A" }
local RED = defines.wire_connector_id.circuit_red

return function(env)
  local check, equal, at = env.check, env.equal, env.at
  local surface = game.surfaces["fixture"]

  local function outfall_at(x)
    return surface.find_entities_filtered({
      name = "mac-offshore-outfall",
      position = { x, 1 },
    })[1]
  end
  local on, off, plain = outfall_at(-6), outfall_at(-2), outfall_at(2)
  local gauge = surface.find_entities_filtered({ name = "mac-level-gauge" })[1]
  check(on and off and plain and gauge, "everything is still there")

  local before = {}
  at(60, function()
    for _, outfall in pairs({ on, off, plain }) do
      before[outfall.unit_number] = outfall.products_finished
    end
  end)
  at(120, function()
    local function pumped(outfall)
      return outfall.products_finished > before[outfall.unit_number]
    end
    equal(on.disabled_by_script, false, "the latch remembers that it was on")
    equal(off.disabled_by_script, true, "the latch remembers that it was off")
    equal(
      off.custom_status and off.custom_status.label[1],
      "mac-outfall.latched-off",
      "says that the latch keeps it off"
    )
    check(pumped(on), "a latched outfall goes on pumping")
    check(not pumped(off), "an outfall that was latched off stays off")
    check(pumped(plain), "an outfall without a latch goes on pumping")
    -- 10 is below Reset and 150 is above Set, so this only works if both conditions came along.
    for outfall, amount in pairs({ [on] = 10, [off] = 150 }) do
      for _, connection in pairs(outfall.get_wire_connector(RED, false).real_connections) do
        connection.target.owner
          .get_or_create_control_behavior()
          .get_section(1)
          .set_slot(1, {
            value = { type = A.type, name = A.name, quality = "normal" },
            min = amount,
          })
      end
    end
  end)
  at(140, function()
    equal(on.disabled_by_script, true, "Reset still switches it off")
    equal(off.disabled_by_script, false, "Set still switches it on")
  end)

  env.player.teleport({ 0, 5 }, surface)
  at(300, function()
    local label = gauge.custom_status and gauge.custom_status.label
    equal(label and label[3], "25", "the gauge shows the same level")
    local config = settings.read(gauge --[[@as LuaEntity]]) --[[@as GaugeConfig]]
    equal(config.is_reversed, false, "the gauge fills the same way")
    for _, mod in pairs({ "mac-offshore-outfall", "mac-level-gauge" }) do
      check(#rendering.get_all_objects(mod) > 0, mod .. " draws something")
      for _, object in pairs(rendering.get_all_objects(mod)) do
        equal(
          object.target.entity and object.target.entity.name,
          mod,
          "every drawing of " .. mod .. " is on its own building"
        )
      end
    end
    local lamps =
      surface.find_entities_filtered({ name = "mac-level-gauge-power-upright" })
    equal(#lamps, 1, "the gauge has one hidden lamp")
    equal(lamps[1].always_on, true, "which draws power by day too")
    local control = gauge.get_or_create_control_behavior() --[[@as LuaConstantCombinatorControlBehavior]]
    for index, section in ipairs(control.sections) do
      equal(section.active, false, "the gauge can't send its settings: section " .. index)
    end
  end)
end
