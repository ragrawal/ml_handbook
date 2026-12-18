"""Splash screen for the "Unboxing ML" channel: a 3D polyhedron unfolds, then the name appears.

About 8.5 seconds in four stages:

    1. 0.0 - 1.5 s  collapsed core: a tight cluster of polyhedra, spinning slowly, core pulsing
    2. 1.5 - 4.0 s  unfolding: the shells expand and counter-rotate, struts stretch between them
    3. 4.0 - 5.5 s  lock: the shells land aligned, a ring pulses, the camera levels, the cage
                    slides left
    4. 5.5 - 8.0 s  title reveal and hold, then a 0.5 s fade out

How it works: one ValueTracker, `expand`, goes from 0 to 1 and drives the size and the spin of
every shell. All shapes are rebuilt from their vertices on every frame, so the struts always
meet the shells. The spins are whole turns, so every shell ends exactly aligned. The slow
ambient rotation is a yaw of the assembly about its own centre, which keeps the sideways shift
clean. The title is pinned to the screen, so the 3D camera never skews it.

Preview (480p, fast) and production (1080p, 60 fps), from the repo root:

    uv run --group animations manim -pql --media_dir build/video/channel/splash/media \
        scenes/channel/splash/unboxing_ml_intro.py UnboxingMLIntro
    uv run --group animations manim -pqh --media_dir build/video/channel/splash/media \
        scenes/channel/splash/unboxing_ml_intro.py UnboxingMLIntro

The animation has no sound. Add a short sting in the video editor.
"""

import math
from collections.abc import Callable
from typing import NamedTuple

import numpy as np
from manim import (
    DEGREES,
    DOWN,
    LEFT,
    OUT,
    PI,
    RIGHT,
    UP,
    WHITE,
    Circle,
    Dodecahedron,
    FadeIn,
    FadeOut,
    GrowFromEdge,
    Icosahedron,
    Line,
    ManimColor,
    Octahedron,
    Polygon,
    Polyhedron,
    Text,
    ThreeDScene,
    ValueTracker,
    VGroup,
    always_redraw,
    config,
    interpolate_color,
    rotation_matrix,
    rush_from,
    smooth,
)

BG = "#070B14"
CYAN = ManimColor("#00E5FF")
TEAL = ManimColor("#1DE9B6")
GOLD = ManimColor("#FFD54F")
FACET = ManimColor("#0D1B2A")
FONT = "Montserrat"  # installed here; Pango falls back to a default sans-serif if it is missing

config.background_color = ManimColor(BG)

# Collapsed size / final size of each shell, as circumradius.
CORE_R = (0.8 * 0.3, 0.8)
MID_R = (1.35 * 0.25, 1.35)
OUTER_R = (2.0 * 0.15, 2.0)
SAT_R = (0.3, 2.35)  # distance of the satellites from the centre
SAT_SIZE = 0.22
YAW_RATE = 0.22  # radians per second of ambient rotation
PULSE_HZ = 0.9  # core pulses per second
SHIFT_X = 3.2  # how far the cage slides left in stage 3
SAT_DIRECTIONS = [(1, 1, 1), (-1, 1, -1), (1, -1, -1), (-1, -1, 1), (0, 1, 0), (0, -1, 0)]


class Solid(NamedTuple):
    """A polyhedron reduced to numbers: unit-circumradius vertices, edges and faces."""

    verts: np.ndarray
    edges: list[tuple[int, int]]
    faces: list[list[int]]


def make_solid(kind: Callable[[], Polyhedron]) -> Solid:
    """Reads the vertices and faces of a Manim polyhedron.

    Args:
        kind: A Polyhedron class such as Icosahedron.

    Returns:
        The solid, scaled so that its vertices are at distance 1 from the centre.
    """
    poly = kind()
    verts = np.array(poly.vertex_coords, dtype=float)
    verts /= np.linalg.norm(verts, axis=1).max()
    faces = [list(face) for face in poly.faces_list]
    pairs = {(f[k], f[(k + 1) % len(f)]) for f in faces for k in range(len(f))}
    edges = sorted({(min(a, b), max(a, b)) for a, b in pairs})
    return Solid(verts, edges, faces)


ICO, DODECA, OCTA = make_solid(Icosahedron), make_solid(Dodecahedron), make_solid(Octahedron)


def lerp(pair: tuple[float, float], t: float) -> float:
    """Interpolates between a collapsed and a final value.

    Args:
        pair: The (collapsed, final) values.
        t: 0 for collapsed, 1 for final.

    Returns:
        The value at t.
    """
    return pair[0] + (pair[1] - pair[0]) * t


def place(
    solid: Solid,
    radius: float,
    turn: float,
    axis: np.ndarray,
    yaw: float,
    centre: np.ndarray,
    at: np.ndarray | None = None,
) -> np.ndarray:
    """Finds where the vertices of a solid are on screen.

    Args:
        solid: The solid.
        radius: Its circumradius.
        turn: How far it has spun about `axis`, in radians.
        axis: The spin axis.
        yaw: The ambient rotation of the whole assembly about the vertical axis.
        centre: Where the assembly is.
        at: Where the solid sits inside the assembly. The origin if None.

    Returns:
        An (n, 3) array of vertex positions.
    """
    local = radius * solid.verts @ rotation_matrix(turn, axis).T
    if at is not None:
        local = local + at
    return local @ rotation_matrix(yaw, OUT).T + centre


