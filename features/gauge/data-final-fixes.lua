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

-- Color signals light the gauge in the color they give a lamp, including the ones other mods add ---------------------

local colors = {}
for _, lamp in pairs(data.raw.lamp) do
  for _, entry in pairs(lamp.signal_to_color_mapping or {}) do
    local color = entry.color
    if entry.type == "virtual" and not colors[entry.name] then
      colors[entry.name] = { r = color.r or color[1] or 0, g = color.g or color[2] or 0, b = color.b or color[3] or 0 }
    end
  end
end
data:extend({ { type = "mod-data", name = constants.colors, data = colors } })
