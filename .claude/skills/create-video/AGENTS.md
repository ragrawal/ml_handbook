# Video work: how we make a video here

Read this first when you work in `scenes/` or `resources/video/`. It lives in the skill folder, next to
`SKILL.md`, because `scenes/` holds only Python files. Update it when the user corrects how
a video is made, so the next video is easier. The how-to for the code and the
render is in `SKILL.md`.

## The script is the source of truth

The user edits `script.md`. The scene code, its block marks and stamps are made from it. When the two disagree,
the script wins. Never edit the spoken words. Update the code with the loop in `SKILL.md` ("Update everything from the script").

## What the user makes

- Explainer videos on ML ideas, grouped in a series. First series: `bert/` (code in `scenes/bert/`, text in `resources/video/bert/`)
  (build a small BERT from scratch). It follows `book/content/*.ipynb`.
- The user records the voice-over. Manim plays in the background.
- No code on screen. Ideas only. The code lives in the notebook, and the
  description links to it.
- Every video explains the motivation and the intuition first. The mechanism
  comes second.

## Layout

Three roots with the same relative paths. The full picture is in `resources/video/README.md`.

```
scenes/<series>/NN-<topic>/       CODE: only .py files: common.py, sNN_<name>.py
resources/video/<series>/NN-<topic>/   INPUTS: script.md (speech + cues), video.toml, blog.md
resources/video/<series>/NN-<topic>/voice/<scene>.wav     INPUTS: the user's voice (Git LFS)
resources/video/channel/music/    INPUTS: music beds and LICENSES.md
build/video/<series>/NN-<topic>/  OUTPUT: git-ignored. final.mp4, media/, work/
tools/build_video.py              builds final.mp4 from the three roots
```

- Number folders in watch order: `01-`, `02-`, ... Use lowercase and hyphens.
- Scene numbers are the same in `script.md` and in the code. The scene file
  `sNN_<name>.py` has the same number as `## Scene N` in the script.
- Channel-level material: `resources/video/channel/README.md` (name, promise, look)
  and `scenes/channel/splash/unboxing_ml_intro.py`, the 8.5-second 3D splash that plays before every
  video. It is the same for every series and does not mention any topic.
- One folder is one video. Work on one video at a time, unless the user says
  otherwise.

## Order of work for a new video

1. Write the story first: one question, one "aha", and the hook to the next
   video. Ask the user to confirm before you write the full script.
2. `script.md`: spoken words, warm and plain, short sentences. About 145
   spoken words per minute. Cut each scene into `### Block N: title` blocks. A block holds
   the `@manim` cues (what the viewer sees), any `@note` lines (for the builder, not shown) and the words that are said while they play.
3. Check the cues: each beat of the story has one, and each cue says what appears, in what order.
4. `common.py` and one `sNN_<name>.py` per scene (one class each).
5. Render a low-quality preview and look at frames before you say it works.
6. `blog.md` last.

## Story rules the user has chosen

- Five beats: pain, obvious try, it breaks, idea, payoff and hook.
  Repeat try and break as often as the topic needs.
- Show each failure on screen before the fix.
- Open with the pain, not with a definition. Define a term at the point where
  the viewer needs it.
- End each video on a question that the next video answers. The last frame of
  one video is the first frame of the next.
- Keep one running example per video. In this series: the house column
  `front view` (ocean front, river front, school, playground, park, mountain),
  the word "bank", and "walk / walks".
- Say "video" and "series", never "chapter" or "book". Pick one term and keep
  it ("key" first, then "token", said out loud once).
- Cut anything that is code-talk (class names, helper functions) from the
  spoken text.

## How the user explains things (from the book and from our sessions)

The book (`book/content/01-05`) and the user's edits in this repo show one habit:
**start from a task, try the obvious thing, let it fail, then fix it.**

- Open with a concrete task: "Assume we are asked to predict house prices."
  Never open with a definition.
- Use one small toy example all the way through. Make the numbers small enough to
  read by eye.
- Try the obvious or brute-force way first (the error distribution, the neighbour
  search, the index). Show what it costs or where it lies. Then bring the better
  idea. Examples: accuracy on a skewed set, `3^n` neighbours, `river front - ocean
  front = 2`.
