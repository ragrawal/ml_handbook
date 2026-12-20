"""Scene 3: the vector idea has three open problems: scale, learning the vectors, and context."""

import math

import numpy as np
from common import (
    BREAK,
    HI,
    KEY_COLORS,
    MONO,
    NOTE,
    OK,
    VideoScene,
    caption,
    put_left,
    sentence,
    vector_plane,
)
from manim import (
    Animation,
    ManimColor,
    DOWN,
    RIGHT,
    UP,
    WHITE,
    Arrow,
    Create,
    Cross,
    ValueTracker,
    always_redraw,
    interpolate_color,
    FadeIn,
    FadeOut,
    LaggedStart,
    Rectangle,
    RoundedRectangle,
    Text,
    Transform,
    VGroup,
)

# Pieces printed by a WordPiece tokenizer (uncased) built on the all-mpnet-base-v2 vocab.txt, which is
# essentially BERT's vocabulary. Re-check with bert-base-uncased when it is available. A ## piece continues a word.
# "running" and "runners" are single tokens in this vocabulary, so a word like "ultrarunning" is needed to show a split.
PIECES = ["i", "like", "ultra", "##run", "##ning"]
FORMS = ["run", "running", "runs", "runner"]
PROBLEMS = ["1  Scale", "2  Learning the vectors", "3  One word, many meanings"]


def vector_chip(shades: tuple[float, float, float], color: object) -> VGroup:
    """Draws a small vector as three cells whose fill shows the numbers.

    Args:
        shades: The fill opacity of the three cells (illustrative, not real numbers).
        color: The cell colour.

    Returns:
        A row of three squares.
    """
    cells = [Rectangle(width=0.4, height=0.4, color=color, fill_opacity=s) for s in shades]  # type: ignore[arg-type]
    return VGroup(*cells).arrange(buff=0)


