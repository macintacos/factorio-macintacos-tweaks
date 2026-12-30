# Testing rules

The tests run in the real game, without a window, on data folders of their own. They never
touch your saves or mods. Nothing runs them for you: no hook and no server does. They need
Factorio 2.1.24 or newer.

## Running them

| Command | What it covers |
| --- | --- |
| `mise run test` | All mods together, each mod alone without Space Age, the crafting tabs next to a stand-in for the mods that add them, and a save from 0.8.0. Takes a few seconds |
| `mise run test <save.zip>` | The mods' suites on a copy of that save, with the mods you have turned on in the game |

## Writing them

- `tests/mac-tweaks-tests/` is a mod. `control.lua` picks the suites for the mods that are
  loaded, and calls each with a table: `check` and `equal` to check something,
  `at(tick, step)` to do something later, and the `surface` and `player` to do it with.
- To open a window, set `player.opened`. To paste settings, call
  `target.copy_settings(source, player)`. To undo, call `player.undo_redo_stack.undo()` a
  tick or more later. All of them raise the events that a real player does.
- `tests/mac-tweaks-test-tabs/` is the stand-in for other people's mods. What
  `mac-crafting-tabs` should sort goes in there.
- Suites share one surface, so build in a spot that no other suite uses.
- Checks describe the behavior in words, because the message is all that a failure shows.
- A bug fix starts with a check that fails.
- For a new mod, add a suite, list it in `control.lua`, add the mod as an optional
  dependency in `info.json`, and add it to the runs in `.mise/tasks/test`.

## What they can't reach

- Mods can't send GUI clicks. The suites `require` the mod's own files and call its
  handlers instead. That code then uses the `storage` of the test mod, not the mod's.
- How something looks. Start the game for that, or ask the person you work for.

## The upgrade test

`tests/saves/mac-tweaks-0.8.0.zip` was saved with version 0.8.0, and
`tests/mac-tweaks-tests/upgrade.lua` knows what was built in it. Never save it again with
a newer version. If a later release stores something in a new way, add a save from the
version before it.
