--- Groups of events that a mod handles in one way, for the tables that event_handler takes.

local events = {}

--- A building appeared, whoever built it. Cloning has an event of its own, with other fields.
events.BUILT = {
  defines.events.on_built_entity,
  defines.events.on_robot_built_entity,
  defines.events.on_space_platform_built_entity,
  defines.events.script_raised_built,
  defines.events.script_raised_revive,
}

--- Adds one handler for a whole group of events.
---@param handlers table<defines.events, fun(event: table)>
---@param group defines.events[]
---@param handler fun(event: table)
function events.on_any(handlers, group, handler)
  for _, event in ipairs(group) do
    handlers[event] = handler
  end
end

return events
