# Mac's Level Gauge

Shows how full something is, in a color you can read from across the base. Connect it to a
chest, a tank or a whole train station. [Install](../../README.md#install) it from this
repository.

<p>
  <img src="docs/gauge.webp" alt="A gauge fills up, changes from red to yellow to green, lets off steam and empties again" height="440">
  <img src="docs/gauge-lying.webp" alt="The same on a gauge that lies on its side" width="440">
</p>

- It takes up one by four tiles. It stands upright, or lies on its side if you rotate it
  before you place it.
- It fills upwards or to the right. **Fill direction** in its window reverses that.
- Connect a red or green wire to the two terminals: at the end without the lamp on an
  upright gauge, and next to the lamp on a lying one. If you connect both colors, the
  gauge adds them together.
- Flip an upright gauge vertically, or a lying one horizontally, to turn it around. That
  moves the lamp and the terminals to the other ends, before or after you place it.
  Rotating a gauge that is already placed does the same. Neither changes which way it
  fills.
- The display has 100 large pixels, one for every percent. The brass slider rides along at
  the level, and the small tags on the rail mark where your levels start.
- While the level rises or falls, arrows run through the pixels in that direction.
- The lamp turns like a warning light while the gauge shows the lowest of its levels, if
  it has more than one.
- It needs 5 kW of electricity and goes dark without it. It never sends anything to the
  circuit network.
- Build as many as you like: a gauge only does its work while it is on somebody's screen.
- It costs 4 iron plates, 10 copper cables and 4 electronic circuits, and unlocks together
  with the display panel: with Circuit network, in the base game.

![Gauges at different levels, by day and by night. The last two use other colors.](docs/gauges.jpg)

## Settings

<img src="docs/gauge-window.png" alt="The window of a level gauge with four levels" width="732">

- The top of the window says what the gauge shows, and how much of the signal is in the
  circuit network. If the gauge can't show anything, it says what to do about it.
- **Reading** is the signal to measure, and the amounts at which the gauge is full and
  empty. **Empty at** can be negative, for a wire that carries what is still missing. It
  can also be higher than **Full at**, to count backwards.
- **Fill direction** switches an upright gauge between filling from bottom to top and from
  top to bottom, and a lying one between left to right and right to left.
- **Levels** are the colors, from the highest level down. The whole gauge takes the color
  of the highest level it has reached, and stays dark below all of them. Names like "Half
  full" come from the part of the scale that a level covers.
- **Add level** puts a new one where there is the most room, and the plus in a row adds
  one right above it. A gauge has one to ten levels.
- The arrows move a color up or down. To move a level, drag its slider or type a new
  percentage. When you press Enter, it moves to where it belongs.
- Click the square in a row to change its color: take one of the ready-made colors, mix
  your own, or use the color of a signal or fluid. The gauge changes as you go.
- Number fields take formulas and short numbers, such as `12*480` or `12k`.

Blueprints, copy and paste, and undo keep the settings. In a parametrized blueprint, you
can use a parameter for the signal and for both amounts.
[`blueprints/`](../../blueprints/README.md) has train stations that do.
