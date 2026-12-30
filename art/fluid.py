"""Looping particle simulation of the jet, its splash and the foam it leaves. Greyscale + alpha, tinted per fluid in game."""

import numpy as np, sys, math
from PIL import Image
from scipy.ndimage import gaussian_filter as G

NF = 32
T = NF / 30.0
PX = 64
SS = 2
N = 7
C = N * PX * SS
R = np.random.default_rng(11)
# the lip of the spout, from outfall.py, and how that direction stretches depth
D0 = sys.argv[1].split(":")[0]
RT = math.sqrt(2)
FF, LF = (RT, 1.0) if D0 in ("north", "south") else (1.0, RT)
if D0 == "icon":
    FF = LF = 1.12
NS = FF > 1.2 or D0 == "icon"
YN, ZN, HW = (1.47 if NS else 1.68) * FF, 0.245, (0.66 if NS else 0.74) - 0.015
OFF = 0 if D0 == "icon" else 0.5 * FF
B = 0.25
SB, CB = math.sin(B), math.cos(B)
WL = -0.42
V0 = 0.95
GR = 3.4
RAD = 0.045
if D0 == "icon":
    WL, YN, HW, V0 = -0.16, 1.42 * FF, 0.685, 0.7
DRIFT = 0.10
if D0 == "north":
    V0, DRIFT = 1.15, 0.60  # carry the splash out from behind the machine
VIEWS = {"north": (0, 45), "west": (90, 45), "south": (180, 45), "east": (270, 45)}


def view(d):
    a, p = VIEWS[d]
    a = math.radians(a)
    c, s = math.cos(a), math.sin(a)
    return (c, -s, s, c), (math.sin(math.radians(p)), math.cos(math.radians(p)))


def world(d, x, y):
    (a, b, c, e), _ = view(d)
    y = y + OFF
    return a * x + b * y, c * x + e * y


def proj(d, x, y, z):
    X, Y = world(d, x, y)
    _, (ky, kz) = view(d)
    oz = 0.2 * kz if d == "icon" else 0
    return (X + N / 2) * PX * SS, (N / 2 - (Y * ky + z * kz) + oz) * PX * SS


def splat(px, py, w, sig):
    im = np.zeros((C, C))
    fx, fy = np.floor(px - 0.5).astype(int), np.floor(py - 0.5).astype(int)
    u, v = px - 0.5 - fx, py - 0.5 - fy
    for i, j, k in (
        (0, 0, (1 - u) * (1 - v)),
        (1, 0, u * (1 - v)),
        (0, 1, (1 - u) * v),
        (1, 1, u * v),
    ):
        xi, yi = fx + i, fy + j
        ok = (xi >= 0) & (xi < C) & (yi >= 0) & (yi < C)
        np.add.at(im, (yi[ok], xi[ok]), (w * k)[ok])
    return G(im, sig)


# jet: strands of water, each a bundle of particles with its own offset, speed and rhythm
nS = 420
nP = 300
a_ = HW * np.clip((2 * R.random(nS) - 1) + 0.03 * R.standard_normal(nS), -1, 1)
b_ = RAD * (2 * R.random(nS) - 1) * np.sqrt(1 - 0.5 * (a_ / HW) ** 4)
r = RAD * np.abs(b_ / RAD)
sv = V0 * (1 + 0.10 * R.standard_normal(nS) - 0.16 * (r / RAD) ** 2)
sp = R.random(nS) * T
sl = 0.45 + 0.5 * R.random(nS)
k = lambda a: np.repeat(a, nP)
M = nS * nP
jx = k(a_) + 0.014 * R.standard_normal(M)
q = k(b_) + 0.014 * R.standard_normal(M)
jy = YN + q * SB
jz = ZN + q * CB
jv = k(sv)
vy = jv * CB
vz = -jv * SB
jdx = 0.16 * k(a_) / HW + k(0.09 * R.standard_normal(nS)) + 0.03 * R.standard_normal(M)
vz = vz + 0.10 * q / RAD
jp = (k(sp) + k(sl) * T * R.random(M)) % T
jT = (vz + np.sqrt(vz**2 + 2 * GR * (jz - WL))) / GR
land_x = jx + jdx * jT
land_y = jy + vy * jT
cy = float(np.median(land_y))
# droplets thrown up where the jet lands
nd = 330
i = R.integers(0, M, nd)
dx0, dy0 = land_x[i], land_y[i]
a = 2 * np.pi * R.random(nd)
s = 0.22 + 0.62 * R.random(nd) ** 1.6
dvx, dvy, dvz = (
    s * np.cos(a) * 1.25,
    s * np.sin(a) * 0.9 + 0.32,
    0.5 + 0.85 * R.random(nd),
)
dp = R.random(nd) * T
dT = 2 * dvz / GR
dw = 0.35 + 1.0 * R.random(nd) ** 2
# foam drifting outwards on the surface
nf = 120000
cl = 560
ci = R.integers(0, cl, nf)
j = R.integers(0, M, cl)
ca = 2 * np.pi * R.random(cl)
cs = 0.16 + 0.46 * R.random(cl)
cp = R.random(cl) * T
cL = 0.7 + 1.1 * R.random(cl)
cr = 0.035 + 0.085 * R.random(cl)
fa = 2 * np.pi * R.random(nf)
fr = np.where(
    R.random(nf) < 0.42, 0.86 + 0.10 * R.standard_normal(nf), np.sqrt(R.random(nf))
) * (
    1
    + 0.30 * np.sin(2 * fa + 6.3 * R.random(cl)[ci])
    + 0.22 * np.sin(3 * fa + 6.3 * R.random(cl)[ci])
    + 0.12 * np.sin(5 * fa + 6.3 * R.random(cl)[ci])
)
# brightness belongs to the particle, so streaks and pulses travel with the flow
_lo = np.interp(a_ / HW, np.linspace(-1, 1, 31), R.random(31))
br = k(0.40 + 0.26 * R.random(nS) ** 1.2 + 0.28 * _lo) * (
    0.74 + 0.26 * np.sin(2 * np.pi * (2 * jp / T + k(2.2 * _lo + 0.35 * R.random(nS))))
)


