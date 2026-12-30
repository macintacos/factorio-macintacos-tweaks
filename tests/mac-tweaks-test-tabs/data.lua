local icon = "__base__/graphics/icons/iron-plate.png"

for _, name in pairs({ "mobile-factory-trains-railway", "circuit", "transport" }) do
  data:extend({ { type = "item-group", name = name, icon = icon } })
end
-- As Schall Circuit Group does it when every combinator gets a row of its own: the shared row is there, but empty.
data:extend({
  { type = "item-subgroup", name = "circuit-combinator", group = "circuit", order = "c" },
  {
    type = "item-subgroup",
    name = "circuit-combinator-constant",
    group = "circuit",
    order = "c-4",
  },
})
data.raw.item["constant-combinator"].subgroup = "circuit-combinator-constant"

for name, row in pairs({
  ["cybersyn-combinator"] = "train-transport",
  ["cybersyn-constant-combinator"] = "train-transport",
  ["electric-locomotive"] = "train-transport",
  ["kr-fuel"] = "intermediate-product",
}) do
  data:extend({
    {
      type = "item",
      name = name,
      icon = icon,
      subgroup = row,
      order = "a",
      stack_size = 50,
    },
    {
      type = "recipe",
      name = name,
      ingredients = { { type = "item", name = "iron-plate", amount = 1 } },
      results = { { type = "item", name = name, amount = 1 } },
    },
  })
end

-- Other recipes for the fuels of the game, which say themselves what row they go in.
for name, recipe in pairs({
  ["solid-fuel-without-main-product"] = { main_product = "" },
  ["solid-fuel-from-coal"] = { order = "b" },
  ["solid-fuel-from-wood"] = { order = "a" },
  ["solid-fuel-in-secret"] = { hidden = true },
  ["rocket-fuel-with-leftovers"] = {
    main_product = "rocket-fuel",
    results = {
      { type = "item", name = "iron-plate", amount = 1 },
      { type = "item", name = "rocket-fuel", amount = 1 },
    },
  },
}) do
  recipe.type, recipe.name, recipe.icon = "recipe", name, icon
  recipe.subgroup = "fluid-recipes"
  recipe.ingredients = { { type = "item", name = "coal", amount = 1 } }
  recipe.results = recipe.results
    or { { type = "item", name = "solid-fuel", amount = 1 } }
  data:extend({ recipe })
end
