# Brief

## Subject

A Factorio player reads a base of thousands of machines at a glance, from far away. They
open a machine's window to set it up, close it, and rarely come back.

**Audience:** someone who knows the game's own windows by heart and has a problem to solve
in their factory right now.

**The one job:** set up the building and get back to the factory.

## Surfaces

| Surface | Where | What it is for |
| --- | --- | --- |
| The gauge's window | `mods/mac-level-gauge/scripts/window.lua` and `window/` | Operate: choose a signal, a scale and colors |
| The SR latch panel | `mods/mac-offshore-outfall/scripts/panel.lua` | Operate: set two conditions |
| The buildings themselves | `art/`, `prototypes/`, and the gauge's `display.lua` | Read: tell the state from across the base |
| Status lines, tooltips and messages | `locale/en/` | Read: say what is wrong and what to do |

## Direction

**It should look as if the game had shipped it.** So every window is made of the game's
own parts, in the game's own spacing, with the game's own words.

Care shows in what the window does, not in how it is decorated: it says what is going on
before it asks for anything, changes apply at once, nothing jumps while a number runs, and
what can't be read as a number turns red instead of counting as 0.

The buildings can be livelier than the windows. They move, glow and let off steam, as the
game's machines do, but always to show a state.