def frame(d, t):
    out = {}
    age = (t - jp) % T
    ok = age < jT
    x, y, z = jx + jdx * age, jy + vy * age, jz + vz * age - 0.5 * GR * age**2
    _, Y = world(d, x, y)
    near = np.exp(
        7.0 * ((z - ZN) - (Y - Y[ok].mean()) * 0.8)
    )  # nearest to the camera dominates
    px, py = proj(d, x, y, z)
    D = splat(px[ok], py[ok], np.ones(ok.sum()), 1.15 * SS)
    D /= np.percentile(D[D > D.max() * 0.02], 60)
    W = splat(px[ok], py[ok], near[ok], 0.95 * SS)
    Bq = splat(px[ok], py[ok], (near * br)[ok], 0.95 * SS)
    Bq = Bq / np.maximum(W, W.max() * 1e-5)
    al = np.clip(1 - np.exp(-6.5 * D**1.15), 0, 1) * (0.96)
    h = G(np.minimum(D, 1.6), 2.2 * SS)
    rel = (np.gradient(h, axis=1) * 0.8 + np.gradient(h, axis=0)) * 7
    new = np.clip(1 - age / 0.16, 0, 1)
    lip = splat(px[ok], py[ok], (near * new)[ok], 1.6 * SS) / np.maximum(
        G(W, 1.3 * SS), W.max() * 1e-5
    )
    rel = rel * np.clip(1 - 1.6 * lip, 0, 1)
    lum = 0.10 + 0.86 * Bq + np.clip(rel, -0.10, 0.12)
    lum = lum + 0.8 * (lum - G(lum, 2.2 * SS))
    churn = np.clip((WL + 0.17 - z) / 0.17, 0, 1)
    Cn = splat(px[ok], py[ok], (near * churn)[ok], 2.0 * SS) / np.maximum(
        G(W, 1.75 * SS), W.max() * 1e-5
    )
    lum = lum + 0.30 * np.clip(Cn, 0, 1)
    age = (t - dp) % T
    ok = age < dT
    Sp = np.zeros((C, C))
    for g in (0, 0.35, 0.7):  # short motion blur
        ag = age - g / 30.0
        px, py = proj(d, dx0 + dvx * ag, dy0 + dvy * ag, WL + dvz * ag - 0.5 * GR * ag**2)
        Sp += splat(px[ok], py[ok], dw[ok] * (1 - (age / dT)[ok] * 0.6), 0.55 * SS)
    sa = np.clip(Sp * 2.6, 0, 1) * 0.9
    lum = 0.26 + 0.74 * np.clip(lum, 0, 1)
    sa = sa * (1 - 0.75 * al)
    A = 1 - (1 - al) * (1 - sa)
    L = (np.clip(lum, 0.2, 1) * al * (1 - sa) + 0.98 * sa) / np.maximum(A, 1e-4)
    out["jet"] = (np.clip(L, 0.14, 1), np.clip(A, 0, 1))
    F = np.zeros((C, C))
    for g in range(2):
        age = (t - cp) % T + g * T
        u = np.minimum(age / cL, 1)
        ok = (u < 1)[ci]
        e = 1 - np.exp(-2.2 * age)
        X = land_x[j] * 1.1 + np.cos(ca) * cs * e * 1.2
        Y = land_y[j] + np.sin(ca) * cs * e + DRIFT * e
        rad = cr * (1 + 1.9 * u)
        x = X[ci] + rad[ci] * fr * np.cos(fa)
        y = Y[ci] + rad[ci] * fr * np.sin(fa) * 0.85
        w = ((1 - u) ** 1.2 * np.minimum(1, age * 10))[ci]
        ok &= y > YN - 0.25
        px, py = proj(d, x, y, np.full_like(x, WL))
        F += splat(px[ok], py[ok], w[ok], 0.9 * SS)
    F /= np.percentile(F[F > F.max() * 0.03], 72)
    FA = np.clip(1 - np.exp(-1.15 * F**1.7), 0, 1)
    FA = np.clip(FA * 0.9 + 0.25 * (FA - G(FA, 2 * SS)), 0, 0.92)
    h = G(F, 0.8 * SS) - G(F, 3 * SS)
    out["foam"] = (np.clip(0.74 + 0.30 * h, 0.45, 1), FA)
    return out


def img(L, A):
    a = np.zeros((C, C, 4))
    a[..., :3] = L[..., None] * A[..., None]
    a[..., 3] = A
    b = a.reshape(C // SS, SS, C // SS, SS, 4).mean((1, 3))
    al = b[..., 3:]
    b[..., :3] = np.where(al > 1e-4, b[..., :3] / np.maximum(al, 1e-4), b[..., :3])
    return Image.fromarray((np.clip(b, 0, 1) * 255 + 0.5).astype("uint8"), "RGBA")


if __name__ == "__main__":
    d, o, fs = sys.argv[1:4]
    if ":" in d:
        d, a, p = d.split(":")
        VIEWS[d] = (float(a), float(p))
    for f in range(NF) if fs == "all" else map(int, fs.split(",")):
        for n, (L, A) in frame(d, f / 30.0).items():
            img(L, A).save(f"{o}/{d}-{n}-{f:02d}.png")
    print(d, "lands at", round(cy, 3))
