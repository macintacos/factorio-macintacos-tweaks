return {
  entity = "mac-level-gauge",
  -- The display has a light for every percent.
  rows = 20,
  lights_per_row = 5,
  -- The scale on the sprite: its length in tiles, and which row the lit sprite was drawn for. See art/gauge.py.
  scale_length = 2.5,
  drawn_row = 11,
  -- Length of the animations.
  frames = 32,
  -- Parts in the upper half of a standing gauge use copies of their sprite, each drawn this much further up than the
  -- last. display.lua explains why.
  copy_shift = 0.32,
  -- Lamp colours of signals, collected from all lamps in data-final-fixes.
  colours = "mac-level-gauge-colours",
  steam = "mac-level-gauge-steam",
  -- What draws the power, see power.lua.
  power = { upright = "mac-level-gauge-power-upright", lying = "mac-level-gauge-power-lying" },
  power_kilowatts = 5,
  -- Lowest first. The first one also makes the warning lamp turn.
  bands = { "low", "ok", "great" },
}
