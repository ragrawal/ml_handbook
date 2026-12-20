# Video workflow

How the "Unboxing ML" videos are made. The code is in `scenes/` and holds **only Python files**. Everything else you
write or record is in `resources/video/`. Generated output is in `build/video/`. The three folders use the
**same relative path** below their root:

```
scenes/<path>/                CODE      only .py files: one file per scene, plus common.py. In git.
resources/video/<path>/       INPUTS    script (words and cues), settings, your voice. In git (voice and music use LFS).
build/video/<path>/           OUTPUT    clips and final.mp4. Git-ignored. Safe to delete.
tools/build_video.py          the one command that turns the three into a video
```

Example, for `bert/01-why-text-needs-vectors`:

```
scenes/bert/01-why-text-needs-vectors/
    common.py             colours, data and helpers shared by the scenes of this video
    s01_pain.py           scene 1: one file, one class (Pain)
    s02_one_hot.py        scene 2: one file, one class (OneHot)
resources/video/bert/01-why-text-needs-vectors/
    script.md             what you say, scene by scene, with the animation cues (`@manim`) and side notes (`@note`) in each block
    video.toml            settings for the build (music, levels, hand-set paces)
    voice/01_pain.wav     one file per scene; the name is the scene name (file name without the `s`)
    voice/02_one_hot.wav
build/video/bert/01-why-text-needs-vectors/
    final.mp4             splash + scenes + voice + music
    media/ work/ paces.json
```

Shared across videos:

```
scenes/channel/splash/unboxing_ml_intro.py   the splash, put in front of every video
resources/video/channel/README.md            name, promise, look of the channel
resources/video/channel/channel.toml         which track, and where the splash sound and the music bed are cut from it
resources/video/channel/music/               the music tracks (+ LICENSES.md)
resources/video/bert/README.md               the look and the rules of the BERT series
```

## Commands

```
b() { uv run --group animations python tools/build_video.py bert/01-why-text-needs-vectors "$@"; }

b -s 2          # preview scene 2 only: its clip with its voice and the music, no splash (--no-music to skip it)
b               # full draft (480p): splash + all scenes + voice + music
b -q h          # final (1080p60)

uv run --group animations python tools/build_video.py --splash   # the splash alone, with its sound
open build/video/channel/splash/splash.mp4
```

(`poe video <path>` runs the same tool.) The output table shows, for each scene, the animation
length, the voice length, the pace, whether the pace was fitted or set by hand, and how many
seconds the last frame had to freeze.

## The script is the source of truth

You edit `script.md`. The scene code is made from it, one `self.block()` section per block, and each one carries a stamp
(`[cues ed01e708 words de3ce702]`) of the cues and words it was made from.

```
uv run python tools/script.py status bert/01-why-text-needs-vectors     # which blocks are out of date
uv run python tools/script.py stamp bert/01-why-text-needs-vectors 2    # after scene 2's code matches the script
```

Ask Claude: "Update the video from the script." The `create-video` skill runs `status`, redraws only the blocks that are
`STALE` or `MISSING`, stamps them, and reports what it could not do (changed words need a new recording, a changed
number of blocks needs `polish-video`).

## Line up the pictures with the words (`[sync]`)

Without this, a scene is stretched as one piece, so a cue can land seconds away from the words that
describe it. With it, each block of the script starts when its words start.

1. Scene code: call `self.block()` at the start of each block.
2. Find where your words start in the recording (macOS, on the device, nothing is uploaded):
   `uv run --group animations python tools/transcribe.py bert/01-why-text-needs-vectors 1`
3. In `video.toml`, list those seconds: `[sync]` then `01_pain = [0.0, 13.0, 34.5]`.
4. Build the preview: `uv run --group animations python tools/build_video.py bert/01-why-text-needs-vectors -s 1 -q l`.
   The table under it shows, per block, when the words start, when the block starts, and the pace.

The Claude skill `polish-video` does these steps, looks at the frames, and fixes what is off.
Ask: "Polish scene 1 of bert/01-why-text-needs-vectors."

What the build does:

1. Renders the scenes. Each scene file is rendered on its own, a few at a time. Scenes share no
   objects, so a preview of scene N renders only scene N.
2. **Fits each scene to its voice.** `self.hold()` pauses are stretched until the scene lasts as
   long as its voice file. Two quick renders find the factor. It is cached per scene and found
   again when that scene's file, `common.py`, that voice file, or `lead`/`tail` change.
3. Puts each voice on its clip. If the voice is still longer, the last frame holds. A scene is
   re-encoded only if its clip, voice or settings changed.
4. Cuts the channel track into the splash sound and a looping music bed (one continuous piece: the
   bed starts where the splash ends). Joins the splash and the scenes, lays the bed under the voice
   (it ducks while you speak), and sets the loudness to -16 LUFS.

Measured on this machine at 480p: a warm scene preview took 21 s, a full rebuild with nothing
changed took 35 s. The 1080p time is not measured.

## The best way to make a video

Work scene by scene. Everything you want to change has its own knob.

1. **Story.** One question, one "aha", one hook to the next video. Get it right before code.
2. **Write `script.md`.** The words, cut into `### Block` sections with the animation cues (`@manim`) of each block (see the create-video skill, `.claude/skills/create-video/SKILL.md`).
   Print only the words of a scene: `uv run python tools/script.py spoken <series>/NN-topic N`.
