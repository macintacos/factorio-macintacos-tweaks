-- A stand-in for what the stations in blueprints/ use of Cybersyn. The game refuses a whole blueprint book when it doesn't
-- know the icon on the cover, and it drops the entities and signals that it doesn't know.

local COMBINATOR = "cybersyn-combinator"

if not data.raw.item[COMBINATOR] then
  local entity =
    table.deepcopy(data.raw["arithmetic-combinator"]["arithmetic-combinator"])
  entity.name = COMBINATOR
  local item = table.deepcopy(data.raw.item["arithmetic-combinator"])
  item.name, item.place_result = COMBINATOR, COMBINATOR
  item.hidden = true
  data:extend({
    entity,
    item,
    -- The tests of the crafting tabs expect every item of Cybersyn to have one.
    {
      type = "recipe",
      name = COMBINATOR,
      hidden = true,
      results = { { type = "item", name = COMBINATOR, amount = 1 } },
    },
  })

  for _, name in pairs({
    "cybersyn-request-threshold",
    "cybersyn-fluid-request-threshold",
  }) do
    data:extend({ { type = "virtual-signal", name = name, icon = item.icon } })
  end
end
