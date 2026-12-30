--- Unlocking a recipe by research.

local unlock = {}

--- Unlocks a recipe together with another one, wherever other mods have put that. Belongs in data-final-fixes.
---@param name string
---@param companion string the recipe to follow
function unlock.together(name, companion)
  local unlocked_by_technology = false
  for _, technology in pairs(data.raw.technology) do
    local effects = technology.effects or {}
    for index, effect in ipairs(effects) do
      if effect.type == "unlock-recipe" and effect.recipe == companion then
        table.insert(effects, index + 1, { type = "unlock-recipe", recipe = name })
        unlocked_by_technology = true
        break
      end
    end
  end

  -- A companion that no technology unlocks is there from the start, or not at all.
  local followed = data.raw.recipe[companion]
  data.raw.recipe[name].enabled = not unlocked_by_technology
    or (followed ~= nil and followed.enabled ~= false)
end

return unlock
