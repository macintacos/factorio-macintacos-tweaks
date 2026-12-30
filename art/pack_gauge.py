"""Turns the rendered gauge into sprite sheets, animates the glow, builds the icon and writes sizes and shifts to sprites.lua."""

import sys, os, math
from PIL import Image, ImageFilter, ImageEnhance
from scipy.ndimage import gaussian_filter
import numpy as np
from grade import grade, halve

ren, repo = sys.argv[1:3]
gdir = f"{repo}/mods/mac-level-gauge/graphics"
os.makedirs(gdir, exist_ok=True)
T = 7
PX = 64
NF = 32
SIZE = T * PX
meta = {}
arr = lambda im: np.asarray(im, dtype=np.float32)
pic = lambda a: Image.fromarray(np.clip(a + 0.5, 0, 255).astype("uint8"), "RGBA")
raw = lambda p: Image.open(f"{ren}/{p}.png").convert("RGBA")
x, y = (np.mgrid[0:SIZE, 0:SIZE][::-1] + 0.5) / PX - T / 2  # tiles from the centre


def save(key, ims, line=8):
    """Crops all frames to what is visible in any of them; additive sheets go by brightness, the others by alpha."""
    additive = key.endswith(("pixels", "lamp", "alarm"))
    m = np.max(
        [arr(i)[..., :3].max(-1) if additive else arr(i)[..., 3] for i in ims], 0
    ) > (7 if additive else 3)
    v, u = np.where(m)
    l, t, r, b = max(0, u.min() - 2), max(0, v.min() - 2), u.max() + 3, v.max() + 3
    r += (r - l) % 2
    b += (b - t) % 2
    w, h = int(r - l), int(b - t)
    n = len(ims)
    line = min(line, n)
    S = Image.new("RGBA", (w * line, h * math.ceil(n / line)))
    for i, im in enumerate(ims):
        S.paste(im.crop((l, t, r, b)), (w * (i % line), h * (i // line)))
    S.save(f"{gdir}/{key}.png", optimize=True)
    meta[key] = dict(
        width=w,
        height=h,
        frame_count=n,
        line_length=line,
        scale=32 / PX,
        shift=((l + r) / 2 / PX - T / 2, (t + b) / 2 / PX - T / 2),
    )


def shadow(d):
    c = arr(halve(raw(f"{d}-shadow")).getchannel("A")) / 255
    k = arr(halve(raw(f"{d}-contact")).getchannel("A")) / 255
    k = np.clip((k - 0.03) * 1.15, 0, 1)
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


light = lambda l: pic(
    np.dstack([np.clip(l, 0, 255)] * 3 + [np.full(l.shape, 255.0)])
)  # for additive sheets: black adds nothing
for d in ("north", "east"):
    save(f"{d}-body", [grade(raw(f"{d}-body"))])
    save(f"{d}-shadow", [shadow(d)])
    save(f"{d}-slider", [grade(raw(f"{d}-slider"))])
    save(f"{d}-tag", [grade(raw(f"{d}-tag"))])
    # One row of the display, with one to five of its lights on. First the steady ones, which twinkle a little, then the
    # ones for a changing level: an arrow head that moves on by one row every four frames and drags a tail behind it.
    L = lum(halve(raw(f"{d}-rowlit")))
    L = L / L.max() * 250
    across = x if d == "north" else -y
    mid = across[L > 125]
    mid = (mid.min() + mid.max()) / 2
    which = np.clip(np.round((across - mid) * PX / 8) + 2, 0, 4).astype(int)
    lamps = [np.where(which == j, L, 0) for j in range(5)]
    lamps = [
        a + 0.30 * gaussian_filter(a, 2.4) + 0.10 * gaussian_filter(a, 7.0) for a in lamps
    ]
    twinkle = lambda j, f: (
        0.87
        + 0.09 * math.sin(2 * math.pi * (f / NF + j * 0.37))
        + 0.04 * math.sin(4 * math.pi * (f / NF + j * 0.61))
    )
    arrow = lambda j, f: {0: 1.0, 1: 0.74, 2: 0.56}.get((f // 4 - abs(j - 2)) % 8, 0.42)
    save(
        f"{d}-pixels",
        [
            light(sum(lamps[j] * kind(j, f) for j in range(lit)))
            for kind in (twinkle, arrow)
            for lit in range(1, 6)
            for f in range(NF)
        ],
    )
    # the lamp: a steady one that breathes, and a mirror that goes round
    B = lum(halve(raw(f"{d}-bulblit")))
    inside = B > 0.45 * B.max()
    cy, cx = [v[inside].mean() for v in (y, x)]
    dx = x - cx
    soft = gaussian_filter(B, 6.0)
    save(
        f"{d}-lamp",
        [
            light(
                B * (0.86 + 0.10 * math.sin(2 * math.pi * f / NF))
                + 0.7 * soft * (1 + 0.12 * math.sin(2 * math.pi * f / NF))
            )
            for f in range(NF)
        ],
    )

    def beam(t):
        a = 2 * math.pi * t
        front = 0.5 + 0.5 * math.cos(a)
        return (
            0.30
            + 1.05 * front**1.5 * np.exp(-(((dx - 0.12 * math.sin(a)) / 0.075) ** 2))
            + 0.18 * front
        )

    save(
        f"{d}-alarm",
        [
            light(
                B * beam(f / NF)
                + soft * (0.25 + 1.5 * (0.5 + 0.5 * math.cos(2 * math.pi * f / NF)) ** 2)
            )
            for f in range(NF)
        ],
    )


# wreckage; corpses draw no separate shadow, so it is part of the picture
def wreck(d):
    w = grade(raw(f"rem/{d}-main"))
    a = w.getchannel("A")
    w = ImageEnhance.Brightness(ImageEnhance.Color(w).enhance(0.72)).enhance(0.72)
    w.putalpha(a)
    k = np.clip(
        (arr(halve(raw(f"rem/{d}-contact")).getchannel("A")) / 255 - 0.03) * 1.15, 0, 1
    )
    base = pic(np.dstack([np.zeros((SIZE, SIZE, 3)), k * 150]))
    base.alpha_composite(w)
    return base


save(
    "remnants", [wreck(d) for d in ("north", "east", "north", "east")], line=1
)  # the gauge looks the same turned by 180 degrees


# icon with mipmaps, lit in green
def bright(im, b, c):
    a = im.getchannel("A")
    im = ImageEnhance.Color(ImageEnhance.Brightness(im).enhance(b)).enhance(c)
    im.putalpha(a)
    return im


off = grade(raw("icon/north-body"))
on = halve(raw("icon/north-iconlit"))
glow = np.clip(lum(on) - lum(halve(raw("icon/north-body"))), 0, 255)
glow = glow + 0.35 * gaussian_filter(glow, 4.0)
C = arr(bright(off, 1.12, 1.10)).copy()
C[..., :3] += glow[..., None] * np.array((0.16, 1.12, 0.24), dtype=np.float32)
C = pic(C)
v, u = np.where(arr(C)[..., 3] > 90)
s = max(np.ptp(u), np.ptp(v)) * 1.03
cx, cy = (u.min() + u.max()) / 2, (v.min() + v.max()) / 2
C = C.crop((int(cx - s / 2), int(cy - s / 2), int(cx + s / 2), int(cy + s / 2)))
out = Image.new("RGBA", (120, 64))
at = 0
for z, sharpen, light_ in ((64, 95, 1.05), (32, 95, 1.10), (16, 60, 1.15), (8, 60, 1.15)):
    m = C.resize((z, z), Image.LANCZOS)
    q = m.getchannel("A")
    m = ImageEnhance.Brightness(
        m.convert("RGB").filter(ImageFilter.UnsharpMask(0.8, sharpen, 0))
    ).enhance(light_)
    m.putalpha(q)
    out.paste(m, (at, 0))
    at += z
out.save(f"{gdir}/icon.png", optimize=True)
with open(f"{repo}/mods/mac-level-gauge/prototypes/sprites.lua", "w") as f:
    f.write(
        "-- Written by art/pack_gauge.py. Sizes and shifts of the sheets in graphics/.\nreturn {\n"
    )
    for k, m in meta.items():
        f.write(
            f'  ["{k}"] = {{ width = {m["width"]}, height = {m["height"]}, frame_count = {m["frame_count"]}, line_length = {m["line_length"]}, scale = {m["scale"]:g}, shift = {{ {m["shift"][0]:.5f}, {m["shift"][1]:.5f} }} }},\n'
        )
    f.write("}\n")
