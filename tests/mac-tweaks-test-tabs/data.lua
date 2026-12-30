local icon = "__base__/graphics/icons/iron-plate.png"

for _, name in pairs({ "mobile-factory-trains-railway", "circuit", "transport" }) do
  data:extend({ { type = "item-group", name = name, icon = icon } })
end
data:extend({
  { type = "item-subgroup", name = "circuit-combinator", group = "circuit", order = "c" },
})
data.raw.item["constant-combinator"].subgroup = "circuit-combinator"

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
