"""Manim scene for video 1 of the BERT series: why can't a model just read text?

One scene class, `WhyTextNeedsVectors`, with one method per scene in transcript.txt. The
numbers match: `pain` is scene 1, `one_hot` is scene 2, and so on. The visual plan is in
manim-prompt.md. Colours and shapes follow video/bert/README.md.

Numbers on screen are computed here (vectors, cosines, 20 x 500,000). Made-up values are
marked "illustrative" in a comment.

Render a fast preview (from the repo root):

    uv run --group animations manim render -ql --media_dir video/bert/01-why-text-needs-vectors/media \
        video/bert/01-why-text-needs-vectors/scene.py WhyTextNeedsVectors

Final render, one clip per scene: use -qh and add --save_sections.
"""

import math
from typing import NamedTuple

from manim import (
    BLUE_C,
    DOWN,
    GREEN_B,
    GREEN_C,
    GREY_B,
    GREY_D,
    LEFT,
    LIGHT_BROWN,
    ORANGE,
    ORIGIN,
    PI,
    PINK,
    PURPLE_B,
    RED_C,
    RIGHT,
    TEAL_C,
    UL,
    UP,
    WHITE,
    YELLOW,
    Angle,
    Arrow,
    Axes,
    Brace,
    Circle,
    Create,
    Cross,
    Dot,
    Ellipse,
    FadeIn,
    FadeOut,
    Indicate,
    LaggedStart,
    Line,
    ManimColor,
    Mobject,
    Polygon,
    Rectangle,
    ReplacementTransform,
    RoundedRectangle,
    Scene,
    Square,
    SurroundingRectangle,
    Text,
    Transform,
    VGroup,
    VMobject,
    Write,
    there_and_back,
)

# Set to a list such as [5] to render only those scenes while you work on them.
# Scene 3 needs 2, scene 5 needs 4 and scene 8 needs 7, because they carry objects over.
ONLY_SCENES: list[int] | None = None

PACE = 1.0  # multiplies every hold(); raise it to stretch the animation to the voice-over

SANS = "Helvetica Neue"
MONO = "Menlo"
Text.set_default(font=SANS)

HI, BREAK, OK, NOTE = YELLOW, RED_C, TEAL_C, GREY_B  # see README: focus, breaks, works, notes

FRONTS: tuple[str, ...] = ("riverfront", "oceanfront", "yard", "school")
SHORT: dict[str, str] = {"riverfront": "river", "oceanfront": "ocean", "yard": "yard", "school": "school"}
KEY_COLORS: dict[str, ManimColor] = {
    "riverfront": BLUE_C,
    "oceanfront": PURPLE_B,
    "yard": ORANGE,
    "school": PINK,
    "ocean front": PURPLE_B,
    "river front": BLUE_C,
    "playground": ORANGE,
    "park": GREEN_B,
    "mountain": LIGHT_BROWN,
}
# The two-number vectors from the notebook's dense table.
DENSE: dict[str, tuple[float, float]] = {
    "riverfront": (1.0, 0.0),
    "oceanfront": (0.0, 1.0),
    "yard": (0.5, 1.0),
    "school": (0.5, 0.5),
}
# The `front view` column of eight houses. Values repeat, as they do in real data.
HOUSES: tuple[str, ...] = (
    "ocean front",
    "school",
    "river front",
    "ocean front",
    "playground",
    "school",
    "park",
    "mountain",
)
VALUES: tuple[str, ...] = tuple(dict.fromkeys(HOUSES))  # the unique values, in order of first appearance
# The index of a value is its place in the unique list: 0, 1, ..., n - 1, in order of first appearance.
INDEX: dict[str, int] = {v: i for i, v in enumerate(VALUES)}
DICTIONARY_WORDS = 500_000  # "more than 500,000 words" in the notebook
SENTENCE_WORDS = 20


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------


