"""Shared by the scenes of video 1 (why can't a model just read text?).

Colours, fonts, data (the `front view` column) and drawing helpers, plus `VideoScene`, the base
class of every scene. Each scene file `sNN_<name>.py` has one class, named in CamelCase after the
file (`s02_one_hot.py` holds `OneHot`). Scenes share no objects. The visual plan is the `@manim` cues in
resources/video/bert/01-why-text-needs-vectors/script.md. Colours and shapes follow resources/video/bert/README.md.

Numbers on screen are computed here (vectors, cosines, 20 x 500,000). Made-up values are
marked "illustrative" in a comment.
"""

import json
import math
import os
from pathlib import Path
from typing import NamedTuple

import numpy as np

from manim import (
    BLUE_C,
    DOWN,
    GREEN_B,
    GREEN_C,
    GREY_A,
    GREY_B,
    LEFT,
    LIGHT_BROWN,
    ORANGE,
    ORIGIN,
    PINK,
    PURPLE_B,
    RED_C,
    RIGHT,
    TEAL_C,
    UP,
    WHITE,
    YELLOW,
    Arrow,
    Circle,
    Ellipse,
    FadeOut,
    Line,
    ManimColor,
    Rectangle,
    RoundedRectangle,
    Scene,
    SurroundingRectangle,
    Text,
    VGroup,
    VMobject,
    config,
)

# Same background as the splash (scenes/channel/splash), so the cut from splash to scene is invisible.
config.background_color = ManimColor("#070B14")

SANS = "Helvetica Neue"
MONO = "Menlo"
Text.set_default(font=SANS)

HI, BREAK, OK, NOTE = YELLOW, RED_C, TEAL_C, GREY_B  # see README: focus, breaks, works, notes

