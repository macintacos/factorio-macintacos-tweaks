local constants = require("features.gauge.constants")
local sheets = require("features.gauge.sprites")

local PATH = "__factorio-macintacos-tweaks__/graphics/gauge/"
local graphics = { icon = PATH .. "icon.png" }

local function sheet(key, extra)
  local sprite = table.deepcopy(sheets[key])
  sprite.filename = PATH .. key .. ".png"
  sprite.priority = "extra-high"
  for name, value in pairs(extra or {}) do
    sprite[name] = value
  end
  return sprite
end

local function body(facing)
  return { layers = { sheet(facing .. "-body"), sheet(facing .. "-shadow", { draw_as_shadow = true }) } }
end

-- The gauge always reads upwards or to the right, whichever way it was turned.
local upright, lying = body("north"), body("east")
graphics.sprites = { north = upright, east = lying, south = upright, west = lying }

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
local upright_points = wire_points({ 0.345, 1.455 }, { -0.345, 1.455 })
local lying_points = wire_points({ 1.80, -0.585 }, { 1.80, 0.10 })
graphics.wire_points = { upright_points, lying_points, upright_points, lying_points }

-- What the script draws on top of the entity.
graphics.parts = {}
local function add_part(facing, part, key, extra)
  local name = constants.entity .. "-" .. facing .. "-" .. part
  local original = sheet(key, extra)
  original.name = name
  table.insert(graphics.parts, original)
  local copies = facing == "north" and math.ceil(constants.scale_length / 2 / constants.copy_shift) or 0
  for index = 1, copies do
    local copy = table.deepcopy(original)
    copy.name = name .. "-" .. index
    copy.shift[2] = copy.shift[2] - index * constants.copy_shift
    table.insert(graphics.parts, copy)
  end
end
for _, facing in pairs({ "north", "east" }) do
  for _, part in pairs({ "slider", "tag" }) do
    add_part(facing, part, facing .. "-" .. part, { type = "sprite" })
  end
  for _, part in pairs({ "lamp", "alarm" }) do
    add_part(facing, part, facing .. "-" .. part, { type = "animation", blend_mode = "additive" })
  end
  -- One sheet holds every row of lights: with one to five of them on, first glowing steadily, then with the moving arrow.
  local lights = sheets[facing .. "-pixels"]
  local height = lights.height * constants.frames / lights.line_length
  for index, part in ipairs({ "glow", "arrow" }) do
    for count = 1, constants.lights_per_row do
      add_part(facing, part .. count, facing .. "-pixels", {
        type = "animation", blend_mode = "additive", frame_count = constants.frames,
        y = ((index - 1) * constants.lights_per_row + count - 1) * height,
      })
    end
  end
end

graphics.remnants = {
  type = "corpse",
  name = constants.entity .. "-remnants",
  icon = graphics.icon,
  flags = { "placeable-neutral", "not-on-map" },
  hidden_in_factoriopedia = true,
  subgroup = "circuit-network-remnants",
  order = "a-s-b",
  selection_box = { { -0.5, -2 }, { 0.5, 2 } },
  tile_width = 1,
  tile_height = 4,
  selectable_in_game = false,
  time_before_removed = 60 * 60 * 15,
  expires = false,
  final_render_layer = "remnants",
  remove_on_tile_placement = false,
  animation = sheet("remnants", { direction_count = 4, frame_count = 1 }),
}

return graphics
