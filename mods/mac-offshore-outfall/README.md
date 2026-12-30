# Mac's Offshore Outfall

An offshore pump in reverse. Use it to get rid of fluid you have too much of, such as
water left over from a recipe. [Install](../../README.md#install) it from this repository.

![Offshore outfalls next to offshore pumps](docs/outfall.jpg)

- It only accepts the fluid it is pointed into: water into water, lava into lava, heavy
  oil into Fulgora's ocean, ammoniacal solution into Aquilo's. Bodies of fluid added by
  other mods work too.
- It takes up two by two tiles and goes on the shore like an offshore pump, with fluid in
  front of both columns.
- It moves as much fluid as two offshore pumps (2,400/s). You can pipe into either inlet,
  or both.
- It needs 60 kW of electricity, as much as two regular pumps.
- It costs 6 pipes, 4 iron gear wheels and 4 electronic circuits, and unlocks together
  with the regular pump: with Fluid handling, in the base game.
- If another mod changes the offshore pump or the regular pump, the outfall follows.

![Water, lava, heavy oil and ammoniacal solution](docs/fluids.jpg)

You can tell how much it pumps by looking at it. With less fluid, the wheel turns more
slowly and less falls from the chute. When it isn't pumping, the wheel stands still. The
lamps are green when it runs, amber when it has nothing to pump and red when it is
switched off.

![Outfalls pumping nothing, 10%, 25%, 50% and 100% of what they can](docs/flow.jpg)

## Circuit network

Connect a red or green wire to get the usual **Enable if** condition. The SR (set/reset)
latch panel next to it is for when one condition isn't enough:

![The SR latch panel](docs/latch.png)

- **Set** switches the outfall on, and it stays on.
- **Reset** switches it off, and it stays off.
- If both are true, Set wins.

For example, connect a storage tank, then set the latch to switch on above 20,000 water
and off below 5,000. The outfall drains the tank in one go instead of flickering around a
single threshold.

If you use both, the outfall runs only while the latch is on and the **Enable if**
condition is met. Blueprints, copy and paste, and undo keep the settings of the latch.
