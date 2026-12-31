# Testing rules

The tests run in the real game, without a window, on data folders of their own. They never
touch your saves or mods. Nothing runs them for you: no hook and no server does. They need
Factorio 2.1.28 or newer.

## Running them

| Command | What it covers |
| --- | --- |
| `mise run test` | All mods together, each mod alone without Space Age, the crafting tabs next to a stand-in for the mods that add them, and a save from 0.8.0. Takes a few seconds |
| `mise run test <save.zip>` | The mods' suites on a copy of that save, with the mods you have turned on in the game |

## Writing them

- `tests/mac-tweaks-tests/` is a mod. `.mise/tasks/test` names the suites of each run, and
  `SUITES` in `control.lua` says which files belong to a suite.
- The files run one after another. Each returns a function that gets a table: `check` and
  `equal` to check something, `at(tick, step)` to do something later, counted from the
  start of that file, and the `surface` and `player` to do it with.
- Every file has a surface of its own, so only its own sites and ticks can get in its way.
  The player's undo history goes on from file to file: undo only what the same file did.
- A file fails when it checks nothing, or when one of its steps never ran.
- To open a window, set `player.opened`. To paste settings, call
  `target.copy_settings(source, player)`. To undo, call `player.undo_redo_stack.undo()` a
  tick or more later. All of them raise the events that a real player does.
- The map editor pauses the game. A test that opens it has to set
  `game.tick_paused = false`, or the run hangs until its time limit.
- `tests/mac-tweaks-test-tabs/` is the stand-in for other people's mods. What
  `mac-crafting-tabs` should sort goes in there.
- `gauge/blueprints.lua` in the test mod imports every string in `blueprints/` and knows
  the settings of each gauge. When you add or change a blueprint, change them there too.
  It also checks that every requester asks for as much as its boxes or tanks hold.
  `data-updates.lua` stands in for what the blueprints use of Cybersyn.
- Checks describe the behavior in words, because the message is all that a failure shows.
- A bug fix starts with a check that fails.
- For a new file, add its name to its suite in `control.lua`.
- For a new mod, add a suite to `control.lua`, add the mod as an optional dependency in
  `info.json`, and add the suite to the runs in `.mise/tasks/test`. The suite has to stop
  with an error when its mod is missing. A `require` of one of the mod's files does that.

## Testing the tasks

`tests/test_tasks.py` tests the scripts in `.mise/tasks/` on scratch folders, without the
game. `mise run test-tasks` runs it.

## Testing the art scripts

`art/tests/test_art.py` builds the models with Blender and checks them without rendering.
`mise run test-art` runs it.

## What they can't reach

- Mods can't send GUI clicks. The suites `require` the mod's own files and call its
  handlers instead. That code then uses the `storage` of the test mod, not the mod's.
- The map. Without a window, `player.render_mode` always says that the player sees the
  game.
- How something looks. Start the game for that, or ask the person you work for.

## The upgrade test

`tests/saves/mac-tweaks-0.8.0.zip` was saved with version 0.8.0, and
`tests/mac-tweaks-tests/upgrade.lua` knows what was built in it. Never save it again with
a newer version. If a later release stores something in a new way, add a save from the
version before it.
