"""Scene 1: numbers give a price, a text description does not fit the model."""

from common import BREAK, NOTE, OK, VideoScene, caption, card, description_card
from manim import (
    DOWN,
    LEFT,
    RIGHT,
    UP,
    WHITE,
    Arrow,
    Circle,
    Create,
    Cross,
    FadeIn,
    FadeOut,
    Line,
    Polygon,
    Rectangle,
    Square,
    Text,
    Transform,
    VGroup,
    Write,
    there_and_back,
)


def photo_card() -> VGroup:
    """Draws the listing photo, a simple picture icon (a sun over a hill).

    Returns:
        A card with the label "photo" above the picture.
    """
    frame = Rectangle(width=1.8, height=1.2, color=NOTE)
    sun = Circle(radius=0.15, color=NOTE).move_to(frame.get_corner(UP + RIGHT) + (-0.4, -0.35, 0))
    hill = Polygon(
        frame.get_corner(DOWN + LEFT), frame.get_bottom() + (0.1, 0.55, 0), frame.get_corner(DOWN + RIGHT), color=NOTE
    )
    return card(VGroup(Text("photo", font_size=22, color=NOTE), VGroup(frame, sun, hill)).arrange(DOWN, buff=0.15))


class Pain(VideoScene):
    """Numbers alone give a price. Then a text description bounces off the model."""

    def build(self) -> None:
        """Scene 1: numbers alone give a price. A text description does not fit the model."""
        self.block()  # Block 1: Numbers in, a price out [cues 83aba238 words 293a7376]
        # illustrative numbers: 28, 1,500, 2 and $412K
        feature_texts = [Text(t, font_size=22) for t in ("age: 28 years", "size: 1,500 sq ft", "bedrooms: 2")]
        features = VGroup(*feature_texts).arrange(DOWN, aligned_edge=LEFT, buff=0.18)
        body = Rectangle(width=3.0, height=1.6, color=WHITE).move_to(features)
        roof = Polygon(
            body.get_corner(UP + LEFT) + LEFT * 0.2,
            body.get_corner(UP + RIGHT) + RIGHT * 0.2,
            body.get_top() + UP * 0.8,
            color=WHITE,
        )
        house = VGroup(roof, body, features).move_to((-5.0, 0.1, 0))
        model = card(Text("House Price\nPrediction Model", font_size=28), WHITE, buff=0.4).move_to((0, 0.1, 0))
        price = Text("$412K", font_size=36, color=OK).move_to((5.0, 0.1, 0))
        formula = Text("Price = β + θ1 × age + θ2 × size + θ3 × bedrooms", font_size=24)
        formula.next_to(model, DOWN, buff=0.6)
        arrow_in = Arrow(house.get_right(), model.get_left(), buff=0.2)
        arrow_out = Arrow(model.get_right(), price.get_left(), buff=0.2)

        self.play(FadeIn(model), run_time=0.6)
        self.play(Write(formula), run_time=1.2)
        self.play(Create(roof), Create(body), run_time=0.8)
        self.play(Write(features), run_time=0.8)
        self.play(Create(arrow_in), run_time=0.5)
        flow = [t.copy().animate.scale(0.5).move_to(model).set_opacity(0) for t in feature_texts]
        self.play(*flow, run_time=0.8)
        self.play(Create(arrow_out), Write(price), run_time=0.6)
        note = caption("Numbers go in, a number comes out.")
        self.play(FadeIn(note), run_time=0.5)
        self.hold(2)

        self.block()  # Block 2: A lot of what we know is not a number [cues 51e899c0 words 5e5718ef]
        pipeline = VGroup(house, model, price, arrow_in, arrow_out)
        # shortcut: the formula fades out so the connector of block 3 does not cross it.
        self.play(
            Transform(note, caption("But a lot of what we know is not a number.")),
            FadeOut(formula),
            pipeline.animate.scale(0.75).move_to((0, 2.0, 0)),
        )
        description = description_card().move_to((-3.4, -1.3, 0))
        photo = photo_card().move_to((3.4, -1.3, 0))
        self.play(FadeIn(description), FadeIn(photo))
        self.hold(2)

        self.block()  # Block 3: Text just bounces off [cues 17679006 words 6551e218]
        self.play(description.animate.move_to((-3.4, -0.3, 0)), rate_func=there_and_back, run_time=1.6)
        # An angled connector: up from the description, across, then up into the model.
        start, end = description.get_top(), model.get_bottom()
        mid_y = (start[1] + end[1]) / 2
        bend_a, bend_b = (start[0], mid_y, 0.0), (end[0], mid_y, 0.0)
        connector = VGroup(
            Line(start, bend_a, color=NOTE),
            Line(bend_a, bend_b, color=NOTE),
            Arrow(bend_b, end, buff=0.1, color=NOTE),
        )
        cross = Cross(Square(0.7).move_to(((start[0] + end[0]) / 2, mid_y, 0.0)), stroke_color=BREAK, stroke_width=8)
        self.play(Create(connector))
        self.play(
            Create(cross),
            Transform(note, caption("Models like this are not built to take text directly.", BREAK)),
        )
        self.hold(4)

        self.block()  # Block 4: Where this series goes [cues 5ddf6cda words 436c8daa]
        self.hold(6)  # plain fade into scene 2: the picture stays while the series is introduced
