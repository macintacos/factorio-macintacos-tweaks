# Mac's Tweaks

Factorio 2.1 mods in one repository, the art scripts that render their sprites, and the
tests that run them in the game. The mods aren't on the mod portal: `mise run install`
builds them and copies them into this machine's Factorio.

## Layout

| Path | What it holds |
| --- | --- |
| `mods/<name>/` | One mod per folder, laid out as Factorio loads it |
| `tests/mac-tweaks-tests/` | The test mod, with one suite per mod and one for old saves |
| `tests/mac-tweaks-test-tabs/` | A stand-in for the mods that add crafting tabs |
| `tests/tasks.py` | Tests of the tasks |
| `tests/art.py` | Tests of the art scripts |
| `tests/saves/` | Saves from released versions, for the upgrade test |
| `art/` | Python scripts that render and pack the sprites with Blender |
| `blueprints/` | Blueprint strings, exactly as the game exported them |
| `design/` | What windows and buildings should look like, and why |
| `docs/agents/` | Rules for one area of the repository each |
| `.mise/tasks/`, `scripts/` | The tasks, and what they share |

`dist/` (built mods) and `.types/` (type definitions) are generated. Never edit them.

## Commands

| Command | What it does |
| --- | --- |
| `mise run setup` | Installs the tools and git hooks, and generates `.types/` from the installed game. Run it again after a game update |
| `mise run preflight` | Runs `lint`, `test` and `test-tasks`. Run it before you call a change done |
| `mise run test-art` | Tests the art scripts. Not part of `preflight`, because it downloads Blender (300 MB). Run it when you change `art/` |
| `mise run format` | Formats all files |
| `mise run install` | Builds the mods and copies them into Factorio's mods folder |

The pre-commit hook formats and lints, and never tests.

## Rules for every change

- **Look up the game's API, never recall it.** The docs of the installed version are in
  `doc-html/`, next to the game's data folder, whose path `scripts/factorio.sh` finds.
  Search `runtime-api.json` for scripts, `prototype-api.json` for prototypes, and
  `auxiliary/*.html` for the rest. To see how the game itself does something, read `base/`
  and `core/` in the data folder.
- **Keep existing saves working.** Names of prototypes, keys in `storage`, and the way
  settings are stored in entities and blueprints are all in somebody's save. Changing one
  needs a migration and a check in the upgrade test.
- **Commit one intention at a time**, with a
  [conventional](https://www.conventionalcommits.org) prefix and the mod as its scope,
  such as `fix(level-gauge): …`. Leave the scope out when the change isn't about one mod.
- **Give every agent that writes its own worktree.** The commit hook stashes unstaged
  changes while it runs, so a second writer in the same checkout would lose sight of its
  files. A new worktree also needs the types: `ln -s <main checkout>/.types .types`.
- **Change a tool's version with its config.** The version of hk is in three places that
  must agree: the two package URLs at the top of `hk.pkl`, and what `mise.lock` installs.

## Routing

Walk the `router` fence from `@changing` as a checklist, not a single path: load every
file whose exit matches your change before you edit that area.

```router
@changing: Changing the repo
  > touch
touch: Load every file whose area the change touches
  a mod: Lua code, prototypes, locale, versions, changelogs, or a new mod > mods
  what a player sees: windows, wording, messages, and what a building shows > design
  tests, or how to prove that a change works > testing
  sprites, or the scripts that render them > art
  any doc: which one to update, and how > documentation
mods: Load docs/agents/mods-rules.md
  > edit
design: Load design/README.md
  > edit
testing: Load docs/agents/testing-rules.md
  > edit
art: Load docs/agents/art-rules.md
  > edit
documentation: Load docs/agents/documentation-rules.md
  > edit
edit!: Edit the repo
```

## Keeping docs current

When your change makes a doc wrong or incomplete, update that doc in the same change.
`docs/agents/documentation-rules.md` says which doc covers what and how to edit each one.
A new rule goes in the file of its area. If the area has none, put the rule here until it
needs one, and add that file's exit to `## Routing` in the same change.
