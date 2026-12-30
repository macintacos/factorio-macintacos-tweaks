"""Crops rendered frames into sprite sheets, builds the icon and writes sizes and shifts to sprites.lua."""

import sys, os, math
from PIL import Image, ImageFilter, ImageEnhance, ImageChops
from scipy.ndimage import binary_dilation, binary_opening, gaussian_filter
import numpy as np
from grade import grade, halve

ren, flu, repo = sys.argv[1:4]
gdir = f"{repo}/mods/mac-offshore-outfall/graphics"
os.makedirs(gdir, exist_ok=True)
D = ["north", "east", "south", "west"]
T = 7
NF = 32
meta = {}
arr = lambda im: np.asarray(im, dtype=np.float32)
pic = lambda a: Image.fromarray(np.clip(a + 0.5, 0, 255).astype("uint8"), "RGBA")


def load(p, px):
    a = arr(Image.open(p).convert("RGBA")).copy()
    k = a.shape[0] // (T * px)
    a[..., :3] *= a[..., 3:] / 255
    a = a.reshape(T * px, k, T * px, k, 4).mean((1, 3))
    al = a[..., 3:]
    a[..., :3] = np.where(al > 0.5, a[..., :3] * 255 / np.maximum(al, 0.5), 0)
    return pic(a)


def bbox(ims, lo=3):
    m = np.max([np.asarray(i.getchannel("A")) for i in ims], 0) > lo
    y, x = np.where(m)
    return [x.min(), y.min(), x.max() + 1, y.max() + 1]


