"""Modeling tools: a model made of parts, and the paths to build them along."""

import math
import random
from collections.abc import Callable, Iterable, Sequence
from itertools import pairwise
from typing import Any, Final

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

from mac_tweaks_art.layout import View
from mac_tweaks_art.materials import Materials

Point = Any  # a Vector, or three numbers that make one
Object = Any

FORWARD: Final = (0, 1, 0)
BACK: Final = (0, -1, 0)
UP: Final = (0, 0, 1)

SHARP: Final = 35  # degrees between two faces that make their edge a hard one


def curve(controls: Sequence[Point], steps: int = 14) -> list[Vector]:
    """Catmull-Rom through control points, for cables and thin pipes."""
    points = [Vector(c) for c in controls]
    points = [points[0] * 2 - points[1], *points, points[-1] * 2 - points[-2]]
    path = []
    for a, b, c, d in zip(points, points[1:], points[2:], points[3:], strict=False):
        for i in range(steps):
            t = i / steps
            path.append(
                0.5
                * (
                    (2 * b)
                    + (c - a) * t
                    + (2 * a - 5 * b + 4 * c - d) * t * t
                    + (3 * b - a - 3 * c + d) * t**3
                )
            )
    return [*path, points[-2]]


def elbowed(controls: Sequence[Point], radius: float, steps: int = 8) -> list[Vector]:
    """Straight runs joined by tight bends."""
    points = [Vector(c) for c in controls]
    path = [points[0]]
    for a, b, c in zip(points, points[1:], points[2:], strict=False):
        start = b + (a - b).normalized() * radius
        end = b + (c - b).normalized() * radius
        for k in range(steps + 1):
            t = k / steps
            path.append(start * (1 - t) ** 2 + b * 2 * t * (1 - t) + end * t * t)
    return [*path, points[-1]]


def ring(
    center: Point,
    radius: float,
    z: float,
    start: float = 0.0,
    end: float = 2 * math.pi,
    steps: int = 48,
) -> list[Vector]:
    """Points around the vertical through a center, clockwise from +Y."""
    angles = [start + (end - start) * i / steps for i in range(steps + 1)]
    return [
        Vector(center) + Vector((math.sin(a) * radius, math.cos(a) * radius, z))
        for a in angles
    ]


def frame(direction: Point) -> tuple[Vector, Vector, Vector]:
    """A direction and two more at right angles to it, all of length one."""
    d = Vector(direction).normalized()
    u = Vector((1, 0, 0)) if abs(d.x) < 0.9 else Vector((0, 1, 0))
    u = (u - d * u.dot(d)).normalized()
    return d, u, d.cross(u)


def _tube(rings: Iterable[Iterable[Point]], closed: bool) -> tuple[Any, list[list[Any]]]:
    """Joins rings of as many points each; if closed, also the last to the first."""
    mesh = bmesh.new()
    vertices = [[mesh.verts.new(p) for p in points] for points in rings]
    n = len(vertices[0])

    joints = list(pairwise(vertices))
    if closed:
        joints.append((vertices[-1], vertices[0]))
    for a, b in joints:
        for i in range(n):
            mesh.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    return mesh, vertices


def _dent(mesh: Any) -> None:
    """Dents and settles a mesh; the same everywhere, so joints stay closed."""
    for v in mesh.verts:
        v.co += (
            noise.noise_vector(v.co * 1.7) * 0.011
            + noise.noise_vector(v.co * 5.3 + Vector((7, 3, 1))) * 0.005
        )


