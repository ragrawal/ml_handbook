---
name: create-video
description: Create or update an "Unboxing ML" video from its script.md. The script is the source of truth. This skill writes the scene code (and keeps it, and the other generated files, in step with the script), then builds and checks the video. Use when the user works on a video, a script, a scene or a splash screen in this repo, edits script.md, asks to build or update scenes from the script, or asks to create a video.
---

# Create video (Unboxing ML)

Read `AGENTS.md` in this folder first. It holds the story rules and the user's taste. This
skill is the how-to: the steps, the code pattern, and the traps. For the voice-over, see `polish-video`.

## The script is the source of truth

The user edits one file: `resources/video/<series>/NN-topic/script.md` (words, blocks, cues, notes).
Everything else about the pictures is made from it:

| Made from the script | Where | Kept in step by |
|---|---|---|
| Scene code, one file per scene, one section per block | `scenes/<series>/NN-topic/sNN_<name>.py` | You, with `tools/script.py status` and `stamp` |
| The block marks (`self.block()`) and their stamps | the same files | `tools/script.py stamp` |
| The number of blocks in `[sync]` | `resources/video/<series>/NN-topic/video.toml` | `polish-video` (needs the voice) |

Not made from the script, so never changed by you: the voice files, the music, the notebook, the spoken words.

If the script and the code disagree, **the script wins**. If the code has something the script does not
describe, do not keep it silently and do not delete it silently: tell the user, and offer to add a cue to the script.

## Update everything from the script

Do this whenever the user says the script changed, says "update the video", or asks for any scene work. Run from the repo root.

1. **See what is out of date:**

   ```
   uv run --group animations python tools/script.py status <series>/NN-topic
   ```

   One line per block. `ok` = nothing to do. `STALE` = the cues or notes changed: redraw that block.
   `WORDS` = only the spoken words changed: the picture is fine, but tell the user the recording and the `[sync]` times may be off for that block.
   `MISSING` = the script has a block the code does not. `EXTRA` = the code has a block the script does not (ask, see above).
   `UNSTAMPED` / `UNMARKED` = the code was written before stamps existed: read the block in the script next to the code, fix any difference, then stamp.
   `NO FILE` = write the scene.

2. **Fix block by block.** For each block that is not `ok`, print it
   (`uv run --group animations python tools/script.py blocks <series>/NN-topic N`) and change **only that block's section** of the scene file, following "Build scenes from the script" below.
   Do not rewrite blocks that are `ok`.

3. **Stamp.** When the code of a scene matches the script, run
   `uv run --group animations python tools/script.py stamp <series>/NN-topic N`. Never stamp a block you did not check: the stamp says "the code was made from this exact text".

4. **If the number of blocks changed,** the `[sync]` list of that scene in `video.toml` has the wrong length and the build stops with an error. Comment that scene's line out with a note
   (`# 01_pain: blocks changed, run polish-video`). The scene then fits as one piece until the sync is redone.

5. **Report the rest, do not fix it.** Scenes where the words changed (they may need a new recording), cues you found vague (and the choice you made), numbers marked `# illustrative`.

6. **Check:** `status` again (it should print "everything matches the script", or only the items you reported), then the lint and the preview in "Render and check".

When the user asks to **create a new video**: story and `script.md` first (steps below), get the user's OK on the script, then run the loop above (every scene is `NO FILE`), then `polish-video` once the voice is recorded.

## Steps for a new video

1. **Story.** One question, one "aha", one hook to the next video. Use the five
   beats: pain, obvious try, it breaks, idea, payoff and hook. Get the user's OK.
2. **`script.md`.** One file with the spoken words and the animation cues, scene by scene
   (format below). About 145 spoken words a minute. Get the user's OK before you build.
3. **Scene files.** `common.py` plus one `sNN_<name>.py` per scene (same numbers as the script),
   built from the script with the loop above.
4. **Render low quality, look at frames.** Fix overlaps. Then report.
5. **Voice.** When the user has recorded it: `polish-video`.

## The script format

`resources/video/<series>/NN-topic/script.md` holds both the words and the cues:

```
## Scene 2: First try: one-hot (about 200 s)

### Block 3: Collect the unique values

@manim Step 3, unique values: each value is copied to a "unique values" list on the right.
  A repeat flies to the entry that is already there and fades. Six entries remain.

So the first step is to collect the unique values. There are six.
```

- `## Scene N: title (time)` starts a scene. The number is the scene number.
- `### Block N: title` cuts a scene into **blocks**. A block is one or more cues plus the words that are said while they play. This is how the
  agent knows which text goes with which animation. A scene with no block headings is one block.
- A cue starts with `@manim`. The lines under it that are indented by two spaces belong to it. A cue ends at the first line that is not indented.
  One cue is one beat: what appears, in what order, and any caption in quotes.
- A line that starts with `@note` is a side note for the builder, not something the viewer sees: data to use ("use the sentence ..."), "illustrative numbers",
  things to check against the notebook. Same layout as a cue (indented lines belong to it). Read the notes, but do not draw them.
