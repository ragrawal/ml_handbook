---
name: manim-video
description: Make or change an "Unboxing ML" explainer video in video/ (transcript, manim-prompt, scene.py, render and frame checks). Use when the user works on a video, a Manim scene, a transcript or a splash screen in this repo.
---

# Manim video for Unboxing ML

Read `video/AGENTS.md` first. It holds the story rules and the user's taste. This
skill is the how-to: the steps, the code pattern, and the traps.

## Steps

1. **Story.** One question, one "aha", one hook to the next video. Use the five
   beats: pain, obvious try, it breaks, idea, payoff and hook. Get the user's OK.
2. **`transcript.txt`.** Spoken words, scene by scene. About 145 words a minute.
3. **`manim-prompt.md`.** One section per transcript scene: on screen, motion,
   hand-off to the next scene.
4. **`scene.py`.** One class, one method per scene (same numbers as the transcript).
5. **Render low quality, look at frames.** Fix overlaps. Then report.
6. **Keep the three files in step.** A change to the scene means a change to the
   transcript and the prompt in the same turn.

## `scene.py` pattern

```python
def construct(self) -> None:
    scenes = [self.pain, self.one_hot, ...]  # comment out to iterate
    for i, scene in enumerate(scenes, 1):
        if ONLY_SCENES is not None and i not in ONLY_SCENES:
            continue
        self.next_section(f"{i:02d}_{scene.__name__}")
        scene()
        self.hold(2)
        if i == len(scenes):
            break  # hold the last frame: the next video opens on it
        kept = list(self.keep.values())
        gone = [m for m in self.mobjects if m not in kept]
        if gone:
            self.play(FadeOut(*gone))
```

`self.keep` is a `dict[str, Mobject]` set up in the class. Full example:
`video/bert/01-why-text-needs-vectors/scene.py`.

- `next_section` before each scene: `--save_sections` then gives one clip per scene.
  The editor lines clips up with the voice-over.
- `self.keep` hands objects to the next scene. Anything else fades out. Call
  `self.keep.clear()` when the next scene starts empty.
- `self.hold(n)` for pauses, never bare `self.wait`. `PACE` stretches all holds.
- `ONLY_SCENES = [n]` renders some scenes. A scene that reads `self.keep` needs
  the scene before it in the list.
- The user comments scenes out in `construct` while they iterate. Leave that as it
  is. Say so before a full render.
- `Text`, not `MathTex` (no LaTeX). Fonts: Helvetica Neue, Menlo.
- Positions are tuples: `move_to((x, y, 0))`. mypy rejects lists.
- `Text(..., t2c={...})` needs hex strings: `COLOR.to_hex()`.
- Numbers on screen are computed in code or taken from the notebook. Mark made-up
  values `# illustrative`.

## Visual language

Yellow = what I am talking about. Red = it breaks. Teal = it works. Grey = a note.
One idea on screen. Reveal in the order the words are spoken. Tokens are rounded
boxes. A colour per value (`KEY_COLORS`) stays the same across scenes.

## Teaching moves that worked (keep doing these)

- Show the failure on screen before the fix. A red cross, a bounce, a wrong result.
- Start from the simplest real case (numbers only, then add text). Then show why
  it is not enough.
- Replace an abstract term with a thing you can point to: a switch, an on/off
  signal, a column of houses.
- Do the same example by hand twice (river front, then park) before a general rule.
- Sequential indexes (0, 1, 2...), not random ones. People read them easier.
- Say what an index is: a name, not a size. `river front − ocean front = 2` and
  `mountain − playground = 2` are the same number with no shared meaning.
- Put the name of the idea last. Show the vector, then say "this is an embedding",
  "this is encoding", "the encoder is one-hot".
- End on the number that makes the next problem visible (20 × 500,000 cells).

## Render and check

From the repo root:

```
uv run --group animations manim render -ql --save_sections \
    --media_dir video/<series>/NN-topic/media \
    video/<series>/NN-topic/scene.py ClassName
```

- Clips: `media/videos/scene/480p15/sections/*.mp4`. `media/` is git-ignored.
- Frame near the end of a scene:
  `ffmpeg -ss <s> -i <clip>.mp4 -frames:v 1 frame.png`, then Read the PNG.
- Before you say "done": `uvx ruff format video && uvx ruff check video` and
  `uv run --group animations --with mypy mypy <scene.py>`.
- A still does not show motion or timing. Say that in the report.
- Splash (3D, `video/channel/splash/unboxing_ml_intro.py`): render with `-pql`
  to check, `-pqh` for final.

## Traps we hit

- `Icosahedron(radius=...)` raises `TypeError`. Rebuild from `vertex_coords` and
  `faces_list`.
- Labels on arrows overlap. Check every `next_to` on a frame.
- A leftover object from scene N shows in N+1. Clear `self.keep`.
- macOS `sed -i` needs `''`. Use the Edit tool instead.
- `rm dir/ix_*` with no match aborts in zsh. Avoid unmatched globs.
- Do not edit `book/content/*.ipynb`. The user edits it. Tell the user when the
  video and the notebook disagree.
- Do not commit video files (`.mp4`, `.mov`, `media/`).

## Not decided yet (ask once, then record in `video/AGENTS.md`)

- Brand colours (splash: cyan, teal, gold) against the series palette (yellow,
  red, teal, grey).
- The editor used for voice and music.
- Whether `blog.md` copies the transcript or rewrites it.