class Model:
    """A machine under construction. Whatever is built joins the current part.

    Attributes:
        view: How the model is stretched.
        materials: The materials by name.
        root: The object that all others hang from.
        meshes: Everything that can be seen, in the order it was built.
        dice: Decides what has come loose over the years.
    """

    def __init__(self, view: View, materials: Materials, *, pristine: set[str]) -> None:
        """Starts an empty model.

        Args:
            view: How to stretch it.
            materials: The materials by name.
            pristine: The parts that are not dented.
        """
        self.view = view
        self.materials = materials
        self.meshes: list[Object] = []
        self.dice = random.Random(11)
        # Every layer is rendered on its own, and all of them need the same dents.
        noise.seed_set(11)
        self._pristine = pristine
        self._part = ""
        self.root = self._link(bpy.data.objects.new("root", None))

    def begin(self, part: str) -> None:
        """Makes a part the current one."""
        self._part = part

    def place(self, x: float, y: float, z: float) -> Vector:
        """The point in the stretched model for a position in tiles."""
        return Vector((x * self.view.across, y * self.view.along, z))

    def _link(self, item: Object) -> Object:
        bpy.context.scene.collection.objects.link(item)
        return item

    def pivot(self, location: Point) -> Object:
        """An invisible object that others can hang from, to move with it."""
        item = self._link(bpy.data.objects.new("pivot", None))
        item["part"] = self._part
        item.parent = self.root
        item.location = location
        return item

    def adopt(self, data: Any, material: str, parent: Object | None = None) -> Object:
        """Adds a finished mesh as it is."""
        data.materials.append(self.materials[material])
        item = self._link(bpy.data.objects.new("mesh", data))
        item.parent = parent or self.root
        item["part"] = self._part
        self.meshes.append(item)
        return item

    def _add(
        self,
        mesh: Any,
        material: str,
        parent: Object | None,
        bevel: float,
        sharp: float = SHARP,
    ) -> Object:
        """Dents and shades a mesh, rounds its edges and adds it."""
        if parent is None and self._part not in self._pristine:
            _dent(mesh)

        bmesh.ops.recalc_face_normals(mesh, faces=mesh.faces)
        for face in mesh.faces:
            face.smooth = True
        for edge in mesh.edges:
            if len(edge.link_faces) == 2 and edge.calc_face_angle(0) > math.radians(
                sharp
            ):
                edge.smooth = False

        data = bpy.data.meshes.new("mesh")
        mesh.to_mesh(data)
        mesh.free()
        item = self.adopt(data, material, parent)
        if bevel:
            rounded = item.modifiers.new("bevel", "BEVEL")
            rounded.width = bevel
            rounded.segments = 3
            rounded.limit_method = "ANGLE"
            rounded.angle_limit = math.radians(sharp)
            item.modifiers.new("normals", "WEIGHTED_NORMAL").keep_sharp = False
        return item

    def loft(
        self,
        rings: Iterable[Iterable[Point]],
        material: str,
        *,
        closed: bool = False,
        caps: bool = True,
        bevel: float = 0.0,
        parent: Object | None = None,
        sharp: float = SHARP,
    ) -> Object:
        """A skin over rings of as many points each, with a cap at either end."""
        mesh, vertices = _tube(rings, closed)
        if caps and not closed:
            mesh.faces.new(vertices[0][::-1])
            mesh.faces.new(vertices[-1])
        return self._add(mesh, material, parent, bevel, sharp)

    def lathe(
        self,
        profile: Iterable[tuple[float, float]],
        material: str,
        at: Point = (0, 0, 0),
        axis: Point = FORWARD,
        segments: int = 56,
        parent: Object | None = None,
        *,
        bevel: float = 0.0,
        closed: bool = False,
    ) -> Object:
        """Revolves (distance along axis, radius) pairs."""
        d, u, v = frame(axis)
        turns = [2 * math.pi * i / segments for i in range(segments)]
        rings = [
            [Vector(at) + d * t + (u * math.cos(a) + v * math.sin(a)) * r for a in turns]
            for t, r in profile
        ]
        return self.loft(rings, material, closed=closed, bevel=bevel, parent=parent)

    def sweep(
        self,
        path: Iterable[Point],
        radius: float | Callable[[float], float],
        material: str,
        segments: int = 20,
        parent: Object | None = None,
        *,
        caps: bool = True,
    ) -> Object:
        """A tube along a path; the radius is a number or a function of 0..1."""
        points = [Vector(p) for p in path]
        lengths = [0.0]
        for a, b in pairwise(points):
            lengths.append(lengths[-1] + (b - a).length)

        turns = [2 * math.pi * k / segments for k in range(segments)]
        rings = []
        _, u, _ = frame(points[1] - points[0])
        for i, p in enumerate(points):
            d = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
            u = (u - d * u.dot(d)).normalized()
            w = d.cross(u)
            r = radius(lengths[i] / lengths[-1]) if callable(radius) else radius
            rings.append([p + u * math.cos(a) * r + w * math.sin(a) * r for a in turns])
        return self.loft(rings, material, caps=caps, parent=parent)

    def arc(
        self,
        profile: Sequence[tuple[float, float]],
        material: str,
        at: Point,
        start: float,
        end: float,
        segments: int = 72,
        bevel: float = 0.0,
    ) -> Object:
        """A ring about the vertical with a gap, from a loop of (height, radius) pairs."""
        angles = [start + (end - start) * i / segments for i in range(segments + 1)]
        mesh, vertices = _tube(
            (
                [
                    Vector(at) + Vector((math.sin(a) * r, math.cos(a) * r, z))
                    for z, r in profile
                ]
                for a in angles
            ),
            closed=False,
        )
        mesh.faces.new(vertices[0])
        mesh.faces.new(vertices[-1][::-1])
        return self._add(mesh, material, None, bevel)

    def box(
        self,
        center: Point,
        size: tuple[float, float, float],
        material: str,
        rotation: Matrix | None = None,
        bevel: float = 0.012,
        parent: Object | None = None,
    ) -> Object:
        """A box with rounded edges."""
        mesh = bmesh.new()
        bmesh.ops.create_cube(mesh, size=1)
        mesh.transform(Matrix.Diagonal((*size, 1)))
        if rotation:
            mesh.transform(rotation.to_4x4())
        mesh.transform(Matrix.Translation(center))
        return self._add(mesh, material, parent, bevel)

    def beam(
        self,
        start: Point,
        end: Point,
        width: float,
        height: float,
        material: str,
        *,
        bevel: float = 0.008,
    ) -> Object:
        """A box from one point to another."""
        a, b = Vector(start), Vector(end)
        d = b - a
        rotation = d.to_track_quat("Y", "Z").to_matrix()
        return self.box((a + b) / 2, (width, d.length, height), material, rotation, bevel)

    def bolts(
        self,
        at: Point,
        axis: Point,
        radius: float,
        count: int,
        material: str = "steel",
        size: float = 0.02,
        height: float = 0.022,
        *,
        parent: Object | None = None,
    ) -> None:
        """A circle of bolts on washers. Large circles have lost a few of theirs."""
        _, u, v = frame(axis)
        washers = "iron" if parent else "dark"
        for i in range(count):
            lost = self.dice.random() < 0.09
            wear = 1.0 if parent else self.dice.uniform(0.86, 1.14)
            if lost and count > 6 and parent is None:
                continue
            t = 2 * math.pi * i / count
            p = Vector(at) + (u * math.cos(t) + v * math.sin(t)) * radius
            washer = [(-0.01, size * 1.25), (0.003, size * 1.25)]
            head = [(0, size * wear), (height * 0.7, size * wear), (height, size * 0.7)]
            self.lathe(washer, washers, p, axis, 12, parent)
            self.lathe(head, material, p, axis, 6, parent)

    def bolt(
        self,
        at: Point,
        axis: Point,
        material: str = "steel",
        size: float = 0.018,
        height: float = 0.022,
        *,
        parent: Object | None = None,
    ) -> None:
        """A single bolt on its washer."""
        self.bolts(at, axis, 0, 1, material, size, height, parent=parent)

    def leds(self, center: Point, along: Point, out: Point) -> None:
        """A lamp strip: dark bezel with three lenses."""
        gap = 0.085
        c, a, o = Vector(center), Vector(along).normalized(), Vector(out).normalized()
        rotation = Matrix((a, a.cross(o), o)).transposed()
        self.box(c, (gap * 3 + 0.05, 0.10, 0.04), "dark", rotation)
        for i in (-1, 0, 1):
            lens = c + a * i * gap + o * 0.022
            self.box(lens, (0.058, 0.050, 0.022), "led", rotation)

    def patch(
        self,
        center: Point,
        size: tuple[float, float],
        material: str,
        turn: float,
    ) -> None:
        """A plate bolted over a hole in a floor, turned by a few degrees."""
        width, length = size
        thickness = 0.018
        a = math.radians(turn)
        n, u, v = Vector(UP), Vector((1, 0, 0)), Vector((0, 1, 0))
        u, v = u * math.cos(a) + v * math.sin(a), v * math.cos(a) - u * math.sin(a)
        self.box(
            Vector(center) + n * thickness * 0.5,
            (width, length, thickness),
            material,
            Matrix((u, v, n)).transposed(),
            0.006,
        )
        top = Vector(center) + n * thickness
        for i in (-1, 1):
            for j in (-1, 1):
                at = top + u * i * (width / 2 - 0.03) + v * j * (length / 2 - 0.03)
                self.bolt(at, n, "dark", 0.015, 0.014)

    def weld(self, path: Iterable[Point], radius: float = 0.013) -> None:
        """A lumpy bead."""
        wobble_offset = self.dice.random() * 9

        def lumpy(s: float) -> float:
            return radius * (
                1 + 0.45 * noise.noise(Vector((s * 46 + wobble_offset, wobble_offset, 0)))
            )

        self.sweep(path, lumpy, "dark", 7)

    def hose(
        self, path: Iterable[Point], radius: float, material: str, ribs: int
    ) -> None:
        """A ribbed hose."""

        def ribbed(s: float) -> float:
            return radius * (1 + 0.13 * abs(math.sin(math.pi * ribs * s)) ** 0.6)

        self.sweep(path, ribbed, material)
