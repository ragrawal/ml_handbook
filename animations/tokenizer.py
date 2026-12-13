"""Manim animation for the tokenizer video (Chapter 6).

One scene, `Tokenizer`, made of ten beats that follow the chapter. All data (corpus,
vocabulary, ids, counts) is computed with the same algorithms as the notebook, so every
number on screen is real.

Preview:  uv run poe preview Tokenizer      (or the Manim Sideview panel in VS Code)
One beat: set ONLY_BEATS = [8] below while you work on it, and back to None when done.
"""

import re
from collections import Counter
from typing import NamedTuple

import numpy as np
from manim import (
    DOWN,
    LEFT,
    ORIGIN,
    RIGHT,
    UP,
    Angle,
    Arrow,
    Axes,
    Create,
    FadeIn,
    FadeOut,
    Indicate,
    LaggedStart,
    Line,
    ManimColor,
    ReplacementTransform,
    RoundedRectangle,
    Scene,
    SurroundingRectangle,
    Text,
    VGroup,
    Write,
    BLUE_C,
    GREEN_C,
    GREY_B,
    GREY_D,
    ORANGE,
    RED_C,
    TEAL_C,
    WHITE,
    YELLOW,
)

ONLY_BEATS: list[int] | None = None  # e.g. [8] renders only the BPE beat

SANS = "Helvetica Neue"
MONO = "Menlo"
Text.set_default(font=SANS)

WORD_C, PIECE_C, SPECIAL_C, UNK_C, HI_C = BLUE_C, TEAL_C, ORANGE, RED_C, YELLOW

# ----------------------------------------------------------------------------
# Data and algorithms, copied from the notebook so that the numbers are real
# ----------------------------------------------------------------------------

SENTENCES = [
    "The boy walked to the park.",
    "The girl is walking to school.",
    "My sister walked along the river bank.",
    "The fish swam near the muddy bank.",
    "We sat on the bank of the river.",
    "Grass grew on the steep bank of the stream.",
    "She put her money in the bank.",
    "The bank gave him a loan.",
    "Tom opened an account at the bank.",
    "Anna went to the bank to get cash.",
    "The bank closed early on Friday.",
    "A bat flew out of the dark cave.",
    "The bat hunts insects at night.",
    "The little bat slept in the tree.",
    "He swung the bat and hit the ball.",
    "She bought a new bat for the cricket match.",
    "The wooden bat broke during the game.",
    "The river bed was dry in summer.",
    "Stones covered the river bed.",
    "Tom went to bed early.",
    "She made the bed in the morning.",
    "The cat slept on my bed.",
    "Anna is reading a book in bed.",
    "The children played in the garden.",
    "The children are playing in the park.",
    "The dog jumped over the fence.",
    "The dog is jumping in the garden.",
    "Anna painted the wall blue.",
    "My friend is painting a picture.",
    "The old man cooked dinner for the family.",
    "Our teacher is cooking soup.",
    "The girls danced at the party.",
    "They are dancing in the hall.",
    "The farmer worked in the field all day.",
    "My father is working late tonight.",
    "The baby laughed at the funny dog.",
    "We are laughing at the joke.",
    "The boy climbed the tall tree.",
    "She is climbing the hill.",
    "The children talked after dinner.",
    "They are talking about the game.",
    "We waited for the bus.",
    "She is waiting at the station.",
    "The old man rested under the tree.",
    "The cat is resting on the chair.",
    "Tom played football with his friends.",
    "The teacher helped the children.",
    "My mother is helping in the kitchen.",
]

PAD, UNK, CLS, SEP, MASK = SPECIALS = ["[PAD]", "[UNK]", "[CLS]", "[SEP]", "[MASK]"]


def normalize(text: str) -> str:
    """Lowercases the text and removes punctuation.

    Args:
        text: The raw text.

    Returns:
        The normalized text.
    """
    return re.sub(r"[^\w\s]", "", text.lower())


def merge_pair(pieces: list[str], pair: tuple[str, str]) -> list[str]:
    """Merges every adjacent occurrence of `pair` in one word.

    Args:
        pieces: The current pieces of the word.
        pair: The (left, right) pieces to merge.

    Returns:
        The pieces after the merge.
    """
    out: list[str] = []
    i = 0
    while i < len(pieces):
        if i + 1 < len(pieces) and (pieces[i], pieces[i + 1]) == pair:
            out.append(pair[0] + pair[1][2:])
            i += 2
        else:
            out.append(pieces[i])
            i += 1
    return out


class BPEStep(NamedTuple):
    """One merge of the BPE training loop."""

    before: dict[str, list[str]]
    top: list[tuple[tuple[str, str], int]]
    pair: tuple[str, str]
    freq: int
    piece: str
    after: dict[str, list[str]]


def train_bpe(word_counts: Counter[str], num_merges: int) -> tuple[set[str], list[BPEStep]]:
    """Learns a subword vocabulary by repeatedly merging the most frequent adjacent pair.

    Args:
        word_counts: How often each word appears in the corpus.
        num_merges: The maximum number of merges.

    Returns:
        The set of pieces and the list of merge steps, in the order they were learned.
    """
    splits = {w: [w[0]] + ["##" + c for c in w[1:]] for w in word_counts}
    vocab = {p for pieces in splits.values() for p in pieces}
    steps: list[BPEStep] = []
    for _ in range(num_merges):
        pair_counts: Counter[tuple[str, str]] = Counter()
        for w, count in word_counts.items():
            for pair in zip(splits[w], splits[w][1:]):
                pair_counts[pair] += count
        if not pair_counts:
            break
        top = pair_counts.most_common(3)
        (a, b), freq = top[0]
        piece = a + b[2:]
        after = {w: merge_pair(p, (a, b)) for w, p in splits.items()}
        steps.append(BPEStep(splits, top, (a, b), freq, piece, after))
        vocab.add(piece)
        splits = after
    return vocab, steps


