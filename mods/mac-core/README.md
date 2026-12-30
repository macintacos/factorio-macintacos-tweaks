# Mac's Core

Code that Mac's mods share. It adds nothing to the game, and Factorio turns it on when a
mod needs it.

| Module | What it gives | Load it in |
| --- | --- | --- |
| `color` | The channels of a color, whichever way it was written | Any stage |
| `prototypes.remnants` | A corpse for a destroyed building | Data stage |
| `prototypes.sprites` | Sprites from the `sprites.lua` that the art scripts write | Data stage |
| `prototypes.unlock` | A recipe that unlocks together with another one | `data-final-fixes.lua` |
| `scripts.entities` | Checks for one kind of building, built or as a ghost | Runtime |
| `scripts.events` | The events for a building that appears, except cloning, as one group | Runtime |
| `scripts.feedback` | A refusal next to the cursor, as the game shows it | Runtime |
| `scripts.number_field` | A text field for a number, which turns red when it can't be read and keeps what somebody is typing | Runtime |
| `scripts.signals` | What a signal stands for, and the numbers a wire can carry | Runtime |

Require a module by its full path, such as `require("__mac-core__.scripts.signals")`.
Comments in each file describe its functions.
