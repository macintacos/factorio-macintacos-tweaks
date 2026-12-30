# Documentation rules

Walk this router as a checklist: edit every doc whose exit matches your change.

```router
@changing: Changing documentation
  > edit
edit: Edit every doc the change affects
  which mods there are, or how to install them > readme
  what a mod does for a player, what it costs, or which modules mac-core has > mod-readmes
  anything a player will notice > changelog
  the blueprint files > blueprints
  a rule for every change, a command, or the layout of the repository > agents
  how mods are built, versioned or upgraded > mods-rules
  how tests run, or what they can't reach > testing-rules
  how sprites are rendered or packed > art-rules
  how a window looks, is worded or behaves, or what a building shows > design
  a doc is added, renamed or removed > documentation-rules
readme: Edit README.md
  > done
mod-readmes: Edit mods/<name>/README.md
  > done
changelog: Edit mods/<name>/changelog.txt, as docs/agents/mods-rules.md says
  > done
blueprints: Edit blueprints/README.md
  > done
agents: Edit AGENTS.md
  > done
mods-rules: Edit docs/agents/mods-rules.md
  > done
testing-rules: Edit docs/agents/testing-rules.md
  > done
art-rules: Edit docs/agents/art-rules.md
  > done
design: Edit the page in design/ that design/README.md names
  > done
documentation-rules: Edit docs/agents/documentation-rules.md
  > done
done!: Commit the docs together with the change they describe
```

## The doc landscape

- **`README.md`:** what the mods are and how to install them, for players. Anything about
  one mod belongs in that mod's README. Changes with the list of mods and the install
  task.
- **`mods/<name>/README.md`:** what one mod does and how to use it, for players. Numbers
  in it, such as costs and power, repeat the prototypes, so they change together. Pictures
  are in the mod's `docs/`. The README of `mac-core` lists its modules, for whoever writes
  mods here.
- **`mods/<name>/changelog.txt`:** what changed for players, shown in the game.
  `docs/agents/mods-rules.md` says when it gets a line.
- **`blueprints/README.md`:** which file is which station, for players.
- **`AGENTS.md`:** the layout, the commands and the rules for every change, for coding
  agents and contributors. A rule for one area belongs in that area's file.
- **`docs/agents/mods-rules.md`:** where Lua code goes, and what the game demands of it.
- **`docs/agents/testing-rules.md`:** how to run and write tests. Changes with
  `.mise/tasks/test` and `tests/mac-tweaks-tests/control.lua`.
- **`docs/agents/art-rules.md`:** how to change sprites. Changes with `art/` and
  `.mise/tasks/render`.
- **`design/`:** how windows and buildings look, and why. `design/README.md` is its index
  and says how to update each page.

## Writing

- State what is true now. What it used to be belongs in the commit message.
- Never repeat what a file already says, such as a list of tools or of a task's steps.
  Name the file. The exception is what a player needs, because players don't read code.
- Leave out what a reader can do without. A short doc gets read, and gets updated.

## Maintenance

Put a doc for players next to what it describes, rules for one area in `docs/agents/`, and
anything about looks in `design/`. When you add, rename or remove a doc, update the router
and the landscape above in the same change. A new rule file also needs an exit under
`## Routing` in `AGENTS.md`.
