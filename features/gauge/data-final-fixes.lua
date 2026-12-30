local constants = require("features.gauge.constants")

-- Unlocked together with the display panel, wherever other mods have put that ----------------------------------------

local panel_recipe, recipe = data.raw.recipe["display-panel"], data.raw.recipe[constants.entity]
local unlocked_by_technology = false
for _, technology in pairs(data.raw.technology) do
  for index, effect in ipairs(technology.effects or {}) do
    if effect.type == "unlock-recipe" and effect.recipe == "display-panel" then
      table.insert(technology.effects, index + 1, { type = "unlock-recipe", recipe = constants.entity })
      unlocked_by_technology = true
      break
    end
  end
end
recipe.enabled = not unlocked_by_technology or (panel_recipe ~= nil and panel_recipe.enabled ~= false)

-- Colour signals light the gauge in the colour they give a lamp, including the ones other mods add -------------------

local colours = {}
for _, lamp in pairs(data.raw.lamp) do
  for _, entry in pairs(lamp.signal_to_color_mapping or {}) do
    local colour = entry.color
    if entry.type == "virtual" and not colours[entry.name] then
      colours[entry.name] = { r = colour.r or colour[1] or 0, g = colour.g or colour[2] or 0, b = colour.b or colour[3] or 0 }
    end
  end
end
data:extend({ { type = "mod-data", name = constants.colours, data = colours } })
