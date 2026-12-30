-- Tests of the code that the other mods share.

local color = require("__mac-core__.color")

return function(env)
  local equal, surface = env.equal, env.surface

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
end
