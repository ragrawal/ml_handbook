---
name: polish-video
description: Build an "Unboxing ML" video with the user's recorded voice-over, look at the result, and fix what does not line up with the words. Use when the user has recorded voice, says the pictures do not match or align with the voice, asks for a polished or final video, or asks the agent to watch the rendered video and fix it.
---

# Polish an "Unboxing ML" video

Use this after the scenes exist (see `create-video`) and a voice file is in
`resources/video/<series>/NN-topic/voice/`. The job: make each block of the script start when
its words start, check it by looking at the video, and fix it.

You fix **timing and pictures**. You never change the spoken words in `script.md` and never touch the
voice files. If what the user said differs from `script.md`, say so in your report and ask before you
edit the script.

## The loop

Run every command from the repo root. `<video>` is the path below `scenes/`, for example `bert/01-why-text-needs-vectors`. `N` is the scene number.

1. **Listen.** Get the words and their times from the recording:

   ```
   uv run --group animations python tools/transcribe.py <video> N
   ```

   It prints one line per phrase: `[start - end]  words`, in seconds **from the start of the voice file**.
   It runs on this Mac only (on-device). If it stops with an error, tell the user why. Do not send the audio anywhere else.
   The text is rough (for example "Oceanside" for "ocean side"). Match by meaning, not by spelling.

2. **Match** each block of the script (`tools/script.py blocks <video> N`) to a phrase in the transcript.
   The user often says it in other words. A block starts at the phrase that begins it.
   Write the starts in `resources/video/<series>/NN-topic/video.toml`:

   ```toml
   [sync]
   01_pain = [0.0, 13.0, 34.5]   # second in the voice file where each block starts; the first is always 0.0
   ```

   Put each start 0.1 to 0.5 s before the first word, inside the pause. The list has exactly one number per
   `self.block()` call in the scene. If the scene has no `self.block()` calls, add one at the start of each block
   (a comment `# Block N` is already there) before anything else.

3. **Build a quick draft** with the voice and music:

   ```
   uv run --group animations python tools/build_video.py <video> -s N -q l
   ```

   Read the table under it. For each block: `voice says` (where the words start), `animation` (where the block really starts),
   `late(+)` (the difference), `pace`. Also read every `warn:` line. More than 0.3 s late, or a warning, is a defect.

4. **Look.** Make a contact sheet: one frame every 2 seconds. Frame k is at 2k seconds of the clip. The voice starts
   `lead` seconds into the clip (0.5 s), so a word at second `t` of the voice file is at `t + 0.5` in the clip.

   ```
   ffmpeg -y -i build/video/<video>/preview/NN_<name>.mp4 -vf "fps=1/2,scale=288:-1,tile=5x4" -frames:v 1 build/sheet.png
   ```

   Then read `build/sheet.png` with the Read tool (it shows the image). For a closer look at one moment, take one frame:
   `ffmpeg -y -ss 11.5 -i <clip> -frames:v 1 build/frame.png`. Check, in this order:
   - Does each cue appear within about 1 s of the words that describe it? (Price appears as "price" is said, caption changes as the sentence starts.)
   - Does anything sit still for more than about 8 s while the voice talks? Add a small motion that matches the words (a pulse on the thing being described).
   - Are cues in the order of the speech? Is any text cut off or on top of other text?
   - Does a block overrun (a `warn:` line, or `late(+)` growing)? Then its fixed animation is longer than the voice allows: shorten a `run_time`, merge two plays, or move the block start.

5. **Fix**, cheapest first. After each change, run step 3 again.
   1. `[sync]` times, if a block starts early or late.
   2. `self.hold(x)` **between** the cues of a block, sized like the gaps in the speech. All holds of a block are stretched
      by the same pace, so their ratios stay. A cue that should come later gets a longer hold before it.
   3. Add or remove a small motion, or shorten a `run_time`.
   4. If the picture changed, update the cues in `script.md` in the same turn (the script and the code stay in step).

   Do at most **three rounds**. Then report what is left. Do not loop on a problem you cannot fix.

6. **Finish.** Make the 1080p preview of the scene: `... -s N -q h`. For the whole video:
   `uv run --group animations python tools/build_video.py <video> -q h` → `build/video/<video>/final.mp4`.

## What to put in the report

- The block table before and after (voice says / animation / late).
- Each change you made and why, one line each.
- What you did not check. You see still frames and numbers. You do not hear the audio, so say that you did not judge the voice, the music level or the motion.
- Words in the recording that differ from `script.md` (list them), and any scene that still has no voice.

## Limits

- Sync is per **block**, not per word. Inside a block the position of each cue is set by the holds you place.
- A pace is limited to 0.3 to 12. A block with no `self.hold()` cannot be stretched.
- A scene with no voice file previews silent. A scene with no `[sync]` entry is fitted as one piece.
- The transcript is machine text. Never copy it into `script.md` as if it were the script.
