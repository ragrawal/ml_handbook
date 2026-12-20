"""A chat question and a house listing introduce the need to encode text."""

from common import BACKGROUND, FONT, VideoScene
from manim import (
    DOWN,
    GREY_B,
    LEFT,
    RIGHT,
    TEAL,
    WHITE,
    YELLOW,
    AddTextLetterByLetter,
    Circle,
    FadeIn,
    FadeOut,
    Polygon,
    Rectangle,
    RoundedRectangle,
    SurroundingRectangle,
    Text,
    Transform,
    TransformFromCopy,
    VGroup,
)


class AFamiliarInteraction(VideoScene):
    """Show how a model's numeric inputs motivate turning words into numbers."""

    def build(self) -> None:
        """Draw the chat, price model and opening question in script order."""
        self.block()  # Block 1: A familiar interaction [cues 40a832a0 words 81948a40]
        question = Text("What does oceanfront mean?", font=FONT, font_size=36, disable_ligatures=True)
        bubble = SurroundingRectangle(question, corner_radius=0.24, buff=0.32, color=YELLOW)
        bubble.set_fill(YELLOW, opacity=0.08)
        self.play(FadeIn(bubble), run_time=0.5)
        self.play(AddTextLetterByLetter(question, run_time=3))

        label = Text("Language model.", font=FONT, font_size=36, color=WHITE).move_to((3.5, 0, 0))
        box = RoundedRectangle(width=4.6, height=2.0, corner_radius=0.16, color=GREY_B).move_to(label)
        port = Circle(radius=0.095, color=GREY_B, fill_color=BACKGROUND, fill_opacity=1)
        port.move_to(box.get_left())

        message = VGroup(bubble, question)
        self.play(message.animate.next_to(port, LEFT, buff=0.24), run_time=1.4)
        self.play(FadeIn(VGroup(box, label, port)), run_time=0.8)
        self.hold(12)

        self.block()  # Block 2: Numbers are easy to feed in [cues 49770153 words ecb2c194]
        card = RoundedRectangle(width=6.0, height=3.4, corner_radius=0.24, color=GREY_B)
        card.move_to((-3.3, 0, 0))
        roof = Polygon((-0.55, 0, 0), (0, 0.45, 0), (0.55, 0, 0), color=GREY_B)
        walls = Rectangle(width=0.8, height=0.56, color=GREY_B).next_to(roof, DOWN, buff=0)
        house = VGroup(roof, walls).move_to((-3.3, 0.94, 0))
        price_label = Text("Price model.", font=FONT, font_size=36, color=WHITE).move_to(box)
        self.play(FadeOut(message), FadeIn(card), FadeIn(house), Transform(label, price_label), run_time=1.2)
        self.hold(2.6)

        features = VGroup(
            Text("28 years", font=FONT, font_size=31),
            Text("1,500 square feet", font=FONT, font_size=31),
            Text("2 bedrooms", font=FONT, font_size=31),
        ).arrange(DOWN, buff=0.24)
        features.move_to((-3.3, -0.55, 0))
        for feature in features:
            self.play(FadeIn(feature), run_time=0.4)
            self.hold(0.85)

        self.play(FadeOut(card), run_time=0.35)
        for feature in features:
            self.play(feature.animate.set_color(TEAL).next_to(port, LEFT, buff=0.12), run_time=0.65)
            self.play(FadeOut(feature, target_position=port.get_center()), port.animate.set_color(TEAL), run_time=0.3)
        self.hold(1.5)

        listing_text = "Oceanfront, a short walk to school."
        listing = Text(listing_text, font=FONT, font_size=25, disable_ligatures=True)
        listing.move_to((-3.3, -0.55, 0))
        self.play(FadeIn(card), FadeIn(listing), port.animate.set_color(GREY_B), run_time=0.6)
        self.hold(2.8)
        oceanfront_letters = listing.chars[: len("Oceanfront")]
        walk_letters = listing.chars[listing_text.index("walk") : -1]
        self.play(oceanfront_letters.animate.set_color(YELLOW), walk_letters.animate.set_color(YELLOW), run_time=0.6)
        self.hold(1.8)

        listing_bubble = SurroundingRectangle(listing, corner_radius=0.2, buff=0.22, color=YELLOW)
        listing_bubble.set_fill(YELLOW, opacity=0.08)
        listing_message = VGroup(listing_bubble, listing)
        self.play(FadeOut(card), FadeOut(house), FadeIn(listing_bubble), run_time=0.55)
        self.play(listing_message.animate.next_to(port, LEFT, buff=0.24), run_time=1.2)
        self.hold(4.6)

        self.block()  # Block 3: The question this video answers [cues 3c4ada59 words a356a379]
        self.play(FadeOut(box), FadeOut(label), FadeOut(port), listing_message.animate.move_to((0, 0.65, 0)))
        topic = VGroup(
            Text("How do we turn text into numbers", font=FONT, font_size=38),
            Text("a model can learn from?", font=FONT, font_size=38),
        ).arrange(DOWN, buff=0.16)
        topic.move_to((0, 2.25, 0))
        self.hold(2)
        self.play(FadeIn(topic), run_time=0.65)
        self.hold(7)

        school_letters = listing.chars[listing_text.index("school") : -1]
        for row_y, word, letters in ((-0.65, "oceanfront", oceanfront_letters), (-1.55, "school", school_letters)):
            word_label = Text(word, font=FONT, font_size=33, color=YELLOW).move_to((-1.78, row_y, 0), aligned_edge=LEFT)
            empty_cell = RoundedRectangle(width=1.35, height=0.65, corner_radius=0.12, color=GREY_B)
            empty_cell.move_to((1.35, row_y, 0))
            self.play(TransformFromCopy(letters, word_label), FadeIn(empty_cell), run_time=0.65)
        self.hold(2)
