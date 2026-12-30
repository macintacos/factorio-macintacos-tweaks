-- Sorts trains, combinators and fuels into the tabs that other mods add to the crafting menu. A tab that isn't there is
-- left out, and what would go into it stays where it was.
--
-- Has to run after every mod that sorts the same things, so those are optional dependencies in info.json. The Railway
-- tab, for one, comes with the rails in it, but RecipeItemSorter takes them back out in its own data-final-fixes.

local RAILWAY = "mobile-factory-trains-railway" -- Mobile Factory Train Suite
local CIRCUIT = "circuit" -- Schall Circuit Group
local TRANSPORT = "transport" -- RecipeItemSorter or Schall Transport Group

local groups, subgroups = data.raw["item-group"], data.raw["item-subgroup"]

local items = {}
for kind in pairs(defines.prototypes.item) do
  for name, item in pairs(data.raw[kind] or {}) do
    items[name] = item
  end
end

local recipes_for = {}
for _, recipe in pairs(data.raw.recipe) do
  local results = recipe.results or {}
  -- An empty one only changes how the game names the recipe.
  local product = recipe.main_product ~= "" and recipe.main_product
    or (#results == 1 and results[1].name)
  if product and items[product] and not recipe.hidden then
    recipes_for[product] = recipes_for[product] or {}
    table.insert(recipes_for[product], recipe)
  end
end

local function add_row(name, group, order)
  data:extend({ { type = "item-subgroup", name = name, group = group, order = order } })
  return name
end

-- Moves an item to a row, if it exists. A recipe with a row of its own would stay behind in the old tab, so those come
-- along: first the one named after the item, then the others in the order they had.
local function move(name, row, order)
  local item = items[name]
  if not item then
    return
  end
  item.subgroup, item.order = row, order or item.order
  for _, recipe in pairs(recipes_for[name] or {}) do
    recipe.subgroup = row
    recipe.order = (item.order or "")
      .. (recipe.name == name and "" or "-" .. (recipe.order or recipe.name))
  end
end

-- Railway: the rails and trains of the game, then those of other mods, then the wagons that come with the tab ----------

if groups[RAILWAY] then
  local rails = subgroups["train-transport"]
  rails.group, rails.order = RAILWAY, "a"
  local trains = add_row("mac-tweaks-trains", RAILWAY, "b")
  local modded = add_row("mac-tweaks-modded-trains", RAILWAY, "c")

  local from_the_game = {}
  for _, name in pairs({
    "rail",
    "rail-ramp",
    "rail-support",
    "train-stop",
    "rail-signal",
    "rail-chain-signal",
  }) do
    from_the_game[name] = true
    move(name, rails.name)
  end
  for _, name in pairs({ "locomotive", "cargo-wagon", "fluid-wagon", "artillery-wagon" }) do
    from_the_game[name] = true
    move(name, trains)
  end
  -- Mods add their trains to the row of the rails, with an order that puts locomotives before wagons.
  for name, item in pairs(items) do
    if item.subgroup == rails.name and not from_the_game[name] then
      move(name, modded)
    end
  end
end

-- Circuits: the combinators of Cybersyn, which come with an order for a place next to the train stop --------------------

-- Schall's mod can give each combinator a row of its own. The constant one is in the last of them.
local combinator = items["constant-combinator"]
local combinators = combinator and subgroups[combinator.subgroup or ""]
if combinators and combinators.group == CIRCUIT then
  move(
    "cybersyn-combinator",
    combinators.name,
    "c[combinators]-e[cybersyn]-a[cybersyn-combinator]"
  )
  move(
    "cybersyn-constant-combinator",
    combinators.name,
    "c[combinators]-e[cybersyn]-b[cybersyn-constant-combinator]"
  )
end

-- Transport: whatever is made to be burned ------------------------------------------------------------------------------

-- Not everything with a fuel value: coal, wood, coke, biomass, seeds and the like are ingredients first.
local FUELS = {
  ["mac-tweaks-fuels"] = {
    "solid-fuel",
    "rocket-fuel",
    "kr-fuel",
    "kr-biofuel",
    "kr-advanced-fuel",
  },
  ["mac-tweaks-fuel-cells"] = {
    "uranium-fuel-cell",
    "nuclear-fuel",
    "kr-dt-fuel-cell",
    "fusion-power-cell",
    "kr-charged-antimatter-fuel-cell",
  },
}

if groups[TRANSPORT] then
  add_row("mac-tweaks-fuels", TRANSPORT, "y[fuels]-a")
  add_row("mac-tweaks-fuel-cells", TRANSPORT, "y[fuels]-b")
  for row, fuels in pairs(FUELS) do
    for index, name in ipairs(fuels) do
      move(name, row, ("%02d[%s]"):format(index, name))
    end
  end
end
