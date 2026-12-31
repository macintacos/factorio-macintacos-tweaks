# Patterns

How to build things. [`tokens.md`](tokens.md) names the style for each part.

## Windows

- **Extend the game's window when there is one.** The latch is a panel beside the
  assembling machine's window, on the side where the game puts its own circuit panels. A
  mod's own window, as the gauge has, is for a building whose original window would show
  settings that mean nothing.
- **A mod's own window behaves like the game's.** It has a title bar to drag it by, a
  close button, and closes with E and Escape, which `player.opened` takes care of. It
  stays on the screen when it grows, and scrolls when it can't.
- **State first, then settings.** The top of the panel says what the building does at the
  moment. Settings follow in the order in which a player needs them.
- **Show the building** in a live camera when the settings change how it looks.
- **Nothing jumps.** Text that comes and goes keeps its room, and numbers that change by
  themselves are at the end of a line.

## Settings

- **Changes apply at once**, without a button to confirm them.
- **Label on the left, control on the right**, in a table, so that the controls line up.
- **Show what a number means** next to where it is set: "70 %" and "from 700".
- **A choice between two named options is a switch** with both names beside it, as in the
  game's selector combinator. The default is on the left.
- **Open what is rarely needed on a click.** The colors to choose from only open when
  somebody clicks a swatch.
- **Gray out what has no effect** together with its label, as the game does with a
  condition whose checkbox is off. Hide only what would be wrong to show.
- **Invalid input turns red and changes nothing** until it can be read. A field that
  somebody is typing in is never rewritten.
- **Several players can have the same window open.** A change by one shows up for all.
- **Buttons are at least 24 by 24 pixels**, and their tooltips say what they do.

## Color

- **The window itself keeps the game's gray and orange.** Only what it shows has other
  colors: the levels, and the lamps of a building.
- **Color never stands alone.** Every level has a name and a percentage next to its
  swatch, and every status lamp has a line of text in the window.

## Words

- Use the game's words: signal, circuit network, latch, "Enable if".
- Write in sentence case, without a period for labels and with one for full sentences.
- **A problem comes with its solution.** The status says what is wrong ("Not connected to
  a circuit network"), and the line below says what to do ("Connect a red or green wire to
  the gauge.").
- Refuse something with a text at the cursor, as the game does, and say why.
- Put what most players know, and what only matters once, in a tooltip.

## Buildings

- **Every movement shows a state.** The outfall's wheel turns as fast as the fluid flows,
  and the gauge's arrows run in the direction of the level.
- **Flipping the gauge turns the building around, not what it shows.** That is why the
  direction in which it fills is a setting in its window.
- **Keep the game's colors for lamps:** green for running, amber for waiting, red for
  stopped.
- **Light and shadow come from the same side as in the game**, and the building stays
  readable at night and when zoomed out.