SHORT: dict[str, str] = {
    "ocean front": "ocean",
    "river front": "river",
    "school": "school",
    "playground": "playground",
    "park": "park",
    "mountain": "mountain",
}
UNK = "[UNK]"  # the extra key for any value we have never seen
KEY_COLORS: dict[str, ManimColor] = {
    "ocean front": PURPLE_B,
    "river front": BLUE_C,
    "school": PINK,
    "playground": ORANGE,
    "park": GREEN_B,
    "mountain": LIGHT_BROWN,
    UNK: GREY_A,
}
# The first dense try: two small numbers per value, chosen with no meaning (illustrative).
# River front and ocean front are at a right angle (similarity 0); a playground sits next to the ocean.
DENSE: dict[str, tuple[float, float]] = {
    "ocean front": (0.0, 1.0),
    "river front": (1.0, 0.0),
    "school": (0.5, 0.5),
    "playground": (0.5, 1.0),
    "park": (1.0, 0.5),
    "mountain": (0.8, 0.8),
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
VOCAB: tuple[str, ...] = (*VALUES, UNK)  # every key, in index order: the unique values, then [UNK]
# The index of a value is its place in the unique list: 0, 1, ..., n - 1, in order of first appearance.
INDEX: dict[str, int] = {v: i for i, v in enumerate(VOCAB)}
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


def description_card() -> VGroup:
    """Draws the listing description that the model cannot read (scenes 1 and 2 both show it).

    Returns:
        A card with the label "description" and the text "Oceanfront, near the school.".
    """
    return card(
        VGroup(
            Text("description", font_size=22, color=NOTE),
            Text(
                "Oceanfront, near the school.",
                font_size=32,
                t2c={"Oceanfront": HI.to_hex(), "school": HI.to_hex()},
            ),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.15)
    )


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


def row_brackets(left: float, right: float, y: float, height: float = 0.4) -> VGroup:
    """Draws square brackets, `[` and `]`, around a row, to show that the row is one vector.

    Args:
        left: The x of the left bracket's spine.
        right: The x of the right bracket's spine.
        y: The y of the row's centre.
        height: The height of the brackets.

    Returns:
        Both brackets as one group.
    """
    half, tip = height / 2, 0.1

    def side(x: float, direction: float) -> VGroup:
        top, bottom = (x, y + half, 0.0), (x, y - half, 0.0)
        return VGroup(
            Line((x + direction * tip, y + half, 0.0), top, color=WHITE, stroke_width=3),
            Line(top, bottom, color=WHITE, stroke_width=3),
            Line(bottom, (x + direction * tip, y - half, 0.0), color=WHITE, stroke_width=3),
        )

    return VGroup(side(left, 1.0), side(right, -1.0))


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


def one_hot_table() -> VGroup:
    """Draws the one-hot vector of every key (the unique values and [UNK]): one yellow 1 per row.

    Returns:
        The table, centred on the screen.
    """
    n = len(VOCAB)
    rows = [["1" if i == j else "0" for j in range(n)] for i in range(n)]
    return make_table(
        list(VOCAB), ["index", *[str(j) for j in range(n)]], rows, col_w=0.8, row_h=0.62, hi={(i, i) for i in range(n)}
    )


def dense_table() -> VGroup:
    """Draws the two-number dense vector of every unique value.

    Returns:
        The table, centred on the screen.
    """
    rows = [[f"{x:g}" for x in DENSE[v]] for v in VALUES]
    return make_table(list(VALUES), ["dimension", "v1", "v2"], rows, col_w=1.5, row_h=0.62)


# The 2-D plane of scene 2 block 7 and scene 3 block 4. Angles are picked by hand (illustrative), not learned.
PLANE_ORIGIN = (-1.0, -1.5, 0.0)
PLANE_VECS: dict[str, tuple[float, float]] = {  # value -> (angle in degrees, length)
    "ocean front": (30.0, 3.3),
    "river front": (48.0, 3.3),
    "mountain": (84.0, 3.3),
    "playground": (12.0, 3.3),
}
PLANE_LABEL_DIR = {"ocean front": RIGHT, "river front": RIGHT, "mountain": RIGHT, "playground": RIGHT}


class PlaneParts(NamedTuple):
    """The pieces of the 2-D plane, so a scene can reveal them one at a time."""

    axes: VGroup
    arrows: dict[str, Arrow]
    labels: dict[str, Text]


def vector_plane() -> PlaneParts:
    """Draws two bare axes from one origin and the four value vectors of PLANE_VECS.

    Returns:
        The axes, one arrow per value and one label per value (a name in its colour at the tip).
    """
    o = np.array(PLANE_ORIGIN)
    axes = VGroup(Arrow(o, o + (4.6, 0, 0), buff=0, color=NOTE), Arrow(o, o + (0, 4.0, 0), buff=0, color=NOTE))
    arrows: dict[str, Arrow] = {}
    labels: dict[str, Text] = {}
    for v, (deg, length) in PLANE_VECS.items():
        tip = o + length * np.array([math.cos(math.radians(deg)), math.sin(math.radians(deg)), 0.0])
        arrows[v] = Arrow(o, tip, buff=0, color=KEY_COLORS[v], stroke_width=6)
        labels[v] = Text(v, font=MONO, font_size=22, color=KEY_COLORS[v]).next_to(tip, PLANE_LABEL_DIR[v], buff=0.3)
        labels[v].shift(UP * (0.25 if v == "playground" else 0.0))
    return PlaneParts(axes, arrows, labels)


class BankParts(NamedTuple):
    """The picture shared by the two "bank" scenes (7 and 8)."""

    s1: VGroup
    s2: VGroup
    bank1: Text
    bank2: Text
    river: Ellipse
    money: Ellipse
    river_text: Text
    money_text: Text
    half_l: Rectangle
    half_r: Rectangle


def bank_parts() -> BankParts:
    """Draws the two "bank" sentences, the river and money regions, and the one-vector box.

    Returns:
        The parts, placed where scene 7 starts.
    """
    s1, bank1 = sentence("She sat on the", "bank", "of the river", fs=28)
    s2, bank2 = sentence("She put money in the", "bank", fs=28)
    s1.move_to((-3.6, 2.6, 0))  # side by side, so the arrows below never cross a sentence
    s2.move_to((3.6, 2.6, 0))
    river = Ellipse(width=4.2, height=1.9, color=BLUE_C, fill_opacity=0.15).move_to((-4.6, -1.6, 0))
    money = Ellipse(width=4.2, height=1.9, color=GREEN_C, fill_opacity=0.15).move_to((4.6, -1.6, 0))
    river_text = Text("river", font_size=26, color=BLUE_C).move_to(river.get_bottom() + UP * 0.35)
    money_text = Text("money", font_size=26, color=GREEN_C).move_to(money.get_bottom() + UP * 0.35)
    half_l = Rectangle(width=0.9, height=0.9, color=BLUE_C, fill_opacity=0.6)
    half_r = Rectangle(width=0.9, height=0.9, color=GREEN_C, fill_opacity=0.6)
    VGroup(half_l, half_r).arrange(RIGHT, buff=0).move_to((0, -0.9, 0))
    return BankParts(s1, s2, bank1, bank2, river, money, river_text, money_text, half_l, half_r)


# ----------------------------------------------------------------------------
# The scene
# ----------------------------------------------------------------------------

# Stretches every hold() so the scene lasts as long as its voice-over. Set by tools/build_video.py.
# One number is the pace of the whole scene. A list is the pace of each block (see `block`).
PACES = [float(x) for x in os.environ.get("VIDEO_PACES", os.environ.get("VIDEO_PACE", "1.0")).split(",")]
MARKS = os.environ.get("VIDEO_MARKS")  # file that gets the time each block starts
FADE_OUT_SECONDS = 0.6


class VideoScene(Scene):
    """Base of every scene in this video: a pace-aware `hold` and a fade-out at the end.

    A scene is independent. It draws everything it needs, and it shares no objects with the
    scenes before or after it. Subclasses write `build`.
    """

    fade_out = True  # set False on the last scene of the video: the next video opens on its last frame

    def block(self) -> None:
        """Marks the start of the next block of the script (`### Block N`).

        Call it first in each block. The build lines up the start of each block with the words
        in the voice-over (the `[sync]` table in video.toml), and gives each block its own pace.
        """
        self._starts.append(self.time)

    def hold(self, seconds: float = 1.0) -> None:
        """Waits, scaled by the pace of the current block (or of the scene, if it has one pace).

        Args:
            seconds: The wait at normal pace.
        """
        pace = PACES[min(max(len(self._starts), 1), len(PACES)) - 1]
        self.wait(seconds * pace)

    def build(self) -> None:
        """Draws the scene. Each scene overrides this.

        Raises:
            NotImplementedError: Always, unless a subclass overrides it.
        """
        raise NotImplementedError

    def construct(self) -> None:
        """Runs `build`, holds the last frame, then fades everything out. Writes the block times."""
        self._starts: list[float] = []
        self.build()
        self.hold(2)
        if self.fade_out and self.mobjects:
            self.play(FadeOut(*self.mobjects), run_time=FADE_OUT_SECONDS)
        if MARKS:
            Path(MARKS).write_text(json.dumps({"blocks": self._starts, "end": self.time}))
