"""Scene 2: from a column of text values, to an index for each, to a vector for each."""

import math

from common import (
    BREAK,
    HI,
    HOUSES,
    INDEX,
    KEY_COLORS,
    MONO,
    NOTE,
    PLANE_ORIGIN,
    PLANE_VECS,
    UNK,
    VALUES,
    VideoScene,
    caption,
    description_card,
    difference,
    put_left,
    vector_plane,
)
from manim import (
    DOWN,
    LEFT,
    RIGHT,
    UP,
    Angle,
    Arrow,
    Create,
    FadeIn,
    FadeOut,
    Indicate,
    Line,
    ReplacementTransform,
    Text,
    Transform,
    VGroup,
    LaggedStart,
)
import numpy as np


class WordsAsVectors(VideoScene):
    """A column of text values gets an index each, the index fails, and a vector takes its place."""

    def build(self) -> None:
        """Scene 2: a column of text values, an index for each, why that fails, and the vector idea."""
        row_h, top = 0.5, 2.5

        self.block()  # Block 1: Start simpler: a column with a few fixed values [cues 74f8a53e words fe88baaa]
        # Scenes are independent: the card is drawn again here, as in scene 1.
        description = description_card().move_to((-3.4, -1.3, 0))
        self.play(FadeIn(description))
        self.play(description.animate.scale(0.7).move_to((0, 3.3, 0)))
        cap = caption("Start simpler: a column that takes only a few fixed values.")
        self.play(FadeIn(cap))
        self.hold(12)

        self.block()  # Block 2: Eight houses, repeated values [cues 16a38649 words 363c809c]
        head_house = put_left(Text("house", font=MONO, font_size=24, color=NOTE), -6.2, top + 0.6)
        head_value = put_left(Text("front view", font=MONO, font_size=24, color=NOTE), -4.2, top + 0.6)
        names = [
            put_left(Text(f"house {i + 1}", font=MONO, font_size=24, color=NOTE), -6.2, top - i * row_h)
            for i in range(len(HOUSES))
        ]
        values = [
            put_left(Text(v, font=MONO, font_size=26, color=KEY_COLORS[v]), -4.2, top - i * row_h)
            for i, v in enumerate(HOUSES)
        ]
        self.play(FadeOut(description), FadeIn(head_house), FadeIn(head_value), run_time=0.5)
        self.play(
            LaggedStart(*[FadeIn(VGroup(n, v)) for n, v in zip(names, values, strict=True)], lag_ratio=0.15),
            run_time=1.2,
        )
        repeats = [t for v, t in zip(HOUSES, values, strict=True) if HOUSES.count(v) > 1]
        self.play(
            *[Indicate(t, color=HI) for t in repeats],
            Transform(cap, caption("Many houses share the same value.")),
            run_time=0.8,
        )
        self.hold(2)

        self.block()  # Block 3: Collect the unique values [cues 31472d46 words f68f0abd]
        self.play(FadeOut(cap))
        unique_x, unique_dy = 1.0, 0.7
        head_unique = put_left(Text("unique values", font=MONO, font_size=24, color=NOTE), unique_x, top + 0.6)
        self.play(FadeIn(head_unique))
        slots: dict[str, Text] = {}
        for v, t in zip(HOUSES, values, strict=True):
            slot = t.copy()
            y = top - VALUES.index(v) * unique_dy
            self.play(slot.animate.move_to((unique_x, y, 0), aligned_edge=LEFT), run_time=0.4)
            if v in slots:
                self.play(FadeOut(slot), run_time=0.2)  # a repeat: it joins the value that is already there
            else:
                slots[v] = slot
        self.hold(5)

        self.block()  # Block 4: Give each key an index [cues 143b6335 words 9b7ac02b]
        head_index = put_left(Text("index", font=MONO, font_size=24, color=NOTE), 4.6, top + 0.6)
        indexes = {
            v: put_left(Text(str(INDEX[v]), font=MONO, font_size=30, color=HI), 4.6, top - INDEX[v] * unique_dy)
            for v in VALUES
        }
        cap = caption("Give each one an index: 0, 1, 2 ... in order.")
        self.play(FadeIn(head_index), LaggedStart(*[FadeIn(indexes[v]) for v in VALUES], lag_ratio=0.3), FadeIn(cap))
        self.hold(4)

        self.block()  # Block 5: A key for the unknown [cues b60f311f words 001f1b9b]
        unk_y = top - len(VALUES) * unique_dy
        self.play(Transform(cap, caption("What if a house shows up with a view we have never seen?")))
        newcomer = put_left(Text("lake front", font=MONO, font_size=22, color=NOTE), unique_x, unk_y - 0.9)
        self.play(FadeIn(newcomer))
        self.hold(1)
        unk = put_left(Text(UNK, font=MONO, font_size=26, color=KEY_COLORS[UNK]), unique_x, unk_y)
        unk_index = put_left(Text(str(INDEX[UNK]), font=MONO, font_size=30, color=HI), 4.6, unk_y)
        self.play(
            FadeIn(unk),
            FadeIn(unk_index),
            Transform(cap, caption("Keep one extra key for anything unknown: [UNK].", HI)),
        )
        pointer = Arrow(newcomer.get_top() + UP * 0.05, unk.get_bottom() + DOWN * 0.05, buff=0, color=NOTE)
        self.play(Create(pointer))
        self.hold(3)
        self.play(FadeOut(newcomer), FadeOut(pointer))

        self.block()  # Block 6: Why the index alone is not enough [cues 5319c7ba words 8a80f413]
        as_indexes = [
            put_left(Text(str(INDEX[v]), font=MONO, font_size=26, color=HI), -4.2, top - i * row_h)
            for i, v in enumerate(HOUSES)
        ]
        self.play(
            *[ReplacementTransform(t, n) for t, n in zip(values, as_indexes, strict=True)],
            Transform(head_value, put_left(Text("front view", font=MONO, font_size=24, color=NOTE), -4.2, top + 0.6)),
        )
        self.play(Transform(cap, caption("Every value is a number now. Could the model just use the index?")))
        self.hold(4)
        self.play(FadeOut(*[m for m in self.mobjects if m is not cap]))
        lines = VGroup(difference("river front", "ocean front"), difference("mountain", "playground"))
        lines.arrange(DOWN, buff=0.8).move_to((0, 0.6, 0))
        self.play(FadeIn(lines[0]))
        self.play(FadeIn(lines[1]))
        self.play(
            Transform(cap, caption("The same difference, 2, but it means nothing. An index is only a name.", BREAK))
        )
        self.hold(8)
        self.play(
            FadeOut(lines),
            Transform(cap, caption("One number is not enough. What if each value is its own dimension?")),
        )
        self.hold(1.5)

        self.block()  # Block 7: What if each value is a vector? [cues 586f937b words 0d2ec507]
        plane = vector_plane()
        self.play(
            Create(plane.axes), Transform(cap, caption("What if each word is a vector in a multidimensional space?"))
        )
        for v in ("river front", "ocean front", "mountain", "playground"):
            self.play(Create(plane.arrows[v]), FadeIn(plane.labels[v]), run_time=1.0)
            self.hold(1)
        o = np.array(PLANE_ORIGIN)

        def unit(v: str) -> Line:
            """Draws a short line along a vector, as the base for an angle arc.

            Args:
                v: The value whose vector to follow.

            Returns:
                A line of length 1 from the origin along the vector.
            """
            deg = math.radians(PLANE_VECS[v][0])
            return Line(o, o + np.array([math.cos(deg), math.sin(deg), 0.0]))

        def polar(deg: float, r: float) -> np.ndarray:
            """Finds a point at an angle and distance from the origin of the plane.

            Args:
                deg: The angle in degrees.
                r: The distance.

            Returns:
                The point.
            """
            return o + r * np.array([math.cos(math.radians(deg)), math.sin(math.radians(deg)), 0.0])

        close = Angle(unit("ocean front"), unit("river front"), radius=2.2, color=HI, other_angle=False)
        far = Angle(unit("playground"), unit("mountain"), radius=1.1, color=HI, other_angle=False)
        close_label = Text("close", font_size=22, color=HI).move_to(polar(39, 2.75))
        far_label = Text("far", font_size=22, color=HI).move_to(polar(66, 2.1))
        self.play(Create(close), FadeIn(close_label))
        self.play(Create(far), FadeIn(far_label))
        self.hold(4)
