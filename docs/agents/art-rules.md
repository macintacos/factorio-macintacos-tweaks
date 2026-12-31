# Art rules

Rules for `art/`, and for what its scripts write: `graphics/` and `prototypes/sprites.lua`
in the gauge and the outfall, and `thumbnail.png` in `mods/mac-tweaks/`.

## Rendering

| Command | What it does |
| --- | --- |
| `mise run render` | Renders and packs everything. Takes about eight minutes, and downloads Blender (300 MB) the first time |
| `mise run render gauge` | Only one building: `gauge` or `outfall` |
| `WORK=<folder> mise run render` | Keeps the rendered frames, so that you can pack them again without rendering |

For a quick look at one picture, run a single script. Small numbers for `--px` and
`--samples` give a frame in seconds, and `.mise/tasks/render` has the real ones:

```sh
uv sync --all-packages
uv run --no-sync python -m mac_tweaks_art.gauge --out <folder> --direction north \
  --px 32 --samples 8 --passes body
```

## Changing sprites

- **Only render again when the picture is meant to change.** The sprites in the repository
  are the artwork, not a build product. They are older than the fixed seed of the dents
  and than Blender 5, so every new render differs a little from them. Only the pictures of
  the gauge that start with `south-` or `west-`, and its `remnants.png`, are newer.
- **To change only some pictures,** render, then restore the others from git. A pack
  script writes the whole `sprites.lua`, so keep the old entries of what you restored
  there too.
- **Look at the sprites before you commit them,** and show them to the person you work
  for. No test covers how they look.
- **Commit `graphics/` and `sprites.lua` together.** The sizes in one belong to the
  pictures in the other.
- **Some numbers are in the mods too.** Change both sides at once:
  - `constants.lua` of the gauge repeats the length of its scale, its rows and lights, and
    the number of frames.
  - `scripts/display.lua` of the gauge repeats how fast its arrows move, and where its
    valve is, for the steam (`_build_wiring` in `gauge.py`).
  - `scripts/parts.lua` of the gauge repeats where its lamp is, for the light (`LAMP_Y` in
    `gauge.py`), and where the plate on its foot is, for the icon of the signal
    (`_build_foot` in `gauge.py`).
  - `prototypes/graphics.lua` of the gauge repeats where its terminals are in each
    direction, for the wires (`_build_wiring` in `gauge.py`).
  - `prototypes/graphics.lua` of the outfall repeats the size of its reflection
    (`reflection` in `pack.py`).

## Changing scripts

`mise run test-art` checks the models without rendering them. Run it after every change
here. `preflight` leaves it out, because it needs Blender too.

**The scripts can be ahead of the sprites.** A fix changes the picture only at the next
render. Right now the next render also changes these:

- **The wreck of the outfall:** its wheel, pinion and beam lie tilted, not flat.
- **The icon of the outfall, and the thumbnail:** its water reaches the lip of the chute.
- **The first line of the outfall's `sprites.lua`:** it names the script that wrote the
  file by its path in the package.

When you add a fix like that, add it to the list. When you commit new sprites, remove what
they cover.

When only the code should change, prove that the pictures stay the same:

- **Pack scripts:** pack the same frames with the old and the new code. The files have to
  be identical.
- **Models:** render a small frame with both, with `--threads 1`. The pixels have to be
  identical. The files never are, because Blender writes the render time into them. The
  passes `slider` and `tag` of the gauge are an exception: a few of their pixels differ
  from run to run. Render those several times with both, and compare the sets.

The type checker skips calls into Blender, NumPy, Pillow and SciPy, so a wrong argument
only shows when a script runs.
