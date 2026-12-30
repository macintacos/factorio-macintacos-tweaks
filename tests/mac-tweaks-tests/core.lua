-- Tests of the code that the other mods share.

local color = require("__mac-core__.color")
local number_field = require("__mac-core__.scripts.number_field")
local signals = require("__mac-core__.scripts.signals")

return function(env)
  local equal, surface, player = env.equal, env.surface, env.player

  -- The game reads a color the same way when it draws something in it.
  for _, written in pairs({
    { 1, 1, 1 },
    { 200, 100, 0 },
    { r = 200, g = 100, b = 0 },
    { 1, 1, 1, 255 },
    { r = 1, g = 1, b = 1, a = 255 },
    { 1, 0, 0, 0.5 },
  }) do
    local circle = rendering.draw_circle({
      color = written,
      radius = 1,
      target = { 0, 0 },
      surface = surface,
    })
    local drawn = circle.color
    circle.destroy()
    equal(
      ("%.4f %.4f %.4f"):format(color.channels(written)),
      ("%.4f %.4f %.4f"):format(drawn.r, drawn.g, drawn.b),
      "channels of the color " .. serpent.line(written)
    )
  end

  for _, signal in pairs({
    { kind = "LuaItemPrototype", name = "iron-plate" },
    { kind = "LuaItemPrototype", type = "item", name = "iron-plate" },
    { kind = "LuaFluidPrototype", type = "fluid", name = "water" },
    { kind = "LuaVirtualSignalPrototype", type = "virtual", name = "signal-A" },
    { kind = "LuaEntityPrototype", type = "entity", name = "iron-chest" },
    { kind = "LuaRecipePrototype", type = "recipe", name = "iron-gear-wheel" },
    { kind = "LuaQualityPrototype", type = "quality", name = "normal" },
    { kind = "LuaSpaceLocationPrototype", type = "space-location", name = "nauvis" },
    {
      kind = "LuaAsteroidChunkPrototype",
      type = "asteroid-chunk",
      name = "asteroid-chunk-unknown",
    },
  }) do
    local found = signals.prototype({ type = signal.type, name = signal.name })
    equal(
      found and found.object_name .. " " .. found.name,
      signal.kind .. " " .. signal.name,
      "what a signal of the type " .. (signal.type or "nil") .. " stands for"
    )
  end
  equal(
    signals.prototype({ type = "item", name = "from-a-removed-mod" }),
    nil,
    "what a signal of a removed mod stands for"
  )

  for _, name in pairs({ "signal-everything", "signal-anything", "signal-each" }) do
    equal(
      signals.is_wildcard({ type = "virtual", name = name }),
      true,
      name .. " is a wildcard"
    )
  end
  equal(
    signals.is_wildcard({ type = "virtual", name = "signal-A" }),
    false,
    "signal-A is a wildcard"
  )
  equal(signals.is_wildcard(nil), false, "no signal is a wildcard")

  for _, case in pairs({
    { 2.5, 3 },
    { 2.4, 2 },
    { -0.4, 0 },
    { 1e12, 2147483647 },
    { -1e12, -2147483648 },
  }) do
    equal(signals.to_amount(case[1]), case[2], "what a wire carries for " .. case[1])
  end

  local field = player.gui.screen.add({ type = "textfield", tags = { width = 50 } })
  for text, is_draft in pairs({
    ["7"] = true,
    ["7.0"] = true,
    ["8"] = false,
    ["7*"] = true,
  }) do
    field.text = text
    equal(
      number_field.is_draft(field, 7, tonumber),
      is_draft,
      "somebody may be typing 7: '" .. text .. "'"
    )
  end
  number_field.mark(field, false)
  number_field.show(field, 2147483647)
  equal(field.text, "2147483647", "a number is written out in full")
  equal(field.style.name, "textbox", "a number that was written out isn't red")
  field.destroy()
end