def cosine(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Computes the cosine of the angle between two vectors.

    Args:
        a: The first vector.
        b: The second vector.

    Returns:
        1 for the same direction, 0 for perpendicular vectors.
    """
    return (a[0] * b[0] + a[1] * b[1]) / (math.hypot(*a) * math.hypot(*b))


def caption(text: str, color: ManimColor = NOTE, fs: int = 30) -> Text:
    """Makes a line of text at the bottom of the screen.

    Args:
        text: The words.
        color: The text colour.
        fs: The font size.

    Returns:
        The Text, placed at the bottom edge.
    """
    return Text(text, font_size=fs, color=color).to_edge(DOWN, buff=0.5)


def card(content: VMobject, color: ManimColor = NOTE, buff: float = 0.25) -> VGroup:
    """Puts a rounded box around something.

    Args:
        content: What goes inside the box.
        color: The box colour.
        buff: The space between the content and the box.

    Returns:
        A VGroup of (box, content).
    """
    box = SurroundingRectangle(content, buff=buff, corner_radius=0.15, color=color)
    return VGroup(box, content)


def sentence(left: str, word: str, right: str = "", fs: int = 34) -> tuple[VGroup, Text]:
    """Writes a sentence with one yellow word that we can point at.

    Args:
        left: The text before the word.
        word: The yellow word.
        right: The text after the word.
        fs: The font size.

    Returns:
        The whole sentence and the yellow word inside it.
    """
    parts = [Text(left, font_size=fs), Text(word, font_size=fs, color=HI)]
    if right:
        parts.append(Text(right, font_size=fs))
    return VGroup(*parts).arrange(RIGHT, buff=0.18, aligned_edge=DOWN), parts[1]


def difference(a: str, b: str) -> VGroup:
    """Writes "a (index) - b (index) = difference" for two values.

    Args:
        a: The first value.
        b: The value to subtract.

    Returns:
        The line of text, centred on the screen.
    """
    parts = [
        Text(a, font_size=34, color=KEY_COLORS[a]),
        Text(f"({INDEX[a]})", font_size=34, color=HI),
        Text("−", font_size=34),
        Text(b, font_size=34, color=KEY_COLORS[b]),
        Text(f"({INDEX[b]})", font_size=34, color=HI),
        Text("=", font_size=34),
        Text(str(INDEX[a] - INDEX[b]), font_size=34, color=HI),
    ]
    return VGroup(*parts).arrange(RIGHT, buff=0.2)


def switch(on: bool) -> VGroup:
    """Draws an on/off switch: yellow with the knob on the right when on, grey with it on the left when off.

    Args:
        on: Whether the switch is on.

    Returns:
        A VGroup of (body, knob).
    """
    color = HI if on else NOTE
    body = RoundedRectangle(corner_radius=0.18, width=0.8, height=0.36, color=color, fill_opacity=0.35 if on else 0.1)
    knob = Circle(radius=0.13, color=color, fill_opacity=1)
    knob.move_to(body.get_right() + LEFT * 0.2 if on else body.get_left() + RIGHT * 0.2)
    return VGroup(body, knob)


class SwitchRow(NamedTuple):
    """One value drawn as a row of switches, all off, plus what the one switch looks like when it is on."""

    label: VGroup
    switches: VGroup
    digits: VGroup
    on_switch: VGroup
    one_digit: Text


def make_switch_row(value: str, y: float, xs: list[float]) -> SwitchRow:
    """Draws a row of switches, one per unique value, all off, with a 0 under each.

    Args:
        value: The front view value this row stands for.
        y: The y of the switches. The digits are drawn 0.5 below.
        xs: The x of each column, in index order.

    Returns:
        The label, the off switches, the zeros, and the on switch and the 1 for the value's own column.
    """
    k = INDEX[value]
    switches = VGroup(*[switch(False).move_to((x, y, 0)) for x in xs])
    digits = VGroup(*[Text("0", font=MONO, font_size=30).move_to((x, y - 0.5, 0)) for x in xs])
    label = VGroup(
        Text(value, font=MONO, font_size=24, color=KEY_COLORS[value]),
        Text(f"index {k}", font=MONO, font_size=20, color=HI),
    ).arrange(DOWN, aligned_edge=LEFT, buff=0.08)
    label.move_to((-6.6, y - 0.25, 0), aligned_edge=LEFT)
    return SwitchRow(
        label,
        switches,
        digits,
        switch(True).move_to(switches[k]),
        Text("1", font=MONO, font_size=30, color=HI).move_to(digits[k]),
    )


def put_left(text: Text, x: float, y: float) -> Text:
    """Moves text so that its left edge is at x.

    Args:
        text: The text to move.
        x: The x of the left edge.
        y: The y of the centre.

    Returns:
        The same text.
    """
    return text.move_to((x, y, 0), aligned_edge=LEFT)


def make_table(
    row_labels: list[str],
    header: list[str],
    values: list[list[str]],
    col_w: float = 1.3,
    row_h: float = 0.8,
    hi: set[tuple[int, int]] | None = None,
) -> VGroup:
    """Builds a table of text. `table[0]` is the header row and `table[r + 1]` is row r.

    In every row, element 0 is the row label and the rest are the cells.

    Args:
        row_labels: One label per row, in the key colours.
        header: The header label, then one text per column.
        values: The cell texts, row by row.
        col_w: The distance between columns.
        row_h: The distance between rows.
        hi: The (row, column) cells to draw in yellow.

    Returns:
        A VGroup of row VGroups, centred on the screen.
    """
    hi = hi or set()
    entries = [(header[0], header[1:])] + list(zip(row_labels, values, strict=True))
    table = VGroup()
    for r, (name, cells) in enumerate(entries):
        row = VGroup()
        for c, value in enumerate(cells):
            color = NOTE if r == 0 else HI if (r - 1, c) in hi else WHITE
            cell = Text(value, font=MONO, font_size=34, color=color).move_to((c * col_w, -r * row_h, 0))
            row.add(cell)
        label = Text(name, font=MONO, font_size=28, color=NOTE if r == 0 else KEY_COLORS[name])
        label.next_to(row[0], LEFT, buff=0.7)
        row.add_to_back(label)
        table.add(row)
    return table.move_to(ORIGIN)


# ----------------------------------------------------------------------------
# The scene
# ----------------------------------------------------------------------------


class WhyTextNeedsVectors(Scene):
    """Video 1: one-hot, dense vectors, meaning, and the "bank" problem."""

    def setup(self) -> None:
        """Creates the dictionary of objects that scenes hand to the next scene."""
        self.keep: dict[str, Mobject] = {}

    def hold(self, seconds: float = 1.0) -> None:
        """Waits, scaled by PACE.

        Args:
            seconds: The wait at normal pace.
        """
        self.wait(seconds * PACE)

    def construct(self) -> None:
        """Runs the nine scenes in order. Everything not in `self.keep` fades out between scenes."""
        scenes = [
            # self.pain,
            self.one_hot,
            # self.scale_problem,
            # self.dense_vectors,
            # self.meaning,
            # self.learn_from_company,
            # self.bank_two_meanings,
            # self.contextual,
            # self.payoff,
        ]
        for i, scene in enumerate(scenes, 1):
            if ONLY_SCENES is not None and i not in ONLY_SCENES:
                continue
            self.next_section(f"{i:02d}_{scene.__name__}")
            scene()
            self.hold(2)
            if i == len(scenes):
                break  # hold the last frame, video 2 opens on it
            kept = list(self.keep.values())
            gone = [m for m in self.mobjects if m not in kept]
            if gone:
                self.play(FadeOut(*gone))

    # -- 1 ------------------------------------------------------------------

    def pain(self) -> None:
        """Scene 1: numbers alone give a price. A text description does not fit the model."""
        # Illustrative inputs and price, as in any house price model.
        inputs = (
            VGroup(*[Text(t, font_size=26) for t in ("1,850 sq ft", "3 bedrooms", "zip 94107")])
            .arrange(DOWN, aligned_edge=LEFT, buff=0.25)
            .move_to((-4.8, 0.3, 0))
        )
        model = card(Text("House Price Prediction Model", font_size=30), WHITE, buff=0.45).move_to((0, 0.3, 0))
        price = Text("$412k", font_size=34, color=OK).move_to((4.8, 0.3, 0))
        arrow_in = Arrow(inputs.get_right(), model.get_left(), buff=0.2)
        arrow_out = Arrow(model.get_right(), price.get_left(), buff=0.2)
        pipeline = VGroup(inputs, model, price, arrow_in, arrow_out)

        # All numbers: easy to train, easy to predict.
        self.play(FadeIn(inputs), FadeIn(model))
        self.play(Create(arrow_in), Create(arrow_out), Write(price))
        note = caption("All numbers in, a price out.")
        self.play(FadeIn(note))
        self.hold(2)

        # But a lot of what we know is not a number: text, and images.
        self.play(
            Transform(note, caption("But a lot of what we know is not a number.")), pipeline.animate.shift(UP * 1.2)
        )
        description = card(
            VGroup(
                Text("description", font_size=22, color=NOTE),
                Text(
                    "Oceanfront, near the school.",
                    font_size=32,
                    t2c={"Oceanfront": HI.to_hex(), "school": HI.to_hex()},
                ),
            ).arrange(DOWN, aligned_edge=LEFT, buff=0.15)
        ).move_to((-3.6, -1.8, 0))
        self.hold(2)

        # The text tries to get into the model and bounces off.
        self.play(description.animate.move_to((-3.6, -0.6, 0)), rate_func=there_and_back, run_time=1.6)
        # An angled connector: up from the description, across, then up into the model.
        start, end = description.get_top(), model.get_bottom()
        mid_y = (start[1] + end[1]) / 2
        bend_a, bend_b = (start[0], mid_y, 0.0), (end[0], mid_y, 0.0)
        block = VGroup(
            Line(start, bend_a, color=NOTE),
            Line(bend_a, bend_b, color=NOTE),
            Arrow(bend_b, end, buff=0.1, color=NOTE),
        )
        cross = Cross(Square(0.7).move_to(((start[0] + end[0]) / 2, mid_y, 0.0)), stroke_color=BREAK, stroke_width=8)
        self.play(
            Create(block),
            Create(cross),
            Transform(note, caption("Models like this are not built to take text directly.", BREAK)),
        )
        self.keep["description"] = description  # scene 2 starts from this card

    # -- 2 ------------------------------------------------------------------

    def one_hot(self) -> None:
        """Scene 2: from a column of text to one-hot vectors, one step at a time."""
        description = self.keep.pop("description", None)
        row_h, top = 0.5, 2.1
        cap = caption("Start simpler: a column that takes only a few fixed values.")

        # 1. A column of text values, with repeats. The description card from scene 1 turns into it.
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
        if description is not None:
            self.play(description.animate.scale(0.7).move_to((0, 3.3, 0)), FadeIn(cap))
        else:
            self.play(FadeIn(cap))
        self.hold(1.5)
        fade_card = [FadeOut(description)] if description is not None else []
        self.play(FadeIn(head_house), FadeIn(head_value), *fade_card)
        self.play(LaggedStart(*[FadeIn(VGroup(n, v)) for n, v in zip(names, values, strict=True)], lag_ratio=0.15))
        self.hold()

        # 2. The same value shows up in many rows.
        repeats = [t for v, t in zip(HOUSES, values, strict=True) if HOUSES.count(v) > 1]
        self.play(
            *[Indicate(t, color=HI) for t in repeats], Transform(cap, caption("Many houses share the same value."))
        )
        self.hold(0.5)

        # 3. Collect the unique values.
        unique_x, unique_dy = 1.0, 0.7
        head_unique = put_left(Text("unique values", font=MONO, font_size=24, color=NOTE), unique_x, top + 0.6)
        self.play(FadeIn(head_unique), Transform(cap, caption(f"Collect the unique values: {len(VALUES)}.")))
        slots: dict[str, Text] = {}
        for v, t in zip(HOUSES, values, strict=True):
            slot = t.copy()
            y = top - VALUES.index(v) * unique_dy
            self.play(slot.animate.move_to((unique_x, y, 0), aligned_edge=LEFT), run_time=0.4)
            if v in slots:
                self.play(FadeOut(slot), run_time=0.2)  # a repeat: it joins the value that is already there
            else:
                slots[v] = slot
        self.hold(0.5)

        # 4. Give each unique value an index: 0, 1, 2, ... in order.
        head_index = put_left(Text("index", font=MONO, font_size=24, color=NOTE), 4.6, top + 0.6)
        indexes = {
            v: put_left(Text(str(INDEX[v]), font=MONO, font_size=30, color=HI), 4.6, slots[v].get_center()[1])
            for v in VALUES
        }
        self.play(
            FadeIn(head_index),
            LaggedStart(*[FadeIn(indexes[v]) for v in VALUES], lag_ratio=0.3),
            Transform(cap, caption("Give each one an index: 0, 1, 2 ... in order.")),
        )
        self.hold(2)

        # 5. Replace the column by those indexes. It is numeric now. Could the model just use the index?
        as_indexes = [
            put_left(Text(str(INDEX[v]), font=MONO, font_size=26, color=HI), -4.2, top - i * row_h)
            for i, v in enumerate(HOUSES)
        ]
        self.play(
            *[ReplacementTransform(t, n) for t, n in zip(values, as_indexes, strict=True)],
            Transform(
                head_value, put_left(Text("front view (index)", font=MONO, font_size=24, color=NOTE), -4.2, top + 0.6)
            ),
        )
        self.play(Transform(cap, caption("Every value is a number now. Could the model just use the index?")))
        self.hold(2)

        # 5b. No. Equal differences, but they do not mean the same thing.
        self.play(FadeOut(*[m for m in self.mobjects if m is not cap]))
        lines = VGroup(difference("river front", "ocean front"), difference("mountain", "playground"))
        lines.arrange(DOWN, buff=0.8).move_to((0, 0.6, 0))
        self.play(FadeIn(lines[0]))
        self.play(FadeIn(lines[1]))
        self.play(
            Transform(cap, caption("The same difference, 2, but it means nothing. An index is only a name.", BREAK))
        )
        self.hold(2.5)
        self.play(
            FadeOut(lines),
            Transform(cap, caption("One number is not enough. Use one on/off switch for every unique value.")),
        )
        self.hold(1.5)

        # 6. One switch per unique value, in index order. A value switches on its own position.
        sw_x = [-3.2 + 1.45 * j for j in range(len(VALUES))]
        index_nums = VGroup(
            *[Text(str(j), font=MONO, font_size=26, color=HI).move_to((sw_x[j], 1.1, 0)) for j in range(len(VALUES))]
        )
        value_names = VGroup(
            *[
                Text(v, font=MONO, font_size=20, color=KEY_COLORS[v])
                .rotate(PI / 2)
                .next_to(index_nums[INDEX[v]], UP, buff=0.2)
                for v in VALUES
            ]
        )
        self.play(
            FadeIn(index_nums),
            FadeIn(value_names),
            Transform(cap, caption("One switch for each value, in index order.")),
        )
        self.hold(1)
        for value, y, after in (
            ("river front", 0.15, "A row of numbers like this is called a vector."),
            ("park", -1.35, "Same switches, a different one on: park has its own vector."),
        ):
            row, k = make_switch_row(value, y, sw_x), INDEX[value]
            self.play(
                FadeIn(row.label),
                FadeIn(row.switches),
                FadeIn(row.digits),
                Transform(cap, caption(f"{value} has index {k}. Start with every switch off.")),
            )
            self.hold(1)
            self.play(
                Transform(row.switches[k], row.on_switch),
                Transform(row.digits[k], row.one_digit),
                Indicate(value_names[k], color=HI),
                Transform(cap, caption(f"Switch on number {k}: {value} is present.")),
            )
            brackets = VGroup(
                Text("[", font=MONO, font_size=56).move_to((sw_x[0] - 0.75, y - 0.25, 0)),
                Text("]", font=MONO, font_size=56).move_to((sw_x[-1] + 0.75, y - 0.25, 0)),
            )
            self.play(FadeIn(brackets), Transform(cap, caption(after)))
            self.hold(2)

        # 7. Go back to the data: every house gets the vector of its own front view.
        self.play(FadeOut(*[m for m in self.mobjects if m is not cap]))
        n = len(VALUES)
        col_x = [-2.1 + 1.6 * j for j in range(n)]  # one column per unique value
        y_index, y_name, y_first = 3.3, 2.75, 2.0
        index_label = put_left(Text("index", font=MONO, font_size=20, color=NOTE), -6.5, y_index)
        index_row = VGroup(
            *[Text(str(j), font=MONO, font_size=26, color=HI).move_to((col_x[j], y_index, 0)) for j in range(n)]
        )
        name_row = VGroup(
            *[
                Text(v, font=MONO, font_size=16, color=KEY_COLORS[v]).move_to((col_x[INDEX[v]], y_name, 0))
                for v in VALUES
            ]
        )
        head_house = put_left(Text("house", font=MONO, font_size=20, color=NOTE), -6.5, y_name)
        head_value = put_left(Text("front view", font=MONO, font_size=20, color=NOTE), -5.15, y_name)
        house_labels, value_labels, vectors = [], [], []
        for i, v in enumerate(HOUSES):
            y = y_first - i * 0.5
            house_labels.append(put_left(Text(f"house {i + 1}", font=MONO, font_size=20, color=NOTE), -6.5, y))
            value_labels.append(put_left(Text(v, font=MONO, font_size=20, color=KEY_COLORS[v]), -5.15, y))
            vectors.append(
                VGroup(
                    *[
                        Text(
                            "1" if j == INDEX[v] else "0", font=MONO, font_size=26, color=HI if j == INDEX[v] else WHITE
                        ).move_to((col_x[j], y, 0))
                        for j in range(n)
                    ]
                )
            )
        self.play(
            FadeIn(index_label),
            FadeIn(index_row),
            FadeIn(name_row),
            FadeIn(head_house),
            FadeIn(head_value),
            Transform(cap, caption("One position for every unique value, named by its index.")),
        )
        self.play(
            LaggedStart(
                *[FadeIn(VGroup(h, v)) for h, v in zip(house_labels, value_labels, strict=True)], lag_ratio=0.15
            )
        )
        self.play(Transform(cap, caption("Now go back to the data. Each house gets the vector of its front view.")))
        for i, v in enumerate(HOUSES):
            mark = SurroundingRectangle(name_row[INDEX[v]], color=HI, buff=0.08)
            self.play(Create(mark), Indicate(value_labels[i], color=HI), FadeIn(vectors[i]), run_time=0.7)
            self.play(FadeOut(mark), run_time=0.2)
        self.play(Transform(cap, caption("Every house is now a vector.", HI)))
        self.hold(1)

        # Name the pieces: the vector is an embedding, and turning text into it is encoding, done by an encoder.
        self.play(
            Indicate(VGroup(*vectors), color=HI),
            Transform(cap, caption("The vector we generate is called an embedding.", HI)),
        )
        self.hold(1.5)
        flow = VGroup(
            Text("front view text", font_size=28, color=NOTE),
            Arrow(LEFT * 0.5, RIGHT * 0.5, buff=0, color=NOTE),
            card(Text("encoder", font_size=30, color=HI), HI),
            Arrow(LEFT * 0.5, RIGHT * 0.5, buff=0, color=NOTE),
            Text("vector = embedding", font_size=28, color=OK),
        ).arrange(RIGHT, buff=0.3)
        flow.move_to((0, -2.45, 0))
        self.play(
            FadeIn(flow), Transform(cap, caption("Turning text into a vector is called encoding, done by an encoder."))
        )
        self.hold(2.5)
        self.play(Transform(cap, caption("Our encoder is called one-hot encoding.", HI)))
        table = VGroup(index_label, index_row, name_row, head_house, head_value)
        table.add(*house_labels, *value_labels, *vectors)
        self.keep["table"] = table

    # -- 3 ------------------------------------------------------------------

    def scale_problem(self) -> None:
        """Scene 3: one-hot needs one column per word, so 20 words take 10 million numbers."""
        table = self.keep.pop("table")
        counter = Text(f"numbers per value: {len(VALUES)}", font_size=36).to_edge(UP, buff=0.5)
        note = caption(f"{len(VALUES)} values need {len(VALUES)} numbers each.")
        self.play(FadeIn(counter), FadeIn(note))
        self.play(table.animate.scale(0.7))
        dots = Text("· · ·", font_size=40, color=NOTE).next_to(table, RIGHT, buff=0.4)
        self.play(FadeIn(dots))
        for n in (10_000, DICTIONARY_WORDS):
            color = BREAK if n == DICTIONARY_WORDS else WHITE
            self.play(Transform(counter, Text(f"numbers per value: {n:,}", font_size=36, color=color).move_to(counter)))
            self.hold(0.6)
        self.play(
            Transform(note, caption(f"{DICTIONARY_WORDS:,} values need {DICTIONARY_WORDS:,} numbers each.", BREAK))
        )
        self.hold(1.5)
        self.play(FadeOut(table, dots, counter, note))

        # A 20-word sentence: one row per word, one yellow cell per row, the rest zeros.
        cols = 40  # only the first 40 columns fit on screen
        cells = VGroup(*[Square(0.14, stroke_width=1, color=GREY_D) for _ in range(SENTENCE_WORDS * cols)])
        cells.arrange_in_grid(rows=SENTENCE_WORDS, cols=cols, buff=0.03).move_to((1.2, 0.4, 0))
        for r in range(SENTENCE_WORDS):
            cells[r * cols + (r * 7 + 3) % cols].set_fill(HI, 1)  # illustrative position of each 1
        brace = Brace(cells, LEFT, color=NOTE)
        rows_label = Text(f"{SENTENCE_WORDS} words", font_size=28, color=NOTE).next_to(brace, LEFT)
        cols_label = Text(f"{DICTIONARY_WORDS:,} columns  →", font_size=28, color=NOTE).next_to(cells, UP, buff=0.25)
        self.play(FadeIn(cells, run_time=1.5), FadeIn(brace), FadeIn(rows_label), FadeIn(cols_label))
        zeros = Text("almost all zeros", font_size=28, color=NOTE).next_to(cells, DOWN, buff=0.3)
        total = SENTENCE_WORDS * DICTIONARY_WORDS
        red = Text(f"{SENTENCE_WORDS} × {DICTIONARY_WORDS:,} = {total:,} numbers", font_size=36, color=BREAK)
        self.play(FadeIn(zeros))
        self.play(Write(red.to_edge(DOWN, buff=0.5)))

    # -- 4 ------------------------------------------------------------------

    def dense_vectors(self) -> None:
        """Scene 4: let every number be anything, and two columns are enough."""
        values = [[f"{x:g}" for x in DENSE[k]] for k in FRONTS]
        table = make_table(list(FRONTS), ["dimension", "v1", "v2"], values, col_w=1.5)
        self.play(FadeIn(table[0]), LaggedStart(*[FadeIn(row) for row in table[1:]], lag_ratio=0.4))
        self.play(FadeIn(caption("Two numbers per value, and they can be anything.")))
        self.hold(1.5)
        self.play(FadeIn(Text("Size: solved.", font_size=36, color=OK).to_edge(UP, buff=0.8)))
        self.keep["table"] = table

    # -- 5 ------------------------------------------------------------------

    def meaning(self) -> None:
        """Scene 5: the arrows carry no meaning. Similar things should sit close together."""
        table = self.keep.pop("table")
        self.play(table.animate.scale(0.55).to_corner(UL, buff=0.4))
        axes = Axes(
            x_range=[0, 1.25, 1],
            y_range=[0, 1.25, 1],
            x_length=5,
            y_length=5,
            tips=False,
            axis_config={"include_ticks": False},
        ).move_to((3.0, 0.1, 0))
        origin = axes.c2p(0, 0)
        self.play(Create(axes))

        arrows: dict[str, Arrow] = {}
        labels: dict[str, Text] = {}
        directions = {"riverfront": DOWN, "oceanfront": LEFT, "yard": UP, "school": RIGHT}
        for key in FRONTS:
            tip = axes.c2p(*DENSE[key])
            arrows[key] = Arrow(
                origin, tip, buff=0, color=KEY_COLORS[key], stroke_width=6, max_tip_length_to_length_ratio=0.2
            )
            labels[key] = Text(SHORT[key], font_size=24, color=KEY_COLORS[key]).next_to(tip, directions[key], buff=0.15)
            self.play(Create(arrows[key]), FadeIn(labels[key]), run_time=0.8)
        self.hold()

        # Angles and cosines, computed from the vectors.
        pairs = [("riverfront", "oceanfront", 0.8), ("oceanfront", "yard", 1.2), ("riverfront", "yard", 1.6)]
        panel = VGroup()
        arcs = VGroup()
        for a, b, radius in pairs:
            lines = sorted(
                (Line(origin, axes.c2p(*DENSE[a])), Line(origin, axes.c2p(*DENSE[b]))), key=lambda ln: ln.get_angle()
            )
            arc = Angle(lines[0], lines[1], radius=radius, color=HI)
            line = Text(f"{SHORT[a]} / {SHORT[b]}   {cosine(DENSE[a], DENSE[b]):.2f}", font=MONO, font_size=26)
            panel.add(line)
            panel.arrange(DOWN, aligned_edge=LEFT, buff=0.3).move_to((-4.0, -0.9, 0))
            arcs.add(arc)
            self.play(Create(arc), Write(line))
            self.hold(0.8)
        red = caption("A yard is closer to the ocean than the river is?", BREAK)
        self.play(FadeIn(red))
        self.hold(2)

        # The idea, and what we want instead.
        idea = Text("Similar things should sit close together.", font_size=36, color=HI).to_edge(DOWN, buff=0.5)
        faded = [arrows["yard"], labels["yard"], arrows["school"], labels["school"], arcs, panel]
        self.play(Transform(red, idea), *[m.animate.set_opacity(0.12) for m in faded])
        wanted = Arrow(
            origin,
            axes.c2p(0.3, 0.95),
            buff=0,
            color=KEY_COLORS["riverfront"],
            stroke_width=6,
            max_tip_length_to_length_ratio=0.2,
        )
        self.play(
            Transform(arrows["riverfront"], wanted),
            labels["riverfront"].animate.next_to(axes.c2p(0.3, 0.95), RIGHT, buff=0.15),
            run_time=1.5,
        )

    # -- 6 ------------------------------------------------------------------

    def learn_from_company(self) -> None:
        """Scene 6: a word is known by the company it keeps. Then king - man + woman = queen."""
        text, blank = sentence("I deposited", "___", "at the bank")
        text.move_to((0, 2.6, 0))
        cash = Text("cash", font_size=36, color=GREEN_C).move_to((-2, 0.8, 0))
        money = Text("money", font_size=36, color=GREEN_C).move_to((2, 0.8, 0))
        self.play(FadeIn(text))
        self.play(FadeIn(cash), FadeIn(money))
        for word, home in ((cash, (-2, 0.8, 0)), (money, (2, 0.8, 0))):
            self.play(word.animate.move_to(blank.get_center() + UP * 0.2))
            self.hold(0.6)
            self.play(word.animate.move_to(home))
        self.play(FadeIn(caption("Both fit. Same company, so similar vectors.")))
        self.hold(1.5)
        self.play(FadeOut(*self.mobjects))

        # Illustrative positions throughout: the shape matters, not the numbers.
        axes = Axes(
            x_range=[0, 6, 1],
            y_range=[0, 4, 1],
            x_length=7.2,
            y_length=4.8,
            tips=False,
            axis_config={"include_ticks": False},
        ).move_to((0, -0.2, 0))
        self.play(Create(axes))

        def dot_with_label(name: str, at: tuple[float, float], color: ManimColor) -> VGroup:
            """Draws a dot with its word above it.

            Args:
                name: The word.
                at: Position in plane coordinates.
                color: The colour of the dot and the word.

            Returns:
                A VGroup of (dot, word).
            """
            dot = Dot(axes.c2p(*at), color=color)
            return VGroup(dot, Text(name, font_size=26, color=color).next_to(dot, UP, buff=0.15))

        cash_dot = dot_with_label("cash", (1.0, 3.2), GREEN_C)
        money_dot = dot_with_label("money", (5.0, 0.8), GREEN_C)
        self.play(FadeIn(cash_dot), FadeIn(money_dot))
        self.play(
            cash_dot.animate.shift(axes.c2p(2.6, 2.6) - axes.c2p(1.0, 3.2)),
            money_dot.animate.shift(axes.c2p(3.2, 2.2) - axes.c2p(5.0, 0.8)),
            run_time=2,
        )
        self.hold(1.5)
        self.play(FadeOut(cash_dot, money_dot))

        # king - man + woman = queen, as a parallelogram.
        man, woman, king = (1.2, 2.2), (1.6, 0.8), (3.6, 3.2)
        queen = (king[0] - man[0] + woman[0], king[1] - man[1] + woman[1])
        origin = axes.c2p(0, 0)
        label_side = {"man": LEFT, "woman": DOWN, "king": RIGHT}
        for name, at in (("man", man), ("woman", woman), ("king", king)):
            arrow = Arrow(
                origin, axes.c2p(*at), buff=0, color=GREY_B, stroke_width=5, max_tip_length_to_length_ratio=0.15
            )
            label = Text(name, font_size=26).next_to(axes.c2p(*at), label_side[name], buff=0.2)
            self.play(Create(arrow), FadeIn(label), run_time=0.8)
        step = Arrow(
            axes.c2p(*man), axes.c2p(*king), buff=0, color=HI, stroke_width=5, max_tip_length_to_length_ratio=0.15
        )
        self.play(
            Create(step), FadeIn(Text("king - man", font_size=24, color=HI).next_to(step.get_center(), UP, buff=0.3))
        )
        moved = Arrow(
            axes.c2p(*woman), axes.c2p(*queen), buff=0, color=HI, stroke_width=5, max_tip_length_to_length_ratio=0.15
        )
        self.play(Create(moved))
        queen_dot = dot_with_label("queen", queen, OK)
        self.play(FadeIn(queen_dot), FadeIn(caption("king - man + woman ≈ queen", HI)))

    # -- 7 ------------------------------------------------------------------

    def bank_two_meanings(self) -> None:
        """Scene 7: one word with two meanings gets one blurry vector."""
        s1, bank1 = sentence("She sat on the", "bank", "of the river", fs=28)
        s2, bank2 = sentence("She put money in the", "bank", fs=28)
        s1.move_to((-3.6, 2.6, 0))  # side by side, so the arrows below never cross a sentence
        s2.move_to((3.6, 2.6, 0))
        self.play(FadeIn(s1))
        self.play(FadeIn(s2))
        self.hold()

        river = Ellipse(width=4.2, height=1.9, color=BLUE_C, fill_opacity=0.15).move_to((-4.6, -1.6, 0))
        money = Ellipse(width=4.2, height=1.9, color=GREEN_C, fill_opacity=0.15).move_to((4.6, -1.6, 0))
        river_text = Text("river", font_size=26, color=BLUE_C).move_to(river.get_bottom() + UP * 0.35)
        money_text = Text("money", font_size=26, color=GREEN_C).move_to(money.get_bottom() + UP * 0.35)
        half_l = Rectangle(width=0.9, height=0.9, color=BLUE_C, fill_opacity=0.6)
        half_r = Rectangle(width=0.9, height=0.9, color=GREEN_C, fill_opacity=0.6)
        box = VGroup(half_l, half_r).arrange(RIGHT, buff=0).move_to((0, -0.9, 0))
        box_label = Text("one vector", font_size=26).next_to(box, DOWN, buff=0.2)
        self.play(FadeIn(river), FadeIn(money), FadeIn(river_text), FadeIn(money_text))
        self.play(FadeIn(box), FadeIn(box_label))
        arrows = VGroup(
            Arrow(bank1.get_bottom(), box.get_top(), buff=0.1, color=HI),
            Arrow(bank2.get_bottom(), box.get_top(), buff=0.1, color=HI),
        )
        red = caption("A blurry average of both meanings.", BREAK)
        self.play(Create(arrows), FadeIn(red))
        self.keep.update(s1=s1, s2=s2, river=river, money=money, river_text=river_text, money_text=money_text)
        self.keep.update(box=box, bank1=bank1, bank2=bank2, arrows=arrows, red=red)

    # -- 8 ------------------------------------------------------------------

    def contextual(self) -> None:
        """Scene 8: one vector per occurrence, decided by the sentence."""
        bank1, bank2 = self.keep.pop("bank1"), self.keep.pop("bank2")
        box = self.keep.pop("box")
        river, money = self.keep.pop("river"), self.keep.pop("money")
        self.play(FadeOut(self.keep.pop("arrows"), self.keep.pop("red")))
        half_l, half_r = box[0], box[1]
        self.play(
            half_l.animate.scale(0.7).move_to(river.get_center() + UP * 0.2),
            half_r.animate.scale(0.7).move_to(money.get_center() + UP * 0.2),
            run_time=1.5,
        )
        arrows = VGroup(
            Arrow(bank1.get_bottom(), half_l.get_top(), buff=0.1, color=BLUE_C),
            Arrow(bank2.get_bottom(), half_r.get_top(), buff=0.1, color=GREEN_C),
        )
        self.play(Create(arrows), FadeIn(Text("contextual embeddings", font_size=36, color=HI).to_edge(DOWN, buff=0.5)))
        self.keep.clear()  # scene 9 starts from an empty screen

    # -- 9 ------------------------------------------------------------------

    def payoff(self) -> None:
        """Scene 9: three ideas, the series roadmap, and the question that leads to video 2."""
        ideas = VGroup(
            *[
                card(Text(t, font_size=28), OK)
                for t in (
                    "Dense vectors keep it small",
                    "Meaning = closeness, learned from context",
                    "Same word, different places",
                )
            ]
        ).arrange(DOWN, buff=0.4)
        for idea in ideas:
            self.play(FadeIn(idea, shift=UP * 0.3))
            self.hold(0.6)
        self.play(ideas.animate.scale(0.75).to_edge(LEFT, buff=0.5))

        steps = VGroup(
            *[
                card(Text(t, font_size=28), HI if i == 0 else NOTE)
                for i, t in enumerate(("1  Tokenizer", "2  Self attention", "3  Masked language model"))
            ]
        ).arrange(DOWN, buff=0.4, aligned_edge=LEFT)
        steps.to_edge(RIGHT, buff=0.8)
        title = Text("This series", font_size=30, color=NOTE).next_to(steps, UP, buff=0.4)
        self.play(FadeIn(title), LaggedStart(*[FadeIn(s) for s in steps], lag_ratio=0.4))
        self.hold(2)
        self.play(FadeOut(ideas, steps, title))

        walking = card(Text("walking", font_size=40), WHITE).shift(LEFT * 2.5)
        walks = card(Text("walks", font_size=40), WHITE).shift(RIGHT * 2.5)
        mark = Text("?", font_size=72, color=HI)
        self.play(FadeIn(walking), FadeIn(walks))
        self.play(Write(mark))
        self.play(FadeIn(Text("What is a word?", font_size=40, color=HI).to_edge(DOWN, buff=1.2)))
