# Mac's Tweaks

Small additions to Factorio 2.1, collected in one mod. It isn't on the mod portal, so you install it by hand.

## Offshore outfall

![Offshore outfalls next to offshore pumps](docs/outfall.jpg)

An offshore pump in reverse. Use it to get rid of fluid you have too much of, such as water left over from a recipe.

- It only accepts the fluid it is pointed into: water into water, lava into lava, heavy oil into Fulgora's ocean, ammoniacal solution into Aquilo's. Bodies of fluid added by other mods work too.
- It is two tiles wide and goes on the shore like an offshore pump, with fluid in front of both tiles.
- It moves as much fluid as an offshore pump (1,200/s). You can pipe into either inlet, or both.
- It needs electricity: 30 kW, the same as a regular pump.
- It unlocks together with the regular pump, which is the Fluid handling technology in the base game.
- If other mods change either pump, the outfall follows.
- It costs 3 pipes, 2 iron gear wheels and 2 electronic circuits.
- The basin shows which fluid it handles. The lamps are green when it runs, amber when it has nothing to pump and red when it's switched off.

![Water, lava, heavy oil and ammoniacal solution](docs/fluids.jpg)

### Circuit network

Connect a red or green wire to get the usual **Enable if** condition. The SR latch panel next to it is for when one condition isn't enough:

![The SR latch panel](docs/latch.png)

- **Set** switches the outfall on, and it stays on.
- **Reset** switches it off, and it stays off.
- If both are true, Set wins.

For example, connect a storage tank, then set the latch to switch on above 20,000 water and off below 5,000. The outfall drains the tank in one go instead of flickering around a single threshold.

If you use both, the outfall runs only when the latch is on and the **Enable if** condition is met. Latch settings are kept by blueprints, copy and paste, and undo.

## Install

Clone this repo into your mods folder, then restart Factorio. On Linux:

```sh
git clone https://github.com/macintacos/factorio-macintacos-tweaks.git ~/.factorio/mods/factorio-macintacos-tweaks
```

On macOS:

```sh
git clone https://github.com/macintacos/factorio-macintacos-tweaks.git "$HOME/Library/Application Support/factorio/mods/factorio-macintacos-tweaks"
```

To update, run `git pull` in that folder and restart Factorio. You can add the mod to an existing save.

## Development

Each addition has its own folder in `features/`, loaded from `data.lua`, `data-final-fixes.lua` and `control.lua`.

- `tests/run.sh` runs the tests in a headless copy of the game. Give it a save to test with that save and your own mods.
- `art/render.sh` rebuilds the sprites. They are modelled in Python with Blender.

## License

[MIT](LICENSE)
