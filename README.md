# Mac's Tweaks

Small additions to Factorio 2.1, collected in one mod. It isn't on the mod portal, so you install it by hand.

## Offshore outfall

![Offshore outfalls next to offshore pumps](docs/outfall.jpg)

An offshore pump in reverse. Use it to get rid of fluid you have too much of, such as water left over from a recipe.

- It only accepts the fluid it is pointed into: water into water, lava into lava, heavy oil into Fulgora's ocean, ammoniacal solution into Aquilo's. Bodies of fluid added by other mods work too.
- It takes up two by two tiles and goes on the shore like an offshore pump, with fluid in front of both columns.
- It moves as much fluid as two offshore pumps (2,400/s). You can pipe into either inlet, or both.
- It needs electricity: 60 kW, as much as two regular pumps.
- It unlocks together with the regular pump, which is the Fluid handling technology in the base game.
- If other mods change either pump, the outfall follows.
- It costs 6 pipes, 4 iron gear wheels and 4 electronic circuits.
- You can tell how much it pumps by looking at it. With less fluid, the wheel turns more slowly and less falls from the chute. When it isn't pumping, the wheel stands still and the basin is dry.
- The lamps are green when it runs, amber when it has nothing to pump and red when it's switched off.

![Outfalls pumping nothing, 10%, 25%, 50% and 100% of what they can](docs/flow.jpg)

![Water, lava, heavy oil and ammoniacal solution](docs/fluids.jpg)

### Circuit network

Connect a red or green wire to get the usual **Enable if** condition. The SR latch panel next to it is for when one condition isn't enough:

![The SR latch panel](docs/latch.png)

- **Set** switches the outfall on, and it stays on.
- **Reset** switches it off, and it stays off.
- If both are true, Set wins.

For example, connect a storage tank, then set the latch to switch on above 20,000 water and off below 5,000. The outfall drains the tank in one go instead of flickering around a single threshold.

If you use both, the outfall runs only when the latch is on and the **Enable if** condition is met. Latch settings are kept by blueprints, copy and paste, and undo.

## Level gauge

<p>
  <img src="docs/gauge.webp" alt="A gauge fills up, changes from red to yellow to green, lets off steam and empties again" height="440">
  <img src="docs/gauge-lying.webp" alt="The same on a gauge that lies on its side" width="440">
</p>

Shows how full something is, in a color you can read from across the base. Connect it to a chest, a tank or a whole train station.

- It takes up one by four tiles. It stands upright, or lies on its side if you rotate it before you place it, and always fills upwards or to the right.
- Connect a red or green wire to the two terminals, at the foot of an upright gauge and next to the lamp of a lying one. If you connect both, the gauge adds them together.
- The display has 100 large pixels, one for every percent. The brass slider rides along at the level, and the small tags on the rail mark where your levels start.
- A new color climbs the display row by row. While the level rises or falls, arrows run through the pixels in that direction. When the gauge fills up, a flash runs to the top and the relief valve lets off steam.
- The lamp on top turns like a warning light while the gauge shows its lowest level.
- It needs 5 kW of power and goes dark without it. It glows at night, and it never sends anything to the circuit network.
- It only does its work while it is on somebody's screen, and jumps to the right level just before it comes into view. So you can build as many as you like.
- It unlocks together with the display panel, which is the Circuit network technology in the base game.
- It costs 4 iron plates, 10 copper cables and 4 electronic circuits.

![Gauges at different levels, by day and by night. The last two use other colors.](docs/gauges.jpg)

### Settings

<img src="docs/gauge-window.png" alt="The window of a level gauge with four levels" width="732">

- The top line says what the gauge shows, and how much of the signal is in the circuit network at the moment.
- **Reading** is the signal to measure, and the amounts at the top and the bottom of the scale. **Empty at** can be negative, for a wire that carries what is still missing. It can also be higher than **Full at**, to count backwards.
- **Levels** are the colors, from the top of the gauge down. The whole gauge takes the color of the highest level it has reached, and stays dark below all of them. Names like "Half full" come from the part of the scale that a level covers.
- **Add level** puts a new one where there is the most room, and the plus in a row adds one right above it. A gauge has one to ten levels.
- The arrows move a color up or down. You can also type a new percentage: when you press Enter, the level moves to where it belongs.
- Click the square in a row to change its color: take one of the ready-made colors, mix your own, or use the color of a signal or fluid. The gauge changes as you go.
- Number fields take formulas and short numbers, such as `12*480` or `12k`.

Blueprints, copy and paste, and undo keep the settings. In a parametrised blueprint you can use a parameter for the signal and for both amounts.

## Blueprints

![A station for iron ore with a level gauge above its combinators](docs/station.jpg)

`blueprints/` has train stations for [Project Cybersyn](https://mods.factorio.com/mod/cybersyn), for one locomotive and two wagons. When you place one, it asks for the item or fluid and the train limit, and works out all amounts from that. A level gauge beside the combinators shows how full the station is. When the boxes or tanks are across the track, the gauge is on their side.

| File | Station |
| --- | --- |
| `cybersyn-stations-book.txt` | All of the ones below in one blueprint book |
| `cybersyn-item-provider.txt`, `cybersyn-item-requester.txt` | Boxes on the same side as the train stop |
| `cybersyn-fluid-provider.txt`, `cybersyn-fluid-requester.txt` | The same for fluids, with eight tanks |
| `…-opposite.txt` | The boxes or tanks across the track from the train stop |

Copy the text of a file, then use **Import string** in the game.

## Tabs in the crafting menu

Some mods add tabs to the crafting menu, and then other mods put things back where they were. This sorts them out. Each part only does something when the mod that adds the tab is installed.

| Tab | Added by | What goes in |
| --- | --- | --- |
| Railway | [Mobile Factory Train Suite](https://mods.factorio.com/mod/mobile-factory-trains) | Rails, train stops and signals, then the locomotives and wagons of the game, then trains from other mods, then the wagons of the suite |
| Circuit | [Schall Circuit Group](https://mods.factorio.com/mod/SchallCircuitGroup) | The Cybersyn combinators, after the regular ones |
| Transport | [RecipeItemSorter](https://mods.factorio.com/mod/RegularRecipeList-Compatible_with_AAI) or [Schall Transport Group](https://mods.factorio.com/mod/SchallTransportGroup) | Solid fuel, rocket fuel, fuel cells and the fuels of Krastorio 2, with all their recipes |

Coal, wood, coke, biomass and other things that burn but are mostly ingredients stay where they are. The list of fuels is in `features/tabs/data-final-fixes.lua`.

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
- `art/render.sh` rebuilds the sprites. They are modelled in Python with Blender, then `grade.py` pulls out the contrast and edges. Add `outfall` or `gauge` to rebuild only one of them.

## License

[MIT](LICENSE)

---

This project is made with assistance from AI.
