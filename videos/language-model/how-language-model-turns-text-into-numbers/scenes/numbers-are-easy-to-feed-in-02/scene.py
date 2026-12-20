"""Numeric house features enter a price model while listing text waits outside."""

from common import BACKGROUND, FONT, VideoScene
from manim import (
    DOWN,
    GREY_B,
    LEFT,
    TEAL,
    WHITE,
    YELLOW,
    Circle,
    FadeIn,
    FadeOut,
    Polygon,
    Rectangle,
    RoundedRectangle,
    SurroundingRectangle,
    Text,
    Transform,
    VGroup,
)


class NumbersAreEasyToFeedIn(VideoScene):
    """Show the difference between numeric features and listing text."""

    def build(self) -> None:
        """Replace the chat example, feed in the numbers, then pause the text."""
        self.block()  # Block 1:  [cues 49770153 words ecb2c194]
        model = RoundedRectangle(width=4.6, height=2, corner_radius=0.16, color=GREY_B).move_to((3.5, 0, 0))
        port = Circle(radius=0.095, color=GREY_B, fill_color=BACKGROUND, fill_opacity=1)
        port.move_to(model.get_left()).set_z_index(1)
        model_label = Text("Language model.", font=FONT, font_size=36, color=WHITE).move_to(model)
        question = Text("What does oceanfront mean?", font=FONT, font_size=36, disable_ligatures=True)
        chat_bubble = SurroundingRectangle(question, corner_radius=0.24, buff=0.32, color=YELLOW)
        chat_bubble.set_fill(YELLOW, opacity=0.08)
        chat = VGroup(chat_bubble, question).next_to(port, LEFT, buff=0.24)
        self.add(model, model_label, port, chat)

        card = RoundedRectangle(width=6.0, height=3.4, corner_radius=0.24, color=GREY_B)
        card.move_to((-3.3, 0, 0))
        roof = Polygon((-0.55, 0.79, 0), (0, 1.24, 0), (0.55, 0.79, 0), color=GREY_B)
        walls = Rectangle(width=0.8, height=0.56, color=GREY_B).next_to(roof, DOWN, buff=0)
        house = VGroup(roof, walls).move_to((-3.3, 0.94, 0))
        price_label = Text("Price model.", font=FONT, font_size=36, color=WHITE).move_to(model)
        self.play(FadeOut(chat), FadeIn(card), FadeIn(house), Transform(model_label, price_label), run_time=1.2)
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

        for feature in features:
            self.play(feature.animate.set_color(TEAL).next_to(port, LEFT, buff=0.12), run_time=0.65)
            self.play(FadeOut(feature, target_position=port.get_center()), port.animate.set_color(TEAL), run_time=0.3)
        self.hold(1.5)

        listing_text = "Oceanfront, a short walk to school."
        listing = Text(listing_text, font=FONT, font_size=25, disable_ligatures=True)
        listing.move_to((-3.3, -0.55, 0))
        self.play(FadeIn(listing), port.animate.set_color(GREY_B), run_time=0.6)
        self.hold(2.8)
        highlighted = Text(
            listing_text,
            font=FONT,
            font_size=25,
            disable_ligatures=True,
            t2c={"Oceanfront": YELLOW.to_hex(), "walk to school": YELLOW.to_hex()},
        ).move_to(listing)
        self.play(Transform(listing, highlighted), run_time=0.6)
        self.hold(1.8)
        listing_bubble = SurroundingRectangle(listing, corner_radius=0.2, buff=0.22, color=YELLOW)
        listing_bubble.set_fill(YELLOW, opacity=0.08)
        self.play(FadeOut(card), FadeOut(house), FadeIn(listing_bubble), run_time=0.55)
        self.play(VGroup(listing_bubble, listing).animate.next_to(port, LEFT, buff=0.24), run_time=1.2)
        self.hold(4.6)
