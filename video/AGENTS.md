# Video work: how we make a video here

Read this first when you work in `video/`. Update it when the user corrects how
a video is made, so the next video is easier. The how-to for the code and the
render is in the skill `.claude/skills/manim-video/SKILL.md`.

## What the user makes

- Explainer videos on ML ideas, grouped in a series. First series: `video/bert/`
  (build a small BERT from scratch). It follows `book/content/*.ipynb`.
- The user records the voice-over. Manim plays in the background.
- No code on screen. Ideas only. The code lives in the notebook, and the
  description links to it.
- Every video explains the motivation and the intuition first. The mechanism
  comes second.

## Layout

```
video/<series>/README.md          series overview, shared colours and rules
video/<series>/NN-<topic>/
    transcript.txt                what the user says, scene by scene
    manim-prompt.md               what is on screen, scene by scene
    scene.py                      the Manim code
    blog.md                       the blog post (later)
```

- Number folders in watch order: `01-`, `02-`, ... Use lowercase and hyphens.
- Scene numbers are the same in the transcript, the prompt and the code. The
  scene method in `scene.py` has the same number as the transcript scene.
- Channel-level material is in `video/channel/`: `README.md` (name, promise, look)
  and `splash/unboxing_ml_intro.py`, the 8.5-second 3D splash that plays before every
  video. It is the same for every series and does not mention any topic.
- One folder is one video. Work on one video at a time, unless the user says
  otherwise.

## Order of work for a new video

1. Write the story first: one question, one "aha", and the hook to the next
   video. Ask the user to confirm before you write the full script.
2. `transcript.txt`: spoken words, warm and plain, short sentences. About 145
   spoken words per minute.
3. `manim-prompt.md`: one section per transcript scene (on screen, animation,
   what leads to the next scene).
4. `scene.py`: one `Scene` class, one method per scene.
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
  transcript.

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

## Assets and the full pipeline (plan)

Goal: a video is built from the splash, the scene clips, the voice and the music,
with little hand work.

```
video/assets/
    splash/        final splash render (one file, used by every video)
    brand/         logo, colours.py, fonts note
    audio/music/   background tracks (one per mood), with a LICENSES.md
    audio/sfx/     short sounds (whoosh, tick)
video/<series>/NN-topic/
    transcript.txt  manim-prompt.md  scene.py  blog.md
    audio/voice.wav          the user's recording (git-ignored)
    media/                   Manim clips (git-ignored)
    final/                   assembled video (git-ignored)
    timeline.yaml            order of clips, voice, music level (to write later)
```

- Large files (`.mp4`, `.wav`, `.mp3`) stay out of git. Put them in cloud storage
  or Git LFS. Keep only `LICENSES.md` and `timeline.yaml` in git.
- The assemble step (ffmpeg or a typer CLI) reads `timeline.yaml`: splash, then the
  section clips, then voice on top, music ducked under the voice.
- Not built yet. Build it after video 1 is recorded, when the real timings are known.

## Visual language

The full list is in `video/<series>/README.md`. In short: yellow is what I am
talking about, red is what breaks, teal is what works, grey is a note. One idea
on screen at a time. Reveal things in the order they are spoken.

## Writing `scene.py`

- Manim Community (installed through `uv --group animations`). Use `Text`, not
  `MathTex`, so no LaTeX is needed.
- One class per video. One method per transcript scene. The method name says
  what the scene is about. `next_section` runs before every scene, so each
  scene renders as its own clip.
- Pacing follows the voice, so use `self.hold(n)`. `PACE` at the top stretches
  all holds. The nominal run time is shorter than the spoken time. Stretch it
  after the user records.
- Pass objects to the next scene through `self.keep`. Anything not in
  `self.keep` fades out at the end of a scene. Clear `self.keep` when the next
  scene should start empty.
- `ONLY_SCENES = [n]` renders only some scenes. A scene that takes objects from
  the one before it needs that one in the list too.
- Numbers on screen must be computed in code or taken from the notebook. Mark
  made-up values with "illustrative" in a comment.
- Python style (from `~/AGENTS.md`): annotate every function, Google-style
  docstrings, no bare `Any`. `uvx ruff check video` and
  `uv run --group animations --with mypy mypy <scene.py>` must pass. Use tuples
  for positions (`move_to((x, y, 0))`), because mypy rejects lists.
- Label placement is the usual bug. Check every `next_to` on a frame, and keep
  arrows from crossing text.

## Render and check

From the repo root:

```
# fast preview, one clip per scene
uv run --group animations manim render -ql --save_sections \
    --media_dir video/bert/NN-topic/media \
    video/bert/NN-topic/scene.py ClassName

# final
... -qh --save_sections ...
```

- Clips are in `media/videos/scene/<res>/sections/`. `media/` is git-ignored.
- Check a frame near the end of each scene before you report that it works:

```
ffmpeg -ss <seconds> -i <section.mp4> -frames:v 1 frame.png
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
- Whether `blog.md` is a copy of the transcript or a rewrite.
