# Mac's Tweaks

Small additions to Factorio 2.1. Each one is a mod of its own, and one more mod brings
them all. They aren't on the mod portal, so you build and install them from this
repository.

![Offshore outfalls next to offshore pumps](mods/mac-offshore-outfall/docs/outfall.jpg)

| Mod | What it does |
| --- | --- |
| [Mac's Offshore Outfall](mods/mac-offshore-outfall/README.md) | An offshore pump in reverse, to get rid of fluid you have too much of |
| [Mac's Level Gauge](mods/mac-level-gauge/README.md) | Shows how full something is, in a color you can read from across the base |
| [Mac's Crafting Tabs](mods/mac-crafting-tabs/README.md) | Sorts trains, combinators and fuels into the tabs that other mods add to the crafting menu |
| [Mac's Tweaks](mods/mac-tweaks/README.md) | Has nothing of its own, but needs all the mods above, so it turns them all on |
| [Mac's Core](mods/mac-core/README.md) | Code that the outfall and the gauge share |

[`blueprints/`](blueprints/README.md) has train stations that use the gauge.

## Install

You need Factorio 2.1.18 or newer on macOS or Linux, and [mise](https://mise.jdx.dev),
which installs every other tool.

1. Get the repository:

   ```sh
   git clone https://github.com/macintacos/factorio-macintacos-tweaks.git
   cd factorio-macintacos-tweaks
   mise trust && mise install
   ```

2. Build the mods and copy them into Factorio's mods folder:

   ```sh
   mise run install
   ```

3. Restart Factorio, and turn on **Mac's Tweaks** or only the mods you want. You can add
   them to an existing save. If you used 0.8.0 or older, read
   [how to upgrade](#upgrading-from-080-or-older) first.

After a `git pull`, repeat steps 2 and 3. If Factorio isn't in its usual place, set the
variables that [`scripts/factorio.sh`](scripts/factorio.sh) lists.

### Upgrading from 0.8.0 or older

Up to 0.8.0, all of this was one mod. Before you start the game, remove
`factorio-macintacos-tweaks` from the mods folder. On macOS that is
`~/Library/Application Support/factorio/mods`, and on Linux `~/.factorio/mods`. The new
mods take over what the old one built in your saves.

Open and save each old game once with all the mods on, before you turn any of them off.
The game deletes the buildings of a mod that is off. If Mac's Level Gauge is off, the game
can even crash while it loads an old save. The save itself is fine, and opens again with
the mod on.

## Development

`mise run setup` prepares a clone for development, and `mise tasks` lists the other tasks.
[`AGENTS.md`](AGENTS.md) has the rules for changing the code, and the way to every other
doc.

## License

[MIT](LICENSE)

---

This project is made with assistance from AI.
