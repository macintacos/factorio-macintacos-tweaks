# Mac's Crafting Tabs

Some mods add tabs to the crafting menu, and then other mods put things back where they
were. This mod sorts them out. It only fills tabs that are there, so without the mods
below it does nothing. There is nothing to set up. [Install](../../README.md#install) it
from this repository.

| Tab | Added by | What goes in |
| --- | --- | --- |
| Railway | [Mobile Factory Train Suite](https://mods.factorio.com/mod/mobile-factory-trains) | Rails, train stops and signals, then the locomotives and wagons of the game, then trains from other mods, then the wagons of the suite |
| Circuit | [Schall Circuit Group](https://mods.factorio.com/mod/SchallCircuitGroup) | The Cybersyn combinators, after the regular ones |
| Transport | [RecipeItemSorter](https://mods.factorio.com/mod/RegularRecipeList-Compatible_with_AAI) or [Schall Transport Group](https://mods.factorio.com/mod/SchallTransportGroup) | Solid fuel, rocket fuel, nuclear fuel, fuel cells and the fuels of Krastorio 2, with all their recipes |

The two Schall mods have no release for Factorio 2.1 yet, so for now there is no Circuit
tab, and the Transport tab only comes from RecipeItemSorter.

Coal, wood, coke, biomass and other things that burn but are mostly ingredients stay where
they are. [`data-final-fixes.lua`](data-final-fixes.lua) has the list of fuels.
