return {
  entity = "mac-level-gauge",
  -- The display has a light for every percent.
  rows = 20,
  lights_per_row = 5,
  -- The scale on the sprite: its length in tiles, and which row from the bottom or from the left the lit sprite was drawn
  -- for. See art/src/mac_tweaks_art/gauge.py.
  scale_length = 2.5,
  drawn_row = 11,
  -- Length of the animations.
  frames = 32,
  -- Parts in the upper half of an upright gauge use copies of their sprite, each drawn this much further up than the
  -- last. scripts/parts.lua explains why.
  copy_shift = 0.32,
  -- Lamp colors of signals, collected from all lamps in data-final-fixes.
  colors = "mac-level-gauge-colors",
  steam = "mac-level-gauge-steam",
  -- The invisible lamps that draw the power, because combinators can't. One for each way a gauge can stand.
  power = {
    upright = "mac-level-gauge-power-upright",
    lying = "mac-level-gauge-power-lying",
  },
  power_kilowatts = 5,
  max_levels = 10,
  -- Stands in the settings where there is no signal, so it can't be measured itself.
  marker = "signal-info",
  -- Sprites on the buttons in the window.
  icons = "mac-level-gauge-window-",
}
