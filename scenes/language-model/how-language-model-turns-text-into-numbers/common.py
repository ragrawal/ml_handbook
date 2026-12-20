"""Visual defaults and narration pacing for this video."""

import json
import os
from pathlib import Path

from manim import FadeOut, ManimColor, Scene, config

BACKGROUND = ManimColor("#070B14")
FONT = "Helvetica Neue"
config.background_color = BACKGROUND

PACES = [float(pace) for pace in os.environ.get("VIDEO_PACES", os.environ.get("VIDEO_PACE", "1.0")).split(",")]
MARKS = os.environ.get("VIDEO_MARKS")


class VideoScene(Scene):
    """Base scene with pace-aware holds and block timing for the video build."""

    fade_out = True

    def block(self) -> None:
        """Record the start of the next script block."""
        self._starts.append(self.time)

    def hold(self, seconds: float) -> None:
        """Wait at the current block's pace.

        Args:
            seconds: Hold length at normal pace.
        """
        pace = PACES[min(max(len(self._starts), 1), len(PACES)) - 1]
        self.wait(seconds * pace)

    def build(self) -> None:
        """Draw the scene described by the script."""
        raise NotImplementedError

    def construct(self) -> None:
        """Build the scene and publish its block timings."""
        self._starts: list[float] = []
        self.build()
        self.hold(2)
        if self.fade_out and self.mobjects:
            self.play(FadeOut(*self.mobjects), run_time=0.6)
        if MARKS:
            Path(MARKS).write_text(json.dumps({"blocks": self._starts, "end": self.time}))