- Cues and notes have no labels (no `On screen:` or `Detail:`). The tag says what kind of line it is.
- Every other line inside a block is **spoken**. The text before the first scene, and the sections marked "not spoken" ("About this video", "Check before recording"), are not spoken.
- A block with no cue means the picture stays as it is while that text is spoken.
- Print a scene with its blocks, the words, about how long they take, and the stamp to put in the code: `uv run python tools/script.py blocks <series>/NN-topic N`.
  Only the words: `... spoken <series>/NN-topic N` (this is what the placeholder voice reads). Only the cues: `... cues <series>/NN-topic N`.

## Build scenes from the script

When the user asks to build the scenes (or one scene) of a video:

1. Read `AGENTS.md`, the series README (`resources/video/<series>/README.md`) and `common.py` of the video, if it exists.
2. For scene N, run `tools/script.py blocks <series>/NN-topic N`. Each block says which words go with which cues. The cues are what to draw. The words set the order and the length.
3. Write `sNN_<slug>.py` with one class, using the pattern below. Make one section of `build` for each block, and start each one with `self.block()  # Block 3: <title>`. The call marks where the block starts, so `polish-video` can line it up with the voice. The slug is a short snake_case name of the scene title.
   Put anything two scenes need in `common.py`. Never pass objects between scenes. A block whose cue needs no drawing ("plain fade", "the picture stays")
   still gets its `self.block()` line and a `self.hold(...)`: the block is where the words start.
4. Turn each cue of a block into `self.play(...)` calls, in order. Follow the block's `@note` lines (for example, mark made-up numbers `# illustrative`). Quote captions exactly. Put a `self.hold(...)` at the end of the block, as long as the block's words
   (the `blocks` output shows about how many seconds, at 145 words a minute). The build later stretches the holds to your real voice.
5. Colours follow the visual language below. Numbers that are not in the notebook or the cue are marked `# illustrative`.
6. If a cue is vague, or two cues conflict, do not guess: ask the user, or write down the choice you made in your report. Do not change the spoken text.
7. Run `tools/script.py stamp <series>/NN-topic N`, then the preview (`-s N`), look at frames, then report. When the user has recorded the voice, use the `polish-video` skill to line the blocks up with it.
   If you think a cue should be different (the picture would be better another way), do not change the code alone: tell the user, and change the script only if they agree.

## Scene file pattern

```python
# s02_one_hot.py
from common import HI, VideoScene, caption
from manim import FadeIn

class OneHot(VideoScene):          # CamelCase of the file name
    """A column of text values becomes one-hot vectors."""

    def build(self) -> None:
        """Scene 2: ..."""
        cap = caption("Start simpler.")
        self.play(FadeIn(cap))
        self.hold(1.5)             # never self.wait: the build stretches holds to the voice
```

- Scenes are independent. Never pass objects between scenes. Put shared drawing code
  in `common.py`. `VideoScene` ends every scene with a 2 s hold and a fade-out. The last
  scene of a video sets `fade_out = False`.
- The build renders each file alone, with `VIDEO_PACES` set per scene (one number, or one per block). Full example:
  `scenes/bert/01-why-text-needs-vectors/` (code) and `resources/video/bert/01-why-text-needs-vectors/` (`script.md`, settings).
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

Full video (splash, voice, music): `uv run --group animations python tools/build_video.py <series>/NN-topic`.
Voice goes in `resources/video/<series>/NN-topic/voice/<scene>.wav`. See `resources/video/README.md`.

One scene with its voice: `... build_video.py <series>/NN-topic -s N`. Fix a scene's speed with `[pace]` in `video.toml`.


A scene's clip is in `build/video/<series>/NN-topic/media/<scene>/videos/<file>/480p15/<Class>.mp4`. `build/` is git-ignored.

- Frame near the end of a scene:
  `ffmpeg -ss <s> -i <clip>.mp4 -frames:v 1 frame.png`, then Read the PNG.
- Before you say "done": `uvx ruff format scenes && uvx ruff check scenes` and
  `uv run --group animations --with mypy mypy --explicit-package-bases <video folder>`.
- A still does not show motion or timing. Say that in the report.
- Splash (3D, `scenes/channel/splash/unboxing_ml_intro.py`): render with `-pql`
  to check, `-pqh` for final.

## Traps we hit

- `Icosahedron(radius=...)` raises `TypeError`. Rebuild from `vertex_coords` and
  `faces_list`.
- Labels on arrows overlap. Check every `next_to` on a frame.
- A scene must not rely on an object from another scene. Draw it again (or share a helper in `common.py`).
- macOS `sed -i` needs `''`. Use the Edit tool instead.
- `rm dir/ix_*` with no match aborts in zsh. Avoid unmatched globs.
- Do not edit `book/content/*.ipynb`. The user edits it. Tell the user when the
  video and the notebook disagree.
- Do not commit video files (`.mp4`, `.mov`, `media/`).

## Not decided yet (ask once, then record in `AGENTS.md`)

- Brand colours (splash: cyan, teal, gold) against the series palette (yellow,
  red, teal, grey).
- The editor used for voice and music.
- Whether `blog.md` copies the spoken text or rewrites it.
