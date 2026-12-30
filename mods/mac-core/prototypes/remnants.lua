--- What is left of a destroyed building.

--- A corpse like those of the game, which never fades, with the properties given on top.
---@param properties table at least name, icon, subgroup, order, selection_box, tile_width, tile_height and animation
---@return data.CorpsePrototype
return function(properties)
  local corpse = {
    type = "corpse",
    flags = { "placeable-neutral", "not-on-map" },
    hidden_in_factoriopedia = true,
    selectable_in_game = false,
    time_before_removed = 60 * 60 * 15,
    expires = false,
    final_render_layer = "remnants",
    remove_on_tile_placement = false,
  }
  for key, value in pairs(properties) do
    corpse[key] = value
  end
  return corpse --[[@as data.CorpsePrototype]]
end