def trace_split(word: str, vocab: set[str] | dict[str, int]) -> tuple[list[tuple[int, int, str, bool]], list[str]]:
    """Splits a word by greedy longest-match-first and records every attempt.

    Args:
        word: The word to split.
        vocab: The known pieces.

    Returns:
        Every attempt as (start, end, candidate piece, found?), and the final pieces,
        which are [UNK] if some part of the word matches no piece.
    """
    tries: list[tuple[int, int, str, bool]] = []
    pieces: list[str] = []
    start = 0
    while start < len(word):
        end, match = len(word), None
        while start < end:
            piece = word[start:end] if start == 0 else "##" + word[start:end]
            tries.append((start, end, piece, piece in vocab))
            if piece in vocab:
                match = piece
                break
            end -= 1
        if match is None:
            return tries, [UNK]
        pieces.append(match)
        start = end
    return tries, pieces


WORD_COUNTS: Counter[str] = Counter(w for s in SENTENCES for w in normalize(s).split())
SUB_PIECES, _ALL_STEPS = train_bpe(WORD_COUNTS, 150)
SUB: dict[str, int] = {t: i for i, t in enumerate(SPECIALS + sorted(SUB_PIECES))}

V1: dict[str, int] = {PAD: 0, UNK: 1}
for _word, _ in WORD_COUNTS.most_common():
    V1[_word] = len(V1)


def tokenize_v1(text: str) -> list[str]:
    """Tokenizer v1: whole words, unknown ones become [UNK].

    Args:
        text: The raw text.

    Returns:
        The word tokens.
    """
    return [w if w in V1 else UNK for w in normalize(text).split()]


def tokenize_sub(text: str) -> list[str]:
    """Tokenizer v2: subword pieces from the toy-corpus vocabulary.

    Args:
        text: The raw text.

    Returns:
        The subword tokens.
    """
    return [p for w in normalize(text).split() for p in trace_split(w, SUB)[1]]


class Enc(NamedTuple):
    """The model inputs for one encoded text, all of the same length."""

    tokens: list[str]
    ids: list[int]
    types: list[int]
    mask: list[int]


def encode(text: str, pair: str | None = None, max_length: int = 16) -> Enc:
    """Encodes one sentence, or a pair, with [CLS]/[SEP], truncation and padding.

    Args:
        text: The first sentence.
        pair: An optional second sentence.
        max_length: The length of every returned list.

    Returns:
        The tokens, input ids, token type ids and attention mask.
    """
    a = tokenize_sub(text)
    b = tokenize_sub(pair) if pair else []
    budget = max_length - (3 if b else 2)
    while len(a) + len(b) > budget:
        (a if len(a) >= len(b) else b).pop()
    tokens = [CLS] + a + [SEP] + (b + [SEP] if b else [])
    types = [0] * (len(a) + 2) + [1] * (len(b) + 1 if b else 0)
    n_pad = max_length - len(tokens)
    return Enc(
        tokens + [PAD] * n_pad,
        [SUB[t] for t in tokens] + [SUB[PAD]] * n_pad,
        types + [0] * n_pad,
        [1] * len(tokens) + [0] * n_pad,
    )


def decode(ids: list[int]) -> str:
    """Turns ids back into text, gluing '##' pieces and skipping special tokens.

    Args:
        ids: The token ids.

    Returns:
        The decoded text.
    """
    inverse = {i: t for t, i in SUB.items()}
    text = ""
    for i in ids:
        t = inverse[i]
        if t in SPECIALS:
            continue
        text += t[2:] if t.startswith("##") else " " + t
    return text.strip()


# ----------------------------------------------------------------------------
# Drawing helpers
# ----------------------------------------------------------------------------


def tok_color(token: str) -> ManimColor:
    """Picks the colour for a token: word, ## piece, special token or [UNK].

    Args:
        token: The token text.

    Returns:
        The colour used for its box.
    """
    if token == UNK:
        return UNK_C
    if token in SPECIALS:
        return SPECIAL_C
    return PIECE_C if token.startswith("##") else WORD_C


def tok(label: str, color: ManimColor | None = None, fs: int = 24, h: float = 0.6, pad: float = 0.3) -> VGroup:
    """Draws one token as a rounded box with its text.

    Args:
        label: The token text.
        color: The box colour; chosen from the token type if None.
        fs: Font size.
        h: Box height.
        pad: Extra width around the text.

    Returns:
        A VGroup of (box, text).
    """
    text = Text(label, font=MONO, font_size=fs, color=WHITE)
    box = RoundedRectangle(
        corner_radius=0.1, width=max(text.width + pad, h), height=h, color=color or tok_color(label), fill_opacity=0.2
    )
    text.move_to(box)
    return VGroup(box, text)


def tok_row(labels: list[str], **kwargs: float) -> VGroup:
    """Draws tokens side by side.

    Args:
        labels: The token texts.
        **kwargs: Passed to `tok` (fs, h, pad).

    Returns:
        A VGroup of token boxes.
    """
    return VGroup(*[tok(t, **kwargs) for t in labels]).arrange(RIGHT, buff=0.08)


def heading(text: str) -> Text:
    """Draws the title at the top of a beat.

    Args:
        text: The title.

    Returns:
        The title Text.
    """
    return Text(text, font_size=36).to_edge(UP, buff=0.45)


def grid(rows: list[list[str]], col_w: float = 1.5, row_h: float = 0.5, fs: int = 24, header: bool = True) -> VGroup:
    """Draws a table of monospaced text. Cell (r, c) is `grid[r][c]`.

    Args:
        rows: The cell texts, row by row.
        col_w: Column spacing.
        row_h: Row spacing.
        fs: Font size.
        header: Whether the first row is a grey header.

    Returns:
        A VGroup of row VGroups.
    """
    out = VGroup()
    for r, row in enumerate(rows):
        cells = VGroup()
        for c, label in enumerate(row):
            color = GREY_B if header and r == 0 else WHITE
            cells.add(Text(label, font=MONO, font_size=fs, color=color).move_to(RIGHT * c * col_w + DOWN * r * row_h))
        out.add(cells)
    return out