def wire(
    solid: Solid, pts: np.ndarray, edge: ManimColor, width: float, fill: ManimColor, fill_opacity: float, alpha: float
) -> VGroup:
    """Draws a solid as edges, with optional translucent faces.

    Args:
        solid: The solid.
        pts: Its vertex positions, from `place`.
        edge: The edge colour.
        width: The edge width.
        fill: The face colour.
        fill_opacity: The face opacity. Faces are skipped at 0.
        alpha: A fade multiplier from 0 to 1 for everything.

    Returns:
        A VGroup of faces and edges.
    """
    group = VGroup()
    if fill_opacity > 0:
        for face in solid.faces:
            group.add(Polygon(*pts[face], stroke_width=0, fill_color=fill, fill_opacity=fill_opacity * alpha))
    for i, j in solid.edges:
        group.add(Line(pts[i], pts[j], color=edge, stroke_width=width, stroke_opacity=alpha))
    return group


class UnboxingMLIntro(ThreeDScene):
    """The splash screen."""

    def build(self) -> VGroup:
        """Draws the whole 3D assembly for the current state of the trackers.

        Returns:
            Every shell, strut and ring, ready to show.
        """
        e, alpha = self.expand.get_value(), self.fade.get_value()
        yaw = YAW_RATE * self.time
        centre = np.array([-self.shift.get_value(), 0.0, 0.0])
        flash = self.flash.get_value()
        glow = math.sin(math.pi * flash)

        core = place(ICO, lerp(CORE_R, e), 2 * PI * e, OUT, yaw, centre)
        mid = place(DODECA, lerp(MID_R, e), -2 * PI * e, UP, yaw, centre)
        outer = place(ICO, lerp(OUTER_R, e), 2 * PI * e, RIGHT, yaw, centre)

        pulse = 0.30 + 0.12 * math.sin(2 * PI * PULSE_HZ * self.time)
        out_edge = interpolate_color(TEAL, WHITE, glow)
        group = VGroup(
            wire(DODECA, mid, CYAN, 2.0, FACET, 0.15, alpha),
            wire(ICO, outer, out_edge, 1.8 + 1.5 * glow, TEAL, 0.0, alpha),
            wire(ICO, core, WHITE, 1.5, CYAN, pulse, alpha),
        )

        # Struts: core vertex k to outer vertex k, and the core centre to each satellite.
        for a, b in zip(core, outer, strict=True):
            group.add(Line(a, b, color=CYAN, stroke_width=1.5, stroke_opacity=0.5 * alpha))
        for direction in SAT_DIRECTIONS:
            unit = np.array(direction, dtype=float) / np.linalg.norm(direction)
            sat_at = unit * lerp(SAT_R, e)
            sat = place(OCTA, SAT_SIZE, PI * e, UP, yaw, centre, at=sat_at)
            group.add(wire(OCTA, sat, WHITE, 1.0, GOLD, 0.8, alpha))
            group.add(Line(centre, sat.mean(axis=0), color=CYAN, stroke_width=1.5, stroke_opacity=0.5 * alpha))

        if 0 < flash < 1:  # the ring that pulses when the cage locks
            ring = Circle(radius=2.2 + 1.4 * flash, color=CYAN, stroke_width=3, stroke_opacity=(1 - flash) * alpha)
            group.add(ring.move_to(centre))
        return group

    def construct(self) -> None:
        """Plays the four stages."""
        self.expand = ValueTracker(0.0)  # 0 = collapsed, 1 = unfolded
        self.fade = ValueTracker(0.0)  # opacity of the whole 3D assembly
        self.shift = ValueTracker(0.0)  # how far the cage has slid left
        self.flash = ValueTracker(0.0)  # runs 0 to 1 while the cage locks
        self.set_camera_orientation(phi=70 * DEGREES, theta=-45 * DEGREES, zoom=1.05)
        self.add(always_redraw(self.build))

        # Stage 1: the collapsed core appears and spins.
        self.play(self.fade.animate.set_value(1.0), run_time=0.5, rate_func=smooth)
        self.wait(1.0)

        # Stage 2: unfold. rush_from starts fast and settles, so the shells seem to snap into place.
        self.play(self.expand.animate.set_value(1.0), run_time=2.5, rate_func=rush_from)

        # Stage 3: lock, level the camera, slide the cage left.
        self.move_camera(
            phi=75 * DEGREES,
            theta=-90 * DEGREES,
            run_time=1.5,
            added_anims=[self.flash.animate.set_value(1.0).build(), self.shift.animate.set_value(SHIFT_X).build()],
        )

        # Stage 4: title, pinned to the screen, then a final hold and a fade.
        title = Text("UNBOXING ML", font=FONT, weight="BOLD", font_size=54, color=WHITE)
        bar = Line(LEFT * 2.6, RIGHT * 2.6, color=CYAN, stroke_width=4)
        subtitle = Text("INTUITION BEYOND FORMULAS", font=FONT, font_size=20, color=TEAL)
        text = VGroup(title, bar, subtitle).arrange(DOWN, buff=0.22, aligned_edge=LEFT)
        bar.stretch_to_fit_width(title.width)
        text.to_edge(RIGHT, buff=1.1).shift(UP * 0.1)
        self.add_fixed_in_frame_mobjects(text)
        self.play(
            FadeIn(title, shift=UP * 0.25),
            GrowFromEdge(bar, LEFT),
            FadeIn(subtitle, shift=UP * 0.15),
            run_time=0.8,
            rate_func=smooth,
        )
        self.wait(1.7)
        self.play(self.fade.animate.set_value(0.0), FadeOut(text), run_time=0.5)
