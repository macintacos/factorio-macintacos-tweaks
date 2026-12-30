--- Telling a player what happened.

local M = {}

--- Says next to the cursor why something didn't work, like the game does.
---@param player LuaPlayer
---@param message LocalisedString
function M.refuse(player, message)
  player.create_local_flying_text({ text = message, create_at_cursor = true })
end

return M
