# Series: build a small BERT from scratch

Each video explains one idea: the motivation first, then the intuition. No code
on screen. The code and the full text live in the book notebook that the
description links to.

## Videos

| # | Folder | One question | Notebook |
|---|---|---|---|
| 1 | `01-why-text-needs-vectors` | How do we turn text into numbers that mean something? | `book/content/06-tokenizer.ipynb` |
| 2 | `02-what-is-a-token` | What do we cut text into? | `book/content/06-tokenizer.ipynb` |
| 3 | `03-special-tokens-and-batching` | What does a model need besides the pieces? | `book/content/06-tokenizer.ipynb` |

Next in the series (not written yet): self attention, then the masked language
model.

## What goes in each video folder

| File | What it is | Status |
|---|---|---|
| `transcript.txt` | What I say, scene by scene | draft 1 |
| `manim-prompt.md` | What is on screen, scene by scene, matched to the transcript | draft 1 |
| `scene.py` | The Manim code | later |
| `blog.md` | The blog post for the same idea | later |

Scene numbers are the same in `transcript.txt` and `manim-prompt.md`.
Create a new folder for each new video, numbered in the order a viewer
should watch.

## Shared visual language (every video)

- Dark background. Text in white. Keep one idea on screen at a time.
- Yellow: the thing I am talking about right now.
- Red: what breaks ([UNK], the huge number, a failed lookup).
- Teal: what works, the pieces that were found.
- Grey: side notes and captions.
- A token is always a rounded box. Its id is a small number under the box.
- The same word keeps the same colour across scenes. "bank" is always
  yellow when it is the subject.
- Reveal things in the order I say them. Never show a finished diagram and then
  explain it.

## Recurring objects

- The house listing "Ocean-facing property, close to the school." (video 1).
- The 2-D plane with arrows for riverfront, oceanfront, yard, school (video 1).
- The word "bank" in two sentences. Problem in video 1, a footnote in video 2,
  cliffhanger in video 3.
- The token row with ids. Taught in video 2, reused in video 3.

## Technical rules for the Manim code

- Manim Community, one `Scene` class per video, one method per transcript
  scene, with `self.next_section(...)` at the start of each. Then each scene
  renders as its own clip.
- Pacing follows the voice, not the other way round. Use named wait values
  (for example `BEAT = 1.0`) so timings are easy to stretch after recording.
- Numbers on screen (ids, counts, sizes) must come from the notebook's code, not
  typed by hand. Mark any made-up number as illustrative in a comment.
- No code shown to the viewer.
