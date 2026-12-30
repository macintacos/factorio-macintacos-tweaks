-- The game lets players paste between any two constant combinators. A gauge's settings make no sense in a real one and the
-- other way round, so such a paste is undone.

local paste = {}

-- storage.undo_paste    what was in the combinator before the paste that is going on, if it has to be undone

---@param entity LuaEntity
---@return boolean
local function is_combinator(entity)
  return entity.type == "constant-combinator"
    or (entity.type == "entity-ghost" and entity.ghost_type == "constant-combinator")
end

--- Remembers what a combinator holds, if it is about to get the settings of another kind of building.
---@param source LuaEntity
---@param destination LuaEntity
---@param is_gauge fun(entity: LuaEntity): boolean
function paste.before(source, destination, is_gauge)
  storage.undo_paste = nil
  if
    not (is_combinator(source) and is_combinator(destination))
    or is_gauge(source) == is_gauge(destination)
  then
    return
  end

  local control = destination.get_or_create_control_behavior() --[[@as LuaConstantCombinatorControlBehavior]]
  local kept = { enabled = control.enabled, sections = {} }
  for index, section in ipairs(control.sections) do
    kept.sections[index] = {
      group = section.group,
      active = section.active,
      multiplier = section.multiplier,
      filters = section.filters,
    }
  end
  storage.undo_paste = kept
end

--- Undoes the paste, if it has to be.
---@param destination LuaEntity
---@return boolean is_undone
function paste.after(destination)
  local kept = storage.undo_paste
  if not kept then
    return false
  end
  storage.undo_paste = nil

  local control = destination.get_or_create_control_behavior() --[[@as LuaConstantCombinatorControlBehavior]]
  for index = control.sections_count, 1, -1 do
    control.remove_section(index)
  end
  for _, old in ipairs(kept.sections) do
    local section = control.add_section(old.group)
    if section then
      section.filters, section.active, section.multiplier =
        old.filters, old.active, old.multiplier
    end
  end
  control.enabled = kept.enabled
  return true
end

return paste