def txt_box_cells(table: VGroup) -> list[Text]:
    """Returns the cells of the last column of a `grid` table.

    Args:
        table: A table made by `grid`.

    Returns:
        The last cell of every row.
    """
    return [row[-1] for row in table]


def put(mob: VGroup | Text, left: float, top: float) -> VGroup | Text:
    """Moves a mobject so that its top-left corner is at (left, top).

    Args:
        mob: The mobject to move.
        left: x of the left edge.
        top: y of the top edge.

    Returns:
        The same mobject.
    """
    return mob.move_to([left + mob.width / 2, top - mob.height / 2, 0])


def cosine(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Computes the cosine of the angle between two vectors.

    Args:
        a: The first vector.
        b: The second vector.

    Returns:
        1 for the same direction, 0 for perpendicular vectors.
    """
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


# ----------------------------------------------------------------------------
# The scene
# ----------------------------------------------------------------------------


class Tokenizer(Scene):
    """The whole tokenizer video: ten beats, one per chapter section."""

    def construct(self) -> None:
        """Runs the beats in order, clearing the screen between them."""
        beats = [
            self.paragraph_vs_numbers,
            self.one_hot,
            self.dense_vectors,
            self.same_word_two_meanings,
            self.what_are_keys,
            self.word_lookup_breaks,
            self.words_chars_subwords,
            self.bpe_merges,
            self.longest_match,
            self.special_tokens_and_batching,
        ]
        for i, beat in enumerate(beats, 1):
            if ONLY_BEATS is not None and i not in ONLY_BEATS:
                continue
            self.next_section(f"{i:02d}_{beat.__name__}")
            beat()
            self.wait(1)
            self.play(FadeOut(*self.mobjects))

    def clear_except(self, keep: Text) -> None:
        """Fades out everything except `keep`.

        Args:
            keep: The mobject that stays (usually the heading).
        """
        self.play(*[FadeOut(m) for m in self.mobjects if m is not keep])

    # 1 ----------------------------------------------------------------------
    def paragraph_vs_numbers(self) -> None:
        """Beat 1: numbers feed a model fine, but what do we do with text?"""
        head = heading("Machine learning models need numbers")
        self.play(Write(head))

        table = grid(
            [
                ["sqft", "bedrooms", "age", "front feature"],
                ["1800", "3", "12", "riverfront"],
                ["2400", "4", "5", "yard"],
                ["950", "2", "40", "school"],
            ],
            col_w=1.6,
            fs=22,
        )
        for row in table:
            row[3].shift(RIGHT * 0.6)  # a visible gap before the text column
        table.move_to(LEFT * 3.0 + UP * 0.6)
        caption = Text("house price data, with one text column", font_size=24, color=GREY_B)
        caption.next_to(table, DOWN, buff=1.2)
        num_box = SurroundingRectangle(
            VGroup(*[table[r][c] for r in range(4) for c in range(3)]), color=GREEN_C, buff=0.2
        )
        txt_box = SurroundingRectangle(VGroup(*[table[r][3] for r in range(4)]), color=YELLOW, buff=0.2)
        num_label = Text("numbers", font_size=24, color=GREEN_C).next_to(num_box, DOWN, buff=0.15)
        txt_label = Text("text", font_size=24, color=YELLOW).next_to(txt_box, DOWN, buff=0.15)

        model = VGroup(
            RoundedRectangle(corner_radius=0.15, width=3.2, height=1.4, color=GREEN_C, fill_opacity=0.15),
            Text("linear regression", font_size=28),
        ).move_to(RIGHT * 3.6 + UP * 0.6)
        arrow_num = Arrow(RIGHT * 0.9 + UP * 0.95, model.get_left() + UP * 0.35, buff=0.1, color=GREEN_C)
        arrow_txt = Arrow(RIGHT * 0.9 + UP * 0.25, model.get_left() + DOWN * 0.35, buff=0.1, color=RED_C)
        mark = Text("?", font_size=40, color=RED_C).next_to(arrow_txt, DOWN, buff=0.1)
        price = Text("price = $412k", font_size=30, color=GREEN_C).next_to(model, DOWN, buff=0.7)
        arrow_out = Arrow(model.get_bottom(), price.get_top(), buff=0.1)

        self.play(FadeIn(table), FadeIn(caption))
        self.play(Create(num_box), FadeIn(num_label))
        self.play(FadeIn(model), Create(arrow_num))
        self.play(Create(arrow_out), FadeIn(price))
        self.wait(0.5)

        question = Text("How do we deal with this text?", font_size=32, color=YELLOW).to_edge(DOWN, buff=0.8)
        self.play(Create(txt_box), FadeIn(txt_label), *[c.animate.set_color(YELLOW) for c in txt_box_cells(table)])
        self.play(Create(arrow_txt), FadeIn(mark), Write(question))
        self.wait(1.5)

        paragraph = Text(
            "The fish swam near the muddy bank.\nWe sat on the bank of the river.\nShe put her money in the bank.",
            font_size=24,
            line_spacing=0.9,
        ).move_to(LEFT * 3.6 + UP * 0.6)
        caption2 = Text("and it gets harder with a whole paragraph", font_size=24, color=GREY_B)
        caption2.next_to(paragraph, DOWN, buff=1.2)
        price2 = Text("price = ???", font_size=30, color=RED_C).move_to(price)
        question2 = Text("How do we turn text into numbers?", font_size=32, color=YELLOW).move_to(question)
        self.play(
            FadeOut(num_box, num_label, txt_box, txt_label, arrow_txt, mark),
            ReplacementTransform(table, paragraph),
            ReplacementTransform(caption, caption2),
            ReplacementTransform(price, price2),
            ReplacementTransform(question, question2),
            arrow_num.animate.set_color(RED_C),
        )

    # 2 ----------------------------------------------------------------------
    def one_hot(self) -> None:
        """Beat 2: one-hot encoding, and why it does not scale."""
        head = heading("One-hot encoding")
        self.play(Write(head))

        rows = [
            ["key", "v1", "v2", "v3", "v4", "..."],
            ["riverfront", "1", "0", "0", "0", "..."],
            ["oceanfront", "0", "1", "0", "0", "..."],
            ["yard", "0", "0", "1", "0", "..."],
            ["school", "0", "0", "0", "1", "..."],
        ]
        table = grid(rows, col_w=1.6, row_h=0.65, fs=28).move_to(UP * 0.6)
        self.play(FadeIn(table))
        ones = [table[r][c] for r in range(1, 5) for c in range(1, 5) if rows[r][c] == "1"]
        self.play(*[t.animate.set_color(YELLOW) for t in ones])

        lines = (
            VGroup(
                Text("10 keys       →  10 dimensions", font=MONO, font_size=26),
                Text("1,000 keys    →  1,000 dimensions", font=MONO, font_size=26),
                Text("500,000 words →  500,000 dimensions", font=MONO, font_size=26, color=RED_C),
            )
            .arrange(DOWN, aligned_edge=LEFT, buff=0.25)
            .to_edge(DOWN, buff=0.8)
        )
        for line in lines:
            self.play(FadeIn(line, shift=UP * 0.2))
        self.wait(1)

        self.clear_except(head)
        words = ["the", "boy", "walked", "to", "the", "park"]
        strips = VGroup()
        for w, hot in zip(words, [30, 7, 41, 15, 30, 22]):
            cells = VGroup(
                *[
                    RoundedRectangle(
                        corner_radius=0.03, width=0.2, height=0.2, stroke_width=1, color=YELLOW if i == hot else GREY_D
                    ).set_fill(YELLOW if i == hot else GREY_D, 0.9 if i == hot else 0.15)
                    for i in range(48)
                ]
            ).arrange(RIGHT, buff=0.03)
            label = Text(w, font=MONO, font_size=22).next_to(cells, LEFT, buff=0.3)
            strips.add(VGroup(label, cells))
        strips.arrange(DOWN, buff=0.3, aligned_edge=RIGHT).move_to(UP * 0.3)
        dots = Text("⋮", font_size=36).next_to(strips, DOWN, buff=0.1)
        total = Text("20 words × 500,000 dimensions = 10,000,000 numbers, almost all zero", font_size=28, color=YELLOW)
        total.to_edge(DOWN, buff=0.7)
        self.play(LaggedStart(*[FadeIn(s) for s in strips], lag_ratio=0.25), run_time=3)
        self.play(FadeIn(dots), Write(total))

    # 3 ----------------------------------------------------------------------
    def dense_vectors(self) -> None:
        """Beat 3: dense vectors are small, but arbitrary numbers carry no meaning."""
        head = heading("Dense vectors: small, but is there meaning?")
        self.play(Write(head))

        fronts = {"riverfront": (1.0, 0.0), "oceanfront": (0.0, 1.0), "yard": (0.5, 1.0), "school": (0.5, 0.5)}
        rows = [["key", "v1", "v2"]] + [[k, f"{x:g}", f"{y:g}"] for k, (x, y) in fronts.items()]
        table = grid(rows, col_w=1.7, row_h=0.55, fs=24).move_to(UP * 0.2)
        self.play(FadeIn(table))
        self.wait(1)

        self.play(table.animate.scale(0.8).move_to(LEFT * 4.6 + UP * 1.6))
        axes = Axes(
            x_range=[0, 1.2, 0.5],
            y_range=[0, 1.2, 0.5],
            x_length=5,
            y_length=5,
            tips=False,
            axis_config={"include_ticks": False, "include_numbers": False, "color": GREY_B},
        ).move_to(RIGHT * 2.6 + DOWN * 0.3)
        self.play(Create(axes))

        colors = {"riverfront": BLUE_C, "oceanfront": TEAL_C, "yard": ORANGE, "school": GREY_B}
        origin = axes.c2p(0, 0)
        lines: dict[str, Line] = {}
        for name, (x, y) in fronts.items():
            tip = axes.c2p(x, y)
            lines[name] = Line(origin, tip)
            label = Text(name, font_size=22, color=colors[name]).next_to(tip, RIGHT if x > 0 else LEFT, buff=0.15)
            self.play(Create(Arrow(origin, tip, buff=0, color=colors[name])), FadeIn(label), run_time=0.8)

        results = VGroup()
        pairs = [("riverfront", "oceanfront", 0.8), ("yard", "oceanfront", 1.1), ("riverfront", "yard", 1.4)]
        for i, (a, b, r) in enumerate(pairs):
            first, second = (
                (a, b) if np.arctan2(fronts[a][1], fronts[a][0]) < np.arctan2(fronts[b][1], fronts[b][0]) else (b, a)
            )
            arc = Angle(lines[first], lines[second], radius=r, color=YELLOW)
            c = cosine(fronts[a], fronts[b])
            line = Text(f"{a} vs {b}: {c:.2f}", font=MONO, font_size=20, color=RED_C if c == 0 else WHITE)
            results.add(line)
            results.arrange(DOWN, aligned_edge=LEFT, buff=0.2)
            put(results, -6.6, -0.5)
            self.play(Create(arc), FadeIn(line))
            self.wait(0.5)
        note = Text("Both are waterfront, yet their cosine similarity is 0.", font_size=26, color=YELLOW)
        self.play(Write(note.to_edge(DOWN, buff=0.5)))

    # 4 ----------------------------------------------------------------------
    def same_word_two_meanings(self) -> None:
        """Beat 4: one vector per word cannot separate the two banks; then the roadmap."""
        head = heading("The same word can mean different things")
        self.play(Write(head))

        a = Text("She sat on the bank of the river.", font_size=26, t2c={"bank": YELLOW}).move_to(LEFT * 3.5 + UP * 1.6)
        b = Text("She put money in the bank.", font_size=26, t2c={"bank": YELLOW}).move_to(RIGHT * 3.5 + UP * 1.6)
        self.play(FadeIn(a), FadeIn(b))

        box = VGroup(
            RoundedRectangle(corner_radius=0.15, width=5.6, height=0.9, color=GREY_B, fill_opacity=0.15),
            Text("bank = [0.21, -0.64, 0.38]", font=MONO, font_size=24),
        ).move_to(DOWN * 0.7)
        label = Text("Word2Vec: one vector per word", font_size=26, color=GREY_B).next_to(box, DOWN, buff=0.35)
        arrows = VGroup(
            Arrow(a.get_bottom(), box.get_top() + LEFT, buff=0.1),
            Arrow(b.get_bottom(), box.get_top() + RIGHT, buff=0.1),
        )
        self.play(Create(arrows), FadeIn(box), FadeIn(label))
        self.wait(1)

        box_a = VGroup(
            RoundedRectangle(corner_radius=0.15, width=4.6, height=0.9, color=TEAL_C, fill_opacity=0.15),
            Text("bank = [0.8, 0.1, -0.5]", font=MONO, font_size=22),
        ).move_to(LEFT * 3.2 + DOWN * 0.7)
        box_b = VGroup(
            RoundedRectangle(corner_radius=0.15, width=4.6, height=0.9, color=ORANGE, fill_opacity=0.15),
            Text("bank = [-0.4, 0.9, 0.2]", font=MONO, font_size=22),
        ).move_to(RIGHT * 3.2 + DOWN * 0.7)
        label2 = Text("Contextual embeddings (ELMo, BERT): one vector per occurrence", font_size=26, color=YELLOW)
        label2.move_to(label)
        arrows2 = VGroup(
            Arrow(a.get_bottom(), box_a.get_top(), buff=0.1), Arrow(b.get_bottom(), box_b.get_top(), buff=0.1)
        )
        self.play(
            ReplacementTransform(box, VGroup(box_a, box_b)),
            ReplacementTransform(arrows, arrows2),
            ReplacementTransform(label, label2),
        )
        self.wait(1)

        self.clear_except(head)
        head2 = heading("Where this section is going")
        self.play(ReplacementTransform(head, head2))
        cards = VGroup()
        for chapter, name, question in [
            ("Chapter 6", "Tokenizer", "What are the keys?"),
            ("Chapter 7", "Self attention", "How can a word's vector depend on the other words?"),
            ("Chapter 8", "Masked language model", "How do we learn meaningful vectors without labels?"),
        ]:
            box = RoundedRectangle(corner_radius=0.15, width=11, height=1.1, color=GREY_B, fill_opacity=0.1)
            texts = VGroup(Text(f"{chapter}: {name}", font_size=28), Text(question, font_size=22, color=GREY_B))
            texts.arrange(DOWN, aligned_edge=LEFT, buff=0.1).move_to(box.get_left() + RIGHT * 0.4, aligned_edge=LEFT)
            card = VGroup(box, texts)
            cards.add(card)
        cards.arrange(DOWN, buff=0.3).move_to(DOWN * 0.2)
        self.play(LaggedStart(*[FadeIn(c) for c in cards], lag_ratio=0.3))
        self.play(
            cards[0][0].animate.set_color(YELLOW),
            cards[1].animate.set_opacity(0.35),
            cards[2].animate.set_opacity(0.35),
        )

    # 5 ----------------------------------------------------------------------
    def what_are_keys(self) -> None:
        """Beat 5: words or pieces as keys, and the two jobs of a tokenizer."""
        head = heading("What should the keys be?")
        self.play(Write(head))

        words = "The outstandingly big cat sat on the mat".split()
        row = tok_row([w.lower() for w in words], color=WORD_C, fs=24).move_to(UP * 1.8)
        self.play(LaggedStart(*[FadeIn(t) for t in row], lag_ratio=0.1))
        count = Text("8 words, 7 unique keys", font_size=28, color=YELLOW).next_to(row, DOWN, buff=0.4)
        self.play(Indicate(row[0]), Indicate(row[6]), FadeIn(count))

        variants = tok_row(["outstand", "outstanding", "outstandingly"], color=WORD_C).move_to(DOWN * 0.3)
        note = Text("three keys, and nothing says they are related", font_size=26, color=RED_C).next_to(
            variants, DOWN, buff=0.4
        )
        self.play(FadeIn(variants), FadeIn(note))
        self.wait(1)
        self.play(FadeOut(variants), FadeOut(note), FadeOut(count))

        pieces = tok_row(["the", "outstanding", "##ly", "big", "cat", "sat", "on", "the", "mat"], fs=24).move_to(row)
        self.play(ReplacementTransform(row, pieces))
        shared = Text("##ly is shared with quickly, slowly, loudly ...", font_size=26, color=PIECE_C)
        shared.next_to(pieces, DOWN, buff=0.5)
        self.play(Indicate(pieces[2], color=PIECE_C), FadeIn(shared))
        self.wait(1)
        self.clear_except(head)

        text = "The boy walked to the park."
        toks = normalize(text).split()
        text_mob = Text(text, font_size=32).move_to(UP * 2.0)
        tok_mob = tok_row(toks).move_to(UP * 0.6)
        id_boxes = VGroup()
        for t, box in zip(toks, tok_mob):
            id_boxes.add(tok(str(V1[t]), color=GREY_B).move_to([box.get_x(), -0.8, 0]))
        decoded = Text(" ".join(toks), font_size=32).move_to(DOWN * 2.9)
        down = VGroup(
            *[Arrow(a.get_bottom(), b.get_top(), buff=0.1, color=WHITE) for a, b in [(text_mob, tok_mob)]],
            *[
                Arrow(a.get_bottom(), b.get_top(), buff=0.1, color=WHITE, stroke_width=3)
                for a, b in zip(tok_mob, id_boxes)
            ],
        )
        enc = Text("encode", font_size=28, color=YELLOW).move_to(LEFT * 6 + UP * 0.6)
        dec = Text("decode", font_size=28, color=GREEN_C).move_to(LEFT * 6 + DOWN * 1.9)
        up = Arrow(id_boxes.get_bottom(), decoded.get_top(), buff=0.15, color=GREEN_C)
        self.play(Write(text_mob))
        self.play(FadeIn(enc), Create(down[0]), FadeIn(tok_mob))
        self.play(Create(down[1:]), FadeIn(id_boxes))
        self.wait(0.5)
        self.play(FadeIn(dec), Create(up), FadeIn(decoded))

    # 6 ----------------------------------------------------------------------
    def word_lookup_breaks(self) -> None:
        """Beat 6: tokenizer v1 looks words up in a vocabulary; a new word becomes [UNK]."""
        head = heading("Tokenizer v1: look every word up")
        self.play(Write(head))

        text = "Tom walks to the bank."
        words = normalize(text).split()
        word_row = tok_row(words).move_to(LEFT * 2.6 + UP * 1.8)

        shown = ["[PAD]", "[UNK]", "to", "the", "tom", "bank", "walked", "walking"]
        entries = sorted((V1[t], t) for t in shown)
        lines: dict[str, Text] = {}
        panel = VGroup(Text("vocabulary (v1)", font_size=24, color=GREY_B))
        prev = -1
        for i, t in entries:
            if i - prev > 1:
                panel.add(Text("...", font=MONO, font_size=22, color=GREY_B))
            line = Text(f"{i:>3}  {t}", font=MONO, font_size=22, color=UNK_C if t == UNK else WHITE)
            lines[t] = line
            panel.add(line)
            prev = i
        panel.arrange(DOWN, aligned_edge=LEFT, buff=0.18)
        put(panel, 3.2, 3.0)

        self.play(LaggedStart(*[FadeIn(t) for t in word_row], lag_ratio=0.15), FadeIn(panel))

        rect: SurroundingRectangle | None = None
        id_row = VGroup()
        for w, box in zip(words, word_row):
            known = w in V1
            line = lines[w if known else UNK]
            new_rect = SurroundingRectangle(line, color=YELLOW if known else RED_C, buff=0.06)
            idbox = tok(str(V1[w] if known else V1[UNK]), color=GREY_B if known else UNK_C).move_to(
                [box.get_x(), 0.3, 0]
            )
            arrow = Arrow(box.get_bottom(), idbox.get_top(), buff=0.1, stroke_width=3)
            anims = [Indicate(box, color=YELLOW if known else RED_C)]
            anims.append(Create(new_rect) if rect is None else ReplacementTransform(rect, new_rect))
            self.play(*anims, run_time=0.7)
            if not known:
                miss = Text(f'"{w}" is not in the vocabulary', font_size=26, color=RED_C).move_to(
                    LEFT * 2.6 + DOWN * 0.9
                )
                self.play(FadeIn(miss))
                self.wait(0.6)
                self.play(FadeOut(miss))
            self.play(Create(arrow), FadeIn(idbox), run_time=0.6)
            id_row.add(idbox, arrow)
            rect = new_rect
        self.wait(0.5)

        sees = tok_row(tokenize_v1(text)).move_to(LEFT * 2.6 + DOWN * 1.5)
        label = Text("what the model sees:", font_size=24, color=GREY_B).next_to(sees, UP, buff=0.25)
        self.play(FadeIn(label), FadeIn(sees))
        problem = Text(
            f'"walked" = {V1["walked"]} and "walking" = {V1["walking"]}: two unrelated ids.\nNothing says that they share "walk".',
            font_size=26,
            color=YELLOW,
        ).to_edge(DOWN, buff=0.5)
        self.play(Write(problem))
        self.wait(1)

        self.clear_except(head)
        options = (
            VGroup(
                Text("1.  Map it to [UNK]            safe, but the information is lost", font_size=28),
                Text("2.  Add it to the vocabulary   the model never trained that id", font_size=28),
                Text('3.  Break it into pieces we know     "walks" = walk + s', font_size=28),
            )
            .arrange(DOWN, aligned_edge=LEFT, buff=0.6)
            .move_to(ORIGIN)
        )
        self.play(LaggedStart(*[FadeIn(o) for o in options], lag_ratio=0.5), run_time=3)
        self.play(
            options[0].animate.set_opacity(0.35),
            options[1].animate.set_opacity(0.35),
            options[2].animate.set_color(YELLOW),
        )

    # 7 ----------------------------------------------------------------------
    def words_chars_subwords(self) -> None:
        """Beat 7: the same sentence as words, characters and subwords."""
        head = heading("How big should a token be?")
        self.play(Write(head))

        text = "Tom walks to the bank."
        chars = sorted(set("".join(normalize(s) for s in SENTENCES)))
        blocks = [
            (
                "word level (v1)",
                tokenize_v1(text),
                len(V1),
                np.mean([len(normalize(s).split()) for s in SENTENCES]),
                "unknown words become [UNK]",
            ),
            (
                "character level",
                ["_" if c == " " else c for c in normalize(text)],
                len(chars),
                np.mean([len(normalize(s)) for s in SENTENCES]),
                "tiny vocabulary, but sequences 5x longer",
            ),
            (
                "subword (v2)",
                tokenize_sub(text),
                len(SUB),
                np.mean([len(tokenize_sub(s)) for s in SENTENCES]),
                "known pieces, almost no [UNK]",
            ),
        ]
        for y, (name, tokens, vocab_size, avg, verdict) in zip([2.0, 0.0, -2.0], blocks):
            label = Text(name, font_size=24, color=GREY_B)
            row = tok_row(tokens, fs=22 if len(tokens) < 12 else 18, h=0.55 if len(tokens) < 12 else 0.5, pad=0.2)
            stats = Text(
                f"vocabulary {vocab_size}  ·  {avg:.1f} tokens per sentence  ·  {verdict}",
                font_size=22,
                color=YELLOW if "v2" in name else WHITE,
            )
            block = VGroup(label, row, stats).arrange(DOWN, buff=0.18, aligned_edge=LEFT)
            block.move_to([0, y, 0]).align_to(LEFT * 6.4, LEFT)
            self.play(FadeIn(label), LaggedStart(*[FadeIn(t) for t in row], lag_ratio=0.05), run_time=1.2)
            self.play(FadeIn(stats))
        self.play(Indicate(stats))
        note = Text(
            "On this tiny corpus the subword vocabulary is larger. On real text it is far smaller.",
            font_size=22,
            color=GREY_B,
        )
        self.play(FadeIn(note.to_edge(DOWN, buff=0.4)))

    # 8 ----------------------------------------------------------------------
    def bpe_merges(self) -> None:
        """Beat 8: Byte Pair Encoding, merging the most frequent pair step by step."""
        head = heading("Learning subwords: merge the most frequent pair")
        self.play(Write(head))

        mini = Counter({w: WORD_COUNTS[w] for w in ["walked", "walking", "jumped", "jumping"]})
        _, steps = train_bpe(mini, 8)

        def rows_for(splits: dict[str, list[str]], pair: tuple[str, str] | None) -> VGroup:
            """Draws the words as rows of piece boxes, with the matching pair in yellow.

            Args:
                splits: The current pieces of every word.
                pair: The pair to highlight, or None.

            Returns:
                The rows, placed at the left of the screen.
            """
            rows = VGroup()
            for w, pieces in splits.items():
                hot: set[int] = set()
                i = 0
                while pair and i < len(pieces) - 1:
                    if (pieces[i], pieces[i + 1]) == pair:
                        hot |= {i, i + 1}
                        i += 2
                    else:
                        i += 1
                boxes = VGroup(
                    *[
                        tok(p, color=YELLOW if j in hot else tok_color(p), fs=26, h=0.6, pad=0.25)
                        for j, p in enumerate(pieces)
                    ]
                )
                boxes.arrange(RIGHT, buff=0.08)
                count = Text(f"x{mini[w]}", font=MONO, font_size=22, color=GREY_B)
                rows.add(VGroup(count, boxes).arrange(RIGHT, buff=0.3))
            rows.arrange(DOWN, buff=0.3, aligned_edge=LEFT)
            return put(rows, -6.6, 2.4)

        def pair_panel(top: list[tuple[tuple[str, str], int]]) -> VGroup:
            """Draws the three most frequent pairs, the winner in yellow.

            Args:
                top: The most frequent (pair, count) entries, best first.

            Returns:
                The panel, placed at the right of the screen.
            """
            title = Text("most frequent pairs", font_size=24, color=GREY_B)
            lines = VGroup(
                *[
                    Text(f"{a} + {b}  ({n})", font=MONO, font_size=22, color=YELLOW if i == 0 else WHITE)
                    for i, ((a, b), n) in enumerate(top)
                ]
            ).arrange(DOWN, aligned_edge=LEFT, buff=0.18)
            return put(VGroup(title, lines).arrange(DOWN, aligned_edge=LEFT, buff=0.25), 2.3, 2.6)

        rows = rows_for(steps[0].before, None)
        vocab_title = put(Text("new pieces", font_size=24, color=GREY_B), 2.3, 0.5)
        vocab_lines = VGroup()
        self.play(FadeIn(rows), FadeIn(vocab_title))
        self.wait(1)

        panel: VGroup | None = None
        for step in steps:
            hot_rows = rows_for(step.before, step.pair)
            new_panel = pair_panel(step.top)
            self.play(
                ReplacementTransform(rows, hot_rows),
                FadeIn(new_panel) if panel is None else ReplacementTransform(panel, new_panel),
            )
            self.wait(0.6)
            merged = rows_for(step.after, None)
            line = Text(step.piece, font=MONO, font_size=22, color=PIECE_C if step.piece.startswith("##") else WORD_C)
            if len(vocab_lines):
                line.next_to(vocab_lines[-1], DOWN, buff=0.15, aligned_edge=LEFT)
            else:
                line.next_to(vocab_title, DOWN, buff=0.25, aligned_edge=LEFT)
            vocab_lines.add(line)
            self.play(ReplacementTransform(hot_rows, merged), FadeIn(line, shift=LEFT * 0.3))
            rows, panel = merged, new_panel
            self.wait(0.4)

    # 9 ----------------------------------------------------------------------
    def longest_match(self) -> None:
        """Beat 9: encoding a word with longest-match-first, including an unknown character."""
        head = heading("Encoding a word: longest match first")
        self.play(Write(head))
        rule = Text(
            "Take the longest piece in the vocabulary, then continue where it ended.", font_size=24, color=GREY_B
        )
        self.play(FadeIn(rule.to_edge(DOWN, buff=0.5)))

        for word in ["painter", "naïve"]:
            tries, final = trace_split(word, SUB)
            letters = VGroup(*[tok(ch, color=WORD_C, fs=34, h=0.75, pad=0.1) for ch in word]).arrange(RIGHT, buff=0.06)
            letters.move_to(LEFT * 3.4 + UP * 1.8)
            result = VGroup()
            result_label = Text("pieces:", font_size=24, color=GREY_B).move_to(LEFT * 5.7 + DOWN * 1.6)
            self.play(FadeIn(letters), FadeIn(result_label))

            bracket: SurroundingRectangle | None = None
            log = VGroup()
            for start, end, piece, ok in tries:
                new_bracket = SurroundingRectangle(letters[start:end], color=GREEN_C if ok else YELLOW, buff=0.07)
                line = Text(
                    f"{piece}  {'found' if ok else 'no'}", font=MONO, font_size=22, color=GREEN_C if ok else RED_C
                )
                log.add(line)
                log.arrange(DOWN, aligned_edge=LEFT, buff=0.12)
                put(log, 2.2, 2.6)
                self.play(
                    Create(new_bracket) if bracket is None else ReplacementTransform(bracket, new_bracket),
                    FadeIn(line),
                    run_time=0.5,
                )
                bracket = new_bracket
                if ok:
                    self.play(letters[start:end].animate.set_color(PIECE_C), run_time=0.4)
                    token = tok(piece, fs=26)
                    token.next_to(result[-1] if len(result) else result_label, RIGHT, buff=0.15)
                    result.add(token)
                    self.play(FadeIn(token), run_time=0.4)
                    self.play(FadeOut(log), run_time=0.3)  # the next piece starts a fresh list
                    log = VGroup()
            if final == [UNK]:
                note = Text(f'no piece for "{word[2]}": the whole word becomes [UNK]', font_size=26, color=RED_C)
                self.play(
                    FadeOut(result),
                    FadeIn(tok(UNK).next_to(result_label, RIGHT, buff=0.15)),
                    FadeIn(note.move_to(DOWN * 2.4)),
                )
            self.wait(1.5)
            self.play(FadeOut(*[m for m in self.mobjects if m not in (head, rule)]))

    # 10 ---------------------------------------------------------------------
    def special_tokens_and_batching(self) -> None:
        """Beat 10: the five special tokens, a sentence pair, and a padded batch."""
        head = heading("Special tokens")
        self.play(Write(head))

        purposes = [
            (PAD, "fills short\nsentences up to\nthe batch length"),
            (UNK, "stands in for\nanything not in\nthe vocabulary"),
            (CLS, "first token; its\nvector summarises\nthe whole input"),
            (SEP, "marks the end\nof a sentence"),
            (MASK, "hides a word for\nthe model to guess\n(Chapter 8)"),
        ]
        cards = VGroup()
        for t, why in purposes:
            card = VGroup(
                tok(t, fs=26),
                Text(f"id {SUB[t]}", font=MONO, font_size=20, color=GREY_B),
                Text(why, font_size=22, line_spacing=0.9),
            )
            cards.add(card.arrange(DOWN, buff=0.3))
        cards.arrange(RIGHT, buff=0.55, aligned_edge=UP).move_to(UP * 0.2)
        self.play(LaggedStart(*[FadeIn(c, shift=UP * 0.2) for c in cards], lag_ratio=0.4), run_time=4)
        self.wait(1)
        self.clear_except(head)

        a, b = "Tom walks to the bank.", "The bank gave Tom a loan."
        enc = encode(a, b, max_length=20)
        head2 = heading("Encoding a sentence pair")
        self.play(ReplacementTransform(head, head2))
        sub = Text(f'"{a}"   +   "{b}"', font_size=24, color=GREY_B).next_to(head2, DOWN, buff=0.35)
        self.play(FadeIn(sub))

        cw, rh = 0.95, 0.5
        labels = ["token", "input_ids", "token_type_ids", "attention_mask"]
        data = [enc.tokens, [str(i) for i in enc.ids], [str(t) for t in enc.types], [str(m) for m in enc.mask]]
        half = len(enc.ids) // 2  # two stacked halves, so that the text can be large
        blocks: list[VGroup] = []
        row_groups: list[VGroup] = []
        for first in (0, half):
            block = VGroup()
            for r, (lab, vals) in enumerate(zip(labels, data)):
                cells = VGroup()
                for c in range(first, first + half):
                    v = vals[c]
                    cell = Text(v, font=MONO, font_size=20, color=tok_color(v) if r == 0 else WHITE)
                    cell.move_to(RIGHT * (c - first) * cw + DOWN * r * rh)
                    if (r == 2 and v == "1") or (r == 3 and v == "0"):
                        hue = ORANGE if r == 2 else RED_C
                        cell = VGroup(SurroundingRectangle(cell, color=hue, buff=0.08).set_fill(hue, 0.25), cell)
                    cells.add(cell)
                name = Text(lab, font=MONO, font_size=18, color=GREY_B)
                name.move_to([cells[0].get_left()[0] - 0.3 - name.width / 2, cells[0].get_y(), 0])
                row_groups.append(VGroup(name, cells))
                block.add(name, cells)
            blocks.append(block)
        VGroup(*blocks).arrange(DOWN, buff=0.6).move_to(DOWN * 0.6)
        for g in row_groups:
            self.play(FadeIn(g[0]), LaggedStart(*[FadeIn(c) for c in g[1]], lag_ratio=0.05), run_time=1.0)
        self.wait(1)
        self.clear_except(head2)

        head3 = heading("Batching: truncation, padding and the attention mask")
        self.play(ReplacementTransform(head2, head3))
        batch = [
            "The bat flew out of the cave.",
            "Tom went to bed early.",
            "The children are dancing together in the garden today.",
        ]
        encs = [encode(s, max_length=12) for s in batch]
        for y, title, key in [(0.9, "input_ids", "ids"), (-1.8, "attention_mask", "mask")]:
            matrix = grid([[str(v) for v in getattr(e, key)] for e in encs], col_w=0.68, row_h=0.5, fs=22, header=False)
            matrix.move_to([0, y, 0])
            for row in matrix:
                for cell in row:
                    if cell.text == "0":
                        cell.set_color(GREY_B)
            frame = SurroundingRectangle(matrix, color=GREY_B, buff=0.25)
            caption = Text(f"{title}  (3 x 12)", font=MONO, font_size=22).next_to(frame, UP, buff=0.15)
            self.play(FadeIn(matrix), Create(frame), FadeIn(caption))
            if key == "mask":
                self.play(*[c.animate.set_color(RED_C) for row in matrix for c in row if c.text == "0"])
        cut = decode(encs[2].ids)
        note = Text(
            f'Row 3 was longer than 12 tokens, so it was cut to: "{cut}"',
            font_size=24,
            color=YELLOW,
        ).to_edge(DOWN, buff=0.4)
        self.play(Write(note))
