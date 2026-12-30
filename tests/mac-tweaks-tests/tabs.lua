-- Tests of the tabs in the crafting menu. Which ones exist depends on the mods, so each part looks at the active ones.

if not script.active_mods["mac-crafting-tabs"] then
  error("mac-crafting-tabs is turned off")
end

local RAILWAY, CIRCUIT, TRANSPORT =
  "mobile-factory-trains-railway", "circuit", "transport"

return function(env)
  local check, equal = env.check, env.equal
  local items, recipes, groups = prototypes.item, prototypes.recipe, prototypes.item_group

  local function before(a, b)
    if a.subgroup.order ~= b.subgroup.order then
      return a.subgroup.order < b.subgroup.order
    end
    if a.subgroup.name ~= b.subgroup.name then
      return a.subgroup.name < b.subgroup.name
    end
    if a.order ~= b.order then
      return a.order < b.order
    end
    return a.name < b.name
  end
  -- The rows of a tab as the player sees them, for example "rail rail-ramp / locomotive cargo-wagon".
  local function rows(group, last_row)
    local found = {}
    for _, item in pairs(items) do
      if item.group.name == group and not item.hidden then
        found[#found + 1] = item
      end
    end
    table.sort(found, before)
    local lines, row = {}, nil
    for _, item in ipairs(found) do
      if last_row and item.subgroup.order > last_row then
        break
      end
      if item.subgroup.name ~= row then
        row, lines[#lines + 1] = item.subgroup.name, {}
      end
      table.insert(lines[#lines], item.name)
    end
    for index, line in ipairs(lines) do
      lines[index] = table.concat(line, " ")
    end
    return table.concat(lines, " / ")
  end
  local function present(names)
    local found = {}
    for name in names:gmatch("%S+") do
      if name == "/" or (items[name] and not items[name].hidden) then
        found[#found + 1] = name
      end
    end
    return (table.concat(found, " "):gsub(" /$", ""))
  end

  if groups[RAILWAY] then
    equal(
      rows(RAILWAY, "c"),
      present(
        "rail rail-ramp rail-support train-stop rail-signal rail-chain-signal"
          .. " / locomotive cargo-wagon fluid-wagon artillery-wagon"
          .. " / "
          .. (groups[CIRCUIT] and "" or "cybersyn-combinator cybersyn-constant-combinator ")
          .. "electric-locomotive kr-nuclear-locomotive manual-color-module"
      ),
      "the Railway tab starts with the rails and trains of the game, then those of other mods"
    )
    for _, name in pairs({ "rail", "locomotive", "electric-locomotive", "mining-wagon" }) do
      if recipes[name] then
        equal(recipes[name].group.name, RAILWAY, "tab of the recipe for " .. name)
      end
    end
  else
    check(
      items["rail"].group.name ~= RAILWAY
        and items["rail"].subgroup.name == "train-transport",
      "rails stay where they were"
    )
  end

  for _, name in pairs({ "cybersyn-combinator", "cybersyn-constant-combinator" }) do
    if groups[CIRCUIT] and items[name] then
      equal(items[name].group.name, CIRCUIT, "tab of " .. name)
      equal(recipes[name].group.name, CIRCUIT, "tab of the recipe for " .. name)
      check(
        before(items["constant-combinator"], items[name]),
        name .. " comes after the combinators of the game"
      )
    end
  end

  local FUELS = "solid-fuel rocket-fuel kr-fuel kr-biofuel kr-advanced-fuel"
    .. " uranium-fuel-cell nuclear-fuel kr-dt-fuel-cell fusion-power-cell kr-charged-antimatter-fuel-cell"
  if groups[TRANSPORT] then
    local last
    for name in present(FUELS):gmatch("%S+") do
      equal(items[name].group.name, TRANSPORT, "tab of " .. name)
      if last then
        check(before(items[last], items[name]), last .. " comes before " .. name)
      end
      last = name
    end
    for name, recipe in pairs(recipes) do
      local product = recipe.main_product
        or (#recipe.products == 1 and recipe.products[1])
      if
        product
        and not recipe.hidden
        and (" " .. FUELS .. " "):find(" " .. product.name .. " ", 1, true)
      then
        equal(recipe.group.name, TRANSPORT, "tab of the recipe " .. name)
        check(
          not before(recipe, items[product.name]),
          "the recipe " .. name .. " is with its fuel"
        )
      end
    end
    if script.active_mods["mac-tweaks-test-tabs"] then
      check(
        before(recipes["solid-fuel-from-wood"], recipes["solid-fuel-from-coal"]),
        "recipes for the same fuel keep the order they had"
      )
      equal(
        recipes["solid-fuel-in-secret"].group.name,
        "intermediate-products",
        "tab of a hidden recipe for a fuel"
      )
    end
  else
    equal(
      items["solid-fuel"].group.name,
      "intermediate-products",
      "tab of solid fuel without a Transport tab"
    )
  end
  for _, name in pairs({ "coal", "wood", "kr-coke" }) do
    if items[name] then
      equal(items[name].group.name, "intermediate-products", "tab of " .. name)
    end
  end
end
