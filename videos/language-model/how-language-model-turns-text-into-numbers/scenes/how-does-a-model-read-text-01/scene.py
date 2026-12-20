"""Show which parts of a house listing a numerical model can use."""

from common import BACKGROUND, FONT, VideoScene
from manim import (
    DOWN,
    GREY_B,
    LEFT,
    ORIGIN,
    RED,
    RIGHT,
    TEAL,
    UP,
    YELLOW,
    Arrow,
    Circle,
    Create,
    FadeIn,
    GrowArrow,
    Polygon,
    Rectangle,
    RoundedRectangle,
    Text,
    Transform,
    TransformFromCopy,
    VGroup,
    VMobject,
)


class AFamiliarInteraction(VideoScene):
    """Feed house features into a price equation, then introduce listing text."""

    def build(self) -> None:
        """Draw the numerical pipeline and the blocked description in beat order."""
        self.block()  # Numbers are easy to feed in
        model_box = RoundedRectangle(width=4.9, height=1.16, corner_radius=0.16, color=GREY_B)
        model_box.set_fill(GREY_B, opacity=0.08)
        model_label = VGroup(
            Text("House Price", font=FONT, font_size=31),
            Text("Prediction Model", font=FONT, font_size=31),
        ).arrange(DOWN, buff=0.1).move_to(model_box)
        model = VGroup(model_box, model_label)
        self.play(FadeIn(model), run_time=0.7)
        self.hold(0.9)

        variables = tuple(Text(name, font=FONT, font_size=28) for name in ("age", "size", "bedrooms"))
        equation = VGroup(
            Text("Price = β", font=FONT, font_size=28),
            *(
                VGroup(Text(f"+ θ{subscript} ×", font=FONT, font_size=28), variable).arrange(RIGHT, buff=0.13)
                for subscript, variable in zip("₁₂₃", variables, strict=True)
            ),
        ).arrange(RIGHT, buff=0.16)
        equation.next_to(model, DOWN, buff=0.55, aligned_edge=LEFT).shift(LEFT * 0.18)
        for term in equation:
            self.play(FadeIn(term), run_time=0.42)
        self.hold(0.9)

        walls = Rectangle(width=2.85, height=1.48, color=GREY_B).move_to((-4.85, 0, 0))
        roof = Polygon(LEFT * 1.425, UP * 0.72, RIGHT * 1.425, color=GREY_B)
        roof.next_to(walls, UP, buff=0)
        house = VGroup(walls, roof)
        self.play(FadeIn(house, shift=RIGHT * 0.25), run_time=0.65)

        rows = VGroup()
        numbers = []
        for label, value, unit in (("age:", "28", "years"), ("size:", "1,500", "sq ft"), ("bedrooms:", "2", "")):
            number = Text(value, font=FONT, font_size=24)
            row = VGroup(Text(label, font=FONT, font_size=24), number)
            if unit:
                row.add(Text(unit, font=FONT, font_size=24))
            rows.add(row.arrange(RIGHT, buff=0.11))
            numbers.append(number)
        rows.arrange(DOWN, buff=0.17, aligned_edge=LEFT).move_to(walls)
        rows.align_to(walls, LEFT).shift(RIGHT * 0.24)
        for row in rows:
            self.play(FadeIn(row), run_time=0.32)
            self.hold(0.55)

        input_arrow = Arrow(walls.get_right(), model_box.get_left(), buff=0.12, color=GREY_B, stroke_width=3)
        self.play(GrowArrow(input_arrow), run_time=0.45)
        self.hold(0.65)

        inputs = VGroup()
        for number, variable in zip(numbers, variables, strict=True):
            value = number.copy().set_color(TEAL).next_to(variable, DOWN, buff=0.16)
            self.play(TransformFromCopy(number, value), variable.animate.set_color(TEAL), run_time=0.63)
            inputs.add(value)

        output_arrow = Arrow(
            model_box.get_right(), model_box.get_right() + RIGHT * 1.15, buff=0.12, color=TEAL, stroke_width=3
        )
        price = Text("$412K", font=FONT, font_size=43, color=TEAL).next_to(output_arrow, RIGHT, buff=0.14)
        caption = Text("Numbers go in, a number comes out.", font=FONT, font_size=30, color=GREY_B)
        caption.to_edge(DOWN, buff=0.38)
        self.play(GrowArrow(output_arrow), run_time=0.45)
        self.play(FadeIn(price, shift=RIGHT * 0.28), FadeIn(caption), run_time=0.55)
        self.hold(3.5)

        self.block()  # A lot of what we know is not a number
        pipeline = VGroup(house, rows, input_arrow, model, equation, inputs, output_arrow, price)
        self.add(pipeline)
        text_caption = Text(
            "But a lot of what we know is not a number.", font=FONT, font_size=30, color=GREY_B
        ).to_edge(DOWN, buff=0.38)
        self.play(
            pipeline.animate.scale(0.82, about_point=ORIGIN).shift(UP * 1.38),
            Transform(caption, text_caption),
            run_time=0.9,
        )
        self.hold(3.2)

        card = RoundedRectangle(width=2.7, height=1.5, corner_radius=0.16, color=GREY_B)
        card.set_fill(GREY_B, opacity=0.08).next_to(walls, DOWN, buff=1.2)
        card_label = Text("description", font=FONT, font_size=22, color=GREY_B)
        description = Text(
            "Oceanfront,\nnear the school.",
            font=FONT,
            font_size=24,
            t2c={"Oceanfront": YELLOW.to_hex(), "school": YELLOW.to_hex()},
        )
        card_text = VGroup(card_label, description).arrange(DOWN, buff=0.16, aligned_edge=LEFT)
        card_text.move_to(card).align_to(card, LEFT).shift(RIGHT * 0.24)
        self.play(FadeIn(VGroup(card, card_text), shift=UP * 0.16), run_time=0.65)
        self.hold(5.6)

        start = card.get_right()
        end = model_box.get_left() + DOWN * 0.28
        elbow_x = (start[0] + end[0]) / 2
        lower_corner = (elbow_x, start[1], 0)
        upper_corner = (elbow_x, end[1], 0)
        connector = VMobject(color=GREY_B, stroke_width=3)
        connector.set_points_as_corners([start, lower_corner, upper_corner, end])
        self.play(Create(connector), run_time=0.85)
        stop = Circle(radius=0.21, stroke_width=0, fill_color=BACKGROUND, fill_opacity=1)
        stop.move_to((elbow_x, start[1] + 0.5, 0))
        cross = Text("×", font=FONT, font_size=43, color=RED).move_to(stop)
        self.play(FadeIn(VGroup(stop, cross), scale=0.8), run_time=0.35)
        self.hold(5)
