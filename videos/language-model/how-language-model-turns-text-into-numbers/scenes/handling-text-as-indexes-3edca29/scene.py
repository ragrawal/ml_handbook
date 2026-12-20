"""Encode the front view of each house as a category index."""

from random import Random

from common import FONT, VideoScene
from manim import (
    LEFT,
    RIGHT,
    AnimationGroup,
    FadeIn,
    FadeOut,
    Indicate,
    LaggedStart,
    ManimColor,
    Rectangle,
    Text,
    TransformFromCopy,
    VGroup,
)


class StudioScene(VideoScene):
    def build(self) -> None:
        self.block()
        houses = (
            ("H-101", "28", "1,500", "2", "$345,000"),
            ("H-102", "12", "2,100", "3", "$485,000"),
            ("H-103", "46", "1,250", "2", "$295,000"),
            ("H-104", "5", "2,850", "4", "$695,000"),
            ("H-105", "19", "1,860", "3", "$419,000"),
            ("H-106", "8", "3,100", "5", "$749,000"),
            ("H-107", "34", "1,720", "3", "$372,000"),
            ("H-108", "3", "2,400", "4", "$589,000"),
        )
        headings = ("House ID", "Age (yr)", "Size (sq ft)", "Bedrooms", "Price")
        column_width = 2.1
        row_height = 0.61
        header_y = 2.30
        row_centers = [header_y - i * row_height for i in range(len(houses) + 1)]
        body_color = ManimColor("#E4EBF5")
        price_color = ManimColor("#FFD65A")
        view_colors = {
            "lake": ManimColor("#87E4DF"),
            "river": ManimColor("#82B5FF"),
            "school": ManimColor("#FFA68C"),
            "mountain": ManimColor("#CDB0FF"),
        }

        def make_column(heading, values, x, color=body_color):
            cells = VGroup(
                Text(heading, font=FONT, font_size=26, weight="BOLD", color=color),
                *(Text(value, font=FONT, font_size=30, color=color) for value in values),
            )
            for cell, y in zip(cells, row_centers, strict=True):
                cell.move_to((x, y, 0))
            return cells

        title = Text("Housing dataset", font=FONT, font_size=44, weight="BOLD")
        title.move_to((0, 3.20, 0))
        row_bands = VGroup()
        for index, y in enumerate(row_centers):
            fill = "#24334A" if index == 0 else ("#121D2F" if index % 2 else "#17243A")
            row_bands.add(
                Rectangle(
                    width=len(headings) * column_width,
                    height=row_height,
                    stroke_color="#32445E",
                    stroke_width=0.8,
                    fill_color=fill,
                    fill_opacity=1,
                ).move_to((0, y, 0))
            )

        columns = [
            make_column(
                heading,
                values,
                (index - 2) * column_width,
                price_color if heading == "Price" else body_color,
            )
            for index, (heading, values) in enumerate(zip(headings, zip(*houses), strict=True))
        ]
        features = VGroup(*columns[:-1])
        price = columns[-1]
        price_band = Rectangle(
            width=column_width,
            height=len(row_centers) * row_height,
            stroke_color=price_color,
            stroke_width=1.6,
            fill_color=price_color,
            fill_opacity=0.08,
        ).move_to((2 * column_width, (row_centers[0] + row_centers[-1]) / 2, 0))
        price_column = VGroup(price_band, price)

        self.play(FadeIn(title), FadeIn(row_bands), FadeIn(features), FadeIn(price_column), run_time=0.8)
        self.hold(8)

        self.block()
        views = ["lake", "river", "school", "mountain"] * 2
        Random(17).shuffle(views)
        frontview = make_column("Frontview", views, 1.5 * column_width)
        for view, cell in zip(views, frontview[1:], strict=True):
            cell.set_color(view_colors[view])

        self.play(
            row_bands.animate.stretch_to_fit_width((len(headings) + 1) * column_width),
            features.animate.shift(LEFT * column_width / 2),
            price_column.animate.shift(RIGHT * column_width / 2),
            run_time=0.85,
        )
        self.play(FadeIn(frontview), run_time=0.55)
        self.hold(8)

        self.block()
        house_id, age, size, bedrooms = columns[:-1]
        table_x = -3.25
        self.remove(features)
        self.add(house_id, age, size, bedrooms)
        self.play(
            FadeOut(age),
            FadeOut(size),
            FadeOut(bedrooms),
            FadeOut(price_column),
            row_bands.animate.stretch_to_fit_width(2 * column_width).set_x(table_x),
            house_id.animate.set_x(table_x - column_width / 2),
            frontview.animate.set_x(table_x + column_width / 2),
            run_time=0.8,
        )

        lookup_x = 3.65
        lookup_bands = VGroup(*[band.copy() for band in row_bands[:5]])
        lookup_bands.stretch_to_fit_width(3.8).set_x(lookup_x)
        lookup_heading = VGroup(
            Text("Frontview", font=FONT, font_size=26, weight="BOLD", color=body_color)
            .move_to((lookup_x - 0.85, header_y, 0)),
            Text("Index", font=FONT, font_size=26, weight="BOLD", color=body_color)
            .move_to((lookup_x + 1.05, header_y, 0)),
        )
        self.play(FadeIn(lookup_bands), FadeIn(lookup_heading), run_time=0.5)
        self.hold(1)

        entries = {}
        view_cells = list(zip(views, frontview[1:], strict=True))
        for view, cell in view_cells:
            if view in entries:
                label, _ = entries[view]
                duplicate = label.copy()
                self.play(TransformFromCopy(cell, duplicate, path_arc=0.35), run_time=0.55)
                self.remove(duplicate)
                self.play(Indicate(label, color=view_colors[view]), run_time=0.3)
                continue

            index = len(entries)
            y = row_centers[index + 1]
            label = cell.copy().move_to((lookup_x - 0.85, y, 0))
            number = Text(str(index), font=FONT, font_size=30, color=view_colors[view])
            number.move_to((lookup_x + 1.05, y, 0))
            self.play(TransformFromCopy(cell, label, path_arc=0.35), run_time=0.55)
            self.play(FadeIn(number), run_time=0.25)
            entries[view] = label, number

        self.hold(1)
        replacements = []
        for view, cell in view_cells:
            _, number = entries[view]
            encoded = number.copy().move_to(cell)
            replacements.append(
                AnimationGroup(
                    TransformFromCopy(number, encoded, path_arc=-0.3),
                    FadeOut(cell),
                )
            )
        self.play(LaggedStart(*replacements, lag_ratio=0.18), run_time=2.1)
        self.hold(3)

        self.block()
        self.play(FadeOut(*self.mobjects), run_time=0.6)

        river = "river (1)"
        lake = "lake (2)"
        mountain = "mountain (0)"
        equation = VGroup(
            Text(
                f"| {river} − {lake} |",
                font=FONT,
                font_size=46,
                color=body_color,
                t2c={river: view_colors["river"], lake: view_colors["lake"]},
            ),
            Text(
                f"= | {river} − {mountain} | = 1",
                font=FONT,
                font_size=46,
                color=body_color,
                t2c={river: view_colors["river"], mountain: view_colors["mountain"]},
            ),
        ).arrange(RIGHT, buff=0.20).set_y(0.5)
        if equation.width > self.camera.frame_width - 1.2:
            equation.scale_to_fit_width(self.camera.frame_width - 1.2)
        caption = Text(
            "Numerical Indexes carry no meaningful information.",
            font=FONT,
            font_size=33,
            color=body_color,
        ).move_to((0, -2.45, 0))

        self.play(FadeIn(equation[0]), run_time=0.55)
        self.hold(2)
        self.play(FadeIn(equation[1]), run_time=0.55)
        self.play(FadeIn(caption), run_time=0.55)
        self.hold(6)
