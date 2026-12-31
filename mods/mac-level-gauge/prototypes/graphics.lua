local remnants = require("__mac-core__.prototypes.remnants")
local sprites = require("__mac-core__.prototypes.sprites")
local constants = require("__mac-level-gauge__.constants")
local sheets = require("__mac-level-gauge__.prototypes.sprites")

local PATH = "__mac-level-gauge__/graphics/"
local graphics = { icon = PATH .. "icon.png" }

local sheet = sprites.sheets(PATH, sheets, "extra-high")

graphics.sprites = {}
for _, facing in pairs({ "north", "east", "south", "west" }) do
  graphics.sprites[facing] = {
    layers = {
      sheet(facing .. "-body"),
      sheet(facing .. "-shadow", { draw_as_shadow = true }),
    },
  }
end

local function wire_points(red, green)
  local ground = { 0.55, 0.45 }
  return {
    wire = { red = red, green = green },
    shadow = {
      red = { red[1] + ground[1], red[2] + ground[2] },
      green = { green[1] + ground[1], green[2] + ground[2] },
    },
  }
end
-- For a gauge that faces north, east, south and west.
graphics.wire_points = {
  wire_points({ 0.345, 1.455 }, { -0.345, 1.455 }),
  wire_points({ 1.80, -0.585 }, { 1.80, 0.10 }),
  wire_points({ -0.345, -1.975 }, { 0.345, -1.975 }),
  wire_points({ -1.80, 0.10 }, { -1.80, -0.585 }),
}

-- What the script draws on top of the entity.
graphics.parts = {}
local function add_part(facing, part, key, extra)
  local name = constants.entity .. "-" .. facing .. "-" .. part
  local original = sheet(key, extra)
  original.name = name
  table.insert(graphics.parts, original)
  local is_upright = facing == "north" or facing == "south"
  local copies = is_upright
      and math.ceil(constants.scale_length / 2 / constants.copy_shift)
    or 0
  for index = 1, copies do
    local copy = table.deepcopy(original)
    copy.name = name .. "-" .. index
    copy.shift[2] = copy.shift[2] - index * constants.copy_shift
    table.insert(graphics.parts, copy)
  end
end
for _, facing in pairs({ "north", "east", "south", "west" }) do
  add_part(facing, "tag", facing .. "-tag", { type = "sprite" })
  for _, part in pairs({ "lamp", "alarm" }) do
    add_part(
      facing,
      part,
      facing .. "-" .. part,
      { type = "animation", blend_mode = "additive" }
    )
  end
end
-- The display looks the same when the gauge is turned around.
for _, facing in pairs({ "north", "east" }) do
  add_part(facing, "slider", facing .. "-slider", { type = "sprite" })
  -- One sheet holds every row of lights: with one to five of them on, first glowing steadily, then with the moving arrow.
  local lights = sheets[facing .. "-pixels"]
  local height = lights.height * constants.frames / lights.line_length
  for index, part in ipairs({ "glow", "arrow" }) do
    for count = 1, constants.lights_per_row do
      add_part(facing, part .. count, facing .. "-pixels", {
        type = "animation",
        blend_mode = "additive",
        frame_count = constants.frames,
        y = ((index - 1) * constants.lights_per_row + count - 1) * height,
      })
    end
  end
end

graphics.remnants = remnants({
  name = constants.entity .. "-remnants",
  icon = graphics.icon,
  subgroup = "circuit-network-remnants",
  order = "a-s-b",
  selection_box = { { -0.5, -2 }, { 0.5, 2 } },
  tile_width = 1,
  tile_height = 4,
  animation = sheet("remnants", { direction_count = 4, frame_count = 1 }),
})

return graphics