def save(key, ims, px, line=8, lo=3):
    b = bbox(ims, lo)
    b = [max(0, b[0] - 2), max(0, b[1] - 2), min(T * px, b[2] + 2), min(T * px, b[3] + 2)]
    if (b[2] - b[0]) % 2:
        b[2] += 1
    if (b[3] - b[1]) % 2:
        b[3] += 1
    w, h = b[2] - b[0], b[3] - b[1]
    n = len(ims)
    line = min(line, n)
    S = Image.new("RGBA", (w * line, h * math.ceil(n / line)))
    for i, im in enumerate(ims):
        S.paste(im.crop(b), (w * (i % line), h * (i // line)))
    S.save(f"{gdir}/{key}.png", optimize=True)
    meta[key] = dict(
        width=w,
        height=h,
        frame_count=n,
        line_length=line,
        scale=32 / px,
        shift=((b[0] + b[2]) / 2 / px - T / 2, (b[1] + b[3]) / 2 / px - T / 2),
    )


def tint(im, c):
    return pic(arr(im) * np.array([*c, 1], dtype=np.float32))


def alpha(im, a):
    a = np.clip(a, 0, 255).astype("uint8")
    o = im.copy()
    o.putalpha(Image.fromarray(a))
    return o


grid = lambda px: (
    (np.mgrid[0 : T * px, 0 : T * px][::-1] + 0.5) / px - T / 2
)  # tiles from the centre, x then y down
FWD = {"north": (0, -1), "east": (1, 0), "south": (0, 1), "west": (-1, 0)}


def shadow(d, folder, px, water):
    """The cast shadow plus soft contact shading, weaker where it falls on water."""
    c = arr(load(f"{ren}/{folder}{d}-shadow-00.png", px).getchannel("A")) / 255
    k = arr(load(f"{ren}/{folder}{d}-contact-00.png", px).getchannel("A")) / 255
    k = np.clip((k - 0.03) * 1.15, 0, 1)
    x, y = grid(px)
    ahead = x * FWD[d][0] + y * FWD[d][1]
    if water:
        f = 1 - 0.35 * np.clip((ahead - 0.95) / 0.5, 0, 1)
        c = c * f
        k = k * f * f
    return pic(
        np.dstack(
            [
                np.zeros((*c.shape, 3)),
                255 * (1 - (1 - np.clip(c * 1.1, 0, 1)) * (1 - 0.75 * k)),
            ]
        )
    )


def lum(im):
    a = arr(im)
    return a[..., :3].mean(-1) * a[..., 3] / 255


def light(l):
    l = np.clip(l, 0, 255)
    return pic(
        np.dstack([l, l, l, np.full(l.shape, 255.0)])
    )  # for additive sheets: black adds nothing


def trim(ims, floor=6):
    """Additive sheets are cropped by brightness, not by alpha."""
    for im in ims:
        a = arr(im).copy()
        a[..., 3] = np.where(a[..., :3].max(-1) > floor, 255, 0)
        yield pic(a)


def halo(im, r, k):
    """Lamp lenses with the glow around them."""
    l = lum(im)
    return light(l + k * gaussian_filter(l, r) * r)


for d in D:
    big = lambda p, f=0: Image.open(f"{ren}/{d}-{p}-{f:02d}.png").convert("RGBA")
    raw = halve(big("body"))
    save(f"{d}-body", [grade(big("body"))], 64)
    save(f"{d}-shadow", [shadow(d, "", 64, True)], 64)
    save(f"{d}-wheel", [grade(big("moving", f)) for f in range(NF)], 64)
    pool = [halve(big("fluid", f)) for f in range(NF)]
    save(f"{d}-pool", pool, 64)
    wet = binary_dilation(
        np.max([np.asarray(im.getchannel("A")) for im in pool], 0) > 0, iterations=2
    )  # what covers the fluid when the outfall is off
    dry = grade(big("body"))
    save(f"{d}-dry", [alpha(dry, arr(dry.getchannel("A")) * wet)], 64)
    save(
        f"{d}-gloss",
        list(
            trim(
                light(np.minimum(lum(halve(big("gloss", f))) * 0.9, 95))
                for f in range(NF)
            )
        ),
        64,
    )
    save(f"{d}-lamps", list(trim([halo(halve(big("led")), 2.2, 0.55)], 3)), 64)
    save(f"{d}-lit", list(trim([light(lum(halve(big("lit"))) * 0.8)], 3)), 64)
    jets = [Image.open(f"{flu}/{d}-jet-{f:02d}.png") for f in range(NF)]
    if d != "south":  # the machine stands in front of its own water
        front = 1 - arr(raw.getchannel("A")) / 255
        jets = [alpha(j, arr(j.getchannel("A")) * front) for j in jets]
    save(f"{d}-jet", jets, 64)
    save(f"{d}-foam", [Image.open(f"{flu}/{d}-foam-{f:02d}.png") for f in range(NF)], 64)
    save(
        f"{d}-shine",
        list(
            trim(
                light(
                    np.clip((arr(j)[..., 0] / 255 - 0.60) / 0.34, 0, 1) ** 1.3
                    * arr(j)[..., 3]
                    * 0.36
                )
                for j in jets
            )
        ),
        64,
    )
# reflection: red marks where the water darkens, one variation per direction
R = Image.new("RGBA", (132 * 4, 192))
for i, d in enumerate(D):
    a = (
        load(f"{ren}/{d}-body-00.png", 32)
        .getchannel("A")
        .crop((112 - 66, 112 - 96, 112 + 66, 112 + 96))
        .filter(ImageFilter.GaussianBlur(5))
    )
    o = Image.new("RGBA", (132, 192), (255, 0, 0, 0))
    o.putalpha(a)
    R.paste(o, (132 * i, 0))
R.save(f"{gdir}/reflection.png", optimize=True)
# wreckage; corpses draw no separate shadow, so it is part of the picture
w = grade(Image.open(f"{ren}/rem/north-main-00.png").convert("RGBA"))
a = w.getchannel("A")
w = ImageEnhance.Brightness(ImageEnhance.Color(w).enhance(0.72)).enhance(0.72)
w.putalpha(a)
base = shadow("north", "rem/", 64, False)
base.putalpha(base.getchannel("A").point(lambda v: int(v * 0.55)))
base.alpha_composite(w)
save("remnants", [base], 64)
# icon with mipmaps, and the mod thumbnail
n = T * 128
big = lambda p: (
    Image.open(f"{ren}/icon/{p}.png").convert("RGBA").resize((n, n), Image.LANCZOS)
)


def water(p, lo, hi):
    a = arr(big(p))
    L = np.clip((a[..., :1] / 255 - 0.24) / 0.66, 0, 1)
    return pic(
        np.concatenate(
            [
                (np.array(lo) * (1 - L) + np.array(hi) * L) * 255,
                np.clip((a[..., 3:] - 30) * 2.2, 0, 255),
            ],
            -1,
        )
    )


def bright(im, b, c):
    a = im.getchannel("A")
    im = ImageEnhance.Color(ImageEnhance.Brightness(im).enhance(b)).enhance(c)
    im.putalpha(a)
    return im


def plus(im, l):
    a = arr(im).copy()
    a[..., :3] += lum(l)[..., None]
    return pic(a)


C = Image.new("RGBA", (n, n))
C.alpha_composite(water("icon-foam-08", (0.12, 0.46, 0.70), (0.80, 0.96, 1)))
C.alpha_composite(
    bright(grade(Image.open(f"{ren}/icon/north-body-00.png").convert("RGBA")), 1.05, 1.08)
)
C.alpha_composite(water("north-fluid-00", (0.02, 0.26, 0.60), (0.42, 0.80, 1)))
C = plus(
    C,
    tint(
        halve(Image.open(f"{ren}/icon/north-gloss-00.png").convert("RGBA")),
        (0.35, 0.35, 0.35),
    ),
)
C.alpha_composite(water("icon-jet-08", (0.03, 0.28, 0.60), (0.58, 0.88, 1)))
C.alpha_composite(
    bright(
        grade(Image.open(f"{ren}/icon/north-moving-00.png").convert("RGBA")), 1.05, 1.08
    )
)
b = bbox([C], 90)
s = max(b[2] - b[0], b[3] - b[1]) * 1.02
cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
C = C.crop((int(cx - s / 2), int(cy - s / 2), int(cx + s / 2), int(cy + s / 2)))
out = Image.new("RGBA", (120, 64))
x = 0
for z, sharpen, light in ((64, 95, 1.0), (32, 95, 1.06), (16, 60, 1.12), (8, 60, 1.15)):
    m = C.resize((z, z), Image.LANCZOS)
    q = m.getchannel("A")
    m = ImageEnhance.Brightness(
        m.convert("RGB").filter(ImageFilter.UnsharpMask(0.8, sharpen, 0))
    ).enhance(light)
    m.putalpha(q)
    out.paste(m, (x, 0))
    x += z
out.save(f"{gdir}/icon.png", optimize=True)
g = np.linspace(0, 1, 144)[:, None, None]
th = pic(
    np.broadcast_to(
        np.array([[[74, 84, 80, 255]]]) * (1 - g) + np.array([[[26, 33, 36, 255]]]) * g,
        (144, 144, 4),
    ).copy()
)
th.alpha_composite(C.resize((132, 132), Image.LANCZOS), (6, 6))
th.convert("RGB").save(f"{repo}/mods/mac-tweaks/thumbnail.png", optimize=True)
with open(f"{repo}/mods/mac-offshore-outfall/prototypes/sprites.lua", "w") as f:
    f.write(
        "-- Written by art/pack.py. Sizes and shifts of the sheets in graphics/.\nreturn {\n"
    )
    for k, m in meta.items():
        f.write(
            f'  ["{k}"] = {{ width = {m["width"]}, height = {m["height"]}, frame_count = {m["frame_count"]}, line_length = {m["line_length"]}, scale = {m["scale"]:g}, shift = {{ {m["shift"][0]:.5f}, {m["shift"][1]:.5f} }} }},\n'
        )
    f.write("}\n")