class Challenges(VideoScene):
    """Three problems with the vector idea: scale, learning the vectors and context."""

    fade_out = True

    def build(self) -> None:
        """Scene 3: three problems with the vector idea, then the hook to video 2."""
        # The map of the whole scene: a row along the top. The problem being talked about is yellow.
        labels = [Text(t, font_size=24, color=NOTE) for t in PROBLEMS]
        row = VGroup(*labels).arrange(buff=0.8).move_to((0, 3.3, 0))

        def mark(active: int) -> list[Animation]:
            """Makes the animations that paint one problem yellow and the others grey.

            Args:
                active: The index of the problem to highlight.

            Returns:
                One colour change per label.
            """
            return [lab.animate.set_color(HI if i == active else NOTE).build() for i, lab in enumerate(labels)]

        self.block()  # Block 1: The idea has problems [cues 944854b7 words 8f0a5b32]
        cap = caption("A great idea. Three problems.")
        self.play(FadeIn(cap))
        self.play(LaggedStart(*[FadeIn(lab) for lab in labels], lag_ratio=0.8), run_time=4)
        self.hold(3)

        self.block()  # Block 2: Scale [cues a3f1ba0b words 5a5c1da4]
        self.play(*mark(0))
        big = Text("500,000+", font_size=60, color=BREAK).move_to((0, 1.2, 0))
        words = Text("words", font_size=28, color=NOTE).next_to(big, DOWN, buff=0.15)
        self.play(FadeIn(big), FadeIn(words))  # 500,000+: the figure from the script, illustrative
        forms = [
            Text(f, font_size=34).move_to((x, -0.8, 0)) for f, x in zip(FORMS, (-4.5, -1.5, 1.5, 4.5), strict=True)
        ]
        self.play(LaggedStart(*[FadeIn(f) for f in forms], lag_ratio=0.5))
        ask = Text("A vector for each?", font_size=30, color=BREAK).move_to((0, -1.9, 0))
        self.play(FadeIn(ask))
        self.hold(3)
        self.play(*[FadeOut(f) for f in forms[1:]], FadeOut(ask), Transform(cap, caption("Probably not.")))
        self.hold(1.5)
        self.play(FadeOut(big), FadeOut(words), FadeOut(forms[0]))

        self.block()  # Block 3: Cut text into pieces [cues 8c714206 words 2861a31d]
        plain = Text("i like ultrarunning", font_size=44).move_to((0, 1.0, 0))
        self.play(FadeIn(plain), Transform(cap, caption("Cut text into pieces from a fixed list: tokenization.")))
        self.hold(3)
        boxes = VGroup()
        for p in PIECES:
            tail = p.startswith("##")
            t = Text(p, font=MONO, font_size=32, color=OK if tail else WHITE)
            boxes.add(
                VGroup(
                    RoundedRectangle(corner_radius=0.15, width=t.width + 0.5, height=0.8, color=OK if tail else WHITE),
                    t,
                )
            )
        for b in boxes:
            b[1].move_to(b[0])
        boxes.arrange(buff=0.25).move_to((0, -0.8, 0))
        self.play(LaggedStart(*[FadeIn(b) for b in boxes], lag_ratio=0.6), run_time=3)
        self.hold(6)
        self.play(FadeOut(plain), FadeOut(boxes))

        self.block()  # Block 4: Learning the vectors [cues 8b170557 words b21adde5]
        self.play(*mark(1), Transform(cap, caption("Who decides where each one goes?")))
        plane = vector_plane()
        marks = VGroup(
            *[Text("?", font_size=36, color=BREAK).next_to(plane.labels[v], RIGHT, buff=0.15) for v in plane.arrows]
        )
        self.play(
            Create(plane.axes),
            *[Create(a) for a in plane.arrows.values()],
            *[FadeIn(lab) for lab in plane.labels.values()],
        )
        self.play(FadeIn(marks))
        tag = Text("Word2Vec", font=MONO, font_size=26, color=NOTE).move_to((4.8, 1.5, 0))
        self.play(FadeIn(tag))
        self.hold(6)
        self.play(FadeOut(VGroup(plane.axes, *plane.arrows.values(), *plane.labels.values(), marks, tag)))

        self.block()  # Block 5: One word, many meanings [cues fa681f50 words b8c6e61f]
        self.play(*mark(2), Transform(cap, caption("One word, one vector?")))
        # illustrative: the angles are picked by hand, not computed from a model
        start_deg, river_deg, money_deg, length = 45.0, 80.0, 10.0, 2.8
        origin = np.array([0.0, -1.2, 0.0])
        axes = VGroup(
            Arrow(origin, origin + (4.6, 0, 0), buff=0, color=NOTE),
            Arrow(origin, origin + (0, 3.4, 0), buff=0, color=NOTE),
        )

        def tip(deg: float) -> np.ndarray:
            """Finds the tip of a bank arrow at an angle.

            Args:
                deg: The angle from the x-axis, in degrees.

            Returns:
                The point.
            """
            return origin + length * np.array([math.cos(math.radians(deg)), math.sin(math.radians(deg)), 0.0])

        def bank_vector(color: ManimColor, label_dir: np.ndarray) -> tuple[ValueTracker, Arrow, Text]:
            """Makes a "bank" arrow that follows an angle tracker.

            Args:
                color: The colour of the arrow and its label.
                label_dir: Where the label sits, relative to the tip.

            Returns:
                The angle tracker (starts at the neutral angle), the arrow and the label.
            """
            angle = ValueTracker(start_deg)
            arrow = always_redraw(lambda: Arrow(origin, tip(angle.get_value()), buff=0, color=color, stroke_width=7))
            label = always_redraw(
                lambda: Text("bank", font=MONO, font_size=24, color=color).next_to(
                    tip(angle.get_value()), label_dir, buff=0.1
                )
            )
            return angle, arrow, label

        river_color, money_color = KEY_COLORS["river front"], KEY_COLORS["school"]
        # The first bank vector, with no sentence yet. It stays as the starting point.
        base = Arrow(origin, tip(start_deg), buff=0, color=HI, stroke_width=7)
        base_label = Text("bank", font=MONO, font_size=24, color=HI).next_to(tip(start_deg), UP + RIGHT, buff=0.1)
        self.play(Create(axes))
        self.play(Create(base), FadeIn(base_label))
        self.hold(2)
        s1, w1 = sentence("I was sitting near the river", "bank", fs=26)
        s2, w2 = sentence("I deposited money in the", "bank", fs=26)
        s1.move_to((-3.7, -2.6, 0))
        s2.move_to((3.7, -2.6, 0))
        moved: list[VGroup | Arrow | Text] = []
        for sent, word, deg, color, direction in (
            (s1, w1, river_deg, river_color, UP + RIGHT),
            (s2, w2, money_deg, money_color, RIGHT),
        ):
            word.set_color(color)  # the sentence and its vector share a colour
            angle, arrow, label = bank_vector(color, direction)
            self.play(FadeIn(sent))
            # A copy of the starting vector leaves for this sentence. The start stays, and so does the copy.
            self.play(FadeIn(arrow), FadeIn(label), base_label.animate.set_opacity(0.5), base.animate.set_opacity(0.5))
            self.play(angle.animate.set_value(deg), run_time=2)
            moved += [arrow, label]
            self.hold(3)
        self.play(Transform(cap, caption("The sentence decides.", OK)))
        self.hold(2)

        self.block()  # Block 6: The hook to the next video [cues 2b82c69a words 62e7599e]
        question = Text("What do we cut text into?", font_size=44).move_to((0, 0, 0))
        self.play(
            FadeOut(s1),
            FadeOut(s2),
            FadeOut(axes),
            FadeOut(base),
            FadeOut(base_label),
            *[FadeOut(m) for m in moved],
            FadeOut(cap),
            *mark(0),
        )
        self.hold(3)
        self.play(FadeOut(row), FadeIn(question))
        self.hold(2)