- Ask the question the viewer would ask: "Could the model just use the index?"
- Use a physical picture for the idea: an on/off switch, a column of houses, "our
  eyes follow the slope down".
- Say the name of the idea after the viewer has seen it. Embedding, encoding,
  encoder come at the end of the one-hot scene, not the start.
- "Let the data tell us" beats "I decide": counts, merges and vectors come from
  the data in the notebook.
- Build by hand, then compare with the library in the notebook. The video says
  "the notebook does this too" and does not show code.
- Close with limits ("More things to consider") and the next problem.
- Voice: first person, plain words, short sentences, no hype.
- Numbers show up on screen only when they carry the point (20 x 500,000 =
  10,000,000).

## Build a finished video

`uv run --group animations python tools/build_video.py <series>/NN-topic [-q l|m|h]`

Splash first, then the scenes with the user's voice on each, then the music under the voice.
The build stretches each scene's holds to the length of its voice file. Details and rules
are in `resources/video/README.md`.

- A voice file is named after the scene (`02_one_hot.wav`).
- Never commit anything under `build/`. Commit voice and music only under `resources/`.
- Today's voice files are `say` placeholders and the music is a synthesised placeholder.
  Tell the user when you add or replace one.

## Visual language

The full list is in `resources/video/<series>/README.md`. In short: yellow is what I am
talking about, red is what breaks, teal is what works, grey is a note. One idea
on screen at a time. Reveal things in the order they are spoken.

## Writing scene files

- Manim Community (installed through `uv --group animations`). Use `Text`, not
  `MathTex`, so no LaTeX is needed.
- One file per scene: `s02_one_hot.py` holds `class OneHot(VideoScene)` and one method,
  `build`. `VideoScene` (in `common.py`) adds `hold`, a 2 s end hold and a fade-out.
- Scenes are independent. A scene draws everything it needs. Share code through
  `common.py` (for example `description_card()`), never objects. The last scene of a
  video sets `fade_out = False`.
- Pacing follows the voice, so use `self.hold(n)`, never `self.wait`. The build sets
  `VIDEO_PACES` per scene (or per block) to stretch the holds to the voice. Write the nominal run time
  shorter than the spoken time. Start each block with `self.block()`: the `polish-video` skill uses it
  to line the block up with the words.
- Numbers on screen must be computed in code or taken from the notebook. Mark
  made-up values with "illustrative" in a comment.
- Python style (from `~/AGENTS.md`): annotate every function, Google-style
  docstrings, no bare `Any`. `uvx ruff check scenes` and
  `uv run --group animations --with mypy mypy --explicit-package-bases <video folder>` must pass. Use tuples
  for positions (`move_to((x, y, 0))`), because mypy rejects lists.
- Label placement is the usual bug. Check every `next_to` on a frame, and keep
  arrows from crossing text.

## Render and check

From the repo root, with `b() { uv run --group animations python tools/build_video.py <series>/NN-topic "$@"; }`:

```
b -s 2        # one scene with its voice (preview/), about 20 s when warm
b             # full draft at 480p
b -q h        # final
```

- A scene's clip is in `build/video/<series>/NN-topic/media/<scene>/videos/...`. `build/` is git-ignored.
- Check a frame near the end of each scene before you report that it works:

```
ffmpeg -ss <seconds> -i <clip.mp4> -frames:v 1 frame.png
```

- Frames only show a still. Say so when motion and timing are not checked.

## How the user likes to work

- Short answers. Say what you did, then what is not checked.
- The user decides the story. Give one recommendation, not a menu.
- Do not edit `book/content/*.ipynb` while you work on a video. The user edits
  it. If the notebook text and the video disagree, tell the user.
- Do not commit or push unless the user asks. Keep video files out of commits.
- The old `animations/` folder is from an earlier attempt. Ignore it unless the
  user brings it up.

## Open questions

- Which editor the user uses to put voice and clips together. Ask once, then
  write it here.
- Whether `blog.md` is a copy of the spoken text or a rewrite.
