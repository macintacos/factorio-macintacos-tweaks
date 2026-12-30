-- Looks of the parts in the window that the game has nothing for.

local constants = require("__mac-level-gauge__.constants")

local GRAPHICS = "__mac-level-gauge__/graphics/window-"
local styles = data.raw["gui-style"].default

for _, name in pairs({ "up", "down", "add" }) do
  data:extend({
    {
      type = "sprite",
      name = constants.icons .. name,
      filename = GRAPHICS .. name .. ".png",
      size = 32,
      flags = { "gui-icon" },
    },
  })
end

-- A color is a full progress bar, the one element that takes any color. The game draws what is in a button 4 pixels
-- from its edge, so a color that is 8 pixels smaller sits right in the middle.
local function add_color(name, size)
  styles[name] = {
    type = "progressbar_style",
    minimal_width = size,
    natural_width = size,
    maximal_width = size,
    bar_width = size,
    bar_background = {},
    bar = {
      base = { filename = GRAPHICS .. "color.png", position = { 0, 0 }, corner_size = 8 },
    },
  }
end

add_color("mac_gauge_dot", 12)
for size, name in pairs({ [36] = "mac_gauge_swatch", [32] = "mac_gauge_small_swatch" }) do
  styles[name] = {
    type = "button_style",
    parent = "slot_button_in_shallow_frame",
    size = size,
    padding = 0,
  }
  styles[name .. "_chosen"] =
    { type = "button_style", parent = "yellow_slot_button", size = size, padding = 0 }
  add_color(name .. "_color", size - 8)
end

-- Up and down share the height of a swatch.
styles.mac_gauge_move_button = {
  type = "button_style",
  parent = "mini_button",
  width = 22,
  height = 18,
  invert_colors_of_picture_when_disabled = true,
}
styles.mac_gauge_row_button =
  { type = "button_style", parent = "tool_button", size = 28, padding = 4 }