3. **Get a voice file** so the build can fit the speed. Record yourself (any app, then
   `ffmpeg -i recording.m4a -ac 1 resources/video/<path>/voice/02_one_hot.wav`), or on a Mac make a
   stand-in voice: `uv run python tools/script.py spoken <series>/NN-topic N > scene.txt`, then `/usr/bin/say -v Daniel -r 170 -f scene.txt -o scene.aiff`, then convert it with
   ffmpeg. `say` is optional.
4. **Code one scene, preview it.** Edit its `sNN_<name>.py`, run `b -s N`, watch the clip, repeat.
   Do not render the whole video while you are still shaping a scene.
5. **Read the table.** Pace above about 4, or many frozen seconds, means too little happens while
   you talk. Add motion (a highlight, a reveal) instead of raising the pace.
6. **Record the real voice**, one file per scene, named after the scene (`02_one_hot.wav`):
   - the same room and the same mic distance for every file;
   - start speaking right away and stop right after the last word (the build adds the pause);
   - mono or stereo, `.wav` or `.flac`, any sample rate;
   - re-record one scene at a time. Replace the file and run `b -s N`. The pace is fitted again.
7. **Fix the speed by hand where the fit looks wrong.** In `video.toml`, `[pace]`, for example
   `02_one_hot = 3.0`. A scene listed there is no longer fitted. `lead` and `tail` set the quiet
   seconds around the voice.
8. **Pick the music.** One calm track for the series, in `resources/video/channel/music/`.
   Add its source and licence to `LICENSES.md`. Set `track` in `resources/video/channel/channel.toml` and `music_db` in `video.toml`.
9. **Full draft** at 480p. Watch it from start to end. Listen for: the music audible in the
   pauses and quiet under the voice, jumps at the joins, a scene that drags.
10. **Final** at `-q h`. Watch the splash and one scene on a big screen before you upload.
11. **Commit** the text, `video.toml`, voice and music. Never commit `build/`.

## Add a new video

1. Create `scenes/<series>/NN-topic/` with `common.py` and one `sNN_<name>.py` per scene. Create `resources/video/<series>/NN-topic/` with `script.md` and `video.toml`.
2. One file per scene: `s02_one_hot.py` holds the class `OneHot` (CamelCase of the name). The scene
   name `02_one_hot` is also the voice file name. Scenes draw everything they need and share nothing.
3. Put the voice in `resources/video/<series>/NN-topic/voice/`.
4. Follow "The best way to make a video".

## Rules for the tree

- One kind of thing per folder: code in `scenes/`, inputs in `resources/`, output in `build/`.
- Never commit `build/`. If a file can be rebuilt, it is not committed.
- Paths mirror. If you move a video folder, move its `resources/` folder too.
- Python code is typed and documented (see `~/AGENTS.md`). Check with
  `uvx ruff check scenes tools` and `uv run --group animations --with mypy mypy scenes tools`.

See `AGENTS.md` for how the story and the scenes are written.

## Docs

Step-by-step pages with the same content as HTML: open `docs/index.html` in a browser.

## Local Video Studio

From the repository root, start Studio:

```sh
uv run --group animations python tools/video_studio.py serve
```

Open [Video Studio](http://127.0.0.1:8874). The scene rail links to Plan, individual scenes, and Assemble & export. Each scene has **Script & visuals** and **Voice & sync** tabs. Changes save automatically. Scene order, takes, and export readiness are stored with the project.

- **Plan** holds the idea, audience, target length, and scene order. Use the scene menu or drag its row to reorder. Removed scenes can be restored below the outline.
- **Script & visuals** holds each beat's narration and Manim cues. **Build Visuals** updates the Manim code with the configured Codex CLI when the saved cues have changed, then renders the preview. A code or hold-timing change can render without regenerating the code. The button is disabled when the visual preview matches the saved inputs. Narration edits affect the voice and narrated preview. Older previews stay available while their replacements render.
- **Voice & sync** defaults to one take per scene. Click **Use** to select a take and render its narrated preview automatically. With voice fitting on, Studio reuses saved beat timings or tries on-device alignment on your Mac. When Studio cannot match the speech to beats, it fits the visuals to the whole scene. The preview shows which timing it used. The take's trash icon deletes its audio and transcript. Deleting the selected take clears the scene's voice selection and sync review. If one beat changes and the earlier take has clean cut points, Studio can stage a splice for listening before selection. Review the synced preview to make the scene ready.
- **Assemble & export** links to each unfinished task. Drafts may use labeled placeholders. Final export needs the latest visuals, required voice, and reviewed sync for every scene.

### Studio project folder

```text
videos/<series>/<video>/
  video.yaml
  scenes/
    common.py
    <scene-id>/
      scene.md
      scene.py
      manim.json        # cue checksum associated with the Manim code
      voice/
        voice.json
        take-001.wav
      renders/
  reference/
  music/
  output/
  activity.log
```

Scene IDs stay fixed when the order changes. Beat IDs live in `scene.md`. Studio records the versions of narration, visuals, and timing used by each take and preview. Render caches, exports, temporary jobs, and the activity log are ignored by Git.

The three-root structure and CLI documented above remain available for legacy builds. Studio uses the new `videos/` copy for edits and rendering. Its import copies a legacy project's script, scene code, shared helpers, audio, and available outputs. It keeps the originals. You can import a project through Studio or run:

```sh
uv run --group animations python tools/video_studio.py import <series>/<video>
```
