# Design

For contributors and coding agents changing what a player sees.

How the windows of these mods look, read and behave. The code holds the values. These
pages hold the reasons.

| You want to | Read |
| --- | --- |
| Know who the windows are for and what they should feel like | [`brief.md`](brief.md) |
| Find where a color, size, font or sprite comes from | [`tokens.md`](tokens.md) |
| Build a window, a row, a status or a message | [`patterns.md`](patterns.md) |
| See where the mods depart from the owner's usual taste, or from the game | [`exceptions.md`](exceptions.md) |
| See what was decided, and what the code still has to catch up on | [`decisions.md`](decisions.md) |

## Updating these pages

- **A new decision:** add a dated entry to `decisions.md`. If it changes how something is
  built, update `patterns.md` too.
- **A deliberate departure:** record it in `exceptions.md`, with what it departs from.
- **A value:** change it in the code. `tokens.md` only says where it lives.
- **Code that catches up:** remove its line from the open list in `decisions.md`.
- **A new page:** add a row to the table above.
