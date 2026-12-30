local color = require("__mac-core__.color")
local unlock = require("__mac-core__.prototypes.unlock")
local constants = require("__mac-level-gauge__.constants")

unlock.together(constants.entity, "display-panel")

-- Color signals light the gauge in the color they give a lamp, including the ones other mods add ---------------------

local colors = {}
for _, lamp in pairs(data.raw.lamp) do
  for _, entry in pairs(lamp.signal_to_color_mapping or {}) do
    if entry.type == "virtual" and not colors[entry.name] then
      local r, g, b = color.channels(entry.color)
      colors[entry.name] = { r = r, g = g, b = b }
    end
  end
end
data:extend({ { type = "mod-data", name = constants.colors, data = colors } })
